"""Big-world (OutsideScene) entity synchronisation, aligned with official captures.

The layout below was cross-checked against decrypted official 1.28 TGCP traffic
(``analysis/pcap_tgcp_decode.py`` + ``analysis/proto_decode.py``):

* ``userAttr.worldInfo.currentScenePos`` is
  ``proto_WorldPosition{zoneId=1141, sceneId=1, x=75100, y=31500}``.  The
  client's map HUD renders this as grid coordinate ``375,157`` (200 world
  units per cell), so the city sits inside the real big-world map area.
* ``WorldEntityNtf(994)`` full snapshots carry
  ``proto_WorldEntityAttr.compatibleComponentMap`` (field 51), where the
  component field numbers are the ``EntityComponentType`` values themselves
  (1 city, 3 monster, 201 baseCombatComponent, 202 defendGroupComponent,
  203 wallComponent, 205 troopComponent, 206 positionComponent,
  207 moveComponent, 208 behaviorComponent, 209 groupComponent, ...).
  They are sent as a ``0x40``-tagged sub-frame (tag byte + head length byte +
  game header + body).
* ``sceneUserAttr.castleEntity`` inside ``RootAttrNtf(552)`` instead uses the
  generic ``componentMap`` (field 50) with ``ComponentMapEntry{key, value}``
  where ``value`` is a ``proto_EntityComponentValue`` (componentType +
  componentUnion keyed by the same component number).

``proto_CompatibleEntityComponent`` and ``proto_EntityComponentUnion`` live in
``analysis/apk_net_pb/attr_combine.pb``; the field names/numbers can be dumped
with ``python analysis/proto_decode.py --dump proto_CompatibleEntityComponent``.
"""
from __future__ import annotations

import os
import time
from typing import Any

import proto

# ---- protocol ids / frame tags --------------------------------------------
WORLD_ENTITY_NTF = 994
SCENE_EVENT_NTF = 995
IN_VIEW_ENTITY_LIST_NTF = 1415
FOG_MAP_GET_NTF = 695
#: sub-frame tag used by the server for full entity snapshot batches (994)
WORLD_FULL_ENTITY_TAG = 0x40

# ---- BatchGetGridPointInfo (1056 -> 1057) ---------------------------------
#: C2S 1056 {@1: repeated proto_WorldGrid{1 zoneId,2 sceneId,3 gridx,4 gridy}}
#: S2C 1057 {@1: repeated CSWorldGridInfo{1 grid,2 belongCityId,3 belongProvinceConfId},
#:           @2: maxMonsterLevel, @3: maxResourceLevel}
#: 打野搜索面板打开时客户端会请求当前城格；1057 的 gridInfoArray /
#: maxMonsterLevel / maxResourceLevel 写入 outsideMap，并驱动
#: PopupBox_Search 的 RefreshMaxSearchLevel →「当前最高可挑战」/等级滑条。
#: 大世界州/省配置：BigWorldProvinceConfData.pbin 10 行，f4..f8 为
#: foodLevel/woodLevel/stoneLevel/goldenLevel/rareLevel（均为 15），f10/f11 为
#: 中心格（用于按最近中心归属省份；实测 s1004 城格 (1310,1332) 属于 10）。
WORLD_PROVINCE_CENTERS: tuple[tuple[int, int, int], ...] = (
    (1, 200, 860),
    (2, 1150, 233),
    (3, 2200, 440),
    (4, 2200, 1750),
    (5, 1400, 2150),
    (6, 400, 2100),
    (7, 900, 800),
    (8, 1900, 1200),
    (9, 1000, 1600),
    (10, 1350, 1111),
)
WORLD_PROVINCE_MAX_RESOURCE_LEVEL = 15
WORLD_BELONG_CITY_ID = 200380


def grid_province_conf_id(gridx: int, gridy: int) -> int:
    """Return belongProvinceConfId for a big-world cell (nearest province centre)."""
    best = min(
        WORLD_PROVINCE_CENTERS,
        key=lambda t: (t[1] - int(gridx)) ** 2 + (t[2] - int(gridy)) ** 2,
    )
    return int(best[0])


def build_grid_point_info_response(
    body: bytes,
    max_monster_level: int,
    max_resource_level: int = WORLD_PROVINCE_MAX_RESOURCE_LEVEL,
) -> bytes:
    """Reply to ``BatchGetGridPointInfo_C2S_Msg(1056)`` with 1057.

    Echo each requested ``proto_WorldGrid`` and attach its province/city
    ownership plus the current max searchable monster/resource levels.
    """
    fields = proto.as_dict(body)
    out = bytearray()
    for raw in fields.get(1, []):
        if not isinstance(raw, (bytes, bytearray)):
            continue
        g = proto.as_dict(bytes(raw))
        zone_id = int(proto.first_varint(g, 1, 0) or 0)
        scene_id = int(proto.first_varint(g, 2, 0) or 0)
        gx = int(proto.first_varint(g, 3, 0) or 0)
        gy = int(proto.first_varint(g, 4, 0) or 0)
        grid = (
            proto.vint(1, zone_id)
            + proto.vint(2, scene_id)
            + proto.vint(3, gx)
            + proto.vint(4, gy)
        )
        info = (
            proto.message(1, grid)
            + proto.vint(2, WORLD_BELONG_CITY_ID)
            + proto.vint(3, grid_province_conf_id(gx, gy))
        )
        out += proto.message(1, info)
    out += proto.vint(2, int(max_monster_level))
    out += proto.vint(3, int(max_resource_level))
    return bytes(out)

