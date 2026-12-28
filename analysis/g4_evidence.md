# G4 证据（Round 68，2026-12-28）：服务端计时行军 → 到达时刻结算（打野）

## 1. 改动摘要
- `server/hero_hunt.py`：
  - 新增 `MARCH_KEY="marches"`、`MARCH_SPEED=120.0`；`empty_state()` 增加 `"marches": []`；`HuntStore.get` 恢复 `marches` 持久化（重连/重启可恢复 pending march）。
  - `march_cost_time(spawn)`：与 `ForecastMarch(1327)` 的 `costTime` 共用；env `CFDG_HUNT_MARCH_SECONDS` 可覆盖（测试/演示）。
  - `start_march(...)` / `start_attack_march(player, uid, body)`：校验活怪/可用英雄 → 生成 marchId=`_next_march_id` → 写 entry `{marchId,targetEntity,confId,teamPower,heroIds,req,costTime,startedAt,arriveAt,srcX/Y,targetX/Y}` → 落盘 hunt_state；不结算、不杀怪、不给经验。
  - `pending_marches/pending_march_count`；`advance_marches/advance_due_marches`：`arriveAt<=now` 才调用 `resolve_hunt` 结算（经验/道具/首胜/铜币/怪物 dead/kills），生成 `1028/994/1415/552` 通知。
- `server/game_logic.py`（1182 handler）：活怪攻击改为 `start_attack_march` → 立即回 `1183 resultList{1:marchId,2:presetTeamId,3:0}`，不再立即推送 1028/994/1415/552；目标已死/无英雄仍回退即时 `handle_create_march2` 以返回错误应答。
- `server/game.py`：`_tick_loop` 的 1s 唤醒条件增加 `hero_hunt.pending_march_count(uid)>0`；`_tick_once` 调 `advance_due_marches` → 先推通知帧（1028/994/1415），再推 552；日志 `tick: march <id> arrived target=... won=... heroes=... exp=... items=... first=... copper=...`。

## 2. 单测（112 项全绿）
- `test_protocol.EconomyTests.test_change_entity_action_1182_hunt_settlement` 重写为两阶段：1182→仅 `[1183]`（marchId≠monsterId、presetTeam=1、ret=0）；`hunt_state.marches` 1 条（marchId/targetEntity/costTime/arriveAt-startedAt=costTime*1000）；早期调用 `advance_due_marches(arriveAt-1)==[]` 且无经验变化；到达时刻 `advance_due_marches(arriveAt)` → outcome.won、march_id 一致、通知含 1028/994/1415/552、怪 dead、marches 清空、经验变化、1028 含 2020/2021/7003、994 含怪物 id。
- 新增 `test_hero_hunt.TimedMarchTests` 2 项：
  - `test_start_march_persists_and_arrival_resolves`（新 HuntStore 实例仍读到 pending march；到期前不结算；到期结算清空/杀怪/通知/升级）；
  - `test_forecast_cost_matches_march_cost_and_env_override`（1327 costTime == march costTime；`CFDG_HUNT_MARCH_SECONDS=3` 同步覆盖）。

## 3. 实机（默认配置；`hunt_state.json={}`；重启服务端+客户端 12:21:5x 登录）
- 世界入口 (112,985) → 跳过视频 (1725,40) → 放大镜 (225,883) → 搜索 (686,688) → `12:22:19.413 1042` → `S2C 1043 (775 bytes)` → 镜头定位 (1304,1337)、怪详情「稀有蛮族 0/5」+「攻击 15」（r613）。
- 点攻击 (1343,284) → `12:22:30.457 1326` → `S2C 1327 (80 bytes)` → `Menu_MarchFloat`（r614：行军时间 **00:00:12**、消耗体力 15、战斗后自动回城、优势明显）。
- 点出征 (1620,1000) → `PopupBox_MarchConfirm`（r615）→ 点确定出征 (719,809) → `PopupBox_Common2_h`“士兵数量差距悬殊…确定强行出征吗？”（r616）→ 点强行出征 (718,794) → 再弹“舰船装配提醒”（r617）→ 点坚持出征 (718,794)。
- **行军开始**：`12:23:17.609 CSHeader type=1182 body=32` → `12:23:17.611 HeroMarch START(1182) march=9700773946101 target=9100000001 conf=211 cost=12s arriveAt=1798431809610 heroes=[14, 18, 16] power=18969` → `12:23:17.612 S2C 1183 (35 bytes) note=change-entity-action+march-started(in 12s)`。
- **行军中**：客户端 `12:23:18.813 Close PopupBox_Common2_h`、`12:23:18.828 Close Menu_MarchFloat`；r618（+2s）、r619（+5s）世界画面停留在 (1304,1337)，怪物仍在、**无可见行军实体/路线/进度动画**（仅服务端计时）。
- **到达结算**：`12:23:30.432 tick: march 9700773946101 arrived target=9100000001 won=True heroes=[14, 18, 16] exp=600 items={2020: 500, 2021: 500, 7003: 30} first=True copper=3000`（tick 在 arriveAt 后 ~0.8s 内命中，1s 唤醒生效）。
- **客户端结果**：`12:23:33.713 Open stack UI, UIName: PopupBox_GetItem2`「恭喜获得」奖励弹窗（首胜 10/30、200/200/500/500，r621）→ 点确认 (955,820) → `12:23:51.896 Close PopupBox_GetItem2` → 怪物从 (1304,1337) 消失、铜币 21.9万→**22.2万**（r622）。
- **存档核验**：`heroes 14:(25,0) 18:(25,0) 16:(20,0)`（+600 exp 各升 2 级，来自 R67 后 23/23/18）；`items 2020=2000, 2021=2000, 7003=95`；`coins['2']=222805`（+3000）；`hunt_state.json`：`kills {211:1}`、`first_kill [211]`、`dead {9100000001:{conf_id:211, respawn_at_ms:...}}`、`marches []`、`march_seq 2`。

## 4. 结论与残留
- **已实机**：1182 不再即时结算；服务端登记 pending march、12s 倒计时、tick 到达时刻结算、奖励弹窗与怪物消失/资源变化在到达后出现；重登/重启 `marches` 可恢复（单测覆盖持久化）。G3b/G3b-kill 打野闭环在计时行军下复验通过（图 219–225）。
- **仅单测**：`TimedMarchTests`（cost 公式一致、env 覆盖、持久化/早到不结算/到期结算）；`_tick_loop` 的 1s 唤醒逻辑本身无单测（实机验证）。
- **未解决（G4 仍 ⚠️）**：客户端行军中无可行的部队实体/行军路线/行军动画（1183 仅回 resultList{marchId,teamId,ret}，未推 MarchInfo/WorldEntity/路线/进度数据）；`撤回 533`、回城行军（回城倒计时/回城实体）、`CreateMarch2 982` 其它 action（采集等）未做；行军路线描边/到达特效未做。G5（真实战斗/战报/多队）未变。

## 5. 复现
`Set-Content server\data\hunt_state.json '{}'` → 默认启动服务端 → 重启客户端 → 主城→世界→跳过视频→放大镜→搜索→攻击→出征→确定出征→强行出征→坚持出征；观察 `server/logs/server.log` 的 `HeroMarch START(1182)`、`S2C 1183 ... march-started(in 12s)`、`tick: march ... arrived`，及客户端在 ~+16s 后弹出奖励弹窗。


## 6. Round 70：客户端可见行军部队实体（WET_Army 实验第一版；G4 仍 ⚠️）

