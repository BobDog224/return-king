"""Server-side combat engine core — rules derived from 《重返帝国更新记录》.

This is a pure-Python, deterministic (seeded) simulator with no network/UI
dependency, so the rules can be unit-tested independently from the client
protocol.  Implemented update-record rules:

* R1  Both sides act **simultaneously** every second.  If both sides are wiped
      out in the same second the attacker loses (defender wins).
* R2  Damage increases and reductions are **additive** (30% up cancels 30%
      down).  "受到伤害降低" and enemy-inflicted "造成伤害降低" are each capped
      at 80%; final damage multiplier never drops below 0.2.
* R3  Command/指挥 skills fire on the hero's first action second (slot 1/2/3
      -> seconds 1/2/3).  "准备" skills begin preparing and release after
      `prepare_time` seconds (default 3); stun/silence/target-defeated
      interrupts the preparation.
* R4  Active/pursuit proc chance uses a soft pity: after 3+ consecutive
      failures the effective chance rises, and it is halved for a short time
      right after a successful cast.  The nominal `proc_chance` is unchanged.
* R5  Critical hits double-apply via hero crit stats; Damage-over-Time may
      crit when `can_crit` is set; `ignore_defense` reduces effective defence.
* R6  Normal attacks from multiple heroes on the same target in the same second
      are merged into one report event per (side, target).  Damage/kills/skill
      casts are tracked **per enemy army page**, so pages sum to the total.
* R7  Retreat / target lost / round-limit end as BATTLE_END (not a defeat);
      casualties suffered before retreat are kept.
* R8  Shields absorb damage before HP and report `shield_absorbed` + layers;
      heals, stun, silence, buffs and debuffs use second-based durations.
* R9  Casualties split into dead / heavy-wounded / light-wounded; experience is
      allocated by each army's actual kill share.

World-map specifics (map movement, 6s disengage, arrows/towers, rally, siege,
multi-attacker merging) are intentionally out of scope for this module and will
live in the march/world layer.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

DEF_K = 300.0            # defence mitigation constant: def/(def+DEF_K)
REDUCTION_CAP = 0.8      # max damage reduction from any one category
MIN_DAMAGE_MULT = 0.2    # damage never drops below 20% of base
NORMAL_ATTACK_RAGE = 20.0
BASE_RAGE_CAP = 100.0


class Side(str, Enum):
    ATTACKER = "attacker"
    DEFENDER = "defender"


class SkillKind(str, Enum):
    COMMANDER = "commander"   # 指挥/主将技: first cast on hero's first action second
    ACTIVE = "active"         # 主动技能: rolled on hero action second
    PURSUIT = "pursuit"       # 追击技能: rolled after the hero's normal attack
    PREPARED = "prepared"     # 准备技能: prepare N seconds, can be interrupted
    PASSIVE = "passive"       # 被动: stat modifiers only (applied at build time)


class TargetKind(str, Enum):
    SINGLE = "single"
    AOE = "aoe"


class EffectKind(str, Enum):
    DAMAGE = "damage"
    SHIELD = "shield"
    HEAL = "heal"
    STUN = "stun"
    SILENCE = "silence"
    BUFF = "buff"       # dmg_up / dmg_down / out_dmg_down
    DEBUFF = "debuff"   # dmg_up / dmg_down / out_dmg_down (negative)
    DOT = "dot"


class BattleOutcome(str, Enum):
    ATTACKER_WIN = "attacker_win"
    DEFENDER_WIN = "defender_win"
    BATTLE_END = "battle_end"   # retreat / round limit -> not a defeat


@dataclass
class Skill:
    id: int
    name: str
    kind: SkillKind
    effect: EffectKind = EffectKind.DAMAGE
    target: TargetKind = TargetKind.SINGLE
    multiplier: float = 1.0
    cooldown: float = 0.0
    rage_cost: float = 0.0
    rage_gain: float = 0.0
    proc_chance: float = 1.0
    prepare_time: float = 0.0
    duration: float = 0.0
    value: float = 0.0
    max_targets: int = 1
    can_crit: bool = True
    ignore_defense: float = 0.0
    attack_type: str = "adaptive"   # force / strategy / adaptive
    buff_kind: str = "dmg_up"       # for BUFF/DEBUFF: dmg_up/dmg_down/out_dmg_down
    dot_dps: float = 0.0


@dataclass
class Hero:
    id: int
    name: str
    force: float = 0.0
    strategy: float = 0.0
    defense: float = 0.0
    attack_type: str = "force"      # normal attack stat: force / strategy / adaptive
    crit_rate: float = 0.05
    crit_damage: float = 1.5
    initial_rage: float = 0.0
    skills: list[Skill] = field(default_factory=list)


@dataclass
class Buff:
    kind: str            # dmg_up / dmg_down / out_dmg_down
    value: float
    until: float
    source: str = ""


@dataclass
class HeroRuntime:
    hero: Hero
    rage: float = 0.0
    cooldowns: dict[int, float] = field(default_factory=dict)
    fail_streak: dict[int, int] = field(default_factory=dict)
    last_cast: dict[int, float] = field(default_factory=dict)
    prepare: dict[int, float] = field(default_factory=dict)
    stun_until: float = 0.0
    silence_until: float = 0.0

    def __post_init__(self) -> None:
        self.rage = float(self.hero.initial_rage)


@dataclass
class Army:
    id: str
    side: Side
    name: str = "部队"
    heroes: list[Hero] = field(default_factory=list)
    troops: int = 0
    hp_per_troop: float = 10.0
    damage_scale: float = 10.0
    defense: float = 0.0
    extra_damage_up: float = 0.0       # 常驻增伤
    extra_damage_down: float = 0.0     # 常驻受到伤害降低
    initial_rage: float = 0.0
    # ---- runtime state (filled in __post_init__) ----
    initial_troops: int = 0
    max_hp: float = 0.0
    hp: float = 0.0
    shield: float = 0.0
    shield_layers: int = 0
    shield_until: float = 0.0
    buffs: list[Buff] = field(default_factory=list)
    dots: list[dict[str, Any]] = field(default_factory=list)
    hero_rt: list[HeroRuntime] = field(default_factory=list)
    alive: bool = True

    def __post_init__(self) -> None:
        self.initial_troops = int(self.troops)
        self.max_hp = float(self.troops) * float(self.hp_per_troop)
        self.hp = self.max_hp
        self.alive = self.troops > 0 and self.hp > 0
        self.hero_rt = [HeroRuntime(h) for h in self.heroes]
        if self.initial_rage:
            for hr in self.hero_rt:
                hr.rage = max(hr.rage, float(self.initial_rage))
        if self.defense == 0.0:
            self.defense = sum(h.defense for h in self.heroes) if self.heroes else 0.0

    @property
    def troops_alive(self) -> int:
        if self.hp <= 0 or self.hp_per_troop <= 0:
            return 0
        return min(self.initial_troops, int(math.ceil(self.hp / self.hp_per_troop)))


@dataclass
class PageStats:
    enemy_army_id: str
    enemy_name: str
    damage: int = 0
    kills: int = 0
    normal_hits: int = 0
    normal_damage: int = 0
    skill_casts: dict[str, int] = field(default_factory=dict)


@dataclass
class SideStats:
    side: Side
    initial_troops: int = 0
    remaining_troops: int = 0
    losses: int = 0
    dead: int = 0
    heavy_wounded: int = 0
    light_wounded: int = 0
    total_damage: int = 0
    total_kills: int = 0
    shield_absorbed: int = 0
    healed: int = 0
    hero_damage: dict[str, int] = field(default_factory=dict)
    pages: list[PageStats] = field(default_factory=list)


@dataclass
class TimelineEvent:
    t: int
    side: str
    hero: str
    kind: str          # normal / skill / dot / shield / heal / control / interrupt
    skill: str = ""
    damage: int = 0
    crit: bool = False
    targets: list[dict[str, Any]] = field(default_factory=list)
    note: str = ""


@dataclass
class BattleReport:
    outcome: BattleOutcome
    rounds: int
    attacker: SideStats
    defender: SideStats
    timeline: list[TimelineEvent] = field(default_factory=list)
    retreat_side: str = ""

    def side_stats(self, side: Side | str) -> SideStats:
        return self.attacker if Side(side) == Side.ATTACKER else self.defender

    def to_dict(self) -> dict[str, Any]:
        def conv(st: SideStats) -> dict[str, Any]:
            return {
                "side": st.side.value,
                "initial_troops": st.initial_troops,
                "remaining_troops": st.remaining_troops,
                "losses": st.losses,
                "dead": st.dead,
                "heavy_wounded": st.heavy_wounded,
                "light_wounded": st.light_wounded,
                "total_damage": st.total_damage,
                "total_kills": st.total_kills,
                "shield_absorbed": st.shield_absorbed,
                "healed": st.healed,
                "hero_damage": dict(st.hero_damage),
                "pages": [
                    {
                        "enemy_army_id": p.enemy_army_id,
                        "enemy_name": p.enemy_name,
                        "damage": p.damage,
                        "kills": p.kills,
                        "normal_hits": p.normal_hits,
                        "normal_damage": p.normal_damage,
                        "skill_casts": dict(p.skill_casts),
                    }
                    for p in st.pages
                ],
            }

        return {
            "outcome": self.outcome.value,
            "rounds": self.rounds,
            "retreat_side": self.retreat_side,
            "attacker": conv(self.attacker),
            "defender": conv(self.defender),
            "timeline": [
                {
                    "t": e.t,
                    "side": e.side,
                    "hero": e.hero,
                    "kind": e.kind,
                    "skill": e.skill,
                    "damage": e.damage,
                    "crit": e.crit,
                    "targets": e.targets,
                    "note": e.note,
                }
                for e in self.timeline
            ],
        }


# ---------------------------------------------------------------------------
# helpers (also unit-tested directly)
# ---------------------------------------------------------------------------
def compute_casualties(losses: int, dead_ratio: float = 0.35, heavy_ratio: float = 0.5) -> tuple[int, int, int]:
    """Split battle losses into (dead, heavy_wounded, light_wounded).

    `heavy_ratio` is the share of the non-dead (wounded) losses that are heavy;
    the remainder are light wounds.  Defaults are sandbox values until the
    real battle/hospital config tables are wired in.
    """
    if losses <= 0:
        return 0, 0, 0
    dead = int(round(losses * dead_ratio))
    wounded = losses - dead
    heavy = int(round(wounded * heavy_ratio))
    light = wounded - heavy
    return dead, heavy, light


def allocate_experience(total_exp: int, kills_by_army: dict[str, int]) -> dict[str, int]:
    """Allocate a battle's experience pool by each army's share of actual kills.

    Rally/garrison members each only receive their own share.  Rounding
    remainders go to the highest-kill army so the sum always equals total_exp.
    """
    if total_exp <= 0 or not kills_by_army:
        return {k: 0 for k in kills_by_army}
    total_kills = sum(max(0, int(v)) for v in kills_by_army.values())
    if total_kills <= 0:
        return {k: 0 for k in kills_by_army}
    out: dict[str, int] = {}
    for army_id, kills in kills_by_army.items():
        out[army_id] = int(total_exp * max(0, int(kills)) / total_kills)
    remainder = int(total_exp) - sum(out.values())
    if remainder:
        top = max(kills_by_army, key=lambda k: (int(kills_by_army[k]), k))
        out[top] += remainder
    return out


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
class Battle:
    """Simultaneous-tick battle between attacker armies and defender armies."""

    def __init__(
        self,
        attackers: list[Army],
        defenders: list[Army],
        seed: int = 1,
        max_rounds: int | None = None,
        dead_ratio: float = 0.35,
        heavy_ratio: float = 0.5,
    ) -> None:
        if not attackers or not defenders:
            raise ValueError("both sides need at least one army")
        self.attackers = attackers
        self.defenders = defenders
        for a in attackers:
            a.side = Side.ATTACKER
        for d in defenders:
            d.side = Side.DEFENDER
        self.rng = random.Random(seed)
        self.max_rounds = max_rounds
        self.dead_ratio = dead_ratio
        self.heavy_ratio = heavy_ratio
        self.t = 0
        self.timeline: list[TimelineEvent] = []
        self._retreat_at: dict[Side, int] = {}
        self._normal_acc: dict[tuple[str, str], dict[str, Any]] = {}
        self._stats: dict[Side, SideStats] = {}
        self._pages: dict[tuple[Side, str], PageStats] = {}
        for side, armies in ((Side.ATTACKER, attackers), (Side.DEFENDER, defenders)):
            enemy_armies = defenders if side == Side.ATTACKER else attackers
            st = SideStats(
                side=side,
                initial_troops=sum(a.initial_troops for a in armies),
                hero_damage={},
            )
            self._stats[side] = st
            for enemy in enemy_armies:
                page = PageStats(enemy_army_id=enemy.id, enemy_name=enemy.name)
                self._pages[(side, enemy.id)] = page
                st.pages.append(page)
            for army in armies:
                for h in army.heroes:
                    st.hero_damage.setdefault(h.name, 0)

    # ---- public API -------------------------------------------------------
    def request_retreat(self, side: Side | str, at_second: int | None = None) -> None:
        """Retreat at the given second (default: next second). BATTLE_END, not defeat."""
        s = Side(side)
        self._retreat_at[s] = int(at_second) if at_second is not None else self.t + 1

    def run(self) -> BattleReport:
        while True:
            self.t += 1
            self._start_of_second()
            # retreat check
            for side, at in list(self._retreat_at.items()):
                if self.t >= at:
                    return self._finish(BattleOutcome.BATTLE_END, retreat_side=side.value)
            if not self._alive(self.attackers) or not self._alive(self.defenders):
                return self._finish(self._outcome())
            self._plan_and_apply()
            if not self._alive(self.attackers) or not self._alive(self.defenders):
                return self._finish(self._outcome())
            if self.max_rounds is not None and self.t >= self.max_rounds:
                return self._finish(BattleOutcome.BATTLE_END)

    # ---- internals --------------------------------------------------------
    def _alive(self, armies: list[Army]) -> bool:
        return any(a.alive and a.hp > 0 for a in armies)

    def _outcome(self) -> BattleOutcome:
        atk = self._alive(self.attackers)
        dfd = self._alive(self.defenders)
        if not atk and not dfd:
            # R1: both wiped in the same second -> attacker loses.
            return BattleOutcome.DEFENDER_WIN
        if not atk:
            return BattleOutcome.DEFENDER_WIN
        if not dfd:
            return BattleOutcome.ATTACKER_WIN
        return BattleOutcome.BATTLE_END

    def _enemies(self, army: Army) -> list[Army]:
        pool = self.defenders if army.side == Side.ATTACKER else self.attackers
        return [x for x in pool if x.alive and x.hp > 0]

    def _friends(self, army: Army) -> list[Army]:
        pool = self.attackers if army.side == Side.ATTACKER else self.defenders
        return [x for x in pool if x.alive and x.hp > 0]

    def _start_of_second(self) -> None:
        t = self.t
        for army in self.attackers + self.defenders:
            if not army.alive:
                continue
            # expire buffs (applied at t0 with duration d -> active t0+1..t0+d)
            army.buffs = [b for b in army.buffs if b.until >= t]
            if army.shield_until and army.shield_until < t:
                army.shield = 0.0
                army.shield_layers = 0
            for hrt in army.hero_rt:
                if hrt.stun_until < t - 1:
                    hrt.stun_until = 0.0
                if hrt.silence_until < t - 1:
                    hrt.silence_until = 0.0
            # damage-over-time ticks (may crit; tick before actions)
            self._tick_dots(army)

    def _tick_dots(self, army: Army) -> None:
        if not army.dots:
            return
        t = self.t
        keep: list[dict[str, Any]] = []
        for dot in army.dots:
            if dot["until"] < t:
                continue
            src_army: Army = dot["source_army"]
            src_hr: HeroRuntime = dot["source_hr"]
            raw, crit = self._calc_damage_value(
                src_army, src_hr, dot["attack_type"], 1.0,
                dot["ignore_defense"], dot["can_crit"], t,
            )
            dmg = self._mitigate(src_army, src_hr, army, dot["ignore_defense"], raw)
            amount = dot["dps"] * dmg
            ev = self._apply_damage(army, amount, src_army, src_hr, "dot", dot["skill_name"], crit, t)
            self.timeline.append(
                TimelineEvent(t, src_army.side.value, src_hr.hero.name, "dot", dot["skill_name"],
                              damage=ev["damage"], crit=crit, targets=[ev])
            )
            keep.append(dot)
        army.dots = keep

    def _hero_stat(self, hero: Hero, attack_type: str) -> float:
        if attack_type == "force":
            return float(hero.force)
        if attack_type == "strategy":
            return float(hero.strategy)
        # adaptive: 武力不低于谋略时按武力
        return float(hero.force if hero.force >= hero.strategy else hero.strategy)

    def _calc_damage_value(
        self,
        src_army: Army,
        src_hr: HeroRuntime,
        attack_type: str,
        multiplier: float,
        ignore_defense: float,
        can_crit: bool,
        t: int,
    ) -> tuple[float, bool]:
        """Return (damage_in_hp_units, crit) for one hit against `src_army`'s chosen target.

        Caller passes the target via `_calc_damage`; this helper only computes the
        attacker-side factors and crit roll.  Kept separate so DoT can reuse it.
        """
        hero = src_hr.hero
        stat = self._hero_stat(hero, attack_type)
        raw = stat * float(multiplier) * float(src_army.damage_scale)
        crit = False
        if can_crit and self.rng.random() < hero.crit_rate:
            crit = True
            raw *= hero.crit_damage
        return raw, crit

    def _mitigate(self, src_army: Army, src_hr: HeroRuntime, target: Army, ignore_defense: float, raw: float) -> float:
        eff_def = max(0.0, float(target.defense) * (1.0 - max(0.0, min(1.0, ignore_defense))))
        mitigation = 1.0 - eff_def / (eff_def + DEF_K)
        up = float(src_army.extra_damage_up) + sum(b.value for b in src_army.buffs if b.kind == "dmg_up")
        red = float(target.extra_damage_down) + sum(b.value for b in target.buffs if b.kind == "dmg_down")
        outdown = sum(b.value for b in src_army.buffs if b.kind == "out_dmg_down")
        red = min(REDUCTION_CAP, max(0.0, red))
        outdown = min(REDUCTION_CAP, max(0.0, outdown))
        mult = max(MIN_DAMAGE_MULT, 1.0 + up - red - outdown)
        return raw * mitigation * mult

    def _hit(self, src_army: Army, src_hr: HeroRuntime, target: Army, skill: Skill | None, is_normal: bool, t: int) -> tuple[float, bool]:
        """Compute final damage after crit + mitigation for a direct hit."""
        hero = src_hr.hero
        attack_type = hero.attack_type if is_normal else (skill.attack_type if skill else "adaptive")
        mult = 1.0 if is_normal else float(skill.multiplier if skill else 1.0)
        ignore = 0.0 if is_normal else float(skill.ignore_defense if skill else 0.0)
        can_crit = True if is_normal else bool(skill.can_crit if skill else True)
        raw, crit = self._calc_damage_value(src_army, src_hr, attack_type, mult, ignore, can_crit, t)
        dmg = self._mitigate(src_army, src_hr, target, ignore, raw)
        return dmg, crit

    def _apply_damage(
        self,
        target: Army,
        amount: float,
        src_army: Army,
        src_hr: HeroRuntime,
        kind: str,
        skill_name: str,
        crit: bool,
        t: int,
        kind_for_event: str | None = None,
    ) -> dict[str, Any]:
        """Apply damage to one target army; returns event target data."""
        t = self.t
        if amount <= 0 or not target.alive:
            return {"army": target.id, "damage": 0, "crit": crit, "shielded": 0, "kills": 0}
        before_troops = target.troops_alive
        absorbed = min(target.shield, amount)
        if absorbed > 0:
            target.shield -= absorbed
            if target.shield <= 1e-9:
                target.shield = 0.0
                target.shield_layers = 0
            self._stats[src_army.side].shield_absorbed += int(round(absorbed))
        remaining = amount - absorbed
        hp_before = target.hp
        target.hp = max(0.0, target.hp - remaining)
        after_troops = target.troops_alive
        kills = max(0, before_troops - after_troops)
        if target.hp <= 0:
            target.alive = False
            target.dots.clear()
        total_dmg = int(round(absorbed + min(remaining, hp_before)))
        page = self._pages.get((src_army.side, target.id))
        st = self._stats[src_army.side]
        hero_name = src_hr.hero.name
        if page is not None:
            page.damage += total_dmg
            page.kills += kills
        st.total_damage += total_dmg
        st.total_kills += kills
        st.hero_damage[hero_name] = st.hero_damage.get(hero_name, 0) + total_dmg
        return {"army": target.id, "damage": total_dmg, "crit": crit, "shielded": int(round(absorbed)), "kills": kills}

    def _roll_proc(self, hrt: HeroRuntime, skill: Skill, t: int) -> bool:
        """Soft-pity proc roll for ACTIVE/PURSUIT skills (nominal chance unchanged)."""
        base = max(0.0, min(1.0, float(skill.proc_chance)))
        eff = self.effective_proc_chance(hrt, skill, t)
        roll = self.rng.random() < eff
        if roll:
            hrt.fail_streak[skill.id] = 0
            hrt.last_cast[skill.id] = t
        else:
            hrt.fail_streak[skill.id] = hrt.fail_streak.get(skill.id, 0) + 1
        return roll

    @staticmethod
    def effective_proc_chance(hrt: HeroRuntime, skill: Skill, t: int) -> float:
        base = max(0.0, min(1.0, float(skill.proc_chance)))
        p = base
        streak = hrt.fail_streak.get(skill.id, 0)
        if streak >= 3:
            p = min(1.0, p + 0.08 * (streak - 2))
        last = hrt.last_cast.get(skill.id)
        if last is not None and 0 <= t - last <= 3:
            p *= 0.5
        return max(0.0, min(1.0, p))

    def _targets_for(self, src_army: Army, skill: Skill, is_normal: bool) -> list[Army]:
        if skill.effect in (EffectKind.SHIELD, EffectKind.HEAL, EffectKind.BUFF):
            pool = self._friends(src_army)
        else:
            pool = self._enemies(src_army)
        if not pool:
            return []
        if is_normal or skill.target == TargetKind.SINGLE:
            return [pool[0]]
        return pool[: max(1, int(skill.max_targets))]

    def _primary_target(self, army: Army) -> Army | None:
        en = self._enemies(army)
        return en[0] if en else None

    def _plan_and_apply(self) -> None:
        t = self.t
        self._normal_acc = {}
        plans: list[dict[str, Any]] = []
        # phase 1: gather all actions from the snapshot (simultaneous intent)
        for side_armies in (self.attackers, self.defenders):
            for army in side_armies:
                if not army.alive or army.hp <= 0:
                    continue
                for slot, hrt in enumerate(army.hero_rt):
                    hero = hrt.hero
                    stunned = hrt.stun_until >= t
                    silenced = hrt.silence_until >= t
                    # pending prepared skills release independently of action second
                    for sid, release_at in list(hrt.prepare.items()):
                        skill = next((s for s in hero.skills if s.id == sid), None)
                        if skill is None:
                            hrt.prepare.pop(sid, None)
                            continue
                        targets = self._targets_for(army, skill, False)
                        if stunned or silenced or not targets:
                            hrt.prepare.pop(sid, None)
                            reason = "stun_or_silence" if (stunned or silenced) else "target_lost"
                            self.timeline.append(TimelineEvent(t, army.side.value, hero.name, "interrupt", skill.name, note=reason))
                            continue
                        if t >= release_at:
                            hrt.prepare.pop(sid, None)
                            plans.append({"army": army, "hrt": hrt, "skill": skill, "targets": targets, "kind": "prepared"})
                    if stunned:
                        continue
                    if (t - 1) % 3 != slot:
                        continue  # hero action seconds: slot0 -> 1,4,7... slot1 -> 2,5,8... slot2 -> 3,6,9...
                    # normal attack (available whenever not stunned, even when silenced)
                    plans.append({"army": army, "hrt": hrt, "skill": None, "kind": "normal", "is_normal": True,
                                  "targets": self._targets_for(army, _NORMAL_SKILL, True)})
                    if silenced:
                        continue
                    for skill in hero.skills:
                        if skill.kind == SkillKind.COMMANDER:
                            if t == slot + 1:
                                plans.append({"army": army, "hrt": hrt, "skill": skill, "kind": "commander",
                                              "targets": self._targets_for(army, skill, False)})
                        elif skill.kind == SkillKind.ACTIVE:
                            if hrt.cooldowns.get(skill.id, 0) > t:
                                continue
                            if hrt.rage + 1e-9 < skill.rage_cost:
                                continue
                            if not self._roll_proc(hrt, skill, t):
                                continue
                            hrt.rage = max(0.0, hrt.rage - skill.rage_cost)
                            hrt.cooldowns[skill.id] = t + skill.cooldown
                            hrt.last_cast[skill.id] = t
                            plans.append({"army": army, "hrt": hrt, "skill": skill, "kind": "skill",
                                          "targets": self._targets_for(army, skill, False)})
                        elif skill.kind == SkillKind.PURSUIT:
                            if hrt.cooldowns.get(skill.id, 0) > t:
                                continue
                            if not self._roll_proc(hrt, skill, t):
                                continue
                            hrt.cooldowns[skill.id] = t + skill.cooldown
                            hrt.last_cast[skill.id] = t
                            plans.append({"army": army, "hrt": hrt, "skill": skill, "kind": "skill",
                                          "targets": self._targets_for(army, skill, False)})
                        elif skill.kind == SkillKind.PREPARED:
                            if skill.id in hrt.prepare or hrt.cooldowns.get(skill.id, 0) > t:
                                continue
                            hrt.prepare[skill.id] = t + max(1.0, skill.prepare_time)
                            hrt.cooldowns[skill.id] = t + max(1.0, skill.prepare_time) + skill.cooldown
                    # rage from normal attack (will be added when normal resolves)
        # phase 2: resolve non-damage first (shields/heals/buffs/control), then damage
        non_damage = [p for p in plans if p["skill"] is not None and p["skill"].effect != EffectKind.DAMAGE]
        non_ids = {id(p) for p in non_damage}
        damage_plans = [p for p in plans if id(p) not in non_ids]
        # shield/heal/buff first so same-second shields soak same-second damage
        for plan in non_damage:
            self._resolve_support(plan, t)
        # damage plans; normal attacks are merged per (side, target)
        for plan in damage_plans:
            self._resolve_damage(plan, t)
        # rage gain for all normal attacks executed this second
        for plan in plans:
            if plan["kind"] == "normal" and plan["targets"]:
                plan["hrt"].rage = min(BASE_RAGE_CAP, plan["hrt"].rage + NORMAL_ATTACK_RAGE + 0)
        # flush merged normal attack events (one per side+target+second)
        self._flush_normal_events(t)

    def _resolve_support(self, plan: dict[str, Any], t: int) -> None:
        army: Army = plan["army"]
        hrt: HeroRuntime = plan["hrt"]
        hero = hrt.hero
        skill: Skill = plan["skill"]
        targets = plan["targets"]
        if not targets:
            return
        st = self._stats[army.side]
        cast_page = st.pages[0] if st.pages else None
        if skill.effect == EffectKind.SHIELD:
            for tgt in targets:
                tgt.shield += skill.value
                tgt.shield_layers += 1
                tgt.shield_until = max(tgt.shield_until, t + max(1.0, skill.duration))
            self.timeline.append(TimelineEvent(t, army.side.value, hero.name, "shield", skill.name,
                                               targets=[{"army": x.id, "value": int(skill.value)} for x in targets]))
            if cast_page is not None:
                cast_page.skill_casts[skill.name] = cast_page.skill_casts.get(skill.name, 0) + 1
        elif skill.effect == EffectKind.HEAL:
            for tgt in targets:
                before = tgt.hp
                tgt.hp = min(tgt.max_hp, tgt.hp + skill.value)
                healed = tgt.hp - before
                self._stats[army.side].healed += int(round(healed))
            self.timeline.append(TimelineEvent(t, army.side.value, hero.name, "heal", skill.name,
                                               targets=[{"army": x.id, "value": int(skill.value)} for x in targets]))
            if cast_page is not None:
                cast_page.skill_casts[skill.name] = cast_page.skill_casts.get(skill.name, 0) + 1
        elif skill.effect in (EffectKind.BUFF, EffectKind.DEBUFF):
            for tgt in targets:
                sign = -1.0 if skill.effect == EffectKind.DEBUFF else 1.0
                tgt.buffs.append(Buff(skill.buff_kind, sign * skill.value, t + max(1.0, skill.duration), hero.name))
            self.timeline.append(TimelineEvent(t, army.side.value, hero.name, "buff" if skill.effect == EffectKind.BUFF else "debuff",
                                               skill.name, note=skill.buff_kind))
            if cast_page is not None:
                cast_page.skill_casts[skill.name] = cast_page.skill_casts.get(skill.name, 0) + 1
        elif skill.effect in (EffectKind.STUN, EffectKind.SILENCE):
            for tgt in targets:
                for h in tgt.hero_rt:
                    if skill.effect == EffectKind.STUN:
                        h.stun_until = max(h.stun_until, t + max(1.0, skill.duration))
                    else:
                        h.silence_until = max(h.silence_until, t + max(1.0, skill.duration))
                # interrupting a prepared skill on the affected heroes
                for h in tgt.hero_rt:
                    if h.prepare:
                        h.prepare.clear()
                        self.timeline.append(TimelineEvent(t, tgt.side.value, h.hero.name, "interrupt", "", note="stun_or_silence"))
            self.timeline.append(TimelineEvent(t, army.side.value, hero.name,
                                               "control", skill.name, note=skill.effect.value,
                                               targets=[{"army": x.id} for x in targets]))
            if cast_page is not None:
                cast_page.skill_casts[skill.name] = cast_page.skill_casts.get(skill.name, 0) + 1
        elif skill.effect == EffectKind.DOT:
            for tgt in targets:
                tgt.dots.append({
                    "source_army": army, "source_hr": hrt, "skill_name": skill.name,
                    "attack_type": skill.attack_type, "ignore_defense": skill.ignore_defense,
                    "can_crit": skill.can_crit, "dps": skill.dot_dps or skill.value,
                    "until": t + max(1.0, skill.duration),
                })
            self.timeline.append(TimelineEvent(t, army.side.value, hero.name, "dot_apply", skill.name,
                                               targets=[{"army": x.id} for x in targets]))
            if cast_page is not None:
                cast_page.skill_casts[skill.name] = cast_page.skill_casts.get(skill.name, 0) + 1

    def _resolve_damage(self, plan: dict[str, Any], t: int) -> None:
        army: Army = plan["army"]
        hrt: HeroRuntime = plan["hrt"]
        hero = hrt.hero
        skill: Skill | None = plan["skill"]
        is_normal = bool(plan.get("is_normal"))
        kind = plan["kind"]
        targets: list[Army] = plan["targets"]
        if not targets:
            return
        if is_normal:
            for tgt in targets:
                dmg, crit = self._hit(army, hrt, tgt, None, True, t)
                self._apply_damage(tgt, dmg, army, hrt, "normal", "", crit, t)
                key = (army.side.value, tgt.id)
                acc = self._normal_acc.setdefault(key, {"hits": 0, "damage": 0, "heroes": [], "crits": 0, "t": t})
                acc["hits"] += 1
                acc["damage"] += int(round(dmg))
                acc["crits"] += 1 if crit else 0
                acc["heroes"].append(hero.name)
                page = self._pages.get((army.side, tgt.id))
                if page is not None:
                    page.normal_hits += 1
                    page.normal_damage += int(round(dmg))
            return
        assert skill is not None
        if skill.effect != EffectKind.DAMAGE:
            return
        target_events = []
        total = 0
        any_crit = False
        for tgt in targets:
            dmg, crit = self._hit(army, hrt, tgt, skill, False, t)
            ev = self._apply_damage(tgt, dmg, army, hrt, "skill", skill.name, crit, t)
            tgt_page = self._pages.get((army.side, tgt.id))
            if tgt_page is not None:
                tgt_page.skill_casts[skill.name] = tgt_page.skill_casts.get(skill.name, 0) + 1
            target_events.append(ev)
            total += ev["damage"]
            any_crit = any_crit or crit
        kind_label = "commander" if kind == "commander" else ("prepared" if kind == "prepared" else "skill")
        self.timeline.append(TimelineEvent(t, army.side.value, hero.name, kind_label, skill.name,
                                           damage=total, crit=any_crit, targets=target_events))

    def _flush_normal_events(self, t: int) -> None:
        for (side, target_id), acc in self._normal_acc.items():
            self.timeline.append(TimelineEvent(t, side, "、".join(dict.fromkeys(acc["heroes"])), "normal",
                                               "", damage=acc["damage"], crit=acc["crits"] > 0,
                                               targets=[{"army": target_id, "damage": acc["damage"], "hits": acc["hits"]}],
                                               note=f"hits={acc['hits']}"))

    def _finish(self, outcome: BattleOutcome, retreat_side: str = "") -> BattleReport:
        for side, armies in ((Side.ATTACKER, self.attackers), (Side.DEFENDER, self.defenders)):
            st = self._stats[side]
            st.remaining_troops = sum(a.troops_alive for a in armies)
            st.losses = max(0, st.initial_troops - st.remaining_troops)
            st.dead, st.heavy_wounded, st.light_wounded = compute_casualties(st.losses, self.dead_ratio, self.heavy_ratio)
        return BattleReport(
            outcome=outcome,
            rounds=self.t,
            attacker=self._stats[Side.ATTACKER],
            defender=self._stats[Side.DEFENDER],
            timeline=self.timeline,
            retreat_side=retreat_side,
        )


_NORMAL_SKILL = Skill(id=-1, name="normal", kind=SkillKind.ACTIVE, target=TargetKind.SINGLE)
