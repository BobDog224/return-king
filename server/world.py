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
WET_MONSTER = 7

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
#: official map monsters observed in the capture: (confId, x, y)
#: confId + world x/y on s1004 region-10 land near the new city position
DEFAULT_MONSTERS: tuple[tuple[int, int, int], ...] = (
    (12, 263300, 267100),
    (211, 260900, 267400),
    (12, 263700, 265300),
    (211, 261200, 268000),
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


def position_attr(x: int, y: int) -> bytes:
    """proto_PositionAttr: entitySize=3 (as on official entity snapshots) + position."""
    return proto.vint(1, 3) + proto.message(3, world_position(x, y))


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
    """proto_MonsterAttr (official monsters carried confId + belongCityId)."""
    return proto.vint(1, int(conf_id)) + proto.vint(3, int(belong_city_id))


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


def build_monster_world_entity(
    entity_id: int, conf_id: int, x: int, y: int, belong_city_id: int = 200380
) -> bytes:
    """proto_WorldEntityAttr for a WET_Monster full update (official shape)."""
    now_ms = int(time.time() * 1000)
    common = proto.vint(3, now_ms)  # entityCreateLogicMillisecs
    compat = bytearray()
    compat += proto.message(3, _monster_attr(conf_id, belong_city_id))  # monster
    compat += proto.message(201, b"")  # baseCombatComponent
    compat += proto.message(206, position_attr(x, y))  # positionComponent
    out = bytearray()
    out += proto.vint(1, int(entity_id))  # entityId
    out += proto.vint(2, WET_MONSTER)  # entityType = WET_Monster
    out += proto.message(4, common)  # entityCommon
    out += proto.message(7, b"")  # propertyOwner (empty on official monsters)
    out += proto.message(51, bytes(compat))  # compatibleComponentMap
    return bytes(out)


def build_world_entities(p: Any) -> list[tuple[int, bytes]]:
    """(entityId, proto_WorldEntityAttr) pairs pushed as full snapshots."""
    out: list[tuple[int, bytes]] = [
        (player_city_entity_id(p), build_player_city_world_entity(p))
    ]
    for index, (conf_id, x, y) in enumerate(DEFAULT_MONSTERS):
        eid = monster_entity_id(index)
        out.append((eid, build_monster_world_entity(eid, conf_id, x, y)))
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