### 6.1 客户端侧依据
- `Outside/Map/Net/OutsideMapNet.lua`：`WorldEntityNtf` → `OnWorldEntityNtf`（`processFullUpdateEntity`/`processChangeUpdateEntity`/`processDeleteInfo`）与 `InViewEntityListNtf` → `OnInViewEntityListNtf` 驱动世界实体；`MapCoreMgr` 对 `WET_Army` 有专门分支（`IsMapEntityInView`/`MapEntityAdd`/`CreateMapEntityIcon`/`GetMapEntityIconByEntityId`）。
- `ResKeywords.pb` 枚举：`WET_PlayerCity=1, WET_Resource=2, WET_RichResource=3, WET_Army=4, WET_Monster=7`；ArmyState：`MS_Moving=1, MS_ReturnHome=6`；MarchAction：`MA_FightMonster=22, MA_Return=6`。`ChangeEntityAction_S2C` 只有 `resultList{entityId,presetTeamId,ret}`（无 march 数据），所以行军实体必须走 `WorldEntityNtf` 推送。
- 官方 `WET_Army` 完整 994 样本本地没有（`analysis/hunt_notes.md`），字段按 `proto_ArmyAttr`/`proto_MoveAttr`/`proto_PositionAttr` 与 monster 组件形状自建近似。

### 6.2 实现
- `server/world.py`：新增 `WET_ARMY=4`、`MS_MOVING=1`、`build_march_world_entity(p, march)`：
  - entityId=marchId；entityType=4；entityCommon{create,0,logic}；propertyOwner=_owner(p)；
  - compatibleComponentMap：`4 army{1:armyId, 4:moveAttr{1:srcPoint,2:dstPoint,5:pathPoint{coordPath{xArray=[sx,dx],yArray=[sy,dy]}},10:startTick,11:endTick,16:targetInfo}, 5:combatAttr{6:combatState=0}, 6:createTime, 9:MS_Moving, 17:presetTeamId, 27:posAttr{1:3,3:position(sx,sy)}}` + `206 positionComponent`。
- `server/hero_hunt.py`：`start_march` entry 增 `presetTeamId`。
- `server/game_logic.py`（1182 行军分支）：`1183` 之后追加 `994 WorldEntityNtf(full=54 + march <id>)`（`alive_world_entities` + `(marchId, build_march_world_entity)`）与 `1415 InViewEntityListNtf(54 + march <id>)`；env `CFDG_MARCH_ENTITY=0` 可关闭；日志 `HeroMarch ENTITY push march=... WET_Army armyState=MS_Moving path=(262100,266500)->(260900,267400) team=1`。
- `server/game.py`（tick 到达）：推 1028/994(删除怪)/1415 后再推 `994 deleteInfo[marchId]`（`build_world_entity_delete_ntf([marchId], MOCR_DEFAULT)`）。
- 单测：`test_change_entity_action_1182_hunt_settlement` 更新为 `[1183, 994, 1415]`，校验 994 full 含 `WET_Army(4)` 实体（entityId=marchId、compatibleComponentMap 含 4 army 与 206 position）、1415 含 marchId 与 monsterId；其余阶段不变。112 项全绿。

### 6.3 实机（两次，均默认配置 + 清 hunt_state）
- **第一次（12:35:32）**：`12:35:32.071 1182` → `12:35:32.073 HeroMarch START march=9700773890711 cost=12s` → `12:35:32.075 HeroMarch ENTITY push march=9700773890711 WET_Army armyState=MS_Moving path=(262100,266500)->(260900,267400) team=1` → `1183 (35B)` + `994 (3749B) full=54 + march` + `1415 (289B) 54 + march`；`12:35:44.561 tick: march arrived won=True exp=600 ... copper=3000`。
  - 行军中截图 r645/r646（图 229/230）：世界地图 (1304,1337) 处出现 **部队 BattleHead**：圆形头像（红环）+ 标签“备军 … [联盟]简玩家名称七个字 … 100K x2”+ 文案 **“前往驾乘中”**；怪物仍在。→ 客户端已把 WET_Army 实体渲染为行军部队。
- **第二次（12:38:18，已补 army.combatAttr(5)）**：`12:38:18.087 1182` → `12:38:18.090 START march=9700773950881` → `12:38:18.092 ENTITY push` → `994 (3753B) full=54 + march` + `1415 (289B)`；`12:38:30.646 tick arrived won=True exp=600 copper=3000` → `12:38:33.863 Open PopupBox_GetItem2` 奖励弹窗（图 232/r652）→ 确认 → `12:39:02.512 Close`、部队标记与怪物都消失、铜币 22.8万→23.1万（图 233/r653）。
- **残留问题（实测）**：
  - Lua 报错：`Outside/Army/Entity/OutsideNormalArmyEntity.lua.bytes:1419: attempt to index a nil value (field 'combatAttr')`；`BattleHeadItemNamePreIcon.lua:25`、`BattleHeadItemBase.lua:86/105` 同类（都指向 `combatAttr` nil）。补 `army.combatAttr(5){combatState=0}` 后仍报 → 客户端读的 `combatAttr` 可能来自其它对象/组件（如 RootAttr 的 self army 数据或 entityData 顶层），需在部队实体加载时新 dump `OutsideNormalArmyEntity.lua` 定位。
  - 铭牌为占位：“简玩家名称七个字”、战力“100K”、“x2” 非真实数据 → 需补 troop/hero/army 属性组件（proto_TroopAttr/hero 列表/combat 数值）。
  - 部队图标停在目标点（r645/r646/r651 位置不变），无路径插值移动/路线描边；未使用 MarchInfo/marchPathPoint 等真实行军表现字段。
  - `撤回 533`/回城行军、`CreateMarch2 982` 其它 action 未做；`_tick_once` 发送删除帧无单测（实机验证）。

### 6.4 证据图
- 229 `docs/screenshots/229-g4-march-battlehead-visible-run1.png`（r645）
- 230 `docs/screenshots/230-g4-march-battlehead-visible-run1b.png`（r646）
- 231 `docs/screenshots/231-g4-march-battlehead-combatattr-attempt.png`（r651，补 combatAttr 后仍显示 BattleHead）
- 232 `docs/screenshots/232-g4-arrival-reward-with-army-entity.png`（r652 到达奖励）
- 233 `docs/screenshots/233-g4-after-confirm-army-and-monster-gone.png`（r653 确认后部队+怪物消失、铜币 23.1万）


## 7. Round 71：mem8 定位 `combatAttr` 来源（ECT_Common_BaseCombat=201）+ 补组件后 Lua 报错消除

### 7.1 新 dump（行军部队实体加载时）
- 以 `CFDG_HUNT_MARCH_SECONDS=120` 重启服务端（forecast/march 均 120s），客户端 pid 46354；`12:42:38.731 HeroMarch START march=9700773957291 cost=120s`，行军中抓 `/proc/46354/maps` → 1GB 匿名 rw-p 区 `0x4885c000000-0x4889c000000`（page=1216724992）→ `analysis/mem8/arena.bin`（1GB，不提交；`analysis/dump_proto8.py` base=0x4885c000000）。
- mem8 含 `@./Outside/Army/Entity/OutsideNormalArmyEntity.lua.bytes`（250 protos）。

