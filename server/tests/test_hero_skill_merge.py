# -*- coding: utf-8 -*-
"""Round 132：技能效果按 CombatHeroSkillConf_24_merge 接入（数据/描述/参数/战斗对照）。

实机读数来源（图 r2033/r2043/r2044/r2046：Lv1；r2035/r2037：10级效果；r2049–r2052：其余 4 技能）：
- 200256 碎旌饮沙（追击 26%）：Lv1 无视武力防御 27.75% ▶ Lv2 30.00%，10级 48.00%；
  暴击伤害提升 5.00% ▶ 5.40%，受到暴击伤害降低 12.50% ▶ 13.50%，10级 21.50%；伤害降低 70.00% 恒定。
- 200263 顺德明辉（主动 41%）：Lv1 伤害率 92.50% ▶ 100.00%，固有主动伤害提升 2.50% ▶ 2.70%，10级 160.00%/4.30%。
- 200264 漠北扬威（追击 36%）：Lv1 伤害率 92.50% ▶ 100.00%，10级 160.00%。
- 200269 狂戟碎穹（追击 36%）：Lv1 伤害率 86.00% ▶ 93.00%、减伤 3.05% ▶ 3.30%、额外普攻 37.00% ▶ 40.00%；
  10级 149.00%/5.30%/64.00%。
- 200300 云龙风虎（追击 30%）：Lv1 伤害率 61.00% ▶ 66.00%、另一装配技能伤害 3.70% ▶ 4.00%；10级 106.00%/6.40%。
"""
import re
import unittest

import battle
import hero_skill_kits as KITS
import hero_skill_merge as HSM
import sim_battle