# ---- enums / constants (from the official capture + s1004 map grid) -------
WORLD_ZONE_ID = 1141
WORLD_SCENE_ID = 1
# The author's local content is the s1004 big world (puffer1004).  Its
# MapGridInformation.bin (2500x2500, 1 byte/cell) is land (values 1..4/10)
# around the centre; value 193 at grid (375,157) is the 0xC0 "sea/blocked"
# variant, so the official world's 375,157 is open water here.  Grid cell
# (1310,1332) is central region 10 land next to real resource lands from
# ResLandConfData.pbin -> world (262100,266500), 200 units per cell.
PLAYER_CITY_X = 262100
PLAYER_CITY_Y = 266500

WET_PLAYER_CITY = 1
WET_RESOURCE = 2
WET_RICH_RESOURCE = 3
WET_ARMY = 4
WET_MONSTER = 7
MS_MOVING = 1  # ArmyState.MS_Moving

ECT_SELF_PLAYER_CITY = 1
ECT_COMMON_BASECOMBAT = 201
ECT_COMMON_DEFENDGROUP = 202
ECT_COMMON_WALL = 203
ECT_COMMON_TROOP = 205
ECT_COMMON_POSITION = 206
ECT_COMMON_GROUP = 209
ECT_COMMON_BEHAVIOR = 208

#: synthetic monster ids (entityId keeps the same 64-bit scale as the city id)
MONSTER_ID_BASE = 9_100_000_000
#: synthetic resource-land ids
RESOURCE_ID_BASE = 9_200_000_000
#: confId + world x/y on s1004 region-10 land near the new city position
DEFAULT_MONSTERS: tuple[tuple[int, int, int], ...] = (
    (12, 263300, 267100),
    (211, 260900, 267400),
    (12, 263700, 265300),
    (211, 261200, 268000),
)
#: 测试场景开关（仅本地验收用，不改变默认世界）：设置 CFDG_HUNT_NEAR_CITY=1 时，
#: 把 1 只普通蛮族（conf 12, Lv15）临时刷新到主城附近当前镜头可见范围内，便于
#: 实机直接点怪走 990→1326→982 完整链路（服务端仍按真实坐标/真实结算处理）。
if str(os.environ.get("CFDG_HUNT_NEAR_CITY", "") or "").strip() not in ("", "0"):
    DEFAULT_MONSTERS = ((12, 261500, 266650),) + DEFAULT_MONSTERS[1:]