### 7.2 客户端反汇编结论
- `OutsideNormalArmyEntity.OnRefresh_combatState`（0x48867dff500 L1410-1499）：`wrap = mgr.outsideArmy.ArmyDataFactory.GetCombatDataWrap(self.mapEntityData)`；为空时 `StaticCombatArmy(wrap)`；随后 `combatAttr = R3.combatAttr; combatState = R3.combatState`（instr 18-19）。→ `combatAttr` 不是 army(4) 组件内字段，而是来自 `mapEntityData` 的作战数据（`ArmyDataFactory` 用组件 `ECT_Common_BaseCombat` 构造）。
- `Outside/Army/Data/OutsideArmyDataBase.RefreshByEntityAttr`（0x48867a94c80 L67-168）常量：`WorldUtil.GetAttrComponent(attr, CfgNs.EntityComponentType.ECT_Common_Move / ECT_Common_Position / ECT_Common_BaseCombat / ECT_Common_Troop / ECT_Common_Group / ECT_Common_Plunder / ECT_Self_Army ...)` → 组件按 EntityComponentType 枚举取值。
- `ResKeywords.pb`：`ECT_Common_BaseCombat=201`（proto_EntityComponentUnion.201=`proto_CombatAttr baseCombatComponent`）、`ECT_Common_Troop=205`、`ECT_Common_Position=206`、`ECT_Common_Move=207`、`ECT_Common_Behavior=208`、`ECT_Common_Group=209`、`ECT_Self_Army=4`。
- 结论：BattleHead/实体报 `attempt to index a nil value (field 'combatAttr')` 的根因=WET_Army 实体缺 `201 baseCombat` 组件（此前仅把 combatAttr 放进 army(4) 内，无效）。

### 7.3 服务端修正（`world.build_march_world_entity`）
- compatibleComponentMap 增补：
  - `201` `proto_CombatAttr{6: combatState=0}`（ECT_Common_BaseCombat → combatAttr）；
  - `205` `proto_TroopAttr{heroes{mainHero: CombatHero{heroId,level}}, mainHeroId, soldiers{id,number,alive}, dressUpAttr={}}`（主将取 march.heroIds[0] 及 player.heroes 等级；士兵取 req soldiers 合计与 player.soldier_counts[0].id；真实数据）；
  - `207` `proto_MoveAttr`（与 army.moveAttr 同：srcPoint/dstPoint/pathPoint/startTick/endTick/targetInfo）。
- 保留 `4 army`（armyId/moveAttr/combatAttr/createTime/armyState=MS_Moving/presetTeamId/posAttr）与 `206 position`。

### 7.4 实机复测（默认 12s 行军；清 hunt_state；客户端重启 12:45:2x）
- `12:45:50.415 1326→1327`、`Menu_MarchFloat`；出征→确定出征（`12:46:04.097 Close PopupBox_MarchConfirm`）→ 强行出征（`12:46:11.119 Open PopupBox_Common2_h`）→ `12:46:16.912 CSHeader 1182` → `12:46:16.914 HeroMarch START march=9700773939121 target=9100000001 conf=211 cost=12s heroes=[14,18,16] power=22819` → `12:46:16.915 HeroMarch ENTITY push march=9700773939121 WET_Army armyState=MS_Moving path=(262100,266500)->(260900,267400)` → `1183/994(full=54+march)/1415(54+march)`。
- `12:46:18.112 Close PopupBox_Common2_h`、`12:46:18.128 Close Menu_MarchFloat`；**logcat 仅剩 `COCRaidMgr.lua:224 attempt to index a nil value (local 'playerRaidScene')`（与本实体无关的既有报错），`OutsideNormalArmyEntity.lua:1419 combatAttr nil`、`BattleHeadItemNamePreIcon.lua:25`、`BattleHeadItemBase.lua:86` 全部消失**。
- `12:46:29.027 tick: march 9700773939121 arrived won=True exp=600 items={2020:500,2021:500,7003:30} copper=3000` → `12:46:32.246 Open PopupBox_GetItem2` 奖励弹窗（图 235/r671）。
- **但**：行军中截图 r670（约 12:46:26，图 234）中世界地图 (1304,1337) **未见部队 BattleHead/部队图标**（R70 未补 201 时同一时刻可见 BattleHead“前往驾乘中”，但伴随 Lua 报错）。
- 判断：补齐 `ECT_Common_Move(207)`/`baseCombat` 后，客户端 `OnRefresh_combatState`/`OnRefresh_moveComponent` 正常执行；BattleHead 可见性可能受 `combatState=CS_None`、`ButtleHead` 条件（`CanShowBatttleHead`/`ArmyUIState`）或 moveAttr 位置/时间基数（gameTick vs startTick/endTick）影响，需下一轮继续定位（可先只补 201、不补 207 做对照；或设 combatState=CS_Fighting/补 enemyEntityId/display）。

### 7.5 结论
- **已实机**：`combatAttr` 来源已由 mem8 反汇编确认并修复，`combatAttr nil` 与 BattleHead 相关 Lua 报错消除；军马到达结算/奖励正常（图 235）。
- **未解决（G4 仍 ⚠️）**：行军中部队可见表现（r670 无头像/路线）、行军路线描边与位置插值、真实铭牌（需 troop/hero 与 name 映射验证）、撤回 533/回城、982 其它 action。
- 证据图：234 `docs/screenshots/234-g4-r71-mid-march-errors-clean-no-head.png`（r670）、235 `docs/screenshots/235-g4-r71-arrival-reward.png`（r671）；R70 可见 BattleHead 图见 229–233。


## 8. Round 72：对照实验——保留 `201 baseCombat + 205 troop`、去掉 `207 move`：BattleHead 可见（真实玩家名）+ 报错消除

- 假设：R71 补 `207 move` 后客户端 `OnRefresh_moveComponent`/位置/UI 状态改变了实体表现（R71 r670 未见头像；R70 无 201 时可见但有报错）。
- 实验：`world.build_march_world_entity` 的 compat 只保留 `4 army` + `201 baseCombat{combatState=0}` + `205 troop`（真实主将 14/等级、士兵 101001003×1500）+ `206 position`，**去掉 `207 move`**（army(4) 内仍带 moveAttr/posAttr）。单测 112 项全绿（1182 断言仅校验 4/206）。
- 实机（默认 12s；清 hunt_state；12:49:3x 重启客户端；pid 47833）：
  - `12:50:00.731 1326→1327`、`Menu_MarchFloat`；出征 (12:50:10) → 确定出征（12:50:13 关闭 MarchConfirm）→ 强行出征（12:50:20.533 弹出）→ 坚持出征（12:50:27.5 关闭）→ `12:50:26.339 CSHeader 1182`（自动计时 3s 生效）→ `12:50:26.341 HeroMarch START march=9700773933391 target=9100000001 conf=211 cost=12s arriveAt=1798433438339 heroes=[14,18,16] power=23169` → `12:50:26.342 HeroMarch ENTITY push ... WET_Army armyState=MS_Moving` → `1183/994(full=54+march)/1415(54+march)`。
  - **行军中 r681（图 236，约 1182 后 3s）**：世界地图 (1304,1337) 怪物处出现 **部队 BattleHead**：圆形头像（红环）+ 下方 **真实玩家名“本地领主”**；**logcat 无 `combatAttr nil`、无 BattleHeadItemNamePreIcon/BattleHeadItemBase 报错**（仅既有无关 `COCRaidMgr.lua:224 playerRaidScene nil`）。
  - **r682（图 237，约 1182 后 8s / 到达前 ~5s）**：该 BattleHead 不再显示（画面只有怪物/资源与玩家城）；→ 行军中头像可见性是**短暂/间歇**的（约 3s 时可见、8s 时不可见），需继续定位（可能是 `ArmyUIState.Name`/刷新节流或 `moveAttr` 缺失导致的状态切换；R70 有 moveAttr 时“前往驾乘中”铭牌可长期显示但有报错）。
  - **到达**：`12:50:39.339 tick: march 9700773933391 arrived won=True heroes=[14,18,16] exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000` → `12:50:42.612 Open PopupBox_GetItem2` 奖励弹窗 → 确认（`12:51:06.279 Close`）→ r684（图 238）：怪物消失、无部队图标残留；存档 `heroes 14:(30,0) 18:(30,0) 16:(30,0)`、`coins['2']=237805`（+3000）。
