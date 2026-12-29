# Round 177（2026-12-29）：D16 雕纹 Curve 收尾——修 Pan:78 / Menu:442/453 / prePoint 语义，雕纹主链路全实机 ✅（地图→节点激活→属性累计→终点→结束弹窗；225 测试）

## 0. 结论

**本轮把 R176 的「雕纹起步部分实机 ⚠️」推进到主链路完整实机 ✅**（实机 22:39–22:56，map 2/9；图 866–874）：

1. **节点属性 / 属性行 / totalEffect 闭环（无 Lua 报错）**：修掉 R176 的 `Pan_EquipageCarveItem.lua:78 attr nil`，以及 R177 新暴露的 `Menu_EquipageCarve.lua:442 itemCtrlData nil` / `:453`。地图 2/9 打开即渲染**逐节点属性**（+0.14%/+0.19%）与终点预览 4 项 +0.190%；右下 4 行属性（武力攻击/谋略攻击/武力防御/谋略防御）随激活实时累计为 `+0.14/4%`、`+0.19/4%` 等。
2. **完整走通一张图到终点**：map 9 StartCurve（`3649 body=2 0801` → `[552, 3650 mapId=9]`，pen 17/20）→ 8 次 `3653` 激活（`10ded3060801` 109022、`10e7d3060801` 109031、`10f1d3060801` 109041、`10fbd3060801` 109051、`1085d4060801` 109061、`108fd4060801` 109071、`1099d4060801` 109081、`10a3d4060801` 109091）→ pen 9/20、`curveEnd=True`（3654 `…08011001`）→ **`PopupBox_EquipageCarveResult`**：青石刻刀消耗 8、本次共激活 9 个节点、属性提升 武力攻击 +0.57% / 谋略攻击 +0.38% / 武力防御 +0.57% / 谋略防御 +0.52%（与存档 totalEffect `40101:0.0057 / 40102:0.0038 / 40201:0.0057 / 40301:0.0052` 完全一致）。
3. **重启保持实机 ✅**：22:49:51 重启服务端后重进雕纹，地图 9 保留 4 个已激活节点、13/20 青石刻刀、4 行属性 0.19/0.19/0.19/0.14（r2846）。
4. **仍 ⚠️ 未闭环**：`UnlockMilestoneCurveTimes 3698` 免费继承（实抓 `body=2 0801`，服务端仅通用空回 3699；`unlockedTimes` 不变；客户端「免费继承」→ 结果弹窗可见，r2851/r2852，但继承后状态与「再次雕纹」未验证）；`ChooseCurveProperty 3651/3652` 属性组切换（`PopupBox_EquipageCarveReplace` 未在 r176mem 中，脚本未取得）；详情页雕纹区 4 槽仍显示「未解锁」（unlockedTimes=0，官方展示条件未验证）；雕纹结束不清 `currentCurve`（官方二次开雕/次数上限/冷却未验证）；节点激活必成功（官方失败/概率 f7 未用）、赠刀为虚拟 penNum（不扣 25036）等自建规则保持 ⚠️。

## 1. 根因与修复（r176mem 反汇编 + 实机对照）

### 1.1 `Pan_EquipageCarveItem.lua:78 attr nil`（R176 遗留）→ 修复
- 反汇编：`Menu_EquipageCarve.InitListCarveItem`（257–313）先 `item:SetItemData(Menu, point)`，随后**遍历 `carveInfo.currentCurve.pointState`**：`pointType==CMPT_End` → `SetEndAttrData(entry)`、`CMPT_Common` → `SetNetData(entry)`；`SetNetData`（Pan 48–60）取 `point.effect` 首项写 `self.attr`。`RefreshCarveMap`（346–409）第一轮对 `state==1` 节点调 `SetStates(true)`（读 `self.attr.attId`）。
- 结论：**pointState 必须包含地图全部节点条目**（哪怕未激活），否则未列入条目的节点 `self.attr` 永远 nil。
- 修复：`start_curve` 写入地图**全部节点** `{pointId,state:0,succAddition:0,effect:_point_effect(...)}`；`curve_point` 激活时把对应条目置 `state=1`（无条目则追加兜底）；`currentCurve.effect`/`totalEffect` 仅汇总 `state==1` 节点。
- 实机：22:40:24 map 2 打开（r2837）显示逐节点属性，无 Pan:78；22:40:46 点 102022 激活后不再出 Pan:78（转为 Menu:442/453，见 1.2）。

