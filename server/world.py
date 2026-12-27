"""Big-world (OutsideScene) entity synchronisation scaffolding.

The stock client's ``Outside.Map.Net.OutsideMapNet`` registers handlers for
``WorldEntityNtf`` (push id 994), ``InViewEntityListNtf`` (1415) and
``SceneEventNtf`` (995) and never asks the server for the entity list: the
server has to push it after the client enters ``OutsideScene``.

Message ids were recovered from the client's IL2CPP ``MessageType`` table:
the field order matches the ProtoId sequence wherever the PC id table has
entries, and the three Ntf entries fill the gap between
``ReportWorldEntityVersionError_S2C_Msg`` (993) and ``CreateRaidScene_C2S_Msg``
(996) -> ``WorldEntityNtf = 994``, ``SceneEventNtf = 995``;
``InViewEntityListNtf`` sits between known ids at field 1199 -> 1415.

World coordinates are scaled: the client's ``UpdatePlayerView`` viewport centre
of grid (1250, 1250) is sent as x=y=250100 (about 200 units per grid cell).

Only the player's own city entity is emitted so far.  The fields follow
``analysis/apk_net_pb/new_cs_world.pb``:

  proto_WorldEntityAttr
    1 entityId, 2 entityType, 4 entityCommon, 7 propertyOwner,
    50 componentMap { key = EntityComponentType, value = proto_EntityComponentValue }
  proto_EntityComponentValue
    1 componentType (enum), 2 componentUnion (union field numbers == enum values)
  EntityComponentType
    1 ECT_Self_PlayerCity, 201 ECT_Common_BaseCombat, 206 ECT_Common_Position,
    211 ECT_Common_Display, 214 ECT_Common_Status
"""
from __future__ import annotations

import time
from typing import Any

import proto

# ---- protocol ids ---------------------------------------------------------
WORLD_ENTITY_NTF = 994
SCENE_EVENT_NTF = 995
IN_VIEW_ENTITY_LIST_NTF = 1415
FOG_MAP_GET_NTF = 695

# ---- enums ----------------------------------------------------------------
WORLD_ZONE_ID = 1
WORLD_SCENE_ID = 1
WORLD_SCENE_TYPE_BIG_WORLD = 1

WET_PLAYER_CITY = 1
WET_RESOURCE = 2

ECT_SELF_PLAYER_CITY = 1
ECT_COMMON_POSITION = 206

# World position used by the client when entering the big world in the
# reference session (grid 1250,1250 * 200 + 100).
PLAYER_CITY_X = 250100
PLAYER_CITY_Y = 250100


def world_position(x: int, y: int, zone_id: int = WORLD_ZONE_ID, scene_id: int = WORLD_SCENE_ID) -> bytes:
    """proto_WorldPosition."""
    return (
        proto.vint(1, int(zone_id))
        + proto.vint(2, int(scene_id))
        + proto.vint(3, int(x))
        + proto.vint(4, int(y))
        + proto.vint(5, WORLD_SCENE_TYPE_BIG_WORLD)
    )


def position_attr(x: int, y: int) -> bytes:
    """proto_PositionAttr: field 3 position (proto_WorldPosition)."""
    return proto.message(3, world_position(x, y))


def _component_value(component_type: int, union_field: int, union_payload: bytes) -> bytes:
    """proto_EntityComponentValue {componentType, componentUnion{<union_field>: payload}}."""
    union = proto.message(union_field, union_payload)
    return proto.vint(1, int(component_type)) + proto.message(2, union)


def _component_map_entry(component_type: int, union_field: int, union_payload: bytes) -> bytes:
    """proto_WorldEntityAttr.ComponentMapEntry {key, value}."""
    return proto.vint(1, int(component_type)) + proto.message(
        2, _component_value(component_type, union_field, union_payload)
    )


def _owner(p: Any) -> bytes:
    """proto_WorldObjectOwner of the player's city."""
    return (
        proto.vint(1, int(p.uid))  # uid
        + proto.string(2, str(getattr(p, "name", "") or "本地领主"))  # name
        + proto.vint(3, 0)  # allianceId
        + proto.vint(6, int(getattr(p, "civil_age", 1) or 1))  # ageLevel
        + proto.vint(7, int(getattr(p, "civil_type", 1) or 1))  # civilType
    )


def _city_attr(p: Any) -> bytes:
    """proto_WorldBuildingCity component for a player's main city."""
    return (
        proto.vint(1, int(getattr(p, "castle_level", 1) or 1))  # level
        + proto.vint(2, 0)  # duration
        + proto.vint(4, 0)  # state: BST_Idle
        + proto.vint(7, int(getattr(p, "power", 0) or 0))  # power
        + proto.vint(8, int(getattr(p, "civil_age", 1) or 1))  # civilAge
        + proto.vint(9, int(getattr(p, "civil_type", 1) or 1))  # civilType
    )


def player_city_entity_id(p: Any) -> int:
    # Stable, clearly synthetic id; stays in the positive int64 range.
    return 9_000_000_000 + int(getattr(p, "uid", 0) or 0)


def build_player_city_entity(p: Any, x: int = PLAYER_CITY_X, y: int = PLAYER_CITY_Y) -> bytes:
    """proto_WorldEntityAttr for the player's city (WET_PlayerCity)."""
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
    out += proto.message(
        50, _component_map_entry(ECT_SELF_PLAYER_CITY, 1, _city_attr(p))
    )  # ECT_Self_PlayerCity -> componentUnion.city
    out += proto.message(
        50, _component_map_entry(ECT_COMMON_POSITION, 206, position_attr(x, y))
    )  # ECT_Common_Position -> componentUnion.positionComponent
    return bytes(out)


def build_world_entity_ntf(p: Any) -> bytes:
    """WorldEntityNtf: a single full-update entry with the player's city."""
    entity = build_player_city_entity(p)
    return (
        proto.vint(1, WORLD_ZONE_ID)  # zoneId
        + proto.vint(2, WORLD_SCENE_ID)  # sceneId
        + proto.message(3, entity)  # fullUpdateEntity
    )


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
