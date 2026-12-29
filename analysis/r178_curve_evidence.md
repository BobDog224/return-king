# Round 178（2026-12-29）：D16 雕纹续——3698 免费继承→二次/三次开雕→跨次累计 totalEffect→结束清空 currentCurve（228 测试）

## 0. 结论

在 R177「雕纹主链路实机 ✅」基础上，本轮打通 **雕纹次数循环与赛季继承**（实机 22:58–23:17，r2855–r2880；图 875–886）：

1. **3698 免费继承实机 ✅（自建规则 ⚠️）**：`3698 UnlockMilestoneCurveTimes_C2S{1:armsId}`（实抓 `body=2 0801`）→ `3699`（空）+ `552`，`unlockedTimes 0→1→2`；弹窗文案随 `curveTimes/unlockedTimes` 变化（“上赛季已经解锁1次…免费继承到1次”→ r2868 “已解锁2次…继承到2次”）；继承后交换弹窗由「免费继承」变为正常「当前雕纹次数：1 / 熔火石100+乌金陨铁20 / 进入雕纹」（r2861）。
2. **二次/三次开雕实机 ✅**：`3649 → [552,3650]`：`curveTimes=1` → `StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`（r2863）；`curveTimes=2` → `mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`（r2873）；材料 2000→1900→1700、500→480→440，`totalCurveCosts` 100→200→400 / 20→40→80。
3. **消耗行修正**：客户端 `InitUI` 按 `minTimes <= curveTimes <= maxTimes` 首次命中选行 → `curveTimes=0/1` 显示 **100+20**（r2861）、`curveTimes=2` 显示 **200+40**（r2871）；服务端旧 `step==curveTimes` 会在第二次多收 100/20，已按客户端规则修正并单测覆盖。
4. **totalEffect 跨次累计 ✅**：`StartCurve` 把开始前累计存 `currentCurve.baseAttrs`（服务端私有），激活时 `totalEffect = baseAttrs + 本图已激活 effect`；实机第三次开雕激活 111021 后 totalEffect 变为 `40101:0.0057 / 40102:0.0038 / 40201:0.0085 / 40301:0.0038`，右下属性行显示 **武力防御 +0.85/4%**（base 0.71+0.14，r2873），重进详情雕纹区同样显示 +0.85/4.0%（r2877）。
5. **结束时清空 currentCurve ✅**：`curveEnd` 后 `currentCurve={mapId:0,penNum:0,maxPenNum:0,pointState:[],effect:[]}`，保留 `totalEffect/attrGroup/curveTimes/unlockedTimes/totalCurveCosts`；实机二次雕纹走完 map11 主链（111021→…→111091）`pen=12/20 curveEnd=True` → r2867 结束弹窗 消耗 8 / 激活 9 节点 / 属性提升 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.71%、谋略防御+0.38%，存档 `currentCurve.mapId=0`。
6. **详情雕纹区展示实机 ✅（需重进详情刷新）**：r2855/r2877 显示 3 个已解锁槽（谋略攻击 +0.38/4.0%、武力防御 +0.57→0.85/4.0%、谋略防御 +0.52→0.38/4.0%）+ 第 4 槽「未解锁」（`ArmCurveAttributeConfData.idx` 槽位：攻击/武力防御/谋略防御/生命；生命 40401 无节点数据 → 未解锁 ⚠️）；详情页不随 552 自动重建（r2870/r2876 旧值），退出重进后刷新（r2877）。
7. **离开未结束雕纹实机 ✅**：返回箭头 → `EquipCarve_MenuIsSureReturn` 确认弹窗（r2874）→ 确定 → 结果弹窗（r2875：消耗 1、激活 2 节点、属性提升 +0.14% 与累计总值），存档 `currentCurve` 保留（“退出将保留记录”）。
8. **仍 ⚠️ 未闭环**：`ChooseCurveProperty 3651/3652` 属性组切换——proto 已知 `{armId,propId,subsId} → 空 S2C`，入口 `OnClickBtnChange` 绑定于详情 4 槽的 `m_BtnChange`（`PopupBox_EquipageCarveReplace`），但实机点击图标/弧/标题/红点均命中 `m_BtnCarve` → `PopupBox_EquipageCarveExchange`，`m_BtnChange` 未显现/被覆盖，`PopupBox_EquipageCarveReplace` 脚本未加载进 r176mem → **未实机、未实现**；属性上限（attrUpLimit=0.04=4% 封顶/满值 10% 额外提升）未实现；英雄属性加成数值联动未验证。

