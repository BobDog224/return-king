# -*- coding: utf-8 -*-
"""Round 165 文档更新：D15 判定源追查增量——GetSkillLevelInMax/GetHeroSKillSlotId 无定义 proto（表格/混入提供）；HeroSkillUtil 299/327 为满级辅助（仅勘查；199 测试保持）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 165（2026-12-29）**：**D15 第二装配槽判定源——`GetSkillLevelInMax` 实现体追查增量（无定义 proto，表格/混入提供；HeroSkillUtil 299/327 为满级辅助）（仅勘查；199 测试保持）**——"
    "指针分析：`GetSkillLevelInMaxNewData` 仅被 `HeroDataCtrl:3535` 包装引用；`GetHeroSKillSlotId` 被 10 个 proto（HeroDataCtrl/HeroMgr/BattleHeadUtil/OutsideUtilPresetTeam/LostRuinData）引用但**同样没有定义 proto** → 这些 `mgr.hero.Data.*` 方法应为表格/混入提供；"
    "`HeroSkillUtil:299–319/327–344` 反汇编为“是否满级+maxLevel”辅助（`GetSkillNetInfo/GetSkillNetInfoByHeroData`→`qualityCfg.maxLevel`/practice 等级），非 `GetSkillLevelInMax` 本体；实现体数据源仍未定位 ⚠️。"
    "D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。**下一批：R166 再试 1 轮 D15（upvalue 表/运行时打点）；若仍不可得按监督转觉醒 5294+（schema 可补时）或 D10 复刻/抽卡剩余项；D16 仅入口明确且一轮可闭环时做 3618/3655。**"
)

README_SEC = """
## 136. Round 165（2026-12-29）：D15 第二装配槽判定源——`GetSkillLevelInMax` 实现体追查增量（仅勘查；199 项测试保持）

- **增量结论**：
  - `GetSkillLevelInMaxNewData`（指针分析）：全堆仅 1 处 proto 引用 = `HeroDataCtrl.lua:3535`（与 3534 同型转发包装）。
  - `GetHeroSKillSlotId`（Title2 `slotId` 来源）：被 10 个 proto 引用（`HeroMgr:590`、`HeroDataCtrl:2836/2870/3005/3061/3166`、`BattleHeadUtil:55`、`OutsideUtilPresetTeam:1449/1489`、`LostRuinData:591`），**无任何定义 proto** → 与 `GetSkillLevelInMax` 同现象：应为**表格/混入**提供的 `mgr.hero.Data.*` 方法（或非当前 Lua 堆的提供者）。
  - `HeroSkillUtil.lua` 299–319 / 327–344 经反汇编：是“**是否满级 + maxLevel**”辅助（`GetSkillNetInfo/GetSkillNetInfoByHeroData` → `qualityCfg.maxLevel`；`mgr.practice.data:GetPracticeHeroSkillLv(skillId)`）→ **非 `GetSkillLevelInMax` 本体**；`HeroSkillUtil` 其余 27 proto 亦无其定义（升星/升阶/消耗/重置冷却/返还比例等）。
  - → `HeroMgr` Title2 `finish = GetSkillLevelInMax(slotId, heroId)`（R164）的**数据源仍未定位 ⚠️**（只有调用点 + `HeroDataCtrl:3534/3535` 转发包装 + 表项 key→wrapper closure）。
- **测试/干净态**：仅勘查，无代码/单测/存档改动，**199 OK**；存档干净（15 英雄/22 道具/7003=150/coins15=1000013746）。证据 `analysis/r165_slot2_impl_followup_evidence.md`；文档 清单 D15/§CS Round 165、README §136、update-record §161。
- **下一批（R166）**：D15 再试 1 轮（解析包装 upvalue 名称/表或运行时打点）→ 若仍不可得，按监督优先级转 **觉醒 5294+**（schema 可补时）或 **D10 复刻/抽卡剩余项**；D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印（重置成功弹窗返还明细仍 ⚠️，不称闭环）。
"""

PLAN_SEC = """
## 161. Round 165（2026-12-29）：D15 判定源追查增量——GetSkillLevelInMax/GetHeroSKillSlotId 无定义 proto（表格/混入）；HeroSkillUtil 299/327 为满级辅助（仅勘查；199 项测试保持）

