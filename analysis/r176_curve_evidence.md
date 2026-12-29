# Round 176（2026-12-29）：D16 雕纹 Curve 起步——3649 StartCurve→552+3650（地图实机渲染）+ 3653 CurvePoint→3654（节点激活/青石刻刀）【部分实机 ⚠️ 未闭环】（222→224 测试）

## 0. 结论（如实：部分实机，未称闭环）

- **已打通部分 ✅**：装备详情「雕纹」→ `PopupBox_EquipageCarveExchange`（当前雕纹次数 0 / 消耗 熔火石 100+乌金陨铁 20 / 「进入雕纹」）→ 实抓 **`3649 StartCurve body=2 0801`** → 服务端扣材料、随机选图、赠 13~20 青石刻刀、写 `curveInfo` → **`[552, 3650]`**（顺序必须 552 先于 3650）→ `Menu_EquipageCarve` **正常打开并渲染雕纹地图**（标题/节点图/连线概率/终点水晶/左下“N/20 青石刻刀”/右下属性汇总；地图 3/4/7/10/11/12 实机，r2826/r2831）。
- **节点激活协议实机 ✅（服务端效果真实）**：点击节点 → 实抓 **`3653 CurvePoint body=6 108ec4060801`**（map7, {1:armId=1, 2:pointId=107022}）、**`10efa4060801`**（map3, pointId=103023）→ 校验前置/未激活/penNum → 扣 1 刀、写 `pointState`（state=1）、汇总 `totalEffect` → **`3654 {1:success}`（23B）+ 552**；界面显示青石刻刀 15/20、已点节点点亮且连线概率刷新为 100%/后继 60%（r2830）。存档/552 `curveInfo(4)` 正确落盘。
- **未闭环 ⚠️（核心缺陷）**：激活节点后 552 刷新时客户端抛 `Pan_EquipageCarveItem.lua:78: attempt to index a nil value (field 'attr')`（in `SetStates`；每点一次节点/每次 552 刷新触发；r2830 界面仍可显示但激活节点自身的属性标签未渲染）。已定位到客户端 `SetStates(state, succAddition, effectId)` 读取 `attr` 结构（`GetAttrCfg` 用 `pointCfg.rank` 推导 attId；`self.attr` 期望某结构），本轮尝试 state=0/1/2 与空 effect 均未对齐 → **雕纹属性数值/节点属性展示、结束雕纹奖励、属性组切换（3651/3652）、3698 里程碑解锁、冷却/次数均未完成**。因此本轮标注为 **雕纹起步部分实机 ⚠️（不称闭环）**，下一轮继续对齐 `SetStates` 属性结构后收尾。

## 1. 协议与配置

- `StartCurve_C2S(3649) {1: armId int64}` → `StartCurve_S2C(3650) {2: mapId int32}` + 552；`CurvePoint_C2S(3653) {1: armId int64, 2: pointId int32}` → `CurvePoint_S2C(3654) {1: success bool, 2: curveEnd bool}` + 552；`ChooseCurveProperty(3651/3652) {1:armId,2:propId,3:subsId}`、`UnlockMilestoneCurveTimes(3698/3699) {1:armsId}` 未实现。
- 552 `proto_HeroArms.curveInfo(4)`（proto_CurveInfo）：`{1: effects, 2: curveTimes, 3: totalEffect{1:curveIdx,2:attrs[{1:attId,2:attVal double}]}, 4: totalCurveCosts[{1:itemId,2:num}], 5: currentCurve{1:mapId, 2:pointState[{1:pointId,2:state,3:succAddition,4:effect}], 4:effect, 5:penNum, 7:maxPenNum}, 6: pefectCurveInfo, 7: unlockedTimes}`。**现所有 arm 恒发 curveInfo(4)**（无数据时 `currentCurve.mapId=0/penNum=0/maxPenNum=0/totalEffect` 空）：`Menu_EquipageCarve.OnUserAttrNtf:706` 直接读 `carveInfo.currentCurve`，缺失即 nil 异常。
- 配置 `server/arms_curve.json`（`analysis/r176_build_curve_config.py` 由 ArmCurve*.pbin 生成）：`maps` 20（1..12,31..34,51,52,98,99）；`points` 374 个（map 1..12 各 19/16 个；字段 pointId/col/kind(0 Start/1 Common/2 End)/pre/attrBits/f6/f7/slot；map11 例：111011→111021/111023→111031/111032→…→111091 终点）；`attrs` 20（4 组×5 属性，如 10101 武力攻击/10201 武力防御/40101 等，f7/f8 系数）；`pointAttrs` 20（档位 0..3 值与描述，如 10101：0.0005/0.0008/0.001/0.001）；`costs` 4 行（q1 熔火石300 起？行1/2 仅熔火石 100…；行3/4 熔火石100+乌金陨铁20 起，逐档 200+40…600+120）；`milestones` 4 行；`randomMaps` 1..12；`costRowByQuality {1:1,2:2,3:3,4:4,5:4}`。

