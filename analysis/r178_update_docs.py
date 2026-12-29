# -*- coding: utf-8 -*-
"""Round 178 文档更新：D16 雕纹续——3698 免费继承、二次/三次开雕、消耗行区间修正、totalEffect 跨次累计、结束时清空 currentCurve（228 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 178（2026-12-29）**：**D16 雕纹次数循环实机 ✅——① `UnlockMilestoneCurveTimes(3698){1:armsId}`→3699（空）+552：免费继承 `unlockedTimes 0→1→2`（弹窗“已解锁1次/2次…可免费继承到1/2次”；阶段 12=Clamp(MilestoneNtf 14,1,#MilestoneOpenTimeConf 12)，carveMaxTimes=99；自建 ⚠️）；继承后弹窗变正常「当前雕纹次数：1 / 熔火石100+乌金陨铁20 / 进入雕纹」；② 二次/三次开雕：`3649→[552,3650]`，`curveTimes=1→cost 100+20`（map11 pen 20/20）、`curveTimes=2→cost 200+40`（pen 17/20）；消耗行改按客户端 `minTimes<=curveTimes<=maxTimes` 首次命中（旧 `step==curveTimes` 会多收 100/20）；③ `totalEffect` 跨次累计（`currentCurve.baseAttrs`+本图，实机第三次开雕 武力防御 +0.85/4%）；④ `curveEnd` 清空 `currentCurve`（mapId=0，保留 totalEffect/attrGroup/curveTimes/unlockedTimes/totalCurveCosts）：二次雕纹 map11 全链 111021→…→111091 `pen=12/20 curveEnd=True`→结束弹窗 消耗 8/激活 9 节点/属性 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.71%、谋略防御+0.38%；⑤ 离开未结束雕纹确认→结果弹窗（消耗1/激活2节点/+0.14%）；详情雕纹区 3 已解锁槽+1 槽「未解锁」（cfg.idx 1..4：攻击/武力防御/谋略防御/生命；生命无数据；重进详情刷新）；仍 ⚠️：`ChooseCurveProperty(3651/3652)` 属性组切换未实机/未实现（入口 `m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位，点击均命中 m_BtnCarve→Exchange）、属性上限 4%/满值 10% 未实现、英雄属性联动未验证（225→228 测试）**——"
    "协议：`UnlockMilestoneCurveTimes_C2S{armsId}`→S2C 空；`ChooseCurveProperty_C2S{armId,propId,subsId}`→S2C 空（`analysis/net_pb_hot/pb/cs_hero_arms.pb`）；实抓 3698 `body=2 0801`。"
    "客户端（r176mem 反汇编）：`PopupBox_EquipageCarveExchange.InitUI` 用 `carveTime=curveTimes`、`unlockedTimes`、`carveMaxTimes`（里程碑锁表+`mgr.playerBaseInfo.milestoneId`）、`min(carveTime,carveMaxTimes)`；`OnClickBtnChange` 要求 `currentCurve.mapId==0`。"
    "服务端：`server/equip_curve.py` +`curve_player_stage/carve_max_times/unlock_milestone_curve_times`；`_cost_items_for` 区间选行；`start_curve` 存 `baseAttrs`；`curve_point` 累加 totalEffect、结束时清 currentCurve；`server/game_logic.py` +3698 分支（`[3699,552]`）；单测 `Round176CurveTests` 3→6 项，225→228 OK。"
    "实机（22:58–23:17，r2855–r2880，图 875–886，测试档注入）：r2855 详情 3 槽+未解锁；r2856 免费继承；23:06:53 `3698 seq=31 0801`→`ok unlockedTimes=1/1 curveTimes=1 maxTimes=99`→r2860 结果弹窗（0/0 节点+属性 0.57/0.38/0.57/0.52）；r2861 正常弹窗 100+20；23:08:49 `3649 seq=24 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863；map11 链 111021/031/041/051/061/071/081/091（pen 19→12）→23:12:53 `10f3e3060801` `curveEnd=True`→r2867 结束弹窗 消耗 8/激活 9 节点/+0.57/+0.38/+0.71/+0.38%；23:13:35 `3698 seq=53 0801`→`unlockedTimes=2/2 curveTimes=2`（r2868 文案“已解锁2次…继承到2次”）；r2871 弹窗 当前次数2/200+40；23:14:18 `3649 seq=64 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→`totalAttrs 40201:0.0085`→r2873 武力防御 +0.85/4%；返回→r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2876 旧值→r2877 重进详情刷新 0.85/0.38；恢复 `_save_before_r173.json`→默认重启→主城 r2880。"
    "边界 ⚠️：3698 语义自建（unlockedTimes+=1，上限 min(curveTimes,carveMaxTimes)=99）；结束时清空 currentCurve 为推断自建；3651/3652 属性组切换未实机未实现；属性上限 4%/满值 10% 未实现（累计可超 4% 未验证）；详情 4 槽第 4 槽（生命）未解锁、详情不随 552 自动刷新（重进刷新）；英雄属性联动未验证；符文石 3678–3687、3607 未做。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 收尾（3651/3652 属性组切换、属性上限/满值、英雄属性联动）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 149. Round 178（2026-12-29）：D16 雕纹续【次数循环实机 ✅】——3698 免费继承、二次/三次开雕、消耗行区间修正、totalEffect 跨次累计、结束时清空 currentCurve（225→228 项测试）

- **目标**：R177 遗留的 `UnlockMilestoneCurveTimes 3698`（免费继承/`unlockedTimes`）、雕纹结束后的二次开雕、详情雕纹区展示与 `ChooseCurveProperty 3651/3652` 属性组切换。**结果：3698 免费继承、二次/三次开雕、消耗行修正、totalEffect 跨次累计、结束清空 currentCurve、离开确认、详情雕纹区展示均实机 ✅；3651/3652 未实机 ⚠️；228 测试通过**。
- **协议/配置**：`UnlockMilestoneCurveTimes_C2S{armsId(1)}→S2C{}`（实抓 `3698 body=2 0801`）；`ChooseCurveProperty_C2S{armId,propId,subsId}→S2C{}`（`analysis/net_pb_hot/pb/cs_hero_arms.pb`；未实机）。客户端 `PopupBox_EquipageCarveExchange.InitUI`（r176mem）：`carveTime=curveTimes`；`unlockedTimes=curveInfo.unlockedTimes`；`carveMaxTimes`=里程碑锁表（`ArmsCurveMilesoneLockConfData` rows {id,stage 6/8/9/10,unlockNum 2/4/6/99}）中 `stage<=mgr.playerBaseInfo.milestoneId` 的最大 unlockNum；`playerBaseInfo.milestoneId=Clamp(MilestoneNtf.milestoneId 14, 1, #MilestoneOpenTimeConfData 12)=12`（实机弹窗“荣耀之路阶段12”）→ `carveMaxTimes=99`；文案 `EquipCarve_CarveCanInherit_#2`：“上赛季已经解锁{carveTime}次雕纹，当前荣耀之路阶段{milestoneId}可免费继承到{min(carveTime,carveMaxTimes)}次雕纹”（r2856=1/12/1、r2868=2/12/2）；消耗选行 `minTimes<=curveTime<=maxTimes` 首次命中（r2861 `curveTimes=1`→100+20、r2871 `curveTimes=2`→200+40）。
- **服务端改动**：`server/equip_curve.py` 新增 `_CURVE_MILESTONE_NTF_ID=14`/`_MILESTONE_OPEN_TIME_ROWS=12`/`curve_player_stage()`/`carve_max_times()`/`unlock_milestone_curve_times()`；`_cost_items_for` 改区间首次命中选行（0/1→100+20、2→200+40、3→300+60、…≥8→600+120；品质 1→100）；`start_curve` 存 `currentCurve.baseAttrs`（开始前 totalEffect，服务端私有，552 不编码）；`curve_point` 的 `totalEffect=baseAttrs+本图 state==1 effect`、`end` 时清空 `currentCurve`（mapId/penNum/maxPenNum=0、pointState=[]，保留 totalEffect/attrGroup/curveTimes/unlockedTimes/totalCurveCosts）；`server/game_logic.py` 新增 `t==3698` 分支（失败 `3699 errorCode=1` 不改档；成功 `[3699(空),552]` + 日志 `UnlockMilestoneCurveTimes ok …`）。
- **实机（22:58–23:17，图 875–886；测试档 `_save_r178_curve_test.json` 注入）**：
  - **详情雕纹区**：r2855 显示 谋略攻击 +0.38/4.0%、武力防御 +0.57/4.0%、谋略防御 +0.52/4.0% + 第 4 槽「未解锁」；4 槽按 `ArmCurveAttributeConfData.idx`=1..4（攻击/武力防御/谋略防御/生命；40101/40102 同 idx=1 后处理者 40102 胜出；生命 40401 无数据→未解锁）。
  - **3698 免费继承**：r2856 弹窗“上赛季已经解锁1次雕纹，当前荣耀之路阶段12可免费继承到1次雕纹/免费继承”；23:06:53 `3698 seq=31 body=2 0801` → `UnlockMilestoneCurveTimes ok armsId=1 unlockedTimes=1/1 curveTimes=1 maxTimes=99` → `3699(21B)` + `552` → r2860 结果弹窗（青石刻刀消耗 0 / 本次共激活 0 个节点 / 属性提升 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.57%、谋略防御+0.52%）；再点雕纹 r2861：`当前雕纹次数：1 / 熔火石100 乌金陨铁20 / 进入雕纹`。
  - **二次开雕**：23:08:49 `3649 seq=24 0801` → `StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20` → r2863 map11 20/20、逐节点属性、右下属性行保留 0.57/0.38/0.57/0.52；材料 1900/480、totalCurveCosts [200,40]。
  - **map11 全链至终点**：23:10:48–23:12:53 8 次 `3653`：`10ade3060801`(111021)、`10b7e3060801`(111031)、`10c1e3060801`(111041)、`10cbe3060801`(111051)、`10d5e3060801`(111061)、`10dfe3060801`(111071)、`10e9e3060801`(111081)、`10f3e3060801`(111091) → pen 19→12、`curveEnd=True`；3654 25B `…08011001`；r2867 结果弹窗：消耗 8 / 激活 9 节点 / 属性提升 武力攻击 +0.57%、谋略攻击 +0.38%、武力防御 +0.71%、谋略防御 +0.38%；存档 `currentCurve.mapId=0/penNum=0/pointState=[]`，totalEffect `40101:0.0057/40102:0.0038/40201:0.0071/40301:0.0038`。
  - **第二次继承 + 三次开雕 + 累计**：r2868 文案“上赛季已经解锁2次雕纹，当前荣耀之路阶段12可免费继承到2次雕纹”；23:13:35 `3698 seq=53 0801` → `ok unlockedTimes=2/2 curveTimes=2 maxTimes=99`；r2871 弹窗 `当前雕纹次数：2 / 熔火石200 乌金陨铁40 / 进入雕纹`；23:14:18 `3649 seq=64 0801` → `StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；材料 1700/440、costs [400,80]、`baseAttrs=[0.0057/0.0038/0.0071/0.0038]`；23:14:33 `10ade3060801`(111021) → `totalAttrs 40101:0.0057,40102:0.0038,40201:0.0085,40301:0.0038` → r2873 武力防御 **+0.85/4%**（base 0.71+0.14 累计）。
  - **离开确认/结果弹窗/详情刷新**：返回 → r2874“本次雕纹尚未结束，退出雕纹将保留记录，是否退出？” → 确定 → r2875 结果弹窗：消耗 1 / 激活 2 节点 / 属性提升 +0.14%（总值 0.57/0.38/0.85/0.38/4%）；`currentCurve` 保留 mapId=11；详情 r2876 仍旧值（不随 552 自动重建）→ 退出重进 r2877 刷新为 谋略攻击 +0.38/4.0%、武力防御 **+0.85/4.0%**、谋略防御 +0.38/4.0%、未解锁。
  - 收尾：恢复 `_save_before_r173.json` → 默认重启（23:16:55 重连）→ 主城 **r2880**；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。
- **单测**（`Round176CurveTests` 3→6 项，**225→228 OK**）：更新 chain 测试（结束时 currentCurve 清空、totalEffect 保留、552/存档）；新增 `test_unlock_milestone_curve_times_round178`、`test_cost_row_selection_and_second_start_round178`、`test_curve_total_effect_accumulates_across_carves_round178`。
- **边界 ⚠️**：① `ChooseCurveProperty(3651/3652)` 属性组切换未实机/未实现：入口 `OnClickBtnChange` 绑定详情 4 槽 `m_BtnChange`（→`PopupBox_EquipageCarveReplace`），实机点击图标/弧/标题/红点均命中 `m_BtnCarve`→Exchange，`m_BtnChange` 未显现/被覆盖；`PopupBox_EquipageCarveReplace` 脚本未在 r176mem；② 3698 语义自建（unlockedTimes+=1；上限 min(curveTimes,carveMaxTimes)=99；错误码 ARM_NOT_FOUND/NO_CURVE/UNLOCK_LIMIT/NO_CURVE_TIMES）；③ 结束时清空 currentCurve 为推断自建；④ 属性上限（attrUpLimit 0.04=4% 封顶 / 满值 10% 额外提升）未实现，累计可超 4% 未验证；⑤ 英雄属性加成数值联动未验证；⑥ 详情 4 槽第 4 槽（生命）未解锁、详情不随 552 自动刷新（重进刷新）；⑦ 其它自建保持：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attrId/档位映射、prePoint OR、attrGroup 4 行固定映射；装备/材料为注入；符文石 3678–3687、3607 ForgeArms 未做。
- **证据/文档**：`analysis/r178_curve_evidence.md`、`r178_curve_live_log.txt`（45 行）、图 875–886；清单 D16/§CS Round 178、README §149、update-record §174。
- **下一批**：D16 收尾（3651/3652 属性组切换：转储 `PopupBox_EquipageCarveReplace` 脚本/定位入口；属性上限/满值；英雄属性联动）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 174. Round 178（2026-12-29）：D16 雕纹续【次数循环实机 ✅】——3698 免费继承、二次/三次开雕、消耗行区间修正、totalEffect 跨次累计、结束时清空 currentCurve（228 项测试）

- 协议：`UnlockMilestoneCurveTimes{armsId}→空`（实抓 3698 `0801`）；`ChooseCurveProperty{armId,propId,subsId}→空`（未实机）；客户端弹窗 `carveTime=curveTimes`、`carveMaxTimes`=里程碑锁表(stage≤12)最大 unlockNum=99（`playerBaseInfo.milestoneId=Clamp(14,1,12)=12`）、`min(carveTime,carveMaxTimes)`；消耗行 `minTimes<=curveTimes<=maxTimes` 首次命中（`curveTimes=1`→100+20、`=2`→200+40）。
- 服务端：`equip_curve.py` +`curve_player_stage/carve_max_times/unlock_milestone_curve_times`；`_cost_items_for` 区间选行；`start_curve` 存 `baseAttrs`；`curve_point` 累计 totalEffect、`end` 清空 currentCurve（mapId=0）；`game_logic.py` +3698 分支（`[3699,552]`、失败 errorCode=1）。
- 单测：`Round176CurveTests` 3→6 项（chain 更新 + 3698 + 消耗行/二次开雕 + 跨次累计）→ **225→228 OK**。
- 实机（22:58–23:17，图 875–886，测试档注入）：r2855 详情 3 槽（谋略攻击 0.38/武力防御 0.57/谋略防御 0.52）+未解锁；r2856 免费继承→23:06:53 `3698 0801`→`ok unlockedTimes=1/1 curveTimes=1 maxTimes=99`→r2860 结果弹窗（0/0 节点+0.57/0.38/0.57/0.52）；r2861 正常弹窗 100+20；23:08:49 `3649 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863；map11 8 次 3653（`10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801/10d5e3060801/10dfe3060801/10e9e3060801/10f3e3060801`，111021/031/041/051/061/071/081/091，pen 19→12）→`curveEnd=True`→r2867 结束弹窗 消耗 8/激活 9 节点/+0.57/+0.38/+0.71/+0.38%；存档 currentCurve mapId=0、totalEffect 0.0057/0.0038/0.0071/0.0038；r2868 文案“已解锁2次…继承到2次”→23:13:35 `3698 0801`→`unlockedTimes=2/2 curveTimes=2`→r2871 弹窗 当前次数2/200+40→23:14:18 `3649 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→totalAttrs 40201:0.0085→r2873 武力防御 +0.85/4%（累计）；返回 r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2876 旧值→r2877 重进详情 0.85/0.38。
- 未闭环 ⚠️：`ChooseCurveProperty 3651/3652` 属性组切换未实机/未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位，点击均命中 m_BtnCarve→Exchange；脚本未在 r176mem）；属性上限 4%/满值 10% 未实现；英雄属性联动未验证；3698 语义、结束清空 currentCurve 为自建/推断；详情 4 槽第 4 槽（生命）未解锁、详情不随 552 自动刷新；符文石/3607 未做。
- 干净存档 `_save_before_r173.json` 恢复，默认重启（23:16:55 重连）主城 r2880；证据 `analysis/r178_curve_evidence.md`、`r178_curve_live_log.txt`（45 行）、图 875–886；文档 清单 D16/§CS Round 178、README §149、本 §174。
- 下一批：D16 收尾（3651/3652、属性上限/满值、英雄属性联动）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 178（2026-12-29）：D16 雕纹续【次数循环实机 ✅】——3698 免费继承、二次/三次开雕、消耗行区间修正、totalEffect 跨次累计、结束时清空 currentCurve（228 项测试）

- **结论（次数循环实机 ✅；3651/3652 仍 ⚠️ 未实机）**：3698 免费继承（`unlockedTimes 0→1→2`）、继承后弹窗转正常态、二次/三次开雕（`curveTimes=1` 收 100+20、`=2` 收 200+40）、消耗行按客户端区间规则修正、`totalEffect` 跨次累计（实机 武力防御 +0.85/4%）、`curveEnd` 清空 `currentCurve`（map11 全链至终点、结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%）、离开未结束雕纹确认→结果弹窗、详情雕纹区 3 槽+1 槽「未解锁」（重进刷新）均实机通过、全程无 Lua 报错；`ChooseCurveProperty 3651/3652` 属性组切换未实机/未实现 ⚠️。
- **协议/配置**：`UnlockMilestoneCurveTimes_C2S{armsId}→S2C{}`（实抓 3698 `body=2 0801`）；`ChooseCurveProperty_C2S{armId,propId,subsId}→S2C{}`（未实机）；客户端 `PopupBox_EquipageCarveExchange.InitUI`：`carveTime=curveTimes`、`carveMaxTimes`=里程碑锁表（stage 6/8/9/10→unlockNum 2/4/6/99）中 `stage<=playerBaseInfo.milestoneId` 最大值；`playerBaseInfo.milestoneId=Clamp(MilestoneNtf 14,1,#MilestoneOpenTimeConf 12)=12` → carveMaxTimes=99；文案 `EquipCarve_CarveCanInherit_#2` 的 {0}=curveTimes、{1}=阶段12、{2}=min(curveTimes,carveMaxTimes)（r2856=1/12/1、r2868=2/12/2）；消耗行 `minTimes<=curveTimes<=maxTimes` 首次命中（r2861 100+20、r2871 200+40）。
- **服务端**：`server/equip_curve.py` +`_CURVE_MILESTONE_NTF_ID=14`/`_MILESTONE_OPEN_TIME_ROWS=12`/`curve_player_stage()`/`carve_max_times()`/`unlock_milestone_curve_times()`；`_cost_items_for` 区间首次命中；`start_curve` 写 `currentCurve.baseAttrs`；`curve_point` `totalEffect=baseAttrs+本图 state==1 effect`、`end` 清空 `currentCurve`（mapId/penNum/maxPenNum=0、pointState=[]）；`game_logic.py` +3698 分支（失败 `3699 errorCode=1`；成功 `[3699(空),552]` + 日志）。
- **实机（22:58–23:17，图 875–886；测试档 `_save_r178_curve_test.json` 注入）**：r2855 详情 3 槽+未解锁；r2856 免费继承；23:06:53 `3698 seq=31 0801`→`UnlockMilestoneCurveTimes ok armsId=1 unlockedTimes=1/1 curveTimes=1 maxTimes=99`→3699+552→r2860 结果弹窗（消耗0/激活0节点/属性提升 0.57/0.38/0.57/0.52）；r2861 正常弹窗 当前次数1/100+20；23:08:49 `3649 seq=24 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863 map11 20/20、属性行保留 0.57/0.38/0.57/0.52；23:10:48–23:12:53 8 次 3653：`10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801/10d5e3060801/10dfe3060801/10e9e3060801/10f3e3060801`（111021/031/041/051/061/071/081/091，pen 19→12）→`curveEnd=True`→3654 25B→r2867 结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%；存档 currentCurve mapId=0、totalEffect 0.0057/0.0038/0.0071/0.0038；r2868 文案“已解锁2次…继承到2次”→23:13:35 `3698 seq=53 0801`→`ok unlockedTimes=2/2 curveTimes=2 maxTimes=99`→r2871 弹窗 当前次数2/200+40→23:14:18 `3649 seq=64 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→totalAttrs 40201:0.0085→r2873 武力防御 **+0.85/4%**；返回→r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2876 旧值→r2877 重进详情刷新 0.85/0.38。
- **单测**（`Round176CurveTests` 3→6 项 → **225→228 OK**）：chain 更新（结束清 currentCurve/totalEffect 保留/552/存档）；+`test_unlock_milestone_curve_times_round178`（阶段/上限、3698→[3699,552]、field7、落盘、NO_CURVE_TIMES、NO_CURVE、ARM_NOT_FOUND）；+`test_cost_row_selection_and_second_start_round178`（区间选行、二次开雕实收 100/20、costs 200/40、ITEM_NOT_ENOUGH）；+`test_curve_total_effect_accumulates_across_carves_round178`（base+本图=0.0071、552/落盘）。
- **边界 ⚠️**：① `ChooseCurveProperty 3651/3652` 未实机未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位；点击图标/弧/标题/红点均命中 m_BtnCarve→Exchange；脚本未在 r176mem）；② 3698 自建（unlockedTimes+=1；上限 min(curveTimes,carveMaxTimes)=99；错误码 ARM_NOT_FOUND/NO_CURVE/UNLOCK_LIMIT/NO_CURVE_TIMES）；③ 结束时清空 currentCurve 为推断自建；④ 属性上限（attrUpLimit 0.04=4% 封顶/满值 10%）未实现，累计超 4% 未验证；⑤ 英雄属性加成联动未验证；⑥ 详情 4 槽由 cfg.idx 1..4 定位（攻击/武力防御/谋略防御/生命），第 4 槽生命无数据→「未解锁」，详情不随 552 自动重建（重进刷新）；⑦ 自建保持：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attrId/档位映射、prePoint OR、attrGroup 4 行固定映射；装备/材料注入；符文石 3678–3687、3607 未做；⑧ 收尾恢复 `_save_before_r173.json` → 默认重启（23:16:55 重连）→ 主城 r2880；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。
- **证据/文档**：`analysis/r178_curve_evidence.md`、`r178_curve_live_log.txt`（45 行）、图 875–886；清单 D16/本 §CS Round 178、README §149、update-record §174。
- **下一批**：D16 收尾（3651/3652 属性组切换、属性上限/满值、英雄属性联动）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 149. Round 178" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 174. Round 178" not in s:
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
        "；**R178 雕纹次数循环实机 ✅**：3698 免费继承（`unlockedTimes 0→1→2`；弹窗“已解锁1次/2次…继承到1/2次”；阶段12/上限99）→ 二次/三次开雕（`curveTimes=1` 收 100+20、`=2` 收 200+40；消耗行改按客户端 `minTimes<=curveTimes<=maxTimes` 首次命中）+ `totalEffect` 跨次累计（`baseAttrs`+本图，实机 武力防御 +0.85/4%）+ `curveEnd` 清空 `currentCurve`（map11 全链 8 节点至 111091，结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%）+ 离开确认/结果弹窗 + 详情雕纹区 3 槽+1 槽「未解锁」（重进刷新）；仍 ⚠️：`ChooseCurveProperty 3651/3652` 属性组切换未实机/未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位）、属性上限 4%/满值 10% 未实现、英雄属性联动未验证（228 测试）"
    )
    cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 178（D16 雕纹续·次数循环实机 ✅）**：`UnlockMilestoneCurveTimes_C2S{armsId}→S2C{}`（实抓 `3698 body=2 0801`）；`ChooseCurveProperty_C2S{armId,propId,subsId}→S2C{}`（未实机）；客户端 `PopupBox_EquipageCarveExchange.InitUI`：`carveTime=curveTimes`、`carveMaxTimes`=里程碑锁表(stage 6/8/9/10→unlockNum 2/4/6/99)中 `stage<=playerBaseInfo.milestoneId` 最大值，`playerBaseInfo.milestoneId=Clamp(MilestoneNtf 14,1,#MilestoneOpenTimeConf 12)=12`→99；文案 {0}=curveTimes、{1}=阶段12、{2}=min(curveTimes,carveMaxTimes)；消耗行 `minTimes<=curveTimes<=maxTimes` 首次命中（r2861 100+20、r2871 200+40）；"
        "`server/equip_curve.py` +`curve_player_stage()`/`carve_max_times()`/`unlock_milestone_curve_times()`；`_cost_items_for` 区间首次命中；`start_curve` 写 `currentCurve.baseAttrs`（服务端私有）；`curve_point` `totalEffect=baseAttrs+本图 state==1 effect`、`end` 清空 `currentCurve`（mapId/penNum/maxPenNum=0、pointState=[]，保留 totalEffect/attrGroup/curveTimes/unlockedTimes/totalCurveCosts）；`game_logic.py` +3698 分支（失败 `3699 errorCode=1`；成功 `[3699(空),552]` + 日志 `UnlockMilestoneCurveTimes ok …`）；实机（22:58–23:17，图 875–886；测试档 `_save_r178_curve_test.json` 注入）：r2855 详情 3 槽（谋略攻击 +0.38/4.0%、武力防御 +0.57/4.0%、谋略防御 +0.52/4.0%）+未解锁；r2856 免费继承；23:06:53 `3698 seq=31 0801`→`ok unlockedTimes=1/1 curveTimes=1 maxTimes=99`→r2860 结果弹窗（消耗0/激活0节点/属性提升 0.57/0.38/0.57/0.52）；r2861 正常弹窗 当前次数1/100+20；23:08:49 `3649 seq=24 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863 map11 20/20；8 次 3653（`10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801/10d5e3060801/10dfe3060801/10e9e3060801/10f3e3060801`）pen 19→12 `curveEnd=True`→r2867 结束弹窗 消耗 8/激活 9 节点/+0.57/+0.38/+0.71/+0.38%；r2868 文案“已解锁2次…继承到2次”→23:13:35 `3698 seq=53 0801`→`unlockedTimes=2/2 curveTimes=2`→r2871 弹窗 当前次数2/200+40→23:14:18 `3649 seq=64 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→totalAttrs 40201:0.0085→r2873 武力防御 +0.85/4%（累计）；返回 r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2877 重进详情刷新 0.85/0.38；单测 `Round176CurveTests` 6 项 → 225→228 OK。"
        "未闭环 ⚠️：`ChooseCurveProperty 3651/3652` 未实机未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位，点击图标/弧/标题/红点均命中 m_BtnCarve→Exchange；脚本未在 r176mem）；3698 语义（unlockedTimes+=1；上限 min(curveTimes,carveMaxTimes)=99）与结束时清空 currentCurve 为自建/推断；属性上限 4%/满值 10% 未实现；英雄属性联动未验证；详情 4 槽第 4 槽（生命）未解锁、详情不随 552 自动刷新（重进刷新）；符文石 3678–3687、3607 未做；详见 §CS Round 178"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 178（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