#: s1004 resource lands around the city, from puffer1004
#: bytes_story/story_1004/ResLandConfData.pbin (in-range land entries within
#: 42 cells of grid (1310,1332)): (cellX, cellY, confId, combineId, level).
#: Official WET_Resource entities carry
#: resourceLand{id = cellX*10000 + cellY, resourceLandCombineConfId} +
#: wallComponent{} + positionComponent{entitySize=1, position, yaw}.
DEFAULT_RESOURCE_LANDS: tuple[tuple[int, int, int, int, int], ...] = (
    # (cellX, cellY, confId=f16, combineId=f21, level=f22).  s1004
    # ResLandConfData.pbin rows are keyed by f1 = cellX*10000 + cellY and the
    # entity's resourceLand.id / resourceLandCombineConfId must be f1 / f21
    # (verified on official story_6003: id 3860155 -> {16:20002, 21:53, 22:5},
    # entity combine=53).  These 48 lands sit 18..39 cells from the city so
    # they are not hidden behind its 3D model, spread over 12 compass sectors.
    (1304, 1314, 20001, 27, 8),
    (1291, 1333, 20002, 54, 5),
    (1291, 1334, 30002, 71, 3),
    (1329, 1337, 20001, 27, 8),
    (1292, 1324, 20002, 54, 5),
    (1302, 1314, 20002, 55, 6),
    (1302, 1350, 30001, 42, 4),
    (1329, 1338, 20001, 27, 8),
    (1301, 1350, 30001, 40, 3),
    (1328, 1342, 30001, 39, 2),
    (1291, 1340, 20002, 54, 5),
    (1328, 1343, 30001, 42, 4),
    (1291, 1321, 20001, 28, 7),
    (1321, 1351, 30001, 42, 4),
    (1312, 1354, 20001, 26, 7),
    (1290, 1322, 20002, 58, 9),
    (1330, 1342, 30001, 41, 3),
    (1322, 1351, 30001, 39, 2),
    (1289, 1340, 20002, 57, 8),
    (1305, 1310, 30002, 69, 2),
    (1292, 1346, 20002, 56, 7),
    (1290, 1321, 20001, 28, 7),
    (1291, 1345, 10002, 10, 3),
    (1287, 1330, 20002, 53, 4),
    (1312, 1355, 20001, 23, 4),
    (1313, 1355, 20001, 25, 6),
    (1290, 1320, 20001, 28, 7),
    (1290, 1344, 10002, 9, 2),
    (1302, 1354, 20002, 57, 8),
    (1316, 1355, 30002, 68, 1),
    (1330, 1345, 20001, 25, 6),
    (1290, 1345, 10002, 12, 4),
    (1294, 1314, 10001, 1513, 4),
    (1299, 1354, 20002, 54, 5),
    (1293, 1314, 10001, 1513, 4),
    (1299, 1308, 20002, 55, 6),
    (1344, 1330, 30001, 42, 4),
    (1310, 1297, 20002, 55, 6),
    (1311, 1297, 30001, 40, 3),
    (1345, 1330, 30001, 39, 2),
    (1311, 1296, 30001, 42, 4),
    (1346, 1328, 20002, 56, 7),
    (1344, 1318, 30001, 42, 4),
    (1310, 1293, 20001, 25, 6),
    (1344, 1310, 20002, 55, 6),
    (1333, 1296, 20002, 54, 5),
    (1342, 1303, 20001, 26, 7),
    (1344, 1305, 30001, 41, 3),
)


def world_position(
    x: int,
    y: int,
    zone_id: int = WORLD_ZONE_ID,
    scene_id: int = WORLD_SCENE_ID,
) -> bytes:
    """proto_WorldPosition: zoneId, sceneId, x, y (sceneType/unifiedCoord stay 0)."""
    return (
        proto.vint(1, int(zone_id))
        + proto.vint(2, int(scene_id))
        + proto.vint(3, int(x))
        + proto.vint(4, int(y))
    )


def position_attr(x: int, y: int, entity_size: int = 3) -> bytes:
    """proto_PositionAttr: entitySize (3 city/monster, 1 resource) + position."""
    return proto.vint(1, int(entity_size)) + proto.message(3, world_position(x, y))


def _component_value(component_type: int, union_payload: bytes | None) -> bytes:
    """proto_EntityComponentValue {componentType, componentUnion{<component>, isFieldSwitched}}."""
    union = bytearray()
    if union_payload:
        union += proto.message(component_type, union_payload)
    union += proto.vint(2000, 1)  # proto_EntityComponentUnion.isFieldSwitched
    return proto.vint(1, int(component_type)) + proto.message(2, bytes(union))


def _component_map_entry(component_type: int, union_payload: bytes | None) -> bytes:
    """proto_WorldEntityAttr.ComponentMapEntry {key, value} (RootAttr convention)."""
    return proto.vint(1, int(component_type)) + proto.message(
        2, _component_value(component_type, union_payload)
    )


def _owner(p: Any) -> bytes:
    """proto_WorldObjectOwner of the player's city (matches official fields)."""
    now_ms = int(time.time() * 1000)
    born = int(getattr(p, "created_at_ms", 0) or now_ms)
    return (
        proto.vint(1, int(p.uid))  # uid
        + proto.string(2, str(getattr(p, "name", "") or "本地领主"))  # name
        + proto.vint(3, 0)  # allianceId
        + proto.vint(5, 0)  # factionId
        + proto.vint(6, int(getattr(p, "civil_age", 1) or 1))  # ageLevel
        + proto.vint(7, int(getattr(p, "civil_type", 1) or 1))  # civilType
        + proto.vint(9, born)  # bornCityTimeMs
        + proto.vint(15, 1)  # seasonFactionType = SFE_FactionA
    )


def _shield_attr(p: Any) -> bytes:
    """proto_ShieldInfo: 48h newbie shield like the official account."""
    now_ms = int(time.time() * 1000)
    start = now_ms - 3_600_000
    end = now_ms + 47 * 3_600_000
    return (
        proto.vint(1, 1)  # source = SS_Newbie
        + proto.vint(2, 0)  # sourceItemId
        + proto.vint(3, start)  # startTime
        + proto.vint(4, end)  # endTime
    )


def _dress_up(item_id: int) -> bytes:
    """proto_DressUpItem {id, startTime, endTime(-1 = permanent)}."""
    return proto.vint(1, item_id) + proto.vint(2, 0) + proto.vint(3, -1)