## 2. 服务端改动

| 文件 | 改动 |
| --- | --- |
| `server/arms_curve.json` | 新增（`analysis/r176_build_curve_config.py` 生成）。 |
| `server/equip_curve.py` | 新增：`load_curve_config()`/`arm_quality()`/`start_curve()`/`curve_point()`/`_point_effect()`。`start_curve`：校验 arm、已在雕纹中 CURVE_IN_PROGRESS、按品质行+curveTimes 档扣材料（不足 ITEM_NOT_ENOUGH 不扣）、随机 mapId 1..12、`penNum=random(13,20)`/`maxPenNum=20`、`curveTimes+1`、`totalCurveCosts` 累计、`currentCurve.pointState=[{startPoint, state:0}]`（起点 state=0）。`curve_point`：校验 map/point 存在、未激活、pre 全部已激活（否则 POINT_LOCKED）、penNum>0（否则 NO_PEN）；扣 1 刀、写激活节点 `{pointId, state:1, succAddition:0, effect:[{attId,attVal}]}`（attId=品质*10000+槽偏移、值取档位）、`currentCurve.effect` 与 `totalEffect` 汇总；`curveEnd` 判定（终点 kind=2 或无后继/无刀）。 |
| `server/player_data.py` | 新增 `_curve_effect_bytes()`/`_curve_info_bytes()`；`_hero_arms_info` 恒发 `curveInfo(4)`。 |
| `server/game_logic.py` | 新增 3649 分支（失败 3650 errorCode=1 不改档；成功 `[552, 3650]`，日志 `StartCurve ok armsId=… confId=… quality=… mapId=… curveTimes=… cost=… pen=…/… startPoint=…`）；3653 分支（失败 3654 `{1:false}` errorCode=1 不改档；成功 `3654 {1:true[,2:true]}` + 552，日志 `CurvePoint ok …`）。 |
| `server/tests/test_protocol.py` | 新增 `Round176CurveTests` 2 项（+`equip_curve` import）。 |

## 3. 实机过程（22:12–22:33，图 863–865；装备/材料为测试前置注入）

1. **修复前**：22:13:53 `3649 seq=33 0801` → generic-empty 3650 → `Menu_EquipageCarve` 报 `currentCurve nil`（r2797 前一轮已见）。
2. **顺序问题**：先回 `[3650, 552]` → 客户端 `Menu_EquipageCarve.lua:261 pointCfg nil`（3650 到达即开菜单，552 未处理）；改 `[552, 3650]` → 地图可读，但 `pointState` 缺失/空数组时 `RefreshCarveMap` 提前返回导致 `self.pointStates` nil → 点节点报 `Menu_EquipageCarve.lua:652 pointStates nil`；起点 `state=1` 入 pointState 后 `RefreshCarveMap` 正常但 `Pan_EquipageCarveItem:78 attr nil`。
3. **地图渲染**：22:19:15 map11（13/20，起点 111011）；22:20:44 map4（13/20）；22:23:24 **map12（16/20，r2826 无报错、完整节点图）**；22:25:57 map10（14/20）；22:27:12 map7（16/20）；22:30:48 map3（15/20）。`StartCurve ok … cost={25034: 100, 25035: 20}` 每次正确扣减（2000→…/500→…），`3650 hex …100b/1004/100c/100a/1007/1003`。
4. **节点激活**：
   - 22:27:27 `3653 seq=30 body=6 108ec4060801`（map7, point 107022, pre 107011）→ `CurvePoint ok armsId=1 confId=200050 mapId=7 pointId=107022 pen=15/20 curveEnd=False active=[107011,107022] totalAttrs=[{'attId':40101,'attVal':0.0014}]` → 3654(23B `…0801`)+552；r2830：15/20、已点节点点亮且其连线 100%/后继 60%；同时报 `Pan_EquipageCarveItem:78 attr nil`（SetStates）。
   - 22:29:36 `3653 seq=36 body=6 10efa4060801`（map3 point 103023）→ `CurvePoint ok … pen=13/20 active=[103011,103023] totalAttrs=[]`（空 effect 试验仍 `Pan:78`）。
   - 22:31:04 `3653 seq=32 body=6 10efa4060801`（state=2 试验）→ `CurvePoint ok pen=14/20`，无 Lua 报错但界面未点亮（r2835）；据此确认 **state=1 为激活态**，已回退保留 state=1。
