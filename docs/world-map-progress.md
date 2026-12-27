# 世界地图打通记录（2026-12-27 晚 · Round 31 续作 / Round 32 更新）

> 本文记录把「世界地图/OutsideScene」从阻塞变为实机可用的过程，以及私有服 CDN 资源包
> 的获取方式。Round 32 用官方客户端抓包解出了真实协议回包，并据此修正了世界实体格式与
> s1004 世界坐标；详见 `docs/official-tgcp-decrypt-notes.md`。
> 配套：`README.md`、`docs/blockers-report.md`、`docs/update-record-plan.md` §33/§34。

## 1. 结论（先看这里）

- **世界地图阻塞已解除**：客户端从内城点击地图按钮，日志出现
  `ORIGINAL_SCENE_POST_ENTERED OutsideScene`，进入大地图；可平移、可点主城按钮回到
  **自有城池的 3D 世界场景**（城墙、建筑、草地、树木正常渲染），资源日志**零缺失**。
- 开启世界地图需要两件事：
  1. **动态 Puffer 资源**（来自作者 CDN）：`puffer1004`（世界场景 bundle + 地图 bytes，311 文件 / 170MB）
     与 `puffer1` 的 `bundle/environment` + `scenes` + `prefabs`（约 4,050 文件 / 522MB；
     世界公共美术，含 `mountain/mountaingrass`、`mountain/mounthuang` 等）。
  2. **版本号回包对齐**：`Login_S2C_Msg.terrainVersion(9)` 必须为 **817**、
     `resourceLandVersion(17)` 必须为 **1697231488**；原来写 `1` 会导致弹窗
     “Wild Terrain Version not match … Outside Resources Version not match”。
- **私服资源包**：作者 CDN `http://box2.0h7cf7.com/cfdg/` 可直接按 APK 内
  `assets/cfdg-meta/1.28.0.10090/manifest-*.json`（14,930 项，含 `key`/`bytes`/`md5`）
  下载，**无需账号登录**。已用 `analysis/fetch_puffer.py` 全量下载并逐文件 MD5 校验：
  **14,930 文件 / 4,782.0 MB / 0 失败**（保存在本机 `analysis/puffer/`，未上传 GitHub）。
- **世界实体推送**已打通最小闭环：`WorldEntityNtf(994)`（玩家城
  `WET_PlayerCity` + `componentMap` 的 Position/City 组件）与
  `InViewEntityListNtf(1415)`，并在 `userAttr.worldInfo` 补 `bigScenePos/currentScenePos`、
  在 `sceneUserAttr.castleEntity(17)` 填同一份城市实体。客户端收到后无报错，
  主城按钮变为城堡、点击可定位/进入自有城池 3D 场景。
- **Round 32 更新（官方回包对照后）**：
  - 解密官方客户端 TGCP 流量（AES-128-CBC + LZ4 + 带 tag 子帧），取得真实
    `RootAttrNtf(552)`、`WorldEntityNtf(994)` 等；详见
    `docs/official-tgcp-decrypt-notes.md`。
  - 真实 `WorldEntityNtf` 完整实体用 **`compatibleComponentMap(51)`**（字段号=组件类型号），
    并以 **tag `0x40`** 子帧下发；RootAttr 的 `sceneUserAttr.castleEntity` 才用
    `componentMap(50)`。本地 `world.py` 已按两种编码分别实现。
  - 官方世界坐标 `(375,157)` 对应的是**更新版本的另一张世界地图**；本地单机包的 s1004 世界
    在该处是 0xC0 水体（`MapGridInformation.bin` 2500×2500 格子图）。改用 s1004 中央区域 10
    的陆地格 `(1310,1332)` → 世界坐标 `(262100,266500)`（200 单位/格）。
  - 补装 `puffer2`（世界建筑美术）并修正属主/权限（`u0_a51`、`a+rX`），
    `DynamicResIndexCache` 收录 427 条；实机 `OutsideScene` 渲染出**真实 3D 陆地地形 + 城堡
    模型/护盾/等级/名字/`免` 标记**，资源缺失与 `WorldTile*Data not exists` 均为 0。

