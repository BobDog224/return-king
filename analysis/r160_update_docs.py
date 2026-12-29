# -*- coding: utf-8 -*-
"""Round 160 文档更新：D16 装备卸下实机闭环（3620 uniqueId=0）+ 552 显式 0 修复 + 装备重置界面勘查（197 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 160（2026-12-29）**：**D16 装备卸下实机闭环——`3620 uniqueId=0` 卸下 + 552 显式 0 修复 + 装备重置界面勘查（197 测试）**——"
    "已装备时英雄页装备槽→`Menu_Equipage`（英雄上下文）右下按钮变红色**「卸下」**（百里剑卡片显示曹操头像+“上次装备”）；点「卸下」实抓 **`CSHeader type=3620 body=4 10000812` = {1:heroId=18, 2:uniqueId=0} → uniqueId=0 即卸下**；"
    "服务端 `server/equip_arms.py` 增加 uid=0 卸下分支（清 equippedHeroId/lastEquipArmId → 回 `3621`+552）；18:15:26 `EquipArms ok hero=18 uid=0 ... removed=1 unequip=True` → 列表重开按钮回「装配」、卡片头像消失（r2519）；"
    "**并修复 552 合并语义**：`_hero_entry` 始终显式下发 proto_Hero 48/68/74（无装备=0）→ 重启重连后英雄页装备槽恢复空槽「剑+」（r2520，修复前 r2518 仍显示旧百里剑）；单测 196→**197 OK**（`test_equip_arms_unequip_round160`）。"
    "附带：装备详情左下重置图标→`PopupBox_EquipageResetRight`「装备重置」界面（无培养时仅“尚未进行任何培养”，未触发 3659 ResetArms C2S）。"
    "边界：同会话内卸下后英雄页即时刷新未单独验证（经重连验证）；重连后首次点装备槽偶发未响应（未深究）；改绑/换装仅单测；3618 分解/3659 重置/3655 拓印/3607 ForgeArms/精炼/符文石/雕纹未实现。存档已恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 talents）。"
    "**下一批：D16 续（3618 分解、3659 重置（需精炼/雕纹进度）、3655 拓印、3607 ForgeArms、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。**"
)

README_SEC = """
## 131. Round 160（2026-12-29）：D16 装备卸下实机闭环——`3620 uniqueId=0` 卸下 + 552 显式 0 修复 + 装备重置界面勘查（196→197 项测试）

- **目标**：补 R159 边界——实抓/实现装备「卸下」；顺带细探装备详情页重置入口。
- **卸下实抓**：已装备（曹操 18 穿百里剑 uid2）→ 英雄页装备槽 → `Menu_Equipage`（英雄上下文）：右下按钮由金色「装配」变**红色「卸下」**，百里剑卡片显示**曹操头像 + “上次装备”**（r2514）。点「卸下」(有效命中 (1700,785)) → `CSHeader type=3620 seq=35 body=4 10000812` = `{1:heroId=18, 2:uniqueId=0}` → **uniqueId=0 表示卸下**（与 R159 装配 `10020812` 同协议）。
- **修复前**：`EquipArms rejected hero=18 uid=0: ARM_NOT_FOUND` → 客户端弹 `protoId: 3620 errorCode: 1`（r2516）。
- **服务端实现**：`server/equip_arms.py::equip` 增 `uid==0` 分支（清该英雄全部 `equippedHeroId`、pop `last_equip_arm_id`、返回 `removed`/`unequip=True`）；`game_logic` 3620 成功回 `[3621 空 ack, RootAttrNtf(552)]`，日志追加 `removed=1 unequip=True`。
- **实机（图 726–730）**：18:15:26 `EquipArms ok hero=18 uid=0 confId=0 ... removed=1 unequip=True` → 3621+552；存档 `hero_arms` 全 0、`last_equip` 清空；列表重开（18:15:46）按钮回「装配」、卡片曹操头像消失（r2519）。
- **552 合并语义修复（重要）**：卸下后旧代码不再发 proto_Hero 48/68/74（552 对 optional 字段为合并语义，缺省不清旧值）→ 英雄页装备槽仍显示百里剑（r2518）；改为 `_hero_entry` **始终显式下发 48/68/74**（无装备=0）→ 重启重连（18:16:37）后英雄页装备槽恢复空槽「剑+」（r2520）。
- **单测**：`Round159EquipArmsTests` 新增 `test_equip_arms_unequip_round160`（卸下后 equippedHeroId/last_equip 清空、552 的 48/68/74=[0]、可再穿戴、未穿戴英雄卸下无副作用）→ **196→197 OK**；原 R159 断言改为 0 值检查。
- **附带勘查（装备详情页）**：左下重置图标 (78,950) → `PopupBox_EquipageResetRight` **「装备重置」**界面（文案“可以重置已培养的装备…”；无培养时仅显示“尚未进行任何培养”，r2512）→ 未触发 3659 ResetArms；`PopupBox_EquipageChange`=拓印（r2482）、`PopupBox_EquipageStory`/`PopupBox_EquipageMess`=图鉴/说明（r2483/r2484）。
- **边界 ⚠️**：同会话内卸下后英雄页**即时**刷新未单独验证（r2518 旧值 → 显式 0 后经重连 r2520 验证）；重连后首次点装备槽偶发未响应（未深究）；改绑/换装仅单测；3618 分解/3659 重置/3655 拓印/3607 ForgeArms/3649–3654 Curve/精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒/礼盒/等级/限时池未实现；3D 模型/视频资源缺。
- **干净态**：备份 `_save_before_r160.json`；注入 arms 1–3 及 equipped 态；收尾恢复干净档并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores；重连后主城（r2522）；服务端运行中（新代码）。
- **证据/文档**：`analysis/r160_equip_unequip_evidence.md`、`r160_equip_unequip_live_log.txt`（11 行）、`r160_equip_unequip_live_logcat.txt`（1 行）、图 726–731；清单 D16/§CS Round 160、README §131、update-record §156。
- **下一批**：D16 续（3618 分解、3659 重置〔需精炼/雕纹进度〕、3655 拓印、3607 ForgeArms、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