### 1.2 `Menu_EquipageCarve.lua:442 itemCtrlData nil` / `:453`（R177 新暴露）→ 修复
- 反汇编：`InitUIWithParam`（164–222）`InitCarveArrts(equipData.attrGroup)`（161）；`InitCarveArrts`（317–342）遍历 `attrGroup` 条目，按 `attGroupId` 定位 `m_PanTemp1+attGroupId`，按 `attId` 建 `self.carveItemCtrl[attId]` 属性行控件及 `self.carveResultData.curattrs[attId]={attId,attVal=0}`；`RefreshTotalEffect`（437–447）遍历 `carveInfo.totalEffect.attrs`：`itemCtrlData = self.carveItemCtrl[att.attId]`，再写 `itemCtrlData.m_Bar.value = attVal / cfg.attrUpLimit`、`m_LabNum` "+{0}/{1}%"、`m_eff_succ_light`；点击回调 `AddAttrs`（450–466）同样读 `carveResultData.curattrs[attId]`。
- 结论：缺 `arm.attrGroup`（`proto_HeroArms` field 6）→ 两个表为空 → totalEffect 的 attId 查不到 → 442/453。
- 修复：`start_curve` 同时写 `arm["attrGroup"] = [{"attGroupId":1,"attId":40101},{"attGroupId":2,"attId":40102},{"attGroupId":3,"attId":40201},{"attGroupId":4,"attId":40301}]`（`attr_group_for(quality)`，attId = 品质组 q*10000 + 101/102/201/301，与 `_point_effect` 的 attrBits 1..4 一致）；`curve_point` 对缺失 attrGroup 的旧档兜底补写；552 经 `_hero_arms_info` 原有 field 6 编码下发。
- 实机：22:45:17 map 9 打开（r2839）右下 4 行属性 +0%；22:45:38 激活 109022 后右下「谋略防御 +0.14/4%」、无任何 Lua 报错（r2840）；后续累计 `+0.38/4%`、`+0.19/4%`、`+0.33/4%`（r2847）与结束弹窗 0.57/0.38/0.57/0.52 全部正常。

### 1.3 `prePoint` 语义（新发现）→ 修复
- 实机：22:46:36 点 109061（`pre=[109051,109052]`，当时仅 109051 激活）客户端**放行并发出** `3653 seq=62 body=6 1085d4060801`；服务端旧 `all(pre)` 判 `POINT_LOCKED` → 3654 39B `…POINT_LOCKED…` → 客户端通用错误弹窗 `protoId: 3653 errorCode: 1`（r2843），挡住后续点击。
- 反汇编：`RefreshCarveMap` 计算 `lastActivePointId` = 已激活节点中最大 pointId（`if self.lastActivePointId < point.pointId then self.lastActivePointId = point.pointId`）；`OnClickCarveNode`（627–652）本地校验 `lastActivePointId ∈ point.prePoint`（不满足 → `EquipCarve_NodeCanNotActive` “只能选择与当前节点相连的下一列节点进行激活”，不发请求）；再校验 `penNum > 0`（`EquipCarve_NoPenNumber`），然后 `RequsetCurvePointA2S(equipId, pointId)`。
- 结论：`prePoint` 是**任一前置**（多条路径汇入同一节点），且只能从“当前最深已激活节点”向前走（不能回头/跳列）。
- 修复：`_last_active(active, points)` = `max(state==1 pointId)`，无激活节点时为起点（col=1）；`if pre and last_active not in pre → POINT_LOCKED`；`curveEnd` 后继判定改为“存在未激活且 `pre` 含 `last_now` 的节点”，否则结束。
- 实机：22:51:23 重启后 `1085d4060801`（109061）→ `CurvePoint ok pen=12/20`（OR 生效）；22:51:30 109071 → 11/20；22:51:45 109081 → 10/20；22:51:57 109091（kind=2 终点）→ `curveEnd=True`。

