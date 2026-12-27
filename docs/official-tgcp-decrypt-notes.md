# 官方客户端 TGCP 流量解密与真实回包对照（2026-12-27 晚 · Round 32）

> 记录在模拟器里对**官方腾讯正版客户端**抓包、解密、解析真实协议的过程与结论，
> 以及据此对本地服务端（`com.chongfn.tmaoe` 本地单机模式）的修正。
> 本文**不包含**账号、密码、官方登录名、服务器 IP、会话密钥或原始抓包文件；
> 原始 pcap / 解码产物只保留在本机 `analysis/` 下（不上传 GitHub）。

## 1. 抓包与解密链路

- 抓包：模拟器 root 下用系统自带 `tcpdump`（`/system/bin/tcpdump`）；官方游戏连接端口为
  21141（目录/登录走 1000）。1884 端口是 TLS（`17 03 03`），不是游戏同步。
- 传输层是 `server/gcloud.py` 复现的 legacy TGCP：`0x3366` 魔数、pack_version 11、
  version 12；命令 `1001 SYN / 1002 ACK / 2001 AUTH_REQ / 2002 AUTH_RSP / 6002 READY /
  4013 DATA / 9001 HB`。
- 官方服务器同样是 **key_mode=2**：ACK 的 head_union 明文返回 16 字节密钥
  （`02 10 <16B key> 01 0000012c 00`，compression method=1、阈值 300）。
  DATA 帧 `encrypted=1` 时 body 为 AES-128-CBC（IV `00..0f`、TSF4G padding）。
- 官方大于约 300B 的消息在加密前/后还会做 **LZ4 raw block** 压缩：解密后的
  `f1 12 00 0c 08 a8 04…` 并不是帧头，用 `lz4.block.decompress(p, uncompressed_size=4MB)`
  后得到完整游戏帧（如 `00 0a 08 a8 04…` → 552 RootAttrNtf，解压后 7957B）。
- 游戏负载并不是单条 `[u16 head_len][head][body]`，而是**带 tag 的子帧序列**：
  `u8 tag | u8 head_len | <head protobuf> | <body>`。
  - `0x00`：普通消息（552/116/937/1560…）
  - `0x20`：类型 **2302**（`EntityMoveNtf` 移动记录批）
  - `0x40`：类型 **994**（`WorldEntityNtf` 完整实体快照批）
  一帧内可串多条子帧（例：994 增量 + 2302 移动 + 994 删除）。本地旧实现只发 tag 0，
  对单条消息与官方字节兼容（`00 0a …`），但完整实体快照官方用 tag `0x40`。
- 解码头消息：`1=type, 2=seq, 3=err, 4=errmsg, 5=client_ts, 6=server_ts`。
- 工具（本机 `analysis/`，已随仓库提交脚本）：
  - `pcap_tgcp_decode.py`：TCP 重组 → TGCP 帧 → 从 ACK 取 key → AES/LZ4 → 游戏帧 → JSON。
  - `proto_decode.py`：用 APK 提取的 `analysis/apk_net_pb/*.pb` 做**带 schema 的 protobuf 树解码**
    （8268 个消息 / 1487 个枚举）。
  - `official_rootattr_report.py`：批量解 552 并输出关键字段。

## 2. 解出的真实消息类型（官方 1.28.0.66 / 资源 1.28.0.10131）

登录后 21141 连接上解出 100+ 条 S2C，随后进入世界场景后单次抓包有 250+ 条，包含：

| type | 名称 | 说明 |
| --- | --- | --- |
| 552 | `RootAttrNtf` | 最大 211KB（userAttr 全量），另有 7KB 的 `globalZoneAttr` 周期包 |
| 994 | `WorldEntityNtf` | 增量 `changeUpdateEntity` / 完整 `fullUpdateEntity` / `deleteInfo` |
| 116 | `UpdatePlayerView_S2C` | 视口更新回包 |
| 937 | `SubscribeEntity_S2C` | `SubscribeEntityArray{alliances, players}`：玩家/联盟简讯（名字、等级、头像等） |
| 1560 | 未在 PC id 表映射 | 实体列表推送：`{entityId, entityType, repeated{confId,1}, …}`（待进一步确认业务名） |
| 2302 | `EntityMoveNtf`（tag 0x20） | `EntityMoveRecord{entityId, moveData(proto_MoveAttr), lastSeqId}` |
| 935 / 1565 / 273 / 507 / 182 / 1325 … | 其它推送 | 联盟/排行/红点/邮件等（未逐一整理） |
| 1415 / 695 | `InViewEntityListNtf` / `FogMapGetNtf` | 本次抓包窗口内未出现（待继续抓） |

