"""Wild-monster hunt (打野 / 清剿蛮族) — sandbox server logic.

Protocol evidence and open questions are recorded in ``analysis/hunt_notes.md``.
Message ids below were derived for the 1.28 client by aligning the IL2CPP
``Protocol.MessageType`` field order with the 1.26 id table
(``analysis/hunt_msg_ids.py``) and cross-checked against known anchors
(``WorldEntityNtf=994``, ``InViewEntityListNtf=1415``, ``MonsterRewardNtf=1028``).

Minimal flow implemented here (instant resolution, no march travel timer):

    C2S 990 GetWorldEntityDetail {entityId, position}     -> S2C 991 detail (monster entity)
    C2S 1326 ForecastMarch {presetTeamIdList, entityAction} -> S2C 1327 forecast
    C2S 982 CreateMarch2 {marchSoldiers, mainHeroId, deputyHeroIds, entityAction}
        entityAction.actionType = EA_FightEntity(2), target.entityId = monster entityId
        -> S2C 983 {marchId}
        -> NTF 1028 MonsterRewardNtf   (kill / first-kill reward items)
        -> NTF 994  deleteInfo         (MOCR_MonsterKilled=22, removes the monster)
        -> NTF 1415 InViewEntityListNtf(entities minus dead monsters)
        -> NTF 552  RootAttrNtf        (hero exp/level, items, copper)

Battle model (sandbox, deterministic): team power = sum(hero power) + soldiers.
A team wins when its power >= the monster's power (level * 400).  The winner
gets ``level * 20`` hero exp for every participating hero (300 for conf 12 /
600 for conf 211, i.e. exactly one/two level-ups per kill at 300 exp/level),
the config reward group from ``MonsterUnitConf.f14 -> RewardConfData`` plus a
sandbox first-kill bonus and ``level * 100`` copper (resource 7 + coin 2 mirror).

Tools that consume this module only need to map :class:`Notification` onto the
existing ``game_logic.Reply`` type; see ``analysis/hunt_notes.md`` §5 for the
exact dispatcher patch.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

import player_data
import proto
import world

# ---------------------------------------------------------------------------
# Protocol ids (1.28.0.66, see analysis/hunt_msg_ids.py)
# ---------------------------------------------------------------------------
CREATE_MARCH2_C2S = 982
CREATE_MARCH2_S2C = 983
CHANGE_MARCH_ACTION_C2S = 984
CHANGE_MARCH_ACTION_S2C = 985
GET_WORLD_ENTITY_DETAIL_C2S = 990
GET_WORLD_ENTITY_DETAIL_S2C = 991
FORECAST_MARCH_C2S = 1326
FORECAST_MARCH_S2C = 1327
#: 打野搜索面板「搜索」：SearchMapEntity_C2S(1042) → SearchMapEntity_S2C(1043)
#: （客户端 body 实测 10651a0a0a0808012001100018000801：{2:level=101, 3:condition.monster{1:rarity=1,4:isIdle=1}, 1:type=1}）
SEARCH_MAP_ENTITY_C2S = 1042
SEARCH_MAP_ENTITY_S2C = 1043
MONSTER_REWARD_NTF = 1028
WORLD_ENTITY_NTF = 994
IN_VIEW_ENTITY_LIST_NTF = 1415
ROOT_ATTR_NTF = 552

#: EntityActionType.EA_FightEntity — the action the client puts on an attack march.
ACTION_FIGHT_ENTITY = 2
#: WorldEntityType.WET_Monster.
WET_MONSTER = 7
#: MapObjectChangeReason values for WorldEntityNtf.deleteInfo.
MOCR_DEFAULT = 1
MOCR_MONSTER_KILLED = 22

HUNT_STATE_FILENAME = "hunt_state.json"
DEFAULT_RESPAWN_SEC = 300
#: Round 68（G4）：真实行军——pending march 列表存于 hunt_state.json 的 "marches"。
#: 行军速度与 ForecastMarch 的 costTime 同公式（world unit/s）；可用 env 覆盖时长。
MARCH_KEY = "marches"
MARCH_SPEED = 120.0

# Sandbox tuning (not official values; hero exp is granted directly because no
# hero-exp item rows exist in ItemConfData):
HERO_EXP_PER_MONSTER_LEVEL = 20     # conf 12 (Lv15) -> 300, conf 211 (Lv30) -> 600
COPPER_PER_MONSTER_LEVEL = 100      # conf 12 -> 1500, conf 211 -> 3000
MONSTER_POWER_PER_LEVEL = 400       # conf 12 -> 6000, conf 211 -> 12000
DEFAULT_MONSTER_LEVEL = 15


# ---------------------------------------------------------------------------
# Monster definitions (decrypted client config: MonsterUnitConf / RewardConfData)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class MonsterDef:
    """One wild-monster unit configuration.

    ``items`` is the reward group ``MonsterUnitConf.f14`` resolved through
    ``RewardConfData_7.pbin`` (1700621 -> 2020x500, 2021x500, 7003x10;
    1700623 -> 2020x500, 2021x500, 7003x30).  ``first_kill_items`` is a
    sandbox extra (the real first-kill tracking lives in
    ``proto_PlayerMonsterInfo.firstKill`` which the local save does not carry).
    """

    conf_id: int
    level: int
    soldier_count: int
    reward_group: int
    items: tuple[tuple[int, int], ...]
    first_kill_items: tuple[tuple[int, int], ...] = ()

    @property
    def hero_exp(self) -> int:
        return self.level * HERO_EXP_PER_MONSTER_LEVEL

    @property
    def copper(self) -> int:
        return self.level * COPPER_PER_MONSTER_LEVEL

    @property
    def power(self) -> int:
        return self.level * MONSTER_POWER_PER_LEVEL


#: confId -> definition for the monsters pushed by ``world.DEFAULT_MONSTERS``.
MONSTER_DEFS: dict[int, MonsterDef] = {
    12: MonsterDef(
        conf_id=12,
        level=15,
        soldier_count=1500,
        reward_group=1700621,
        items=((2020, 500), (2021, 500), (7003, 10)),
        first_kill_items=((2020, 100), (2021, 100), (7003, 5)),
    ),
    211: MonsterDef(
        conf_id=211,
        level=30,
        soldier_count=1500,
        reward_group=1700623,
        items=((2020, 500), (2021, 500), (7003, 30)),
        first_kill_items=((2020, 200), (2021, 200), (7003, 10)),
    ),
}

#: Generic fallback for any other MonsterUnitConf id (e.g. if DEFAULT_MONSTERS grows).
FALLBACK_MONSTER_DEF = MonsterDef(
    conf_id=0,
    level=DEFAULT_MONSTER_LEVEL,
    soldier_count=1500,
    reward_group=1700621,
    items=((2020, 500), (2021, 500), (7003, 10)),
    first_kill_items=((2020, 100), (2021, 100), (7003, 5)),
)


def monster_def(conf_id: int) -> MonsterDef:
    """Return the definition for ``conf_id`` (generic fallback if unknown)."""
    return MONSTER_DEFS.get(int(conf_id), FALLBACK_MONSTER_DEF)


# Round 123（G8）：打野消耗体力。自建规则 cost = ceil(level / 2)，与实机打野面板显示一致：
# Lv15 普通蛮族（conf 12）「攻击 8」、Lv30 稀有蛮族（conf 211）「攻击 15」。
# 官方 PlayerMarchConf.consumeEnergyNumber=5 与本公式不一致（用途未明），如实记录为自建规则。
def monster_energy_cost(conf_id: int) -> int:
    level = int(monster_def(conf_id).level or 0)
    return max(1, (level + 1) // 2)


# ---------------------------------------------------------------------------
# Spawns: entityId <-> confId/x/y, derived from world.DEFAULT_MONSTERS
# ---------------------------------------------------------------------------
Spawn = tuple[int, int, int, int]  # (entity_id, conf_id, x, y)


def monster_spawns(monsters: Sequence[tuple[int, int, int]] | None = None) -> list[Spawn]:
    """Known wild-monster spawns: ``[(entity_id, conf_id, x, y)]``."""
    src = world.DEFAULT_MONSTERS if monsters is None else monsters
    return [
        (world.monster_entity_id(index), int(conf_id), int(x), int(y))
        for index, (conf_id, x, y) in enumerate(src)
    ]


def find_monster(entity_id: int, monsters: Sequence[tuple[int, int, int]] | None = None) -> Spawn | None:
    """Look up a monster spawn by its world entity id."""
    entity_id = int(entity_id or 0)
    for spawn in monster_spawns(monsters):
        if spawn[0] == entity_id:
            return spawn
    return None


def nearest_monster(
    x: int,
    y: int,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    max_dist: float = 800.0,
) -> Spawn | None:
    """Nearest monster spawn to a world position within ``max_dist`` (200 units/cell)."""
    best: Spawn | None = None
    best_d = float(max_dist)
    for spawn in monster_spawns(monsters):
        dx, dy = spawn[2] - int(x), spawn[3] - int(y)
        d = (dx * dx + dy * dy) ** 0.5
        if d <= best_d:
            best, best_d = spawn, d
    return best


# ---------------------------------------------------------------------------
# C2S parsing
# ---------------------------------------------------------------------------
def _varint_values(raw: Any) -> list[int]:
    """Read a repeated int field that may arrive packed (bytes) or unpacked (int)."""
    if isinstance(raw, (bytes, bytearray)):
        out: list[int] = []
        data = bytes(raw)
        pos = 0
        while pos < len(data):
            value, pos = proto.read_varint(data, pos)
            out.append(int(value))
        return out
    return [int(raw)]


def _safe_dict(buf: bytes | None) -> dict[int, list[Any]]:
    """``proto.as_dict`` that never raises on truncated / garbage bodies."""
    try:
        return proto.as_dict(bytes(buf or b""))
    except (ValueError, IndexError, TypeError):
        return {}


def parse_create_march2(body: bytes) -> dict[str, Any]:
    """Parse ``CreateMarch2_C2S_Msg`` into a flat dict of the fields we need.

    Schema (analysis/apk_net_pb/cs_march.pb)::

        1  int32  sceneId
        2  int64  srcCityId
        4  repeated MarchSoldier marchSoldiers {1 id, 2 number}
        5  int32  mainHeroId
        6  repeated int32 deputyHeroIds
        7  proto_MoveCostData marchCost
        8  proto_BehaviorAttr entityAction {1 actionType, 2 target{1 entityId,
                                      2 targetPosition{3 x, 4 y}, 3 targetGrid}}
        9  int32  presetTeamId
        10 repeated int32 presetTeamIdList
    """
    fields = _safe_dict(body)
    action = _safe_dict(proto.first_bytes(fields, 8))
    target = _safe_dict(proto.first_bytes(action, 2))
    pos_raw = proto.first_bytes(target, 2)
    pos = _safe_dict(pos_raw) if pos_raw else {}

    soldiers: list[tuple[int, int]] = []
    for raw in fields.get(4, []):
        if isinstance(raw, (bytes, bytearray)):
            m = _safe_dict(bytes(raw))
            soldiers.append((proto.first_varint(m, 1, 0), proto.first_varint(m, 2, 0)))

    return {
        "scene_id": proto.first_varint(fields, 1, 0),
        "src_city_id": proto.first_varint(fields, 2, 0),
        "soldiers": soldiers,
        "main_hero_id": proto.first_varint(fields, 5, 0),
        "deputy_hero_ids": [v for raw in fields.get(6, []) for v in _varint_values(raw)],
        "preset_team_id": proto.first_varint(fields, 9, 0),
        "preset_team_id_list": [v for raw in fields.get(10, []) for v in _varint_values(raw)],
        "action_type": proto.first_varint(action, 1, 0),
        "target_entity_id": proto.first_varint(target, 1, 0),
        "target_x": proto.first_varint(pos, 3, 0) if pos else 0,
        "target_y": proto.first_varint(pos, 4, 0) if pos else 0,
    }


def resolve_target(
    req: dict[str, Any], monsters: Sequence[tuple[int, int, int]] | None = None
) -> Spawn | None:
    """Resolve the attacked monster from target.entityId (or target position)."""
    entity_id = int(req.get("target_entity_id", 0) or 0)
    if entity_id:
        return find_monster(entity_id, monsters)
    x, y = int(req.get("target_x", 0) or 0), int(req.get("target_y", 0) or 0)
    if x or y:
        return nearest_monster(x, y, monsters)
    return None


def is_attack_request(req: dict[str, Any]) -> bool:
    """True when the parsed CreateMarch2 carries a fight action."""
    return int(req.get("action_type", 0) or 0) == ACTION_FIGHT_ENTITY


# ---------------------------------------------------------------------------
# Hunt state (kills, first-kill marks, respawn timers)
# ---------------------------------------------------------------------------
def empty_state() -> dict[str, Any]:
    return {"kills": {}, "first_kill": [], "dead": {}, "marches": []}


def respawn_ms_from_env() -> int:
    raw = os.environ.get("CFDG_HUNT_RESPAWN_SEC", "").strip()
    if not raw:
        return DEFAULT_RESPAWN_SEC * 1000
    try:
        return max(0, int(float(raw) * 1000))
    except ValueError:
        return DEFAULT_RESPAWN_SEC * 1000


def _prune_dead(state: dict[str, Any], now_ms: int) -> None:
    dead = state.get("dead")
    if not isinstance(dead, dict):
        state["dead"] = {}
        return
    for key in list(dead):
        entry = dead.get(key)
        try:
            until = int(entry.get("respawn_at_ms", 0))
        except (AttributeError, TypeError, ValueError):
            until = 0
        if until <= now_ms:
            dead.pop(key, None)


def dead_entity_ids(state: dict[str, Any], now_ms: int | None = None) -> list[int]:
    """Monster entity ids currently dead (respawn timer not yet elapsed)."""
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    dead = state.get("dead") or {}
    out: list[int] = []
    for key, entry in dead.items():
        try:
            if int(entry.get("respawn_at_ms", 0)) > now_ms:
                out.append(int(key))
        except (AttributeError, TypeError, ValueError):
            continue
    return out


def filter_world_entities(
    state: dict[str, Any] | None,
    entities: Iterable[tuple[int, bytes]],
    now_ms: int | None = None,
) -> list[tuple[int, bytes]]:
    """Drop dead monsters from a ``world.build_world_entities`` batch."""
    if not state:
        return list(entities)
    dead = set(dead_entity_ids(state, now_ms))
    if not dead:
        return list(entities)
    return [pair for pair in entities if pair[0] not in dead]


def alive_world_entities(
    player: Any,
    state: dict[str, Any] | None,
    now_ms: int | None = None,
) -> list[tuple[int, bytes]]:
    """``world.build_world_entities`` with dead monsters filtered out."""
    return filter_world_entities(state, world.build_world_entities(player), now_ms)


class HuntStore:
    """Tiny JSON store for hunt state (``server/data/hunt_state.json``).

    Kept separate from the player save so no change to ``player_data.Player``
    (and no migration of existing saves) is required.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else Path(__file__).with_name("data") / HUNT_STATE_FILENAME

    def _read_all(self) -> dict[str, Any]:
        try:
            data = json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def get(self, uid: int) -> dict[str, Any]:
        raw = self._read_all().get(str(int(uid)))
        state = empty_state()
        if isinstance(raw, dict):
            kills = raw.get("kills")
            if isinstance(kills, dict):
                state["kills"] = {str(k): int(v) for k, v in kills.items() if int(v) > 0}
            first = raw.get("first_kill")
            if isinstance(first, list):
                state["first_kill"] = [int(x) for x in first]
            dead = raw.get("dead")
            if isinstance(dead, dict):
                state["dead"] = {str(k): v for k, v in dead.items() if isinstance(v, dict)}
            # Round 68（G4）：pending marches 持久化（重连/重启后仍能在到达时刻结算）
            marches = raw.get("marches")
            if isinstance(marches, list):
                state["marches"] = [m for m in marches if isinstance(m, dict)]
            if raw.get("march_seq"):
                state["march_seq"] = int(raw.get("march_seq", 0) or 0)
        return state

    def put(self, uid: int, state: dict[str, Any]) -> None:
        data = self._read_all()
        data[str(int(uid))] = state
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(self.path)

    def save(self, uid: int, state: dict[str, Any]) -> None:
        """Alias for :meth:`put`."""
        self.put(uid, state)