- 结论：**去掉 207 后 BattleHead 可见且带真实玩家名“本地领主”、无 Lua 报错、到达结算/删除正常**（相对 R71 的“报错消除但不可见”与 R70 的“可见但报错”均有改善）；但可见性仅短暂（r681 可见 → r682 不可见）、无路线描边/移动插值、无“前往驾乘中”等行军文案、撤回 533/回城未做 → **G4 保持 ⚠️**。
- 证据图：236（r681 可见+真实名）、237（r682 稍后不可见）、238（r684 确认后怪/部队消失、英雄 30 级）。

## 9. Round 74：BattleHead 持续可见 + 白色行军路线（CS_Fighting + enemyEntityId）

### 9.1 精确时序复核（R72 “短暂可见”的结论修正）
- 用 `date +%H:%M:%S` 打点逐张截图（设备时间）复核 R72 模式（201+205、无 207、combatState=0）：
  - `13:06:28.198 HeroMarch START march=9700773951981 cost=12s`（arriveAt=13:06:40.198，tick 到达 13:06:40.546）。
  - r710（约 13:06:31.3，1182+3.1s）：BattleHead 可见（头像+“本地领主”）。
  - **r712（约 13:06:36.3，1182+8.1s）：BattleHead 已消失**（仍在行军中，到达前 ~4s）。
  - r715（约 13:06:44，已到达）→ 奖励弹窗（13:06:43.796 Open）。
  - → 监督判断正确：`ArmyUIState.Name` 状态的名牌只显示数秒（约 3~5s）后自动隐藏；R72 r682 约为 +8s 亦属此现象（非到达后）。
- 客户端枚举（`ResKeywords.pb`）：`CombatState: CS_None=0, CS_Fighting=1, CS_Defeated=2, CS_Finish=3`。

### 9.2 修正：给行军部队设置战斗态 + 敌方目标
- `world.build_march_world_entity`：`combat = proto_CombatAttr{6: CS_Fighting(1), 7: enemyEntityId=march.targetEntity, 10: firstEnemyEntityId=march.targetEntity}`，同时放入 `4 army.combatAttr(5)` 与 `201 baseCombat`。
- 依据 `OutsideNormalArmyEntity.OnRefresh_combatState`：`combatState==CS_Fighting` 时走 `CanShowBatttleHead` → `SwitchUIState(ArmyUIState.Battle)`，不再因 Name 模式定时隐藏；且 `moveAttr` 仍只在 army/posAttr（无 207）。
- 单测 114 项全绿（1182 断言未变；仅 4/206 兼容断言）。

### 9.3 实机（两次，默认 12s；清 hunt_state；13:08/13:11 重启客户端）
- **Run A（13:09）**：`13:09:32.374 1182` → `HeroMarch START march=9700773893741 target=9100000001 cost=12s power=23xxx` → `ENTITY push WET_Army MS_Moving` → `13:09:44.653 tick: march arrived won=True exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000` → `13:09:47.913 Open PopupBox_GetItem2`。
  - r720（约 13:09:41.5，**1182+9.1s**，图 241）：**BattleHead 持续可见**（红环头像 + 血条 **1500** + 名称“本地领主”），并有**白色行军路线**从左侧（城方向）连到部队头部。
  - r721（约 13:09:42.5，**+10.1s**，图 242）：头像+血条+路线仍在。
  - r723（约 13:09:45.3，**+12.9s**，到达 tick +0.6s，图 244）：BattleHead 与路线消失（部队到达怪物点，画面中央出现我方部队单位），随后奖励弹窗结算。
- **Run B（13:12）**：`13:12:08.146 1182` → `HeroMarch START march=9700773951471 cost=12s` → `13:12:20.938 tick arrived won=True exp=600 copper=3000` → `13:12:24.214 Open PopupBox_GetItem2`。
  - r731（约 13:12:19.3，**1182+11.2s**，到达前 ~1.6s，图 243）：头像+血条 1500+“本地领主”+ 白色路线仍在。
  - r730（+9.3s）同见；r733 之后（+14s 后）部队/路线消失、奖励弹窗。
- 日志：仅既有无关 `COCRaidMgr.lua:224 playerRaidScene nil`，无 `combatAttr nil`/BattleHead 报错。
- 说明：截图 shell 时序使本次最早截图落在 +9.1s；+1~+8s 未逐秒截图（R72 无战斗态在 +3.1s 可见；本模式 +9.1/+10.1/+11.2s 均可见，覆盖行军中后段至到达前）。

### 9.4 结论与残留
- **已实机**：行军中后段 BattleHead 持续可见（头像+血条 1500+真实玩家名“本地领主”），白色行军路线出现；到达 tick 后头像/路线消失、到达结算与奖励正常；无 `combatAttr` Lua 报错。
- **残留（G4 仍 ⚠️）**：① 部队头部/图标固定在目标点（r720/r721/r731 位置相同），未见沿路线的位置插值移动动画；② 路线仅为从城方向到部队的白色直线（是否随移动更新/真实路径点未验证，未使用 marchPathPoint）；③ 撤回 533/回城行军、`CreateMarch2 982` 其它 action 未做；④ 早期 +1~+8s 未逐秒取证；⑤ 战斗态标签/“前往驾乘中”行军文案未出现（当前为战斗态 UI 血条 1500）。
- 证据图：241（r720 +9.1s）、242（r721 +10.1s）、243（r731 +11.2s）、244（r723 到达后）。

## 10. Round 76：207 ECT_Common_Move 插值实验（默认回退）+ 行军注册 marchInfo/armies（点选仍 Cant find army）

### 10.1 207 ECT_Common_Move 实机（CFDG_MARCH_MOVE_COMPONENT=1）
- 代码：`world.build_march_world_entity` 在 compat 追加 `207 ECT_Common_Move = proto_MoveAttr`；`pathPoint` 完整化：`coordPath{zoneId, xArray=[sx,dx], yArray=[sy,dy]}` + `moveTickOffset=[0,dur]`；`targetInfo{targetId=monster, targetType=WET_Monster, targetPos=dst}`；仍保留 4/201/205/206。默认 `CFDG_MARCH_MOVE_COMPONENT=0`（回退 R74 状态），`CFDG_MARCH_START_PAD_MS`/`CFDG_MARCH_END_PAD_MS` 为调试旋钮。
- **Run A（13:23，默认 12s，无 pad）**：`13:23:29.056 1182` → `HeroMarch START march=9700773960561 cost=12s` → `13:23:41.064 tick arrived`；r750（约 +7.4s，图 249）/r752（+10.2s）/r753（+11.5s，图 250）与到达后 r755（图 251）：**3D 兵模型 + 白色选中环 + 蓝色“3”徽标 + 橙色目标标记**出现，但 **BattleHead（头像/血条/名字）不可见、白色路线不再出现、部队位置在 +7.4s~到达后完全相同（未沿路线移动）**；无新增 Lua 报错（仅既有 `COCRaidMgr.lua:224`）。
- **Run B（13:26，`CFDG_MARCH_END_PAD_MS=3600000` 把 endTick 外扩 1h）**：`13:26:54.577 1182` → `march=9700773915781` → `13:27:07.281 tick arrived`；r760（+7.8s）/r762 等仍为同一静止位置 → endTick/gameTick 窗口不是位置固定的原因；pathPoint 解析/位置刷新路径待另查。
- **回退**：`CFDG_MARCH_MOVE_COMPONENT` 默认 0；13:33 实机 r770（图 252，R74 模式）仍见 BattleHead+白色路线并正常到达（`13:33:26.082 1182` → march=9700773930831 cost=12s → `13:33:38.924 tick arrived`）。→ 207 实验保留为可选，不改变已验收默认行为。