## 2. 关键发现与协议号

### 2.1 资源（Puffer）

- APK：`chongfan1218.apk`（1.28.0.66，内部版本 1.28.0.10090）。
  `assets/cfdg-meta/1.28.0.10090/manifest-edac26831f1d31ddc40e64499ac0c898.json`
  列出 14,930 个动态文件；路径 `dynamic/puffer<N>/...` 对应设备
  `<IFS>/res/dynamic/puffer<N>/...`。
- 作者 CDN 仍在线：`http://box2.0h7cf7.com/cfdg/`。下载 URL = `CDN + manifest.key`。
  例：`.../cfdg/bootstrap/1.28.0.10090/res/dynamic/puffer1004/bundle/environment/world/misc/minimap/s1004/t_infinitezoommapleftdown_c.webp`
  （实测 MD5 一致）。`latest.json` 返回 r18o / version 1.28.0.10090。
- 完整包按 puffer 分组：puffer1 10,360 文件 2,332.6MB、puffer0 1,281 文件 1,625.9MB、
  puffer15001 971 文件 45.9MB、puffer2 427 文件 60.1MB、puffer5 318 文件 53.4MB、
  puffer1004 311 文件 170.2MB、puffer10001 304 文件 36.2MB、puffer4 267 文件 150.9MB、
  puffer2002 105 文件 60.6MB、其余小包略。
- 下载脚本：`analysis/fetch_puffer.py`（可续传、MD5 校验、`--packs` 选包、`--match` 路径过滤、
  `--cdn` 换镜像、`--workers` 并发）。例：
  ```
  python analysis/fetch_puffer.py --packs all --workers 12 --out analysis/puffer
  python analysis/fetch_puffer.py --packs 1 --match bundle/environment/,bundle/scenes/,bundle/prefabs/
  ```
- 模拟器已安装：`puffer1004` 全部 311 文件；`puffer1` 的 `bundle/environment`
  （约 3,950 文件 / 522MB）、`bundle/scenes`、`bundle/prefabs`。其余包已在本机下载，
  需要时可继续 `adb push` 到 `<IFS>/res/dynamic/puffer<N>/`。

### 2.2 世界场景入口与版本号

- 内城地图按钮：`(85, 950)`（原始 1920×1080 坐标）；点击后 `SwitchScene` 进
  `OutsideScene`。
- 版本校验（客户端 `outside.tba`）：`WildVersion` 来自 `Login_S2C.terrainVersion(9)`；
  `ResourceLandVersion` 来自 `Login_S2C.resourceLandVersion(17)`。
  - 修复：`server/game_protocol.py` 中 `build_login_response`：`vint(9, 817)`、`vint(17, 1697231488)`。
  - 之前弹窗：`Wild Terrain Version not match: # Client = 817 # Server = 1` /
    `Outside Resources Version not match: # Client = 1697231488 # Server = 1`。
- 世界坐标尺度：客户端 `UpdatePlayerView(115)` 的 `newPointId` 中 `x=y=250100`
  对应界面坐标 `1250,1250`，约 **200 单位/格**；地图平移后坐标同步变化
  （如 250700 → 1253）。`worldInfo` 使用同一 `proto_WorldPosition`。

### 2.3 世界实体协议（名字 → 协议号）

客户端 `Outside.Map.Net.OutsideMapNet` 只注册推送处理，不主动请求实体：
`WorldEntityNtf`、`InViewEntityListNtf`、`SceneEventNtf`、`FogMapGetNtf`、
`EntityHighFreqDataNtf`、`EntityMoveNtf`、`WorldEntityDetailNtf` 等。

协议号来自客户端 IL2CPP 的 `MessageType` 表（字段顺序与已知 ProtoId 在连续区间内偏移恒定，
用相邻已知 ID 插值），关键值：

