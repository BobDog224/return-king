"""Sandbox team battle simulation built on server/battle.py.

Uses the player's real save (heroes 14/18/16, 精锐剑士 1,500) plus sandbox
skill coefficients (the real hero skill table ``CombatHeroSkillConf.pbin`` is
AOEPBIN and not decrypted yet; its readable shards only cover other skill id
ranges).  The output is a BattleReport JSON sample used to validate the engine
end-to-end and to prepare the world/resource-point battle protocol.

Run:  python server/sim_battle.py [seed]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import battle
import hero_skill_kits
import player_data


def sandbox_skills(hero_id: int) -> list[battle.Skill]:
    """Sandbox skill kits for the three starter heroes.

    Names/roles follow the hero skill panel (避芒击惰/毁灭的预示/军神赠礼/燎天之火/
    灵光乍现/胜利的代价…); coefficients are sandbox values until the real
    CombatHeroSkillConf data is available.
    """
    if hero_id == 14:  # 孙武: 谋略主将 + 燃烧
        return [
            battle.Skill(id=200016, name="上兵伐谋(沙盒)", kind=battle.SkillKind.COMMANDER,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.AOE,
                         multiplier=1.6, max_targets=2, attack_type="strategy", can_crit=True),
            battle.Skill(id=200063, name="燎天之火(沙盒)", kind=battle.SkillKind.ACTIVE,
                         effect=battle.EffectKind.DOT, target=battle.TargetKind.SINGLE,
                         dot_dps=0.45, duration=3.0, proc_chance=0.25, cooldown=6.0,
                         rage_cost=0.0, attack_type="strategy", can_crit=True),
        ]
    if hero_id == 18:  # 曹操: 武力主将 + 追击
        return [
            battle.Skill(id=200065, name="军神赠礼(沙盒)", kind=battle.SkillKind.COMMANDER,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.AOE,
                         multiplier=1.5, max_targets=2, attack_type="force", can_crit=True),
            battle.Skill(id=200008, name="避芒击惰(沙盒)", kind=battle.SkillKind.PURSUIT,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.SINGLE,
                         multiplier=1.0, proc_chance=0.35, cooldown=4.0,
                         attack_type="force", can_crit=True),
        ]
    if hero_id == 16:  # 腓力四世: 护盾/减伤型
        return [
            battle.Skill(id=200064, name="胜利的代价(沙盒)", kind=battle.SkillKind.COMMANDER,
                         effect=battle.EffectKind.SHIELD, target=battle.TargetKind.SINGLE,
                         value=900.0, duration=6.0),
            battle.Skill(id=200060, name="毁灭的预示(沙盒)", kind=battle.SkillKind.PREPARED,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.SINGLE,
                         multiplier=2.0, prepare_time=3.0, cooldown=8.0,
                         attack_type="force", can_crit=True),
        ]
    return []


def _hero_from_save(
    h: dict,
    player: player_data.Player | None = None,
    skill_levels: dict[int, int] | None = None,
) -> battle.Hero:
    # 城堡设施加成：201/202/203 全体英雄三维 + 503 智谋型英雄三维。
    props = player_data.hero_property_values(h, player)
    hid = int(h["id"])
    # Round 132：真实技能套件 = 初始三英雄沙盒套件 + 合并表（CombatHeroSkillConf_24_merge）
    # 参数驱动的技能（仅已建模的 5 个直接伤害/额外普攻类技能；其余合并技能 data-only）。
    equipped = player_data.hero_equipped_skills(h)
    merge_skills = hero_skill_kits.merge_kits_for(equipped, skill_levels)
    skills = list(sandbox_skills(hid))
    have = {s.id for s in skills}
    skills.extend(s for s in merge_skills if s.id not in have)
    return battle.Hero(
        id=hid,
        name=f"英雄{hid}",
        force=props[1],
        strategy=props[3],
        defense=props[2],
        attack_type="adaptive",
        crit_rate=0.08,
        crit_damage=1.5,
        skills=skills,
    )


def build_attacker(
    player: player_data.Player, skill_levels: dict[int, int] | None = None
) -> battle.Army:
    team = player.teams[0] if player.teams else {"heroes": [14, 18, 16], "soldier_num": 1500}
    hero_ids = [int(x) for x in team.get("heroes", [])] or [14, 18, 16]
    by_id = {int(h["id"]): h for h in player.heroes}
    if skill_levels is None:
        skill_levels = {
            int(sk.get("id", 0)): int(sk.get("level", 1) or 1)
            for sk in getattr(player, "skills", None) or []
        }
    heroes = [
        _hero_from_save(by_id.get(hid, {"id": hid, "level": 20, "star_level": 5}), player, skill_levels)
        for hid in hero_ids
    ]
    troops = int(team.get("soldier_num") or 0) or 1500
    # 兵种攻防：401-404 兵种攻击%/701-704 兵种防御%（按队伍兵种映射；soldier_id=1
    # 为初始占位，按主力精锐剑士 101001003 处理）。
    soldier_id = int(team.get("soldier_id") or 0)
    if soldier_id < 1_000_000:
        soldier_id = 101001003
    atk_pct, def_pct = player_data.castle_tech_arm_mods(player, soldier_id)
    return battle.Army(
        id="attacker_team1",
        side=battle.Side.ATTACKER,
        name="主力部队",
        heroes=heroes,
        troops=troops,
        hp_per_troop=10.0,
        damage_scale=10.0,
        extra_damage_up=atk_pct,
        extra_damage_down=def_pct,
    )


def build_defender() -> list[battle.Army]:
    """Two sandbox defender armies (multi-enemy pages; 两队守军同时集火)."""
    boss = battle.Hero(
        id=9001, name="蛮族首领", force=120.0, strategy=90.0, defense=100.0,
        attack_type="adaptive", crit_rate=0.05, crit_damage=1.5,
        skills=[
            battle.Skill(id=90001, name="蛮族突击", kind=battle.SkillKind.COMMANDER,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.SINGLE,
                         multiplier=1.4, attack_type="force", can_crit=True),
            battle.Skill(id=90002, name="重击", kind=battle.SkillKind.ACTIVE,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.SINGLE,
                         multiplier=1.2, proc_chance=0.30, cooldown=5.0,
                         attack_type="force", can_crit=True),
        ],
    )
    guard = battle.Hero(
        id=9002, name="守军百夫长", force=95.0, strategy=80.0, defense=80.0,
        attack_type="adaptive", crit_rate=0.05, crit_damage=1.5,
        skills=[
            battle.Skill(id=90003, name="盾击", kind=battle.SkillKind.ACTIVE,
                         effect=battle.EffectKind.DAMAGE, target=battle.TargetKind.SINGLE,
                         multiplier=1.0, proc_chance=0.35, cooldown=5.0,
                         attack_type="force", can_crit=True),
        ],
    )
    return [
        battle.Army(id="defender_guard1", side=battle.Side.DEFENDER, name="资源地守军·一队",
                    heroes=[boss], troops=900, hp_per_troop=10.0, damage_scale=10.0),
        battle.Army(id="defender_guard2", side=battle.Side.DEFENDER, name="资源地守军·二队",
                    heroes=[guard], troops=700, hp_per_troop=10.0, damage_scale=10.0),
    ]


def run_sample_battle(
    seed: int = 20261227,
    max_rounds: int | None = 600,
    castle_tech: dict[int, int] | None = None,
    skill_levels: dict[int, int] | None = None,
) -> battle.BattleReport:
    player = player_data.Player(uid=7116277387, openid="sandbox", name="本地领主")
    if castle_tech:
        player.castle_tech = {str(int(k)): int(v) for k, v in castle_tech.items()}
    attacker = build_attacker(player, skill_levels)
    defenders = build_defender()
    engine = battle.Battle([attacker], defenders, seed=seed, max_rounds=max_rounds,
                           dead_ratio=0.35, heavy_ratio=0.5)
    return engine.run()


# ---- Round 132：合并技能（CombatHeroSkillConf_24_merge）接入对照 ----------------------
# 受控沙盒：同一名 30 级英雄（武将三维一致）装配 3 个合并技能 200256/200263/200264，
# 同种子、同守军，比较「未接入（无技能）vs 接入 Lv1 vs 接入 Lv10」的伤害/击杀/回合/技能统计。
MERGE_TEST_SKILLS = (200256, 200263, 200264)
MERGE_TEST_HERO = {
    "id": 29153,
    "level": 30,
    "star_level": 5,
    "attr_point": 0,
    "attr_add": {},
    "skills": list(MERGE_TEST_SKILLS),
}


def build_merge_attacker(level: int = 1, use_merge: bool = True, castle_tech: dict[int, int] | None = None) -> battle.Army:
    """Controlled attacker with a hero equipped with 3 merged skills (Lv1..10)."""
    player = player_data.Player(uid=7116277387, openid="sandbox", name="本地领主")
    if castle_tech:
        player.castle_tech = {str(int(k)): int(v) for k, v in castle_tech.items()}
    hero = dict(MERGE_TEST_HERO)
    if not use_merge:
        hero = dict(hero)
        hero["skills"] = []  # 未接入前：该英雄没有任何技能（只有普通攻击）
    h = _hero_from_save(hero, player, {sid: int(level) for sid in MERGE_TEST_SKILLS})
    return battle.Army(
        id="attacker_team1",
        side=battle.Side.ATTACKER,
        name="主力部队",
        heroes=[h],
        troops=1500,
        hp_per_troop=10.0,
        damage_scale=10.0,
    )


def run_merge_battle(
    level: int = 1, use_merge: bool = True, seed: int = 20261227, max_rounds: int | None = 600
) -> battle.BattleReport:
    attacker = build_merge_attacker(level=level, use_merge=use_merge)
    defenders = build_defender()
    engine = battle.Battle(
        [attacker], defenders, seed=seed, max_rounds=max_rounds, dead_ratio=0.35, heavy_ratio=0.5
    )
    return engine.run()


def skill_stats_from_report(report: battle.BattleReport, side: str = "attacker") -> dict[str, dict[str, Any]]:
    """Aggregate per-skill cast count & damage from the real battle timeline."""
    out: dict[str, dict[str, Any]] = {}
    for e in report.timeline:
        if e.side != side or e.kind != "skill":
            continue
        row = out.setdefault(e.skill, {"casts": 0, "damage": 0})
        row["casts"] += 1
        row["damage"] += int(e.damage)
    return out


def merge_compare(seed: int = 20261227) -> dict[str, Any]:
    """Run before/after comparison and write 3 report JSONs for evidence."""
    import json as _json

    runs = {
        "before_no_merge": run_merge_battle(level=1, use_merge=False, seed=seed),
        "after_merge_lv1": run_merge_battle(level=1, use_merge=True, seed=seed),
        "after_merge_lv10": run_merge_battle(level=10, use_merge=True, seed=seed),
    }
    files = {
        "before_no_merge": "r132_merge_battle_before.json",
        "after_merge_lv1": "r132_merge_battle_after_lv1.json",
        "after_merge_lv10": "r132_merge_battle_after_lv10.json",
    }
    summary: dict[str, Any] = {"seed": seed, "runs": {}}
    for key, rep in runs.items():
        data = rep.to_dict()
        out = ROOT / "analysis" / files[key]
        out.write_text(_json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        atk = data["attacker"]
        stats = skill_stats_from_report(rep)
        summary["runs"][key] = {
            "outcome": data["outcome"],
            "rounds": data["rounds"],
            "attacker_damage": atk["total_damage"],
            "attacker_kills": atk["total_kills"],
            "attacker_remaining": atk["remaining_troops"],
            "skill_stats": stats,
            "report": files[key],
        }
    return summary


def main() -> None:
    if "--merge-compare" in sys.argv:
        seed = next((int(a) for a in sys.argv[1:] if a.lstrip("-").isdigit()), 20261227)
        info = merge_compare(seed)
        print(f"merge-compare seed={seed}")
        for key, row in info["runs"].items():
            print(
                f"  {key}: outcome={row['outcome']} rounds={row['rounds']} "
                f"dmg={row['attacker_damage']} kills={row['attacker_kills']} "
                f"remaining={row['attacker_remaining']} skills={row['skill_stats']} -> {row['report']}"
            )
        print("merge kit coefficients:")
        for sid in hero_skill_kits.MERGE_MODELED_IDS:
            for lv in (1, 10):
                print("  ", hero_skill_kits.merge_skill_coeffs(sid, lv))
        print("data-only (not modeled in battle engine):", list(hero_skill_kits.MERGE_DATA_ONLY_IDS))
        return
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
    report = run_sample_battle(seed=seed)
    data = report.to_dict()
    out = ROOT / "analysis" / "sample_battle_report.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"outcome={data['outcome']} rounds={data['rounds']} seed={seed} -> {out}")
    for side in ("attacker", "defender"):
        st = data[side]
        print(f"  {side}: initial={st['initial_troops']} remaining={st['remaining_troops']} "
              f"losses={st['losses']} dead={st['dead']} heavy={st['heavy_wounded']} light={st['light_wounded']} "
              f"kills={st['total_kills']} dmg={st['total_damage']} shield={st['shield_absorbed']} healed={st['healed']}")
        for p in st["pages"]:
            print(f"    page {p['enemy_name']}: dmg={p['damage']} kills={p['kills']} casts={p['skill_casts']} normal_hits={p['normal_hits']}")
    print(f"  timeline events: {len(data['timeline'])}")
    # 城堡设施效果对照：101 后勤营 Lv2 / 201-203 英雄三维 Lv1 / 503 谋略之杖 Lv1 /
    # 401 刀剑坊 Lv2 / 701 盾墙 Lv1。写第二份报告并对比。
    tech = {101: 2, 201: 1, 202: 1, 203: 1, 503: 1, 401: 2, 701: 1}
    report_tech = run_sample_battle(seed=seed, castle_tech=tech)
    data_tech = report_tech.to_dict()
    out_tech = ROOT / "analysis" / "sample_battle_report_tech.json"
    out_tech.write_text(json.dumps(data_tech, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"castle-tech {tech}: outcome={data_tech['outcome']} rounds={data_tech['rounds']} -> {out_tech}")
    for side in ("attacker", "defender"):
        a, b = data[side], data_tech[side]
        print(
            f"  {side}: dmg {a['total_damage']} -> {b['total_damage']}  "
            f"kills {a['total_kills']} -> {b['total_kills']}  "
            f"remaining {a['remaining_troops']} -> {b['remaining_troops']}"
        )


if __name__ == "__main__":
    main()