## 3. 真实 RootAttrNtf 字段（用于对照本地 `player_data.py`）

- `userAttr.worldInfo(6)`（完整包 211KB 中）：
  - `currentScenePos(19) = proto_WorldPosition{zoneId=1141, sceneId=1, x=75100, y=31500,
    sceneType=0, unifiedCoord=0}`——客户端地图 HUD 显示为 **375,157**（200 单位/格）；
    该完整包里**没有** `bigScenePos(18)`。
  - `province=2`、`bornProvince=5`、`provinceFootprints=[1,3,4,5,7,8,9,10]`。
  - `shieldInfo{source=SS_Newbie(1), startTime, endTime}`（48 小时新手护盾）。
- `userAttr.cityQueueInfo(28)`：`cityQueue` 为 `{id, type, state=0, occupiedBuildingId=0,
  helpID=0}` 列表（id 100/101/2100..2104/7200../7300.. 等，type 对应建筑队列类型）；
  `usedTrainSoldierSpeedTimeDayLimit=129600`、`isDailyFillPool/TechPool/TrainPoolUsed=0`、
  `usedTechSpeedTimeTodayMs=0`、`usedBuildingSpeedTimeByPoolTodayMs=0`。
- `userAttr.cityInfo(5)`：`cityBuilding` 15 个，每项 `{id, type, level, pos{x,y,z},
  occupiedQueueId, subType, tmpLevel, repairStatus, isOccupy, recycling, angleY,
  heroBuildingTeamId, performanceId}`（首项 id 220100001 / type 201 / level 4）。
- `userAttr.taskInfo(24)`、`heroInfo(25)`、`money(3)`、`lordInfo(18)`、`powerInfo(33)`、
  `basicInfo(30)` 均为完整数据（登录包 211KB 的主体）。
- `userAttr.alliance`、`sceneUserAttr` 的 `resourceAttr/lordInfo/castleEntity/monsterInfo` 等齐备。
- `sceneUserAttr.castleEntity(17)`：**官方在 RootAttrNtf 里使用 `componentMap(50)`**，
  不是 `compatibleComponentMap`。实测组件：
  - key `1`（`ECT_Self_PlayerCity`）：`componentUnion.city` =
    `proto_WorldBuildingCity{level, duration, state=0, power, civilAge, civilType,
    shield{source=1, startTime, endTime}, territoryPower=100,
    lordTitle{id=30000,endTime=-1}, castleSkin{id=20019}, badge{id=80000}, …}`
  - key `201`（BaseCombat）：union 只有 `isFieldSwitched=1`
  - key `202`（DefendGroup）：`defendGroupComponent{groupMaxHp=0,…,
    showType{isFieldSwitched=1}}`
  - key `203`（Wall）：`wallComponent{maxHp=250000, leftHp=250000, baseMaxHp=250000}`
  - key `205`（Troop）：`troopComponent`（heroes/soldiers，含兵种 id 与数量）
  - key `206`（Position）：`positionComponent{entitySize=3, position{zoneId=1141,
    sceneId=1,x,y}, yaw{targetPos{x,y}}}`
  - key `208`（Behavior）：union 只有 `isFieldSwitched=1`
  - key `209`（Group）：`groupComponent{allianceId, groupStatus=AGS_Arrived(4),
    leaderUid, statusChangedTime}`
- `propertyOwner`：`{uid(64 位), name, allianceId, ageLevel=CAE_DARK(1),
  civilType=CTE_Frank(1), bornCityTimeMs, seasonFactionType=SFE_FactionA(1)}`。