class HeroSkillMergeTests(unittest.TestCase):
    def test_merge_dataset_has_12_skills_and_added_params(self):
        data = HSM.load_merge()
        self.assertEqual(data["row_count"], 12)
        ids = HSM.merge_skill_ids()
        self.assertEqual(
            ids,
            [200256, 200258, 200259, 200263, 200264, 200265, 200269, 200275, 200276, 200279, 200289, 200300],
        )
        names = {sid: HSM.get_skill(sid)["name"] for sid in ids}
        self.assertEqual(names[200256], "碎旌饮沙")
        self.assertEqual(names[200258], "封经断络")
        self.assertEqual(names[200259], "焰锁江流")
        self.assertEqual(names[200263], "顺德明辉")
        self.assertEqual(names[200264], "漠北扬威")
        self.assertEqual(names[200265], "明空凰姿")
        self.assertEqual(names[200269], "狂戟碎穹")
        self.assertEqual(names[200275], "破釜反戈")
        self.assertEqual(names[200276], "雄姿英发")
        self.assertEqual(names[200279], "龙行沛泽")
        self.assertEqual(names[200289], "栖凤悲歌")
        self.assertEqual(names[200300], "云龙风虎")
        # 所有 12 个技能均为 5★；合并表 f17 参数块已解析
        for sid in ids:
            sk = HSM.get_skill(sid)
            self.assertEqual(sk["quality"], 5, sid)
            self.assertTrue(sk["entries"], sid)
        # merge 相对 base 补全了 f17 参数（接入前服务端没有任何技能效果参数）
        added = {sid: len(HSM.get_skill(sid)["merged_vs_base"]["added_param_effect_ids"]) for sid in ids}
        self.assertEqual(added[200256], 5)
        self.assertEqual(added[200259], 11)
        self.assertEqual(added[200275], 17)
        self.assertEqual(added[200258], 0)  # 该技能为删条目+改描述，不新增参数
        self.assertEqual(HSM.get_skill(200258)["merged_vs_base"]["removed_effect_ids"], [20025821, 20025822])
        self.assertTrue(HSM.get_skill(200258)["merged_vs_base"]["desc_changed"])
        self.assertGreaterEqual(sum(added.values()), 30)
        # 参数块解析：200256 {2:0} 对应 entries[2].params[0] = {1:1, 2:0.225, 3:0.0225, 8:0.03}
        blk = HSM.entry_blocks(200256, 2)[0]
        self.assertEqual(blk["1"], 1)
        self.assertAlmostEqual(blk["2"], 0.225, places=6)
        self.assertAlmostEqual(blk["3"], 0.0225, places=6)
        self.assertAlmostEqual(blk["8"], 0.03, places=6)

    def test_description_rendering_matches_live_ui_readings(self):
        # 200256 碎旌饮沙：实机 Lv1/Lv2/10级读数
        d1 = HSM.render_description(200256, 1)
        d2 = HSM.render_description(200256, 2)
        d10 = HSM.render_description(200256, 10)
        for text in ("无视目标27.75%的武力防御", "暴击伤害提升5.00%", "受到的暴击伤害降低12.50%", "伤害降低70.00%"):
            self.assertIn(text, d1)
        for text in ("无视目标30.00%的武力防御", "暴击伤害提升5.40%", "受到的暴击伤害降低13.50%"):
            self.assertIn(text, d2)
        for text in ("无视目标48.00%的武力防御", "暴击伤害提升8.60%", "受到的暴击伤害降低21.50%", "伤害降低70.00%"):
            self.assertIn(text, d10)
        self.assertIn("装配追击/主动技能释放概率提升5.00%", d1)  # {6:0} 与 {10:0} 同参
        # 200263 顺德明辉：实机 Lv1 92.50%▶100.00% / 2.50%▶2.70%，10级 160.00% / 4.30%
        d1 = HSM.render_description(200263, 1)
        d2 = HSM.render_description(200263, 2)
        d10 = HSM.render_description(200263, 10)
        self.assertIn("伤害率92.50%", d1)
        self.assertIn("伤害提升2.50%", d1)
        self.assertIn("伤害率100.00%", d2)
        self.assertIn("伤害提升2.70%", d2)
        self.assertIn("伤害率160.00%", d10)
        self.assertIn("伤害提升4.30%", d10)
        # 200264 漠北扬威：实机 Lv1 92.50% / 3.70%，10级 160.00% / 6.40%
        d1, d10 = HSM.render_description(200264, 1), HSM.render_description(200264, 10)
        self.assertIn("伤害率92.50%", d1)
        self.assertIn("暴击率提升3.70%", d1)
        self.assertIn("伤害率160.00%", d10)
        self.assertIn("暴击率提升6.40%", d10)
        # 200269 狂戟碎穹：实机 Lv1 86.00% / 3.05% / 37.00%；10级 149.00% / 5.30% / 64.00%
        d1, d10 = HSM.render_description(200269, 1), HSM.render_description(200269, 10)
        self.assertIn("伤害率86.00%", d1)
        self.assertIn("伤害降低3.05%", d1)
        self.assertIn("有37.00%概率", d1)
        self.assertIn("伤害率149.00%", d10)
        self.assertIn("伤害降低5.30%", d10)
        self.assertIn("有64.00%概率", d10)
        # 200300 云龙风虎：实机 Lv1 61.00% / 3.70%；10级 106.00% / 6.40%
        d1, d10 = HSM.render_description(200300, 1), HSM.render_description(200300, 10)
        self.assertIn("伤害率61.00%", d1)
        self.assertIn("伤害提升3.70%", d1)
        self.assertIn("伤害率106.00%", d10)
        self.assertIn("伤害提升6.40%", d10)
        # 公式外推技能（未逐项实机读数，仅一致性）：200289 栖凤悲歌（点/百分比混合）
        d1, d10 = HSM.render_description(200289, 1), HSM.render_description(200289, 10)
        self.assertIn("守备提升12.95点", d1)
        self.assertIn("主将谋略提升24.00点", d1)
        self.assertIn("有37.50%概率免疫沉默", d1)
        self.assertIn("守备提升22.40点", d10)
        self.assertIn("有60.00%概率免疫沉默", d10)
        # 200258 封经断络：24.40%→42.40%，2.135%→3.71%，12.20%→21.20%
        d1, d10 = HSM.render_description(200258, 1), HSM.render_description(200258, 10)
        self.assertIn("最终伤害提升24.40%", d1)
        self.assertIn("最终伤害提升42.40%", d10)
        self.assertIn("3.71%的真实伤害", d10)
        self.assertIn("最终减伤提升21.20%", d10)

    def test_no_unresolved_placeholders_for_all_levels(self):
        for sid in HSM.merge_skill_ids():
            for lv in range(1, 11):
                text = HSM.render_description(sid, lv)
                self.assertIsNone(
                    re.search(r"\{\d+:\d+\}", text), f"unresolved placeholder {sid} lv{lv}: {text[:120]}"
                )
                self.assertTrue(text.strip(), f"empty description {sid} lv{lv}")

    def test_merge_skill_kit_coefficients_follow_config(self):
        c = KITS.merge_skill_coeffs(200256, 1)
        self.assertEqual(c["kind"], "pursuit")
        self.assertAlmostEqual(c["procChance"], 0.26)
        self.assertAlmostEqual(c["ignoreDefense"], 0.2775)
        self.assertAlmostEqual(c["multiplier"], 1.0)
        self.assertAlmostEqual(KITS.merge_skill_coeffs(200256, 10)["ignoreDefense"], 0.48)
        for sid, l1, l10, kind in (
            (200263, 0.925, 1.6, "active"),
            (200264, 0.925, 1.6, "pursuit"),
            (200269, 0.86, 1.49, "pursuit"),
            (200300, 0.61, 1.06, "pursuit"),
        ):
            c1, c10 = KITS.merge_skill_coeffs(sid, 1), KITS.merge_skill_coeffs(sid, 10)
            self.assertEqual(c1["kind"], kind)
            self.assertAlmostEqual(c1["multiplier"], l1, places=6)
            self.assertAlmostEqual(c10["multiplier"], l10, places=4)
            self.assertGreater(c10["multiplier"], c1["multiplier"])
        # battle.Skill 对象：取值来自合并表，等级越高越强
        s1 = KITS.merge_skill_object(200269, 1)
        s10 = KITS.merge_skill_object(200269, 10)
        self.assertIsInstance(s1, battle.Skill)
        self.assertEqual(s1.kind, battle.SkillKind.PURSUIT)
        self.assertAlmostEqual(s1.multiplier, 0.86, places=6)
        self.assertAlmostEqual(s10.multiplier, 1.49, places=4)
        self.assertAlmostEqual(s1.proc_chance, 0.36)
        # 未建模的 7 个仅 data-only，不伪造战斗技能
        self.assertEqual(len(KITS.MERGE_MODELED_IDS), 5)
        self.assertEqual(len(KITS.MERGE_DATA_ONLY_IDS), 7)
        self.assertNotIn(200258, KITS.MERGE_MODELED_IDS)
        self.assertIsNone(KITS.merge_skill_object(200258, 1))
        self.assertIsNone(KITS.merge_skill_object(200289, 1))
        # 套件装配过滤：只取已装配、已建模的技能
        kits = KITS.merge_kits_for([200256, 200258, 200300], {200256: 1, 200300: 10})
        self.assertEqual([k.id for k in kits], [200256, 200300])
        self.assertAlmostEqual(kits[1].multiplier, 1.06, places=4)

    def test_battle_comparison_before_after_merge(self):
        """同种子受控对照：未接入（无技能）→ 接入 Lv1 → 接入 Lv10（seed 20261228）。"""
        seed = 20261228
        before = sim_battle.run_merge_battle(level=1, use_merge=False, seed=seed)
        lv1 = sim_battle.run_merge_battle(level=1, use_merge=True, seed=seed)
        lv10 = sim_battle.run_merge_battle(level=10, use_merge=True, seed=seed)
        # 未接入：纯普通攻击被守军击败（defender_win / 我方全灭 / 无技能施放）
        self.assertEqual(before.outcome, battle.BattleOutcome.DEFENDER_WIN)
        self.assertEqual(before.attacker.remaining_troops, 0)
        self.assertEqual(sim_battle.skill_stats_from_report(before), {})
        # 接入 Lv1：3 个合并技能真实施放并造成伤害，战果翻转为 attacker_win
        self.assertEqual(lv1.outcome, battle.BattleOutcome.ATTACKER_WIN)
        stats1 = sim_battle.skill_stats_from_report(lv1)
        self.assertEqual(set(stats1), {"碎旌饮沙", "顺德明辉", "漠北扬威"})
        for name, row in stats1.items():
            self.assertGreater(row["casts"], 0, name)
            self.assertGreater(row["damage"], 0, name)
        self.assertGreater(lv1.attacker.remaining_troops, before.attacker.remaining_troops)
        # 接入 Lv10：系数提高 → 更快结束（回合更少）且剩余兵力更多；漠北扬威总伤害上升
        self.assertEqual(lv10.outcome, battle.BattleOutcome.ATTACKER_WIN)
        stats10 = sim_battle.skill_stats_from_report(lv10)
        self.assertLess(lv10.rounds, lv1.rounds)
        self.assertGreater(lv10.attacker.remaining_troops, lv1.attacker.remaining_troops)
        self.assertGreater(stats10["漠北扬威"]["damage"], stats1["漠北扬威"]["damage"])
        # 同种子确定性：重跑结果一致
        again = sim_battle.run_merge_battle(level=10, use_merge=True, seed=seed)
        self.assertEqual(sim_battle.skill_stats_from_report(again), stats10)
        self.assertEqual(again.rounds, lv10.rounds)


if __name__ == "__main__":
    unittest.main()
