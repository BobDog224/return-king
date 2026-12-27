"""Unit tests for the combat engine core (rules from 《重返帝国更新记录》)."""
from __future__ import annotations

import os
import sys
import unittest
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import battle
from battle import (
    Army,
    Battle,
    BattleOutcome as O,
    Buff,
    EffectKind as E,
    Hero,
    HeroRuntime,
    Skill,
    SkillKind as K,
    Side,
    TargetKind as T,
)


def mk_hero(name="H1", force=100.0, strategy=0.0, defense=0.0, skills=None,
            crit_rate=0.0, crit_damage=1.5, attack_type="force"):
    return Hero(
        id=(abs(hash(name)) % 100000) + 1,
        name=name,
        force=force,
        strategy=strategy,
        defense=defense,
        attack_type=attack_type,
        crit_rate=crit_rate,
        crit_damage=crit_damage,
        skills=list(skills or []),
    )


def mk_army(aid, side, heroes, troops=1000, hp_per_troop=10.0, damage_scale=10.0,
            defense=0.0, extra_damage_up=0.0, extra_damage_down=0.0):
    return Army(
        id=aid,
        side=side,
        name=aid,
        heroes=list(heroes),
        troops=troops,
        hp_per_troop=hp_per_troop,
        damage_scale=damage_scale,
        defense=defense,
        extra_damage_up=extra_damage_up,
        extra_damage_down=extra_damage_down,
    )


def plain_army(aid, side, force=100.0, troops=100000, **kw):
    return mk_army(aid, side, [mk_hero(aid + "H", force=force)], troops=troops, **kw)


