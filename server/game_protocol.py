"""Game-layer messages for the local backend (CSHeader + protobuf body)."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Any

import proto


# ProtoId values recovered from the game's generated Lua ProtoId table.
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

# common.pb: DirsvrStateType
DIRSVR_LOOSE = 1


@dataclass
class GameFrame:
    header_type: int
    seq_id: int
    error_code: int
    error_msg: str
    client_ts: int
    raw_header: dict[int, list[Any]]
    body: bytes
    tag: int = 0


def decode_game_frame(payload: bytes) -> GameFrame:
    if len(payload) < 2:
        raise ValueError("short game packet")
    # The game payload is a sequence of tagged sub-frames:
    #   u8 tag | u8 head_len | <head protobuf> | <body>
    # Official captures use tag 0x00 for normal messages, 0x20 for the
    # EntityMoveNtf(2302) batch and 0x40 for WorldEntityNtf(994) full-entity
    # snapshots.  The legacy encoding was a u16 big-endian head_len, which is
    # byte-identical for tag 0x00 and head_len < 256.
    tag = payload[0]
    if tag in (0x00, 0x20, 0x40) and 0 < payload[1] <= 64:
        head_len = payload[1]
    else:
        head_len = int.from_bytes(payload[:2], "big")
    if head_len <= 0 or 2 + head_len > len(payload):
        raise ValueError(f"bad game header length {head_len}")
    head = payload[2 : 2 + head_len]
    body = payload[2 + head_len :]
    fields = proto.as_dict(head)
    return GameFrame(
        header_type=proto.first_varint(fields, 1),
        seq_id=proto.first_varint(fields, 2),
        error_code=proto.first_varint(fields, 3),
        error_msg=(proto.first_bytes(fields, 4) or b"").decode("utf-8", "replace"),
        client_ts=proto.first_varint(fields, 5),
        raw_header=fields,
        body=body,
        tag=tag,
    )


def encode_game_frame(
    header_type: int,
    seq_id: int,
    body: bytes,
    *,
    error_code: int = 0,
    error_msg: str = "",
    server_ts: int | None = None,
    client_ts: int | None = None,
    tag: int = 0,
) -> bytes:
    head = bytearray()
    head += proto.vint(1, header_type)
    head += proto.vint(2, seq_id)
    if error_code:
        head += proto.vint(3, error_code)
    if error_msg:
        head += proto.string(4, error_msg)
    if client_ts is not None:
        head += proto.vint(5, client_ts)
    head += proto.vint(6, int(time.time() * 1000) if server_ts is None else server_ts)
    if len(head) > 255:
        raise ValueError(f"game header too long ({len(head)} bytes)")
    return bytes([tag & 0xFF, len(head)]) + bytes(head) + body


def _stable_game_uid(openid: str) -> int:
    # Small positive 64-bit id; 53-bit safe for Lua numbers as well.
    digest = hashlib.sha256(("uid:" + openid).encode("utf-8")).digest()
    return 1_000_000 + int.from_bytes(digest[:6], "big") % 9_000_000_000


def build_svr_info(
    *,
    svr_id: str = "1",
    zone_id: int = 1,
    svr_ip: str = "127.0.0.1",
    svr_back_ip: str = "",
    svr_port: str = "12101",
    name: str = "本地测试服",
    zone_open_time: int | None = None,
    story_id: int = 1004,
    state: int = DIRSVR_LOOSE,
) -> bytes:
    if zone_open_time is None:
        zone_open_time = int(time.time()) - 3600
    out = bytearray()
    out += proto.string(1, svr_id)
    out += proto.string(2, svr_ip)
    if svr_back_ip:
        out += proto.string(3, svr_back_ip)
    out += proto.string(4, svr_port)
    out += proto.string(5, name)
    out += proto.vint(6, state)
    out += proto.vint(7, zone_id)
    out += proto.vint(8, zone_open_time)
    out += proto.vint(11, story_id)
    out += proto.vint(12, zone_id)
    out += proto.vint(13, 1)
    return bytes(out)


def build_account_info(
    *,
    openid: str,
    display_name: str,
    zone_id: int = 1,
    zone_open_time: int | None = None,
    virtual_zone_id: int = 1,
) -> bytes:
    now_ms = int(time.time() * 1000)
    if zone_open_time is None:
        zone_open_time = int(time.time()) - 3600
    out = bytearray()
    out += proto.string(1, openid)
    out += proto.vint(2, _stable_game_uid(openid))
    out += proto.vint(3, zone_id)
    out += proto.string(4, display_name)
    out += proto.string(5, "")
    out += proto.vint(6, 0)
    out += proto.vint(7, 0)
    out += proto.vint(8, zone_open_time)
    out += proto.boolean(9, True)
    out += proto.vint(10, 0)
    out += proto.string(11, "1")
    out += proto.vint(12, 1)
    out += proto.vint(13, now_ms)
    out += proto.vint(14, now_ms)
    out += proto.vint(16, virtual_zone_id)
    return bytes(out)


def build_dir_server_list_response(
    *,
    openid: str,
    display_name: str = "本地领主",
    svr_ip: str = "127.0.0.1",
    svr_port: str = "12101",
) -> bytes:
    svr = build_svr_info(svr_ip=svr_ip, svr_port=svr_port)
    account = build_account_info(openid=openid, display_name=display_name)
    body = bytearray()
    body += proto.message(1, svr)  # allSvrList
    body += proto.message(2, account)  # allAccountList
    body += proto.packed_varints(3, [1])  # suggestZoneIdList
    body += proto.vint(8, 1)  # svrCnt
    body += proto.vint(13, 1)  # storyServerCnt
    return bytes(body)


def build_login_response(
    *,
    uid: int,
    zone_id: int = 1,
    zone_open_time: int | None = None,
) -> bytes:
    """Minimal Login_S2C_Msg for entering the local city scene."""
    if zone_open_time is None:
        zone_open_time = int(time.time()) - 3600
    out = bytearray()
    out += proto.vint(3, zone_id)  # zoneId
    out += proto.vint(4, 1)  # sceneId (inner city)
    out += proto.vint(5, 20)  # aoiWith
    out += proto.vint(6, 20)  # aoiHeight
    out += proto.vint(7, 30)  # heartBeatSeconds
    out += proto.vint(8, uid)  # uid
    # terrainVersion: the client compares this against its own WildVersion
    # (outside.tba: "Wild Terrain Version not match: # Client = 817").
    # 817 matches the 1.28.0.66 client's world terrain data; 1 made the world
    # map stop at a version-mismatch dialog instead of loading Outside.
    out += proto.vint(9, 817)  # terrainVersion / WildVersion
    out += proto.string(10, "本地测试服")  # zoneName
    out += proto.string(11, "business")  # deployFor
    out += proto.vint(13, zone_open_time)  # zoneOpenTimeSec
    # resourceLandVersion: compared against OutsideResLandConfData version
    # ("Outside Resources Version not match: # Client = 1697231488").
    out += proto.vint(17, 1697231488)  # resourceLandVersion
    out += proto.boolean(18, True)  # isGmEnable
    out += proto.boolean(19, False)  # isAuditServer
    out += proto.boolean(20, False)  # isPayTokenValid
    out += proto.boolean(25, False)  # qqConnect
    out += proto.boolean(26, True)  # toggleShortSplash
    out += proto.vint(27, 0)  # InnerCitySceneConfId
    out += proto.boolean(28, False)  # isMixPlatform
    out += proto.boolean(30, False)  # compatibleComponentProtocol
    out += proto.boolean(35, True)  # isBusiness
    out += proto.string(39, "本地领主")  # heroName
    # stateCityBornInfo: the client stores this as the birth-state table and
    # uses the SCBS_Recommend entry as the suggested starting province.
    for state_id in range(1, 11):
        status = 1 if state_id == 1 else 0  # SCBS_Recommend / SCBS_None
        out += proto.message(22, proto.vint(1, state_id) + proto.vint(2, status))
    # PlayerStoryInfo.  Without this the stock client does not build
    # systemCfgData and CheckReplaceSplace throws on a nil table.
    story = bytearray()
    story += proto.vint(1, 1004)  # storyId
    story += proto.vint(2, 1)  # seasonTemplateId
    story += proto.vint(3, zone_id)  # excelVitualZoneId
    story += proto.vint(4, 1024)  # gridWidth
    story += proto.vint(5, 1024)  # gridHeight
    story += proto.vint(6, 1)  # seasonId
    story += proto.vint(8, 0)  # seasonServerType
    out += proto.message(23, bytes(story))
    return bytes(out)


def build_root_attr_ntf(
    *,
    uid: int,
    client_features: dict[str, str] | None = None,
) -> bytes:
    """Initial RootAttrNtf with a featureUnlock query table.

    The stock login task reads userAttr.query.featureUnlock.clientFeatures
    while checking splash replacement, so this notification is sent before
    Login_S2C.
    """
    features = client_features or {"SplashVideoExpireTime": "0"}
    feature_unlock = bytearray()
    for key, value in features.items():
        client_feature = proto.string(1, key) + proto.string(2, value)
        entry = proto.string(1, key) + proto.message(2, client_feature)
        feature_unlock += proto.message(5, entry)
    # proto_NewbieInstance (userAttr field 38): mark the tutorial as finished so
    # the login task goes to the city instead of the newbie raid campaign.
    newbie_instance = proto.boolean(3, True) + proto.boolean(4, True)  # newbieOver, skipNewbie
    # proto_UserWorldInfo (userAttr field 6): an existing born province makes the
    # initial process skip the "choose starting state" screen.
    world_info = (
        proto.vint(21, 1)  # province
        + proto.vint(23, 1)  # bornProvince
    )
    user_attr = (
        proto.vint(1, uid)
        + proto.message(6, world_info)
        + proto.message(37, bytes(feature_unlock))
        + proto.message(38, newbie_instance)
    )
    root_attr = proto.message(1, user_attr)
    return proto.message(1, root_attr)


def first_request_field(body: bytes, field: int, default: bytes = b"") -> bytes:
    fields = proto.as_dict(body)
    value = proto.first_bytes(fields, field)
    return default if value is None else value
