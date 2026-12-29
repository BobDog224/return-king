# -*- coding: utf-8 -*-
"""Round 163 文档更新：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽判定源定位进展。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 163（2026-12-29）**：**监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️，不称“重置闭环”）+ D15 第二装配槽判定源定位进展**——"
    "D16 行/README §132–133/update-record §157–158/CS Round 161–162 已按监督口径改为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”（R162 仅证明 `config nil` 根因=合成雕纹 `attId` 非法；合成数据下 `ResetSucc.lua:160` 仍报错 → 返还明细未对齐）；"
    "D15：定位 `HeroMgr.lua:590–820` get-path 条件构建（`Text_Hero_Skill_GetPath_Title1/2/3`），技能等级条件调用 `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`（`HeroDataCtrl:3534` 转发；调用方 `HeroDataCtrl:3061`/`HeroSkillData:1187`/`Menu_HeroSkillDetail:241`），实现体数据源待续；测试保持 **199 OK**。"
    "**下一批：D15 第二装配槽判定源（GetSkillLevelInMax 实现→552 字段→实机“技能达到10级 已达成”+1018 slot=1）/觉醒 5294+（schema 可补时）/D10 复刻抽卡剩余项；D16 仅入口明确且一轮可闭环时做 3618/3655。**"
)

README_SEC = """
## 134. Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽判定源定位进展（199 项测试保持）