class BattleRuleTests(unittest.TestCase):
    # ---- R1: simultaneous resolution / same-second wipe -------------------
    def test_same_second_wipe_attacker_loses(self):
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=1000.0)], troops=1,
                      hp_per_troop=1.0, damage_scale=10.0)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=1000.0)], troops=1,
                      hp_per_troop=1.0, damage_scale=10.0)
        rep = Battle([atk], [dfd], seed=1).run()
        self.assertEqual(rep.outcome, O.DEFENDER_WIN)
        self.assertEqual(rep.rounds, 1)
        self.assertEqual(rep.attacker.remaining_troops, 0)
        self.assertEqual(rep.defender.remaining_troops, 0)

    # ---- R2: additive damage modifiers, 80% caps --------------------------
    def _hit_damage(self, up=0.0, red=0.0, defense=0.0, ignore=0.0,
                    outdown=None, strategy=0.0):
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=100.0, strategy=strategy)],
                      troops=1000, damage_scale=10.0, extra_damage_up=up)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=100.0)], troops=1000,
                      damage_scale=10.0, defense=defense, extra_damage_down=red)
        if outdown is not None:
            atk.buffs.append(Buff("out_dmg_down", outdown, 10.0, "test"))
        b = Battle([atk], [dfd], seed=1)
        sk = Skill(id=9, name="S", kind=K.ACTIVE, effect=E.DAMAGE, target=T.SINGLE,
                   multiplier=1.0, attack_type="adaptive", can_crit=False, ignore_defense=ignore)
        dmg, crit = b._hit(atk, atk.hero_rt[0], dfd, sk, False, 1)
        self.assertFalse(crit)
        return dmg

    def test_damage_bonus_and_reduction_are_additive(self):
        neutral = self._hit_damage()
        self.assertAlmostEqual(neutral, 1000.0, places=3)
        # 30% up + 30% down cancel exactly (old multiplicative model gave 0.91).
        self.assertAlmostEqual(self._hit_damage(up=0.3, red=0.3), neutral, places=3)
        self.assertAlmostEqual(self._hit_damage(up=0.3), 1300.0, places=3)
        self.assertAlmostEqual(self._hit_damage(up=0.3, red=0.5), 800.0, places=3)

    def test_damage_reduction_capped_at_80_percent(self):
        # 受到伤害降低 up to 80% -> damage never below 20%.
        self.assertAlmostEqual(self._hit_damage(red=0.8), 200.0, places=3)
        self.assertAlmostEqual(self._hit_damage(red=2.0), 200.0, places=3)
        # enemy-inflicted 造成伤害降低 is also capped at 80%.
        self.assertAlmostEqual(self._hit_damage(outdown=2.0), 200.0, places=3)
        # 50% up vs capped 80% reduction -> 1 + 0.5 - 0.8 = 0.7
        self.assertAlmostEqual(self._hit_damage(up=0.5, red=2.0), 700.0, places=3)

    def test_ignore_defense_improves_against_high_defense(self):
        no_ignore = self._hit_damage(defense=600.0, ignore=0.0)
        half_ignore = self._hit_damage(defense=600.0, ignore=0.5)
        self.assertAlmostEqual(no_ignore, 1000.0 * (1 - 600 / 900), places=3)
        self.assertAlmostEqual(half_ignore, 1000.0 * (1 - 300 / 600), places=3)
        self.assertGreater(half_ignore, no_ignore)

    # ---- R3: commander timing 1/2/3 --------------------------------------
    def test_commander_skills_fire_at_seconds_1_2_3(self):
        heroes = []
        for i, name in enumerate(["H1", "H2", "H3"]):
            sk = Skill(id=10 + i, name=f"C{i + 1}", kind=K.COMMANDER, effect=E.DAMAGE,
                       target=T.SINGLE, multiplier=1.0, attack_type="force", can_crit=False)
            heroes.append(mk_hero(name, force=1.0, skills=[sk]))
        atk = mk_army("A", Side.ATTACKER, heroes, troops=1000, damage_scale=10.0)
        dfd = plain_army("D", Side.DEFENDER, force=0.0, troops=100000)
        rep = Battle([atk], [dfd], seed=1, max_rounds=3).run()
        cmds = [(e.t, e.hero) for e in rep.timeline if e.kind == "commander"]
        self.assertEqual(cmds, [(1, "H1"), (2, "H2"), (3, "H3")])
        self.assertEqual(rep.outcome, O.BATTLE_END)

    def test_heroes_act_on_their_own_second_every_three_seconds(self):
        atk = mk_army(
            "A", Side.ATTACKER,
            [mk_hero("H1", force=1.0), mk_hero("H2", force=1.0), mk_hero("H3", force=1.0)],
            troops=1000, damage_scale=10.0,
        )
        dfd = plain_army("D", Side.DEFENDER, force=0.0, troops=100000)
        rep = Battle([atk], [dfd], seed=1, max_rounds=6).run()
        normals = [e for e in rep.timeline if e.kind == "normal" and e.side == "attacker"]
        self.assertEqual([e.t for e in normals], [1, 2, 3, 4, 5, 6])
        self.assertEqual([e.hero for e in normals], ["H1", "H2", "H3", "H1", "H2", "H3"])

    # ---- R3: prepared skills ---------------------------------------------
    def _prepared_skill(self):
        return Skill(id=7, name="Prep", kind=K.PREPARED, effect=E.DAMAGE, target=T.SINGLE,
                     multiplier=1.0, prepare_time=3.0, attack_type="force", can_crit=False)

    def test_prepared_skill_releases_after_three_seconds(self):
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=1.0, skills=[self._prepared_skill()])],
                      troops=1000, damage_scale=10.0)
        dfd = plain_army("D", Side.DEFENDER, force=0.0, troops=100000)
        rep = Battle([atk], [dfd], seed=1, max_rounds=4).run()
        prep = [e for e in rep.timeline if e.kind == "prepared"]
        self.assertEqual([(e.t, e.hero) for e in prep], [(4, "AH")])

    def test_prepared_skill_interrupted_by_stun(self):
        stun = Skill(id=8, name="Stun", kind=K.ACTIVE, effect=E.STUN, target=T.SINGLE,
                     proc_chance=1.0, cooldown=100.0, rage_cost=0.0, duration=3.0)
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=1.0, skills=[self._prepared_skill()])],
                      troops=1000, damage_scale=10.0)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=0.0, skills=[stun])],
                      troops=100000, damage_scale=10.0)
        rep = Battle([atk], [dfd], seed=1, max_rounds=6).run()
        self.assertEqual([e for e in rep.timeline if e.kind == "prepared"], [])
        interrupts = [e for e in rep.timeline if e.kind == "interrupt" and e.hero == "AH"]
        self.assertTrue(interrupts)
        self.assertEqual(interrupts[0].t, 1)

    # ---- R4: soft pity for active/pursuit procs --------------------------
    def test_proc_pity_formula(self):
        h = mk_hero("P")
        hrt = HeroRuntime(h)
        sk = Skill(id=5, name="Act", kind=K.ACTIVE, proc_chance=0.3)
        self.assertAlmostEqual(Battle.effective_proc_chance(hrt, sk, 10), 0.3)
        hrt.fail_streak[5] = 3
        self.assertAlmostEqual(Battle.effective_proc_chance(hrt, sk, 10), 0.38)
        hrt.fail_streak[5] = 5
        self.assertAlmostEqual(Battle.effective_proc_chance(hrt, sk, 10), 0.54)
        hrt.fail_streak[5] = 20
        self.assertAlmostEqual(Battle.effective_proc_chance(hrt, sk, 10), 1.0)
        hrt2 = HeroRuntime(h)
        hrt2.last_cast[5] = 8
        self.assertAlmostEqual(Battle.effective_proc_chance(hrt2, sk, 10), 0.15)
        self.assertAlmostEqual(Battle.effective_proc_chance(hrt2, sk, 14), 0.3)

    # ---- R6: normal attacks merged per second ----------------------------
    def test_normal_attacks_merged_per_second_per_target(self):
        atk_a = mk_army("A", Side.ATTACKER, [mk_hero("H1", force=100.0)], troops=1000, damage_scale=10.0)
        atk_b = mk_army("B", Side.ATTACKER, [mk_hero("H2", force=100.0)], troops=1000, damage_scale=10.0)
        dfd = plain_army("D", Side.DEFENDER, force=0.0, troops=100000)
        rep = Battle([atk_a, atk_b], [dfd], seed=1, max_rounds=1).run()
        ev = [e for e in rep.timeline if e.kind == "normal" and e.side == "attacker" and e.t == 1]
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0].damage, 2000)
        self.assertEqual(ev[0].targets[0]["hits"], 2)
        self.assertEqual(rep.attacker.pages[0].normal_hits, 2)
        self.assertEqual(rep.attacker.pages[0].normal_damage, 2000)

    # ---- R6 + R5: AoE multi-target, per-enemy pages ----------------------
    def test_aoe_hits_multiple_enemies_and_pages_sum(self):
        aoe = Skill(id=11, name="AOE", kind=K.COMMANDER, effect=E.DAMAGE, target=T.AOE,
                    multiplier=2.0, max_targets=2, attack_type="force", can_crit=False)
        atk = mk_army("A", Side.ATTACKER, [mk_hero("H1", force=100.0, skills=[aoe])],
                      troops=1000, damage_scale=10.0)
        defs = [plain_army(f"D{i}", Side.DEFENDER, force=0.0, troops=10000) for i in range(3)]
        rep = Battle([atk], defs, seed=1, max_rounds=1).run()
        self.assertEqual(rep.outcome, O.BATTLE_END)
        st = rep.attacker
        pages = {p.enemy_army_id: p for p in st.pages}
        self.assertEqual(len(st.pages), 3)
        # normal 1000 on D0; AoE 2000 on D0 and D1; D2 untouched.
        self.assertEqual(pages["D0"].damage, 3000)
        self.assertEqual(pages["D1"].damage, 2000)
        self.assertEqual(pages["D2"].damage, 0)
        self.assertEqual(sum(p.damage for p in st.pages), st.total_damage)
        self.assertEqual(st.total_damage, 5000)
        self.assertEqual(sum(p.kills for p in st.pages), st.total_kills)
        self.assertEqual(st.total_kills, 300 + 200)
        self.assertEqual(pages["D0"].skill_casts.get("AOE"), 1)
        self.assertEqual(pages["D1"].skill_casts.get("AOE"), 1)
        self.assertNotIn("AOE", pages["D2"].skill_casts)
        # the AoE timeline event lists both target events
        aoe_ev = [e for e in rep.timeline if e.kind == "commander"][0]
        self.assertEqual(sorted(t["army"] for t in aoe_ev.targets), ["D0", "D1"])
        # serializable report dict
        d = rep.to_dict()
        self.assertEqual(d["outcome"], "battle_ended" if False else "battle_end")
        self.assertEqual(len(d["attacker"]["pages"]), 3)

    # ---- R8: shields absorb before HP ------------------------------------
    def test_shield_absorbs_before_hp(self):
        shield_sk = Skill(id=21, name="Shield", kind=K.ACTIVE, effect=E.SHIELD, target=T.SINGLE,
                          value=500.0, duration=5.0, proc_chance=1.0, cooldown=0.0, rage_cost=0.0)
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=100.0)], troops=1000, damage_scale=10.0)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=0.0, skills=[shield_sk])],
                      troops=100, hp_per_troop=10.0, damage_scale=10.0)
        rep = Battle([atk], [dfd], seed=1, max_rounds=1).run()
        self.assertEqual(rep.attacker.shield_absorbed, 500)
        self.assertEqual(rep.defender.losses, 50)
        self.assertEqual(rep.defender.remaining_troops, 50)
        shield_ev = [e for e in rep.timeline if e.kind == "shield"]
        self.assertEqual(len(shield_ev), 1)

    # ---- R5: DoT can crit; crit display ----------------------------------
    def test_dot_can_crit(self):
        dot = Skill(id=31, name="Burn", kind=K.ACTIVE, effect=E.DOT, dot_dps=0.5, duration=3.0,
                    proc_chance=1.0, cooldown=100.0, rage_cost=0.0, target=T.SINGLE,
                    can_crit=True, attack_type="force")
        atk = mk_army("A", Side.ATTACKER,
                      [mk_hero("AH", force=100.0, crit_rate=1.0, crit_damage=2.0, skills=[dot])],
                      troops=1000, damage_scale=10.0)
        dfd = plain_army("D", Side.DEFENDER, force=0.0, troops=100000)
        rep = Battle([atk], [dfd], seed=1, max_rounds=2).run()
        dots = [e for e in rep.timeline if e.kind == "dot" and e.t == 2]
        self.assertEqual(len(dots), 1)
        self.assertTrue(dots[0].crit)
        self.assertEqual(dots[0].damage, 1000)  # 100 * 10 * crit2 * dps0.5

    # ---- R7: retreat / round limit = BATTLE_END, casualties kept ---------
    def test_retreat_is_battle_end_and_keeps_casualties(self):
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=100.0)], troops=1000, damage_scale=10.0)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=0.0)], troops=1000,
                      hp_per_troop=10.0, damage_scale=10.0)
        b = Battle([atk], [dfd], seed=1)
        b.request_retreat(Side.ATTACKER, at_second=2)
        rep = b.run()
        self.assertEqual(rep.outcome, O.BATTLE_END)
        self.assertEqual(rep.retreat_side, "attacker")
        self.assertEqual(rep.rounds, 2)
        self.assertEqual(rep.defender.losses, 100)   # t=1 normal 1000 dmg -> 100 troops
        self.assertEqual(rep.defender.remaining_troops, 900)
        self.assertEqual(rep.attacker.losses, 0)
        self.assertEqual(rep.defender.dead + rep.defender.heavy_wounded + rep.defender.light_wounded,
                         rep.defender.losses)

    def test_round_limit_is_battle_end(self):
        atk = plain_army("A", Side.ATTACKER, force=1.0, troops=100000)
        dfd = plain_army("D", Side.DEFENDER, force=1.0, troops=100000)
        rep = Battle([atk], [dfd], seed=1, max_rounds=3).run()
        self.assertEqual(rep.outcome, O.BATTLE_END)
        self.assertEqual(rep.rounds, 3)
        self.assertGreater(rep.attacker.remaining_troops, 0)
        self.assertGreater(rep.defender.remaining_troops, 0)

    # ---- R8: stun skips actions; silence blocks skills only --------------
    def test_stun_skips_hero_actions(self):
        stun = Skill(id=41, name="Stun", kind=K.ACTIVE, effect=E.STUN, target=T.SINGLE,
                     proc_chance=1.0, cooldown=100.0, rage_cost=0.0, duration=3.0, max_targets=1)
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=100.0)], troops=1000, damage_scale=10.0)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=0.0, skills=[stun])],
                      troops=100000, damage_scale=10.0)
        rep = Battle([atk], [dfd], seed=1, max_rounds=7).run()
        times = [e.t for e in rep.timeline if e.kind == "normal" and e.side == "attacker"]
        self.assertEqual(times, [1, 7])   # t=4 skipped (stun_until=4)
        ctrl = [e for e in rep.timeline if e.kind == "control"]
        self.assertEqual(ctrl[0].t, 1)

    def test_silence_blocks_skills_but_not_normal_attacks(self):
        silence = Skill(id=42, name="Silence", kind=K.ACTIVE, effect=E.SILENCE, target=T.SINGLE,
                        proc_chance=1.0, cooldown=100.0, rage_cost=0.0, duration=5.0, max_targets=1)
        active = Skill(id=43, name="Slash", kind=K.ACTIVE, effect=E.DAMAGE, target=T.SINGLE,
                       multiplier=1.0, proc_chance=1.0, cooldown=0.0, rage_cost=0.0,
                       attack_type="force", can_crit=False)
        atk = mk_army("A", Side.ATTACKER, [mk_hero("AH", force=100.0, skills=[active])],
                      troops=1000, damage_scale=10.0)
        dfd = mk_army("D", Side.DEFENDER, [mk_hero("DH", force=0.0, skills=[silence])],
                      troops=100000, damage_scale=10.0)
        rep = Battle([atk], [dfd], seed=1, max_rounds=7).run()
        skill_times = [e.t for e in rep.timeline if e.kind == "skill" and e.side == "attacker"]
        normal_times = [e.t for e in rep.timeline if e.kind == "normal" and e.side == "attacker"]
        self.assertEqual(skill_times, [1, 7])          # t=4 silenced
        self.assertEqual(normal_times, [1, 4, 7])      # normal attacks continue while silenced

    # ---- helpers: casualties & experience share --------------------------
    def test_casualties_split_dead_heavy_light(self):
        dead, heavy, light = battle.compute_casualties(100)
        self.assertEqual(dead, 35)
        self.assertEqual(dead + heavy + light, 100)
        self.assertEqual(battle.compute_casualties(0), (0, 0, 0))
        d2, h2, l2 = battle.compute_casualties(7)
        self.assertEqual(d2 + h2 + l2, 7)

    def test_experience_allocated_by_kill_share(self):
        self.assertEqual(battle.allocate_experience(4000, {"A": 300, "B": 100}), {"A": 3000, "B": 1000})
        alloc = battle.allocate_experience(1000, {"A": 1, "B": 1, "C": 1})
        self.assertEqual(sum(alloc.values()), 1000)
        self.assertLessEqual(max(alloc.values()) - min(alloc.values()), 1)
        self.assertEqual(battle.allocate_experience(100, {}), {})
        self.assertEqual(battle.allocate_experience(100, {"A": 0}), {"A": 0})

    # ---- end-to-end sandbox team battle (sim_battle.py) ------------------
    def test_sandbox_team_battle_report(self):
        import sim_battle

        rep = sim_battle.run_sample_battle(seed=20261227)
        self.assertEqual(rep.outcome, O.ATTACKER_WIN)
        self.assertGreater(rep.rounds, 0)
        # Multi-enemy pages: each defender army gets its own page; pages sum to totals.
        self.assertEqual(len(rep.attacker.pages), 2)
        self.assertGreater(rep.attacker.pages[0].damage, 0)
        self.assertGreater(rep.attacker.pages[1].damage, 0)
        self.assertEqual(sum(p.damage for p in rep.attacker.pages), rep.attacker.total_damage)
        self.assertEqual(sum(p.kills for p in rep.attacker.pages), rep.attacker.total_kills)
        self.assertEqual(rep.attacker.total_kills, rep.defender.losses)
        self.assertEqual(rep.defender.total_kills, rep.attacker.losses)
        for st in (rep.attacker, rep.defender):
            self.assertEqual(st.dead + st.heavy_wounded + st.light_wounded, st.losses)
            self.assertEqual(st.initial_troops - st.remaining_troops, st.losses)
        # Report is JSON-serializable for future battle-report protocol messages.
        data = rep.to_dict()
        json.dumps(data, ensure_ascii=False)
        self.assertEqual(data["outcome"], "attacker_win")
        self.assertTrue(data["timeline"])


if __name__ == "__main__":
    unittest.main()