PLAN_SEC = """
## 156. Round 160（2026-12-29）：D16 装备卸下实机闭环（3620 uniqueId=0 + 552 显式 0 修复；197 项测试）

- 实抓：已装备态英雄页装备槽→`Menu_Equipage`（英雄上下文）按钮变红色「卸下」；点 (1700,785) → `CSHeader type=3620 body=4 10000812` = {1:heroId=18, 2:uniqueId=0} → uniqueId=0 即卸下。
- 修复前 ARM_NOT_FOUND → 客户端 `protoId: 3620 errorCode: 1`（r2516）；服务端 `equip_arms.equip` 增 uid==0 分支（清 equippedHeroId、pop last_equip_arm_id、removed/unequip）；`game_logic` 日志追加 removed/unequip。
- 实机 18:15:26 `EquipArms ok hero=18 uid=0 confId=0 ... removed=1 unequip=True` → 3621+552；存档全 0；列表重开按钮回「装配」、卡片头像消失（r2519）。
- 552 合并语义修复：`_hero_entry` 始终显式发 proto_Hero 48/68/74（无装备=0）；修复前 r2518 英雄页仍显示百里剑，修复后重连 r2520 恢复空槽「剑+」。
- 单测 `Round159EquipArmsTests` +1（197 OK）；附带勘查 `PopupBox_EquipageResetRight`=装备重置界面（无培养时“尚未进行任何培养”，未触发 3659）。
- 边界：同会话即时刷新未单独验证；重连后首次点装备槽偶发未响应；改绑/换装仅单测；3618/3659/3655/3607/精炼/符文石/雕纹未实现。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 talents）；证据 `analysis/r160_equip_unequip_evidence.md`、`r160_equip_unequip_live_log*.txt`、图 726–731；文档 清单 D16/§CS Round 160、README §131、本 §156。
- 下一批：D16 续 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

CHECKLIST_SEC = """
## CS. Round 160（2026-12-29）：D16 装备卸下实机闭环——`3620 uniqueId=0` 卸下 + 552 显式 0 修复 + 装备重置界面勘查（196→197 项测试）

