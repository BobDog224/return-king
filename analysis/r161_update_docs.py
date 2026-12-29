# -*- coding: utf-8 -*-
"""Round 161 文档更新：D16 装备重置实机闭环（552 精炼/雕纹字段 + 3659 ResetArms → 3660 返还/清零；198 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 161（2026-12-29）**：**D16 装备重置实机闭环——补 552 精炼/雕纹字段 + 3659 `ResetArms` 实抓 + 服务端返还/清零（198 测试）**——"
    "`_hero_arms_info` 补发 `proto_HeroArms.refiningInfo(7)`（curNodeId/unlockedNodeId/usingCoreInfo）与 `attrGroup(6)` → 装备详情精炼显示“寻常一”（r2530）、重置页显示“培养消耗 熔火石 ×1”+「重置」按钮（r2533）；"
    "点「重置」→ 确认弹窗（“本次重置无冷却时间（每赛季前2次重置无冷却时间）是否确认重置?”r2535）→ 实抓 **`CSHeader type=3659 body=2 0802` = {1: armsId=2}**；"
    "服务端 `equip_arms.reset_arm` + `game_logic` 3659 分支（返还 itemRetRefining=usingCoreInfo.coreItemInfo、itemRet=curveInfo.totalCurveCosts；清 refiningInfo/curveInfo/attrGroup/stoneInfo 并返还入包；3660+552）；"
    "18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 3660 (31B) → 客户端「重置成功」（r2538）→ 重开详情页精炼“寻常”（r2540b）→ 重开重置页“尚未进行任何培养”+HUD 熔火石 1（r2540c）；单测 197→**198 OK**。"
    "遗留 ⚠️：`PopupBox_EquipageResetSucc.lua:161 config nil`（返还明细渲染，主画面已成功/数据生效）；同会话内详情/重置页即时刷新仍显示旧值（关闭重开正常）；符文石返还、冷却/次数（seasonResetCount）未实现；3655 拓印/3618 分解/3607 ForgeArms 未做。存档已恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 25034）。"
    "**下一批：D16 续（ResetSucc 返还项、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。**"
)

README_SEC = """
## 132. Round 161（2026-12-29）：D16 装备重置实机闭环——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）

- **目标**：续 R160 勘查——`PopupBox_EquipageResetRight`（装备重置）需先有“培养”进度才出「重置」按钮；打通“注入精炼 → 重置 → 返还”并实现 3659。
- **发现 1**：`_hero_arms_info` 原只发 arms 的 1/2/3；补发 `proto_HeroArms.refiningInfo(7)`（`{1:curNodeId, 2:unlockedNodeId, 3:usingCoreInfo, 4:isFullRefining}`）后，详情页精炼显示 **“寻常一”**（r2530；`ArmsRefiningConfig` 百里剑 200050 节点 101）。
- **发现 2**：重置页“培养消耗”依赖 `refiningInfo.usingCoreInfo[].coreItemInfo[]`：非法 itemId 2999015 → `itemCfg nil`（r2532）；合法 **25034 熔火石 ×1** → “培养消耗 熔火石 ×1” + 「重置」按钮（r2533）。另需 `attrGroup(6)`（`{attGroupId, attId}`）：缺失时点「重置」在 `OnClickSure` 报 `attrGroup` nil（ResetRight.lua:188）→ 补发后进入确认弹窗（r2535：“装备重置后，返还所有材料和装备碎片，卸下镶嵌的符文石。本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置?”）。
- **实抓 3659**：确认 → `CSHeader type=3659(cmd3659) seq=27 err=0 body=2 0802` = `{1: armsId=2}`（18:25:45；旧服务端 generic-empty 3660 → 客户端 `PopupBox_EquipageResetSucc` 报 `config nil`，主画面仍显示“重置成功”）。
- **服务端实现**：`server/equip_arms.py::reset_arm` + `game_logic` `t == 3659`：armsId 校验；自建 ⚠️ 返还 `itemRetRefining` ← `usingCoreInfo[].coreItemInfo[]`、`itemRet` ← `curveInfo.totalCurveCosts[]`（符文石仅卸下不返还）；清 `refiningInfo/curveInfo/attrGroup/stoneInfo`；返还入 `p.items`；`3660 = {1:itemRet, 2:itemRetRefining}`（非空才发）+ 552；不校验冷却/次数（`seasonResetCount` 未维护）。
- **实机（图 732–737）**：18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)`；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`；客户端 **「重置成功」**（r2538）→ 重开详情页精炼 **“寻常”**（归零，r2540b）→ 重开重置页 **“尚未进行任何培养” + HUD 熔火石 `1+`**（返还到账，r2540c）。
- **单测**：`Round159EquipArmsTests.test_reset_arms_round161` → **198 OK**（197→198）：3660 itemRet `{25035:2}`/itemRetRefining `{25034:1}`；arm 清 4 字段；items 25034 +1/25035 +2；552 无 field7/6；存盘重读；未知 armsId → 仅 3660 errorCode=1。
- **遗留 ⚠️**：`PopupBox_EquipageResetSucc.lua:161 config nil` 仍出现在成功弹窗打开时（返还明细渲染；主画面成功、重开界面数据已生效；3660 返还项字段/结构未完全对上，未继续定位）；同会话内详情/重置页仍显示旧值（关闭重开正常，客户端缓存）；符文石返还、冷却/次数（赛季前 2 次免费、resetExpireSec）未实现；`itemRet`（雕纹材料）路径仅单测；3655 拓印/3618 分解/3607 ForgeArms/3649–3654 未实现。
- **干净态**：备份 `_save_before_r161.json`；注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复干净档并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；主城（r2541）；服务端运行中（新代码）。
- **证据/文档**：`analysis/r161_reset_arms_evidence.md`、`r161_reset_arms_live_log.txt`（11 行）、`r161_reset_arms_live_logcat.txt`（5 行）、图 732–738；清单 D16/§CS Round 161、README §132、update-record §157。
"""

PLAN_SEC = """
## 157. Round 161（2026-12-29）：D16 装备重置实机闭环（552 精炼/雕纹字段 + 3659 ResetArms → 3660；198 项测试）