## 4. 真实 WorldEntityNtf(994)（用于世界地图实体同步）

- 增量：`changeUpdateEntity` 条目是 `proto_WorldEntityAttr`，只带 `entityId` 与
  **`compatibleComponentMap(51)`**；实测移动中的单位只有：
  - `206 positionComponent`：`proto_PositionAttr{yaw{targetPos{x,y}}}`（增量只带朝向）
  - `208 behaviorComponent`：`{actionType=EA_MoveToPos(3), target{targetPosition{x,y}}}`
  - `2000 isFieldSwitched=1`
- 完整：`fullUpdateEntity` 是 `proto_WorldEntityAttr`：
  - `entityType=WET_Monster(7)`、`entityCommon{entityCreateLogicMillisecs}`、
    `propertyOwner{}`（空）
  - `compatibleComponentMap(51)`：
    - `3 monster`：`proto_MonsterAttr{confId, belongCityId}`
    - `201 baseCombatComponent`：`proto_CombatAttr`（含空 `bulletInfo{}`）
    - `205 troopComponent`：`{heroes{…}, mainHeroId, soldiers{soldierId: {number, alive}},
      monsterConfId, dressUpAttr{}, armyBreakThrough{weapon{}}}`
    - `206 positionComponent`：`{position{x,y}, grassId, yaw{targetPos{x,y}}}`
    - `207 moveComponent`：`{dstPoint, pathPoint{coordPath{xArray,yArray}}, yaw,
      startTick, endTick, targetInfo{}}`
    - `208 behaviorComponent`：`{actionType=3, target{targetPosition{x,y}}}`
  - 完整快照帧的 994 body 只有 `fullUpdateEntity` + `viewLayer=1`（不含 zoneId/sceneId），
    以 tag `0x40` 发送；同一帧前/后还常拼有 tag 0 的 994 `deleteInfo` 子帧。
- `deleteInfo`：`{entityId, reason=1(MOCR_Default)}`。
- 结论：**世界实体的完整快照用 `compatibleComponentMap(51)`，组件字段号就是
  `EntityComponentType` 的值**（1 city、3 monster、201、202、203、205、206、207、208、209…），
  不是 RootAttr 的 `componentMap{key,value}` 形式。

## 5. 对本地服务端的落地修改（`server/`）

- `world.py` 重写：
  - `world_position()` 不再发 `sceneType=1`（官方为 0/省略）；
  - 新增 `build_player_city_world_entity()`：`compatibleComponentMap(51)`，含 city/baseCombat/
    defendGroup/wall/position/group 组件；`shield`/`lordTitle`/`castleSkin`/`badge` 按官方取值
    （30000/20019/80000，48h 新兵护盾）；
  - `build_monster_world_entity()`：`WET_Monster(7)` + `{monster(confId,belongCityId),
    baseCombat, position}`；
  - `build_world_entity_ntf()`：`fullUpdateEntity*` + `viewLayer=1`（不再带 zoneId/sceneId）；
  - `build_player_city_entity()`（RootAttr `castleEntity`）仍用 `componentMap(50)`，但补齐
    1/201/202/203/206/208/209 组件与官方字段。
- `game_protocol.py`：游戏帧支持 `tag`；`decode_game_frame()` 识别带 tag 子帧
  （`0x00/0x20/0x40` + 1 字节 head_len），与旧 `[u16 head_len]` 兼容。
- `game_logic.py` / `game.py`：`Reply.tag`；收到 `UpdatePlayerView(115)` 时以 tag `0x40`
  推送 994 完整实体批（城 + 4 只怪），随后 1415 `InViewEntityListNtf`、695 `FogMapGetNtf`。
- `player_data.py`：`worldInfo.bigScenePos/currentScenePos` 指向 s1004 陆地坐标（见 §6）。

## 6. 官方坐标 vs 本地 s1004 世界（重要坑）

- 官方账号所在的是更新版本（1.28.0.10131）的另一个世界；本地单机包是 **s1004** 世界
  （`puffer1004` + `bytes_story/story_1004`，`terrainVersion=817`）。