_DEFAULT_STORE: HuntStore | None = None


def default_store() -> HuntStore:
    global _DEFAULT_STORE
    if _DEFAULT_STORE is None:
        _DEFAULT_STORE = HuntStore()
    return _DEFAULT_STORE


# ---------------------------------------------------------------------------
# Battle resolution & rewards
# ---------------------------------------------------------------------------
@dataclass
class Notification:
    """An S2C push the dispatcher should send as ``Reply(msg_type, body, ntf=True)``."""

    msg_type: int
    body: bytes
    note: str = ""
    tag: int = 0


@dataclass
class HuntOutcome:
    ok: bool = False
    error: str = ""
    march_id: int = 0
    entity_id: int = 0
    conf_id: int = 0
    monster_level: int = 0
    won: bool = False
    team_power: int = 0
    monster_power: int = 0
    hero_ids: list[int] = field(default_factory=list)
    hero_exp: int = 0
    hero_results: list[dict[str, Any]] = field(default_factory=list)
    items: dict[int, int] = field(default_factory=dict)
    first_kill_items: dict[int, int] = field(default_factory=dict)
    copper: int = 0
    first_kill: bool = False
    respawn_at_ms: int = 0
    dead_entity_ids: list[int] = field(default_factory=list)


def _owned_heroes(player: Any) -> dict[int, dict[str, Any]]:
    return {int(h.get("id", 0) or 0): h for h in (getattr(player, "heroes", None) or [])}