- 指针分析：GetSkillLevelInMaxNewData 仅被 HeroDataCtrl:3535 包装引用；GetHeroSKillSlotId 被 10 个 proto（5 个脚本）引用但无定义 proto → 应为表格/混入提供的 mgr.hero.Data.* 方法。
- HeroSkillUtil:299–319/327–344 反汇编=“是否满级+maxLevel”辅助（GetSkillNetInfo/ByHeroData→qualityCfg.maxLevel/practice 等级），非 GetSkillLevelInMax 本体；实现体数据源仍未定位。
- 仅勘查无代码改动（199 OK）；证据 `analysis/r165_slot2_impl_followup_evidence.md`；文档 清单 D15/§CS Round 165、README §136、本 §161。
- 下一批：R166 D15 再试 1 轮（upvalue 表/运行时打点）→ 若不可得转 觉醒 5294+（schema 可补时）/D10 复刻抽卡；D16 仅入口明确一轮闭环时做 3618/3655。
"""

CHECKLIST_SEC = """
## CS. Round 165（2026-12-29）：D15 第二装配槽判定源——`GetSkillLevelInMax` 实现体追查增量（仅勘查；199 项测试保持）

- **增量**：`GetSkillLevelInMaxNewData` 全堆仅 `HeroDataCtrl:3535` 包装引用；`GetHeroSKillSlotId` 被 10 个 proto（`HeroMgr:590`、`HeroDataCtrl:2836/2870/3005/3061/3166`、`BattleHeadUtil:55`、`OutsideUtilPresetTeam:1449/1489`、`LostRuinData:591`）引用且**无定义 proto** → `mgr.hero.Data.*` 方法应为**表格/混入**提供（与 `GetSkillLevelInMax` 同现象）。
- `HeroSkillUtil:299–319/327–344` 反汇编=“是否满级+maxLevel”辅助（`GetSkillNetInfo/GetSkillNetInfoByHeroData`→`qualityCfg.maxLevel`/practice 等级）→ 非 `GetSkillLevelInMax` 本体；HeroSkillUtil 其余 proto 无其定义。
- → Title2 `finish=GetSkillLevelInMax(slotId,heroId)` 数据源仍未定位 ⚠️（仅调用点+转发包装+表项→wrapper closure）。
- **仅勘查**：无代码/单测/存档改动，**199 OK**；证据 `analysis/r165_slot2_impl_followup_evidence.md`；文档 清单 D15/本 §CS Round 165、README §136、update-record §161。
- **下一批**：R166 D15 再试 1 轮（upvalue 表/运行时打点）→ 若仍不可得按监督转觉醒 5294+（schema 可补时）或 D10 复刻/抽卡剩余项；D16 仅入口明确一轮闭环时做 3618/3655，D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 136. Round 165" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 161. Round 165" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| D15 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add2 = "；**R165**：GetSkillLevelInMax/GetHeroSKillSlotId 无定义 proto（表格/混入提供）；HeroSkillUtil 299/327 为满级辅助；实现数据源仍未定位 ⚠️"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 165（D15 判定源追查增量）**：`GetSkillLevelInMaxNewData` 仅 `HeroDataCtrl:3535` 包装引用；`GetHeroSKillSlotId` 被 10 个 proto（HeroDataCtrl/HeroMgr/BattleHeadUtil/OutsideUtilPresetTeam/LostRuinData）引用但**无定义 proto** → `mgr.hero.Data.*` 方法应为表格/混入提供；"
        "`HeroSkillUtil:299–319/327–344` 为“是否满级+maxLevel”辅助（GetSkillNetInfo/ByHeroData→qualityCfg.maxLevel/practice 等级），非 GetSkillLevelInMax 本体；判定数据源仍未定位 ⚠️（仅勘查，199 OK）。详见 §CS Round 165"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 165（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