- 552 `heroArmsInfo(190)` 补发 `refiningInfo(7)`（curNodeId/unlockedNodeId/usingCoreInfo）与 `attrGroup(6)` → 详情页精炼“寻常一”（r2530）、重置页“培养消耗 熔火石 ×1”+「重置」（r2533）；缺 attrGroup 点重置会 Lua nil（ResetRight:188）。
- 确认弹窗（r2535）→ 实抓 `CSHeader type=3659 body=2 0802` = {1: armsId=2}；旧服务端 generic-empty → ResetSucc `config nil`。
- 服务端 `equip_arms.reset_arm` + `game_logic` 3659：返还 itemRetRefining ← usingCoreInfo.coreItemInfo、itemRet ← curveInfo.totalCurveCosts；清 refiningInfo/curveInfo/attrGroup/stoneInfo；返还入 p.items；3660 + 552；未做冷却/次数/符文石返还（自建）。
- 实机 18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 3660 (31B) → 「重置成功」（r2538）→ 重开详情“寻常”（r2540b）→ 重开重置页“尚未进行任何培养”+HUD 熔火石 1（r2540c）。
- 单测 +1（198 OK）；遗留 ResetSucc config nil、同会话刷新延迟、符文石返还/冷却、3655/3618/3607 等。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 25034）；证据 `analysis/r161_reset_arms_evidence.md`、`r161_reset_arms_live_log*.txt`、图 732–738；文档 清单 D16/§CS Round 161、README §132、本 §157。
- 下一批：D16 续（ResetSucc 返还项、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

