# 世界地图打通记录（2026-12-27 晚 · Round 31 续作）

> 本文记录把「世界地图/OutsideScene」从阻塞变为实机可用的过程，以及私有服 CDN 资源包
> 的获取方式。配套：`README.md`、`docs/blockers-report.md`、`docs/update-record-plan.md` §33。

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

### 2.4 本次推送的实体数据（`server/world.py`）

- `proto_WorldEntityAttr`：`entityId=9000000000+uid`（本档 16116277387）、
  `entityType=WET_PlayerCity(1)`、`entityCommon`、`propertyOwner(uid,name,civilAge,civilType)`、
  `componentMap`：
  - `ECT_Self_PlayerCity(1)` → `componentUnion.city`（`proto_WorldBuildingCity`：level/power/civilAge/civilType/state=Idle）
  - `ECT_Common_Position(206)` → `componentUnion.positionComponent`（`proto_PositionAttr{position=WorldPosition{zoneId=1,sceneId=1,x=250100,y=250100,sceneType=WST_BigWorld(1)}}`）
- `WorldEntityNtf(994)`：`zoneId=1, sceneId=1, fullUpdateEntity=[city]`。
- `InViewEntityListNtf(1415)`：`entityList=[16116277387]`（packed int64）。
- `FogMapGetNtf(695)`：`errcode=0, sceneId=1, type=FULL(0), fullOpen=true`（尝试全图开雾；
  当前版本尚未看到明显开雾效果，留待继续调 `sceneId/width/height/fogByteArray`）。
- `userAttr.worldInfo` 增补：`bigScenePos(18)`、`currentScenePos(19)` = 同一世界坐标。
- `sceneUserAttr.castleEntity(17)`：填入同一份城市实体（客户端无限缩放地图
  `modbundle_infinitezoom` 读取 `sceneUserAttr.castleEntity` 画“我的城池”）。
- 触发：收到 `UpdatePlayerView(115)` 时（世界场景每帧/平移都会发）一并回
  `116` + `994` + `1415` + `695`（2 秒节流）。

## 3. 实机证据（截图）

- `docs/screenshots/120-world-map-outside.png`：世界地图（OutsideScene）HUD 与羊皮纸地图。
- `docs/screenshots/121-world-map-main-city-button.png`：进入世界 + 主城按钮变城堡（实体被识别）。
- `docs/screenshots/122-world-own-city-3d.png`：点击主城按钮后，自有城池 3D 场景
  （城墙、建筑、草地、树木、HUD 全部正常；世界场景资源零缺失）。
- 原始分析截图：`analysis/r32_world4.png`（首次 OutsideScene）、`analysis/r33_world1.png`、
  `analysis/r36_world1.png`、`analysis/r36_citybtn.png`。

## 4. 仍待继续

1. **远景地图图标**：米色地图上尚未看到自己城池/资源点图标（主城按钮已变城堡、可进入 3D 城）。
   可能需：
   - 继续调 `FogMapGetNtf`（`sceneId`、`width/height/minFogWidth/minFogHeight/fogByteArray`），
     让迷雾正确揭开；
   - 检查无限缩放地图需要的 `worldInfo.currentScenePos` 与实际 `castleEntity.position`
     坐标尺度是否一致（界面显示 1250,1250 vs 进城后坐标 `3462,000`，需进一步确认地图
     相机与实体坐标换算）；
   - 参考真实服下发的 `WorldEntityNtf` 字段（可用私服账号在真实客户端抓包对比）。
2. **世界实体种类**：目前只推了玩家城；资源地(`WET_Resource` + `ResourceLandAttr`)、
   蛮族(`WET_Monster` + `MonsterAttr.confId`)、名城(`WET_BigWorldCity` + `BigWorldCityAttr`)、
   部队(`WET_Army` + `ArmyAttr`) 需要对应配置 id 与视图数据。
3. **行军/采集/战斗**：`CreateMarch(159)`、`QueryMarchPath(535)`、`ForecastMarch(1326)`、
   `GetWorldEntityDetail(990/991)` 等尚未实现；真实世界战斗、战报 Ntf 未接入。
4. **私服账号/在线入口**：用户提供的账号已在玩家中心登录成功（`cfdg.ytxzty.cn`，
   区服 S1 / 角色 领主2098 Lv.3 / 商城可达）；但 `aiff.fun` 的 Android 与 iOS 客户端
   经核实都是 **CFDG 本地单机模式**构建（默认连 `127.0.0.1`，无在线服地址），
   玩家中心/API 也未暴露在线游戏服地址。在线客户端或登录器/服务器地址待确认，
   详见 `docs/private-server-login-notes.md`。若能在真实在线客户端抓包，可对照真实世界的
   `WorldEntityNtf`/`FogMapGetNtf`/`userAttr.worldInfo`/`cityQueueInfo` 等回包。
5. 其余阻塞（任务条件、英雄升级、技能第三槽、AOEPBIN 配置、战报详情等）见
   `docs/blockers-report.md`。