## 1. 协议/配置对照

- `UnlockMilestoneCurveTimes_C2S{armsId(1)} → UnlockMilestoneCurveTimes_S2C{}`（`analysis/net_pb_hot/pb/cs_hero_arms.pb`；实抓 `0801`）。
- `ChooseCurveProperty_C2S{armId(1),propId(2),subsId(3)} → ChooseCurveProperty_S2C{}`（同上；未实机）。
- 客户端 `PopupBox_EquipageCarveExchange.InitUI`（r176mem 反汇编）：
  - `carveTime=curveInfo.curveTimes`；`unlockedTimes=curveInfo.unlockedTimes`；`mapId=currentCurve.mapId`；
  - `carveMaxTimes/nextMilestoneId` 由 `GetArmsCurveMilesoneLockConfData`（rows {id, stage=6/8/9/10, unlockNum=2/4/6/99}）与 `mgr.playerBaseInfo.milestoneId` 计算；后者由 `PlayerBaseInfoMgr.OnMilestoneNtf`：`Clamp(MilestoneNtf.milestoneId=14, 1, #MilestoneOpenTimeConfData=12)=12` → 实机弹窗“荣耀之路阶段12”；stage=12 覆盖全部行 → `carveMaxTimes=99`；
  - 文案 `EquipCarve_CarveCanInherit_#2`：“上赛季已经解锁{carveTime}次雕纹，当前荣耀之路阶段{milestoneId}可免费继承到{min(carveTime,carveMaxTimes)}次雕纹”（r2856 显示 1/12/1；r2868 显示 2/12/2，吻合）；
  - 按钮状态：`unlockedTimes<carveMaxTimes 且 unlockedTimes<carveTime` → 「免费继承」发 3698；否则 `mapId>0` → 继续；否则检查消耗 `IsCarveResEnough` → 3649；
  - 消耗选行：`for row in costRows: if row.minTimes <= curveTime <= row.maxTimes then carveCost=row.cost; break`；r2861 `curveTimes=1` → 100+20、r2871 `curveTimes=2` → 200+40 实证。
- `OnClickBtnChange`（Menu_EquipageDetails 1015–1025）：`if currentCurve.mapId>0 → ShowMsg("当前雕纹未完成")`；否则 `ShowStackUI(PopupBox_EquipageCarveReplace, {equipId, attrs=carveItemDatas[{id,curValue,totalValue}...]})`；绑定：详情 4 槽 `AddBtnListener(item.m_BtnChange, self.OnClickBtnChange, self, i)`。

## 2. 服务端改动（R178）

- `server/equip_curve.py`：
  - 新增 `_CURVE_MILESTONE_NTF_ID=14`、`_MILESTONE_OPEN_TIME_ROWS=12`、`curve_player_stage()`、`carve_max_times(cfg, stage=None)`、`unlock_milestone_curve_times(p, fields)`（校验 arm/curveInfo/上限：`unlocked>=carveMaxTimes → UNLOCK_LIMIT`、`unlocked>=curveTimes → NO_CURVE_TIMES`；通过则 `unlockedTimes+=1`、写 curveInfo、缺 attrGroup 兜底；不改 curveTimes/totalEffect）；
  - `_cost_items_for` 改为按 `minTimes(step) <= curveTimes <= maxTimes(next)` 首次命中选行（0/1→100+20、2→200+40、3→300+60、…、≥8→600+120；兜底末行/首行）；
  - `start_curve`：`currentCurve.baseAttrs` = 开始前 `totalEffect.attrs`（服务端私有，`_curve_info_bytes` 不编码该键）；
  - `curve_point`：`totalEffect = baseAttrs + 本图 state==1 effect` 累加；`end` 时清空 `currentCurve`（保留 totalEffect/attrGroup/curveTimes/unlockedTimes/totalCurveCosts），返回 `pen_num` 为清空前剩余刀数；
  - 模块 docstring 增补 R178 实机与自建规则。