| 名称 | 协议号 | 备注 |
|---|---|---|
| `FogMapGetNtf` | **695** | 在 `FogMapGet_C2S(694)` 与 `_S2C(696)` 之间 |
| `WorldEntityNtf` | **994** | 位于 `ReportWorldEntityVersionError_S2C(993)` 与 `CreateRaidScene_C2S(996)` 之间 |
| `SceneEventNtf` | **995** | 同上 |
| `InViewEntityListNtf` | **1415** | 字段 1199 插值；1416=ClientPerformance |
| `EntityMoveNtf` | **2302** | |
| `EntityHighFreqDataNtf` | **2303** | |
| `WorldEntityDetailNtf` | **2519** | |

### 2.4 本次推送的实体数据（`server/world.py`，Round 32 版）

- 坐标/区域：`WORLD_ZONE_ID=1141`、`WORLD_SCENE_ID=1`、`PLAYER_CITY=(262100,266500)`
  （`world_position()` 只发 `zoneId/sceneId/x/y`，`sceneType` 保持 0；官方实测参数）。
- `WorldEntityNtf(994)` 完整快照（**tag `0x40`**）：`fullUpdateEntity*` + `viewLayer=1`；
  每个实体用 **`compatibleComponentMap(51)`**（组件字段号即 `EntityComponentType`）：
  - 玩家城 `WET_PlayerCity(1)`：`1 city`（level/power/civilAge/civilType + 48h 新兵护盾 +
    territoryPower=100 + lordTitle 30000 / castleSkin 20019 / badge 80000）、
    `201 baseCombat`、`202 defendGroup`、`203 wall`(250k)、`206 position`(entitySize=3)、
    `209 group`(AGS_Arrived)；`propertyOwner` 带 uid/name/allianceId/ageLevel/civilType/
    bornCityTimeMs/seasonFactionType。
  - 怪物 ×4 `WET_Monster(7)`：`3 monster{confId, belongCityId}` + `201 baseCombat` +
    `206 position`，位置在城周围 s1004 陆地。
- `sceneUserAttr.castleEntity(17)`（RootAttrNtf 内）：仍用 **`componentMap(50)`**
  `{key, proto_EntityComponentValue}`，组件 1/201/202/203/206/208/209 与官方一致
  （含 `isFieldSwitched=2000`）；客户端地图用它画“我的城堡”。
- `InViewEntityListNtf(1415)`：`entityList=[城,4 只怪]`（packed int64）。
- `FogMapGetNtf(695)`：`errcode=0, sceneId=1, type=FULL(0), fullOpen=true`（仍待对照官方
  实际字段；官方抓包窗口内未出现该消息）。
- `userAttr.worldInfo`：`bigScenePos(18)`、`currentScenePos(19)` 都指向 `(262100,266500)`；
  `province/bornProvince` 仍用 `p.state_id`（保持 e2e 测试/出生流程）。
- 触发：收到 `UpdatePlayerView(115)` 时（世界场景每帧/平移都会发）一并回
  `116` + `994(tag 0x40)` + `1415` + `695`（2 秒节流）。
- 发现：`puffer1004/bytes_story/story_1004/MapGridInformation.bin` 是 2500×2500 世界格子图，
  `ResLandConfData.pbin` 给资源地（conf/sub/level/格子索引）；详见
  `docs/official-tgcp-decrypt-notes.md` §6。

## 3. 实机证据（截图）

- `docs/screenshots/120-world-map-outside.png`：世界地图（OutsideScene）HUD 与羊皮纸地图。
- `docs/screenshots/121-world-map-main-city-button.png`：进入世界 + 主城按钮变城堡（实体被识别）。
- `docs/screenshots/122-world-own-city-3d.png`：点击主城按钮后，自有城池 3D 场景
  （城墙、建筑、草地、树木、HUD 全部正常；世界场景资源零缺失）。
