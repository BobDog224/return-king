# -*- coding: utf-8 -*-
"""Round 177 文档更新：D16 雕纹 Curve 收尾——修 Pan:78/Menu:442/453/prePoint 语义，主链路全实机（225 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 177（2026-12-29）**：**D16 雕纹 Curve 主链路实机 ✅——修 3 处根因：① `Pan_EquipageCarveItem:78 attr nil`（pointState 须写入地图全部节点供 SetNetData 初始化 self.attr）；② `Menu_EquipageCarve:442 itemCtrlData nil`/`:453`（`arm.attrGroup(6)` 4 行属性组供 InitCarveArrts 建属性行/curattrs）；③ `prePoint` 任一前置语义（客户端 lastActivePointId ∈ pre）；实机 map 9 完整链路：3649→[552,3650] pen 17/20 → 8 次 3653 激活（109022/031/041/051/061/071/081/091）→ pen 9/20、curveEnd=True → `PopupBox_EquipageCarveResult` 消耗 8/激活 9 节点/属性 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.57%、谋略防御+0.52%；右下属性行 +0.14/4%→+0.57/4% 累计；重启保持；全链路无 Lua 报错；仍 ⚠️：3698 免费继承/unlockedTimes、3651/3652 属性组切换、详情页 4 槽「未解锁」、二次开雕/次数上限（224→225 测试）**——"
    "协议：`StartCurve(3649){1:armId}` → `[552,3650 {2:mapId}]`；`CurvePoint(3653){1:armId,2:pointId}` → `3654 {1:success,2:curveEnd}`+552；552 `curveInfo(4)`+`attrGroup(6)` 均随 arm 下发；实抓 3698 `body=2 0801`（UnlockMilestoneCurveTimes）仅通用空回 3699。"
    "根因（r176mem 反汇编 menu/pan/exchange 脚本）：`InitListCarveItem` 遍历 pointState 调 `Pan:SetNetData/SetEndAttrData` 初始化 `self.attr`；`InitCarveArrts(equipData.attrGroup)` 建 `carveItemCtrl[attId]`/`curattrs[attId]`；`RefreshCarveMap` 的 `lastActivePointId`=最大 state==1 pointId，`OnClickCarveNode` 校验 `lastActivePointId ∈ point.prePoint`。"
    "服务端 `server/equip_curve.py`：`start_curve` 写全节点 pointState（state=0+预计算 effect）与 `arm.attrGroup` 4 行（attGroupId 1..4 → attId q*10000+101/102/201/301；品质4→40101/40102/40201/40301）；`_last_active()` + OR 前置校验 + `curveEnd` 后继判定；`curve_point` 激活置 state=1、totalEffect 仅汇总激活节点、缺失 attrGroup 兜底；实机（22:39–22:56，图 866–874，装备/材料为测试前置）：map 2 r2837 逐节点属性/终点 4 项 +0.190%；map 9 r2839 4 属性行 +0%→r2840 谋略防御 +0.14/4%→r2846 重启保持（4 节点/13 刀/0.19/0.19/0.19/0.14）→r2847 6 节点 0.38/0.19/0.19/0.33→22:51:57 `3653 10a3d4060801`（109091）`curveEnd=True`→3654 25B `…08011001`→r2849 结束弹窗（消耗 8、激活 9 节点、+0.57/+0.38/+0.57/+0.52%）；r2850 回详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 seq=73 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11、激活 8 节点）但 unlockedTimes 未变 ⚠️；收尾恢复 `_save_before_r173.json`→默认重启→主城 r2854。"
    "边界 ⚠️：3698 免费继承/`unlockedTimes` 未实现；3651/3652 属性组切换（PopupBox_EquipageCarveReplace 未取得脚本）未实现；详情页雕纹区 4 槽「未解锁」展示未验证；雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功（f7/失败概率未用）、attId/档位/品质→cost 行、prePoint OR 语义；英雄属性加成数值未联动验证；符文石 3678–3687、3607 ForgeArms 未做。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余（3651/3652 属性组切换、3698 免费继承/`unlockedTimes`、详情页雕纹区、二次开雕/次数上限）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 148. Round 177（2026-12-29）：D16 雕纹 Curve 收尾【主链路实机 ✅】——修 Pan:78 / Menu:442·453 / prePoint 语义；map9 全链路至终点+结束弹窗；属性行累计与重启保持（224→225 项测试）

- **目标**：R176 遗留的激活节点 `Pan_EquipageCarveItem.lua:78 attr nil`，以及本轮新暴露的 `Menu_EquipageCarve.lua:442 itemCtrlData nil`/`:453`；打通雕纹「进入→地图→节点激活→属性累计→终点→结束弹窗」。**结果：主链路完整实机 ✅（无 Lua 报错）；3698 免费继承 / 3651-3652 属性组切换等仍 ⚠️ 未闭环**。
- **根因（r176mem 反汇编 `Menu_EquipageCarve`/`Pan_EquipageCarveItem`/`PopupBox_EquipageCarveExchange`）**：
  1. `InitListCarveItem`（257–313）遍历 `currentCurve.pointState`，`CMPT_End`→`SetEndAttrData`、`CMPT_Common`→`SetNetData`（Pan 48–60 取 `point.effect[1]` 写 `self.attr`）；`RefreshCarveMap`（346–409）第一轮对 `state==1` 节点调 `SetStates(true)`（读 `self.attr.attId`）。→ **pointState 必须含地图全部节点条目**，否则未列入节点 `self.attr` 永远 nil。
  2. `InitUIWithParam`（164–222）调 `InitCarveArrts(equipData.attrGroup)`（317–342）：按 `attGroupId` 定位 `m_PanTemp1+attGroupId`、按 `attId` 建 `self.carveItemCtrl[attId]` 与 `carveResultData.curattrs[attId]`；`RefreshTotalEffect`（437–447）按 `totalEffect.attrs[].attId` 查 `carveItemCtrl` 写 `m_Bar.value=attVal/cfg.attrUpLimit`、`m_LabNum` "+{0}/{1}%"、`m_eff_succ_light`；点击回调 `AddAttrs`（450–466）读 `curattrs[attId]`。→ **缺 `arm.attrGroup(6)` 必报 442/453**。
  3. `RefreshCarveMap` 计算 `lastActivePointId`=最大 state==1 pointId；`OnClickCarveNode`（627–652）本地校验 `lastActivePointId ∈ point.prePoint`（否则 `EquipCarve_NodeCanNotActive` “只能选择与当前节点相连的下一列节点进行激活”，不发请求）→ 再校验 `penNum>0`（`EquipCarve_NoPenNumber`）→ 发 3653。→ **prePoint 为“任一前置”（多路径汇入），且不能回头/跳列**；旧服务端 `all(pre)` 让 109061 等误报 POINT_LOCKED（客户端通用错误弹窗 `protoId: 3653 errorCode: 1`）。
- **服务端改动（`server/equip_curve.py`）**：新增 `_ATTR_SLOTS`/`attr_group_for(quality)`/`_last_active(active, points)`；`start_curve`：pointState = 地图**全部节点**（`state=0` + 预计算 `effect`），同时写 `arm["attrGroup"]` 4 行（`{attGroupId:1..4, attId:q*10000+101/102/201/301}`，品质 4 → 40101/40102/40201/40301）；`curve_point`：前置校验 `last_active ∈ pre`（否则 POINT_LOCKED），激活置 `state=1` 并写 effect，`currentCurve.effect`/`totalEffect` 仅汇总 `state==1` 节点，`curveEnd` = 终点(kind=2) / 无“pre 含最后激活节点”的未激活后继 / 无刀；缺失 attrGroup 的旧档兜底补写；模块 docstring 同步。
- **实机（22:39–22:56，图 866–874；装备/材料为测试前置注入）**：
  - **阶段 A（全节点 pointState 修复）**：22:40:24 `3649 seq=33 0801` → mapId=2 `…1002`、pen 20/20；r2837 地图 2 **逐节点属性**（+0.14%/+0.19%）+ 终点预览 4 项 +0.190%，无 Pan:78；22:40:46 `3653 seq=40 body=6 10869d060801`（102022）→ `CurvePoint ok pen=19/20 active=[102022] totalAttrs=[{40101,0.0014}]` → 3654+552、r2838 点亮/100%/60%；但刷新报 `Menu_EquipageCarve.lua:442 itemCtrlData nil`/`:453`（attrGroup 缺失）。
  - **阶段 B（attrGroup + 全链路，map 9）**：22:45:17 `3649 seq=31 0801` → mapId=9 `…1009`、pen 17/20、cost {25034:100,25035:20}；r2839 右下 **4 行属性**（武力攻击/谋略攻击/武力防御/谋略防御 +0%）+ 节点图，无报错；22:45:38 `10ded3060801`（109022）→ ok pen 16/20 `[{40301,0.0014}]`、r2840 谋略防御 **+0.14/4%**；22:46:13 `10e7d3060801`（109031）→ 15/20；22:46:24 `10f1d3060801`（109041）→ 14/20；22:46:30 `10fbd3060801`（109051）→ 13/20；22:46:36 `1085d4060801`（109061，pre=[109051,109052]）被旧规则拒 POINT_LOCKED（r2843 弹窗）；22:47:42 试点分支 109023 被客户端本地校验拦截（无请求）。
  - **阶段 C（OR 语义修复 + 含终点）**：22:49:51 重启后重进雕纹 r2846：**重启保持**（4 节点/13 刀/属性 0.19/0.19/0.19/0.14）；22:51:23 `1085d4060801`（109061）→ ok pen 12/20（OR 生效）；22:51:30 `108fd4060801`（109071）→ 11/20、r2847 链 6 节点 属性 0.38/0.19/0.19/0.33；22:51:45 `1099d4060801`（109081）→ 10/20 end=False；22:51:57 `10a3d4060801`（109091 终点）→ **`CurvePoint ok pen=9/20 curveEnd=True`** → 3654 25B `…08011001` → r2849 **`PopupBox_EquipageCarveResult`**：雕纹结束 / 青石刻刀消耗 8 / 本次共激活 9 个节点 / 属性提升 武力攻击 +0.57%（+0.57/4%）、谋略攻击 +0.38%（+0.38/4%）、武力防御 +0.57%（+0.57/4%）、谋略防御 +0.52%（+0.52/4%）；存档 totalEffect `40101:0.0057/40102:0.0038/40201:0.0057/40301:0.0052` 一致。
  - **阶段 D（结束后续 ⚠️）**：22:52:13 点继续 → 关弹窗回装备详情 r2850（雕纹区 4 槽「未解锁」⚠️）；22:52:29 再点雕纹 → 弹窗变「免费继承」（“上赛季已经解锁1次雕纹，当前荣耀之路阶段12可免费继承到1次雕纹”，r2851）；22:53:21 点免费继承 → 实抓 `3698 seq=73 body=2 0801`（{1:equipId=1}）→ 服务端仅 generic-empty 3699（21B）→ r2852 客户端仍打开结果弹窗（消耗 11=20-9、激活 8 节点、属性同前）；`unlockedTimes` 仍 0，继承未闭环。
  - 收尾：恢复 `analysis/_save_before_r173.json` → 默认重启（22:55:37 重连）→ 关详情/装备/铁匠铺 → 主城 **r2854**；核对 15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / sp=1350 / poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6} / total=42 / hero_arms=[] / 无 talents / 无 211xxx、25031/25032/25034/25035、25036。
- **单测**：`Round176CurveTests` 断言同步（StartCurve 后 pointState 19 条含起点/111021/终点 111091 effect、attrGroup 4 行、552 field6 解码 (1,40101)(2,40102)(3,40201)(4,40301)、落盘；激活后 111021 state=1/totalEffect=激活 effect/552 19 条）；新增 `test_curve_chain_or_pre_and_curve_end_round177`（图 2：102021→102032 OR→102042→102051 OR→102061→102071 OR→102081→102091 终点；回头 102022 拒 POINT_LOCKED；pen 15→7、curveEnd 仅终点 True、totalEffect 累加、落盘/552 同步）→ **224→225 OK**。
- **边界 ⚠️**：未闭环：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（`PopupBox_EquipageCarveReplace` 未在 r176mem 取得）、详情页雕纹区 4 槽「未解锁」展示、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成数值联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功（f7/失败概率未用）、attId/档位/品质→cost 行、prePoint OR 语义、attrGroup 4 行固定映射；装备/材料为注入；符文石 3678–3687、3607 ForgeArms 未做。
- **证据/文档**：`analysis/r177_curve_evidence.md`、`r177_curve_live_log.txt`（43 行）、图 866–874；清单 D16/§CS Round 177、README §148、update-record §173。
- **下一批**：D16 剩余（3651/3652、3698/`unlockedTimes`、详情页雕纹区、二次开雕/次数上限）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 173. Round 177（2026-12-29）：D16 雕纹 Curve 收尾【主链路实机 ✅】——修 Pan:78 / Menu:442·453 / prePoint OR；map9 全链路至终点+结束弹窗；属性行累计/重启保持（225 项测试）

- 根因（r176mem 反汇编）：① pointState 须写全节点（InitListCarveItem 遍历 pointState 调 Pan SetNetData/SetEndAttrData 初始化 self.attr → 否则 Pan:78）；② `arm.attrGroup(6)` 4 行供 InitCarveArrts 建 `carveItemCtrl[attId]`/`curattrs[attId]` → 否则 Menu:442/453；③ `lastActivePointId`=最大 state==1 pointId，`OnClickCarveNode` 校验 `lastActivePointId ∈ prePoint` → prePoint 为任一前置（旧 all(pre) 误拒 109061 → POINT_LOCKED 弹窗）。
- 服务端 `server/equip_curve.py`：+`_ATTR_SLOTS`/`attr_group_for`/`_last_active`；`start_curve` 写全节点 pointState（state=0+effect）+ `attrGroup` 4 行；`curve_point` OR 前置校验、state=1、totalEffect 仅激活节点、curveEnd 按“最后激活节点的后继”/终点/无刀；缺失 attrGroup 兜底。
- 单测：`Round176CurveTests` 断言同步 + 新增 `test_curve_chain_or_pre_and_curve_end_round177`（图 2 全链 8 节点至终点 102091、OR 前置、回头拒绝、pen 15→7、totalEffect 累加、落盘/552）→ **224→225 OK**。
- 实机（22:39–22:56，图 866–874，注入装备/材料/测试档）：map 2 r2837 逐节点属性/终点 +0.190%；map 9 r2839 4 属性行 +0% → 22:45:38 `10ded3060801`（109022）→ +0.14/4%（r2840）→ 22:46:13/24/30 109031/109041/109051（pen 15/14/13）；22:46:36 109061 旧规则 POINT_LOCKED（r2843）；22:49:51 重启重进 r2846 状态保持（4 节点/13 刀/0.19/0.19/0.19/0.14）；22:51:23/30/45 `1085d4060801`/`108fd4060801`/`1099d4060801`（109061/109071/109081，pen 12/11/10，r2847 6 节点 0.38/0.19/0.19/0.33）；22:51:57 `10a3d4060801`（109091）→ `curveEnd=True` pen 9/20 → 3654 25B → r2849 结束弹窗（消耗 8/激活 9 节点/+0.57/+0.38/+0.57/+0.52%）；r2850 回详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11/8 节点）但 unlockedTimes 未变 ⚠️。
- 未闭环 ⚠️：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（PopupBox_EquipageCarveReplace 未取得）、详情页雕纹区「未解锁」、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attId/档位/成本行、prePoint OR、attrGroup 固定映射；符文石/3607 未做。
- 干净存档 `_save_before_r173.json` 恢复，默认重启（22:55:37 重连）主城 r2854；证据 `analysis/r177_curve_evidence.md`、`r177_curve_live_log.txt`（43 行）、图 866–874；文档 清单 D16/§CS Round 177、README §148、本 §173。
- 下一批：D16 剩余（3651/3652、3698、详情页、二次开雕/上限）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 177（2026-12-29）：D16 雕纹 Curve 收尾【主链路实机 ✅】——修 Pan:78 / Menu:442·453 / prePoint OR；map9 全链路终点+结束弹窗；属性累计/重启保持（225 项测试）

- **结论（主链路实机 ✅；其余 ⚠️ 未闭环）**：修掉 3 处根因后，雕纹「装备详情→PopupBox_EquipageCarveExchange→3649→[552,3650]→Menu_EquipageCarve 地图→逐节点 3653 激活→右下属性行累计→终点 curveEnd→PopupBox_EquipageCarveResult」**完整实机通过、全程无 Lua 报错**；map 9 实机 8 次激活（109022/031/041/051/061/071/081/091）pen 17→9/20，结束弹窗 消耗 8、激活 9 节点、属性提升 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.57%、谋略防御+0.52%，与存档 totalEffect 完全一致；重启后重进状态保持（r2846）。
- **根因/修复**（`server/equip_curve.py`）：
  1. `Pan_EquipageCarveItem.lua:78 attr nil`：`InitListCarveItem` 遍历 pointState 调 `SetNetData/SetEndAttrData` 初始化 `self.attr`（取 effect 首项）；→ `start_curve` 写地图**全部节点**到 pointState（state=0+预计算 effect），激活置 state=1，effect 汇总仅 state==1。
  2. `Menu_EquipageCarve.lua:442 itemCtrlData nil`/`:453`：`InitCarveArrts(equipData.attrGroup)` 建 `carveItemCtrl[attId]` 与 `carveResultData.curattrs[attId]`；`RefreshTotalEffect`/`AddAttrs` 按 attId 查表。→ `start_curve` 写 `arm.attrGroup(6)` 4 行 `{attGroupId:1..4, attId:q*10000+101/102/201/301}`（品质4→40101/40102/40201/40301），552 随 arm 下发；`curve_point` 兜底补写。
  3. `prePoint` 语义：`lastActivePointId`=最大 state==1 pointId；`OnClickCarveNode` 校验 `lastActivePointId ∈ prePoint`（文本“只能选择与当前节点相连的下一列节点进行激活”）；多前置=路径汇入“任一”。→ `_last_active()` + `if pre and last_active not in pre → POINT_LOCKED`；`curveEnd` 后继判定同规则。
- **服务端**：`equip_curve.py` +`_ATTR_SLOTS`/`attr_group_for`/`_last_active`，start_curve/curve_point 修改如上；`game_logic.py` 3649/3653 分支结构不变（仍 `[552,3650]`、`3654+552`）。
- **实机（22:39–22:56，图 866–874；装备/材料为测试前置注入）**：阶段 A：22:40:24 3649→map2 `…1002` pen 20/20，r2837 逐节点属性/终点 +0.190% 无 Pan:78；22:40:46 `3653 10869d060801`（102022）→ ok pen 19/20、r2838 点亮/100%/60%，但 Menu:442/453（attrGroup 缺失）。阶段 B：22:45:17 `3649 0801`→map9 `…1009` pen 17/20、r2839 4 行属性 +0%；22:45:38 `10ded3060801`（109022）→ pen 16/20、r2840 谋略防御 +0.14/4%；22:46:13/24/30 `10e7d3060801`/`10f1d3060801`/`10fbd3060801`（109031/041/051）→ pen 15/14/13；22:46:36 `1085d4060801`（109061）旧规则 POINT_LOCKED（r2843 弹窗）；试点 109023 被客户端本地校验拦截（无请求）。阶段 C：22:49:51 重启重进 r2846 状态保持（4 节点/13 刀/0.19/0.19/0.19/0.14）；22:51:23/30/45 `1085d4060801`/`108fd4060801`/`1099d4060801`（109061/071/081）→ pen 12/11/10、r2847 链 6 节点 属性 0.38/0.19/0.19/0.33；22:51:57 `10a3d4060801`（109091 终点）→ `CurvePoint ok pen=9/20 curveEnd=True` → 3654 25B `…08011001` → r2849 结束弹窗（消耗 8、激活 9 节点、+0.57/+0.38/+0.57/+0.52%）；存档 totalEffect `40101:0.0057/40102:0.0038/40201:0.0057/40301:0.0052`。阶段 D：r2850 回详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 seq=73 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11、激活 8 节点）但 unlockedTimes 未变 ⚠️。
- **单测**：`Round176CurveTests` 断言同步（全节点 pointState 19 条/attrGroup 4 行/552 解码/落盘/激活 totalEffect）＋新增 `test_curve_chain_or_pre_and_curve_end_round177`（图 2 全链 8 节点 OR 前置至终点 102091、回头拒绝 POINT_LOCKED、pen 15→7、curveEnd 仅终点、totalEffect 累加、落盘/552）→ **224→225 OK**。
- **边界 ⚠️**：未闭环：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（`PopupBox_EquipageCarveReplace` 未在 r176mem 取得）、详情页雕纹区 4 槽「未解锁」展示、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成数值联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功（f7/失败概率未用）、attId/档位/品质→cost 行、prePoint OR、attrGroup 4 行固定映射；装备/材料为注入；符文石 3678–3687、3607 ForgeArms 未做；收尾恢复 `_save_before_r173.json` → 默认重启（22:55:37 重连）→ 主城 r2854；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。**225 OK**。
- **证据/文档**：`analysis/r177_curve_evidence.md`、`r177_curve_live_log.txt`（43 行）、图 866–874；清单 D16/本 §CS Round 177、README §148、update-record §173。
- **下一批**：D16 剩余（3651/3652、3698/`unlockedTimes`、详情页雕纹区、二次开雕/上限）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 148. Round 177" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 173. Round 177" not in s:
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
        "；**R177 雕纹主链路实机 ✅**：修 3 根因（全节点 pointState 消 Pan:78；`attrGroup(6)` 4 行消 Menu:442/453；prePoint 任一前置）+ map9 8 次激活到终点（109091）curveEnd→结束弹窗 消耗 8/激活 9 节点/属性 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.57%、谋略防御+0.52%；右下属性行 +0.14/4% 累计、重启保持、无 Lua 报错；仍 ⚠️：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换、详情页 4 槽「未解锁」、二次开雕/次数上限（225 测试）"
    )
    cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 177（D16 雕纹 Curve 收尾·主链路实机 ✅）**：`server/equip_curve.py` 修 3 根因——① `start_curve` pointState 写地图全部节点（state=0+预计算 effect），供 `InitListCarveItem` 遍历调 `Pan:SetNetData/SetEndAttrData` 初始化 `self.attr`（消 `Pan_EquipageCarveItem:78 attr nil`）；② `start_curve` 写 `arm.attrGroup(6)` 4 行 `{attGroupId:1..4, attId:q*10000+101/102/201/301}`，供 `InitCarveArrts(equipData.attrGroup)` 建 `carveItemCtrl[attId]`/`curattrs[attId]`（消 `Menu_EquipageCarve:442 itemCtrlData nil`/`:453`）；③ `_last_active()` + `prePoint` 任一前置校验（客户端 `lastActivePointId`=最大 state==1 pointId，`OnClickCarveNode` 校验 `lastActivePointId ∈ pre`；旧 `all(pre)` 误拒 109061 → POINT_LOCKED 弹窗）与 `curveEnd` 后继判定；`curve_point` 激活置 state=1、`totalEffect` 仅汇总激活节点、缺失 attrGroup 兜底；实机（22:39–22:56，图 866–874；装备/材料为注入）：r2837 map2 逐节点属性/终点 +0.190% 无 Pan:78；r2839 map9 4 属性行 +0%；r2840 109022→谋略防御 +0.14/4%；r2846 重启保持（4 节点/13 刀/0.19/0.19/0.19/0.14）；r2847 6 节点 0.38/0.19/0.19/0.33；22:51:57 `3653 10a3d4060801`（109091）→ `CurvePoint ok pen=9/20 curveEnd=True` → 3654 25B `…08011001` → r2849 `PopupBox_EquipageCarveResult`（消耗 8、激活 9 节点、+0.57/+0.38/+0.57/+0.52%）；r2850 详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 seq=73 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11/激活 8 节点）但 unlockedTimes 未变 ⚠️；单测 `Round176CurveTests` 3 项 → 224→225 OK。"
        "未闭环 ⚠️：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（PopupBox_EquipageCarveReplace 未取得）、详情页雕纹区展示、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attId/档位/成本行、prePoint OR、attrGroup 固定映射；符文石 3678–3687、3607 ForgeArms 未做；详见 §CS Round 177"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 177（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