- `server/game_logic.py`：新增 `if t == 3698` 分支（`equip_curve.unlock_milestone_curve_times`；失败 `3699 errorCode=1` 不改档；成功 `[3699(空), 552]` + 日志 `UnlockMilestoneCurveTimes ok armsId=… unlockedTimes=…/… curveTimes=… maxTimes=…`）。
- `server/tests/test_protocol.py`（`Round176CurveTests` 3→6 项，**225→228 OK**）：
  - 更新 `test_curve_chain_or_pre_and_curve_end_round177`：结束时 `currentCurve` 清空（mapId/pen/maxPen=0、pointState=[]）、totalEffect 保留（由配置独立推算并核对 552/存档）；
  - 新增 `test_unlock_milestone_curve_times_round178`：阶段/上限计算（5→0、6→2、8→4、9→6、10→99、默认 99）、3698→`[3699,552]`、unlocked+1、不动 curveTimes/totalEffect、552 field7、落盘、`NO_CURVE_TIMES`（1 次后/3 次后）、`NO_CURVE`、`ARM_NOT_FOUND`；
  - 新增 `test_cost_row_selection_and_second_start_round178`：`_cost_items_for` 各 curveTimes 期望（0/1→100+20、2→200+40、3→300+60、8/9/20→600+120；品质1→100）、`curveTimes=1` 二次 StartCurve 实收 100/20、totalCurveCosts 累计 200/40、`ITEM_NOT_ENOUGH`；
  - 新增 `test_curve_total_effect_accumulates_across_carves_round178`：base 0.0057/0.0038/0.0057/0.0052 + 102022(40101 0.0014) → 40101=0.0071、其余不变；552/落盘一致。

## 3. 实机记录（22:58–23:17；测试档 `_save_r178_curve_test.json` = `_save_before_r175.json` + arm1 attrGroup/curveInfo 已结束态）