def _city_attr(p: Any) -> bytes:
    """proto_WorldBuildingCity component for a player's main city."""
    return (
        proto.vint(1, int(getattr(p, "castle_level", 1) or 1))  # level
        + proto.vint(2, 0)  # duration
        + proto.vint(4, 0)  # state: BST_Idle
        + proto.vint(7, int(getattr(p, "power", 0) or 0))  # power
        + proto.vint(8, int(getattr(p, "civil_age", 1) or 1))  # civilAge
        + proto.vint(9, int(getattr(p, "civil_type", 1) or 1))  # civilType
        + proto.message(10, _shield_attr(p))  # shield
        + proto.vint(12, 100)  # territoryPower (official new city value)
        + proto.message(13, _dress_up(30000))  # lordTitle
        + proto.message(14, _dress_up(20019))  # castleSkin
        + proto.message(16, _dress_up(80000))  # badge
    )


def _defend_group_attr() -> bytes:
    """proto_DefendGroupAttr: only showType.isFieldSwitched is set on official data."""
    return proto.message(5, proto.vint(2000, 1))


def _wall_attr() -> bytes:
    """proto_WallAttr: full 250k wall like the official new city."""
    return proto.vint(1, 250_000) + proto.vint(2, 250_000) + proto.vint(5, 250_000)


def _group_attr(p: Any) -> bytes:
    """proto_GroupAttr: leader is the player, group already arrived."""
    now_ms = int(time.time() * 1000)
    return (
        proto.vint(1, 0)  # allianceId
        + proto.vint(9, 4)  # groupStatus = AGS_Arrived
        + proto.vint(10, int(getattr(p, "uid", 0) or 0))  # leaderUid
        + proto.vint(11, now_ms)  # statusChangedTime
    )


def _monster_attr(conf_id: int, belong_city_id: int = 200380) -> bytes:
    """proto_MonsterAttr (official 994 capture: confId=12, belongCityId=200380).

    重要：proto_MonsterAttr 的 confId 是 field 8、belongCityId 是 field 10
    （见 analysis/official_capture_world2/994_full_22.json + proto registry）。
    此前误写成 field 1/3，客户端读不到 confId → 怪物不渲染、MapFloatUI_Monster
    报 rarity=nil、世界地图看不到可点怪物（打野实机卡点的根因之一）。
    """
    return proto.vint(8, int(conf_id)) + proto.vint(10, int(belong_city_id))


def player_city_entity_id(p: Any) -> int:
    # Stable synthetic id; stays in the positive int64 range.
    return 9_000_000_000 + int(getattr(p, "uid", 0) or 0)


def _city_component_list(p: Any, x: int, y: int) -> list[tuple[int, bytes | None]]:
    """(EntityComponentType, payload) pairs shared by both entity encodings."""
    return [
        (ECT_SELF_PLAYER_CITY, _city_attr(p)),
        (ECT_COMMON_BASECOMBAT, b""),
        (ECT_COMMON_DEFENDGROUP, _defend_group_attr()),
        (ECT_COMMON_WALL, _wall_attr()),
        (ECT_COMMON_POSITION, position_attr(x, y)),
        (ECT_COMMON_GROUP, _group_attr(p)),
    ]


def build_player_city_entity(p: Any, x: int = PLAYER_CITY_X, y: int = PLAYER_CITY_Y) -> bytes:
    """proto_WorldEntityAttr for sceneUserAttr.castleEntity (componentMap, field 50)."""
    now_ms = int(time.time() * 1000)
    created = int(getattr(p, "created_at_ms", 0) or now_ms)
    common = (
        proto.vint(1, created)  # entityCreateMillisecs
        + proto.vint(2, 0)  # entityEndMillisecs
        + proto.vint(3, now_ms)  # entityCreateLogicMillisecs
    )
    out = bytearray()
    out += proto.vint(1, player_city_entity_id(p))  # entityId
    out += proto.vint(2, WET_PLAYER_CITY)  # entityType
    out += proto.message(4, common)  # entityCommon
    out += proto.message(7, _owner(p))  # propertyOwner
    for component_type, payload in _city_component_list(p, x, y):
        out += proto.message(50, _component_map_entry(component_type, payload))
    # Empty behavior component: the official RootAttr castleEntity pins it with
    # only isFieldSwitched set.
    out += proto.message(50, _component_map_entry(ECT_COMMON_BEHAVIOR, None))
    return bytes(out)