### 10.2 行军注册（userAttr.marchInfo 48 + sceneUserAttr.armies 4）
- 现象：点选行军中部队/头像 → 客户端日志 `Cant find army, entityId: <marchId>`（13:44:05.796 / 13:48:42.512 / 13:55:13.129），不弹行军面板；撤回/回城按钮不可达。
- 客户端数据源（mem8）：`ArmyDataUtil.GetArmiesData` 读 `mgr.userAttr.query.sceneUserAttr.armies:Get()`；`OutsideNormalArmyEntity.OnArmySelect`（0x48868623100）调用 `UtilArmyEntity.IsMyselfArmyById`、`StaticGetArmyPos`、`ui:OnArmySelect`；`Cant find army` 字符串不在 mem8/mem9 Lua 堆（疑 native/C# `StaticGetArmyPos` 或 army 注册表）。
- 实现：`player_data._march_info` → `userAttr.marchInfo(48 proto_PlayerMarchInfo)`（`march_is_cleared` 4001 + `proto_March{id=marchId, generals=[14,18,16], soldiers=[{101001003,1500,alive 1500}], active=1, category=0, action=22 MA_FightMonster}`）；`player_data._self_army_attr` → `sceneUserAttr.armies(4 proto_SelfArmyAttr)`（`armies_is_cleared` 4004 + `{id, armyAttr{armyId, armyState=MS_Moving, posAttr}, actionType=EA_FightEntity}`）；1182 回复序列变为 `[1183, 552(marchInfo +march), 994, 1415]`；到达后 tick 的 552 清空（is_cleared）。单测：`test_protocol` 1182 用例更新（顺序 + marchInfo/armies 断言 + 到达后清空），**114 项全绿**。
- 实机：`13:48:28.297 S2C 552 (6740 bytes) RootAttrNtf(marchInfo +march 9700773952871)`、`13:54:58.914 S2C 552 (6788 bytes)`；但 13:48:42.512 / 13:55:13.129 点选仍报 `Cant find army, entityId: 9700773952871/9700773959071` → **仅 marchInfo/armies 不足**；撤回 272/279、回城 533/534 未实现、未实机。
- 取证工具：新增 mem9（`CFDG_HUNT_MARCH_SECONDS=120` 期间点选部队后抓 1GB Lua 堆，base `0x3de86000000`；`analysis/mem9/arena.bin` 本地、不提交）；从设备提取完整客户端 Lua `*.tba` 包（`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/bundle/lua`，175 文件 20MB → `analysis/lua_tba/`，本地、不提交；多数 tba 为混淆容器，未解码）。

### 10.3 结论与残留
- G4 仍 ⚠️：默认 R74 模式（BattleHead 持续可见+白色路线）保持；207 插值/移动未成功；撤回/回城协议 272/279、533/534 未实现（RecallMarch/ReturnMarch C2S/S2C schema 在 `apk_net_pb` 缺失，mem8 仅 ReqResFunc 表项）；点选部队 `Cant find army` 未解（疑 native）。
- 下一步：定位 `Cant find army` 的 native 查询（或补全 army 注册/阵营数据）；用 mem9/tba 找行军面板与撤回/回城入口；继续 pathPoint/插值。

## 11. Round 77：tick 域修正（ms//20）+ 207 默认 → 部队沿路线真实移动/BattleHead 随行；撤回 1182 EA_Return 处理（单测）

### 11.1 根因：moveAttr tick 域错误（mem8 + 官方样本）
- 客户端 `mgr.time.gameTick = serverUTCTsInMs / defalutMsPerTick(20)`（`TimeMgr` L95-123/L129-175）；官方 `552_013`：`statusStartTimeMs=1797353780442`、`statusStartTick=89867686836`、`defalutMsPerTick=20`；官方怪物 `startTick=89918910560/endTick=89918910947`（约 epoch_ms/20）。
- 服务端此前把 epoch ms（~1.79e12）写进 `moveAttr.startTick/endTick`（R70 起），客户端 `gameTick≈8.99e10 << endTick` → 永远“移动中”、插值进度为负 → 位置固定在目标点；`207` 的 `OnRefresh_moveComponent` 永远走 `OnMoveBegin`（且 R74 无 207 时头部由战斗目标锚定）。这也解释了 R76 Run B 把 endTick 外扩 1h 无效。
- 坐标域（置信高）：`pathPoint.coordPath.xArray/yArray` 填世界坐标（262100/260900，如官方怪物 74500 与 xArray=[74396,74556] 同域），不是格子 1304；`moveTickOffset` 与 xArray 等长才采用，单位 tick，2 点填 `[0, endTick-startTick]`。
- 修正（`world.build_march_world_entity`）：`start_tick = startedAt//20`、`end_tick = arriveAt//20`、`now_tick = now_ms//20`；`moveTickOffset=[0, end_tick-start_tick]`；`cur` 覆盖时窗口收窄为 `[now_tick-50, now_tick]`（tick）。**207 `ECT_Common_Move` 改为默认启用**（`CFDG_MARCH_MOVE_COMPONENT=0` 回退 R74）；994 逐秒位置推送改为可选默认关闭（`CFDG_MARCH_POSITION_UPDATES=1` 开启；避免覆盖 endTick=now 触发 OnMoveEnd）。

### 11.2 实机 Run A（207 开 + 修正 tick；`CFDG_MARCH_POSITION_UPDATES=0`；14:08 重启）
- `14:09:00.637 HeroMarch START(1182) march=9700773876351 target=9100000001 conf=211 cost=12s arriveAt=1798438152635` → `14:09:13.098 tick: march arrived won=True exp=600 copper=3000`。
- **r820（约 14:09:05.3，+4.7s，图 253）**：3D 蓝甲士兵+骑兵+**BattleHead“本地领主”/1500** 位于右侧（约 preview x≈1480），**绿色虚线行军路线**从部队连向目标点（橙色剑标）；**r823（+8.5s，图 254）** 部队/BattleHead 移到 x≈1210，绿色路线缩短；**r825（+10.6s，图 255）** 移到 x≈1100；**r827（+12.9s，图 256）** 到达目标点（与目标重合、绿色路线消失、BattleHead 仍在部队上方）。
- 日志仅既有 `COCRaidMgr.lua:224`；无 combatAttr/BattleHead/移动相关 Lua 报错。**位置/路线随多个时间点变化，BattleHead 随部队移动**（Round 76 的“207 隐藏 BattleHead/位置固定”由 tick 域错误导致，已纠正）。

### 11.3 实机 Run B（默认配置：207 开、994 位置推送关；14:11 重启）
- `14:11:47.955 HeroMarch START(1182) march=9700773949531 cost=12s arriveAt=1798438319953` → `14:12:00.384 tick: march arrived won=True exp=600 copper=3000` → `14:12:01.888 Open PopupBox_GetItem2`。
- **r830（约 14:11:52.3，+4.5s，图 257）**：部队+BattleHead 在右侧 x≈1460-1480，绿色虚线到目标；**r834（约 14:11:55.8，+9.0s，图 258）** 移到 x≈1200；**r838（约 14:12:00.5，到达时刻）** BattleHead/绿色路线消失、部队位于目标点（相机/坐标 1305,1336），随后奖励弹窗。
- 行军中右上角出现**头盔+“!”图标**（r810/r820/r830 等；R74/R76 无）→ 疑与 `sceneUserAttr.armies(4)`/`marchInfo(48)` 注册或正确 tick 后的行军 HUD 有关；点 (1821,259) 未打开 UI。

