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


def _hero_from_save(h: dict, player: player_data.Player | None = None) -> battle.Hero:
    # 城堡设施加成：201/202/203 全体英雄三维 + 503 智谋型英雄三维。
    props = player_data.hero_property_values(h, player)
    return battle.Hero(
        id=int(h["id"]),
        name=f"英雄{int(h['id'])}",
        force=props[1],
        strategy=props[3],
        defense=props[2],
        attack_type="adaptive",
        crit_rate=0.08,
        crit_damage=1.5,
        skills=sandbox_skills(int(h["id"])),
    )


def build_attacker(player: player_data.Player) -> battle.Army:
    team = player.teams[0] if player.teams else {"heroes": [14, 18, 16], "soldier_num": 1500}
    hero_ids = [int(x) for x in team.get("heroes", [])] or [14, 18, 16]
    by_id = {int(h["id"]): h for h in player.heroes}
    heroes = [_hero_from_save(by_id.get(hid, {"id": hid, "level": 20, "star_level": 5}), player) for hid in hero_ids]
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
) -> battle.BattleReport:
    player = player_data.Player(uid=7116277387, openid="sandbox", name="本地领主")
    if castle_tech:
        player.castle_tech = {str(int(k)): int(v) for k, v in castle_tech.items()}
    attacker = build_attacker(player)
    defenders = build_defender()
    engine = battle.Battle([attacker], defenders, seed=seed, max_rounds=max_rounds,
                           dead_ratio=0.35, heavy_ratio=0.5)
    return engine.run()


def main() -> None:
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