def build_player_city_world_entity(
    p: Any, x: int = PLAYER_CITY_X, y: int = PLAYER_CITY_Y
) -> bytes:
    """proto_WorldEntityAttr for WorldEntityNtf fullUpdateEntity (compatible map, field 51)."""
    now_ms = int(time.time() * 1000)
    created = int(getattr(p, "created_at_ms", 0) or now_ms)
    common = (
        proto.vint(1, created)  # entityCreateMillisecs
        + proto.vint(2, 0)  # entityEndMillisecs
        + proto.vint(3, now_ms)  # entityCreateLogicMillisecs
    )
    out = bytearray()
    out += proto.vint(1, player_city_entity_id(p))  # entityId
    out += proto.vint(2, WET_PLAYER_CITY)  # entityType
    out += proto.message(4, common)  # entityCommon
    out += proto.message(7, _owner(p))  # propertyOwner
    compat = bytearray()
    for component_type, payload in _city_component_list(p, x, y):
        compat += proto.message(component_type, payload or b"")
    out += proto.message(51, bytes(compat))  # compatibleComponentMap
    return bytes(out)


def monster_entity_id(index: int) -> int:
    return MONSTER_ID_BASE + int(index)


def _move_attr(x: int, y: int, now_ms: int) -> bytes:
    """proto_MoveAttr (field 207 moveComponent, official monster shape)."""
    path = proto.message(
        4,
        proto.packed_varints(3, [int(x), int(x)])
        + proto.packed_varints(4, [int(y), int(y)]),
    )
    return (
        proto.message(2, world_position(x, y))  # dstPoint
        + proto.message(5, path)  # pathPoint -> coordPath
        + proto.vint(10, now_ms)  # startTick
        + proto.vint(11, now_ms + 2000)  # endTick
        + proto.message(16, b"")  # targetInfo
    )


def _behavior_attr(x: int, y: int) -> bytes:
    """proto_BehaviorAttr: EA_MoveToPos(3) towards its own position (idle)."""
    target = proto.message(2, world_position(x, y))  # target.targetPosition
    return proto.vint(1, 3) + proto.message(2, target)  # actionType, target


def _monster_troop_attr(conf_id: int, soldier_id: int = 102002001, soldier_num: int = 300) -> bytes:
    """proto_TroopAttr for a wild monster (official 994 capture shape).

    官方 994 怪物带 troopComponent(205)：heroes{7: CombatHero{heroId=7,level=1}}、
    mainHeroId=7、soldiers{102002001: {id,number=300,alive=300}}、monsterConfId=confId。
    之前怪物只带 monster/baseCombat/position/move/behavior，缺 troop 组件时客户端
    不渲染怪物模型/不可点击（实机地图看不到怪）。
    """
    hero_entry = proto.message(
        1,
        proto.vint(1, 7) + proto.message(2, proto.vint(1, 7) + proto.vint(2, 1)),
    )
    soldier_entry = proto.message(
        3,
        proto.vint(1, int(soldier_id))
        + proto.message(
            2,
            proto.vint(1, int(soldier_id))
            + proto.vint(2, int(soldier_num))
            + proto.vint(8, int(soldier_num)),  # alive
        ),
    )
    return (
        hero_entry
        + proto.vint(2, 7)  # mainHeroId
        + soldier_entry
        + proto.vint(12, int(conf_id))  # monsterConfId
        + proto.message(19, b"")  # dressUpAttr
    )


def build_monster_world_entity(
    entity_id: int, conf_id: int, x: int, y: int, belong_city_id: int = 200380
) -> bytes:
    """proto_WorldEntityAttr for a WET_Monster full update (official shape)."""
    now_ms = int(time.time() * 1000)
    common = proto.vint(3, now_ms)  # entityCreateLogicMillisecs
    compat = bytearray()
    compat += proto.message(3, _monster_attr(conf_id, belong_city_id))  # monster
    compat += proto.message(201, b"")  # baseCombatComponent
    compat += proto.message(205, _monster_troop_attr(conf_id))  # troopComponent（怪物模型/兵力）
    compat += proto.message(206, position_attr(x, y))  # positionComponent
    compat += proto.message(207, _move_attr(x, y, now_ms))  # moveComponent
    compat += proto.message(208, _behavior_attr(x, y))  # behaviorComponent
    out = bytearray()
    out += proto.vint(1, int(entity_id))  # entityId
    out += proto.vint(2, WET_MONSTER)  # entityType = WET_Monster
    out += proto.message(4, common)  # entityCommon
    out += proto.message(7, b"")  # propertyOwner (empty on official monsters)
    out += proto.message(51, bytes(compat))  # compatibleComponentMap
    return bytes(out)


def resource_entity_id(index: int) -> int:
    return RESOURCE_ID_BASE + int(index)