CHECKLIST_SEC = """
## CS. Round 161（2026-12-29）：D16 装备重置实机闭环——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）

- **目标**：续 R160——`PopupBox_EquipageResetRight`（装备重置）需“培养”进度才出「重置」；打通注入精炼→重置→返还并实现 3659。
- **552 补字段**：`_hero_arms_info` 原只发 1/2/3；补 `proto_HeroArms.refiningInfo(7)`（`{1:curNodeId,2:unlockedNodeId,3:usingCoreInfo,4:isFullRefining}`）→ 详情页精炼 **“寻常一”**（r2530；`ArmsRefiningConfig` 200050 节点 101）；补 `attrGroup(6)`（`{attGroupId, attId}`）→ 缺失时点「重置」在 `OnClickSure` 报 `attrGroup` nil（ResetRight.lua:188）。
- **重置页“培养消耗”**：依赖 `refiningInfo.usingCoreInfo[].coreItemInfo[]`；非法 2999015 → `itemCfg nil`（r2532）；合法 **25034 熔火石 ×1** → “培养消耗 熔火石 ×1”+「重置」按钮（r2533）。
- **确认弹窗**（r2535）：“装备重置后，返还所有材料和装备碎片，卸下镶嵌的符文石。本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置?” → 点确认 → 实抓 **`CSHeader type=3659 seq=27 body=2 0802` = {1: armsId=2}**（18:25:45，旧服务端 generic-empty → ResetSucc `config nil`）。
- **服务端实现**：`server/equip_arms.py::reset_arm` + `game_logic` `t==3659`：自建⚠️ `itemRetRefining` ← `usingCoreInfo[].coreItemInfo[]`、`itemRet` ← `curveInfo.totalCurveCosts[]`（符文石仅卸下）；清 `refiningInfo/curveInfo/attrGroup/stoneInfo`；返还入 `p.items`；`3660={1:itemRet,2:itemRetRefining}`（非空才发）+552；不校验冷却/次数。
- **实机（图 732–737）**：18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes) hex=…12080a0608cac3011001`；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`；客户端 **「重置成功」**（r2538）→ 重开详情页精炼 **“寻常”**（r2540b）→ 重开重置页 **“尚未进行任何培养” + HUD 熔火石 `1+`**（r2540c）。
- **单测**：`Round159EquipArmsTests.test_reset_arms_round161` → **198 OK**（197→198）：3660 itemRet `{25035:2}`/itemRetRefining `{25034:1}`、arm 清 4 字段、items 25034 +1/25035 +2、552 无 field7/6、存盘重读、未知 armsId → 仅 3660 errorCode=1。
- **遗留 ⚠️**：`PopupBox_EquipageResetSucc.lua:161 config nil`（成功弹窗打开时返还明细渲染报错；主画面“重置成功”已显示、重开界面数据已生效；3660 返还项字段/结构未完全对上）；同会话内详情/重置页仍显示旧值（关闭重开正常，客户端缓存）；符文石返还、冷却/次数（`seasonResetCount`/`resetExpireSec`）未实现；`itemRet`（雕纹材料）路径仅单测；3655 拓印/3618 分解/3607 ForgeArms/3649–3654 未实现。
- **干净态/测试**：备份 `_save_before_r161.json`；注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；主城（r2541）；服务端运行中。**198 OK**。
- **证据/文档**：`analysis/r161_reset_arms_evidence.md`、`r161_reset_arms_live_log.txt`（11 行）、`r161_reset_arms_live_logcat.txt`（5 行）、图 732–738；清单 D16/本 §CS Round 161、README §132、update-record §157。
- **下一批**：D16 续（ResetSucc 返还项、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 132. Round 161" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 157. Round 161" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add2 = "；**R161 重置闭环**：补 552 精炼/attrGroup + 3659 ResetArms 实机成功（返还熔火石 1、精炼清零，198 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 161（D16 重置实机闭环）**：552 `heroArmsInfo(190)` 补 `refiningInfo(7)`（curNodeId/unlockedNodeId/usingCoreInfo）+`attrGroup(6)` → 详情页精炼“寻常一”（r2530）、重置页“培养消耗 熔火石 ×1”+「重置」按钮（r2533，usingCoreInfo 驱动；缺 attrGroup 点重置 Lua nil）；确认弹窗（r2535）→ 实抓 **`CSHeader type=3659 body=2 0802`={1: armsId=2}**；"
        "服务端 `equip_arms.reset_arm`+`game_logic` 3659：返还 `itemRetRefining`←usingCoreInfo.coreItemInfo、`itemRet`←curveInfo.totalCurveCosts（自建；符文石仅卸下）；清 refiningInfo/curveInfo/attrGroup/stoneInfo 并入包；3660+552；18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 「重置成功」（r2538）→ 重开详情“寻常”（r2540b）→ 重开重置页“尚未进行任何培养”+HUD 熔火石 1（r2540c）；单测 +1（197→198 OK）。"
        "遗留：ResetSucc `config nil`（返还明细）、同会话刷新延迟、符文石返还/冷却/seasonResetCount、itemRet 路径仅单测；详见 §CS Round 161"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 161（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