### 11.4 撤回/回城（Round 77 实现，仅单测）
- 客户端“回城/撤回”经 **1182 `ChangeEntityAction` actionType=EA_Return(7)**（`EA_Retreat=5` 同义），`entityList[{1:entityId=marchId, 2:presetTeamId}]`（`Float_ArmyOptionBtn` L729-942/L1235-1530 `ArmyReturn`；`Register_MapEntityInfo` → `ChangeArmiesAction(ids, EA_Return)`）；272 RecallMarch/533 ReturnMarch 在 1.28 Lua 业务层零调用，仅 ReqResFunc 自动生成表项，schema 缺失。
- 服务端：`hero_hunt.cancel_marches(player, uid, march_ids)` 移除 pending march（落盘，不结算/不杀怪/不发奖励）；`game_logic` 1182 `action_type in (7,5)` → 回 `1183[resultList:{entityId=marchId, presetTeamId, ret=0}]` + `994 deleteInfo(marchId)` + `1415`（去 marchId）+ `552`（marchInfo/armies 清空）；无匹配 pending 时回 `1183 ret=0 noop`。`test_protocol.test_change_entity_action_1182_recall_cancels_march` 覆盖（含到达时刻不结算、无经验/无奖励）。
- 实机触发未完成：两次行军中点选移动部队均未命中（14:15:06 点 (1640,560) 为 +8s 时已移走的位置；14:17:20/22 点 (1620,400)/(1480,400) 亦偏移）→ 无 `Cant find army`、无 UI、无 1182 action 7 请求；**撤回/回城 UI 实机未验收（仅单测）**；回城行军动画未做（瞬间删除部队实体）。

### 11.5 结论与残留
- 已实机（G4）：正确 tick + 207 下部队沿路线移动、绿色路线随移动更新、BattleHead/3D 部队随行、到达后消失+结算+奖励正常（图 253–258）。
- 仅单测：撤回/回城 1182 EA_Return 处理（取消 pending、1183/994/1415/552、不结算、noop）；位置插值函数与实体 cur 覆盖（115→116 项）。
- 残留（G4 仍 ⚠️）：撤回/回城 UI 实机未通（点选部队未命中/整条 UI 链路未验证）；回城行军动画/return march 未做；行军倒计时/“前往…”文案未验证；`CreateMarch2 982` 其它 action 未做；多路径点/弯道未测。

## 12. Round 78：行军中点选部队实机成功（选中环/主将头像/倒计时）+ NFUE_TroopsRecall(140) 解锁实验 + `Cant find army` 语义

### 12.1 实机点选行军中部队（设备时钟定时 + 实测位置）
- 12s 行军（`march=9700773915561`，start 14:22:44.558，arrive 14:22:56.556）：用设备 `date +%s` 等到 start+6.0s，在测得头部位置 (1485,390) 点击。
- **r860（约 14:22:52.5，+8.0s，图 259）**：部队进入**选中态**——绿色选中环圈住部队、BattleHead 换为主将头像（绿框）、显示 **倒计时 `00:00:04`**、兵力 1500、名字“本地领主”；出现“**行军规划**”菱形按钮、顶部 “i”/聊天图标、右上头盔面板。**logcat 无 `Cant find army`、无 Lua 报错**。
- **r861（约 14:22:53.5，+9.0s，图 260）**：同一选中态，倒计时 **`00:00:03`**（随行军递减）。
- 60s 行军（`CFDG_HUNT_MARCH_SECONDS=60`，`march=9700773885531`，start 14:27:11.553）：+36.9s 点 (1429,392) 选中 → **r873（图 261）** 倒计时 `00:00:23`、选中环/主将头像/行军规划按钮同见。
- 结论：正确 tick + 207 下，移动部队可被点选；选中时客户端原生显示**行军倒计时**（剩余时间）；未选中时头部仅显示血量/名字。

### 12.2 `Cant find army` 语义修正
- 14:23:26.628 logcat：`Cant find army, entityId: 9700773915561` —— 该行军已于 14:22:56.988 到达并删除实体；之后点击地图上残留的头部/旧位置触发。→ 该日志是“点到的位置找不到对应部队实体”（已删除/不在当前位置），并非 `marchInfo/armies` 注册缺失。R76 的多次出现也是点选位置未命中移动部队所致；按当前位置点击可正常选中（无该日志）。

### 12.3 `NFUE_TroopsRecall(140)` 解锁实验（回城/撤回按钮仍未出现）
- `Float_ArmyOptionBtn` 自队 WET_Army 按钮列表：`IsUnlock(NFUE_TroopsRecall)` 控制 `funcTypeCallbackFloatOption`（文案 `ArmyReturn`）等入口；此前 `userAttr.featureUnlock(37)` 只解锁 68 个英雄/招募/技能 ID。Round 78 将 **NFUE_TroopsRecall=140** 加入 `WORLD_FEATURE_UNLOCK_IDS`（`player_data._feature_unlock`；单测断言 (140,1) 在列）。
- 实机（14:26 重启，60s 行军）：选中态 r873 仍只显示“行军规划”，未见回城/撤回按钮/图标。另 `NFUE_MarchPathPlanning=800` 并不在解锁表中却显示“行军规划” → `IsUnlock` 对未下发 ID 可能默认放行；仅补 140 不充分，回城/撤回入口仍需继续定位（候选：多选模式 HUD `Hud_Common_Army.m_BtnRecall`、`moreBtnList`/“更多”、顶部头盔面板）。
- 实机仍未发出 1182 `EA_Return(7)`；撤回/回城服务端处理仍为**仅单测**（R77 `test_change_entity_action_1182_recall_cancels_march`）。
- 测试：116 项全绿（新增 (140,1) 解锁断言，无新增测试方法）。

### 12.4 结论与残留
- 已实机（G4）：选中移动部队（绿色环/主将头像/倒计时 `00:00:04→00:00:03`、60s 行军 `00:00:23`）、“行军规划”按钮、顶部 i/聊天/头盔图标；`Cant find army` 语义明确（点击已删除/位置不符的部队）。
- 未闭环（G4 仍 ⚠️）：回城/撤回按钮未在选中态出现（140 不充分）；撤回/回城 UI 实机未通（仅单测）；回城行军动画未做；行军倒计时仅在选中态原生显示（未做“前往驾乘中”类文案）；`CreateMarch2 982` 其它 action、多路径点/弯道未做。

## 13. Round 79：60s 行军选中复验 + 回城/撤回入口探索（“i”点击=取消选中；按钮仍未出现）

- 60s 行军（`CFDG_HUNT_MARCH_SECONDS=60`；`march=9700773929161`，start 14:33:05.918）：设备时钟等到 start+35.1s 点 (1436,390) → **r880（图 264，约 14:33:42，+36s）**：选中态（绿色选中环、主将头像、**倒计时 `00:00:23`**、1500/本地领主、“行军规划”、顶部 i/聊天、右上头盔）；无 Cant find army。
- 选中后约 +3s 点顶部 “i” 图标（实际坐标 (1282,191)）→ **r881（未归档）**：**选中被取消**（绿环/倒计时/行军规划/i/聊天全部消失，头部回普通头像），未打开任何面板、无 1182 请求。→ “i”不是回城/撤回入口（或点击落在空处导致取消选中）。
- 结合 R78：`NFUE_TroopsRecall=140` 已加入 featureUnlock，但自队行军中选中态仍只有“行军规划”菱形按钮（`NFUE_MarchPathPlanning=800` 未解锁也显示 → IsUnlock 对缺省 ID 可能默认放行）；顶部头盔图标点击无 UI（R76）；`Float_ArmyOptionBtn` 的 `funcTypeWithdrawFloatOption` 位于 relation/敌方分支（`0x48867108380`，非自队选中态）。
- 结论：回城/撤回按钮入口仍未定位；实机仍未发出 1182 `EA_Return(7)/EA_Retreat(5)`；撤回/回城服务端处理（R77 `cancel_marches` + 1182 action 7/5）保持**仅单测**。下一步候选：`Hud_Common_Army.m_BtnRecall`（多选/召回按钮，需选中多队或特定条件）、`HudCommon_RightPanelArmyList` 右侧部队列表、`InitBtnList` 配置（`GetWorldBtnConfigById` 的 ArmyReturn 条目条件）。