def build_resource_land_world_entity(
    entity_id: int, cell_x: int, cell_y: int, combine_id: int, conf_id: int = 0, level: int = 0
) -> bytes:
    """proto_WorldEntityAttr for a WET_Resource full update (official shape).

    Official samples: entityType=WET_Resource(2), propertyOwner{uid, allianceId,
    seasonFactionType} (empty on neutral land), compatibleComponentMap:
      7 resourceLand{id=cellX*10000+cellY, resourceLandCombineConfId,
        occupyProgress{}, cultivateData{}, monsterChangeAttr{},
        shadowPlunderResourceAttr{...}}
      203 wallComponent{}
      206 positionComponent{entitySize=1, position{x,y}, yaw{targetPos{x,y}}}
    (some owned samples also carried 214 stateComponent{}).
    """
    x = int(cell_x) * 200 + 100
    y = int(cell_y) * 200 + 100
    land = bytearray()
    land += proto.vint(1, int(cell_x) * 10000 + int(cell_y))  # id
    land += proto.vint(7, int(combine_id))  # resourceLandCombineConfId
    land += proto.message(9, b"")  # occupyProgress
    land += proto.message(11, b"")  # cultivateData
    land += proto.message(18, b"")  # monsterChangeAttr
    compat = bytearray()
    compat += proto.message(7, bytes(land))  # resourceLand
    compat += proto.message(203, b"")  # wallComponent
    compat += proto.message(206, position_attr(x, y, entity_size=1))
    out = bytearray()
    out += proto.vint(1, int(entity_id))  # entityId
    out += proto.vint(2, WET_RESOURCE)  # entityType = WET_Resource
    out += proto.message(7, b"")  # propertyOwner (neutral)
    out += proto.message(51, bytes(compat))  # compatibleComponentMap
    return bytes(out)


def march_current_position(march: dict[str, Any], now_ms: int) -> tuple[int, int] | None:
    """Round 77：行军当前位置（src→target 线性插值）；未开始/已结束返回 None。"""
    try:
        st = int(march.get("startedAt", 0) or 0)
        ar = int(march.get("arriveAt", 0) or 0)
        sx = int(march.get("srcX", PLAYER_CITY_X))
        sy = int(march.get("srcY", PLAYER_CITY_Y))
        dx = int(march.get("targetX", sx))
        dy = int(march.get("targetY", sy))
    except Exception:
        return None
    if ar <= st or now_ms <= st:
        return None
    if now_ms >= ar:
        return (dx, dy)
    f = (now_ms - st) / float(ar - st)
    return (int(round(sx + (dx - sx) * f)), int(round(sy + (dy - sy) * f)))