- **目标**：补 R159 边界——实抓/实现装备「卸下」；顺带细探装备详情页重置入口。
- **卸下实抓**：已装备（曹操 18 穿百里剑 uid2）→ 英雄页装备槽 → `Menu_Equipage`（英雄上下文）：右下按钮由金色「装配」变**红色「卸下」**，百里剑卡片显示**曹操头像 + “上次装备”**（r2514）；点「卸下」(有效命中 (1700,785)) → `CSHeader type=3620 seq=35 body=4 10000812` = `{1:heroId=18, 2:uniqueId=0}` → **uniqueId=0 表示卸下**。
- **修复前**：`EquipArms rejected hero=18 uid=0: ARM_NOT_FOUND` → 客户端 `protoId: 3620 errorCode: 1`（r2516）。
- **服务端实现**：`server/equip_arms.py::equip` 增 `uid==0` 卸下分支（清该英雄全部 `equippedHeroId`、pop `last_equip_arm_id`、`removed`/`unequip=True`）；`game_logic` 3620 成功回 `[3621 空 ack, RootAttrNtf(552)]`；日志 `EquipArms ok hero=18 uid=0 confId=0 ... removed=1 unequip=True`。
- **实机（图 726–730）**：18:15:26 卸下成功 → 3621+552；存档 `hero_arms` 全 0、`last_equip` 清空；列表重开（18:15:46）按钮回「装配」、卡片头像消失（r2519）。
- **552 合并语义修复**：卸下后旧代码不再发 proto_Hero 48/68/74（552 对 optional 字段为合并语义，缺省不清旧值）→ 英雄页装备槽仍显示百里剑（r2518）；改为 `_hero_entry` **始终显式下发 48/68/74**（无装备=0）→ 重启重连（18:16:37）后英雄页装备槽恢复空槽「剑+」（r2520）。
- **单测**：`Round159EquipArmsTests` 新增 `test_equip_arms_unequip_round160` → **197 OK**（196→197）：卸下清 equippedHeroId/last_equip、552 48/68/74=[0]、卸下后可再穿戴、未穿戴英雄卸下无副作用。
- **附带勘查**：装备详情左下重置图标 (78,950) → `PopupBox_EquipageResetRight` **「装备重置」**界面（“可以重置已培养的装备…”，无培养时仅“尚未进行任何培养”，r2512）→ 未触发 3659 `ResetArms`（需精炼/雕纹进度）；`PopupBox_EquipageChange`=拓印、`PopupBox_EquipageStory`/`PopupBox_EquipageMess`=图鉴/说明。
- **边界 ⚠️**：同会话内卸下后英雄页即时刷新未单独验证（经重连验证）；重连后首次点装备槽偶发未响应（未深究）；改绑/换装仅单测；3618 分解/3659 重置/3655 拓印/3607 ForgeArms/3649–3654/精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒/礼盒/等级/限时池未实现；3D 模型/视频资源缺。
- **干净态/测试**：备份 `_save_before_r160.json`；注入 arms 1–3 及 equipped 态；收尾恢复并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores；重连后主城（r2522）；服务端运行中。**197 OK**。
- **证据/文档**：`analysis/r160_equip_unequip_evidence.md`、`r160_equip_unequip_live_log.txt`（11 行）、`r160_equip_unequip_live_logcat.txt`（1 行）、图 726–731；清单 D16/本 §CS Round 160、README §131、update-record §156。
- **下一批**：D16 续（3618 分解、3659 重置〔需精炼/雕纹进度〕、3655 拓印、3607 ForgeArms、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 131. Round 160" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 156. Round 160" not in s:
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
    add2 = "；**R160 卸下闭环**：已装备→「卸下」→3620 uniqueId=0 实机成功 + 552 显式 0 修复（197 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 160（D16 卸下实机闭环）**：已装备态英雄页装备槽→`Menu_Equipage` 右下按钮变红色「卸下」（百里剑卡片显示曹操头像+“上次装备”）；点「卸下」实抓 **3620 body `10000812`={1:heroId=18,2:uniqueId=0}**（uniqueId=0 卸下）；"
        "修复前 `ARM_NOT_FOUND` → 客户端 `protoId: 3620 errorCode: 1`；`equip_arms.equip` 增 uid==0 分支（清 equippedHeroId/pop last_equip_arm_id、removed/unequip）+ `game_logic` 日志；18:15:26 `EquipArms ok hero=18 uid=0 ... removed=1 unequip=True` → 3621+552 → 列表重开按钮回「装配」、头像消失（r2519）；"
        "并修复 552 合并语义：`_hero_entry` 始终显式发 48/68/74（无装备=0）→ 重连后英雄页装备槽恢复空槽「剑+」（r2520，修复前 r2518 旧值残留）；单测 `Round159EquipArmsTests` +1（196→197 OK）。"
        "附带勘查：装备详情重置图标→`PopupBox_EquipageResetRight`「装备重置」界面（无培养仅“尚未进行任何培养”，未触发 3659）。未完成：同会话即时刷新未单验、重连后首次点装备槽偶发未响应、改绑/换装仅单测、3618/3659/3655/3607/精炼/符文石/雕纹未实现；详见 §CS Round 160"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 160（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
