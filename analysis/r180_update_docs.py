# -*- coding: utf-8 -*-
"""Round 180 文档更新：D16 符文石收尾——3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 仅协议+单测 ⚠️（233 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 180（2026-12-30）**：**D16 符文石收尾【3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 自动分解仅协议+单测 ⚠️】——① 背包→符文石页 `Menu_Package_Cameo`（r2920：4 枚注入石/词条/锁按钮/批量分解）→ `PopupBox_EquipageCameoResolve`（筛选「稀有符文石以下」/全部放入/获得材料 铜币/分解）；实抓 `3682 seq=65 body=4 0a020201`（packed stoneIds=[2,1]）；实现后 `3682 seq=25` → `DecomposeStone ok stoneIds=[1,2] num=2000 coin_key=2 coin_added=2000 stones_left=2` → 3683（`08d00f`=2000）+552，存档 coins2 376425→378425、stones=[3,4]，重进 r2934 列表 2/300；锁石不入列：`3682 seq=26 body=3 0a0104` → num=1000（r2960 仅砂金石·月/铜币 1000）→ 重进 r2963 1/300。② `3686`：实抓 `seq=57 body=4 10010802`；实现后 `seq=61 10010803` → `ChangeStoneLockState ok stoneId=3 locked=True` → 3687+552（r2935 锁形+批量分解置灰）；`seq=68 10000803` 解锁；新石 `seq=81 10010808` → 重启后 r2959 锁形保持。③ 合成：铁匠铺「符文石合成」（r2939）→ `Menu_EquipageCameoSynthesis`（r2940；列表仅 rank≥1；2 槽+结果「?」；r2947 预览品质 3%/97%、词条）；实抓 `3680 seq=34 body=6 120408031006`；实现后 `3680 seq=26` → `ComposeStone ok consumed=[3,6] results=[(8,112011,showId=7,rank=1,[英雄谋略0.25])] stones_left=2` → 552 先 + 3681 `resItems{1:newStoneId=8, 2:desc=Equipment_Stone_ComposeResult0}` → r2951 结果页（新石辉石·晖/状态「蒙尘」/基础属性 英雄谋略 0.25/去镶嵌/继续合成）、r2952 列表仅新石、r2957 背包 2/300。④ `3684` 仅协议+单测 ⚠️（已加载 Lua 脚本无 UI 调用，仅 C# 协议名 + 红点键 `MCR_AutoDecomposeStone`）。"
    "协议：`DecomposeStone_C2S{1:repeated stoneId(packed)}→S2C{1:num}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`；`ComposeStone_C2S{2:repeated {1:stoneId1,2:stoneId2}}→S2C{3:repeated {1:newStoneId,2:desc}}`；3681 须晚于含新石的 552（客户端回调按 newStoneId 取新石）。"
    "服务端：`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/compose_stone/_parse_compose_items/_show_ids_of_rank/_weighted`；`game_logic.py` +3680/3682/3684/3686 分支（`[552,3681]` / `[3683,552]` / `[3685,552]` / `[3687,552]`）；`test_protocol.py` +`test_decompose_lock_auto_round180`/`test_compose_stone_round180` → **232→233 OK**；`analysis/r180_dump_mem2.py` 用新 arena 基址 `0x31362000000` 转储 r180mem/r180mem2 反汇编 `Menu_EquipageCameoSynthesis`（合成回调）与 `PopupBox_EquipageCameoResolve`。"
    "实机（23:54–00:28，r2913–r2963；图 899–921；测试档 `_save_r179_stone_test.json` 及补入 1 枚辉石）。"
    "边界 ⚠️：3684 自动分解无实机 UI 入口（仅协议+单测）；合成规则自建（结果 rank/词条数按官方 `ArmsStoneComposeConfData`/`ArmsStoneEntriesComposeConfData` 权重；同类型/rank≥1/未锁/未镶；tid=112000+rank*10+(type+1)；showId 取该 rank 首组 4 个；词条取两石 properties 并集、propVal 取大；desc 固定 ComposeResult0=「蒙尘」），其余结果状态 传承/衍变/粹炼/点石成金 未实现；客户端预览异常（r2947 词条显示 10%/10%/10%、属性名字 9.99~99.99、RefreshRight L561 Lua 报错）与分解弹窗不自动刷新（r2926/r2961，重进正确）属客户端；批量合成 `PopupBox_EquipageCameoBatch`、快速合成、合成界面上锁、结果页去镶嵌未实机；获取途径未做（注入）；词条→属性/战力/评分未验证。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余收尾（3684 入口/自动分解触发、合成其余状态/批量/快速合成、词条联动、获取途径）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 151. Round 180（2026-12-30）：D16 符文石收尾【3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 仅协议+单测 ⚠️】——背包符文石页 + 分解弹窗 + 合成界面 + 锁定/解锁（232→233 项测试）

- **目标**：D16 符文石收尾：3682/3683 分解、3684/3685 自动分解、3686/3687 锁定、3680/3681 合成；背包 `Menu_Package_Cameo` 与铁匠铺 `Menu_EquipageCameoSynthesis` 实机。**结果：分解/锁定/合成三条链路实机 ✅；3684 自动分解仅协议+单测 ⚠️（无 UI 入口）；233 测试通过**。
- **配置/规则**：`StoneDecomposeConfData` rank→铜币 1000/2000/5000/10000（coins["2"]）；`ArmsStoneComposeConfData` 7 行按输入两石 rank 排序对 (f3,f4) 给结果 rank 权重（(1,1) 0/9700/300/0，实机 r2947 预览 ◆3%/◆97% 吻合）；`ArmsStoneEntriesComposeConfData` 9 行给词条数权重（本轮取 f5/f6/f7 = P(0/1/2 词条)）；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金（合成结果状态文本）。自建 ⚠️：同类型/rank≥1/未锁/未镶才可合成；结果 tid=112000+rank*10+(type+1)、showId 取该 rank 首组 4 个；词条取两石 properties 并集、propVal 取大；desc=ComposeResult0。
- **协议**：`DecomposeStone_C2S{1:repeated stoneId(packed)}→S2C{1:num}`（实抓 `3682 seq=65/25 body=4 0a020201`→[2,1]；`seq=26 body=3 0a0104`→[4]；3683 num 2000→`08d00f`、1000→`08e807`）；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`（实抓 `10010802`/`10010803`/`10000803`/`10010808`）；`ComposeStone_C2S{2:[{1:stoneId1,2:stoneId2}]}→S2C{3:[{1:newStoneId,2:desc}]}`（实抓 `3680 seq=34/26 body=6 120408031006`={1:3,2:6}；3681 体 `1a22 0808 121e Equipment_Stone_ComposeResult0`）。r180mem 反汇编 `Menu_EquipageCameoSynthesis` chunk 918–948/640–689：3681 回调 `resItems[1].newStoneId`→`GetUserStoneDataById` 取新石渲染结果页，`desc` 作状态文本 key → **回包顺序 `[552, 3681]`**。
- **服务端改动**：`server/equip_stone.py` 新增 `_varints_from_field`、`decompose_stone`、`change_lock_state`、`set_auto_decompose`、`_show_ids_of_rank`、`_parse_compose_items`、`_weighted`、`compose_stone`；`server/game_logic.py` 新增 3680（失败 3681 errorCode=1；成功 `[552,3681]`，日志 `ComposeStone ok …`）、3682（失败 3683{1:0}；成功 `[3683,552]`，日志 `DecomposeStone ok …`）、3684（`[3685 空,552]`）、3686（失败 3687 errorCode=1；成功 `[3687 空,552]`）分支；`server/tests/test_protocol.py` 新增两测试；`analysis/r180_dump_mem2.py`/`r180_dump_mem3.py`（定位新 arena 基址成功转储）。
- **实机（23:54–00:28，r2913–r2963；图 899–921）**：
  - 背包符文石页（r2920 4/300：4 枚注入石+词条；筛选/批量分解/锁按钮/分享）。
  - 锁定：r2921 首次抓 `3686 seq=57 10010802`；实现后 r2935 `3686 seq=61 10010803`→`ChangeStoneLockState ok stoneId=3 locked=True`→3687+552（锁形+批量分解置灰）；`3686 seq=68 10000803`→locked=False；新石 `3686 seq=81 10010808`→locked=True，重启重登 r2959 锁形保持。
  - 分解：r2922 `PopupBox_EquipageCameoResolve`（筛选「稀有符文石以下」/全部放入/获得材料 铜币 2000 r2923/分解）；`3682 seq=25 0a020201`→`DecomposeStone ok stoneIds=[1,2] num=2000 coin_key=2 coin_added=2000 stones_left=2`→3683+552；存档 coins2 376425→378425、stones=[3,4]；重进 r2934 **2/300**（r2926 弹窗未自动刷新）；r2959 后「全部放入」只选未锁砂金石·月（铜币 1000 r2960，锁定辉石·晖被排除）→`3682 seq=26 0a0104`→num=1000→3683+552；重进 r2963 **1/300**（仅锁定辉石·晖）。
  - 合成：铁匠铺「符文石合成」（r2939）→`Menu_EquipageCameoSynthesis`（r2940；列表仅 rank≥1）；r2943 2 枚辉石（辉石·旭/辉石·曦）；添加×2→r2947 预览（品质 ◆0%/◆3%/◆97%/◆0%；属性 英雄谋略/英雄武力 随机）；`3680 seq=34 120408031006`（当时 generic-empty 3681→r2948 占位结果页）；实现后 `3680 seq=26 120408031006`→`ComposeStone ok consumed=[3,6] results=[(8,112011,7,1,[英雄谋略0.25])] stones_left=2`→552+3681→**r2951 结果页**（新石辉石·晖/状态「蒙尘」/基础属性 英雄谋略 0.25/去镶嵌/继续合成）；r2952 列表仅新石；r2957 背包 2/300。
- **单测**（`Round179StoneTests` +2 → **232→233 OK**）：`test_decompose_lock_auto_round180`（3686 锁/解锁/552 field7、锁石分解 STONE_LOCKED、镶后分解 STONE_MOUNTED、3682 num=3000/铜币/落盘、3684 true/false 与 autoDecompose field2）；`test_compose_stone_round180`（确定性 rng 直接调 `compose_stone` 验证 rank/词条/并集/showId/tid/desc/newId/consumed；`send(3680)` 回 `[552,3681]`、3681 解出 newStoneId=9+desc；失败 STONE_LOCKED/STONE_TYPE_MISMATCH/BAD_STONE/STONE_NOT_FOUND/STONE_RANK_TOO_LOW/空体/STONE_MOUNTED；多对批量原子拒绝与两对成功 resItems 14,15）。
- **边界 ⚠️**：① 3684 自动分解无实机 UI 入口（r180mem 全量脚本未见调用，仅 C# `Req_SetAutoDecomposeStone_A2S` + 红点键 `MCR_AutoDecomposeStone`），自动分解触发未做；② 合成仅下发 ComposeResult0「蒙尘」，传承/衍变/粹炼/点石成金 未实现；合成/分解/锁定服务端规则自建；③ 客户端预览 r2947 词条概率显示 10%/10%/10%（配置 1000/8000/1000）+「属性名字 9.99~99.99」+ `RefreshRight` L561 Lua 报错（不影响合成）；分解弹窗 3683+552 后不自动移除条目（r2926/r2961，重进正确）；④ 批量合成 `PopupBox_EquipageCameoBatch`、快速合成、合成界面上锁、结果页去镶嵌、分享未实机；⑤ 获取途径未做 → 符石为测试档注入；词条→属性/战力/评分未验证。
- **证据/文档**：`analysis/r180_stone_evidence.md`、`r180_stone_live_log.txt`（37 行，23:54:31–00:27:33）、`r180_dump_mem2.py`/`r180_dump_mem3.py`、图 899–921；清单 D16/§CS Round 180、README §151、update-record §176。
- **下一批**：D16 剩余收尾（3684 入口/自动分解触发、合成其余状态/批量/快速合成、词条联动、获取途径）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 176. Round 180（2026-12-30）：D16 符文石收尾【3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 仅协议+单测 ⚠️】——背包符文石页/分解弹窗/合成界面（233 项测试）

- 配置/规则：`StoneDecomposeConfData`（0→1000/1→2000/2→5000/3→10000 铜币=coins["2"]）；`ArmsStoneComposeConfData` 7 行按 (rank1,rank2) 给结果 rank 权重（(1,1)=0/9700/300/0，实机预览 3%/97%）；`ArmsStoneEntriesComposeConfData` 9 行词条数权重（f5/f6/f7=P(0/1/2 词条)）；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金。自建 ⚠️：同类型/rank≥1/未锁/未镶；tid=112000+rank*10+(type+1)；showId 取该 rank 首组 4 个；词条取两石 properties 并集、propVal 取大；desc=ComposeResult0；多对批量原子校验。
- 协议：`DecomposeStone 3682{1:packed stoneIds}→3683{1:num}`（实抓 `0a020201`=[2,1]、`0a0104`=[4]）；`ChangeStoneLockState 3686{1:stoneId,2:state}→3687{}`（实抓 `10010802/10010803/10000803/10010808`）；`ComposeStone 3680{2:[{1:stoneId1,2:stoneId2}]}→3681{3:[{1:newStoneId,2:desc}]}`（实抓 `120408031006`）；`SetAutoDecomposeStone 3684/3685` 未实机 ⚠️。
- 客户端依据：r180mem/r180mem2 转储（新 arena 基址 `0x31362000000`，`analysis/r180_dump_mem2.py`/`r180_dump_mem3.py`）反汇编 `Menu_EquipageCameoSynthesis`（chunk 918–948 合成请求/回调、640–689 结果页）与 `PopupBox_EquipageCameoResolve`（chunk 223–233 分解请求等）→ 3681 回调按 newStoneId 取新石、desc 为状态文本 key，故回包 `[552, 3681]`。
- 服务端：`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/_show_ids_of_rank/_parse_compose_items/_weighted/compose_stone`；`server/game_logic.py` +3680/3682/3684/3686 分支；`server/tests/test_protocol.py` +2 测试 → **232→233 OK**。
- 实机（23:54–00:28，r2913–r2963，图 899–921）：r2920 背包符文石页 4/300→r2921 首次锁定抓包→r2922/r2923 分解弹窗+全部放入（铜币 2000）→r2934 重进 2/300→r2935 锁形（3686→3687+552）→r2936 解锁→r2939/r2940 铁匠铺「符文石合成」→r2943 2 枚辉石→r2947 预览→r2948 占位结果页→r2951 结果页（辉石·晖/「蒙尘」/英雄谋略 0.25）→r2952 列表仅新石→r2957 背包 2/300→r2959 重启后锁形保持→r2960 排除锁定仅 1000→r2963 **1/300**。
- 未闭环 ⚠️：3684 自动分解无实机 UI 入口/触发未做；合成仅 ComposeResult0「蒙尘」；批量合成 `PopupBox_EquipageCameoBatch`/快速合成/合成界面上锁/结果页去镶嵌/分享未实机；客户端预览 r2947 词条 10%/10%/10% 与属性名字 9.99~99.99 + RefreshRight L561 报错、分解弹窗不自动刷新（重进正确）；获取途径未做（注入）；词条→属性/战力/评分未验证。
- 干净存档恢复（`_save_before_r173.json`）+ 默认重启 + 干净主城终图；证据 `analysis/r180_stone_evidence.md`、`r180_stone_live_log.txt`、图 899–921；文档 清单 D16/§CS Round 180、README §151、本 §176。
- 下一批：D16 剩余收尾（3684 入口/自动分解触发、合成其余状态/批量/快速合成、词条联动、获取途径）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 180（2026-12-30）：D16 符文石收尾【3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 仅协议+单测 ⚠️】——背包符文石页 + 分解弹窗 + 合成界面（233 项测试）

- **结论（分解/锁定/合成实机 ✅；3684 自动分解等 ⚠️ 未闭环）**：背包符文石页 `Menu_Package_Cameo`（r2920）→ `PopupBox_EquipageCameoResolve` 分解（r2922/r2923）→ `3682` 实机；`3686` 锁定/解锁实机（锁形/批量分解置灰/重启保持 r2959）；铁匠铺「符文石合成」`Menu_EquipageCameoSynthesis`（r2939/r2940）→ `3680` → 结果页 r2951 + 列表刷新 r2952/r2957。
- **配置/规则**（`server/arms_stone.json`，APK 解密）：`StoneDecomposeConfData` rank→铜币 1000/2000/5000/10000（`coins["2"]`）；`ArmsStoneComposeConfData` 7 行 (rank1,rank2)→结果 rank 权重（(0,0) 9500/500、(0,1) 7000/3000、(0,2) 4000/4000/2000、(1,1) 0/9700/300、(1,2) 0/5000/5000、(2,2) 0/0/9700/300、(3,3) →3；实机 r2947 预览 ◆3%/◆97%）；`ArmsStoneEntriesComposeConfData` 9 行 (rank1,rank2)→词条数权重 f5/f6/f7=P(0/1/2 词条)；`ArmsStoneShowConfData` 按 f2=rank 分组（rank1 showId 5–8 辉石·旭/曦/晖/炽）；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金。自建 ⚠️：同类型、rank≥1、未锁/未镶；结果 tid=112000+rank*10+(type+1)（rank3→112031）、showId 取该 rank 首组 4 个、词条从两石 properties 并集随机取 k 个（propVal 取大）、productScore=100+100*rank、desc 固定 `Equipment_Stone_ComposeResult0`；一次多对批量原子校验；分解/锁定/自动分解错误码与优先级自建。
- **协议**：`DecomposeStone_C2S{1:repeated int64 stoneId(packed)}→S2C{1:int64 num}`；`ChangeStoneLockState_C2S{1:stoneId,2:bool state}→S2C{}`；`SetAutoDecomposeStone_C2S{1:bool autoDecompose}→S2C{}`；`ComposeStone_C2S{2:repeated ComposeStoneItem{1:stoneId1,2:stoneId2}}→S2C{3:repeated ComposeStoneResItem{1:newStoneId,2:desc}}`。实抓：`3682 seq=65/25 body=4 0a020201`、`3682 seq=26 body=3 0a0104`；`3686 seq=57 10010802`、`seq=61 10010803`、`seq=68 10000803`、`seq=81 10010808`；`3680 seq=34/26 body=6 120408031006`；实现后 3683 体 `08d00f`=2000/`08e807`=1000；3681 体 `1a220808121e`+`Equipment_Stone_ComposeResult0`；响应组合 `[3683,552]`/`[3687,552]`/`[3685,552]`/`[552,3681]`。
- **服务端**：`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/_show_ids_of_rank/_parse_compose_items/_weighted/compose_stone`；`server/game_logic.py` +3680/3682/3684/3686 分支（日志 `ComposeStone ok …`/`DecomposeStone ok …`/`ChangeStoneLockState ok …`/`SetAutoDecomposeStone ok …`）；`server/tests/test_protocol.py` +`test_decompose_lock_auto_round180`/`test_compose_stone_round180`。
- **实机（23:54–00:28，图 899–921；测试档 `_save_r179_stone_test.json` 补 1 枚辉石）**：r2920 符文石 4/300→r2921 锁形→r2922 分解弹窗→r2923 全部放入 铜币 2000→r2926 分解后弹窗未刷新→r2934 重进 2/300→r2935 锁形（3687+552）→r2936 解锁→r2939 铁匠铺「符文石合成」→r2940 合成界面→r2943 2 枚辉石→r2946/r2947 添加+预览→r2948 占位结果页（generic-empty 3681）→r2951 结果页（新石辉石·晖/「蒙尘」/英雄谋略 0.25）→r2952 列表仅新石→r2957 背包 2/300→r2959 重启后锁形保持→r2960 全部放入仅未锁（铜币 1000）→r2961 弹窗未刷新→r2963 **1/300**（仅锁定辉石·晖）。
- **单测**（`Round179StoneTests` +2 → **232→233 OK**）：3686 锁/解锁/552 field7、锁石分解 STONE_LOCKED、已镶分解 STONE_MOUNTED、`3682 0a020201`→num=3000/铜币/落盘、3684 true/false 与 autoDecompose field2；合成确定性 rng（rank/词条/并集/showId/tid/desc/newId/consumed）、`send(3680)`→`[552,3681]` 解出 newStoneId=9+desc、失败 STONE_LOCKED/STONE_TYPE_MISMATCH/BAD_STONE/STONE_NOT_FOUND/STONE_RANK_TOO_LOW/空体/STONE_MOUNTED、多对批量原子拒绝与两对成功（resItems 14,15）。
- **边界 ⚠️**：① 3684 自动分解仅协议+单测，无实机 UI 入口（r180mem 全量脚本未见 `SetAutoDecomposeStone` 调用，仅 C# 名 + 红点键 `MCR_AutoDecomposeStone`），自动分解触发未做；② 合成仅 ComposeResult0「蒙尘」，传承/衍变/粹炼/点石成金 未实现；③ 客户端现象（非服务端）：r2947 预览词条显示 10%/10%/10%（配置 (1,1)=1000/8000/1000）+「属性名字 9.99~99.99」+ `RefreshRight` L561 Lua 报错（不影响合成）；分解弹窗 3683+552 后不自动移除条目（r2926/r2961，重进/重启正确 r2934/r2963）；④ 批量合成 `PopupBox_EquipageCameoBatch`、快速合成 `m_FastFlag`、合成界面「上锁」`m_BtnLock`、结果页「去镶嵌」、分享 `Menu_Share` 未实机；⑤ 获取途径未做 → 符石为测试档注入；词条→属性/战力/评分/拍卖未验证。
- **证据/文档**：`analysis/r180_stone_evidence.md`、`r180_stone_live_log.txt`（37 行）、`r180_dump_mem2.py`/`r180_dump_mem3.py`、图 899–921；清单 D16/本 §CS Round 180、README §151、update-record §176。
- **下一批**：D16 剩余收尾（3684 入口/自动分解触发、合成其余状态/批量/快速合成、词条联动、获取途径）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 151. Round 180" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 176. Round 180" not in s:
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
        "；**R180 符文石收尾（分解/锁定/合成实机 ✅；3684 ⚠️）**：背包→符文石页 `Menu_Package_Cameo`（r2920 4 枚注入石+词条/锁按钮/批量分解）→ `PopupBox_EquipageCameoResolve` 分解（r2922/r2923 筛选「稀有符文石以下」/全部放入 铜币 2000/分解）；实抓 `3682 seq=65 body=4 0a020201`（packed [2,1]）；实现后 `3682 seq=25`→`DecomposeStone ok stoneIds=[1,2] num=2000 coin_added=2000 stones_left=2`→3683+552（coins2 376425→378425、stones=[3,4]；重进 r2934 2/300）；锁石排除：`3682 seq=26 body=3 0a0104`→num=1000（r2960 仅砂金石·月）→重进 r2963 1/300；`3686` 锁定/解锁：实抓 `10010802`/`10010803`/`10000803`/`10010808`→`ChangeStoneLockState ok stoneId=3/8 locked=True/False`→3687+552（r2935 锁形+批量分解置灰；重启 r2959 锁形保持）；合成：铁匠铺「符文石合成」`Menu_EquipageCameoSynthesis`（r2939/r2940；列表仅 rank≥1；r2947 预览品质 3%/97%、词条）→实抓 `3680 seq=34/26 body=6 120408031006`；实现后 `ComposeStone ok consumed=[3,6] results=[(8,112011,showId=7,rank=1,[英雄谋略0.25])]`→552 先+3681 `resItems{newStoneId=8,desc=Equipment_Stone_ComposeResult0}`→r2951 结果页（新石辉石·晖/「蒙尘」/基础属性 英雄谋略 0.25/去镶嵌/继续合成）、r2952 列表仅新石、r2957 背包 2/300；仍 ⚠️：3684 自动分解仅协议+单测（无 UI 入口/触发未做）、合成仅 ComposeResult0（传承/衍变/粹炼/点石成金 未实现）、合成/分解/锁定服务端规则自建、客户端预览词条 10%/10%/10%+RefreshRight L561 报错与分解弹窗不自动刷新（重进正确）、批量合成/快速合成/合成界面上锁/结果页去镶嵌/分享未实机、获取途径（注入）与词条→属性/战力/评分未做（233 测试；图 899–921）"
    )
    cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 180（D16 符文石收尾·分解/锁定/合成实机 ✅）**：`DecomposeStone_C2S{1:packed stoneIds}→S2C{1:num}`（实抓 `0a020201`=[2,1]、`0a0104`=[4]；3683 体 `08d00f`=2000/`08e807`=1000）；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`（实抓 `10010802/10010803/10000803/10010808`）；`ComposeStone_C2S{2:[{1:stoneId1,2:stoneId2}]}→S2C{3:[{1:newStoneId,2:desc}]}`（实抓 `120408031006`；3681 体 `1a220808121e`+`Equipment_Stone_ComposeResult0`）；`SetAutoDecomposeStone 3684/3685` 已实现未实机 ⚠️。r180mem/r180mem2（新 arena 基址 `0x31362000000`；`analysis/r180_dump_mem2.py`/`r180_dump_mem3.py`）反汇编 `Menu_EquipageCameoSynthesis` chunk 918–948/640–689 得 3681 回调按 newStoneId 取新石、desc 为状态文本 key → 回包顺序 `[552,3681]`；`PopupBox_EquipageCameoResolve` 26 chunks。配置：`StoneDecomposeConfData` rank→铜币 1000/2000/5000/10000（coins[\"2\"]）；`ArmsStoneComposeConfData` 7 行 (rank1,rank2)→结果 rank 权重（(1,1)=0/9700/300/0，实机预览 ◆3%/◆97%）；`ArmsStoneEntriesComposeConfData` 9 行词条权重 f5/f6/f7=P(0/1/2 词条)；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金。自建 ⚠️：同类型/rank≥1/未锁/未镶；tid=112000+rank*10+(type+1)；showId 取该 rank 首组 4 个；词条取两石 properties 并集、propVal 取大；desc=ComposeResult0；多对批量原子校验。`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/_show_ids_of_rank/_parse_compose_items/_weighted/compose_stone`；`game_logic.py` +3680/3682/3684/3686 分支；`test_protocol.py` +`test_decompose_lock_auto_round180`/`test_compose_stone_round180` → **232→233 OK**。实机 23:54–00:28（图 899–921）：r2920 背包符文石 4/300→r2921 锁定→r2922/r2923 分解弹窗（铜币 2000）→r2926 未刷新→r2934 2/300→r2935 锁形→r2936 解锁→r2939/r2940 铁匠铺「符文石合成」→r2943 2 枚辉石→r2947 预览→r2948 占位结果页→r2951 结果页（辉石·晖/「蒙尘」/英雄谋略 0.25）→r2952 列表仅新石→r2957 背包 2/300→r2959 重启后锁形保持→r2960 排除锁定（铜币 1000）→r2961 未刷新→r2963 **1/300**。边界 ⚠️：3684 自动分解仅协议+单测（无 UI 入口/触发未做）；合成仅 ComposeResult0；客户端预览 r2947 词条 10%/10%/10%+「属性名字 9.99~99.99」+`RefreshRight` L561 报错、分解弹窗不自动刷新（重进正确）；批量合成 `PopupBox_EquipageCameoBatch`/快速合成/合成界面上锁/结果页去镶嵌/分享未实机；获取途径未做（注入）；词条→属性/战力/评分未验证；详见 §CS Round 180"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 180（2026-12-30）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