## 2. 实机记录（22:39–22:56；装备/材料为测试前置 + R177 雕纹测试档）

| 时间 | 请求/现象 | 服务端/界面结果 |
|---|---|---|
| 22:40:24 | `3649 seq=33 0801` | StartCurve mapId=2 `…1002`，pen 20/20；r2837 逐节点属性/终点 4 项 +0.190%，无 Lua 报错 |
| 22:40:46 | `3653 seq=40 10869d060801`（102022） | ok pen 19/20 totalAttrs `[{40101,0.0014}]`；r2838 点亮/100%/60%；Menu:442/453（缺 attrGroup，阶段 A） |
| 22:45:17 | 清旧 curveInfo 后 `3649 seq=31 0801` | mapId=9 `…1009`，pen 17/20，cost {25034:100,25035:20}；r2839 4 行属性 +0%，无报错 |
| 22:45:38 | `3653 10ded3060801`（109022） | ok pen 16/20，totalAttrs `[{40301,0.0014}]`；r2840 谋略防御 +0.14/4% |
| 22:46:13 | `10e7d3060801`（109031） | ok pen 15/20，`40201:0.0019+40301:0.0014` |
| 22:46:24 | `10f1d3060801`（109041） | ok pen 14/20 |
| 22:46:30 | `10fbd3060801`（109051） | ok pen 13/20 |
| 22:46:36 | `1085d4060801`（109061） | 旧规则 POINT_LOCKED（弹窗 protoId: 3653 errorCode: 1，r2843）→ 修复 OR 语义 |
| 22:47:42+ | 点 109023 等分支节点 | 客户端本地校验拦截（无请求，仅 WarnMsg），符合“只能选与当前节点相连的下一列” |
| 22:49:51 | 重启服务端 + 重进雕纹 | r2846：4 节点/13 刀/属性 0.19/0.19/0.19/0.14 **重启保持** |
| 22:51:23 | `1085d4060801`（109061） | ok pen 12/20（OR 修复生效） |
| 22:51:30 | `108fd4060801`（109071） | ok pen 11/20；r2847 链 6 节点、属性 0.38/0.19/0.19/0.33 |
| 22:51:45 | `1099d4060801`（109081） | ok pen 10/20，end=False |
| 22:51:57 | `10a3d4060801`（109091 终点） | ok pen 9/20 **curveEnd=True** → 3654 `…08011001`（25B）→ r2849 结束弹窗：消耗 8、激活 9 节点、+0.57/+0.38/+0.57/+0.52% |
| 22:52:13 | 点击继续 | 关闭结果弹窗 → 回装备详情（r2850）：雕纹区 4 槽「未解锁」⚠️ |
| 22:52:29 | 再点雕纹 | `PopupBox_EquipageCarveExchange` 显示「免费继承」（上赛季已解锁 1 次…，r2851） |
| 22:53:21 | `3698 seq=73 body=2 0801` | 仅通用空回 3699（21B）；r2852 客户端打开结果弹窗（消耗 11=maxPen- pen、激活 8 节点、属性同前）→ 继承未生效 ⚠️ |
| 22:55:37+ | 恢复干净存档 → 默认重启 → 回主城 | r2854 干净主城（势力 2,675/领地 0/0）；存档 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036 |

完整服务端日志见 `analysis/r177_curve_live_log.txt`（43 行，窗口 22:39–22:56）；每次操作后 `adb logcat` 过滤 `attempt to|LUA.*nil` 均无命中（除阶段 A 的 Menu:442/453，修 attrGroup 后不再出现；Menu_Lord 关闭时的 ReturningPlayerMgr:60 为既有无关日志）。

## 3. 服务端改动