- `docs/screenshots/123-world-s1004-land-castle.png`：Round 32：s1004 陆地 `(1310,1332)`
  的真实 3D 地形（草地/土路/树木/营地图元）+ 城堡/护盾/等级/名字/`免`。
- `docs/screenshots/124-world-official-coord-is-sea.png`：按官方坐标 `(375,157)` 在 s1004
  只能看到海面（0xC1 水体），说明官方坐标不适用于本地 s1004 世界。
- 原始分析截图：`analysis/r32_world4.png`（首次 OutsideScene）、`analysis/r33_world1.png`、
  `analysis/r36_world1.png`、`analysis/r36_citybtn.png`、`analysis/r50_a.png`（Round 32 陆地城堡）、
  `analysis/r49_c.png`（s1004 海面）、官方参考 `analysis/r43_b.png`/`r44_e.png`。

## 4. 仍待继续

1. **城/地形已显示**：s1004 陆地坐标下 3D 地形 + 玩家城堡/护盾/名字/等级已渲染（图 123）。
   但**资源地与怪物实体**仍未在地图上出现：
   - 城主画面很可能来自 RootAttr 的 `sceneUserAttr.castleEntity`（地图专用），
     `994` 完整实体批（tag 0x40 + `compatibleComponentMap`）是否被客户端实体层消费尚未单独验证；
     建议做对照实验：临时去掉 `castleEntity`，看城是否仍由 994 渲染；或查客户端实体日志。
   - 资源地实体字段（`proto_ResourceLandAttr.id` / `resourceLandCombineConfId` 与
     `ResLandConfData` 中 conf(10001/10002/20001/20002/30001/30002)/sub/level 的对应）待确认；
     官方抓包本次只拿到怪物的 `fullUpdateEntity` 样本。
   - 怪物 confId 12/211 来自官方更新版世界配置；s1004 的 `MonsterUnitConf` 是否含同 id 待核。
   - `FogMapGetNtf(695)` 官方参数未抓到，仍待继续调 `type/width/height/fogByteArray/compressType`。
2. **世界实体种类**：官方样本确认了怪物完整快照（`WET_Monster` + monster/troop/position/
   move/behavior/baseCombat）与移动增量（`EntityMoveNtf(2302)`，tag 0x20）；
   资源地(`WET_Resource` + `ResourceLandAttr{id,state,resourceLandCombineConfId,…}`)、
   名城(`WET_BigWorldCity`)、部队(`WET_Army` + `ArmyAttr{moveAttr,combatAttr,troop,…}`) 的
   完整样本尚待抓到。
3. **行军/采集/战斗**：`CreateMarch(159)`、`QueryMarchPath(535)`、`ForecastMarch(1326)`、
   `GetWorldEntityDetail(990/991)` 等尚未实现；真实世界战斗、战报 Ntf 未接入。
4. **私服账号/在线入口**：用户提供的账号已在玩家中心登录成功（`cfdg.ytxzty.cn`，
   区服 S1 / 角色 领主2098 Lv.3 / 商城可达）；但 `aiff.fun` 的 Android 与 iOS 客户端
   经核实都是 **CFDG 本地单机模式**构建（默认连 `127.0.0.1`，无在线服地址），
   玩家中心/API 也未暴露在线游戏服地址。在线客户端或登录器/服务器地址待确认，
   详见 `docs/private-server-login-notes.md`。若能在真实在线客户端抓包，可对照真实世界的
   `WorldEntityNtf`/`FogMapGetNtf`/`userAttr.worldInfo`/`cityQueueInfo` 等回包。
   Round 32 已改用用户新装的**官方腾讯正版客户端**抓取同类真实回包并完成解密对照
   （见 `docs/official-tgcp-decrypt-notes.md`）。
5. 其余阻塞（任务条件、英雄升级、技能第三槽、AOEPBIN 配置、战报详情等）见
   `docs/blockers-report.md`。
