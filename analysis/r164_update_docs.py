# -*- coding: utf-8 -*-
"""Round 164 文档更新：D15 第二装配槽判定源——Title2 finish=GetSkillLevelInMax(slotId,heroId) 语义与调用链定位（仅勘查；199 测试保持）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 164（2026-12-29）**：**D15 第二装配槽判定源——Title2 `finish = GetSkillLevelInMax(slotId, heroId)` 语义与调用链定位（仅勘查；199 测试保持）**——"
    "`HeroMgr.lua:590–820`（get-path 条件构建）中 Title2 条目：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → **`R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`** → `268 SETFIELD finish=R27`（**直接取返回值，真值即“已达成”**，非阈值 10 比较）；"
    "`slotId`=该槽技能 id（`HeroDataCtrl:3166–3191` 映射与 `HeroSkillData:1187` 用法互证）；`GetSkillLevelInMax` 无全局定义 proto，仅有 6 个引用 proto（`HeroDataCtrl:3534/3535` 为转发包装）→ 实现为 `upval0.GetSkillLevelInMax`；"
    "结论：R156“技能达到10级 前往”⇔ `GetSkillLevelInMax` 返回 nil/false；实现体数据源待 R165 定位（表/运行时打点）后再补 552 字段实机验证。D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：R165 继续 D15 判定源（实现体→552→实机）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡；D16 仅入口明确且一轮可闭环时做 3618/3655。**"
)

README_SEC = """
## 135. Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 `finish = GetSkillLevelInMax(slotId, heroId)` 语义与调用链定位（仅勘查；199 项测试保持）

- **判定语义（`HeroMgr.lua` proto line 590–820 反汇编，`r162mem`）**：
  - 三条工具提示：Title1 `{0}达到{1}级`（英雄等级：`GetHeroSkillSlotUnlockLv`→`level`，disasm 187–212 比较 `unlockLv<=level` 得布尔 finish）；Title2 `{0}技能达到{1}级`；Title3 `激活天赋{0}阶`（`GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`；R156 注入天赋 I–IV 后 Title3 已达成，一致）。
  - **Title2（224–268）**：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → **`R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`** → `skillId=Data:GetHeroSkillSlot(heroId, Data.inherentIndex, …)` → `cfg:GetCombatHeroSkillConfById(skillId).skillName` 组标题 → **`268 SETFIELD item.finish = R27`**：finish **直接取返回值**（Lua 真值即已达成）→ R156 实机“兵者诡道技能达到10级 前往” ⇔ `GetSkillLevelInMax` 返回 nil/false（非阈值 10 比较、非 category 问题）。
- **`slotId` 含义**：`HeroDataCtrl:3166–3191`（slotId→槽位索引：`GetHeroSKillSlotId(heroId, generaIndex/inherentIndex)==arg`）与 `HeroSkillData:1187`（`GetSkillLevelInMax(slotData.id, heroId)`，`slotData=GetHeroSkillNetDataBySlotId(heroId, inherentIndex)`）互证 → `GetHeroSKillSlotId(heroId,index)` 返回该槽技能 id（孙武固有=200063），`GetSkillLevelInMax(技能id, heroId)`。
- **`GetSkillLevelInMax` 实现仍未拿到**（指针分析 `r162mem`）：仅 6 个 proto 引用：`HeroMgr:590`、`HeroDataCtrl:3534`（`GETTABUP upval0.GetSkillLevelInMax(a,b,c,d)` 转发）、`HeroDataCtrl:3535`（`…NewData`）、`HeroDataCtrl:3061`（`GetSkillLevelInMax(slotId, heroData, inhData, true)`）、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → 无全局定义；表项 key="GetSkillLevelInMax" → closure `0x28760e93680`（proto=HeroDataCtrl:3534 转发包装）→ 真正实现为 `upval0.GetSkillLevelInMax`（附近常量见 `HeroSkillUtil`/`GetSkillLevelInMaxNewData`）；`HeroSkillUtil.lua` 27 proto 未见其定义。**R165 继续**：定位 upval0 表/实现体 → 看读取源（`heroInfo.skill(13)`/`hero.skill(7)` 还是 `heroSkillSlot`/`GetHeroSkillNetDataBySlotId`/缓存）→ 补 552 实机验证“已达成”+1018 slot=1。
- **测试/干净态**：仅勘查，无代码改动，**199 OK**；存档未改（15 英雄/22 道具/7003=150/coins15=1000013746）；证据 `analysis/r164_slot2_condition_flow_evidence.md`；文档 清单 D15/§CS Round 164、README §135、update-record §160。
- **下一批**：R165 继续 D15 判定源（实现体→552→实机）；若 D15 仍受阻则按监督优先级转觉醒 5294+（schema 可补时）或 D10 复刻/抽卡剩余项；D16 仅入口明确且一轮可闭环时做 3618/3655，重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。
"""

PLAN_SEC = """
## 160. Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 finish=GetSkillLevelInMax(slotId,heroId) 语义定位（仅勘查；199 项测试保持）