- `server/equip_curve.py`：
  - 新增 `_ATTR_SLOTS`、`attr_group_for(quality)`、`_last_active(active, points)`；
  - `start_curve`：pointState 写**全部地图节点**（state=0 + 预计算 effect）；`arm["attrGroup"]` = 4 行属性组；
  - `curve_point`：前置校验改 OR 语义（`last_active ∈ pre`，否则 POINT_LOCKED 带 last_active 日志）；激活置 `state=1`；effect 写入；`cur_effect`/`totalEffect` 仅汇总激活节点；`curveEnd` 判定 = 终点 / 无“pre 含最后激活节点”的未激活后继 / 无刀；缺失 attrGroup 时兜底补写；模块 docstring 同步 R177 规则与自建边界。
- `server/tests/test_protocol.py`：
  - `Round176CurveTests` 断言同步为“全节点 pointState + attrGroup”：StartCurve 后 pointState 19 条（起点/111021/终点 111091 状态与 effect、totalEffect 空）、attrGroup 4 行且 552 field6 解码 `(1,40101)(2,40102)(3,40201)(4,40301)`、落盘 4 行；激活后 111021 state=1、totalEffect=激活 effect、552 pointState 19 条；
  - 新增 `test_curve_chain_or_pre_and_curve_end_round177`：图 2 链路 `102021→102032(pre=[102021,102022,102023] OR)→102042→102051(pre=[102041,102042] OR)→102061→102071(pre=[102061,102062,102063] OR)→102081→102091(kind=2)`；中途“回头”102022 被拒 POINT_LOCKED；逐步 pen 15→7、active 数、curveEnd 仅在终点为 True、totalEffect=激活 effect 之和、落盘/552 同步。
  - **224 → 225 项测试 OK**（`python -m unittest discover -s server\tests`）。

## 4. 自建规则 ⚠️ 与边界（不称全闭环）

- 自建：地图随机 1..12；赠 `penNum=random(13,20)`（上限 20，虚拟计数不扣 25036）；激活必成功（官方 f7 概率/失败提升未用）；属性 attId/档位/品质→cost 行映射；`prePoint` OR 语义按客户端行为实现；属性组 4 行固定映射（attGroupId 1..4 → q*10000+101/102/201/301）。
- **未闭环 ⚠️**：`UnlockMilestoneCurveTimes(3698)` 免费继承/`unlockedTimes`、`ChooseCurveProperty(3651/3652)` 属性组切换（`PopupBox_EquipageCarveReplace` 脚本未在 r176mem，未实机）、详情页雕纹区「未解锁」展示（unlockedTimes=0）、雕纹结束后的二次开雕/次数上限/冷却/赛季继承、英雄属性加成数值（totalEffect 已落盘，未做英雄面板/战力联动验证）；符文石 3678–3687、3607 ForgeArms 未做。
- 测试前置注入：R175 装备测试档（6 件装备 200050/051/052/053/055/056 + 碎片 + 25034=2000/25035=500/25036=50）+ R177 雕纹测试档（arm1 旧 curveInfo 清空）；收尾已恢复 `analysis/_save_before_r173.json` 干净存档（r2854）。

## 5. 证据/文档

- 日志：`analysis/r177_curve_live_log.txt`（43 行，22:39–22:56）。
- 截图（`docs/screenshots/`，866 起）：866 r2839 地图 9 初始 4 属性行/17 刀；867 r2840 首节点激活 谋略防御 +0.14/4%；868 r2846 重启后重开地图状态保持；869 r2847 主链 6 节点属性累计；870 r2849 雕纹结束结果弹窗（消耗 8/9 节点/+0.57 等）；871 r2850 回到详情 4 槽「未解锁」⚠️；872 r2851 免费继承弹窗；873 r2852 3698 后结果弹窗；874 r2854 干净主城。
- 文档：清单 D16 / §CS Round 177、README §148、update-record §173；既有 D10 R169“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”与 D16“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”口径保持。
- 下一批：D16 剩余——`ChooseCurveProperty 3651/3652`（触发并转储 `PopupBox_EquipageCarveReplace`）、`UnlockMilestoneCurveTimes 3698` 免费继承/`unlockedTimes`、详情页雕纹区展示、二次开雕/次数上限/冷却 → 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