## 14. Round 80：回城/撤回入口静态核查（WorldBtnConfig / 自队按钮 funType 集 / 头盔图标实机）

### 14.1 WorldBtnConfig 中的回城/召回按钮行（`analysis/decrypted_pbin/WorldBtnConfig.pbin`，284 行）
- 行结构 `{1:id, 2:textKey/文本, 3:icon, 4:funType, 5,6}`。含 `icon_zhaohui`/`icon_zhaohui_l`/`icon_recall` 的行：
  - id 8 `TE_12220002` `icon_zhaohui` funType **775**；id 10/130/280 `TE_12220032` `icon_zhaohui_l` funType **731**；id 62 `TE_12220075` `icon_zhaohui` **400**；id 82 `TE_12220032` `icon_zhaohui_l` **400**；id 100 `TE_12220002` **725**；id 112 `TE_12220105` **721**；id 113 `TE_12220095` **722**；id 114 `TE_12220096` **723**；id 115 `TE_12220097` **724**；id 131 `TE_12220002` `icon_zhaohui_l` **999**；id 275 **“全部回城”** `icon_zhaohui` funType **3**；id 300 “离开单向门” **1**。
  - id 206 **“快速召回”** `icon_recall` funType **831**；另有 `icon_gengduo`（更多）、`icon_jiasu`（加速）、`icon_duohui`/`icon_zuduiduohui` 等图标行（284 行）。
- 文本：`TextClientzh_CN.pbin` 含 `TE_12220002` 等键；`MapFloatUIFuncType` 数值→名称映射仅存在于 Lua 内存枚举（未在 pbin/IL2CPP 元数据），故 funType 数值与 `funcType*` 名称未逐一对应。
- `ArmyReturn` 在 `WorldBtnConfig.pbin` 中不存在（仅 `KeyBoardConfig.pbin` 与 mem8 字符串表 0x1ce7fb8）；`Float_ArmyOptionBtn.InitBtnList`（0x48867109200）把 `ArmyReturn` 用作 **keyBoardItem/快捷键**（`SetKeyBoardTips`、`keyBoardItemKey`）而非按钮文案 → 快捷键映射存在。

### 14.2 自队按钮 funType 集（`Float_ArmyOptionBtn` 0x48867108680）
- 该构建函数引用的 MapFloatUIFuncType：`funcTypeCallbackFloatOption`、`funcTypeCarryDragonScale`、`funcTypeRoutePlanning`、`funcTypeCmdSkill`、`funcTypeCallbackAll`、`funcTypeAtk`、`funcTypeWuShuangAttack`、`funcTypeMarchDetail`、`funcTypeBattleDetails`、`funcTypeScout`、`funcTypeTeamAtk`、`funcTypeWastelandPartrol`、`funcTypeGroupDelegateRepatriate` —— **不含 `funcTypeWithdrawFloatOption`**（后者只在 relation/敌方分支 0x48867108380）。
- `IsUnlock(NFUE_TroopsRecall)` 在该函数两处门控 `funcTypeCallbackFloatOption`/`funcTypeCallbackAll` 入 `btnList`（instr 170-193、421-456，前置条件为两个布尔参数 A=4/A=8）；实机选中态仅出现“行军规划”（`funcTypeRoutePlanning`）菱形，未见回调类按钮 → 可能未进入对应分支（A=4/A=8 条件未满足）或回调类按钮不是回城。
- 观测：`NFUE_MarchPathPlanning=800` 未在 `userAttr.featureUnlock(37)` 解锁表却显示“行军规划”→ `IsUnlock` 对未下发 ID 可能默认放行；故 `NFUE_TroopsRecall=140` 解锁与否不直接决定按钮显隐。

### 14.3 实机：60s 行军中点右上头盔图标（14:40）
- 60s 行军 `march=9700773964521`（`CFDG_HUNT_MARCH_SECONDS=60`，start 14:40:39.454）。+12.5s 设备定时点 (1772,264)（右上头盔+“!”图标）→ **r900（图 265）**：未选中、无面板、无新请求（logcat 无 Open stack UI、无 Cant find army；server 无 1182/召回）。+12.5s 时部队仍在右侧边缘（头部被屏幕边裁剪，约 preview x≈1640）。
- 结论：头盔图标不是可点召回入口（或需先选中/多选）；自队单队选中态无回城/撤回按钮。
- 测试补充：`test_change_entity_action_1182_recall_cancels_march` 增加 `EA_Retreat(5)` 分支断言（再次出征 → actionType=5 → `[1183,994,1415,552]`、pending 清空、怪物未死）。

### 14.4 残留（G4 仍 ⚠️）
- 回城/撤回实机入口仍未找到：候选 `Hud_Common_Army.m_BtnRecall`（多选/召回，需进入多选模式 `TogMulSelect`）、`HudCommon_RightPanelArmyList` 右侧部队列表、WorldBtnConfig “全部回城”(id 275, funType 3)/“快速召回”(id 206, funType 831) 的前端绑定、`ArmyReturn` 快捷键触发。
- 实机仍未发出 1182 `EA_Return(7)`；撤回/回城仍为**仅单测**（含 R80 新增 EA_Retreat(5) 覆盖）；回城动画、行军文案、982 其它 action、多路径点未做。

### 14.5 KeyBoardConfig 快捷键（新发现）与 F 键实机
- `analysis/decrypted_pbin/KeyBoardConfig.pbin`（34 行）行 19：**“选中部队返回主城” 键 `F`，`KB_SelectArmyGoHome` → 动作 `ArmyReturn`**；行 20：**“多选所有部队” 键 `F2`，`KB_ArmyMultiSelect` → `ArmyMultiSelect`**。其余：Space=主城/大地图、M=邮件、C=编队、H=英雄、J=技能、G=联盟、1–5=选中编队 1–5、Q/W/E/R/T=编队1–5 主将技。
- 这与 `Float_ArmyOptionBtn.InitBtnList` 中 `ArmyReturn` 作为 `keyBoardItem/SetKeyBoardTips/keyBoardItemKey` 一致 → 官方“回城/撤回”在 PC/键盘模式下可由选中部队后按 **F** 触发（`KB_SelectArmyGoHome → ArmyReturn`）。
- 实机（14:44，60s 行军 `march=9700773938301`，start 14:44:16.832）：设备时钟 +35s 点 (1436,390) 选中部队 → 约 +1.4s 发 `adb shell input keyevent 34`（KEYCODE_F）→ **r910（图 266）**：选中保持（绿环/主将头像/倒计时 `00:00:21`/行军规划仍在），无面板、无新请求；服务端无 `ChangeEntityAction actionType=7`、无 1182（仅既有 START/ENTITY push）。→ Android 模拟器/当前客户端设置下 F 快捷键未生效（可能需 PC 端或 `IsOpenKeyBoardInput`/快捷键设置开启）。
- 下一步候选（Round 81 优先）：① 通过客户端设置开启快捷键/PC 模式（或尝试 `input keyevent` 其它键位如 F2=多选所有部队 `ArmyMultiSelect`、Space/M 等验证按键是否被接收）；② 多选模式 `TogMulSelect`/`Hud_Common_Army.m_BtnRecall`；③ `HudCommon_RightPanelArmyList` 右侧部队列表；④ WorldBtnConfig id 275 “全部回城”(funType 3)/id 206 “快速召回”(funType 831) 的前端绑定。

## 15. Round 81：键盘快捷键接收诊断（KEYCODE_M 不开邮件 → 模拟器快捷键未启用；F/F2 回城路线不可用）