def hero_power(player: Any, hero: dict[str, Any]) -> int:
    """Hero combat power as shown by ``proto_Hero.power``."""
    props = player_data.hero_property_values(hero, player)
    return int(hero.get("power") or round(sum(props.values()) * 10))


def team_power(player: Any, hero_ids: Sequence[int], soldiers: int = 0) -> int:
    """Sandbox team power: sum of participating hero power + 1 per soldier."""
    owned = _owned_heroes(player)
    total = 0
    for hero_id in hero_ids:
        hero = owned.get(int(hero_id))
        if hero is not None:
            total += hero_power(player, hero)
    return total + max(0, int(soldiers))


# Round 121（H11 效果接入）：50401 野性呼唤（attr 20800，value 0.2）——“攻打大地图蛮族时士兵攻击增加”。
# 自建规则：本服大地图怪物战斗（打野）均视为攻打蛮族，攻击方有效战力 = 队伍战力 × (1 + 加成之和)；
# 用于战斗结算（resolve_hunt）、出征预估（forecast）与行军 teamPower。
#
# Round 122（H11 效果接入·续）：把其余在打野场景可适用的「士兵攻击增加」节点一并接入：
#   - 60401 背水一战（attr 21200，+10%）：“如城池不处于免战状态，则士兵攻击增加”——本服无免战系统，
#     城池恒不处于免战状态 → 生效；
#   - 60601 独立作战（attr 20200，+10%）：“当玩家以单人形式参与战斗时，则士兵攻击增加”——本服打野为
#     玩家单人出征（无组队玩法）→ 生效；
#   - 61001 力量训练（attr 20000，+10%）：“使得士兵攻击增加”——通用攻击加成 → 生效。
# 不接入（如实）：60602 合击（20400，组队形式，本服无组队）、50101 攻城掠地（20600，攻打大地图资源点，
# 本服未实现资源点攻打）、防御类 50402 蛇行走位/60402 战时守备/60901 独立防护/60902 联防/50102 伪装
# （本服怪物不主动进攻玩家，无防守战斗结算）、50801/50802（配置描述为空，语义不明）。
LORD_SKILL_BRUTE_ATTACK_ATTR = 20800  # 50401 野性呼唤：攻打蛮族时士兵攻击 +20%
LORD_SKILL_HUNT_ATTACK_ATTRS: tuple[int, ...] = (20800, 21200, 20200, 20000)


