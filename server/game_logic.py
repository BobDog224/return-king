"""Game-layer message dispatcher for the local backend.

The stock client performs a directory/login handshake and then initialises its
session on a fresh TCP connection.  This module keeps the per-connection state
and turns each C2S request into zero or more S2C replies / notifications.
"""

from __future__ import annotations

import json
import logging
import struct
import time
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import game_protocol
import equip_arms
import equip_curve
import equip_forge
import equip_stone
import hero_hunt
import hero_recruit
import hero_reset_ext
import hero_talent
import hero_talent_core
import player_data
import proto
import wish_recruit
import world


log = logging.getLogger("cfdg.logic")

#: Round 151：GetShowTimeArms(3989) 回包去重日志缓存（uid -> 上次下发的 armsId 元组），
#: 防止场景轮询（实机一次开页可发数十次）刷屏日志。
_SHOWTIME_LAST: dict[int, tuple[int, ...]] = {}

# ---------------------------------------------------------------------------
# Message ids (1.28.0.66 network descriptors in analysis/apk_net_pb).
# IDs that also exist in the PC 1.26 ProtoId table were cross-checked there.
# ---------------------------------------------------------------------------
DIR_GET_ALL_SVR_LIST_C2S = 100
DIR_GET_ALL_SVR_LIST_S2C = 101
DIR_GET_STORY_SEASON_SERVER_LIST_C2S = 2648
DIR_GET_STORY_SEASON_SERVER_LIST_S2C = 2649
DIR_GET_PLAT_FRIEND_C2S = 1521
DIR_GET_PLAT_FRIEND_S2C = 1522
PRESYNC_CONFIG_C2S = 2091
PRESYNC_CONFIG_S2C = 2092
LOGIN_C2S = 108
LOGIN_S2C = 109
ROOT_ATTR_NTF = 552
#: 活动配置热更通知（ActivityConfigureUpdateNtf，名称表 1379：HorsePartUpgrade_S2C(1378)
#: 与 OperateAllianceHonorVideoStatus_C2S(1380) 之间；官方登录抓包也含 1379）。
HOTFIX_NTF = 1379
HOTFIX_RECRUIT_POOL_FILE = "HeroRecruitGeneralPool_replace.pbin"
#: 选池弹窗配置（Round 66）：本地 story-1004 的 10201-10203 行 totalSelectCnt=3 与
#: 单池 poolInfo 矛盾 → 热更把三行改为 1（自建规则，详见 analysis/d7_evidence.md §8）。
HOTFIX_RECRUIT_PACKAGE_FILE = "RecruitPoolPackageConfig_replace.pbin"
HOTFIX_FILES = (HOTFIX_RECRUIT_POOL_FILE, HOTFIX_RECRUIT_PACKAGE_FILE)
UPDATE_PLAYER_VIEW_C2S = 115
UPDATE_PLAYER_VIEW_S2C = 116

HEARTBEAT_C2S = 183
HEARTBEAT_S2C = 184
CHAT_STATE_SYNC_C2S = 431
CHAT_STATE_SYNC_S2C = 432
JOIN_CHAT_GROUP_C2S = 303
JOIN_CHAT_GROUP_S2C = 304
GET_TAIL_MESSAGES_C2S = 291
GET_TAIL_MESSAGES_S2C = 292
GET_STATE_CITY_BORN_INFO_C2S = 1279
GET_STATE_CITY_BORN_INFO_S2C = 1280
GET_BORN_POINT_SIMULATE_C2S = 1290
GET_BORN_POINT_SIMULATE_S2C = 1291
SELECT_WORLD_CITY_BORN_STATE_C2S = 1293
SELECT_WORLD_CITY_BORN_STATE_S2C = 1294
REPORT_SCENE_ORIENTATION_C2S = 1335
REPORT_SCENE_ORIENTATION_S2C = 1336
CLIENT_PERFORMANCE_C2S = 1416
CLIENT_PERFORMANCE_S2C = 1417
REPORT_NET_CONN_QUALITY_C2S = 1496
REPORT_NET_CONN_QUALITY_S2C = 1497
NEWBIE_CLIENT_FLOW_C2S = 1501
NEWBIE_CLIENT_FLOW_S2C = 1502
CHECK_WHITE_LIST_C2S = 1616
CHECK_WHITE_LIST_S2C = 1617
SYNC_ACTIVITY_CONFIG_C2S = 1690
SYNC_ACTIVITY_CONFIG_S2C = 1691
CLIENT_LOG_REPORT_C2S = 1897
CLIENT_LOG_REPORT_S2C = 1898
CITY_UPGRADE_BUILDING_C2S = 141
CITY_UPGRADE_BUILDING_S2C = 142
CITY_CREATE_BUILDING_C2S = 143
CITY_CREATE_BUILDING_S2C = 144
CITY_EVENT_FINISH_C2S = 145
CITY_EVENT_FINISH_S2C = 146
CITY_EVENT_SPEED_UP_C2S = 454
CITY_EVENT_SPEED_UP_S2C = 455
CITY_EVENT_CANCEL_C2S = 929
CITY_EVENT_CANCEL_S2C = 930
GET_TASK_REWARD_C2S = 204
GET_TASK_REWARD_S2C = 205
CHECK_TASK_C2S = 206
CHECK_TASK_S2C = 207
GET_TAX_BONUS_C2S = 1304
GET_TAX_BONUS_S2C = 1305
TAX_COPPER_C2S = 1223
TAX_COPPER_S2C = 1224
TRAINING_PEASANT_C2S = 448
TRAINING_PEASANT_S2C = 449
CITY_AGE_LEVEL_UP_C2S = 443
CITY_AGE_LEVEL_UP_S2C = 444
RESOURCE_EXCHANGE_C2S = 1229
RESOURCE_EXCHANGE_S2C = 1230
BATCH_SET_PRESET_TEAM_C2S = 1423
BATCH_SET_PRESET_TEAM_S2C = 1424

# Mail system (ids from client net.tba name→ProtoId table)
SYNC_MAIL_LIST_NTF = 182
SYNC_MAIL_STATUS_NTF = 1428
DELETED_MAIL_LIST_NTF = 689
GET_HISTORY_MAIL_LIST_C2S = 170
GET_HISTORY_MAIL_LIST_S2C = 171
GET_IMPORTANT_MAIL_LIST_C2S = 1554
GET_IMPORTANT_MAIL_LIST_S2C = 1555
READ_MAIL_C2S = 137
READ_MAIL_S2C = 138
GET_MAIL_REWARD_C2S = 510
GET_MAIL_REWARD_S2C = 511
DELETE_MAIL_C2S = 172
DELETE_MAIL_S2C = 173
READ_ALL_MAIL_C2S = 508
READ_ALL_MAIL_S2C = 509
DELETE_ALL_MAIL_C2S = 512
DELETE_ALL_MAIL_S2C = 513
MAIL_EXIST_C2S = 1357
MAIL_EXIST_S2C = 1358
COLLECT_MAIL_C2S = 514
COLLECT_MAIL_S2C = 515

# Simple starter task rewards (resource packs + coins) for the local server.
TASK_REWARDS: dict[int, dict[str, dict[str, int]]] = {
    110010: {"resources": {"1": 5000, "2": 5000, "3": 5000, "4": 5000}, "coins": {"15": 1000, "1": 20}},
    111000: {"resources": {"1": 8000, "2": 8000, "3": 8000, "4": 8000}, "coins": {"15": 1500, "1": 30}},
    112000: {"resources": {"1": 12000, "2": 12000, "3": 12000, "4": 12000}, "coins": {"15": 2000, "1": 50}},
}

# BigWorldProvinceConfData.pbin (story 1004 replace file matches the base data).
BORN_STATES = list(range(1, 11))
SCBS_NONE = 0
SCBS_RECOMMEND = 1

S2C_NAMES = {
    101: "DirGetAllSvrList",
    109: "Login",
    184: "HeartBeat",
    304: "JoinChatGroup",
    432: "LoginChatStateSync",
    1280: "GetStateCityBornInfo",
    1291: "GetBornPointSimulateResult",
    1294: "SelectWorldCityBornState",
    1336: "ReportSceneOrientation",
    1417: "ClientPerformance",
    1497: "ReportNetConnQuality",
    1502: "NewbieClientFlow",
    1522: "DirGetPlatFriend",
    1617: "CheckWhiteList",
    1691: "SyncActivityConfigureFiles",
    1898: "ClientLogReport",
    2092: "PreSyncActivityConfigureFiles",
    2649: "DirGetStorySeasonServerList",
}


@dataclass
class Reply:
    msg_type: int
    body: bytes
    ntf: bool = False
    note: str = ""
    error_code: int = 0
    error_msg: str = ""
    tag: int = 0


@dataclass
class PeerState:
    uid: int = 0
    openid: str = ""
    svr_ip: str = "127.0.0.1"
    svr_port: str = "12101"
    logged_in: bool = False
    chat_group_key: bytes = b""
    born_state_id: int = 0
    city_position: dict[str, int] | None = None
    extras: dict[str, Any] = field(default_factory=dict)
    store: Any = None
    player: Any = None


def _packed_ints(fields: dict[int, list[Any]], field: int) -> list[int]:
    """Read a proto field that may be int64 or packed repeated int64."""
    out: list[int] = []
    for raw in fields.get(field, []):
        if isinstance(raw, (bytes, bytearray)):
            pos = 0
            while pos < len(raw):
                v, pos = proto.read_varint(bytes(raw), pos)
                out.append(v)
        else:
            out.append(int(raw))
    return out


_PAIRS: dict[int, int] = {}
_PAIRS_PATH = Path(__file__).with_name("proto_pairs.json")
if _PAIRS_PATH.exists():
    _PAIRS = {int(k): int(v) for k, v in json.loads(_PAIRS_PATH.read_text("utf-8")).items()}
_PAIR_NAMES: dict[int, str] = {}
# Build reverse names from a compact table derived at runtime (only for logs).
_NAME_HINTS = {
    100: "DirGetAllSvrList",
    108: "Login",
    183: "HeartBeat",
    291: "GetTailMessages",
    303: "JoinChatGroup",
    431: "LoginChatStateSync",
    1279: "GetStateCityBornInfo",
    1290: "GetBornPointSimulateResult",
    1293: "SelectWorldCityBornState",
    1335: "ReportSceneOrientation",
    1416: "ClientPerformance",
    1496: "ReportNetConnQuality",
    1501: "NewbieClientFlow",
    1521: "DirGetPlatFriend",
    1616: "CheckWhiteList",
    1690: "SyncActivityConfigureFiles",
    1897: "ClientLogReport",
    2091: "PreSyncActivityConfigureFiles",
    2648: "DirGetStorySeasonServerList",
}


def _name(msg_type: int) -> str:
    return _NAME_HINTS.get(msg_type, f"cmd{msg_type}")


def _ensure_player(state: PeerState) -> Any:
    if state.player is not None:
        return state.player
    if state.store is None:
        state.store = player_data.PlayerStore(Path(__file__).with_name("data"))
    state.player = state.store.get_or_create(state.uid, state.openid)
    return state.player


def _parse_pos(raw: bytes | None) -> dict[str, float]:
    pos = {"x": 0.0, "y": 0.0, "z": 0.0}
    if not raw:
        return pos
    for field, value in proto.as_dict(raw).items():
        if field in (1, 2, 3) and isinstance(value[0], (bytes, bytearray)) and len(value[0]) == 4:
            pos[("x", "y", "z")[field - 1]] = struct.unpack("<f", bytes(value[0]))[0]
    return pos


def _int_list(fields: dict[int, list[Any]], num: int) -> list[int]:
    """Read a repeated int field, accepting both packed (bytes) and raw varints."""
    out: list[int] = []
    for value in fields.get(num, []):
        if isinstance(value, (bytes, bytearray)):
            pos = 0
            buf = bytes(value)
            while pos < len(buf):
                v, pos = proto.read_varint(buf, pos)
                out.append(int(v))
        elif isinstance(value, int):
            out.append(int(value))
    return out


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------
def build_state_born_info(states: list[int] | None = None, recommend: int = 1) -> bytes:
    """GetStateCityBornInfo_S2C_Msg -> repeated StateCityBornInfo."""
    out = bytearray()
    for state_id in states or BORN_STATES:
        status = SCBS_RECOMMEND if state_id == recommend else SCBS_NONE
        item = proto.vint(1, state_id) + proto.vint(2, status)
        out += proto.message(1, item)
    return bytes(out)


def build_select_born_state_response(state_id: int) -> bytes:
    """SelectWorldCityBornState_S2C_Msg -> {stateId, position}."""
    # Approximate map centring coordinates taken from
    # BigWorldProvinceConfData.pbin for the chosen state (fields 10/11).
    coordinates = {
        1: (200, 860),
        2: (1150, 233),
        3: (2200, 440),
        4: (2200, 1750),
        5: (1400, 2150),
        6: (400, 2100),
        7: (900, 800),
        8: (1900, 1200),
        9: (1000, 1600),
        10: (1350, 1111),
    }
    x, y = coordinates.get(state_id, (1000, 1000))
    position = (
        proto.vint(1, 1)  # zoneId
        + proto.vint(2, 1)  # sceneId
        + proto.vint(3, x)
        + proto.vint(4, y)
        + proto.vint(5, 1)  # WorldSceneType.WST_BigWorld
    )
    return proto.vint(1, state_id) + proto.message(2, position)


def build_born_point_simulate_response(state_id: int) -> bytes:
    """GetBornPointSimulateResult_S2C_Msg -> StateBornPointSimulateResult."""
    result = (
        proto.vint(1, state_id)
        + proto.vint(2, 1)  # bornPointCount
        + proto.vint(3, 1)  # playerCount
        + proto.vint(4, 0)  # aiCityCount
    )
    return proto.message(1, result)


def build_check_whitelist_response(openid: str) -> bytes:
    return proto.string(1, openid) + proto.boolean(2, True)


def build_chat_group_echo(body: bytes) -> bytes:
    """JoinChatGroup / GetTailMessages: echo groupKey and an empty message list."""
    fields = proto.as_dict(body)
    group_key = proto.first_bytes(fields, 1)
    out = bytearray()
    if group_key is not None:
        out += proto.message(1, group_key)
    return bytes(out)


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------
def build_recruit_hotfix_ntf() -> bytes | None:
    """ActivityConfigureUpdateNtf(1379)：内联热更 story-1004 招募总池配置。

    背景（D7）：本地 story-1004 `HeroRecruitGeneralPool_replace.pbin` 原始只有 115 行，
    缺赛季卡包 201/202/203 三行；客户端 `GetHeroRecruitGeneralPoolById(201/202/203)`
    返回 nil → 1288 的赛季卡包不渲染（页面回落到错误的默认池）。官方热更通道
    `ActivityConfigureUpdateConfData` 中 `HeroRecruitGeneralPool.pbin` 映射到
    `HeroRecruitGeneralPool_replace.pbin`。客户端 `UpdateConfigMgr` 收到 1379 后：
      configures[i].filename -> `_GetFileFullPath(filename)`（当前故事 overlay 目录：
      files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_<story>/）
      `FileUncompressAndSave(content, path, checksum)`（LZ4 block 无长度前缀 + md5）
      → 写 overlay 文件；下次加载配置（或下次启动）即使用热更后的表。
    实测：filename=`HeroRecruitGeneralPool_replace.pbin`、content=lz4.block
    (store_size=False)、checksum=md5(raw) 可成功（update finish, file length 1）。

    Round 66 追加 `RecruitPoolPackageConfig_replace.pbin`（同通道，configures 内多条）：
    10201/10202/10203 的 totalSelectCnt 3→1，使 `Menu_HeroesRallyRemake` 的
    `count >= totalSelectCnt` 成立、确定按钮可用（自建规则；本地配置每包仅 1 池）。
    """
    files = []
    for name in HOTFIX_FILES:
        p = Path(__file__).with_name("hotfix") / name
        if p.is_file():
            files.append((name, p.read_bytes()))
    if not files:
        return None
    out = bytearray()
    for name, raw in files:
        try:
            import lz4.block  # type: ignore

            content = lz4.block.compress(raw, store_size=False)
        except Exception:
            log.exception("recruit hotfix: lz4 compress failed for %s; skip file", name)
            continue
        checksum = hashlib.md5(raw).hexdigest()
        cfg = (
            proto.string(1, name)
            + proto.string(2, checksum)
            + proto.message(3, content)
            + proto.boolean(4, False)
        )
        out += proto.message(1, cfg)
    return bytes(out) if out else None