5. **客户端错误（未闭环）**：`Pan_EquipageCarveItem.lua.bytes:78: attempt to index a nil value (field 'attr')`，栈：`SetStates` ← `Menu_EquipageCarve.lua:355 RefreshCarveMap` ← `:417 RefreshUI` ← `:218 InitUIWithParam`；解析 `SetStates`（r176mem 新转储）：读 `self.attr.attId` → `GetAttrCfg` 用 `pointCfg.rank` 推导 attId（`(rank…)*10000+…`）。服务端 `pointState.effect` 按 proto_CurveAttr `{attId, attVal}` 编码与客户端 `self.attr` 期望结构尚未对齐（待下一轮修复）。
6. **r176mem 内存转储**：`analysis/r176_dump_mem.py`（Frida，1GB，23s）→ `analysis/r176mem/arena.bin`（本地，不入库）；新发现 `Menu_EquipageCarve`、`Pan_EquipageCarveItem`、`PopupBox_EquipageCarveExchange`、`CameoUtil` 等脚本，用于核对 `currentCurve.mapId/pointState/penNum/maxPenNum/totalEffect`、`GetArmCurveMapPointConfDataById`、`SetStates`、`RequsetCurvePointA2S`。

## 4. 边界 ⚠️（不得夸大）

1. **雕纹未闭环**：激活节点即触发客户端 Lua 异常 `Pan:78`；节点属性标签不渲染；`totalEffect` 服务端已算但客户端显示/英雄属性加成未验证；无属性组切换（3651/3652）、无里程碑解锁（3698/3699）、无结束奖励/`PopupBox_EquipageCarveResult`（`curveEnd`/EndCarve 未实机）、无“雕纹次数上限/赛季继承/冷却”。
2. **自建规则 ⚠️**：地图随机 1..12（官方选图规则未还原）；赠 13~20 刀/上限 20（文本“兑换13~20个青石刻刀”推得；青石刻刀仅虚拟 penNum，未扣/发道具 25036）；每次激活必成功（官方有失败+概率提升，f7 权重未用）；属性 attId/档位映射自建；品质→cost 行映射自建（行1/2/3/4）；`curveTimes` 每 StartCurve+1，最大 8 档封顶。
3. **实机前置**：装备 6 件+碎片+材料（25034=2000/25035=500/25036=50）为注入（R170/R172/R173 实机可达）；测试多次重跑均从 `_save_before_r175.json` 恢复。
4. **未做**：符文石 3678–3687（R175 仅勘查 `Menu_EquipageCameoMess` 可开）；3607 ForgeArms（无 UI 调用方）；雕纹重置/拓印迁移（R174 原样拷贝 curveInfo/attrGroup；本轮 curveInfo 实机后拓印/重置未联测）。
5. 收尾恢复 `_save_before_r173.json` 干净存档 → 默认重启（22:32:31 重连）→ 主城 r2836；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。

## 5. 证据与文档

- 实机日志：`analysis\r176_curve_live_log.txt`（42 行：22:13 修复前 3649/generic-empty 3650；22:19–22:31 六次 StartCurve ok（map 11/4/12/10/7/3）与 3650；22:27/22:29/22:31 三次 3653/CurvePoint/3654；Login_C2S）。
- 截图（`docs/screenshots/`）：863 雕纹地图干净渲染（map12，16/20 青石刻刀，r2826）；864 节点激活态（map7，已点节点点亮/100%/后继 60%/15/20，r2830；同帧记录 Pan:78 报错）；865 干净主城（r2836）。
- 生成脚本：`analysis/r176_build_curve_config.py`、`analysis/r176_dump_mem.py`、`analysis/r176_update_docs.py`。
- 文档：清单 D16 行/§CS Round 176、README §147、update-record §172、HEADER（保持 D10 R169 口径与 D16 重置口径原文）。
- 单测：`Round176CurveTests` 2 项 → 全量 **224 OK**。

## 6. 下一批

- **D16 雕纹收尾（优先）**：对齐 `Pan_EquipageCarveItem.SetStates` 的激活节点属性结构（`self.attr`/`GetAttrCfg`/`pointCfg.rank` → `effect` 编码或 `perArray` 形状；用 r176mem 脚本与 552 实际字段继续核对）→ 节点属性显示/`totalEffect`/英雄属性；终点 `curveEnd`/`PopupBox_EquipageCarveResult` 奖励；3651/3652 属性组；3698/3699 里程碑；次数上限/冷却。→ 符文石 3678–3687 → **D15** 判定源 → **H7** 其余榜 → **D10** 剩余。