def effective_attack_power(player: Any, hero_ids: Sequence[int], soldiers: int = 0) -> int:
    """打野有效战力：team_power × (1 + 可适用「士兵攻击增加」节点加成之和)。"""
    base = team_power(player, hero_ids, soldiers)
    bonus = 0.0
    for attr in LORD_SKILL_HUNT_ATTACK_ATTRS:
        try:
            bonus += float(player_data.lord_skill_attr_sum(player, attr))
        except Exception:
            pass
    if bonus <= 0:
        return base
    return int(round(base * (1.0 + bonus)))


def team_soldiers(soldiers: Iterable[tuple[int, int]]) -> int:
    return sum(max(0, int(num)) for _sid, num in soldiers)


def _grant_copper(player: Any, amount: int) -> int:
    """Add copper (resource 7) capped like other resource grants; mirror coin 2."""
    amount = max(0, int(amount))
    if amount <= 0:
        return 0
    key = str(player_data.COPPER_RESOURCE_ID)
    res = player.resources.setdefault(key, {"stock": 0.0, "rate": 0.0})
    before = float(res.get("stock", 0.0))
    cap = float(player_data.resource_cap(player))
    after = min(cap, before + amount) if cap > 0 else before + amount
    res["stock"] = after
    player.coins[str(player_data.COIN_COPPER)] = int(after)
    return int(round(after - before))


def _next_march_id(uid: int, now_ms: int, state: dict[str, Any]) -> int:
    """Deterministic positive int64 march id; stored in hunt state as sequence."""
    seq = int(state.get("march_seq", 0) or 0) + 1
    state["march_seq"] = seq
    return 9_700_000_000_000 + (int(uid) % 100_000) * 10_000 + (int(now_ms) % 10_000) * 10 + (seq % 10)