- `puffer1004/bytes_story/story_1004/MapGridInformation.bin` = **2500×2500**、每格 1 字节；
  低 6 位是区域（1/2/3/4 与中央 10），高位 `0x40/0xC0` 是该区域的变体（水域/障碍等）。
  `(375,157)` 的值为 **193 = 0xC1**，位于大片 0xC0 水体/不可用区；本地按官方坐标把城放在
  这里只会看到海面。`(1310,1332)`（区域 10，中央陆地，61×61 内全为 10）是合适位置 →
  世界坐标 `(262100, 266500)`（`x=格*200+100`）。
- `ResLandConfData.pbin`：38.9 万条 `{1: 格子索引(y*2500+x), 15:0, 16: confId
  (10001/10002/20001/20002/30001/30002), 21: 子类型(1..52), 22: 等级(1..9)}`；其中约 6 万条
  落在有资源地版本（`ResLandConfDataBytes.bin` 头部第二字段 `1697231488` 即
  `resourceLandVersion`）的陆地区域。城内陆最近资源地：(1334,1328) conf 20002/等级 5、
  (1338,1348) 20001/等级 2、(1344,1332) 20002/等级 2 等（距城约 24 格）。
- 本地旧坐标 `(250100,250100)`=格 (1250,1250) 也在中央陆地（区域 10），但当时实现不显示
  城堡；新坐标让 3D 地形 + 城堡/护盾/名字/等级正常渲染。

## 7. 本地实机修复：`puffer2` 世界建筑美术与权限

- 进入 `(375,157)` 时客户端报 `找不到AB文件 … bundle/artresources/environment/world/
  building_s2/qj/wqj_rm_colosseum/wqj_rm_house/fbx/sm_wqj_rm_house06_lods.art.k`。
  该资源在作者 CDN 的 `dynamic/puffer2`（427 文件 / 62MB），本地模拟器原先只装了
  puffer1004 + puffer1 部分 + puffer0 部分。
- `adb push` 后仍报找不到：客户端 `DynamicResIndexCache.txt` 没有 puffer2 条目——原因是
  push 出来的 `puffer2` 属主是 `system:system`、目录权限 `771`，App `u0_a51` 作为 other
  只有执行位没有读权限，无法被索引。
- 修复：`chown -R u0_a51:u0_a51` + `chmod -R a+rX` 后重启客户端，
  `DynamicResIndexCache` 出现 427 条 puffer2；再进地图 `找不到AB文件=0`、
  `WorldTileTerrainData not exists=0`、`WorldTileStaticMeshData not exists=0`，3D 地形正常。

## 8. 实机结果与仍未完成

- 已达成：本地客户端 `OutsideScene` 在 s1004 陆地 `(1310,1332)` 渲染真实 3D 地形（草地、土路、
  树木、营地图元）+ 玩家城堡 3D 模型、护盾气泡、`15` 等级徽章、`我的城堡` 标签、`免` 标记；
  资源零缺失；`run-tests.cmd` 68 项通过；服务端日志可见 `WorldEntityNtf(full=5,viewLayer=1)`、
  `InViewEntityListNtf(5)`、`FogMapGetNtf(fullOpen)` 推送。
- 未确认/未完成：
  1. 本地地图上的资源地、怪物（WET_Resource / WET_Monster）尚未渲染出来。城本体可能来自
     RootAttr 的 `sceneUserAttr.castleEntity`，`994` 完整实体批是否被地图实体层消费尚未单独
     验证（需要做“去掉 castleEntity 看城是否仍出现”或抓客户端实体日志的对照实验）。
  2. 资源地实体字段（`ResourceLandAttr.id` / `resourceLandCombineConfId` 与
     `ResLandConfData` 的对应关系）尚未确认；官方抓包窗口内只拿到怪物的 `fullUpdateEntity`，
     没拿到资源地/玩家城/部队的完整实体样本。
  3. 官方 `FogMapGetNtf(695)` 本次未抓到；`type/width/height/fogByteArray/compressType`
     仍需对照。
  4. 1560、935、1565、273、507、2302 等消息业务含义/字段仅部分解析。
  5. 官方抓包中 C2S 游戏帧为另一种加密（enc=0 但载荷非明文），尚未解出；客户端请求序列
     只能从服务端日志侧对照。