- **监督口径修正（立即执行，提交 `1bc128e`）**：按监督意见，D16 该条改为“**重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**”——R161 的 3659→3660 主流程、重置成功界面、熔火石返还、重开精炼归零已实机；但 `PopupBox_EquipageResetSucc` 返还明细仍未对齐（R162 仅证明 `config nil` 根因=合成雕纹 `attId` 非法；合成数据下 `ResetSucc.lua:160` 仍报错）→ **成功弹窗无报错实机验证前不称“重置闭环”**。已同步改清单 D16 行、CS Round 161/162 标题、HEADER、README §132/§133、update-record §157/§158，并加注记；脚本 `analysis/r163_wording_fix.py`。
- **D15 第二装配槽判定源（本轮定位进展；仅勘查，无代码改动）**：
  - 条件文案 key：`Text_Hero_Skill_GetPath_Title1` `{0}达到{1}级` / `Title2` `{0}技能达到{1}级` / `Title3` `激活天赋{0}阶`。
  - 构建者：`HeroMgr.lua` proto **line 590–820**（`CheckUnlockAndShowTips`/`finish`/`jumpCall`）：英雄等级 = `GetHeroSkillSlotUnlockLv`；**技能等级 = `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（disasm 224–236，`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`）；天赋 = `GetHeroTalentFirstOnType(...HTET_SkillUnlock)` + `GetTalantActive`。
  - `GetSkillLevelInMax` 引用（指针分析，1GB 堆 `r162mem`）仅 6 处：`HeroMgr:590`、`HeroDataCtrl:3534`（`<table>.GetSkillLevelInMax(a,b,c,d)` 转发）、`HeroDataCtrl:3535`（`...NewData` 转发）、`HeroDataCtrl:3061`、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → 非全局函数、实现体为 table 字段/注册表（内存登记区见 `GetSkillLevelInMax`、`GetSkillLevelInMaxNewData`、`GetHeroSKillStageBySacredNum`…）。**数据源待续定位**（下一步：解析转发 upvalue/注册表或运行时打点，对照 552 `heroInfo.skill(13)`/`hero.skill(7)` 等，解释 R156 注入 Lv10/阶10 仍“前往”）。
- **测试**：无代码改动，保持 **199 OK**（工作区与镜像）。
- **下一批（按监督优先级）**：**D15 第二装配槽判定源**（GetSkillLevelInMax 实现→552 字段→实机“兵者诡道技能达到10级 已达成”+1018 slot=1 装配）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡剩余项；D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印，成功弹窗返还明细留待结构对齐后再称闭环。
"""

PLAN_SEC = """
## 159. Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽定位进展（199 项测试保持）

- 口径修正（提交 `1bc128e`）：D16 行/README §132–133/update-record §157–158/CS Round 161–162 → “重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”；R162 仅证明 config nil 根因=合成雕纹 attId 非法，合成数据下 ResetSucc.lua:160 仍报错。
- D15：定位 `HeroMgr.lua:590–820` get-path 条件构建（Title1/2/3）；技能等级条件 = `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`；指针分析仅 6 个引用 proto（HeroMgr:590、HeroDataCtrl:3534/3535/3061、HeroSkillData:1187、Menu_HeroSkillDetail:241）；实现体为 table 字段（登记区见 GetSkillLevelInMax/GetSkillLevelInMaxNewData），数据源待续。
- 无代码/单测改动（199 OK）；证据 `analysis/r163_supervision_and_slot2_probe_evidence.md`、`r163_wording_fix.py`；文档 清单 D16/D15/§CS Round 163、README §134、本 §159。
- 下一批：D15 判定源继续（GetSkillLevelInMax 实现→552→实机）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡；D16 仅入口明确一轮闭环时做 3618/3655。
"""

CHECKLIST_SEC = """
## CS. Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽判定源定位进展（199 项测试保持）

- **监督口径修正（立即执行，提交 `1bc128e`）**：D16 行改为“**R161 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**”（R162 段：“成功弹窗返还明细仍未对齐 ⚠️”）；CS Round 161/162 标题、HEADER、README §132/§133、update-record §157/§158 同步，并加注记：**成功弹窗无报错实机验证前不称“重置闭环”**。R161 已实机：3659→3660 主流程、重置成功界面、熔火石返还、重开精炼归零；未对齐：`PopupBox_EquipageResetSucc` 返还明细（R162 仅定位 `config nil`=合成雕纹 `attId` 非法；合成数据下 `ResetSucc.lua:160` 仍报错）。
- **D15 第二装配槽判定源（定位进展；仅勘查，无代码改动）**：
  - 文案 key：`Text_Hero_Skill_GetPath_Title1` `{0}达到{1}级` / `Title2` `{0}技能达到{1}级` / `Title3` `激活天赋{0}阶`（TextClient）。
  - 构建者：`@./Module/Hero/HeroMgr.lua.bytes` proto **line 590–820**（k=102/code=552）：`GetHeroSkillSlotUnlockLv`→Title1；**技能等级 = `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（disasm 224–236：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`）；`GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`→Title3。
  - `GetSkillLevelInMax` 引用（1GB 堆 `r162mem` 指针分析）仅 6 处：`HeroMgr:590`、`HeroDataCtrl:3534`（`<table>.GetSkillLevelInMax(a,b,c,d)` 转发）、`HeroDataCtrl:3535`（`...NewData` 转发）、`HeroDataCtrl:3061`、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → 非全局函数、实现体为 table 字段/注册表（内存登记区见 `GetSkillLevelInMax`、`GetSkillLevelInMaxNewData`、`GetHeroSKillStageBySacredNum`…）；**数据源待续定位**。
- **测试**：无代码改动，保持 **199 OK**；证据 `analysis/r163_supervision_and_slot2_probe_evidence.md`、`r163_wording_fix.py`；文档 清单 D16/D15/本 §CS Round 163、README §134、update-record §159。
- **下一批（按监督优先级）**：**D15 第二装配槽判定源**（GetSkillLevelInMax 实现→552→实机“兵者诡道技能达到10级 已达成”+1018 slot=1）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡剩余项；D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 134. Round 163" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 159. Round 163" not in s:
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
    add2 = "；**R163**：第二装配槽条件构建定位（HeroMgr:590–820 → GetSkillLevelInMax；实现数据源待续）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 163（D15 第二装配槽判定源定位进展；仅勘查）**：条件文案 key `Text_Hero_Skill_GetPath_Title1/{0}达到{1}级`、`Title2/{0}技能达到{1}级`、`Title3/激活天赋{0}阶`；构建者 `HeroMgr.lua` proto line 590–820："
        "英雄等级→`GetHeroSkillSlotUnlockLv`；**技能等级→`mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（disasm 224–236，slotId=`Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`）；天赋→`GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`。"
        "1GB 堆（r162mem）指针分析：`GetSkillLevelInMax` 仅 6 处引用（HeroMgr:590、HeroDataCtrl:3534/3535 转发、HeroDataCtrl:3061、HeroSkillData:1187、Menu_HeroSkillDetail:241）→ 非全局函数、实现为 table 字段/注册表（登记区见 GetSkillLevelInMax/GetSkillLevelInMaxNewData），**数据源待续定位**。"
        "另按监督口径：D16 重置改为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”（R162 仅定位 config nil 根因=合成雕纹 attId 非法）。详见 §CS Round 163"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 163（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