def resolve_hunt(
    player: Any,
    state: dict[str, Any],
    uid: int,
    req: dict[str, Any],
    *,
    now_ms: int | None = None,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    respawn_ms: int | None = None,
) -> HuntOutcome:
    """Resolve one monster attack: battle, hero exp, items, copper, state updates.

    ``state`` is the per-uid dict from :class:`HuntStore`; it is mutated and the
    caller persists it.  ``player`` is mutated exactly like other game handlers
    (heroes via ``player_data.add_hero_exp``, items via ``add_item``, copper
    resource 7 / coin 2).
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    if respawn_ms is None:
        respawn_ms = respawn_ms_from_env()
    _prune_dead(state, int(now_ms))

    spawn = resolve_target(req, monsters)
    if spawn is None:
        return HuntOutcome(ok=False, error="MONSTER_NOT_FOUND")
    entity_id, conf_id, _mx, _my = spawn
    mdef = monster_def(conf_id)
    outcome = HuntOutcome(
        ok=True,
        entity_id=entity_id,
        conf_id=conf_id,
        monster_level=mdef.level,
        monster_power=mdef.power,
        dead_entity_ids=dead_entity_ids(state, int(now_ms)),
    )

    if str(entity_id) in (state.get("dead") or {}):
        outcome.ok = False
        outcome.error = "MONSTER_DEAD"
        return outcome

    ordered: list[int] = []
    for hero_id in [int(req.get("main_hero_id", 0) or 0)] + [
        int(h) for h in (req.get("deputy_hero_ids") or [])
    ]:
        if hero_id > 0 and hero_id not in ordered:
            ordered.append(hero_id)
    owned = _owned_heroes(player)
    hero_ids = [hid for hid in ordered if hid in owned]
    if not hero_ids:
        outcome.ok = False
        outcome.error = "NO_HERO"
        return outcome

    soldiers = team_soldiers(req.get("soldiers") or [])
    power = effective_attack_power(player, hero_ids, soldiers)
    outcome.hero_ids = hero_ids
    outcome.team_power = power
    outcome.won = power >= mdef.power

    if not outcome.won:
        # Defeat: nothing is consumed or granted; the monster stays on the map.
        # Still return a march id so the dispatcher can acknowledge CreateMarch2.
        outcome.march_id = _next_march_id(uid, int(now_ms), state)
        outcome.dead_entity_ids = dead_entity_ids(state, int(now_ms))
        return outcome

    # --- hero exp: every participating hero (main + deputies) -----------------
    exp = mdef.hero_exp
    outcome.hero_exp = exp
    for hero_id in hero_ids:
        added, _err, info = player_data.add_hero_exp(player, hero_id, exp)
        if added:
            entry = {"heroId": hero_id}
            entry.update(info or {})
            outcome.hero_results.append(entry)

    # --- items: config reward group + sandbox first-kill bonus ----------------
    kills = state.setdefault("kills", {})
    first_list = state.setdefault("first_kill", [])
    conf_key = str(conf_id)
    outcome.first_kill = int(conf_key) not in {int(x) for x in first_list}
    outcome.items = {int(k): int(v) for k, v in mdef.items if int(v) > 0}
    if outcome.first_kill:
        outcome.first_kill_items = {int(k): int(v) for k, v in mdef.first_kill_items if int(v) > 0}
    combined: dict[int, int] = {}
    for item_id, num in list(outcome.items.items()) + list(outcome.first_kill_items.items()):
        combined[item_id] = combined.get(item_id, 0) + num
    for item_id, num in combined.items():
        player_data.add_item(player, item_id, num)

    # --- copper (sandbox bonus; resource 7 + CT_Copper mirror) -----------------
    outcome.copper = _grant_copper(player, mdef.copper)

    # --- hunt state: kills, first kill, respawn timer -------------------------
    kills[conf_key] = int(kills.get(conf_key, 0) or 0) + 1
    if outcome.first_kill and int(conf_key) not in first_list:
        first_list.append(int(conf_key))
    respawn_at = int(now_ms) + max(0, int(respawn_ms))
    if respawn_ms > 0:
        state.setdefault("dead", {})[str(entity_id)] = {
            "conf_id": int(conf_id),
            "killed_at_ms": int(now_ms),
            "respawn_at_ms": respawn_at,
        }
    outcome.respawn_at_ms = respawn_at
    outcome.march_id = _next_march_id(uid, int(now_ms), state)
    outcome.dead_entity_ids = dead_entity_ids(state, int(now_ms))
    return outcome


# ---------------------------------------------------------------------------
# S2C payload builders
# ---------------------------------------------------------------------------
def build_item_array(items: dict[int, int] | Iterable[tuple[int, int]], now_ms: int | None = None) -> bytes:
    """``ItemArray {1: repeated ItemInfo{1 itemId, 2 itemNum}, 2: time}``."""
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    pairs = items.items() if isinstance(items, dict) else items
    out = bytearray()
    for item_id, num in pairs:
        if int(item_id) > 0 and int(num) > 0:
            out += proto.message(1, proto.vint(1, int(item_id)) + proto.vint(2, int(num)))
    out += proto.vint(2, int(now_ms))
    return bytes(out)


def build_monster_reward_ntf(outcome: HuntOutcome, now_ms: int | None = None) -> bytes:
    """``MonsterRewardNtf {1 MonsterRewardItems{1 firstKillRewardItems, 2 killRewardItems}, 2 entityType=WET_Monster}``."""
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    reward_items = b""
    if outcome.first_kill_items:
        reward_items += proto.message(1, build_item_array(outcome.first_kill_items, now_ms))
    if outcome.items:
        reward_items += proto.message(2, build_item_array(outcome.items, now_ms))
    return proto.message(1, reward_items) + proto.vint(2, WET_MONSTER)


def build_world_entity_delete_ntf(
    entity_ids: Iterable[int], reason: int = MOCR_MONSTER_KILLED
) -> bytes:
    """``WorldEntityNtf`` carrying only ``deleteInfo(5)`` entries (sent with tag 0)."""
    out = bytearray()
    for entity_id in entity_ids:
        out += proto.message(
            5, proto.vint(1, int(entity_id)) + proto.vint(2, int(reason))
        )
    return bytes(out)


def build_world_entity_detail_response(
    entity_id: int, conf_id: int, x: int, y: int, cur_x: int | None = None, cur_y: int | None = None
) -> bytes:
    """``GetWorldEntityDetail_S2C {1 detail(WorldEntityAttr), 2 curPosition}``."""
    detail = world.build_monster_world_entity(int(entity_id), int(conf_id), int(x), int(y))
    pos = world.world_position(
        int(x if cur_x is None else cur_x), int(y if cur_y is None else cur_y)
    )
    return proto.message(1, detail) + proto.message(2, pos)


def _best_team_power(player: Any) -> int:
    """Best preset-team power (heroes + soldiers); fallback to first 3 heroes."""
    best = 0
    for team in getattr(player, "teams", None) or []:
        heroes = [int(h) for h in (team.get("heroes") or []) if int(h) > 0]
        if not heroes:
            continue
        best = max(best, team_power(player, heroes, int(team.get("soldier_num", 0) or 0)))
    if best <= 0:
        heroes = list(_owned_heroes(player).keys())[:3]
        best = team_power(player, heroes, 1500)
    return best


def handle_search_map_entity(
    player: Any,
    uid: int,
    body: bytes,
    *,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    now_ms: int | None = None,
) -> bytes | None:
    """Reply to ``SearchMapEntity_C2S(1042)`` with ``SearchMapEntity_S2C(1043)``.

    实测客户端打开打野搜索面板后点「搜索」会发 1042；之前的服务端没有 1042 处理，
    回空 1043 导致面板「当前最高可挑战:」为空、无法给出怪物推荐。
    这里返回：
      1 position(proto_WorldPosition)：推荐怪物坐标
      2 entityId：推荐怪物 entityId（用于随后 990 详情 / 1326 预览 / 982 出征）
      3 monsterSearchRecommendInfo{1: repeated MonsterSearchRecommendEntity{1:recommendType,
        2:proto_WorldEntityAttr, 3:isMarching}}：全部存活怪物（按等级升序）
      4 reqLevel：当前最高可挑战等级（按最强预设队伍战力与怪物战力比较；打不过则 0）
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    spawns_all = monster_spawns(monsters)
    dead = set(dead_entity_ids(default_store().get(uid), int(now_ms)))
    spawns = [s for s in spawns_all if s[0] not in dead]
    if not spawns:
        return None
    power = _best_team_power(player)

    def level_of(s: Spawn) -> int:
        return int(monster_def(s[1]).level)

    challengeable = [s for s in spawns if power >= int(monster_def(s[1]).power)]
    req_level = max((level_of(s) for s in challengeable), default=0)
    # G3b：与 sceneUserAttr 保持一致的官方同值覆盖（CFDG_MONSTER_MAX_LEVEL=3）。
    _max_override = str(os.environ.get("CFDG_MONSTER_MAX_LEVEL", "") or "").strip()
    if _max_override:
        try:
            req_level = max(0, int(_max_override))
        except ValueError:
            pass
    if challengeable:
        primary = max(challengeable, key=lambda s: (level_of(s), -s[0]))
    else:
        primary = min(spawns, key=lambda s: level_of(s))
    entity_id, _conf_id, x, y = primary
    recs = bytearray()
    for eid, cid, sx, sy in sorted(spawns, key=lambda s: (level_of(s), s[0])):
        lvl = int(monster_def(cid).level)
        if lvl <= req_level:
            rtype = 2  # MSRT_SameRarityHighLevel（可挑战中的高等级）
        else:
            rtype = 1  # MSRT_SameRarityLowLevel（超出可挑战范围的低等级占位）
        attr = world.build_monster_world_entity(int(eid), int(cid), int(sx), int(sy))
        recs += proto.message(
            1,
            proto.vint(1, rtype) + proto.message(2, attr) + proto.boolean(3, False),
        )
    out = proto.message(1, world.world_position(int(x), int(y)))
    out += proto.vint(2, int(entity_id))
    out += proto.message(3, bytes(recs))
    out += proto.vint(4, int(req_level))
    return out