| 时间 | 请求/现象 | 结果 |
|---|---|---|
| 22:58:54 | 恢复测试档（curveTimes=1, unlockedTimes=0, mapId=0, totalEffect 0.57/0.38/0.57/0.52, attrGroup 4 行）→ 进详情 | r2855：雕纹区 谋略攻击 +0.38/4.0%、武力防御 +0.57/4.0%、谋略防御 +0.52/4.0%、未解锁；点图标/红点/标题均开 Exchange |
| 23:06:53 | `3698 seq=31 body=2 0801` | `UnlockMilestoneCurveTimes ok armsId=1 unlockedTimes=1/1 curveTimes=1 maxTimes=99` → 3699(21B)+552；r2860 结果弹窗 消耗0/激活0节点/属性提升 0.57/0.38/0.57/0.52 |
| 23:07:14 | 再点雕纹 | r2861 当前雕纹次数：1 / 熔火石100+乌金陨铁20 / 进入雕纹 |
| 23:08:49 | `3649 seq=24 0801` | `StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20` → 3650；r2863 map11 20/20、属性行保留 0.57/0.38/0.57/0.52；材料 1900/480、costs [200,40] |
| 23:10:48–23:11:06 | `3653 10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801`（111021/031/041/051） | ok pen 19→16；r2865 属性行（旧代码本图重算）0.19/0.38/0.33/0.19 → 发现需跨次累计 |
| 23:12:27–23:12:41 | 重启后 `10d5e3060801/10dfe3060801/10e9e3060801`（111061/071/081） | ok pen 15→13 curveEnd=False |
| 23:12:53 | `10f3e3060801`（111091 终点） | `CurvePoint ok pen=12/20 curveEnd=True` → 3654 25B `…08011001`；r2867 结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%；存档 currentCurve mapId=0 pen=0 nodes=0，totalEffect 0.0057/0.0038/0.0071/0.0038 |
| 23:13:35 | `3698 seq=53 0801`（r2868 文案“已解锁2次…继承到2次”） | `ok unlockedTimes=2/2 curveTimes=2 maxTimes=99` → 3699+552 |
| 23:14:18 | `3649 seq=64 0801`（r2871 弹窗 当前次数2 / 200+40） | `StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；材料 1700/440、costs [400,80]、baseAttrs=[0.57/0.38/0.71/0.38]/10000 |
| 23:14:33 | `3653 10ade3060801`（111021） | ok pen 16/20 totalAttrs `40101:0.0057,40102:0.0038,40201:0.0085,40301:0.0038`；r2873 武力防御 **+0.85/4%**（累计生效） |
| 23:15:00+ | 返回箭头 → r2874 确认弹窗 → 确定 | r2875 结果弹窗 消耗 1/激活 2 节点/属性提升 +0.14%（累计 0.57/0.38/0.85/0.38）；currentCurve 保留 mapId=11 |
| 23:15:37+ | 退出详情→重进详情 | r2876 旧值（不自动刷新）→ r2877 刷新 谋略攻击 +0.38/4.0%、武力防御 **+0.85/4.0%**、谋略防御 +0.38/4.0%、未解锁 |
| 23:16:55+ | 恢复 `_save_before_r173.json` → 默认重启 → 回主城 | r2880 干净主城（势力 2,675/领地 0/0）；存档核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036 |

45 行服务端日志见 `analysis/r178_curve_live_log.txt`；每次操作后 `adb logcat` 过滤 `attempt to|LUA.*nil` 均无命中（仅主城关闭时既有 `ReturningPlayerMgr:60` 无关日志）。

## 4. 自建规则 ⚠️ 与边界

- **3698 自建 ⚠️（官方服务端处理未抓到）**：`unlockedTimes += 1`，上限 `min(curveTimes, carveMaxTimes)`；`carveMaxTimes=99`（阶段 12 覆盖 6/8/9/10 全部里程碑行）；错误码 `ARM_NOT_FOUND/NO_CURVE/UNLOCK_LIMIT/NO_CURVE_TIMES`（客户端只判 ack/错误，不改档）。
- **消耗选行**按客户端区间规则修正（与 r2861/r2871 展示一致）。
- **totalEffect 跨次累加**（`baseAttrs + 本图`）；属性上限（`ArmCurveAttributeConfData` attrUpLimit=0.04=4%，满值 10% 额外提升 / `EquipCarve_AttrLimitReached`）未实现，累计可超过 4% 时行为未验证 ⚠️。
- **结束时清空 currentCurve** 为按客户端“属性组切换需 mapId==0 / 免费继承/进入雕纹流程”推断（自建 ⚠️，官方抓包未直接观察结束后的 552 字段）。
- **3651/3652 属性组切换未实机/未实现 ⚠️**：proto 已知；入口 `OnClickBtnChange`（`PopupBox_EquipageCarveReplace`）未打开成功——点击 4 槽图标/弧/标题/红点均触发 Exchange（`m_BtnCarve` 覆盖），r176mem 无 `PopupBox_EquipageCarveReplace` 脚本 → 下一轮需转储加载后的脚本或换入口定位。
- 详情雕纹区 4 槽由 `cfg.idx`（1..4 = 攻击/武力防御/谋略防御/生命）定位：40101/40102 同 idx=1 → 攻击槽显示后处理者（谋略攻击）；生命 40401 无节点数据 → 第 4 槽「未解锁」；详情不随 552 自动重建（重进刷新）。
- 其它自建保持：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attrId/档位映射、prePoint OR、attrGroup 4 行固定映射；英雄属性加成数值联动未验证；符文石 3678–3687、3607 ForgeArms 未做。
- 测试前置注入：`analysis/_save_r178_curve_test.json`（来自 `_save_before_r175.json` + arm1 attrGroup/curveInfo 测试态）；收尾恢复 `_save_before_r173.json` 干净存档（r2880）。

## 5. 证据/文档

- 日志 `analysis/r178_curve_live_log.txt`（45 行，22:58–23:17）。
- 截图（`docs/screenshots/`，875 起）：875 r2855 详情 3 槽+未解锁；876 r2856 免费继承弹窗；877 r2860 3698 后结果弹窗；878 r2861 继承后正常弹窗 100+20；879 r2863 二次开雕 map11；880 r2867 二次结束结果弹窗；881 r2868 第二次免费继承文案；882 r2871 curveTimes=2 弹窗 200+40；883 r2873 三次开雕累计 0.85；884 r2875 离开确认后结果弹窗；885 r2877 重进详情刷新累计 0.85；886 r2880 干净主城。
- 文档：清单 D16 / §CS Round 178、README §149、update-record §174；既有 D10 R169 口径与 D16“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”保持。
- 下一批：D16 收尾——`ChooseCurveProperty 3651/3652`（转储 `PopupBox_EquipageCarveReplace` 脚本/定位入口）、属性上限与满值 10%、英雄属性联动、符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