def build_march_world_entity(
    p: Any,
    march: dict[str, Any],
    *,
    now_ms: int | None = None,
    cur: tuple[int, int] | None = None,
) -> bytes:
    """proto_WorldEntityAttr for a player's WET_Army(4) march (Round 70 G4 客户端可见行军试验)。

    minimal shape: entityId=marchId, entityType=WET_Army(4), propertyOwner=_owner(p),
    compatibleComponentMap: 4 army{armyId, moveAttr{srcPoint,dstPoint,pathPoint,
    startTick,endTick,targetInfo}, createTime, armyState=MS_Moving(1), presetTeamId,
    posAttr{entitySize,position}}, 206 positionComponent。
    官方 WET_Army 完整样本本地没有（见 analysis/hunt_notes.md），字段按 proto_ArmyAttr /
    proto_MoveAttr / 现有 monster 组件形状自建，待实机对照。
    """
    now_ms = int(now_ms if now_ms is not None else time.time() * 1000)
    mid = int(march.get("marchId", 0) or 0)
    sx, sy = int(march.get("srcX", PLAYER_CITY_X)), int(march.get("srcY", PLAYER_CITY_Y))
    dx, dy = int(march.get("targetX", sx)), int(march.get("targetY", sy))
    start = int(march.get("startedAt", now_ms) or now_ms)
    end = int(march.get("arriveAt", start + 1000) or (start + 1000))
    team = int(march.get("presetTeamId", 1) or 1)
    # Round 77（关键修正，来自 mem8/TimeMgr + 官方 552_013 样本）：
    # 客户端 `mgr.time.gameTick = serverUTCTsInMs / defalutMsPerTick(20)`，moveAttr 的
    # startTick/endTick/moveTickOffset 都是 **tick（毫秒/20）** 而不是 epoch 毫秒；
    # 官方怪物 startTick=89918910560 (=1798378211200ms/20)。此前写入 epoch ms(~1.79e12)
    # 使客户端永远认为 gameTick < endTick（移动中）、插值进度为负 → 位置固定在目标点，
    # 且 207 的 OnRefresh_moveComponent 永远走 OnMoveBegin（BattleHead 被切走）。
    MS_PER_TICK = 20
    start_tick = int(start) // MS_PER_TICK
    end_tick = int(end) // MS_PER_TICK
    now_tick = int(now_ms) // MS_PER_TICK
    # 调试旋钮（仅用于定位客户端 gameTick/插值口径，默认 0=不偏移；单位仍为 tick）
    tick_start = start_tick - int(os.environ.get("CFDG_MARCH_START_PAD_MS", "0") or 0) // MS_PER_TICK
    tick_end = end_tick + int(os.environ.get("CFDG_MARCH_END_PAD_MS", "0") or 0) // MS_PER_TICK
    # Round 77：cur=(x,y) 时按“当前所在位置”重建实体（供 tick 逐秒 994 推送）：
    # posAttr/dstPoint=cur、pathPoint 终点=cur、startTick/endTick 收窄为刚刚结束 →
    # 客户端无论用位置组件还是 moveAttr 定位，都落在当前位置。
    cur_xy = (int(cur[0]), int(cur[1])) if cur is not None else None
    if cur_xy is not None:
        p_start = max(0, now_tick - 50)
        p_end = now_tick
        cx, cy = cur_xy
        px, py = cur_xy
    else:
        p_start = tick_start
        p_end = tick_end
        cx, cy = dx, dy
        px, py = sx, sy  # 保持 R74 行为：初始位置组件=起点（城市）
    dur = max(1, p_end - p_start)
    # Round 76：pathPoint 按 proto_PathAttr 完整构造：coordPath(WorldPositionArray
    # {zoneId, xArray, yArray}) + moveTickOffset；客户端
    # OutsideUtilsMarch.StaticGetArmyPos 用 startTick/endTick/gameTick +
    # pathPoint.coordPath.xArray/yArray + pathPoint.moveTickOffset 做位置插值。
    coord_path = (
        proto.vint(1, WORLD_ZONE_ID)
        + proto.packed_varints(3, [sx, cx])
        + proto.packed_varints(4, [sy, cy])
    )
    path_point = (
        proto.packed_varints(3, [0, dur])  # moveTickOffset
        + proto.message(4, coord_path)  # coordPath
    )
    enemy_id = int(march.get("targetEntity", 0) or 0)
    target_info = (
        proto.vint(1, enemy_id)  # targetId
        + proto.vint(2, WET_MONSTER)  # targetType
        + proto.message(5, world_position(dx, dy))  # targetPos
    )
    move = (
        proto.message(1, world_position(sx, sy))  # srcPoint
        + proto.message(2, world_position(cx, cy))  # dstPoint
        + proto.message(5, path_point)  # pathPoint{coordPath, moveTickOffset}
        + proto.vint(10, p_start)  # startTick
        + proto.vint(11, p_end)  # endTick
        + proto.message(16, target_info)  # targetInfo
    )
    pos_attr = proto.vint(1, 3) + proto.message(3, world_position(px, py))
    # Round 74：行军中让客户端保持 BattleHead 可见：给 baseCombat/army.combatAttr 设
    # CombatState.CS_Fighting(1)+enemyEntityId/firstEnemyEntityId=目标怪（否则 ArmyUIState.Name
    # 名牌约 3~5s 后自动隐藏，r710 可见→r712 不可见）。
    combat = proto.vint(6, 1) + proto.vint(7, enemy_id) + proto.vint(10, enemy_id)
    army = (
        proto.vint(1, mid)  # armyId
        + proto.message(4, move)  # moveAttr
        # combatAttr(5)：客户端 OutsideNormalArmyEntity.lua:1419 / BattleHead 读取；
        # 缺失会报 "attempt to index a nil value (field 'combatAttr')"。
        + proto.message(5, combat)  # proto_CombatAttr{combatState=CS_Fighting, enemyEntityId=target}
        + proto.vint(6, start)  # createTime
        + proto.vint(9, MS_MOVING)  # armyState = MS_Moving
        + proto.vint(17, team)  # presetTeamId
        + proto.message(27, pos_attr)  # posAttr
    )
    # Round 71：客户端 OutsideArmyDataBase.RefreshByEntityAttr 以
    # EntityComponentType 读取组件：combatAttr 来自 ECT_Common_BaseCombat=201
    # （proto_CombatAttr），move 来自 ECT_Common_Move=207，troop=205（主将/士兵，
    # 供 BattleHead 头像/名字/兵力），position=206；army(4)=ECT_Self_Army。
    main_hero = int((march.get("heroIds") or [14])[0]) or 14
    hero_level = 1
    for h in getattr(p, "heroes", []) or []:
        if int(h.get("id", 0) or 0) == main_hero:
            hero_level = int(h.get("level", 1) or 1)
            break
    soldier_id = 101001003
    soldier_num = 1500
    try:
        req = march.get("req") or {}
        soldier_num = int(team_soldiers(req.get("soldiers") or [])) or 1500
    except Exception:
        soldier_num = 1500
    try:
        soldier_id = int((getattr(p, "soldier_counts", None) or [{}])[0].get("id", 0) or 0) or 101001003
    except Exception:
        soldier_id = 101001003
    troop = (
        proto.message(
            1,
            proto.vint(1, main_hero)
            + proto.message(2, proto.vint(1, main_hero) + proto.vint(2, hero_level)),
        )
        + proto.vint(2, main_hero)
        + proto.message(
            3,
            proto.vint(1, soldier_id)
            + proto.message(
                2,
                proto.vint(1, soldier_id)
                + proto.vint(2, soldier_num)
                + proto.vint(8, soldier_num),
            ),
        )
        + proto.message(19, b"")
    )
    common = proto.vint(1, start) + proto.vint(2, 0) + proto.vint(3, now_ms)
    compat = (
        proto.message(4, army)
        + proto.message(201, combat)  # ECT_Common_BaseCombat → proto_CombatAttr{combatState=CS_Fighting, enemyEntityId=target}
        + proto.message(205, troop)  # ECT_Common_Troop → 主将/士兵
        + proto.message(206, pos_attr)  # ECT_Common_Position
    )
    # Round 77（G4 突破）：ECT_Common_Move=207（proto_MoveAttr）+ 正确 tick 域（ms//20）→
    # 客户端 OnRefresh_moveComponent 走移动分支，StaticCalculateArmyPos 沿
    # pathPoint.coordPath{xArray,yArray} 插值 → 实机 3D 部队+BattleHead 沿绿色路线移动。
    # 默认启用（CFDG_MARCH_MOVE_COMPONENT=0 可关闭回退到 R74 无 207 行为）。
    if str(os.environ.get("CFDG_MARCH_MOVE_COMPONENT", "1") or "1").strip() not in ("0", "false", "off"):
        compat += proto.message(207, move)
    out = bytearray()
    out += proto.vint(1, mid)  # entityId = marchId
    out += proto.vint(2, WET_ARMY)  # entityType = WET_Army(4)
    out += proto.message(4, common)  # entityCommon
    out += proto.message(7, _owner(p))  # propertyOwner
    out += proto.message(51, bytes(compat))  # compatibleComponentMap
    return bytes(out)