def build_create_march2_ack(march_id: int) -> bytes:
    """``CreateMarch2_S2C {1 marchId}`` (stateMap omitted = empty)."""
    return proto.vint(1, int(march_id))


def _team_for_forecast(player: Any, team_id: int) -> tuple[list[int], int]:
    """(hero_ids, soldiers) for a preset team; falls back to the first 3 heroes."""
    for team in getattr(player, "teams", None) or []:
        if int(team.get("id", 0) or 0) == int(team_id):
            heroes = [int(h) for h in (team.get("heroes") or []) if int(h) > 0]
            return heroes, max(0, int(team.get("soldier_num", 0) or 0))
    heroes = list(_owned_heroes(player).keys())[:3]
    return heroes, 1500


def march_cost_time(
    spawn: Spawn,
    *,
    src_x: int = world.PLAYER_CITY_X,
    src_y: int = world.PLAYER_CITY_Y,
) -> int:
    """行军耗时（秒）：ForecastMarch 的 costTime 与 1182 登记 pending march 共用。

    默认按 120 world units/s（沙盒）；env ``CFDG_HUNT_MARCH_SECONDS`` 可覆盖（测试/演示）。
    """
    raw = os.environ.get("CFDG_HUNT_MARCH_SECONDS", "").strip()
    if raw:
        try:
            return max(1, int(float(raw)))
        except ValueError:
            pass
    _entity_id, _conf_id, mx, my = spawn
    dist = ((int(mx) - int(src_x)) ** 2 + (int(my) - int(src_y)) ** 2) ** 0.5
    return max(1, int(round(dist / MARCH_SPEED)))


def build_forecast_march_response(
    player: Any,
    spawn: Spawn,
    team_ids: Sequence[int],
    *,
    src_x: int = world.PLAYER_CITY_X,
    src_y: int = world.PLAYER_CITY_Y,
) -> bytes:
    """``ForecastMarch_S2C``: one ``ForecastMarchResp`` per selected preset team."""
    entity_id, conf_id, mx, my = spawn
    mdef = monster_def(conf_id)
    cost_time = march_cost_time(spawn, src_x=src_x, src_y=src_y)
    ids = [int(t) for t in team_ids if int(t) > 0] or [1]
    resp_list = bytearray()
    for team_id in ids:
        hero_ids, soldiers = _team_for_forecast(player, team_id)
        power = effective_attack_power(player, hero_ids, soldiers)
        overbear = power >= mdef.power
        body = (
            proto.vint(1, cost_time)
            + proto.float32(2, float(power))
            + proto.float32(3, float(power * 0.3))
            + proto.float32(4, float(mdef.power * 0.25))
            + proto.vint(5, team_id)
            + proto.vint(8, 1 if power >= int(mdef.power * 1.5) else 0)  # isStrongOverbear
            + proto.vint(9, 1 if overbear else 0)  # isOverBear
            + proto.vint(10, 0)  # isSoliderStrong
            + proto.vint(1001, 0)  # code = ok
        )
        resp_list += proto.message(1, body)
    target_info = (
        proto.float32(1, float(mdef.power))  # targetEntityPowerInfo
        + proto.vint(2, 1)  # targetArmyCnt
        + proto.vint(3, int(mdef.soldier_count))  # targetTotalSoldierCnt
    )
    out = bytes(resp_list)
    out += proto.message(2, target_info)
    out += proto.vint(4, 0)  # isPvp = false
    out += proto.message(5, world.world_position(int(mx), int(my)))  # target
    return out