## 9. Round 32 续：资源地/名城/富矿真实样本与本地资源地渲染

### 9.1 官方第二次抓包（多方向拖动/缩放地图）新拿到的 `fullUpdateEntity`

| entityType | 兼容组件（compatibleComponentMap 字段号） | 关键字段 |
| --- | --- | --- |
| `WET_Resource(2)` ×8 | `7 resourceLand`、`203 wallComponent`、`206 positionComponent`（部分带 `214 stateComponent`） | `resourceLand{id=格X*10000+格Y, resourceLandCombineConfId=small id, occupyProgress{}, cultivateData{}, monsterChangeAttr{}, shadowPlunderResourceAttr{...}}`；`propertyOwner{uid, allianceId, seasonFactionType}`；`position{entitySize=1, x,y}` |
| `WET_RichResource(3)` ×1 | `5 richResourceLand`、`7 resourceLand`、`201 baseCombat`、`202 defendGroup`、`203 wall`、`206 position`、`209 group`、`218 npcGroupMgr`、`mingchengBuildingBuild` | `richResourceLand{createTimeSec, timeoutDieTimeSec, collectionPlatform{}}`；`resourceLand{id, stateEnterTime, resourceLandCombineConfId=5021}` |
| `WET_BigWorldCity(11)` ×1 | `9 bigWorldCity`、`201/202/203/206/208/209/218` | `bigWorldCity{id=200380, state=SCS_Occupy, occupyInfo{occupyAllianceId, firstOccupyAllianceName/ShortName, occupyRecords{...}}}`；`wall{maxHp=316800, baseMaxHp=288000}` |
| `WET_Monster(7)` ×4 | `3/201/205/206/207/208` | 与之前一致：monster、baseCombat、troop（heroes/soldiers/monsterConfId）、position、move{dstPoint,pathPoint,yaw,startTick,endTick,targetInfo}、behavior{actionType=3,target} |

- 资源地 `id` 与坐标关系验证（8 个样本全吻合）：`(77300,31100)=格(386,155) → id=3860155`；
  `(75300,30100)=格(376,150) → 3760150`；`(74700,30500) → 3730152`；`(77300,29700) → 3860148`；
  `(77100,29100) → 3850145`；`(75900,31500) → 3790157`；`(76500,32300) → 3820161`；
  `(76900,32500) → 3840162`。即 **`resourceLand.id = 格X*10000 + 格Y`**（世界坐标 = 格*200+100）。
- 官方资源地 `resourceLandCombineConfId` 实测值：3、5、6、7、21、36、53（普通）与 5021（富矿）。

### 9.2 资源地配置映射（关键：行 key 与 combineId）

- `ResLandConfData.pbin`（每个世界一份）每行字段：
  `{1: 行key, 15: 0, 16: confId(10001/10002/20001/20002/30001/30002/…), 21: combineId, 22: level}`。
- **行 key = `格X*10000 + 格Y`**（与 `resourceLand.id` 相同），不是 `y*2500+x`。
  官方 story_6003 验证：
  - `id=3860155`（格 386,155）的行 `{16:20002, 21:53, 22:5}`，实体 `combine=53`（=f21）
  - `id=3760150 → {16:30001, 21:36, 22:3}`，实体 combine=36
  - `id=3730152 → {16:10002, 21:3, 22:2}`，实体 combine=3
  - `id=3860148 → {16:20001, 21:21, 22:3}`，实体 combine=21
  - 其余同理（5/6/7/36 均与 f21 一致）。