- **诊断**：关闭奖励弹窗后（`14:46:20.512 Close PopupBox_GetItem2`；r921 世界地图），发 `adb shell input keyevent 41`（M，KeyBoardConfig 行 3 “邮件”=M→OpenMail）→ 3s 后 r922（图 267）仍为世界地图（确认按钮二次点击把地图上的金矿选中，显示 金矿/攻占/侦察/开荒攻略/影夺 面板）；logcat **无新的 Open stack UI / Menu_MailList**，服务端**无 137/170/1554 邮件请求**。
- 结论：adb 按键事件未送达客户端快捷键处理（F 键 R80 同理）。源码：`GameKeyBoardMgr.InputKeyboardHanlder`（0x4885dc8ed00 L51-101）首行 `if not IsOpenKeyBoardInput() then return end`；`OnInit` 仅当 `IsOpenKeyBoardInput()` 为真才 `ScheduleEntity(OnUpdate)` 轮询键盘；`GameKeyBoardUtil`（0x4885dcf1900 L30-37）还含 `SysUtil.IsEmulatorDevice`/`isCastrateRightArmyFun` 模拟器门控；存在 `GM_DebugOpenKeyBoard`（GM 命令）。
- 因此 **F=选中部队返回主城(ArmyReturn)/F2=多选所有部队** 的快捷键路线在 Android 模拟器/当前客户端下不可用（除非找到开启快捷键/PC 模式的开关）；R80 的 F 键负结果与 R81 的 M 键负结果一致。
- 残留（G4 仍 ⚠️）：回城/撤回实机入口仍未找到——候选仅剩：① 多选/召回 HUD `Hud_Common_Army.m_BtnRecall`（如何进入多选 `TogMulSelect`？）；② 右侧 `HudCommon_RightPanelArmyList` 部队列表（当前 HUD 未出现）；③ WorldBtnConfig “全部回城”(id275,funType3)/“快速召回”(id206,funType831) 的前端绑定；④ `GM_DebugOpenKeyBoard`/PC 模式开关（若能开启快捷键）。撤回/回城仍**仅单测**（含 R80 EA_Retreat(5) 覆盖）；实机未发出 1182 EA_Return(7)/EA_Retreat(5)。

## 16. Round 82：`Hud_Common_Army` 多选/召回 HUD 静态核查（m_TogSelect/m_BtnRecall 可见条件；OnClickBtnRecall 函数体不在 mem8）

- `UI/Hud_Common/Hud_Common_Army.lua.bytes`：设置面板/多选 HUD——`m_TogSimplifiedMode`、`m_TogSelect`（TogMulSelect 切换）、`m_BtnRecall`（OnClickBtnRecall）、`m_BtnDeFensive`（OnClickDenFensive）、`m_TogBlockEnemy`；并监听 `KeyBoardEvt.ArmyMultiSelect → OnKeyBoardTriggerMultiSelect`、`OutsideEvt.EnterControlMode/ExitControlMode`、`SetArmySelectedAllUI`。
- `m_BtnRecall` 可见性（0x48868ca2480 L339-362）：先按 `IsShowArmyView()` 等复位 `m_TogSelect`/`SetHudSelectAll`，随后在满足“Outside 场景且不在奇迹/阵营战区域”时 `m_BtnRecall:SetVisible(true)`（否则 false）；即召回按钮属于**多选/操控 HUD**，需该 HUD 处于显示且未处于奇迹/阵营战等禁用区域。
- `OnClickBtnRecall` 函数体**不在 mem8/mem10 已加载脚本**（可能为热更/另一状态脚本）；`Hud_Common_Army` 附近还有 `HudCommon_OutsideRightPanel`（`loadPanel('Outside.UI.March.HudCommon_OutsideRightPanel','armyList')`）与 `HudCommon_RightPanelArmyList`（188 protos，含 `GetAllSelfArmyData` 等），即右侧部队列表面板。
- 另：`0x48868ca2880`（GetSelectedArmyIds）实为“角色批量技能/指令”逻辑（characterInfo.instructions），与召回无关。
- 现状：实机选中单队行军中部队未见“多选/召回”HUD（r880/r910 仅 行军规划/i/聊天/头盔）；如何进入多选/操控模式（`TogMulSelect` 的 UI 入口或 `SetHudSelectAll` 的触发）仍未定位；`ArmyMultiSelect` 快捷键（F2）因模拟器快捷键未启用而不可用（R81）。→ G4 回城/撤回实机仍未通，仍仅单测；候选：多选/操控 HUD 的入口按钮（WorldBtnConfig “全部回城” id275 funType3 / “快速召回” id206 icon_recall funType831 可能对应此 HUD 按钮）、右侧部队列表显隐条件。

## 17. Round 85（2026-12-28）：G4 回城/撤回实机入口边界声明（Android 模拟器入口不可达，不再空转）

- 综合 R76–R85 实机与静态核查：
  1. 多选/操控 HUD：`UI/Hud_Common/Hud_Common_Army.lua` 的 `m_TogSelect`/`TogMulSelect`、`m_BtnRecall`/`OnClickBtnRecall`、`m_BtnDeFensive`、`m_TogBlockEnemy`；`m_BtnRecall` 可见性 0x48868ca2480（Outside 且非奇迹/阵营战）；`OnClickBtnRecall` 不在 mem8–mem12 已加载脚本；监听 `KeyBoardEvt.ArmyMultiSelect`（模拟器快捷键未启用）。
  2. 右侧部队列表：`HudCommon_RightPanelArmyList`（188 protos，含 `GetAllSelfArmyData`）与 `HudCommon_OutsideRightPanel('armyList')`，实机选中行军中部队时未出现。
  3. WorldBtnConfig：16 行 `icon_zhaohui`/`icon_recall`（id 8/10/62/82/100/112–115/130/131/206/275/280/300 等），其中 id 275 “全部回城” funType 3、id 206 “快速召回” funType 831；自队 `Float_ArmyOptionBtn` 构建函数（0x48867108680）funType 集不含 `funcTypeWithdrawFloatOption`（仅 relation/敌方分支）；`ArmyReturn` 仅 KeyBoardConfig/快捷键；头盔图标点击无效（R80 r900 图 265）。
  4. 快捷键：F=选中部队返回主城（KeyBoardConfig 行 19 `KB_SelectArmyGoHome`→`ArmyReturn`）、F2=多选所有部队（行 20 `ArmyMultiSelect`）在 Android 模拟器不生效——`GameKeyBoardMgr.InputKeyboardHanlder`（0x4885dc8ed00）首行 `if not IsOpenKeyBoardInput() then return end`，`GameKeyBoardUtil` 含 `SysUtil.IsEmulatorDevice`/`isCastrateRightArmyFun` 门控；R80 `keyevent 34`(F) 无效（图 266）、R81 `keyevent 41`(M=邮件) 不开邮件（图 267）。
  5. 解锁：`NFUE_TroopsRecall=140` 加入 `featureUnlock(37)` 后按钮仍未出现（R78）；`NFUE_MarchPathPlanning=800` 未解锁也显示 → `IsUnlock` 疑对缺省 ID 放行。
- **结论（边界）**：在当前 Android 模拟器 + 官方正版 1.28.0.66 客户端下，选中单队行军中部队只显示“行军规划 / i / 聊天 / 右上头盔”，**未找到可点击的回城/撤回入口**；该条件下实机无法发出 1182 `EA_Return(7)`/`EA_Retreat(5)`。撤回/回城服务端处理（`hero_hunt.cancel_marches` + 1182 → 1183+994 delete+1415+552，不结算/不杀怪）**仅单测**（`test_change_entity_action_1182_recall_cancels_march` 含 EA_Retreat(5)）。G4 仍 ⚠️：回城动画、行军倒计时/“前往…”文案、CreateMarch2 982 其它 action、多路径点未做。后续不再在入口上空转，转其他缺口（D12/D7/D8c/H 系列等）。