# ---------------------------------------------------------------------------
# Notification assembly & top-level handlers
# ---------------------------------------------------------------------------
def build_hunt_notifications(
    player: Any,
    outcome: HuntOutcome,
    *,
    now_ms: int | None = None,
    state: dict[str, Any] | None = None,
    include_root_attr: bool = True,
    include_reward: bool = True,
    include_delete: bool = True,
) -> list[Notification]:
    """Push list after a successful hunt: reward, monster delete, view list, RootAttr."""
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    notes: list[Notification] = []
    if outcome.won and (outcome.hero_results or outcome.items):
        if include_reward:
            notes.append(
                Notification(
                    MONSTER_REWARD_NTF,
                    build_monster_reward_ntf(outcome, now_ms),
                    note="MonsterRewardNtf(conf=%d items=%s first=%s)"
                    % (outcome.conf_id, outcome.items, outcome.first_kill_items),
                )
            )
    if include_delete:
        deleted = [outcome.entity_id] if outcome.won else []
        if deleted:
            notes.append(
                Notification(
                    WORLD_ENTITY_NTF,
                    build_world_entity_delete_ntf(deleted, MOCR_MONSTER_KILLED),
                    note="WorldEntityNtf(delete=%s reason=MOCR_MonsterKilled)" % deleted,
                    tag=0,
                )
            )
        # InViewEntityListNtf is authoritative for what the map renders: send the
        # full list minus dead monsters so the killed monster disappears.
        entities = alive_world_entities(player, state or {"dead": {}}, now_ms)
        ids = [eid for eid, _entity in entities]
        notes.append(
            Notification(
                IN_VIEW_ENTITY_LIST_NTF,
                world.build_in_view_entity_list_ntf(ids),
                note="InViewEntityListNtf(%d, killed=%s)" % (len(ids), deleted),
            )
        )
    if include_root_attr:
        notes.append(
            Notification(
                ROOT_ATTR_NTF,
                player_data.build_root_attr_ntf(player),
                note="RootAttrNtf(hero exp/level, items, copper)",
            )
        )
    return notes


def handle_create_march2(
    player: Any,
    store: HuntStore | None,
    uid: int,
    body: bytes,
    *,
    now_ms: int | None = None,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    respawn_ms: int | None = None,
) -> tuple[HuntOutcome | None, list[Notification]]:
    """Handle ``CreateMarch2_C2S``.

    Returns ``(None, [])`` when the request is not an attack on a known monster
    (e.g. a resource-land gather march), so the dispatcher can keep its existing
    generic-empty fallback for those.  Otherwise returns the outcome (``ok`` may
    be False for ``MONSTER_DEAD`` / ``NO_HERO``) and, on a win, the push list.
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    req = parse_create_march2(body or b"")
    if not is_attack_request(req):
        return None, []
    if resolve_target(req, monsters) is None:
        return None, []
    store = store or default_store()
    state = store.get(uid)
    outcome = resolve_hunt(
        player,
        state,
        uid,
        req,
        now_ms=now_ms,
        monsters=monsters,
        respawn_ms=respawn_ms,
    )
    store.save(uid, state)
    if not outcome.ok or not outcome.won:
        return outcome, []
    notes = build_hunt_notifications(player, outcome, now_ms=now_ms, state=state)
    return outcome, notes


# ---------------------------------------------------------------------------
# Round 68（G4）：真实行军（pending march → 客户端倒计时 → 到达时刻结算）
# ---------------------------------------------------------------------------
def _hero_ids_for_req(player: Any, req: dict[str, Any]) -> list[int]:
    ordered: list[int] = []
    for hero_id in [int(req.get("main_hero_id", 0) or 0)] + [
        int(h) for h in (req.get("deputy_hero_ids") or [])
    ]:
        if hero_id > 0 and hero_id not in ordered:
            ordered.append(hero_id)
    owned = _owned_heroes(player)
    return [hid for hid in ordered if hid in owned]


def start_march(
    player: Any,
    state: dict[str, Any],
    uid: int,
    req: dict[str, Any],
    *,
    now_ms: int | None = None,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    respawn_ms: int | None = None,
) -> dict[str, Any] | None:
    """登记一次攻怪行军（不结算，不消耗/不杀怪）。

    目标不是活怪（不存在/已死/无可用英雄）时返回 None，由调用方回退到即时结算以产生错误应答。
    返回的 entry 即写入 ``state["marches"]`` 的 pending march（含 marchId/arriveAt/req）。
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    if not is_attack_request(req):
        return None
    spawn = resolve_target(req, monsters)
    if spawn is None:
        return None
    _prune_dead(state, int(now_ms))
    entity_id, conf_id, mx, my = spawn
    if str(entity_id) in (state.get("dead") or {}):
        return None
    hero_ids = _hero_ids_for_req(player, req)
    if not hero_ids:
        return None
    soldiers = team_soldiers(req.get("soldiers") or [])
    cost = march_cost_time(spawn)
    march_id = _next_march_id(uid, int(now_ms), state)
    entry: dict[str, Any] = {
        "marchId": int(march_id),
        "targetEntity": int(entity_id),
        "confId": int(conf_id),
        "teamPower": int(effective_attack_power(player, hero_ids, soldiers)),
        "heroIds": [int(h) for h in hero_ids],
        "presetTeamId": int(req.get("preset_team_id", 0) or 0) or 1,
        "req": req,
        "costTime": int(cost),
        "startedAt": int(now_ms),
        "arriveAt": int(now_ms) + int(cost) * 1000,
        "srcX": int(world.PLAYER_CITY_X),
        "srcY": int(world.PLAYER_CITY_Y),
        "targetX": int(mx),
        "targetY": int(my),
    }
    state.setdefault(MARCH_KEY, []).append(entry)
    return entry


