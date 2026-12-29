# -*- coding: utf-8 -*-
"""Round 162 文档更新：D16 重置成功弹窗 config nil 根因定位（真实雕纹 attId 合法性）+ 552 字段健壮性 + 重置复验（199 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 162（2026-12-29）**：**D16 重置弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置实机复验（199 测试）**——"
    "用 Frida 重新导出运行中 Lua 堆（`r162mem`）定位 `PopupBox_EquipageResetSucc.lua`：主 proto 按 `current.attrGroup → attId → GetArmCurveAttributeConfDataById(attId)` 取 `config.slotId`；"
    "R161 注入的 `attId=1/2` 不在 `ArmCurveAttributeConfData`（合法 10101/10102/10201…）→ `line 161 config nil`；换合法 **attId 10101/10102** 后 `config nil` 消失（余 `line 160` 合成 attrGroup 字段不全的局部报错，非 3660 问题）。"
    "同时 `_hero_arms_info` 对 `unlockedNodeId` int 容错（曾误注入 int 致 552 构建 TypeError→客户端“连接服务器失败(1000011)”，修复后正常）；18:35:10 重置复验 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 3660 → 「重置成功」（r2552）；单测 198→**199 OK**（`test_hero_arms_refining_attrgroup_emitted_round162`）。"
    "存档已恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 25034）。**下一批：D16 续（ResetSucc 合成 attrGroup 字段/真实雕纹数据、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。**"
)

README_SEC = """
## 133. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置实机复验（198→199 项测试）

- **目标**：收尾 R161 遗留——`PopupBox_EquipageResetSucc.lua:161 attempt to index a nil value (local 'config')` 是否因 3660 返还项结构不对。
- **根因（Frida 重新导出 Lua 堆 `analysis/r162mem/arena.bin`，脚本已载入内存）**：`PopupBox_EquipageResetSucc.lua` 主 proto（line 36–210）处理 `current.attrGroup`：`config = mgr.cfg.GetArmCurveAttributeConfDataById(attId)` → `config.slotId`（disasm 295–331）。R161 合成的 `attId=1/2` **不在 `ArmCurveAttributeConfData`**（合法 id：10101 武力攻击/10102 谋略攻击/10201/10301/10401/20101…，20 行）→ nil → line 161 报错。改用合法 **attId 10101/10102** 复验：`config nil` 消失（余 `ResetSucc.lua:160` 合成 `curveArrts` 字段不全的局部报错）→ **与 3660 返还项无关**。
- **重置复验（18:35:10）**：`CSHeader type=3659 seq=36 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)` → 客户端 **「重置成功」**（r2552：百里剑/寻常一/属性槽/“点击屏幕继续”）；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`。
- **健壮性**：`_hero_arms_info` 对 `unlockedNodeId` 容错（int 视作单元素列表）——本轮一次注入误写 int 导致 552 构建 `TypeError: 'int' object is not iterable`、客户端“连接服务器失败(1000011)”（r2550a），修复后重连正常。
- **单测**：`Round159EquipArmsTests.test_hero_arms_refining_attrgroup_emitted_round162` → **199 OK**（198→199）：552 arm field6 attrGroup `(1,10101)/(1,10102)`、field7 refiningInfo `curNodeId=101`、`unlockedNodeId=[101]`（int 容错）、usingCoreInfo `{nodeId:101, coreItemInfo{25034:1}}`。
- **遗留 ⚠️**：`ResetSucc` 在合成 attrGroup 数据下仍有 `line 160` 局部报错（合成字段 `attVal/curValue/totalValue/attrUpLimit` 不全；真实雕纹数据未还原，未继续）；同会话刷新延迟、符文石返还/冷却/次数、itemRet（雕纹材料）路径仅单测等 R161 边界保持。
- **干净态**：基于 `_save_before_r161.json` 注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复（另存 `_save_before_r162.json`）并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；退出 5 层回主城（r2553）；服务端运行中。
- **证据/文档**：`analysis/r162_reset_succ_probe_evidence.md`、`r162_reset_succ_probe_live_log.txt`（6 行）、`r162_reset_succ_probe_live_logcat.txt`（5 行）、`r162_dump_mem.py`（`r162mem/arena.bin` 仅本地）、图 739–740；清单 D16/§CS Round 162、README §133、update-record §158。
- **下一批**：D16 续（ResetSucc 合成 attrGroup 字段/真实雕纹、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

PLAN_SEC = """
## 158. Round 162（2026-12-29）：D16 重置弹窗 config nil 根因定位 + 552 健壮性 + 重置复验（199 项测试）

- Frida 重导 Lua 堆（r162mem）：`PopupBox_EquipageResetSucc.lua` 主 proto 用 `attrGroup.attId → GetArmCurveAttributeConfDataById(attId).slotId`；注入的 attId=1/2 非法（合法 10101/10102/10201…）→ line 161 `config nil`；换合法 10101/10102 后 config nil 消失（余 line 160 合成字段局部报错，与 3660 无关）。
- `_hero_arms_info` 对 `unlockedNodeId` int 容错（误注入 int 致 552 TypeError→客户端连接失败 1000011，修复后正常）。
- 18:35:10 复验：`CSHeader 3659 seq=36 body=0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 3660 → 「重置成功」（r2552）；存档 arm2 清空培养、items[25034]=1。
- 单测 +1（198→199 OK）：552 arm field6 attrGroup、field7 refiningInfo（int 容错 + usingCoreInfo）。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 25034）；证据 `analysis/r162_reset_succ_probe_evidence.md`、`r162_reset_succ_probe_live_log*.txt`、图 739–740；文档 清单 D16/§CS Round 162、README §133、本 §158。
- 下一批：D16 续（ResetSucc 合成字段/真实雕纹、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