- `HeroMgr.lua:590–820`：Title2 条目 `slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → `R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)` → `item.finish=R27`（直接取返回值，真值即达成）；Title1 为 `unlockLv<=level` 布尔；Title3 由天赋解锁+GetTalantActive。
- `slotId`=该槽技能 id（HeroDataCtrl:3166–3191 与 HeroSkillData:1187 互证）；`GetSkillLevelInMax` 无全局定义，6 个引用 proto（HeroDataCtrl:3534/3535 转发包装等），表项→closure→转发包装→实现为 upval0.GetSkillLevelInMax；实现体数据源待 R165。
- 仅勘查无代码改动（199 OK）；证据 `analysis/r164_slot2_condition_flow_evidence.md`；文档 清单 D15/§CS Round 164、README §135、本 §160。
- 下一批：R165 D15 判定源（upval0 表/实现→552→实机）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡；D16 仅入口明确一轮闭环时做 3618/3655。
"""

CHECKLIST_SEC = """
## CS. Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 `finish = GetSkillLevelInMax(slotId, heroId)` 语义与调用链定位（仅勘查；199 项测试保持）

- **判定语义（`HeroMgr.lua` line 590–820 反汇编）**：Title1 英雄等级=`GetHeroSkillSlotUnlockLv`→`unlockLv<=level` 布尔 finish（187–212）；**Title2（224–268）**：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → **`R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`** → `skillId=Data:GetHeroSkillSlot(...)` → `cfg:GetCombatHeroSkillConfById(skillId).skillName` → **`item.finish=R27`（直接取返回值；真值即“已达成”）**；Title3 由 `GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`。→ R156“兵者诡道技能达到10级 前往” ⇔ `GetSkillLevelInMax` 返回 nil/false（非阈值/category 问题）。
- **`slotId`**：`HeroDataCtrl:3166–3191`（slotId→索引映射）+`HeroSkillData:1187`（`GetSkillLevelInMax(slotData.id, heroId)`）互证 = 该槽**技能 id**（孙武固有 200063）。
- **`GetSkillLevelInMax` 实现未拿到**：指针分析仅 6 个引用 proto（HeroMgr:590、HeroDataCtrl:3534/3535 转发、HeroDataCtrl:3061、HeroSkillData:1187、Menu_HeroSkillDetail:241）；表项 key="GetSkillLevelInMax"→closure `0x28760e93680`（proto=HeroDataCtrl:3534 转发包装）→ 真正实现 `upval0.GetSkillLevelInMax`（邻近常量 `HeroSkillUtil`/`GetSkillLevelInMaxNewData`；HeroSkillUtil.lua 27 proto 未见定义）。**R165 继续**：定位 upval0 表/实现体 → 读取源 → 补 552 → 实机“已达成”+1018 slot=1。
- **测试/干净态**：仅勘查无代码改动，**199 OK**；存档未改（15 英雄/22 道具/7003=150/coins15=1000013746）；证据 `analysis/r164_slot2_condition_flow_evidence.md`；文档 清单 D15/本 §CS Round 164、README §135、update-record §160。
- **下一批**：R165 D15 判定源继续 → 若受阻转觉醒 5294+（schema 可补时）/D10 复刻抽卡；D16 仅入口明确且一轮可闭环时做 3618/3655。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 135. Round 164" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 160. Round 164" not in s:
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
    add2 = "；**R164**：Title2 条件 `finish=GetSkillLevelInMax(slotId,heroId)` 返回值（真值=已达成）；实现体待 R165"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 164（D15 判定源：Title2 finish 语义）**：`HeroMgr.lua:590–820` 反汇编：Title2（224–268）`slotId=Data:GetHeroSKillSlotId(heroId,Data.inherentIndex)` → `R27=mgr.hero.Data:GetSkillLevelInMax(slotId,heroId)` → `item.finish=R27`（真值即达成）；"
        "Title1 为 `unlockLv<=level` 布尔；`slotId`=该槽技能 id（HeroDataCtrl:3166–3191/HeroSkillData:1187 互证）；`GetSkillLevelInMax` 无全局定义，6 个引用 proto（HeroDataCtrl:3534/3535 为 `upval0.GetSkillLevelInMax` 转发包装）→ 实现体数据源待 R165。R156“前往”⇔其返回 nil/false。"
        "仅勘查无代码改动；另 D16 重置口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。详见 §CS Round 164"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 164（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