def start_attack_march(
    player: Any,
    uid: int,
    body: bytes,
    *,
    now_ms: int | None = None,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    respawn_ms: int | None = None,
) -> dict[str, Any] | None:
    """1182 的统一行军入口：活怪 → 登记 pending march 并落盘 hunt_state；返回 entry 或 None。"""
    req = parse_create_march2(body or b"")
    if not is_attack_request(req):
        return None
    store = default_store()
    state = store.get(uid)
    entry = start_march(
        player, state, uid, req, now_ms=now_ms, monsters=monsters, respawn_ms=respawn_ms
    )
    if entry is None:
        return None
    store.save(uid, state)
    return entry


def pending_marches(state: dict[str, Any] | None) -> list[dict[str, Any]]:
    return list((state or {}).get(MARCH_KEY) or [])


def pending_march_count(uid: int) -> int:
    """tick 循环用：该玩家是否有未抵达行军（读 hunt_state.json）。"""
    try:
        return len(pending_marches(default_store().get(uid)))
    except Exception:
        return 0


def cancel_marches(
    player: Any, uid: int, march_ids: Iterable[int] | None = None
) -> list[dict[str, Any]]:
    """Round 77（G4）：撤回/回城——取消指定 pending march（不结算/不杀怪/不发奖励）。

    客户端“回城/撤回”按钮通过 1182 ChangeEntityAction(actionType=EA_Return=7) 提交，
    entityList[{1:entityId=marchId, 2:presetTeamId}]；march_ids 为空时取消该玩家全部
    pending march。返回被取消的 entry 列表（已从 hunt_state 移除并落盘）。
    """
    store = default_store()
    state = store.get(int(uid))
    marches = pending_marches(state)
    want = {int(x) for x in (march_ids or [])}
    if want:
        cancelled = [m for m in marches if int(m.get("marchId", 0) or 0) in want]
    else:
        cancelled = list(marches)
    if not cancelled:
        return []
    state[MARCH_KEY] = [m for m in marches if not any(m is c for c in cancelled)]
    store.save(int(uid), state)
    return cancelled


def advance_marches(
    player: Any,
    state: dict[str, Any],
    uid: int,
    *,
    now_ms: int | None = None,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    respawn_ms: int | None = None,
) -> list[tuple[dict[str, Any], HuntOutcome, list[Notification]]]:
    """结算到达时刻 <= now 的行军，返回 ``[(march, outcome, notes)]``；提前调用返回 ``[]``。"""
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    marches = pending_marches(state)
    due = [m for m in marches if int(m.get("arriveAt", 0) or 0) <= int(now_ms)]
    if not due:
        return []
    state[MARCH_KEY] = [m for m in marches if not any(m is d for d in due)]
    results: list[tuple[dict[str, Any], HuntOutcome, list[Notification]]] = []
    for m in due:
        req = m.get("req") or {}
        outcome = resolve_hunt(
            player,
            state,
            uid,
            req,
            now_ms=int(now_ms),
            monsters=monsters,
            respawn_ms=respawn_ms,
        )
        outcome.march_id = int(m.get("marchId") or outcome.march_id)
        notes = (
            build_hunt_notifications(player, outcome, now_ms=int(now_ms), state=state)
            if (outcome.ok and outcome.won)
            else []
        )
        results.append((m, outcome, notes))
    return results


def advance_due_marches(
    player: Any,
    uid: int,
    *,
    now_ms: int | None = None,
    monsters: Sequence[tuple[int, int, int]] | None = None,
    respawn_ms: int | None = None,
) -> list[tuple[dict[str, Any], HuntOutcome, list[Notification]]]:
    """tick 用：结算该玩家到期行军并保存 hunt_state。"""
    store = default_store()
    state = store.get(uid)
    results = advance_marches(
        player, state, uid, now_ms=now_ms, monsters=monsters, respawn_ms=respawn_ms
    )
    if results:
        store.save(uid, state)
    return results


def handle_get_world_entity_detail(
    player: Any,
    uid: int,
    body: bytes,
    *,
    monsters: Sequence[tuple[int, int, int]] | None = None,
) -> bytes | None:
    """Reply to ``GetWorldEntityDetail(990)`` for a monster; None for other entities."""
    fields = _safe_dict(body)
    entity_id = proto.first_varint(fields, 2, 0)
    pos_raw = proto.first_bytes(fields, 1)
    pos = _safe_dict(pos_raw) if pos_raw else {}
    x = proto.first_varint(pos, 3, 0) if pos else 0
    y = proto.first_varint(pos, 4, 0) if pos else 0
    spawn: Spawn | None
    if entity_id:
        spawn = find_monster(entity_id, monsters)
    else:
        spawn = nearest_monster(x, y, monsters) if (x or y) else None
    if spawn is None:
        return None
    return build_world_entity_detail_response(spawn[0], spawn[1], spawn[2], spawn[3])


def handle_forecast_march(
    player: Any,
    uid: int,
    body: bytes,
    *,
    monsters: Sequence[tuple[int, int, int]] | None = None,
) -> bytes | None:
    """Reply to ``ForecastMarch(1326)`` when the forecast targets a monster."""
    fields = _safe_dict(body)
    action = _safe_dict(proto.first_bytes(fields, 3))
    if proto.first_varint(action, 1, 0) != ACTION_FIGHT_ENTITY:
        return None
    target = _safe_dict(proto.first_bytes(action, 2))
    entity_id = proto.first_varint(target, 1, 0)
    pos_raw = proto.first_bytes(target, 2)
    pos = _safe_dict(pos_raw) if pos_raw else {}
    x = proto.first_varint(pos, 3, 0) if pos else 0
    y = proto.first_varint(pos, 4, 0) if pos else 0
    if entity_id:
        spawn = find_monster(entity_id, monsters)
    else:
        spawn = nearest_monster(x, y, monsters) if (x or y) else None
    if spawn is None:
        return None
    team_ids = [v for raw in fields.get(1, []) for v in _varint_values(raw)]
    return build_forecast_march_response(player, spawn, team_ids)