CHECKLIST_SEC = """
## CS. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位 + 552 字段健壮性 + 重置实机复验（198→199 项测试）

- **目标**：收尾 R161 遗留 `PopupBox_EquipageResetSucc.lua:161 config nil`；确认是否 3660 返还项结构问题。
- **根因（Frida 重导 Lua 堆 `r162mem`，`ResetSucc` 脚本已载入内存）**：主 proto（line 36–210）对 `current.attrGroup` 执行 `config = mgr.cfg.GetArmCurveAttributeConfDataById(attId)` → `config.slotId`（disasm 295–331）；注入的 `attId=1/2` **不在 `ArmCurveAttributeConfData`**（合法 10101/10102/10201/10301/10401/20101…，20 行）→ nil → line 161 `config nil`。换合法 **attId 10101（武力攻击）/10102（谋略攻击）** → `config nil` 消失（余 `ResetSucc.lua:160` 合成 `curveArrts` 字段不全的局部报错）→ **非 3660 问题**。
- **重置复验（18:35:10）**：`CSHeader type=3659 seq=36 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)` → 「重置成功」（r2552）；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`。
- **健壮性**：`_hero_arms_info` 对 `refiningInfo.unlockedNodeId` int 容错（误注入 int 曾致 552 `TypeError`、客户端“连接服务器失败(1000011)”（r2550a）；修复后重连正常）。
- **单测**：`test_hero_arms_refining_attrgroup_emitted_round162` → **199 OK**（198→199）：552 arm field6 attrGroup `(1,10101)/(1,10102)`、field7 refiningInfo `curNodeId=101`、`unlockedNodeId=[101]`（int 容错）、usingCoreInfo `{nodeId:101, coreItemInfo{25034:1}}`。
- **遗留 ⚠️**：`ResetSucc` 合成 attrGroup 下仍 `line 160` 局部报错（合成字段不全；真实雕纹数据未还原）；同会话刷新延迟、符文石返还/冷却/次数、itemRet 路径仅单测等 R161 边界保持；3655 拓印/3618 分解/3607 ForgeArms 未实现。
- **干净态/测试**：基于干净档注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；退出 5 层回主城（r2553）；服务端运行中。**199 OK**。
- **证据/文档**：`analysis/r162_reset_succ_probe_evidence.md`、`r162_reset_succ_probe_live_log.txt`（6 行）、`r162_reset_succ_probe_live_logcat.txt`（5 行）、`r162_dump_mem.py`（`r162mem` 仅本地）、图 739–740；清单 D16/本 §CS Round 162、README §133、update-record §158。
- **下一批**：D16 续（ResetSucc 合成字段/真实雕纹、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 133. Round 162" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 158. Round 162" not in s:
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
    add2 = "；**R162 重置弹窗根因**：config nil=合成雕纹 attId 非法（合法 10101/10102…），非 3660；552 unlockedNodeId 容错；199 测试"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add2 + "）"
    else:
        cells[2] = cells[2].rstrip() + add2
    cells[3] = cells[3].rstrip() + (
        "；**Round 162（D16 重置弹窗根因）**：Frida 重导 Lua 堆（r162mem）→ `PopupBox_EquipageResetSucc.lua` 主 proto 按 `current.attrGroup.attId → GetArmCurveAttributeConfDataById(attId).slotId`；"
        "R161 注入 attId=1/2 不在 `ArmCurveAttributeConfData`（合法 10101/10102/10201…）→ line 161 `config nil`；换合法 attId 10101/10102 → config nil 消失（余 line 160 合成 curveArrts 字段不全局部报错，与 3660 无关）；"
        "`_hero_arms_info` 对 `unlockedNodeId` int 容错（误注入 int 致 552 TypeError/客户端连接失败 1000011，已修）；18:35:10 复验 3659→`ResetArms ok armsId=2 ... itemRetRefining={25034: 1}`→3660→「重置成功」（r2552）；单测 +1（198→199 OK）。详见 §CS Round 162"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 162（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
