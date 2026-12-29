# -*- coding: utf-8 -*-
"""Round 181 文档更新：D16 符文石收尾 2——批量合成（4 对→4 石）/ 快速合成 / 合成界面上锁 实机 ✅；客户端批量比较器限制与去镶嵌 ⚠️（234 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 181（2026-12-30）**：**D16 符文石收尾 2【批量合成 PopupBox_EquipageCameoBatch（一次 4 对→4 石）/ 快速合成 / 合成界面上锁 实机 ✅；批量比较器词条限制、去镶嵌仅回铁匠铺 ⚠️】——① 合成界面「批量合成」→ `PopupBox_EquipageCameoBatch`（筛选/属性优先/词条数量优先/自动配对列表+每对预览/底部 (4/10)）；实机 4 对 8 枚石 → 确认「将使用8枚符文石合成4枚符文石，是否确认?」（r2976）→ 实抓 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807` = 4 对 `[(10,1),(4,5),(2,3),(7,8)]` → `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,showId=11,rank=2,[propId4]),(12,112011,showId=5,rank=1,[propId4]),(13,112011,showId=6,rank=1,[propId2]),(14,112012,showId=8,rank=1,[])] stones_left=6` → 552 先 + 3681(165B, new=[11,12,13,14]) → 「合成成功」弹窗 4 卡（r2977：弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ 列表刷新 r2979；② 快速合成（m_TogFast r2981 ✔）：`3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ consumed=[12,13] → 新石 15（辉石·晖/英雄谋略 0.25）→ 结果页 r2982 直接呈现；③ 合成界面「上锁」：`3686 seq=73 body=4 080b1001`（{1:11,2:true}，字段序与背包页 `10010803` 不同但语义一致）→ `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552（r2984/r2985）；④ 结果页「去镶嵌」仅关闭合成界面回铁匠铺（r2983），未跳装备列表/未自动镶嵌 ⚠️。"
    "关键发现 ⚠️：`PopupBox_EquipageCameoBatch` 排序比较器 `SortMatchTypeFirst`（r181mem chunk 452–495）要求每枚可合成符石同时含英雄词条与兵种词条——缺兵种 → `:483 troopA nil`（r2971）；缺英雄 → `:481 heroB nil`（r2973/r2978）；否则列表空「无可合成的符文石」；统一配置「英雄谋略+剑士武力攻击」后正常渲染 4 对（r2974/r2975）并批量成功。我方 R180 自建合成规则可能产出 0/1 词条石（仅兵种/仅英雄/0 词条），批量弹窗重渲染即触发该限制（r2978）；官方「词条类型/数量」语义待对照；批量预览词条显示 2/1/0 词条=0%/40%/60%、属性范围 0.50~2.00 / 0.50%~2.00% 与配置 (1,1)=1000/8000/1000 不符（客户端预览），`PopupBox_EquipageCameoSucc:132` Lua 报错不影响展示。"
    "服务端：本轮无代码改动（R180 `compose_stone` 已支持 repeated pairs，实机验证批量路径）；`test_protocol.py` +`test_batch_compose_round181`（实抓批量/快速报文解码、4 对结果/落盘、3686 字段序变体、锁定后批量 STONE_LOCKED）→ **233→234 OK**；`analysis/r181_dump_mem.py`（新 arena 基址 `0x44b8c000000`）转储 r181mem 反汇编 `PopupBox_EquipageCameoBatch` 等。"
    "实机（00:33–00:42，r2968–r2985；图 923–936）。"
    "边界 ⚠️：官方合成语义未完全还原（类型限制/tid-showId 映射/词条并集与取值/desc=ComposeResult0 自建；仅 ComposeResult0「蒙尘」；未做结果属性值按 rank 区间重随）；批量弹窗「筛选」/「词条数量优先」/「详情>」/`PopupBox_EquipageCameoPlans` 未实机；3684 自动分解无 UI 入口（R180 标注）；获取途径未做（注入）与词条→属性/战力/评分未验证。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余（官方合成词条语义对照/结果词条规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 152. Round 181（2026-12-30）：D16 符文石收尾 2【批量合成 4 对→4 石 / 快速合成 / 合成界面上锁 实机 ✅；比较器词条限制、去镶嵌 ⚠️】——`PopupBox_EquipageCameoBatch` + `PopupBox_EquipageCameoSucc`（233→234 项测试）

- **目标**：D16 合成界面其余功能实机：批量合成弹窗、快速合成、合成界面上锁、结果页去镶嵌。**结果：批量合成/快速合成/上锁 实机 ✅；去镶嵌仅回铁匠铺 ⚠️；批量比较器要求英雄+兵种词条（客户端限制）⚠️；234 测试通过**。
- **实机（00:33–00:42，r2968–r2985；图 923–936；测试档 10 枚石）**：
  - 批量合成：合成界面「批量合成」(990,144) → `PopupBox_EquipageCameoBatch`（r2974/r2975 列表 4 对：弈石·山+辉石·旭 / 辉石·炽+辉石·旭 / 辉石·曦+辉石·晖 / 六角×2；每对预览 英雄谋略 0.50~2.00、剑士武力攻击 0.50%~2.00%、2词条 0%/1词条 40%/0词条 60%；底部 (4/10)）→ 「合成」→ 确认「将使用8枚符文石合成4枚符文石，是否确认?」r2976 → 确定 → **`3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`**（4 对）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])] stones_left=6` → 552+3681(165B, new=[11,12,13,14]) → `PopupBox_EquipageCameoSucc`「合成成功」4 卡（r2977：弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ 确定 → 关闭后列表刷新 5 枚（r2979）。
  - 快速合成：勾选「快速合成」（m_TogFast，r2981 ✔）→ 选 12+13 → `3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ `ComposeStone ok consumed=[12,13] results=[(15,112011,show7,rank1,[英雄谋略0.25])]` → 结果页 r2982 直接呈现（辉石·晖/蒙尘/英雄谋略 0.25）。
  - 上锁：合成列表选弈石·山（底部 上锁/一键添加/添加）→ 「上锁」→ **`3686 seq=73 body=4 080b1001`**（{1:11,2:true}；字段序不同于背包页 `10010803`）→ `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552；存档 locked=true（r2984/r2985）。
  - 去镶嵌：结果页「去镶嵌」(1343,1000) → 仅关闭合成界面回铁匠铺（r2983），未跳装备列表/未自动镶嵌 ⚠️。
- **客户端比较器限制 ⚠️（r181mem：`PopupBox_EquipageCameoBatch` 44 chunks，`SortMatchTypeFirst` chunk 452–495）**：比较器按每枚石构建 `heroA/heroB/troopA/troopB` 直接索引：缺兵种词条 → `:483 troopA nil`（r2921 前 r2971）；缺英雄词条 → `:481 heroB nil`（r2973/r2978）；列表空「无可合成的符文石」。实验：全部石加兵种词条后仍 `heroB`（第 4 枚原仅兵种）→ 全部石统一「英雄谋略+剑士武力攻击」→ 列表 4 对正常（r2974/r2975）→ 批量成功。我方 R180 自建合成规则按 `ArmsStoneEntriesComposeConfData` 权重可产出 0/1/2 词条（本轮产物 id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量弹窗重渲染再报 `heroB` nil（r2978）；官方「词条类型/数量」语义未完全还原，待对照后决定是否强制结果至少 1 英雄 + 1 兵种。
- **客户端预览/报错**：单合成预览 r2981 品质 ◆0%◆3%◆97%◆0%（与 (1,1) 权重吻合）但「属性名字 9.99~99.99 100%」、词条 10%/10%/10%；批量预览 r2974/r2975 词条 2/1/0 词条=0%/40%/60%（与配置 1000/8000/1000 不符）；`PopupBox_EquipageCameoSucc.lua:132`（ListBox_OnShow `for iterator` table expected got nil）报错但 4 卡正常显示；`RefreshRight` L561 仍偶发。无词条合成产物在列表/卡片显示空白属性行（r2979 第 5 枚、r2977 第 4 卡）。
- **服务端/测试**：本轮无服务端代码改动（R180 `compose_stone` 已支持 repeated pairs/原子校验/`[552,3681]`，实机验证批量路径）；`server/tests/test_protocol.py` +`Round179StoneTests.test_batch_compose_round181`（实抓批量 body=24 解码 4 对、结果 11–14 与 tid/rank/showId/desc、剩余 [6,9,11,12,13,14] 与落盘；快速 `1204100d080c`→[(12,13)]；`3686 080b1001`→3687+552/locked；锁定后批量整体拒 STONE_LOCKED）→ **233→234 OK**；`analysis/r181_dump_mem.py`（pid 53406，基址 `0x44b8c000000`）转储 r181mem。
- **边界 ⚠️**：官方合成语义未完全还原（类型限制/tid-showId/词条并集与 propVal 取大/desc=ComposeResult0 自建；仅 ComposeResult0「蒙尘」）；未做结果属性值按 rank 区间重随（预览 0.50~2.00 / 0.50%~2.00%）；批量弹窗「筛选」/「词条数量优先」/「详情>」/`PopupBox_EquipageCameoPlans` 未实机；3684 自动分解无 UI 入口；获取途径未做（注入）；词条→属性/战力/评分未验证。
- **证据/文档**：`analysis/r181_stone_evidence.md`、`r181_stone_live_log.txt`（15 行，00:32:49–00:41:39）、`r181_dump_mem.py`、图 923–936；清单 D16/§CS Round 181、README §152、update-record §177。
- **下一批**：D16 剩余（官方合成词条语义对照/结果词条规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 177. Round 181（2026-12-30）：D16 符文石收尾 2【批量合成 4 对→4 石 / 快速合成 / 合成界面上锁 实机 ✅；比较器词条限制、去镶嵌 ⚠️】——`PopupBox_EquipageCameoBatch` + `PopupBox_EquipageCameoSucc`（234 项测试）

- 实机（00:33–00:42，r2968–r2985，图 923–936；10 枚测试石）：合成界面「批量合成」→ `PopupBox_EquipageCameoBatch`（筛选/属性优先/词条数量优先/4 对配对+预览/底部 (4/10)，r2974/r2975）→ 确认 r2976「将使用8枚符文石合成4枚符文石」→ `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`（4 对 `[(10,1),(4,5),(2,3),(7,8)]`）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])] stones_left=6` → 552+3681(165B) → 「合成成功」4 卡 r2977 → 列表刷新 r2979；快速合成（m_TogFast r2981✔）`3680 seq=59 body=6 1204100d080c` → 新石 15（辉石·晖/英雄谋略 0.25）→ 结果页 r2982；合成界面「上锁」`3686 seq=73 body=4 080b1001` → locked=True（r2984/r2985）；「去镶嵌」仅回铁匠铺 r2983 ⚠️。
- 客户端限制 ⚠️：`PopupBox_EquipageCameoBatch` 比较器 `SortMatchTypeFirst`（r181mem chunk 452–495）要求每枚可合成石同时含英雄+兵种词条（缺兵种 `:483 troopA nil` r2971；缺英雄 `:481 heroB nil` r2973/r2978），否则列表空；统一「英雄谋略+剑士武力攻击」后 4 对正常并批量成功。我方 R180 自建合成规则可能产出 0/1 词条石（本轮 id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量弹窗重渲染再报 `heroB` nil（r2978）；官方词条类型/数量语义待对照。预览：批量 2/1/0 词条=0%/40%/60%、属性范围 0.50~2.00 / 0.50%~2.00%（与 (1,1) 配置 1000/8000/1000 不符，客户端）；`PopupBox_EquipageCameoSucc:132` Lua 报错不影响展示。
- 客户端脚本：`analysis/r181_dump_mem.py`（pid 53406，arena 基址 `0x44b8c000000`，1024MB）→ `PopupBox_EquipageCameoBatch` 44 chunks（_UpdatePanel 201–235、比较器 452–495、RefreshList 334–393、OnClickBatch 569–600、确认/奖励 553–610）、`Menu_EquipageCameoSynthesis` 74 chunks（OnClickBtnGoEquip/OnClickTogFast/OnClickTogLockCameo）。
- 服务端/测试：无服务端代码改动（R180 `compose_stone` 已支持 repeated pairs）；`test_protocol.py` +`test_batch_compose_round181`（实抓批量/快速报文解码、4 对结果/落盘、3686 字段序变体、锁定后批量 STONE_LOCKED）→ **233→234 OK**。
- 未闭环 ⚠️：官方合成语义（类型限制/tid-showId/词条并集与取值/desc 状态/属性值重随）；批量弹窗筛选/词条数量优先/详情/Plans 未实机；3684 自动分解无 UI 入口；获取途径未做（注入）；词条→属性/战力/评分未验证。
- 干净存档恢复 + 默认重启 + 干净主城终图；证据 `analysis/r181_stone_evidence.md`、`r181_stone_live_log.txt`（15 行）、图 923–936；文档 清单 D16/§CS Round 181、README §152、本 §177。
- 下一批：D16 剩余（合成词条语义/规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 181（2026-12-30）：D16 符文石收尾 2【批量合成 4 对→4 石 / 快速合成 / 合成界面上锁 实机 ✅；比较器词条限制、去镶嵌 ⚠️】——`PopupBox_EquipageCameoBatch` + `PopupBox_EquipageCameoSucc`（234 项测试）

- **结论（批量/快速/上锁实机 ✅；官方合成词条语义、去镶嵌等 ⚠️）**：`Menu_EquipageCameoSynthesis`「批量合成」→ `PopupBox_EquipageCameoBatch`（4 对配对+预览）→ 确认 → `3680` 一次 4 对 → 4 枚新石 → `PopupBox_EquipageCameoSucc`「合成成功」4 卡 → 列表刷新；快速合成开关（m_TogFast）→ 单对 3680 → 结果页直接呈现；合成列表「上锁」→ `3686`；「去镶嵌」仅关闭合成界面回铁匠铺。
- **实机（00:33–00:42，图 923–936；10 枚测试石）**：r2970 列表 9 枚（多词条）→ r2971/r2972/r2973 批量弹窗空列表（`troopA`/`heroB` nil）→ r2974/r2975 批量列表 4 对+预览 → r2976 确认「将使用8枚符文石合成4枚符文石」→ r2977「合成成功」4 卡（弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ r2978 重渲染空（heroB nil）→ r2979 列表刷新 5 枚 → r2981 快速合成✔+两石预览 → r2982 结果页（辉石·晖/蒙尘/英雄谋略 0.25）→ r2983 去镶嵌回铁匠铺 → r2984/r2985 合成界面选中+上锁。
- **抓包**：批量 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807` = 4 对 `[(10,1),(4,5),(2,3),(7,8)]` → `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])]` → `[552(11917B), 3681(165B: 4×{1:newStoneId, 2:"Equipment_Stone_ComposeResult0"})]`；快速 `3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ `[552, 3681(57B: new=15)]`；上锁 `3686 seq=73 body=4 080b1001`（{1:11,2:true}）→ `[3687, 552]`。
- **客户端比较器限制 ⚠️**（r181mem `PopupBox_EquipageCameoBatch` 44 chunks；`SortMatchTypeFirst` chunk 452–495）：每枚可合成石须同时含英雄词条与兵种词条，缺兵种 → `:483 troopA nil`；缺英雄 → `:481 heroB nil`；否则列表空「无可合成的符文石」。统一配置「英雄谋略 propId2 + 剑士武力攻击 propId4」后正常。我方 R180 自建合成规则可产出 0/1 词条石（本轮 id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量弹窗重渲染再报 `heroB` nil（r2978）；官方词条类型/数量语义待对照（后续可考虑保证结果 ≥1 英雄 + 1 兵种）。
- **客户端预览/报错**：单合成预览 r2981 品质 ◆0%◆3%◆97%◆0%（与 (1,1) 权重吻合）但「属性名字 9.99~99.99 100%」+词条 10%/10%/10%；批量预览词条 2/1/0 词条=0%/40%/60%、属性范围 0.50~2.00 / 0.50%~2.00%（与配置 1000/8000/1000 不符，客户端）；`PopupBox_EquipageCameoSucc:132` Lua 报错不影响 4 卡展示；无词条产物显示空白属性行。
- **服务端/测试**：本轮无服务端代码改动（R180 `compose_stone` 已支持 repeated pairs/原子校验/`[552,3681]`）；`server/tests/test_protocol.py` +`Round179StoneTests.test_batch_compose_round181`（实抓批量/快速报文解码、4 对结果与 tid/rank/showId/desc、剩余 [6,9,11,12,13,14] 与落盘、`3686 080b1001`→3687+552/locked、锁定后批量整体拒 STONE_LOCKED）→ **233→234 OK**。
- **边界 ⚠️**：官方合成语义未完全还原（类型限制/tid-showId/词条并集与 propVal 取大/desc=ComposeResult0 自建；仅 ComposeResult0「蒙尘」；未做结果属性值按 rank 区间重随）；批量弹窗「筛选」/「词条数量优先」/「详情>」/`PopupBox_EquipageCameoPlans` 未实机；结果页「去镶嵌」仅回铁匠铺；3684 自动分解无 UI 入口（R180）；获取途径未做（注入）；词条→属性/战力/评分未验证。
- **证据/文档**：`analysis/r181_stone_evidence.md`、`r181_stone_live_log.txt`（15 行）、`r181_dump_mem.py`、图 923–936；清单 D16/本 §CS Round 181、README §152、update-record §177。
- **下一批**：D16 剩余（合成词条语义/结果规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 152. Round 181" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 177. Round 181" not in s:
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
    add16 = (
        "；**R181 符文石收尾 2（批量合成/快速合成/合成界面上锁实机 ✅；比较器词条限制、去镶嵌 ⚠️）**：合成界面「批量合成」→ `PopupBox_EquipageCameoBatch`（r2974/r2975：4 对配对+预览 属性范围 0.50~2.00/0.50%~2.00%、词条 2/1/0=0%/40%/60%、底部 (4/10)）→ 确认 r2976「将使用8枚符文石合成4枚符文石」→ 实抓 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`（4 对 `[(10,1),(4,5),(2,3),(7,8)]`）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])] stones_left=6` → 552+3681(165B, new=[11,12,13,14]) → 「合成成功」4 卡 r2977（弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ 列表刷新 r2979；快速合成（m_TogFast r2981✔）`3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ 新石 15（辉石·晖/英雄谋略 0.25）→ 结果页 r2982；合成界面「上锁」`3686 seq=73 body=4 080b1001`（{1:11,2:true}，字段序与背包页 `10010803` 不同）→ `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552（r2984/r2985）；结果页「去镶嵌」仅关闭合成界面回铁匠铺 r2983 ⚠️。关键限制 ⚠️：`PopupBox_EquipageCameoBatch` 比较器 `SortMatchTypeFirst`（r181mem chunk 452–495）要求每枚可合成石同时含英雄+兵种词条（缺兵种 `:483 troopA nil` r2971；缺英雄 `:481 heroB nil` r2973/r2978）否则列表空；统一「英雄谋略+剑士武力攻击」后 4 对正常；我方 R180 自建合成规则可产出 0/1 词条石（id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量重渲染再报 `heroB` nil（r2978）；客户端预览词条/属性范围与配置不符、`PopupBox_EquipageCameoSucc:132` Lua 报错不影响展示；服务端本轮无代码改动（R180 `compose_stone` 已支持多对），`test_protocol.py` +`test_batch_compose_round181` → **233→234 OK**；仍 ⚠️：官方合成词条类型/数量语义（含结果属性值按 rank 区间重随）、批量筛选/词条数量优先/详情/Plans、3684 自动分解入口、获取途径（注入）、词条→属性/战力/评分（234 测试；图 923–936）"
    )
    cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 181（D16 符文石收尾 2·批量合成/快速合成/合成界面上锁实机 ✅）**：`PopupBox_EquipageCameoBatch`（r181mem 44 chunks：_UpdatePanel 201–235、比较器 SortMatchTypeFirst 452–495、RefreshList 334–393、OnClickBatch 569–600、确认/奖励 553–610）；批量 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807` = 4 对 → consumed 8 → results 11–14（112021/2/11、112011/1/5、112011/1/6、112012/1/8）→ `[552, 3681(165B)]`；快速合成 `3680 seq=59 body=6 1204100d080c` → new 15（112011/1/7，英雄谋略 0.25）→ `[552, 3681(57B)]`；上锁 `3686 seq=73 body=4 080b1001` → `[3687, 552]`。r181mem/r181mem2 已含 `PopupBox_EquipageCameoBatch`（`analysis/r181_dump_mem.py`，pid 53406，基址 `0x44b8c000000`）。比较器限制：英雄+兵种词条缺一报 `heroB`/`troopA` nil（:481/:483），列表空；我方合成产物 0/1 词条会触发；预览数量/范围与配置不符（客户端）；`PopupBox_EquipageCameoSucc:132` 报错不影响展示。服务端无改动；`test_protocol.py` +`test_batch_compose_round181`（实抓批量/快速 body 解码、4 对结果/落盘、3686 字段序变体、锁定后批量 STONE_LOCKED）→ **233→234 OK**。实机 00:33–00:42（图 923–936）：r2970 列表 9 枚→r2971/r2972/r2973 批量空列表→r2974/r2975 4 对→r2976 确认→r2977 合成成功 4 卡→r2978 空（heroB nil）→r2979 列表刷新→r2981 快速合成✔→r2982 结果页→r2983 去镶嵌回铁匠铺→r2984/r2985 上锁。边界 ⚠️：官方词条语义/属性值重随未还原；批量筛选/词条数量优先/详情/Plans 未实机；去镶嵌仅回铁匠铺；3684 入口/获取途径/词条联动未做；详见 §CS Round 181"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 181（2026-12-30）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