def build_world_entities(p: Any) -> list[tuple[int, bytes]]:
    """(entityId, proto_WorldEntityAttr) pairs pushed as full snapshots."""
    # Debug/test knobs: limit how many synthetic monsters / resource lands are
    # pushed (CFDG_WORLD_MONSTERS / CFDG_WORLD_RESOURCES, default: all).
    def _limit(name: str, default: int) -> int:
        raw = os.environ.get(name, "").strip()
        if not raw:
            return default
        try:
            return max(0, int(raw))
        except ValueError:
            return default

    monsters = DEFAULT_MONSTERS[: _limit("CFDG_WORLD_MONSTERS", len(DEFAULT_MONSTERS))]
    lands = DEFAULT_RESOURCE_LANDS[
        : _limit("CFDG_WORLD_RESOURCES", len(DEFAULT_RESOURCE_LANDS))
    ]
    combine_override = os.environ.get("CFDG_WORLD_COMBINE_OVERRIDE", "").strip()
    out: list[tuple[int, bytes]] = [
        (player_city_entity_id(p), build_player_city_world_entity(p))
    ]
    for index, (conf_id, x, y) in enumerate(monsters):
        eid = monster_entity_id(index)
        out.append((eid, build_monster_world_entity(eid, conf_id, x, y)))
    for index, (cell_x, cell_y, conf_id, combine_id, level) in enumerate(lands):
        if combine_override:
            try:
                combine_id = int(combine_override)
            except ValueError:
                pass
        eid = resource_entity_id(index)
        out.append(
            (
                eid,
                build_resource_land_world_entity(
                    eid, cell_x, cell_y, combine_id, conf_id, level
                ),
            )
        )
    return out


def build_world_entity_ntf(p: Any, entities: list[tuple[int, bytes]] | None = None) -> bytes:
    """WorldEntityNtf full snapshot batch: fullUpdateEntity* + viewLayer=1.

    Official full snapshots were sent without zoneId/sceneId, with viewLayer=1
    and every entity carrying compatibleComponentMap.
    """
    if entities is None:
        entities = build_world_entities(p)
    out = bytearray()
    for _eid, entity in entities:
        out += proto.message(3, entity)  # fullUpdateEntity
    out += proto.vint(11, 1)  # viewLayer
    return bytes(out)


def build_in_view_entity_list_ntf(entity_ids: list[int]) -> bytes:
    """InViewEntityListNtf: entity ids currently visible to the player."""
    return proto.packed_varints(1, [int(x) for x in entity_ids])


def build_fog_map_ntf(scene_id: int = WORLD_SCENE_ID, full_open: bool = True) -> bytes:
    """FogMapGetNtf: push a fog map for the big world.

    ``fullOpen=True`` marks the whole map as explored (FogMapNtfType.FULL=0),
    which avoids the parchment "unexplored fog" layer hiding every entity.
    """
    return (
        proto.vint(1, 0)  # errcode
        + proto.vint(2, int(scene_id))  # sceneId
        + proto.vint(3, 0)  # type = FogMapNtfType.FULL
        + proto.boolean(4, bool(full_open))  # fullOpen
    )