def handle_message(state: PeerState, msg: game_protocol.GameFrame) -> list[Reply]:
    t = msg.header_type
    body = msg.body

    if t == DIR_GET_ALL_SVR_LIST_C2S:
        openid = (proto.first_bytes(proto.as_dict(body), 1) or b"").decode("utf-8", "replace")
        state.openid = openid or state.openid
        response = game_protocol.build_dir_server_list_response(
            openid=openid, svr_ip=state.svr_ip, svr_port=state.svr_port
        )
        return [Reply(DIR_GET_ALL_SVR_LIST_S2C, response)]

    if t == DIR_GET_STORY_SEASON_SERVER_LIST_C2S:
        return [Reply(DIR_GET_STORY_SEASON_SERVER_LIST_S2C, b"", note="empty")]

    if t == DIR_GET_PLAT_FRIEND_C2S:
        return [Reply(DIR_GET_PLAT_FRIEND_S2C, b"", note="empty")]

    if t == PRESYNC_CONFIG_C2S:
        return [Reply(PRESYNC_CONFIG_S2C, b"", note="empty")]

    if t == LOGIN_C2S:
        fields = proto.as_dict(body)
        uid = proto.first_varint(fields, 3, 0)
        openid = (proto.first_bytes(fields, 1) or b"").decode("utf-8", "replace")
        state.uid = uid
        state.openid = openid or state.openid
        state.logged_in = True
        log.info("Login_C2S openid=%s uid=%d", openid, uid)
        if state.store is None:
            default_dir = Path(__file__).with_name("data")
            state.store = player_data.PlayerStore(default_dir)
        player = state.store.get_or_create(uid, openid or state.openid)
        state.player = player
        state.extras["last_marquee_sec"] = int(time.time())
        ntf = player_data.build_root_attr_ntf(player)
        login = game_protocol.build_login_response(uid=uid)
        hotfix = build_recruit_hotfix_ntf()
        replies = [
            Reply(ROOT_ATTR_NTF, ntf, ntf=True, note="RootAttrNtf"),
            # Round 57（D8 根因修复）：官方登录 682 首条为 MilestoneNtf（milestoneId=14
            # +16 条 timeLine + state=1 + 44 条 heroInitLevel）。客户端
            # PlayerBaseInfoMgr.OnMilestoneNtf 用它初始化
            # mgr.playerBaseInfo.milestoneInfo；缺这条消息时“奖池预览”
            # OnClickRewardBtn 读 mgr.playerBaseInfo.milestoneInfo.milestoneId 报 nil。
            Reply(
                player_data.MILESTONE_NTF_ID,
                player_data.build_milestone_ntf(),
                ntf=True,
                note="MilestoneNtf(id=14, timeline=16, state=1, heroInitLevel=44)",
            ),
            # Round 95（F5 跑马灯/系统公告）：登录后推 MarqueeNtf(551)，confId=MT_GM(1)+simpleText
            # → 客户端 MarqueeDataCenter.OnMarqueeNtf 入队并展示跑马灯；前置条件 featureUnlock 已补
            # NFUE_NoticeMarquee(197)。
            Reply(
                player_data.MARQUEE_NTF_ID,
                player_data.build_marquee_ntf(),
                ntf=True,
                note="MarqueeNtf(GM marquee, simpleText welcome, repeat=3, interval=6s)",
            ),
            Reply(LOGIN_S2C, login),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, proto.vint(1, 1), tab=0),
                ntf=True,
                note="SyncMailListNtf(unread=%d)"
                % sum(1 for m in (player.mails or []) if not m.get("read")),
            ),
        ]
        if hotfix is not None:
            replies.append(
                Reply(
                    HOTFIX_NTF,
                    hotfix,
                    ntf=True,
                    note="ActivityConfigureUpdateNtf(hotfix %s)" % HOTFIX_RECRUIT_POOL_FILE,
                )
            )
        return replies

    # ---- post-login session initialisation ---------------------------------
    if t == HEARTBEAT_C2S:
        replies = [Reply(HEARTBEAT_S2C, b"")]
        now = int(time.time())
        last = int(state.extras.get("last_marquee_sec", 0) or 0)
        if state.logged_in and now - last >= player_data.MARQUEE_RESEND_SEC:
            # Round 96（F5 排查）：每 45s 重发 MarqueeNtf(551)；城市场景无显示，
            # 在 Outside/世界场景收到新公告时验证是否能展示。
            state.extras["last_marquee_sec"] = now
            replies.append(
                Reply(
                    player_data.MARQUEE_NTF_ID,
                    player_data.build_marquee_ntf(now),
                    ntf=True,
                    note="MarqueeNtf(periodic GM marquee)",
                )
            )
        return replies

    if t == UPDATE_PLAYER_VIEW_C2S:
        # The client sends UpdatePlayerView whenever its world viewport
        # changes, including the first frames after switching to OutsideScene.
        # `OutsideMapNet` only registers its WorldEntityNtf handler there, so
        # this is the first safe moment to push the world entity list.
        replies = [Reply(UPDATE_PLAYER_VIEW_S2C, b"", note="UpdatePlayerView")]
        if state.player is not None:
            now_ms = int(time.time() * 1000)
            last = int(state.extras.get("last_world_entity_push_ms", 0) or 0)
            if now_ms - last >= 2000:
                state.extras["last_world_entity_push_ms"] = now_ms
                entities = hero_hunt.alive_world_entities(
                    state.player, hero_hunt.default_store().get(state.uid)
                )
                replies.append(
                    Reply(
                        world.WORLD_ENTITY_NTF,
                        world.build_world_entity_ntf(state.player, entities),
                        ntf=True,
                        note="WorldEntityNtf(full=%d,viewLayer=1)"
                        % len(entities),
                        tag=world.WORLD_FULL_ENTITY_TAG,
                    )
                )
                # WorldEntityNtf only carries the entity data; the map renders
                # entities listed by InViewEntityListNtf (OnInViewEntityListNtf
                # -> DiffnViewEntityList).  Push both, entity first.
                replies.append(
                    Reply(
                        world.IN_VIEW_ENTITY_LIST_NTF,
                        world.build_in_view_entity_list_ntf(
                            [entity_id for entity_id, _entity in entities]
                        ),
                        ntf=True,
                        note="InViewEntityListNtf(%d)" % len(entities),
                    )
                )
                # FogMapGetNtf: reveal the big-world fog so the map/terrain and
                # entities are visible (the client never asks for fog itself in
                # this local session; the real server pushes it on world entry).
                replies.append(
                    Reply(
                        world.FOG_MAP_GET_NTF,
                        world.build_fog_map_ntf(),
                        ntf=True,
                        note="FogMapGetNtf(fullOpen)",
                    )
                )
        return replies

    # ---- wild monster hunt (打野): entity detail / forecast / attack march ----
    if t == 1182:  # ChangeEntityAction_C2S: {3: entityAction{1:actionType,2:target{1:entityId}}, 6: entityList[{2:presetTeamId}], 8: clientReportExtraMsg}
        # 实机捕获（Round 51）：打怪确认出征后客户端实际发送的是 1182（不是 982）：
        #   body 320210011a0a080212060880f69bf3213800420c... →
        #   {6:[{2:presetTeamId=1}], 3:{1:2(EA_FightEntity), 2:{1:targetEntityId}}, 7:0, 8:"v1:0;0;..."}
        # 之前无 1182 处理 → 回空 1183 → 客户端不再发 982/不结算。这里按真实协议回
        # ChangeEntityAction_S2C.resultList[{1:entityId, 2:presetTeamId, 3:ret=0}]。
        fields = proto.as_dict(body)
        action = proto.as_dict(proto.first_bytes(fields, 3) or b"")
        target = proto.as_dict(proto.first_bytes(action, 2) or b"")
        target_id = proto.first_varint(target, 1, 0)
        team_id = 0
        for raw_item in fields.get(6, []):
            if isinstance(raw_item, (bytes, bytearray)):
                item = proto.as_dict(bytes(raw_item))
                team_id = proto.first_varint(item, 2, 0) or proto.first_varint(item, 1, 0) or team_id
        player = _ensure_player(state)
        action_type = proto.first_varint(action, 1, 0)
        log.info(
            "ChangeEntityAction actionType=%d target=%d presetTeam=%d player=%d",
            action_type,
            target_id,
            team_id,
            player.uid,
        )
        # Round 77（G4）：撤回/回城 —— 客户端“回城/撤回”按钮经 1182 ChangeEntityAction 发送
        # actionType=EA_Return(7)（EA_Retreat=5 同义），entityList[{1:entityId=marchId,
        # 2:presetTeamId}]。取消该 pending march（不结算/不杀怪/不发奖励）→ 1183[resultList]
        # + 994 deleteInfo(marchId) + 1415 列表 + 552（marchInfo/armies 清空）。
        # 注：当前为瞬间回城（部队实体删除、回城行军动画未做）。
        if action_type in (7, 5):
            eids: list[int] = []
            for raw_item in fields.get(6, []):
                if isinstance(raw_item, (bytes, bytearray)):
                    item = proto.as_dict(bytes(raw_item))
                    eid = proto.first_varint(item, 1, 0)
                    if eid:
                        eids.append(eid)
            cancelled = hero_hunt.cancel_marches(player, state.uid, eids)
            mids = [int(m.get("marchId", 0) or 0) for m in cancelled]
            if cancelled:
                log.info(
                    "HeroMarch RECALL(1182) actionType=%d entities=%s cancelled=%s",
                    action_type,
                    eids,
                    mids,
                )
                replies = []
                for m in cancelled:
                    mid = int(m.get("marchId", 0) or 0)
                    res = (
                        proto.vint(1, mid)
                        + proto.vint(2, int(m.get("presetTeamId", team_id or 1) or 1))
                        + proto.vint(3, 0)
                    )
                    replies.append(
                        Reply(
                            1183,
                            proto.message(4, res),
                            note="change-entity-action+recall march %d" % mid,
                        )
                    )
                replies.append(
                    Reply(
                        world.WORLD_ENTITY_NTF,
                        hero_hunt.build_world_entity_delete_ntf(mids, hero_hunt.MOCR_DEFAULT),
                        ntf=True,
                        note="WorldEntityNtf(delete recalled march %s)" % mids,
                    )
                )
                hunt_state = hero_hunt.default_store().get(state.uid)
                entities = list(hero_hunt.alive_world_entities(player, hunt_state))
                replies.append(
                    Reply(
                        world.IN_VIEW_ENTITY_LIST_NTF,
                        world.build_in_view_entity_list_ntf([eid for eid, _e in entities]),
                        ntf=True,
                        note="InViewEntityListNtf(recall)",
                    )
                )
                replies.append(
                    Reply(
                        ROOT_ATTR_NTF,
                        player_data.build_root_attr_ntf(player),
                        ntf=True,
                        note="RootAttrNtf(march cancelled)",
                    )
                )
                return replies
            log.info("HeroMarch RECALL(1182) no pending march for entities=%s", eids)
            eid0 = eids[0] if eids else 0
            res = proto.vint(1, eid0) + proto.vint(2, int(team_id or 1)) + proto.vint(3, 0)
            return [Reply(1183, proto.message(4, res), note="change-entity-action+recall-noop")]
        # Round 53：1182 是本客户端“出征/攻怪”的最终提交（不再发 982）。把 1182 的
        # target.entityId + presetTeamId 转成等价 CreateMarch2 请求，复用
        # hero_hunt.resolve_hunt 做真实结算，并推送 1028 奖励 / 994 删除+1415 列表 /
        # 552（英雄经验、等级、道具、铜币）。1183.resultList.entityId 填本次行军的
        # march id（玩家部队实体），不是怪物目标 id。
        outcome = None
        notes = []
        march_entry = None
        result_entity = target_id
        energy_spent = 0
        if action_type == hero_hunt.ACTION_FIGHT_ENTITY and target_id:
            try:
                # Round 123（G8）：打野消耗体力（自建规则 cost=ceil(level/2)：Lv15→8、Lv30→15，
                # 与实机打野面板「攻击/体力」显示一致）；体力不足 → 不发兵、1183 ret=1 拒绝。
                spawn_energy = hero_hunt.find_monster(int(target_id))
                energy_cost = (
                    hero_hunt.monster_energy_cost(spawn_energy[1]) if spawn_energy else 0
                )
                if energy_cost:
                    ok_energy, energy_left = player_data.spend_lord_energy(player, energy_cost)
                    if not ok_energy:
                        log.info(
                            "HeroHunt INSUFFICIENT_ENERGY(1182) target=%d cost=%d energy=%d",
                            target_id,
                            energy_cost,
                            energy_left,
                        )
                        return [
                            Reply(
                                1183,
                                proto.message(
                                    4,
                                    proto.vint(1, int(target_id))
                                    + proto.vint(2, int(team_id or 1))
                                    + proto.vint(3, 1),
                                ),
                                note="change-entity-action+insufficient-energy",
                            )
                        ]
                    energy_spent = energy_cost
                    log.info(
                        "HeroHunt ENERGY spend=%d left=%d target=%d conf=%d",
                        energy_cost,
                        energy_left,
                        target_id,
                        spawn_energy[1],
                    )
                heroes, soldier_num = hero_hunt._team_for_forecast(player, team_id or 1)
                soldier_id = 101001003
                try:
                    soldier_id = int((player.soldier_counts[0] or {}).get("id", 0) or 0) or 101001003
                except Exception:
                    pass
                synth = bytearray()
                synth += proto.vint(1, 1)  # sceneId
                synth += proto.vint(2, world.player_city_entity_id(player))  # srcCityId
                synth += proto.message(
                    4, proto.vint(1, soldier_id) + proto.vint(2, max(1, int(soldier_num or 1500)))
                )
                if heroes:
                    synth += proto.vint(5, int(heroes[0]))
                    if len(heroes) > 1:
                        synth += proto.packed_varints(6, [int(h) for h in heroes[1:]])
                act = proto.vint(1, hero_hunt.ACTION_FIGHT_ENTITY) + proto.message(
                    2, proto.vint(1, int(target_id))
                )
                synth += proto.message(8, act)
                synth += proto.vint(9, int(team_id or 1))
                # Round 68（G4）：真实行军——登记 pending march（此时不结算/不杀怪），
                # 由 tick 在 arriveAt 到达时刻结算并推送 1028/994/1415/552。
                march_entry = hero_hunt.start_attack_march(player, state.uid, bytes(synth))
                if march_entry is None:
                    # 目标已死/无英雄等：回退即时结算以产生正确的错误应答（无奖励推送）
                    outcome, notes = hero_hunt.handle_create_march2(
                        player, None, state.uid, bytes(synth)
                    )
                if march_entry is None and energy_spent:
                    # 出征未成立（目标已死/无可用英雄等）→ 退回体力
                    player_data.add_lord_energy(player, energy_spent)
                    log.info(
                        "HeroHunt ENERGY refund=%d (march not started, target=%d)",
                        energy_spent,
                        target_id,
                    )
                    energy_spent = 0
            except Exception as exc:  # pragma: no cover - 防御性
                log.warning("ChangeEntityAction hunt resolve failed: %s", exc)
                outcome, notes = None, []
        if march_entry is not None:
            result_entity = int(march_entry["marchId"])
            log.info(
                "HeroMarch START(1182) march=%d target=%d conf=%d cost=%ds arriveAt=%d "
                "heroes=%s power=%d",
                result_entity,
                march_entry["targetEntity"],
                march_entry["confId"],
                march_entry["costTime"],
                march_entry["arriveAt"],
                march_entry["heroIds"],
                march_entry["teamPower"],
            )
            action_res = (
                proto.vint(1, int(result_entity))
                + proto.vint(2, int(team_id))
                + proto.vint(3, 0)
            )
            replies = [
                Reply(
                    1183,
                    proto.message(4, action_res),
                    note="change-entity-action+march-started(in %ds)"
                    % int(march_entry["costTime"]),
                )
            ]
            # Round 76（G4）：把新行军写入 userAttr.marchInfo(48) 并推 552，
            # 让客户端行军/部队列表认识 entityId=marchId（否则点选部队报
            # “Cant find army” 且不弹行军面板，撤回/回城按钮不可达）。
            try:
                replies.append(
                    Reply(
                        ROOT_ATTR_NTF,
                        player_data.build_root_attr_ntf(player),
                        ntf=True,
                        note="RootAttrNtf(marchInfo +march %d)" % int(result_entity),
                    )
                )
            except Exception:
                log.exception("marchInfo RootAttrNtf push failed")
            # Round 70（G4 客户端可见行军试验）：随 1183 推送 WET_Army(4) 部队实体
            # （entityId=marchId，army 组件含 moveAttr 起止点/路径/startTick/endTick + position），
            # 并把 marchId 加入 InViewEntityListNtf；到达时由 tick 删除该实体。
            # 官方 WET_Army 完整样本缺失，字段为自建近似；可用 CFDG_MARCH_ENTITY=0 关闭。
            import os as _os

            if str(_os.environ.get("CFDG_MARCH_ENTITY", "1") or "1").strip() not in ("0",):
                try:
                    hunt_state = hero_hunt.default_store().get(state.uid)
                    entities = list(hero_hunt.alive_world_entities(player, hunt_state))
                    army_entity = world.build_march_world_entity(player, march_entry)
                    entities.append((int(result_entity), army_entity))
                    replies.append(
                        Reply(
                            world.WORLD_ENTITY_NTF,
                            world.build_world_entity_ntf(player, entities),
                            ntf=True,
                            tag=world.WORLD_FULL_ENTITY_TAG,
                            note="WorldEntityNtf(full=%d + march %d)"
                            % (len(entities), int(result_entity)),
                        )
                    )
                    replies.append(
                        Reply(
                            world.IN_VIEW_ENTITY_LIST_NTF,
                            world.build_in_view_entity_list_ntf([eid for eid, _e in entities]),
                            ntf=True,
                            note="InViewEntityListNtf(%d + march %d)"
                            % (len(entities), int(result_entity)),
                        )
                    )
                    log.info(
                        "HeroMarch ENTITY push march=%d WET_Army armyState=MS_Moving path=(%d,%d)->(%d,%d) team=%d",
                        int(result_entity),
                        int(march_entry.get("srcX", 0)),
                        int(march_entry.get("srcY", 0)),
                        int(march_entry.get("targetX", 0)),
                        int(march_entry.get("targetY", 0)),
                        int(march_entry.get("presetTeamId", 1) or 1),
                    )
                except Exception:
                    log.exception("march entity push failed; continue without army entity")
            return replies
        if outcome is not None:
            state.store.save(player)
            if outcome.ok and outcome.march_id:
                result_entity = int(outcome.march_id)
            if outcome.ok and outcome.won:
                log.info(
                    "HeroHunt WIN(1182) entity=%d conf=%d Lv%d teamPower=%d/%d heroes=%s exp=%d "
                    "heroResults=%s items=%s firstKill=%s copper=%d march=%d",
                    outcome.entity_id,
                    outcome.conf_id,
                    outcome.monster_level,
                    outcome.team_power,
                    outcome.monster_power,
                    outcome.hero_ids,
                    outcome.hero_exp,
                    outcome.hero_results,
                    outcome.items,
                    outcome.first_kill,
                    outcome.copper,
                    outcome.march_id,
                )
            elif outcome.ok:
                log.info(
                    "HeroHunt LOSE(1182) entity=%d conf=%d teamPower=%d/%d heroes=%s",
                    outcome.entity_id,
                    outcome.conf_id,
                    outcome.team_power,
                    outcome.monster_power,
                    outcome.hero_ids,
                )
            else:
                log.info("HeroHunt rejected(1182) entity=%d: %s", outcome.entity_id, outcome.error)
        action_res = proto.vint(1, int(result_entity)) + proto.vint(2, int(team_id)) + proto.vint(3, 0)
        replies = [Reply(1183, proto.message(4, action_res), note="change-entity-action+resolved")]
        if outcome is not None and outcome.ok and outcome.won:
            replies += [
                Reply(n.msg_type, n.body, ntf=True, tag=n.tag, note=n.note) for n in notes
            ]
        return replies

    if t == hero_hunt.SEARCH_MAP_ENTITY_C2S:  # 1042 -> 1043: hunt search panel "搜索"
        player = _ensure_player(state)
        resp = hero_hunt.handle_search_map_entity(player, state.uid, body)
        if resp is not None:
            return [
                Reply(
                    hero_hunt.SEARCH_MAP_ENTITY_S2C,
                    resp,
                    note="search-map-entity(monster recommend)",
                )
            ]

    if t == hero_hunt.GET_WORLD_ENTITY_DETAIL_C2S:  # 990 -> 991
        player = _ensure_player(state)
        detail = hero_hunt.handle_get_world_entity_detail(player, state.uid, body)
        if detail is not None:
            return [Reply(hero_hunt.GET_WORLD_ENTITY_DETAIL_S2C, detail, note="monster-detail")]
        # non-monster entity: fall through to the generic empty 991 reply

    if t == hero_hunt.FORECAST_MARCH_C2S:  # 1326 -> 1327
        player = _ensure_player(state)
        forecast = hero_hunt.handle_forecast_march(player, state.uid, body)
        if forecast is not None:
            return [Reply(hero_hunt.FORECAST_MARCH_S2C, forecast, note="forecast-monster")]
        # non-monster target: fall through to the generic empty 1327 reply

    if t == hero_hunt.CREATE_MARCH2_C2S:  # 982 -> 983: attack a wild monster
        player = _ensure_player(state)
        # Round 123（G8）：982 打野同样消耗体力（成功才扣；未成立/被拒退款）
        energy_spent_982 = 0
        try:
            _req982 = hero_hunt.parse_create_march2(body)
            _spawn982 = (
                hero_hunt.resolve_target(_req982) if hero_hunt.is_attack_request(_req982) else None
            )
        except Exception:
            _spawn982 = None
        if _spawn982 is not None:
            _cost982 = hero_hunt.monster_energy_cost(_spawn982[1])
            _ok982, _left982 = player_data.spend_lord_energy(player, _cost982)
            if not _ok982:
                log.info(
                    "HeroHunt INSUFFICIENT_ENERGY(982) target=%d cost=%d energy=%d",
                    _spawn982[0],
                    _cost982,
                    _left982,
                )
                return [
                    Reply(
                        hero_hunt.CREATE_MARCH2_S2C,
                        b"",
                        note="INSUFFICIENT_ENERGY",
                        error_code=1,
                        error_msg="INSUFFICIENT_ENERGY",
                    )
                ]
            energy_spent_982 = _cost982
            log.info(
                "HeroHunt ENERGY(982) spend=%d left=%d target=%d conf=%d",
                _cost982,
                _left982,
                _spawn982[0],
                _spawn982[1],
            )
        outcome, notes = hero_hunt.handle_create_march2(player, None, state.uid, body)
        if energy_spent_982 and (outcome is None or not outcome.ok):
            player_data.add_lord_energy(player, energy_spent_982)
            log.info("HeroHunt ENERGY(982) refund=%d (attack not accepted)", energy_spent_982)
            energy_spent_982 = 0
        if outcome is not None:
            if not outcome.ok:
                log.info(
                    "HeroHunt rejected entity=%d conf=%d: %s",
                    outcome.entity_id,
                    outcome.conf_id,
                    outcome.error,
                )
                return [
                    Reply(
                        hero_hunt.CREATE_MARCH2_S2C,
                        b"",
                        note=outcome.error,
                        error_code=1,
                        error_msg=outcome.error,
                    )
                ]
            state.store.save(player)
            if outcome.won:
                log.info(
                    "HeroHunt WIN entity=%d conf=%d Lv%d teamPower=%d/%d heroes=%s exp=%d "
                    "heroResults=%s items=%s firstKill=%s firstItems=%s copper=%d march=%d",
                    outcome.entity_id,
                    outcome.conf_id,
                    outcome.monster_level,
                    outcome.team_power,
                    outcome.monster_power,
                    outcome.hero_ids,
                    outcome.hero_exp,
                    outcome.hero_results,
                    outcome.items,
                    outcome.first_kill,
                    outcome.first_kill_items,
                    outcome.copper,
                    outcome.march_id,
                )
                return [
                    Reply(
                        hero_hunt.CREATE_MARCH2_S2C,
                        hero_hunt.build_create_march2_ack(outcome.march_id),
                        note="hero-hunt-march(win)",
                    )
                ] + [
                    Reply(n.msg_type, n.body, ntf=True, tag=n.tag, note=n.note)
                    for n in notes
                ]
            log.info(
                "HeroHunt LOSE entity=%d conf=%d teamPower=%d/%d heroes=%s march=%d",
                outcome.entity_id,
                outcome.conf_id,
                outcome.team_power,
                outcome.monster_power,
                outcome.hero_ids,
                outcome.march_id,
            )
            return [
                Reply(
                    hero_hunt.CREATE_MARCH2_S2C,
                    hero_hunt.build_create_march2_ack(outcome.march_id),
                    note="hero-hunt-march(lose)",
                ),
                Reply(
                    ROOT_ATTR_NTF,
                    player_data.build_root_attr_ntf(player),
                    ntf=True,
                    note="RootAttrNtf",
                ),
            ]
        # not a monster attack: fall through to the generic empty 983 reply

    if t == CHAT_STATE_SYNC_C2S:
        return [Reply(CHAT_STATE_SYNC_S2C, b"", note="empty")]

    if t == JOIN_CHAT_GROUP_C2S:
        return [Reply(JOIN_CHAT_GROUP_S2C, build_chat_group_echo(body))]

    if t == GET_TAIL_MESSAGES_C2S:
        return [Reply(GET_TAIL_MESSAGES_S2C, build_chat_group_echo(body))]

    if t == GET_STATE_CITY_BORN_INFO_C2S:
        return [Reply(GET_STATE_CITY_BORN_INFO_S2C, build_state_born_info())]

    if t == GET_BORN_POINT_SIMULATE_C2S:
        state_id = state.born_state_id or 1
        return [Reply(GET_BORN_POINT_SIMULATE_S2C, build_born_point_simulate_response(state_id))]

    if t == SELECT_WORLD_CITY_BORN_STATE_C2S:
        fields = proto.as_dict(body)
        state_id = proto.first_varint(fields, 1, 1) or 1
        state.born_state_id = state_id
        state.city_position = {"state": state_id}
        log.info("SelectWorldCityBornState stateId=%d", state_id)
        return [
            Reply(
                SELECT_WORLD_CITY_BORN_STATE_S2C,
                build_select_born_state_response(state_id),
                note=f"stateId={state_id}",
            )
        ]

    if t == REPORT_SCENE_ORIENTATION_C2S:
        return [Reply(REPORT_SCENE_ORIENTATION_S2C, b"")]

    if t == CLIENT_PERFORMANCE_C2S:
        return [Reply(CLIENT_PERFORMANCE_S2C, b"")]

    if t == REPORT_NET_CONN_QUALITY_C2S:
        return [Reply(REPORT_NET_CONN_QUALITY_S2C, b"")]

    if t == NEWBIE_CLIENT_FLOW_C2S:
        return [Reply(NEWBIE_CLIENT_FLOW_S2C, body, note="echo")]

    if t == CHECK_WHITE_LIST_C2S:
        req = proto.as_dict(body)
        openid = (proto.first_bytes(req, 1) or b"").decode("utf-8", "replace") or state.openid
        return [Reply(CHECK_WHITE_LIST_S2C, build_check_whitelist_response(openid))]

    if t == SYNC_ACTIVITY_CONFIG_C2S:
        # anyUpdated=false: no optional activity bundles available locally.
        return [Reply(SYNC_ACTIVITY_CONFIG_S2C, b"", note="anyUpdated=false")]

    if t == CLIENT_LOG_REPORT_C2S:
        return [Reply(CLIENT_LOG_REPORT_S2C, b"")]

    # ---- inner-city actions -------------------------------------------------
    if t == CITY_UPGRADE_BUILDING_C2S:
        fields = proto.as_dict(body)
        building_id = proto.first_varint(fields, 1, 0)
        one_click = bool(proto.first_varint(fields, 2, 0))
        cost_money = proto.first_varint(fields, 3, 0)
        player = _ensure_player(state)
        if one_click and cost_money > 0:
            silver_key = str(player_data.COIN_SILVER)
            silver = int(player.coins.get(silver_key, 0))
            if silver < cost_money:
                log.info(
                    "CityUpgradeBuilding rejected id=%d: not enough 帝国币 (%d < %d)",
                    building_id,
                    silver,
                    cost_money,
                )
                return [
                    Reply(
                        CITY_UPGRADE_BUILDING_S2C,
                        b"",
                        note="COIN_NOT_ENOUGH",
                        error_code=1,
                        error_msg="COIN_NOT_ENOUGH",
                    )
                ]
        if one_click:
            ok, err, cost = player_data.upgrade_building(player, building_id)
            if not ok:
                log.info("CityUpgradeBuilding rejected id=%d: %s", building_id, err)
                return [Reply(CITY_UPGRADE_BUILDING_S2C, b"", note=err, error_code=1, error_msg=err)]
            if cost_money > 0:
                silver_key = str(player_data.COIN_SILVER)
                player.coins[silver_key] = int(player.coins.get(silver_key, 0)) - cost_money
            state.store.save(player)
            level = next(
                (int(b.get("level", 0)) for b in player.buildings if int(b.get("id", 0)) == building_id),
                0,
            )
            log.info(
                "CityUpgradeBuilding(instant) id=%d -> level %d, coin=%d, cost=%s, resources=%s",
                building_id,
                level,
                cost_money,
                cost,
                {k: int(v.get("stock", 0)) for k, v in player.resources.items()},
            )
            return [
                Reply(CITY_UPGRADE_BUILDING_S2C, b"", note=f"level={level}"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        # Normal (scheduled) upgrade: occupy a free build queue slot.
        ok, err, cost, event = player_data.start_building_upgrade(player, building_id)
        ready_mode = False
        if not ok and err == "BUILD_QUEUE_FULL":
            # 更新记录：建筑可预约升级（队列满时进入 cityEventBuildingReady，各 5 个）。
            ok, err, cost, event = player_data.enqueue_ready_upgrade(player, building_id)
            ready_mode = ok
        if not ok:
            log.info("CityUpgradeBuilding(queue) rejected id=%d: %s", building_id, err)
            return [Reply(CITY_UPGRADE_BUILDING_S2C, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        if ready_mode:
            log.info(
                "CityUpgradeBuilding(ready-queue) id=%d ready_id=%s target=%s cost=%s",
                building_id,
                event.get("id"),
                event.get("target_level"),
                cost,
            )
            return [
                Reply(CITY_UPGRADE_BUILDING_S2C, b"", note=f"ready={event['id']}"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        log.info(
            "CityUpgradeBuilding(queue) id=%d queued=%s end=%s cost=%s",
            building_id,
            event["queue_id"],
            event["end_ms"],
            cost,
        )
        return [
            Reply(CITY_UPGRADE_BUILDING_S2C, b"", note=f"queued={event['queue_id']}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == CITY_EVENT_FINISH_C2S:
        fields = proto.as_dict(body)
        queue_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        target = next((e for e in player.build_queue if int(e.get("queue_id", 0)) == queue_id), None)
        if target is None:
            research = next((e for e in player.castle_tech_queue if int(e.get("id", 0)) == queue_id), None)
            if research is not None:
                research["end_ms"] = int(time.time() * 1000) - 1
                done = player_data.advance_castle_tech(player)
                state.store.save(player)
                log.info(
                    "CityEventFinish(castle-tech) queue=%d completed=%s",
                    queue_id,
                    [(e.get("tech_id"), e.get("level")) for e in done],
                )
                return [
                    Reply(CITY_EVENT_FINISH_S2C, b"", note="finished-research"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            cready = next((e for e in player.castle_tech_ready if int(e.get("id", 0)) == queue_id), None)
            if cready is not None:
                log.info(
                    "CityEventFinish(castle-tech-ready) id=%d tech=%s still queued; acked",
                    queue_id,
                    cready.get("tech_id"),
                )
                return [
                    Reply(CITY_EVENT_FINISH_S2C, b"", note="ready-queued-research"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            training = next((e for e in player.soldier_train_queue if int(e.get("id", 0)) == queue_id), None)
            if training is not None:
                now = int(time.time() * 1000)
                single = max(1, int(training.get("single_ms", 1)))
                remaining = max(
                    0, int(training.get("soldier_num", 0)) - int(training.get("gather_num", 0))
                )
                training["last_gather_ms"] = now - remaining * single
                progressed = player_data.advance_soldier_training(player, now)
                state.store.save(player)
                log.info("CityEventFinish(training) queue=%d progressed=%s", queue_id, progressed)
                return [
                    Reply(CITY_EVENT_FINISH_S2C, b"", note="finished-training"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            if queue_id in (5, 6, 7, 8):
                # The training queue already completed on the 1s tick / gather; ack
                # idempotently instead of surfacing QUEUE_NOT_FOUND.
                log.info("CityEventFinish(training-idle) queue=%d acked", queue_id)
                return [
                    Reply(CITY_EVENT_FINISH_S2C, b"", note="finished-training-idle"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            # The client's building-status tick may ask to "finish" an appointment
            # slot (cityQueue type CQT_BuildingReady, id == ready entry id) that is
            # still waiting for a free build slot.  It is already queued: ack
            # idempotently instead of surfacing QUEUE_NOT_FOUND (which pops
            # "protoId: 145 errorCode: 1" and repeats every tick).
            ready = next((e for e in player.ready_queue if int(e.get("id", 0)) == queue_id), None)
            if ready is not None:
                log.info(
                    "CityEventFinish ready=%d building=%d still queued (no free slot); acked",
                    queue_id,
                    int(ready.get("building_id", 0)),
                )
                return [
                    Reply(CITY_EVENT_FINISH_S2C, b"", note="ready-queued"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            return [Reply(CITY_EVENT_FINISH_S2C, b"", note="QUEUE_NOT_FOUND", error_code=1, error_msg="QUEUE_NOT_FOUND")]
        target["end_ms"] = int(time.time() * 1000) - 1
        done = player_data.finish_due_queues(player)
        state.store.save(player)
        log.info("CityEventFinish queue=%d completed=%s", queue_id, [e["building_id"] for e in done])
        return [
            Reply(CITY_EVENT_FINISH_S2C, b"", note="finished"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == CITY_EVENT_SPEED_UP_C2S:
        fields = proto.as_dict(body)
        queue_id = proto.first_varint(fields, 1, 0)
        speed_up_type = proto.first_varint(fields, 2, 0)
        speed_sec = proto.first_varint(fields, 3, 0)
        money = proto.first_varint(fields, 4, 0)
        player = _ensure_player(state)
        target = next((e for e in player.build_queue if int(e.get("queue_id", 0)) == queue_id), None)
        if target is None:
            research = next((e for e in player.castle_tech_queue if int(e.get("id", 0)) == queue_id), None)
            if research is not None:
                if speed_up_type == 2 and speed_sec <= 0 and money > 0:
                    # ESUT_DIAMOND "立刻升级": the client sends speedUpSec=0 plus
                    # the copper price (money=18 帝国币, CT_Copper=2) and expects
                    # the server to finish the research immediately.
                    if not player_data._spend_copper(player, money):
                        return [
                            Reply(
                                CITY_EVENT_SPEED_UP_S2C,
                                b"",
                                note="COIN_NOT_ENOUGH",
                                error_code=1,
                                error_msg="COIN_NOT_ENOUGH",
                            )
                        ]
                    research["end_ms"] = int(time.time() * 1000) - 1
                    research["coin_cost"] = money
                else:
                    research["speed_up_ms"] = int(research.get("speed_up_ms", 0)) + max(0, speed_sec) * 1000
                done = player_data.advance_castle_tech(player)
                state.store.save(player)
                log.info(
                    "CityEventSpeedUp(castle-tech) queue=%d type=%d sec=%d money=%d completed=%s",
                    queue_id,
                    speed_up_type,
                    speed_sec,
                    money,
                    [(e.get("tech_id"), e.get("level")) for e in done],
                )
                return [
                    Reply(CITY_EVENT_SPEED_UP_S2C, b"", note="sped_up-research"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            if speed_up_type == 2 and money > 0:
                # Idle "立刻升级" sends a probe 454 (queueID=18, ESUT_DIAMOND,
                # money=18) before ResearchTech(202, isOneClickFinish=1).  Ack it
                # instead of surfacing QUEUE_NOT_FOUND, which would pop
                # "protoId: 454 errorCode: 1" on the client.
                log.info("CityEventSpeedUp probe for idle queue=%d money=%d acked", queue_id, money)
                return [
                    Reply(CITY_EVENT_SPEED_UP_S2C, b"", note="noop-idle-instant"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            training = next((e for e in player.soldier_train_queue if int(e.get("id", 0)) == queue_id), None)
            if training is not None:
                # Soldier-training speed-up (usually ESUT_ITEM with speedUpSec):
                # shift the per-soldier gather clock earlier by the speed-up time
                # and gather everything that becomes due.
                now = int(time.time() * 1000)
                add_ms = max(0, speed_sec) * 1000
                training["speed_up_ms"] = int(training.get("speed_up_ms", 0)) + add_ms
                training["last_gather_ms"] = int(training.get("last_gather_ms", now)) - add_ms
                progressed = player_data.advance_soldier_training(player, now)
                state.store.save(player)
                log.info(
                    "CityEventSpeedUp(training) queue=%d type=%d sec=%d progressed=%s",
                    queue_id,
                    speed_up_type,
                    speed_sec,
                    progressed,
                )
                return [
                    Reply(CITY_EVENT_SPEED_UP_S2C, b"", note="sped_up-training"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            return [Reply(CITY_EVENT_SPEED_UP_S2C, b"", note="QUEUE_NOT_FOUND", error_code=1, error_msg="QUEUE_NOT_FOUND")]
        target["speed_up_ms"] = int(target.get("speed_up_ms", 0)) + max(0, speed_sec) * 1000
        done = player_data.finish_due_queues(player)
        state.store.save(player)
        log.info("CityEventSpeedUp queue=%d sec=%d completed=%s", queue_id, speed_sec, [e["building_id"] for e in done])
        return [
            Reply(CITY_EVENT_SPEED_UP_S2C, b"", note="sped_up"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == CITY_EVENT_CANCEL_C2S:
        fields = proto.as_dict(body)
        queue_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        target = next((e for e in player.build_queue if int(e.get("queue_id", 0)) == queue_id), None)
        if target is not None:
            player.build_queue = [e for e in player.build_queue if e is not target]
            # Cancelling a running upgrade refunds the resources paid at enqueue
            # time (clamped to the warehouse cap), matching the ready-queue cancel.
            refund = {int(k): int(v) for k, v in (target.get("cost") or {}).items()}
            player_data._refund_resources(player, refund)
            promoted = player_data.promote_ready_queue(player)
            state.store.save(player)
            log.info(
                "CityEventCancel queue=%d building=%d refund=%s promoted=%s",
                queue_id,
                target.get("building_id"),
                refund,
                [(e.get("queue_id"), e.get("building_id")) for e in promoted],
            )
            return [
                Reply(CITY_EVENT_CANCEL_S2C, b"", note="cancelled"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        training = next((e for e in player.soldier_train_queue if int(e.get("id", 0)) == queue_id), None)
        if training is not None:
            entry, refund = player_data.cancel_soldier_training(player, queue_id)
            state.store.save(player)
            log.info(
                "CityEventCancel(training) id=%d soldier=%d gathered=%d/%d refund=%s",
                queue_id,
                int((entry or {}).get("soldier_id", 0)),
                int((entry or {}).get("gather_num", 0)),
                int((entry or {}).get("soldier_num", 0)),
                refund,
            )
            return [
                Reply(CITY_EVENT_CANCEL_S2C, b"", note="cancelled-training"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        research = next((e for e in player.castle_tech_queue if int(e.get("id", 0)) == queue_id), None)
        if research is not None:
            entry, refund = player_data.cancel_castle_tech(player, queue_id)
            promoted = player_data.promote_castle_tech_ready(player)
            state.store.save(player)
            log.info(
                "CityEventCancel(castle-tech) id=%d tech=%s refund=%s promoted=%s",
                queue_id,
                (entry or {}).get("tech_id"),
                refund,
                [(e.get("tech_id"), e.get("level"), e.get("from_ready_id")) for e in promoted],
            )
            return [
                Reply(CITY_EVENT_CANCEL_S2C, b"", note="cancelled-research"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        cready = next((e for e in player.castle_tech_ready if int(e.get("id", 0)) == queue_id), None)
        if cready is not None:
            entry, refund = player_data.cancel_castle_tech_ready(player, queue_id)
            state.store.save(player)
            log.info(
                "CityEventCancel(castle-ready) id=%d tech=%s level=%s refund=%s",
                queue_id,
                (entry or {}).get("tech_id"),
                (entry or {}).get("level"),
                refund,
            )
            return [
                Reply(CITY_EVENT_CANCEL_S2C, b"", note="cancelled-research-ready"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        ready = next((e for e in player.ready_queue if int(e.get("id", 0)) == queue_id), None)
        if ready is None:
            return [Reply(CITY_EVENT_CANCEL_S2C, b"", note="QUEUE_NOT_FOUND", error_code=1, error_msg="QUEUE_NOT_FOUND")]
        player.ready_queue = [e for e in player.ready_queue if e is not ready]
        refund = {int(k): int(v) for k, v in (ready.get("cost") or {}).items()}
        player_data._refund_resources(player, refund)
        state.store.save(player)
        log.info("CityEventCancel(ready) id=%d building=%d refund=%s", queue_id, ready.get("building_id"), refund)
        return [
            Reply(CITY_EVENT_CANCEL_S2C, b"", note="cancelled-ready"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- soldier training (M3) ---------------------------------------------
    if t == 155:  # SoldierTraining_C2S: {1:id=soldierID, 2:number, 3:buildingID, 4:isOneClickFinish, 5:barrackId}
        fields = proto.as_dict(body)
        soldier_id = proto.first_varint(fields, 1, 0)
        number = proto.first_varint(fields, 2, 0)
        building_id = proto.first_varint(fields, 3, 0)
        is_one_click = proto.first_varint(fields, 4, 0)
        barrack_id = proto.first_varint(fields, 5, 0)
        player = _ensure_player(state)
        ok, err, cost, event = player_data.start_soldier_training(player, building_id, soldier_id, number)
        if not ok:
            log.info(
                "SoldierTraining rejected soldier=%d number=%d building=%d: %s",
                soldier_id,
                number,
                building_id,
                err,
            )
            return [Reply(156, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "SoldierTraining queued queue=%s building=%d soldier=%d number=%d cost=%s single_ms=%s oneclick=%s barrack=%s",
            (event or {}).get("id"),
            building_id,
            soldier_id,
            number,
            cost,
            (event or {}).get("single_ms"),
            is_one_click,
            barrack_id,
        )
        return [
            Reply(156, b"", note="training"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 619:  # GatherTrainingSoldier_C2S: {2:queueID, 3:barrackId}
        fields = proto.as_dict(body)
        queue_id = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        progressed = player_data.advance_soldier_training(player)
        state.store.save(player)
        log.info("GatherTrainingSoldier queue=%d progressed=%s", queue_id, progressed)
        return [
            Reply(620, b"", note="gathered"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- castle facility research (城堡设施, M2) ----------------------------
    if t == 202:  # ResearchTech_C2S: {1:techID, 2:buildingID, 3:isOneClickFinish, 4:useItem, 5:techType}
        fields = proto.as_dict(body)
        tech_id = proto.first_varint(fields, 1, 0)
        building_id = proto.first_varint(fields, 2, 0)
        is_one_click = bool(proto.first_varint(fields, 3, 0))
        player = _ensure_player(state)
        if player.castle_tech_queue and is_one_click:
            # "立刻升级" on a tech while another facility is researching:
            #  - a reserved tech: pay 18 帝国币 on top of the already-paid
            #    reservation cost and finish that reservation immediately;
            #  - an unreserved, non-active tech: research + finish it instantly
            #    (resources + 18 帝国币) without disturbing the active research.
            ready = next(
                (e for e in player.castle_tech_ready if int(e.get("tech_id", 0)) == tech_id), None
            )
            if ready is not None:
                coin_cost = int(player_data.CASTLE_TECH_INSTANT_COIN)
                if not player_data._spend_copper(player, coin_cost):
                    return [Reply(203, b"", note="COIN_NOT_ENOUGH", error_code=1, error_msg="COIN_NOT_ENOUGH")]
                player.castle_tech_ready = [e for e in player.castle_tech_ready if e is not ready]
                player.castle_tech[str(tech_id)] = max(
                    int(player.castle_tech.get(str(tech_id), 0)), int(ready.get("level", 0))
                )
                state.store.save(player)
                log.info(
                    "ResearchTech(ready-instant) tech=%d level=%s ready_id=%s coin=%d",
                    tech_id,
                    ready.get("level"),
                    ready.get("id"),
                    coin_cost,
                )
                return [
                    Reply(203, b"", note="instant-ready"),
                    Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
                ]
            ok, err, cost, event = player_data.start_castle_tech_research(
                player, tech_id, building_id, True, allow_while_busy=True
            )
            if not ok:
                log.info(
                    "ResearchTech(instant-busy) rejected tech=%d building=%d: %s",
                    tech_id,
                    building_id,
                    err,
                )
                return [Reply(203, b"", note=err, error_code=1, error_msg=err)]
            state.store.save(player)
            log.info(
                "ResearchTech(instant-busy) tech=%d building=%d level=%s cost=%s coin=%s",
                tech_id,
                building_id,
                (event or {}).get("level"),
                cost,
                (event or {}).get("coin_cost"),
            )
            return [
                Reply(203, b"", note="instant-while-busy"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        if player.castle_tech_queue:
            # 更新记录：城堡设施也可预约 5 个 — 研究进行中再次发起研究即进入预约队列。
            ok, err, cost, entry = player_data.reserve_castle_tech(player, tech_id, building_id)
            if not ok:
                log.info(
                    "ResearchTech(ready) rejected tech=%d building=%d: %s",
                    tech_id,
                    building_id,
                    err,
                )
                return [Reply(203, b"", note=err, error_code=1, error_msg=err)]
            state.store.save(player)
            log.info(
                "ResearchTech(ready) tech=%d building=%d level=%s ready_id=%s cost=%s",
                tech_id,
                building_id,
                (entry or {}).get("level"),
                (entry or {}).get("id"),
                cost,
            )
            return [
                Reply(203, b"", note=f"ready={entry['id']}"),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        ok, err, cost, event = player_data.start_castle_tech_research(
            player, tech_id, building_id, is_one_click
        )
        if not ok:
            log.info(
                "ResearchTech rejected tech=%d building=%d oneclick=%s: %s",
                tech_id,
                building_id,
                is_one_click,
                err,
            )
            return [Reply(203, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "ResearchTech tech=%d building=%d level=%s oneclick=%s cost=%s coin=%s end=%s",
            tech_id,
            building_id,
            (event or {}).get("level"),
            is_one_click,
            cost,
            (event or {}).get("coin_cost"),
            (event or {}).get("end_ms"),
        )
        return [
            Reply(203, b"", note="instant" if is_one_click else "researching"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- hero attribute points (英雄加点 / 洗点, hero growth) ----------------
    if t == 1006:  # HeroAddAttr_C2S: {1:heroId, 2:attrAddCnt{type,cnt} repeated, 3:teamType}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        adds: dict[int, int] = {}
        for raw in fields.get(2, []):
            m = proto.as_dict(raw)
            adds[proto.first_varint(m, 1, 0)] = proto.first_varint(m, 2, 0)
        player = _ensure_player(state)
        ok, err, total = player_data.apply_hero_attr_points(player, hero_id, adds)
        if not ok:
            log.info("HeroAddAttr rejected hero=%d adds=%s: %s", hero_id, adds, err)
            return [Reply(1007, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        hero = next((h for h in player.heroes if int(h.get("id", 0)) == hero_id), None)
        log.info(
            "HeroAddAttr hero=%d adds=%s total=%d unspent=%s",
            hero_id,
            adds,
            total,
            (hero or {}).get("attr_point"),
        )
        return [
            Reply(1007, b"", note="attr-added"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1040:  # ResetHeroAttr_C2S: {1:heroId, 2:teamType}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, err, cost = player_data.reset_hero_attr(player, hero_id)
        if not ok:
            log.info("ResetHeroAttr rejected hero=%d: %s", hero_id, err)
            return [Reply(1041, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        hero = next((h for h in player.heroes if int(h.get("id", 0)) == hero_id), None)
        log.info("ResetHeroAttr hero=%d cost=%d unspent=%s", hero_id, cost, (hero or {}).get("attr_point"))
        return [
            Reply(1041, b"", note="attr-reset"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1563:  # GetResetCdTime_C2S {1:type, 3:resetCnt} -> 1564 {1:cdTime}
        # Round 110（D17）：英雄/技能重置冷却查询（HeroResetType：1=Hero、2=HeroSkill）。
        fields = proto.as_dict(body)
        reset_type = proto.first_varint(fields, 1, 0)
        reset_cnt = proto.first_varint(fields, 3, 0)
        player = _ensure_player(state)
        cd = player_data.reset_cd_time(player, reset_type, reset_cnt)
        log.info("GetResetCdTime type=%s resetCnt=%s -> cdTime=%d", reset_type, reset_cnt, cd)
        return [Reply(1564, proto.vint(1, int(cd)), note=f"reset-cd-{cd}")]

    if t == 1333:  # ResetHero_C2S {1:heroId, 2:useItem, 3:useNoLoseItem, 4:useSilver} -> 1334
        # Round 110（D17）：英雄重置。返还已消耗养成信物、星级回到 base_star、等级保留；
        # 冷却中需 2056 英雄重置券 / 2057 无损重置券 / 帝国币（自建 1000）；未冷却免费。
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        use_item = bool(proto.first_varint(fields, 2, 0))
        use_no_lose = bool(proto.first_varint(fields, 3, 0))
        use_silver = bool(proto.first_varint(fields, 4, 0))
        player = _ensure_player(state)
        ok, err, info = player_data.hero_reset(
            player, hero_id, use_item=use_item, use_no_lose_item=use_no_lose, use_silver=use_silver
        )
        if not ok:
            log.info(
                "ResetHero rejected hero=%s useItem=%s noLose=%s silver=%s: %s %s",
                hero_id, use_item, use_no_lose, use_silver, err, info,
            )
            return [Reply(1334, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "ResetHero hero=%d star=%s->%s refund=%s paid=%s resetCnt=%d coolingSec=%d skillPoints=%d",
            info["heroId"], info["fromStar"], info["toStar"], info["refund"], info["paid"],
            info["heroResetCnt"], info["coolingSec"], info["skillPoints"],
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1334, b"", note=f"hero-reset refund={info['refund']}"),
        ]

    if t == 1346:  # HeroSkillStageReset_C2S {1:skillId} -> 1347（空）+ 552
        # Round 110（D17）：技能重置——返还该技能升阶消耗的信物、阶段恢复初始（1）、不影响装配；
        # 冷却 2h→2h→1天（全技能共用）；冷却中拒绝 RESET_CD。
        fields = proto.as_dict(body)
        skill_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.hero_skill_stage_reset(player, skill_id)
        if not ok:
            log.info("HeroSkillStageReset rejected skill=%s: %s %s", skill_id, err, info)
            return [Reply(1347, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "HeroSkillStageReset skill=%d stage=%s->%s refund=%s resetCnt=%d coolingSec=%d",
            info["skillId"], info["fromStage"], info["toStage"], info["refund"],
            info["skillResetCnt"], info["coolingSec"],
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1347, b"", note=f"hero-skill-stage-reset refund={info['refund']}"),
        ]

    if t == 1478:  # GetHeroProperty_C2S: {1:heroId, ...}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        props = player_data.hero_property_map(player, hero_id)
        if not props:
            return [Reply(1479, b"", note="HERO_NOT_FOUND", error_code=1, error_msg="HERO_NOT_FOUND")]
        out = bytearray()
        for attr_type, value in sorted(props.items()):
            out += proto.message(1, proto.vint(1, attr_type) + proto.double(2, float(value)))
        return [Reply(1479, bytes(out), note="hero-property")]

    # ---- hero star up / skill stage up (英雄进阶 / 技能升阶, item-based growth) ----
    if t == 246:  # HeroStarUp_C2S: {1:heroId, 2:aimStar}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        aim_star = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.star_up_hero(player, hero_id, aim_star)
        if not ok:
            log.info("HeroStarUp rejected hero=%d aim=%d: %s", hero_id, aim_star, err)
            return [Reply(247, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "HeroStarUp hero=%d star=%d->%d item=%d surmount=%d cost=%d used=%s left=%d leftSurmount=%d "
            "attrPointGain=%d attrPoint=%d",
            hero_id, info.get("from", 0), info.get("to", 0), info.get("item", 0),
            info.get("itemSurmount", 0), info.get("need", 0), info.get("used", []),
            info.get("left", 0), info.get("leftSurmount", 0),
            info.get("attrPointGain", 0), info.get("attrPoint", 0),
        )
        # Round 88：先推 RootAttrNtf(552) 再回 247。客户端 246 成功回调里会立刻
        # OnClickSelect→RefreshUI 重算当前星级/下一阶/需求数量；若 552 排在 247 之后，
        # 回调时英雄数据仍是旧星级（进阶成功后回到面板仍提示“请先进阶到四阶”、
        # 五阶选中越界）。先 552 让英雄星级与背包（item_is_cleared 全量）先落地，
        # 再处理 247 成功回调，面板即显示当前星级=新星级、下一阶与按钮状态一致。
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(247, b"", note="hero-star-up"),
        ]

    if t == 1026:  # HeroSkillStageUp_C2S: {1:skillId}
        fields = proto.as_dict(body)
        skill_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.stage_up_skill(player, skill_id)
        if not ok:
            log.info("HeroSkillStageUp rejected skill=%d: %s", skill_id, err)
            return [Reply(1027, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "HeroSkillStageUp skill=%d stage=%d->%d item=%d cost=%d left=%d",
            skill_id, info.get("from", 0), info.get("to", 0), info.get("item", 0),
            info.get("need", 0), info.get("left", 0),
        )
        return [
            Reply(1027, b"", note="skill-stage-up"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- hero skill equip / unload (英雄技能装配/卸下, hero growth) ----------
    if t == 1018:  # HeroEquipSkill_C2S: {1:heroId, 2:skillSlot, 3:skillItemId, 4:skillId, ...}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        skill_slot = proto.first_varint(fields, 2, 0)
        skill_id = proto.first_varint(fields, 4, 0)
        player = _ensure_player(state)
        ok, err = player_data.equip_hero_skill(player, hero_id, skill_slot, skill_id)
        if not ok:
            log.info(
                "HeroEquipSkill rejected hero=%d slot=%d skill=%d: %s",
                hero_id, skill_slot, skill_id, err,
            )
            return [Reply(1019, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        hero = next((h for h in player.heroes if int(h.get("id", 0)) == hero_id), None)
        log.info(
            "HeroEquipSkill hero=%d slot=%d skill=%d equipped=%s",
            hero_id, skill_slot, skill_id,
            player_data.hero_equipped_skills(hero or {}),
        )
        return [
            Reply(1019, b"", note="skill-equipped"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1020:  # HeroUnloadSkill_C2S: {1:skillId, 2:heroId, 3:oneKeyUnload, 4:skills, 5:teamType}
        fields = proto.as_dict(body)
        skill_id = proto.first_varint(fields, 1, 0)
        hero_id = proto.first_varint(fields, 2, 0)
        one_key = bool(proto.first_varint(fields, 3, 0))
        player = _ensure_player(state)
        ok, err, removed, refund = player_data.unequip_hero_skill(player, hero_id, skill_id, one_key)
        if not ok:
            log.info("HeroUnloadSkill rejected hero=%d skill=%d oneKey=%s: %s", hero_id, skill_id, one_key, err)
            return [Reply(1021, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        hero = next((h for h in player.heroes if int(h.get("id", 0)) == hero_id), None)
        log.info(
            "HeroUnloadSkill hero=%d skill=%d oneKey=%s removed=%s left=%s refund=%d skillPoints=%d",
            hero_id, skill_id, one_key, removed,
            player_data.hero_equipped_skills(hero or {}),
            refund,
            int(player.skill_points),
        )
        return [
            Reply(1021, b"", note="skill-unloaded"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 5999:  # ExchangeHeroEquipSkillLocation_C2S: {1:heroId, 2:teamType}
        # Round 132：技能页圆形箭头（m_BtnChange/OnClickSwitchBtn）→ 交换当前装配槽 ↔ 备用槽
        # （heroSkillSlot(21) ↔ heroSkillSlotBackup(75)）；回 6000（空）+ 552。
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        team_type = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.exchange_hero_equip_skill_location(player, hero_id, team_type)
        if not ok:
            log.info("ExchangeHeroEquipSkillLocation rejected hero=%d teamType=%d: %s", hero_id, team_type, err)
            return [Reply(6000, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "ExchangeHeroEquipSkillLocation hero=%d teamType=%d -> equipped=%s backup=%s",
            hero_id, team_type, info["equipped"], info["backup"],
        )
        return [
            Reply(6000, b"", note="exchange-hero-equip-skill-location"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1842:  # BatchEquipHeroSkill_C2S: {1:equipUnit{heroId, skillSlot, skillId}}
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        applied: list[tuple[int, int, int]] = []
        for raw in fields.get(1, []):
            m = proto.as_dict(raw)
            hero_id = proto.first_varint(m, 1, 0)
            skill_slot = proto.first_varint(m, 2, 0)
            skill_id = proto.first_varint(m, 3, 0)
            ok, err = player_data.equip_hero_skill(player, hero_id, skill_slot, skill_id)
            if not ok:
                log.info(
                    "BatchEquipHeroSkill rejected hero=%d slot=%d skill=%d: %s",
                    hero_id, skill_slot, skill_id, err,
                )
                return [Reply(1843, b"", note=err, error_code=1, error_msg=err)]
            applied.append((hero_id, skill_slot, skill_id))
        state.store.save(player)
        log.info("BatchEquipHeroSkill applied=%s", applied)
        return [
            Reply(1843, b"", note="batch-skill-equipped"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- mail (邮件列表 / 已读 / 领奖 / 删除 / 全部已读 / 全部删除) ----------------
    if t in (GET_HISTORY_MAIL_LIST_C2S, GET_IMPORTANT_MAIL_LIST_C2S):
        fields = proto.as_dict(body)
        op_raw = proto.first_bytes(fields, 1) or b""
        tab = player_data.mail_tab_from_op_level(op_raw)
        player = _ensure_player(state)
        state.extras["mail_op_level"] = op_raw
        state.extras["mail_tab"] = tab
        s2c = (
            GET_HISTORY_MAIL_LIST_S2C
            if t == GET_HISTORY_MAIL_LIST_C2S
            else GET_IMPORTANT_MAIL_LIST_S2C
        )
        mails = player_data.mails_for_tab(player, tab)
        log.info("MailList request tab=%d mails=%s", tab, [m.get("id") for m in mails])
        return [
            Reply(s2c, proto.message(1, op_raw) if op_raw else b"", note="mail-list-ack"),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw, tab),
                ntf=True,
                note="SyncMailListNtf",
            ),
        ]

    if t in (846, 2782):  # GetBattleReportDetail(846) / GetBattleReportDetailNew(2782)
        # Round 73（F3/G5）：战报详情“详情对比”按钮 → 旧消息 846/847 + BattleReportDetailNtf(1471)；
        # 新消息 2782/2783 同步支持。数据取自战报邮件（type=3）的模拟战斗统计。
        player = _ensure_player(state)
        fields = proto.as_dict(body)
        key = proto.as_dict(proto.first_bytes(fields, 1) or b"")
        zone_id = proto.first_varint(key, 1, 0) or 1
        sub_id = proto.first_varint(key, 3, 0) or 1
        built = player_data.build_battle_report_detail(
            player, sub_report_id=sub_id, zone_id=zone_id
        )
        reply_id = 847 if t == 846 else 2783
        s2c = built["s2c_old"] if t == 846 else built["s2c_new"]
        log.info(
            "GetBattleReportDetail c2s=%d key{zoneId=%d,subReportId=%d} -> S2C %d + BattleReportDetailNtf(1471)",
            t,
            zone_id,
            sub_id,
            reply_id,
        )
        # Round 75：必须先推 BattleReportDetailNtf(1471) 再回 847/2783。
        # 客户端 RequestGetBattleReport 在 847 回调里校验
        # `m_CurIndexPackage == totalPartNum`；_OnBattleReportDetailNtf 收到 1471 后
        # 才把 m_CurIndexPackage 0→1。先 847 会打印
        # “reply 'RequestGetBattleReport' error! ---curIndex>>>0---total>>>1”。
        return [
            Reply(
                player_data.BATTLE_REPORT_DETAIL_NTF,
                built["ntf"],
                ntf=True,
                note="BattleReportDetailNtf(key zone=%d sub=%d, leftSide/rightSide, hasMore=false)"
                % (zone_id, sub_id),
            ),
            Reply(
                reply_id,
                s2c,
                note="battle-report-detail(key zone=%d sub=%d, totalPartNum=1)" % (zone_id, sub_id),
            ),
        ]

    if t == READ_MAIL_C2S:
        fields = proto.as_dict(body)
        mtype = proto.first_varint(fields, 1, 0)
        mid = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        m = player_data.mark_mail_read(player, mid, mtype)
        if m is None:
            log.info("ReadMail rejected id=%d type=%d: MAIL_NOT_FOUND", mid, mtype)
            return [Reply(READ_MAIL_S2C, b"", note="MAIL_NOT_FOUND", error_code=1, error_msg="MAIL_NOT_FOUND")]
        state.store.save(player)
        log.info("ReadMail id=%d type=%d", mid, mtype)
        op_raw = state.extras.get("mail_op_level", b"")
        out = proto.vint(1, int(m.get("type", mtype))) + proto.vint(2, mid)
        extra = player_data._mail_extra_data(m)
        if extra:
            out += proto.message(3, extra)  # extraData (battle mails: continueBattle)
        return [
            Reply(READ_MAIL_S2C, out, note="mail-read"),
            Reply(
                SYNC_MAIL_STATUS_NTF,
                player_data.build_mail_status_ntf(player, [mid]),
                ntf=True,
                note="SyncMailStatusNtf",
            ),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw),
                ntf=True,
                note="SyncMailListNtf",
            ),
        ]

    if t == GET_MAIL_REWARD_C2S:
        fields = proto.as_dict(body)
        mtype = proto.first_varint(fields, 1, 0)
        mid = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        ok, err, rewards, m = player_data.claim_mail_reward(player, mid, mtype)
        if not ok:
            log.info("GetMailReward rejected id=%d type=%d: %s", mid, mtype, err)
            return [Reply(GET_MAIL_REWARD_S2C, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("GetMailReward id=%d type=%d rewards=%s", mid, mtype, rewards)
        op_raw = state.extras.get("mail_op_level", b"")
        out = (
            proto.vint(1, int((m or {}).get("type", mtype)))
            + proto.vint(2, mid)
            + proto.message(3, player_data._mail_reward_info(rewards))
        )
        return [
            Reply(GET_MAIL_REWARD_S2C, out, note="mail-reward"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(
                SYNC_MAIL_STATUS_NTF,
                player_data.build_mail_status_ntf(player, [mid]),
                ntf=True,
                note="SyncMailStatusNtf",
            ),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw),
                ntf=True,
                note="SyncMailListNtf",
            ),
        ]

    if t == DELETE_MAIL_C2S:
        fields = proto.as_dict(body)
        mtype = proto.first_varint(fields, 1, 0)
        mid = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        m = player_data.delete_mail(player, mid, mtype)
        if m is None:
            log.info("DeleteMail rejected id=%d type=%d: MAIL_NOT_FOUND", mid, mtype)
            return [Reply(DELETE_MAIL_S2C, b"", note="MAIL_NOT_FOUND", error_code=1, error_msg="MAIL_NOT_FOUND")]
        state.store.save(player)
        actual_type = int(m.get("type", mtype))
        log.info("DeleteMail id=%d type=%d", mid, actual_type)
        op_raw = state.extras.get("mail_op_level", b"")
        return [
            Reply(
                DELETE_MAIL_S2C,
                proto.vint(1, actual_type) + proto.vint(2, mid),
                note="mail-deleted",
            ),
            Reply(
                DELETED_MAIL_LIST_NTF,
                player_data.build_deleted_mail_ntf(actual_type, mid),
                ntf=True,
                note="DeletedMailListNtf",
            ),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw),
                ntf=True,
                note="SyncMailListNtf",
            ),
        ]

    if t == READ_ALL_MAIL_C2S:
        fields = proto.as_dict(body)
        op_raw = proto.first_bytes(fields, 1) or b""
        tab = player_data.mail_tab_from_op_level(op_raw)
        # readMailId is a packed repeated int64 on the wire (e.g. 1204 e907 eb07),
        # not a single varint: treating the bytes as int() raised and dropped the
        # connection in the first live test.
        read_ids = _packed_ints(fields, 2)
        player = _ensure_player(state)
        state.extras["mail_op_level"] = op_raw
        state.extras["mail_tab"] = tab
        targets = [
            m
            for m in (player.mails or [])
            if (not tab or player_data.mail_tab_of(m) == tab)
            and (not read_ids or int(m.get("id", 0)) in read_ids)
        ]
        ids = [int(m.get("id", 0)) for m in targets]
        total_rewards: list[dict[str, int]] = []
        claimed: list[int] = []
        for m in targets:
            m["read"] = True
            ok, _err, rewards, _m = player_data.claim_mail_reward(
                player, int(m.get("id", 0)), int(m.get("type", 0))
            )
            if ok:
                total_rewards.extend(rewards)
                claimed.append(int(m.get("id", 0)))
        state.store.save(player)
        log.info(
            "ReadAllMail tab=%d ids=%s claimed=%s rewards=%s",
            tab,
            ids,
            claimed,
            total_rewards,
        )
        out = bytearray()
        out += proto.message(1, op_raw) if op_raw else b""
        if ids:
            out += proto.vint(5, ids[-1])  # readSuccessId
        if total_rewards:
            out += proto.message(3, player_data._mail_reward_info(total_rewards))  # rewardInfo
        replies = [
            Reply(READ_ALL_MAIL_S2C, bytes(out), note="mail-read-all"),
        ]
        if total_rewards:
            replies.append(
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf")
            )
        replies += [
            Reply(
                SYNC_MAIL_STATUS_NTF,
                player_data.build_mail_status_ntf(player, ids),
                ntf=True,
                note="SyncMailStatusNtf",
            ),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw, tab),
                ntf=True,
                note="SyncMailListNtf",
            ),
        ]
        return replies

    if t == DELETE_ALL_MAIL_C2S:
        fields = proto.as_dict(body)
        op_raw = proto.first_bytes(fields, 1) or b""
        tab = player_data.mail_tab_from_op_level(op_raw)
        del_ids = _packed_ints(fields, 2)  # deleteMailId: packed repeated int64
        player = _ensure_player(state)
        state.extras["mail_op_level"] = op_raw
        state.extras["mail_tab"] = tab
        removed = [
            m
            for m in (player.mails or [])
            if (not tab or player_data.mail_tab_of(m) == tab)
            and m.get("read")  # 客户端确认框写“是否删除已读邮件”：只删已读邮件
            and (not del_ids or int(m.get("id", 0)) in del_ids)
        ]
        player.mails = [m for m in (player.mails or []) if m not in removed]
        state.store.save(player)
        log.info(
            "DeleteAllMail tab=%d removed=%s",
            tab,
            [(int(m.get("type", 1)), int(m.get("id", 0))) for m in removed],
        )
        replies = [
            Reply(
                DELETE_ALL_MAIL_S2C,
                proto.message(1, op_raw) if op_raw else b"",
                note="mail-deleted-all",
            )
        ]
        for m in removed:
            replies.append(
                Reply(
                    DELETED_MAIL_LIST_NTF,
                    player_data.build_deleted_mail_ntf(int(m.get("type", 1)), int(m.get("id", 0))),
                    ntf=True,
                    note="DeletedMailListNtf",
                )
            )
        replies.append(
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw, tab),
                ntf=True,
                note="SyncMailListNtf",
            )
        )
        return replies

    if t == COLLECT_MAIL_C2S:
        # CollectMail_C2S: {1:opType(MOT_Collect=1/MOT_Uncollect=2), 2:type repeated, 3:id repeated}
        fields = proto.as_dict(body)
        op_type = proto.first_varint(fields, 1, 0)
        types = _packed_ints(fields, 2)
        ids = _packed_ints(fields, 3)
        player = _ensure_player(state)
        changed = player_data.collect_mails(player, op_type, types, ids)
        state.store.save(player)
        log.info(
            "CollectMail op=%d ids=%s changed=%s",
            op_type,
            ids,
            changed,
        )
        op_raw = state.extras.get("mail_op_level", b"")
        out = bytearray()
        out += proto.vint(1, op_type)
        for mtype, _mid in changed:
            out += proto.vint(2, mtype)
        for _mtype, mid in changed:
            out += proto.vint(3, mid)
        changed_ids = [mid for _t, mid in changed]
        return [
            Reply(COLLECT_MAIL_S2C, bytes(out), note="mail-collected" if op_type == 1 else "mail-uncollected"),
            Reply(
                SYNC_MAIL_STATUS_NTF,
                player_data.build_mail_status_ntf(player, changed_ids),
                ntf=True,
                note="SyncMailStatusNtf",
            ),
            Reply(
                SYNC_MAIL_LIST_NTF,
                player_data.build_sync_mail_list(player, op_raw),
                ntf=True,
                note="SyncMailListNtf",
            ),
        ]

    if t == MAIL_EXIST_C2S:
        mid = proto.first_varint(proto.as_dict(body), 1, 0)
        player = _ensure_player(state)
        return [
            Reply(
                MAIL_EXIST_S2C,
                proto.boolean(1, player_data.mail_exists(player, mid)),
                note="mail-exist",
            )
        ]

    # ---- city building move (M2) -------------------------------------------
    if t == 149:  # CityMoveBuilding_C2S: {1:buildingID, 2:newPos{x,y,z}, 5:subType, 6:angleY, ...}
        import struct

        fields = proto.as_dict(body)
        building_id = proto.first_varint(fields, 1, 0)
        pos_raw = proto.first_bytes(fields, 2) or b""
        pos_fields = proto.as_dict(pos_raw) if pos_raw else {}

        def _float(field: int) -> float:
            values = pos_fields.get(field) or []
            raw = values[0] if values else b""
            return float(struct.unpack("<f", raw)[0]) if isinstance(raw, (bytes, bytearray)) and len(raw) == 4 else 0.0

        new_pos = (_float(1), _float(2), _float(3))
        sub_type = proto.first_varint(fields, 5, 0)
        angle_y = proto.first_varint(fields, 6, 0)
        player = _ensure_player(state)
        building = next((b for b in player.buildings if int(b.get("id", 0)) == building_id), None)
        if building is None:
            return [Reply(150, b"", note="BUILDING_NOT_FOUND", error_code=1, error_msg="BUILDING_NOT_FOUND")]
        if player_data._queue_event(player, building_id) is not None:
            return [Reply(150, b"", note="BUILDING_IN_QUEUE", error_code=1, error_msg="BUILDING_IN_QUEUE")]
        if any(int(e.get("building_id", 0)) == building_id for e in player.soldier_train_queue):
            return [Reply(150, b"", note="TRAINING_IN_PROGRESS", error_code=1, error_msg="TRAINING_IN_PROGRESS")]
        old = (building.get("x", 0.0), building.get("y", 0.0), building.get("z", 0.0))
        building["x"], building["y"], building["z"] = new_pos
        if sub_type:
            building["sub_type"] = int(sub_type)
        if angle_y:
            building["angle_y"] = int(angle_y)
        state.store.save(player)
        log.info(
            "CityMoveBuilding id=%d old=%s new=%s angleY=%s subType=%s",
            building_id,
            old,
            new_pos,
            angle_y,
            sub_type,
        )
        new_pos_msg = (
            proto.float32(1, new_pos[0]) + proto.float32(2, new_pos[1]) + proto.float32(3, new_pos[2])
        )
        reply_body = proto.vint(1, 0) + proto.message(2, new_pos_msg) + proto.vint(3, building_id)
        return [
            Reply(150, reply_body, note="moved"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- tasks --------------------------------------------------------------
    if t == GET_TASK_REWARD_C2S:
        fields = proto.as_dict(body)
        task_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        key = str(task_id)
        status = int(player.task_status.get(key, 0))
        reward_status = int(player.task_reward_status.get(key, 0))
        # Round 84：已完成且未领（rewardStatus 0/1）即可领；旧档 rewardStatus=0 的
        # 已完成任务此前被误拒（TASK_NOT_CLAIMABLE → 客户端 protoId 204 errorCode 1）。
        if status == 3 and reward_status == 0:
            reward_status = 1
        if status != 3 or reward_status != 1:
            log.info("GetTaskReward rejected task=%d status=%d reward=%d", task_id, status, reward_status)
            return [
                Reply(
                    GET_TASK_REWARD_S2C,
                    b"",
                    note="TASK_NOT_CLAIMABLE",
                    error_code=1,
                    error_msg="TASK_NOT_CLAIMABLE",
                )
            ]
        reward = TASK_REWARDS.get(task_id, {"resources": {"1": 3000, "3": 3000, "4": 3000}, "coins": {"15": 500}})
        for rid, amount in reward.get("resources", {}).items():
            info = player.resources.setdefault(str(rid), {"stock": 0.0, "rate": 0.0})
            info["stock"] = min(float(player_data.resource_cap(player)), float(info.get("stock", 0.0)) + amount)
        for ctype, amount in reward.get("coins", {}).items():
            player.coins[str(ctype)] = int(player.coins.get(str(ctype), 0)) + amount
        player.task_reward_status[key] = 2  # Rewarded
        log.info("GetTaskReward task=%d granted %s", task_id, reward)
        # Advance the chapter chain: claiming the current main task unlocks the
        # next chapter (its first task starts as Completed + CanReward).
        if int(player.main_task_id) == task_id:
            player.last_complete_main_task_id = task_id
            next_chapter = int(player.chapter_id) + 1
            tasks = player_data.CHAPTER_TASKS.get(next_chapter)
            if tasks:
                player.chapter_id = next_chapter
                player.chapter_tasks = list(tasks)
                player.main_task_id = int(tasks[0])
                # Round 84：保留旧章节的领奖记录（重登/审计一致），只合并新章节条目
                for t in tasks:
                    player.task_status[str(t)] = 3 if int(t) == int(tasks[0]) else 1
                    player.task_reward_status[str(t)] = 1 if int(t) == int(tasks[0]) else 0
                log.info("task chain advanced to chapter %d (main task %d)", next_chapter, tasks[0])
        state.store.save(player)
        # Round 84：205.itemArray 回填本次奖励（资源 1..4 → ItemArray 物品 id 101..104，
        # 与邮件附件/资源道具口径一致；银币/钻石走 552 余额更新），客户端领奖反馈/飘字。
        reward_items = [
            {"id": 100 + int(rid), "n": int(amount)}
            for rid, amount in (reward.get("resources") or {}).items()
        ]
        reply_body = proto.vint(1, task_id) + proto.message(
            2, player_data._mail_reward_info(reward_items)
        )
        return [
            Reply(GET_TASK_REWARD_S2C, reply_body, note="rewarded"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == CHECK_TASK_C2S:
        player = _ensure_player(state)
        fields = proto.as_dict(body)
        task_ids = [int(v) for v in fields.get(1, [])]
        log.info("CheckTask ids=%s", task_ids)
        return [Reply(CHECK_TASK_S2C, b"", note="checked")]

    # ---- city actions: tax / peasants / age / exchange ----------------------
    if t == GET_TAX_BONUS_C2S:
        # proto_GetTaxBonus_S2C: resourceLandEfficiency, allianceAddEfficiency,
        # buildingEfficiency, commonEfficiency (all doubles).
        body_out = (
            proto.double(1, 0.25)
            + proto.double(2, 0.0)
            + proto.double(3, 0.5)
            + proto.double(4, 0.25)
        )
        return [Reply(GET_TAX_BONUS_S2C, body_out, note="bonus=+100%")]

    if t == TAX_COPPER_C2S:
        fields = proto.as_dict(body)
        is_free = bool(proto.first_varint(fields, 1, 0))
        player = _ensure_player(state)
        player_data.ensure_daily_reset(player)
        # Paid tax costs 30 silver (帝国币, CoinType 15) as shown in the client
        # confirmation dialog; free tax uses today's free attempts.
        if is_free:
            if player.free_tax_today >= player_data.DAILY_FREE_TAX_LIMIT:
                return [Reply(TAX_COPPER_S2C, b"", note="FREE_TAX_USED_UP", error_code=1, error_msg="FREE_TAX_USED_UP")]
        else:
            if player.paid_tax_today >= player_data.DAILY_PAID_TAX_LIMIT:
                return [Reply(TAX_COPPER_S2C, b"", note="PAID_TAX_USED_UP", error_code=1, error_msg="PAID_TAX_USED_UP")]
            if int(player.coins.get("15", 0)) < 30:
                return [Reply(TAX_COPPER_S2C, b"", note="SILVER_NOT_ENOUGH", error_code=1, error_msg="SILVER_NOT_ENOUGH")]
            player.coins["15"] = int(player.coins.get("15", 0)) - 30
        # Copper income is granted as RT_Copper resource #7 (the HUD coin slot
        # and tax panel both read the copper resource, not CoinType 2).
        info = player.resources.setdefault(str(player_data.COPPER_RESOURCE_ID), {"stock": 0.0, "rate": 60.0})
        copper_before = int(float(info.get("stock", 0.0)))
        amount = player_data.tax_copper_amount(player)
        info["stock"] = float(copper_before + amount)
        player.coins["2"] = int(info["stock"])  # mirror legacy CT_Copper
        player.total_tax_cnt += 1
        if is_free:
            player.free_tax_today += 1
            player.total_tax_free_cnt += 1
        else:
            player.paid_tax_today += 1
        state.store.save(player)
        log.info("TaxCopper isFree=%s copper %d -> %d (+%d)", is_free, copper_before, int(info["stock"]), amount)
        return [
            Reply(TAX_COPPER_S2C, b"", note=f"+{amount} copper"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == TRAINING_PEASANT_C2S:
        fields = proto.as_dict(body)
        cnt = max(1, min(100, proto.first_varint(fields, 1, 1)))
        player = _ensure_player(state)
        ok, err, event = player_data.start_peasant_training(player, cnt, int(time.time() * 1000))
        if not ok:
            log.info("TrainingPeasant rejected cnt=%d: %s", cnt, err)
            return [Reply(TRAINING_PEASANT_S2C, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "TrainingPeasant cnt=%d queued, ends in %.1fs, food -%d",
            cnt,
            player_data.PEASANT_TRAIN_SECONDS_PER * cnt,
            cnt * player_data.PEASANT_TRAIN_FOOD_PER_UNIT,
        )
        return [
            Reply(TRAINING_PEASANT_S2C, b"", note=f"training {cnt} peasants"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == CITY_AGE_LEVEL_UP_C2S:
        player = _ensure_player(state)
        if int(player.civil_age) >= 5:
            return [Reply(CITY_AGE_LEVEL_UP_S2C, b"", note="MAX_AGE", error_code=1, error_msg="MAX_AGE")]
        rule = player_data.AGE_UPGRADE_RULES.get(int(player.civil_age), {"cost": {}, "center_level": 0})
        age_cost = rule["cost"]
        center = player_data._center_building(player)
        center_level = int(center.get("level", 1)) if center else 0
        if center_level < int(rule.get("center_level", 0)):
            log.info("CityAgeLevelUp rejected: town center Lv%d < required Lv%d", center_level, rule["center_level"])
            return [Reply(CITY_AGE_LEVEL_UP_S2C, b"", note="CENTER_LEVEL_NOT_ENOUGH", error_code=1, error_msg="CENTER_LEVEL_NOT_ENOUGH")]
        if age_cost and not player_data._has_resources(player, age_cost):
            log.info("CityAgeLevelUp rejected: resources not enough for %s", age_cost)
            return [Reply(CITY_AGE_LEVEL_UP_S2C, b"", note="RESOURCE_NOT_ENOUGH", error_code=1, error_msg="RESOURCE_NOT_ENOUGH")]
        if age_cost:
            player_data._consume_resources(player, age_cost)
        old_age = int(player.civil_age)
        player.civil_age += 1
        state.store.save(player)
        log.info("CityAgeLevelUp civil_age %d -> %d cost=%s", old_age, player.civil_age, age_cost)
        return [
            Reply(CITY_AGE_LEVEL_UP_S2C, b"", note=f"age={player.civil_age}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == RESOURCE_EXCHANGE_C2S:
        fields = proto.as_dict(body)
        original = proto.first_varint(fields, 1, 0)
        target = proto.first_varint(fields, 2, 0)
        amount = proto.first_varint(fields, 3, 0)
        is_special = bool(proto.first_varint(fields, 4, 0))
        player = _ensure_player(state)
        player_data.ensure_daily_reset(player)
        if original == target or not (1 <= original <= 4) or not (1 <= target <= 4) or amount <= 0:
            return [Reply(RESOURCE_EXCHANGE_S2C, b"", note="BAD_PARAM", error_code=1, error_msg="BAD_PARAM")]
        used = int(player.special_trade_used_today if is_special else player.trade_used_today)
        limit = int(player_data.DAILY_SPECIAL_TRADE_LIMIT if is_special else player_data.DAILY_TRADE_LIMIT)
        if used + amount > limit:
            log.info("ResourceExchange rejected: daily limit used=%d amount=%d limit=%d", used, amount, limit)
            return [Reply(RESOURCE_EXCHANGE_S2C, b"", note="TRADE_LIMIT_EXCEEDED", error_code=1, error_msg="TRADE_LIMIT_EXCEEDED")]
        src = player.resources.get(str(original))
        dst = player.resources.get(str(target))
        if src is None or dst is None or float(src.get("stock", 0)) < amount:
            return [Reply(RESOURCE_EXCHANGE_S2C, b"", note="RESOURCE_NOT_ENOUGH", error_code=1, error_msg="RESOURCE_NOT_ENOUGH")]
        src["stock"] = float(src["stock"]) - amount
        dst["stock"] = min(float(player_data.resource_cap(player)), float(dst["stock"]) + amount)
        if is_special:
            player.special_trade_used_today = used + amount
        else:
            player.trade_used_today = used + amount
        state.store.save(player)
        log.info(
            "ResourceExchange %d -> %d amount=%d special=%s used_today=%d/%d",
            original, target, amount, is_special,
            int(player.special_trade_used_today if is_special else player.trade_used_today), limit,
        )
        return [
            Reply(RESOURCE_EXCHANGE_S2C, b"", note=f"{original}->{target} {amount}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == CITY_CREATE_BUILDING_C2S:
        fields = proto.as_dict(body)
        btype = proto.first_varint(fields, 1, 0)
        pos = _parse_pos(proto.first_bytes(fields, 2))
        sub_type = proto.first_varint(fields, 3, 0)
        player = _ensure_player(state)
        ok, err, new_id, cost = player_data.create_building(player, btype, pos, sub_type)
        if not ok:
            log.info("CityCreateBuilding rejected type=%d: %s", btype, err)
            return [Reply(CITY_CREATE_BUILDING_S2C, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("CityCreateBuilding type=%d at %s -> id=%d cost=%s", btype, pos, new_id, cost)
        reply_body = proto.vint(1, new_id) + proto.packed_varints(2, list(cost.keys()))
        return [
            Reply(CITY_CREATE_BUILDING_S2C, reply_body, note=f"id={new_id}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == BATCH_SET_PRESET_TEAM_C2S:
        # BatchSetPresetTeam_C2S: repeated PresetTeamUnit(1) + teamType(2).
        fields = proto.as_dict(body)
        team_type = proto.first_varint(fields, 2, 0)
        player = _ensure_player(state)
        updated = 0
        for raw_unit in fields.get(1, []):
            if not isinstance(raw_unit, (bytes, bytearray)):
                continue
            unit = proto.as_dict(bytes(raw_unit))
            team_id = proto.first_varint(unit, 1, 0)
            if team_id <= 0:
                continue
            # PresetTeamUnit：1 teamID, 3 name, 5 hero[], 6 soldierId, 7 soldierNum,
            # 8 autoUseHeroSkill, 9 autoAddSoldierWhenReturn, 10 unAssemble, 16 teamType
            name_raw = unit.get(3) or unit.get(2)  # 3=name（旧错位 2 兼容）
            new_name = ""
            if name_raw and isinstance(name_raw[0], (bytes, bytearray)):
                new_name = bytes(name_raw[0]).decode("utf-8", "replace")
            heroes = _int_list(unit, 5)
            existing = next((x for x in player.teams if int(x.get("id", 0)) == team_id), None)
            team = existing if existing is not None else {"id": team_id}
            if new_name:
                team["name"] = new_name
            team.setdefault("name", f"部队{team_id}")
            team["heroes"] = heroes
            team["hero_owner_uids"] = []  # field6 是 soldierId，不是 owner uid
            team["soldier_id"] = proto.first_varint(unit, 6, 0)
            team["soldier_num"] = proto.first_varint(unit, 7, 0)
            team["auto_use_hero_skill"] = bool(proto.first_varint(unit, 8, 0))
            team["auto_add_soldier_when_return"] = bool(proto.first_varint(unit, 9, 0))
            team["un_assemble"] = bool(proto.first_varint(unit, 10, 0))
            team["team_type"] = proto.first_varint(unit, 16, 0)
            if existing is None:
                player.teams.append(team)
            updated += 1
        state.store.save(player)
        log.info("BatchSetPresetTeam teamType=%d updated=%d teams=%s", team_type, updated, player.teams)
        return [
            Reply(BATCH_SET_PRESET_TEAM_S2C, b"", note=f"saved {updated} teams"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    # ---- hero recruit (英雄招募 / 抽卡) --------------------------------------
    if t == 1287:  # GetTimeLimitRecruitPool_C2S (empty) -> pool tabs
        player = _ensure_player(state)
        return [
            # 打开招募页时补发 MilestoneNtf：实测仅登录时下发不够（客户端进入
            # 游戏/切换场景后会丢失或尚未初始化 playerBaseInfo.milestoneInfo，
            # 10:04:50 登录有 682、10:05:57 点预览仍报 nil；10:01 在 1287 先补发
            # 682 后预览正常）。必须与 1288 一起在开页时下发。
            Reply(
                player_data.MILESTONE_NTF_ID,
                player_data.build_milestone_ntf(),
                ntf=True,
                note="MilestoneNtf(recruit refresh)",
            ),
            Reply(
                1288,
                hero_recruit.build_time_limit_pool_s2c(player=player),
                note="time-limit-recruit-pools",
            )
        ]

    if t == 1480:  # GetAllRecruitPoolInfo_C2S (empty)
        return [
            Reply(1481, hero_recruit.build_all_pool_info_s2c(), note="all-recruit-pools")
        ]

    if t == 1338:  # GetHeroRecruitPoolPreview_C2S {1:poolId}
        fields = proto.as_dict(body)
        pool_id = proto.first_varint(fields, 1, 0)
        return [
            Reply(1337, hero_recruit.build_pool_preview_s2c(pool_id), note=f"pool-preview {pool_id}")
        ]

    if t == 2644:  # SelectRecruitPackagePool_C2S {1:packageId, 2:repeated poolId}
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        try:
            info = hero_recruit.select_recruit_package_pool(player, fields)
        except ValueError as exc:
            log.info("SelectRecruitPackagePool rejected body=%s: %s", fields, exc)
            return [Reply(2645, b"", note=str(exc), error_code=1, error_msg=str(exc))]
        state.store.save(player)
        log.info(
            "SelectRecruitPackagePool package=%d pools=%s -> chosen=%d",
            info["package_id"],
            info["pools"],
            info["pool_id"],
        )
        return [
            Reply(2645, info["body"], note=f"select-package-pool {info['pool_id']}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 492:  # RecruitHero_C2S: {1:poolId, 2:recruitType, 6:continueNum, 8:payMode, 9:blueAutoStageUp, 10:purpleAutoStageUp, ...}
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        # Round 149（D16）：铁匠铺「装备锻造」复用 492（poolId 10001–10019 / field12 weaponCostInfo）。
        # 与普通英雄招募分支隔离：扣材料（25031/25032 共 10 个）→ 官方装备集随机 → heroArmsInfo(190)。
        _pool_id = int(proto.first_varint(fields, 1, 0) or 0)
        if equip_forge.is_weapon_pool(_pool_id) or fields.get(12):
            _info = equip_forge.forge(player, fields)
            if _info.get("error"):
                log.info(
                    "EquipForge rejected pool=%s cost=%s: %s",
                    _info.get("pool_id"), _info.get("cost"), _info["error"],
                )
                return [Reply(493, b"", note=_info["error"], error_code=1, error_msg=_info["error"])]
            state.store.save(player)
            _arm = _info.get("new_arm")
            _arms_txt = ",".join(
                f"{a['uniqueId']}:{a['confId']}"
                for a in (_info.get("arms") or ([_arm] if _arm else []))
            )
            log.info(
                "EquipForge pool=%d(%s) x%d fast=%s autoDecomp=%s spent=%s -> arms=[%s] names=%s "
                "fragments=%s fragmentNames=%s "
                "totalWeaponRecruitCnt=%d giftCount=%d",
                _info["pool_id"], _info.get("pool_name", ""), _info.get("count", 1),
                bool(_info.get("is_fast")), bool(_info.get("auto_decompose")), _info.get("spent"),
                _arms_txt, _info.get("arm_names"),
                _info.get("fragments"), _info.get("fragment_names"),
                _info.get("total_weapon_cnt", 0), _info.get("gift_count", 0),
            )
            _new_confs = [a["confId"] for a in (_info.get("arms") or ([_arm] if _arm else []))]
            return [
                Reply(
                    493,
                    _info["body"],
                    note=f"equip-forge pool={_info['pool_id']} x{_info.get('count', 1)} confs={_new_confs} fragments={_info.get('fragments')}",
                ),
                Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            ]
        info = hero_recruit.recruit_hero(player, fields)
        if info.get("error"):
            log.info(
                "RecruitHero rejected pool=%s x%d: %s",
                info.get("pool_id"), info.get("count", 0), info["error"],
            )
            return [Reply(493, b"", note=info["error"], error_code=1, error_msg=info["error"])]
        state.store.save(player)
        log.info(
            "RecruitHero pool=%d x%d free=%s spentSilver=%d spentGold=%d spentItem=%s spentRes=%s "
            "newHeroes=%s orange=%d pity=%d skillPoint+%d pulls=%s "
            "continueReq=%d continueAct=%d continueStop=%s limitStop=%s specialHero=%d "
            "autoStageUp=%s autoDecompose=%s autoCost=%s decomposeNum=%d autoSkillPoint+%d "
            "tenEpic=%s fiveLegend=%s dailyStop=%s dailyUsed=%d dailyLimit=%d "
            "wishGuaranteed=%s wishFinished=%s wishSlots=%s",
            info["pool_id"],
            info["count"],
            info.get("is_free"),
            info.get("spent_silver", 0),
            info.get("spent_gold", 0),
            info.get("spent_item"),
            info.get("spent_resource"),
            info["new_heroes"],
            info.get("gain_orange", 0),
            info.get("pity", 0),
            info["gained_skill_point"],
            info["pulls"],
            info.get("continue_requested", 0),
            info.get("count", 0),
            info.get("continue_stopped", False),
            info.get("limit_stopped", False),
            info.get("special_hero", 0),
            info.get("auto_stage_up", []),
            info.get("decomposed", []),
            info.get("auto_cost", {}),
            info.get("decompose_num", 0),
            info.get("auto_gain", 0),
            info.get("ten_epic", []),
            info.get("five_legend", []),
            info.get("daily_limit_stopped", False),
            info.get("daily_used", 0),
            info.get("daily_limit", 0),
            (info.get("wish") or {}).get("guaranteed", []),
            (info.get("wish") or {}).get("finished", []),
            (info.get("wish") or {}).get("slots", []),
        )
        return [
            Reply(493, info["body"], note=f"recruit pool={info['pool_id']} x{info['count']}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 2199:  # ChooseRecruitWish_C2S {1:poolId, 2:repeated WishSlotInfo{1:slotId,2:rewardId}} -> 2200
        # Round 144（D10）：选择/切换心愿（Menu_ChooseWishHero → HeroLotteryNet.Req_ChooseRecruitWish_A2S）。
        # 校验池/槽位/候选 rewardId（WishSelectPoolConfig）；未获得前可切换（保留已累计积分，自建语义），
        # 完成后不可再选（intoCount>=intoLimit）；状态存 hero_recruit.wishState[poolId]，552 下发 wishControl。
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        info = wish_recruit.choose_wish(player, fields)
        if info.get("error"):
            log.info(
                "ChooseRecruitWish rejected pool=%s req=%s: %s",
                info.get("pool_id"), info.get("requested"), info["error"],
            )
            return [Reply(2200, b"", note=info["error"], error_code=1, error_msg=info["error"])]
        state.store.save(player)
        log.info(
            "ChooseRecruitWish pool=%d changed=%s slots=%s",
            info["pool_id"], info.get("changed"), info.get("slots"),
        )
        return [
            Reply(2200, b"", note=f"choose-recruit-wish pool={info['pool_id']}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 2205:  # GetWishRecruitActiveReward_C2S {1:poolId, 2:rewardIndex} -> 2206 {1:ItemArray items}
        # Round 144（D10）：领取心愿档位奖励（Menu_HeroLotteryMain L2711 OnClickWishReawrd →
        # HeroLotteryNet.Req_GetWishRecruitActiveReward_A2S）。客户端把 activeRewardInfo[index].recruitCnt
        # 作为 rewardIndex 发送（如 48/88/148）；按阈值匹配并兼容 1-based 索引。校验未重复领取、
        # 该池累计招募次数 >= recruitCnt；按官方 RewardConfData 奖励包入包并 552 刷新。
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        info = wish_recruit.claim_active_reward(player, fields)
        if info.get("error"):
            log.info(
                "GetWishRecruitActiveReward rejected pool=%s key=%s: %s",
                info.get("pool_id"), info.get("key"), info["error"],
            )
            return [Reply(2206, b"", note=info["error"], error_code=1, error_msg=info["error"])]
        state.store.save(player)
        log.info(
            "GetWishRecruitActiveReward pool=%d key=%s matched=%s rewardId=%d recruitCnt=%d "
            "total=%d granted=%s activeRewarded=%s wishPoolRewardIdSet=%s",
            info["pool_id"], info["key"], info.get("matched", ""), info["rewardId"],
            info["recruitCnt"], info["total"], info.get("granted"),
            info.get("activeRewarded"), info.get("reward_id_set"),
        )
        body_2206 = proto.message(1, player_data._mail_reward_info(info.get("granted") or []))
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(
                2206,
                body_2206,
                note=f"wish-active-reward pool={info['pool_id']} rewardId={info['rewardId']}",
            ),
        ]

    # ---- hero growth: 升级 / 技能升级 / 升红 / 一键升星 / 合成 / 经验 --------
    if t in (248, 6007):  # HeroLevelUp / HeroLevelUpNew: {1:heroId, 2:repeated MaterialConsumed{1:id,2:num}}
        s2c = 249 if t == 248 else 6008
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        mats: list[tuple[int, int]] = []
        for raw in fields.get(2, []):
            if isinstance(raw, (bytes, bytearray)):
                m = proto.as_dict(bytes(raw))
                mats.append((proto.first_varint(m, 1, 0), proto.first_varint(m, 2, 0)))
        player = _ensure_player(state)
        ok, err, info = player_data.hero_level_up(player, hero_id, mats)
        if not ok:
            log.info("HeroLevelUp rejected hero=%d mats=%s: %s", hero_id, mats, err)
            return [Reply(s2c, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("HeroLevelUp hero=%d mats=%s -> %s", hero_id, mats, info)
        return [
            Reply(s2c, b"", note="hero-level-up"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 2897:  # AddHeroExp: {1:heroId, 2:itemId, 3:itemNum, 4:ItemArray items}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        item_id = proto.first_varint(fields, 2, 0)
        item_num = proto.first_varint(fields, 3, 0)
        player = _ensure_player(state)
        exp_gain = 0
        if item_id > 0 and item_num > 0:
            if player_data.item_count(player, item_id) < item_num:
                return [Reply(2898, b"", note="MATERIAL_NOT_ENOUGH", error_code=1, error_msg="MATERIAL_NOT_ENOUGH")]
            player_data.add_item(player, item_id, -item_num)
            exp_gain += player_data.HERO_EXP_PER_LEVEL * item_num
        elif fields.get(4):
            # ItemArray {1: repeated ItemInfo{1:id,2:num}}
            arr = proto.as_dict(bytes(fields[4][0]))
            for raw in arr.get(1, []):
                if isinstance(raw, (bytes, bytearray)):
                    it = proto.as_dict(bytes(raw))
                    iid, num = proto.first_varint(it, 1, 0), proto.first_varint(it, 2, 0)
                    if iid > 0 and num > 0 and player_data.item_count(player, iid) >= num:
                        player_data.add_item(player, iid, -num)
                        exp_gain += player_data.HERO_EXP_PER_LEVEL * num
        if exp_gain <= 0:
            return [Reply(2898, b"", note="NO_EXP_ITEM", error_code=1, error_msg="NO_EXP_ITEM")]
        ok, err, info = player_data.add_hero_exp(player, hero_id, exp_gain)
        if not ok:
            log.info("AddHeroExp rejected hero=%d: %s", hero_id, err)
            return [Reply(2898, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("AddHeroExp hero=%d +%d exp -> %s", hero_id, exp_gain, info)
        return [
            Reply(2898, b"", note="hero-add-exp"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1024:  # HeroLvUpSkill: {1:skillId, 2:heroId, 3:oneKeyLv}
        fields = proto.as_dict(body)
        skill_id = proto.first_varint(fields, 1, 0)
        hero_id = proto.first_varint(fields, 2, 0)
        one_key = proto.first_varint(fields, 3, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.level_up_hero_skill(player, skill_id, hero_id, one_key)
        if not ok:
            log.info("HeroLvUpSkill rejected skill=%d hero=%d: %s", skill_id, hero_id, err)
            return [Reply(1025, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("HeroLvUpSkill skill=%d hero=%d oneKey=%d -> %s", skill_id, hero_id, one_key, info)
        return [
            Reply(1025, b"", note="hero-skill-level-up"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 490:  # HeroOneKeyStarUp: {1:heroId}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.one_key_star_up(player, hero_id)
        if not ok:
            log.info("HeroOneKeyStarUp rejected hero=%d: %s", hero_id, err)
            return [Reply(491, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("HeroOneKeyStarUp hero=%d -> %s", hero_id, info)
        return [
            Reply(491, b"", note="hero-one-key-star-up"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1031:  # HeroSurmount: {1:heroId, 2:repeated ItemInfo{1:id,2:num}}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        items: list[tuple[int, int]] = []
        for raw in fields.get(2, []):
            if isinstance(raw, (bytes, bytearray)):
                it = proto.as_dict(bytes(raw))
                items.append((proto.first_varint(it, 1, 0), proto.first_varint(it, 2, 0)))
        player = _ensure_player(state)
        ok, err, info = player_data.surmount_hero(player, hero_id, items)
        if not ok:
            log.info("HeroSurmount rejected hero=%d items=%s: %s", hero_id, items, err)
            return [Reply(1032, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("HeroSurmount hero=%d items=%s -> %s", hero_id, items, info)
        return [
            Reply(1032, b"", note="hero-surmount"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 4739:  # OneClickLevelUp_C2S: {1:upType, 2:repeated HeroLevelUpgrade, 3:repeated SkillLevelUpgrade}
        # Round 128（D13 实机入口）：背包「信物」页「一键进阶」→ PopupBox_RapidAdvancement →
        # 「确认进阶」→ 二次确认 → 客户端发 4739（不是旧 490）：
        #   `0801120410040810120410020813` = upType=1, 英雄 16→4★、19→2★。
        # 服务端：英雄逐级将印优先/信物补足；技能逐级技能点+铜钱；先整体预校验再扣。
        fields = proto.as_dict(body)
        up_type = proto.first_varint(fields, 1, 0)
        hero_targets: list[tuple[int, int]] = []
        for raw in fields.get(2, []):
            if isinstance(raw, (bytes, bytearray)):
                it = proto.as_dict(bytes(raw))
                hero_targets.append((proto.first_varint(it, 1, 0), proto.first_varint(it, 2, 0)))
        skill_targets: list[tuple[int, int]] = []
        for raw in fields.get(3, []):
            if isinstance(raw, (bytes, bytearray)):
                it = proto.as_dict(bytes(raw))
                skill_targets.append((proto.first_varint(it, 1, 0), proto.first_varint(it, 2, 0)))
        player = _ensure_player(state)
        ok, err, info = player_data.one_click_level_up(player, hero_targets, skill_targets)
        if not ok:
            log.info(
                "OneClickLevelUp rejected upType=%d heroes=%s skills=%s: %s %s",
                up_type, hero_targets, skill_targets, err, info,
            )
            return [Reply(4740, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "OneClickLevelUp upType=%d heroes=%s skills=%s -> %s",
            up_type, hero_targets, skill_targets, info,
        )
        # 先推 552 让星级/背包/技能点先落地，再回 4740；客户端随后打开 PopupBox_AdvancementSuccess。
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(4740, b"", note="one-click-level-up"),
        ]

    if t == 244:  # ComposeHero: {1:heroId}
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, err, info = hero_recruit.compose_hero(player, hero_id)
        if not ok:
            log.info("ComposeHero rejected hero=%d: %s", hero_id, err)
            return [Reply(245, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("ComposeHero hero=%d -> %s", hero_id, info)
        return [
            Reply(245, b"", note="hero-compose"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1004:  # CombineItem_C2S {1:srcItemId, 2:combineNum} -> 1005
        # Round 127（D13）：CombineItemConf 碎片合成（英雄碎片→英雄卡、信物碎片→通用信物等 1008 行）。
        # 1005 CombineItem_S2C {1:srcItemId, 2:combineNum, 3:targetItem{1:id, 2:num}} + 552。
        fields = proto.as_dict(body)
        src_item_id = proto.first_varint(fields, 1, 0)
        combine_num = proto.first_varint(fields, 2, 0) or 1
        player = _ensure_player(state)
        ok, err, info = player_data.combine_item(player, src_item_id, combine_num)
        if not ok:
            log.info("CombineItem rejected src=%d num=%d: %s", src_item_id, combine_num, err)
            return [Reply(1005, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "CombineItem src=%d x%d -> target=%d x%d (consumed %d)",
            info["src"], info["combineNum"], info["target"], info["targetNum"], info["consumed"],
        )
        payload = (
            proto.vint(1, info["src"])
            + proto.vint(2, info["combineNum"])
            + proto.message(
                3,
                proto.vint(1, info["target"]) + proto.vint(2, info["targetNum"]),
            )
        )
        return [
            Reply(1005, payload, note="combine-item"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 1056:  # BatchGetGridPointInfo_C2S_Msg -> 1057
        player = _ensure_player(state)
        max_monster = int(player_data._monster_max_level(player))
        resp = world.build_grid_point_info_response(body, max_monster)
        log.info(
            "BatchGetGridPointInfo(1056) -> 1057 (%d bytes): maxMonsterLevel=%d, maxResourceLevel=%d",
            len(resp),
            max_monster,
            world.WORLD_PROVINCE_MAX_RESOURCE_LEVEL,
        )
        return [Reply(1057, resp, note="batch-get-grid-point-info")]

    if t == 1743:  # SacredExchangeSkillOpenSkillId_C2S -> 1744
        # Round 85：主城底栏“技能”打开 Menu_HeroSkillListN 时，客户端
        # HeroSkillData.CheckAdvanceSkillNetInfo（HeroSkillData.lua:73）会读
        # heroSkillData.advanceSkillNetInfo.resetTimestamp 做 refreshTime 计算；
        # 登录时客户端发 1743，此前走 generic-empty → resetTimestamp=nil → 算术 nil
        # 报错（"attempt to perform arithmetic on a nil value (local 'refreshTime')"，
        # 技能管理界面 OnCreate 中断）。这里回 1744 {2: repeated skillInfo, 3: resetTimestamp}：
        # skillInfo 为空（圣物兑换技能活动未开放，自建边界）；resetTimestamp 为自建
        # 7 天后（保证 refreshTime 为正，客户端不报错）。协议见 cs_player.pb
        # SacredExchangeSkillOpenSkillId_S2C_Msg {2: skillInfo, 3: resetTimestamp}。
        reset_ts = int(time.time()) + 7 * 86400
        out = proto.vint(3, reset_ts)
        log.info(
            "SacredExchangeSkillOpenSkillId(1743) -> 1744 resetTimestamp=%d (skillInfo empty)",
            reset_ts,
        )
        return [Reply(1744, out, note="sacred-exchange-skill-open")]

    if t == 1804:  # SacredExchangeCollectorHero_C2S -> 1805：传奇殿堂「招募券兑换」
        # Round 89：传奇殿堂-传奇战将「招募券兑换」：消耗 8 个“传说信物”（满阶英雄的多余信物，
        # 客户端 PopupBox_AdvancedExchangeConsume 只列出星阶已满英雄的信物，如 19014 孙武信物 /
        # 19018 曹操信物），获得 传奇英杰招募券(item 2055)×1 + 英雄重置券(item 2056)×1（每 8 个兑 1 次）。
        # 协议：1804 SacredExchangeCollectorHero_C2S {1: repeated SacredExchangeConsumeItemInfo{2: repeated
        # ConsumeItemElem{1:itemId, 2:itemNum, 3:itemType, 4:lockAfterExchange}}}；客户端对
        # SECT_Hero/SECT_Skill 会把 itemId 换成道具配置 subType（英雄 id / 技能 id）→ 这里按
        # HERO_SACRED_ITEM 反查真实信物道具。1805 SacredExchangeCollectorHero_S2C {1: ItemArray itemList}。
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        hero_item_to_hero = {
            int(v): int(k) for k, v in player_data.HERO_SACRED_ITEM.items()
        }  # 道具 id(19014..) -> 英雄 id(14..)

        def _reject(err: str, detail: str = "") -> list[Reply]:
            log.info("SacredExchangeCollectorHero rejected %s %s", err, detail)
            return [Reply(1805, b"", note=err, error_code=1, error_msg=err)]

        need_map: dict[int, int] = {}
        raw_elems = 0
        for raw_info in fields.get(1, []):
            info_f = proto.as_dict(raw_info)
            for raw_elem in info_f.get(2, []):
                elem = proto.as_dict(raw_elem)
                item_id = proto.first_varint(elem, 1, 0)
                num = proto.first_varint(elem, 2, 0)
                item_type = proto.first_varint(elem, 3, 0)
                if num <= 0:
                    continue
                raw_elems += 1
                # 客户端对英雄/技能信物发送的是 subType（英雄 id / 技能 id）；也兼容直接传道具 id。
                real_item: int | None = None
                if item_id in hero_item_to_hero:
                    real_item = int(item_id)
                elif item_type in (1, 3) or int(item_id) in {
                    int(k) for k in player_data.HERO_SACRED_ITEM.keys()
                }:
                    # SECT_Hero=1 / SECT_Hero(3) → itemId 为英雄 id
                    mapped = player_data.HERO_SACRED_ITEM.get(int(item_id))
                    real_item = int(mapped) if mapped is not None else None
                if real_item is None:
                    return _reject("EXCHANGE_ITEM_UNSUPPORTED", f"itemId={item_id} type={item_type}")
                hero_id = hero_item_to_hero.get(real_item, 0)
                hero = player_data._hero_by_id(player, hero_id) if hero_id else None
                if hero is None or int(hero.get("star_level", 1)) < player_data.HERO_STAR_MAX:
                    return _reject("NOT_LEGENDARY_SHARD", f"item={real_item} hero={hero_id}")
                need_map[real_item] = need_map.get(real_item, 0) + int(num)
        total = sum(need_map.values())
        if raw_elems == 0 or total <= 0:
            return _reject("EXCHANGE_EMPTY", "no consume items")
        if total % 8 != 0:
            return _reject("EXCHANGE_COUNT_INVALID", f"total={total} need multiple of 8")
        for item_id, num in need_map.items():
            if player_data.item_count(player, item_id) < num:
                return _reject("ITEM_NOT_ENOUGH", f"item={item_id} need={num} have={player_data.item_count(player, item_id)}")
        times = total // 8
        for item_id, num in need_map.items():
            player_data.add_item(player, item_id, -num)
        granted = [{"id": 2055, "n": times}, {"id": 2056, "n": times}]  # 传奇英杰招募券 / 英雄重置券
        for g in granted:
            player_data.add_item(player, g["id"], g["n"])
        state.store.save(player)
        log.info(
            "SacredExchangeCollectorHero consumed=%s times=%d granted=%s",
            need_map, times, granted,
        )
        reply_body = proto.message(1, player_data._mail_reward_info(granted))
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1805, reply_body, note="sacred-exchange-collector-hero"),
        ]

    if t == 1466:  # GrantAtlasReward_C2S {1:id} -> 1467 GrantAtlasReward_S2C {1:ItemArray items}
        # Round 103（D9）：招募豪礼「进度豪礼」领奖（Menu_HeroCollect 列表项 m_BtnDetail →
        # mgr.hero.Net:RequestCollectGetRewardA2S(qualityCfg.id)，实机抓包 cmd=1466 body=0801）。
        # 校验行存在/完成/未领取 → hasReward=true → 自建奖励发奖（add_item）→ 1467 items +
        # RootAttrNtf（刷新 heroInfo.atlasTask、进度红点 RPK_Hero_Collect_Book）。
        fields = proto.as_dict(body)
        task_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, err, info = player_data.claim_hero_atlas_reward(player, task_id)
        if not ok:
            log.info("GrantAtlasReward rejected id=%s: %s %s", task_id, err, info)
            return [Reply(1467, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("GrantAtlasReward id=%d granted=%s", task_id, info.get("rewards"))
        reply_body = proto.message(1, player_data._mail_reward_info(info["rewards"]))
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1467, reply_body, note=f"grant-atlas-reward id={task_id}"),
        ]

    if t == 1211:  # TransSacredObject2SkillPoint_C2S -> 1212（空 S2C）
        # Round 104（E4）：英雄页顶部技能点「+」→ PopupBox_HeroSkillResolve「兑换技能点」：
        # C2S {1: repeated SacredObject{1:sacredObjectId, 2:num}, 2: coinType}；实机抓包
        # body=10 0f 0a 06 10 01 08 b1 ac 01（帝国币分解 coinType=15 / 铜币分解 coinType=2）。
        # 信物按品质折算技能点（q5 80/q4 40/q3 20/q2 10，帝国币分解 ×2），每枚消耗铜币 50
        # 或帝国币 5；成功后 552 RootAttrNtf 刷新技能点/背包/货币，再回 1212。
        fields = proto.as_dict(body)
        coin_type = proto.first_varint(fields, 2, 0)
        objs: list[tuple[int, int]] = []
        for raw in fields.get(1, []):
            m = proto.as_dict(raw)
            objs.append((proto.first_varint(m, 1, 0), proto.first_varint(m, 2, 0)))
        player = _ensure_player(state)
        ok, err, info = player_data.trans_sacred_to_skill_point(player, objs, coin_type)
        if not ok:
            log.info(
                "TransSacredObject2SkillPoint rejected objs=%s coin=%s: %s %s",
                objs, coin_type, err, info,
            )
            return [Reply(1212, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "TransSacredObject2SkillPoint coin=%s count=%d cost=%d gain=%d consumed=%s skillPoints=%d",
            coin_type, info["count"], info["cost"], info["gain"], info["consumed"], info["skillPoints"],
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1212, b"", note=f"trans-sacred-to-skillpoint gain={info['gain']}"),
        ]

    if t == 1022:  # DecomposeHeroSkill_C2S -> 1023（空 S2C）
        # Round 108（E4b）：DecomposeHeroSkill_C2S {1: repeated SkillItemInfo{1:skillItemId,2:cnt},
        # 2: coinType} -> DecomposeHeroSkill_S2C（空）+ 552。只接受技能卡（2000n，type=70）；
        # 与 1211 共用 trans_sacred_to_skill_point（50 铜币/5 帝国币每张；q2=10/q3=20，帝国币 ×2）。
        # 注：客户端「背包→技能卡→转换技能点」实机走的是 1211；1022 在已加载脚本中未见调用，
        # 本条为协议补齐（仅单测，未实机）。
        import hero_collect_data as _hcd

        fields = proto.as_dict(body)
        coin_type = int(proto.first_varint(fields, 2, 0) or 0)
        items: list[tuple[int, int]] = []
        for raw in fields.get(1, []) or []:
            m = proto.as_dict(raw)
            items.append((proto.first_varint(m, 1, 0), proto.first_varint(m, 2, 0)))
        if coin_type not in (player_data.COIN_COPPER, player_data.COIN_SILVER):
            log.info("DecomposeHeroSkill rejected coinType=%s", coin_type)
            return [Reply(1023, b"", note="COIN_TYPE_INVALID", error_code=1, error_msg="COIN_TYPE_INVALID")]
        if any(int(iid) not in _hcd.SKILL_ITEM_QUALITY for iid, _n in items):
            log.info("DecomposeHeroSkill rejected non-skill items=%s", items)
            return [Reply(1023, b"", note="NOT_SKILL_ITEM", error_code=1, error_msg="NOT_SKILL_ITEM")]
        player = _ensure_player(state)
        ok, err, info = player_data.trans_sacred_to_skill_point(player, items, coin_type)
        if not ok:
            log.info(
                "DecomposeHeroSkill rejected items=%s coin=%s: %s %s", items, coin_type, err, info
            )
            return [Reply(1023, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "DecomposeHeroSkill coin=%s count=%d cost=%d gain=%d consumed=%s skillPoints=%d",
            coin_type, info["count"], info["cost"], info["gain"], info["consumed"], info["skillPoints"],
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1023, b"", note=f"decompose-hero-skill gain={info['gain']}"),
        ]

    if t == 1445:  # NewBieFlow_C2S_Msg {1:int32 id, 2:int32 state} -> 1446 NewBieFlow_S2C_Msg
        # Round 96：1445/1446 是 NewBieFlow 新手引导流程消息（不是 ShortInfo 订阅）。
        # R94 曾把 1446 当 SubscribeEntity_S2C 回 `{1: bytes}`，客户端按 int32 解码失败，
        # 触发「斥候发现协议不一致(1446)」弹窗。正确回复：回显 id/state 作为引导 ACK。
        fields = proto.as_dict(body)
        ack = proto.vint(1, proto.first_varint(fields, 1, 0)) + proto.vint(
            2, proto.first_varint(fields, 2, 0)
        )
        return [Reply(1446, ack, note="newbie-flow-ack")]

    if t == 936:  # SubscribeEntity_C2S_Msg -> 937 SubscribeEntity_S2C_Msg
        # Round 96（H10）：客户端 ShortInfo 订阅请求（实机样本 uid=7116277387、allianceId=0）。
        # 此前 generic-empty 937（无 body）→ PlayerAndAllianceShortInfoMgr.requestNetCallback
        # 读 result.data.players 时 data 为 nil → lua:126 attempt to index a nil value。
        # 回 `{1: SubscribeEntityArray data}`：请求的是本角色时带自己的 PlayerBriefData。
        fields = proto.as_dict(body)
        uids = _packed_ints(fields, 1)
        p = state.player
        out = (
            player_data.build_subscribe_entity_reply(p, uids)
            if p is not None
            else proto.message(1, b"")
        )
        log.info("SubscribeEntity(936) uids=%s -> 937 briefs (%d bytes)", uids, len(out))
        return [Reply(937, out, note="subscribe-entity")]

    if t == 504:  # LordRankOverview_C2S（空）-> 505 {1: repeated PersonalSimpleRankInfo{1:rankId,2:rankNo}}
        # Round 175（H7 排行榜）：主城「排行榜」→ Menu_Rank；客户端用 overview 记录各榜自己的排名。
        # 单机沙盒无其他真实玩家：自建“仅本角色上榜，rankNo=1”⚠️；真实榜单数据仍由 506 提供。
        player = _ensure_player(state)
        rank_ids = [1, 52, 54]
        out = b""
        for rid in rank_ids:
            out += proto.message(1, proto.vint(1, rid) + proto.vint(2, 1))
        log.info("LordRankOverview -> 505 self-rank=1 for rankIds=%s (single-player self-only)", rank_ids)
        return [Reply(505, out, note="rank-overview self rank=1")]

    if t == 506:  # LordRankDetail_C2S {1: rankId, 2: province, 3: extraQueryInfo, 4: seasonFaction} -> 507
        # Round 175（H7 排行榜）：实机 22:00:48 Menu_Rank 发出 `body=4 08341000`
        # = {1: rankId=52 (RIE_RESOURCE_PERSONAL_TERRITORY_POWER), 2: province=0}。
        # 响应：{1: rankId, 2: selfRankInfo DetailRankInfo, 3: repeated rankInfoArray, 4: selfProvinceRank}；
        # DetailRankInfo {1:rankValue, 2:rankNo, 3:profileType(2=PIT_PERSONAL), 4:uid, 8:modifyTime}。
        # 客户端随后经 936 SubscribeEntity 批量取玩家简报（本服仅自己 uid 有简报，见
        # player_data.build_subscribe_entity_reply）→ 单人榜单只含本角色，rankNo=1、selfProvinceRank=1。
        # 实机页签 rankId：个人-势力值=52、个人-战功=57、个人-首占(资源地等级5/6/9…)=59+extraQueryInfo
        # queryOccupyResource.resourceLv、联盟-势力值=11、联盟-战功=58、联盟-战力=5。
        # 自建规则 ⚠️（单机沙盒无其他真实玩家；官方各榜统计/联盟/领地占领未还原）：
        #   - 仅支持个人势力值类 RIE_LORD_POWER(1)/RIE_RESOURCE_PERSONAL_TERRITORY_POWER(52)/
        #     RIE_LORD_BuildingPower(54)：返回本人 1 条，rankValue=totalPower（p.power+发展方略加成），
        #     rankNo=1、selfProvinceRank=1；客户端以 936 取简报渲染“本地领主/九洲/势力值”；
        #   - 联盟榜（5/7/9/11/58/60…，玩家未加入联盟）返回空榜（仅 rankId），UI 显示“您还未加入联盟”；
        #   - 个人战功(57)、首占(59) 等未统计/未实现 → 空榜（UI 显示未上榜/暂无数据），不伪造
        #     首占时间/队伍/总阵亡等占位数据。
        fields = proto.as_dict(body)
        rank_id = int(proto.first_varint(fields, 1, 0) or 0)
        province = int(proto.first_varint(fields, 2, 0) or 0)
        player = _ensure_player(state)
        power = int(getattr(player, "power", 0) or 0) + int(player_data.lord_skill_power_bonus(player) or 0)
        now = int(time.time())
        supported = {1: "lord-power", 52: "territory-power", 54: "building-power"}

        def _entry(rank_no: int, val: int) -> bytes:
            return (
                proto.vint(1, int(val))
                + proto.vint(2, int(rank_no))
                + proto.vint(3, 2)  # PIT_PERSONAL
                + proto.vint(4, int(player.uid))
                + proto.vint(8, now)
            )

        if rank_id not in supported:
            # 联盟榜 / 战功 / 首占 等：空榜（无 selfRankInfo、无条目、selfProvinceRank 缺省 0）
            out = proto.vint(1, rank_id)
            log.info(
                "LordRankDetail rankId=%s province=%s -> empty (single-player; alliance/battle/occupy ranks "
                "not modeled, no fake entries) extra=%s",
                rank_id, province, (proto.first_bytes(fields, 3) or b"").hex(),
            )
            return [Reply(507, out, note=f"rank-detail r{rank_id} empty (not modeled)")]
        e = _entry(1, power)
        out = (
            proto.vint(1, rank_id)
            + proto.message(2, e)  # selfRankInfo
            + proto.message(3, e)  # rankInfoArray（仅本角色）
            + proto.vint(4, 1)  # selfProvinceRank
        )
        log.info(
            "LordRankDetail rankId=%s(%s) province=%s -> self rankNo=1 rankValue=%d uid=%s entries=1 "
            "(single-player self-only leaderboard; rankValue self-built)",
            rank_id, supported[rank_id], province, power, player.uid,
        )
        return [Reply(507, out, note=f"rank-detail r{rank_id} self rank=1 value={power} entries=1")]

    if t == 178:  # UseItem_C2S_Msg {1:id, 2:number, 3:expire} -> 179 UseItem_S2C_Msg
        # Round 97（E3）：背包「使用」按钮（如 7003「1帝国币」1095 个全选）→ 178；
        # 按 ItemConfData type=19 货币类道具扣减并加对应货币，回 179 + 552 RootAttrNtf。
        fields = proto.as_dict(body)
        item_id = proto.first_varint(fields, 1, 0)
        number = proto.first_varint(fields, 2, 0)
        player = state.player
        if player is None:
            return [Reply(179, b"", note="NOT_LOGGED_IN", error_code=1, error_msg="NOT_LOGGED_IN")]
        ok, err = player_data.use_item(player, item_id, number)
        if not ok:
            log.info("UseItem rejected id=%s number=%s err=%s", item_id, number, err)
            return [Reply(179, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info("UseItem id=%s number=%s -> ok (%s)", item_id, number, err)
        reply_body = proto.vint(1, item_id) + proto.vint(2, number)
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(179, reply_body, note=f"use-item-{err}"),
        ]

    if t == 1812:  # ActiveCollectorHero_C2S_Msg {1:heroId} -> 1813 ActiveCollectorHero_S2C_Msg
        # Round 98（D18）：英杰状态激活协议（cs_hero.pb）。置 proto_Hero.isCollectorHero(34)=True，
        # 首次激活发英杰秘宝“自由分配属性点 +10”；回 552 RootAttrNtf + 1813。
        # 说明：客户端 UI 触发点尚未定位（传奇殿堂卡片点击进入 PopupBox_AdvancedHeroPalace；
        # 前往招募的 HRPT_YingJieRecruit 池因客户端 CfgCheck sceneId 未通），本协议目前仅单测。
        fields = proto.as_dict(body)
        hero_id = proto.first_varint(fields, 1, 0)
        player = _ensure_player(state)
        ok, detail = player_data.activate_collector_hero(player, hero_id)
        if not ok:
            log.info("ActiveCollectorHero rejected hero=%s: %s", hero_id, detail)
            return [Reply(1813, b"", note=detail, error_code=1, error_msg=detail)]
        state.store.save(player)
        log.info("ActiveCollectorHero hero=%d -> %s", hero_id, detail)
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1813, b"", note=f"active-collector-hero:{detail}"),
        ]

    if t == 256:  # ResetSkillGroup_C2S_Msg {1:type} -> 257 ResetSkillGroup_S2C + 552
        # Round 116（H11）：发展方略重置（实机 20:48:31 样本 body=2 0802 = {1:2 文化}；
        # 客户端确认框“是否消耗 200帝国币 重置文化？”）。扣 200 帝国币、清空该树已发展节点。
        fields = proto.as_dict(body)
        tree = int(proto.first_varint(fields, 1, 0) or 0)
        player = _ensure_player(state)
        ok, err = player_data.reset_lord_skill_group(player, tree)
        if not ok:
            log.info("ResetSkillGroup rejected tree=%s err=%s", tree, err)
            return [Reply(257, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "ResetSkillGroup tree=%d -> reset (cost silver=%d, silverLeft=%s, learnedLeft=%d)",
            tree,
            player_data.LORD_SKILL_RESET_COST,
            player.coins.get(str(player_data.COIN_SILVER)),
            len(player.lord_skill_learned),
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(257, b"", note=f"reset-skill-group:{tree}"),
        ]

    if t == 260:  # SetSkillGroup_C2S_Msg {1:skillId, 2:isFull} -> 261 SetSkillGroup_S2C + 552
        # Round 116（H11）：发展方略「改良/发展」节点（实机 20:43:17 样本 body=6 08c5d5031000 =
        # {1:60101(野外集训), 2:0}）。校验门槛/同级互斥/前置层后记入 p.lord_skill_learned，
        # 552 RootAttrNtf 的 lordInfo.lordSkillInfo 下发 skillTreeGroup/techLevel/cultureLevel。
        fields = proto.as_dict(body)
        skill_id = int(proto.first_varint(fields, 1, 0) or 0)
        is_full = bool(proto.first_varint(fields, 2, 0) or 0)
        player = _ensure_player(state)
        ok, err = player_data.learn_lord_skill(player, skill_id, is_full=is_full)
        if not ok:
            log.info("SetSkillGroup rejected skill=%s isFull=%s err=%s", skill_id, is_full, err)
            return [Reply(261, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "SetSkillGroup skill=%d isFull=%s -> learned (total=%d)",
            skill_id,
            is_full,
            len(player.lord_skill_learned),
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(261, b"", note=f"set-skill-group:{skill_id}"),
        ]

    if t == 502:  # LordSettingInfoSet_C2S {1:key, 2:value} -> 503 echo + 552
        # Round 107（E4b/D10）：保存领主设置到 p.lord_settings，并在 552 userAttr.settingInfo(45)
        # 回推给客户端；否则客户端的招募自动分解勾选（78/79：1 铜币 / 2 帝国币）不会生效。
        fields = proto.as_dict(body)
        key = int(proto.first_varint(fields, 1, 0) or 0)
        value = int(proto.first_varint(fields, 2, 0) or 0)
        player = _ensure_player(state)
        if not isinstance(getattr(player, "lord_settings", None), dict):
            player.lord_settings = {}
        player.lord_settings[str(key)] = int(value)
        state.store.save(player)
        log.info("LordSettingInfoSet key=%d value=%d -> %s", key, value, player.lord_settings)
        return [
            Reply(503, proto.vint(1, key) + proto.vint(2, value), note=f"lord-setting-{key}={value}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
        ]

    if t == 837:  # HeroTalentUp_C2S {1:heroId, 2:talentId, 3:auto} -> 838
        # Round 147（D15）：当前版本英雄天赋树（统兵之才 8 节点）为“激活式”（proto_HeroTalent.level=1，
        # 无升级入口/无 837 请求）；显式拒绝而非 generic empty，避免客户端误弹成功提示。
        fields = proto.as_dict(body)
        log.info(
            "HeroTalentUp rejected hero=%s talent=%s auto=%s: TALENT_UP_NOT_SUPPORTED",
            proto.first_varint(fields, 1, 0),
            proto.first_varint(fields, 2, 0),
            proto.first_varint(fields, 3, 0),
        )
        return [
            Reply(838, b"", note="TALENT_UP_NOT_SUPPORTED", error_code=1, error_msg="TALENT_UP_NOT_SUPPORTED")
        ]

    if t == 1213:  # ActivateHeroTalent_C2S {1:heroId, 2:talentId, 3:repeated ItemInfo, 4:traitId} -> 1214（空）+ 552
        # Round 147（D15）：英雄天赋（统兵之才 8 节点）激活。
        # 实机抓包：曹操(18) 节点 I `100108121a0608d9b3011002` = talentId=1, heroId=18,
        # items=[{23001,2}]（任意紫色信物×2，一键放入）；前置/等级/颜色按 UI 原文校验（hero_talent.json）。
        fields = proto.as_dict(body)
        hero_id = int(proto.first_varint(fields, 1, 0) or 0)
        talent_id = int(proto.first_varint(fields, 2, 0) or 0)
        items: list[tuple[int, int]] = []
        for raw in fields.get(3, []):
            if isinstance(raw, (bytes, bytearray)):
                it = proto.as_dict(bytes(raw))
                items.append(
                    (int(proto.first_varint(it, 1, 0) or 0), int(proto.first_varint(it, 2, 0) or 0))
                )
        trait_id = int(proto.first_varint(fields, 4, 0) or 0)
        player = _ensure_player(state)
        ok, err, info = hero_talent.activate_talent(player, hero_id, talent_id, items, trait_id)
        if not ok:
            log.info(
                "ActivateHeroTalent rejected hero=%s talent=%s items=%s trait=%s: %s %s",
                hero_id, talent_id, items, trait_id, err, info,
            )
            return [Reply(1214, b"", note=err, error_code=1, error_msg=err)]
        state.store.save(player)
        log.info(
            "ActivateHeroTalent hero=%d talent=%d(%s) items=%s trait=%d -> active=%s count=%d quality=%d specialTrait=%d",
            info["heroId"], info["talentId"], info["name"], info["consumed"], trait_id,
            info["active"], info["count"], info["quality"], info["traitId"],
        )
        # 先 552 让天赋状态/信物数量落地，再回 1214；客户端 1214 成功后弹 PopupBox_HeroTalentActiveSuccess。
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(1214, b"", note=f"talent-activate:{info['talentId']}"),
        ]

    if t in (841, 843):
        # Round 154（D15 后续）：天赋核心协议——841 镶嵌(HeroTalentCorePositionSet)/
        # 843 吞噬升级(HeroTalentCoreEat)。服务端实现+单测；UI 入口未定位（如实 ⚠️）；
        # 自建规则见 hero_talent_core.py；成功回 552 + 空 S2C，失败 error 不存盘。
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        if t == 841:
            info = hero_talent_core.set_core_position(
                player,
                proto.first_varint(fields, 1, 0),
                proto.first_varint(fields, 2, 0),
                proto.first_varint(fields, 3, 0),
            )
            s2c, tag = 842, "talent-core-position-set"
        else:
            foods = [int(x) for x in fields.get(2, [])]
            info = hero_talent_core.eat_core(player, proto.first_varint(fields, 1, 0), foods)
            s2c, tag = 844, "talent-core-eat"
        ok, reason, data = info
        if not ok:
            log.info("TalentCore %s rejected: %s %s", tag, reason, data)
            return [Reply(s2c, b"", note=reason, error_code=1, error_msg=reason)]
        state.store.save(player)
        log.info("TalentCore %s ok: %s", tag, data)
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(s2c, b"", note=tag),
        ]

    if t in (1948, 2936, 1219, 1905):
        # Round 153（D17 剩余）：英雄重置扩展协议——兵种重置(1948)/先天能力重置(2936)/
        # 固有技能重置(1219)/装配技能重置(1905)。服务端实现+单测；UI 入口本轮未定位（如实 ⚠️）；
        # 自建规则见 hero_reset_ext.py；成功回 552 + 空 S2C，失败回 error（不存盘）。
        fields = proto.as_dict(body)
        player = _ensure_player(state)
        if t == 1948:
            info = hero_reset_ext.reset_hero_soldier_type(
                player, proto.first_varint(fields, 1, 0), proto.first_varint(fields, 2, 0)
            )
            s2c, tag = 1949, "reset-hero-soldier-type"
        elif t == 2936:
            info = hero_reset_ext.reset_hero_inborn_ability(player, proto.first_varint(fields, 1, 0))
            s2c, tag = 2937, "reset-hero-inborn-ability"
        elif t == 1219:
            info = hero_reset_ext.reset_inherent_hero_skill(
                player,
                proto.first_varint(fields, 1, 0),
                proto.first_varint(fields, 2, 0),
                proto.first_varint(fields, 3, 0),
            )
            s2c, tag = 1220, "reset-inherent-hero-skill"
        else:
            info = hero_reset_ext.reset_equip_skill(
                player,
                proto.first_varint(fields, 1, 0),
                proto.first_varint(fields, 2, 0),
                proto.first_varint(fields, 3, 0),
            )
            s2c, tag = 1906, "reset-equip-skill"
        ok, reason, data = info
        if not ok:
            log.info("ResetExt %s rejected: %s %s", tag, reason, data)
            return [Reply(s2c, b"", note=reason, error_code=1, error_msg=reason)]
        state.store.save(player)
        log.info("ResetExt %s ok: %s", tag, data)
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf"),
            Reply(s2c, b"", note=tag),
        ]

    if t == 3618:  # DecomposeArms_C2S {1: coreItem ItemArray} -> 3619 {1: itemRet ItemArray}
        # Round 170（D16）：背包装备碎片页签→「分解」→ PopupBox_EquipageRefineResolve →
        # 全部放入/分解 → 实抓 3618 body `0a080a06100308b8f00c`
        # = {1: coreItem ItemArray{items:[{itemId:211000(竹节弓碎片), itemNum:3}]}}。
        # 规则（TextClient Equip_CoreItem_DecomposeRule）：q3→1 熔火石、q4→2 熔火石、
        # q5→20 熔火石+20 乌金陨铁；扣除碎片入包材料 → 3619 itemRet + 552。
        player = _ensure_player(state)
        info = equip_arms.decompose_arms(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info("DecomposeArms rejected: %s consume=%s", info.get("error"), info.get("consume"))
            return [Reply(3619, b"", note=str(info.get("error") or "decompose-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info("DecomposeArms ok consume=%s ret=%s", info.get("consume"), info.get("ret"))
        return [
            Reply(3619, info["body"], note=f"decompose-arms consume={info.get('consume')} ret={info.get('ret')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(decompose arms)"),
        ]

    if t == 3620:  # EquipArms_C2S -> 3621（空 ack；552 同步 heroArmsInfo + hero 装备字段）
        # Round 159（D16）：英雄页装备槽（「尚无天赋」横幅右侧剑形 +，30 级解锁）→ Menu_Equipage
        # （英雄上下文）→「装配」→ 实抓 3620 `10020812` = {1: heroId=18 曹操, 2: uniqueId=2 百里剑}。
        # 规则/字段见 server/equip_arms.py 头注释（自建：等级≥30、每英雄一件、改绑自动卸旧）。
        player = _ensure_player(state)
        info = equip_arms.equip(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info("EquipArms rejected hero=%s uid=%s: %s", info.get("hero_id"), info.get("unique_id"), info.get("error"))
            return [Reply(3621, b"", note=str(info.get("error") or "equip-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "EquipArms ok hero=%s uid=%s confId=%s teamType=%s heroIndex=%s prevArm=%s prevHero=%s removed=%s unequip=%s",
            info.get("hero_id"),
            info.get("unique_id"),
            info.get("confId"),
            info.get("team_type"),
            info.get("hero_index"),
            info.get("prev_arm_uid"),
            info.get("prev_hero_id"),
            info.get("removed"),
            bool(info.get("unequip")),
        )
        return [
            Reply(3621, b"", note=f"equip-arms hero={info.get('hero_id')} uid={info.get('unique_id')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(equip arms)"),
        ]

    if t == 3659:  # ResetArms_C2S {1: armsId} -> 3660 {1: itemRet, 2: itemRetRefining}
        # Round 161（D16）：装备详情左下重置图标 → PopupBox_EquipageResetRight →「重置」→ 确认 → 实抓
        # 3659 body `0802` = {1: armsId=2}；成功弹 PopupBox_EquipageResetSucc（显示返还道具）。
        # 自建：itemRetRefining=usingCoreInfo.coreItemInfo；itemRet=curveInfo.totalCurveCosts；清空培养字段并返还入包。
        player = _ensure_player(state)
        info = equip_arms.reset_arm(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info("ResetArms rejected armsId=%s: %s", info.get("arms_id"), info.get("error"))
            return [Reply(3660, b"", note=str(info.get("error") or "reset-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "ResetArms ok armsId=%s confId=%s itemRet=%s itemRetRefining=%s",
            info.get("arms_id"),
            info.get("confId"),
            info.get("itemRet"),
            info.get("itemRetRefining"),
        )
        return [
            Reply(3660, info["body"], note=f"reset-arms uid={info.get('arms_id')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(reset arms)"),
        ]

    if t == 3649:  # StartCurve_C2S（雕纹开始）{1: armId} -> 3650 {2: mapId} + 552
        # Round 176（D16 雕纹）：装备详情「雕纹」→ PopupBox_EquipageCarveExchange（当前雕纹次数/
        # 消耗 熔火石100+乌金陨铁20/「进入雕纹」）→ 实抓 3649 `body=2 0801`（armId=1）→
        # 3650 StartCurve_S2C {2: mapId} → Menu_EquipageCarve 读 arm.curveInfo.currentCurve.mapId
        # 取 ArmCurveMapPointConfData 地图（缺 currentCurve 报 Menu_EquipageCarve.lua:306 nil）。
        # 规则/边界见 server/equip_curve.py 头注释（自建：随机地图 1..12、赠 13~20 刀/上限 20、
        # 消耗=ArmCurveCostConfData 按品质行+curveTimes 档）。
        player = _ensure_player(state)
        info = equip_curve.start_curve(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "StartCurve rejected armsId=%s: %s cost=%s",
                info.get("arms_id"), info.get("error"), info.get("cost"),
            )
            return [Reply(3650, b"", note=str(info.get("error") or "start-curve-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "StartCurve ok armsId=%s confId=%s quality=%s mapId=%s curveTimes=%s cost=%s pen=%s/%s startPoint=%s",
            info.get("arms_id"), info.get("confId"), info.get("quality"), info.get("map_id"),
            info.get("curve_times"), info.get("cost"), info.get("pen_num"), info.get("max_pen_num"),
            info.get("start_point"),
        )
        # 先 552 再 3650：客户端收到 3650 立即打开 Menu_EquipageCarve，InitListCarveItem 直接读
        # arm.curveInfo.currentCurve.mapId（顺序反了会 pointCfg nil；实机 22:19 验证）。
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(start curve)"),
            Reply(3650, info["body"], note=f"start-curve u{info.get('arms_id')} map={info.get('map_id')}"),
        ]

    if t == 3653:  # CurvePoint_C2S {1: armId, 2: pointId} -> 3654 {1: success, 2: curveEnd} + 552
        # Round 176（D16 雕纹）：雕纹地图点击节点 → 实抓 `3653`（armId, pointId）→ 3654
        # {1: success bool, 2: curveEnd bool}；服务端校验前置节点（ArmCurveMapPointConfData pre）与
        # penNum、扣 1 刀、写 currentCurve.pointState/effect、汇总 totalEffect → 3654 + 552。
        player = _ensure_player(state)
        info = equip_curve.curve_point(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "CurvePoint rejected armsId=%s pointId=%s: %s active=%s",
                info.get("arms_id"), info.get("pointId"), info.get("error"), info.get("active"),
            )
            return [Reply(3654, proto.boolean(1, False), note=str(info.get("error") or "curve-point-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "CurvePoint ok armsId=%s confId=%s mapId=%s pointId=%s pen=%s/%s curveEnd=%s active=%s totalAttrs=%s",
            info.get("arms_id"), info.get("confId"), info.get("map_id"), info.get("point_id"),
            info.get("pen_num"), info.get("max_pen_num"), info.get("curve_end"),
            info.get("active"), info.get("total_attrs"),
        )
        out = proto.boolean(1, bool(info.get("success", True)))
        if info.get("curve_end"):
            out += proto.boolean(2, True)
        return [
            Reply(3654, out, note=f"curve-point u{info.get('arms_id')} p{info.get('point_id')} end={bool(info.get('curve_end'))}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(curve point)"),
        ]

    if t == 3680:  # ComposeStone_C2S {2: repeated ComposeStoneItem{1:stoneId1,2:stoneId2}} → 3681 {3:resItems} + 552
        # Round 180（D16 符文石）：铁匠铺→「符文石合成」→ Menu_EquipageCameoSynthesis；实抓
        # `3680 seq=34 body=6 120408031006`（pairs=[{1:3,2:6}]）。结果 rank/词条数按官方配置
        # ArmsStoneComposeConfData / ArmsStoneEntriesComposeConfData 权重自建 ⚠️；新石入包，先发 552
        # 再发 3681（客户端 3681 回调按 newStoneId 从用户数据取新石渲染结果页）。desc=ComposeResult0 文本 key。
        player = _ensure_player(state)
        info = equip_stone.compose_stone(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info("ComposeStone rejected pairs=%s: %s", info.get("pairs"), info.get("error"))
            return [Reply(3681, b"", note=str(info.get("error") or "compose-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        res_items = b""
        for r in info.get("results") or []:
            item = proto.vint(1, int(r.get("newStoneId", 0) or 0)) + proto.string(2, str(r.get("desc") or ""))
            res_items += proto.message(3, item)
        log.info(
            "ComposeStone ok consumed=%s results=%s stones_left=%d",
            info.get("consumed"),
            [(r.get("newStoneId"), r.get("tid"), r.get("showId"), r.get("rank"), r.get("properties")) for r in (info.get("results") or [])],
            len(player.stones or []),
        )
        return [
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(compose stone)"),
            Reply(3681, res_items, note=f"compose-stone new={[r.get('newStoneId') for r in (info.get('results') or [])]}"),
        ]

    if t == 3682:  # DecomposeStone_C2S {1: repeated stoneId(packed)} → 3683 {1:num} + 552（符文石分解）
        # Round 180（D16 符文石）：背包→符文石→「批量分解」→ PopupBox_EquipageCameoResolve → 分解；
        # 实抓 23:55:10 `3682 seq=65 body=4 0a020201`（stoneIds=[2,1]）。配置 StoneDecomposeConfData
        # rank→铜币 1000/2000/5000/10000；3683 num=合计铜币，铜币加 coins["2"]（COIN_COPPER）。自建 ⚠️。
        player = _ensure_player(state)
        info = equip_stone.decompose_stone(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "DecomposeStone rejected stoneIds=%s: %s", info.get("stoneIds"), info.get("error"),
            )
            return [Reply(3683, proto.vint(1, 0), note=str(info.get("error") or "decompose-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "DecomposeStone ok stoneIds=%s num=%s coin_key=%s coin_added=%s stones_left=%d",
            info.get("stone_ids"), info.get("num"), info.get("coin_key"), info.get("coin_added"),
            len(player.stones or []),
        )
        return [
            Reply(3683, proto.vint(1, int(info.get("num", 0) or 0)), note=f"decompose-stone ids={info.get('stone_ids')} num={info.get('num')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(decompose stone)"),
        ]

    if t == 3684:  # SetAutoDecomposeStone_C2S {1:autoDecompose bool} → 3685（空）+ 552（符文石自动分解开关）
        # Round 180（D16 符文石）：仅记录 `stone_auto_decompose` 并经 552 stoneInfo.autoDecompose(2) 下发；
        # 自动分解实际触发未实现（符文石获取途径未做）⚠️。
        player = _ensure_player(state)
        info = equip_stone.set_auto_decompose(player, proto.as_dict(body))
        state.store.save(player)
        log.info("SetAutoDecomposeStone ok autoDecompose=%s", info.get("auto_decompose"))
        return [
            Reply(3685, b"", note=f"set-auto-decompose {info.get('auto_decompose')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(auto decompose)"),
        ]

    if t == 3686:  # ChangeStoneLockState_C2S {1:stoneId, 2:state bool} → 3687（空）+ 552（符文石锁定/解锁）
        # Round 180（D16 符文石）：背包符文石页选中石→右下锁按钮；实抓 23:54:31 `3686 seq=57 body=4 10010802`
        # = {1:stoneId=2, 2:state=true}。锁定后不可镶嵌（STONE_LOCKED）、不可分解。
        player = _ensure_player(state)
        info = equip_stone.change_lock_state(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "ChangeStoneLockState rejected stoneId=%s: %s", info.get("stoneId"), info.get("error"),
            )
            return [Reply(3687, b"", note=str(info.get("error") or "lock-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info("ChangeStoneLockState ok stoneId=%s locked=%s", info.get("stone_id"), info.get("locked"))
        return [
            Reply(3687, b"", note=f"change-stone-lock {info.get('stone_id')} locked={info.get('locked')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(change stone lock)"),
        ]

    if t == 3678:  # MountStone_C2S {1:armsId, 2:slotIdx, 3:stoneId, 4:opType} → 3679（空）+ 552（符文石镶嵌/卸下）
        # Round 179（D16 符文石/Cameo）：装备详情「符文石」3 槽 → PopupBox_EqiupageCameoChange 选石 →
        # ReqMountStoneA2S{armsId, slotIdx, stoneId, opType}（卸下 opType=1；r179mem 反汇编）。
        # 规则见 equip_stone.mount_stone（自建 ⚠️：官方服务端处理未抓到）；失败 3679 errorCode=1 不改档。
        player = _ensure_player(state)
        info = equip_stone.mount_stone(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "MountStone rejected armsId=%s slot=%s stoneId=%s opType=%s: %s",
                info.get("arms_id"), info.get("slotIdx"), info.get("stoneId"), info.get("op_type"),
                info.get("error"),
            )
            return [Reply(3679, b"", note=str(info.get("error") or "mount-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "MountStone ok armsId=%s slot=%s stoneId=%s opType=%s replaced=%s removed=%s mounts=%s",
            info.get("arms_id"), info.get("slot_idx"), info.get("stone_id"), info.get("op_type"),
            info.get("replaced"), info.get("removed"), info.get("mounts"),
        )
        return [
            Reply(3679, b"", note=f"mount-stone u{info.get('arms_id')} slot{info.get('slot_idx')} stone{info.get('stone_id')} op{info.get('op_type')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(mount stone)"),
        ]

    if t == 3698:  # UnlockMilestoneCurveTimes_C2S {1: armsId} → 3699（空）+ 552（免费继承 unlockedTimes+1）
        # Round 178（D16 雕纹）：弹窗「免费继承」实抓 22:53:21 `3698 seq=73 body=2 0801`（{1:armsId=1}）。
        # 规则见 equip_curve.unlock_milestone_curve_times：unlockedTimes < min(curveTimes, carveMaxTimes) 时
        # unlockedTimes += 1（自建 ⚠️：官方服务端 3698 处理未抓到）；失败 3699 errorCode=1 不改档。
        player = _ensure_player(state)
        info = equip_curve.unlock_milestone_curve_times(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "UnlockMilestoneCurveTimes rejected armsId=%s: %s",
                info.get("arms_id"), info.get("error"),
            )
            return [Reply(3699, b"", note=str(info.get("error") or "unlock-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "UnlockMilestoneCurveTimes ok armsId=%s unlockedTimes=%s/%s curveTimes=%s maxTimes=%s",
            info.get("arms_id"), info.get("unlocked_times"), info.get("limit"),
            info.get("curve_times"), info.get("max_times"),
        )
        return [
            Reply(3699, b"", note=f"unlock-milestone-curve-times u{info.get('arms_id')} unlocked={info.get('unlocked_times')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(unlock milestone curve)"),
        ]

    if t == 3655:  # InheritArm_C2S（拓印）{1: srcId, 2: targetId, 3: itemCore?} -> 3656(空) + 552
        # Round 174（D16）：装备详情左下「拓印」→ PopupBox_EquipageChange（当前装备/目标装备/
        # 选择同品质装备/消耗材料 熔火石1200 乌金陨铁240）→ 确认弹窗 → 实抓
        # `body=4 08011006` = {1: srcId=1(百里剑), 2: targetId=6(丈八蛇矛辟岳)}，客户端不传 itemCore。
        # 规则见 server/equip_arms.py::inherit_arm（同品质、源已培养、消耗=目标 conf inheritCost
        # HeroArmsConf f7、目标已培养先自动重置返还、养成 100% 迁移并清空源）→ 3656 空 ack + 552。
        player = _ensure_player(state)
        info = equip_arms.inherit_arm(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "InheritArm rejected src=%s target=%s: %s (cost=%s)",
                info.get("arms_id"), info.get("target_id"), info.get("error"), info.get("cost"),
            )
            return [Reply(3656, b"", note=str(info.get("error") or "inherit-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "InheritArm ok src=%s(%s) target=%s(%s) cost=%s copied=%s autoReset=%s itemCore=%s",
            info.get("arms_id"), info.get("src_name", ""),
            info.get("target_id"), info.get("tgt_name", ""),
            info.get("cost"), info.get("copied"), info.get("auto_reset"), info.get("item_core"),
        )
        return [
            Reply(3656, b"", note=f"inherit-arms s{info.get('arms_id')}-t{info.get('target_id')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(inherit arms)"),
        ]

    if t == 3674:  # Refining_C2S {1: armsId, 2: repeated ItemInfo coreItem} -> 3675(空) + 552
        # Round 173（D16）：装备详情「精炼」→ Menu_EquipageRefine 节点图 → 点节点 →「精炼」→
        # PopupBox_EquipageRefineWeapon（装备碎片背包/精炼消耗/一键放入）→ 选择碎片 →
        # 实抓 21:03:08 3674 body `08011206100108eaf00c`
        # = {1: armsId=1(百里剑), 2: [{1: itemId=211050(百里剑碎片), 2: num=1}]}。
        # 规则见 server/equip_arms.py::refining（ArmsRefiningConfig 线性节点链；costType1 同名碎片、
        # costType2 同品阶碎片；写 refiningInfo(curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining)
        # → 3675 空 ack + 552；3659 重置按 usingCoreInfo 原样返还）。
        player = _ensure_player(state)
        info = equip_arms.refining(player, proto.as_dict(body))
        if not info.get("ok"):
            log.info(
                "Refining rejected armsId=%s node=%s: %s",
                info.get("arms_id"), info.get("node_id"), info.get("error"),
            )
            return [Reply(3675, b"", note=str(info.get("error") or "refining-rejected"), error_code=1, error_msg=str(info.get("error") or ""))]
        state.store.save(player)
        log.info(
            "Refining ok armsId=%d(%s) confId=%d node=%d(%s) costType=%d costNum=%d consume=%s left=%s curNode=%d full=%s",
            info.get("arms_id"), info.get("arm_name", ""), info.get("confId", 0),
            info.get("node_id", 0), info.get("node_name", ""),
            info.get("cost_type", 0), info.get("cost_num", 0),
            info.get("consume"), info.get("left"), info.get("cur_node", 0), info.get("is_full"),
        )
        return [
            Reply(3675, b"", note=f"refining-u{info.get('arms_id')}-n{info.get('node_id')}"),
            Reply(ROOT_ATTR_NTF, player_data.build_root_attr_ntf(player), ntf=True, note="RootAttrNtf(refining arms)"),
        ]

    if t == 3989:  # GetShowTimeArms_C2S (空) -> 3990 {1: repeated int32 armsId}
        # Round 151（D16）：装备列表/详情/锻造场景的 3D 展示轮询 GetShowTimeArms。
        # 实机：R150 窗口客户端发 3989 共 180 次（每次开装备列表/详情/锻造台时轮询），服务端原回
        # generic-empty 3990（无 armsId）→ 客户端 `WeaponSceneCtrl.GetWeaponModel` 报错、列表里 3D
        # 展示为占位铁砧。这里按已拥有装备回 confId（去重、保持获得顺序），供 3D 展示取模型/配置。
        player = _ensure_player(state)
        arms = player.hero_arms if isinstance(getattr(player, "hero_arms", None), list) else []
        ids: list[int] = []
        for a in arms:
            if not isinstance(a, dict):
                continue
            try:
                cid = int(a.get("confId", 0) or 0)
            except Exception:
                continue
            if cid > 0 and cid not in ids:
                ids.append(cid)
        _last = _SHOWTIME_LAST.get(int(getattr(player, "uid", 0) or 0))
        if _last != tuple(ids):
            _SHOWTIME_LAST[int(getattr(player, "uid", 0) or 0)] = tuple(ids)
            log.info("GetShowTimeArms -> 3990 armsId=%s (owned arms=%d)", ids, len(arms))
        return [Reply(3990, proto.packed_varints(1, ids), note=f"show-time-arms n={len(ids)}")]

    # ---- generic fallback: known request whose response may stay empty ------
    s2c = _PAIRS.get(t)
    if s2c is not None:
        log.info("generic empty reply for %s (%d) -> %d", _name(t), t, s2c)
        return [Reply(s2c, b"", note="generic-empty")]

    log.warning("unhandled C2S type=%d body=%s", t, body[:120].hex())
    return []