- `ResourceLandCombineConfData_1(_replace).pbin` 是 `id → {2: level, 3: 资源类型, 4: 战力,
  8: 产量, 9: 时长, 15: 名称, 16/17: 图标, 28: 模型名, 33: 地图资源模型名, 45: icon_type}`
  的合并配置表（s1004：base 116 行 + replace 123 行，key 含 1..75、101..105、1501..1516、
  5001..5025、6001..6002；例如 52=伐木场 lvl7、53=伐木场 lvl8、1/2=农田 lvl1/2、36=金矿、
  5021=富饶的铜矿）。`_2.pbin` 另有 10000..10003 四行。`ResourceLandOutput` 等其余表略。
- 资源地 `id` 与实体 `id` 不同：`resourceLand.id` 是格子 id；实体 `entityId` 是 64 位实体号。
- s1004 `MapGridInformation.bin` 2500×2500：低 6 位区域、`0x40/0xC0` 为变体（海/不可用等）。
  修正后 s1004 资源地格（±45 格内 801 条）最近在 `(1304,1330) f16=30002 f21=68 f22=1`、
  `(1314,1337) 20002/55/6`、`(1315,1337) 20001/27/8` 等。

### 9.3 本地落地与验证（`server/world.py`）

- `build_monster_world_entity` 补 `207 moveComponent`（`dstPoint/pathPoint{xArray,yArray}/
  startTick/endTick/targetInfo`）与 `208 behaviorComponent`（`actionType=EA_MoveToPos(3)`、
  `target.targetPosition`）；此前客户端报 `[gary] 服务器未下发 moveComponent` 与
  `OnCombatArmy: attacker army … is null`，补齐后两条报错消失。
- `build_resource_land_world_entity`：`entityType=WET_Resource(2)`、`propertyOwner{}`（空=中立）、
  `compatibleComponentMap{7 resourceLand{id=格X*10000+格Y, resourceLandCombineConfId=f21,
  occupyProgress{}, cultivateData{}, monsterChangeAttr{}}, 203 wall{}, 206 position{entitySize=1}}`。
- `DEFAULT_RESOURCE_LANDS`：s1004 城 `(1310,1332)` 外圈 18..39 格的 48 块资源地（12 方向均匀，
  数据取自 `ResLandConfData.pbin`）；`DEFAULT_MONSTERS` 4 只（confId 12/211，均在 s1004
  `MonsterUnitConf` 中存在）。
- 调试开关：`CFDG_WORLD_MONSTERS` / `CFDG_WORLD_RESOURCES`（数量）、
  `CFDG_WORLD_COMBINE_OVERRIDE`（覆盖 combineId，用于对照实验）。
- 实机验证：
  - 修正映射前客户端报 `GetOrLoadCfgByKey Failed … cfgId 1437/1438`
    （`MapEntityDataResource.RefreshByEntityAttr → GetResourceLandCombineConfDataById`）；
    修正后该报错为 **0**。排查中发现：把 `combineId` 从 52 改成 1 报错值不变，说明 1437/1438
    并非我们传入的 combine；根因是按错误映射（`y*2500+x`）选的格子 id 在 `ResLandConfData`
    行中不存在 → 客户端回退默认值；改用 `x*10000+y` 后正常。
  - 镜头尺度：约 128px/格、视口仅 ±8 格左右；城中心视角下外圈资源地/怪物都在屏幕外或
    被 3D 城堡挡住。拖到 `(1303,1325)` 后可见资源地 3D 模型（金矿堆、木场/锯木设施、
    农庄/风车、矿场吊机）——位置与 `ResLandConfData` 中 `(1302,1314)/(1304,1314)/(1294,1314)/
    (1299,1308)` 等格子吻合，确认为我方推送的资源地实体（图 125）。
  - 客户端日志：`找不到AB文件=0`、`WorldTile*Data not exists=0`、`GetOrLoadCfgByKey Failed=0`、
    `服务器未下发 moveComponent=0`、`OnCombatArmy … null=0`。
- 未确认/下一步：资源地等级数字/图标（需更远镜头或 `displayComponent`/地图层）；怪物在当前
  镜头下尚未明确辨认；`FogMapGetNtf(695)` 官方字段；`WET_BigWorldCity/WET_RichResource`
  本地推送；`WET_Army` 完整样本。
