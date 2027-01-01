# 《重返帝国》1.28.0.66 自建本地服务端（CFDG Local Backend）

针对你提供的客户端 `chongfan1218.apk`（版本 **1.28.0.66**，包名 `com.chongfn.tmaoe`）从零实现的**兼容服务端**。它替代原作者的盒子登录后端、CDN 与游戏服，使客户端可以在本机完成：

**盒子账号登录 → 目录服选服 → 登录游戏 → 自动跳过新手战役 → 进入内城 `CityScene` 并稳定保持在线。**

> **仓库说明（GitHub）**：本仓库为《重返帝国》1.28.0.66 自建本地服务端（CFDG Local Backend）的**源代码、服务端配置、文档与验收截图**。**不包含**客户端 APK、解密后的配置表、PC 客户端资源与逆向工具（`chongfan1218.apk`、`tools/`、`analysis/decrypted_pbin/` 等均未提交）；`analysis/` 下保留了协议/配置提取脚本与小体积中间数据（`apk_net_pb/`、`pc_proto_ids.json`、`save_canonical_*.json`、`sample_battle_report*.json`），复现解密/提取需自备客户端 APK。


> **最新进展（2026-12-27 晚 · Round 32）：官方客户端 TGCP 流量已解密，世界地图显示真实 3D 地形 + 城堡。** 在模拟器抓官方腾讯客户端流量（TGCP key_mode=2：ACK 明文回 AES-128 密钥；AES-128-CBC + LZ4 + 带 tag 子帧），解出真实 `RootAttrNtf(552)`、`WorldEntityNtf(994)`、`SubscribeEntity(937)` 等（工具 `analysis/pcap_tgcp_decode.py`、`analysis/proto_decode.py`；详见 `docs/official-tgcp-decrypt-notes.md`）。据此修正：① 世界实体完整快照用 `compatibleComponentMap(51)`（组件字段号=组件类型号）+ tag `0x40` 子帧，RootAttr 的 `sceneUserAttr.castleEntity` 仍用 `componentMap(50)`；② 官方坐标 `(375,157)` 属于更新版世界，本地 s1004 世界在该处是水体，改取 `MapGridInformation.bin` 陆地格 `(1310,1332)` → `(262100,266500)`；③ 补装 `puffer2` 世界建筑美术并修正目录属主/权限。实机 `OutsideScene` 已渲染真实 3D 陆地地形（草地/土路/树木/营地图元）+ 城堡模型/护盾/等级/名字，`找不到AB文件`、`WorldTile*Data not exists` 均为 0；`run-tests.cmd` 68 项通过（截图 123–124；详见 `docs/world-map-progress.md`）。**Round 32 续**：抓官方更多世界样本得到资源地/名城/富矿真实 `fullUpdateEntity`，确认 s1004 `ResLandConfData` 行按 `格X*10000+格Y` 索引、实体 `resourceLand.id=格X*10000+格Y`、`resourceLandCombineConfId=f21`（与官方 story_6003 对照验证）；本地已推送 48 块外圈资源地（3D 金矿/木场/农庄/矿场模型，截图 125），并给怪物补齐 `moveComponent/behaviorComponent`，`GetOrLoadCfgByKey`、`服务器未下发 moveComponent` 等报错清零。怪物/资源地的图标与等级数字显示、官方 `FogMapGetNtf` 仍待继续。
>
> **历史进展（Round 31 续作）：世界地图阻塞已解除。** 从作者 CDN 获取动态 Puffer 资源包（14,930 文件 / 4.78GB：`puffer1004` 世界场景 + `puffer1` 世界美术等），修正 `Login_S2C` 的 `terrainVersion=817`、`resourceLandVersion=1697231488`，并新增 `WorldEntityNtf(994)`/`InViewEntityListNtf(1415)`/`FogMapGetNtf(695)` 推送与 `sceneUserAttr.castleEntity`。实机已进入 `OutsideScene`、可平移地图、点击主城按钮渲染自有城池 3D 场景，世界资源零缺失（截图 120–122；详见 `docs/world-map-progress.md`）。此外，私服账号已在玩家中心登录验证（S1 / 领主2098），但 `aiff.fun` 双端客户端经核实均为本地单机包，在线游戏入口待确认（详见 `docs/private-server-login-notes.md`）。以下 Round 30 内容为当时历史状态。

> 当前状态（2026-12-27 第三十三轮 / Round 30，收官验收）：**本轮做全量回归 + 实机冒烟并给出最终验收与缺口清单**。① 回归：`run-tests.cmd` → **64 项全部通过**（`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20）。② 实机冒烟（标准档干净重启）：登录进城（`ORIGINAL_LOGIN109` / `ORIGINAL_SCENE_POST_ENTERED CityScene`）；HUD 势力 2,675、领地 0/0、资源 122万/152万/122万/122万（上限 600万）、帝国币 21.5万、铜币 100440、5000，任务栏“序章 增援皇城 (1/1)”，邮件红点 **3**（截图 118）；系统邮件列表含欢迎信（附件 木材 3000/食物 3000/训练加速×2）与维护公告（截图 119）；领取欢迎信 `510 → GetMailReward id=1001 rewards=[101×3000,102×3000,6003×2] → 511+1428+182`（HUD 木材 122万/食物 152万、6003 10→12）；战争页签战报邮件 `137 → 138(368B, extraData) + 182` → “大获全胜 / 领主大人用兵如神，横扫敌军。/ 与资源地守军·一队的战报 / 领主 vs 资源地守军·一队 / 总战力 -174 vs -1600 / 战损比 1:9.2 / 精锐剑士 1500（阵亡 61/重伤 56/轻伤 57/剩余 1326）/ 士兵总数 1600（阵亡 560/重伤 520/轻伤 520/剩余 0）”；训练 2100 精锐剑士 `155` 入队 → ✕ 取消 `929 {1:5}` → `refund {2:209900}`、队列清空、精锐剑士 1500→1501（已训练 1 人保留）；恢复标准档 `analysis/save_canonical_r30_clean.json`，服务端 PID **44980**、客户端 PID **37150** 在线（详见 §9 与 `docs/update-record-plan.md` §32）。③ **最终结论**：30 轮内已把服务端从“可登录进城”推进为**内城经营 + 设施研究/预约/效果 + 英雄养成（属性点/升星/技能升阶）+ 士兵训练/取消 + 道具背包 + 邮件（系统/战报详情/收藏）+ 沙盒战斗模拟与战报概览**的可玩单机沙盒；但**世界地图/行军/资源点占领/真实战斗接入（Android 缺 `s1004` 世界 bundle 阻塞）**、真实任务条件链、英雄升级/技能升级、士兵治疗、联盟/招募/商城等仍未实现，**“完整可玩”的总体目标未全部达成**，目标保持 active、不标记完成。

![内城建筑渲染](docs/screenshots/06-city-buildings.png)

> 上图为第二轮实机画面：服务端下发真实资源、货币、势力、主线任务与建筑坐标后，客户端渲染出风车、农田、民居、城镇中心/营地、兵营等建筑。

---

## 1. 快速开始（本机 + MuMu 模拟器）

### 环境

- Windows 10/11，Python **3.10+**（当前在 Python 3.14 上验证）
- 仅一个第三方依赖：`cryptography`（AES-128-CBC）

```powershell
python -m pip install -r server\requirements.txt
```

- 模拟器：MuMu Player（Android 15 x86_64，带 arm64 转译），已安装 `chongfan1218.apk`
- 首次运行 APK 时，BootActivity 会从 APK 内释放约 **2.23GB / 31,794 个**基础资源，需要等待几分钟

### 启动服务端

双击 `start-server.cmd`（前台窗口），或双击 `start-server-background.cmd`（隐藏后台运行），或手动：

```powershell
python server\cfdg_server.py
```

- HTTP（盒子账号 API + 自建 CDN）：`http://127.0.0.1:19282`
- 游戏 TCP（TGCP 0x3366）：`127.0.0.1:12101`
- 健康检查：<http://127.0.0.1:19282/healthz>
- 停止：`stop-server.cmd`

### 连接模拟器（一键脚本）

模拟器已启动、APK 已安装并至少运行过一次后：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\adb-connect.ps1
```

脚本会：`adb root`（MuMu 需开启 root）→ `adb reverse tcp:19282` 与 `tcp:12101` → 推送
`local-server.json` 到 `/sdcard/Android/data/com.chongfn.tmaoe/files/local-server.json` → 重启客户端 → 打印服务端/客户端关键日志。

常用参数：

| 参数 | 说明 |
|---|---|
| `-Adb <路径>` | adb 路径，默认 `D:\softwares\MuMuPlayer\nx_main\adb.exe`，也可用 PATH 中的 `adb` |
| `-Serial emulator-5554` | 设备序列号 |
| `-NoRestart` | 只做反向代理与配置推送，不重启客户端 |
| `-NoRoot` | 跳过 `adb root`（非 MuMu 设备或已 root） |
| `-HostIp 192.168.x.x` | 真机/局域网模式：不再做 reverse，配置改为直连该 IP |

### 登录账号

- 默认测试账号：**`player` / `player123`**（已存在于 `server/data/box.sqlite3`）
- 默认开启自动注册：**第一次登录的任意新账号会自动创建**，之后使用相同密码登录
- 若客户端显示登录框：账号 `player` 已预填，只需在密码框输入 `player123` 点击“进入游戏”
- 账号管理：

```powershell
python server\cfdg_server.py --list-users
python server\cfdg_server.py --create-user myname --password mypass
python server\cfdg_server.py --create-user myname --password newpass --reset-password
```

生产/多人环境建议关闭自动注册：启动时加 `--no-auto-register`。

> 若删除 `server/data/box.sqlite3`，`player` 账号也会消失，新库里首次登录会自动注册同名账号并采用你当时输入的密码。

---

## 2. 已实现并验证的流程

| 阶段 | 消息 | 结果 |
|---|---|---|
| 盒子账号 | `POST /auth/box/login`、`/session/check`、`/logout`、`GET /local/profile` | ✅ 登录、校验、登出、资料、SQLite + PBKDF2、失败限流 |
| 自建 CDN | `GET /cfdg/bootstrap/latest.json`、`manifest-*.json`、`image-map-*.json` | ✅ base-only 清单（`files: []`），**不访问作者原 CDN** |
| TGCP 握手 | SYN `0x1001` → ACK `0x1002` → AUTH_REQ `0x2001` → AUTH_RSP `0x2002` → READY `0x6002` | ✅ pack_version=11 / version=12，key_mode=2 静态 AES-128-CBC + TSF4G 填充；READY 需带 32 字节扩展 |
| 目录服 | `DirGetAllSvrList` 100/101、`DirGetStorySeasonServerList` 2648/2649、`DirGetPlatFriend` 1521/1522、`PreSyncActivityConfigureFiles` 2091/2092 | ✅ 客户端选择本服 `GameServerID=1` 并进入登录任务 |
| 登录 | `Login_C2S` 108 → `RootAttrNtf` 552 + `Login_S2C` 109 | ✅ `ORIGINAL_LOGIN109 uid=7116277387`，登录框隐藏 |
| 跳过新手 | `RootAttrNtf` 中 `userAttr.newbieInstance.newbieOver/skipNewbie=true` | ✅ 日志 `[InitialProcess] already newbie over! goto nextStep!`，不再进入新手 RaidScene（否则约 22 秒后 `raid time out!` 并自动登出） |
| 出生州 | `RootAttrNtf` 中 `userAttr.worldInfo.bornProvince=1`；`GetStateCityBornInfo` 1279/1280、`SelectWorldCityBornState` 1293/1294 | ✅ 首次或需要时显示选州界面；标记已出生后再次登录**直接进内城**，不再弹选州 |
| 进入城市 | 场景事件 `SceneEvt.Entering/Entered/PostEntered, CityScene` | ✅ `ORIGINAL_SCENE_POST_ENTERED CityScene`；3D 内城 + HUD 正常显示 |
| 真实 HUD 数据 | `RootAttrNtf` 中 `userAttr.money / powerInfo / lordInfo / playerProfileInfo / basicInfo` 与 `rootAttr.sceneUserAttr.resourceAttr` | ✅ HUD 显示势力 2,500、资源 12 万（+7200）、货币 100000 / 5000 |
| 主线任务面板 | `userAttr.taskInfo`：`task` 条目（含 `conditionGroup`）+ `nowMainTaskId=110010` + `taskExtraInfo.mainTaskExtra.nowChatper=1` | ✅ 任务栏显示真实章节 `序章 增援皇城 (1/1)`，`load chpater conf failed chapterId:0` 报错消失 |
| 内城 3D 建筑 | `userAttr.cityInfo.cityBuilding`：10 座建筑（id/type/level/pos），类型取自 `CityElementType` 枚举 | ✅ 城市渲染出风车、民居、农田、营地、兵营等；点击建筑弹出 `城镇中心`、`市集` 等交互面板及升级详情（等级 10→11、仓库上限 180万→200万、资源消耗 30万×3） |
| 玩家存档 | `server/data/players/player-<uid>.json` | ✅ 首次登录自动建档，重新登录/重启服务端后数据保留；`--data-dir` 可迁移 |
| 内城经济 | `CityUpgradeBuilding` 141/142、`CityCreateBuilding` 143/144、后台每 30 秒资源结算（`CFDG_TICK_SECONDS` 可调） | ✅ **实机验证**：磨坊 Lv10→11（“立即升级”，`isOneClickFinish=1, costMoney=18`）服务端扣木材/石料/黄金各 9000、扣 18 帝国币、等级 +1 并推送；`磨坊 11→12` 面板与资源变化正确；资源按 `rate×20/小时` 累积（360→+7200/小时）并受仓库上限约束 |
| 建筑移动 | `CityMoveBuilding 149/150`：`{1:buildingID, 2:newPos, 5:subType, 6:angleY}` → 更新 `x/y/z`、回 `newPos+buildingID` 与 `RootAttrNtf` | ✅ **实机验证**：剑士营（id7）拖拽到新位置并点“确定”，服务端日志 `CityMoveBuilding id=7 old=(22,0,-16) new=(36,-0.0009,-42)`、`sent S2C type=150 note=moved`；客户端落位且重启后仍在新位置（截图 69–71）。单测覆盖移动成功、未知建筑 `BUILDING_NOT_FOUND`、建造队列中 `BUILDING_IN_QUEUE` |
| 城堡设施研究 | `ResearchTech 202/203` + `userAttr.castleTech(71)` + `cityQueue` type18（`CQT_CastleTechResearch`）+ `cityEventCastleTechResearch(9)` + `454`/`145`/`929` | ✅ **实机验证**：城堡→城堡设施→后勤营，`202` 入队扣 4.1万木/4.1万石/5.5万金，面板“正在升级”显示倒计时+进度条；立刻升级 `454 {ESUT_DIAMOND, money:18}` 扣 18 帝国币立即完成（1/15、等级 1→2、出征上限 2000→4000）；Lv2 计时到期经 `145` 升到 2/15 并自动回到空闲；空闲态立刻升级 `202 isOneClickFinish=1` 升到 4/15（截图 72–75）。配置 `server/castle_tech.json` 228 行/18 个设施 |
| 城堡设施预约 | 5 个 `CQT_CastleTechResearchReady(73)` 槽 + `cityEventTechResearchReady(27)`；研究中 `202` 转预约；`929` 取消；`145`/`454` 完成或取消后自动晋升；`NFUE_ReservedFeature6(1006)` | ✅ **实机验证**：后勤营研究中→英雄训练场显示“预约升级”→预约后卡片“预约排队中 1”并扣 1.6万/2.5万/4.1万→取消预约 `929` 全额退款→重新预约重启后仍保留→预约中“立刻升级” `202 oneclick` 补 18 帝国币立即完成（1/15，不影响进行中研究）→`454` 完成后勤营后预约的英雄防具所自动晋升并显示倒计时（截图 76–81）。单测覆盖 5 槽/事件 27/重复预约/满 5 拒绝/取消退款/145 幂等/晋升顺序/预约中立即完成 |
| 城堡设施效果 | `30220/30230/30240` 全体英雄三维、`30221–30223` 类型英雄三维、`6001` 部队出征上限、`20001–20004/20031–20034` 兵种攻防% | ✅ **实机+单测**：研究 后勤营/训练场/防具所/补给站 Lv1 后，英雄面板 孙武 160/176/144→163/179/147、曹操 156/171.6/140.4→159/174.6/143.4；编队上限 24,000→30,000（截图 82–86）；兵种攻防%与类型加成由单测与 `sim_battle` 对照验证（无设施 7 回合/攻方剩余 1326 vs 有设施 6 回合/剩余 1359，守军伤害 2640→2208，见 `analysis/sample_battle_report_tech.json`） |
| 训练面板进行中 UI / 取消 / 完成 | 建筑 `occupiedQueueIds(8)`；`cityQueue` type 5–8 空闲/繁忙槽；`cityQueueInfo.*_is_cleared` 全量同步；`929` 取消训练；`454`/`145` 训练分支 | ✅ **实机验证**：训练面板显示“训练中 2100 / 剩余时间 02:54:55 / 进度条 / 已有数量 1500”，约 13 秒后 `已有数量 1506 / 02:54:25`；✕→确认框返还 20.9万→`929 {1:5}` 退款 209300、已训练 7 人保留；完成时城市“训练中 00:00:18”气泡消失、精锐剑士 1503 入账（截图 87–91）。⚠️ 取消后同一会话内面板残留旧状态（重登恢复，截图 92）；加速按钮因无道具未实机（服务端 454/145 训练分支由单测覆盖） |
| 英雄属性点（加点/洗点） | `HeroAddAttr 1006` / `ResetHeroAttr 1040` / `GetHeroProperty 1478→1479`；`property.addPointCnt(3)`、`hero.attrPoint(22)`；`server/player_data.py` `HERO_ATTR_POOL_PER_10_LEVELS=10`、`HERO_ATTR_RESET_COIN=20` | ✅ **实机验证**：Lv20 孙武 20 点，武力+3/守备+2/摧城+1 保存后面板 160/176/144/80→163/178/144/81、剩余 14、存档 `attr_add={1:3,2:2,4:1}`；洗点 20 帝国币（215269→215249）恢复 20 点与 160/176/144/80（截图 93–99）。⚠️ 同一打开期间“剩余可分配点数”不即时刷新，重开面板即正确；单测 `test_hero_attr_points` |
| 道具背包 / 英雄进阶 / 技能升阶 | `userAttr.itemInfo(67)`（`proto_ItemInfoDb.item(1)`）；`HeroStarUp 246/247` `{1:heroId, 2:aimStar}`；`HeroSkillStageUp 1026/1027` `{1:skillId}`；信物道具有 `19018 曹操信物`、`19016 腓力四世信物`、`19004 艳后信物`、`22065 避芒击惰信物` 等；`server/player_data.py` `DEFAULT_ITEMS`、`HERO_STAR_MAX=5`、`HERO_STAR_SACRED_COST`、`SKILL_STAGE_MAX=5`、`SKILL_STAGE_SACRED_COST` | ✅ **实机验证**：曹操 4★→5★（曹操信物 3/2 → 消耗 2 → 满阶，四维 156/171.6/140.4/78→160/176/144/80，截图 100–102）；避芒击惰 1→2 阶（信物 2/1 → 消耗 1）再 2→3 阶（信物 1→0、3 红★），3→4 阶面板 1/2 点“进阶”弹“获取更多信物”（截图 103–106）。⚠️ 技能装配协议已实现，客户端第三槽显示未实机；单测 `test_hero_items_starup_stageup`、`test_hero_equip_skill_protocol` |
| 邮件系统（系统/战报列表） | `SyncMailListNtf 182` / `SyncMailStatusNtf 1428` / `DeletedMailListNtf 689`；`GetHistoryMailList 170/171`、`GetImportantMailList 1554/1555`、`ReadMail 137/138`、`GetMailReward 510/511`、`DeleteMail 172/173`、`ReadAllMail 508/509`、`DeleteAllMail 512/513`、`MailExist 1357/1358`；`MailBriefData.customContent`（系统）/`continueBattle`（战报）；`server/player_data.py` `default_mails`/`build_sync_mail_list`/`claim_mail_reward`/`_battle_brief` | ✅ **实机验证**：登录推送 182（unread=3、系统红点）；系统邮件列表/附件/领取（510→511、HUD 121万→122万、151万→152万、训练加速 10→12、按钮“已领取”）；“一键读取”508→509+RootAttrNtf+1428+182 并“恭喜获得”；“一键删除”512→513+689×2 后系统页签清空；战报邮件在战争页签显示“胜利 / 与资源地守军·一队”（截图 107–112）。⚠️ 战报右侧详情卡仍为模板占位（`extraData.continueBattle` 未构造）；单测 `test_mail_system` |
| 战报邮件详情（continueBattle extraData） | `ReadMail_S2C.extraData` = `MailExtraData{18: MailExtraContinueBattle}`；`BattleReportStatistics`、`BattleSubReportSummaryInfo`、`BattleSideInfo{16:statistics, 18:isAttacker, 105:entityType, 107:profileIndex}`、`ContinueBattleProfile`、`BattleReportAnalysis`（id→标题/结果）；`server/player_data.py` `_battle_stats`/`_battle_extra`/`_mail_extra_data`、`_battle_profile` | ✅ **实机验证**：`hasExtraData=1` → `137` → `138(368B)` 解码成功；战争页签列表“大获全胜 / 与资源地守军·一队”、右侧“与资源地守军·一队的战报 / 领主 vs 资源地守军·一队 / 总战力 -174 vs -1600 / 战损比 1:9.2 / 精锐剑士 1500（阵亡 61/重伤 56/轻伤 57/剩余 1326）/ 士兵总数 1600（阵亡 560/重伤 520/轻伤 520/剩余 0）”（截图 113–114）。⚠️ “详情对比”点击无响应、城池英雄/MVP/曲线未填；单测 `test_mail_system` 含 extraData 断言 |
| 邮件收藏（CollectMail 514/515） | `CollectMail_C2S(514) {1:opType, 2:type, 3:id}`（type/id 为 packed repeated int64）、`CollectMail_S2C(515)` echo；`MailStatus.collectStatus(3)`；`mails_for_tab(tab=5)` 按 collected 过滤；`server/player_data.py` `collect_mails`、`_make_mail(... collected)`、`Player.mails[].collected` | ✅ **实机验证**：点详情卡星标 `514 body 1201011a02e9070801` → `CollectMail op=1 ids=[1001] changed=[(1,1001)]` → `515 + 1428 + 182`；收藏页签（`170 opLevel{tab:5}`）显示收藏的欢迎邮件（星标高亮、附件可领）；再次点星标 `514 ...0802`（op=2）→ 收藏页签“当前没有邮件哦”；已收藏邮件从系统页签移出（截图 115–117）；单测 `test_mail_system` 含 514 断言 |
| 建造队列 / 排队升级 / 预约升级 | `userAttr.cityQueueInfo`：`cityQueue` 槽位（2 个 `CQT_Building(1)` 槽 + **5 个 `CQT_BuildingReady(72)` 预约槽**；Idle=0 / Busy=1）+ `cityEventBuilding` + `cityEventBuildingReady(26)`；`141` 无 `isOneClickFinish` 走队列/预约；`145` 完成/预约幂等应答、`454` 加速、`929` 取消并退款；tick 到期升级并自动晋升预约项；`cityBuilding.tmpLevel`=待升级层数 | ✅ **实机验证**：普通队列（伐木场、城镇中心 Lv12→13、磨坊/伐木场 Lv11→12）与**预约队列**全流程：队列 2/2 满时面板显示“预约升级”（TC Lv13→14：75万×3、繁荣度 106,250/100,000、时长 1天03:25:07）→ 点击发 `CityUpgradeBuilding(141)` → 服务端 `CityUpgradeBuilding(ready-queue) id=1 ready_id=101` 并扣 75万×3 → 建造菜单“排队中”显示“城镇中心13级”卡片（截图 63）→ 取消发 `929` → `CityEventCancel(ready) refund={1:750000,3:750000,4:750000}`、卡片消失（截图 64）→ 重新预约后两条繁忙队列到期，tick 自动晋升 TC 到“升级中”（`from_ready_id=101`、倒计时 1天03:24:23，截图 65）。预约队列上限 5（`READY_QUEUE_LIMIT`），预约槽/事件 id 101–105 对齐；预约事件 `endMillSec` 设 30 天后，避免客户端把等待中的预约当作到期队列反复发 `145`；`145` 对仍在等待的预约返回成功（`ready-queued`）不报错。普通队列残留在截图 30–34/41–44。`454` 加速仅单测；普通队列取消实机未点按 |
| 任务领奖与章节链 | `TaskInfo` 支持 `taskStatus`(0..4)、`taskRewardStatus`(0..2)、完成/进行中两套 `conditionGroup`；`GetTaskReward 204/205`；从 `MainChapterConf` 导出 26 章任务表 `server/chapter_tasks.json` | ✅ **实机验证**：任务栏显示真实章节与奖励预览；点击奖励 → 客户端发 `204` → 服务端发 `205` + `RootAttrNtf`，银币 100000→100500、章节推进（第1章→第2章→第3章）；`CheckTask 206/207` 已响应。奖励 `itemArray` 暂为空（无道具弹窗，资源/货币直接到账） |
| 繁荣度与城镇中心升级 | `userAttr.powerInfo(33)`：`totalPower` + `modulePower(2){id=1003(GMI_CityBuildingManager), power}`；服务端 `building_prosperity_total()` 按建筑类型/等级求和；`CityUpgradeBuilding 141` 支持城镇中心（扣 67万×3、时长 16:52:23 入队） | ✅ **实机验证**：升级面板繁荣度 **0→100,350/67,000**（绿色达标），出现“立即升级/升级（16:52:23）”；`141 body 08011000` 入队后 `12+1 ▶ 13+1`、仓库上限 `250万+50万 ▶ 300万+50万`；到期完成 → 城镇中心 **Lv13**、繁荣度 **106,250**、上限 `300万 ▶ 400万`、势力 2,625 |
| 英雄列表 / 编队数据 | `userAttr.heroInfo(25).heroData`（`proto_Hero{id,level,starLevel,exp,skillSlots...}`）；`sceneUserAttr.heroData(10)`；`sceneUserAttr.presetTeam(15)`（`teamCnt=3` + 主力部队 heroes `[14,18,16]`） | ✅ **实机验证**：英雄面板显示 4 名已拥有英雄（等级 20/20/15/10、星级 5/4/3/2），首位孙武 20 级 5 星、体力 180/180、领兵 8000、技能正常；部队编辑面板显示队伍数据后“保存”可用、队伍槽红点；⚠️ 3D 模型因扩展包未下载显示占位提示，基础属性 0.00；英雄槽位需全盛时代解锁（当前时代 3 显示锁定提示） |
| 文明时代 4（全盛时代） | `CityAgeLevelUp 443/444`；`AGE_UPGRADE_RULES[3]`（260万木/石/金 + 城镇中心 Lv15）；`civilAgeInfo.ageLevel=4` | ✅ **实机验证**：时代面板显示“全盛时代 IV”，资源 `270万/270万/270万`、城镇中心 `15/15` 达标；点击升级 → `443` → 服务端扣 260万×3、`civil_age 3→4`、回 `444+RootAttrNtf`；重启客户端后进入全盛时代（夜景新建筑、扩展菜单、TC Lv15 上限 500 万、资源 10万 后补回 120万）；⚠️ 时代 5 超出客户端配置会导致城市场景黑屏，不可用 |
| 编队保存 | `BatchSetPresetTeam_C2S(1423)` → `BatchSetPresetTeam_S2C(1424)`；`teamType(2)=0`；`PresetTeamUnit`：`id(1)`、`hero(5)` packed、`soldierNum(7)`、`soldierId(8)`、`autoUseHeroSkill(9)`、`autoAddSoldierWhenReturn(10)`、`maxSoliderNum(13)`、`heroOwnerUid(6)` | ✅ **实机验证**：部队编辑面板选“见习枪兵”→ 保存 → `1423 body 0a16 400130e9d2d130 2a030e1210 0801 5000 3800 7800 4801 1000` → 服务端 `BatchSetPresetTeam teamType=0 updated=1 teams=[{id:1,name:'主力部队',heroes:[14,18,16],soldier_id:1,...}]` → 回 `1424+RootAttrNtf`；界面加成 90%→45%；存档持久化；再次保存 payload 已含英雄 `[14,18,16]`；重开面板兵种高亮回默认“精锐剑士”（待对齐） |
| 资源上限 / 仓库 | `userAttr.clientBufferCacheMap` 下发 `BUFFER_ID_WOODSTORAGELIMIT=1276 / GRAINSTORAGELIMIT=1277 / STONESTORAGELIMIT=1278 / GOLDSTORAGELIMIT=1279 / WAREHOUSE_LIMIT=1252`（值 = `resource_cap()`：由配置 buff 1252 驱动：Lv10=180万、Lv11=200万、Lv12=**250万**、Lv13=**300万**、Lv14=**400万**、Lv15=**600万**、Lv16=700万…Lv20=1100万；第十五轮 HUD 实测 `120万/600万`） | ✅ HUD 资源上限先显示 `x/250万`（Lv12），城镇中心升到 Lv13 后显示 **22.6万/300万、150万/300万、23.3万/300万、83万/300万**；资源交易所不再误报“超过仓库上限” |
| 征税 / 免费征税 | `GetTaxBonus 1304/1305`；`TaxCopper 1223/1224`；`userAttr.taxInfo(72)`、`civilAgeInfo(29)`；铜币作为 `RT_Copper` 资源 #7；`clientBufferCacheMap` 下发 `BUFFER_ID_ADDTAX_PER=1330=1.0`（+100% 加成）、`BUFFER_ID_DAILYFREETAXNUM=1331=3` | ✅ **实机验证**：面板显示铜币产量 1/小时、征收可获得 8、征税加成 +100.00%、征收(3/3)、**免费征收(3/3)**；付费征收 `1223 body 0800` → +8 铜币、扣 30 帝国币、提示“铜币 x8”、`paidTaxCntToday` 递增至 3 后面板置灰；**免费征收** `1223 body 0801`（`isFree=true`）→ 铜币 +8、帝国币不变、免费次数 3/3→2/3；每日 3 次上限与跨天重置由服务端校验 |
| 训练村民 | `TrainingPeasant 448/449`；`cityQueueInfo.cityEventPeasantTraining(6)` 定时事件；`cityInfo.peasantInfo`；`BUFFER_ID_PEASANT_CAPACITY=1200=40` | ✅ **实机验证**：上限 buffer 生效后村民训练面板显示 20/40；点击训练（消耗 200 食物）→ `448 body 0814` → 面板显示“剩余时间 00:00:58 / 剩余数量 20/20 / 可用村民 0/40”，HUD 食物 150万→149万；57 秒后服务端 tick 完成并推送 → 村民 20→40（面板 40/40）；`advance_peasant_training` 支持中途进度与到期入账 |
| 升级时代 | `CityAgeLevelUp 443/444`；`civilAgeInfo.ageLevel`；`AGE_UPGRADE_RULES` | ✅ **实机验证**：时代升级面板显示“启蒙时代”效果（英雄位 1→2、资源升级上限 5→10、村民效率 100→200）与需求 60万木/石；点击升级 → `443` → 服务端扣 60万木+60万石、`civil_age 2→3`、发 `444+RootAttrNtf`；重登后城市切换为时代 3 新建筑模型，升级面板下一级“全盛时代”显示 260万木/石/金 + 城镇中心 15 级（当前 12/15，资源不足已正确置灰）。⚠️ 升级瞬间客户端播放缺失的过场视频会黑屏，重启客户端可进入；时代 3 有未实现模块占位浮层（见限制） |
| 资源兑换 | `ResourceExchange 1229/1230`；`BUFFER_ID_TRADEPROPORTION_PER=1328=1.0`、`BUFFER_ID_DAILYTRADELIMIT=1329=10000`、`BUFFER_ID_SPECIALDAILYTRADELIMIT=1334=5000`；`cityInfo.failDailyTradeMargin(6)`/`specialFailDailyTradeMargin(7)` 回传当日已用额度 | ✅ **实机验证**：面板显示 兑换比例 100.00%、今日剩余成交量 10000；木→石 3497 与 木→石 5 两笔成交（1:1）后 HUD/面板同步刷新；服务端记录 `trade_used_today` 并下发 `cityInfo.failDailyTradeMargin`，面板**今日剩余成交量 10000→9995**；超额度请求返回 `TRADE_LIMIT_EXCEEDED`；跨天自动重置 |
| 会话维护 | `HeartBeat` 183/184、`ReportNetConnQuality` 1496/1497、`ClientPerformance` 1416/1417、`ClientLogReport` 1897/1898、`LoginChatStateSync` 431/432、`JoinChatGroup` 303/304、`GetTailMessages` 291/292、`ReportSceneOrientation` 1335/1336、`NewbieClientFlow` 1501/1502（回显）、`CheckWhiteList` 1616/1617 | ✅ 连接稳定，约 30 秒一次心跳 |
| 兜底响应 | 1.26/1.28 对照出的 2,892 组 C2S→S2C 配对（`server/proto_pairs.json`） | ⚠️ 已配对但未专门实现的请求回**空成功包**，避免客户端超时；未识别的请求记录 `unhandled C2S` |

### 关键截图

| 登录框（会话被显式登出后） | 选择出生州（首次/未标记出生时） |
|---|---|
| ![登录框](docs/screenshots/01-login.png) | ![选择出生州](docs/screenshots/02-choose-born-state.png) |

| 首次进入内城 | 再次登录直接进入内城 |
|---|---|
| ![首次进入内城](docs/screenshots/03-city-first-enter.png) | ![再次登录进入内城](docs/screenshots/04-city-after-relogin.png) |

| 真实主线任务面板 | 点击建筑后的交互菜单 |
|---|---|
| ![任务面板](docs/screenshots/07-task-panel.png) | ![建筑菜单](docs/screenshots/09-building-menu.png) |

| 城镇中心升级详情 | 市集面板 |
|---|---|
| ![升级详情](docs/screenshots/08-building-upgrade-panel.png) | ![市集](docs/screenshots/10-market-panel.png) |

| 磨坊升级（立即升级/预约升级） | 升级完成后面板与资源 |
|---|---|
| ![磨坊升级](docs/screenshots/11-mill-upgrade-panel.png) | ![升级完成](docs/screenshots/12-mill-upgraded.png) |

| 任务可领奖（点击宝箱） | 领奖后 HUD（银币/钻石增加） |
|---|---|
| ![任务可领奖](docs/screenshots/14-task-claimable.png) | ![领奖后](docs/screenshots/15-task-rewarded-hud.png) |

| 第 2 章奖励预览 | 领取后（章节推进、银币增加） |
|---|---|
| ![第2章奖励](docs/screenshots/16-chapter2-reward-preview.png) | ![领取后](docs/screenshots/17-chapter2-claimed.png) |

| 征税面板（+100% 加成、征收可获得 8） | 征税到账（客户端提示铜币 x8、征收 0/3） |
|---|---|
| ![征税面板](docs/screenshots/19-tax-panel-bonus.png) | ![征税到账](docs/screenshots/20-tax-copper-reward.png) |

| 城镇中心菜单（Lv12） | 训练村民倒计时（食物 -200、20/20） |
|---|---|
| ![城镇中心菜单](docs/screenshots/21-towncenter-menu.png) | ![村民训练倒计时](docs/screenshots/22-peasant-training-countdown.png) |

| 训练完成（村民 40/40） | 时代升级面板（启蒙时代，需求 60万木/石） |
|---|---|
| ![村民训练完成](docs/screenshots/23-peasant-training-done.png) | ![时代升级面板](docs/screenshots/24-age-upgrade-panel.png) |

| 下一级“全盛时代”需求（TC15 + 260万×3，资源不足） | 时代 3 城市与资源上限（90.2万/184万） |
|---|---|
| ![全盛时代需求](docs/screenshots/25-age3-next-requirements.png) | ![时代3城市](docs/screenshots/26-age3-city-resource-caps.png) |

| 资源兑换（木材→石头 3497，比例 100%） | 兑换确认框 |
|---|---|
| ![资源兑换](docs/screenshots/27-market-exchange.png) | ![兑换确认](docs/screenshots/28-exchange-confirm.png) |

![兑换后 HUD（木 90.2万、石 90.9万）](docs/screenshots/29-exchange-done.png)

| 队列对齐：可用的“升级（00:26:13）”，无“队列已满” | 建造菜单：升级中/排队中两列，槽位“空闲中” |
|---|---|
| ![队列可用](docs/screenshots/30-queue-available.png) | ![建造菜单](docs/screenshots/31-queue-build-menu-idle.png) |

| 城市队列计数 1/2（伐木场排队中） | 升级面板：10+1 ▶ 11+1（待升级 +1） |
|---|---|
| ![队列1/2](docs/screenshots/32-queue-busy-1of2.png) | ![队列中面板](docs/screenshots/33-queue-in-progress-10plus1.png) |

| 倒计时到期：11 ▶ 12，队列清空 | 免费征税(3/3) 可点击 |
|---|---|
| ![队列完成](docs/screenshots/34-queue-complete-11.png) | ![免费征税3/3](docs/screenshots/35-free-tax-3of3.png) |

| 免费征税后(2/3)，铜币 +8、帝国币不变 | 交易额度扣减：今日剩余成交量 9995 |
|---|---|
| ![免费征税2/3](docs/screenshots/36-free-tax-2of3.png) | ![交易额度](docs/screenshots/37-trade-remaining-9995.png) |

| 城市：队列 0/2、仓库上限 250万、势力 2,600 | 君主信息：战力 813,880、势力 2,600 |
|---|---|
| ![城市250万](docs/screenshots/38-city-queue-idle-250w.png) | ![君主信息](docs/screenshots/39-profile-power.png) |

| 繁荣度达标（100,350/67,000），城镇中心可升级 | 城镇中心排队中：`12+1 ▶ 13+1`，扣 67万×3 |
|---|---|
| ![繁荣度达标](docs/screenshots/41-prosperity-tc-ready.png) | ![城镇中心排队](docs/screenshots/42-tc-queue-12plus1.png) |

| 城镇中心 Lv13：繁荣度 106,250、仓库上限 300万→400万 | 城市 HUD：上限 300万、势力 2,625、队列 0/2 |
|---|---|
| ![城镇中心Lv13](docs/screenshots/43-tc-lv13-prosperity.png) | ![城市300万](docs/screenshots/44-city-lv13-300w.png) |

![繁荣度初测：modulePower 1003 = 70,000 时面板显示 70,000/67,000](docs/screenshots/40-prosperity-70000.png)

| 英雄面板：4 名已拥有英雄（首位孙武 20 级 5 星） | 编队面板：presetTeam 已下发（保存可用、队伍槽红点） |
|---|---|
| ![英雄面板](docs/screenshots/46-hero-panel-owned.png) | ![编队面板](docs/screenshots/47-formation-presetteam.png) |

![部队编辑：点击英雄槽提示需升级至全盛时代解锁](docs/screenshots/48-formation-slot-locked.png)

| 全盛时代升级面板（260万×3、城镇中心15/15 达标） | 时代 4 城市：夜景新建筑、HUD 120万/500万 |
|---|---|
| ![全盛时代面板](docs/screenshots/50-age4-upgrade-panel.png) | ![全盛时代城市](docs/screenshots/49-age4-city.png) |

| 编队保存后：见习枪兵、优秀 45%（原卓越 90%） | 重开编队面板：队伍页签 1/2/3、兵种高亮回默认 |
|---|---|
| ![编队保存](docs/screenshots/51-formation-saved-45pct.png) | ![重开编队](docs/screenshots/52-formation-age4-reopen.png) |

| 编队英雄槽解锁：孙武/曹操/腓力四世三张英雄卡（buffer 8025=3） | 点击英雄卡进入英雄列表（`Menu_HeroListN`，孙武详情） |
|---|---|
| ![编队英雄槽已解锁](docs/screenshots/53-formation-hero-slots-unlocked.png) | ![英雄列表](docs/screenshots/54-hero-list-from-formation.png) |

| 编队士兵自动补兵：2,020/24,000（负重 20,200） | 见习弓兵 800/24,000 保存后重开保持（优秀 50%） |
|---|---|
| ![编队 2020/24000](docs/screenshots/55-formation-soldiers-2020-of-24000.png) | ![见习弓兵 800](docs/screenshots/56-formation-archer-800-persisted.png) |

| 精锐剑士 1,500/24,000（卓越 90%，最终干净状态） | 四个兵种页签库存数量（见习枪兵/骑士/弓兵） |
|---|---|
| ![精锐剑士 1500](docs/screenshots/57-formation-sword-1500-of-24000.png) | ![兵种页签](docs/screenshots/58-soldier-tabs-counts.png) |

| 英雄属性实机：孙武 武力160.00 / 守备176.00 / 谋略144.00 / 摧城80.00（原 0.00） |
|---|
| ![英雄属性](docs/screenshots/59-hero-attributes-sandbox.png) |

| 技能面板实机：已获得 8（避芒击惰/毁灭的预示/军神赠礼/燎天之火/灵光乍现/胜利的代价…） |
|---|
| ![技能面板](docs/screenshots/61-skill-panel-8-skills.png) |

| 城镇中心 Lv13→14：队列已满时显示“预约升级” | 建造菜单“排队中”：城镇中心13级预约卡片 |
|---|---|
| ![预约升级按钮](docs/screenshots/62-tc-panel-appointment-button.png) | ![预约排队](docs/screenshots/63-build-menu-appointment-queued.png) |

| 取消预约后“排队中”清空（929 退款） | 繁忙队列到期后预约自动晋升为“升级中”（倒计时 1天03:24:23） |
|---|---|
| ![取消预约](docs/screenshots/64-build-menu-appointment-cancelled.png) | ![预约晋升](docs/screenshots/65-build-menu-appointment-promoted.png) |

| 训练面板：数量 2100 / 消耗 21万食物 / 02:55:00 | 训练进行中：已有数量 1500→1507，食物 150万→129万 |
|---|---|
| ![训练面板](docs/screenshots/66-train-panel-2100.png) | ![训练进行中](docs/screenshots/67-training-progress-1507.png) |

| 缩短队列后 tick 完成：精锐剑士 1529→1530、训练队列清空 |
|---|
| ![训练完成](docs/screenshots/68-training-complete-1530.png) |

| 建筑移动模式：拖拽剑士营到新位置（绿色可放置网格） | 点“确定”落位：服务端 149→150，建筑移到新位置 |
|---|---|
| ![拖拽移动](docs/screenshots/69-building-move-drag.png) | ![移动确认](docs/screenshots/70-building-move-confirmed.png) |

| 重启客户端后建筑仍在 (36,-42)：移动已持久化 |
|---|
| ![移动持久化](docs/screenshots/71-building-move-persisted.png) |

| 城堡设施面板：后勤营 0/15，升级需求 4.1万/4.1万/5.5万，00:16:20 | 研究中：正在升级 00:00:12、进度条、立刻升级 18 帝国币 |
|---|---|
| ![城堡设施面板](docs/screenshots/72-castle-tech-panel.png) | ![研究中](docs/screenshots/73-castle-tech-researching.png) |

| 计时完成（145）：后勤营 2/15、等级 2→3、出征上限 4000→6000 | 空闲态立刻升级（202 oneclick）：后勤营 4/15、等级 4→5、上限 8000→10000 |
|---|---|
| ![设施完成](docs/screenshots/74-castle-tech-completed.png) | ![立刻升级](docs/screenshots/75-castle-tech-instant.png) |

| 选中英雄训练场（后勤营研究中）：底部出现“预约升级”00:21:50，后勤营倒计时 00:16:03 | 预约成功：英雄训练场“预约排队中 1”，底部“立刻升级 / 取消预约”，资源已扣 |
|---|---|
| ![预约升级按钮](docs/screenshots/76-castle-tech-reserve-button.png) | ![预约排队中](docs/screenshots/77-castle-tech-reserved.png) |

| 取消预约（929 全额退款）：恢复“预约升级”按钮 | 重启后预约仍保留：后勤营 00:13:22、英雄训练场“预约排队中 1” |
|---|---|
| ![取消预约](docs/screenshots/78-castle-tech-reserve-cancelled.png) | ![预约持久化](docs/screenshots/79-castle-tech-reserved-persisted.png) |

| 预约中“立刻升级”（202 oneclick 补 18 帝国币）：英雄训练场 1/15、武力 3→6，后勤营研究继续 | 454 完成后勤营后自动晋升：英雄防具所研究中 00:21:47，后勤营 1/15、上限 2000→4000 |
|---|---|
| ![预约中立刻升级](docs/screenshots/80-castle-tech-ready-instant.png) | ![预约自动晋升](docs/screenshots/81-castle-tech-reserve-promoted.png) |

| 研究前：孙武 武力160.00 / 守备176.00 / 谋略144.00 | 研究前：编队士兵数量 1,500/24,000 |
|---|---|
| ![研究前英雄](docs/screenshots/82-hero-attrs-before.png) | ![研究前编队](docs/screenshots/83-formation-cap-before.png) |

| 研究 101/201/202/203 Lv1 后：孙武 武力163.00 / 守备179.00 / 谋略147.00 | 研究后：编队士兵数量 1,500/30,000（后勤营每名英雄 +2000） |
|---|---|
| ![研究后英雄](docs/screenshots/84-hero-attrs-after.png) | ![研究后编队](docs/screenshots/85-formation-cap-after.png) |

| 曹操同步加成：武力159.00 / 守备174.60 / 谋略143.40 |
|---|
| ![曹操加成](docs/screenshots/86-hero-caocao-after.png) |

| 训练中：训练中 2100 / 剩余时间 02:54:55 / 进度条 / 已有数量 1500 | 13 秒后：已有数量 1506、剩余时间 02:54:25 |
|---|---|
| ![训练进行中](docs/screenshots/87-training-inprogress.png) | ![训练实时刷新](docs/screenshots/88-training-live-update.png) |

| 取消确认框：返还 100% 未使用训练资源 20.9万 | 完成前：城市“训练中 00:00:18”气泡 |
|---|---|
| ![取消确认](docs/screenshots/89-training-cancel-confirm.png) | ![完成前气泡](docs/screenshots/90-training-bubble-before-complete.png) |

| 完成后：气泡消失、精锐剑士 1500→1503 | 已知残留：取消后同一会话面板仍显示旧训练状态（重登恢复） |
|---|---|
| ![完成后](docs/screenshots/91-training-bubble-after-complete.png) | ![取消后残留](docs/screenshots/92-training-cancel-stale-panel.png) |

| 英雄面板属性区“+”红点（Lv20 孙武可分配 20 点） | 加点面板：剩余可分配点数 20，160/176/144/80 |
|---|---|
| ![属性点入口](docs/screenshots/93-hero-attr-plus-indicator.png) | ![加点面板](docs/screenshots/94-hero-attr-panel.png) |

| 分配预览：武力+3/守备+2/摧城+1，剩余 14 | 保存后重开：剩余 14，160▶163(+3)/176▶178(+2)/80▶81(+1) |
|---|---|
| ![分配预览](docs/screenshots/95-hero-attr-preview.png) | ![保存后重开](docs/screenshots/96-hero-attr-saved-reopened.png) |

| 英雄面板生效：武力 163.00 / 守备 178.00 / 谋略 144.00 / 摧城 81.00 | 洗点确认：消耗 20 帝国币，返还全部属性点 |
|---|---|
| ![英雄面板生效](docs/screenshots/97-hero-attr-after.png) | ![洗点确认](docs/screenshots/98-hero-attr-reset-confirm.png) |

| 洗点后重开：剩余 20，四维恢复 160/176/144/80 |
|---|
| ![洗点完成](docs/screenshots/99-hero-attr-reset-done.png) |

| 曹操进阶面板：曹操信物 3/2（背包道具生效） | 进阶成功：曹操属性点 +20 / 战力 +5460 |
|---|---|
| ![进阶面板](docs/screenshots/100-hero-starup-panel-sacred-3of2.png) | ![进阶成功](docs/screenshots/101-hero-starup-success.png) |

| 曹操 5★ 满阶：四维 160.00/176.00/144.00/80.00 | 避芒击惰升阶面板：信物 2/1（1 阶→2 阶） |
|---|---|
| ![曹操满阶](docs/screenshots/102-hero-caocao-max-star.png) | ![技能升阶面板](docs/screenshots/103-skill-stageup-panel-sacred-2of1.png) |

| 技能升阶成功：避芒击惰 2 红★ | 3 阶详情：3 红★ 2 黄★、效果 6.15%、下次需 2 个信物（1/2） |
|---|---|
| ![技能升阶成功](docs/screenshots/104-skill-stageup-success.png) | ![3 阶需求](docs/screenshots/105-skill-stageup-stage3-need2.png) |

| 信物不足（1/2）点“进阶”：客户端弹“获取更多信物”并拦截请求 |
|---|
| ![获取更多信物](docs/screenshots/106-skill-stageup-item-getway.png) |

| 系统页签邮件列表：欢迎信（含附件）+ 维护公告，红点 1 | 领取后：按钮“已领取”，HUD 木材 121万→122万、食物 151万→152万 |
|---|---|
| ![邮件列表](docs/screenshots/107-mail-sys-list.png) | ![已领取](docs/screenshots/108-mail-reward-claimed.png) |

| 战争页签战报邮件：列表卡片“胜利 / 与资源地守军·一队” | “一键读取”：自动已读并领取，弹“恭喜获得” |
|---|---|
| ![战报邮件](docs/screenshots/109-mail-war-battle-card.png) | ![一键读取奖励](docs/screenshots/110-mail-read-all-reward.png) |

| “一键删除”确认框：是否删除已读邮件 | 删除后系统页签：当前没有邮件哦（战报保留在战争页签） |
|---|---|
| ![删除确认](docs/screenshots/111-mail-delete-all-confirm.png) | ![删除后](docs/screenshots/112-mail-sys-empty-after-delete.png) |

| 战报详情（战争页签右侧）：大获全胜 / 领主大人用兵如神，横扫敌军。/ 与资源地守军·一队的战报 | 向下滚动：战报概览（领主 vs 资源地守军·一队、总战力 -174/-1600、战损比 1:9.2）与“城池英雄未驻防”占位 |
|---|---|
| ![战报详情](docs/screenshots/113-battle-mail-report.png) | ![战报滚动](docs/screenshots/114-battle-mail-report-scrolled.png) |

| 收藏欢迎邮件后：系统页签仅剩“维护公告”（已收藏邮件移入收藏） | 收藏页签：显示收藏的欢迎邮件（星标高亮、附件可领） |
|---|---|
| ![系统页签](docs/screenshots/115-mail-sys-after-collect.png) | ![收藏页签](docs/screenshots/116-mail-collect-tab.png) |

| 取消收藏后：收藏页签“当前没有邮件哦” |
|---|
| ![收藏为空](docs/screenshots/117-mail-collect-tab-empty.png) |

> 第三轮遗留的“建造队列已满/预约弹窗占位”已解决：第四轮通过 `Idle=0/Busy=1`、空闲槽位 `type=CQT_Building(1)`、`tmpLevel=待升级层数` 及完成后显式 0 值清除实现普通排队升级实机闭环；**第十九轮补齐预约队列（`CQT_BuildingReady=72`）实机闭环**：队列满时点击“预约升级”→ `141` 入预约并扣款 → 建造菜单“排队中”显示建筑卡片 → `929` 取消退款 → 繁忙队列完成后自动晋升为“升级中”（截图 62–65）。此前占位截图 [18-queue-popup-placeholder.png](docs/screenshots/18-queue-popup-placeholder.png) 仅作历史记录。

> 资源上限与繁荣度均已与客户端面板对齐：Lv12 仓库上限 250万、Lv13 300万、Lv14 400万；第十五轮起改为配置驱动 `CityBuildingLevelUpConfData` buff `1252(WAREHOUSE_LIMIT)`：Lv10=180万、Lv11=200万、Lv12=250万、Lv13=300万、Lv14=400万、**Lv15=600万**、Lv16=700万…Lv20=1100万，HUD 实机显示 `120万/600万`（截图 60）。繁荣度通过 `powerInfo.modulePower[1003].power` 下发后，城镇中心升级按钮不再被隐藏（`docs/screenshots/41..44`）。建筑升级费用/时长/门槛自第十九轮起采用 base + story-1004 `_merge` 叠加生效值（TC Lv15→16=90万×3/166,815s/繁荣度 220,000），见 §2 与 Round 16 说明。

---

## 3. 能力范围与限制

**已实现**
- 盒子 HTTP 账号体系、会话、自建 base-only CDN 指针
- TGCP 0x3366 传输层握手/加解密/分帧
- 游戏层 CSHeader 封包；目录服、登录、出生州、心跳、聊天初始化、性能/日志上报、新手流程回显
- 玩家存档（`server/data/players/player-<uid>.json`）：资源库存/产出速率、货币、领主等级、势力/领地、任务状态、建筑列表
- `RootAttrNtf` 完整下发：`userAttr`（money/cityInfo/worldInfo/lordInfo/playerProfileInfo/taskInfo/basicInfo/powerInfo/featureUnlock/newbieInstance）与 `sceneUserAttr`（resourceAttr.resources 等）
- 内城 3D 建筑渲染与建筑交互面板（客户端按 `cityInfo.cityBuilding` 的 type/level/pos 生成）
- 内城经济与建筑操作：`CityUpgradeBuilding(141/142)`（资源校验/扣除、立即升级扣 18 帝国币、等级 +1、势力与城堡等级重算、推送 RootAttrNtf）；`CityCreateBuilding(143/144)`（按请求位置新建建筑、扣资源、返回新 buildingID 并推送）；后台资源定时结算（默认 30 秒，`CFDG_TICK_SECONDS` 可调，按 `rate×20/小时` 累积并受仓库上限约束）
- 建造队列与预约队列（第十九轮补全）：`build_queue` 持久化（`queue_slots=2`、`next_queue_id`）、`start_building_upgrade`/`finish_due_queues`；`ready_queue` 持久化（`READY_QUEUE_LIMIT=5`、预约槽/事件 id 101–105、`next_ready_id`）；`enqueue_ready_upgrade`（队列满时 141 转入预约、即时扣资源）、`promote_ready_queue`（tick/取消后把最早预约晋升到空闲槽，`from_ready_id`）、`_refund_resources`；`cityQueueInfo` 序列化 2 个 `CQT_Building(1)` 槽 + **5 个 `CQT_BuildingReady(72)` 槽**（占用时 Busy + occupiedBuildingId，其余 Idle）+ `cityEventBuilding` + `cityEventBuildingReady(26)`；`145` 完成/预约幂等应答（`ready-queued`）、`454` 加速、`929` 取消（预约全额退款）；`clientBufferCacheMap` 下发 `BUFFER_ID_CITYEXTRABUILDINGQUEUE=10003700` 值 2.0；`BUFFER_ID` 数值从 `ResKeywords.pb` 解析
- 建造队列 UI 对齐（本轮）：`CityQueueState.Idle=0/Busy=1`；所有槽位（含空闲）`type=CQT_Building(1)`；`cityBuilding.tmpLevel`=待升级层数（`+1`）；`RootAttrNtf` 为合并语义，未排队建筑显式下发 `occupiedQueueId=0/tmpLevel=0` 以清除旧值；建造菜单“升级中/排队中”与左下角队列计数 `0/2→1/2→0/2` 实机验证
- 繁荣度：`powerInfo.modulePower(2)` 下发 `{id:1003(GMI_CityBuildingManager), power:building_prosperity_total(p)}`；`PROSPERITY_PER_LEVEL` 按建筑类型/等级求和（城镇中心 5900/级、城堡 1300/级、磨坊/采石场/兵营 320/级、其余 130/级、未知 100/级）；`recalc_derived` 在升级/新建后同步更新，城镇中心升级面板需求判定与按钮恢复；`upgrade_cost`/`upgrade_duration_sec` 对齐城镇中心 Lv10→11（30万）、Lv11→12（48万，估算）、Lv12→13（67万，16:52:23）；`resource_cap` 采用 Lv12=250万、Lv13=300万、Lv14=400万 里程碑
- 英雄/编队数据（本轮）：`userAttr.heroInfo(25).heroData` 下发已拥有英雄（默认 id `14/18/16/4`，等级 20/20/15/10、星级 5/4/3/2，来自可读 `HeroFactionRecommend.heroId`）；`sceneUserAttr.heroData(10)` 同步；`sceneUserAttr.presetTeam(15)` 下发 `teamCnt=3` 与主力部队 `[14,18,16]`（`soldierNum/soldierId/maxSoliderNum` 字段已序列化）；`/powerInfo(33).modulePower` 保留繁荣度模块
- 编队保存（本轮）：`BatchSetPresetTeam_C2S(1423)`/`BatchSetPresetTeam_S2C(1424)` 处理器：解析 `PresetTeamUnit`（packed heroes、owner uids、soldierNum、soldierId、autoUseHeroSkill、autoAddSoldierWhenReturn、maxSoliderNum），按客户端 payload 更新 `player.teams`（空名字时保留原队伍名，新队伍自动追加），持久化并回 `1424 + RootAttrNtf`；新增 `_int_list` 兼容 packed/repeated 整数；单测 `test_batch_set_preset_team` 覆盖
- 英雄槽解锁（本轮）：`clientBufferCacheMap(73)` 新增 **`BUFFER_ID_UNLOCKHEROSLOTLIMIT=8025=3.0`** 与 **`BUFFER_ID_MARCHINGHERO_NUM=1251=3.0`**（数值来自 `ResKeywords.pb` 的 `GameBufferId` 枚举）；`_preset_team` 修复为 packed heroes `field5`、回传 `heroOwnerUid(6)`、按存档序列化 `autoUseHeroSkill(9)`/`autoAddSoldierWhenReturn(10)`；单测断言 buffer 8025/1251 与回显字段
- 士兵探测（本轮结论）：`userAttr.soldier(27)`/`sceneUserAttr.soldierData(3)` 的序列化已实现并下发；但可读表与探测 ID（`SoldierResData` 的 10101–11408、`SoldierMulCivilData` 的 101001001–104001001、1..3000、101..104）均未让编队“精锐剑士”数量或 `0/0` 变化——真实兵种配置在客户端加密表 `SoldierConf_1.pbin`（本地化仅见 `soldier_name_101..104`）；客户端登录自动回写 `1423` 把 `soldierNum/maxSoliderNum` 归零。待解密 `SoldierConf_1` 或从其他配置取真实兵种 ID
- 时代 4：`AGE_UPGRADE_RULES[3]`（260万木/石/金 + 城镇中心 Lv15）校验通过，`civil_age 3→4` 实机升级成功；时代 4 城市夜景建筑与扩展菜单正常；`civil_age=5` 超出客户端配置会黑屏（不要设置）
- 任务系统：`task_status`/`task_reward_status` 持久化；完成/进行中条件组；`GetTaskReward(204/205)` 发奖（资源+银币/钻石）并推进章节；26 章任务表 `server/chapter_tasks.json`；`CheckTask(206/207)` 应答
- 城镇中心动作：`GetTaxBonus(1304/1305)`（返回征税加成四项 double，配合 buffer 1330 显示 +100%）；`TaxCopper(1223/1224)`（免费/付费征税：免费每日 3 次不扣帝国币；付费扣 30 帝国币、每日 3 次；铜币入账 `RT_Copper` 资源 #7；次数写入 `taxInfo`）；`TrainingPeasant(448/449)`（扣食物、创建 `cityEventPeasantTraining` 定时队列、tick 到期入账）；`CityAgeLevelUp(443/444)`（按 `AGE_UPGRADE_RULES` 校验城镇中心等级与资源、扣费、时代 +1）；`ResourceExchange(1229/1230)`（原/目标资源校验、1:1 扣加、每日额度扣减、推送）
- 每日重置：`ensure_daily_reset` 按本地日期清零 `free_tax_today/paid_tax_today/trade_used_today/special_trade_used_today`；`cityInfo.failDailyTradeMargin(6)/specialFailDailyTradeMargin(7)` 回传当日交易已用额度
- `RootAttrNtf` 新增：`userAttr.civilAgeInfo(29)`、`taxInfo(72)`、`clientBufferCacheMap(73)`（建造队列、村民上限、仓库/各资源上限、征税加成、交易比例与每日额度）
- 铜币资源化：`RT_Copper = 7` 作为普通资源写入 `sceneUserAttr.resourceAttr.resources`（HUD 铜币与征税面板读取它），按客户端显示“铜币产量 1/小时”结算；旧存档的铜币 `CoinType 2` 余额启动时自动迁移为资源 #7
- 开发调试推送：写入 `server/data/push_root_attr.flag` 后，服务端重载存档并向在线客户端重推 `RootAttrNtf`（无需重启客户端即可迭代数据）
- 每连接独立的会话状态（`PeerState`）
- 配置表解密（第十二轮）：`encrypt` pbin = `b"encrypt"` 魔数 + 64 字节 ASCII 密钥 XOR 流（密钥取自 `global-metadata.dat`）；`analysis/decrypt_pbin.py` 批量解密 **645 张表** → `analysis/decrypted_pbin/`（19.5MB，含 `SoldierConfData` 三分片、`MiscConf`、`CityBuildingBasicConfData`、`CityBuildingLevelUpConfData`、`TextClientzh_CN` 等）；`AOEPBIN`（如 `HeroConfigData`）仍待解
- 士兵/英雄领兵/编队闭环（第十二轮）：`userAttr.soldier(27)` + `sceneUserAttr.soldierData(3)` 下发真实 SoldierConfData 兵种（精锐剑士 101001003 1500、见习枪兵 102001001 800、见习骑士 103001001 800、见习弓兵 104001001 800）；`proto_Hero.marchSoliderLimitUp(10)=8000` → 编队带兵上限 3×8000=24,000；`PresetTeamUnit.heroOwnerUid(6)`=所选兵种 ID、`soldierNum(7)`=编入士兵数、`soldierId(8)`=1；`BatchSetPresetTeam` 写档后重开面板兵种/数量/加成持久化（见习弓兵 800、精锐剑士 1500 实测）
- 英雄属性（第十三轮）：`proto_Hero.property(19)` 下发 `HeroAttrType` 1 武力 / 2 守备 / 3 谋略 / 4 摧城 四项（`proto_HeroProperty{type,value(float),addPointCnt}`）与 `power(9)`（`hero_property_values`：`base=40+5×level+4×star`，守备×1.1、谋略×0.9、摧城×0.5；power=sum×10）；实机英雄面板孙武（20级5星）显示 160.00/176.00/144.00/80.00（原 0.00），成长值 `(+0.97/+1.76/+2.15/+1.33)` 由客户端配置显示
- 建筑升级配置驱动（第十四轮；第十九轮纠错）：`server/building_levelup.json` 改为 **base `CityBuildingLevelUpConfData`（427 行）+ story-1004 `_merge`（368 行、覆盖 342 行）叠加**后的生效表（`analysis/extract_building_levelup.py` 重新导出，`_meta` 记录 base/merge/overridden/effective 行数）→ `player_data.BUILDING_LEVELUP`/`building_levelup_row`；`upgrade_cost`/`upgrade_duration_sec` 查目标等级行（生效值：城镇中心 Lv11=30万×3/31,450s、Lv12=44万×3/46,725s、Lv13=670,000×3/60,743s、Lv14=750,000×3/98,707s、Lv15=850,000×3/128,319s、Lv16=900,000×3/166,815s；磨坊 Lv10→11=9,000×3/1,573s、伐木场 Lv10→11=5,340 木+10,800 石/金/1,573s；无配置行回退旧公式）；`upgrade_block_reason` 校验 `needBuildingPower`（生效值 TC Lv13=67,000、Lv14=100,000、Lv15=150,000、Lv16=220,000；TC Lv15→16 当前 118,050 不足 → `BUILDING_POWER_NOT_ENOUGH`；与客户端面板 90万/220,000 一致）；`create_building` 取 Lv1 行成本（如民居 202 = 300 木）
- 仓库上限配置驱动（第十五轮）：`building_levelup.json` 行新增 `buffs`（来自 `CityBuildingLevelUpConfData.array(23)` 的 `{buffId,double}`）；`building_buff_values(type,level)` 读取；`resource_cap()` 优先用城镇中心 buff **1252 (`WAREHOUSE_LIMIT`)**：Lv10=1.8M、Lv11=2.0M、Lv12=2.5M、Lv13=3.0M、Lv14=4.0M、**Lv15=6.0M**、Lv16=7.0M、Lv20=11.0M；`*STORAGELIMIT/WAREHOUSE_LIMIT` buffer 复用 `resource_cap()`，实机 HUD `120万/600万`（旧为 500万）
- 战斗引擎核心（第十六轮）：`server/battle.py`（确定性 RNG，纯 Python）实现更新记录 R1–R9 规则：同秒同时行动/同秒全灭攻方负、增伤减伤相加与 80% 上限、指挥技能 1/2/3 秒时序、准备技能 3 秒可打断、主动/追击技能软保底、暴击/DoT 暴击/无视防御、普攻同秒合并、AoE 多目标与按敌分页、护盾先吸收、眩晕/沉默/治疗/Buff 按秒、撤离/回合上限=BATTLE_END、战损阵亡/重伤/轻伤拆分、经验按击杀比例分配；`BattleReport` 含分页统计+时间线并支持 `to_dict()`；`server/tests/test_battle.py` 20 项测试
- 英雄技能数据（第十七轮）：`HERO_SKILLS` 映射来自 `HeroFactionRecommend`（孙武 200016/200063、曹操 200065/200008、腓力四世 200064/200060、英雄4 200020/200074）；`_hero_info` 下发 `skill(13)` 8 条 `proto_HeroSkill{id,level=1,stage=1}`，`_hero_entry` 下发 `proto_Hero.skill(7)`；技能面板实机“已获得 8”
- 战斗模拟与地图阻塞（第十八轮）：`server/sim_battle.py` 用真实存档队伍+沙盒技能跑完整 `Battle` 并输出 `analysis/sample_battle_report.json`（7 回合 attacker_win、两页守军战报、盾吸收 900、伤亡拆分/击杀分配）；世界地图进入需 Puffer 可选地图 bytes 资源（`ManorLineEdgeInfo/ResLandConfDataBytes/MapGridInformation/...`），base-only 缺失导致客户端崩溃（见 §17）
- 预约队列实机闭环（第十九轮）：`cityQueue` 5 个 `CQT_BuildingReady(72)` 槽 + `cityEventBuildingReady(26)`；队列满时 141 自动入预约并扣款、929 取消预约并退款、tick 自动晋升；`145` 对等待中的预约返回成功（避免 `protoId: 145 errorCode: 1` 循环弹窗）
- 配置覆盖与存档健壮性（第十九轮）：story-1004 `_merge` 配置发现与纠正（TC 15→16 面板 90万/220,000）；`PlayerStore.get_or_create` 遇到无法解析的存档时先备份为 `player-<uid>.corrupt-<ts>.json` 再回退新档（不再静默覆盖旧档；回归测试 `test_corrupt_save_is_backed_up_before_fresh_player`）
- 世界地图资源定位（第二十轮）：`scripts/stage-world-bytes.ps1` 从 PC 参考客户端推送 `bytes_story/story_1004` 地图字节；推送并重启后地图字节错误全部消失、世界入口不再崩溃；PC `main-win-hd-china/bundle/environment/world/s1004` 是 Windows AssetBundle，Unity Android 拒绝加载；剩余需 Android 版 `s1004` 故事场景 bundle（详见 §19）
- 队列动作（第二十轮）：`454` 加速（`speedUpMillSec` 累加并触发完成）、`145` 立即完成、`929` 普通队列取消并**按入队 cost 全额退款**（受仓库上限钳制；预约取消同样退款，建筑保持原等级）；回归测试 `test_queue_speedup_finish_and_cancel_refund`
- 士兵训练（第二十一轮）：`server/soldier_train.json`（由 `SoldierConfData` 导出，`analysis/extract_soldier_train.py`）；`Player.soldier_train_queue`；`start_soldier_training`/`advance_soldier_training`/`cancel_soldier_training`；`155`（`id=soldierID, number, buildingID`）入队并扣 100 食物/人，`619/620` 收集，`929` 按未训练比例退款，再次 `155` 追加；`cityQueueInfo.cityEventSoldierTraining(3)` + `cityQueue` `CQT_ShieldTraining(5)` Busy；tick 每 5 秒入账；`BUFFER_ID_ARMY_TRAININGCAPACITY=3012` 等屯兵上限 buffer；回归测试 `test_soldier_training_queue_and_cancel`
- 训练 tick 唤醒优化（第二十二轮）：`_tick_loop` 改为 ≤1 秒切片等待并在检测到 `peasant_train_queue`/`soldier_train_queue` 时提前 tick，解决“新开训练后首个士兵最多延迟 30 秒”的问题；实机 14:19:43.548 入队 → 14:19:49.196 首兵入账（+5.65s）→ 14:19:54.215 第二兵（+5.02s）；另在存档/序列化中支持 `queue_id/event_id/common_queue_id/occupied_queue_id` 诊断字段（默认仍用 `id`）
- 建筑移动（第二十三轮 / Round 20）：`CityMoveBuilding_C2S(149)`/`_S2C(150)`（`server/game_logic.py`）解析 `newPos` float32、校验建筑存在且不在建造/训练队列后更新存档 `x,y,z` 并回 `newPos+buildingID` + `RootAttrNtf`；`server/player_data.py` 的 `cityBuilding` 支持可选 `subType(6)`/`angleY(18)`；实机剑士营拖拽确定 `(22,0,-16)→(36,-0.0009,-42)`（`149` 实包 `120f0d0000104215000069ba1d000028c20807`），重启客户端后仍保持；单测 `test_city_move_building`
- 城堡设施研究（第二十四轮 / Round 21）：`analysis/extract_castle_tech.py` → `server/castle_tech.json`（story-1004 `_replace` 表 228 行 / 18 个设施，费用/时长/城镇中心需求/效果属性/页面）；`server/player_data.py` `start_castle_tech_research`/`advance_castle_tech`/`cancel_castle_tech`/`castle_tech_effects`/`_spend_copper`、`castleTech(71)`、始终下发的 type-18 `cityQueue` 槽与 `cityEventCastleTechResearch(9)`；`server/game_logic.py` `202` 处理与 `145`/`454`/`929` 研究分支、空闲态 454 探测 ack；`server/game.py` tick 完成与 ≤1s 唤醒；实机 后勤营 `0→1→2→4`（队列研究/立刻升级/计时完成/再立刻升级），面板倒计时、进度条、等级、效果与空闲刷新均正确；单测 `test_castle_tech_research`
- 城堡设施预约（第二十五轮 / Round 22）：`server/player_data.py` `castle_tech_ready`（槽 201–205，上限 5）、`reserve_castle_tech`/`promote_castle_tech_ready`/`cancel_castle_tech_ready`、始终下发的 5 个 type-73 `cityQueue` 槽与 `cityEventTechResearchReady(27)`、`castleTech.occupiedQueueID` 指向预约槽、`_feature_unlock` 增加 `NFUE_ReservedFeature6(1006)`；`server/game_logic.py` `202` 在研究中转预约、`145` 预约幂等 ack、`929` 取消预约退款并释放槽位、研究完成/取消后自动晋升、`202 oneclick` 对已预约科技补 18 帝国币立即完成/对未预约科技立即研究完成；实机预约→取消退款→重启保留→预约中立刻升级→454 完成后自动晋升全链路；单测 `test_castle_tech_reservation`
- 城堡设施效果接入（第二十六轮 / Round 23）：`server/player_data.py` `HERO_TYPE_BY_ID`、`castle_tech_effects`（按当前等级取总加成）、`hero_castle_tech_bonus`、`castle_tech_march_limit`、`arm_type_of_soldier`、`castle_tech_arm_mods`；`hero_property_values(h,p)`/`_hero_entry(h,p)`/`_hero_info`/`build_scene_user_attr` 注入英雄三维与 `marchSoliderLimitUp`；`server/sim_battle.py` 将英雄三维与兵种攻防%注入攻击方 Army 并输出 `sample_battle_report.json` 与 `sample_battle_report_tech.json` 对照；实机英雄三维与编队上限变化（截图 82–86）；单测 `test_castle_tech_effects_on_heroes_and_army`
- 训练面板进行中 UI 修复（第二十七轮 / Round 24）：`server/player_data.py` `cityBuilding.occupiedQueueIds(8)`（训练/研究/建造占用）+ `_city_queue_info` 始终下发训练槽 type 5–8（Idle/Busy）与 `*_is_cleared` 清除标记（4001/4002/4003/4006/4009/4026/4027）；`server/game_logic.py` `454` 训练加速（ESUT_ITEM：`speed_up_ms` + `last_gather_ms` 前移结算）、`145` 训练完成与幂等 ack；实机训练面板进行中 UI（训练中/倒计时/进度条/已有数量/✕取消/加速）、取消确认与退款、自然完成气泡消失；单测 `test_soldier_training_speedup_and_finish`
- 英雄属性点（第二十八轮 / Round 25）：`server/player_data.py` `HERO_ATTR_POOL_PER_10_LEVELS=10`（每 10 级 10 点）、`HERO_ATTR_RESET_COIN=20`、`HERO_ATTR_TYPES=(1,2,3,4)`、`hero_attr_adds`/`hero_attr_pool`/`apply_hero_attr_points`/`reset_hero_attr`/`hero_property_map`，`hero_property_values` 叠加每点 +1，`Player.__post_init__` 初始化 `attr_add`/`attr_point`（旧档补齐），`_hero_entry` 写入 `property.addPointCnt(3)` 与 `hero.attrPoint(22)`；`server/game_logic.py` `1006` 加点（校验负数/未知英雄/`ATTR_POINT_NOT_ENOUGH`）、`1040` 洗点（扣 20 帝国币与资源 #7，`COIN_NOT_ENOUGH`）、`1478→1479` propertyMap；实机 20 点分配与洗点全流程（截图 93–99）；单测 `test_hero_attr_points`
- 道具背包与英雄进阶/技能升阶（第二十九轮 / Round 26）：`server/player_data.py` `DEFAULT_ITEMS`（沙盒初始道具：19018/19016/19004/19014/22065/22008/6003/20000）、`HERO_STAR_MAX=5`、`HERO_STAR_SACRED_COST`、`HERO_SACRED_ITEM`、`SKILL_STAGE_MAX=5`、`SKILL_STAGE_SACRED_COST`、`item_count`/`add_item`/`star_up_hero`/`skill_stage`/`skill_sacred_item`/`stage_up_skill`、`_item_info`（`userAttr.itemInfo(67)`）、`_hero_entry` 写技能 `level/stage`、`Player.items` 背包；`server/game_logic.py` `246` 英雄进阶、`1026` 技能升阶、`1018`/`1020`/`1842` 技能装配/卸下/批量装配；实机曹操 4★→5★ 与避芒击惰 1→3 阶（截图 100–106）；单测 `test_hero_items_starup_stageup`、`test_hero_equip_skill_protocol`
- 邮件系统（第三十轮 / Round 27）：客户端 `net.tba` 名称→ProtoId 表解出 `SyncMailListNtf=182`、`SyncMailStatusNtf=1428`、`DeletedMailListNtf=689`；`server/player_data.py` `Player.mails`、`default_mails`（1001 系统欢迎信/1002 战报/1003 公告）、`_mail_item`、`_battle_profile`/`_battle_brief`、`build_sync_mail_list`、`build_mail_status_ntf`、`build_deleted_mail_ntf`、`mails_for_tab`、`mark_mail_read`、`claim_mail_reward`（101/102/103/104 资源→resources，其余→背包道具）、`delete_mail`、`read_all_mails`、`delete_all_mails`；`server/game_logic.py` 登录推送 182、`170/1554` 列表应答+182、`137` 已读、`510` 领奖（511+RootAttrNtf+1428+182）、`172` 删除（689）、`508` 一键读取（自动领奖+509 rewardInfo）、`512` 一键删除（仅已读）、`1357`；`_packed_ints` 解析 packed repeated；实机系统邮件全流程与战报列表卡（截图 107–112）；单测 `test_mail_system`
- 战报邮件详情（第三十一轮 / Round 28）：`server/player_data.py` `_battle_stats`/`_battle_extra`/`_mail_extra_data`、`_battle_profile`、`_mail_item` 对战报邮件写 `hasExtraData(7)=1`、`_battle_brief`/`_battle_extra` 增 `analysisId=3`；`server/game_logic.py` `137 ReadMail` 返回 `138 {1:type, 2:id, 3:extraData}`；`BattleSideInfo` 按客户端 `common_battle.pb` 真实结构（16 statistics/18 isAttacker/104 position/105 entityType/106 isLeftSide/107 profileIndex）修正；统计取自 `sim_battle` 无设施基线（我方 1500→1326、阵亡 61/重伤 56/轻伤 57；守军 1600→0、阵亡 560/重伤 520/轻伤 520；7 回合 attacker_win）；`BattleReportAnalysis` id=3 → “大获全胜/横扫敌军”；实机战报详情（截图 113–114）；单测 `test_mail_system` 增补
- 邮件收藏（第三十二轮 / Round 29）：`server/player_data.py` `_make_mail` 增 `collected`、`_mail_status` 写 `collectStatus(3)`、`mails_for_tab(tab=5)` 按 `collected` 跨类型过滤、`collect_mails`；`server/game_logic.py` `514/515`（`COLLECT_MAIL_C2S/S2C`）；实机 514 收藏/取消收藏 + 收藏页签（截图 115–117）；单测 `test_mail_system` 增补；本轮另完成三项调研未落地：任务真实条件（依赖未实现系统，维持章首领奖）、治疗房舍=建筑 222（建造菜单无卡片）、训练“加速”（补 6040–6045 仍无响应）
- 测试：64 项单元/端到端测试（`run-tests.cmd`）

**未实现 / 已知问题（请如实理解）**
1. **玩法逻辑仍大部分未实现**：目前打通“展示数据 + 建筑升级/新建 + 立即升级 + 普通排队升级（含城镇中心，实机）+ **建筑预约升级（队列满→预约→取消退款→自动晋升，实机）** + 资源结算 + 任务领奖/章节链 + 城镇中心动作（征税/训练村民/升级时代/资源兑换）+ 资源上限显示 + 繁荣度 + 英雄列表/编队数据下发 + 全盛时代（时代 4）+ 编队保存（BatchSetPresetTeam）+ 编队英雄槽解锁（3 英雄卡）+ 兵种/士兵编队（真实兵种 ID、调兵、保存与重开持久化）+ **建筑移动（拖拽确定并持久化，实机）** + **城堡设施研究（研究队列/等级/效果显示/立刻升级/取消退款，实机）** + **城堡设施预约（5 槽/预约→取消退款→自动晋升/预约中立刻升级，实机）** + **城堡设施效果接入英雄三维/编队上限/战斗引擎（实机+单测）** + **士兵训练面板进行中 UI/取消/完成（实机；同一会话内取消后面板残留为已知问题）** + **英雄属性点分配/洗点（每 10 级 10 点、每点 +1、洗点 20 帝国币，实机）** + **道具背包/英雄进阶（升星）/技能升阶（信物消耗，实机）** + **邮件系统（登录推送/列表/已读/领奖/一键读取/一键删除，实机）** + **战报邮件详情（continueBattle extraData：概览/双方伤亡/战损比，实机；详情对比/MVP/曲线未做）** + **邮件收藏（CollectMail 514/515 + 收藏页签，实机）** + 645 张 encrypt 配置表解密 + story-1004 `_merge` 覆盖表生效值”。尚未实现：设施效果接入行军/大地图系统（大地图缺 Android bundle）、队列加速实机点按（背包已有训练加速×10，但训练面板“加速”点击仍无弹窗/请求）、帝国报纸、城池增益、拆除、市集拍卖与移动、任务真实条件推进（目前每章首项任务默认可领奖）、英雄升级/天赋/技能升级（属性点分配/洗点、英雄进阶升星、技能升阶已实机；技能装配协议已实现但客户端第三槽显示未实机）、**士兵治疗**与其它兵营（枪/骑/弓）训练实机（剑士营训练已实现并实机入账）、世界地图/行军/战斗协议接入（战斗引擎核心 `server/battle.py` 已实现 20 项单测）、联盟、聊天内容、商城/抽卡/支付、副本/军演等。《重返帝国更新记录》中的战斗与英雄技能规则尚未落地，见[更新记录复原计划](docs/update-record-plan.md)。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §118）（历史记录；R149：装备锻造已实机闭环，见 §120）
2. **客户端仍会打印若干非致命 Lua 报错**：`TowerOfBabelMgr ... nil`、`TaskMenuData ... taskData`（首次登录建任务缓存时）、`CityFlagCtrl ... cfg`（缺少演练场配置）、`ReturningPlayerMgr ... nenReturnAct`、`Panel_Chat ... curChannelList` 等；任务栏章节与 `Hud_Common_Task_Story` 的 `chapterConf` 报错已修复。资源上限显示 `0` 的问题已通过 buffer 修复；部分界面图标/红点仍为默认状态。
3. **玩家数据是测试初始值，不是真实经济**：资源、产出、势力、领主等级均为便于验证 UI 的初始值；当前存档：**时代 4（全盛时代）**、**城镇中心 Lv15**、磨坊 Lv11、伐木场 Lv11，繁荣度 **118,050**；时代 4 升级后（扣 260万×3）沙盒资源已补回：木材 120万、食物 150万、石头 120万、黄金 120万（仓库上限 **600万**，来自配置 buff 1252；旧为 500万估算），铜币约 21.5万、银币 100440、钻石 5000、村民 40/40、免费征税 2/3、付费征税 3/3、今日交易已用 5/10000；势力 2,675、战力 **835,915**（Lv15 重算后）。**已拥有英雄 4 名**：id 14/18/16/4（等级 20/20/15/10、星级 5/4/3/2，`march_solider_limit_up=8000`）；队伍“主力部队” `[14,18,16]`（**英雄槽已解锁**，兵种 精锐剑士 101001003、**1,500/24,000**、卓越 90%、负重 15,000；兵种/数量保存后重开面板保持）。**初始兵员**：精锐剑士 1500、见习枪兵 800、见习骑士 800、见习弓兵 800（`soldier_counts` 使用真实 SoldierConfData ID；探测脏数据已清理）。出生州固定为 1（九野/推荐州）；建筑坐标为估算布局。建筑升级费用/时长采用 **base + story-1004 `_merge` 生效表**（`server/building_levelup.json`，427 行；其中 342 行被 merge 覆盖）：城镇中心 Lv11=30万×3/31,450s、Lv12=44万×3/46,725s、Lv13=67万×3/60,743s、Lv14=75万×3/98,707s、Lv15=85万×3/128,319s、Lv16=90万×3/166,815s；磨坊 Lv10→11=9,000×3/1,573s；伐木场 Lv10→11=5,340 木+10,800 石/金/1,573s；民居 Lv10→11=11万木+3.6万石/金/6,291s；配置无行的 207/208/231/400（Lv>1）沿用旧回退公式。`needBuildingPower` 繁荣度门槛已启用（生效值：TC Lv13=67,000 / Lv14=100,000 / Lv15=150,000 / Lv16=220,000；当前繁荣度 118,050 → TC Lv15→16 被拒绝，客户端面板同样显示 118,050/220,000）。**注**：此前 Round 11 记录的是基础表数值（76万/102,792s、160,000 等），客户端实际用 `_merge` 生效值，本轮已更正并重导出。
4. **建造队列：普通队列与预约队列均已实机跑通**：普通队列实机闭环已验证（见第 2 节与截图 30–34、41–44），包含城镇中心 Lv12→13。**预约队列**（`CQT_BuildingReady=72`，建造菜单“排队中”列）第十九轮已实机闭环（截图 62–65）：队列 2/2 满时 TC 面板显示“预约升级”→ `141` → 服务端 `CityUpgradeBuilding(ready-queue)` 扣款入预约 → “排队中”出现“城镇中心13级”卡片 → 取消发 `929` 全额退款 → 重新预约后两条繁忙队列到期，tick 自动晋升 TC 到“升级中”（`from_ready_id=101`、倒计时与合并配置时长 98,707s 一致）。协议要点：①`cityQueue` 必须含 5 个 `CQT_BuildingReady(72)` 槽位，否则客户端 `maxReadyQueueNumber=0`，点击“预约升级”只会弹 `PopupBox_EntityLevelupQueue` 而不会发 `141`；②占用槽位需 `state=Busy(1)` + `occupiedBuildingId` 才会出现在“排队中”列表；③等待中的预约事件 `endMillSec` 需设为远期（实现取 30 天后），否则客户端会把它当作到期队列并反复发 `CityEventFinish(145)`；④`145` 对仍在等待的预约返回成功（`ready-queued`）而不报错。限制：仅建筑预约（`CQT_CastleTechResearchReady` 城堡设施预约未做）；预约上限固定 5；`454` 加速实机未点按；普通队列取消未实机点按。
   - **英雄/编队/兵种（第八、九、十一、十二轮接入）**：①英雄 ID 来自可读 `HeroFactionRecommend.heroId`（14/18/16/4/205…），`userAttr.heroInfo(25).heroData` 下发后英雄面板正常列出已拥有英雄与等级/星级/体力/领兵/技能；若下发错误 ID（如 1001 段）会被客户端忽略并只显示默认预览英雄，且英雄列表在重新登录后最可靠。②**3D 英雄模型**属于扩展资源包，base-only CDN 未提供，英雄详情中央显示“英雄资源还未下载完毕，待扩展包下载完成后即可显示对应的英雄”的占位提示；可考虑接入作者 CDN 的对应动态资源或自建占位模型。③**基础属性/技能（沙盒值+推荐技能）**：`proto_Hero.property(19)` 下发 武力/守备/谋略/摧城 与 `power(9)`，孙武 20 级 5 星显示 160.00/176.00/144.00/80.00（沙盒公式 `base=40+5×level+4×star`）；**第十七轮**起 `heroInfo.skill(13)` 下发 8 个已获得技能、`proto_Hero.skill(7)` 下发各英雄技能，技能面板显“已获得 8”（避芒击惰/毁灭的预示/军神赠礼/燎天之火/灵光乍现/胜利的代价等），技能 ID 来自 `HeroFactionRecommend`；真实技能等级/装配/升级协议、`skillPoints`（当前 0）、天赋（`HeroTalentConfData` AOEPBIN 未解）仍未接入。④**编队槽位**：`clientBufferCacheMap(73)` 下发 **`BUFFER_ID_UNLOCKHEROSLOTLIMIT=8025=3.0`**（并加 `BUFFER_ID_MARCHINGHERO_NUM=1251=3.0`）后，三张英雄卡解锁并显示孙武/曹操/腓力四世，点击首张英雄卡打开 `Menu_HeroListN`；**不要设 `civil_age=5`**（客户端无 5 级配置会黑屏）。⑤**兵种与士兵人数（第十二轮已通）**：兵种 ID 来自解密后的 `SoldierConfData`：精锐剑士 `101001003`、见习枪兵 `102001001`、见习骑士 `103001001`、见习弓兵 `104001001`；`userAttr.soldier(27)`/`sceneUserAttr.soldierData(3)` 按 `{id,inCityNumber}` 下发后“精锐剑士”库存正确显示，编队显示 `编入/上限`（如 `1,500/24,000`、`800/24,000`）；上限来自英雄 `proto_Hero.marchSoliderLimitUp(10)=8000` 累加（3×8000=24,000，缺 field 10 时上限为 0）。面板可切换兵种、`−/+` 每次 ±1 调兵（实测 800→798），`保存` 发 `BatchSetPresetTeam 1423`，服务端写入 `soldier_num`/`hero_owner_uids`（实为兵种 ID）；重开面板与热推送后兵种/数量/加成（卓越 90% / 优秀 50%、负重）保持。⑥**注意**：`PresetTeamUnit.heroOwnerUid(6)` 实际存放所选兵种 ID（如 104001001），不要当作玩家 UID 覆盖；`soldierId(8)` 恒为 1；`autoAddSoldierWhenReturn` 对应“不补兵/按100%补兵”下拉；`max_solider_num(13)` 由客户端按英雄领兵重算（常回 0），服务端以英雄字段为准。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §118）
5. **任务系统是简化沙盒版**：每章第一项任务默认可领奖，点击即发奖并进入下一章（26 章任务表来自 `MainChapterConf`）；没有真实任务条件判定（`conditionGroup` 使用恒真条件），`itemArray` 为空（无道具获得弹窗，只有资源/银币/钻石变化），领奖后 HUD 章节标题可能需重登才刷新。
6. **城镇中心动作的简化/未完善点**：
   - **免费征税已实机生效**：`BUFFER_ID_DAILYFREETAXNUM=1331=3` 需在打开征税面板前已下发（若面板先打开再补发 buffer，可能仍显示 0/0，重开面板/重登后恢复 3/3）；免费征税 `isFree=true` 不扣帝国币、每日 3 次，按 `freeTaxCntToday` 递减显示为 2/3；每日 3 次上限与跨天重置已由服务端校验。
   - **征税奖励固定为 8 铜币**：按客户端面板公式 `4h × 铜币产量 1/小时 × (1+100% 征税加成)` 结算；付费 `paidTaxCntToday` 每日 3 次后按钮置灰（服务端返回 `PAID_TAX_USED_UP`）。铜币产出由 `RT_Copper` 资源按 1/小时 累积（旧存档中 21.5万 铜币为迁移初始值）。
   - **村民上限固定为 40**：`BUFFER_ID_PEASANT_CAPACITY=1200` 固定下发 40，训练面板 20/40；升级居民房舍提升上限尚未接入。训练速度 2.85 秒/人（20 人 = 57 秒）、食物 10/人 是从客户端显示反推的沙盒值；同一时间只允许一个训练队列。
   - **资源兑换**：比例为 1:1（buffer 1328=1.0，显示 100.00%）；每日额度 10000（特殊 5000）已由服务端扣减并下发 `cityInfo.failDailyTradeMargin/specialFailDailyTradeMargin`，超额返回 `TRADE_LIMIT_EXCEEDED`，跨天自动重置；普通/特殊交易共用同一比例 buffer，特殊交易比例尚未单独接入 `SPECIALTRADEPROPORTION_PER`。
   - **繁荣度为沙盒近似**：客户端显示当前繁荣度来自服务端 `powerInfo.modulePower[1003].power`，而“升级后 +N”是客户端按自身配置算的预览值（城镇中心 Lv12→13 +5900、Lv13→14 +7700、伐木场 Lv10→11 +130）。服务端按 `PROSPERITY_PER_LEVEL` 简化求和（城镇中心每级固定 5900），因此 Lv13 后服务端总值为 106,250，而客户端预览下一级 +7700；各建筑精确繁荣值与 `BuildingPowerConf` 尚未从加密配置中提取。
7. **时代升级过场视频缺失、占位浮层与配置上限**：2→3 升级时客户端播放 `FR_Feudal_to_Castle_5500.mp4` 过场视频，base-only CDN 未提供该视频，客户端日志 `can't find video at any path!` 并黑屏停留；重启客户端后以时代 3 正常进入。时代 3/4 画面还会出现尚未实现模块的占位浮层（“城堡名字争夺即将开启 / 参战军团 / 战况排名 / 观战中 / 空中花园2_t / 全选_t / 托管战斗”等），遮挡部分 UI 但不影响城镇中心/市集等交互。**时代 4（全盛时代）城市可正常渲染**（夜景/新建筑与扩展菜单）；但**时代 5 超出客户端配置**：`civil_age=5` 时城市场景黑屏（仅 UI 浮层），且时代 4 的“下一级”时代面板显示 `启蒙时代_t / 11111/22222 / 0/0` 等占位乱码，已回退 `civil_age=4`。后续需在自建 CDN 补占位视频并屏蔽未实现入口。
8. **只验证了 MuMu 模拟器**（Android 15 x86_64 + arm64 转译）；未在真机验证。APK 未作修改。
9. **CDN 使用 APK 内嵌基础资源**：跳过作者 4.78GB/14,930 个 Puffer 可选资源，部分可选素材/音频缺失。**世界地图 bytes 已可从本机 PC 参考客户端补齐**（`scripts/stage-world-bytes.ps1` → 模拟器 IFS `res/main/bytes_story/story_1004`，实测加载成功、世界入口不再崩溃）；但故事场景 **bundle** 仍缺 **Android 目标版**（PC `main-win-hd-china/bundle/environment/world/s1004` 为 Windows AssetBundle，Unity Android 拒绝加载）。若你有原始完整 CDN 的 Android 资源镜像，可将 `main-android-hd/bundle/environment/world/s1004`（及可能的故事专属 effects/building bundle）放到 `--cdn-dir` 对应位置或 IFS 后再试；城市内玩法不受影响。
10. **兜底是“空成功”而非真实数据**：例如 `UpdatePlayerView`、`CreateRaidScene` 等收到空体；若后续操作依赖返回字段，界面可能报错或状态异常，属于未实现范围。
11. **客户端显式登出后不会自动登录**：例如以前的 `raid time out!` 或手动退出，会停在登录框，需要重新输入密码（`player` / `player123`）。正常保持会话时，重启客户端会自动登录。
12. 第三方 SDK（MSDK/TGPA/TBUS、支付等）未实现，日志中的相关报错属预期；服务端不提供任何充值/支付/反作弊绕过能力。
13. **配置表解密进展**：`encrypt` 格式（645 张，含 `SoldierConf` 三分片、`MiscConf`、`CityBuildingBasicConfData`、`CityBuildingLevelUpConfData`、`TextClientzh_CN` 等）已攻克——`b"encrypt"` 后为 64 字节 ASCII 密钥 XOR 流，密钥 `stE87SXqBEYf2PA4qsvSeKbXuRVuP9qAOXp1SJiCOmGs813LYWz5RHe3uv0AlyZs` 位于 `global-metadata.dat`；`analysis/decrypt_pbin.py` 可批量解密到 `analysis/decrypted_pbin/`。**`AOEPBIN` 格式（240 张，含 `HeroConfigData`、`HeroTalentConfData`、部分 `CombatHeroSkillConf` 等）**：已确认是 **64 字节头 + AES-256-GCM** 容器（`AOEPBIN\0`、headerSize=64、keyId=2、明文/密文长度、16 字节 tag、16 字节 FileSalt）；客户端 `mgr.tba` 硬编码 `PbinKeyProvider.InstallServerToken("2|ealgJkXndd0644pr62YuwHkv0YzD8/Uh66I4HK/XqwU=")`（32 字节 token），元数据含 `AOE-PBIN-SERVER-ROOT-v1`/`AOE-PBIN-AESGCM-v1`/`AOE-PBIN-AAD-v1`、HKDF、`PbinKeyDerivation.DeriveServerBaseKey/DeriveBaseKey/DeriveFileKey/Hkdf`；常见 HKDF+GCM 组合（salt/nonce/AAD 多候选）尝试未命中，需继续从 IL2CPP 侧确认派生细节。当前英雄/任务/建筑数据部分仍使用可读表（`MainTaskConf`、`MainChapterConf`、`HeroFactionRecommend`、`ResKeywords.pb` 等）与服务端自建配置。
14. **完整可玩私服是长期工程**：官方客户端包含 8,036 个 protobuf 消息、107 个协议模块、约 1,980 张配置表；即使只做单人 PvE 核心循环（内城→资源→英雄/部队→大地图→战斗→任务/招募），也需要大量协议与规则实现。本项目按更新记录逐项推进，不会用“空成功包”冒充已实现。

---

## 4. 真机 / 局域网（可选）

客户端默认连 `127.0.0.1`，因此真机需要让手机直连电脑局域网 IP：

1. 电脑启动服务端（自动识别 IP；也可手动指定）：
   ```powershell
   powershell -ExecutionPolicy Bypass -File start-server.ps1 -Lan
   # 或
   powershell -ExecutionPolicy Bypass -File start-server.ps1 -Lan -AdvertiseHost 192.168.1.50
   ```
   Windows 防火墙需放行 Python 的 **TCP 19282、12101**（仅限专用网络）。
2. 手机通过 USB/Wi-Fi 连好 adb 后：
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\adb-connect.ps1 -HostIp 192.168.1.50
   ```
   脚本会写入 `local-server.json`（`host/httpBase/cdnBase` 均为电脑局域网 IP），不做 adb reverse。
3. 安全提示：盒子登录为**明文 HTTP**，游戏服为私有的旧版 TGCP 协议，**没有 TLS**。仅在可信的本地测试网络使用，**不要**把端口映射到公网或用于公开服务。

`local-server.json` 字段（放在应用 `persistentDataPath`，模拟器路径见上）：

```json
{"host":"127.0.0.1","port":12101,"httpBase":"http://127.0.0.1:19282","cdnBase":"http://127.0.0.1:19282/cfdg/"}
```

该文件可覆盖 `host / port / httpBase / cdnBase / loginLabel`，但**不能**用它关闭 CDN 下载流程；CDN 需求由本服务端动态生成的 base-only 清单满足。

---

## 5. 工程结构

```
重返帝国测试服/
├─ chongfan1218.apk            你提供的客户端（未改动）
├─ start-server.cmd           前台启动（= start-server.ps1）
├─ start-server-background.cmd 后台隐藏启动，日志到 server/logs/
├─ stop-server.cmd            停止后台服务
├─ run-tests.cmd              运行 64 项测试
├─ scripts/
│  ├─ adb-connect.ps1         adb reverse + 推送配置 + 重启客户端 + 日志摘要
│  └─ stage-world-bytes.ps1   从 PC 参考客户端推送 story_1004 地图 bytes 到模拟器 IFS（非必需；世界场景仍需 Android bundle）
├─ server/                     自建服务端（Python，纯 stdlib + cryptography）
│  ├─ cfdg_server.py           入口：HTTP 19282 + 游戏 TCP 12101 + 自建 CDN
│  ├─ box.py                   盒子账号/会话（SQLite、PBKDF2、限流）
│  ├─ gcloud.py                TGCP 0x3366 帧、SYN/ACK/AUTH/READY、AES/TSF4G、DATA
│  ├─ game.py                  TCP 连接生命周期、每连接 PeerState、收发日志/抓包
│  ├─ game_logic.py            消息分发：登录、出生州、心跳、聊天、白名单、兜底
│  ├─ game_protocol.py         CSHeader、SvrInfo/AccountInfo、Login_S2C、RootAttrNtf
│  ├─ player_data.py           玩家模型、存档、RootAttrNtf 全量构造（资源/货币/任务/建筑/人物）
│  ├─ battle.py                战斗引擎核心（更新记录 R1–R9：同时行动/增伤相加/技能时序/软保底/AoE分页/护盾/撤离结算/战损与经验）
│  ├─ sim_battle.py            沙盒队伍实战模拟（真实存档队伍+沙盒技能 vs 两队守军，输出战报 JSON）
│  ├─ proto.py                 protobuf wire 编解码（无第三方 protobuf 依赖）
│  ├─ proto_pairs.json         2,892 组 C2S→S2C 配对（来自 PC 端 ProtoId 表）
│  ├─ local-server.emulator.json  推送到模拟器的客户端配置
│  ├─ requirements.txt         cryptography>=42
│  ├─ chapter_tasks.json       26 章主线任务表（由 MainChapterConf.pbin 导出）
│  ├─ building_levelup.json    427 行建筑升级配置（费用/时长/时代/繁荣度需求/战力，由 CityBuildingLevelUpConfData 导出）
│  ├─ soldier_train.json      62 条可训练兵种配置（费用/时长/需求兵营与等级/训练队列类型，由 SoldierConfData 导出）
│  ├─ tests/                   test_protocol.py（40 项）+ test_e2e.py（4 项）+ test_battle.py（20 项）
│  ├─ data/box.sqlite3         账号/会话库（含 player 账号）
│  ├─ data/players/            玩家存档 player-<uid>.json（资源/货币/任务/建筑）
│  └─ logs/                    server.log、stdout/stderr、captures/*.jsonl
├─ docs/
│  ├─ screenshots/             登录、选州、内城、任务、建筑面板截图
│  └─ update-record-plan.md    更新记录复原对照表与阶段路线（M1..M5）
├─ analysis/                   逆向分析产物（非运行必需）
│  ├─ apk_net_pb/              APK 内 1.28.0.66 的 107 个网络 protobuf 描述（权威 schema）
│  ├─ pc_proto_ids.json        从 PC 端 1.26 ProtoId 表提取的 ID→消息名映射
│  ├─ proto_dump.py            按消息名/ID 查询 1.28 protobuf 结构的工具
│  ├─ decrypt_pbin.py           解密 645 张 `encrypt` 配置表（XOR 密钥取自 global-metadata.dat）
│  ├─ decrypted_pbin/           解密后的配置表（645 张，约 19.5MB）
│  ├─ extract_building_levelup.py  从 decrypted_pbin 导出 server/building_levelup.json
│  └─ research/                公开 TGCP 实现与协议笔记
└─ tools/                      参考下载（官方 APK 等，非运行必需）
```

### 协议要点（便于二次开发）

**TGCP 帧头（21 字节）**：`magic 0x3366 (2) | pack_version u16 | version u16 | cmd u16 | enc/dir u8 | seq u32 | header_len u32 | body_len u32`，后接 `head_union` 与 `body`。

- 客户端 SYN：`pack_version=11, version=12, cmd=0x1001, key_mode=2, enc=3, service=10000, client=101, ident kind=3 openid`
- 服务端 ACK：`cmd=0x1002, seq=0`，union `02 10 <16B 随机 AES 密钥> 00 00000000 00000000`
- AES-128-CBC，IV=`00..0f`，填充 `plain || random || "tsf4g" || pad`，`pad` 取值 6..21，总长为 16 的倍数
- `AUTH_REQ 0x2001` → `AUTH_RSP 0x2002`（回显 ident + 23 字节空 token 块）→ `READY 0x6002`（pack_version≥11 时 body 为 **65 字节**，末尾 32 个零字节，否则客户端 `tdr unpack failed`）
- `DATA 0x4013`：客户端上行明文（解密后）为 `u32 tgcpSeq + [u16 headLen][CSHeader][protobuf body]`；**服务端下行 DATA 的 body 直接是 `[u16 headLen][CSHeader][protobuf body]`，不能再加 4 字节序号**（否则客户端 `headerLen invalid: 0`）
- `CSHeader`：`1 type(cmd) | 2 seqId | 3 errorCode | 4 errorMsg | 5 clientTs | 6 serverTs | 7 traceId | 8 reserve`；响应回显请求的 `seqId` 与 `clientTs`，`type` 为对应 S2C ID；推送用 `seqId=0`

**登录初始化关键字段**

- `Login_S2C(109)`：`zoneId=1`、`sceneId=1`、`heartBeatSeconds=30`、`uid`、`zoneName`、`deployFor="business"`、`zoneOpenTimeSec`、`resourceLandVersion=1`、`isGmEnable=true`、`toggleShortSplash=true`、`isBusiness=true`、`heroName="本地领主"`、`storyInfo(23)={storyId:1004, seasonTemplateId:1, excelVitualZoneId:1, gridWidth/Height:1024, seasonId:1}`、`stateCityBornInfo(22)` 共 10 个州（1 号推荐）。缺 `storyInfo` 会导致 `CheckReplaceSplace` 索引 nil。
- `RootAttrNtf(552)`（在 109 之前推送）：`rootAttr.userAttr` 现包含 `uid`、`money`、`cityInfo(cityBuilding: id/type/level/pos)`、`worldInfo{province:1, bornProvince:1}`、`lordInfo{level,exp,territoryPower}`、`playerProfileInfo{idName,lordLevel}`、`taskInfo{task[重复], nowMainTaskId, taskExtraInfo.mainTaskExtra.nowChatper}`、`basicInfo{castleLevel,...}`、`powerInfo.totalPower`、`featureUnlock.clientFeatures["SplashVideoExpireTime"]="0"`、`newbieInstance{newbieOver:true, skipNewbie:true}`；`rootAttr.sceneUserAttr` 包含 `resourceAttr.resources[4]`（stockAmount / efficiencyPerSec 等）与 `totalTerritoryPower`。`clientFeatures` 供 `CheckReplaceSplace` 使用；`newbieOver` 跳过新手 Raid；`bornProvince` 让已出生角色不再进入选州流程；`nowChatper` 是主线章节显示的关键。
- 建筑类型枚举取自 `CityElementType`（201 议事厅/城镇中心、208 城堡、202 民居、203 磨坊、204 伐木场、205 采石场、206 兵营、207 农田、400 仓库、231 市集等）。客户端渲染 3D 建筑时**必须**有 `pos`（否则 `CityBuildingLogic: field 'pos'`）。

### 开发热迭代（不改客户端数据）

```powershell
# 1) 直接编辑 server/data/players/player-7116277387.json（资源、货币、任务、建筑坐标等）
# 2) 触发服务端重载存档并向在线客户端重推 RootAttrNtf：
Set-Content server\data\push_root_attr.flag 1
# 3) 观察客户端日志与画面（无需重启 app）
adb -s emulator-5554 logcat -d -t 400 -v time | findstr /i "ROOT_ATTR chapter TaskMenuData attempt"
```

> 注意：`start-server-background.cmd` 请直接在 cmd 中运行，**不要**把其输出通过 PowerShell 管道（如 `| Out-Null`）捕获，否则隐藏的 Python 子进程会让管道保持打开而看似“卡住”。服务端启动后用 `http://127.0.0.1:19282/healthz` 确认即可。

**查询 1.28 消息结构**（二次开发常用）：

```powershell
python analysis\proto_dump.py Login_S2C_Msg CreateRaidScene_S2C_Msg
python analysis\proto_dump.py 1279 1293
python analysis\proto_dump.py --search "RaidScene"
```

---

## 6. 测试

```powershell
run-tests.cmd
# 或
python -m unittest discover -s server\tests -v
```

当前 **64 项全部通过**：

- `test_protocol.py`（40）：varint/消息编解码；TSF4G 填充长度、加解密往返、坏填充校验；SYN 解析、ACK 密钥下发、DATA 帧；登录响应/根属性/目录响应字段；登录先 `RootAttrNtf` 再 `Login_S2C`、出生州、心跳、聊天回显、白名单、通用兜底；**内城经济**：升级扣资源/扣 18 帝国币/等级 +1/势力与城堡等级重算、资源不足拒绝、未知建筑拒绝、新建建筑、资源按 7200/小时结算与仓库上限（Lv12=250万、Lv13=300万、Lv14=400万）、`141` 消息分发返回 `142 + RootAttrNtf`、**建造队列生命周期**（入队/重复入队拒绝/队列满/到期完成/tmpLevel=待升级层数/空闲槽位 `state=0,type=1`）、**任务领奖与章节推进**（204→205+RootAttrNtf、资源与银币到账、重复领取拒绝、第1→2→3章）、**城镇中心动作**（1304→1305 四项加成；1223 免费/付费征税：铜币资源 #7 按 8 到账、付费扣 30 帝国币、免费不扣币、`taxInfo` 计数、付费每日 3 次后拒绝；448 训练 5 人：食物 -50、`cityEventPeasantTraining` 事件下发、倒计时前不入账、到期后 `peasantCnt=25`；443 时代升级：扣 60万木/石、升到时代 3、后续因城镇中心 10<15 与资源不足被拒绝；1229 木→石 1000 按 1:1 兑换、`trade_used_today=1000`、`cityInfo.failDailyTradeMargin=1000`、每日重置清零）、**繁荣度与城镇中心**（`powerInfo.modulePower[1003].power = building_prosperity_total`、城镇中心 Lv12→13 费用 `67万×3`、时长 60,743s、仓库上限里程碑 250万/300万/400万）、**英雄与编队**（`heroInfo.heroData` 4 名英雄 id `[14,18,16,4]` 及等级/星级、`sceneUserAttr.heroData` 4 条、`presetTeam.teamCnt=3` 与主力部队 `[14,18,16]`、**`BatchSetPresetTeam 1423/1424`**：packed heroes `[14,18]`、soldierId=2、soldierNum=1500、自动技能，保留原队伍名并持久化，`sceneUserAttr.presetTeam` 回读 soldierId/soldierNum、packed heroes、heroOwnerUid、自动标志；**英雄槽 buffer**：`clientBufferCacheMap` 含 `8025=3.0`（UNLOCKHEROSLOTLIMIT）与 `1251=3.0`）、**兵种/英雄领兵**（`test_soldier_roster_and_hero_march_limit`：`marchSoliderLimitUp(10)=8000`×3、`userAttr.soldier(27)` 与 `sceneUserAttr.soldierData(3)` 下发 4 条真实兵种 ID/数量 `[101001003:1500, 102001001:800, 103001001:800, 104001001:800]`、`presetTeam` 回显兵种 ID(field6)=101001003 / soldierNum=1500 / soldierId=1；**英雄属性** `property(19)` 四项 type 1..4 值>0、`power(9)`>0、**建筑升级配置驱动**（base+merge 生效表 427 行；TC 目标 Lv13=670,000×3/60,743s；磨坊 Lv10→11=9,000×3/1,573s；TC Lv15→16 因繁荣度 118,050<220,000（生效 needBuildingPower）被 `BUILDING_POWER_NOT_ENOUGH` 拦截））、**仓库上限配置驱动**（buff 1252：Lv10=1,800,000、Lv15=6,000,000、Lv16=7,000,000、`building_buff_values(201,15)[1252]=6000000.0`）、**英雄技能**（`heroInfo.skill(13)` 8 条 `[200016,200063,200065,200008,200064,200060,200020,200074]`、首英雄 `proto_Hero.skill(7)` 2 个、scene heroData 同）、**预约队列**（`test_ready_queue_appointment_and_cancel`：队列满后 141 入预约并扣款、5 个 CQT_BuildingReady 槽位/26 事件字段、上限 5 再预约 `READY_QUEUE_FULL`、929 取消退款、繁忙队列完成后自动晋升并到期升级 Lv11、`145` 对等待中预约幂等成功）、**队列动作**（`test_queue_speedup_finish_and_cancel_refund`：454 加速 2,000s 完成磨坊 Lv11；145 立即完成伐木场 Lv11；929 取消民居并全额退还 110k 木/36k 石/金且等级保持 10）、**士兵训练**（`test_soldier_training_queue_and_cancel`：155 入队扣 100 食物/人、cityEventSoldierTraining(3) 字段与 cityQueue type5 Busy/occupiedBuildingId=7、occupiedQueueId=5、tick 每 5s 入账 1 人、619/620 收集、929 取消未训练部分退 200 食物且保留已训练士兵、错误兵营 `WRONG_BARRACKS`、二次 155 追加数量/费用）、**存档容错**（`test_corrupt_save_is_backed_up_before_fresh_player`：坏档先备份 `.corrupt-*.json` 再回退新档）、**城堡设施研究**（`test_castle_tech_research`：202 入队扣 4.1万/4.1万/5.5万、castleTech(71) techInfo 与 occupiedQueueID=18、cityQueue type18 + cityEventCastleTechResearch(9)、454 加速与 ESUT_DIAMOND 18 币立即完成、929 取消全额退款、202 oneclick 即时完成、满级/城镇中心等级/错误建筑/资源或铜币不足/TECH_QUEUE_BUSY 拒绝）、**城堡设施预约**（`test_castle_tech_reservation`：5 个 type-73 空槽与 featureUnlock 1006、研究中 202 转预约扣 1.6万/2.5万/4.1万、事件 27 与 occupiedQueueID=预约槽、重复预约 `TECH_ALREADY_READY`/满 5 `READY_QUEUE_FULL`/错误建筑、929 取消预约全额退款并复用槽位、145 对预约幂等、完成后按预约顺序自动晋升、取消当前研究后晋升、预约中 202 oneclick 补 18 币立即完成、未预约科技在研究中 oneclick 立即完成、币不足 `COIN_NOT_ENOUGH`）、**城堡设施效果**（`test_castle_tech_effects_on_heroes_and_army`：201/202/203 全体英雄三维 +3 与 503 智谋型 +1.5、孙武 160/176/144→164.5/180.5/148.5（含 503）、曹操同步加成、101 Lv2 → 出征上限 +4000 → UA heroInfo/scene heroData `marchSoliderLimitUp`=12000、兵种映射与 401 Lv2/701 Lv1 → 剑士攻击 3%/防御 1.5%、`build_attacker` 注入 force/strategy/defense/extra_damage_up/down、同种子战斗对照伤害提升且承受伤害不增、清空科技恢复基线）、**训练加速/完成**（`test_soldier_training_speedup_and_finish`：454 ESUT_ITEM 20s 立即入账 4 人、再 100s 完成余下 6 人（in_city 1504→1510）、type-5 槽 Idle 与 4003 清除标记、145 立即完成训练入账 4 人（`finished-training`）、145 对已完成训练幂等 ack（`finished-training-idle`）、**英雄属性点**（`test_hero_attr_points`：默认池 20/20/10/10、1478→1479 propertyMap 160/176/144/80、1006 绝对值加点武力 2 点→162 与 UA `addPointCnt=2`/`attrPoint=18`、设施 +4.5 叠加、超额 `ATTR_POINT_NOT_ENOUGH`、未知英雄、全部改点谋略 5 点、1040 洗点扣 20 帝国币与资源 #7、币不足拒绝、重载存档保持）、**道具与英雄进阶/技能升阶**（`test_hero_items_starup_stageup`：itemInfo(67) 含 19018×3/22065×2/6003×10 等 8 个道具、曹操 4★→5★ 消耗 2 个曹操信物且四维上升、满阶 `HERO_MAX_STAR`、腓力四世 3★→4★ 后信物不足 `SACRED_NOT_ENOUGH`、艳后 2★→3★ 消耗 1 个、避芒击惰 1→2→3 阶消耗 22065×2、UA heroInfo.skill(13)/hero.skill(7) stage 同步、3→4 阶信物不足、未知技能/英雄拒绝、重载存档保持）、**英雄技能装配协议**（`test_hero_equip_skill_protocol`：1018 装配 200065→1019+RootAttrNtf、重复/未知技能/未解锁槽位错误、1020 卸下与基础技能 `SKILL_CANNOT_UNLOAD`、1842 批量装配、1020 一键卸下）、**邮件系统**（`test_mail_system`：登录推送 182 三封邮件 unread=3、170/1554 按 tab 过滤（战争 1002/系统 1001+1003）、战报 `continueBattle`（result=1、敌方圆桌“资源地守军·一队”、坐标 612,384）、战报邮件 `hasExtraData=1` 与 `137`→`138.extraData.continueBattle`（双方 `BattleReportStatistics` 1500/61/1326 与 1600/560/0、subReports 1 条且 `BattleSideInfo` 含 isAttacker/statistics/profileIndex、profiles “领主”/“资源地守军·一队”）、其他 137 已读→138+1428+182、510 领奖→511 rewardInfo 101×3000/102×3000/6003×2 + 资源/道具到账 + 重复 `MAIL_ALREADY_REWARDED`/无附件 `MAIL_NO_REWARD`、1357 exist、508 packed [1001,1003,1004] 一键读取自动领 103×500 + readSuccessId=1004 + unread=0、172 删除→173+689+182、512 packed 只删已读（未读 1005 保留）、重载存档保持）、**邮件收藏**（514 收藏 1003 → `[515,1428,182]`、`515` opType=1/id=1003、`1428` collectStatus=1、`170 opLevel{tab:5}` → 182 仅 [1003]；514 opType=2 取消 → 收藏页签为空）））
- `test_battle.py`（20）：战斗引擎规则——同秒全灭攻方负；增伤/减伤相加（30%+30% 抵消）与 80% 上限及 20% 保底；无视防御收益；指挥技能第 1/2/3 秒与英雄 1/2/3 号位轮次；准备技能 3 秒释放与眩晕打断；软保底概率公式；普攻同秒合并；AoE 命中最多 N 敌人与分页伤害/击杀/技能次数求和、`to_dict()`；护盾先吸收；DoT 暴击；撤离=BATTLE_END 且保留伤亡；回合上限=BATTLE_END；眩晕跳过行动/沉默只禁技能；阵亡/重伤/轻伤拆分；经验按击杀比例分配；**沙盒队伍实战模拟**（`sim_battle`：7 回合 attacker_win、两页守军战报求和=总伤害、击杀=对方损失、伤亡拆分、报告可 JSON 序列化）
- `test_e2e.py`（4）：在临时端口/临时数据库启动真实服务进程；健康检查；Box 账号完整生命周期（自动注册、错密码 401、登出后 token 失效）；CDN base-only 指针；**完整 TCP 链路**（SYN→ACK→AUTH→READY→目录→登录→出生州→心跳→兜底→**建筑升级 141/142 + RootAttrNtf 验证等级与资源、排队槽位 `state=0,type=1` 与 `tmpLevel=1`→完成 145/146**、新建建筑 143/144 + 新 buildingID）

> 第二阶段新增的玩家数据/任务/建筑逻辑尚未全部进入自动化测试（当前测试仍全部通过）；后续每完成一个玩法模块会同步补充对应测试，见 [docs/update-record-plan.md](docs/update-record-plan.md)。

---

## 7. 常见问题

| 现象 | 原因与处理 |
|---|---|
| 客户端一直“网络错误 / TimeOut” | 服务端未启动，或 `adb root`/模拟器重启后 `adb reverse` 丢失。运行 `scripts\adb-connect.ps1` 重新设置；确认 `http://127.0.0.1:19282/healthz` 可访问 |
| 停在登录框提示“已退出登录，请使用盒子账号重新登录” | 上一次会话被显式登出（如旧版新手 Raid 超时）。账号已预填 `player`，输入密码 `player123` 点“进入游戏”即可；不要再时点“登录”以外的异常返回键 |
| 卡在“选择出生州”界面 | 说明当前 `RootAttrNtf` 没有 `bornProvince`。本版本已默认下发；如手动改过代码可点“确认前往”继续 |
| 一直转圈“城务官正在加载场景元素”后退出 | 历史问题：未回复登录后的初始化请求，或未跳过新手 Raid。请确认使用当前代码并查看 `server\logs\server.log` 是否有对应 S2C |
| `tdr unpack failed` | READY body 长度不对；1.28 需要 `pack_version>=11` 的 32 字节扩展（默认已开启） |
| 端口被占用 | 先运行 `stop-server.cmd`，或 `python server\cfdg_server.py --http-port 19283 --game-port 12102`（同时更新 `local-server.json` 与 `adb reverse` 端口） |
| 想重看/改客户端日志 | `adb -s emulator-5554 logcat -d -v time \| findstr /i "CFDG_HOME ORIGINAL_ LUA"`；服务端日志在 `server\logs\server.log`，抓包在 `server\logs\captures\` |
| 任务栏显示占位“第23章 标题四字” | 检查 `player_data._task_info` 是否下发了 `taskExtraInfo.mainTaskExtra.nowChatper` 与 `nowMainTaskId`，以及任务条目是否带 `conditionGroup`；当前默认 `chapter_id=1` 会显示 `序章 增援皇城` |
| 内城没有建筑 / 建筑报错 `field 'pos'` | 确认存档 `buildings` 列表中每项有 `id/type/level/x/y/z`；使用 `push_root_attr.flag` 热推送验证 |
| 资源上限显示 0/0 / 交易所误报“超过仓库上限” | 资源上限由 `clientBufferCacheMap` 的 `BUFFER_ID_WOODSTORAGELIMIT/GRAINSTORAGELIMIT/STONESTORAGELIMIT/GOLDSTORAGELIMIT/WAREHOUSE_LIMIT` 决定；自第十五轮起 `resource_cap()` 读取配置 buff 1252（`CityBuildingLevelUpConfData` 城镇中心对应等级：Lv10=180万、Lv12=250万、Lv15=600万、Lv16=700万…），HUD 显示 `x/600万`（Lv15）；生效表为 base+story-1004 `_merge`，Lv15/Lv16 仍为 600万/700万。若改坏存档或旧版本运行请确认服务端为最新代码并推送 `RootAttrNtf` |
| 建造面板仍提示“建造队列已满” / 队列显示 `0/0` | 确认 `RootAttrNtf.cityQueueInfo.cityQueue` 含 2 个 `CQT_Building(1)` 槽（空闲 `state=0`、忙碌 `state=1`，**不要只发忙碌槽**）以及 **5 个 `CQT_BuildingReady(72)` 槽**（空闲 `state=0`/占用 `state=1` + `occupiedBuildingId`）；`cityInfo.cityBuilding.tmpLevel` 为待升级层数（1 而不是目标等级）；队列完成后要显式下发 `tmpLevel=0/occupiedQueueId=0` 否则界面残留 `+1`；已通过普通队列（截图 `30..34`/`41..44`）与预约队列（截图 `62..65`）实机验证 |
| 点击“预约升级”只弹“队列已满”弹窗、不发 141 | 客户端 `CheckHasEmptyReadyQueue()` 依赖 `cityQueue` 中 `CQT_BuildingReady(72)` 槽位数量（`maxReadyQueueNumber`）；只发 `cityEventBuildingReady` 而不发 type=72 槽位时 `max=0`，按钮只会打开 `PopupBox_EntityLevelupQueue`。补 5 个 type=72 槽（空闲/占用）后即直接发 `CityUpgradeBuilding 141` 并进入预约 |
| 预约后反复弹 `protoId: 145 errorCode: 1` | 客户端把 Busy 的 `CQT_BuildingReady(72)` 槽当作可完成队列，若 `cityEventBuildingReady.commonData.endMillSec` 为 0/已过期就反复发 `CityEventFinish 145`。服务端为预约事件写 `start_ms=now`、`end_ms=now+30天`（预约卡片不显示该倒计时），并在 145 处理中对仍在 `ready_queue` 的 id 返回成功（`ready-queued`，不改状态）即可消除弹窗；实测重新登录后不再发送 145 |
| 繁荣度显示 0 / 城镇中心升级按钮不出现 | 客户端 `GetBuildingTotalPower()` 读取 `userAttr.powerInfo(33).modulePower(2)` 中 `id=1003(GMI_CityBuildingManager)` 的 `power`（`buildingPower.level` 不是面板显示的繁荣度）；确保 `_power_info` 下发该条目，且繁荣度达到面板需求（城镇中心 Lv12→13 需 67,000）。当前服务端按 `PROSPERITY_PER_LEVEL` 计算，繁荣度不足时可升级生产建筑（+130~320/级）后再试 |
| 城镇中心升级扣费/倒计时与面板不一致 | 客户端在 story 1004 下用 `pbin_story/data_story_1004/CityBuildingLevelUpConfData_merge.pbin`（与 `specialLoad/...0313_merge.pbin` 数值一致）覆盖基础表；`analysis/extract_building_levelup.py` 已按 base+merge 重导出 `server/building_levelup.json`（427 行，其中 342 行被覆盖）。生效值：城镇中心 Lv11=30万×3/31,450s、Lv12=44万×3/46,725s、Lv13=67万×3/60,743s、Lv14=75万×3/98,707s、Lv15=85万×3/128,319s、Lv16=90万×3/166,815s；磨坊/伐木场 Lv10→11=1,573s；民居 Lv10→11=11万木+3.6万石/金、6,291s。若面板仍显示不同，确认 APK 内 `_merge.pbin` 存在并重跑 `analysis/extract_building_levelup.py`。若提示 `BUILDING_POWER_NOT_ENOUGH`，请提升繁荣度（`needBuildingPower` 生效值：TC Lv13=67,000、Lv14=100,000、Lv15=150,000、Lv16=220,000；当前 118,050，故 TC Lv15→16 被拒，需 220,000） |
| 英雄面板只显示默认预览英雄/看不到已拥有英雄 | `userAttr.heroInfo(25).heroData` 的 `id` 必须是真实 HeroConfig ID（可读 `HeroFactionRecommend.heroId`：14/18/16/4/205…；1001 段是推荐组 ID，不是英雄 ID，会被客户端忽略）。改完后重启客户端重新登录最可靠；英雄模型提示“扩展包未下载”属 base-only CDN 限制，不影响列表/等级/星级/技能显示 |
| 英雄面板武力/守备/谋略/摧城显示 0.00 | 服务端需在 `proto_Hero.property(19)` 下发四项属性（`HeroAttrType` 1 武力/2 守备/3 谋略/4 摧城，值类型 float）并让 `power(9)` 非零；第十三轮已实机（孙武 160.00/176.00/144.00/80.00）。成长值来自客户端 `HeroLvConfig`；真实基础属性在 AOEPBIN `HeroConfigData`（未解密），当前为沙盒公式值 |
| 编队英雄槽曾提示“升级至全盛时代解锁” | 根因是 `clientBufferCacheMap` 缺少 **`BUFFER_ID_UNLOCKHEROSLOTLIMIT=8025`**（`GetPresetTeamHeroLimit()` 读取该 buffer，缺省为 0 即全部上锁）；下发 `8025=3`（并加 `1251=3`）后重启客户端即解锁三张英雄卡。注意不要用 `civil_age=5` 解锁——客户端无 5 级配置，城市场景会黑屏；时代 3→4 需城镇中心 Lv15 + 260万木/石/金，已实机走通 |
| 编队“编队士兵数量 0/0”、右侧“精锐剑士 0”/滑块不可调 | 三个前提：①真实兵种 ID 必须用解密后的 `SoldierConfData`（`SoldierConf_1` 分片）：精锐剑士 `101001003`、见习枪兵 `102001001`、见习骑士 `103001001`、见习弓兵 `104001001`，写入 `userAttr.soldier(27)` 与 `sceneUserAttr.soldierData(3)`；②英雄必须下发 `proto_Hero.marchSoliderLimitUp(10)=8000`（3 英雄→上限 24,000，缺失时上限 0）；③`presetTeam` 的 `heroOwnerUid(6)`=所选兵种 ID、`soldierNum(7)`=兵数。三者齐备后客户端登录会自动补兵（`min(库存, 上限)`）并回写 `1423`；若仍为 0/0 请重启客户端重新登录，并确认 `clientBufferCacheMap` 含 `8025=3` |
| 编队保存后重开面板兵种没有保持/再次退出提示未保存 | 现已实机验证可保持：服务端按 `1423` payload 保存 `hero_owner_uids=[兵种 ID]`（如见习弓兵 `104001001`）与 `soldier_num`，`_preset_team` 完整回传 field 6/7/8/9/10/13（packed heroes）；重开面板/热推送后兵种高亮、人数与加成保持（见习弓兵 800/24,000 优秀 50%；精锐剑士 1,500/24,000 卓越 90%）。若仍提示“修改尚未保存”，按客户端 payload 再保存一次即可。注意：`civil_age=5` 会黑屏，请保持 4 |
| 点击地图进入大地图后客户端报错/崩溃 | **第二十轮更新**：地图字节已可从本机 PC 参考客户端补齐（`scripts/stage-world-bytes.ps1` 推送到 IFS `res/main/bytes_story/story_1004`）：补齐并重启后 `ManorLineEdgeInfo/ResLandConfDataBytes/MapGridInformation/...` 缺失报错全部消失、世界入口不再崩溃，客户端继续加载 `bundle/environment/world/s1004/worldtile/p_world.prefab.k`。**当前剩余阻塞是 Android 版世界场景 bundle**：PC 端 `main-win-hd-china/bundle/environment/world/s1004`（290 文件）虽可复制、且经临时改写 `AbListFbBin_Split.bin` 文件大小后绕过大小校验，但 Unity 报 `The AssetBundle 'p_world.prefab.k' can't be loaded because it was not built with the right version or build target`（Windows 目标不能在 Android 加载）；已恢复 AB 清单并删除 PC bundle。请提供 Android 目标的 `main-android-hd/bundle/environment/world/s1004`（及故事专属 effects/building bundle）或完整 CDN 镜像；城市内玩法不受影响 |
| 时代升级后黑屏 |
| 征税/训练/兑换不可用或数值为 0 | 检查 `RootAttrNtf` 是否含 `civilAgeInfo(29)`、`taxInfo(72)`、`cityInfo.failDailyTradeMargin(6)`、`clientBufferCacheMap(73)` 的 `ADDTAX_PER=1330`、`DAILYFREETAXNUM=1331`、`PEASANT_CAPACITY=1200`、`TRADEPROPORTION_PER=1328`、`DAILYTRADELIMIT=1329`、`SPECIALDAILYTRADELIMIT=1334`；对应实现见 `player_data._client_buffer_cache`。若免费征收仍显示 `0/0`，关闭并重新打开征税面板（buffer 需在打开面板前生效） |

---

## 8. 合规与范围声明

- 本项目是**针对你本人提供的客户端 APK 所做的 clean-room 互操作实现**，目的仅为在自有设备与本地测试环境中学习、研究网络协议与搭建私服；没有找到也没有使用原作者的服务器源码。
- 协议细节参考了公开资料与公开的 TGCP 实现（如 `w3ngzv/pubg-revival-server` 的 legacy 实现、lsj9383 的 TGCP 分析）；APK 内置的 1.28 网络 protobuf 描述与 PC 参考客户端仅用于了解消息结构。
- 游戏客户端、美术/音频/文本等资源的著作权归腾讯及相关权利人所有；本仓库**不包含**游戏资源的分发，也不提供充值、支付、反作弊绕过或任何公网服务。
- 请勿将本服务端用于公开运营、商业用途或侵犯他人权益的场景；由此产生的风险由使用者自行承担。


---

## 9. 最终验收与剩余缺口（2026-12-27 第三十三轮 / Round 30）

### 9.1 自动化回归
- `cmd /c run-tests.cmd` → **All tests passed / OK，64 项**：`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20（覆盖登录/目录/根属性、内城经济与队列、任务领奖与章节链、城镇中心动作、英雄属性点、道具背包/进阶/技能升阶、技能装配协议、邮件系统（列表/已读/领奖/一键读取/一键删除/收藏/战报 extraData）、城堡设施研究/预约/效果、训练加速/完成、战斗引擎规则与 `sim_battle` 沙盒模拟）。

### 9.2 实机冒烟（标准档；服务端 38472 / 客户端 36508 测试，最终 44980 / 37150 在线）
| 项目 | 实机结果 |
|---|---|
| 登录/HUD | `ORIGINAL_LOGIN109 uid=7116277387` → `ORIGINAL_SCENE_POST_ENTERED CityScene`；HUD：势力 2,675、领地 0/0、木材/食物/石料/黄金 122万/152万/122万/122万（上限 600万，+7200/小时）、帝国币 21.5万、铜币 100440、5000；任务栏“序章 增援皇城 (1/1)”；邮件红点 **3**（截图 [118](docs/screenshots/118-final-city-hud.png)） |
| 邮件领奖 | 打开邮件（系统页签）显示“欢迎来到…/维护公告”与附件 木材 3000/食物 3000/训练加速×2（截图 [119](docs/screenshots/119-final-mail-list.png)）；点“领取”：`510 body 10e9070801` → `GetMailReward id=1001 type=1 rewards=[101×3000,102×3000,6003×2]` → `511+1428+182`；HUD 木材 122万、食物 152万；`items.6003 10→12`；按钮“已领取” |
| 战报详情 | 战争页签：`137 {1:3,2:1002}` → `ReadMail id=1002 type=3` → `138(368B, extraData)` + `182`，无解包错误；列表“大获全胜 / 与资源地守军·一队”，右侧“大获全胜 / 领主大人用兵如神，横扫敌军。/ 2026-12-27 16:29:19 (3,1) / 与资源地守军·一队的战报 / 领主 vs 资源地守军·一队 / 总战力 -174 vs -1600 / 战损比 1:9.2 / 精锐剑士 1500（阵亡 61/重伤 56/轻伤 57/剩余 1326）/ 士兵总数 1600（阵亡 560/重伤 520/轻伤 520/剩余 0）”（同截图 113） |
| 训练/取消 | 剑士营→训练→“训练” → `155` 入队 2100 精锐剑士（队列 `id=5, gather=1, end≈02:55:00`）→ 面板“训练中 2099 / 剩余 02:54:50 / 加速” → ✕ → 确认 → `929 body 0805` → `CityEventCancel(training) id=5 soldier=101001003 gathered=1/2100 refund={2: 209900}`；队列 `[]`、食物回到 152.6万、精锐剑士 1500→1501（已训练 1 人保留） |
| 标准档恢复 | 实验后恢复 `analysis/save_canonical_r29_clean.json`（另存 `analysis/save_canonical_r30_clean.json`）；TC Lv15、磨坊/伐木场 Lv11、时代 4、势力 2,675、战力 835,915、资源约 122万/152万/122万/122万、coins `{1:5000,2:215270,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、技能阶级全 1、`items` 8 种、`mails` 3 封未读/未收藏、无训练/建造/预约/研究队列；服务端 `/healthz` 正常 |

### 9.3 30 轮累计已实现（实机/单测证据见各轮与 `docs/update-record-plan.md`）
1. **账号/登录/进城/HUD**：盒子目录服、TGCP 握手/加解密、登录响应与根属性（`RootAttrNtf 552`）、选服/出生州、心跳、聊天回显、场景进入 `CityScene`；HUD 资源/货币/势力/战力/繁荣度/任务栏/仓库上限/税收与 buffer。
2. **内城经济与建筑**：建筑升级 `141/142`（资源校验、18 币立即升级、普通排队 2 槽、待升级层数、完成 `145`）、新建 `143/144`、预约升级 `73` 5 槽（预约→取消退款→自动晋升）、取消 `929` 退款、加速 `454`、tick 结算（7200/小时、仓库上限）、资源兑换 `1229`、征税 `1223`、训练村民 `448`、升级时代 `443`、建筑移动 `149/150`。
3. **城堡设施**：研究 `202/203`（队列/等级/效果/立刻升级/取消退款）、预约 `73/27`、效果接入英雄三维、编队上限与战斗引擎（`sim_battle` 对照）。
4. **英雄**：列表/详情（`heroInfo`/`sceneUserAttr.heroData`）、编队保存 `1423`、英雄槽解锁、属性点分配/洗点（`1006/1040/1478→1479`）、进阶升星（`246/247`，4★→5★ 实机）、技能升阶（`1026/1027`，1→2 阶实机）、技能装配/卸下协议（`1018/1020/1842`，第三槽显示未生效）；**英雄招募** `1287/1288` + `492/493`（卡池页签/限时池/常驻/赛季/启程之光/英雄祈愿、单抽/五连、5 连保底未拥有英雄、10 连保底 featured、重复卡转信物、技能点、帝国币扣费 198/928、每池每日次数、保底/心愿 `extroInfo`/`explicitInfo`）；`featureUnlock` 解锁 68 项英雄/招募/技能 NFUE；成长协议 248/6007/2897（升级/经验）、1024（技能等级）、490（一键升星）、1031（升红/指定道具进阶）、244（合成）已实现（后台逻辑+单测）。
5. **部队/训练**：兵种编队与调兵、剑士营训练 `155` 入队/追加/取消 `929`/加速 `454`/完成 `145`/收集 `619`、训练面板进行中 UI（根因 `occupiedQueueIds(8)`）、训练村民。
6. **道具背包**：`userAttr.itemInfo(67)`（19018/19016/19004/19014/22065/22008/6003/20000 等）。
7. **邮件/战报**：`SyncMailListNtf=182` 登录推送与列表、已读 `137/138`、领奖 `510/511`、一键读取 `508/509`（packed、自动领奖）、一键删除 `512/513`（只删已读）、单封删除 `172/173`、`SyncMailStatusNtf=1428`、`DeletedMailListNtf=689`、`MailExist 1357`、收藏 `514/515` + 收藏页签；战报邮件 `type=3`：`continueBattle` brief + `extraData.continueBattle`（`BattleReportAnalysis` 标题、`sim_battle` 统计、`BattleSideInfo` 修正）。
8. **配置表/协议研究**：645 张 encrypt 表解密；`ItemConfData`/`TextClientzh_CN`/`BattleReportAnalysis`/`MainTaskConf`/`MainSubTaskConf`/`CityBuildingBasicConfData` 等解析；客户端 `net.tba` 名称→ProtoId 表解出邮件推送 ID；`apk_net_pb` 结构化解析（`proto_dump`）。

### 9.4 剩余缺口与阻塞（如实，不声称“完整可玩”）
1. **世界地图/行军/资源点占领/真实战斗协议**：Android 客户端缺 `s1004` 世界场景 bundle，无法进入世界地图；战斗引擎（`server/battle.py`）与 `sim_battle` 仅沙盒/战报概览；战报仍为演武摘要，非真实行军战斗结果。
2. **真实任务条件链**：`MainSubTaskConf` 可解析，但主线任务依赖招募、世界资源点占领、治疗房舍、联盟、方略、捕鱼等未实现系统，条件字节为自定义压缩编码；维持“每章首项默认领奖”（26 章任务表）。
3. **英雄升级/技能等级升级入口**：服务端已实现 248/6007/2897 与 1024 并有单测；实机未定位到“升级/技能升级”按钮（英雄面板等级/经验条仅弹说明；英雄技能页仅装配与技能升阶入口；`ItemConfData` 无 `IT_HeroExp/IT_HeroExpItem` 经验道具 → 等级经验应来自战斗/打野）；技能装配第三技能槽显示依赖未解密的 2000xx 技能/槽位配置。
4. **士兵治疗/治疗房舍**：治疗房舍=建筑 222（配置有 Lv1 成本/伤兵上限 30000），但客户端建造菜单无该卡片，且无真实战斗伤亡来源。
5. **训练加速按钮**：背包已有 6003 与 6040–6045 仍无弹窗/454 请求；训练取消后同一会话面板残留旧“训练中”（重登恢复）。
6. **战报详情**：“详情对比”按钮无响应；`BattleReportMvp`/`BattleReportHeroInfo`（城池英雄未驻防）、兵力曲线、多子报告与 `BattleReportDetailNtf(1471)` 未做。
7. **其它系统**：联盟、商城/支付、副本/军演、世界聊天内容、邮件侦察/联盟/政令页签、邮件过期/重要分组/复杂附件；招募扩展（连续招募滑块/自动分解/心愿/奖池预览 1337/1480/1802 等）未做；AOEPBIN 表（`HeroConfigData`/`HeroTalentConfData` 等）未解密 → 英雄成长/天赋/技能数值、抽卡概率与技能升级消耗仍为沙盒。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §118）（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §121）
8. **沙盒说明**：英雄四维公式（`40+5×等级+4×星级`）、属性点规则、信物消耗表、训练速度/消耗、城堡设施效果映射、邮件与战报内容等为自建沙盒值，非官方配置还原。

### 9.5 结论
- 目标“从可登录进城迭代为完整可玩的单人私服”在 30 轮内完成约：**登录进城/HUD、内城经济与队列、设施研究/预约/效果、英雄属性点/进阶/技能升阶、士兵训练/取消、道具背包、邮件（系统/战报详情/收藏）、沙盒战斗模拟与战报概览**；但**世界地图/行军/真实战斗/真实任务链**等核心“完整可玩”要素因 Android 缺包与范围限制未达成。
- 因此按“目标未全部达成”处理：**goal 保持 active，不标记 complete**；已达成的部分全部有单测 + 实机日志/截图证据（截图 1–119，对照表 §5–§32）。

## 10. Round 32 续（2026-12-27 晚）：英雄招募 / 升星 / 技能 / 升红修复
- 实机证据（截图 126–131）：招募主界面（`126-hero-recruit-main.png`）、付费五连结果（`127-hero-recruit-result.png`：凯撒“新”，技能点 110，帝国币 100440→99512，无 Lua 报错）、曹操进阶成功（`128-hero-star-up-success.png`，4★→5★）、避芒击惰技能进阶成功（`129-hero-skill-stage-up.png`，1→2 阶）、英雄列表新增影武者/贞德（`130-hero-new-heroes-list.png`）、英雄技能面板（`131-hero-skill-panel.png`）。
- 自动化：`python -m unittest discover -s server\tests` → **69 项通过**（新增 `test_hero_recruit_and_growth`，覆盖 1287/1288、免费/付费五连、扣费、保底、`extroInfo`/`recruitLimit`、1024/490/1031/248/2897/244）。
- 详见 `docs/update-record-plan.md` §35 与 `docs/blockers-report.md`。

## 11. Round 32 续2（2026-12-27 深夜）：全卡池 / 帝国币≈无限 / 英雄头像 / 打野 / 奖池预览
- **帝国币与金币接近无限**：`Player` 读档/新建时把帝国币(15)、金币(1)补到 **999,999,999**；卡池专用券 2005/2025/39002/39003 各补到 9999。HUD 实机显示 `999999999`（图 `133-hud-near-infinite-currency.png`）。
- **24 个卡池逐一核对并打通**：`server/hero_recruit.py` 按 `HeroRecruitGeneralPool.f8` 扣费（帝国币/金币/铜币/专用招募券），5 抽保底新英雄（单抽累计也生效）、10 抽保底 featured；限时池 `durationTime` 改按小时下发（30 天/7 天/潜龙出渊 5 天正常显示）；新增 `server/hero_data.py`（176 英雄技能、159 英雄名，来自 `HeroStrategyDetail`/`ItemConfData`/`TextClient`）；新英雄自动学主将技/固有技。实机：招募主界面/潜龙出渊（198 金币、剩余 20/20）图 `134`/`135`。
- **英雄头像/立绘全部恢复**：根因=本地客户端缺 `puffer1/smash/module` 头像图集（icon_herohead/icon_hero 等）与 `puffer0` 英雄模型资源；按 APK manifest 补推 225 文件/820MB 到 `doc/ifs/res/dynamic`（`docs/hero-avatar-notes.md`）。重开后曹操/孙武/腓力/艳后头像、技能/天赋图标、玩家头像全部正常（图 `132-hero-avatars-fixed.png`）。
- **打野**：集成 `server/hero_hunt.py`（`990→991` 怪物详情、`1326→1327` 出征预览、`982` 攻怪结算；推送 `1028 MonsterRewardNtf`、`994` 删除怪物、`1415`、`552 RootAttr`；英雄直接加经验并升级）。全量单测 **99 项通过**（新增 `test_hero_hunt.py` 29 项）；实机 UI 触发待验证（见 §11.1）。
- **奖池预览**：已补 `userAttr.milestoneInfo(62)`（19 个 `MilestoneChallengeConfData` 挑战），并在 `recruitLimit`/`explicitInfo`/`heroRecruit`/`extroInfo` 候选字段冗余下发；点击“奖池预览”仍报 `Menu_HeroLotteryMain_UGUI.lua:2679 nil (field 'milestoneInfo')`（未解决）。

### 11.1 本节未决与如实说明
1. **奖池预览 milestoneInfo**：1.28.0.66 pb 中仅 `proto_UserAttr` 有 `milestoneInfo` 字段，已下发仍为 nil；Lua 字符串加密、Frida spawn dump 未挂到 `libxlua.so`，未能定位 Lua 第 2679 行真实数据源；弹窗暂不可用。
2. **打野仅后台+单测**：尚未在世界地图实机点怪验证（需进世界地图找到怪物实体并确认客户端实际发 `982/1326/990`）；实机检查点见 `docs/hero-hunt-notes.md` §6。
3. **英雄升级/技能等级升级 UI 入口**仍未定位（后台 248/2897/6007/1024 已就绪，打野提供经验来源）。
4. 传奇现世在持有 39003 传奇现世招募券时优先扣券（1/5），不再是 198/928 帝国币；潜龙出渊/新人特选按配置扣金币（198/928、198/800）；均为沙盒。
5. 抽卡概率、保底阈值、技能升级消耗、打野经验/铜币/首杀奖励为沙盒自建值；AOEPBIN 表仍未解密。

## 12. Round 32 续3（2026-12-27 深夜）：招募只保留限定/活动卡池（普通卡池隐藏）
- 按用户要求，招募页**只展示限定/活动卡池**（万里江山、新人特选、潜龙出渊×2、玲珑红颜、九州元功、征云武书、神机妙策、东洲龙影、不屈雄心、兵扫六合、军神英姿、千机绝妙、乱世枭雄、雄绝千军、霸王降世）＋赛季卡包；普通卡池（精锐招募、传奇现世、启程之光、英雄祈愿）不再下发/显示。实机图 `136-activity-only-pools.png`（默认落在“万里江山 活动”）与 `137-activity-pools-bottom.png`（列表底部为“霸王降世 活动”，无普通池）。
- 1288 调整：`field1` = 17 活动池 + 201/202/203；去掉 `residentList`（精锐/传奇现世）、`ifRookieRecruitOpen`（启程之光）、`otherCardInfo`（英雄祈愿）；`extroInfo`/`explicitInfo` 默认池归一到活动池 600；`1481` 同步只返回活动池+赛季卡包。
- 实机活动池抽卡：在“万里江山”点“普通招募（1 江山画令）” → `492 {poolId:600, recruitType:1, poolType:4}` → 扣江山画令 1（9999→9998）、技能点 +10（110→120）、结果页正常（图 `138-wanli-pull-result.png`）。
- **问鼎/割据/群雄卡包**：服务端 201/202/203 已支持并单测（帝国币 398/2000、20 技能点/抽、10 连必得 featured 19/20/21）；已下发 1288 `seasonCardInfo`、`heroRecruit.recruitPackageInfo(42)`、`userAttr.seasonData(96)`，但当前客户端版本仍不在招募页左侧列表显示赛季卡包页签（赛季卡包应为独立 Package 入口，触发条件尚未定位）。这是本节唯一未完成项。

## 13. Round 40（2026-12-27 深夜）：权威验收清单 + 打野/世界地图实机探索
- 新建 **`docs/official-parity-checklist.md`**：覆盖 A 账号/存档、B 主城经济/建筑/队列/时代、C 部队/士兵/伤兵、D 英雄（卡池/养成/技能/天赋/装备）、E 背包/货币、F 邮件/战报、G 世界地图/行军/战斗/资源地/名城、H 任务/成就/活动/联盟/社交/排行/商城、I 技术质量；逐项标注状态与实机/单测证据，并给出下一批优先队列。**它是唯一权威验收口径，全部 ✅ 才可 complete。**
- RootAttr 修复（登录相关）：① 补 `lordInfo.lordEnergyInfo(4)`（体力 100，官方抓包 552_004）——世界地图打野搜索/出征需要；② 补 `userAttr.monsterInfo(81)`，**注意 field1 是 message（不是 bool），误写 bool 会导致 552 解析失败、登录“连接中断(501)”**，现只发 field2 首杀标记；③ 移除上轮为 `milestoneInfo` 试验塞进 recruitLimit/extroInfo/heroRecruit 的候选字段，RootAttrNtf 从 **322KB → 5.3KB**，登录恢复；保留 `userAttr.milestoneInfo(62)`、`seasonData(96)`、`recruitPackageInfo(42)`。
- 世界地图实机：进入世界地图（图 `139-world-map.png`，坐标 1310,1332）；点左下放大镜打开**打野搜索面板**（图 `140-hunt-search-panel.png`：普通/稀有、剑士/枪兵/骑兵/弓兵、搜索等级滑块、“当前最高可挑战:”、打野托管/搜索、奖励预览、提示“击败蛮族部队可获得英雄经验和随机道具”）；点右上“+”打开**出征面板**（图 `141-march-panel.png`：1 孙武/曹操/腓力四世编队、战斗后自动回城、不消耗体力、出征）。
- 当前卡点（如实）：搜索面板“当前最高可挑战:”为空、点“搜索”**无 C2S**；“出征”无目标时也不发 C2S；尚未捕捉到 `990/1326/982`。下一步需定位怪物可见/点击入口（镜头位置/怪物坐标/搜索数据源）并打通打野实机（G3/D14）。
- 测试：**100 项通过**（新增 `test_user_attr_world_fields`：lordEnergy=100、monsterInfo 只含 field2、seasonData、milestoneInfo 19 条、RootAttrNtf < 50KB 防膨胀回归）。

## 14. Round 41（监督验收反馈处理）：奖池预览深挖（仍未解）+ 状态澄清
- 监督验收（基于 `2e7e73f`）指出的优先项：活动卡池、奖池预览、打野实机、英雄升级/技能升级入口。其中**活动卡池**已在 `4a0c735` 完成并实机验收（普通池隐藏、17 活动池、默认万里江山、活动池抽卡；图 136–138），监督看到的是旧提交。
- 本轮聚焦**奖池预览 `milestoneInfo`**，按“查真实数据链、不再盲塞”执行：
  - 实机确认：点“奖池预览”/“招募豪礼”均**无 C2S**（server.log 23:26 前后只有聊天/心跳/1287），属纯客户端数据读取；报错 `Menu_HeroLotteryMain_UGUI.lua:2679 OnClickRewardBtn nil (field 'milestoneInfo')`。
  - 拉取热更 Lua：`mgr__ui.tba`（10 chunks，含 UI 注册名 `Menu_HeroLotteryMain_UGUI`）、`modbundle_hero__ui.tba`（132 chunks）；脚本字符串为**混淆编码**（非明文），全盘 grep `milestoneInfo` 仅命中 `attr_combine.pb`。
  - 配置描述符：`res/main/protobuf/cfg/pb` 共 1646 个 .pb，均不含 `milestoneInfo` 字段名；说明该名字只来自网络协议层（`proto_UserAttr` field 62）。
  - Frida：spawn 无法以 `BootActivity` 启动（默认入口退出）；按 PID attach 成功但客户端进程随即退出（修改版 libxlua/反调试），未能 dump 运行时 Lua。
  - 结论：`milestoneInfo` 的真实读取层级仍未定位；下一步用官方客户端只读抓包对照（点开奖池预览的官方回包/状态）或静态解码 `.tba` 字符串/从 C# 生成类反查。
- **更正**：登录“连接中断(501)”根因是 `userAttr.monsterInfo(81)` 的 field1 误写为 bool（实为 message 字段）导致 552 解析失败，已修复；候选字段清理后 RootAttrNtf 5.3KB；保留 `userAttr.milestoneInfo(62)` 等有效字段。
- 回归：停止编辑后运行 `run-tests.cmd`（重定向 null 以跳过 pause）全绿 **100 项**（`OK`）；结果见本轮提交与日志。

## 15. Round 42（2026-12-28 凌晨）：问鼎/割据/群雄赛季卡包实机打通（入口 + 抽卡 + 真实扣费）
- **根因（沿真实调用链）**：①客户端招募包入口由 `heroInfo.heroRecruit.recruitSeason(31 proto_SeasonPoolControl)` 驱动（官方 RootAttr 抓包 `official_rootattr_big/552_004.json` 确有该字段：`poolId=0/rewardLevel=2418/freeTimes=2/seasonProcess=8/seasonPoolEndTime(ms)/packageId=10003/selectPools=[2503,2603]`）；②其可选卡池由 `1288` 的 `field5 seasonCardInfo`、`field7 packageWaitSelect`、`field8 packageInfo` 与 `SelectRecruitPackagePool(2644/2645)` 配合；③客户端实际加载 `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（115 行，覆盖主表），而该表**没有 201/202/203** 行 → 即便服务端下发也无法渲染（此前只补主表配置无效的原因，已用主表改池名对照实验确认）。
- **服务端改动**：`hero_recruit.py` 新增 `SEASON_POOL_CFG`（10201/10202/10203 ↔ 201/202/203，rewardType 1/2/4，free 5/4/3，total 20/20/10，seasonProcess=8）、`build_recruit_season`（`recruitSeason` 字段，毫秒时间戳，按已用次数递减 `freeTimes/totalCount`）、`build_package_wait_select`（field7）、`build_package_info`（field8）、`select_recruit_package_pool`（2644→2645 校验 packageId/poolId）；`game_logic.py` 新增 2644 处理（回 2645 + RootAttrNtf）；`player_data._hero_recruit_attr` 增加 field31 与 **extroInfo(26) 覆盖全部 24 池**（修复结果弹窗 `PopupBox_HeroLotteryShowReward.RefreshWishInfo` 的 `nil extroInfo`：此前只推 1 条池 600，赛季池 203 抽卡后必报）；`recruit_hero` 记录赛季池已用免费/总次数、设置当前池。
- **本地测试客户端沙盒配置补丁（如实标注）**：把主表 201/202/203 原始行（type=3/f28=2，未改语义）追加进 `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（115→118 行；`analysis/patch_s1004_pool_plus3.py` 生成 `analysis/hot_lua/cfg2/s1004_pool_plus3.pbin`）。原文件备份在设备 `/sdcard/s1004_HeroRecruitGeneralPool_replace.pbin.orig`；**回滚**：push 回原路径后 `chown u0_a51:u0_a51; chmod 600`。
- **实机验收（截图）**：
  - 入口：招募页左侧出现 **赛季群雄/赛季割据/赛季问鼎**（群雄/割据/问鼎标签，6 条：来自 seasonCardInfo+packageWaitSelect/packageInfo），顶部文案“每次普通招募获得20点技能点”，底部“剩余免费普通招募次数”“剩余招募次数”；向下滑动仍可看到 17 个活动池（图 `142-season-card-entries.png`）。
  - 选池/复刻页：点击赛季条目打开 `Menu_HeroesRallyRemake`（定策王姬，卡池选择 1/3、必选、奖池预览/奖池推荐、确定、剩余复刻时间；图 `143-season-card-select-page.png`）。**如实**：该弹窗“确定”点击后无 C2S、未完成选池切换，`2644/2645` 服务端已实现并有单测，但实机选池交互仍未闭环（下一步）。
  - 抽卡：免费单抽 `492 {1:203,2:1,7:1}` → `RecruitHero pool=203 x1 free=True ... skillPoint+20`；结果页显示 **兰陵王（新 5★）**、技能点 140→160、剩余次数 19/20（图 `144-season-recruit-reward.png`）；结果页无 Lua 报错（修复 extroInfo 前为 `PopupBox_HeroLotteryShowReward.lua:615 nil extroInfo`，修复后 0 报错）。
  - 真实扣费：免费次数用尽后按钮变 **398 帝国币 普通招募**；确认弹窗“是否消耗 398帝国币 开始招募？”→ 确定 → `RecruitHero pool=203 x1 free=False spentSilver=398`，帝国币 `999999999 → 999999601 → 999999203`（两次单抽各扣 398；图 `145-season-recruit-paid-398.png`）。
  - **未闭环（如实）**：①赛季卡包页面只露出“普通招募(398)”单抽按钮，未找到“高级招募(2000/5 连)”入口 → 实机尚未触发 2000 档与 10 连；服务端 `POOL_COST_CFG[201-203]` 五连 2000、`recruit_hero` 10 连 featured 保底已由单测覆盖（`test_season_card_package_entry_and_selection` 走 2644→单抽 398→10 连 4000 帝国币→featured 19 保底）。②`剩余普通招募次数/剩余招募次数` 客户端计数显示与服务器 `freeTimes/totalCount` 语义未完全对齐（出现 -1 与 20→9 偏差），需继续核对。③选池弹窗“确定”无响应未解。
- **测试**：**101 项通过**（新增 `test_season_card_package_entry_and_selection`：recruitSeason、extroInfo 24 池覆盖、1288 field5/7/8、2644→2645 选池、非法池拒绝、单抽 398、10 连 4000+featured、抽后状态；`test_hero_recruit_and_growth` 更新 extroInfo 断言）。

## 16. Round 43（2026-12-28）：清单口径修正 + 打野协议实证（SearchMapEntity 1042→1043、MonsterAttr 字段修复）
- **监督验收 Round 42 反馈修正**：`docs/official-parity-checklist.md` 统一口径——页眉/页脚/I1 测试数更新为当前真实值 **102 项**；D6 由 ✅ 改为 ⚠️（活动池完成，赛季卡包/奖池预览/招募豪礼未闭环）；G8 更新为 `lordEnergyInfo(4)` 已下发体力 100（实机未观察消耗）；新增 **§N 客户端可见入口盘点表**（入口→预期协议/状态→当前状态→实机证据）与 **§O 完整玩法模式覆盖**（新手战役/帝国军演/失落遗迹/海岛探索/巴别塔/全境远征/锋线护送/塔防/云游/市集/拍卖/帝国报纸/飞艇/观战/集结/攻城/迁城/驻防等，未实现一律 ❌）；J 优先队列按监督要求重排。
- **打野真实协议实证**：`1042 SearchMapEntity_C2S`（`10681a0a0a0808011800100020010801` → `{1:type,2:level,3:condition.monster{rarity,isIdle}}`）→ `1043`。此前服务端没有 1042 处理，回空 1043 → 面板“当前最高可挑战:”为空/搜索无效果；**本轮实现 1042→1043**（`hero_hunt.handle_search_map_entity`）：返回推荐怪 `position/entityId`、`monsterSearchRecommendInfo`（4 只存活怪 entityArray）、`reqLevel=30`；实机回包 610B、地图镜头移动到推荐怪附近、无 Lua 报错。
- **怪物实体根因修复**：`world._monster_attr` 把 `proto_MonsterAttr.confId/belongCityId` 误写为 field 1/3；官方 994 抓包 `official_capture_world2/994_full_22.json` + proto registry 为 **field 8/10**。修复前 1043 触发 `MapFloatUI_Monster.lua:213 IsFirstKillMonster arithmetic on nil rarity`，修复后报错消失；怪物实体现在可被客户端解析（是否渲染/可点仍需下一轮实机验证）。
- **未闭环（如实）**：①“当前最高可挑战:”文本仍空白（`1043.reqLevel=30` 未被该文本读取，需继续找真正字段/消息：`ForecastAutoFightMonster 2039/2051` 或 RootAttr 其它字段）；②未实机点到怪物（可能被任务面板遮挡/需缩放），未捕捉 990/1326/982，未完成详情→预览→出征→奖励/经验→怪物消失；③打野托管 2039 未触发；出征面板无目标仍无 1326/982。
- **测试**：`run-tests.cmd` → **Ran 102 tests … OK / All tests passed.**（`test_hero_hunt.py` 30 项，新增 `test_search_map_entity_recommends_monsters_and_req_level`）。

## 17. Round 44（2026-12-28）：打野实机“怪物可见可点”+ 出征面板卡点
- **怪物实体修复**：`world.build_monster_world_entity` 增加 `troopComponent(205)`（官方 994 抓包：heroes{7}/mainHeroId=7/soldiers{102002001:300}/monsterConfId=12）；配合 Round 43 的 `proto_MonsterAttr` field8/10 修复。此前怪物不渲染/点不到。
- **测试场景**：`CFDG_HUNT_NEAR_CITY=1` 时把 1 只普通蛮族（conf 12 Lv15）临时刷新到主城镜头内 (261500,266650)（默认世界与单测不变；`hero_hunt.monster_spawns` 自动跟随 `world.DEFAULT_MONSTERS`）。
- **实机**（重启带 env）：世界地图主城左侧出现蛮族小队+等级标记（图 `150-world-map-near-city-monster.png`）；点击怪物 → 弹出怪物信息面板（普通蛮族/枪兵/描述/奖励预览/“攻击 8”体力，图 `151-monster-info-panel.png`）；点“攻击” → 打开 `Menu_MarchFloat` 出征面板（孙武队、1,749/24,000 兵、体力 50+50、出征按钮，图 `152-march-panel-from-monster.png`）。
- **新卡点**：出征面板报 `ListItem_MarchFloatTeam.lua:74 nil cfg`、`Menu_MarchFloat.lua:604 nil cfg`、`Menu_MarchFloat.lua:950 nil teamData`；队伍显示“空闲编队/复活中”，点“出征”无 C2S → 未发 990/1326/982。下一轮需补 `proto_PresetTeam`/队伍配置数据后重试，再打通 990→1326→982→奖励/经验→怪物消失。
- **测试**：新增 `test_monster_entity_uses_official_monster_and_troop_fields`；`test_hero_hunt.py` 31 项，全量 **103 项**。

## 18. Round 45（2026-12-28）：D7 收尾推进（条目去重、计数字义修正、D7 口径改 ⚠️）
- **清单口径**：D7 由 🧪 改为 **⚠️**，明确“依赖本地测试客户端 story-1004 表补丁，不算最终完成”；D6 写明与 D7 关系（活动池完成、赛季卡包未闭环 → D6 不标全绿）；页眉/I1 统一 **103 项**；G8/J/I3 同步；新增 §R。
- **重复条目修复**：`field7 packageWaitSelect`/`field8 packageInfo`（1288）与 `heroRecruit.recruitPackageInfo(42)` 属自选卡包流程，默认不再下发（`CFDG_SEASON_PACKAGE_SELECT=1` 才开启）。实机新状态左侧赛季条目 **6 → 3**：问鼎卡包/群雄卡包/割据卡包（活动标签；图 153）。选中态仍多 1 条“群雄卡包”（4 条）待继续去重。
- **计数字义修复**：实机反推 `剩余招募次数 a/b`：`b=recruitSeason.totalCount`（**总次数上限常量**：问鼎/割据 20、群雄 10），`a=b-recruitLimit.poolTotal[pool]`；`剩余免费普通招募次数=recruitSeason.freeTimes`（剩余免费次数）。此前把 totalCount 当剩余次数递减 → a 变负（-1/5）。改为常量上限 + freeTimes=上限-已用免费后，实机显示“剩余普通招募次数：4 次 / 剩余招募次数 4/10”（不再 -1；图 154）；单测同步（抽后 totalCount 仍为 20）。
- **未闭环**：①选中态 4 条赛季条目（重复群雄）；②快速招募点击无反应 → 高级招募 2000/5 连与 10 连实机入口未通；③选池/复刻弹窗确定 2644/2645 实机未通；④入口依赖客户端 story-1004 表补丁，CDN/hotfix/官方 story 方案未验证（D7 保持 ⚠️）。
- **测试**：`run-tests.cmd` → **103 项全绿**。

## 19. Round 46（2026-12-28）：打野——截图纠偏、“当前最高可挑战”候选排除、打野托管实证
- **截图纠偏**：`147-world-map-monster-entities.png` 改名 `147-world-map-resource-lands-no-monsters-yet.png`（Round 43 历史图，怪物当时未渲染）；Round 44 起真正含怪物的截图是 150–152。
- **“当前最高可挑战:”数据源排查（实测排除）**：已逐一发送并验证仍空白：①`1043.reqLevel=30`（610B 回包）；②`sceneUserAttr.monsterInfo(27).commonMonster.curMaxLevel=30`；③`userAttr.worldInfo(6).monsterLevel=30`（官方 552 该字段存在）。真正绑定字段仍未找到，下一步走官方只读抓包/静态反查。
- **打野托管实测**：点“打野托管”打开的是 `Menu_MarchFloat`（与点怪→攻击同一出征面板），日志同样 `ListItem_MarchFloatTeam:74/Menu_MarchFloat:604 cfg nil`、`:950 teamData nil`；**未发 2039 ForecastAutoFightMonster**。2039/2051 链路需先修队伍面板。
- **PresetTeamUnit 编码实验（失败已回退）**：按 proto registry 重排 `_preset_team`（name→3、soldierId→6、auto→8/9/10、去 13 加 16）后，实机队伍栏变成“1 空闲编队/复活中”；已回退到 Round 44 可正常显示“1 孙武/曹操/腓力四世 + 1,749/24,000”的兼容编码。`Menu_MarchFloat` cfg/teamData nil 根因仍待对照官方 `sceneUserAttr.presetTeam` 原始字节。
- **测试**：`run-tests.cmd` → **103 项全绿**（新增 worldInfo.monsterLevel / sceneUserAttr.monsterInfo 断言；PresetTeam 测试适配兼容编码）。D7 保持 ⚠️（依赖客户端表补丁）；D8/D11/D12 未推进。

> 注意：`CFDG_HUNT_NEAR_CITY=1` 仅供实机近城刷怪场景；**跑单测时不要设置该 env**（默认世界坐标断言如 263300 会与场景坐标冲突）。`run-tests.cmd` 在未设置该 env 的干净进程下为 103 项全绿。

## 20. Round 47（2026-12-28）：官方 sceneUserAttr 对齐；挑战等级候选继续排除
- 对照官方 `552_003.json` 补齐 `sceneUserAttr.monsterInfo(27)`（commonMonster.curMaxLevel）与 `userSearchMonsterInfo(37)`（rarityWithType/level/armyType/rarity），并写 `userAttr.worldInfo(6).monsterLevel`。
- 实测：上述 + `1043.reqLevel` 共 4 类候选全部下发后，“当前最高可挑战:”仍空白 → 已逐一排除，不再盲猜；需官方点搜索完整 1043/552/994/1415 抓包 diff。
- 打野：怪物可见可点（Round 44）、搜索后镜头移动且可见怪（图 156）；`Menu_MarchFloat` cfg/teamData nil 未解、出征无 C2S；G3/D14 ⚠️。D7 保持 ⚠️。
- 测试 103 项全绿（干净环境，不设 `CFDG_HUNT_NEAR_CITY`）。

## 21. Round 48（2026-12-28）：D7 选中态重复条目排查（未修复，如实）
- 实验：让下发的 `recruitSeason` 在选中态仍输出 `poolId=0`（变体 A：packageId 10201/selectPools [201,202,203]；变体 B：packageId 10203/selectPools [203]）→ 选中态左侧仍 4 条（群雄/问鼎/群雄/割据）。
- 结论：重复不是 `recruitSeason.poolId/packageId/selectPools` 触发；与 3 条显示（r270_a）的剩余差异是 `freeTimes=0/totalCount=10/poolTotal=6/extroInfo.poolId=203`，需官方选中态抓包继续对照。
- 官方高级招募能力、选池 2644 实机、CDN 补丁、D8 奖池预览本轮未推进（零进展）。D7 保持 ⚠️；103 项测试全绿。

## 22. Round 49（2026-12-28）：presetTeam 对齐 552_003（teamCnt=1 生效，cfg/teamData nil 仍未解）
- `_preset_team` 只下发非空队伍、`teamCnt=1`、字段对齐官方 552_003（1/3/5/6/7/8/9/10/11/12/15/16/17，含 autoReturnHome=1）。
- 实机：出征面板队伍槽 4→2 格（teamCnt 生效）；第 1 队仍“空闲编队/复活中/00:00”，`ListItem_MarchFloatTeam:74/Menu_MarchFloat:604 cfg nil`、`:950 teamData nil` 仍在；未发 990/1326/982。
- 结论：teamCnt 不是唯一根因；需官方点怪→攻击的 sceneUserAttr 原始字节 diff。G3/D14 ⚠️；D7 ⚠️；D8 未推进；103 项全绿。

## 23. Round 50（2026-12-28）：D7 选中态重复两个单变量实验（均回退，未修好）
- 实验 A：选中池 203 从 field5 移除 → 列表 4 条（群雄/问鼎/割据/割据），重复变成割据 → 排除“当前池在 field5 重复渲染”。
- 实验 B：field1 去掉 201-203、仅 field5 → 列表只剩 1 条割据卡包（无活动标签）→ field1 的 201-203 是正常渲染必需。
- 结论：赛季条目由 field1+field5 共同驱动；选中态多出条目的来源仍待查（候选 recruitLimit.extroInfo/recruitSeason 或官方选中态抓包）。代码已回退到 Round 49 逻辑。D7 ⚠️；高级招募官方能力/选池/CDN/D8 未推进；103 项全绿。

### 23.1 附带修复：10 连 featured 保底（真实 bug）
- 测试偶发失败暴露：`_ensure_card(p, featured)` 在 featured **已拥有**时会改送其它未拥有英雄 → 10 连 featured 保底失效。
- 修复：10 连保底直接 `_apply_hero_card(p, featured)`（未拥有→英雄卡 1000+id；已拥有→信物 19000+id）；测试改为从 493 回包 pulls 判断 featured（1000+id/19000+id）。连续 8 次全量 103 项稳定通过。

## 24. Round 51（2026-12-28）：presetTeam S2C schema 修复成功（出征面板正常）+ 捕获真实出征 C2S 1182 ChangeEntityAction
- 按监督纠错：`sceneUserAttr.presetTeam` 用 S2C `proto_PresetTeamUnit`（2 name/8 soldierId/9-10 auto/12 autoReturnHome/14 unAssemble/22 teamType），迁移旧档 team1→soldierId=101001003、清空 heroOwnerUid。
- 实机：出征面板正常（1 孙武/枪兵/1,749-24,000/自动回城✓/行军时间 00:00:05/体力 8/优势明显/出征），无 cfg/teamData nil、无复活中、无 `_t` 错位（图 161）。
- 真实 C2S：点怪→攻击发 `1326`（回 1327 forecast 80B）；出征→风险提示→强行出征→舰船装配提醒→坚持出征→**`1182 ChangeEntityAction_C2S`**（actionType=2,target=9100000000,presetTeam=1），**不是 982**；已实现 1183 resultList；客户端关闭弹窗回地图但未再发 982，怪物未消失/无奖励（图 163）。
- 下一步：在 1182 上执行打野结算+推送（983/1028/994/1415/552）或核对 1183 期望字段。G3/D14 ⚠️；D8/D7 未推进；103 项全绿。

## 25. Round 52（2026-12-28）：D8 奖池预览专项（未达 A/B；证据见 analysis/d8_evidence.md）
- 复现：`Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn nil (field 'milestoneInfo')`。
- 点击前后无新 C2S（纯客户端读取）；proto 全量仅 `userAttr.62 milestoneInfo`（已下发 19 条且 552 正常）。
- Frida attach 后数秒 SIGSEGV @ `0xdead1007`（反调试哨兵），347 模块无 lua 模块；目标脚本在混淆 tba 中，milestoneInfo 明文 grep 不到。
- 未拿到 milestoneInfo 真实对象/字段来源；下一步：绕过反调试/异常前 hook、解混淆 tba 字符串、官方只读对照。103 项测试全绿。

## 26. Round 53（2026-12-28）：打野全链路实机闭环（1326→1182→1183→1028/994/1415/552，怪物消失/奖励/升级）
- 1182 作为最终攻击提交：1183.resultList.entityId 改为真实 march id（9700773874931），复用 `hero_hunt.handle_create_march2`/resolve_hunt 结算（不重复发奖）。
- 实机：`HeroHunt WIN(1182) entity=9100000000 conf=12 Lv15 exp=300`；孙武 20→21、曹操 20→21、腓力四世 15→16；道具 2020×500/2021×500/7003×10（首胜 100/100/5）；铜币 +1500。
- 推送：1183 → 1028(80B) → 994 delete=[9100000000] → 1415 InView(52) → 552(6281B)；客户端“恭喜获得”弹窗（图 165）→ 确认后地图怪物消失、铜币 21.5万→21.6万（图 166），无 Lua 报错。
- G3/D14 标 ✅；G4 真实行军动画/战报仍未做；`CFDG_HUNT_NEAR_CITY=1` 仅测试场景。测试 104 项全绿。

## 27. Round 54（2026-12-28）：D8 专项——milestoneInfo 逐字段复刻官方 552_004 后仍 nil
- 已按官方 552_004 精确复刻 userAttr.milestoneInfo（18 challengeInfo 含 IDs/映射/condType/confVal、16 allianceChallengeInfo、readMilestoneId=0、zone count=14），proto_decode 对比完全一致。
- 重启实机点击“奖池预览”仍报 `Menu_HeroLotteryMain_UGUI:2679 OnClickRewardBtn nil (field 'milestoneInfo')` → 排除形状不一致；该 UI 读的 milestoneInfo 很可能不是 userAttr.milestoneInfo。
- 官方登录 S2C 差集启动（2594/1890/634/1535/770/682/1336/1914/2893/1446/1325/1691/1379 等），下一步逐条解码 682/770/634/2594/1890 并补齐。未达 A/B；104 项测试全绿。

## 28. Round 57（2026-12-28）：D8 根因修复——MilestoneNtf(682)，奖池预览实机打开；D14 英雄面板证据；G3 拆分
- **根因**：内存取证 + Lua 5.4 Proto 反汇编证明 `Menu_HeroLotteryMain_UGUI:2679 OnClickRewardBtn` 读的是 `mgr.playerBaseInfo.milestoneInfo.milestoneId`；该表只由 `PlayerBaseInfoMgr.OnMilestoneNtf` 收到 **MilestoneNtf(682)** 初始化（milestoneId=14 / 16 条 timeLine / state=1 / 44 条 heroInitLevel），与 `userAttr.milestoneInfo`(552) 无关；本地从未下发 682 → nil。
- **修复**：`player_data.build_milestone_ntf()` 逐字节复刻官方 682 gbody 首条 556B（sha256 3971ac8c…26d6 与官方一致）；登录 552 后下发 682；开招募页(1287)先补发 682 再回 1288（仅登录下发会被清掉/丢失，已实测）。
- **实机**：10:07:32 开招募页 → 点“奖池预览” → 10:07:41 `Open stack UI, UIName: Menu_HeroLotteryReward`，无 milestoneInfo/OnClickRewardBtn 报错；图 168/169。如实说明：弹窗标题/控件正常，预览列表条目截图暂为空（后续外观项）。D8 标 ✅（A：弹窗可打开+无报错+根因/改动）。
- **D14**：补英雄面板实机图 170 曹操 21 级、171 孙武 21 级、172 腓力四世 16 级（均 0/300）；背包存档 2020=600/2021=600/7003=15；因缺背包 UI 截图，D14 保持 ⚠️。
- **G3**：拆为 G3a 近城闭环 ✅ / G3b 默认世界搜索/定位/“当前最高可挑战” ⚠️；D7 ⚠️。测试 105 项全绿。

## 29. Round 58（2026-12-28）：复核 D8 A 已修复（32d3230）+ 尝试补 D14 背包 UI 截图
- 本条监督意见针对 `88b955e`（Round 54），其要求的 D8 第 2/3 步已被 Round 57（`32d3230`）的 **A 类修复**超越：根因是缺 `MilestoneNtf(682)`（客户端 `mgr.playerBaseInfo.milestoneInfo` 数据源，不是 `userAttr.milestoneInfo`）；已实机打开 `Menu_HeroLotteryReward` 且无 milestoneInfo 报错（图 168/169）。
- 本轮先补打野验收：英雄面板实机图 170（曹操 21 级）/171（孙武 21 级）/172（腓力四世 16 级）已入库；背包数量 2020=600、2021=600、7003=15 由玩家存档与奖励弹窗（图 165）佐证。尝试从主城界面、君主信息、更多玩法、商城入口寻找客户端背包 UI，未定位到入口（商城坐标实际命中 EventList/新君专属），背包 UI 截图仍未补 → D14 保持 ⚠️。
- 清单/README/update-plan/I1/I3 测试数统一 105；G3a ✅ / G3b ⚠️；D7 ⚠️。测试 105 项全绿。

## 30. Round 59（2026-12-28）：D8b 奖池预览列表真实渲染（D8a/D8b ✅；D8c ⚠️）
- 根因：`OnClickRewardBtn`→`ShowLotterRewardView(showCfg.id,nil,nil,lv)`→`HeroLotteryMgr:GetAllRewardIdByType`→`RequestGetHeroRecruitPoolPreview`；`allRewardId` 取自 **1337 S2C `package` 的 packageId**。旧 1337 仅回 packageId/sequence 存根（21B/28B；600 为空）→ 列表空。客户端 `GetRewardConfigByID(packageId)→GetItemConfDataById→Pan_HeroLotteryRewardCell`。
- 映射：`HeroRecruitGeneralPool.f50`=总池 id；`HeroRecruitTotalPool_1_replace`（story-1004）按 f2 分组、f3.field1=奖励 ID（2000003=凯撒等）。改动 `server/hero_recruit.py`：内嵌 7 组奖励 ID 常量、`pool_preview_reward_ids()`、`build_pool_preview_s2c()` 返回真实 `package` 列表（600/201/202/203 回退 group 1001 的 55 个；有配置的池精确）。
- 实机：1338(600)→1337(461B)→英雄列表图 173 + 技能 tab 图 174；1338(203)→群雄卡包列表图 175；1338(201)→问鼎卡包列表图 176；无 milestoneInfo 报错。D8a/D8b ✅；D8c 内容准确性 ⚠️（Round 61 按监督意见拆分）。
- 如实：无官方 1337 抓包，600/201-203 为回退组、非各池专属；D14 仍 ⚠️（缺背包 UI 截图）；G3a ✅/G3b ⚠️；D7 ⚠️。测试 106 项全绿。

## 31. Round 60（2026-12-28）：D14 收口——背包 UI 实机确认 2020/2021/7003
- 入口：主城右下展开箭头（`m_TogArrow`）→ 下拉菜单「背包」→ `Menu_Package`（`Hud_Common_Bottom` 的 `ShowStackUI(UIName.Menu_Package)`）。
- 实机：10:31:40 `Open stack UI, UIName: Menu_Package`；背包总览图 177，点选详情：2020 技术点数 600/600（图 178）、2021 文化点数 600/600（图 179）、7003 1帝国币 15/15（图 180），与存档 600/600/15 与 Round 53 奖励一致。
- **D14 ✅**（英雄面板图 170–172、奖励弹窗 165、怪消失/铜币图 166、背包 UI 177–180）。G3b ⚠️（默认世界/当前最高可挑战）；D7 ⚠️。测试 106 项全绿。

## 32. Round 61（2026-12-28）：G3b——1056→1057 网格信息修复「当前最高可挑战」+ 默认世界搜索定位
- 根因：客户端打开世界/搜索面板前发 `1056 BatchGetGridPointInfo_C2S_Msg`（请求城格 1141/1/1310/1332），旧服务端落入通用空回包 `1057`（21B）→ `outsideMap` 无 `gridInfoArray/maxMonsterLevel`；`PopupBox_Search:RefreshMaxSearchLevel` 因 `GetCurMaxMonsterLevel()==0` 直接清空标签/滑条并 return → 「当前最高可挑战：」空白、等级滑条锁死。
- 修复：`server/world.py` 新增 `build_grid_point_info_response()` 回 `1057`（逐格回显 `proto_WorldGrid` + `belongCityId=200380` + `belongProvinceConfId=10`，并下发 `maxMonsterLevel`/`maxResourceLevel=15`）；`server/game_logic.py` 增加 `1056` 分支；`player_data._monster_max_level` 与 `hero_hunt.build_search_response` 支持 `CFDG_MONSTER_MAX_LEVEL` 官方同值覆盖。
- 实机 A（`CFDG_MONSTER_MAX_LEVEL=3`，`hunt_state.json={}`）：10:54:00 `1056→1057(25B body): maxMonsterLevel=3`；图 181「当前最高可挑战：**3级**」「搜索等级 **3/3级**」；10:54:16 `1042→1043(775B)` → 镜头定位 (1304,1337) + 怪详情/攻击（图 182）。
- 实机 B（默认）：10:56:13 `1056→1057: maxMonsterLevel=30`；图 183「**30级**」「30/30级」；图 184 定位同一怪。
- **D8 按监督意见拆分**：D8a 弹窗+无报错 ✅ / D8b 列表真实渲染 ✅ / **D8c 各池预览内容/概率/已有数量与官方同池一致 ⚠️**（600/201/202/203 仍回退 group 1001 的 55 个奖励包；不同池预览相同、与各池抽取不一致；概率详情/已有数量未点开验证）。D14 ✅；G3b 搜索/定位/等级显示 ✅；G3b-kill（默认世界完整击杀）⚠️；D7 ⚠️。
- 测试：新增 `test_batch_get_grid_point_info_1056_returns_1057`、`test_monster_max_level_env_override_official_value`；干净环境 `run-tests.cmd` **108 项全绿**。证据 181–184、`analysis/g3b_evidence.md`。

## 33. Round 62（2026-12-28）：D8c——缺组奖池专属预览 + 抽取一致（自建映射；官方对照仍 ⚠️）
- 背景：D8 拆 D8a ✅/D8b ✅/D8c ⚠️；600/201/202/203 的 f50（1052/1019/1020/1021）在 TotalPool 配置无分组，旧实现全部回退 group 1001 → 各池预览相同。
- 实现：`hero_recruit.py` 新增 `MISSING_GROUP_POOL_IDS`、`ADVANCED_HERO_REWARD_IDS`、`ADVANCED_SKILL_TIERS`、`ADVANCED_POOL_REWARD_WEIGHTS`、`SEASON_SKILL_TIERS`、`_missing_group_reward_ids()`；缺组池预览 = 各池 featured 英雄（600 芈月 / 201 大流士一世 / 202 李舜臣 / 203 亚瑟王）+ AdvancedHeroRecruitPool 10 英雄 + 分档技能（600/201 全档 57、202 51、203 45）。`_draw_pool_specific` 从同一列表抽取（10% featured + 按权重英雄/技能；技能包→2000n 道具），`_ensure_card(allowed=_pool_hero_ids)` 让 5 连保底也落在池内；有分组池保持原配置映射与沙盒抽取。
- 单测：`RecruitPreviewTests` 更新（600=68 首位 2000052；2→[2000006,2000002]；201/202/203=68/62/56 首位 2000019/2000020/2000021）；新增 `RecruitPoolPreviewContentTests`（预览互异/含 featured/技能分层；每池 300 次单抽+5/10 连结果全部映射回预览）→ **110 项全绿**。
- 实机：1337 600(565B)/201(565B)/202(517B)/203(469B)；图 185 600 芈月首位、图 186 显示已有数量（贞德/影武者/凯撒/亨利 拥有1）、图 187 技能 tab；图 188 203 亚瑟王、图 189 201 大流士一世、图 190 202 李舜臣、图 191/192 202/203 技能 tab；无 Lua 报错。
- 如实：官方 1337 与 1019-1021/1052 分组不可得，属**自建映射**（配置真实高级池奖励包+权重），不能称“与官方同池逐项一致”；「概率详情」点击无弹窗（handler 读 `cfg.probabilityDesc`，本地池行无该字段/仅 600 f39 规则文本），数据源待确认 → **D8c 仍 ⚠️**。D14 ✅；G3b 搜索/定位/等级显示 ✅；G3b-kill ⚠️；D7 ⚠️。证据 185–192、`analysis/d8_evidence.md` Round 62。

## 34. Round 63（2026-12-28）：G3b-kill——默认世界完整击杀实机闭环
- 默认配置（不设 `CFDG_HUNT_NEAR_CITY`/`CFDG_MONSTER_MAX_LEVEL`）搜索定位到 9100000001（Lv30/conf211）后：`攻击` → `1326→1327(81B)` → `Menu_MarchFloat` 出征面板（图 194）→ `PopupBox_MarchConfirm` 风险提示（图 195）→ `PopupBox_Common2_h` 舰船提醒（图 196）→「坚持出征」→ **11:19:22 1182** → `HeroHunt WIN conf=211 Lv30 exp=600`（14/18 21→23、16 16→18）→ `1183/1028/994(delete)/1415/552` → `PopupBox_GetItem2` 奖励弹窗（图 197：2020/2021 各 200+500、7003 10+30）→ 确认后怪消失、铜币 +3000（图 198）。
- 存档核验：2020/2021=1300、7003=55；`hunt_state` kills 211:1 / dead 9100000001。全链无 Lua 报错。
- **G3b / G3b-kill ✅**；真实行军/战报仍属 G4/G5 ⚠️；D8c ⚠️（自建映射已达成，官方对照/概率详情待补）；D7 ⚠️。测试 110 项全绿；证据 193–198、`analysis/g3b_evidence.md` Round 63。

## 35. Round 64（2026-12-28）：D7——1379 纯服务端热更 + 赛季条目去重 + 赛季页 5/10 连确认
- **热更（解除客户端表补丁依赖）**：官方 1379 `ActivityConfigureUpdateNtf` 支持内联 `configures[{filename,checksum,content}]`；实测 filename=`HeroRecruitGeneralPool_replace.pbin`（短名）、content=LZ4 block 无长度前缀、checksum=md5(raw) 可写入 story overlay 目录 `files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004/`（55546B/118 行，update finish）。服务端 `server/hotfix/HeroRecruitGeneralPool_replace.pbin` + `game_logic.build_recruit_hotfix_ntf()` 在登录回复附带 1379；**主配置保持原始 115 行（md5 a0971fab…）未手工修改**。清空 overlay、重启登录后自动热更 → 招募页显示 3 条赛季卡包（图 204/205）；无热更时页面回落“周年限定·周瑜”（图 203）。
- **选中态去重**：1288 field5 `SeasonCardInfo` 是 singular；旧实现发 3 次被合并（poolIdList=[201,202,203]）+ field1 201-203 → 4 条；改为 `_on_shelf_season_pool()`（默认问鼎 201/选中池优先）单条 field5 + field1 其余 2 池 → 实机 3 条：问鼎/群雄/割据（图 199），各页 398 帝国币/20 技能点（图 200–202）。
- **5/10 连确认**：客户端脚本对 `HRPT_SeasonCardPackage` 隐藏 `m_BtnLotteryRight`、`m_BtnLottery3` 默认隐藏 → 赛季页仅单抽 398 + 累计 10 抽保底文案；服务端 492 支持 5/10 连（单测）。
- **2644 选池实机仍 ⚠️**：`CFDG_SEASON_PACKAGE_SELECT=1` 下点赛季条目仍直接进抽卡页、无弹窗/无 2644（图 206）；2644→2645 单测通过。
- 测试：更新登录断言（1379）与赛季 1288 断言；`run-tests.cmd` **110 项全绿**。证据 199–206、`analysis/d7_evidence.md`。D7 仍 ⚠️（2644 实机/高级池 5/10 实机）；D8c ⚠️；D14/G3b/G3b-kill ✅。

## 36. Round 65（2026-12-28）：D7——高级招募 5 连实机通过（928 帝国币）+ 2644 选池弹窗已能打开（确定灰显待解）
- **高级招募 5 连实机**：千机绝妙（pool 7）页底部「普通招募 198」/「高级招募 928」（图 211）；点 928 → `PopupBox_CommonDiamondConfirm_UGUI`（“是否消耗 928帝国币 开始招募？”，图 212）→ 确定：服务端 `11:57:18.689 CSHeader type=492 ...` → `RecruitHero pool=7 x5 free=False spentSilver=928 newHeroes=[7,9]` → `S2C 493 (108 bytes)`；客户端 `PopupBox_NewHeroN` → `Menu_HeroLotteryVideo` → 跳过全部 → `PopupBox_HeroLotteryShowReward`「招募结果」：**项楚、花木兰**（5 星，“新”）、获得技能点 50、顶栏 9999071（图 213）。存档 `coins['15']` 999999999→999999071（-928）、`poolTotal['7']=5`、`poolDaily['7']=5`。
- **2644 选池弹窗根因与打开**：此前 env 下仍无 SelectPackage 条目，真因是存档 `hero_recruit.season={selected:true,packageId:10203,poolId:203}`（Round 53 抽取遗留）；`build_package_wait_select/info` 在已选池时返回空。重置 `season={selected:false,packageId:10201,poolId:0,selectPools:[201,202,203]}` 后 1288 变为 391B（field1=19、field3、field5=1、field7=3、field8=3）→ 列表顶部出现 3 条 SelectPackage 条目（带红点，图 207/208）→ 点击「赛季问鼎」→ logcat `Open stack UI, UIName: Menu_HeroesRallyRemake`（图 209）。“定策王姬”弹窗显示奖池预览/奖池推荐 tab、“卡池选择 1/3”、“剩余复刻时间 29天23:58:00”、确定灰显；点确定无反应、无 2644 C2S/2645；back 关闭（图 210）。
- **field7/8 开关**：`_season_package_select_enabled()`：env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag` 存在启用，**默认关**（保持 3 条赛季卡包；开启时 3 条赛季卡 + 3 条 SelectPackage 共 6 条）；flag 每次 1287 实时读取，免重启。
- 测试：**110 项全绿**；证据图 199–213、`analysis/d7_evidence.md` §7。D7 仍 ⚠️（弹窗确定灰显/无 2644；10 连实机未核对）；D8c ⚠️；D14/G3b/G3b-kill ✅。

## 37. Round 66（2026-12-28）：D7——2644→2645 选池实机打通（定策王姬 1/1 确定可用）+ 配置热更 totalSelectCnt=1（自建规则）
- **新内存 dump 定位 `Menu_HeroesRallyRemake`**：弹窗打开时抓 1GB 匿名区（`0x3836c000000-0x383ac000000`）→ 新基址下提取 `@./Module/HeroLottery/UI/Menu_HeroesRallyRemake.lua.bytes` 反汇编（`analysis/dump_proto7.py`；修正 SETFIELD 操作数、长字符串、JMP 目标）。
- **根因**：`InitUIWithParam`：`cfg=GetRecruitPoolPackageConfigByPoolPackageId(data.data)`；`selectIndex` 由 `cfg.defaultSelectPools` 初始化；`RefreshUI`：选项=`cfg.poolInfo`（过滤 `data.netInfo.forbidPoolId`）→ `m_ListBox:AddItem(255, cacheAllPool)`，`m_LabNowNum=已选数`、`m_LabNextNum=cfg.totalSelectCnt`、`m_Btn:SetEnable(已选数 >= totalSelectCnt)`。本地 `RecruitPoolPackageConfig` 10201–10203：`poolInfo=[201]`、`defaultSelectPools=[201]`、`totalSelectCnt=3` → 1<3，确定永远灰显；这就是“卡池选择 1/3、无选项、确定灰”的原因（“必选”标签即默认池）。
- **配置热更（自建规则）**：同一 1379 追加 `RecruitPoolPackageConfig_replace.pbin`（10722B，`analysis/build_rppc_hotfix.py` 仅把 10201–10203 的 `totalSelectCnt` 3→1，其余 11 行逐字节不变）；1379 43272→**49715B**，客户端写 2 个 overlay（`update finish, file length>>>2`）。热更后弹窗 **“卡池选择 1/1” + “确定”高亮**（图 217）。
- **实机 2644→2645（默认配置、无 flag）**：未选池 1288 390B（field1=19、field5=1、field7=3、field8=3）→ 列表 6 条（3 赛季卡 + 3 SelectPackage，图 214）→ 点「赛季割据」→ `Menu_HeroesRallyRemake`（图 215）→ 确定 → `12:13:31.005 CSHeader type=2644 body=7 08da4f1202ca01`（packageId=10202、pools=[202]）→ `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `S2C 2645 (25 bytes)` → 1288 300B → 弹窗关闭、列表刷新 3 条赛季卡包（问鼎/割据/群雄卡包，图 216，割据页“普通招募 1 / 每 5 次普通招募必赠传奇”）；存档 `season={selected:true,packageId:10202,poolId:202}`。
- **默认开启**：`_season_package_select_enabled()` 默认 True（env `CFDG_SEASON_PACKAGE_SELECT=0` 可关；flag 保留调试、已删）；登录 1379 测试增加第二条 configure 校验；干净 `run-tests.cmd` **110 项全绿**。
- 残留：`totalSelectCnt=1` 与“未选池时 6 条列表”为自建规则；高级招募 10 连实机未核对；D8c ⚠️；D14/G3b/G3b-kill ✅。

## 38. Round 67（2026-12-28）：D7 监督纠正 + 重登保持实机 + 10 连按钮脚本级结论
- **旧结论纠正**：`analysis/d7_evidence.md` §5/§6、checklist D7 行 Round 64 句、§AI/§AH 历史记录均标注“Round 64 旧状态，已被 Round 65/66 取代”；当前结论统一为 2644→2645 实机通过。
- **重登保持实机**：`12:15:08 Login_C2S` → `12:16:04 1287` → `1288 (300 bytes)`；`hero_recruit.season={selected:true,packageId:10202,poolId:202}` 保持；图 218/r609 仍为 3 条赛季卡包（割据选中页）。
- **高级招募 10 连（脚本级结论）**：`Menu_HeroLotteryMain_UGUI.InitBtnUI`（mem7 0x3836eeb0d80）instr 12-15 无条件 `m_BtnLottery3:SetVisible(false)`；全脚本 `m_BtnLottery3` 仅 3 处引用（初始字段配置/OnCreate 监听/InitBtnUI 隐藏+GID），无 `SetVisible(true)`；无 `m_BtnLotteryTen`/`BtnTen`/`LotteryTen` 常量 → 客户端无 10 连入口。可见 `m_BtnLotteryLeft`（单抽 198）与 `m_BtnLotteryRight`（HRT_Five，高级招募 928，5 连实机通过）；服务端 492 仍支持 10 连（单测）。
- **选池弹窗可选项**：图 215 显示「必选」标签 + “卡池选择 1/1” + “确定”高亮可点；本地 `poolInfo` 项缺 `bgAtlas/bgSprite_h/bgSprite_v`（2/3/4）与 `textAtlas/textSprite_h/v`（7/8/9），卡片底图/文字不渲染，仅「必选」标签可见；无赛季专用文字 sprite，不伪造 → 记 ⚠️ 残留。
- 结论：D7 保持 ⚠️（2644→2645→落盘→重登保持已通；自建规则与候选卡片美术待官方对照）；D8c ⚠️ 未变；测试 110 项全绿。

## 39. Round 68（2026-12-28）：G4 真实行军第一步——服务端计时行军→到达结算（112 项测试全绿）
- **改动**：`hero_hunt` 新增 pending march（`marches` 存 hunt_state；`march_cost_time` 与 1327 `costTime` 共用；`start_attack_march`/`advance_due_marches`）；`HuntStore.get` 恢复 `marches`；`game_logic` 1182 活怪改为 `start_attack_march` → 回 `1183 resultList{marchId,teamId,ret}`，不再立即推奖励；`game.py` `_tick_loop` 1s 唤醒条件加 `pending_march_count`，`_tick_once` 到达时推 1028/994/1415+552。
- **单测 112 项全绿**：1182 测试改为两阶段（仅 1183 → 早到不结算 → 到达结算）；新增 `TimedMarchTests` 2 项（持久化/新 Store 恢复/早到不结算/到期结算清空+杀怪+升级；1327 cost==march cost + `CFDG_HUNT_MARCH_SECONDS` 覆盖）。
- **实机**：`12:22:30 1326→1327`（行军时间 00:00:12，图 219）→ 出征/强行出征/舰船提醒（图 220/221）→ `12:23:17.609 1182` → `HeroMarch START march=9700773946101 target=9100000001 conf=211 cost=12s` → `S2C 1183 (35 bytes) march-started(in 12s)` → 行军中 r618/r619 怪物仍在、无可见行军实体/路线（图 222/223）→ `12:23:30.432 tick: march arrived won=True exp=600 items=2020:500/2021:500/7003:30 copper=3000` → `12:23:33 Open PopupBox_GetItem2` 奖励（图 224）→ 确认后怪物消失、铜币 21.9万→22.2万（图 225）；存档 heroes 25/25/20、items 2020=2000/2021=2000/7003=95、hunt_state kills{211:1}/dead/marches[]。
- **结论**：G4 ❌→⚠️（服务端计时与到达结算已实机；客户端行军实体/路线/动画、撤回 533/回城、982 其它 action 未做）；G3b/G3b-kill 复验 ✅；G5 ⚠️、D7 ⚠️、D8c ⚠️ 未变。证据图 219–225、`analysis/g4_evidence.md`。

## 40. Round 69（2026-12-28）：D11a 英雄经验自动升级实机（✅；D11b 材料升级仅单测 ⚠️，Round 71 拆分纠正）+ D12 技能升级弹窗定位（仍 ⚠️）
- **D11 实机 before/after**：连续计时打野 +600 exp/次；英雄面板对照：曹操/孙武 **25→27 级**、腓力四世 **20→22 级**；曹操 领兵 10000→**10800**、武力 185→**195**、守备 203.5→**214.5**、谋略 166.5→**175.5**、摧城 92.5→**97.5**（图 226/227）；存档 heroes 14:(27,0)/18:(27,0)/16:(22,0)、items 2020/2021=2700、7003=135、coins['2']=225805。→ D11a ✅（经验满自动升级；面板无手动升级按钮）；D11b ⚠️（`248/6007` 材料升级、`AddHeroExp 2897` 仅单测/无客户端入口实机；Round 71 拆分纠正）。
- **D12 进展**：英雄面板点技能“对酒当歌”打开 `PopupBox_HeroSkillLevelUp`（图 228：技能详情 怒气消耗 400.0、谋略加成 630.00%，技能位/锁/箭头），页面未见“升级”按钮；滑动/点箭头无 1024/1025 C2S → 升级入口仍待定位（需弹窗打开时新内存 dump）。
- 运维注：手动清 `hunt_state.json` 后需触发 `UpdatePlayerView`（拖动地图/重进世界）或重启客户端，服务器才会重推 994 full + 1415 让怪物重新渲染（12:26:49 实测）。
- 测试 112 项保持全绿（本轮无代码改动）；D7 ⚠️、G4 ⚠️、G5 ⚠️、D8c ⚠️ 未变；证据图 226–228、`analysis/d11_evidence.md`。

## 41. Round 70（2026-12-28）：G4 客户端可见行军部队实体·第一版（WET_Army；G4 仍 ⚠️）+ G3b-kill 行纠正
- **G3b-kill 行纠正**：G3b-kill 证据列改为“Round 63 旧即时结算（划除保留历史）+ Round 68 起现行计时行军：1182 仅回 1183，到达 tick 才结算并推 1028/994/1415/552，复验图 219–225；Round 69 再次复验图 226/227”。
- **WET_Army 实体**：`world.build_march_world_entity` 构造 `WET_Army(4)` 部队实体（entityId=marchId、owner、army 组件 4：moveAttr 起止点/路径/startTick/endTick + combatAttr(5){combatState=0} + armyState=MS_Moving(1) + presetTeamId + posAttr；position 206）；1182 后追加 `994 full=54+march`、`1415 54+march`；到达 tick 追加 `994 deleteInfo[marchId]`；`CFDG_MARCH_ENTITY=0` 关闭。单测 112 项全绿（1182 测试更新为 `[1183,994,1415]` + WET_Army 断言）。
- **实机**：12:35:32 / 12:38:18 两次打野，行军中世界地图出现 **部队 BattleHead**（头像 + “备军” + “前往驾乘中”，图 229–231/r645、r646、r651）；到达 12:38:30 tick 结算 → 12:38:33 奖励弹窗（图 232/r652）→ 确认后部队标记与怪物都消失、铜币 +3000（图 233/r653）。
- **残留（G4 ⚠️）**：`OutsideNormalArmyEntity.lua:1419 combatAttr nil` Lua 报错（补 army.combatAttr 后仍报，需新 dump 定位）；铭牌占位（简玩家名称七个字/100K/x2）；部队停在目标点无路线/移动插值；撤回 533/回城、982 其它 action 未做。G5/D7/D8c 未变。

## 42. Round 71（2026-12-28）：D11 拆分为 D11a ✅/D11b ⚠️ + G4 mem8 定位 combatAttr 来源（ECT_Common_BaseCombat=201）并修复（Lua 报错消除；可见性待查）
- **D11 口径纠正**：按监督意见拆分为 **D11a 英雄经验自动升级 ✅**（打野 +600 exp → 曹操/孙武 25→27、腓力四世 20→22，领兵/四维变化，图 226/227）与 **D11b 材料/经验道具手动升级（HeroLevelUp 248/6007→249/6008、AddHeroExp 2897→2898）⚠️**（仅后台+单测；本地无经验道具、面板无手动入口，无实机证据，不以单测冒充实机）；清单/证据/README/更新记录同步。
- **mem8**：`CFDG_HUNT_MARCH_SECONDS=120` 下 12:42:38 行军（march=9700773957291，cost=120s）期间抓取 1GB 匿名区 `0x4885c000000-0x4889c000000` → `analysis/mem8/arena.bin`（不提交）；`analysis/dump_proto8.py`。
- **根因**：`OutsideNormalArmyEntity.OnRefresh_combatState`（0x48867dff500）`combatAttr=StaticCombatArmy(GetCombatDataWrap(mapEntityData)).combatAttr`；`OutsideArmyDataBase.RefreshByEntityAttr` 按 `EntityComponentType` 取组件 → `combatAttr` 来自 `ECT_Common_BaseCombat=201`（proto_CombatAttr），并非 army(4) 内字段。
- **修正**：WET_Army 实体 compat 增 `201 baseCombat{combatState=0}`、`205 troop`（真实主将 14/等级/士兵 101001003×1500）、`207 move`。实机 12:46:16.912 1182 → `HeroMarch START march=9700773939121 cost=12s` → `12:46:29.027 tick arrived won=True exp=600 copper=3000` → `12:46:32.246 PopupBox_GetItem2` 奖励（图 235/r671）；**`combatAttr nil` 与 BattleHead 相关 Lua 报错全部消除**（仅剩无关既有 `COCRaidMgr.lua:224`）。
- **残留（G4 ⚠️）**：行军中 r670 未见部队头像/路线（R70 可见时有报错；图 234）→ BattleHead 可见性/位置条件待对照定位；铭牌真实数据、路线/移动插值、撤回 533/回城、982 其它 action 未完成。G5/D7/D8c 未变；测试 112 项全绿。

## 43. Round 72（2026-12-28）：G4 对照实验——保留 201 baseCombat+205 troop、去 207 move → BattleHead 可见（真实玩家名“本地领主”）+ Lua 报错消除（G4 仍 ⚠️）
- 实验：WET_Army 实体 compat = `4 army` + `201 baseCombat{combatState=0}` + `205 troop`（真实主将 14/等级、士兵 101001003×1500）+ `206 position`，去掉 `207 move`；112 项单测全绿。
- 实机（12:49 重启客户端，默认 12s）：`12:50:26.339 1182` → `HeroMarch START march=9700773933391 target=9100000001 conf=211 cost=12s` → `ENTITY push WET_Army MS_Moving`；行军中 **r681（约 +3s，图 236）世界地图出现部队 BattleHead + 真实玩家名“本地领主”**，`combatAttr nil` 与 BattleHead Lua 报错全部消失；**r682（约 +8s，图 237）头像不再显示**（可见性短暂）。到达 `12:50:39.339 tick arrived won=True exp=600 copper=3000` → `12:50:42.612` 奖励弹窗 → 确认后 r684（图 238）怪物+部队消失；存档 heroes 30/30/30、coins['2']=237805。
- 残留（G4 ⚠️）：头像可见性不持久（r681 可见 → r682 不可见）；无路线描边/移动插值/“前往驾乘中”行军文案；撤回 533/回城、982 其它 action 未做。G5/D7/D8c 未变。

## 44. Round 73（2026-12-28）：F3/G5 战报详情“详情对比”真实 UI 打通（846→847+1471；F3 ❌→⚠️）
- **客户端研究**：`MailDataCenter.GetBattleDetailReport` → `RequestGetBattleReport` 发 846 `{key:zoneId=1,subReportId=1}`（`_OnBattleReportDetailNtf` 处理 1471，`m_BattleDetailInfo.leftSide/rightSide` 来自 `subReport`；`hasMore` 续拉）；新消息 2782/2783 由 `m_UseNewDetailMsg` 控制。
- **服务端**：`player_data.build_battle_report_detail`（847/2783：key+totalPartNum=1+双方 `PlayerBattleReportStatistic`；1471：`subReport{leftSide/rightSide}`，`BattleReportTeamPerformance{soldierResults, heroInfo{mainHero,heros,damages}, profiles, uid, battleTimeMs}`，**两端显式 heroInfo** 否则 `Pan_MailBattleAssemblyDetail_P1.lua:163` 报错停留占位）；`game_logic` 处理 846/2782 → 回 847/2783 + 推 1471。数据取自战报邮件 1002 模拟战斗（1500 vs 1600；英雄 14/18/16 均 30 级；每英雄伤害为沙盒自建分配）。
- **实机**：12:55:13 点“详情对比” → `846 body=8 0a06180108012000`（旧回 generic-empty → `reply error` 无 UI）；修复后 12:58:18 首次打开 `PopupBox_MailBattleAssemblyDetail`（heroInfo nil 报错、模板占位）→ 13:02:18 两端 heroInfo 后 `847(84B)+1471(357B)`，UI 正常：图 239/r703 英雄配置（孙武 30/孙武 30/曹操 30，敌方“无英雄”）、图 240/r704 数据统计（总伤 30000×3、普攻 22000、真实 0、武力 8000、谋略 2000、治疗 0、沉默 0），战斗时长 00:00:42；无 heroInfo Lua 报错。
- **测试**：新增 `test_battle_report_detail.py` 2 项 → **114 项全绿**（原 112 + 2）。
- **残留**：`reply ‘RequestGetBattleReport’ error! (curIndex 0/total 1)` 日志仍出现（UI 已打开，待查 totalPartNum/errorCode 口径）；技能详情/部队加成页签未验收；伤害为自建分配非真实回放；MVP/兵力曲线/多子报告/观战未做；G5 仍 ⚠️；F3 ⚠️。

## 45. Round 74（2026-12-28）：G4 行军中 BattleHead 持续可见 + 白色行军路线（CS_Fighting+enemyEntityId；G4 仍 ⚠️）
- **时序复核**：设备时间打点截图确认 combatState=0 时名牌仅数秒：`13:06:28.198 HeroMarch START march=9700773951981 cost=12s`，r710（+3.1s）可见 → r712（+8.1s，仍在行军中）已消失（`ArmyUIState.Name` 名牌自动隐藏）；监督“+8s 消失”判断成立。
- **修正**：`world.build_march_world_entity` 的 `4 army.combatAttr(5)` / `201 baseCombat` 改为 `proto_CombatAttr{6:CS_Fighting(1), 7:enemyEntityId=target, 10:firstEnemyEntityId=target}`（无 207 move）；客户端 Fighting → `CanShowBatttleHead`→`ArmyUIState.Battle`，不再按名牌计时隐藏。
- **实机**：Run A `13:09:32.374 1182` → `HeroMarch START march=9700773893741 cost=12s` → `13:09:44.653 tick arrived won=True exp=600 copper=3000` → `13:09:47.913 PopupBox_GetItem2`；**r720（+9.1s）/r721（+10.1s）** 与 Run B `13:12:08.146 1182` → `march=9700773951471` → `13:12:20.938 tick arrived` → `13:12:24.214 PopupBox_GetItem2` 的 **r731（+11.2s）** 均显示 BattleHead（头像+血条 1500+“本地领主”）+ **白色行军路线**（城方向连到部队）；到达 tick 后 r723 头像/路线消失、部队到达目标点；无 combatAttr/BattleHead Lua 报错。
- **残留（G4 ⚠️）**：头部固定目标点无位置插值移动；路线为白色直线（未用 marchPathPoint/未见随移动更新）；无“前往驾乘中”文案；早期 +1~+8s 未逐秒取证；撤回 533/回城、982 其它 action 未做。
- 测试 114 项全绿；证据图 241–244、`analysis/g4_evidence.md` §9。

## 46. Round 75（2026-12-28）：F3/G5 战报详情修复——英雄重复/缺失（孙武/曹操/腓力四世）+ reply error 清除 + 四页签验收

- **英雄修复**：`player_data._battle_side_performance` 的 `heroInfo` 由 `mainHero=entries[0]` + `heros=全部 entries` 改为 `heros=entries[1:]`（不含 mainHero；客户端按 mainHero+heros 前两项渲染 3 格）。实机 13:16 点“详情对比”→ `846` → 先 `1471(323B)` 后 `847(84B)`；英雄配置显示 **孙武 30 / 曹操 30 / 腓力四世 30**、敌方无英雄×3；数据统计出手顺位 **孙武/曹操/腓力四世**，总伤 30000×3、普攻 22000、真实 0、武力 8000、谋略 2000、治疗 0、沉默 0。
- **reply error 清除**：反汇编 `MailDataCenter.RequestGetBattleReport` 确认 847 回调校验 `m_CurIndexPackage == totalPartNum`，而 `_OnBattleReportDetailNtf` 收到 1471 才把 `m_CurIndexPackage` 0→1。`game_logic` 改为先推 `1471` 再回 `847/2783`；实机 logcat 仅 `GetBattleDetailReport index>>>0` → `_OnBattleReportDetailNtf>>>false` → 打开 `PopupBox_MailBattleAssemblyDetail`，**无 `reply ‘RequestGetBattleReport’ error!`**。
- **页签验收**：技能详情（列头 孙武/曹操/腓力四世 vs 无英雄×3，技能行为空）、部队加成（“队伍加成/兵种”行与蓝红条，兵种名/数值空）可切换；图 245–248。
- **单测**：`test_battle_report_detail.py` 更新（顺序 [1471,847]/[1471,2783]；mainHero=14、heros=[18,16]、伤害数组 3 项、敌方空 heroInfo）；**114 项全绿**。
- **残留（F3/G5 仍 ⚠️）**：技能详情无技能明细（skillInfos/技能统计未下发）、部队加成无兵种名/数值（buffers 未下发）；每英雄伤害仍为相同自建分配（非真实回合回放）；MVP/兵力曲线/多子报告/`GetBattleReportV2(1225)`/观战未做。

## 47. Round 76（2026-12-28）：G4 207 ECT_Common_Move 插值实验（默认回退）+ 行军注册 marchInfo(48)/armies(4)（点选仍 Cant find army）

- **207 实验**：`world.build_march_world_entity` 新增可选 `207 ECT_Common_Move`（完整 `pathPoint.coordPath{zoneId,xArray=[sx,dx],yArray=[sy,dy]}` + `moveTickOffset=[0,dur]`、`targetInfo`）；默认 `CFDG_MARCH_MOVE_COMPONENT=0` 回退 R74。实机 13:23（12s）与 13:26（`CFDG_MARCH_END_PAD_MS=3600000` 对照）：出现 **3D 兵模型+白色选中环+蓝色“3”徽标+橙色目标标记**，但 **BattleHead 隐藏、无白色路线、位置在 +7.4s~到达后不变（无插值）** → 207 保留可选；默认 R74 模式 13:33（r770，图 252）BattleHead+白色路线仍正常。
- **点选部队**：客户端报 `Cant find army, entityId: <marchId>`（13:44:05.796/13:48:42.512/13:55:13.129）。mem8 `ArmyDataUtil.GetArmiesData` 读 `sceneUserAttr.armies:Get()`、`OutsideNormalArmyEntity.OnArmySelect`（0x48868623100）调用 `UtilArmyEntity.IsMyselfArmyById`/`StaticGetArmyPos`；`Cant find army` 不在 Lua 堆（疑 native）。已补 `userAttr.marchInfo(48)`（`march_is_cleared`+`proto_March{id,generals,soldiers,active,category=0,action=22}`）与 `sceneUserAttr.armies(4)`（`armies_is_cleared`+`SelfArmyAttr{id,armyAttr,actionType=2}`），1182 回复 [1183,552,994,1415]（552 6740/6788B），到达后清空；**实机点选仍报错** → 撤回/回城 UI 仍不可达。
- **撤回/回城**：RecallMarch 272/279、ReturnMarch 533/534 **未实现**（schema 在 apk_net_pb 缺失，mem8 仅 ReqResFunc 表项）。
- **取证**：新增 mem9（1GB Lua 堆，base 0x3de86000000，120s 行军中点选后抓取）与客户端 Lua tba 全量 175 文件（`analysis/lua_tba/`，本地、不入库）。
- **测试**：`test_protocol` 1182 用例更新（[1183,552,994,1415] + marchInfo/armies 断言 + 到达后清空），**114 项全绿**；G4 保持 ⚠️；图 249–252。

## 48. Round 77（2026-12-28）：G4 tick 域修正（ms//20）+ 207 默认 → 部队沿绿色路线真实移动/BattleHead 随行；撤回 1182 EA_Return 处理（单测）

- **根因**：客户端 `gameTick = serverUTCTsInMs / 20`（TimeMgr；官方 552_013 `statusStartTick=89867686836`、`defalutMsPerTick=20`；官方怪物 `startTick≈89918910560`）；此前服务端把 epoch ms(~1.79e12) 写入 `moveAttr.startTick/endTick` → `gameTick(≈8.99e10) << endTick`，永远“移动中”、插值进度负、位置固定；R76 的 207 隐藏 BattleHead/不移动与 endTick 外扩无效均因此。
- **修正**：`world.build_march_world_entity` 的 `startTick=startedAt//20`、`endTick=arriveAt//20`、`moveTickOffset=[0,end-start]`（tick）；`cur` 窗口 `[now_tick-50, now_tick]`；**207 `ECT_Common_Move` 默认启用**（`CFDG_MARCH_MOVE_COMPONENT=0` 回退）；994 逐秒位置推送默认关闭（`CFDG_MARCH_POSITION_UPDATES=1` 开启）。
- **实机 Run A（14:09；207 开）**：`march=9700773876351 cost=12s`：r820（+4.7s，图 253）部队+BattleHead“本地领主”/1500 在右 + **绿色虚线行军路线**到目标 → r823（+8.5s，图 254）→ r825（+10.6s，图 255）→ r827（到达，图 256）与目标重合、路线消失；`14:09:13.098` 到达结算 exp=600/copper=3000。**Run B 默认（14:11，`march=9700773949531`）** r830（+4.5s，图 257）→ r834（+9.0s，图 258）→ r838（到达）复现；行军中右上角出现头盔+“!”图标（新）。
- **撤回/回城（仅单测）**：`hero_hunt.cancel_marches` + 1182 `EA_Return(7)/EA_Retreat(5)` → `1183[resultList]`+`994 deleteInfo`+`1415`+`552`（marchInfo/armies 清空），不结算/不杀怪/不发奖励；无匹配 pending → `1183 ret=0 noop`；`test_change_entity_action_1182_recall_cancels_march`。实机两次点选移动部队未命中 → 无请求/无 UI；**撤回/回城 UI 与回城动画未实机验收**。
- **测试**：115→**116 项全绿**（新增撤回/回城单测 + Round 77 位置插值/tick 域断言）；G4 保持 ⚠️；图 253–258、`analysis/g4_evidence.md` §11。

## 49. Round 78（2026-12-28）：G4 行军中点选移动部队实机成功（选中环/主将头像/行军倒计时）+ `Cant find army` 语义 + NFUE_TroopsRecall(140) 解锁实验

- **实机选中**：12s 行军 `march=9700773915561`（start 14:22:44.558）：设备时钟等到 +6.0s 点 (1485,390) → **r860（图 259，+8.0s）**：绿色选中环、BattleHead 主将头像（绿框）、**倒计时 `00:00:04`**、1500/本地领主、“行军规划”按钮、顶部 i/聊天/头盔；**r861（图 260，+9.0s）** 倒计时 `00:00:03`；60s 行军 `march=9700773885531` +36.9s → **r873（图 261）** 倒计时 `00:00:23`；logcat 无 `Cant find army`/Lua 报错。
- **`Cant find army` 语义**：14:23:26.628 对已在 14:22:56.988 到达删除的 march 出现 → 点击已删除/位置不符的部队位置时触发；按当前位置点选正常。
- **NFUE_TroopsRecall(140)**：`Float_ArmyOptionBtn` 的 `ArmyReturn` 入口受 `IsUnlock(NFUE_TroopsRecall)` 门控；已加入 `WORLD_FEATURE_UNLOCK_IDS`（`player_data._feature_unlock`，断言 (140,1)）。但选中态仍只有“行军规划”（`NFUE_MarchPathPlanning=800` 未解锁也显示），回城/撤回按钮未出现；实机未发出 1182 `EA_Return(7)` → 撤回/回城仍**仅单测**；入口候选：多选 HUD `m_BtnRecall`、更多菜单、顶部头盔面板。
- **测试**：116 项全绿；G4 仍 ⚠️；图 259–261、`analysis/g4_evidence.md` §12。

## 50. Round 79（2026-12-28）：F3 技能详情真实技能明细实机（6 个真实技能，自建伤害逐项标注）；G4 回城/撤回入口探索（“i”=取消选中）

- **F3 技能详情**：`HeroForBattle.skillInfos(5)` 写入真实已学技能（孙武 200016/200063、曹操 200065/200008、腓力四世 200064/200060）；`HeroStatistic4Report.skills(1)` 每技能 `HeroSkillStatistic4Report{skillId,triggerCnt,controlCnt,damage}`。**自建标注**：技能 ID/等级/发动次数/增益文本来自真实技能与配置，**每技能伤害为自建分配**（总伤 30000：首技能 40%=12000、其余 60%=18000），数据统计的 30000/22000/8000/2000 仍为沙盒自建（非真实回合回放）。
- **实机 14:36:08**：`846` → 先 `1471(465B)` 后 `847(84B)` → 技能详情（图 262/r891）：孙武 军神赠礼（发动2/技能概率↑/谋略伤害↑）、灵光乍现（发动1/跳过准备）；曹操 避芒击惰（发动2/武力免伤/伤害提升）、毁灭的预示（发动1/伤害数 18000）；腓力四世 胜利的代价（发动2/主动概率↑）、炼天之火（发动1/伤害数 18000）；其余“未学习”；无 Lua 报错。**部队加成仍空**（图 263/r892：“队伍加成/兵种”+蓝红条，无兵种名/数值，`buffers` 未下发）。
- **G4 回城/撤回入口探索**：60s 行军 `march=9700773929161` +35.1s 选中（图 264/r880，倒计时 `00:00:23`）；点顶部“i”(1282,191) → **取消选中**（无面板/无请求）；`NFUE_TroopsRecall=140` 已解锁仍未见回城/撤回按钮（`funcTypeWithdrawFloatOption` 在敌方/relation 分支）；撤回/回城仍**仅单测**。
- **测试**：116 项全绿；F3/G4/G5 仍 ⚠️；图 262–264；`analysis/f3_battle_report_evidence.md` §7、`analysis/g4_evidence.md` §13。

## 51. Round 80（2026-12-28）：G4 回城/撤回入口静态核查（WorldBtnConfig 召回行 / 自队 funType 集 / 头盔图标实机无效）+ EA_Retreat(5) 单测补齐

- **WorldBtnConfig**：含 16 行 `icon_zhaohui`/`icon_recall` 配置（id 8 TE_12220002 funType 775、id 10/130/280 TE_12220032 731、id 62/82 400、id 100 725、id 112-115 721-724、id 131 999、id 275 “全部回城” funType 3、id 206 “快速召回” icon_recall funType 831）；`ArmyReturn` 仅 KeyBoardConfig/快捷键（`InitBtnList` keyBoardItem），非按钮文案。
- **自队按钮构建函数**（Float_ArmyOptionBtn 0x48867108680）funType 集不含 `funcTypeWithdrawFloatOption`（仅 relation/敌方分支 0x48867108380）；`IsUnlock(NFUE_TroopsRecall)` 门控 Callback 类入 btnList（前置 A=4/A=8）；`NFUE_MarchPathPlanning=800` 未解锁也显示 → IsUnlock 对缺省 ID 疑默认放行，140 不充分。
- **实机**：60s 行军 `march=9700773964521`（start 14:40:39.454）+12.5s 点右上头盔+“!”图标 (1772,264) → r900（图 265）无选中/无面板/无请求；此时部队在右边缘头部被裁。头盔图标非召回入口。
- **单测**：`test_change_entity_action_1182_recall_cancels_march` 增 `EA_Retreat(5)` 分支（再次出征→actionType=5→[1183,994,1415,552]、pending 清空、怪物未死）；**116 项全绿**。
- **KeyBoardConfig 快捷键（新发现）**：行19 “选中部队返回主城”=**F**（`KB_SelectArmyGoHome`→**ArmyReturn**）、行20 “多选所有部队”=**F2**（`ArmyMultiSelect`）；实机 14:44 60s 行军 `march=9700773938301` 选中（倒计时 00:00:21）后 `adb input keyevent 34`(F) → r910（图 266）选中保持、无请求（Android/当前设置下快捷键未生效；`IsOpenKeyBoardInput`/PC 模式待查）。
- **残留（G4 仍 ⚠️）**：回城/撤回实机入口未通（候选：开启 PC 快捷键/PC 模式后按 F 或 F2 多选 → `Hud_Common_Army.m_BtnRecall`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城” id275/“快速召回” id206 前端绑定）；实机未发 1182 `EA_Return(7)`；撤回/回城仍**仅单测**；图 265–266、`analysis/g4_evidence.md` §14。

## 52. Round 81（2026-12-28）：G4 键盘快捷键接收诊断（KEYCODE_M 不开邮件 → 模拟器快捷键未启用，F/F2 回城路线不可用）

- **诊断**：14:46:20 关闭奖励弹窗后发 `adb shell input keyevent 41`（M=邮件快捷键）→ r922（图 267）仍世界地图（确认键二次点击误选金矿）、logcat 无 Menu_MailList、服务端无邮件请求 → adb 按键未送达客户端快捷键处理。
- **源码**：`GameKeyBoardMgr.InputKeyboardHanlder`（0x4885dc8ed00）首行 `if not IsOpenKeyBoardInput() then return end`；`OnInit` 仅 `IsOpenKeyBoardInput()` 为真才调度 OnUpdate；`GameKeyBoardUtil` 含 `SysUtil.IsEmulatorDevice`/`isCastrateRightArmyFun` 模拟器门控、`GM_DebugOpenKeyBoard`。→ R80 的 F 键（keyevent 34）负结果一致：**F=选中部队返回主城(ArmyReturn)/F2=多选所有部队** 快捷键路线在 Android 模拟器不可用。
- **G4 回城/撤回入口仍未通**：候选仅剩多选 HUD `Hud_Common_Army.m_BtnRecall`/`TogMulSelect`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城”(id275)/“快速召回”(id206) 前端绑定、PC 模式/`GM_DebugOpenKeyBoard` 开启快捷键；撤回/回城仍**仅单测**（含 EA_Retreat(5)）；实机未发 1182 `EA_Return/EA_Retreat`。
- **测试**：116 项全绿；G4 ⚠️；图 267、`analysis/g4_evidence.md` §15。

## 53. Round 82（2026-12-28）：F3 “部队加成”数据源定位（mem10）+ G4 `Hud_Common_Army` 多选/召回 HUD 核查 + 新发现 204 任务领奖弹窗

- **mem10**：`详情对比` 弹窗/部队加成页打开时抓 1GB Lua 堆（base `0x5613e000000`，源 1482，新增 `Pan_MailBattleAssemblyDetail_P1/P4`、`PopupBox_MailBattleAssemblyDetail` 等 16 脚本；本地不提交，`analysis/dump_proto10.py`）。
- **部队加成数据源**：`Pan_MailBattleAssemblyDetail_P4`：`_ParseHeroProperty`(0x56146868800) 读各英雄 `HeroForBattleReport.property(4)`（HeroPropertyForBattle{type(HeroAttrType),value}）；`_ParseDataTemplate` 读 `buffInfo(5)`/`armsBuffInfo(6)`（HeroBufferCollectInfo{type,value,modules}）；`buffers` → `BattleReportTeamPerformance.buffers(6)`（BattleReportSoldierTypeBuffer，疑“兵种”行）；BattleReportBuffType：PhysicalAttack=1/MagicalAttack=2/PhysicalDefend=3/MagicalDefend=4/Hp=5。服务端目前未下发这些字段 → 部队加成仍空（图 263）。
- **G4**：`Hud_Common_Army` 为多选/操控 HUD（`m_TogSelect`/TogMulSelect、`m_BtnRecall`/OnClickBtnRecall、`m_BtnDeFensive`、`m_TogBlockEnemy`；监听 `ArmyMultiSelect` 快捷键与 EnterControlMode）；`m_BtnRecall` 可见性(0x48868ca2480) 在 Outside 且非奇迹/阵营战时 SetVisible(true)；`OnClickBtnRecall` 不在 mem8/mem10；右侧 `HudCommon_RightPanelArmyList`/`HudCommon_OutsideRightPanel`('armyList') 为部队列表面板；实机选中单队仍无多选/召回 HUD，入口未定位；撤回/回城仍**仅单测**。
- **新缺口**：误触任务星标 `204 GetTaskReward` → 客户端弹 `protoId: 204 errorCode: 1`（r930 图 268）。（**Round 84 更正**：204/205 handler 原本已存在，根因是旧档 `task_status=3` 且 `task_reward_status=0` 被误拒 `TASK_NOT_CLAIMABLE`；Round 84 已修并实机通过，见 §55。）
- **测试**：116 项全绿；F3/G4/G5 仍 ⚠️；[f3_battle_report_evidence.md](</D:/Codes/重返帝国测试服/analysis/f3_battle_report_evidence.md>) §8、[g4_evidence.md](</D:/Codes/重返帝国测试服/analysis/g4_evidence.md>) §16；图 268。

## 54. Round 83（2026-12-28）：F3 “部队加成”页签实机显示兵种名 + 五项加成（buffers(6)；自建百分比数值逐项标注）

- **实现**：`player_data._battle_side_performance` 新增 `buffers` → `BattleReportTeamPerformance.buffers(6)`：`BattleReportSoldierTypeBuffer{type(SoldierType), buffers:[{type(BattleReportBuffType), double value}]}`；我方剑士(101) 五项 BRBT（0.05/0.02/0.03/0.02/0.05），敌方枪兵(102)（0.02/0.01/0.02/0.01/0.03）。BRBT：1 武力攻击/2 谋略攻击/3 武力防御/4 谋略防御/5 生命。
- **实机 14:55:26**：`846` → 先 `1471(604B)` 后 `847` → `PopupBox_MailBattleAssemblyDetail`；**图 269/r942「部队加成」**：兵种 **剑士 vs 枪兵**；**武力攻击加成 +5.0%/+2.0%、谋略攻击加成 +2.0%/+1.0%、武力防御加成 +3.0%/+2.0%、谋略防御加成 +2.0%/+1.0%、生命加成 +5.0%/+3.0%**；无 Lua 报错；数据统计/技能详情无回归。
- **百分比格式**：客户端显示 `value*100`%（首轮 5.0→+500.0%，r940 图 270；改小数后正确）。
- **自建标注**：兵种名来自真实 SoldierType（101 剑士/102 枪兵）；五项数值为自建百分比（非官方战斗回放、非英雄真实属性加成），仅“队伍加成”组有数据；英雄/技能/装备加成组（`property/buffInfo/armsBuffInfo`、weapon）未下发；展开箭头未点验。
- **测试**：116 项全绿（`test_battle_report_detail.py` buffers 断言更新）；F3/G5 仍 ⚠️；`analysis/f3_battle_report_evidence.md` §9；图 269–270。

## 55. Round 84（2026-12-28）：204/205 任务领奖修复实机通过（旧档 rewardStatus=0 误拒 → 可领；205 rewarded + 552；奖励入账/存档/重登/防重复）

- **根因（并更正 Round 82 表述）**：204/205 handler 原本已存在，但要求 `task_status==3 and task_reward_status==1`；实机误触任务星标 `204 body=4 08badb06`（`{1:taskId=110010}`）→ `GetTaskReward rejected task=110010 status=3 reward=0` → 205 `TASK_NOT_CLAIMABLE` errorCode=1 → `protoId: 204 errorCode: 1`（图 268）。旧档 `task_status={'110010':3}` 而 `task_reward_status={'110010':0}` → 客户端显示可领、服务端误拒。
- **修复**：
  - `player_data.Player.__post_init__`：章节任务 status=3 且 reward∉{1,2} → 置 1（旧档迁移为可领）；`_task_info` 同样归一 reward_status。
  - `game_logic` 204：受理 `status==3` 且 `reward∈{0,1}`；未完成/已领（reward=2）拒绝（205 errorCode=1 `TASK_NOT_CLAIMABLE`）→ 防重复。发奖入账：资源 1..4 加至上限、银币（15）+1000、钻石（1）+20；`reward_status[key]=2`；主线领奖推进下一章（`chapter_id+1`、新章 `chapter_tasks`、`main_task_id=tasks[0]`、首任务 status=3/reward=1；**旧章记录保留合并**）。
  - 205 body：`{1:taskId, 2:ItemArray{1:ItemInfo{1:101..104, 2:5000}×4, 2:time}}`；回复 `[205(rewarded), 552 RootAttrNtf]`；存档保存。
- **实机 15:01:28**：点序章宝箱 (261,469) → `204 seq=57` → `GetTaskReward task=110010 granted {'resources':{'1':5000,'2':5000,'3':5000,'4':5000},'coins':{'15':1000,'1':20}}` → `task chain advanced to chapter 2 (main task 210010)` → `205 (55B) note=rewarded` + `552 (6785B)`；客户端 `PopupBox_GetItem2`“恭喜获得”木材/肉/石料/金矿各 **5000**（图 272/r952）；**无 `protoId: 204 errorCode: 1`、无 Lua 报错**。
- **存档**：`chapter_id=2, main_task_id=210010, last_complete_main_task_id=110010`；`task_reward_status={'110010':2,'111000':0,'112000':0,'210010':1,'211000':0,'212000':0,'213000':0}`；资源 1..4 1387006→1392137 等（+5000 领奖 + 产出 131）；钻石 999999999→1000000019（+20）、银币 999999999→1000000999（+1000）。
- **客户端反馈/推进**：确认后（15:01:37 `Close stack UI`）左侧面板推进为“第1章 重整旗鼓 (1/1)”（图 273/r953），顶栏余额更新。
- **防重复**：reward['110010']=2、旧章宝箱消失；单测再次 204 → 仅 205 errorCode=1 `TASK_NOT_CLAIMABLE`，资源/货币不变。
- **重登保持**：15:01:59 force-stop → 15:02:55 r954 登录成功，面板“第1章 重整旗鼓”、余额 1000000019/1000000999、存档一致；15:02 后无 204/205 请求（图 274/r954）。
- **测试**：新增 `test_get_task_reward_204_claim_duplicate_and_persist` → **117 项全绿**；`analysis/task_reward_evidence.md`；图 271–274。
- **残留**：H1 仍 ⚠️（真实条件链未做）；第 2 章面板显示章节奖励预览而非“点击领取奖励”宝箱，其领取入口/显示待复核；205 itemArray 只含资源道具 101–104（银币/钻石走 552 余额）；H2/H3 未做。

## 56. Round 85（2026-12-28）：D12 进展——技能管理界面 refreshTime nil 修复（1743→1744）实机打开；升级弹窗反汇编定位；G4 回城/撤回入口边界声明

- **新发现并修复（1743→1744）**：主城底栏“技能”打开 `Menu_HeroSkillListN` 时 logcat 报 `HeroSkillData.lua.bytes:73: attempt to perform arithmetic on a nil value (local 'refreshTime')`（`Menu_HeroSkillListN.lua:196 OnCreate`）。根因：登录时客户端发 **1743 `SacredExchangeSkillOpenSkillId_C2S`**，服务端此前 generic-empty 回 1744 → 客户端 `heroSkillData.advanceSkillNetInfo` 缺 `resetTimestamp`/`skillInfo`，`CheckAdvanceSkillNetInfo` 里 `resetTimestamp - serverUTCTs` 报错。实现 1743→1744：`{2: repeated SacredExchangeSkillInfo skillInfo(空——圣物兑换技能活动未开放，自建边界), 3: int64 resetTimestamp = now+7d(自建)}`。
- **实机 15:12**：登录 `1743 seq=5` → `1744 (27 bytes) resetTimestamp=1799046728`；15:12:57 `Open stack UI, UIName: Menu_HeroSkillListN`，**无 Lua 报错**（图 276/r965；图 275/r964 为修复前同界面报错时）。
- **技能管理界面（修复后）**：已获得 14 技能（避芒击惰/恩泽庇护/毁灭的预示/军神赠礼/炼天之火/灵光乍现…）、类型/概率/可装配/简述列、搜索筛选、右侧技能卡与描述、“查看”；点“查看”→ `Menu_HeroSkillDetail`（图 277/r966）；详情“+”→ `Popubox_HeroSkillStage` 升阶弹窗（进阶，D4 已 ✅，图 278/r967）。
- **D12 等级升级入口（仍 ⚠️）**：在 `PopupBox_HeroSkillLevelUp` 打开时抓 mem11（base 0x30b0c000000）；技能管理/详情/升阶弹窗打开时抓 mem12（base 0x20f16000000，含 `Menu_HeroSkillListN` 80 protos、`Popubox_HeroSkillStage`、`Menu_HeroSkillDetail`、`Pan_HeroSkillItemL/S`）。静态：
  - `PopupBox_HeroSkillLevelUp`：`m_BtnR` → `OnClickLevelUpBtn`（`enough` 否 → `JumpHeroSkillResolve`；是 → 播 `Play_ui_hero_skill_upgrade` + `GetHeroSkillSlot` → `HeroUtil.CheckStrengThen` → `allSkillItem[selctIndex]:OnLevelUpClick()`）；
  - `HeroUtil.RequestHeroSkillLevelUp`：校验新手 buff/`GetSkillNetInfo.level`/`GetHeroPrelvBySkillId`/`skillPoints` → `Req_HeroSkillLevelUp_A2S {heroId, skillId, consume}`（250/251）；另有 `Req_HeroLvUpSkill_A2S {heroId, skillId, oneKeyLv}`（1024/1025，服务端已实现+单测）；`HeroSkillUtil.GetHeroSkillLevelUpCost` 用 `skillQuality.lvNeedSkillPoints` 差值；
  - `RefreshUI` 按 `not GetSkillLevelInMax(...)` 控制 `m_BtnR` 显示，当前隐藏（r962）→ 升级按钮条件/数据仍待定位；技能列表按钮仅 查看/学习/替换/重置/刷新；详情“+”是升阶。
- **G4 回城/撤回入口边界（不再空转）**：综合 R76–R85——多选/操控 HUD（`Hud_Common_Army` `m_TogSelect`/`m_BtnRecall`；`OnClickBtnRecall` 不在 mem8–mem12 已加载脚本）、右侧部队列表未出现、WorldBtnConfig 16 召回行（id275 全部回城 funType3 / id206 快速召回 funType831）不在自队按钮 funType 集、F/F2 快捷键模拟器未启用（R80/R81）、`NFUE_TroopsRecall=140` 不充分（R78）→ **回城/撤回操作入口在 Android 模拟器/当前官方客户端不可达（外部限制）**；撤回/回城服务端仅单测；G4 仍 ⚠️（回城动画、行军文案、982 其它 action、多路径点未做）。
- **测试**：新增 `test_sacred_exchange_skill_open_1743_replies_reset_timestamp` → **118 项全绿**；图 275–278；`analysis/d11_evidence.md`（Round 85）、`analysis/g4_evidence.md` §17。

## 57. Round 86（2026-12-28）：D13 升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位**（R145：属性点已解决，见 §116；入口仍无）**

- **实机**：英雄面板选腓力四世（星 3）→ 星级“+”(1821,270) → `Menu_HeroUpStarN`（图 279/r972：一~三阶金星、四阶选中、五阶白星；进阶效果“属性点 +20”；需求“腓力四世信物 2/2”）。点“进阶”(1434,978) → `CSHeader type=246 body=4 08101004` → 服务端 `HeroStarUp hero=16 star=3->4 item=19016 cost=2 left=0` → `247(21B)`+`552(6777B)` → `PopupBox_HeroStageUpSuccess_UGUI`“进阶成功”（图 280/r973：属性点 **+0**、战力 7070）；存档 `star_level=4`、`items['19016'] 2→0`、`attr_point` 30 不变；继续后进阶面板五阶选中、提示“请先进阶到四阶”（图 281/r974）。
- **“属性点 +0/+20”定位（mem13，base 0x20f16000000）**：`PopupBox_HeroStageUpSuccess_UGUI.InitUIWithParam{_starClassLvOld=oldLv,_starClassLvNew=newLv}`；`RefreshUI` 的 +N 取 `GetStarCfgDataByKey(_starClassLvOld).giveAttrPoint`（旧阶=3→0）；调用方 `Menu_HeroUpStarN` 传 `{newLv=selectIndex, oldLv=starLevel}`；预览取 `GetStarCfgDataByKey(selectIndex).giveAttrPoint`（目标阶=4→+20）。→ +0/+20 是客户端旧/新阶配置取值差异，**非服务端字段缺失**；服务端 246 不改 attr_point；官方是否升星发属性点属未解密 HeroStar 配置，待核对（暂不臆造）。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **D13 其余**：一键升星 490（`HeroOneKeyStarUp`/`Req_HeroOneKeyStarUp_A2S`）在已加载 UI 脚本中无调用，`m_BtnStar`→`OnClickStarBtn` 打开进阶面板（按钮 进阶/详情/前往/信物来源），无一键升星/升红 → 490 入口未定位（仅单测）；升红 1031（`Req_HeroSurmount_A2S`）UI 未实机；合成 244 未实机 → **D13 仍 ⚠️**。
- 无代码改动；118 项测试保持全绿；图 279–281；`analysis/d13_star_up_evidence.md`。

## 58. Round 87（2026-12-28）：D12 继续收尾（负结果+脚本级证据）；D13 满星“已进阶”；新发现 传奇殿堂/英杰/传说信物兑换入口实机可开

- **D12（仍 ⚠️）**：技能弹窗切到 1 号技能“天下归心”（固有）：详情显示“技能等级 1 / 类型 被动 / 触发概率 100% / 描述 16.10% ▶ 17.20%”，仍无升级按钮/费用（图 282/r981）；艳后（10 级 2★）同样无按钮（图 283/r982）→ 非个别英雄。脚本级证据（mem11 `PopupBox_HeroSkillLevelUp` RefreshUI 0x30b18706f00）：`m_BtnR:SetVisible(not A21)`、`m_LabNumAfter:SetVisible(not A21)`、`m_PanHint:SetVisible(A21)`；`A21 := HeroDataCtrl:GetSkillLevelInMax(...)`；技能网数据 `R14 = HeroTeamUtil.GetHeroSkillNetDataByTeamType(skillId, teamType, R5, heroData)`（默认 `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；`GetSkillLevelInMax` 返回 `equipSkillIndex`/`tuPoIndex` 或 nil（与 `HTET_SkillUnlock` 天赋/槽位等级相关）；当前为真 → 隐藏。`OnClickLevelUpBtn`/`RequestHeroSkillLevelUp`/`Req_HeroSkillLevelUp_A2S`(250/251) 与 1024/1025 服务端实现均在；**1024/1025 仍未实机**。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §118）
- **D13（仍 ⚠️）**：满星曹操星标区/“满阶”→ `Menu_HeroUpStarN`：五阶全金、“曹操属性点 +0”、底部“已进阶”（图 284/r983）→ 面板内无升红/突破/一键升星；490 仅 net 绑定，1031/244 UI 未通。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **新发现 D18（⚠️：入口与静态展示可开、玩法未通）**：英雄面板“传奇殿堂”→ `Menu_AdvancedSkillHallofLegends`（无 Lua 报错，图 285/r984）：传奇战技（空，图 286/r985）/ 传奇战将（女帝/陆逊/亚历山大 5★“英杰”，英杰状态未激活，招募券 0，“招募券兑换”）/ 神策战技（空，图 287/r987）；“招募券兑换”→ `PopupBox_AdvancedHeroExchange`（图 288/r989：兑换数量 1、传说信物 0/8、传奇英杰招募券×1 + 英雄重置券×1、奖池预览）。服务端无对应请求/数据（客户端默认 0/未激活）→ 未实现，列下一批候选。
- 无代码改动；118 项测试全绿；`analysis/legend_hall_evidence.md`；图 282–288。

## 59. Round 88（2026-12-28）：修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异**（R145 已解决：R88 顺序后弹窗读当前阶 → 3→4 +20、4→5 +0；服务端发 +20，见 §116）**

- **根因**：① 246 成功回复 `[247, 552]`，客户端 247 回调立刻 `OnClickSelect→RefreshUI`，此时星级仍旧（进阶成功后回面板仍“请先进阶到四阶”、五阶选中越界）；② `itemInfo.item` 被 `UserAttrMerger` 按 id 增量合并保留旧条目，已消耗信物从 552 消失但客户端仍显示旧数量（`_city_queue_info` 已有 `*_is_cleared` 处理，`_item_info` 遗漏）。
- **修复**：`game_logic` 246 成功回复顺序改为 **`[552 RootAttrNtf, 247]`**；`player_data._item_info` 前加 **`item_is_cleared(4001)=true`**（全量同步先清缓存再写当前道具）。
- **客户端核实（mem13 `Menu_HeroUpStarN`）**：`OnClickUpgrade`（0x20f17dce100）`owned < need` → `getPath:ShowView(83)` 并 return（不发 246）；`OnClickSelect`（0x20f17dce300）`Math.Clamp(…, GetHeroMaxStar(heroId))` → `RefreshUI`。
- **实机 15:31–15:34**：艳后 2★→3★：`Menu_HeroUpStarN`（图 289/r1001：三阶选中、需求 1/1）→ 点进阶 → `246 body 08041003` → `HeroStarUp hero=4 star=2->3 item=19004 cost=1 left=0` → **552(6773B) → 247(21B)** → 成功弹窗（图 290/r1002：属性点 +0、战力 3570）→ 关闭后回面板（图 291/r1003）：**一~三阶金星、四阶选中（+20）、需求“艳后信物 0/2”红色刷新、无“请先进阶到四阶”**；0/2 点进阶 → `PopupBox_ItemGetWay`“进阶需要的信物不足…前往点将台【招募】获得”（图 292/r1004；无 246/无错误框）；重登（图 293/r1005）保持 3★/0/2。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **测试**：新增 `test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache` + 更新 `test_hero_items_starup_stageup` → **119 项全绿**。
- **未解决差异（R145 已解决，见 §116）**：成功弹窗 +0 vs 预览 +20（客户端旧/新阶 `giveAttrPoint` 取值；服务端 246 不改 `attr_point`；官方口径待未解密 HeroStar 配置/抓包确认，本轮未改数值）；D13 490/1031/244 未通；D12 1024/1025 未实机。

## 60. Round 89（2026-12-28）：D18 传奇殿堂「招募券兑换」1804/1805 实现并实机通过（8 传说信物 → 传奇英杰招募券 + 英雄重置券）

- **定位（mem14，base 0x402ae000000）**：`Menu_AdvancedSkillHallofLegends`、`PopupBox_AdvancedHeroExchange`、`PopupBox_AdvancedExchangeConsume`、`ListItem_AdvancedSkillHallofLegends1`；「+」只列满阶英雄信物（孙武信物 19014、曹操信物 19018…）；`SacredExchangeSkillData.pbin`/`SacredExchangeSkillOpenData.pbin` 仅 56B（空表）→ 传奇战技/神策战技为空（非服务端缺口）；英杰状态来自 `heroData.isCollectorHero`（`proto_Hero` field 34）。
- **协议/配置**：1804 `SacredExchangeCollectorHero_C2S {1: repeated SacredExchangeConsumeItemInfo{2: repeated ConsumeItemElem{1:itemId,2:itemNum,3:itemType,4:lockAfterExchange}}}`；1805 `{1: ItemArray itemList}`；道具 2055=传奇英杰招募券、2056=英雄重置券；**自建口径**：8 个满阶英雄信物（传说信物）= 1 次兑换 → 两券各 1。
- **实现**：`game_logic` 1804→1805（校验满阶/8 倍数/数量/非空，扣信物发券，回 `[552, 1805]`，存档）；单测 `test_sacred_exchange_collector_hero_1804_consumes_legendary_shards` → **120 项全绿**。
- **实机 15:41:35**（沙箱注入 `items['19014'] +5`，7+1=8，已标注）：`1804 body=22 0a141208100708c6940118011208100108ca94011801` → `consumed={19014:7, 19018:1} times=1 granted=[{2055:1},{2056:1}]` → `552(6771B)` → `1805(37B)` → 客户端「恭喜获得」传奇英杰招募券×1 + 英雄重置券×1（图 297/r1024）；回传奇殿堂招募券 0→1（图 298/r1025）；存档 19014/19018 归 0、2055=1、2056=1；重登保持（图 299/r1026）；无 Lua 报错。
- **残留（D18 仍 ⚠️）**：英杰状态激活（需下发 `isCollectorHero=true` 收藏英雄，CollectorHero/HeroConfig 未解密）；「前往招募」/传奇英杰招募；传奇战技/神策战技配置为空。

## 61. Round 90（2026-12-28）：D12 补发 `equipHero(6)` 后升级按钮仍隐藏（负结果）；`GetSkillLevelInMax` 条件仍未满足

- **改动**：`_skill_equip_heroes` + `_hero_entry`（`hero.skill(7)`）/`_hero_info`（`heroInfo.skill(13)`）补发 **`proto_HeroSkill.equipHero(6)`**（装备该技能的英雄 id 列表）：200065→[18] 曹操、200016→[14] 孙武等。客户端 `HeroDataCtrl.GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`。
- **实机 15:46**：重启默认配置，曹操技能弹窗（图 300/r1030）仍无升级按钮/费用，无 Lua 报错 → `equipHero` 不是唯一条件。
- **已排除**：技能点 290 显示正常；固有技能 天下归心 显示 技能等级 1 / 16.10%▶17.20%（R87）；曹操/艳后均无按钮。
- **仍待定位**：`A21 := HeroDataCtrl:GetSkillLevelInMax(...)`（`GetHeroSkillNetDataBySlotId`/`GetHeroTalentFirstOnType(HTET_SkillUnlock)`/`GetTalantActive`/`skillQuality`，返回 `equipSkillIndex`/`tuPoIndex` 或 nil）、`GetSkillStatus`、候选数据 `heroSkillSlot(21)`/`category(5)`；1024/1025 仍未实机。
- **测试**：新增 `test_hero_skill_equip_hero_field_sent` → **121 项全绿**；`analysis/d12_skill_upgrade_evidence.md`；图 300。
- 其余未变：D18 招募券兑换（R89 实机 ✅；英杰激活/前往招募未做）；+0/+20 差异（R145 已解决，见 §116）；D13 490/1031/244 未通（R145 复核入口仍无）；G4 撤回仅单测/模拟器边界；F3 仅队伍加成自建；D7/D8c/H 未做。

## 62. Round 91（2026-12-28）：D12/D13/D18 入口排查（负结果+新线索；无代码改动）

- **D12（仍 ⚠️）**：`HeroDataCtrl.GetHeroSkillSlot(heroId, index)`（0x402b0e4a080 L3166-3191）按配置取 主将/固有 槽位，其余槽位遍历 `heroData.heroSkillSlot(21)`（repeated int32）；服务端未下发 `heroSkillSlot(21)`（现有英雄仅 2 技能=主将+固有，暂未改）。`equipHero(6)` 已补发仍不显示升级按钮；`m_BtnR` 隐藏原因仍待定位（`R14=GetHeroSkillNetDataByTeamType(...)` 是否 nil / `A21:=GetSkillLevelInMax(...)` 为真）。1024/1025 未实机；`analysis/d12_skill_upgrade_evidence.md` §7。
- **D13（仍 ⚠️）**：曹操面板右上两图标——(1753,161) 显示「兵种专精 - 剑士、弓兵」tooltip（图 302/r1041，按同兵种专精人数全属性 +5%/+10%/+15%）；(1837,161) 无新 UI；均非升红/一键升星入口，490/1031/244 仍未通。
- **D18（⚠️）**：传奇殿堂「前往招募」→ `Menu_HeroLotteryMain_UGUI` 常规点将台英雄招募（图 303/r1044），无专属“传奇英杰”池；英杰激活仍需 `isCollectorHero=true` 收藏英雄（CollectorHero 配置未解密，未伪造）；招募券(2055) 背包计数 1；`analysis/legend_hall_exchange_evidence.md` §5。
- **观察**：`Menu_HeroSkillListN` 带英雄上下文（图 301/r1040）：可装配 0/1 / 已装配（避芒击惰·曹操）/推荐阵容/详情，数据正常。
- 无代码改动；**121 项测试保持全绿**；图 301–303。

## 63. Round 92（2026-12-28）：D12 最后一轮聚焦定位 + 边界结论（无代码改动）

- **实验**：把候选技能 200067（TE_10780067=天下归心）加入 曹操(18) `heroes[].skills` 与 `p.skills` 后重启实机——曹操技能弹窗仍无升级按钮/费用（图 304/r1050），无 Lua 报错；已**回退**（hero18 skills 恢复 [200065, 200008]、p.skills 14 条）。
- **已核对输入**：`GetHeroSkillSlot` 按配置取主将/固有槽位、其余遍历 `heroData.heroSkillSlot(21)`；`GetSkillNetInfo` 读 `equipHero`（R90 已补发仍不足）；`HeroSkillCategory` 枚举（HSC_InherentSkill=1 固有、HSC_GeneralSkill=2 主将、HSC_EquipSkill=3 装配…）；`GetSkillStatus` 为弹窗自身方法。
- **边界结论（D12 保持 ⚠️）**：服务端 1024/1025 `HeroLvUpSkill` 与 250/251 `HeroSkillLevelUp` 已实现+单测；客户端脚本存在升级按钮 `m_BtnR`→`OnClickLevelUpBtn`→`CheckStrengThen`→`OnLevelUpClick`→`RequestHeroSkillLevelUp`→`Req_HeroSkillLevelUp_A2S`；当前数据下 `m_BtnR` 始终隐藏（`RefreshUI` 的 `A21:=GetSkillLevelInMax(...)` 或 `R14` 技能网数据条件未满足），**根因未明；1024/1025 未实机；不宣称技能升级完成**。后续转 H3/H4 等可实机功能，取得官方数据/抓包再复核。
- 无代码改动；**121 项测试保持全绿**；`analysis/d12_skill_upgrade_evidence.md` §8；图 304。

## 64. Round 93（2026-12-28）：H3/H4 入口勘查（活动中心/新君专属空白；新缺口 ShortInfo 1445/1446 回调 nil）

- **活动中心**：顶部「活动」→ `Menu_EventNew`（图 305/r1060）：打开但内容空白（无活动条目、无 Lua 报错、服务端无请求）→ 活动数据未下发（数据驱动系统；仅热更过 HeroRecruitGeneralPool 1379）。
- **新君专属**：顶部「新君专属」→ `PopupBox_EventList_UGUI`（图 306/r1062）：同样空白。
- **势力**：顶部「势力」→ `Menu_PowerValueDetail`（势力详情，正常）。
- **新缺口 H10**：左下卷轴 (84,933) → `PopupBox_Video`；客户端报 `PlayerAndAllianceShortInfoMgr.lua:126 attempt to index a nil value`（`requestNetCallback`），服务端对 `1445` 回 generic-empty `1446`（seq 79/80，图 307/r1063）；`apk_net_pb` 未见 ShortInfo 消息定义，需新 dump 反汇编后补字段。
- **H3 里程碑**：主城顶部各入口均未找到里程碑入口，仍待定位。
- H4/H10 记 ❌（不伪造活动/假按钮）；H3 ⚠️；无代码改动，**121 项测试保持全绿**；证据 `analysis/event_center_recon.md`；图 305–307。

## 65. Round 94（2026-12-28）：H10 ShortInfo 修复尝试（**Round 95 更正：该修复导致协议不一致弹窗，已回退，见 §66**）

- **根因（mem15，base 0x56e12000000）**：`PlayerAndAllianceShortInfoMgr.requestNetCallback`（0x56e15abf780）读 `result.data.players/alliances`；此前 1446 为空回复 → `result.data`=nil → `PlayerAndAllianceShortInfoMgr.lua:126 attempt to index a nil value`。协议：`SubscribeEntity_S2C_Msg{1: SubscribeEntityArray data}`、`SubscribeEntityArray{1: alliances, 2: players}`。
- **修复**：`game_logic` 增 `t == 1445` → `Reply(1446, proto.message(1, b""), note="short-info-subscribe")`（`{1: data}` 空消息；沙盒无订阅对象 → 空列表）；新增单测 `test_short_info_subscribe_1445_replies_data_message` → **122 项测试全绿**。
- **实机 16:00:39**：登录后 `1445 seq=14 body=4 10010801` → 服务端 `ShortInfo subscribe(1445) -> 1446 empty data message` → `S2C 1446 (23 bytes)`（`...0a00`；此前 21B 无 body）；16:00–16:02 logcat **无** `PlayerAndAllianceShortInfoMgr`/`requestNetCallback` 报错（修复前 15:55:53 同流程报错）；城市场景正常（图 308/r1080）。
- **残留**：ShortInfo 数据为空（无其它玩家/联盟可订阅），仅消除 nil 报错；936 SubscribeEntity 仍 generic-empty（未报错，未改）；真实简报数据需按 `PlayerBriefData`/`AllianceBriefData` 下发 → H10 记 ⚠️。
- 证据 `analysis/h10_shortinfo_evidence.md`；图 308。

## 66. Round 95（2026-12-28）：更正 R94——1445→1446 带 body 触发「协议不一致(1446)」已回退；F5 MarqueeNtf(551) 下发但未显示

- **R94 更正（重要）**：R94 对 1445 回 `1446{1: data}`（23B）实机并非"消除报错"——重登弹「尊贵的领主大人：斥候发现协议不一致(1446)，请至应用商店下载安装最新版本。」（r1080 即该弹窗，R94 误标为 post-fix city；R95 复现 r1090）。1446 非客户端注册 S2C，带 body 回复触发弹窗。
- **已回退**：`game_logic` 移除 1445 自定义处理 → generic-empty 1446（21B 无 body）；16:07:30 重登 `1445 body=4 08011001` → `1446 (21B) generic-empty` → 正常城市（图 309/r1093）。单测 `test_short_info_subscribe_1445_stays_generic_empty`；**H10 回退为未解决/❌**（ShortInfo nil 报错仍在，1445 真实响应类型未明）。
- **F5 跑马灯尝试**：`MarqueeNtf(551)`（`MarqueeMsg{confId, marqueeId, expireMillSec, simpleText, repeatCnt, timeInterval, startMillSec, sendSec}`；`MarqueeType.MT_GM=1`、`NFUE_NoticeMarquee=197`）；服务端 `WORLD_FEATURE_UNLOCK_IDS` 加 197、新增 `build_marquee_ntf()`、登录 682 后发 551（117B）。实机 16:10:30 客户端接受无报错，但 a3(+6s)/a4(+10s)/r1093 城市场景未见跑马灯（图 310/a4）→ F5 仍 ❌（已下发未显示）。
- 测试：新增 `test_login_includes_marquee_ntf_and_notice_marquee_unlock`；登录顺序断言更新为 `[552,682,551,109,182,1379]`（protocol ×2 + e2e）→ **123 项全绿**。
- 证据：`analysis/h10_shortinfo_evidence.md` §5、`analysis/f5_marquee_evidence.md`；图 308–310。

## 67. Round 96（2026-12-28）：H10 闭环（NewBieFlow 更正 + ShortInfo 936→937 真修复；PopupBox_Video 片头可播/跳过）；F5 跑马灯 Outside 场景实机显示

- **1445/1446 更正**：实为 `NewBieFlow_C2S_Msg` / `NewBieFlow_S2C_Msg`（`{1:int32 id, 2:int32 state}`），与 ShortInfo 无关。R94 回 `1446`=`0a00`（field1 为 bytes）而客户端 field1 是 int32 → 解码类型不匹配 → 弹「协议不一致(1446)」；并非 1446 未注册。改为回显 id/state（`newbie-flow-ack`）后实机 16:17:39 登录 25B、视频/场景切换 27B 均被接受，无弹窗。
- **ShortInfo 真正修复（936→937）**：R95 基线 16:15 打开 `PopupBox_Video` 时客户端发 `936`（uid 7116277387、allianceId 空）→ generic-empty `937`（21B）→ `PlayerAndAllianceShortInfoMgr.lua.bytes:126 attempt to index a nil value`（`requestNetCallback` 读 `result.data.players`，data 为 nil）。模拟器时钟比主机慢约 0.48s：logcat 16:15:37.643(emu) ≈ 主机 16:15:38.12，正对应 937 回复 16:15:38.147（不是 1446）。现回 `937` `{1: SubscribeEntityArray{2: PlayerBriefData(本角色)}}`；实机 16:18/16:20 `SubscribeEntity(936) uids=[7116277387] -> 937 briefs (46 bytes)`、`S2C 937 (67 bytes)`，logcat 16:18–16:22 无 ShortInfo/`Network rsp callback` 报错。
- **`PopupBox_Video` 实机**：点 (84,933) 打开后播放片头动画（“自从皇城易主之后，战火无处不在…”；图 312/r1100），点右上「点击此处跳过」(1740,38) 关闭并进入 Outside/世界地图「我的城堡」（图 313/r1102）；登录后城市正常（图 311/r1104）。短片为资源内置片头 CG（无视频列表/配置型视频）。
- **F5 跑马灯实机 ✅（仅 Outside/世界场景 HUD）**：登录后每 45s 经心跳重发 `MarqueeNtf(551)`（GM simpleText 欢迎公告，repeatCnt=3/间隔 6s/2 分钟有效；`NFUE_NoticeMarquee=197` 已解锁）。16:20:54 起 Outside 顶部横幅滚动显示「欢迎来到重返帝国测试服！祝各位领主武运昌隆！」（图 314/z1、315/z3），点右侧 X 可关闭（图 316/r1107 → 317/r1108）；城市场景不显示（图 310、r1104）。新增 `test_heartbeat_resends_marquee_periodically_after_login`。
- **测试**：新增 `test_newbie_flow_1445_echoes_id_state_as_newbie_flow_s2c`、`test_subscribe_entity_936_replies_own_player_brief`、`test_heartbeat_resends_marquee_periodically_after_login`，替换 R95 的 `test_short_info_subscribe_1445_stays_generic_empty` → **125 项全绿**。
- **残留（如实）**：ShortInfo 仅回本角色简报（沙盒无其它玩家/联盟，alliances 空）；`936 notSubscribe` 未实现取消语义（取消走 938 仍 generic-empty）；跑马灯只显示在 Outside/世界场景；配置型 MarqueeType 未用；其余既有 Lua 报错（TowerOfBabel、CityFlagCtrl）未在本次范围。
- 证据：`analysis/h10_shortinfo_evidence.md` §6、`analysis/f5_marquee_evidence.md` Round 96；截图 311–317。

## 68. Round 97（2026-12-28）：E3 通用道具使用首个实机闭环（UseItem 178→179，货币类道具）

- **协议/配置**：`178 UseItem_C2S{1:id,2:number,3:expire}` → `179 UseItem_S2C{1:id,2:number,3:itemArray}`；客户端 `ItemNet.lua`（mem15 `0x56e14df4b00`）读 `errorCode`，货币类道具用本地配置 `GetItemRewardValue(id)*number` 显示 `Item_GetSuccess`，背包/货币刷新来自 552 `RootAttrNtf`（`item_is_cleared(4001)` 全量 items + `money(3)`）。`ItemConfData` type=19/useType=2 共 12 种：7002/7003「1帝国币」→ CoinType 15（服务端 `COIN_SILVER=15`）、7004/7005/7006=10/50/100、7000/7001 宝石→CoinType 1、7025/7103/7104/7105/7127 玩法货币。
- **实现**：`player_data.COIN_ITEM_REWARDS` + `use_item()`；`game_logic` `t == 178` 成功回 `[552, 179{1:id,2:number}]`（note=`use-item-coin`），失败回 `179 error_code=1`（`ITEM_NUMBER_INVALID`/`ITEM_NOT_ENOUGH`/`ITEM_USE_UNSUPPORTED`）。
- **实机基线（16:26:54）**：背包选「1帝国币」1095/1095 → 使用 → `178 body=6 08db3610c708` → generic-empty 179 → 画面无变化（r1116），无报错亦无效果。
- **实机修复后（16:29:08）**：`178 body=6 10c70808db36` → `UseItem id=7003 number=1095 -> ok (coin item)` → `179 (27B)` + 552；背包「1帝国币」1095→消失、顶部帝国币 **1000000999→1000002094**（图 318→319）；存档 `items['7003']=0`、`coins['15']=1000002094`；16:29:32 重登后打开背包仍 1000002094 且无该条目（图 320/r1122）；logcat 无 UseItem/异常（仅既有 TowerOfBabel/CityFlagCtrl）。
- **测试**：新增 `test_use_item_178_coin_item_consumes_and_adds_currency`、`test_use_item_178_partial_and_rejections` → **127 项全绿**。
- **E3 状态**：❌ → ⚠️（仅货币类道具）；未实现 type=11 加速、type=80 技术/文化/传承点数、type=69 技能点、type=76 信物、type=39/94/108/110 券、type=153/154 活动券、礼包/自选箱；对未支持类型点“使用”返回 `ITEM_USE_UNSUPPORTED`；点击瞬间的“获得帝国币”浮动提示未截到，以背包条目消失 + 顶部货币变化 + 重登保持为准。
- 证据：`analysis/e3_item_use_evidence.md`；截图 318–320（基线 r1116）。

## 69. Round 98（2026-12-28）：D18 调研 + 部分实现——isCollectorHero(34) 映射实机验证；ActiveCollectorHero 1812/1813 实现（仅单测）；英杰招募池被 CfgCheck sceneId 拦截（实验已回退）

- **激活字段定位（mem14）**：`proto_Hero.isCollectorHero`=field 34；`HeroDataCtrl.GetHeroIsCollector`→`HeroCollectorData` 读 `hero.isCollectorHero`；`HeroLotteryDataCtrl.cacheAdvanceState.isCollect` 同源。**沙箱实机验证**：为孙武(14)/兰陵王(27) 写 `is_collector_hero=true` 后重登，传奇殿堂兰陵王卡片“英杰状态未激活”锁定条消失（图 323/r1142；同屏汉尼拔/列奥尼达仍锁）；验证后已清除注入，r1153 恢复全未激活。
- **「前往招募」定位**：`OnClickLotteryBtn` → `OpenHeroMainLotter(HRPT_YingJieRecruit=8)`；`Menu_HeroLotteryMain_UGUI.SelectType(8)` 在 allCfg 找 `poolType==8`，无匹配则回退普通点将台（图 324/r1150）；story-1004 原配置无 type=8 行（**R141 更正**：官方 type=8 行在 story-65535 replace 表 row 500「传奇英杰」）传奇战将枚举 20 位：女帝15/陆逊154/亚历山大22/汉尼拔23/兰陵王27/列奥尼达13/孙武14/孙尚香40/萨拉丁12/查士丁尼10/秦叔宝30/凯撒3/虞姬28/赵云26/亨利6/贞德1/尉迟恭31/花木兰9/艳后4/影武者2；招募券 1（2055）。
- **自建英杰池尝试（已回退；历史 R98；R141 已改官方 500）**：`analysis/patch_s1004_pool_yingjie.py` 追加 type=8 行 700（cost {3:1,4:5,5:2055}，以 600 为模板）；服务端 1288/1481 含 700（301→314B）、单抽 1 券/五连 5 券、优先未拥有英杰+激活；单测曾通过。实机需第三次启动才加载热更表，打开点将台后客户端报 `[zonghe] - lotteryCfg 700 sceneId Error`（CfgCheck 缺 sceneId/scenePathId 辅助配置）→ 池仍回退。按验收口径已恢复热更表（118 行无 700）与 `hero_recruit.py`，重登后无该报错（图 325/r1153）。
- **保留代码**：`player_data._hero_entry` 写 field 34；`activate_collector_hero`（仅已拥有、首次 +10 `attr_point`、幂等、`HERO_NOT_FOUND`）；`game_logic` `1812 ActiveCollectorHero → 1813 + 552`（**仅单测**，客户端触发点未定位）。
- **测试**：新增 `test_active_collector_hero_1812_sets_flag_attr_and_persists`、`test_hero_entry_serializes_collector_flag_only_when_true` → **129 项全绿**。
- **附带实机**：普通万里江山单抽 16:52:33 → 39002×1（9999→9998）、技能点 +10、技能卡“攻城战术”（r1152）；未出现 1812。
- **D18 状态**：仍 ⚠️（未闭环）。残留：1812 无 UI 触发点、传奇英杰招募未通（需补 scene/poster 辅助配置或解密 CollectorHeroConfData）、英杰秘宝仅 +10 属性点（+3% 伤害治疗/+1% 减伤未接入战斗）；沙箱注入已清除。
- 证据：`analysis/d18_collector_evidence.md`；截图 321–325。

## 70. Round 99（2026-12-28）：D18 核心闭环——自建英杰招募池打通，2055 券单抽→女帝 5★+英杰激活；传奇殿堂去锁/重登保持（历史记录；R141 已改官方 500）

- **CfgCheck 修复（历史 R99；R141 已改官方 500）**：池行 `sceneId/scenePathId/poster` 等辅助配置按 `field16`（英雄 id）关联；把自建行 700 的 `field16` 从 15 改为沿用 600 的 **52** 后，客户端不再报 `[zonghe] - lotteryCfg 700 sceneId Error`，点将台自动选中「英杰招募」池（r1160/r1161，图 326）。（历史 R99；R141 已改官方 500）
- **配置/服务端（历史 R99；R141 已改官方 500）**：热更行 700（type=8 `HRPT_YingJieRecruit`、cost `{3:1,4:5,5:2055}`、name=英杰招募、field16=52、group=1052，随 1379 下发、第二次启动加载）；`hero_recruit` 新增 `YINGJIE_POOL_ID=700`/`YINGJIE_TICKET_ITEM=2055`/`YINGJIE_HERO_IDS`（20 位实机枚举顺序）、`DISPLAY_POOL_IDS` 含 700、`POOL_GROUP[700]=1015`（featured 女帝）、`POOL_COST_CFG[700]={item:2055,single:1,five:5}`、`_draw_yingjie`（优先未拥有；新英雄 5★、`is_collector_hero=True`、`attr_point+10`）；券不足（单抽<1/五连<5）拒绝不抽不扣。（历史 R99；R141 已改官方 500）
- **实机 16:58:22（历史 R99；R141 已改官方 500）**：`492 body=29 08bc05...`（pool=700 x1）→ `RecruitHero pool=700 x1 spentItem={'item_id':2055,'amount':1}` → `493(41B)`+`552(7181B)` → `PopupBox_NewHeroN`+`Menu_HeroLotteryVideo`（英杰视频，r1162）→ **r1163“获得英雄女帝 / 女帝已激活传奇英杰状态”**（英杰 ★★★★★）；r1164 池页“可招募 0”、券 0。（历史 R99；R141 已改官方 500）
- **传奇殿堂 r1166**：**女帝卡片去锁、红色 ★★★★★**；陆逊/亚历山大仍锁定+金★；招募券 0。**16:59:32 重登 r1167 保持**；存档 `hero15{level:1,star_level:5,attr_point:10,is_collector_hero:true}`、2055 已消耗、`skill_points=310`；无新增 logcat 错误；全程未出现 1812（激活由 492 发奖写 flag + 552 field34 完成）。
- **测试（历史 R99；R141 已改官方 500）**：新增 `test_yingjie_pool_700_recruit_uses_ticket_and_activates_collector`、`test_yingjie_pool_rejects_without_enough_tickets`；更新 1288/1481/extroInfo/limits/POOL_COST_CFG 数量断言 → **131 项全绿**。
- **边界（如实，历史 R99；R141 已改官方 500）**：英杰池当时为自建（id=700/单抽 1 券五连 5 券/优先未拥有顺序/概率自建；背景海报沿用 600 资源；官方英杰池规则未知）；仅单抽实机，五连未实机；传奇战技/神策战技页签空；英杰秘宝仅 +10 属性点（+3% 伤害治疗/+1% 减伤未接战斗）；1812/1813 仅单测。（历史 R99；R141 已改官方 500）
- 证据：`analysis/d18_collector_evidence.md` §6；截图 326–330。

## 71. Round 100（2026-12-28）：C4 训练加速按钮根因定位（每日额度守卫 toast）+ E3 训练加速道具服务端支持（132 项测试）

- **E3 训练加速（服务端，单测已过/实机无可达入口）**：`TRAIN_SPEEDUP_ITEMS`（6003=60s、6040=300s、6041–6045=1/2/8/12/24h）接入 UseItem 178；有进行中训练队列时取 end_ms 最早者 `speed_up_ms += 秒×数量×1000`、`last_gather_ms -= 同值` 并 `advance_soldier_training(now)` 立即结算；无队列 `NO_TRAINING_QUEUE` 不扣、不足 `ITEM_NOT_ENOUGH`；新增 `test_use_item_178_training_speedup_reduces_queue_and_gathers` → **132 项全绿**。
- **实机**：17:03:56 剑士营训练 559 精锐剑士（`155`→`156`，队列 5，00:46:35；图 331/r1183）；背包「训练加速 1分钟×12」只有说明、**无“使用”按钮**（图 332/r1185）；建筑面板/训练面板「加速」点击无请求，17:08:17 即时截图捕到 **“今日可用加速不足，无法加速”**（图 335/r1195）。
- **C4 根因（mem16 base 0x5a3a0000000）**：`Menu_SoldierTraining` L1431-1436 点击 → `PopupBoxUIUtil.ShowSpeedUpPopupBox(PopupBox_SpeedupSoldier, building)`；`PopupBoxUIUtil` 0x5a3a08ee800：`remain = max(GetSoldierMaxAllowedSpeedHourPerTime() - ceil(usedTrainSoldierSpeedTimeToday/3600000),0)`，**remain==0 → ShowWarnMsg('Text_SpeedUpRunOutToday') 并 return**；否则检查 `GetItemSpeedUp(IST_Speedup_Train)`，再 `ShowStackUI(PopupBox_SpeedupSoldier)` 才发 454。服务端未下发 used 字段（used=0），实机仍命中 remain==0 → max 当前为 0；getter 定义/数据源待定位（全量源码扫描或 systemCfgData 表）。
- **结论**：C4 仍 ❌（根因已定位到客户端每日额度守卫）；E3 仍 ⚠️（训练加速服务端就绪但无 UI 入口，仅单测；建造/科技/治疗加速、经验书/礼包/自选箱未做）。
- 训练队列 559 精锐剑士真实进行中（约 46 分钟，自动逐人完成）；`6003×12` 未消耗。
- 证据：`analysis/c4_training_speedup_evidence.md`；截图 331–335；mem16/dump_proto16。

## 72. Round 101（2026-12-28）：D18 口径纠正——拆分 D18a/D18b（功能 ✅ / 官方对照 ⚠️）；英杰五连仅单测、1812 无 Lua 调用点

- **状态口径纠正（监督意见）**：上轮 D18 整行标 ✅ 与 D7/D8c 自建映射保持 ⚠️ 不一致；现拆分：
  - **D18a 传说信物兑换（1804/1805）**：✅（R89 实机；8 传说信物→2055×1+2056×1；测试资源沙箱注入已标注）。
  - **D18b 传奇英杰招募/激活**：**功能实机 ✅ / 官方等价 ⚠️**。**英杰池=官方 500「传奇英杰」**（type=8、名称传奇英杰、2055 券 1/5、featured 26 赵云、57 英杰；R141 已移除自建 700、并入 1379 热更并实机，见 §112；每日上限 200 已服务端强制 R142，见 §113）；**概率/保底/优先顺序自建**；官方 story-1004 replace 表无 type=8 池（官方行在 story-65535 replace 表 row 500「传奇英杰」）。
  - **D18 总状态**：**功能 ✅ / 官方对照 ⚠️**（不再整行只写 ✅）。
- **英杰五连**：`Menu_HeroLotteryMain_UGUI`（mem14 0x402b0ec0e80 L103-114）对 `poolType==HRPT_YingJieRecruit(8)` 强制隐藏 `m_BtnLotteryRight`（五连按钮）→ 客户端无五连入口；新增协议级单测 `test_yingjie_pool_five_pull_with_five_tickets_unit`（5 券→5 抽、首抽女帝、5 位英杰 5★/激活/属性+10、技能点 +50、存档保持）→ **五连仅单测**。
- **ActiveCollectorHero 1812/1813**：mem14/mem16 中仅协议表/生成 API 名/引导与日志键，**无 Lua 调用点**；R99 实机也未发 1812；激活由 492 发奖写 `is_collector_hero` + 552 field34 完成 → **1812/1813 仅单测**，官方触发路径未发现/不依赖。
- **英杰秘宝/战技**：秘宝仅 +10 自由属性点；伤害/治疗 +3%、受伤 -1% 未接入战斗公式（需官方配置/抓包）；传奇战技/神策战技页签配置为空。
- **测试**：新增五连单测 → **133 项全绿**；证据 `analysis/d18_collector_evidence.md` §6–§7；截图 326–330；清单 D18/D18a/D18b 行。

## 73. Round 102（2026-12-28）：C4 判定客户端/配置边界；D12 技能升级按钮隐藏根因定位（调查轮，133 项测试保持）

- **C4**：mem16（base 0x5a3a0000000）中 `GetSoldierMaxAllowedSpeedHourPerTime` 仅 2 处 K 常量引用，均为调用方（`PopupBoxUIUtil` 0x5a3a08ee800、`Menu_Package` 0x5a3ad4f0600），无任何 Lua 函数 proto 定义该方法 → 疑 C#/XLua 绑定或配置层；`maxHour` 在本客户端为 0，服务端无法直接令 `remain>0`；C4 属客户端/配置层边界（❌ 保持）；`usedTrainSoldierSpeedTimeToday` 服务端未下发（used=0）。E3 训练加速服务端实现保留（仅单测，UI 入口被守卫阻断）。
- **D12**：`PopupBox_HeroSkillLevelUp` 刷新函数（0x5a3a73c9580 L257-606）`m_BtnR:SetVisible(not R21)`；R21 初始 true，仅当 `R14~=nil` 时经 `GetSkillLevelInMax` 求值；R14 来自内部 helper 0x5a3ae4b5200 L955-994 的 `HeroTeamUtil:GetHeroSkillNetDataByTeamType(selctIndex, teamType, heroData)` 第一返回值。实机曹操(18) `hero.skills=[200065,200008]`（200065=对酒当歌）、`p.skills` 含两者、presetTeam 含曹操，仍无升级按钮（r1171）→ helper 返回 nil；其定义未在已加载 Hero*/Team* 源码中找到（仅调用处/函数名表），需继续定位实现/入参；D12 仍 ⚠️。
- 本轮无代码/测试变更（**133 项测试保持全绿**）；证据 `analysis/c4_training_speedup_evidence.md` §6、`analysis/d12_skill_upgrade_evidence.md` Round 102。


## 74. Round 103（2026-12-28）：D9「招募豪礼」实机闭环（heroInfo.atlasTask 21 + 1466/1467 领奖；自建阈值/奖励；134 项测试）

- **根因**：`Menu_HeroCollect` L260/L625 读 `collectData:GetHeroCollectNetInfo(id)`；`HeroCollectData` 0x3c0e0e4da80 实现为 `mgr.userAttr.query.userAttr.heroInfo.atlasTask:Get()[id]`；服务端未下发 `heroInfo.atlasTask(21)` → netInfo=nil。补发后页面无报错。
- **配置行反推**：实机 num=id 探针 + 横向滑动列表 → 传说（橙）id 1–10（10 行）、史诗（紫）id 13–19（7 行），共 17 行；仅下发 10 行时隐藏行仍报 625 行 nil；顶部“传说/史诗数量 x/max”的 max=各行 num 最大值；cur=已拥有英雄+技能按品质合并计数（当前 23 / 3）。
- **服务端**：新增 `server/hero_collect_data.py`（HERO_QUALITY/SKILL_QUALITY）；`player_data.py`：`ATLAS_TASK_DEFS`/`ATLAS_TASK_REWARDS`/`hero_atlas_counts`/`ensure_hero_atlas_tasks`/`claim_hero_atlas_reward`，`_hero_info` 追加 atlasTask(21)；`game_logic.py` 新增 **1466 `GrantAtlasReward_C2S{1:id}` → 1467 `{1:ItemArray}` + 552 RootAttrNtf**。
- **实机**：18:04 领取 id=1（`08 01`）→ 弹窗「恭喜获得」帝国金币×1（r1251）；id=13（`08 0d`）→ 霸主金币×2（r1252）；两行绿勾已领取（r1253）；18:06 重登保持（r1254）。进度豪礼 17 行渲染、完成行高亮、页签红点、赛季特权页签打开（r1230/r1211）。截图 336–343。
- **官方对照 ⚠️**：官方 `AtlasRewardData` 为 AOEPBIN(AES-GCM) 不可读 → 档位阈值（传说 1..10；史诗 1,2,3,5,8,12,19）与奖励（30137×1/30136×2）为自建；客户端列表图标来自官方 rewardId（胡须头像金币），与自建发放道具不一致（40+ 候选探针未匹配）；VIP 招募进度/权益未接。D9 状态：**功能实机 ✅ / 官方对照 ⚠️**。**（R143 更新：奖励已按图标旁证对齐为 23002 通用传说信物×1 / 23001 通用史诗信物×2，阈值仍自建 ⚠️；见 §114）**
- **测试**：新增 `test_hero_atlas_task_1466_grants_reward` → **134 项全绿**；证据 `analysis/d9_herocollect_evidence.md`。


## 75. Round 104（2026-12-28）：E4a 信物兑换技能点实机闭环（TransSacredObject2SkillPoint 1211/1212；135 项测试）

- **入口**：英雄页（`Menu_HeroListN`）顶部「获得技能点 +」→ `PopupBox_HeroSkillResolve`（兑换技能点，mem18 base 0x48e9e000000）：信物背包（全部信物筛选）→ 选信物 →「帝国币分解」/「铜币分解」→ 高品确认/货币确认。
- **协议**：1211 `{1: repeated SacredObject{1:sacredObjectId,2:num}, 2:coinType}` → 1212；铜币分解 coinType=2（body `10 0a0608b1ac0110011002`），帝国币分解 coinType=15（`...100f`）。
- **表值（实机 UI 读数还原；官方 `SacredObjectTransferSkillPointConfData` AOEPBIN 不可读）**：每枚信物固定消耗 铜币 50 / 帝国币 5；基础技能点 q5=80、q4=40、q3=20、q2=10（5*2^(q-1)，q1 无信物）；帝国币分解 ×2。
- **服务端**：`hero_collect_data.SACRED_ITEM_QUALITY`（446 条）；`player_data.trans_sacred_to_skill_point`；`game_logic t==1211` → 校验 → 扣信物/货币 → `skill_points += gain` → `[552 RootAttrNtf, 1212]`（失败 `COIN_TYPE_INVALID/NOT_SACRED_OBJECT/ITEM_NOT_ENOUGH/EMPTY/COIN_NOT_ENOUGH` 等不改档）。
- **实机**：18:18:40 铜币分解 22065×1 → -50 铜币、+80 技能点（310→390，背包 8/800→7/800）；18:18:57 帝国币分解 22054×1 → -5 帝国币、+20 技能点（390→410，背包 7→6，帝国币 1000002094→1000002089）；18:20 重登技能点 410 保持（图 344–351）。
- **测试**：新增 `test_trans_sacred_to_skill_point_1211` → **135 项全绿**；证据 `analysis/e4_skillpoint_resolve_evidence.md`。
- **边界**：E4a 实机 ✅；E4b 招募自动分解 1022/1023 未做（「自动分解2星&3星」为客户端本地设置，未抓到 C2S），E4 总状态 ⚠️。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §121）


## 76. Round 105（2026-12-28）：D8c「概率详情」根因定位 + 热更补 probabilityDesc(field 21)（未闭环；135 项测试保持）

- **现象**：奖池预览 `Menu_HeroLotteryReward` 正常（英杰池 500（R141 前 700）等，图 352）；点「概率详情」无弹窗/无报错/无 C2S。
- **脚本链（mem19，base 0x41a38000000）**：`Pan_HeroLotteryRewardCell` `m_BtnProbability→OnClickProBtn→clickProCall`；`Menu_HeroLotteryReward` 两个 handler：`row=cfg:GetHeroRecruitGeneralPoolById(lotteryId); UIUtil.ShowYes(row.probabilityDesc,true)`。
- **字段定位**：从 `ResHero.pb` 解析出 `HeroRecruitGeneralPool` **field 21 = probabilityDesc**（optional string）；原 story-1004 热更表 119 行均缺该字段（600 的 f39 为另一字段）。
- **热更数据**：`analysis/patch_s1004_probdesc.py` 给 119 行补 f21（按 `hero_recruit.py` 自建规则如实写文案并标注【本服自建规则】：（R141 前 700）必得未拥有英杰/2055×1/+10 技能点；1 池 12/50/38；缺组池 10% UP+预览权重+5/10 保底；其它 10/22/36/32）。登录 1379 73975B；设备 overlay 89082B 含 119 处文案；内存可见。
- **仍未闭环**：18:36 / 18:46（冷启动重登后）点击「概率详情」仍无弹窗 → f21 已到位，但点击回调链/`ShowYes`/`lotteryId` 仍有一层未通；D8 仍 功能✅/官方概率⚠️，D8c 不得记闭环。证据 `analysis/d8c_probability_evidence.md`；图 352–353。
- **测试**：无逻辑/测试变更 → **135 项全绿**。


## 77. Round 106（2026-12-28）：D8c 定性——概率详情 = 官方外链（OpenDropRatePage→OpenWebUrl），非游戏内弹窗（135 项测试保持）

- **子 proto 映射（mem20，base 0x25462000000）**：`Pan_HeroLotteryRewardCell` 类 proto children[15]=0x254653b6580（L464-469）→ `UIUtil.OpenDropRatePage()`；类 proto `SETFIELD key='OnClickProBtn'` 的 CLOSURE Bx=15 → **OnClickProBtn → OpenDropRatePage()**（不读 probabilityDesc）。
- **OpenDropRatePage（UIUtil_Other 0x254628e6480 L141-155）**：`SysUtil.IsGlobal()` 真 → toast `Text_ProvinceSelect_NotOpen_Des`；假 → `MiscConf(1).platformJumpConf.urlDropRatePage`（MiscConf.pbin 行1 field36 = 官方 `https://dg.qq.com/webplat/info/news_version3/58876/58877/m22333/202109/900062.shtml`）→ `OpenWebUrl(url)`。
- **实机（18:51）**：点「概率详情」立即截屏无 toast（IsGlobal=false）、无浏览器 Intent、`topResumedActivity` 仍为游戏、无 Lua 报错、无 C2S → 模拟器无浏览器/外网，外链静默失败。
- **结论**：D8c 的“点击无弹窗”= 官方外链环境边界（非游戏内弹窗、非缺 `probabilityDesc`）；D8c 不再按补弹窗推进；R105 的 f21 热更数据保留无害；D8 仍 功能✅ / 官方概率⚠️。证据 `analysis/d8c_probability_evidence.md` §7；图 354。
- **测试**：无逻辑/测试变更 → **135 项全绿**。

## 78. Round 107（2026-12-28）：E4b 招募自动分解实机闭环（492 field4/5 → 493 autoCost/decomposeNum/newDecomposeItems；137 项测试）

- **协议**：492 `RecruitHero_C2S` field4 `ifAutomaticDecomposition` + field5 `[{1:quality,2:coinType}]`（默认 `[{2,2},{3,2}]` 铜币；改二星帝国币后 `[{2,15},{3,2}]`；关闭 field4=0 无 field5）；493 回 `gainedSkillPoint(3)` 总量、`autoCost(4)`、`decomposeNum(5)`、`newDecomposeItems(13)`。
- **客户端读取（mem21，base 0x25462000000）**：`PopupBox_HeroLotteryShowReward` RefreshUI 0x254689c5600 L726-858：m_LabNumSkill=gainedSkillPoint；autoCost 按 coinType 累加（CT_Copper→铜币标签、CT_Silver→帝国币标签）；显隐由本地设置决定（未勾选→“未设置自动分解”）；`ListItem_HeroLotteryShowRewardCell` InitSkill 0x254689c9a00 L92-178：`newDecomposeItems{itemId,index}`（0 基）匹配→m_PicResolve“已分解”。
- **数值**：`MiscConf.pbin` 行1 field11 `heroConf`（`ResMisc.pb` HeroConf f10/f11）= `heroRecruitAutoCopperCost=50` / `heroRecruitAutoSilverCost=5`（r1412 下拉；r1423 确认弹窗 2星 x5）；技能点沿用 R104 自建还原 `5*2^(q-1)`（q2=10/q3=20，帝国币 ×2）。
- **服务端**：`hero_collect_data.SKILL_ITEM_QUALITY`（85 技能卡）；`hero_recruit.parse_auto_decompose/apply_auto_decompose`（信物/未分解技能卡入包；自动分解扣 50 铜币或 5 帝国币、加技能点、卡不入包；货币不足入包）；`player_data.lord_settings` + userAttr settingInfo(45)；`game_logic` 502→503 echo+552。
- **实机**：铜币 q2 铁壁（图 356）/q3 冲击（图 357）「分解消耗 铜币 50、获得技能点 20/30、已分解」；帝国币 q2 激怒（图 359）「分解消耗 帝国币 5 + 铜币 0、获得技能点 30、已分解、帝国币 1000002089→1000002084」；关闭（图 360）「未设置自动分解、获得技能点 10、铁壁无已分解、入包」；背包 铁壁×1（图 362）；重登后未设置/帝国币保持（图 361）；最终存档 技能点 420→580、铜币 -150、帝国币 -5、20059:1 入包、20048/20054/20056/20058 不在背包。
- **测试**：新增 `test_recruit_auto_decompose_492_493`、`test_lord_setting_502_503_persists_and_user_attr_setting_info`；调整 `test_hero_recruit_and_growth` 固定随机信物数 → **137 项全绿**。证据 `analysis/e4b_auto_decompose_evidence.md`；图 355–362；清单 §BZ。

## 79. Round 108（2026-12-28）：E4c 手动分解技能卡实机闭环（1211 扩展 SKILL_ITEM_QUALITY + 1022/1023 补齐；138 项测试）

- **入口**：背包→点技能卡（铁壁 20059 / 剑盾突击 20043）→右侧「转换技能点」→ `PopupBox_HeroSkillResolve`（默认筛选「稀有信物以下」，4★/5★ 需切「全部信物」）。
- **修复前根因**：客户端「铜币分解」发 **1211** `{1:{1:20059,2:1},2:2}`，服务端 `trans_sacred_to_skill_point` 只认 `SACRED_ITEM_QUALITY`（19000+/22000+）→ `NOT_SACRED_OBJECT` → 客户端弹 `protoId: 1211 errorCode: 1`（图 366/r1453）。
- **数值**：与 R104 信物同表：每张铜币 50 / 帝国币 5；技能点 `5*2^(q-1)`（q2=10/q3=20/q4=40/q5=80）；帝国币 ×2。实机读数：铁壁 q2 可获得 10、5/50；剑盾突击 q4 可获得 40、5/50；帝国币确认“5帝国币 分解信物”（图 367）；q4 铜币先弹史诗确认（图 371）。
- **服务端**：`trans_sacred_to_skill_point` 品质 fallback 到 `SKILL_ITEM_QUALITY`（85 张）；`game_logic` 新增 `1022 DecomposeHeroSkill→1023`（只收技能卡；单测，客户端未走）。
- **实机**：19:36:23 铁壁×1 帝国币分解 → `coin=15 cost=5 gain=20 consumed={20059:1} skillPoints=600`，信物背包 8→7、铁壁消失、顶栏 600 / 帝国币 1000002084→1000002079（图 368）；19:38:41 剑盾突击×1 铜币分解 → `coin=2 cost=50 gain=40 consumed={20043:1} skillPoints=650`，顶栏 650 / 铜币 297562→297512（图 370–372）；存档 `skill_points=650, coins['2']=297512, coins['15']=1000002079`，20043/20059 不在背包。
- **测试**：新增 `test_skill_card_convert_to_skill_points_1211_and_1022`（1211 铜/银、拒绝不改档、1022 正反例、存档重载）→ **138 项全绿**。证据 `analysis/e4c_manual_skill_card_resolve_evidence.md`；图 363–372；清单 §CA。

## 80. Round 109（2026-12-28）：E4 状态拆分纠正 + 全部放入批量 1211 实机 + D17 重置入口调查（138 项测试）

- **E4 状态纠正（监督验收意见）**：原 E4 行把 E4a/E4b 实机与 E4c（1022/1023）、自动进阶未完成项合并成“✅ 功能实机”；现拆为 E4 总 + E4a/E4b/E4c/E4d 五行，E4 总状态改为 **⚠️ 部分功能✅ / 未完成项⚠️**：
  - E4a 信物兑换（1211/1212，含全部放入）：功能实机 ✅ / 官方对照 ⚠️；
  - E4b 招募自动分解（492/493 + 502/552）：功能实机 ✅ / 官方对照 ⚠️（消耗 50/5 为官方 MiscConf 值，技能点公式自建）；
  - E4c 手动分解技能卡（1211 技能卡 2000n；1022/1023 协议）：1211 路径功能实机 ✅；1022/1023 仅协议+单测、未实机；
  - E4d 自动进阶（492 field9/10 → 493 field12）：**功能实机 ✅ / 官方对照 ⚠️**（Round 131 已实机：三星/四星单抽、已进阶 1阶▶2阶/3阶▶4阶；连续招募跳过仅单测、卡/信物等价 1 信物与 rewardId=0 为自建；原“❌ 未做”记录作废）。
- **全部放入批量实机（19:50–19:51）**：背包信物 7/800 → 全部放入 → 可获得 290、帝国币 35（双倍→580）、铜币 350（图 373/r1493）→ 高品确认（图 374）→ 35 帝国币确认（图 375）→ 1211 body 42 字节 5 个 SacredObject（22008×1、22001×2、19003×1、22054×1、22048×2，coin=15）→ `count=7 cost=35 gain=580 skillPoints=1230`；信物背包 0/800（图 376/r1496）；存档 `skill_points=1230`、`coins['15']=1000002044`、`coins['2']=297512`；7 件扣清。
- **D17 调查（未实现，不占位）**：协议 1333/1334、1900/1899、1040/1041、1948/1949、2936/2937；规则文本（等级保留、返还养成信物、新手 100%/其他 80% 技能点、冷却 2h→2h→2h→12h→1天→2天→5天；技能重置返还进阶信物恢复 0 阶、冷却 2h→2h→1天）；入口在 `PopupBox_HeroHistoryN_UGUI`（↺ 英雄简介 m_BtnReset→OnClickResetBtn→PopupBox_Hero_Reset；实机“尚未消耗任何信物”无重置按钮，依赖培养消耗记录，图 377/r1481）、`Menu_HeroSkillDetail`/`PopupBox_HeroSkillLevelUp`（图 378/r1482）；下轮补“培养消耗记录 + resetInfo/GetResetCdTime + 1333/1900 返还与冷却”。
- **测试**：本轮无逻辑/测试变更 → **138 项全绿**。证据 `analysis/e4_status_split_and_batch_resolve_evidence.md`；图 373–378；清单 §CB。

## 81. Round 110（2026-12-28）：D17 英雄重置 1333 实机闭环 + 1346/1563 实现（139 项测试）

- **状态**：D17 ⚠️ 部分功能✅/未完成项⚠️（1333 实机 ✅；1346 技能重置/1563 冷却查询 实现+单测；1346 实机入口未定位）。
- **入口与规则**：英雄页 ↺ → `PopupBox_HeroHistoryN_UGUI`（英雄简介）读 `proto_Hero` 26/27/28 已消耗信物显示「培养消耗」，非空才显示「重置英雄」→ `PopupBox_Hero_Reset` → 1333；`Reset_Hero_Des_1`（等级保留、返还养成信物、新手 100%/其他 80% 技能点、冷却 2h→2h→2h→12h→1天→2天→5天）；`Reset_Skill_Des_1`（返还进阶信物、恢复 0 阶、冷却 2h→2h→1天）。
- **服务端**：`Player.hero_reset_info` + `skill_cost_sacred`；246/1031 记录 `cost_sacred`+`base_star`；1026 记录 `skill_cost_sacred`；`_hero_entry` 输出 26/27/28 且空时发 `*_is_cleared(4026/4027/4028)`（修复 552 合并残留旧培养消耗）；`hero_reset()`（2056/2057/帝国币自建1000/冷却 RESET_CD/券不足 RESET_ITEM_NOT_ENOUGH）；`hero_skill_stage_reset()`；`reset_cd_time()`；`game_logic` 新增 1563→1564、1333→[552,1334]、1346→[552,1347]。
- **实机（20:01–20:05）**：存档补记曹操(18) `base_star=4, cost_sacred={'19018':2}`（消耗记录逻辑由单测覆盖）；英雄简介显示 培养消耗 曹操信物×2 + 无损重置(灰)/重置英雄(黄)（图 379/r1510）；点重置英雄 → `1563 body=08001801` → cdTime=0 → `PopupBox_Hero_Reset`（图 380/r1511）；点“重置”（2056×1）→ **1333 body=08121001** → `ResetHero hero=18 star=5->4 refund={19018: 2} paid={'item': 2056} resetCnt=1 coolingSec=7200`；存档 2056 1→0、19018+2、star=4、level=30 保留、reset_info={heroResetCnt:1,heroCoolingEnd:...}；修复 is_cleared 后重登：曹操 4★（图 382/r1515）、英雄简介“尚未消耗任何信物”+按钮消失（图 383/r1517；修复前旧值残留图 381/r1512）。
- **测试**：新增 `test_d17_hero_reset_and_skill_stage_reset` → **139 项全绿**。证据 `analysis/d17_hero_reset_evidence.md`；图 379–383；清单 §CC。

## 82. Round 111（2026-12-28）：D17 补强——2057 无损重置实机 + 1563 冷却查询实机 + 1346 入口调查（139 项测试）

- **2057 无损重置实机**：存档补记孙武(14) `base_star=4, cost_sacred={'19014':1}` + 2057×1；英雄简介显示「培养消耗 孙武信物×1」+ 无损重置（可用）/重置英雄（图 384/r1520）；点无损重置 → `1563 body=18020800`（type=0,resetCnt=2）→ **`cdTime=6848`**（冷却查询实机）→ 无损弹窗（图 385/r1521，2057×1，“…重置后不会触发冷却时间”）→ 点「无损重置英雄」→ **1333 `body=1801080e`**（heroId=14,useNoLoseItem=1）→ `ResetHero hero=14 star=5->4 refund={19014: 1} paid={'item': 2057} resetCnt=1 coolingSec=0`；2057→0、19014=1、孙武 4★、等级 30、`hero_reset_info` 不变（未触发新冷却）；简介即时清空“尚未消耗任何信物”（图 387/r1523）。
- **服务端修正**：`hero_reset` 的 2057 分支不增加 heroResetCnt/不改 heroCoolingEnd（按文本“重置后不会触发冷却时间”）；单测增 2057 用例 → **139 项全绿**。
- **1346 调查**：`PopupBox_HeroSkillLevelUp.OnClickHeroSkillDetail`（0x3b52582c300）由 `m_BtnDetail`/`m_BtnL` 触发 → `Menu_HeroSkillDetail`；画面按钮/`m_BtnRefresh→OnClickResetBtn` 弹窗流程未定位 → 1346 仍仅单测未实机；`skill_cost_sacred={'200065':{'22065':1}}` 留档。
- **最终存档**：`skill_points=1230`、`coins['15']=1000002044`、2056/2057 均无、`19014=1`、`19018=2`、曹操/孙武/腓力四世均 4★、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599315}`。证据 `analysis/d17_hero_reset_evidence.md` §7；图 384–387；清单 §CD。

## 83. Round 112（2026-12-28）：D17 冷却单位修正（毫秒→秒）+ 冷却中无券 UI 实机 + 1346 入口再调查（139 项测试）

- **发现/修正**：R111 后 `heroCoolingEnd` 存毫秒，客户端按秒与 serverUTCTs 相减 → 重置弹窗显示“20794770天 03:06:44后免费重置”（图 389/r1543）；改为**秒级时间戳**（`hero_reset`/`hero_skill_stage_reset`/`reset_cd_time` 全部统一；单测断言改 `> int(time.time())`；存档旧值 ÷1000 迁移为 1798466599）。
- **实机（20:14–20:17）**：种子 腓力四世(16) `base_star=3, cost_sacred={'19016':2}`、无 2056/2057；英雄简介显示 培养消耗 腓力四世信物×2 + 无损重置(灰)/重置英雄(黄)（图 388/r1542）；点重置英雄 → `1563 -> cdTime=6491` → 弹窗（修正前异常；图 389/r1543）；修正后重登 `cdTime=6378` → 弹窗 **“01:46:14后免费重置”**，冷却中无券：左「重置」券图标 0 禁用、右「免费重置」灰（图 390/r1550）。
- **1346**：`m_BtnDetail` 位于 IsGlobal/GetHeroUnlockReplaceSkill 分支，实机技能页多个位置点击均未打开 `Menu_HeroSkillDetail`；1346 仍仅单测。
- **存档**：`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}`、`skill_cost_sacred={'200065':{'22065':1}}`、`skill_points=1230`、`coins['15']=1000002044`、2056/2057 空。证据 `analysis/d17_hero_reset_evidence.md` §8；图 388–390；清单 §CE。

## 84. Round 113（2026-12-28）：D17 收尾——真实 246 写入消耗记录 + 1346 入口最终结论 + D13 进阶面板勘查（139 项测试）

- **真实 246 进阶写入消耗记录（非种子，20:19:22）**：R110 重置后曹操 4★、背包 19018×2；英雄页星级「+」(1832,270) → `Menu_HeroUpStarN`（图 391/r1563：一阶~五阶链、进阶需求 曹操信物 2/2、单个「进阶」按钮）→ 点「进阶」→ **246 `body=10050812`** → `HeroStarUp hero=18 star=4->5 item=19018 cost=2 left=0` → “进阶成功”（图 392/r1564）；存档 `19018` 空、曹操 5★、**`base_star=4, cost_sacred={'19018':2}` 由真实 UI 246 自动写入**；↺ 英雄简介显示 **培养消耗 曹操信物×2（满阶）**（图 393/r1565）→ 246→cost_sacred→英雄简介链路真实可用。
- **1346 最终结论**：`PopupBox_HeroSkillLevelUp` RefreshUI 中 `m_BtnDetail` 在 IsGlobal=true 时隐藏、IsGlobal=false 仅在可替换技能分支显示；本服英雄不满足 → 实机多点点击无响应、`Menu_HeroSkillDetail` 未打开 → 1346 无真实请求，保持单测；`skill_cost_sacred` 留档。
- **D13 勘查**：`Menu_HeroUpStarN` 面板仅「进阶」按钮（246）；未见一键升星 490/升红 1031/合成 244 入口 → D13 仍 ⚠️。
- **存档**：曹操 5★（真实 cost 记录）、孙武/腓力四世 4★、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}`、`skill_cost_sacred={'200065':{'22065':1}}`、`skill_points=1230`、`coins['15']=1000002044`；本轮无逻辑变更 → **139 项全绿**。证据 `analysis/d17_hero_reset_evidence.md` §9；图 391–393；清单 §CF。

## 85. Round 114（2026-12-28）：D17 免费重置路径实机（冷却结束）+ H3 里程碑入口调查（139 项测试）

- **免费重置实机（20:27）**：存档把 `heroCoolingEnd` 设为过去；腓力四世(16) 4★、种子 cost_sacred={'19016':2}、无 2056/2057；点重置英雄 → **`1563 type=0 resetCnt=2 -> cdTime=0`** → 弹窗“重置后冷却00秒”：右按钮先“6秒”倒计时（图 394/r1572）→ 变 **「免费重置」高亮**（图 395/r1573）、左「重置」灰 → 点免费重置 → **1333 `body=08101000`**（heroId=16、无支付）→ `ResetHero hero=16 star=4->3 refund={19016: 2} paid={} resetCnt=2 coolingSec=7200`；19016 0→2、4★→3★、等级 30 保留、`hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}`（新冷却 2h）。→ **1333 四路径全部实机**（2056 券/2057 无损券/免费重置/帝国币仅单测）；1563 三态 0/6491→6378/0 实机。
- **H3 调查**：成长里程碑/天下大势 UI 为 `Menu_Event_TXDS`，入口 `HudCommonRTBtn_TXDS`（`m_BtnTXDS→BtnTXDSOnClick→milestone:OpenMenuView`），显隐依赖赛季 `GSS_Open`/结算时间/`milestoneOpenTimeConfData{balanceTime}` 与 `closeTime`；主城 HUD 未见该按钮；`Menu_EmpireMileStone` 属回归系统（NFUE_ReturningPlayer）；682 MilestoneNtf 与 userAttr.milestoneInfo(62) 已下发；H3 仍未打开/未验。
- **存档**：曹操 5★（真实 cost）、孙武 4★、腓力四世 3★、艳后 3★；`19016=2`、`19018` 空、2056/2057 空；`hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}`；`skill_cost_sacred={'200065':{'22065':1}}`；`skill_points=1230`、`coins['15']=1000002044`；本轮无逻辑变更 → **139 项全绿**。证据 `analysis/d17_hero_reset_evidence.md` §10–§11；图 394–396；清单 §CG。

## 86. Round 115（2026-12-28）：E3 通用道具扩展——铜币道具（type=79）+ 领主发展方略点数道具（type=80）实机（141 项测试）

- **铜币道具实机（20:35；客户端冷启动 pid 59234）**：主城展开菜单→背包；选中「1000铜币」×2（图 397/r1582：使用后获得铜币、使用数量 2/2、使用按钮）→ 点使用 → **178 `100208e036`**（{1:7008,2:2}）→ `UseItem id=7008 number=2 -> ok (copper-coin)`；背包条目消失、顶部铜币 **29.7万→29.9万**（图 398/r1583）；再选「50000铜币」×1 → 使用 → 二次确认“确认使用道具 50000铜币”→ 确定 → **178 `100108ad38`** → `UseItem id=7213 number=1 -> ok (copper-coin)`；顶部铜币 **29.9万→34.9万**（图 399/r1585，两件铜币道具均消失）；存档 `coins['2']` 297513→**349513**、`resources['7'].stock` 同步（**铜币镜像**：`settle_resources`/重载以资源 #7 stock 回写 coins[2]，故两处都要加）、`items['7008']/['7213']`→0。
- **领主发展方略点数道具实机（20:37:40 / 20:39:18；服务端 20:37 重启载入新代码）**：基线未实现时选「技术点数」→使用 → 178 `10ac980108e40f` 被拒 `ITEM_USE_UNSUPPORTED`、客户端弹“protoId: 178 errorCode: 1”（图 400/r1586）。实现后：2020 技术点数×19500 → 178 `10ac980108e40f` → `ok (lord-skill-point)`（道具消失，图 402/r1589）；2021 文化点数×19500 → 178 `10ac980108e50f` → `ok (lord-skill-point)`；存档 `lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`；主城展开菜单→**发展方略**→`Menu_NationalStgyMain`：技术改良页顶栏 **1.95万**（图 403/r1592）、文化发展页 **0→1.95万** 且树节点点亮（图 404/r1593 → 图 406/r1599）。
- **服务端**：`player_data.py` 新增 `COPPER_ITEM_REWARDS`（6681/6682/7007/7008/7009/7213/7215）与 `LORD_SKILL_POINT_ITEMS`（2020/2021/2022→tech/culture/focusSkillPoints）；`use_item` 分支处理并返回 `copper-coin` / `lord-skill-point`；`Player.lord_skill_points`；`_lord_skill_info` 输出 techSkillPoints(6)/cultureSkillPoints(7)/focusSkillPoints(8) 作为 `_lord_info.lordSkillInfo(3)` 随 552 下发（客户端 `LordDataCtrl` 读取）。
- **测试**：新增 `test_use_item_178_copper_coin_items_consume_and_add_copper`、`test_use_item_178_lord_skill_point_items_add_points_and_emit_lord_skill_info` → **141 项全绿**。
- **新清单项 H11 发展方略**（⚠️ 仅点数池+展示）：`Menu_NationalStgyMain` 可开、顶栏点数正确；点 1000 阈值节点/标签无 UIName/无 C2S，改良二选一/激活、重置按钮、树效果未做。
- **存档**：`items` 2020/2021/7008/7213 均为 0；`coins['2']=349513`；`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`；英雄/装备等其余存档不变。
- 证据 [e3_item_use_evidence.md](</D:/Codes/重返帝国测试服/analysis/e3_item_use_evidence.md>) §7；清单页眉/E3/H11/I1/I3 + §CH；截图 397–406；update-record §111。

## 87. Round 116（2026-12-28）：H11 领主发展方略闭环实机——260 学习（同级互斥/跨层前置）+ 256 重置（200 帝国币）+ is_cleared 修复（143 项测试）

- **协议定位**：精确点节点图标（如 (798,369)）→ `PopupBox_NationalStgyLearn`（图 407/r1611：野外集训 全兵种训练速度 +10%/战斗力+1000）；「发展文化」→ `PopupBox_Common2_h` 确认“发展该文化后将无法发展同级其他文化”（图 408/r1612）；「确定」→ **260 `08c5d5031000`**（{1:60101,2:0}）。「重置」→ `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 200帝国币 重置文化？”（图 413/r1632）→「确定」→ **256 `0802`**（{1:2 文化}）。对应 `SetSkillGroup_C2S_Msg{1:skillId,2:isFull}` / `ResetSkillGroup_C2S_Msg{1:type}`。
- **配置**：`LordSkillBaseConfigData.pbin` 59 行中的 40 个方略节点（技术 50101–51002 / 文化 60101–61002，10 层×2 选 1，门槛 1000/3000/6000/10000/15000/20000/25000/30000/40000/50000，点数累计不消耗）；固化 `server/lord_skill_data.py`（含 attr/value/power 与名称/描述）。
- **服务端**：`Player.lord_skill_learned`；`learn_lord_skill`（SKILL_NOT_FOUND/ALREADY_LEARNED/POINTS_NOT_ENOUGH/TIER_ALREADY_CHOSEN/PRE_SKILL_NOT_LEARNED）；`reset_lord_skill_group`（SKILL_TREE_INVALID/NOTHING_TO_RESET/COIN_NOT_ENOUGH；扣 200 帝国币、清该树节点、点数不变）；`_lord_skill_info` 下发 `skillTreeGroup(5)`（proto_TechSkill id/level/isEffet）+ `techLevel(9)/cultureLevel(10)`（自建：按门槛推导层数）；`game_logic` 新增 256→`[552,257]`、260→`[552,261]`。
- **552 合并陷阱与修复**：首次 256 重置后顶栏帝国币已扣（1000002044→1000001844）但树上旧 ✓ 仍在（图 414/r1636）——repeated 字段空列表不清缓存。修复：`_lord_skill_info` 先发 `skillTreeGroup_is_cleared(4005)=true` 再写当前节点；重连后 ✓ 清除（图 415/r1637），二次重置 ✓ **原地消失**（图 417/r1640）。
- **实机闭环（20:41–20:51；客户端 pid 59234；服务端 20:46/20:49/20:50 重启）**：60101 学习 → 60101 ✓、60102 变灰、「已发展该文化」（图 409/r1624）；层 2 60201「战时急救」→ 双 ✓（图 411–412/r1628、r1630）；重置扣 200 帝国币清空（silver 1000002044→1000001844）；改选同级另一项 60102「空间管理」→ ✓（图 416/r1639）；二次重置 → silver 1000001644、✓ 清空；切技术改良页签发展 50101「攻城掠地」→ ✓ +「已改良该技艺」（图 418/r1642）。存档 `lord_skill_learned={'50101':1}`。
- **测试**：新增 `test_lord_skill_260_learn_tree_exclusivity_and_lord_skill_info`、`test_lord_skill_reset_256_clears_tree_and_costs_silver` → **143 项全绿**。
- **残留（H11 仍 ⚠️）**：节点数值效果（训练速度/训练数量/治疗速度/资源点攻防/产量/战斗力）已存配置但未接入训练/战斗/产量/势力公式；`isFull` 语义未知（实机恒 0）；techLevel/cultureLevel 自建；focus/传承点数树无配置未做；技术树重置（256{1}）仅单测；“今日不再提醒”为客户端行为。
- 证据 [h11_national_strategy_evidence.md](</D:/Codes/重返帝国测试服/analysis/h11_national_strategy_evidence.md>)；清单页眉/H11/I1/I3 + §CI；截图 407–418；update-record §112。

## 88. Round 117（2026-12-28）：H11 节点数值效果接入——训练速度/屯兵上限/城市产量/战斗力 + buffer 下发，实机产量对账（144 项测试）

- **效果解码**：`LordSkillBaseConfigData` 每节点效果 = {attr(buffer id), value, power}：3000 训练速度（60101 +0.10）、3012 屯兵上限（60102 +1000，与服务端 `BUFFER_ID_ARMY_TRAININGCAPACITY` 同 id）、1089/1090/1091/1092 城市产量（50201 农耕食物 +8000/时、50202 木材、50501 石头、50502 黄金）、power 每节点 +1000（战斗力）。
- **服务端**：`lord_skill_learned_nodes/lord_skill_attr_sum/lord_skill_power_bonus/lord_skill_production_rate_bonus`；`start_soldier_training`（single_ms ÷(1+加速)：精锐剑士 5000→4545ms；屯兵上限 6000+attr3012）；`settle_resources`/`build_resource_attr`（rate + 每小时加成/20：食物/石头 360→760；新增 `resources_is_cleared(4003)`）；`_power_info`（totalPower + 每节点 1000）；`_client_buffer_cache`（已发展节点 attr/value 叠加为 buffer：3012=7000、3000=0.10、1089=8000.0 等）。
- **单测**：`test_lord_skill_effects_training_production_power_and_buffers`（buffer 3012 7000/6000、6995+5 可/不可训练、60101 single_ms 4545 vs 5000、efficiencyPerSec 760/360、结算 1h 食物/石头 +15200 其余 +7200、totalPower +2000、重置归零）→ **144 项全绿**。
- **实机（20:56–21:00；客户端 pid 59234；服务端 20:56/20:58 重启）**：技术改良第 2 层 50201 农耕弹窗（图 419/r1651：每小时食物产量 +8000、战斗力 +1000）→ 260 `089988031000` → `learned (total=2)`、存档 `{'50101':1,'50201':1}`（图 420/r1652）；**存档 tick 对账**（last_settle 差 60096ms）：食物 +253.8 ≈ **15200/时**、木材/石料/黄金各 +120.1 ≈ 7200/时 → +8000/时 真实生效。
- **边界（如实）**：主城 HUD “+N/h” 文案仍 +7200（图 421/r1655）——客户端本地计算，不读服务端 `efficiencyPerSec`，也不随 buffer 1089/4003 清缓存变化；60101 训练速度、60102 屯兵上限缺训练面板实机对照（本轮尝试点主城建筑开 `Menu_SoldierTraining` 未命中兵营）；战斗力 +1000 已计入 totalPower（单测）但 UI 展示位未定位；其余节点 attr（资源点/蛮族攻防、治疗、理财、采集、全产量% 等）未接入对应系统。
- 证据 [h11_national_strategy_evidence.md](</D:/Codes/重返帝国测试服/analysis/h11_national_strategy_evidence.md>) §8；清单页眉/H11/I1/I3 + §CJ；截图 419–421；update-record §113。

## 89. Round 118（2026-12-28）：H11 训练面板实机对照——60102 屯兵上限 → buffer 1253 修复 + 155 入队 1000；HUD 产量根因定位（144 项测试）

- **训练面板入口**：冷启动 → 主城点剑士营 (1000,625) → 建筑面板（升级/训练/改造/移动，图 422/r1660）→ 点「训练」(1307,554) → `Menu_SoldierTraining`（图 423/r1661）：已有 3600 精锐剑士 + 800×3 = 6000 满编，显示“士兵总数已达当前屯兵上限：6000”+「提升屯兵上限」。（从发展方略返回后镜头偏移/单击不响应；坐标仅冷启动稳定。）
- **60102 失效→修复**：学 60102 空间管理（260 `08c6d5031000` → learned total=3，图 424/r1663）后，仅发 `3012=7000`（含 `buffer_is_cleared(4001)`）时冷启动面板仍 6000（图 425/r1674）。**根因：面板“屯兵上限”绑定累积士兵上限 buffer 1253**（基础 6000），非 3012。修复：`_client_buffer_cache` 把 attr3012 加成同额同步到 1253（1253 6000→7000、3012=7000），并加 `buffer_is_cleared(4001)=true` 清缓存；单测补 1253 断言（144 项全绿）。
- **修复后实机（21:12 冷启动 pid 64741）**：面板解锁——数量 1000、消耗 10万食物、「01:23:20 训练」（图 426/r1675；1000×5000ms=5000s）→ `155 10e80718072000280008abce9430` → `SoldierTraining queued queue=5 building=7 soldier=101001003 number=1000 cost={2: 100000} single_ms=5000`；食物 1528814→1428814；主城剑士营气泡「训练中 01:23:02」（图 427/r1677）。
- **HUD 产量根因（mem22 反汇编）**：`UI/Pan_TopNCommonL.lua 0x3b5207b5480` 从 `resources[].efficiencyPerSec` 汇总输出；`Module/PlayerBaseInfo/PlayerResCtrl.lua 0x3b51cd82780` 城内输出 = `commonEfficiency + efficiencyPerSec×GetPeasantWorkCnt + buildingEfficiency + raidResourceLandEfficiency`（铜币 `GetCopperEfficiencyPerSec_City`，城外 `0x3b51cd82800`）。服务端发 760 且结算 15200/时，HUD 仍 +7200 → 客户端取数/缓存待续。
- **未实机**：60101 训练速度（+10%→4545ms）因与 60102 同级互斥且兵力满 6000 无法 A/B（仅单测）；战斗力 +1000 展示位未定位。
- 存档：`lord_skill_learned={'50101':1,'50201':1,'60102':1}`、`coins['15']=1000001644`、`soldier_train_queue=[{queue_type:5, soldier_id:101001003, soldier_num:1000, single_ms:5000}]`、食物 ≈142.9 万。
- 证据 [h11_national_strategy_evidence.md](</D:/Codes/重返帝国测试服/analysis/h11_national_strategy_evidence.md>) §9；清单页眉/H11/I1/I3 + §CK；截图 422–427；update-record §114。

## 90. Round 119（2026-12-28）：H11 60301 英雄理财实机（铜币 421/时对账）+ D10 心愿勘查（历史：当时误判配置缺失；R142 更正为配置存在/本服未接入）（145 项测试）

- **H11 60301 英雄理财**：`LORD_SKILL_FINANCE_HERO_ATTR=1324`；`lord_skill_copper_hour_bonus(p)` = 30×已招募英雄数；`lord_skill_production_rate_bonus(rid=7)` 并入铜币产量（`settle_resources`/`build_resource_attr` 统一调用）；60302 内政理财（内政官体系未实现）不加成；单测 +1 → **145 项全绿**。
- **实机（21:16；客户端 pid 64741；服务端 21:15 重启）**：文化发展树学 60201 战时急救（图 428/r1682）→ 260 `08a9d6031000` → learned(total=4)；学 60301 英雄理财（图 429/r1684：每个英雄增加铜币产量 +30、战斗力 +1000）→ 260 `088dd7031000` → learned(total=5)；存档 `{'50101':1,'50201':1,'60102':1,'60201':1,'60301':1}`（图 430/r1685）。
- **存档 tick 对账（21:17，last_settle 推进 54360ms）**：铜币资源 #7 349515.517→349521.874（+6.357）→ **≈421/小时** = 1 + 30×14 英雄（精确吻合）→ 理财效果真实生效。
- **D10 心愿勘查（历史：当时误判配置缺失；R142 更正为配置存在/本服未接入；R144 已接入，见 §115）**（**R142 更正**：官方配置与 26 个心愿池行 319..549 实际存在于 story-1004，此前只搜 dev_cfg/device_pbin 故误判“无表”；R144 已接入；见 §113/§115）：协议 2199 `ChooseRecruitWish_C2S` / 2205 `GetWishRecruitActiveReward_C2S`；`HeroLotteryNet` `Req_ChooseRecruitWish_A2S(poolId,slots)`；`Menu_HeroLotteryMain_UGUI.OnClickWishBtn2`（0x3b51ce7e580）依赖 `showCfg.wishControl` 与 `GetWishCfgByPoolId`（wishCfg nil 即 fail）；全表搜索仅协议 tba 命中、当时误判无心愿配置表（历史；R142 更正为 story-1004 有表；R144 已接入）→ 当时心愿 UI 不可开；D10 心愿当时 ❌（R144 已接入，见 §115），奖池推荐留待后续。
- 存档：`lord_skill_learned={'50101':1,'50201':1,'60102':1,'60201':1,'60301':1}`、`coins['15']=1000001644`、铜币 ≈349522（421/时增长中）、训练队列 1000 精锐剑士进行中。
- 证据 [h11_national_strategy_evidence.md](</D:/Codes/重返帝国测试服/analysis/h11_national_strategy_evidence.md>) §10；清单页眉/D10/H11/I1/I3 + §CL；截图 428–430；update-record §115。

## 91. Round 120（2026-12-28）：C4 训练加速再调查——config 原值 48/240（非缺失）、守卫/取数重读、MiscConf 热更实验已回滚（145 项测试，净变更 0）

- **实机（21:24–21:25；客户端冷启动 pid 1851；训练队列 1000 精锐剑士进行中）**：剑士营建筑面板出现「加速」项（图 431/r1692；点它仅关面板无弹窗）；`Menu_SoldierTraining` 进行中（已有 3760/训练中 840/剩余 01:10:00，图 432/r1695）点底部「加速」(1495,991) → 仍弹红字“今日可用加速不足，无法加速”（图 433/r1696），无 454。
- **代码重读（mem22）**：`SystemConfigDataCenter 0x3b51cd8de00` maxHour=`miscConfList[1].soldierMiscConf.maxAllowedSpeedHourPerDay`、`0x3b51cd8de80` used=`cityQueueInfo.usedTrainSoldierSpeedTimeDayLimit`、`0x3b51cd8df80` tech=`innerCity.techMaxAllowedSpeedHourPerDay`；`PopupBoxUIUtil.ShowSpeedUpPopupBox 0x3b51a9fe800`：`usedHour=ceil((usedTrainSoldierSpeedTimeToday or 0)/1000)`（更正 R100 的 /3600000）、`remain==0`→提示、否则 `GetItemSpeedUp(IST_Speedup_Train)`→`PopupBox_SpeedupSoldier`。`proto_CityQueueInfo` 无 `usedTrainSoldierSpeedTimeToday`（只有 11/12/13/21）且服务端未发 → usedHour=0；6003×12 在包。
- **更正 R100 推断**：`analysis/ResMisc.pb` 解析字段号（MiscConf.soldierMiscConf=6→SoldierMiscConf.maxAllowedSpeedHourPerDay=8 float；innerCity=2→MiscInnerCityConf.techMaxAllowedSpeedHourPerDay=4 float）；设备原始 `MiscConf.pbin`（5893B，12-26 安装）与 analysis 副本均有 **48.0 / 240.0** → 配置原本有值，不是“缺失=0”。
- **实验与回滚**：曾构造 `MiscConf_replace.pbin`（追加 field8/field4）经 1379 热更（overlay 5896B、`update finish file length>>>3`）但冷启动仍被拦 → 方向错误，已全部回滚（删 hotfix/生成脚本/设备 overlay；`HOTFIX_FILES` 与登录断言恢复 2 项；服务端重启）。145 项测试全绿，**本轮净代码变更 0**。
- C4 仍 ❌；下一步查 `mgr.cfg:GetMiscConf()` 生成/命名与 `miscConfList[1].soldierMiscConf` 可达性。
- 证据 [c4_training_speedup_evidence.md](</D:/Codes/重返帝国测试服/analysis/c4_training_speedup_evidence.md>) §6；清单页眉/C4/I1/I3 + §CM；截图 431–433；update-record §116。

## 92. Round 121（2026-12-28）：H11 50401 野性呼唤接入打野有效战力 + HUD 产量“客户端本地计算”定论（146 项测试）

- **服务端（hero_hunt.py）**：`LORD_SKILL_BRUTE_ATTACK_ATTR=20800`；`effective_attack_power` = `team_power × (1 + attr20800)`（50401 攻打蛮族攻击 +20%；自建规则：本服怪物战斗均视为攻打蛮族）；`resolve_hunt` / 1327 出征预估 / 行军 `teamPower` 改用有效战力；50402 不接线；单测 +1 → **146 项全绿**（`test_lord_skill_50401_brute_attack_boosts_hunt_power`）。
- **实机学习（21:34–21:35；客户端 pid 2908）**：技术改良 50301 安抚（`260 100008fd8803`，total=6）→ 50401 野性呼唤（图 434/r1704：攻打野外蛮族时攻击 +20%、战斗力 +1000；`260 100008e18903`，learned total=7）；存档 learned 7 节点。
- **实机打野（未完成，如实）**：进世界→`PopupBox_Search`（图 435/r1709“当前最高可挑战 30级”）→`1042` 搜索聚焦 3 级怪（图 436/r1712）→ 点怪徽标/本体均未发 `990 GetWorldEntityDetail`（无 CS/UIName/Lua 报错）→ 无 1326/1327/1182 战力对照；50401 加成仅单测+服务端验证。
- **HUD 产量定论实验**：停服改存档食物 rate 360→400（叠加 50201 → 服务端发 eff=800、结算 16000/时），冷启动后 HUD 仍 +7200（图 437/r1700）→ “+N/h” 纯客户端本地计算、不读效率字段；已恢复 rate=360；R117 遗留问题收口为显示层边界。
- 存档：learned 7 节点、`coins['15']=1000001644`、`resources['2'].rate=360`、训练队列 1000 精锐剑士进行中。
- 证据 [h11_national_strategy_evidence.md](</D:/Codes/重返帝国测试服/analysis/h11_national_strategy_evidence.md>) §11；清单页眉/H11/I1/I3 + §CN；截图 434–437；update-record §117。

## 93. Round 122（2026-12-28）：H11 60401 背水一战等攻击加成接入 + 实机打野链路打通（1327/1182 A/B 28055→30393）+ 50501 采石术产量

- **服务端（hero_hunt.py）**：`LORD_SKILL_HUNT_ATTACK_ATTRS=(20800,21200,20200,20000)`；`effective_attack_power` = `team_power × (1 + 可适用攻击加成之和)`（50401 野性呼唤 +20%、60401 背水一战 +10%（自建规则：本服无免战系统→恒不处于免战）、60601 独立作战 +10%（本服打野为单人出征）、61001 力量训练 +10%）；防御类/组队 60602/资源点 50101/描述空 50801-50802 不接线。单测 +1 → **147 项全绿**（`test_lord_skill_more_attack_nodes_boost_hunt_power`）。
- **实机学习（22:34–22:37；冷启动客户端 pid 7238）**：灌溉术 50701 被服务端按门槛 25000 拒 `POINTS_NOT_ENOUGH`（260 `088d8c031000`，图 438/r1729：客户端 `protoId: 260 errorCode: 1`）→ 学 **50501 采石术**（tier5，260 `08c58a031000`，total=8，图 439/r1733：每小时石头产量 +8000、战力 +1000）→ 学 **60401 背水一战**（culture tier4，260 `08f1d7031000`，total=9，图 440/r1737：「不处于保护状态时攻击 +10%」、战力 +1000）；点数各 19500 不变；存档 9 节点。
- **50501 产量对账**：`build_resource_attr` 石头 eff 360→760（15200/时）；`settle_resources` 60s：食物/石头 +253.3、木/金 +120.0；铜币 eff 21.05（421/时）。
- **实机打野链路打通（关键：冷启动后从主城正常进世界；此前重连/非冷启动状态点怪与搜索选中均无反应）**：主城 (62,950) → 世界（等 `PopupBox_Video` 自动结束约 22s）→ 放大镜 (222,875) → `PopupBox_Search` → 搜索 (663,652) → `1042→1043` → 自动弹出「稀有蛮族 0/5＋攻击 15」（图 441/r1744、447/r1753）→ 攻击 (1343,281) → `1326→1327`、`Menu_MarchFloat`（图 442/r1745、448/r1757）→ 出征 (1636,980) → `PopupBox_MarchConfirm`（图 443/r1746）→ 确定出征 (719,808) → 「强行出征」3s 倒计时（图 444/r1747，点 719,800）→ 舰船装配提醒（图 445/r1748、449/r1758）→ 坚持出征 (719,787) → `1182` → `1183` → 12s 后到点结算。
- **A/B 实机对照（同存档、同队 [14,18,16]、1,749 兵、base=23379）**：R121 代码（仅 50401）1327 field2=**28055.0**、`HeroMarch START(1182) power=28055`（×1.2；22:40:05，22:40:18 won；items 2020/2021/7003=500/500/30，铜币 +3000；图 446/r1750）→ R122 代码（50401+60401）1327=**30393.0**、`HeroMarch START power=30393`（×1.3；22:46:18，22:46:30 won；items 1000/1000/60；铜币 +3000；图 450/r1760）；1327 hex `15002edb46`→`150072ed46`。
- **存档**：items 2020/2021/7003=1000/1000/60；`coins['2']=356143`、`coins['15']=1000001644`；英雄 14/18/16 均 Lv30（exp 0）；`hunt_state.json` kills `{211:3}`、dead `["9100000001"]`；`lord_skill_learned` 9 节点（tech 50101/50201/50301/50401/50501 + culture 60102/60201/60301/60401）。
- **发现/待查**：界面门槛标签 tier5/6=13000/16000、tier7/8/9=19000/22000/25000 与配置 field16（15000/20000/25000/30000/40000）不一致（图 451/r1732）；服务端仍按 field16 校验。搜索后自动弹面板偶发失败（22:43:49 一次），重新冷启动可复现。
- **未完成（如实）**：60101 训练速度仍仅单测；60601/61001 需 20000/50000 点不可学（仅单测）；防御类/组队/资源点/采集/城墙/寻访/领地类节点未接线；「战力 +1000」展示位未定位；打野无真实战斗动画（G4/G5 口径不变）；C4 训练加速仍 ❌。
- 证据 [h11_national_strategy_evidence.md](</D:/Codes/重返帝国测试服/analysis/h11_national_strategy_evidence.md>) §12；`analysis/r122_hunt_power_ab_server_log.txt`；清单页眉/H11/I1/I3 + §CO；截图 438–451；update-record §118。

## 94. Round 123（2026-12-28）：G8 打野体力（lordEnergyInfo）消耗/恢复/不足拦截 实机闭环

- **客户端模型（mem22）**：`LordDataCtrl.GetEnergyNowFloat`（0x3b51cf4fa00 L351-372）= `energy + (serverUTCTsInMs-lastEnergyIncTime)/1000/GetEnergyOnePointCostSecond()` 封顶 `GetEnergyMax()`（`GetLvUpdateConfig(level).maxEnergy`，0x3b51cf4fb00 L378-386）；`LordLvUpdateConfigData` 列 4 `maxEnergy`=100（全等级）；恢复秒数定义不可反汇编 → 360s/点自建；消耗 `ceil(level/2)` 自建（与面板 Lv15→8、Lv30→15 一致；`PlayerMarchConf.consumeEnergyNumber=5` 未采信）。
- **服务端**：`player_data.Player` 新增 `lord_energy=100`/`lord_energy_inc_ms=0`；`LORD_ENERGY_MAX=100`、`LORD_ENERGY_RECOVER_SEC=360`；`lord_energy_now`/`spend_lord_energy`/`add_lord_energy`；`_lord_info` 下发 `energy` 与 `lastEnergyIncTime`；`hero_hunt.monster_energy_cost`；`game_logic` 1182/982 先扣、不足拒绝（1183 ret=1 / 983 error_code=1）、行军未成立退款（日志 `HeroHunt ENERGY spend/refund/INSUFFICIENT_ENERGY`）。
- **单测 +1 → 148 项全绿**：`test_lord_energy_spend_recover_and_march_deduction`。
- **实机（23:11–23:15；冷启动客户端 pid 12427；服务端 23:10 重启）**：`1042→1043 (775B)` 4 怪全活（9100000001 22:46:30 被杀、23:11:56 仅观察到已复活；刷新 300s 为自建规则，边界见 §96）→ `1326→1327 (80B)` field2=30393.0 → `Menu_MarchFloat`（图 452/r1761：行军 00:00:12、消耗体力 15）→ 确定出征/强行出征/舰船提醒 → 23:12:40.766 `1182` → **`HeroHunt ENERGY spend=15 left=85 target=9100000001 conf=211`** → `HeroMarch START(1182) march=9700773877667 power=30393`；存档 `lord_energy=85`、`inc=1798470760766`；23:12:53.358 `arrived won=True exp=600 items={2020:500,2021:500,7003:30} copper=3000`（图 455/r1765）；items 1500/1500/90、coins['2']=359328、kills {211:4}。
- **体力不足实机**：停服改存档 energy=5 → 重启冷启动 → `1042→1043 (592B)`（3 怪）→ 面板「攻击 15」**置灰**（图 453/r1767）→ 点攻击**无 1326、不弹 Menu_MarchFloat**（图 454/r1768）→ 客户端按服务端 energy 自行拦截；服务端不足拒绝另有单测（1183 ret=1、不发兵、退款）。
- **恢复**：实机未等满 6 分钟；数据层 `inc+359999ms→85`、`+360000ms→86`、`+720000ms→87`；单测覆盖封顶 100 清锚点。
- **收尾存档**：恢复 `lord_energy=85`、`lord_energy_inc_ms=1798470760766` 并重启服务端；kills `{211:4}`、dead `["9100000001"]`、marches `[]`、items 1500/1500/90、coins['2']=359328、coins['15']=1000001644、heroes 14/18/16 Lv30、learned 9 节点。
- **C4 再查（无净变更，仍 ❌）**：`MiscConf` 字段/`tmerge`（仅 patch outsideConf.48=700）/`ShowSpeedUpPopupBox` 守卫/`GetSoldierMaxAllowedSpeedHourPerTime` 兜底 0 均未能解释 `maxHour=0`；发展方略等 Module UI 脚本不在 mem6–mem22，无法继续反汇编；门槛显示差异仍待查。
- **未完成（如实）**：体力购买（LordEnergyPurConfigData 10/20/30 档、552 buyTimes/action）、打野次数限制、营地/活动野怪/世界 Boss、恢复速率实机长等待。
- 证据 [g8_stamina_evidence.md](</D:/Codes/重返帝国测试服/analysis/g8_stamina_evidence.md>)、`analysis/r123_stamina_server_log.txt`；清单页眉/G8/I1/I3 + §CP；截图 452–455；update-record §119。

## 95. Round 124（2026-12-28）：H11 门槛缺陷收口（story-1004 合并表）+ 60601 实机战力 32731

- **根因（监督项 ①）**：客户端跑 story 1004，`pbin_story/data_story_1004/LordSkillBaseConfigData_merge.pbin` 覆盖两树 tier5–10 共 24 节点的 `unlockPoints` → **13000/16000/19000/22000/25000/28000**（与树上标签一致）；基础表 field16（15000/20000/25000/30000/40000/50000）为未合并旧值，R116–R123 服务端误用 → 19500 点 tier6/tier7 被误拒。
- **修正**：`server/lord_skill_data.py` 40 节点 `threshold` 与 `LORD_SKILL_TIERS` 改合并值；校验/`techLevel`/`cultureLevel` 同步；单测 **149**（更新旧断言 level 5→7；新增 `test_lord_skill_thresholds_story_merge_tiers_and_boundaries`）。
- **19500 点实机（23:19–23:27；冷启动客户端 pid 14009；服务端 23:19 重启）**：UI 标签 6000/10000/13000/16000、19000/22000/25000/28000（图 456–457/r1781、r1778、466/r1771）→ 学 60501 深水捕捞（tier5=13000，260 `08d5d8031000`，total=10，图 458/r1772）→ 60601 独立作战（tier6=16000，260 `08b9d9031000`，total=11，图 459/r1776）→ 50601 采集术（tier6，260 `08a98b031000`，total=12，图 460/r1779）→ **50701 灌溉术（tier7=19000，260 `088d8c031000`，total=13，图 461/r1782；R122 同点数曾被误拒 POINTS_NOT_ENOUGH）**；tier8 50801 弹窗「**还差 2500 点数可以改良该技艺**」+「前往获取」→ ItemGetWay（图 462–463/r1784–1785；22000−19500=2500；客户端拦截未发 260；服务端 50801 POINTS_NOT_ENOUGH 单测覆盖）；存档 learned 13 节点。
- **60601 实机战力**：50401+60401+60601=×1.4；1327 field2=**32731.0**（图 464/r1788）→ `HeroMarch START(1182) power=32731`（23:26:30）→ 23:26:42 `arrived won=True`（图 465/r1792）；items 2000/2000/120、coins['2']=362425、kills {211:5}、dead ["9100000001"]。
- **体力恢复实机旁证**：`HeroHunt ENERGY spend=15 left=72` → 85→87（+2/13m50s）→72；锚点 1798471480766。
- **H11 标注（监督项 ②）**：清单 H11 行新增「**60401/60601/61001 生效规则为自建规则、官方对照 ⚠️**」；60601 已实机，61001 需 28000 点不可学（仅单测）；60101 训练速度仅单测。
- **未完成（如实）**：防御/组队/资源点/采集/城墙/寻访/领地节点未接（监督项 ③）；「战力 +1000」展示位未定位；其它 `_merge/_replace/_tmerge` 配置未逐一对齐（清单已记录）。
- **下一批**：D13 490/1031/244、H3 成长里程碑、E3 礼包/自选箱与建造/科技/治疗加速、G5 真实战报/多队、D12 技能升级入口、C4（按监督要求转整服大缺口）。
- 证据 [r124_lordskill_threshold_evidence.md](</D:/Codes/重返帝国测试服/analysis/r124_lordskill_threshold_evidence.md>)、`analysis/r124_threshold_server_log.txt`；清单页眉/H11/I1/I3 + §CQ；截图 456–466；update-record §120。

## 96. Round 125（2026-12-28）：G8 刷新边界实机（4:57.5 仍无 / 5:13.3 已恢复）+ 口径更正（300s 自建规则）

- **口径更正（监督意见）**：更正“9100000001 22:46:30 被杀、22:51:30 重生 → 5 分钟刷新策略实机旁证”——实际观测点 23:11:56（4 怪全活）距击杀约 25 分钟，只能证明“在该时刻前已重生”；`respawn_at_ms = 击杀 + 300000` 为**自建规则**（`DEFAULT_RESPAWN_SEC=300`、`CFDG_HUNT_RESPAWN_SEC` 可覆盖）。g8 证据 §6.1、G8 行、README §94、update-record §119 同步更正为“respawn_at_ms=击杀+300s（自建）；23:11:56 观察到已复活；未做 5 分钟边界实机观测（本轮补边界）”。
- **边界实机**：23:34:48 `1182`（`ENERGY spend=15 left=58`、`power=32731`）→ **23:35:01.308 击杀**（`killed_at_ms=1798472101300`、`respawn_at_ms=1798472401300`，delta=300000）→ **kill+4:57.5**（23:39:58.791）`1043 (593B)`=**3 怪**（primary=9100000003、无 9100000001；图 467/r1799）→ **kill+5:13.3**（23:40:14.630）`1043 (776B)`=**4 怪**（primary=9100000001 已恢复；图 468/r1800）；逐秒 4:59.999/5:00.000 仅单测。
- **客户端显示边界**：复活后 1043 已含该怪但场景不自动重绘（图 469/r1794），需刷新视图/重进世界。
- **单测 +1 → 150 项全绿**：`test_hunt_respawn_boundary_300s_search_recommend`（+299999ms 仍 3 怪 / +300000ms 恢复 4 怪 / CFDG_HUNT_RESPAWN_SEC=10→10000）；本轮无服务端逻辑变更。
- **顺带**：`ENERGY spend=15 left=58`（72+1 恢复点=73→58）；到点后存档 items 2500/2500/150、coins['2']=365529、kills {211:6}、energy 59（23:40:48 恢复 1 点）。
- **未完成（如实）**：体力购买、打野次数限制、营地/活动怪/世界 Boss；恢复速率长等待未实机；服务端“体力不足拒绝”仅单测；C4 ❌。
- **下一批**：D13 490/1031/244 → H3 成长里程碑 → E3 礼包/自选箱及建造/科技/治疗加速 → G5 真实战报/多队 → D12 技能升级入口 → C4。
- 证据 [g8_stamina_evidence.md](</D:/Codes/重返帝国测试服/analysis/g8_stamina_evidence.md>) §6、`analysis/r125_respawn_boundary_server_log.txt`；清单页眉/G8/I1/I3 + §CR；截图 467–469；update-record §121。

## 97. Round 126（2026-12-28）：story-1004 覆盖表对齐审计（监督新增强制项）——建筑升级实机=合并值、怪物消费字段无差异、HeroLv 自建偏差、H3 基线固化、招募池/奖励映射对齐

- **审计**：拉取 story-1004 `data_story_1004/` 217 文件 + base 22 表；`analysis/audit_story1004.py` 逐表 diff；详表见 [r126_story1004_audit.md](</D:/Codes/重返帝国测试服/analysis/r126_story1004_audit.md>)。
- **已对齐**：CityBuildingLevelUpConfData（`building_levelup.json` 已叠加 `_merge`，427/427 行失配 0；**实机** 城镇中心升级页 木/石/金 各 90万、繁荣度 118,050/220,000 = 合并值，图 470–471/r1801–r1802；服务端 prosperity 118050/门槛 220000/时长 166815s 一致，因不足门槛未发起升级）；CastleTechConfData（`_replace`→castle_tech.json）；HeroRecruitGeneralPool（POOL_NAMES 21/21；hotfix=replace+{201,202,203,700}（历史；R141 已改 {201,202,203,500}））、HeroRecruitTotalPool_1（奖励 55/55）、RecruitPoolPackageConfig（hotfix==replace）、SoldierConf 无覆盖。
- **消费字段无差异**：MonsterUnitConf（12/211 的 level/soldiers/rewardGroup 未变；仅文本/f6；RewardConfData_3_merge 0 差异）；CityBuildingBasic 仅文本。
- **未消费/仅文本**：HeroLotteryPreview、HeroRecommend_1、HeroRecruitMiscConf、BaseHeroRecruitPool、HeroOpenConf、GeneralRecruitController_1、BuildingPowerConf、InnerResourceLandConfData、CombatHeroSkillConf_24（12 技能 desc/效果改动，服务端仅 id 引用）、MonsterHurtRewardGroupConfData（210 行全改）。
- **自建偏差 ⚠️**：HeroLvConfigData（merge 100 行 expId1/2×Lv1–50；expNeed 累计 Lv2=300、Lv30=1,047,400、Lv50=28,697,400；服务端未消费，flat 300/cap30；基线 `server/hero_lv.json`）。
- **H3 基线**：MilestoneItem 合并 **66 行**（base 44+新增 22：17 奇迹玩法/19 联盟艇坞/20 联盟奇迹…，`server/milestone_item.json`）；MilestoneChallenge/OpenTime/Alliance/Zone replace 分别 **16/12/15/13 行**（base 19/15/18/16）；现 552 milestoneInfo 18/16 旧形状待 H3 按 replace 重建。
- **新增/测试**：`analysis/audit_story1004.py`、`server/hero_lv.json`、`server/milestone_item.json`、`test_story1004_override_alignment` → **151 项全绿**；存档未变（build_queue 空；energy 61、items 2500/2500/150、coins['2']=365585、kills {211:6}）。
- **遗留（如实）**：CombatHeroSkillConf_replace/_1_merge 未拆解；HeroRecruitGeneralConfig 177 新组未逐一验证；MonsterUnit f6 语义未定；其余 200+ story-1004 表后续逐项审计。
- **下一批**：D13 490/1031/244、H3 成长里程碑、E3 礼包/自选箱与建造/科技/治疗加速、G5 真实战报/多队、D12 技能升级入口、C4。
- 证据：`analysis/r126_story1004_audit.md`、`analysis/audit_story1004.py`、图 470–471；清单页眉/I1/I3/I6/H3/D11b + §CS；update-record §122。

## 98. Round 127（2026-12-29）：D13 英雄进阶将印优先（实机 芈月 1★→5★）+ 碎片合成 1004 实机 + 490/1031/244 规则修正与入口扫描（仍仅单测）

- **D13 主线（监督顺序第一项）**：把「一键升星 490 / 升红 1031 / 合成 244」查清并修正服务端规则：
  - 协议（cs_hero.pb）：`244 ComposeHero{heroId}`、`246 HeroStarUp{heroId,aimStar}`、`490 HeroOneKeyStarUp{heroId}`、`1031 HeroSurmount{heroId, item:[ItemInfo]}`、`1004 CombineItem{srcItemId,combineNum}`（→1005{...,targetItem}）。
  - 官方道具/文本：ItemConfData 信物 type=77（`19000+heroId`，158 人）、将印 type=206（`27000+heroId`，46 人，27052 芈月将印「仅能用于英雄进阶」）、英雄卡 type=72（基础 1000+/传奇英杰 80000+/活动 9xxxx，159 人）；`Menu_HeroUpStarN_Detail`=「有将印时，将优先使用将印完成英雄进阶」；`TE_11191663`=「收集碎片，可合成对应英雄」；CombineItemConf 1008 行（35 行产英雄卡：32000 花木兰碎片×40→1009、32001 布狄卡碎片×40→1011、32006 贞德碎片×40→1001 等）。
  - **实机 246 将印优先**：芈月(52) 1★ 面板「将印 8/信物 2」「进阶需求 芈月信物或将印 10/1」（图 472/r1828）；点「进阶」客户端发 **246 `10020834`** → `HeroStarUp hero=52 star=1->2 item=19052 surmount=27052 cost=1 used=[(27052,1)] left=2 leftSurmount=7` → 552+247 → 进阶成功（属性点 +15、战力 1855；图 473/r1830）；续 3 次 246 到 5★（cost 1/2/2，used 全为 27052；图 477–478/r1852/r1857）；存档 `star=5`、`cost_sacred={"27052":6}`、`27052=2`、`19052=2` 未动。修复前首测 246 报 `SACRED_ITEM_NOT_FOUND`（HERO_SACRED_ITEM 仅 4 人）→ 改为 ItemConf 158 人全量。
  - **实机 1004 碎片合成**：背包花木兰碎片 32000×40 详情 40/40 →「合成」（图 474/r1832）→ 1004 `0880fa011001` → `CombineItem src=32000 x1 -> target=1009 x1 (consumed 40)` → 1005+552 → 「恭喜获得 花木兰」（图 475/r1833）；布狄卡碎片 32001×40 → 1011（图 476/r1838）；存档 32000/32001 清空、1009=1/1011=1；`server/combine_items.json`（1008 行）。
  - **规则修正（仅单测）**：490 连续将印优先/信物补足直到不足/满阶；1031 仅允许本英雄将印/信物且合计=下一星级需求（`INVALID_ITEM`/`ITEM_COUNT_MISMATCH`/`ITEM_NOT_ENOUGH` 均不扣）；244 消耗英雄卡（无卡 `HERO_CARD_NOT_ENOUGH`；已拥有→对应信物×1）；新增 `combine_item` + `game_logic` 1004→1005 处理；`test_d13_hero_star_up_surmount_compose_combine`。
  - **入口扫描（490/1031/244 未实机）**：新增 `analysis/mem_find_users.py`（numpy 一次扫描 1GB、枚举全部 Lua Proto K 常量；mem13 37952/1387 脚本、mem22 38596/1365 脚本）：`Req_HeroSurmount_A2S`/`Req_ComposeHero_A2S` 仅 `HeroNet.lua` L221/L6 定义；`Req_HeroOneKeyStarUp_A2S` **无已加载脚本引用**；`RequestHeroUpStar` 仅 `Menu_HeroUpStarN` L635；`RequestHeroSurmount`/`RequestComposeHero` 无引用；`Menu_HeroSurmountSuccess_UGUI` 未加载。实机：长按「进阶」1.5s 仍 246；5★ 满阶+持有将印 2 面板只有「已进阶」无升红/突破/一键升星（图 478/r1857）；背包英雄卡详情无「使用」（图 479/480）、未拥有英雄布狄卡合成卡后客户端未自动发 244；未拥有英雄（杜加瓦蒂）详情仅星级「+」无合成（图 481/r1846）。
  - **证据**：`analysis/r127_d13_evidence.md`、`analysis/r127_d13_server_log.txt`（29 行）、`analysis/mem_find_users.py`、`analysis/extract_hero_items.py`、图 472–481（r1828/r1830/r1832/r1833/r1838/r1852/r1857/r1840/r1841/r1846）。
  - **测试**：152 项全绿（+1）。
- **遗留（如实）**：490/1031/244 实机入口未定位；1031 客户端真实 item 组合与 490 期望未经实机；`combineNum>1` 仅单测；HeroStarConfigData(AOEPBIN) 未解密；D13 仍 ⚠️。
- **下一批**：H3 成长里程碑（用 R126 基线 66 行 + Challenge/OpenTime/Alliance/Zone replace 表）→ E3 礼包/自选箱与建造/科技/治疗加速 → G5 真实战报/多队 → D12 技能升级入口 → C4。

## 99. Round 128（2026-12-29）：D13「一键进阶」实机闭环——背包信物页→PopupBox_RapidAdvancement→4739 OneClickLevelUp（英雄 16→4★/19→2★、技能避芒击惰 2阶→3阶）；490 无调用方、1031/244 入口仍未定位（R145 复核仍无入口，见 §116）

- **新发现（入口+协议）**：`主城→背包→左侧「信物」页→顶部「一键进阶」`（图 482/r1869）→ `PopupBox_RapidAdvancement`（英雄 / 技能 两页签，图 483/r1876、486/r1880）→「确认进阶」→二次确认「是否消耗3个英雄信物/将印进阶2个英雄？」（图 484/r1871）→「确定」。客户端实际发送 **4739 `OneClickLevelUp_C2S`**（cs_hero.pb：`{1:upType, 2:repeated HeroLevelUpgrade{1:heroId,2:heroStar}, 3:repeated SkillLevelUpgrade{1:skillId,2:skillLevel}}` → 4740 空），**不是旧 490 `HeroOneKeyStarUp`**（490 在 mem13/mem22 无任何已加载脚本调用）。
- **实机-英雄页**：列表 腓力四世 3★→4★（信物×2）、大流士一世 1★→2★（信物×1）→ 确认 → `CSHeader type=4739 body=14 1204081010041204081310020801` → 服务端 `OneClickLevelUp upType=1 heroes=[(16, 4), (19, 2)] skills=[]` → `552` + `4740 note=one-click-level-up` → `PopupBox_AdvancementSuccess`「进阶成功」（图 485/r1877）；存档：`16: 3→4★, cost_sacred={"19016":2}, base_star=3`、`19: 1→2★, cost_sacred={"19019":1}, base_star=1`、`19016/19019` 清空；另 19014=1/19052=2/27052=2 未动。
- **实机-技能页**：staged `items['22065']=1` → 技能页列 避芒击惰 2阶→3阶（避芒击惰信物×1，图 486/r1880）→ `4739 body=10 1a0608819b0c10030802`（upType=2, skill 200065→3）→ 服务端 `OneClickLevelUp upType=2 skills=[(200065, 3)] -> stage 2→3 item 22065 need 1` → 552+4740 → 进阶成功（3 红星，图 487/r1881）；存档 `skills[200065].stage=3`、`level=1` 不变、`skill_cost_sacred={"200065":{"22065":2}}`、技能点 1350 未动。→ `SkillLevelUpgrade.skillLevel` 语义 = **目标阶（1..5）**（技能升阶，信物），不是 1024 技能等级。
- **改前对照**：08:57:46 首次确认时服务端还是 R127 代码，4739 回 `generic-empty 4740`；客户端仍弹「进阶成功」但**存档无变化**（16 仍 3★、19016 仍 2）——证明弹窗不能当完成；实现后 09:01/09:03 两次请求真实扣道具涨星/阶。
- **服务端**：`server/player_data.py::one_click_level_up`：先整体预校验（英雄逐级将印优先/信物补足；技能逐级升阶信物；任一不足/越界/不存在整体拒绝不扣）→ 再应用（复用 `star_up_hero` / `stage_up_skill`，记录 `cost_sacred`/`skill_cost_sacred`/`base_star`）；`game_logic` 4739 分支：解析 upType + heroLevelUp + skillLevelUp → 失败 4740 error_code=1；成功 552 + 4740 并保存。错误码：`SACRED_NOT_ENOUGH` / `BAD_AIM_STAR` / `BAD_AIM_LEVEL` / `HERO_NOT_FOUND` / `SKILL_NOT_FOUND`（仅单测）。
- **测试**：新增 `test_one_click_level_up_4739`（实机同款双英雄；多星 1★→3★ 将印优先；3★→5★ 预校验失败不扣；多目标一可一不可整体失败；补足后 3★→5★ cost_sacred={"27052":3,"19052":3}；技能 2阶→3阶；越界/回退/不存在；不足不扣；英雄+技能混合；重载持久化）→ **153 项全绿**。
- **1031/244 仍未定位（如实）**：全 Proto 常量扫描（`analysis/mem_find_users.py`）+ `analysis/mem_where.py`：`Req_HeroSurmount_A2S`/`Req_ComposeHero_A2S` 仅 HeroNet.lua L221/L6 定义、`RequestHeroSurmount`/`RequestComposeHero` 无已加载引用、`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 未加载；本轮又覆盖背包全部/信物页英雄卡（无「使用」/长按仅选中）、英雄列表普通+卡片网格视图、未拥有英雄「+」（→请先获得英雄）、5★+将印（仅「已进阶」）、长按进阶（仍 246）、传奇殿堂（→PopupBox_AdvancedHeroPalace）、筛选（无合成/升红项）→ 未发现 1031/244 调用；继续后台+单测，不写实机。
- **D13 状态**：⚠️（246 将印优先实机、4739 一键进阶实机、1004 碎片合成实机；1031/244 实机入口未定位；490 无调用方）。
- **证据**：`analysis/r128_d13_oneclick_evidence.md`、`analysis/r128_d13_oneclick_server_log.txt`（12 行）、图 482–487；R127 证据 `analysis/r127_d13_evidence.md`、图 472–481。
- **下一批（按监督新优先级：英雄/技能/抽卡）**：D11b 手动经验/材料升级入口（248/6007/2897）→ D11 HeroLvConfigData 合并曲线替换 flat 300（Lv30=1,047,400）+ 迁移说明 → 升星成功弹窗属性点差异（R145 已解决，见 §116） → D12 技能等级 1024/1025 真实入口（4739 技能页是升阶，不是等级）→ D5 技能装配第三槽 → 技能效果按 story-1004 合并表接入 → 抽卡 D6/D7/D8/D9/D10/D18b。

## 100. Round 129（2026-12-29）：D11 英雄经验曲线迁移到 story-1004 合并 HeroLvConfigData（累计 expNeed、Lv1–50、旧档迁移）+ 实机经验条 0/220000 / 0/6000；D11b 无经验道具/无入口证据

- **根因（客户端反汇编 mem22）**：`Menu_HeroListN` L1947 Proto 1714-1721 调 `mgr.hero.Data:GetHeroLevel(heroId, data.exp)`，1726-1728 等级文字用 `data.level`，1785-1827 经验条用返回的 R22=级内经验/R23=升级需求（`m_progBarEXP:SetProgress(R22/R23)`）；`HeroDataCtrl` L2064-2087 `GetHeroLevel(heroId, exp)` 把 `exp` 当**累计总经验**，按 `HeroLvConfigData.expNeed` 迭代：`exp < row.expNeed → level=prevLevel, cur=exp-prevExpNeed, need=row.expNeed-prevExpNeed`；超出 → Lv50 isMax。旧服务端把 `exp` 存成 flat 300 的“级内经验”（多为 0）→ 客户端按累计 0 算出 level1/need300 → 15/20/30 级恒显 **0/300**；且服务端 flat 300、上限 30 与官方曲线不符。
- **服务端（R129）**：`player_data` 读 `server/hero_lv.json` → `HERO_LV_EXP`（expId1/2×Lv1–50；Lv2=300、Lv10=27,900、Lv15=64,400、Lv20=137,400、Lv30=1,047,400、Lv50=28,697,400）；`HERO_LEVEL_MAX=50`；`hero_exp_need`/`hero_level_from_exp`；`migrate_hero_exp`（旧 `exp`→`expNeed[level]+old`，cap `expNeed[50]`，`hero_exp_version=1`，幂等，`cfdg.data` 日志）+ `Player.__post_init__`/`PlayerStore` 调用；`_apply_hero_level_ups` 累计曲线、每 10 级 `attr_point+10`（=合并表 propertyPoint Lv10/20/30/40/50=10）、Lv50 封顶；`add_hero_exp`/`hero_level_up` 沿用（材料每单位 300 exp、打野每击杀 300 exp 仍自建——ItemConf 无经验道具表）。
- **实机（09:11–09:14）**：服务端重启→客户端重试重连（`[login.reconn] OnBtn_TryReconnect`）→ 英雄列表：**曹操 30级 经验条 0/220000**（=1,267,400−1,047,400；图 488/r1890，旧 0/300）、**艳后 10级 0/6000**（=33,900−27,900；图 489/r1891）；领兵 12000/4000 与表一致。**旧档迁移实测**：停服把存档改回旧格式（去 `hero_exp_version`、所有 hero.exp=0、保留等级）→ 重启 → 重连 → 日志 `2026-12-29 09:14:05,012 INFO cfdg.data: hero_exp_migration uid=7116277387 heroes=15 -> HeroLvConfigData cumulative exp (v1, cap Lv50, Lv30 expNeed=1047400)`；存档 `hero_exp_version=1`、`14/18/16 exp=1,047,400`、`4 exp=27,900`、`2/1/3…=0`；重连后仍显示 0/6000（图 490/r1893）。**D11b 入口探测**：点经验条/数值区（1650,350 / 1850,350）无 UIName、无 CSHeader；`ItemConfData` 名称/描述含「经验」的道具 **0 个**、设备无 HeroExp 类表 → 本版本无手动经验/材料升级入口，248/2897 保持后台+单测（⚠️，附证据）。
- **测试（153→154）**：新增 `test_hero_exp_curve_migration_and_levelups`（新档迁移值；+300/+10,000 升级；20→21→30 跨级与 attr_point；10→20；Lv50 cap 与拒绝；存档保持；旧档 version=0/exp=250 → 64,650 迁移、幂等、迁移后可升级）；更新 `test_hero_recruit_and_growth`（248 材料×2 → 65,000；2897 +300 → 65,300；+31×300 → Lv16 74,600）、`test_story1004_override_alignment`（HERO_LEVEL_MAX=50/hero_exp_need/hero_level_from_exp 边界）、`test_hero_hunt.py`（+300/600 exp 在 Lv20/15 只累计不升级；到达/连杀/失败断言改累计 exp；`test_loss...` (10, 27,900)）；**154 项全绿**。
- **迁移说明**：R53/R69/R110 等旧实机中「+300/+600 exp 使 20→21/20→22、面板 0/300」均属旧自建 flat 300 曲线，自 R129 起被官方合并曲线取代；新曲线下打野 300 exp 只累计（Lv15→16 需 10,000、Lv20→21 需 30,000、Lv30→31 需 220,000）。
- **残留（如实）**：新曲线下打野实际升级画面未再做（需 10,000/30,000 exp；单测覆盖跨级/上限）；`HeroLvConfigData.power`/`march_solider_limit_up` 未在升级时重算（沿用英雄模板；当前 Lv10=4000/Lv30=12000 与表一致）；`talentPoint/unlockSkill*` 未接（D15）；D11b 保持 ⚠️；D13 状态不变（1031/244 未实机）。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §118）
- **证据**：`analysis/r129_d11_exp_curve_evidence.md`、`analysis/r129_d11_exp_curve_server_log.txt`、图 488–490；清单 [D11a](</D:/Codes/重返帝国测试服/docs/official-parity-checklist.md#L65>)/[D11b](</D:/Codes/重返帝国测试服/docs/official-parity-checklist.md#L66>)/[D14](</D:/Codes/重返帝国测试服/docs/official-parity-checklist.md#L69>)/[I6](</D:/Codes/重返帝国测试服/docs/official-parity-checklist.md#L144>)/§CS。
- **下一批**：D13 悬项（升星成功弹窗属性点差异；R145 已解决，见 §116；D17 技能点返还/装配卸载等）→ D12 技能等级 1024/1025 入口 → D5 第三槽 → 技能效果按 CombatHeroSkillConf_24_merge 接入 → 抽卡 D6–D10/D18b。

## 101. Round 130（2026-12-29）：D12 技能强化 1024/1025 真实入口（第三槽装配技能）+ D5 第三槽 `heroSkillSlot(21)` 修复 + D17 一键拆卸 100% 技能点返还

- **D12 真实入口（实机）**：英雄技能页第三槽先经 1018 装配技能（持久战 200034 / 巨石冲击 200002），点选第三槽技能后出现「强化」按钮（等级 1▶2、费用为技能点）；主将技/固有技不显示升级（非可升级对象）。点「强化」→ 真实 **1024 `HeroLvUpSkill` `{1:skillId, 2:heroId, 3:oneKeyLv=0}`**（抓包 `08c29a0c100e1800`）→ `1025`+`552` → 技能点/等级/描述/下一档费用刷新（图 497/r1930、498/r1944、499/r1946）。
- **费用校正**：界面费用 = `GetHeroSkillQualityCfg(skillId).lvNeedSkillPoints[level+1]-[level]`（mem16 `PopupBox_HeroSkillLevelUp` L257 instr 726-741），只显示技能点、无铜钱图标；4★ 实机读数 60/120/360/600/840/1080/1320（L1→2..L7→8；8–9 外推 1560/1800 ⚠️）。服务端新增 `HERO_SKILL_LEVEL_POINTS`，`hero_skill_level_cost` 改为 `(points, 0)`，旧自建 10×level 技能点+5000×level 铜钱作废。
- **干净复验（孙武 巨石冲击 200002，09:48:23–09:48:43）**：1350→1290(-60)→1170(-120)→810(-360)→210(-600)，界面下一档 120/360/600/840 同步；210<840 点「强化」→ 打开 `PopupBox_HeroSkillResolve` 兑换技能点且不发 1024（图 503/r1950）；09:49:16 重启+重连后仍 Lv5▶6、技能点 210、费用 840（图 500/r1951）；铜钱不因强化变化。
- **D5 第三槽修复**：根因 `proto_Hero.heroSkillSlot(21)` 未下发——客户端 `HeroDataCtrl` 按 `heroSkillSlot[index - slotIdOffset(2)]` 取装配槽技能（mem16 L121-224/2887-2993/3166-3191）；`_hero_entry` 写 extras + 空时 `2021` 清除。实机：1018 曹操持久战 `20e29a0c280008121000` → 第三槽显示持久战（图 496/r1929）；1018 孙武巨石冲击 `20c29a0c2800080e1000` → 第三槽显示（图 499/r1943、r1956）；1020 一键拆卸后回 `+` 且重连保持（图 502/r1958、r1954）。
- **D17 一键拆卸（技能点 100% 返还）**：技能页「一键拆卸」→ `PopupBox_Hero_Reset`（文案“新手期间…返还100%技能点…可返还技能点数：1140”，图 501/r1957）→ 1020 oneKey `body=1801100e2800` → 服务端 `HeroUnloadSkill ... refund=1140 skillPoints=1350`；存档 200002 Lv5→1、技能点 210→1350、孙武技能回基础、第三槽 `+`（图 502/r1958）。实现 `hero_skill_spent_points`（Lv5=60+120+360+600=1140）+ `unequip_hero_skill(one_key=True)` 返还并重置等级；单卸不返还。技能点返还入口是 1020 一键拆卸（非 1333）。
- **当时新发现未实现（R132 已实机实现，见 D5/§CS Round 132）**：5999 `ExchangeHeroEquipSkillLocation`（技能页圆形箭头 `m_BtnChange`/`OnClickSwitchBtn`，`body=08121000` teamType=0；服务端 generic-empty 6000）。
- **测试（154 项 OK）**：`test_hero_equip_skill_protocol` 增 21/2021、`hero_skill_spent_points(1/5)=0/1140`、oneKey 返还 180/重置等级；1024 用例改 60 技能点/铜钱不变/费用表断言；`run-tests.cmd` All tests passed。
- **边界（如实）**：`HeroSkillQualityConf`/`HeroTalentConfData` AOEPBIN 不可读（4★ 费用 UI 还原、8–10 外推、其它品质未对照）；`oneKeyLv>0`、单技能 1020、1842 批量仅单测；5999 当时未实现（**R132 已实机实现，见 D5/§CS Round 132**）；一键拆卸非新手期禁用/80% 未建模（当前 oneKey 一律 100%），阶/信物不重置；`GetSkillLevelInMax`/天赋上限依赖保留说明。
- **证据**：`analysis/r130_d12_d5_d17_evidence.md`、`analysis/r130_skill_evidence_server_log.txt`（47 行）、图 491–504、清单 §CS。
- **下一批**：技能效果按 `CombatHeroSkillConf_24_merge` 接入（12 技能/7 级效果；本轮已勘查：f2 描述+f7 效果数组，字段为嵌套参数/条件，需专项设计）→ 抽卡 D6–D10/D18b → D13 悬项（1031/244 入口、属性点差异；R145：属性点已解决、入口仍无，见 §116）→ D15 天赋（AOEPBIN）/D16 装备 → D17 剩余（1346、1948/2936/1219/1905、5999）。

## 102. Round 131（2026-12-29）：D10 招募「自动进阶」三星/四星实机打通（492 field9/10 → 493 field12）

- **入口/规则**：招募页「自动分解」下拉 → 「自动进阶 三星/四星」（图 507/r1971）；`ⓘ` 原文：①同时勾选时优先自动进阶、后自动分解；②升阶需 2 信物时消耗背包 1 个可用信物；③连续招募不生效（图 505/r1964）。技能卡 20034/信物 22034 文案（TextClientzh_CN）确认映射与用途。
- **协议**：492 field9 `isBlueAutoStageUp`/field10 `isPurpleAutoStageUp`（实机 `...4801...5001`）；493 field12 `levelUpStageInfo{skillId,heroId,stageLevel,rewardId,stageCurLevel,index}`（抓包 `620e08f59a0c10001802200028013000`）驱动结果页「已进阶 X阶▶Y阶」（图 508/r1973、509/r1978）。
- **服务端**：`apply_auto_stage_up`（在自动分解前）：Q3/Q4 已学习技能、`need=SKILL_STAGE_SACRED_COST`，抽到卡/信物等价 1 信物、不足（仅 need=2）扣背包信物 1 个；成功 stage+1、`skill_cost_sacred` 记账（同 1026）、卡/信物不分解不入包；`recruitType 4/6 或 continueRecruitNum>1` 跳过；写 493 field12；日志 `autoStageUp`。
- **实机（pool 600 单抽；测试种子验证后恢复干净存档）**：10:06:06 抽 20053 锐锋 → `from:1,to:2,need:1,usedFromPull:1,usedFromBag:0`，「已进阶 1阶▶2阶」；10:07:36 预置 stage3+背包 22053×1 → `from:3,to:4,need:2,usedFromPull:1,usedFromBag:1`，「已进阶 3阶▶4阶」，存档 stage4、背包 22053 0、cost_sacred {'22053':3}；10:08:43 同开自动分解3星抽 20049 → 进阶优先（decomposeNum=0）；10:08:48 再抽 20049（4 阶、背包信物耗尽）→ 转自动分解（-50 铜币、+20 技能点、`autoDecompose=[20049]`）。
- **测试（154→155 项 OK）**：新增 `test_recruit_auto_stage_up_492_493`（四星 1→2/2→3/3→4/4→5 边界、仅三星不进阶、连续招募跳过、自动进阶优先于自动分解、field12、记账、存档）。
- **边界（如实）**：抽到 200xx 卡按 1 信物等价进阶为自建还原（官方卡→信物/未学习解锁未抓包）；`rewardId` 官方语义未知（本服 0）；`heroId` 取首位装配英雄；连续招募 UI 在 R131 时点未定位（R134 已定位 `PopupBox_HeroLotteryContinuous`/`HRT_Continue`，但可见池 600/500（R141 前 700） 无入口，仍为协议+单测）；连续招募滑块/自动停止、心愿、奖池推荐仍未做。
- **证据**：`analysis/r131_d10_auto_stage_up_evidence.md`、`analysis/r131_auto_stage_up_server_log.txt`（42 行）、图 505–510、清单 §CS。
- **下一批**：技能效果按 `CombatHeroSkillConf_24_merge` 接入（12 技能/7 级效果）→ 抽卡 D6/D7/D8/D9/D18b 收尾 → D13 悬项（1031/244 入口、属性点差异；R145：属性点已解决、入口仍无，见 §116）→ D15/D16（AOEPBIN）→ D17 剩余（1346、1948/2936/1219/1905、5999）→ D10 连续招募/心愿/奖池推荐。

## 103. Round 132（2026-12-29）：D12 技能费用按品质分档（实机逐档）+ 技能效果按 `CombatHeroSkillConf_24_merge` 接入（12 技能/描述参数/5 技能真实战斗套件）+ 5999 `ExchangeHeroEquipSkillLocation` 实机打通

- **D12 费用按品质（实机，图 511–533）**：收费公式 = 品质基数（Q2=40/Q3=50/Q4=60/Q5=80）× 档位系数（L1→2…L9→10 = 1,2,6,10,14,18,22,26,30）；`HeroSkillQualityConf` 为 AOEPBIN 不可读，全部由技能页「强化」按钮 UI 读数还原。Q4 持久战 200034 全 9 档 60/120/360/600/840/1080/1320/1560/1800；Q3 休整 200049 实机 50/100/300/500/700；Q5 蛮勇侵袭 200080 实机 80/160/480/800；Q2 激怒 200054 实机 40/80/240/400/560（后段按 +4×基数 外推）。旧 Q4 表套全部品质时实机已暴露 3★/5★ 扣费与 UI 不符（60/120/360 vs 50/100/300 与 80/160/480）。
- **修复后实机复验（10:24–10:26）**：蛮勇侵袭 3→4 日志 `points=480, quality=5`（UI 480，sp 5000→4520，下一档 800）；休整 5→6 `points=700, quality=3`（UI 700，4520→3820，下一档 900）；一键拆卸弹窗可返还 1650 → 1020 oneKey `refund=1650 skillPoints=5470`（3820→5470、休整 Lv6→1、第三槽回 +）；激怒 5→6 `points=560, quality=2`（UI 560，5470→4910，下一档 720）；重启重连保持。D17 仍为自建 100% 返还（未建模新手期/80%/禁用）。
- **技能效果 merge 接入（数据/描述）**：`analysis/gen_combat_hero_skill_merge.py` 从 `CombatHeroSkillConf_24_merge.pbin` 生成 `server/data/combat_hero_skill_merge.json`（12 技能：短描述/描述模板/f7 效果条目/f17 参数块/base 差异）；`server/hero_skill_merge.py` 按 `{N:i}`→entries[N].params[i]、`value(L)=field2+field8+field3×L`（百分比×100、`%.2f`）渲染。实机验证：200256 碎旌饮沙（追击 26%）Lv1 27.75%▶Lv2 30.00%、10级 48.00%，{10:0} 5.00%▶5.40%（10级 8.60%），{12:0} 12.50%▶13.50%（10级 21.50%），{15:0} 70.00% 恒定（图 534–537）；200263 顺德明辉（主动 41%）92.50%▶100.00%、10级 160.00%（图 538）；200264 漠北扬威（追击 36%）92.50%▶100.00%、10级 160.00%（图 539）；200269 狂戟碎穹（追击 36%）86.00%▶93.00%、10级 149.00%（图 540）；200300 云龙风虎（追击 30%）61.00%▶66.00%、10级 106.00%（图 541）。其余 7 技能仅公式渲染、未逐技能实机读数（⚠️）。
- **战斗模拟器落点（真实战斗改变）**：`server/hero_skill_kits.py` 为 5 个直接伤害/额外普攻技能建真实 `battle.Skill`（coefficients/无视防御取 merge 参数随等级变化；类型/触发概率取实机读数）；其余 7 个为被动/条件/反击/异常/连击类，引擎无机制 → 仅数据与描述接入（data-only，不伪造）。`python server/sim_battle.py --merge-compare 20261228` 同种子受控对照：未接入（无技能）`defender_win` 28 回合/我方剩余 0；接入 Lv1 `attacker_win` 16 回合/剩余 691（碎旌饮沙 2 次 2539、顺德明辉 2 次 1380、漠北扬威 2 次 2991）；接入 Lv10 `attacker_win` 13 回合/剩余 745（漠北扬威 2 次 5173 等）；报告 `analysis/r132_merge_battle_before.json`/`_after_lv1.json`/`_after_lv10.json`，日志 `analysis/r132_skill_merge_battle_log.txt`、`analysis/r132_skill_merge_describe_log.txt`。
- **5999 `ExchangeHeroEquipSkillLocation`（实机，图 542–544）**：技能页圆形箭头 → `5999 {1:heroId, 2:teamType}`；服务端交换 `heroSkillSlot(21)` 当前额外槽 ↔ `heroSkillSlotBackup(75)` 备用槽（`_hero_entry` 同时下发 75 与空时 2075），回 6000+552。实机：孙武第三槽=顺德明辉 200263、备用槽=蛮勇侵袭 200080 → 点箭头（抓包 `080e1000`）→ 日志 `ExchangeHeroEquipSkillLocation hero=14 teamType=0 -> equipped=[200080] backup=[200263]` → UI 原地刷新为蛮勇侵袭；重启重连保持。
- **测试（155→162 项 OK）**：新增 `test_skill_level_cost_by_quality_1024_1025`、`test_hero_skill_merge.py`（5 项：数据/渲染/占位符/套件/同种子战斗对照）、`test_exchange_hero_equip_skill_location_5999`；更新 1024 用例（200016 为 5★ → 80 点）与 D17 返还（5★ Lv3 = 240）。测试种子后恢复干净存档，10:43:02 重连。
- **边界（如实）**：①D12：Q4 全 9 档实机；Q3/Q5/Q2 前段实测、后段公式外推；`HeroSkillQualityConf` AOEPBIN 不可读、其它品质未对照、官方对照 ⚠️。②技能效果：7/12 仅数据；5 个只映射主伤害/无视防御/触发概率，附加效果（暴击率提升、连击、再次释放、减伤等）未建模；`stageAddNonLinear`/阶未验证；真实行军战斗与战报字段未接入（战报技能统计仍自建分配；本轮落点为服务端渲染器与模拟器 battle/timeline/报告 JSON）。③5999：其它 teamType 枚举与备用槽官方写入来源未验证（本服以存档 `skill_slot_backup` 自建）。④D17 仍未完成（新手期条件/非新手期 80%/禁用未建模）。⑤D5：1020 单技能卸下、1842 批量仅单测。
- **证据**：`analysis/r132_skill_cost_merge_5999_evidence.md`、`analysis/r132_skill_cost_server_log.txt`（92 行）、`analysis/r132_skill_merge_describe_log.txt`、`analysis/r132_skill_merge_battle_log.txt`、`analysis/r132_5999_server_log.txt`（8 行）、`analysis/r132_merge_battle_*.json`、图 511–544、清单 §CS Round 132。
- **文档一致性修正（R131 验收意见）**：D10 行（R131 已实机）与 E4d/E4 总行、README §80 旧 E4d 记录统一为 E4d = 功能实机✅ / 官方对照⚠️；清单两处 E4d 行同步，不再出现“自动进阶 ❌ 未做”；每轮收尾跑全库一致性 grep。
- **下一批**：抽卡线 D6/D7/D8/D9/D10/D18b 官方对照与实机（限定卡池、概率/保底计数、心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）复核、招募豪礼、英杰池）→ D13 悬项（1031/244 入口、属性点 +0/+20）→ D15/D16 天赋装备（AOEPBIN）→ D17 剩余与 5999 其它 teamType。

## 104. Round 133（2026-12-29）：抽卡线——官方 552 `extroInfo` 保底计数对照与对齐（D8/D6）

- **官方证据**：`analysis/official_rootattr_big/552_004.json` 的 `heroRecruit.extroInfo` 共 320 条（每池一条）：池 600/15/16/19/202 默认 `beforeOrange=0,nextOrange=25,beforePurple=0,nextPurple=5`；池 2（idx 418）`beforeOrange=1,nextOrange=24`；池 4 英雄祈愿（idx 50）`beforeOrange=0,nextOrange=50,beforePurple=2,nextPurple=3`；池 202 抽到英雄后 `before=0,next=25`；另含 `rareGroup{rareId,beforeSuper,intoCount,sycleCount,triggerCnt,lastReward}`、`newOrangeIdSet`。语义：**before* = 已累计未出橙/紫抽数；next* = 距下次必得还差抽数；before+next = 保底阈值（橙默认 25、池 4 为 50、紫 5）**。证据 `analysis/r133_official_extroinfo.json`、`analysis/r133_official_pool_rules.txt`（官方 f39：600“每5次招募必得传奇英雄”；15/16“开服持续5日；每5次招募必得传奇英雄”；19“50抽内必赠5选1特选英雄、总计50次”）。
- **客户端**：`Menu_HeroLotteryMain_UGUI` L2369 区块：`showTips==ShowNext/ZY` 时才把 `nextPurple/nextOrange` 显示为“再抽 N 次必得”（`m_LabHintNum1/2`）；可见池 600/500（R141 前 700） 为规则文本模式（底部“每次普通招募必赠史诗或传奇 每5次普通招募必赠传奇”），不显示该提示 → 本轮计数对齐为**数据/协议层**，无 UI 文案变化（如实标注）。
- **服务端**：`hero_recruit.py`：`ORANGE_PITY_DEFAULT=25`、`ORANGE_PITY_BY_POOL={4:50}`、`PURPLE_PITY_DEFAULT=5`、`_pity_cycle`；`recruit_hero` 的 extro：`before=since%P`、`next=P-before`（before=0→P）；`build_explicit_info` 默认 25/5。`player_data.py`：`_recruit_extro_info` 默认 before 0/next 25/5；`_hero_recruit_attr` 每池一条：当前池按 `sinceOrange/sincePurple` 重算 before/next（旧档 10 进制遗留值读取 552 即归一），其它池给官方默认（池 4 橙 50）。
- **实机（图 545/r2061；`analysis/r133_pity_live_log.txt`）**：10:51:33 重启重连 → 抽前 552：池 600 `beforeO 0/nextO 25/beforeP 0/nextP 5`（**R135 更正：非当前池默认；当前池 201 since=2 发旧字段 9/8，系补丁前缺陷**）、池 4 `nextO 50`、池 201 旧值 `9/8`；10:51:47 池 600 单抽（`492 body=17 38004001100120001804480008d8045000`）→ 日志 `RecruitHero pool=600 x1 … newHeroes=[] orange=0 pity=3 … pulls=[[(20056,1)]]` → 抽后 552：池 600 `beforeO 3/nextO 22、beforeP 3/nextP 2`（3+22=25、3+2=5）、池 4 `nextO 50`、池 201 归一 `0/25、0/5`；恢复 `analysis/_save_before_r133_pity.json` 后 10:52:27 重连。
- **测试（162→163 项 OK）**：新增 `test_recruit_pity_counters_official_alignment_round133`；`test_hero_recruit_and_growth` explicit 默认断言 (600,10,10)→(600,25,5)。
- **边界（如实）**：抽卡保底/概率规则仍自建（5 抽必得英雄 / 10 抽 featured / 池 600 可出技能卡/信物），与官方“每5次必得传奇英雄”“每次必赠史诗或传奇”“池 19 50 抽特选”不一致（官方对照 ⚠️）；`rareGroup`/`newOrangeIdSet`/`wishControl` 未下发；D8c 概率详情仍外链环境边界；D6/D8 仍 ⚠️。
- **R135 更正**：R133 抽前 552 池 600 `0/25` 是“非当前池默认值”（存档 extro poolId=201、since=2/旧字段 9/8、pityOrange=2）；当前池 201 当时未按 since 派生（缺陷，抽后补丁修复）；日志 `pity=3` 是 pityOrange 2+1。详见 §106 / `analysis/r135_extro_derivation_evidence.md`。
- **发布/证据**：`analysis/r133_pity_official_evidence.md`、`analysis/r133_official_extroinfo.json`、`analysis/r133_official_pool_rules.txt`、`analysis/r133_pity_live_log.txt`、图 545、清单 §CS Round 133。
- **下一批**：连续招募（`CheckLotteryCnt(HRT_Continue)` → `PopupBox_HeroLotteryContinuous`；可见池仅普通招募+快速招募 → 推测仅 HRPT_Advanced 池显示）→ D6/D7 限定/赛季池官方内容核对 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 105. Round 134（2026-12-29）：D10 连续招募协议——`continueRecruitNum` 货币/道具不足自动停止（协议+单测；未实机）

- **入口线索（mem16）**：`Menu_HeroLotteryMain_UGUI` L2646 `CheckLotteryCnt(HRT_Continue)` → `ShowStackUI('PopupBox_HeroLotteryContinuous', lotteryId)`；`HeroLotteryUtil` L825 用 `HRT_Continue/HRPT_Advanced/coinCost3/HeroLotteryPayMode.Three` 计费 → 连续招募属高级招募（HRPT_Advanced）池；可见池 600 万里江山（图 546/r2059）与 500 传奇英杰（R141 前 700 英杰招募）（r2058）只有「普通招募+快速招募」，无连续招募按钮；`PopupBox_HeroLotteryContinuous` 脚本未在内存 dump 加载 → **未实机触发**（如实标注）。（历史 R99；R141 已改官方 500）
- **服务端**：`hero_recruit._affordable_count(p, pool_id, want)` 按 `pool_cost(pool_id,n)`（5 连价 `five*(n//5)` + 单抽价 `single*(n%5)`）从请求次数递减找可全额支付的最大 n；`count = min(30, continueNum)`（`recruit_type in (4,6) or continueNum>1`）；余额不足时 `continue_stopped=True` 只抽可支付次数；一次都抽不起回 493 error（`ITEM_NOT_ENOUGH`/`RESOURCE_NOT_ENOUGH`/`COIN_NOT_ENOUGH`）不抽不扣；返回 info 增 `continue_requested/continue_stopped`；`game_logic` 492 日志增 `continueReq/continueAct/continueStop`。连续招募仍跳过自动进阶（R131 规则 3）。
- **单测（163→164 项 OK）**：新增 `test_continue_recruit_auto_stop_round134`：池 1 铜币 1200 请求 10 → 2 抽（扣 1000→200，技能点 0/抽）；铜币 300 → RESOURCE_NOT_ENOUGH；池 2 帝国币 1000、type 6、请求 6 → 5 抽（扣 928→72，技能点 +50）；帝国币 0 → COIN_NOT_ENOUGH；池 600 券 2 → 2 抽；券 0 → ITEM_NOT_ENOUGH；存档保持。
- **实机范围**：仅重启+重连（10:55:39 `Login_C2S`；干净存档 14 技能/sp 1350/39002=9999/15 英雄）；连续招募未实机触发。
- **边界（如实）**：弹窗字段（recruitType/continueNum 档位/上限）、停止提示与剩余次数、493 是否需专门停止字段均未抓包；本服以 `493.pulls` 条数=实际次数、无专门停止字段（自建）；`MAX_RECRUIT_COUNT=30` 沿用；官方 `coinCost3`/三档价（`HeroLotteryPayMode.Three`）未对照（仍 5 连+单抽价）；普通单抽/五连余额不足仍为 `min(cost,bal)` 少扣（历史宽松行为，未改）。
- **证据**：`analysis/r134_continue_recruit_evidence.md`、图 546/r2059、清单 §CS Round 134。
- **下一批**：D6/D7 限定/赛季池官方内容与价格核对 → 连续招募入口可见条件（热更/隐藏池）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 106. Round 135（2026-12-29）：R133 保底计数证据矛盾核查 + 旧档 extro 归一（`extro_since`）+ 验收式实机

- **核查结论（B 类：真实代码缺陷 + R133 记录表述错误）**：`analysis/_save_before_r133_pity.json` 的 `hero_recruit.extro = {poolId:201, sinceOrange:2, sincePurple:2, beforeOrange:9, nextOrange:8(旧10进制), ...}`、`pityOrange=2`。R133 抽前 552 中 **池 600 `0/25` 是“非当前池默认值”**；累计状态挂在当前池 201 上，而 R133 补丁前的代码对当前池直接发旧字段 `9/8`（真实缺陷，R133 已在抽后补“按 since 派生”修复，池 201 归一为 2/23）。单抽池 600 读取共享 `sinceOrange=2` → 抽后 3 → `3/22`；日志 `pity=3` 是 `pityOrange` 2+1=3（与 since 2+1 数值同、含义异）。三数据点可同时成立；详见 `analysis/r135_extro_derivation_evidence.md`，R133 证据 §5 已更正。
- **修复**：`player_data.extro_since(e, kind)` —— 优先 `sinceOrange/sincePurple`；旧档无 since* 时由旧 10 进制 `next*` 反推 `(10-next)%10`（无 next 用 before）；`_hero_recruit_attr` 当前池派生与 `hero_recruit.recruit_hero` 计数均改用。单测 `test_extro_old_save_normalization_round135`：A（since=2 + 旧字段残留 9/8 → 登录 552 池 600 `2/23`、紫 `2/3`，非当前池 201 默认 0/25）；B（旧档无 since*、只有旧 9/8 → 反推 since=2 → 同 2/23）；单抽 1 次 → `3/22`、紫 `3/2`；552 与存档一致；**164→165 项 OK**。
- **验收式实机（注入 sinceOrange=2）**：备份干净档（`_save_before_r135_extro.json`）→ 注入 `extro={poolId:600, sinceOrange:2, sincePurple:2, 旧 before/next 9/8 保留, ...}, pityOrange=2, totalRecruitCnt=42` → 10:57:59 登录 `Login_C2S` + 552（8961B；`analysis/r135_552_login_pre_hex.txt` 为 `build_root_attr_ntf` 8947B body 原始 hex）→ 解码池 600 **`beforeOrange=2, nextOrange=23, beforePurple=2, nextPurple=3`**、池 201 `0/25`、池 4 `0/50`（图 547/r2064）→ 10:58:15 单抽 1 次（`492 body=17 38004001100120001804480008d8045000`，20052 技能卡、未出英雄）→ 日志 `RecruitHero pool=600 x1 … newHeroes=[] orange=0 pity=3 skillPoint+10 pulls=[[(20052,1)]] continueReq=0 continueAct=1 continueStop=False` → 抽后 552（`analysis/r135_552_after_pull_hex.txt`）池 600 **`3/22、3/2`**、池 201 `0/25`；存档 `sinceOrange=3, sincePurple=3, pityOrange=3, beforeOrange=3, nextOrange=22, beforePurple=3, nextPurple=2`（图 548/r2065）→ 恢复干净存档后 10:58:44 重连。
- **边界**：保底计数当时为**单一共享 `extro` 记录**（**R137 已改为按 poolId 分池持久化，见 §108**；`extro`/`pityOrange` 仅保留为最近池兼容镜像）；旧档反推以旧 10 进制公式为前提；抽卡保底/概率规则仍自建。
- **证据**：`analysis/r135_extro_derivation_evidence.md`、`analysis/r135_extro_live_log.txt`（8 行）、`analysis/r135_552_login_pre_hex.txt`、`analysis/r135_552_after_pull_hex.txt`、图 547–548、清单 §CS Round 135。
- **下一批**：D6/D7 限定/赛季池官方内容与价格对照与实机 → 连续招募入口可见条件（隐藏池/热更）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 107. Round 136（2026-12-29）：D6/D7 限定/赛季池官方配置审计——池 19「新人特选」时长修正为 30 天（实机）

- **审计**（`analysis/r136_pool_config_audit.txt`）：`HeroRecruitGeneralPool_replace.pbin`（115 行）+ base（24 行）逐池对照服务端 26 个池：名称、价格（f8：1=coin / 2=resource / 5=item，单抽 single + 五连 five）、featured（`f16+1000 == POOL_GROUP`）**全部一致**；500 传奇英杰官方行在 story-65535（R141 已对齐；旧自建 700 已移除）。价格含池 1 铜币 500/2500、池 2/5–13/17/18/414/512 帝国币 198/928、池 3/4 券 1/5、池 15/16 金币 198/928、池 19 金币 198/800(-20%)、201–203 帝国币 398/2000、600 江山画令 1/5。
- **修正**：官方 f39 池 19 写明“奖池持续时间为服务器开启后30天内”，服务端 `POOL_DURATION_HOURS[19]` 原为 168h（7天，自建）→ 改 **720h**；池 15/16「开服持续5日」→120h 已一致；池 600 f39 无时长（168h 自建 ⚠️）；201–203 为 720h（自建 ⚠️）。
- **实机（图 549/r2069）**：11:01:24 重启重连 → 退出旧缓存招募页重进（11:02:00 `1287` → `1288` 315B，池 19 `durationTime=720`）→ 选「新人特选」：左侧显示 **「29天22小时 后结束」**（修正前 r2059 为“6天22小时”）；主体显示官方规则文案（特选英雄 50次内必得 / 剩余次数 50/50 / 招募5次 800 -20% / 10次必赠史诗或传奇 / 50次必赠特选传奇英雄，客户端配置展示）。未抽卡未改档；实机后干净存档在线。
- **测试（165 项 OK）**：1288 用例增 `pools[19].durationTime==720` 与 `POOL_DURATION_HOURS[19]==720` 断言。
- **边界（如实）**：抽卡保底/概率规则仍自建（未按官方“每5次必得传奇英雄”“池 19 50 抽内必赠特选 5 选 1”“每次必赠史诗或传奇”重做）；池 600/201–203 时长自建；官方开放/结束时间字段未在可读表定位；D6/D7 仍 ⚠️。
- **证据**：`analysis/r136_d6d7_pool_audit_evidence.md`、`analysis/r136_pool_config_audit.txt`、图 549/r2069、清单 §CS Round 136。
- **下一批**：按官方 f39/保底规则实现池 19「50 抽内必得特选（5 选 1）」与「每 5 次必得传奇英雄」保底（先核对池内容/信物转换口径）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 108. Round 137（2026-12-29）：`hero_recruit.extro`/pity 改为按 poolId 分池持久化（修复跨池共享保底计数）+ 实机验收

- **问题**：R133–R135 的保底/pity 为单一共享记录（`extro`+`pityOrange`+全局 `totalRecruitCnt`），抽 A 池会改变 B 池计数，属玩家可感知的等价性缺陷。
- **改动**：权威状态 `hero_recruit.extroByPool={str(poolId):{gainedOrange,totalRecruitCnt,sinceOrange,sincePurple,pityOrange}}`；`get_extro_states` 旧档迁移（旧单一 `extro` 归到其 `poolId` 池；缺 since* 由旧 10 进制 `before/next` 反推；`pityOrange`/池累计取旧全局值；其它池 fresh）；`recruit_hero` 只读写本次池（池 pity、池累计、池 gained）；552 `extroInfo(26)` 每池一条由对应池 state 派生；1288 `explicitInfo` 取最近池（隐藏归一 600）state；`extro`/`pityOrange` 仅保留为最近池兼容镜像、全局计数保留。
- **单测（165→166 项 OK）**：`test_extro_per_pool_independence_round137`：fresh；A=600 抽 1 → 仅 A `1/24、1/4`、B=15 仍 `0/25、0/5`、1288 `(600,24,4)`；B=15 抽 1 → 仅 B `1/24`、A 保持、1288 `(15,24,4)`；隐藏池 2 独立、A 不变、1288 `(600,24,4)`；存档重建持久化；旧档迁移 A（201 since2/gained1/旧9/8/全局42/pity2 → 201 `2/23、2/3`、gained1、idx42、pity2；600 fresh；抽 600 → 201 保持、600 `1/24`）；旧档迁移 B（无 since* → 反推 2）。更新 `test_hero_recruit_and_growth`（池 2 累计、池 600 fresh）及三处 `run()` 清各池 pityOrange。
- **实机（图 550–551；`analysis/r137_perpool_live_log.txt` 6 行）**：备份 `_save_before_r137_perpool.json`，注入 `extroByPool={"600":{since2,sinceP2,pity2,total42},"15":{fresh}}`、镜像 extro pool600 旧 9/8、`pityOrange=2`、全局 total 42 → 11:05:01 登录 552（8961B；`r137_552_login_pre_hex.txt` 8947B body）→ **A 600 `2/23、2/3`；B 15 `0/25、0/5`**；201 `0/25` → 11:05:20 **A 池单抽**（`492 body=17 38004001100120001804480008d8045000`，20058 技能卡未出英雄）日志 `orange=0 pity=3 skillPoint+10 pulls=[[(20058,1)]]` → 抽后 552（`r137_552_after_pull_hex.txt` 8955B）→ **A `3/22、3/2`；B 仍 `0/25、0/5`**；201 `0/25`；存档 `extroByPool.600={gainedOrange0,totalRecruitCnt43,sinceOrange3,sincePurple3,pityOrange3}`、`15` 不变（图 550/r2071）→ 11:05:49 重登保持（图 551/r2072）→ 恢复干净存档 11:06:10 重连。
- **边界**：gainedOrange/recruitIndex 每池语义为自建解释；552 仅下发 `POOL_GROUP` 25 池（官方 320 条）；抽卡保底/概率当时仍自建（**R138 池19 50抽特选、R139 每5次必得传奇、R140 规则表+池19每10抽史诗/传奇均已实现**，见 §109–§111；每次必赠史诗或传奇仍未逐抽限制）；R136 已修池 19 时长 30 天（720h）。
- **证据**：`analysis/r137_perpool_extro_evidence.md`、`analysis/r137_perpool_live_log.txt`、`analysis/r137_552_login_pre_hex.txt`、`analysis/r137_552_after_pull_hex.txt`、图 550–551、清单 §CS Round 137。
- **下一批**：按官方 f39/保底规则实现池 19「50 抽内必得特选（5 选 1）」与「每 5 次必得传奇英雄」保底 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 109. Round 138（2026-12-29）：池 19「新人特选」官方 f39 规则实现——50 抽上限 + 第 50 抽必赠特选英雄（实机）

- **官方 f39**：50 抽内必赠特选英雄之一（孙尚香/李广/廉颇/项楚/汉尼拔）；总计可抽 50 次，抽满后卡池自动隐藏（客户端页面显示「特选英雄 50次内必得 / 剩余次数 50/50 / 招募5次 800 -20% / 10次必赠史诗或传奇 / 50次必赠特选传奇英雄」）。
- **服务端**：`NEWBIE_SPECIAL_POOL_ID=19`、`NEWBIE_SPECIAL_MAX_PULLS=50`、`NEWBIE_SPECIAL_HERO_IDS=(40,48,58,7,23)`；`recruit_hero`：按池 19 独立累计截断（`count>remain` → 只抽 remain、`limit_stop=True`）；`remain<=0` → 493 error `RECRUIT_LIMIT`（不抽不扣）；第 50 抽强制特选英雄卡（`_grant_hero_card_item`：未拥有优先→`ensure_hero`+卡道具 1040/1048/1058/1007/1023；已有→信物）；`specialGranted` 每池一次；`_fresh_pool_state`/状态写入/info/日志（`limitStop/specialHero`）同步。
- **单测（166→167 项 OK）**：`test_pool19_newbie_special_guarantee_round138`：total=48 五连（800 金币）→ 截断为 2 抽、末抽 1040 孙尚香、`newHeroes=[40]`、`extroByPool.19={total50,specialGranted true,gained1,since0}`、金币 −396、552 池 19 `gained1/idx50/before0/next25`、池 600 不变；再抽 → `RECRUIT_LIMIT`；total=49 单抽且孙尚香/项楚已拥有 → 强制李广 1048。
- **实机（图 552–553；`analysis/r138_pool19_live_log.txt` 9 行）**：备份 `_save_before_r138_pool19.json`，注入池 19 total=48 → 11:09:20 重连 → 新人特选 →「招募5次」→ 金币确认（800）→ 11:10:17 `492 body=16 38004001100220001804480008135000` → 日志 `RecruitHero pool=19 x2 … spentGold=396 newHeroes=[40] orange=1 pity=0 skillPoint+20 pulls=[[(20057,1)],[(1040,1)]] continueAct=2 limitStop=True specialHero=40` → 结果页 **2 张：谋略训练 + 孙尚香（新 5★）**（图 552/r2078）；存档 `extroByPool.19={gained1,total50,since0,specialGranted true}`、英雄 15→16、金币 1000000019→999999623 → 11:11:11 再抽 → `RecruitHero rejected pool=19 x0: RECRUIT_LIMIT` → 493 error（图 553/r2079），存档不变 → 11:11:46 重登保持 → 恢复干净存档 11:11:59 重连。
- **边界**：第 50 抽触发（“不晚于 50 抽”）；候选/未拥有优先为自建；「每5次招募必得传奇英雄」（600/15/16）与「10次必赠史诗或传奇」当时未按官方重做（自建 5 抽/10 抽保底）——**R139 已实现每5次传奇、R140 已实现规则表与池19每10抽史诗/传奇**（见 §110/§111）；客户端“剩余次数 50/50”为客户端展示。
- **证据**：`analysis/r138_pool19_special_evidence.md`、`analysis/r138_pool19_live_log.txt`、图 552–553、清单 §CS Round 138。
- **下一批**：实现「每5次招募必得传奇英雄」（600/15/16，必得 5★）与「10次必赠史诗或传奇」口径核对 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 110. Round 139（2026-12-29）：官方 f39「每 5 次招募必得传奇英雄」（池 600/15/16）实现 + 实机

- **规则**：f39 池 600「每5次招募必得传奇英雄」；15/16「开服持续5日；每5次招募必得传奇英雄」；客户端万里江山页「每次普通招募必赠史诗或传奇 / 每5次普通招募必赠传奇」（图 555/r2083）。
- **实现**：`FIVE_PITY_LEGEND_POOLS=(600,15,16)`；`recruit_hero` 按池 `pityOrange` **逐抽计数**，每满 5 抽强制 `_ensure_card(featured, allowed)`（5★ 英雄卡；未拥有优先；全部已拥有→信物）；不受本批是否已出其它英雄影响；抽到重置；其余池旧规则；10 连 featured 保底保留。
- **单测（167→168 项 OK）**：`test_five_pity_legend_round139`：5 连第 1 抽已出英雄 1 仍第 5 抽传奇；单抽前 4 无英雄→第 5 抽传奇/pity 0→第 6 抽不强制；10 连第 5/10 抽各传奇。
- **实机（图 554–555；`analysis/r139_pool600_live_log.txt` 10 行）**：注入池 600 `{totalRecruitCnt4,sinceOrange4,sincePurple4,pityOrange4}` → 11:14:28 重连 → 万里江山页提示 2/22 → 11:16:02 单抽 `492 body=17 38004001100120001804480008d8045000` → 日志 `RecruitHero pool=600 x1 … newHeroes=[8] orange=1 pity=0 skillPoint+10 pulls=[[(1008, 1)]]` → 结果页（图 554/r2085，新英雄 8）；存档 `extroByPool.600={gained1,total5,since0,sincePurple0,pity0}`、英雄 15→16；552 池 600 `gained1/idx5/before0/next25`；11:16:39 重登保持；恢复干净存档 11:17:00 重连。
- **边界**：池 pity 逐抽近似（抽到任何英雄重置）；10 连另保留自建 featured 保底；池 19 十连当时仍给 featured 12（**R140 已修复**：改为累计每 10 抽必得史诗/传奇，见 §111）；「每次/10次必赠史诗或传奇」未逐抽限制。
- **证据**：`analysis/r139_five_pity_legend_evidence.md`、`analysis/r139_pool600_live_log.txt`、图 554–555、清单 §CS Round 139。
- **下一批**：按官方「每次必赠史诗或传奇 / 10次必赠史诗或传奇」核对抽卡内容保底 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## 111. Round 140（2026-12-29）：逐池 f39 规则表 + 池 19「10 次必赠史诗或传奇」实机阈值−1

- **规则表**：新增 `server/hero_recruit_rules.json`（`_source`=`HeroRecruitGeneralPool_replace.pbin` f39 + 客户端招募页展示逐池抽取）：600/15/16「每5次招募必得传奇英雄」，19「10次必赠史诗或传奇 / 50次必赠特选传奇英雄 / 总计50抽 / 720h」，时长 600=168h（自建 ⚠️）、15/16=120h、19=720h。服务端 `POOL_RULES` 派生 `FIVE_PITY_LEGEND_POOLS=(15,16,600)`、`TEN_PITY_EPIC_POOLS=(19,)`、`RULE_POOL_IDS=(15,16,19,600)`、`NEWBIE_SPECIAL_MAX_PULLS=50`/`HERO_IDS=(40,48,58,7,23)`，`POOL_DURATION_HOURS` 合并表内时长。
- **实现**：规则表池只按其 f39 规则执行——600/15/16 为每 5 抽传奇（R139）；池 19 不再走通用 5 抽保底与 10 连 featured 12，改为按池累计每满 10 抽必得史诗/传奇英雄卡（`_ensure_card`，池内均 5★；未拥有优先，全部已拥有→featured 信物）；第 50 抽特选仍后置覆盖末抽、`specialGranted` 一次、50 抽上限 `RECRUIT_LIMIT`；其它池保持通用自建 5 抽/10 连。返回 `ten_epic`，492 日志加 `tenEpic/fiveLegend`。修复旧缺陷：池 19 十连第 1 抽曾强改 featured 英雄 12。
- **单测（168→169 项 OK）**：`test_round140_pool_rules_and_thresholds`——规则表断言；池 19 十连第 1 抽保持技能卡 20053、第 10 抽英雄 12（卡 1012、`ten_epic=[9]`）；池 19 累计 9→五连第 1 抽 1012、第 5 抽自然技能卡（不再通用 5 抽保底）、`total14/since0/pity0`、552 `gained1/idx14/before0/next25`，再单抽 15→`since1/pity1/before1/next24` 不重复触发；池 15 pity=4→英雄 27（1027）、池 16 pity=4→英雄 1（1001），pity→0、total→5、552 分池；更新 `test_all_recruit_pools_and_milestone` 按规则表断言。
- **实机（图 556–557；`analysis/r140_pool19_ten_pity_live_log.txt` 10 行）**：备份 `_save_before_r140_pool19.json`，注入池 19 `{gainedOrange0,totalRecruitCnt9,sinceOrange2,sincePurple2,pityOrange2,specialGranted false}`（保留池 201）→ 11:21:40 登录 552 池 19 `2/23、2/3、idx9` → 新人特选页（图 556/r2089，剩余次数 50/50，底部“10次必赠 史诗或传奇 50次必赠特选传奇英雄”）→「招募5次」→ 确认框 800（r2090）→ **11:22:41** `492 body=16 38004001100220001804480008135000` → 日志 `RecruitHero pool=19 x5 free=False … spentGold=800 … newHeroes=[12] orange=1 pity=0 skillPoint+50 pulls=[[(1012,1)],[(20004,1)],[(20020,1)],[(20057,1)],[(20024,1)]] continueAct=5 continueStop=False limitStop=False specialHero=0 … tenEpic=[0] fiveLegend=[]` → 493(109B)；结果页（图 557/r2093）5 张：**萨拉丁（5★ 新，英雄 12）**、进裂 4★、连击 4★、谋略训练 2★、怒不可遏 4★；技能点 1350→1400（+50）；金币 1000000019→999999219（−800）。存档 `extroByPool.19={gainedOrange1,totalRecruitCnt14,sinceOrange0,sincePurple0,pityOrange0,specialGranted false}`、英雄 15→16；抽后 552 池 19 `0/25、0/5、gained1、idx14`，池 201 保持 `2/23、2/3`、池 600 fresh。11:23:53 重登保持；恢复干净档 11:24:22 重连（14 技能/15 英雄/无英雄 12/`extroByPool` 仅 201）。
- **阈值−1 序列**：600 `pityOrange=4`→第 5 抽传奇（R139 实机，英雄 8/1008）；15/16 `pityOrange=4`→第 5 抽传奇（仅单测，隐藏池：27/1027、1/1001）；19 累计 9→第 10 抽萨拉丁（R140 实机）；19 total=48→第 50 抽孙尚香（R138 实机，余量 2 抽截断实扣 396 vs 确认框 800）；19 total=49→第 50 抽李广（R138 单测）。
- **800 vs 396**：R140 本次距上限余 41 → 满 5 抽，实扣 800（确认框 800、日志 spentGold=800、原始档 1000000019→999999219），无 396 差异；396 只出现在 R138 total=48 被 50 抽上限截断为 2 抽（198×2）。重登后原始档金币读为 999999999 系 `Player.__post_init__` 沙盒补足（非扣费差异）。
- **边界**：池 15/16 仅单测；5 抽（pity 逐抽、抽到任何英雄重置）与 10 抽（按池累计每满 10 抽）重置细则为按文本自建；池 19 页面仅「招募5次」→ 阈值−1 用五连，第 10 抽落本批第 1 张；规则表池不叠加通用 5 抽，600/15/16 保留 10 连 featured 自建保底；池 19 全部已拥有时给 featured 信物而非英雄卡；其它池仍通用自建 5 抽/10 连；「每次普通招募必赠史诗或传奇」未逐抽限制。
- **证据**：`analysis/r140_pool_rules_and_ten_pity_evidence.md`、`analysis/r140_pool19_ten_pity_live_log.txt`、`analysis/r140_552_login_pre_hex.txt`、`analysis/r140_552_after_pull_hex.txt`、图 556–557、清单 §CS Round 140。
- **下一批**：D9 招募豪礼 / D18b 英杰池 AOEPBIN 阻塞项（尝试从客户端运行时内存/已解码缓存取得 `AtlasRewardData`、`CollectorHeroConfData` 的官方阈值/池配置；能读则对齐实机，不能则给出可复核证据保持官方对照 ⚠️）→ D10 心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）复核 → D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §116）→ D15/D16 天赋装备。

## 112. Round 141（2026-12-29）：官方英杰池 500 纠错/对齐（D18b，实机）+ AOEPBIN 阻塞复核（D9/D18b）

- **关键发现（纠错）**：官方 `pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin`（330 行）含 type=8（`HRPT_YingJieRecruit`）池行 **row 500**：`{1:500, 2:8, 8:{3:1,4:5,5:2055}, 11:1000, 12:'传奇英杰', 13:'每次普通招募获得10点技能点，并赠送随机英雄或技能', 15:4997, 16:26, 18:10, 19:'ui_n_menuhero', 20:'legend', 28:3, 36:200, 38:1, 40:99999, 50:1026}` → 官方池 id **500**、名称 **传奇英杰**、2055 券单抽 1/五连 5、featured **26 赵云**、每次 10 技能点、每日上限 **200**；`HeroRecruitGeneralConfig_replace`（65535）有 57 行「传奇英杰」（heroId 1–56+154 陆逊）。story-1004 replace（115 行）没有该行 → R98/R99 误判“官方无 type=8 池”而自建 700；官方行实际在 story-65535 表，R42 曾试切 story 65535 失败回滚故此前未见。（历史 R99；R141 已改官方 500）
- **实现**：`analysis/r141_patch_pool500_yingjie.py` 把 65535 表 row 500 原始字节并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（删除自建 700；119 行/88664B/md5 `9301dd1d5f3612e75751267a6407da42`；改前表备份 `_hotfix_before_r141_pool500.pbin`），随 1379 写入 story-1004 overlay。`hero_recruit`：`YINGJIE_POOL_ID=500`、`YINGJIE_TICKET_ITEM=2055`、`YINGJIE_HERO_IDS`=官方 57 名（前 20 为实机殿堂枚举优先顺序，其余 37 按官方表序追加）、`POOL_GROUP[500]=1026`（featured 26）、`POOL_NAMES[500]='传奇英杰'`、`POOL_COST_CFG[500]={'item':2055,'single':1,'five':5}`、`MISSING_GROUP_POOL_IDS` 700→500；`_draw_yingjie`/激活逻辑不变。（历史 R99；R141 已改官方 500）
- **单测（169→170 项 OK）**：`test_yingjie_official_pool500_config_round141`：常量/57 名单；热更表 row 500 逐字段且 700 已删、600/201 保留；单抽 pool 500→女帝 1015、2055 5→4、`is_collector_hero`+`attr_point=10`；1288/1481 含 500 不含 700；1337 含 2000026/2000015；552 extroInfo 含 500；旧 yingjie 测试 note/列表/预览断言改 500。
- **实机（图 558–559；`analysis/r141_pool500_live_log.txt` 22 行）**：恢复干净档 + 注入 2055×5 → 11:45:45 登录 552(8961B)+1379(73583B) → 设备 overlay md5 `9301dd1d…` 一致（logcat `UpdateConfigMgr update finish`）→ 回主城重进招募 11:46:39 `1287`→`1288(315B)` → 左侧「**传奇英杰** 活动 可招募 5」、按钮「英杰招募 1（券）」、官方文案「每次传奇英杰招募必赠 传奇 英雄并激活该英雄的 传奇英杰状态」、右下「今日招募次数上限：200」（官方 f36）（图 558/r2104）；券 0 时客户端弹「传奇英杰招募券不足」（r2103，未发 492）；11:47:38 `492 body=17 38004001100120001808480008f4035000` → 日志 `RecruitHero pool=500 x1 free=False spentSilver=0 spentGold=0 spentItem={'item_id': 2055, 'amount': 1} … newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154, 1)]] continueAct=1 limitStop=False specialHero=0` → 493(41B) → 552(9296B) → 新英雄/视频页「**获得英雄陆逊 / 陆逊已激活传奇英杰状态 / 陆逊 5★ 英杰**」（图 559/r2106；女帝 15 已拥有故首位未拥有为 154 陆逊）。存档：`extroByPool.500={gained1,total1,since0,sinceP0,pity0}`、2055 5→4、英雄 15→16、陆逊 `is_collector_hero=true/attr_point=10/star5`、sp 1350→1360、金币不变；552 池 500 `0/25、0/5、gained1、idx1`（600 fresh、201 保持 2/23）。11:48:19 重登保持；11:48:51 恢复干净档（15 英雄/无 2055/`extroByPool` 仅 201/金币 1000000019）。
- **AOEPBIN 阻塞复核（D9/D18b）**：`AtlasRewardData.pbin`(600B, md5 `a261e725…`)/`CollectorHeroConfData.pbin`(25215B, md5 `803f3ab6…`) 在 APK 与设备缓存完全一致，AOEPBIN/AES-256-GCM（64B 头：magic/ver/alg/keyId/plain len 520·25135/stored len 536·25151/salt 16B）；密钥需官方登录服务器凭证经 `PbinKeyProvider.InstallServerToken` + `PbinKeyDerivation`（HKDF info `AOE-PBIN-SERVER-ROOT-v1`/`AOE-PBIN-AESGCM-v1`、23 int32 key material、`AOE-PBIN-AAD-v1`）派生；沙盒/APK/config/local-server/PlayerPrefs 均无凭证。Frida 17.17 attach pid 23683 扫描 rw- 12,869MB/5,063 区间：解密表头 `table_AtlasRewardData\n`/`table_CollectorHeroConfData\n`/`table_HeroSkillQualityConf\n` **0 命中**（仅 IL2CPP 类型名与 AOEPBIN 密文缓冲）；1GB Lua 堆（mem23，base 0x4f14c000000）无 `showCfg` 明文行表；`Menu_HeroCollect` 显示数字全部来自服务端 `atlasTask.cur/num`；`CollectorHeroConfData` 字段（id/portraitFrame/numProps/desc/itemId/portraitId/itemNum/cardId/skillPoints/effectIndex/videoPath/sortIndex/portraitEffect/isCollect/battleHeadFrame/headFrame）为殿堂/激活配置、不含英杰池规则。→ D9 官方阈值仍 ⚠️（R141 时自建 30137×1/30136×2 保持；**R143 已按图标旁证对齐 23002×1 / 23001×2**，见 §114；本次点击奖励图标误触发 1466 领取 id=3，已恢复干净档）；D18b 官方池 id/名称/价格/封面/上限/57 名单已对齐，概率/保底/优先顺序仍 ⚠️。
- **边界**：官方 500 行无 f39 → 概率/保底/优先顺序自建；「今日上限 200」仅客户端展示、服务端未强制；依赖 1379 热更（story-1004 原表无 500 行；未修改客户端不会出现）；五连入口客户端隐藏仅单测；前 20 优先顺序自建；其余 37 英杰未逐一激活实机；D10/D13/D15/D16 本轮未推进。
- **证据**：`analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md`、`r141_pool500_live_log.txt`、`r141_patch_pool500_yingjie.py`、`_hotfix_before_r141_pool500.pbin`、`r141_frida_scan.py`、`r141_memscan2/3.out`、`r141_maps.txt`、`mem23/arena.bin`（仅本地）、图 558–559、清单 §CS Round 141。
- **下一批**：D9 官方奖励/阈值（AOEPBIN 保持 ⚠️；图标→item 匹配或 65535 替换表）→ D10 心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）复核 → D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §116）→ D15/D16 天赋装备；英杰每日上限 200 服务端强制（可选）。

## 113. Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）；R144 已接入心愿（§115）

- **规则**：官方 story-65535 `HeroRecruitGeneralPool_replace` row 500 `f36=200`；客户端「传奇英杰」页显示「今日招募次数上限：200」（R141 已实机）。R141 时仅客户端展示、服务端未强制；本轮在服务端强制。
- **实现**：`server/hero_recruit_rules.json` 新增顶层 `daily_limits: {"500": {"daily_limit": 200, "source": "...row 500 f36=200...", "rule": "..."}}`；`hero_recruit.DAILY_LIMITS` 由表派生（缺表回退 `{500: 200}`）。`recruit_hero` 新增每日上限块（池 19 上限块之后、英杰券预检之前）：状态 `hero_recruit.dailyLimitCounts[str(pool)]={date,count}` 随存档持久化、**本地日期跨日自动归零**；`remain<=0` → 493 error `RECRUIT_LIMIT`（不抽不扣）；`count>remain` → 截断为余量（`daily_limit_stopped=True`，扣费/券/发奖/计数按实际次数）；抽后 `count += 实际次数`，并把 `poolDaily[500]` 同步为当日计数（552 `recruitLimit.dailyRecruitTimes` 对齐；`durationToFresh` 仍到次日零点）；info 增 `daily_limit_stopped/daily_limit/daily_used`；492 日志尾部增 `dailyStop=%s dailyUsed=%d dailyLimit=%d`。
- **单测（170→171 项 OK）**：`test_yingjie_daily_limit_200_round142`——A 当日 199→单抽第 200 次成功（count=200、2055 1000→999、女帝 15、552 `dailyRecruitTimes=200`、存档保持），再抽 `RECRUIT_LIMIT`（券/英雄/计数/池累计不变）；B 当日 198+五连 5 券→余量 2 只抽 2（`recruit pool=500 x2`）、扣 2 券（5→3）、英雄 15/154、count=200，再抽 `RECRUIT_LIMIT`；C 跨日（昨天 200→今天单抽成功 count=1、券 5→4），池 500 满 200 时池 600 单抽仍成功。
- **实机（图 560–562；`analysis/r142_yingjie_daily_live_log.txt` 13 行）**：备份 `_save_before_r142_yingjie_daily.json`；注入 `items["2055"]=5`、`dailyLimitCounts.500={"date":"2026-12-29","count":199}` → 11:52:53 登录 552(8968B)+1379(73583B) → 跳过缓存陆逊展示回传奇英杰页（图 560/r2109：可招募 5、今日上限 200）→ **11:53:19 单抽（第 200 次）**：`492 body=17 38004001100120001808480008f4035000` → 日志 `RecruitHero pool=500 x1 … spentItem={'item_id': 2055, 'amount': 1} … newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154, 1)]] … tenEpic=[] fiveLegend=[] dailyStop=False dailyUsed=200 dailyLimit=200` → 493(41B)+552(9297B)；存档 `dailyLimitCounts.500={date:2026-12-29,count:200}`、`poolDaily.500=200`、2055 5→4、英雄 15→16、sp 1350→1360（图 561/r2112：可招募 4）→ **11:53:55 第 201 次**：客户端仍发 `492` → `RecruitHero rejected pool=500 x0: RECRUIT_LIMIT` → 493(38B) `hex=002408ed0310241801220d524543525549545f4c494d49542894d3bbffab3430fbd3bbffab34` → 客户端弹通用「protoId: 492 errorCode: 1」（图 562/r2113），存档不变（count=200、2055=4、英雄 16、sp 1360）→ **11:54:23 重登保持**（552 `recruitLimit[500]` `dailyRecruitTimes=200/totalRecruitTimes=1/durationToFresh=43527`）→ 11:54:52 恢复干净档（15 英雄/无 154/无 2055/无 dailyLimitCounts/`extroByPool` 仅 201/金币 1000000019）。
- **D10 心愿配置复核（纠错，未实现；R144 已接入，见 §115）**：`analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin`（1635B/26 行；65535 版 4634B/81 行）可读；story-1004 `HeroRecruitGeneralPool_replace`（115 行）含 **26 个心愿池行** id `319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549`（与 Wish 表 26 行对应；65535 池表反而不含）。样例：319 心愿招募 type=4 cost{1:15,3:198,4:928} f11=500 f15=96 f18=10 f20=wishstone f28=4 f36=200；322 周年心愿/326 开拓心愿/368 起航心愿/549 新服心愿 f11=250 f36=250；Wish 行 319 `{1:1,2:1,3:{1:1,2:160,3:10,4:1},4:[{1:48,2:2300222},{1:88,2:2300223},{1:148,2:2300224}],5:'0'}`、368 `…4:[{1:25,2:2300222},{1:50,2:2300223},{1:80,2:2300224}]`；协议 2199 `ChooseRecruitWish_C2S` / 2205 `GetWishRecruitActiveReward_C2S`。此前 R119 结论“无心愿配置表”不完整（只搜 dev_cfg/device_pbin）。本服 `POOL_GROUP` 未含 319..549、未消费 Wish 表/2199/2205 → **D10 心愿当时 ❌/未实现（R144 已接入，见 §115）**；性质更正为“官方配置与池行存在（story-1004），当时本服尚未接入 26 个心愿池与选心愿/领奖流程（R144 已接入，见 §115）”；R119 旧表述已补注更正。
- **边界**：英杰每日上限客户端未本地化错误文案（仅通用 `protoId: 492 errorCode: 1`）；「今日招募次数上限：200」为客户端静态文案（不显示已用/剩余）；按本地日历日；五连客户端隐藏仅单测；f40=99999 总上限未强制（语义未定位）；跨日仅单测；心愿仅复核未实现（R144 已接入，见 §115）。（历史记录；R149：装备锻造已实机闭环，见 §120）
- **证据**：`analysis/r142_yingjie_daily_limit_and_wish_recheck_evidence.md`、`r142_yingjie_daily_live_log.txt`、`_save_before_r142_yingjie_daily.json`、图 560–562、清单 §CS Round 142、`server/hero_recruit_rules.json`（daily_limits 段）。
- **下一批**：D10 心愿池接入（26 个心愿池 + WishRecruitControlConfig 字段语义 + 2199/2205 + 实机）→ D9 官方奖励/阈值（AOEPBIN 保持 ⚠️）→ D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §116）→ D15/D16 天赋装备。

## 114. Round 143（2026-12-29）：清单/D18b 状态列与旧句修正 + D9 图鉴领奖奖励按图标旁证对齐（实机）

- **监督要求的残留修正**：清单 D18 状态列「英杰池 700 为自建方案」、D18b 状态列「自建英杰池 700」→ 改为官方 500「传奇英杰」事实（type=8、名称传奇英杰、2055 券 1/5、featured 26 赵云、57 英杰、每日上限 200 已服务端强制(R142；R141 时仅客户端展示)；概率/保底/优先顺序自建；700 已移除、依赖 1379 热更）。D18/D18b 正文 R99 段与自建池 700 描述加「历史；R141 已改官方 500」并补官方 500 事实。
- **旧句清理**：清单/README/update-record：`可见池 600/700`→`600/500（R141 前 700）`、`hotfix=replace+{201,202,203,700}`→`{201,202,203,500}`、`700 英杰招募官方无行（自建）`→`500 传奇英杰官方行在 story-65535`、`700 英杰招募：…`→`500 传奇英杰（R141 前自建 700；…每日上限 200 已服务端强制 R142…）`；R98/R99 历史段（行 700/pool=700/自建英杰池 700）逐条加历史/R141 标记；`analysis/d18_collector_evidence.md` 顶部加当前状态横幅、`d8c/r133/r134/r136` 证据同步修正。保留的「官方无 type=8」仅为纠错语境（“此前误判”）。收尾一致性 grep 加入 `700/type=8/英杰池` 并复核：无未标记的“当前仍为 700/自建英杰池/官方无 type=8”陈述。
- **D9 奖励对齐（图标旁证）**：官方图鉴豪礼行图标（金/紫“胡须头像币”×1/×2，r2097/r2124）与 ItemConfData **23002 通用传说信物**（q5，金，icon 23002）/ **23001 通用史诗信物**（q4，紫，icon 23001）背包图标一致（图 566/r2121、567/r2122）；原自建 30137 帝国金币/30136 霸主金币 图标（金卷纹/另一紫币）不匹配。`player_data.ATLAS_TASK_REWARDS` 改 `{1..10:[(23002,1)]},{13..19:[(23001,2)]}`；单测 `test_hero_atlas_task_1466_grants_reward` 更新（id1→[(23002,1)]、新增 id13→[(23001,2)]；171 项 OK）。
- **实机（图 563–567；`analysis/r143_d9_reward_icon_live_log.txt` 12 行）**：进度豪礼页（图 563/r2124）→ 12:02:54 领取 id=3 `1466 body=2 0803` → 日志 `GrantAtlasReward id=3 granted=[{'id': 23002, 'n': 1}]` → 1467(31B) `hex=...08dab3011001` → 弹窗金胡须头像币×1（图 564/r2125，与官方行图标一致）→ 12:03:09 领取 id=14 `1466 body=2 080e` → `GrantAtlasReward id=14 granted=[{'id': 23001, 'n': 2}]` → 弹窗紫胡须头像币×2（图 565/r2126）→ 存档 hasReward id1/2/3/13/14=true、items 23001 2→4、23002 1→2、旧 30136=30137=2 未动 → 12:03:38 重登保持（552 8981B，atlasTask id3/id14 hasReward=1、17 行）→ 12:04:08 恢复干净档（15 英雄/无 23001/23002/30136=30137=2/claimed 仅 1,2,13/金币 1000000019）。
- **边界**：奖励道具身份为**图标旁证**（非 AtlasRewardData 直读；官方 rewardId 数值仍未知）；档位阈值 num 仍自建 → **D9 官方对照仍 ⚠️**；本次实机在注入 23001/23002 的存档上验证增量（2→4、1→2），干净档从 0 起新增由逻辑/单测保证；图 566/567 为注入态（已恢复干净档）。R142 英杰每日上限 200 已完成实机（§113；即监督“下一批”项）。
- **证据**：`analysis/r143_checklist_corrections_d9_reward_icon_evidence.md`、`r143_d9_reward_icon_live_log.txt`、图 563–567、清单 §CS Round 143。
- **下一批**：D10 心愿池接入（26 个心愿池 319..549 + WishRecruitControlConfig 字段语义 + 2199/2205 + 实机）；奖池推荐/复刻日历；D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §116）；D15/D16 天赋装备；D9 阈值仍 ⚠️。

## 115. Round 144（2026-12-29）：D10 心愿招募接入（26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡；实机，175 项测试）

- **目标与完成度**：D10 心愿由 R142 记录的“配置存在、未接入”转为**功能实机 ✅ / 官方对照 ⚠️**：26 个官方心愿池（319–549，story-1004，非自建行）接入服务端池体系；WishRecruitControlConfig（26 行）/WishSelectPoolConfig（27 行，26 个被引用，80 候选）解析；2199 选心愿、2205 领档位奖励、552 wishControl(12)/wishPoolRewardIdSet(43)、1288 26 池、493 field14 wishSlotInfo 全部接入并实机。
- **官方配置**：`analysis/r144_build_wish_config.py` → `server/wish_recruit.json`（160,430B）：26 池行（f8 价格：319/368 帝国币 198/928、330/345 等金币 198/928、376 特选招募券 99103×1/×5；f12 名称；f15 sort；f18=10；f44=wishConfigIdx；f45-48 wishBgId；330/478 f16=30 f50=1030）；Wish 控制行（wishId=1；slotInfo guaranteedCount/wishPoolId/intoLimit；activeRewardInfo recruitCnt/rewardId）；WishSelect 候选（2000xxx 英雄/2020xxx 技能，HeroRecruitGeneralConfig 1004 映射名称/物品）；奖励包 RewardConfData_15/17：2300222/223/224→30092 限时卡池招募券×1/×3/×5；2300311/312→7003 帝国币×100、2300313→×200、2300326/327/328→×100；2500285→42123 30天祥云祈愿头像框×1。
- **服务端**：新增 `server/wish_recruit.py`（wishState/choose_wish/claim_active_reward/build_wish_control/wish_reward_id_set）；`hero_recruit.py`：WISH_POOL_IDS 并入 POOL_GROUP(25→51)/POOL_NAMES/POOL_COST_CFG/POOL_SKILL_POINTS/DISPLAY_POOL_IDS(20→46 条 field1)、`_draw_wish_one`（官方候选并集等概率）、`_wish_draw_batch`（逐抽积分/保底/提前完成/完成停分/多槽；跳过通用 5 抽/10 连保底）、493 field14、预览=候选并集；`player_data.py`：552 extroInfo field12 wishControl（51 池，未选也发 slots 全 rewardId=0）、heroRecruit field43 wishPoolRewardIdSet（packed）；`game_logic.py`：2199→2200+552、2205→552+2206{1:ItemArray}；492 日志 `wishGuaranteed/wishFinished/wishSlots`。
- **协议/字段（实机+反汇编）**：`2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a`（376；槽1 荆轲 2000088、槽2 张良 2000059）→ 2200 + 552；`2205` 第二字段实为 **recruitCnt 阈值**（`08f8021032`=50、`08f8021064`=100、`08f80210a001`=160），不是序号；领奖条件 `extro.recruitIndex>=recruitCnt`；`activeRewarded`=[50,100,160]（已领阈值集合）；`wishPoolRewardIdSet`=[2000088,2000059]=finishWishReward 汇总（官方 552 样本 [2000038,2000040,2000163] 语义；已加载 Lua 不读）；`guaranteed`=官方 guaranteedCount；`beforeGua`=积分；`intoCount/intoLimit`=`GetWishConvertNum/CheckWishConvertIsMax`；493 field14 供奖励弹窗显示「心愿英雄/已实现/必得」。
- **单测（171→175 OK）**：旧断言 1288 20→46、552 extro/recruitLimit 25→51、POOL_GROUP/COST 25→51；新增 `WishRecruitRound144Tests` 4 项（配置/2199/抽卡+保底+提前完成+493 field14/2205+重登+7003 包）。
- **实机（图 568–583；`analysis/r144_wish_live_log.txt` 127 行）**：招募页出现 26 心愿池（起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…；需退出重进刷新 1379 后）→ 376 起航特选：2 槽（0/90、0/180；档位 50/100/160；今日上限 250）→ 选愿页官方 6 候选（荆轲/SP关羽/吕布/黄忠/张飞/张良；文案“更换后心愿值不清零”）→ 选荆轲+张良 → 2199 → 抽 160 次：第 1 个五连 pull1 荆轲提前完成（`wishFinished=[1]`、beforeGua=0、intoCount=1、finishWishReward=2000088），第 2 个五连 pull4 张良提前完成（`wishFinished=[2]`、beforeGua=8、finishWishReward=2000059），新英雄 88/37/81/70/53/59，技能点 1350→2950；弹窗荆轲「心愿英雄/已实现」、张良「心愿 5/180」，随后两者「已实现」；领 50/100/160 档：2206 弹窗帝国币×100/×100/×200，`items[7003]` 150→550，档位依次绿勾；重登（12:28:15，552 12,916B）160/160、三档绿勾、两心愿 1/1 保持；恢复干净档（12:29:03，552 11,078B）15 英雄/sp 1350/7003=150/无 99103/无 wishState，面板 0/90、0/180、0/160（图 583）。
- **边界（官方对照 ⚠️）**：概率提升曲线未找到（候选等概率自建）；intoCount/isFinishWish/addTimeSec/finishWishReward 语义自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制路径、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读；7003 是道具入包（未自动转货币）；Popup 仅处理槽 1/2；1379 到达时序导致首次进页仍旧池（重进刷新）。（**R146 更新**：保底强制/330 intoLimit=2/539 三槽已实机 ✅；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次已实现并实机；7003 已核对为道具→178 使用转帝国币；概率曲线仍自建、resWishVersion 仍未发、2500285 228 档与高级招募心愿池仍仅配置/单测；详见 §117）
- **证据/文档**：`analysis/r144_wish_integration_evidence.md`、`r144_wish_research_a.md`、`r144_wish_research_b.md`、`r144_wish_data.json`、`r144_build_wish_config.py`、`r144_wish_live_log.txt`、`r144_wish_live_logcat.txt`、`_save_before_r144_wish.json`、`_save_after_r144_wish_live.json`；图 568–583；清单 D10/§CS Round 144。
- **下一批**：D9 官方阈值（AOEPBIN 保持 ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §116）→ D15/D16 天赋装备 → 奖池推荐/复刻日历。

## 116. Round 145（2026-12-29）：D13 悬项——升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果，176 项测试）

- **属性点 +0/+20 结论**：官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；客户端运行时读数闭合 `StarConfig.giveAttrPoint`：**仅 4★=20，其余 0**。进阶面板预览：目标 4★=“属性点 +20”（r2169）、目标 5★=“+0”（r2173/R87）；成功弹窗在 R88 将 246 回包改为 `[552,247]` 后读当前新阶：3★→4★ 显示 **+20**（r2170）、4★→5★ 显示 **+0**（r2174）——R86/R88 记录的 +0 是当时 `[247,552]` 下读旧阶 3=0 所致；**+0/+20 不是服务端字段缺失，但服务端此前未发放 giveAttrPoint**。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **服务端**：`player_data.HERO_STAR_ATTR_POINTS={4:20}` + `_grant_star_attr_points(hero, aim)`（`attr_point += gain`、`attr_point_from_star += gain`）；`star_up_hero`（246）与 `surmount_hero`（1031）调用；`one_key_star_up`（490）与 `one_click_level_up`（4739）逐级复用 `star_up_hero` 自动生效；`info` 返回 `attrPointGain/attrPoint`；`game_logic` 246 日志追加 `attrPointGain/attrPoint`。2★→3★、4★→5★ 不发；初始/旧档 4★+ 不追溯（官方对照 ⚠️）。
- **单测（175→176 OK）**：`Round145StarAttrPointTests.test_star_up_attr_point_round145`（A 246 3★→4★ attr 10→30、from_star 20、4→5 不变；B 2→3 不变、3→4 +20；C 1031 +20；D 490 +20；E 4739 +20 + 失败预校验不扣不发；F 直接 info 与初始 5★/4★ 不追溯）。
- **实机（图 584–597；`analysis/r145_attr_point_live_log.txt` 14 行）**：干净档 + 注入 `19004=4`（注入态）→ 艳后 3★：战力 3570、加点 **剩余可分配点数 10**（图 587/588）→ 进阶面板四阶“属性点 +20/需求 4/2”（图 589）→ `246 body=4 08041004` → 日志 `HeroStarUp hero=4 star=3->4 item=19004 cost=2 used=[(19004, 2)] left=2 attrPointGain=20 attrPoint=30` → 552(11,096B)+247 → 弹窗 **+20**、战力 3710（图 590）→ 4★ 面板/加点 **30**（图 591/592）→ 五阶“+0/需求 2/2”（图 593）→ `246 body=4 08041005` → `attrPointGain=0 attrPoint=30` → 弹窗 **+0**、战力 3850（图 594）→ 5★ 加点仍 **30**（图 595）→ 重登（552 11,088B；hero4 field22=30）加点 30 保持（图 596；存档 `star_level=5, attr_point=30, attr_point_from_star=20`）→ 恢复干净档（艳后 3★ attr 10、无 19004、加点 10；图 597）。
- **1031/244 入口复核（负结果，图 584–586）**：5★ 曹操进阶面板仅「已进阶」、无升红/一键升星（r2161）；背包英雄卡 1011 布狄卡仅说明、无「使用」（r2163）；信物页将印 27052 仅说明、无「使用」（r2165）；`mem23` 扫描 `RequestComposeHero`/`RequestHeroSurmount` 仅 HeroNet 方法名表（`0x2e34688`/`0x2e34808`）、无已加载调用方；`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 仅 UIName 元数据；APK 无 Surmount 配置表、TextClient 无“升红”文案 → 当前客户端可见 UI 无 1031/244/490 入口，协议/服务端/单测保留、不伪造入口 → D13 仍 ⚠️。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **边界**：`giveAttrPoint` 非官方表直读（AOEPBIN，客户端运行时读数）；无官方升星抓包 → 官方对照 ⚠️；初始/旧档 4★+ 不追溯（默认 `[20,20,10,10]` 保持）；`attr_point_from_star` 为新增来源字段；19004×4 注入态已恢复干净档；1031/244/490 入口无、仅单测。
- **证据/文档**：`analysis/r145_d13_attr_point_and_entry_evidence.md`、`r145_attr_point_live_log.txt`、`_save_before_r145_attr.json`、`_save_after_r145_attr_live.json`、图 584–597；清单 D13/§CS Round 145。
- **下一批**：D15/D16 天赋装备（先勘查可做项）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余。

## 117. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）

- **目标**：收口 R144 心愿剩余高优项——① 保底强制路径实机；② 330 技能心愿 intoLimit=2 重开；③ 539 三槽；④ 赛季池（351/361/367/373/385）跨赛季清空/每赛季 2 英雄/每英雄 1 次；并核对 7003 道具→货币行为与顶栏、复核概率提升曲线未用字段。
- **服务端**：`server/wish_recruit.py` 新增 `SEASON_WISH_POOLS=(351,361,367,373,385)`、`SEASON_HEROES_MAX=2`、`current_season_id()`（env `CFDG_WISH_SEASON_ID` > `server/wish_season.json` > `"10087"`）、`ensure_wish_season(rec)`、`mark_wish_finished(rec,pool_id,reward_id)`；`get_wish_state` 先 ensure；`choose_wish` 赛季池校验 `everObtained → WISH_SEASON_HERO_USED`、`len(obtained)>=2 → WISH_SEASON_LIMIT`（既有 `WISH_CONVERT_MAX` 保持）。`server/hero_recruit.py` `_wish_draw_batch` 完成位调用 `mark_wish_finished`。`server/player_data.py` 552 `_hero_recruit_attr` 派生 extro 前先 ensure，首包即显示新赛季重置。`server/wish_season.json`（新）默认 `season_id=10087`（与 552 seasonData.seasonId 一致）；沙箱无官方赛季滚动协议，改文件/env 并重启即模拟下赛季（官方对照 ⚠️）。
- **单测（176→177 OK）**：`Round146WishSeasonTests.test_season_wish_cross_season_rules_round146`：367 两槽选曹操/张飞→打桩完成→`obtained/everObtained`；再选已得→`WISH_SEASON_HERO_USED`；选第三人→`WISH_SEASON_LIMIT`；非赛季 376 不受影响；env 10088 后 `build_user_attr` → 367 状态/extroByPool/poolDaily/poolTotal 清空、552 槽回默认、wishPoolRewardIdSet 重算、376 保留；新赛季 2000018 拒、2000040+2000083 完成→obtained 2 个、everObtained 累计；再选→`WISH_SEASON_LIMIT`；重登保持。
- **实机（12:48–13:11；图 598–628；`analysis/r146_wish_remaining_live_log.txt` 78 行；`_save_before_r146_wish.json` / `_save_after_r146_wish_live.json` / `_save_after_r146_season_10088.json`）**：
  - **539 三槽+保底强制**：面板 0/50、0/200、0/100、档位 20/40/80、招募 0/80（图 598）；2199 `body=27 089b04…` 选芈月 2000052/嬴政 2000079/陆逊 2000154（图 599）；注入 slot1 `beforeGua=49`→重登 49/50（图 600）→第 1 抽 50/50「下抽必得」、`pulls=[[(1162,1)]]`（图 601）→第 2 抽 `pulls=[[(19052,1)]]`、**`wishGuaranteed=[1] wishFinished=[1]`**、slot1 `beforeGua=50 intoCount=1 isFinishWish=true finishWishReward=2000052`（图 602/603）→4 个五连 22 抽：嬴政、陆逊分别提前完成（`wishFinished=[2]`、`[3]`），三心愿均 1/1、招募 22/80（图 604）。
  - **7003 行为**：2205 领 20 档 → `granted=[{'id': 7003, 'n': 100}]`（图 605）；`items[7003] 150→250`、`coins[15]` 仍 1000013746（顶栏不变，图 606）；背包 178 使用 86 个 → `UseItem id=7003 number=86 -> ok (coin)`、`items[7003] 250→164`、`coins[15] 1000013746→1000013832`、顶栏同步（图 607）→ **7003 是道具，使用后转帝国币**；领取不自动入账。
  - **373 跨赛季**：赛季心愿=pool 373：0/25、0/50、招募 0/40、档位 10/20/40（图 608）；选曹操 2000018+吕布 2000037（图 609）；注入 slot1=24→第 1 抽 25/25（图 610）→第 2 抽 `pulls=[[(19018,1)]]`、`wishGuaranteed=[1] wishFinished=[1]`、`wishSeason={10087, obtained:[2000018], everObtained:[2000018]}`（图 611）；`wish_season.json`→10088 重启重登 → 373 **0/25、0/50、0/40、两槽空**（图 612）；再选曹操 → `WISH_SEASON_HERO_USED`、客户端 `protoId: 2199 errorCode: 1`（图 613）；改选屋大维 2000034 成功、`wishSeason={10088, obtained:[], everObtained:[2000018]}`（图 614）；10088 快照中 539 `activeRewarded=[20]`/三槽完成/total 22/`7003=164`/`coins[15]=1000013832` 保留，373 旧状态清空；恢复 10087+干净档（图 615）。
  - **330 技能心愿 intoLimit=2**：面板 0/60、心愿实现次数 0/2、档位 40/80/120、招募 0/120（图 616）；选愿页 9 技能（图 617）；选沉默誓言 2020012（图 618）；注入 beforeGua=59→第 1 抽 60/60「下抽必得」（图 619/620）→第 2 抽 `pulls=[[(20012,1)]]`、`wishGuaranteed=[1]`、intoCount=1、1/2（图 621/622）；2199 选波澜攻势 2020079 → `action='reopen'`、beforeGua=0、intoCount=1、0/60（图 623）→注入 59→第 3 抽普通命中 20012、第 4 抽保底 `pulls=[[(20079,1)]]`、intoCount=2、2/2、招募 4/120（图 624/625）；2/2 后点已实现卡片客户端报 `Menu_ChooseWishHero.lua:1151 selectWishPoolCfg nil`、空选愿页未发 2199（图 626）；注入 `intoCount=2, rewardId=0` 显示「心愿已实现」无许愿入口（图 627）；恢复干净档 0/60、0/2（图 628）。**`WISH_CONVERT_MAX` 仍仅单测**。
- **概率曲线/未用字段复核（负结果）**：1004 的 26 池 `guaCntFluctuation` 全缺省/0；65535 `WishRecruitControlConfig` 81 行中非 0 仅 14 行（IDs 10004+，不含 319..549）；65535 `WishSelectPoolConfig` 72 行 `rareId` 分布 {3:38,2:1474,1:318}、`needRedDot` 全=1、我方仅用 wishPoolId {10,11,86,89,90,91,92}；mem23 字符串扫描 `guaCntFluctuation` 1 处、`rareId` 1 处、`needRedDot` 0 处（仅元数据/无 Lua 读取）→ 官方“概率逐步提升”曲线仍不可还原，候选等概率自建 ⚠️；`resWishVersion(39)` 仍未发（已加载 Lua 不读）。
- **边界（如实）**：官方对照 ⚠️（跨赛季协议未取得、wish_season.json/env 模拟；概率曲线自建；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用）；`WISH_CONVERT_MAX`、`WISH_SEASON_LIMIT` 兜底、2500285 的 228 档、高级招募(928)心愿池抽卡、其余 22 池仅配置/单测；实机覆盖 376/539/373/330；`beforeGua` 达标为注入态；330 实机点已实现卡片客户端 Lua 报错为客户端边界；重启时金币按沙盒 `NEAR_INFINITE_COIN=999999999` 补足。
- **证据**：`analysis/r146_wish_remaining_evidence.md`、`analysis/r146_wish_remaining_live_log.txt`、`_save_before_r146_wish.json`、`_save_after_r146_wish_live.json`、`_save_after_r146_season_10088.json`、图 598–628。
- **下一批**：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募路径、官方概率提升曲线（若后续能定位）。

## 118. Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（179 项测试）

- **目标**：按监督批次勘查 D15/D16——`HeroTalentConfData`（98KB AOEPBIN 不可读）/`HeroTalentTraitConfData`（可读 25 行）可读性与入口；把可做项做成真实客户端闭环，不伪造。
- **入口与 UI 数据（实机）**：英雄页「尚无天赋」横幅 → `Menu_HeroTalentMain` 8 节点 I–VIII（锁）；点节点显示名/描述/激活需求；「激活」→ `Menu_HeroTalentActive`（信物背包、「一键放入」、激活）；成功后 `PopupBox_HeroTalentActiveSuccess`。8 节点（talentId 1..8）：I 统兵之才(Lv15/紫×2) → II 技能修行(Lv20/前置I/橙×2) → III 谋略专精(Lv25/前置II/紫×5) → IV 合众之力(Lv30/前置III/紫×10) → V 统军战策(Lv35/前置IV/紫×10) → VI 兵法秘要(Lv40/前置V/紫×10) → VII 谋守双绝(Lv43/前置VI/紫×10) → VIII 铁壁防线(Lv45/前置VII/橙×4)。描述随英雄不同（腓力四世 V=“固有主动技能发动概率提升2.5%”，曹操 V=“每隔9秒随机获得减伤…”），`hero_talent.json` 支持 per-hero overrides。
- **服务端**：`server/hero_talent.py` + `hero_talent.json`（UI 原文 8 节点/overrides）+ `talent_tokens.json`（官方 ItemConfData type 77 英雄信物 158/78 通用信物 3→161 个，品质 field17：紫4/橙5）+ `talent_traits.json`（官方 HeroTalentTraitConfData 25 个）；`game_logic` `1213` 解析 `{1:heroId,2:talentId,3:items,4:traitId}` → 校验（英雄/天赋/已激活/等级/前置/trait/信物非空/颜色/数量/拥有，全通过才扣）→ 写 `hero["talents"]`（含 `specialTalentTrait`）+ `talent_cost` → 保存 → **552 → 1214**；失败 `1214 error_code=1`。`837 HeroTalentUp` 显式 `838 TALENT_UP_NOT_SUPPORTED`（当前树无升级）。`player_data`：`_hero_entry` 发 `talent(18)`（空则 `4018`）；`hero_property_values` 加 III 谋略+20、VII 谋略/守备+13（面板/战力自动生效）；`equip_skill_slots`（槽1 等级≥5；槽2 等级≥20+天赋 II+固有技能 Lv≥10）接入 1018 与 552 heroSkillSlot。
- **单测（177→179 OK）**：`Round147HeroTalentTests` 2 项：8 节点链式激活（含 trait 304002 存储/回传、混合紫信物、552 值、谋略/守备/战力、1018 slot=1 三条件门控、837 拒绝、他英雄独立、重登保持）与全部拒绝路径不部分写入（12+ 错误码）。
- **实机（13:29–13:42；图 629–662；`analysis/r147_hero_talent_live_log.txt` 315 行）**：注入态腓力四世/曹操 45 级 + 信物 23001=60/19201=30/23002=12。腓力 I–IV（trait III=304002）→ 谋略 **252.90→272.90**、横幅「IV 英雄天赋」、已装配避芒击惰 200065（1018 slot=0）；曹操 I–VIII 全激活（traits 304002/305008/306003/307001/308001；VII 一键放入自动 19201×4+23001×6）→ 守备 **313.50→326.50**、谋略 **256.50→289.50**、战力 **9975→10435**、横幅「VIII 英雄天赋」、树 8 节点全金「已激活」；重登（552 10994B）保持；信物扣减 23001 60→0、19201 30→26、23002 12→4，将印 27052 未动；恢复干净档（曹操 30 级尚无天赋 210/231/189/105）。
- **技能槽位（天赋 II 的实机边界）**：第 4 技能圈点击 → `PopupBox_ItemGetWay`「解锁技能槽位」：等级 20（已达成）/ 固有技能 Lv10（未达成）/ **激活天赋II阶（已达成）**；注入固有技能 200060 level=10（552 已核对）后客户端仍显示未达成 → 口径未明，**第二装配槽实机装配未闭环（⚠️）**；服务端按三条件实现（单测）。
- **D16 勘查（未实现）**：`HeroWeapon*`/`WeaponRecruit*`/`HeroWeaponFetterConf` 等 13 张表可读（未消费）；协议已列（武器 2545/2595/2603/2605/2628/2630/2660–2669；武器招募 3663–3701/3901/4017；装备 2964–2971；坐骑 1382/1383/1398/1399；皮肤 2816/2817；觉醒 5294–5297/5377/5378；神兵 5951–5953）；英雄页右上双剑=兵种专精 tooltip（非装备），未找到武器/装备入口。（历史记录；R148：铁匠铺入口/资源已通、D16 仍待实现，见 §119）（历史记录；R149：装备锻造已实机闭环，见 §120）
- **边界（如实）**：官方对照 ⚠️（HeroTalentConfData AOEPBIN；节点数据=实机 UI 原文；trait 选择逻辑/1215 未实现；I/IV/V/VI/VIII 为兵种专精/全属性加成%/战斗效果，本服仅存状态）；实机覆盖曹操 8/8 + 腓力四世 4/8，其它英雄未逐一点击；第二装配槽 1018 slot=1 仅单测；天赋核心/重置/觉醒未实现；注入态已恢复干净档（`_save_before_r147_talent.json`）。
- **证据**：`analysis/r147_hero_talent_evidence.md`、`r147_hero_talent_live_log.txt`、`_save_before_r147_talent.json`、`_save_after_r147_talent_live.json`、图 629–662。
- **下一批**：D16 武器/装备（2628/2630 + 552 武器字段或 2964–2971，先定位入口）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余；D15 后续：天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径。

## 119. Round 148（2026-12-29）：D16 装备/锻造——铁匠铺入口与 Puffer-4 场景资源补齐（3D 场景/装备锻造实机打开）+ 官方表/协议勘查 + 1288/552/热更表武器池数据链路（装备锻造 UI 未闭环，180 项测试）（历史记录；R149：装备锻造已实机闭环，见 §120）

- **目标**：按监督批次主攻 D16（装备/武器/将印/皮肤/坐骑/传承）；先定位入口与官方表/协议，能闭环的做实机，不伪造。
- **入口与资源（实机，图 663–667）**：主城右下展开菜单「铁匠铺」（铁砧图标，(1557,573)）→ `Menu_EquipageIronShop`。原为 2D 占位/黑屏：缺 **Puffer-4**（`dynamic/puffer4`：267 文件 151MB，`bundle/scenes/blacksmith_shop` 170 文件、`p_blacksmith_shop_armaments.prefab*` 等）与 puffer0 `characters/a/object`（60 文件 19.2MB，含 `p_ao_nc_weapon_jwys.prefab`）、puffer1 `characters/a/soldier`（403 文件 386MB）/`ui/atlas/{module,puffer}`（1429 文件 223MB）。按 R33 方式只增推送 + `chown u0_a51`/`chmod a+rX` + 删除 `DynamicResIndexCache.txt` 重建 + 冷启动客户端 → **铁匠铺 3D 场景（熔炉/铁砧/图纸）与「装备锻造」图标正常渲染**（r2316）。注意 `adb push dir remote/` 会平铺内容，需先建目标子目录或 `push dir/. remote/`；本轮平铺后已在设备 mv 归位。
- **官方配置/协议勘查**：`HeroArmsConf` 61 行（装备 200000–200060：竹节弓/乌金枪/精铁剑…；f2 兵种 1–5、f6/f7 培养材料 25034/25035、f9 品质、f22 精炼组、f23 名称/f24 描述/f16 属性）；`HeroArmsMiscConf`（等级上限 30、材料 25012/25015、冷却 43200s）；`ArmsRefiningConfig` 59 行；`HeroWeaponConf` 32 行（100001+ 断钢剑等）、`HeroWeaponBlueprintConf` 4 行、`HeroWeaponFetterConf` 17 行、`HeroWeaponPropConf` 36 行、`HeroWeaponRefineLevelConf` 17 行、`HeroWeaponTalentConf` 8 行、`HeroWeaponTalentMatchingDegreeConf` 8 行、`WeaponRecruitRewardData` 18 行（打铁学徒 I–…）、`WeaponRecruitGiftData` 3 行、`WeaponLuckyModeConf` 2 行、`WeaponBuildViewConf` 5 行；`GeneralLotteryPoolConf/Control`、`LotteryMiscConf`、`OnlineLotteryConfData` 为 AOEPBIN 不可读。装备锻造池=65535 `HeroRecruitGeneralPool` **10001–10019**（type20 常驻：10001 善工利器/10002 大匠用材；type21 限时：10003 断玉熔金…10019 坐钓龙泉；消耗 198/928）。协议：`492 RecruitHero_C2S` 武器扩展 11–16 字段；`2628/2630/2660` 装备武器、`2545/2595/2603/2605` 锻造/精炼/重置/分解、`2662–2669` 武器天赋；`2964–2971` 装备；`1288` field9/10 `WeaponRookiePoolInfo`；`552` `heroRecruit.rookieWeaponPoolInfo(44)/totalWeaponRecruitCnt(45)/weaponRecruitGiftCount(48)`、`userAttr.heroArmsInfo(190)`、`heroWeaponInfo(152)`、`proto_Hero.equippedWeaponUniqueId(48)/equipmentId(55)/equipmentDetail(57)`。
- **服务端（R148）**：`analysis/r148_build_hotfix_pool.py` 把 65535 的 10001–10019 原始行并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119→138 行；原 26 心愿池/row500 全保留；备份 `analysis/r148_HeroRecruitGeneralPool_replace.r147.bak`）→ 登录 1379 推 79,228B；`hero_recruit.build_time_limit_pool_s2c` 增 field9（10001/10002 isNeverEnd=1）与 field10（10003–10019；时间自建 ⚠️）；`player_data._hero_recruit_attr` 增 field44（19 条，随 `hero_recruit.weaponRecruit` 状态）/45/48；field1 保持 46 条（曾试加 10001–10019 招募页 46→65 且未解决，已回退）。
- **单测（179→180 OK）**：`Round148WeaponEquipPoolTests.test_equip_pool_hotfix_and_1288_552_fields_round148`：热更表 138 行/10001–10019/type20,21/原行保留；1288 field9/10/field1=46；552 field44 19 条 + field45/48 + weaponRecruit 状态联动；1287→1288。
- **未闭环（如实，图 666）**：`Menu_EquipageMakeLottery`（装备锻造）开页仍报 `[mmmyyliu] 拉取奖池 服务器下发数据为空 防止卡死直接关闭界面` 并自关；已补 1288 field9/10 + 552 field44/45/48 + 热更表 10001–10019 仍未解决 → “奖池”读取源未完全定位（`GeneralLotteryPoolConf` AOEPBIN / 另一活动奖池推送待查；`modbundle_weapon.tba` 为混淆字节码无明文串）。未实现：492 锻造抽卡/装备背包/装备/精炼/符文石/重置/分解/武器天赋/武器招募/坐骑/皮肤/觉醒/神兵（D16 保持 ❌/⚠️，无假按钮/假成功）。（历史记录；R149：装备锻造已实机闭环，见 §120）
- **边界**：Puffer 资源变更仅在模拟器 IFS（未改仓库 APK/Puffer 源、未触碰 com.tencent.tmaoe）；旧 `Menu_EquipageMakeLottery` 实例 OnUpdate 刷屏为自关后未销毁的客户端边界；未注入/未改玩家存档（干净档 15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit）。（历史记录；R149：装备锻造已实机闭环，见 §120）
- **证据**：`analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`（117 行服务器）、`r148_equip_weapon_live_logcat.txt`（40 行客户端）、`r148_build_hotfix_pool.py`、`r148_HeroRecruitGeneralPool_replace.r147.bak`、图 663–667。
- **下一批**：D16 续（定位装备锻造奖池数据源；或先做 `userAttr.heroWeaponInfo(152)` + 2628/2630 装备/卸下与装备列表）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余。

## 120. Round 149（2026-12-29）：D16 装备锻造实机闭环——装备锻造 UI 打开 + 492 武器池锻造（秘银/白云母 → 官方装备集 → heroArmsInfo(190) → 装备列表已拥有，184 项测试）

- **目标**：续 R148 的 D16；把「装备锻造」从开页报“拉取奖池数据为空”推进到实机可锻造、可入包、可查看、可持久化。
- **根因链（R148 未闭环 → R149 闭环）**：
  1. 1379 热更表（`server/hotfix/HeroRecruitGeneralPool_replace.pbin` 138 行含 10001–10019）**需客户端冷启动才生效**（R148 只重连）；冷启动后设备覆盖文件 md5 `60c5bf5c17b83a855ea52f4192de77af` = 本地表（14:16 落盘，r2328 铁匠铺完整 3D 场景+三入口）。
  2. `1288` 武器池元信息 `WeaponRookiePoolInfo`（field9 常驻 10001/10002、field10 限时 10003–10019）的 `openTimeSpePoint(3)`/`durationTime(4)` 必须与 `TimeLimitRecruitInfo` 同口径：**秒 / 小时**。R148 的 field10 毫秒/30 天秒数、field9 缺时间 → 客户端判全部未开放 → 仍报“数据为空”自关；改为 `open=now-3600`、`duration=720`（field9 也补 3/4）后 `Menu_EquipageMakeLottery` 打开不再关闭（r2334）。
  3. 552 补 `userAttr.heroArmsInfo(190)` 与 `heroWeaponInfo(152)` 合法结构（R148 缺）。
  4. **回归**：field1 混入 10001–10019（46→65）会把英雄招募页污染成「坐钓龙泉」页签+副标题错乱+背景空白（r2363/r2364）；已回退 field1=46，招募页恢复（r2365），装备锻造仍正常（r2368）。
- **材料定位**：`CT_WeaponRecruitCoin=35`/`CT_WeaponRecruitCommonCoin=36`（武器打造币/通用打造币）不是锻造材料；`ItemConfData` 原始行 **25031 秘银 / 25032 白云母**（type 198，描述“锻造装备的材料之一”）；`HeroArmsMiscConf` f43“使用秘银和白云母…总材料数达到 10 个时开启一次锻造”。注入 `items[25031]=items[25032]=500` → 装备锻造顶栏秘银/白云母 500/500（r2337）。
- **协议（实抓）**：点「锻造」发 492，33 字节 `100158004004181462100a06100508c8c3010a06100508c7c30108914e68003800` = `{1:10001, 2:1, 3:20, 7:0, 8:4, 11:0, 12:[{1:25032,2:5},{1:25031,2:5}], 13:0}`（field12 weaponCostInfo）；流程：装备锻造 → 锻造 → 打铁过场（~12s）→ `Menu_EquipageMakeSucc` 锻造台（可再次锻造；back 回装备锻造）→ 顶栏材料实时扣减（500→495→490）。
- **官方奖池数据**（`analysis/r149_build_equip_pools.py` → `server/equip_forge_pools.json`）：10001 善工利器/10002 大匠用材（type20，f76 材料 25031/25032 总 10 单种 ≤50，f78 装备集 6 件 q4：200050 百里剑、200051 太阿剑、200052 凌天凤冠、200053 六韬讲义、200055 徐氏残虹、200056 丈八蛇矛辟岳）；10003–10019 type21 限时池 f78 为空（装备集在 AOEPBIN）。f8 `{1:15,3:198,4:928}` 为官方货币成本原字段，实机锻造不扣银币。
- **服务端实现**：`server/equip_forge.py`（新增，`forge(p, fields)`：解析 weaponCostInfo → 校验池/材料/库存 → 扣材料 → 官方 6 件等概率随机（自建 ⚠️，官方逐件概率 AOEPBIN）→ 写入 `p.hero_arms`（uniqueId/confId/equippedHeroId=0）→ 更新 `hero_recruit.weaponRecruit/totalWeaponRecruitCnt/weaponRecruitGiftCount` → 493(payMode=4)+新装备信息；错误 7 种均不扣材料）；`server/player_data.py` 新增 Player 字段 `hero_arms`/`arms_next_uid` 与 `_hero_arms_info(190)`（`arms_is_cleared` + 装备实例）；`server/game_logic.py` 492 先路由武器池（`10001–10019` 或 `field12`）到 `equip_forge.forge`，成功存盘回 `493+552`、失败回 493 error 不存；`server/hero_recruit.py` 修正 field9/10 秒/小时、field1 保持 46。
- **实机证据（图 668–680）**：r2334 装备锻造 UI 打开；r2337 材料 500/500；r2339 快速填充 10/10；r2340 打铁过场；r2341 锻造台 MakeSucc；r2346 锻造后 495/495；r2360 锤击帧 490/490；r2357 装备列表「凌天凤冠」已拥有；r2362 装备列表「百里剑+凌天凤冠」已拥有；r2365 招募页恢复；r2368 field1=46 装备锻造仍可开；r2369/r2370 干净态。服务端日志：`EquipForge pool=10001(善工利器) spent={25032:5,25031:5} -> arm uniqueId=1 confId=200052(凌天凤冠) totalWeaponRecruitCnt=1`（14:30:07）、第二次 `uniqueId=2 confId=200050(百里剑)`（14:35:52）；冷启动重登后装备保留（r2357）。
- **单测（180→184 OK）**：更新 `Round148WeaponEquipPoolTests`（field9/10 秒/小时断言 + field1=46 教训）；新增 `Round149EquipForgeTests` 4 项（池配置；锻造成功扣材料+装备+552 190/152/44/45/48+存盘重登；第二件+配比 10+0/10002；7 种拒绝不扣材料）。`run-tests.cmd` All tests passed。
- **未完成（如实）**：逐件概率/保底/命定/幸运值（AOEPBIN 自建等概率 ⚠️）；限时池 10003–10019 装备集未还原→`LIMITED_POOL_NOT_RESTORED` 不扣材料；打铁学徒进度/礼盒 0/20 界面变化未验证到（552 44/45/48 已发并持久化；`giftCount=total%20` 自建）；锻造工艺（快速锻造/自动分解稀有碎片/锻造五次，r2359 弹窗）未实现；装备穿戴/精炼/符文石/重置/分解/拓印/雕纹/装备碎片/神兵（`heroWeaponInfo`）/坐骑/皮肤/觉醒/将印未实现；`Menu_EquipageMakeSucc` 仅打铁动画+再次锻造，未观察到独立“获得装备”卡片（结果以 552 190 + 装备列表体现）。D16 仍 ⚠️（部分闭环）。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §121）（历史记录；R151：真正穿戴/分解/重置协议为 Arms 族 3620/3618/3659/3655，穿戴入口仍未定位，见 §122）
- **边界**：测试期注入 `25031/25032=500`（及 R148 遗留 25012/25015/25034–25037=100、coins 35/36=1000 等），测试后恢复 `analysis/_save_before_r149_equip.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins 35/36、`wish_season.json=10087`（r2369/r2370）。桌面全部后台 adb，未触碰官方包 `com.tencent.tmaoe`；Puffer 资源变更仅模拟器 IFS。logcat 缓冲被 1879/性能日志冲刷，14:12–14:38 关键客户端行未全量落盘（以截图+服务端日志+当时观察为准）。
- **证据/文档**：`analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`（174 行）、`r149_equip_forge_live_logcat.txt`（6 行）、`r149_build_equip_pools.py`、`r149_update_docs.py`、图 668–680；清单 D16/§CS Round 149、README §120、update-record §145。
- **下一批**：D16 续（装备穿戴/卸下 2966/2968、精炼、符文石合成、重置/分解、锻造工艺、打铁学徒礼盒；限时池装备集若能还原）→ 奖池推荐/复刻日历 → D17 剩余（1948/2936/1219/1905/1346/5999）→ D13 1031/244/490 入口 → D15 后续。

## 121. Round 150（2026-12-29）：D16 锻造工艺实机——锻造五次（x5）/快速锻造/自动分解稀有碎片（492 recruitType=2、field13、field11；材料 50；5 件装备入包，186 项测试）

- **目标**：续 R149 装备锻造闭环，落地「锻造工艺」弹窗三项（r2359/r2383 已见：快速锻造 / 自动分解稀有碎片 / 锻造五次）；并尝试推进装备穿戴入口。
- **工艺实机与 492 抓包**：
  - 勾选「锻造五次」→ 材料需求 **0/10 → 0/50**（r2386）；「快速填充」→ 25+25=**50/50**（r2388）；按钮变「锻造五次」；顶部材料 60/60→35/35→10/10。
  - 实抓 492（14:53:33、14:56:01、14:58:09，33 字节）`08914e18144004680158013800100262100a06101908c8c3010a06101908c7c301` = `{1:10001, 3:20, 8:4, 13:1(快速锻造), 11:1(自动分解稀有碎片), 7:0, 2:2(recruitType=锻造五次), 12:[{25032:25},{25031:25}]}`；单次锻造为 `{2:1,13:0,11:0,12:[25x? 5+5]}`。→ 三项工艺编码：`field2=2`（五次）/`field13=1`（快速）/`field11=1`（自动分解）。
- **服务端（`server/equip_forge.py`）**：`recruitType` 2→count 5（3→10 预留，其余 1）；总材料 = 池 f76.total(10)×count、单种上限 ×count；一次扣 `weaponCostInfo` 总和，逐件独立从官方 f78 六件等概率随机生成 count 个 `{uniqueId,confId,equippedHeroId:0}`；进度 `recruitCnt/totalWeaponRecruitCnt/giftCount` 按 count 累加；解析并记录 `isFastWeaponRecruit`/`ifAutomaticDecompositionByWeaponPoolBlueCard`；错误不扣不存（修复前 x5→`MATERIAL_TOTAL_MISMATCH`，客户端弹 `protoId: 492 errorCode: 1`，r2389）。
- **实机验证**：
  - 14:56:01 x5：`arms=[4:200055,5:200055,6:200052,7:200051,8:200051]` 徐氏残虹×2/凌天凤冠/太阿剑×2，材料 60→35，total=5；14:58:09 x5：`arms=[9:200050,10:200050,11:200056,12:200052,13:200051]` 百里剑×2/丈八蛇矛辟岳/凌天凤冠/太阿剑，材料 35→10，total=10；存档 13 件（1–3 测试注入）、`weaponRecruit={'10001':{'recruitCnt':10}}`、gift=10。
  - 15:00:11 冷启动重登 → 铁匠铺「装备列表」**六件全部已拥有**（r2405），x5 装备入包并持久化。
- **新界面与遗留 ⚠️**：x5+快速锻造时客户端打开 **`Menu_EquipageMakeResult`（锻造结果）**（14:56:07），但卡片区**模糊空白**（r2394/r2395/r2396）；尝试 493 `field1 items` 放装备 confId 触发 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation: attempt to index a nil value (local 'itemConf')`（200050+ 非 ItemConf 道具）→ 回退 493 为最小形状（field10 payMode）；结果卡片载荷口径未还原（装备本体仍走 552 `heroArmsInfo(190)`，装备列表可验证）。自动分解稀有碎片/蓝色精粹：常驻池 f78 全 q4（无稀有蓝装）→ 无分解返还。
- **装备穿戴入口勘查（未打通）**：装备详情 `Menu_EquipageDetails`（精炼/符文石/雕纹/属性总览/专属效果，无穿戴按钮，r2373）；英雄页（兵种专精+技能槽，无装备槽，r2375）；部队编辑 `Menu_ArmyMarch`（无装备槽，r2378）；APK 有 `menu_selectheroequip_ugui.prefab.k`（`m_Equip`/`m_PicHeroHead`/`ListBox`）但触发入口未定位 → **2966 HeroEquipEquipmemt / 2968 HeroUnloadEquipmemt 未实机、未实现**（schema 已记：2966/2968 `{1:heroId,2:equipmemtId}`、`proto_HeroEquipment{1:uniqueId,2:confId,3:level,4:lvUpfailTimes,5:equipHero,6:property}`、`proto_Hero` 55/57）。（历史记录；R151：真正穿戴/分解/重置协议为 Arms 族 3620/3618/3659/3655，穿戴入口仍未定位，见 §122）
- **单测（184→186 OK）**：`Round150EquipForgeCraftTests` 2 项（①x5+fast+autoDecomp 全开：扣 25+25、5 件 uniqueId 1..5、552 190 五条/44=5/45=5/48=5、存盘重读；②x5 总数不足/库存不足拒绝不扣、单次 10002 仍正常、rt=3→10 件预留）。`run-tests.cmd` All tests passed。
- **边界/诚实**：锻造工艺解锁等级（打铁学徒 II=5 次五次锻造、III=10 次快速锻造）未校验（客户端进度 0 可勾、服务端不拒 ⚠️）；礼盒 0/20 界面未变化（552 44/45/48 已发并持久化）；限时池 10003–10019 仍拒绝；精炼/符文石/重置/分解/拓印/雕纹/装备碎片/神兵/坐骑/皮肤/觉醒/将印未实现；客户端在 493 itemConf nil 报错后卡打铁场景，冷启动恢复，回退后不再触发。
- **存档**：测试注入 `hero_arms` 1–3 + 25031/25032=60；收尾恢复 `analysis/_save_before_r150_equip.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；r2408 干净主城（r2406 为恢复后重连时已打开装备列表旧缓存）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r150_equip_craft_evidence.md`、`r150_equip_craft_live_log.txt`（23 行）、`r150_equip_craft_live_logcat.txt`（7 行）、图 681–693；清单 D16/§CS Round 150、README §121、update-record §146。
- **下一批**：D16 续（结果卡片载荷、穿戴入口 Menu_SelectHeroEquip→2966/2968、精炼/符文石/重置/分解、礼盒/等级、限时池）→ 奖池推荐/复刻日历 → D17 剩余（1948/2936/1219/1905/1346/5999）→ D13 1031/244/490 入口 → D15 后续。

## 122. Round 151（2026-12-29）：D16 装备协议族勘查（Arms 3620/3659/3618/3655/3607/3989 等）+ 3989 GetShowTimeArms→3990 + 锻造等级 UI/礼盒探测（187 项测试）

- **目标**：续 R150 D16；找装备穿戴/精炼/重置/分解等真正协议与入口，并补齐客户端实际轮询的 3989。
- **协议族勘查（重要更正）**：解析 `cs_hero_arms.pb` + `pc_proto_ids.json` 发现 **Arms 族**（R148–R150 未列）：
  - **3620 EquipArms_C2S → 3621** `{1:heroId, 2:uniqueId(int64), 3:teamType(RaidPresetTeamType), 4:heroIndex}`（英雄穿戴装备）；**3618 DecomposeArms** `{1:coreItem ItemArray}` → `{1:itemRet}`（分解）；**3659 ResetArms** `{1:armsId int64}` → `{1:itemRet, 2:itemRetRefining}`（重置）；**3655 InheritArm** `{1:srcId, 2:targetId, 3:itemCore}`（拓印）；**3607 ForgeArms** `{1:poolId, 2:cnt}` → `{1:repeated int64 armsGet}`；**3649 StartCurve {1:armId}→{2:mapId}、3651 ChooseCurveProperty {1:armId,2:propId,3:subsId}、3653 CurvePoint {1:armId,2:pointId}**（精炼曲线/属性）；**3989 GetShowTimeArms（空）→ 3990 {1:repeated int32 armsId}**（装备 3D 展示轮询）。
  - 武器招募扩展：**3663 ChooseRecruitWeaponWish {1:poolId,2:repeated WishSlotInfo}**、**3669 ChooseRecruitWeaponWishTimeLimitPool {1:poolId,2:firstSlotRewardId,3:secondSlotRewardId}**、**3671 GrantWeaponRecruitProgressReward {1:id}→3673 {1:repeated ItemArray}**、**3695 WeaponRecruitGetReward {1:isAutoDecomposed}→3696**、**3700 GetWeaponRecruitPoolCanBeChooseWish→3701**、**3901 GetWeaponRecruitPoolPreview {1:poolId}→3902 {2:repeated PackageInfo}**、**4017 GrantWeaponRecruitGiftReward {1:repeated int32 id}→4018**。
  - 旧 `2966/2968 HeroEquipEquipmemt/HeroUnloadEquipmemt {1:heroId,2:equipmemtId}`、`2964 LevelUpEquipmemt {1:equipmemtId}`、`2970 AddNewEquipmemt {1:equipmentConfId}` 属 Equipmemt 旧/另一套；`proto_Hero` 55 `equipmentId` / 57 `equipmentDetail(proto_HeroEquipment{1:uniqueId,2:confId,3:level,4:lvUpfailTimes,5:equipHero,6:property})`。**穿戴 UI 入口仍未定位**（装备详情/英雄页/部队编辑均无装备槽；APK 有 `menu_selectheroequip_ugui`（m_Equip/m_PicHeroHead/ListBox）与 `menu_equipheroteam_ugui`（Item_EquipCircui/HeroHead）但触发未知）→ 3620/3618/3659/3655 未实机未实现。
- **服务端 R151**：`game_logic` 新增 `if t == 3989`：`GetShowTimeArms` 按 `p.hero_arms` 的 `confId` 去重（保持获得顺序）回 `3990 proto.packed_varints(1, ids)`；`_SHOWTIME_LAST` 去重日志（防场景轮询刷屏）；无装备回空 3990。
- **实机**：
  - 15:11:10 打开装备列表（save 注入 arms 1–3：200052 凌天凤冠/200050 百里剑/200051 太阿剑）：`GetShowTimeArms -> 3990 armsId=[200052, 200050, 200051] (owned arms=3)`；客户端随后按 200050 加载 `bundle/characters/a/object/weapon/p_ao_nc_weapon_bllxj.prefab.k` → **资源文件不存在**（本地 APK、`analysis/puffer` 镜像、设备 IFS 均无；puffer0 object/weapon 仅 13 把其他武器 prefab+art 26 文件）→ `WeaponSceneCtrl.GetWeaponModel` 报错并回退占位铁砧（r2411，与 R149 r2357 相同）。→ 3D 装备模型属**外部资源缺口**（需官方 puffer0 的 bllxj 等 q4 装备武器 prefab）⚠️。
  - 15:13:19 点礼盒（≈(1780,180)）→ 客户端 `Menu_EquipageMakeLottery.lua:619 OnClickBtnCollect: attempt to get length of a nil value (field 'allReward')`，未发 C2S（礼盒领取被客户端 nil 阻断）。
  - 15:13:22 点「打铁学徒1」进度条（≈(280,895)）→ 打开 **「锻造等级」`Menu_EquipageMakeTactics`**（r2413）：右上徽章「打铁学徒I」+ 晋升奖励（“解锁装备锻造，可以使用秘银和白云母锻造装备；解锁军械蛮族食铁恶徒…”），底部等级 1–5+（打铁学徒I/II/III、锤砧熟手I/II），「当前」在 1。
  - 552 语义探测：注入 `weaponRecruit={'10001':{'recruitCnt':20,'rewardIdSet':[]}}`、`totalWeaponRecruitCnt=20`、`weaponRecruitGiftCount=20` 重登（552 已发，15:12:37 登录）→ 装备锻造界面仍显示 **礼盒 0/20、打铁学徒I**、锻造等级「当前」仍在 1（r2412/r2413）→ 客户端等级/礼盒计数**不是（或不只是）由 552 field44/45/48 直接计算**，还依赖未还原字段（`allReward`/`craftInfo(46)`/`rewardIdSet` 内容等）⚠️。
  - 15:12:57 打开装备锻造客户端发 `3901 {1:10001}` → 服务端仍 generic-empty 3902（`PackageInfo{1:packageId,2:sequence}` 语义未还原，与 AOEPBIN 奖池配置相关）⚠️。
- **单测（186→187 OK）**：`Round151ShowTimeArmsTests`（无装备→3990 空；注入 4 条含重复 confId→`[200052,200050,200055]`；与 552 190 同源 4 条）。`run-tests.cmd` All tests passed。
- **边界/诚实**：装备穿戴 3620/分解 3618/重置 3659/拓印 3655/精炼 Curve 3649–3654/武器意向 3663/3669/3700 未实现未实机；装备 3D 模型资源缺口；礼盒/进度 552 语义未对上；3901/3902 未实现；限时池、自动分解蓝装、工艺等级、R150 结果卡片载荷仍待。
- **存档**：测试注入 `hero_arms` 1–3 + weaponRecruit 20/20；收尾恢复 `analysis/_save_before_r151_showtime.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；退出到主城（r2414）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r151_arms_protocol_evidence.md`、`r151_arms_showtime_live_log.txt`（6 行）、`r151_arms_showtime_live_logcat.txt`（4 行）、图 694–697；清单 D16/§CS Round 151、README §122、update-record §147。
- **下一批**：D16 续（3620 EquipArms 入口定位与实现、3618/3659/3655/Curve、礼盒/进度字段、puffer0 q4 武器模型资源、结果卡片）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## 123. Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 池（411/413/511/513）→ 奖池推荐 `PopupBox_LotteryPoster` 打开（188 项测试）

- **目标**：按监督批次转 D10 抽卡线剩余——奖池推荐/复刻日历（D16 收住，本轮不续做）。
- **配置链查明**：复刻日历 `PopupBox_ReplicaCalendar`（招募页左下「复刻日历」）由官方 **`RecruitTimeLinePreview.pbin`** 驱动：
  - row1 绝对档期 2023-5-6 11:00~5-18 23:59（UI 显示 05月06日~05月18日）f3 packed `ff0380048104` = **[511,512,513]**；
  - row2 相对档期 f6=12h/f7=48h（UI 12月30日 02:14~01月01日 02:14）f3 packed `9b039c039d03` = **[411,412,413]**；
  - 对应官方 `HeroRecruitGeneralPool`（65535）行：**411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉**（均 type4）。
- **根因与修复**：1379 热更表（R148 后 138 行）只含 412/512，缺 411/413/511/513 → 点这些卡「奖池推荐」（`Menu_HeroLotteryReward`）按 poolId 查配置为空 → `Menu_HeroLotteryReward.lua:229 lotteryCfg nil`（15:17:40 实测）。`analysis/r152_build_hotfix_pool.py` 把官方 65535 原始 4 行并入热更表（138→**142 行**；原行不动；备份 `analysis/r152_HeroRecruitGeneralPool_replace.r151.bak`）；登录 1379 推 **79,914B**；冷启动后设备覆盖表 md5 `99a5b0dcad0a355ff99f5505d3d7756d`=本地。
- **实机（图 698–701）**：
  - 复刻日历打开（r2416）：两档日期；每档 3 张复刻卡（每卡「奖池预览」「奖池推荐」）；关闭顺序 `PopupBox_LotteryPoster`→`PopupBox_ReplicaCalendar`→`Menu_HeroLotteryMain_UGUI`（15:58:43/45/48）。
  - 「奖池预览」：客户端发 **1338 GetHeroRecruitPoolPreview {1:511}** → 服务端 1337 `pool-preview 511`（461B）→ 界面正常（英雄/技能页签、概率详情、显示传奇秘宝激活状态、筛选、凯撒/项楚/贞德/花木兰/康斯坦丁/弗里德里希…，r2419；15:17:39 服务端日志）。
  - 修复后「奖池推荐」（卡1≈(490,800)）→ **`PopupBox_LotteryPoster` 打开**（15:45:55；r2424/2425/2426）：3 页海报轮播（左右箭头、底部 3 页码点、分享/全屏图标、X），无 nil 报错；当前画面整体偏暗/模糊（疑海报图资源缺失或未加载，logcat 未捕获资源缺失日志，**待核实** ⚠️）。
- **单测（187→188 OK）**：`Round152ReplicaCalendarPoolTests`（热更表 142 行；6 个复刻池 id 均在表内、type=4、名称正确；R148 的 10001–10019/500/26 心愿池代表行保留）；`Round148WeaponEquipPoolTests` 行数 138→142。
- **边界/未完成 ⚠️**：海报内容偏暗/模糊待核实；复刻卡选池/复刻抽卡流程未做（本轮仅验证奖池预览+奖池推荐入口）；`RecruitTimeLineControl` 官方仅 24 条（含 512/414，不含 511/413/411）；复刻池 511/513 实际可招募性待确认（1288 仍 46 条英雄池；复刻卡点击本身未触发 C2S）；`RecruitTimeLinePreview` 为本地静态表（未经热更）。
- **存档**：本轮未注入/未改玩家存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；客户端关闭弹窗回主城（r2427）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r152_replica_calendar_evidence.md`、`r152_replica_calendar_live_log.txt`（10 行）、`r152_replica_calendar_live_logcat.txt`（10 行；15:45 打开行被 logcat 冲刷，以服务端日志+截图+当时观察为准）、`r152_build_hotfix_pool.py`、`r152_HeroRecruitGeneralPool_replace.r151.bak`、图 698–701；清单 D10/复刻日历行/§CS Round 152、README §123、update-record §148。
- **D16 状态列口径修正（监督指正）**：清单 D16 第 3 列由单个「⚠️」改为「⚠️（R148–150 已实机：铁匠铺入口+3D 场景、装备锻造+装备列表、锻造工艺 x5；R151 协议族+3989；锻造结果卡空白、穿戴入口/精炼/符文石/分解/限时池/武器未做）」。
- **下一批**：D10 剩余（海报内容/复刻选池抽卡、奖池推荐文案核对）→ D17 剩余（1948/2936/1219/1905/1346、5999 teamType）→ D13 1031/244/490 入口 → D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽）→ D16 仅入口线索明确时续做。

## 124. Round 153（2026-12-29）：D17 剩余——1948/2936/1219/1905 英雄重置扩展协议服务端+单测（UI 入口未定位 ⚠️，191 项测试）

- **目标**：按监督批次推进 D17 剩余（1948 兵种重置、2936 先天能力重置、1219 固有技能重置、1905 装配技能重置）；1346/5999 已在 R110/R132 实现。
- **协议/字段**：`ResetHeroSoldierType {heroId, soldierType}`、`ResetHeroInbornAbility {heroId}`、`ResetInherentHeroSkill {skillId, heroId, coinType}`、`ResetEquipSkill {skillId, heroId, coinType}`；`proto_Hero` 50 `battleType`、51 `selectSoldierAndStyleInfo{1:selectSoldierCnt,2:selectBattleTypeCnt,3:nextSelectSoldierTagSec,4:nextSelectBattleTypSec}`、52 `inbornAbilibyInfo{1:totalInbornAbilibyPoint,2:usedInbornAbilibyPoint,3:inbornAbiliby(proto_HeroTalent),4:resetTimes,5:nextCanResetTimeSec,6:version}`。客户端文案：“3技能是1级默认技能或处于未装配时，才能重置固有技能/装配了3技能时无法重置固有技能”（`Hero_Inherent_Reset_Fail`/`Hero_Skill_Unload_Fail`）；“重置兵种策略…重置后{1}内不可重新重置”（`Text_ResetSoldier`）。
- **服务端（`server/hero_reset_ext.py` 新增 + `game_logic` 路由 + `player_data._hero_entry` 51/52 下发）**：
  - 1948 → 1949+552：`hero.select_soldier={soldierType(0..5), selectSoldierCnt+1, nextSelectSoldierTagSec=now+3600}`；
  - 2936 → 2937+552：`inborn_ability.used→0`、`inbornAbiliby` 清空（返还 used 点）、`resetTimes+1`、`nextCanResetTimeSec=now+86400`（冷却中 `INBORN_RESET_CD`）、`total/version` 保留；
  - 1219 → 1220+552：固有技能（`HERO_SKILLS[heroId][1]`）等级→1，返还 `hero_skill_spent_points(level, quality)` 技能点；要求第三技能为空或 Lv≤1，否则 `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL`；非固有 `SKILL_NOT_INHERENT`；Lv1 `SKILL_AT_MIN_LEVEL`；
  - 1905 → 1906+552：额外装配槽技能等级→1、返还技能点、保持装配；未装配 `SKILL_NOT_EQUIPPED`；Lv1 `SKILL_AT_MIN_LEVEL`；
  - 失败一律 `error_code=1` 不存盘；成功日志 `ResetExt …`。
- **自建规则 ⚠️**：`coinType` 仅记录不扣费（官方语义未还原）；兵种重置冷却 1h、先天能力重置冷却 1 天、inborn 天赋数据结构/取值域为自建；1219/1905 按现有技能点 100% 返还口径。
- **单测（188→191 OK）**：`Round153HeroResetExtTests` 3 项（1948 成功+552 51 解析+非法参数；2936 清空/返还/冷却+552 52 解析；1219 成功/被第三技能阻断/非固有/最低级 + 1905 成功/最低级/未装配；技能点 +1520、+540 断言）。`run-tests.cmd` All tests passed。
- **未完成/边界 ⚠️**：**UI 入口未定位** → 1948/2936/1219/1905 仅服务端+单测（无客户端实机画面/日志/存档证据）；本轮未改存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；D17 仍 ⚠️（1333 四路径/1563/1040/5999 实机；1346/1948/2936/1219/1905 单测）。
- **证据/文档**：`analysis/r153_hero_reset_ext_evidence.md`、`server/hero_reset_ext.py`、`server/tests/test_protocol.py::Round153HeroResetExtTests`；清单 D17/§CS Round 153、README §124、update-record §149。（本轮无新截图/实机日志，如实。）
- **下一批**：D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径）→ D10 剩余（海报内容、复刻选池/抽卡）→ D17 实机入口 → D16 仅入口线索明确时（Menu_SelectHeroEquip→3620 EquipArms）。

## 125. Round 154（2026-12-29）：D15 后续——天赋核心 841 镶嵌 / 843 吞噬升级 服务端+单测（UI 入口未定位 ⚠️，193 项测试）

- **目标**：按监督批次推进 D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽口径）。
- **协议/字段**：
  - `cs_hero.pb`：**841 `HeroTalentCorePositionSet {1:heroId, 2:talentId, 3:coreItemId}` → 842（空）**；**843 `HeroTalentCoreEat {1:coreItemId, 2:repeated foodCoreItemId}` → 844（空）**；`837 HeroTalentUp {heroId, talentId, auto}`。
  - `attr_combine.pb`：`proto_HeroInfo.talentCoreItem(4) repeated proto_HeroTalentCoreItem{1:id, 2:confId, 3:level, 4:exp, 5:subAttrId, 6:bindHeroId}`（空时 `talentCoreItem_is_cleared(4004)=true`）；官方 `proto_HeroTalentCoreItem` **无 talentId/节点位字段**（节点位置仅服务端内部保存，客户端展示口径未确认 ⚠️）。
  - **839 `HeroTalentReset`**：仅 `ResKeywords.pb` 有名字，`apk_net_pb` 无 message schema → 未实现（不伪造字段 ⚠️）；**觉醒 5294–5297/5377/5378 `HeroAwaken*`**：`apk_net_pb` 无 schema → 未实现 ⚠️。
- **服务端（`server/hero_talent_core.py` 新增 + `game_logic` 路由 + `player_data`）**：
  - `Player.talent_cores` 新字段；`_hero_info` 发 `heroInfo.talentCoreItem(4)`（空发 4004=true）。
  - 841 → 842+552：校验 hero/talentId(1..8)/core；同节点旧核心解绑、核心改绑（一个核心只绑一个位置）。
  - 843 → 844+552：自建数值 ⚠️：狗粮经验=`100×狗粮等级`；L→L+1 需 `100×L`；上限 10；狗粮须未绑定、不可重复、不可吃自己；吞噬后狗粮移除；失败不扣。
  - 错误：`HERO_NOT_FOUND` / `TALENT_NOT_FOUND` / `CORE_NOT_FOUND` / `NO_FOOD_CORE` / `FOOD_IS_SELF` / `FOOD_DUPLICATE` / `FOOD_NOT_FOUND` / `FOOD_BOUND`；失败 `error_code=1` 不存盘；成功日志 `TalentCore …`。
- **单测（191→193 OK）**：`Round154TalentCoreTests` 2 项（①空背包 552 4004=true；841 镶嵌/同节点替换/改绑/3 类错误 + 552 field4 解析；②843 吞噬升级 Lv1→2 exp100、552 field4 核对、6 类错误不扣、继续吞噬 Lv3 exp0）。`run-tests.cmd` All tests passed。
- **未完成 ⚠️**：841/843 **UI 入口未定位** → 仅服务端+单测（无实机画面/日志/存档证据）；839/觉醒/837 未实现；天赋核心数值与节点映射为自建；第二装配槽实机口径本轮未复查（R147 记录客户端仍显示未达成）。
- **边界**：本轮未改存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；无新截图/实机日志（如实）。
- **证据/文档**：`analysis/r154_talent_core_evidence.md`、`server/hero_talent_core.py`、`Round154TalentCoreTests`；清单 D15/§CS Round 154、README §125、update-record §150。
- **下一批**：D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D10 剩余（`PopupBox_LotteryPoster` 海报内容核实、复刻选池/抽卡）→ D15 剩余（839/觉醒 schema 若能从运行时内存/新包补全；第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。

## 126. Round 155（2026-12-29）：D10 复刻日历/奖池海报 + D13 入口核对（实机勘查；无新实现，193 项测试保持）

- **目标**：按监督批次核对 D13 1031/244/490 入口（如确无入口保持单测+⚠️），并核实 D10 复刻日历的选池/抽卡入口与奖池海报内容。
- **D10 实机（图 702–703）**：
  - 复刻日历 `PopupBox_ReplicaCalendar`（r2430）：两档日期 + 6 卡（411 争锋集结1/412 四海月明/413 机算无遗；511 争锋集结2/512 决胜千里/513 照夜明玉），每卡仅「奖池预览」「奖池推荐」。**点卡片本体（≈(500,450)）无任何反应**（无新 stack UI、无 C2S；17:17–17:19 server.log 无业务请求）→ **复刻日历不提供复刻选池/复刻抽卡入口**。
  - 「奖池推荐」`PopupBox_LotteryPoster`（r2431）：再次打开正常（无 `lotteryCfg nil`、无资源缺失日志；3 页轮播：左右箭头/3 页码点/分享全屏/X）；**画面仍深色模糊、无可辨识文案**（等待/切页后相同，非加载中）。APK 内 87 个 `pan_lotterypostercell*_ugui.prefab.k` 海报格（引用 `effectanim/a_fx_ui_1_bg`、`tex/_fanrongdu_*.dp.art.k` 等混淆资源名）、`popupbox_lotteryposter_ugui.prefab.k` 仅见 `ListBox/Item_LotteryPoster`；未捕获资源缺失报错 → 原因（素材缺失或推荐数据）**未定位** ⚠️。
  - 「奖池预览」1338→1337 仍正常（R152 r2419）。
- **D13 入口核对（图 704–705，仍未定位 → 保持单测+⚠️）**：
  - 背包 `Menu_Package`→「信物」页（r2436）：顶部有「**一键进阶**」按钮（此前被横幅遮挡；R128 已实机=**4739 OneClickLevelUp**）；英雄信物（半月信物）显示“英雄半月已进阶至最高级5阶”，仅「转换技能点」；无升红/一键升星/合成按钮。左侧页签：全部/活动/增益/其他/加速/信物 9/800/挂饰 0/300/装备碎片 0/1000。
  - 英雄页→满阶/进阶（`Menu_HeroUpStarN`）：曹操 5★（r2438）“已进阶”、属性点 +0；孙武未满阶（r2440）“进阶需求 孙武信物 1/2 + 「进阶」”（=246）→ 均无 1031/244/490 按钮。
  - `server/logs/server.log`（约 12:41 起）CSHeader 计数：244/490/1004/1031/4739/837/841/843/839/1948/2936/1219/1905/5294/5377 全为 0；246 仅 2 次（12:41，R145 实机）。注：R128 的 4739 实机早于当前日志窗口，不据此否定。
- **本轮无代码改动、无存档改动**（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/talent_cores=[]；wish_season=10087）；全量测试保持 **193 OK**（无新功能故未新增单测，如实）。
- **证据/文档**：`analysis/r155_d10_d13_entry_probe_evidence.md`、`r155_probe_live_log.txt`（115 行）、`r155_probe_live_logcat.txt`（2 行；17:17–17:25 Open stack 行被 logcat 缓冲冲刷，以当时工具输出+截图为准）、图 702–706；清单 D13/复刻日历/§CS Round 155、README §126、update-record §151。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位（素材/推荐数据）→ D15 剩余（839/觉醒 schema 若可从运行时内存补全；第二装配槽客户端口径复核）→ D17 实机入口 → D16 仅入口线索明确时。

## 127. Round 156（2026-12-29）：D15 第二装配槽口径——`proto_HeroSkill.category(5)` 补发 + 孙武天赋/兵者诡道 Lv10 实机复核（仍不达成 ⚠️，194 项测试）

- **目标**：推进 D15 第二装配槽实机口径（R147 注入固有技能 Lv10 后客户端仍显示未达成）。
- **代码修正**：`proto_HeroSkill.category(5)`（HeroSkillCategory：1 主将技 genera / 2 固有技能 inherent / 3 装配技能 equipSkill）此前 552 的 `hero.skill(7)` 与 `heroInfo.skill(13)` 均未下发；R156 按 `HERO_SKILLS[hero]` 基技能顺序补发（index0→1、index1→2、其余→3），改动 `player_data._hero_entry` / `_hero_info`。
- **实机复核（`PopupBox_ItemGetWay`「解锁技能槽位」）**：
  - 孙武（14）初始（r2443）：`孙武达到20级` 已达成；`兵者诡道技能达到10级` 前往；`激活天赋II阶` 前往。
  - 注入 孙武 `talents=[I,II,III,IV]`（activate）+ `兵者诡道 200063 level=10`（r2444）：20级 已达成、**天赋II 已达成**、兵者诡道仍「前往」。
  - 再补 `200063 stage=10`、`200016 stage=10` + category（r2446）：仍为 已达成 / 前往 / 已达成。
  - 本地核对 552：`hero14 skill7` = `{1:200016,2:1,3:1,5:1,6:14}`、`{1:200063,2:10,3:1,5:2,6:14}`；`heroInfo.skill(13)` 同（200063 level=10）→ level=10/stage=10/category=2 均已正确下发，客户端仍未判定达成。
- **结论**：R147 现象复现；排除“注入错技能”（孙武固有=兵者诡道=200063；腓力四世固有=200060；R147 注腓力四世 200060 正确）、天赋状态、等级/阶/category 假设 → 客户端「兵者诡道技能达到10级」**判定数据源仍未明**（可能另一字段/消息/升阶历史/本地技能表）；**第二装配槽实机装配仍未闭环 ⚠️**；服务端 `equip_skill_slots` 三条件实现+单测保持（1018 slot=1 仅单测）。
- **单测（193→194 OK）**：`Round156HeroSkillCategoryTests`（给孙武配第三技能 200034 → hero.skill(7) category `{200016:1,200063:2,200034:3}`；heroInfo.skill(13) 同）。`run-tests.cmd` All tests passed。
- **存档**：注入 孙武 talents I–IV / 200063 Lv10 阶10 / 200016 阶10（及前一步腓力四世 16 talents I–IV、200060 Lv10）；已恢复 `analysis/_save_before_r156_slot2.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 均 Lv1 阶1；wish_season=10087）；客户端退回主城（r2447）。
- **边界**：本轮为“口径排查+字段修正+单测”，无实机功能闭环；第二装配槽判定源待内存定位（`Menu_HeroListN`/`PopupBox_ItemGetWay` 相关 Lua 常量/字段）；无 1018/1213 请求（注入态直接改存档）。
- **证据/文档**：`analysis/r156_slot2_category_evidence.md`、`r156_slot2_live_log.txt`（5 行 Login_C2S）、图 707–710；清单 D15/§CS Round 156、README §127、update-record §152。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位 → D15 第二装配槽判定源（内存定位）/839/觉醒 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。

## 128. Round 157（2026-12-29）：D10 奖池推荐海报——定位为视频海报，补推 `heroCompose_57.mp4` + 重建 `MainResIndexCache` → 实机视频播放成功（194 项测试保持）

- **目标**：续 R155 遗留——定位 `PopupBox_LotteryPoster` 深色模糊原因。
- **根因**：`PopupBox_LotteryPoster` 是**视频海报**（每页 `pan_lotterypostercell*` 含 `btn_n__bofang_001` 播放键）；点中央播放键 → 客户端开 `Menu_HeroLotteryVideo` 并请求 **`heroCompose_57.mp4`**（及 `_low.mp4`；并依次尝试 `story_16001/…`、`story_15001/…`、`story_10002/…` 等子目录）。设备 `res/main/video/` 无该视频 → 多行 `video GetFullUrl can't find , heroCompose_57.mp4`；海报页只能显示深色占位（无资源报错栈，故此前未捕获）。
- **修复（仅设备 IFS；同 R148 资源补推模式，不改仓库 APK/Puffer 源）**：
  1. 从本地 `analysis/puffer/dynamic/puffer0/video/heroCompose_57.mp4`（2,712,105B；本地 puffer0/video 共 110 个 heroCompose 视频）`adb push` → 设备 `.../doc/ifs/res/main/video/heroCompose_57.mp4`，`chown u0_a51:u0_a51`、`chmod 644`。
  2. 设备 `res/MainResIndexCache.txt` 不含新文件 → `adb pull` 备份 `analysis/_r157_MainResIndexCache.bak`，删除设备 `MainResIndexCache.txt` → **冷启动**（17:35:59 登录）→ 索引重建（17:37:13：2,453,342B，`grep -c heroCompose_57 = 1`）。
- **实机（图 711–714）**：
  - 修复前（17:34:31–17:35:24）：招募页背景 `heroLottery_new_low.mp4` 仍缺；点奖池推荐 → 海报深色（r2448）；点播放 → `Open stack UI Menu_HeroLotteryVideo` + `video GetFullUrl can't find , heroCompose_57.mp4`（`_low`、各 story_* 子目录）。
  - 冷启动后（17:38:05 招募页背景视频 HEVC 解码正常；17:38:27 复刻日历→奖池推荐→点播放）：**视频播放成功**（r2453：白发角色 CG 过场 + “点击屏幕继续”）；点击继续/播放结束回海报轮播（r2454）。
  - 关闭顺序：`Menu_HeroSkillDetail`（误触）→ `PopupBox_LotteryPoster`（17:39:23）→ `PopupBox_ReplicaCalendar`（17:39:25）→ `Menu_HeroLotteryMain_UGUI`（17:39:28）→ 主城（r2456）。
- **边界 ⚠️**：设备侧资源修复不在仓库镜像内（视频/缓存设备侧；换设备/重置模拟器需重做补推+删索引+冷启动）；`heroLottery_new_low.mp4`（招募页背景 low）本地 puffer 未见仍缺；第 2/3 页视频未逐一核对（方法同：抓缺失名→从 puffer0/video 补推）；`heroCompose_57` 具体归属英雄未核对（来自本地官方 puffer 资源）；复刻日历卡片本体仍不可点（R155：无选池/抽卡入口）。
- **存档**：未改，保持干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；wish_season=10087）；客户端回主城（r2456）；测试保持 **194 OK**（无代码改动）。
- **证据/文档**：`analysis/r157_lottery_poster_video_evidence.md`、`r157_lottery_poster_live_log.txt`（4 行）、`r157_lottery_poster_live_logcat.txt`（4 行；缺失/播放关键行以当时工具输出为准）、`_r157_MainResIndexCache.bak`（仅本地）、图 711–714；清单 复刻日历/§CS Round 157、README §128、update-record §153。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 第 2/3 页海报视频核对、复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。

## 129. Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐——补推 `story_05/heroCompose_59/60.mp4` + 重建 `MainResIndexCache` → 三页视频均可播（194 项测试保持）

- **目标**：续 R157——海报第 1 页 `heroCompose_57.mp4` 已可播；补齐第 2/3 页并验证全部可播。
- **第 2 页**（右箭头 (1798,545) 切页；第 2 个页码点高亮；标题“运昌隆!”）：**播放键 ≈(1245,594)**（page1 为 (1157,758)）；点击 → `Menu_HeroLotteryVideo` 请求 **`story_05/heroCompose_59.mp4`**（logcat：`video GetFullUrl can't find , story_05/heroCompose_59.mp4` 等；17:41:38）。本地 `puffer0/video/story_05/heroCompose_59.mp4`（3,493,578B）存在。
- **第 3 页**（再切；第 3 个页码点高亮；标题“欢迎来到重返帝国测试服！祝各位领主武运昌隆”）：**播放键 ≈(1108,562)**；点击 → 请求 **`story_05/heroCompose_60.mp4`**（17:42:12）。本地 `story_05/heroCompose_60.mp4`（2,419,329B）存在。
- **修复（仅设备 IFS；同 R148/R157 补推模式）**：
  1. 本地 `puffer0/video/story_05/` 3 个视频（`heroCompose_58.mp4` 3,363,794B、`59` 3,493,578B、`60` 2,419,329B，共 9,276,701B）`adb push` → 设备 `.../doc/ifs/res/main/video/story_05/`，`chown -R u0_a51:u0_a51`、`chmod -R a+rX`。
  2. 删除设备 `MainResIndexCache.txt` → **冷启动**（17:42:37 起）→ 17:43:52 核对索引重建 **2,453,471B**、`grep -c 'story_05/heroCompose' = 3`。
- **实机（图 715–719）**：
  - 第 2 页：17:44:29 点播放 → `Open stack UI Menu_HeroLotteryVideo`；缺失日志**仅 `story_05/heroCompose_59_low.mp4`** → **视频播放成功**（r2463：男角色 CG +“点击屏幕继续”）；点继续 (960,540) 后 17:44:44 `Open stack UI Menu_HeroListN`（英雄详情，后见廉颇 r2466a）。
  - 第 3 页：17:47:27 切页（r2469）→ 17:47:32 点播放 → `Open stack UI Menu_HeroLotteryVideo`；缺失日志**仅 `story_05/heroCompose_60_low.mp4`（×3）**、**无 `story_05/heroCompose_60.mp4` 缺失** → **视频播放成功**（r2470：角色举剑 CG +“点击屏幕继续”）；17:47:44 点继续 → `Open stack UI Menu_HeroListN` 显示 **秦良玉**英雄详情（r2471a）。
  - 关闭：`Menu_HeroListN`（17:47:55）→ `PopupBox_LotteryPoster`（17:47:58）→ `PopupBox_ReplicaCalendar`（17:48:01）→ `Menu_HeroLotteryMain_UGUI`（17:48:05）→ 干净主城（r2471）。
- **边界 ⚠️**：设备侧资源修复不在仓库镜像内（换设备/重置模拟器需重做：push `story_05/` + R157 的 `heroCompose_57.mp4` → 删 `MainResIndexCache.txt` → 冷启动）；`_low.mp4` 低码率版本地 puffer 无仍缺（高码率正常播放）；`heroCompose_58.mp4` 已推但本轮未触发；`heroLottery_new_low.mp4` 仍缺；复刻日历卡片本体仍不可点（R155：无选池/抽卡入口）。
- **存档/测试**：存档未改（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；wish_season=10087）；无代码改动，测试保持 **194 OK**。
- **证据/文档**：`analysis/r158_poster_pages_evidence.md`、`r158_poster_pages_live_log.txt`（51 行）、`r158_poster_pages_live_logcat.txt`（4 行；缺失/播放关键行以当时工具输出为准，见证据 §2）、图 715–719；清单 复刻日历/§CS Round 158、README §129、update-record §154。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。

## 130. Round 159（2026-12-29）：D16 装备穿戴实机闭环——英雄页装备槽入口 + 3620 `EquipArms` 实抓 + 服务端实现（194→196 项测试）

- **目标**：续 R151“穿戴入口未定位”——定位 3620 `EquipArms` 的 UI 触发并实现服务端，实机闭环。
- **入口更正（R150 误判）**：英雄页 `Menu_HeroListN`「尚无天赋」横幅右侧两格 = **装备槽（剑形 +，30 级解锁）** 与 **坐骑槽（马形 +，25 级解锁）**（r2486 曹操 30 级；廉颇 1 级 r2467 显示“30级解锁/25级解锁”）。官方文本：`Hero_Weapon_Lock_Tip`“英雄{0}级时解锁装备系统”；`Menu_EquipageIronShop_TipsContent`“当英雄达到30级时，即可装配一件装备”。
- **实机路径**：主城「英雄」→ 曹操（30 级）→ 点装备槽 ≈(1660,500) → `Menu_Equipage`（**英雄上下文**：右下出现「详情」+「装配」；从铁匠铺「装备列表」进入只有「详情」）→ 选百里剑 → 点「装配」→ 发 3620。
- **实抓 3620**（18:04:01，旧服务端 generic-empty 无效果）：`CSHeader type=3620 seq=170 body=4 10020812` = `{1:heroId=18(曹操), 2:uniqueId=2(百里剑)}`。协议：`EquipArms_C2S {1:heroId, 2:uniqueId(int64), 3:teamType, 4:heroIndex}` → `EquipArms_S2C` 无字段（空 ack，3621）。
- **客户端读取链路（Frida 导出 1GB Lua 堆 `analysis/r159mem/arena.bin` + `mem_lua` 反汇编核实）**：`Menu_Equipage` `m_BtnEquip → OnClickBtnEquipOp → weapon.Net:RequsetEquipArmsA2S(...)`；`Menu_HeroListN` `m_BtnEquipAdd → OnBtnWeaponAddClick → ShowStackUI('Menu_Equipage', {heroId,...})`；`WeaponDataCtrl.GetHeroEquipWeapon(heroId)` 读 `hero.lastEquipArmId` → `GetEquipDataByUId` → confId；`GetUserAllWeaponsData` 按 `heroArmsInfo.arms[].equippedHeroId` 归属。
- **服务端实现**：
  - `server/equip_arms.py`（新增）：`equip()` / `unequip()`；自建规则 ⚠️：等级 ≥ 30、每名英雄同时仅一件装备（旧装备自动卸下）、目标装备在别的英雄身上直接改绑（`EquipmentPut_Replace` 已二次确认）、`teamType/heroIndex` 仅记日志；失败 errorCode=1 不改存档。
  - `server/game_logic.py`：`t == 3620` → 成功 `[3621 空 ack, RootAttrNtf(552)]`，日志 `EquipArms ok ...`。
  - `server/player_data.py::_hero_entry`：按 `hero_arms[].equippedHeroId==heroId` 写 `proto_Hero` **48 equippedWeaponUniqueId / 68 armsUniqueId / 74 lastEquipArmId**（与 552 `heroArmsInfo(190).arms[].equippedHeroId(3)` 同源）。
- **实机成功（图 722–724）**：18:07:47 `EquipArms ok hero=18 uid=2 confId=200050 teamType=0 heroIndex=0 prevArm=0 prevHero=0` → 3621 + 552 → 装备列表**百里剑卡片左下出现曹操头像**（r2502）→ 英雄页**装备槽显示百里剑图标+“寻常”**、红点消失（r2503）→ 重启服务端重连（18:08:30 Login_C2S）后仍显示百里剑（r2504，重登保持）。存档：`hero_arms=[(1,200052,0),(2,200050,18),(3,200051,0)]`、`heroes[18].last_equip_arm_id=2`。
- **单测**：`Round159EquipArmsTests` 2 项 → **194→196 OK**：基本穿戴+552（3621/552、equippedHeroId、48/68/74）；换装（旧装备卸下）/改绑（原英雄字段清空）/拒绝（未知英雄、未知装备、等级 10<30 → 仅 3621 errorCode=1 不改存档）。
- **客户端点击 quirk（如实）**：可见按钮区 (1320–1860, 740–800)，但有效命中在**下沿 (1700,785)**；多数 (1700,770)/(1650,765)/(1750,770) 无反应；点 (1360,770) 会误开 `Menu_EquipageRefine`（精炼）——疑隐藏按钮命中区重叠，未继续定位。
- **边界 ⚠️**：卸下装备 UI 未实抓（`unequip` 仅服务端辅助）；`teamType/heroIndex`（预设队伍装备）语义未验证；换装/改绑/拒绝仅单测；装备 3D 模型仍缺 `p_ao_nc_weapon_bllxj` 等（占位铁砧）；详情页视频 `heroarm_200050.mp4` 缺失（logcat `video GetFullUrl can't find`，不影响穿戴）；3618/3659/3655/3607/3649–3654 未实现；礼盒/等级、限时池、精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒未做。
- **干净态**：测试注入 `hero_arms` 1–3；收尾恢复 `_save_before_r159_equip.json` 并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores/无 weaponRecruit；重连后退出英雄页回主城（r2506）；服务端运行中（新代码）。
- **证据/文档**：`analysis/r159_equip_arms_evidence.md`、`r159_equip_arms_live_log.txt`（9 行）、`r159_equip_arms_live_logcat.txt`（2 行）、`r159_dump_mem.py`（`r159mem/arena.bin` 仅本地）、图 720–725；清单 D16/§CS Round 159、README §130、update-record §155。
- **下一批**：D16 续（卸下实抓、3618 分解/3659 重置/3655 拓印/3607 ForgeArms、3D 模型/视频资源、礼盒/等级、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## 131. Round 160（2026-12-29）：D16 装备卸下实机闭环——`3620 uniqueId=0` 卸下 + 552 显式 0 修复 + 装备重置界面勘查（196→197 项测试）

- **目标**：补 R159 边界——实抓/实现装备「卸下」；顺带细探装备详情页重置入口。
- **卸下实抓**：已装备（曹操 18 穿百里剑 uid2）→ 英雄页装备槽 → `Menu_Equipage`（英雄上下文）：右下按钮由金色「装配」变**红色「卸下」**，百里剑卡片显示**曹操头像 + “上次装备”**（r2514）。点「卸下」(有效命中 (1700,785)) → `CSHeader type=3620 seq=35 body=4 10000812` = `{1:heroId=18, 2:uniqueId=0}` → **uniqueId=0 表示卸下**（与 R159 装配 `10020812` 同协议）。
- **修复前**：`EquipArms rejected hero=18 uid=0: ARM_NOT_FOUND` → 客户端弹 `protoId: 3620 errorCode: 1`（r2516）。
- **服务端实现**：`server/equip_arms.py::equip` 增 `uid==0` 分支（清该英雄全部 `equippedHeroId`、pop `last_equip_arm_id`、返回 `removed`/`unequip=True`）；`game_logic` 3620 成功回 `[3621 空 ack, RootAttrNtf(552)]`，日志追加 `removed=1 unequip=True`。
- **实机（图 726–730）**：18:15:26 `EquipArms ok hero=18 uid=0 confId=0 ... removed=1 unequip=True` → 3621+552；存档 `hero_arms` 全 0、`last_equip` 清空；列表重开（18:15:46）按钮回「装配」、卡片曹操头像消失（r2519）。
- **552 合并语义修复（重要）**：卸下后旧代码不再发 proto_Hero 48/68/74（552 对 optional 字段为合并语义，缺省不清旧值）→ 英雄页装备槽仍显示百里剑（r2518）；改为 `_hero_entry` **始终显式下发 48/68/74**（无装备=0）→ 重启重连（18:16:37）后英雄页装备槽恢复空槽「剑+」（r2520）。
- **单测**：`Round159EquipArmsTests` 新增 `test_equip_arms_unequip_round160`（卸下后 equippedHeroId/last_equip 清空、552 的 48/68/74=[0]、可再穿戴、未穿戴英雄卸下无副作用）→ **196→197 OK**；原 R159 断言改为 0 值检查。
- **附带勘查（装备详情页）**：左下重置图标 (78,950) → `PopupBox_EquipageResetRight` **「装备重置」**界面（文案“可以重置已培养的装备…”；无培养时仅显示“尚未进行任何培养”，r2512）→ 未触发 3659 ResetArms；`PopupBox_EquipageChange`=拓印（r2482）、`PopupBox_EquipageStory`/`PopupBox_EquipageMess`=图鉴/说明（r2483/r2484）。
- **边界 ⚠️**：同会话内卸下后英雄页**即时**刷新未单独验证（r2518 旧值 → 显式 0 后经重连 r2520 验证）；重连后首次点装备槽偶发未响应（未深究）；改绑/换装仅单测；3618 分解/3659 重置/3655 拓印/3607 ForgeArms/3649–3654 Curve/精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒/礼盒/等级/限时池未实现；3D 模型/视频资源缺。
- **干净态**：备份 `_save_before_r160.json`；注入 arms 1–3 及 equipped 态；收尾恢复干净档并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores；重连后主城（r2522）；服务端运行中（新代码）。
- **证据/文档**：`analysis/r160_equip_unequip_evidence.md`、`r160_equip_unequip_live_log.txt`（11 行）、`r160_equip_unequip_live_logcat.txt`（1 行）、图 726–731；清单 D16/§CS Round 160、README §131、update-record §156。
- **下一批**：D16 续（3618 分解、3659 重置〔需精炼/雕纹进度〕、3655 拓印、3607 ForgeArms、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## 132. Round 161（2026-12-29）：D16 装备重置主流程实机（成功弹窗返还明细 ⚠️）——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）

- **目标**：续 R160 勘查——`PopupBox_EquipageResetRight`（装备重置）需先有“培养”进度才出「重置」按钮；打通“注入精炼 → 重置 → 返还”并实现 3659。
- **发现 1**：`_hero_arms_info` 原只发 arms 的 1/2/3；补发 `proto_HeroArms.refiningInfo(7)`（`{1:curNodeId, 2:unlockedNodeId, 3:usingCoreInfo, 4:isFullRefining}`）后，详情页精炼显示 **“寻常一”**（r2530；`ArmsRefiningConfig` 百里剑 200050 节点 101）。
- **发现 2**：重置页“培养消耗”依赖 `refiningInfo.usingCoreInfo[].coreItemInfo[]`：非法 itemId 2999015 → `itemCfg nil`（r2532）；合法 **25034 熔火石 ×1** → “培养消耗 熔火石 ×1” + 「重置」按钮（r2533）。另需 `attrGroup(6)`（`{attGroupId, attId}`）：缺失时点「重置」在 `OnClickSure` 报 `attrGroup` nil（ResetRight.lua:188）→ 补发后进入确认弹窗（r2535：“装备重置后，返还所有材料和装备碎片，卸下镶嵌的符文石。本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置?”）。
- **实抓 3659**：确认 → `CSHeader type=3659(cmd3659) seq=27 err=0 body=2 0802` = `{1: armsId=2}`（18:25:45；旧服务端 generic-empty 3660 → 客户端 `PopupBox_EquipageResetSucc` 报 `config nil`，主画面仍显示“重置成功”）。
- **服务端实现**：`server/equip_arms.py::reset_arm` + `game_logic` `t == 3659`：armsId 校验；自建 ⚠️ 返还 `itemRetRefining` ← `usingCoreInfo[].coreItemInfo[]`、`itemRet` ← `curveInfo.totalCurveCosts[]`（符文石仅卸下不返还）；清 `refiningInfo/curveInfo/attrGroup/stoneInfo`；返还入 `p.items`；`3660 = {1:itemRet, 2:itemRetRefining}`（非空才发）+ 552；不校验冷却/次数（`seasonResetCount` 未维护）。
- **实机（图 732–737）**：18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)`；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`；客户端 **「重置成功」**（r2538）→ 重开详情页精炼 **“寻常”**（归零，r2540b）→ 重开重置页 **“尚未进行任何培养” + HUD 熔火石 `1+`**（返还到账，r2540c）。
- **单测**：`Round159EquipArmsTests.test_reset_arms_round161` → **198 OK**（197→198）：3660 itemRet `{25035:2}`/itemRetRefining `{25034:1}`；arm 清 4 字段；items 25034 +1/25035 +2；552 无 field7/6；存盘重读；未知 armsId → 仅 3660 errorCode=1。
- **遗留 ⚠️**：`PopupBox_EquipageResetSucc.lua:161 config nil` 仍出现在成功弹窗打开时（返还明细渲染；主画面成功、重开界面数据已生效；3660 返还项字段/结构未完全对上，未继续定位）；同会话内详情/重置页仍显示旧值（关闭重开正常，客户端缓存）；符文石返还、冷却/次数（赛季前 2 次免费、resetExpireSec）未实现；`itemRet`（雕纹材料）路径仅单测；3655 拓印/3618 分解/3607 ForgeArms/3649–3654 未实现。
- **干净态**：备份 `_save_before_r161.json`；注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复干净档并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；主城（r2541）；服务端运行中（新代码）。
- **证据/文档**：`analysis/r161_reset_arms_evidence.md`、`r161_reset_arms_live_log.txt`（11 行）、`r161_reset_arms_live_logcat.txt`（5 行）、图 732–738；清单 D16/§CS Round 161、README §132、update-record §157。

## 133. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置主流程复验（成功弹窗返还明细仍 ⚠️）（198→199 项测试）

- **目标**：收尾 R161 遗留——`PopupBox_EquipageResetSucc.lua:161 attempt to index a nil value (local 'config')` 是否因 3660 返还项结构不对。
- **根因（Frida 重新导出 Lua 堆 `analysis/r162mem/arena.bin`，脚本已载入内存）**：`PopupBox_EquipageResetSucc.lua` 主 proto（line 36–210）处理 `current.attrGroup`：`config = mgr.cfg.GetArmCurveAttributeConfDataById(attId)` → `config.slotId`（disasm 295–331）。R161 合成的 `attId=1/2` **不在 `ArmCurveAttributeConfData`**（合法 id：10101 武力攻击/10102 谋略攻击/10201/10301/10401/20101…，20 行）→ nil → line 161 报错。改用合法 **attId 10101/10102** 复验：`config nil` 消失（余 `ResetSucc.lua:160` 合成 `curveArrts` 字段不全的局部报错）→ **与 3660 返还项无关**。
- **重置复验（18:35:10）**：`CSHeader type=3659 seq=36 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)` → 客户端 **「重置成功」**（r2552：百里剑/寻常一/属性槽/“点击屏幕继续”）；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`。
- **健壮性**：`_hero_arms_info` 对 `unlockedNodeId` 容错（int 视作单元素列表）——本轮一次注入误写 int 导致 552 构建 `TypeError: 'int' object is not iterable`、客户端“连接服务器失败(1000011)”（r2550a），修复后重连正常。
- **单测**：`Round159EquipArmsTests.test_hero_arms_refining_attrgroup_emitted_round162` → **199 OK**（198→199）：552 arm field6 attrGroup `(1,10101)/(1,10102)`、field7 refiningInfo `curNodeId=101`、`unlockedNodeId=[101]`（int 容错）、usingCoreInfo `{nodeId:101, coreItemInfo{25034:1}}`。
- **遗留 ⚠️**：`ResetSucc` 在合成 attrGroup 数据下仍有 `line 160` 局部报错（合成字段 `attVal/curValue/totalValue/attrUpLimit` 不全；真实雕纹数据未还原，未继续）；同会话刷新延迟、符文石返还/冷却/次数、itemRet（雕纹材料）路径仅单测等 R161 边界保持。
- **干净态**：基于 `_save_before_r161.json` 注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复（另存 `_save_before_r162.json`）并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；退出 5 层回主城（r2553）；服务端运行中。
- **证据/文档**：`analysis/r162_reset_succ_probe_evidence.md`、`r162_reset_succ_probe_live_log.txt`（6 行）、`r162_reset_succ_probe_live_logcat.txt`（5 行）、`r162_dump_mem.py`（`r162mem/arena.bin` 仅本地）、图 739–740；清单 D16/§CS Round 162、README §133、update-record §158。
- **下一批**：D16 续（ResetSucc 合成 attrGroup 字段/真实雕纹、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

- **监督口径（R163 修正）**：R161/R162 应表述为“**重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**”（`ResetSucc` 返还明细仍未对齐：R162 已定位 `config nil` 根因为合成雕纹 `attId` 非法，但合成数据下仍报 `line 160` 局部错误）；成功弹窗**无报错**实机验证前不称“重置闭环”。

## 134. Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽判定源定位进展（199 项测试保持）

- **监督口径修正（立即执行，提交 `1bc128e`）**：按监督意见，D16 该条改为“**重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**”——R161 的 3659→3660 主流程、重置成功界面、熔火石返还、重开精炼归零已实机；但 `PopupBox_EquipageResetSucc` 返还明细仍未对齐（R162 仅证明 `config nil` 根因=合成雕纹 `attId` 非法；合成数据下 `ResetSucc.lua:160` 仍报错）→ **成功弹窗无报错实机验证前不称“重置闭环”**。已同步改清单 D16 行、CS Round 161/162 标题、HEADER、README §132/§133、update-record §157/§158，并加注记；脚本 `analysis/r163_wording_fix.py`。
- **D15 第二装配槽判定源（本轮定位进展；仅勘查，无代码改动）**：
  - 条件文案 key：`Text_Hero_Skill_GetPath_Title1` `{0}达到{1}级` / `Title2` `{0}技能达到{1}级` / `Title3` `激活天赋{0}阶`。
  - 构建者：`HeroMgr.lua` proto **line 590–820**（`CheckUnlockAndShowTips`/`finish`/`jumpCall`）：英雄等级 = `GetHeroSkillSlotUnlockLv`；**技能等级 = `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（disasm 224–236，`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`）；天赋 = `GetHeroTalentFirstOnType(...HTET_SkillUnlock)` + `GetTalantActive`。
  - `GetSkillLevelInMax` 引用（指针分析，1GB 堆 `r162mem`）仅 6 处：`HeroMgr:590`、`HeroDataCtrl:3534`（`<table>.GetSkillLevelInMax(a,b,c,d)` 转发）、`HeroDataCtrl:3535`（`...NewData` 转发）、`HeroDataCtrl:3061`、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → 非全局函数、实现体为 table 字段/注册表（内存登记区见 `GetSkillLevelInMax`、`GetSkillLevelInMaxNewData`、`GetHeroSKillStageBySacredNum`…）。**数据源待续定位**（下一步：解析转发 upvalue/注册表或运行时打点，对照 552 `heroInfo.skill(13)`/`hero.skill(7)` 等，解释 R156 注入 Lv10/阶10 仍“前往”）。
- **测试**：无代码改动，保持 **199 OK**（工作区与镜像）。
- **下一批（按监督优先级）**：**D15 第二装配槽判定源**（GetSkillLevelInMax 实现→552 字段→实机“兵者诡道技能达到10级 已达成”+1018 slot=1 装配）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡剩余项；D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印，成功弹窗返还明细留待结构对齐后再称闭环。

## 135. Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 `finish = GetSkillLevelInMax(slotId, heroId)` 语义与调用链定位（仅勘查；199 项测试保持）

- **判定语义（`HeroMgr.lua` proto line 590–820 反汇编，`r162mem`）**：
  - 三条工具提示：Title1 `{0}达到{1}级`（英雄等级：`GetHeroSkillSlotUnlockLv`→`level`，disasm 187–212 比较 `unlockLv<=level` 得布尔 finish）；Title2 `{0}技能达到{1}级`；Title3 `激活天赋{0}阶`（`GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`；R156 注入天赋 I–IV 后 Title3 已达成，一致）。
  - **Title2（224–268）**：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → **`R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`** → `skillId=Data:GetHeroSkillSlot(heroId, Data.inherentIndex, …)` → `cfg:GetCombatHeroSkillConfById(skillId).skillName` 组标题 → **`268 SETFIELD item.finish = R27`**：finish **直接取返回值**（Lua 真值即已达成）→ R156 实机“兵者诡道技能达到10级 前往” ⇔ `GetSkillLevelInMax` 返回 nil/false（非阈值 10 比较、非 category 问题）。
- **`slotId` 含义**：`HeroDataCtrl:3166–3191`（slotId→槽位索引：`GetHeroSKillSlotId(heroId, generaIndex/inherentIndex)==arg`）与 `HeroSkillData:1187`（`GetSkillLevelInMax(slotData.id, heroId)`，`slotData=GetHeroSkillNetDataBySlotId(heroId, inherentIndex)`）互证 → `GetHeroSKillSlotId(heroId,index)` 返回该槽技能 id（孙武固有=200063），`GetSkillLevelInMax(技能id, heroId)`。
- **`GetSkillLevelInMax` 实现仍未拿到**（指针分析 `r162mem`）：仅 6 个 proto 引用：`HeroMgr:590`、`HeroDataCtrl:3534`（`GETTABUP upval0.GetSkillLevelInMax(a,b,c,d)` 转发）、`HeroDataCtrl:3535`（`…NewData`）、`HeroDataCtrl:3061`（`GetSkillLevelInMax(slotId, heroData, inhData, true)`）、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → 无全局定义；表项 key="GetSkillLevelInMax" → closure `0x28760e93680`（proto=HeroDataCtrl:3534 转发包装）→ 真正实现为 `upval0.GetSkillLevelInMax`（附近常量见 `HeroSkillUtil`/`GetSkillLevelInMaxNewData`）；`HeroSkillUtil.lua` 27 proto 未见其定义。**R165 继续**：定位 upval0 表/实现体 → 看读取源（`heroInfo.skill(13)`/`hero.skill(7)` 还是 `heroSkillSlot`/`GetHeroSkillNetDataBySlotId`/缓存）→ 补 552 实机验证“已达成”+1018 slot=1。
- **测试/干净态**：仅勘查，无代码改动，**199 OK**；存档未改（15 英雄/22 道具/7003=150/coins15=1000013746）；证据 `analysis/r164_slot2_condition_flow_evidence.md`；文档 清单 D15/§CS Round 164、README §135、update-record §160。
- **下一批**：R165 继续 D15 判定源（实现体→552→实机）；若 D15 仍受阻则按监督优先级转觉醒 5294+（schema 可补时）或 D10 复刻/抽卡剩余项；D16 仅入口明确且一轮可闭环时做 3618/3655，重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。

## 136. Round 165（2026-12-29）：D15 第二装配槽判定源——`GetSkillLevelInMax` 实现体追查增量（仅勘查；199 项测试保持）

- **增量结论**：
  - `GetSkillLevelInMaxNewData`（指针分析）：全堆仅 1 处 proto 引用 = `HeroDataCtrl.lua:3535`（与 3534 同型转发包装）。
  - `GetHeroSKillSlotId`（Title2 `slotId` 来源）：被 10 个 proto 引用（`HeroMgr:590`、`HeroDataCtrl:2836/2870/3005/3061/3166`、`BattleHeadUtil:55`、`OutsideUtilPresetTeam:1449/1489`、`LostRuinData:591`），**无任何定义 proto** → 与 `GetSkillLevelInMax` 同现象：应为**表格/混入**提供的 `mgr.hero.Data.*` 方法（或非当前 Lua 堆的提供者）。
  - `HeroSkillUtil.lua` 299–319 / 327–344 经反汇编：是“**是否满级 + maxLevel**”辅助（`GetSkillNetInfo/GetSkillNetInfoByHeroData` → `qualityCfg.maxLevel`；`mgr.practice.data:GetPracticeHeroSkillLv(skillId)`）→ **非 `GetSkillLevelInMax` 本体**；`HeroSkillUtil` 其余 27 proto 亦无其定义（升星/升阶/消耗/重置冷却/返还比例等）。
  - → `HeroMgr` Title2 `finish = GetSkillLevelInMax(slotId, heroId)`（R164）的**数据源仍未定位 ⚠️**（只有调用点 + `HeroDataCtrl:3534/3535` 转发包装 + 表项 key→wrapper closure）。
- **测试/干净态**：仅勘查，无代码/单测/存档改动，**199 OK**；存档干净（15 英雄/22 道具/7003=150/coins15=1000013746）。证据 `analysis/r165_slot2_impl_followup_evidence.md`；文档 清单 D15/§CS Round 165、README §136、update-record §161。
- **下一批（R166）**：D15 再试 1 轮（解析包装 upvalue 名称/表或运行时打点）→ 若仍不可得，按监督优先级转 **觉醒 5294+**（schema 可补时）或 **D10 复刻/抽卡剩余项**；D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印（重置成功弹窗返还明细仍 ⚠️，不称闭环）。

## 137. Round 166（2026-12-29）：D15 判定源终判（`GetSkillLevelInMax` 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（仅勘查；199 项测试保持）

- **D15 终判（未定位 ⚠️）**：穷尽两个 `GetSkillLevelInMax` TString 引用（`0x28760e32ff0` 9 refs→5 个 K proto；`0x28760e50a80` 5 refs→仅 `HeroDataCtrl:3535` NewData 包装）→ **无定义 proto**；`HeroSkillUtil.lua` 全 27 proto 无该常量；表项→closure `0x28760e93680` 为 `HeroDataCtrl:3534` 转发包装，`GETTABUP upval0.GetSkillLevelInMax` 的实现体不在已加载 Lua 堆（疑 C#/xLua 侧或非当前堆）→ R156 现象（552 Lv10/阶10/category=2 正确下发但 Title2 finish 仍 falsy）**根因数据源仍未定位**；按监督不再无限扩展（后续如需：Frida 运行时打点转发目标/内存表扫描）。D15 口径保持“判定源未明、第二装配槽实机未闭环 ⚠️”。
- **觉醒 5294+ 可行性判定（不可实机 → 保持未实现 ⚠️）**：`pc_proto_ids`：5294/5295 `HeroAwakenLevelUp`、5296/5297 `HeroAwakenUnlockSkill`、5377/5378 `HeroAwakenExchangeItem`、839 `HeroTalentReset`、837 `HeroTalentUp`；`apk_net_pb` 无 descriptor；APK 仅 3 个名人觉醒贴图；`TextClient` 含 `awaken` key **0 个**（“觉醒”文本均名人/内政官 `Celebrity_Awake_*`/`Mingren_Huiji_Juexing_*`）；`decrypted_pbin` 无 HeroAwaken 配置表（仅 `TextErrorCode` 有 awaken 错误码）；内存 `HeroAwaken*` 仅 net 协议名注册表 → **本版本客户端无英雄觉醒 UI/文本/配置，schema 不可补 → 无法按官方字段实现与实机验收**。
- **仅勘查**：无代码/单测/存档改动，**199 OK**；存档干净（15 英雄/22 道具/7003=150/coins15=1000013746）。证据 `analysis/r166_d15_final_negative_and_awaken_feasibility.md`；文档 清单 D15/§CS Round 166、README §137、update-record §162。
- **下一批（R167）**：**D10 复刻/抽卡剩余项**——核实复刻池 411/412/413/511/512/513 在招募页限时池是否可直接抽卡（有入口则以既有 492 链路实机验证“复刻抽卡”；无入口则留可复核证据）；其次连续招募滑块入口。D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印；重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。

## 138. Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（199→200 项测试）

- **目标**：核实“复刻池/复刻抽卡”是否真的没有入口（R155 结论：复刻日历弹窗内仅奖池预览/推荐、点卡片无反应）。
- **发现与实机（图 741–747）**：
  - 招募页左侧卡池列表可滚动，列出多个限定/复刻池，含 **决胜千里（=复刻池 512）**、军神英姿、千机绝妙、乱世枭雄、雄绝千军、霸王降世等（r2564）。
  - 点选「决胜千里」→ 看板 秋奥多拉/张良、“10 次普通招募内必得传奇”、普通招募 198 / 高级招募 928（r2565）；点「普通招募」→ 确认弹窗「是否消耗 198 帝国币 开始招募?」（r2566）→ 确定 → **实抓 `CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`** = `{1:poolId=512, 2:recruitType=1, 3:poolType=4, 7:0, 8:payMode=1, 9:0, 10:0}`（18:55:26）。
  - 服务端：`RecruitHero pool=512 x1 free=False spentSilver=198 …` → `S2C 493 (43 bytes) note=recruit pool=512 x1`；客户端 `PopupBox_HeroLotteryShowReward` 显示 **3★技能「锐锋」**、技能点 +10（r2567）。
- **存档效果**：`coins15` 1000013746→**1000013548**（-198 帝国币）；`skill_points` 1350→**1360**（+10）；`items` 22→**23**（技能卡 20000 +1）；`hero_recruit.poolTotal['512']=1`、`totalRecruitCnt` 42→**43**；保底 10→9。
- **重登保持**：重启服务端重连（18:56:57 Login_C2S）→ 招募页仍为「决胜千里」、保底提示 **9 次普通招募内必得传奇**、帝国币 1000013548、技能点 1360（r2569）→ 关闭回主城（r2570）。
- **单测**：`Round167ReplicaPoolRecruitTests`（实抓 492 body；字段断言 + `[493,552]` + errorCode 0 + coins15−198/技能点+10/poolTotal['512']=1/total+1 + 读落盘 JSON 复核）→ **199→200 OK**。
- **口径精确化**：R155“复刻日历不提供选池/复刻抽卡入口”仅指**复刻日历弹窗**（`PopupBox_ReplicaCalendar` 内仍只有预览/推荐）；复刻池本身作为限时池列于招募页，可直接抽取。
- **边界 ⚠️**：本轮仅实机验证 pool 512；其余复刻池 511/513/411/412/413 未逐一在招募页定位/抽卡（滚过列表未见其名，是否在未滚到位置/其它名称未知）；抽卡概率/保底仍为既有自建（D8 ⚠️）；本轮无服务端代码改动（仅新增单测）。
- **干净态**：备份 `_save_before_r167.json`；收尾恢复并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal 无 512 / totalRecruitCnt=42**；主城（r2570）；服务端运行中。
- **证据/文档**：`analysis/r167_replica_pool_recruit_evidence.md`、`r167_replica_pool_recruit_live_log.txt`（10 行）、`r167_replica_pool_recruit_live_logcat.txt`（2 行）、图 741–747；清单 D10/复刻日历/§CS Round 167、README §138、update-record §163。
- **下一批**：D10 其余复刻池（511/513/411/412/413）核查、连续招募滑块入口 → D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印（重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”）→ D15 判定源（如需运行时打点再续）。

## 139. Round 168（2026-12-29）：D10 复刻池其余 5 个补入 1288 展示并逐一实机抽卡（200→203 项测试）

- **目标**：R167 只实机了复刻池 512「决胜千里」；热更表 `HeroRecruitGeneralPool_replace.pbin`（142 行）中官方复刻池共 6 个：411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉。R168 把其余 5 个补入招募页展示并逐一实机抽卡。
- **服务端改动（`server/hero_recruit.py`，仅配置接入）**：
  - `TIME_LIMIT_POOLS` 加入 `411,412,413,511,513`（现 22 个）→ `DISPLAY_POOL_IDS` 47→52 → 1288 field1 **46→51** 条（`1288` 984→**1053 字节**）；
  - `POOL_GROUP` 新增 `411:1036, 412:1037, 413:1038, 511:1041, 513:1042`（=官方 f50=1000+f16；`_featured_hero`=官方 f16 英雄 36/37/38/41/42）→ 552 extroInfo(26)/recruitLimit(25) 51→**56** 池（`player_data` 按 `POOL_GROUP.keys()` 生成）；
  - `POOL_NAMES` 新增 5 池官方名；`POOL_COST_CFG` 新增 `{coin:15,single:198,five:928}`（官方 f8）；`MISSING_GROUP_POOL_IDS` 加入 5 池（与 414/512 同走缺组预览/抽取）。
  - 说明：412 的组 1037 与心愿池 549 同组（同一 featured 英雄 37），仅共享奖励组，不冲突。
- **实机（图 748–767）**：
  - 重启新代码+重连 → 开招募（`1287`→`1288 1053B`）；左侧列表滚动可见全部 6 个复刻池（活动标记，显示“29天22小时 后结束”）：争锋集结1/2、四海月明、决胜千里、照夜明玉、机算无遗（r2573/r2574/r2581/r2584/r2590/r2592/r2593/r2596/r2600）。
  - 逐一普通招募（198 帝国币，确认弹窗「是否消耗 198 帝国币 开始招募?」→确定）：
    | 池 | 实抓 492（CSHeader） | 服务端 | 结果 | 存档 |
    | --- | --- | --- | --- | --- |
    | 411 争锋集结1 | `seq=39 body=17 480018043800500040011001089b032000` | `RecruitHero pool=411 x1 spentSilver=198`→493(42B) | 4★技能「战争祝福」 | items +20015×1、poolTotal['411']=1 |
    | 513 照夜明玉 | `seq=55 body=17 4800180438005000400110010881042000` | `pool=513`→493(42B) | 2★技能「攻城训练」 | +20058×1、poolTotal['513']=1 |
    | 413 机算无遗 | `seq=65 body=17 480018043800500040011001089d032000` | `pool=413`→493(42B) | 2★技能「防守训练」 | +20056×1、poolTotal['413']=1 |
    | 511 争锋集结2 | `seq=111 body=17 48001804380050004001100108ff032000` | `pool=511`→493(42B) | 2★技能「攻城训练」 | +20058×1、poolTotal['511']=1 |
    | 412 四海月明 | `seq=127 body=17 480018043800500040011001089c032000` | `pool=412`→493(42B) | 3★技能「攻城战术」 | +20052×1、poolTotal['412']=1 |
  - 看板：411 吞天鬼谋、513 白杆长缨（秦良玉）、413 吞天鬼谋、511 运筹帷幄、412 鬼谷子·芈月，均显示“10 次普通招募内必得传奇”、198/928。
  - 误触说明：19:07:09 一次点击命中**军神英姿（池 8）**（批量滚动后位置变化）→ `RecruitHero pool=8 x1 newHeroes=[8] orange=1`，正常获得新英雄 8（汉尼拔/赵云动画）；随干净存档还原。
- **存档差异（干净→抽后）**：heroes 15→16（英雄 8）；coins15 1000013746→**1000012558**（6×198=−1188）；skill_points 1350→**1410**（+60）；items 22→**26**（20015×1/20058×2/20056×1/20052×1＝复刻池 5 张技能卡）；poolTotal 新增 `'411':1,'412':1,'413':1,'511':1,'513':1`（+`'8':1`）；totalRecruitCnt 42→**48**；skills 14 不变。
- **重登保持**：19:09:47 重启→重连（rsp succ）后直接恢复结果页（攻城战术、sp 1410、帝国币 1000012558，r2599）；关闭后招募页**四海月明**仍选中、保底 **10→9 次**、货币/技能点保持（r2600）；列表仍见争锋集结1/2（r2602）。
- **单测**：新增 `Round168ReplicaPoolsDisplayTests`（3 项：6 池配置+1337 预览 featured；5 个新池逐一 492→493+552+存档落盘核对；1288/552 含 6 池）；同步更新池计数断言（46→51、51→56、47→52）→ **200→203 OK**。
- **边界 ⚠️**：复刻池抽取沿用既有自建缺组规则（10% featured + `AdvancedHeroRecruitPool` 10 英雄/分档技能；5 连/10 连自建保底），**概率/保底仍自建（D8 ⚠️）**；复刻日历弹窗内仍无选池/抽卡入口；每池仅实机单抽 1 次；连续招募滑块未做。
- **干净态**：备份 `_save_before_r168.json`；收尾恢复并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6} / totalRecruitCnt=42 / hero_arms=[] / 无 talents**；主城（r2603）；服务端运行中。
- **证据/文档**：`analysis/r168_replica_pools_display_evidence.md`、`r168_replica_pools_live_log.txt`（22 行）、`r168_replica_pools_live_logcat.txt`、图 748–767；清单 D10/复刻日历/§CS Round 168、README §139、update-record §164。
- **下一批**：D10 连续招募滑块/复刻池 5 连 10 连抽查 → D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印（重置口径维持“主流程实机 ✅ / 成功弹窗返还明细 ⚠️”）→ D15 判定源（如需运行时打点再续）。

## 140. Round 169（2026-12-29）：D10 连续招募——诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（入口=精锐招募 pool 1, HRPT_Base、493 补 field6、汇总页修复；203→207 项测试）

- **目标**：D10 连续招募此前仅协议+单测（R134），入口未定位。本轮定位真实入口并在**诊断展示**（env 临时展示精锐招募）下实机走通弹窗→492→493→汇总页；**默认 51 池不显示精锐招募 → 连续招募常态入口不可达，不称闭环**（口径见监督验收 R169 修正）。
- **入口定位（修正 R134 结论）**：连续招募按钮只在 **精锐招募（pool 1，HRPT_Base）** 看板出现（普通招募 500 铜币 / 高级招募 2500 铜币 / **连续招募**，r2618）；传奇现世（pool 2）与 type=4 限时/复刻池均无该按钮（r2604/r2574）。`Menu_HeroLotteryMain_UGUI.InitBtnUI`：`m_BtnContinuous:SetVisible(lotterType == HRPT_Base)`；`PopupBox_HeroLotteryContinuous` 滑块 `maxNum=min(上限, GetCostMaxCount)`（=铜币÷500，客户端与服务器同读 `resources['7']`），文案 `Text_ContinuousRecruit_Intro`。
- **诊断展示**：精锐招募按 R32 用户要求默认隐藏。新增 env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 把 1/2 临时加入 `DISPLAY_POOL_IDS`（1288 1079B/53 池）供实机验收；**默认仍为 51 池/1053B（R168 行为不变）**。收尾已以默认模式重启并复核（r2638）。
- **服务端改动（`server/hero_recruit.py`）**：
  - 493 构建增加 `if is_continue_recruit: proto.vint(6, count)`（`realRecruitNumInContinue`=实际完成次数；自动停止时为实际抽数）。根因：缺 field6 → `PopupBox_HeroLotteryNew.RefreshUI`→`HeroLotteryUtil.GetCostCoinByType` 对 nil 做算术报错（`HeroLotteryUtil.lua:758`），汇总页停在预制默认 完成0次/招募消耗360,000,000/分解消耗360,000,000（r2623；logcat 栈见证据）。
  - `MAX_RECRUIT_COUNT` 30→**9999**（官方滑块默认拉满可达 748/687，旧上限会截断请求）。
- **实机（19:19–19:33，图 768–781）**：
  | 次数 | 实抓 492（CSHeader） | 服务端 | 493 | 结果/存档 |
  | --- | --- | --- | --- | --- |
  | 10 | `seq=59 body=18 4800180138005000400110040801300a2000` = {1:1,2:4,3:1,4:0,6:10,7:0,8:1,9:0,10:0} | `RecruitHero pool=1 x10 spentRes={'resource_id':7,'amount':5000} newHeroes=[83] continueReq=10 continueAct=10 continueStop=False` | 192B | 铜币−5,000；poolTotal['1']=10；heroes 15→16；items 22→31 |
  | 51 | `seq=31 body=18 …0130332000`（6:51） | `pool=1 x51 spentRes=…25500 newHeroes=[21,58,41,8,37]` | 887B | 铜币 369,373→343,903；poolTotal['1']=61；total 103；heroes 21；items 48 |
  | 687 | `seq=62 body=19 …0130af052000`（6:687） | `pool=1 x687 spentRes=…343500 newHeroes=[17,10,20,88,42,44,12,201,11,39,26,38,36]` | 11,692B | 铜币 343,919→~453；poolTotal['1']→**748**；total→**790**；heroes 21→**34**；items 48→70 |
  - 汇总页：修复前 10 抽 r2623 显示 完成0次/360,000,000；修复后 51 抽 r2628 显示 完成招募 **51 次**、招募消耗 **25500**、分解消耗 0/0；687 抽 r2636 显示 完成招募 **687 次**、招募消耗 **343500**、分解消耗 0/0、总览=获得技能点 0 + **获得4星结果：李道玄 x1**（绿/蓝/紫分组渲染验证）。
  - 重登保持：51 抽后重启重连（19:29:41 Login）→ 主城 HUD 铜币 34.3万（r2629）；精锐招募看板三按钮/保底文案保持（r2632）；连续招募弹窗默认 **687 次/343,500**（r2635）=持久化余额 343,919÷500；`extroByPool['1']={gainedOrange:5,totalRecruitCnt:61,sinceOrange:0,sincePurple:0,pityOrange:0}`。
- **单测**：新增 `Round169ContinuousRecruitTests` 4 项（实抓 492 字段+10 抽→field6=10/铜币−5000/池累计；60 抽>旧上限+普通单抽不写 field6；自动停止余额 1200 请求 10→2 抽 field6=2；默认隐藏 1/2+诊断 53 池）→ **203→207 OK**。
- **边界 ⚠️（口径：诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️，不称闭环）**：① 连续招募入口仅精锐招募，默认 51 池隐藏 → 连续招募常态入口不可达（本轮诊断 env 实机验证；若需常驻入口需重新展示精锐招募，待用户决策）；② 自动停止仅入口按余额判定、**未实机触发**（正常 UI 滑块上限=余额/500；`continueStop` 由 R134+R169 单测覆盖）；官方“过程中自动分解额外铜币耗尽提前停止”未抓包对齐，本服一次性预扣招募费（自建 ⚠️）；③ 奖励总览只汇总绿/蓝/紫英雄/技能卡（10/51 抽仅 5★卡与信物 → 仅技能点行；687 抽 4★李道玄已渲染；绿/蓝行样本未出现）；④ `autoCost>0` 汇总未实机（池 1 不产技能卡，autoCost=0/0）；⑤ 748 未提交，687 已覆盖大批量与 MAX 上调。
- **干净态**：备份 `_save_before_r169.json`；收尾恢复并以**默认模式**重启（19:32:57 Login）→ 主城（r2637），开招募 `1288 (1053 bytes)` 51 池、无精锐招募（r2638）→ 关闭；核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6} / totalRecruitCnt=42 / hero_arms=[] / 无 talents**；服务端运行中（默认模式）。
- **证据/文档**：`analysis/r169_continuous_recruit_evidence.md`、`r169_continuous_recruit_live_log.txt`（19 行）、`r169_continuous_recruit_live_logcat.txt`（11 行）、`r169_dump_mem.py`、图 768–781；清单 D10/E4/§CS Round 169、README §140、update-record §165。
- **下一批**：**D10 复刻池 5 连/10 连抽查（6 池）** → D16 仅入口明确且一轮可闭环时做（碎片来源/3655 拓印）→ D15 判定源（如需运行时打点再续）。

## 141. Round 170（2026-12-29）：D16 装备碎片分解实机闭环——背包「装备碎片」→ 分解弹窗 → 3618 → 3619（熔火石/乌金陨铁）+552（207→210 项测试）

- **目标**：D16 装备碎片分解（`3618 DecomposeArms_C2S {1: coreItem ItemArray}` → `3619 {1: itemRet ItemArray}`）此前仅协议/schema（R151），未定位入口与对象、未实现。
- **对象与入口定位**：
  - 装备碎片 = ItemConfData **type=196 (`IT_HeroArmsCore`)** 的普通道具（`p.items`），itemId **211000–211972**（61 项；f5=装备 confId 200xxx；名称“<装备名>碎片”；q3 稀有/q4 史诗/q5 传说；描述“重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”）。
  - 背包 `Menu_Package` 左侧页签含 **「装备碎片 n/1000」**（r2643/r2644）；有碎片时右下出现 **「分解」**（r2645）→ `PopupBox_EquipageRefineResolve`（装备碎片分解，r2646）：品质筛选（全部/命定/专属/传说/史诗/稀有）、装备碎片背包、待分解、获得材料（熔火石/乌金陨铁）、全部放入/全部取消/分解。
- **规则（TextClient `Equip_CoreItem_DecomposeRule`）**：稀有(q3)→**1 熔火石**；史诗(q4)→**2 熔火石**；传说/专属传说(q5)→**20 熔火石 + 20 乌金陨铁**（熔火石 25034、乌金陨铁 25035）。
- **服务端改动**：
  - `server/equip_arms.py`：新增 `FRAGMENT_QUALITY`（61 项 itemId→品质）、`FRAGMENT_DECOMPOSE_REWARD`、`decompose_arms()`（解析 `{1: coreItem ItemArray}` → 校验 NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM → 扣碎片、入包材料 → 3619 body `{1: itemRet ItemArray}`；校验通过后才扣减）。
  - `server/game_logic.py`：新增 3618 分支 → 失败 3619 errorCode=1；成功 `store.save` + `Reply(3619)` + `RootAttrNtf(552)`；日志 `DecomposeArms ok consume={…} ret={…}`。
- **实机（19:43–19:56，图 782–796）**：
  - 注入测试碎片 `211000×3`（竹节弓碎片 q3）、`211004×2`（洞幽羽扇碎片 q4）、`211050×2`（百里剑碎片 q5）→ 背包「装备碎片 7/1000」显示金/紫/蓝三卡（r2645）。
  - 首次点分解（未实现时）实抓 **`3618 seq=28 body=10 0a080a06100308b8f00c`** = `{1: coreItem ItemArray{items:[{itemId:211000,itemNum:3}]}}`（服务端当时回 generic-empty 3619）。
  - 实现后：稀有筛选→全部放入 待分解竹节弓×3、预计 **熔火石 3/乌金陨铁 0**（r2647）→ 19:48:26 分解 → `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552；HUD 熔火石 **3**（r2650）；关开背包装备碎片 **4/1000**（r2651）。
  - 筛选「全部装备碎片」（r2653）→全部放入：百里剑×2+洞幽羽扇×2 待分解、预计 **44 / 40**（r2655）→ 19:52:12 分解 → 实抓 **`3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c`** → `DecomposeArms ok consume={211050:2, 211004:2} ret={25034:44, 25035:40}` → 3619(39B)+552；HUD **熔火石 47 / 乌金陨铁 40**（r2656）；背包装备碎片 **0/1000**（r2657）；稀有筛选为空显示 `DecomposeTips`“装备碎片不足以分解，锻造获得更多装备碎片”+「前往锻造」（r2652）。
  - 存档：碎片键全部移除，`25034=47`、`25035=40`（注入 7 碎片 → 累计 47 熔火石 + 40 乌金陨铁）。
  - **重登保持**：重启重连（19:53:31 Login）→ 背包「全部」可见 **熔火石 ×47、乌金陨铁 ×40**（r2660）。
- **单测**：新增 `Round170DecomposeArmsTests` 3 项（实抓 3618 body 解析+3 稀有→3 熔火石+落盘 JSON；三品质全量→47/40；错误请求 ITEM_NOT_ENOUGH/NOT_FRAGMENT/EMPTY_CORE_ITEM 拒绝且不改存档）→ **207→210 OK**。
- **边界 ⚠️**：① 碎片为**存档注入**（真实 itemId）；碎片来源链“重复获取装备→转化为碎片（`EquipTransformDone`）/锻造获得更多装备碎片”及 `heroArmsInfo.coreTotalCnt`、满仓 1000 提示/「前往分解」跳转未实现/未实机（当前锻造仍每次生成新 uniqueId 实例）；② 3618 不校验锁定（本服无锁定模型）；命定/专属碎片按品质同表（`_Fate` 档未单独实机）；`itemRet` 未附 time（与 R161 reset 口径一致，客户端正常）；③ 弹窗左侧列表同会话不即时刷新（关开正确；HUD/背包即时）；④ 未实机 全部取消/逐项点选/满仓/说明弹窗。
- **干净态**：备份 `_save_before_r170.json`；恢复后默认重启（19:56:28 Login）→ 主城（r2661）；核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal 同 R168 / totalRecruitCnt=42 / hero_arms=[] / 无 talents；无 211000/211004/211050/25034/25035**；服务端运行中（默认模式）。
- **证据/文档**：`analysis/r170_decompose_arms_evidence.md`、`r170_decompose_arms_live_log.txt`（16 行）、`r170_scan_coreitem_scripts.py`、图 782–796；清单 D16/§CS Round 170、README §141、update-record §166。
- **下一批**：**D10 复刻池 5 连/10 连抽查（6 池）** → D16 仅入口明确且一轮可闭环时做（碎片来源/3655 拓印）→ D15 判定源（如需运行时打点）。

## 142. Round 171（2026-12-29）：D10 复刻池 5 连实机抽查（6 池）——高级招募 928 → 492 recruitType=2 → 5 抽（210→212 项测试）+ R169 口径修正

- **R169 口径修正（监督验收）**：连续招募统一口径为“**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️**”，**不称闭环**；D10 行、README §140、update-record §165、§CS Round 169、E4、HEADER、`r169_continuous_recruit_evidence.md` 均已修正（脚本 `analysis/r171_fix_r169_wording.py`，提交 `1fb8677`）。
- **目标**：监督要求下一批优先 D10 复刻池 5 连/10 连抽查（6 池）。本轮在**默认 51 池展示**下逐一实机 6 个复刻池的 5 连（高级招募 928 帝国币）。
- **实机（20:13–20:24，图 798–805；无 env、默认展示）**：
  | 池 | 时间 | 实抓 492（CSHeader） | 服务端 RecruitHero | 结果/增量 |
  | --- | --- | --- | --- | --- |
  | 513 照夜明玉 | 20:13:32 | `seq=198 body=17 4800180438005000400110020881042000` | `pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50` | 新英雄 42；技能卡 4 |
  | 413 机算无遗 | 20:14:29 | `seq=214 …089d032000` | `pool=413 x5 spentSilver=928 newHeroes=[38] skillPoint+50` | 新英雄 38 |
  | 411 争锋集结1 | 20:16:27 | `seq=240 …089b032000` | `pool=411 x5 spentSilver=928 newHeroes=[36] skillPoint+50` | 新英雄 36 |
  | 511 争锋集结2 | 20:17:24 | `seq=254 …08ff032000` | `pool=511 x5 spentSilver=928 newHeroes=[41] skillPoint+50` | 新英雄 41 |
  | 412 四海月明 | 20:19:31 | `seq=282 …089c032000` | `pool=412 x5 spentSilver=928 newHeroes=[37] skillPoint+50` | 新英雄 37；结果 5 卡：战争祝福/正义裁决/铁壁/吕布/攻城训练（r2683） |
  | 512 决胜千里 | 20:21:28 | `seq=311 …0880042000` | `pool=512 x5 spentSilver=928 newHeroes=[44] skillPoint+50` | 新英雄 44 左慈（r2686 展示） |
  - 492 结构：`{1:poolId, 2:recruitType=2 (HRT_Five), 3:poolType=4, 8:payMode=1…}`；确认弹窗「是否消耗 928帝国币 开始招募?」（r2666）；看板仅 普通招募 198 / 高级招募 928 / 快速招募开关（r2684）。
  - 存档（对比 `_save_before_r171.json`）：`coins15` 1000013746→**1000008178**（−5568=6×928）；`skill_points` 1350→**1650**（+300）；`heroes` 15→**21**（36/37/38/41/42/44）；`items` 22→**39**（16 技能卡 + 信物 19007）；`poolTotal` 六池**各=5**；`totalRecruitCnt` 42→**72**；`extroByPool[pid]` 各 `{gainedOrange:1,totalRecruitCnt:5,…}`。
  - **重登保持**：重启重连（20:23:10）→ 恢复新英雄左慈展示（r2686）→ 列表仍选「决胜千里」、HUD 帝国币 **1000008178**、保底文案刷新为“再普通招募 5 次必赠史诗或传奇 / 25 次必赠传奇”（r2687）；存档 poolTotal 各 5、total 72、sp 1650、heroes 21、items 39 保持。
- **10 连 ⚠️ 不可达**：`Menu_HeroLotteryMain_UGUI`/`HeroLotteryUtil` 仅 `HRT_Single/HRT_Five/HRT_Continue`（无 `HRT_Ten`）；`HeroMainRecruit_TenMore` 文案=「高级招募」；看板无 10 连按钮 → 本轮实机仅 5 连（recruitType=2），10 连无客户端入口（服务端 recruitType=3 仅既有单测，不冒充实机）。
- **单测**：新增 `Round171ReplicaPoolsFivePullTests` 2 项（实抓 492 body→`[493,552]`/5 抽/无 field6/金币−928/技能点+50/poolTotal=5/落盘 JSON；6 池逐一 5 连合计 −5568/+300/+30）→ **210→212 OK**。
- **干净态**：恢复 `_save_before_r171.json` → 默认重启（20:24:28 重连）→ 主城（r2688）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents。
- **证据/文档**：`analysis/r171_replica_pools_five_pull_evidence.md`、`r171_replica_pools_five_pull_live_log.txt`（20 行）、`r171_fix_r169_wording.py`、图 798–805；清单 D10/§CS Round 171、README §142、update-record §167。
- **下一批**：**D16** 仅入口明确且一轮可闭环时做（装备碎片来源/3655 拓印）→ **D15** 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。

## 143. Round 172（2026-12-29）：D16 装备碎片来源闭环——锻造重复装备→转化为碎片→背包分解（3618）→熔火石/乌金陨铁 180/180（212→214 项测试）

- **目标**：R170 分解实机时碎片为注入；官方描述“重复获取装备<X>时，将转化为<X>碎片”。本轮实现并实机验证 **锻造重复→碎片**，并与 R170 分解串成完整链路（无碎片注入）。
- **服务端改动**：
  - `server/equip_forge.py`：新增 `ARM_TO_FRAGMENT`（61 项：HeroArmsConf 200000–200087 → ItemConfData type=196 碎片 211000–211972，f5=装备 confId）；`forge()` 维护 `owned_confs`（现有 `hero_arms` + 本批前面新获得），重复 cid **不再新增实例**、改为 `add_item(frag_id, 1)` 并累计 `fragments`；返回新增 `fragments/fragment_confs/fragment_names`；`new_arm` 可为 None；`arm_names` 仅新装备。
  - `server/game_logic.py`：锻造日志/493 note 追加 `fragments=…`；空 arms 容错。
- **实机（20:30–20:38，图 806–815；材料注入测试前置）**：
  - 注入 `25031=200、25032=200`（秘银/白云母）→ 铁匠铺→装备锻造（r2690）→ 展开「锻造工艺」勾选 快速锻造+锻造五次 → 快速填充 50/50（r2693）→ 连续 3 批「锻造五次」：
    | 批次 | 时间 | 492（CSHeader） | EquipForge 结果 |
    | --- | --- | --- | --- |
    | 1 | 20:32:04 | `seq=45 body=33 6801100208914e580062100a06101908c8c3010a06101908c7c301380018144004` | `x5 spent={25032:25,25031:25} arms=[1:200050,2:200056,3:200053] fragments={211050:1,211053:1}` |
    | 2 | 20:32:47 | `seq=57` 同 body | `arms=[4:200051,5:200055,6:200052] fragments={211053:1,211050:1}` |
    | 3 | 20:33:00 | `seq=64` 同 body | **`arms=[] fragments={211050:2,211055:1,211052:2}`**（5 次全为重复） |
  - 累计：6 件装备（200050/200056/200053/200051/200055/200052，无重复实例）+ 9 个碎片（百里剑×4、六韬讲义×2、凌天凤冠×2、徐氏残虹×1，均 q5 传说）；材料 200→125/125。
  - 背包→装备碎片（r2701）：**9/1000** 显示 4 类碎片；详情“百里剑碎片，重复获取装备百里剑时，将转化为百里剑碎片，可用于装备精炼”。
  - 分解（R170 链路）：弹窗默认稀有筛选空 → 切「全部装备碎片」→ 全部放入（r2703：待分解 9、预计 **熔火石 180 / 乌金陨铁 180**）→ 分解：**`3618 seq=105 body=34 0a200a06100208ecf00c0a06100208edf00c0a06100108eff00c0a06100408eaf00c`**（211050×4/211053×2/211055×1/211052×2）→ **`DecomposeArms ok consume={211052:2,211053:2,211055:1,211050:4} ret={25034:180,25035:180}`** → 3619(41B)+552；HUD **180/180**（r2704）。
  - 存档：`25031=125、25032=125`、`hero_arms=6`、碎片键清空、`25034=180、25035=180`；**重登保持**：重启重连（20:37:17）→ 装备碎片 0/1000（r2706）→ 背包「全部」（r2707）仍见 白云母125/熔火石180/乌金陨铁180/秘银125。
- **单测**：新增 `Round172ForgeDuplicateFragmentsTests` 2 项（确定性 rng 两批直接 forge：新装备 [200056]/碎片 {211050:2,211051:1,211052:1}/6 件唯一 confId/材料 200→150；handler 两批 + patch random.choice：第二批 5 重复→arms 仍 5/碎片 5 个/{211050:2,211051:1,211052:1,211055:1}/落盘 JSON）。同步更新 R150 两项（x5 与 rt=3 改为 `新装备数+碎片数==次数`、无重复 confId、190 条数=新装备数、进度=次数）→ **212→214 OK**。
- **边界 ⚠️**：① 锻造材料为注入（25031/25032 各 200）；正常获取途径未实机；② 客户端锻造结果卡片区仍空白（R150 遗留），未看到 `EquipTransformDone`“已转为装备碎片/已转化”文案实机显示——转化效果以背包碎片计数/服务端日志 `fragments`/分解/存档与重登为准；③ 仅实机常驻池 10001（6 件 q4 装备），10002/限时池未实机；自动分解蓝色精粹仍不触发（无蓝装）；④ `heroArmsInfo.coreTotalCnt` 仍留空、满仓 1000 提示/前往分解未实机；⑤ 精炼消耗碎片（Refining）与 3655 拓印未做。
- **干净态**：恢复 `_save_before_r172.json` → 默认重启（20:38:17 重连）→ 主城（r2708）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同 R168/total=42/hero_arms=[]/无 talents；无 25031/25032/25034/25035/211xxx。
- **证据/文档**：`analysis/r172_forge_duplicate_fragments_evidence.md`、`r172_forge_duplicate_fragments_live_log.txt`（15 行）、图 806–815；清单 D16/§CS Round 172、README §143、update-record §168。
- **下一批**：D16 精炼消耗碎片 或 3655 拓印（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。

## 144. Round 173（2026-12-29）：D16 装备精炼 Refining 实机——3674 → 3675+552，同名/同品阶碎片消耗、节点链推进、重置返还（214→218 项测试）

- **目标**：R172 已闭环“装备碎片来源（重复锻造→碎片）”；本轮做碎片的主要用途——**装备精炼**（装备详情「精炼」→节点→`PopupBox_EquipageRefineWeapon` 选碎片→3674）。修复前服务端未处理 3674（回 generic-empty 3675），客户端仍本地播“精炼成功”但无任何扣减/进度（r2714 对照）；R173 实现真实服务端效果并实机验收。
- **协议/配置**：`Refining_C2S_Msg(3674) {1: armsId, 2: repeated ItemInfo coreItem{1:itemId,2:num}}` → `Refining_S2C_Msg(3675)` 空 ack + 552；实抓 `08011206100108eaf00c` = `{1:armsId=1(百里剑), 2:[{211050:1}]}`、`08011206100108ecf00c1206100108edf00c` = `{1:1, 2:[{211052:1},{211053:1}]}`。`ArmsRefiningConfig.pbin` 59 把武器、每把线性链（百里剑 15 节点：101 寻常一→102 寻常二→201 初锻→301 初锻一→302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵）；`costType` 1=同名（`EquipRefine_NeedSelfCoreItem`；材料=本武器碎片 HeroArmsConf f22）、2=同品阶（`EquipRefine_NeedSameLevelCoreItem_Rank_0X`；按武器品质 **f2**：1 稀有/2 史诗/3 传说/4 专属传说/5 命定 → 池 `REFINING_SAME_LEVEL_POOL` {1}/{2}/{3}/{3,4}/空（`NFUE_HeroArmsQualityChange` 未解锁自建 ⚠️））；`costNum` 数量；`prev` 前置。
- **服务端改动**：
  - `server/equip_arms.py`：新增 `load_refining_config()`、`REFINING_SAME_LEVEL_POOL`、`_fragment_arm_quality()`、`refining(p, fields)`：校验 arm/配置/未满链（`prev==curNodeId` 且未解锁）/材料非空/碎片合法/costType1 仅本武器碎片/costType2 在品质池/库存/总数==costNum；先全量校验后扣减；写 `refiningInfo{curNodeId, unlockedNodeId 追加, usingCoreInfo 追加{nodeId, coreItemInfo}, isFullRefining=最后节点}`；返回 body 空。错误码：ARM_NOT_FOUND / NO_REFINING_CONFIG / REFINING_FULL / EMPTY_CORE_ITEM / BAD_CORE_ITEM / NOT_FRAGMENT / CORE_ITEM_NOT_SELF / CORE_ITEM_QUALITY / ITEM_NOT_ENOUGH / CORE_ITEM_COUNT_MISMATCH。`reset_arm` 返还 `p.items` 键改 `str(iid)`（原 int 键与 player_data/decompose 不一致）。
  - `server/arms_refining.json`：`analysis/r173_build_refining_config.py` 由官方 `ArmsRefiningConfig.pbin`+`HeroArmsConf.pbin` 生成（59 武器、quality=f2、refineGroup=f22、节点 11 字段）。
  - `server/game_logic.py`：`if t == 3674:` → 失败仅 3675 errorCode=1 不改档；成功 `store.save` → 日志 `Refining ok armsId=…(名称) confId=… node=…(名称) costType=… costNum=… consume=… left=… curNode=… full=…` → `[3675 空, 552 RootAttrNtf]`。
- **实机（20:57–21:32，图 816–835；测试前置注入 6 件装备 + 6 类碎片各 10，共 60）**：
  | # | 时间 | 实抓 3674（CSHeader） | 服务端 Refining ok | 结果 |
  | --- | --- | --- | --- | --- |
  | 1 | 21:17:29 | `seq=32 body=10 08011206100108eaf00c`（百里剑碎片 211050×1） | `node=101(寻常一) costType=2 costNum=1 consume={211050:1} left={211050:9} curNode=101` | cur 101；211050 10→9；`3675(21B)+552(11460B)` |
  | 2 | 21:19:54 | `seq=61 body=10 08011206100108ebf00c`（太阿剑碎片 211051×1） | `node=102(寻常二) costType=2 costNum=1 consume={211051:1} left={211051:9} curNode=102` | 同品阶任意；unlocked [101,102]；211051 10→9 |
  | 3 | 21:22:22 | `seq=37 body=10 08011206100108eaf00c`（百里剑碎片×1） | `node=201(初锻) costType=1 costNum=1 consume={211050:1} left={211050:8} curNode=201` | 同名；211050 9→8 |
  | 4 | 21:23:21 | `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（凌天凤冠 211052×1 + 六韬讲义 211053×1） | `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left={211052:9,211053:9} curNode=301` | 同品阶混搭 2/2；unlocked 4 节点；usingCoreInfo 末项两项；211052/211053 10→9 |
  - 存档 `arm1.refiningInfo = {curNodeId, unlockedNodeId:[…], usingCoreInfo:[{nodeId,coreItemInfo:[{itemId,num}]}…], isFullRefining:false}`；碎片合计 60→55；每次 552 均带 `heroArmsInfo(190)` 的 `refiningInfo(7)`。
  - 客户端：首次成功界面“精炼成功 寻常一 英雄全属性 +1”（r2721），图谱 HUD 碎片 59/1（r2722）；重开详情显示 **“寻常二”**（r2745）；图谱刷新后已完成节点点亮、**初锻**解锁（前置“寻常二”、需求“消耗同名装备碎片 9/1”，r2746）；初锻弹窗装备碎片背包**仅显示百里剑碎片**（r2747）→ 初锻成功界面显示专属效果文案（r2749）；初锻一需求“消耗传说、专属或命定装备碎片 57/2”（r2750），弹窗可混搭 凌天凤冠×1+六韬讲义×1（2/2，r2752）→ 成功“初锻一”（r2753）。
  - 注：第 2 次精炼时客户端图谱仍选“寻常一”图标，本地成功界面也沿用其文案（+1），但 3674 不含节点号，服务端按 `curNodeId` 实际推进到 102；重开详情/图谱刷新/后续成功界面均正确（客户端本地成功文案随选中节点 ⚠️ 不影响服务端）。
- **重置联动实机 ✅（返还服务器生效；attrGroup 测试前置 ⚠️）**：详情→重置图标→`PopupBox_EquipageResetRight` 培养消耗自动列出 **六韬讲义×1、凌天凤冠×1、太阿剑×1、百里剑×2**（r2754，来自 `usingCoreInfo`）；点「重置」→ 确认弹窗（r2756）→「确认重置」→ **`3659 seq=28 body=0801`** → `ResetArms ok itemRet={} itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → `3660(55B)+552`；存档 arm1 仅剩基础字段、碎片恢复 10/10/10/10/10/10；重置成功界面 r2757（底部“初锻一”）；重置后装备列表百里剑「寻常」（r2758），重连（21:26:28）后仍「寻常」（r2759）。
  - 既有客户端问题：无 `attrGroup(6)` 时点「重置」在 `PopupBox_EquipageResetRight.lua:188` 报 `attrGroup` nil（R161 已记）；本轮真实精炼 arm 无雕纹同样触发。为验证 3659，测试前置注入 `attrGroup=[{1,1},{2,2}]`（同 R161）；另尝试 552 发 `attrGroup_is_cleared(4006)=true` 实机仍 nil（21:31 复验一次 101 精炼成功），已回退、未伪造雕纹条目。`PopupBox_EquipageResetSucc.lua:161 config nil` 仍存在（重置成功界面可见、返还明细项不显示，R161 遗留）。
- **单测**：新增 `Round173RefiningTests` 4 项：① 实抓 body `08011206100108eaf00c` 原样 → 101 成功/3675+552/`refiningInfo(7)` 解码/落盘；② 连续 101→102→201→301 规则、混搭、拒绝（同名/数量/品质/库存）与落盘；③ 错误路径 + 全 15 节点至神兵 `isFullRefining=True` + `REFINING_FULL` + 3659 返还 {211050:15,211051:10,211052:10,211053:10}；④ 品质池 `test_refine_same_level_pool_by_arm_quality_round173`（q4 收 q3 武碎片 211016、拒 q5 命定 211054；q1 收 211000 拒 211004；q5 命定全拒）。同步修 `Round149EquipForgeTests.test_forge_second_arm_and_ratios` 固定随机（R172 重复→碎片后偶发）、R161 返还断言 str 键 → **214→218 OK**。
- **边界 ⚠️**：① 装备/碎片与重置前 attrGroup 为测试前置注入；本轮未同会话串联“锻造→精炼”全程；② 精炼属性 `attrId`（2999015/2000501…）战斗数值表 AOEPBIN 未还原：服务端只记录 `refiningInfo`（客户端按配置文案显示“英雄全属性 +1”/专属效果），**未计入英雄/部队战斗属性**；③ 品质池按 f2 实现，实机仅 q4 百里剑；q1/q2/q3 与 q5 命定空池、3–5 个多材料组合仅单测；`NFUE_HeroArmsQualityChange` 解锁自建为未解锁；④ 实机 4/15 节点，302–1001 与 `isFullRefining` 仅单测；⑤ 重置成功弹窗返还明细 `config nil` 遗留、冷却/次数/符文石返还未实现；⑥ 3655 拓印、3607 ForgeArms、3649–3654 Curve（雕纹）、符文石、雕纹未做。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:32:15 重连）→ 主城（r2760/r2765）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035。
- **证据/文档**：`analysis/r173_refining_evidence.md`、`r173_refining_live_log.txt`（31 行）、`r173_build_refining_config.py`、图 816–835；清单 D16/§CS Round 173、README §144、update-record §169。
- **下一批**：D16 3655 拓印 或 3607 ForgeArms（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。

## 145. Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机——3655 → 3656+552，同品质 100% 迁移、自动重置、目标继续精炼、重置返还源+目标碎片（218→220 项测试）

- **目标**：装备详情左下「拓印」→ `PopupBox_EquipageChange`，把源装备全部养成进度 100% 拓印给同品质目标装备（`EquipShift`/`InheritArm`）；本轮实现并实机验收真实服务端效果（修复前 generic-empty 3656 下客户端仍播“拓印成功”但无任何变化 r2770）。
- **协议/配置**：`InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore ItemInfo 可选}` → `InheritArm_S2C` 空 ack（3656）+ 552；实抓 `body=4 08011006`（src=1 百里剑→target=6 丈八蛇矛辟岳）、`body=4 08011003`（src=1→target=3 凌天凤冠），**客户端不传 itemCore**。`HeroArmsConf` f7=`inheritCost`（客户端按**目标** conf 读取；实机弹窗“消耗材料 熔火石 1200 乌金陨铁 240”）：q1→熔火石300、q2→600、q3–q5→熔火石1200+乌金陨铁240；同品质=HeroArmsConf f2 相等（1 稀有/2 史诗/3 传说/4 专属传说/5 命定）；HeroArmsMiscConf f62–f65：源需已培养、未穿戴或穿戴英雄在城非驻防、目标已培养则拓印前自动重置并进入冷却、拓印后进入 12h 冷却（每赛季前 2 次无冷却，f5=43200、f66/f67=2）。
- **服务端改动**：
  - `server/arms_inherit.json`：`analysis/r174_build_inherit_config.py` 由 HeroArmsConf.pbin 生成（61 武器：confId/name/quality(f2)/refineGroup(f22)/inheritCost(f7)）。
  - `server/equip_arms.py`：新增 `load_inherit_config()`、`_arm_growth_keys()`、`inherit_arm(p, fields)`：校验 ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH；先全量校验后扣减；目标已培养先 `reset_arm()` 自动重置并返还；扣目标 conf `inheritCost`；源 `refiningInfo/curveInfo/attrGroup/stoneInfo` 深拷贝到目标并清空源；容忍 `itemCore(3)`。
  - `server/game_logic.py`：`if t == 3655:` → 失败仅 3656 errorCode=1 不改档；成功 `store.save` → 日志 `InheritArm ok src=…(名称) target=…(名称) cost=… copied=… autoReset=… itemCore=…` → `[3656 空, 552 RootAttrNtf]`。
- **实机（21:37–21:49，图 836–852；测试前置注入 6 装备+6 类碎片各 10、材料 25034=1300/25035=300、重置前 attrGroup）**：
  - 弹窗（r2767/2774）：当前装备=百里剑（预览后寻常）、目标装备=同品质列表（默认丈八蛇矛辟岳，预览寻常一）；消耗材料 0/0 时红 1200/240（r2767）；材料注入后 HUD 1300/300、消耗变绿（r2774）；点「拓印」→ 确认弹窗（r2768，“100% 拓印…目标已培养将自动重置…本次拓印无冷却时间”）。
  - **修复前**：21:39:27 `3655 seq=39 body=4 08011006` → generic-empty 3656 → 客户端“拓印成功”（r2770）但无效果。
  - **真实拓印**：21:42:30 `3655 seq=37 body=4 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034: 1200, 25035: 240} copied=['refiningInfo'] autoReset={} itemCore=None` → 3656(21B) note=inherit-arms s1-t6 + 552；存档 arm1 refiningInfo 清空、arm6 `{curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:211050,num:1}]}], isFullRefining:false}`；25034 1300→100、25035 300→60；碎片未变。源详情“寻常”（r2778）；目标详情“寻常一”（r2782；成功面板 r2776 阶段文案缓存滞后显示“寻常”，重开正确）。
  - **目标继续用自己的碎片精炼**：目标详情→精炼→弹窗“寻常二 英雄全属性增加2 / 消耗传说、专属或命定装备碎片 0/1”（r2784）→ 选丈八蛇矛碎片 211056×1（1/1，r2785）→ 21:45:00 `3674 seq=68 body=10 08061206100108f0f00c` → `Refining ok armsId=6(丈八蛇矛辟岳) confId=200056 node=102(寻常二) costType=2 costNum=1 consume={211056:1} left={211056:9} curNode=102` → 3675+552 → 成功“寻常二 +2”（r2786）；usingCoreInfo=[{101:211050×1},{102:211056×1}]。
  - **目标重置返还**：重置页培养消耗自动列出 **丈八蛇矛辟岳×1 + 百里剑×1**（r2787，HUD 100/60）→ 确认（r2788）→ 21:46:24 `3659 seq=28 body=2 0806` → `ResetArms ok armsId=6 confId=200056 itemRet={} itemRetRefining={211050:1, 211056:1}` → 3660(39B)+552；碎片 211050→11、211056→10、材料保持 100/60；重置成功 r2789（底部“寻常二”）。
  - **目标已培养→自动重置**：注入 arm3 凌天凤冠（200052）已精炼寻常一（211052×1）+材料 1300/300 → 21:48:42 `3655 seq=37 body=4 08011003` → `InheritArm ok src=1(百里剑) target=3(凌天凤冠) cost=… copied=['refiningInfo'] autoReset={'itemRet':{}, 'itemRetRefining':{211052:1}, 'cleared':['refiningInfo']} itemCore=None` → 3656 note=inherit-arms s1-t3 + 552；arm1 清空、arm3 得 cur101/usingCoreInfo 211050×1、211052 10→11、材料 1300→100/300→60；成功界面“拓印成功 凌天凤冠 寻常一”（r2794）。
  - **源未培养**：以未培养太阿剑为源打开弹窗 → 提示“该装备没有进行任何培养，无法进行拓印”、拓印按钮置灰（r2790，未发请求）。
- **单测**：新增 `Round174InheritArmTests` 2 项：① 实抓 body `08011006` 原样→3656+552、源清空/目标获得 refiningInfo/材料扣 1200+240/552 refiningInfo(7) 解码/落盘、目标用 211056 继续精炼 102、3659 重置返还 {211050:1,211056:1}；② 目标已培养自动重置返还 211052、品质不匹配（q4→q1/q3/q5）、源未培养、同 arm、未知装备/目标、材料不足（1199）均拒绝且不改档 → **218→220 OK**。
- **边界 ⚠️**：① 装备/碎片/既有精炼进度/拓印材料 25034/25035 与重置前 attrGroup 为测试前置注入（R173 精炼、R170/R172 分解已实机可达，但未同会话串联）；② 拓印 12h 冷却、每赛季前 2 次无冷却、`seasonInheritCount` 未持久化/未校验（自建不校验冷却，实机走“本次拓印无冷却时间”分支）；③ 雕纹“等比转化”与符文石“卸下并镶嵌到目标”未实现（`curveInfo/attrGroup/stoneInfo` 原样深拷贝；实机仅精炼）；④ 目标自动重置未使“重置功能进入冷却”（重置冷却/次数未实现）；⑤ 源穿戴英雄驻军/战斗限制为自建近似（穿戴英雄存在且不在 pending 打野行军中放行；实机源均未穿戴）；⑥ 实机仅 q4 目标（1200+240）；q1/q2 成本与 q5→q5 成功未实机；⑦ 3607 ForgeArms、3649–3654 Curve、符文石、图鉴/说明未做；ResetSucc.lua:161 config nil 返还明细 ⚠️ 与 ResetRight 无 attrGroup nil 为 R161 遗留。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:49:12 重连）→ 主城 r2795；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035。
- **证据/文档**：`analysis/r174_inherit_arm_evidence.md`、`r174_inherit_arm_live_log.txt`（19 行）、`r174_build_inherit_config.py`、图 836–852；清单 D16/§CS Round 174、README §145、update-record §170。
- **下一批**：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。

## 146. Round 175（2026-12-29）：H7 排行榜实机——主城「排行榜」→ Menu_Rank；506 LordRankDetail → 507 + 936 简报；个人势力值榜自身上榜（220→222 项测试）

- **目标**：主城展开菜单「排行榜」入口可见但此前无服务端数据（“我的势力值 0 / 未上榜 / 暂无数据”）。本轮实现 `LordRankDetail 506→507` 与 `LordRankOverview 504→505`，并实机验收个人势力值榜真实渲染。
- **协议/配置**：`LordRankDetail_C2S {1: rankId enum RankIdEnum, 2: province int32, 3: extraQueryInfo QueryRankExtraInfo, 4: seasonFaction}` → `LordRankDetail_S2C {1: rankId, 2: selfRankInfo DetailRankInfo, 3: repeated rankInfoArray DetailRankInfo, 4: selfProvinceRank}`；`DetailRankInfo {1: rankValue int64, 2: rankNo int32, 3: profileType(PIT_PERSONAL=2/PIT_ALLIANCE=3), 4: uid int64, 6: allianceId, 7: extraInfo, 8: modifyTime}`；`LordRankOverview_C2S`（空）→ `LordRankOverview_S2C {1: repeated PersonalSimpleRankInfo{1:rankId,2:rankNo}}`；`RankRuleData.pbin` 110 行、RankIdEnum 已解码。实机页签 rankId：个人-势力值=52、个人-战功=57、个人-首占=59（`extraQueryInfo.queryOccupyResource.resourceLv` 5/6/8/9 级）、联盟-势力值=11、联盟-战功=58、联盟-战力=5。
- **服务端改动**：`server/game_logic.py` 新增 504 分支（505：rankIds [1,52,54] 各 rankNo=1）与 506 分支（507）：`SUPPORTED={1:"lord-power", 52:"territory-power", 54:"building-power"}`；仅这些 rankId 返回 selfRankInfo + rankInfoArray[自身] + selfProvinceRank=1，`rankValue = p.power + lord_skill_power_bonus(p)`（实机 848915）、`rankNo=1`、`profileType=2`、`uid=self`、`modifyTime=now`；其余 rankId（联盟 5/7/9/11/58…、个人战功 57、首占 59 等）仅回 `{1: rankId}` 空榜；日志 `LordRankDetail rankId=… -> self …/empty`。936→937 玩家简报沿用既有 `player_data.build_subscribe_entity_reply`（仅本角色 uid 有简报）。
- **实机（22:00–22:10，图 853–862；排行榜在干净存档下验证，装备/材料注入仅用于 D16 勘查）**：
  - **修复前**：22:00:48 `506 seq=53 body=4 08341000` → generic-empty 507 → 我的势力值 0 / 全榜排名 未上榜 / 洲排名 未上榜 / 暂无数据（r2800）。
  - **个人-势力值（52）**：`506 body=4 08341000` → `LordRankDetail rankId=52 province=0 -> self rankNo=1 rankValue=848915 uid=7116277387 entries=1` → `507 (69B)`；客户端紧接 `936 body=11 12000a058b8da7c11a1800`（uids=[自身]）→ `937 (67B)` “本地领主”简报 → 界面：标题“个人势力值排行榜”、我所属洲：九野、我的势力值：848915、全榜排名 1、洲排名 1；榜单行 本地领主/九野/--/--/848915（r2802 初版、r2812 修正版）。
  - **个人-战功（57）**：`08391000` → 空榜 → 我的战功：0、洲排名 未上榜、暂无数据（r2816；“全榜排名 1”为客户端默认显示 ⚠️）。
  - **个人-首占（59）**：`083b10001a040a020805`（5级）、`…0806`、`…0809`（9级）→ 空榜 → 全服/我的占领最高等级 0 级、全榜排名 未上榜、洲排名 未上榜、“尚无人占领该等级资源点”（r2813；修正前曾因自报渲染占位行“01-22 03:35:53/安德里_t/100000/5”r2808/r2811）。
  - **联盟榜**：势力值 11（`080b1000`）、战功 58（`083a1000`）、战力 5（`08051000`）→ 空榜 → “您还未加入联盟，点击前往可快速加入联盟…/暂无数据”（r2817；修正前曾渲染假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”r2804）。
- **单测**：新增 `Round175LeaderboardTests` 2 项：① 实抓 `08341000`→507（rankId=52、selfRankInfo/rankInfoArray 各 1 条 rankValue=totalPower/rankNo=1/profileType=2/uid=self、selfProvinceRank=1）、936→937 “本地领主”简报、504→505 `[(1,1),(52,1),(54,1)]`；② 联盟 11/58/5、战功 57、首占 59（resourceLv=5）→ 507 仅 rankId 空榜 → **220→222 OK**。
- **D16 剩余项本轮仅勘查（未实现 ⚠️）**：雕纹入口可达：装备详情「雕纹」→ `PopupBox_EquipageCarveExchange`（r2797，说明/当前雕纹次数 0/消耗 熔火石 100+乌金陨铁 20/「进入雕纹」）→ **实抓 3649 StartCurve `body=2 0801`** → 3650 generic-empty → `Menu_EquipageCarve` 报 `currentCurve nil`（缺 3650 mapId + 552 curveInfo；地图/节点/属性组/青石刻刀/里程碑为多层系统，未实现）；符文石：点详情槽位 → `Menu_EquipageCameoMess`（r2801，3 槽+镶嵌）可开，3678–3687 未实现；3607 ForgeArms 在已加载脚本中仅通用映射、无 UI 调用方（实机锻造走 492）。
- **边界 ⚠️**：① 单机沙盒无其他真实玩家 → 榜单仅本角色 1 条（自建；未生成 NPC 假榜；全榜/洲排名=1 仅因只有 1 人）；② 仅个人势力值类 rankId 1/52/54 有数据（rankValue=totalPower 自建口径）；个人战功(57)/首占(59)/联盟榜(5/7/9/11/58…) 空榜（战功/领地占领/联盟系统未实现）；官方各榜统计口径、奖励、周榜/总榜切换、洲筛选未还原；③ `504→505` 已实现+单测但实机流程仅见 506/936；④ 空榜战功页“全榜排名 1”为客户端默认；⑤ 收尾恢复 `_save_before_r173.json` 干净存档 → 默认重启（22:10:05 重连）→ 主城 r2819；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035/25036。
- **证据/文档**：`analysis/r175_leaderboard_evidence.md`、`r175_leaderboard_live_log.txt`（76 行）、图 853–862；清单 H7/§CS Round 175、README §146、update-record §171。
- **下一批**：D16 雕纹 Curve（需内存转储取 `Menu_EquipageCarve`/地图脚本 + 552 curveInfo）或符文石 3678–3687 → D15 判定源 → H7 其余榜（依赖对应系统）→ D10 剩余。

## 147. Round 176（2026-12-29）：D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649→552+3650 地图实机渲染；3653→3654 节点激活/青石刻刀（222→224 项测试）

- **目标**：D16 剩余大项「雕纹」——装备详情「雕纹」→ `PopupBox_EquipageCarveExchange` → `Menu_EquipageCarve` 地图/节点/青石刻刀。R175 已实抓 3649 并见 `currentCurve nil`；本轮转储 r176mem 取 carve 脚本，实现 3649/3653 与 552 `curveInfo(4)`，**结果：地图与节点激活协议/效果实机打通，但激活节点属性渲染触发客户端 Lua 异常 → 明确标注部分实机 ⚠️ 未闭环**。
- **协议/配置**：`StartCurve_C2S(3649) {1:armId}` → `StartCurve_S2C(3650) {2:mapId}` + 552；`CurvePoint_C2S(3653) {1:armId, 2:pointId}` → `CurvePoint_S2C(3654) {1:success, 2:curveEnd}` + 552；`ChooseCurveProperty(3651/3652)`、`UnlockMilestoneCurveTimes(3698/3699)` 未实现。552 `curveInfo(4)` proto_CurveInfo：`{1:effects, 2:curveTimes, 3:totalEffect{1:curveIdx,2:attrs[{1:attId,2:attVal}]}, 4:totalCurveCosts, 5:currentCurve{1:mapId,2:pointState[{1:pointId,2:state,3:succAddition,4:effect}],4:effect,5:penNum,7:maxPenNum}, 6:pefectCurveInfo, 7:unlockedTimes}`；**所有 arm 恒发 curveInfo**（无数据给 mapId=0 默认结构；`Menu_EquipageCarve.OnUserAttrNtf:706` 直接读 `carveInfo.currentCurve`）。`server/arms_curve.json` 由 `analysis/r176_build_curve_config.py` 生成：20 地图（1..12,31..34,51,52,98,99）、374 节点（pointId/col/kind 0Start 1Common 2End/pre/attrBits/f6/f7/slot）、20 属性（4 组×5 类 attId 10101…40401 + f7/f8 系数）、20 档位（ArmCurvePointAttrConfData 0.0005/0.0008/0.001/0.001 等）、4 行消耗（q1/g1 熔火石100…；q3/4 熔火石100+乌金陨铁20 起，逐档 200+40…600+120）、4 里程碑。
- **服务端改动**：`server/equip_curve.py` 新增 `start_curve`（校验 arm/进行中 CURVE_IN_PROGRESS/材料不足 ITEM_NOT_ENOUGH 不扣；随机 mapId 1..12；`penNum=random(13,20)`、`maxPenNum=20`；`curveTimes+1`；`totalCurveCosts` 累计；`currentCurve.pointState=[{起点,state:0}]`）与 `curve_point`（校验 map/point/未激活/pre 全激活 POINT_LOCKED/penNum>0 NO_PEN；扣 1 刀；写激活节点 `{pointId,state:1,succAddition:0,effect:[{attId,attVal}]}`；汇总 `currentCurve.effect`/`totalEffect`；curveEnd 判定终点/无后继/无刀）与 `_point_effect`；`player_data.py` 新增 `_curve_effect_bytes`/`_curve_info_bytes` 并在 `_hero_arms_info` 恒发 `curveInfo(4)`；`game_logic.py` 新增 3649（**响应顺序 [552, 3650]**；失败 3650 errorCode=1 不改档）与 3653（失败 3654 `{1:false}` errorCode=1 不改档；成功 3654 `{1:true[,2:true]}`+552）分支与日志。
- **实机（22:12–22:33，图 863–865；装备/材料为测试前置注入）**：
  - 修复前 22:13:53 `3649 seq=33 0801` → generic-empty 3650 → `Menu_EquipageCarve currentCurve nil`。
  - 顺序/结构调试：`[3650,552]` → `Menu_EquipageCarve.lua:261 pointCfg nil`；改 `[552,3650]` 后 `pointState` 缺失 → `Menu_EquipageCarve.lua:652 pointStates nil`；起点入 pointState（state=0）后地图打开。
  - **地图渲染**：StartCurve 实机 map 11（13/20）/4（13/20）/**12（16/20，r2826 无报错完整节点图）**/10（14/20）/7（16/20）/3（15/20）；每次 `cost={25034:100,25035:20}`、`3650 hex …100b/1004/100c/100a/1007/1003`；界面标题“雕纹”、节点图、连线概率（60%/100%）、终点水晶、左下“N/20 青石刻刀”、右下属性预览/说明。
  - **节点激活**：22:27:27 `3653 seq=30 body=6 108ec4060801`（map7, point 107022, pre 107011）→ `CurvePoint ok armsId=1 confId=200050 mapId=7 pointId=107022 pen=15/20 curveEnd=False active=[107011,107022] totalAttrs=[{'attId':40101,'attVal':0.0014}]` → `3654 (23B …0801)`+552；r2830：15/20、已点节点点亮且连线 100%/后继 60%；22:29:36 `3653 seq=36 body=6 10efa4060801`（map3 point 103023）→ `CurvePoint ok pen=13/20`（空 effect 试验）；22:31:04 state=2 试验无报错但不点亮（r2835）→ 回退 state=1。
  - **未闭环 ⚠️**：激活节点后 `Pan_EquipageCarveItem.lua.bytes:78: attempt to index a nil value (field 'attr')`（`SetStates` ← `Menu_EquipageCarve.lua:355 RefreshCarveMap` ← `:417 RefreshUI` ← `:218 InitUIWithParam`）；r176mem 反汇编示 `SetStates` 读 `self.attr.attId`、`GetAttrCfg` 用 `pointCfg.rank` 推 attId；服务端 `pointState.effect`（proto_CurveAttr `{attId,attVal}`）与客户端期望结构未对齐 → 激活节点属性标签不渲染、英雄属性加成未验证。
- **单测**：新增 `Round176CurveTests` 2 项：① 实抓 `3649 0801` → `[552, 3650]`、mapId=11、curveTimes=1、penNum=15/maxPenNum=20、pointState 起点 state=0、totalCurveCosts {25034:100,25035:20}、材料 1300→1200/300→280、552 curveInfo(4) 解码/落盘、进行中 CURVE_IN_PROGRESS、材料不足 ITEM_NOT_ENOUGH；② 3653 point 111021（pre 111011）→ `[3654, 552]`、success、pen 15→14、pointState 两条、激活 effect attId=40201/attVal>0、totalEffect 汇总、552 解码；POINT_LOCKED/POINT_ALREADY_ACTIVE/POINT_NOT_FOUND/NO_PEN/NO_CURVE 拒绝且不改档 → **222→224 OK**。
- **边界 ⚠️**：① **未闭环**：Pan:78、节点属性展示/英雄属性、3651/3652 属性组、3698/3699 里程碑、curveEnd/结束奖励 `PopupBox_EquipageCarveResult`、雕纹次数上限/赛季继承/冷却均未完成；② 自建：地图随机 1..12、赠 13~20 刀/上限 20（虚拟 penNum，未发/扣道具 25036）、必成功（f7 权重/失败概率提升未用）、属性 attId/档位与品质→cost 行映射；③ 装备/材料为注入（R170/R172/R173 可达）；④ 符文石 3678–3687、3607 ForgeArms 未做；⑤ 收尾恢复 `_save_before_r173.json` 干净存档 → 默认重启（22:32:31 重连）→ 主城 r2836；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。
- **证据/文档**：`analysis/r176_curve_evidence.md`、`r176_curve_live_log.txt`（42 行）、`r176_build_curve_config.py`、`r176_dump_mem.py`、`r176mem/`（本地1GB不入库）、图 863–865；清单 D16/§CS Round 176、README §147、update-record §172。
- **下一批**：D16 雕纹收尾（对齐 SetStates 属性结构 → 节点属性/totalEffect/终点奖励/属性组/3698）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。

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

## 150. Round 179（2026-12-29）：D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️】——符文石 3 槽/选择弹窗 + 3678 MountStone（228→231 项测试）

- **目标**：D16 剩余大项「符文石（Cameo）」：装备详情符文石 3 槽、选石、镶嵌/替换/卸下、冷却；协议 3678–3687。**结果：符文石 UI/列表 + 3678 MountStone 镶嵌/替换/卸下 + 12h 冷却全链路实机 ✅；3680–3687（合成/分解/自动分解/锁定）与获取途径、词条联动未做 ⚠️；231 测试通过**。
- **配置（APK 解密 → `analysis/decrypted_pbin` → `server/arms_stone.json`）**：`analysis/r179_build_stone_config.py` 从 `chongfan1218.apk` 解密生成：`ArmsStoneConfData`（10 行：`{1:tid 112001…112031, 2:type 0方/1六角/2圆/3特殊, 3:rank 0蓝/1紫/2橙/3多彩}`——实机 r2884 证实 f2=type/f3=rank）、`ArmsStoneSlotConfData`（slot1 方+特殊[0,3] / slot2 六角+特殊[1,3] / slot3 圆+特殊[2,3]）、`ArmsStoneShowConfData`（40：showId→名称/图标，如 5=辉石·旭）、`StonePropConfData`（284 词条）、`StoneScoreRankConfData`（6 档）、`StoneDecomposeConfData`（rank→1000/2000/5000/10000）、`StoneMiscConfData`（f2=43200=12h）、`ArmsStoneComposeConfData`（7）/`ArmsStoneEntriesComposeConfData`（9）/`ArmsStoneAttributeConfData`（3）等。
- **协议**：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→MountStone_S2C{}`（实抓 `1803100108012000` 镶嵌 opType=0、`1803100108012001` 卸下 opType=1）；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{1:slotIdx,2:stoneId}],4001:cleared}`。
- **服务端改动**：新增 `server/equip_stone.py`（配置读取 `load_stone_config`/`slot_types`/`cooldown_seconds`、`add_stone` 测试辅助、`mount_stone`：卸下 opType=1 按 slotIdx/stoneId 移除并写 `coolDownExpireSec=now+43200`；镶嵌 opType=0 校验 arm/槽有效/石存在/未锁/未镶他处/非冷却/槽类型允许，同槽旧石自动卸下后替换；错误码 ARM_NOT_FOUND/STONE_NOT_FOUND/NO_MOUNT/STONE_LOCKED/STONE_MOUNTED/STONE_TYPE_MISMATCH/SLOT_INVALID/BAD_STONE/STONE_COOLDOWN）；`server/player_data.py`：Player +`stones/stones_next_uid/stone_auto_decompose`，新增 `_stone_info(p)` 在 `build_user_attr` 发 `stoneInfo(191)`（cleared=true 全量快照），`_hero_arms_info` 在 arm 带 `stoneInfo` 时发 field8（cleared=true+mountStones）；`server/game_logic.py` +`t==3678` 分支（失败 `3679 errorCode=1` 不改档；成功 `[3679(空),552]` + `MountStone ok …` 日志）。
- **实机（23:22–23:37，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石：方蓝/六角蓝/方紫(辉石·旭)/方锁）**：
  - 详情左侧「符文石」槽(230,655) → `Menu_EquipageCameoMess`（r2882：左方/上六角/右圆 3 槽、请镶嵌一颗符文石、镶嵌）；点左槽(280,585) → `PopupBox_EqiupageCameoChange`「方形符文石镶嵌」（r2883 未注入时“暂无符文石，清剿秘宝盗贼可获取符文石”）。
  - 下发 `stoneInfo(191)` 后重启：r2884 方形槽列出 3 枚方石（辉石·旭 selected，词条 英雄谋略 0.25；其余两枚方石）。
  - 「镶嵌」→ r2885 绑定确认（符文石镶嵌之后将进入绑定状态…）→ 确定 → r2886 `PopupBox_EquipageCameoHint`（辉石·旭 将被镶嵌在百里剑上…被替换或者卸下的符文石将进入12小时冷却时间…）→ 确定 → 23:33:08 **`3678 seq=29 body=8 1803100108012000`** → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0 replaced=[] mounts=[{'slotIdx':1,'stoneId':3}]` → 3679(21B)+552 → r2887 左槽显示辉石·旭、右侧「基础属性 英雄谋略 0.25」、按钮「替换」；存档 arm1.stoneInfo.mountStones=[{1,3}]、stone3 armsId=1/weared=true。
  - 点已镶嵌槽 r2888 → 「替换」r2889 换石弹窗（左已镶嵌/右请选择/列表 2 枚其余方石/前往合成/卸下/替换）→ 「卸下」r2890 确认（符文石卸下后将进入12小时冷却时间…）→ 确定 → 23:34:10 **`3678 seq=44 body=8 1803100108012001`** → `MountStone ok … opType=1 removed=[3] mounts=[]` → 3679+552 → r2891 3 空槽/「镶嵌」。
  - 冷却：重挂(`3678 seq=26 …2000`)→卸下(`3678 seq=35 …2001`)→ 存档 stone3 `coolDownExpireSec=1798601769`(≈now+43200)；重开方形槽弹窗 r2894：辉石·旭显示「镶嵌冷却」灰态（冷却中再镶嵌服务端拒 `STONE_COOLDOWN`，单测）。
  - 收尾：恢复 `_save_before_r173.json`（期间误触招募/引导使存档短暂变成 52 英雄/197 抽，已重新恢复）→ 默认重启 → 文件核对干净档：15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/stones=[]/无 211xxx、25031/25032/25034/25035、25036。⚠️ 客户端随后自动重启进入新手引导巡游（HeroTrial/MilitaryExercise/ProfessionMain…自动翻页），**本轮未截到干净主城终图**（干净存档已按文件核对）。收尾阶段为排查曾使用 `analysis/r179_dump_mem.py` 转储 `r179mem`（1GB 本地不入库）。
- **单测**（`Round179StoneTests` +3，**228→231 OK**）：配置/slot 类型/conf 映射/show/props/decompose；stoneInfo(191) 字段（id/tid/rank/showId/properties double/locked、未镶嵌不发 armsId/weared、arm 无 field8、干净档仅 cleared）；3678 镶嵌/替换/类型不符/已镶他处/锁定/六角→slot2/卸下/12h 冷却 & STONE_COOLDOWN/错误码/552 与落盘。
- **边界 ⚠️**：① 未实现 `ComposeStone 3680/3681`、`DecomposeStone 3682/3683`、`SetAutoDecomposeStone 3684/3685`、`ChangeStoneLockState 3686/3687`（字段已确认；客户端 `Req_ComposeStone_A2S`/`Req_DecomposeStone_A2S`/`Req_SetAutoDecomposeStone_A2S`/`Req_ChangeStoneLockState_A2S` 已见，`Menu_EquipageCameoSynthesis`/`Menu_Package_Cameo` 未实机）；② 符文石获取途径（清剿秘宝盗贼/活动/合成/分解产出）未做 → 符石为注入；③ 词条数值→英雄/部队属性/战力/评分/拍卖绑定未验证；④ 官方服务端 3678 处理未抓到：opType 0/1、同槽旧石自动卸下、冷却 43200s、错误码均为自建 ⚠️；⑤ 槽位里程碑解锁 `unLockSlotNum` 未验证（本档 3 槽均可点）；⑥ 收尾未截到干净主城终图 ⚠️。
- **证据/文档**：`analysis/r179_stone_evidence.md`、`r179_stone_live_log.txt`、`r179_build_stone_config.py`、`r179_dump_mem.py`、图 887–897；清单 D16/§CS Round 179、README §150、update-record §175。
- **下一批**：D16 符文石收尾（3680–3687 + 获取途径 + 词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。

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

## 152. Round 181（2026-12-30）：D16 符文石收尾 2【批量合成 4 对→4 石 / 快速合成 / 合成界面上锁 实机 ✅；比较器词条限制、去镶嵌 ⚠️】——`PopupBox_EquipageCameoBatch` + `PopupBox_EquipageCameoSucc`（233→234 项测试）

- **目标**：D16 合成界面其余功能实机：批量合成弹窗、快速合成、合成界面上锁、结果页去镶嵌。**结果：批量合成/快速合成/上锁 实机 ✅；去镶嵌仅回铁匠铺 ⚠️；批量比较器要求英雄+兵种词条（客户端限制）⚠️；234 测试通过**。
- **实机（00:33–00:42，r2968–r2985；图 923–936；测试档 10 枚石）**：
  - 批量合成：合成界面「批量合成」(990,144) → `PopupBox_EquipageCameoBatch`（r2974/r2975 列表 4 对：弈石·山+辉石·旭 / 辉石·炽+辉石·旭 / 辉石·曦+辉石·晖 / 六角×2；每对预览 英雄谋略 0.50~2.00、剑士武力攻击 0.50%~2.00%、2词条 0%/1词条 40%/0词条 60%；底部 (4/10)）→ 「合成」→ 确认「将使用8枚符文石合成4枚符文石，是否确认?」r2976 → 确定 → **`3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`**（4 对）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])] stones_left=6` → 552+3681(165B, new=[11,12,13,14]) → `PopupBox_EquipageCameoSucc`「合成成功」4 卡（r2977：弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ 确定 → 关闭后列表刷新 5 枚（r2979）。
  - 快速合成：勾选「快速合成」（m_TogFast，r2981 ✔）→ 选 12+13 → `3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ `ComposeStone ok consumed=[12,13] results=[(15,112011,show7,rank1,[英雄谋略0.25])]` → 结果页 r2982 直接呈现（辉石·晖/蒙尘/英雄谋略 0.25）。
  - 上锁：合成列表选弈石·山（底部 上锁/一键添加/添加）→ 「上锁」→ **`3686 seq=73 body=4 080b1001`**（{1:11,2:true}；字段序不同于背包页 `10010803`）→ `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552；存档 locked=true（r2984/r2985）。
  - 去镶嵌：结果页「去镶嵌」(1343,1000) → 仅关闭合成界面回铁匠铺（r2983），未跳装备列表/未自动镶嵌 ⚠️。
- **客户端比较器限制 ⚠️（r181mem：`PopupBox_EquipageCameoBatch` 44 chunks，`SortMatchTypeFirst` chunk 452–495）**：比较器按每枚石构建 `heroA/heroB/troopA/troopB` 直接索引：缺兵种词条 → `:483 troopA nil`（r2921 前 r2971）；缺英雄词条 → `:481 heroB nil`（r2973/r2978）；列表空「无可合成的符文石」。实验：全部石加兵种词条后仍 `heroB`（第 4 枚原仅兵种）→ 全部石统一「英雄谋略+剑士武力攻击」→ 列表 4 对正常（r2974/r2975）→ 批量成功。我方 R180 自建合成规则按 `ArmsStoneEntriesComposeConfData` 权重可产出 0/1/2 词条（本轮产物 id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量弹窗重渲染再报 `heroB` nil（r2978）；官方「词条类型/数量」语义未完全还原，待对照后决定是否强制结果至少 1 英雄 + 1 兵种。
- **客户端预览/报错**：单合成预览 r2981 品质 ◆0%◆3%◆97%◆0%（与 (1,1) 权重吻合）但「属性名字 9.99~99.99 100%」、词条 10%/10%/10%；批量预览 r2974/r2975 词条 2/1/0 词条=0%/40%/60%（与配置 1000/8000/1000 不符）；`PopupBox_EquipageCameoSucc.lua:132`（ListBox_OnShow `for iterator` table expected got nil）报错但 4 卡正常显示；`RefreshRight` L561 仍偶发。无词条合成产物在列表/卡片显示空白属性行（r2979 第 5 枚、r2977 第 4 卡）。
- **服务端/测试**：本轮无服务端代码改动（R180 `compose_stone` 已支持 repeated pairs/原子校验/`[552,3681]`，实机验证批量路径）；`server/tests/test_protocol.py` +`Round179StoneTests.test_batch_compose_round181`（实抓批量 body=24 解码 4 对、结果 11–14 与 tid/rank/showId/desc、剩余 [6,9,11,12,13,14] 与落盘；快速 `1204100d080c`→[(12,13)]；`3686 080b1001`→3687+552/locked；锁定后批量整体拒 STONE_LOCKED）→ **233→234 OK**；`analysis/r181_dump_mem.py`（pid 53406，基址 `0x44b8c000000`）转储 r181mem。
- **边界 ⚠️**：官方合成语义未完全还原（类型限制/tid-showId/词条并集与 propVal 取大/desc=ComposeResult0 自建；仅 ComposeResult0「蒙尘」）；未做结果属性值按 rank 区间重随（预览 0.50~2.00 / 0.50%~2.00%）；批量弹窗「筛选」/「词条数量优先」/「详情>」/`PopupBox_EquipageCameoPlans` 未实机；3684 自动分解无 UI 入口；获取途径未做（注入）；词条→属性/战力/评分未验证。
- **证据/文档**：`analysis/r181_stone_evidence.md`、`r181_stone_live_log.txt`（15 行，00:32:49–00:41:39）、`r181_dump_mem.py`、图 923–936；清单 D16/§CS Round 181、README §152、update-record §177。
- **下一批**：D16 剩余（官方合成词条语义对照/结果词条规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。

## 153. Round 182（2026-12-30）：E3 通用道具扩展【资源道具（木材/食物/石头/黄金 ×6 档）实机 ✅；建造/科技加速道具协议+单测 ⚠️】＋ D16 雕纹 3651/3652 入口核查（仍不可达 ⚠️）——ItemConfData type=1/2/3/4 + type=11 f5=2/3（234→235 项测试）

- **目标**：E3 剩余类型（资源/建造加速/科技加速/技能点）实机扩展；D16 雕纹 `ChooseCurveProperty 3651/3652` 入口再探。**结果：资源道具 24 种实机 ✅（5 次使用，HUD/存档更新）；建造/科技加速与技能点道具因客户端背包无「使用」按钮未实机 ⚠️（服务端+单测已实现加速）；3651/3652 入口仍不可达 ⚠️（r182mem 确认无绑定）；235 测试通过**。
- **配置（`analysis/decrypted_pbin/ItemConfData.pbin`）**：type=1/2/3/4 资源道具（木材 101/111/121/131/141/151、食物 102/112/122/132/142/152、石头 103/113/123/133/143/153、黄金 104/114/124/134/144/154；每份 1/1000/10000/50000/100000/200000，f22=1）；type=11 加速 f5=2 建造（6020–6025=300/3600/7200/28800/43200/86400s）、f5=3 科技（6002=60s；6030–6035 同档）、f5=4 训练（6003/6040–6045，R100）、f5=5 治疗（6050–6055，需 C5）；type=69 技能点 20000（f22=9999）。
- **服务端改动**：`server/player_data.py` 新增 `RESOURCE_ITEM_REWARDS`（24 项→(资源key,每份量)）、`BUILD_SPEEDUP_ITEMS`、`TECH_SPEEDUP_ITEMS`；`use_item` 增资源（`p.resources[key].stock += 每份×数量`，`resource_cap` clamp）、建造（`build_queue` 最早到期事件 `speed_up_ms += 秒×数量×1000` → `finish_due_queues`）、科技（`castle_tech_queue` → `advance_castle_tech`）分支；无队列 NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣道具；6050 仍 ITEM_USE_UNSUPPORTED。`test_protocol.py` 新增 `test_use_item_178_resource_build_tech_speedup_round182`（资源 5 项+clamp+不足；建造完成/无队列/未完成累加；科技完成/无队列；治疗不支持；落盘）→ **234→235 OK**。
- **实机（00:59–01:04，r2991–r3011；图 938–951；测试档 `_save_r182_item_test.json` 注入 121×2/122/123/124/114/6020×2/6021/6002×2/6030/6050 + 活动 build_queue(building7→11)/castle_tech_queue(tech101→2)）**：
  - 资源道具：r3003 选「1万木材×2」（使用数量 2/2）→ 使用 → 确认 → **`178 seq=106 body=4 08791002`**（{1:121,2:2}）→ `UseItem id=121 number=2 -> ok (resource)` → 552+179；HUD 木材 171万→173万（r3004）、items 121→0；随后 122 食物（`178 seq=131 087a1001`）→186万、123 石头（`seq=140 087b1001`）→193万、124 黄金（`seq=144 087c1001`）→171万、114 黄金（`seq=154 08721001`）→172万（r3010/r3011）；存档 resources 1=1732302/2=1862443/3=1931100/4=1720302、items 均 0。
  - 注入队列自然到期：r3001 主城「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`（01:00:12）、`CityEventFinish queue=1 completed=[7]`（01:02:42）→ building7 10→11、castle_tech{'101':2}、队列清空。
  - 加速道具 ⚠️：选 6020「5分钟 建造加速×2」右栏仅描述（r3005），无使用数量/使用按钮（r3006）；技能点道具 20000 同样无使用按钮（r3007）→ 178 路径未实机。
  - 3651/3652 ⚠️：详情雕纹区 4 槽（r2991）；点图标/名字/数值/红点/标题约 70 点自动扫描：几乎全部打开 `PopupBox_EquipageCarveExchange`（r2992），个别点无响应；免费继承 3698 → 雕纹结束结果弹窗 r2996（4 卡，点卡仅关闭）；属性总览展开无更换入口（r2994）。r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）：`PopupBox_EquipageCarveReplace` 未加载；`PopupBox_EquipageCarveResult` 仅 4 chunks（`m_BtnChange` 只 SetVisible，无 OnClick 绑定/无 Replace 引用）→ **入口不可达，未实现**。
- **边界 ⚠️**：建造/科技加速 178 已实现+单测但实机背包无入口（与 R100 训练加速同客户端限制；队列面板走 454）；技能点道具未实现；治疗加速不支持；资源加算/上限 clamp 自建、测试为注入；3651/3652 未实现；既有口径保持。
- **证据/文档**：`analysis/r182_item_evidence.md`、`r182_item_live_log.txt`（13 行，00:59:53–01:04:29）、`r182_dump_mem.py`、图 938–951；清单 E3/D16/§CS Round 182、README §153、update-record §178。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。

## 154. Round 183（2026-12-30）：I5 稳定性/存档损坏恢复【`.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级 ⚠️】——`PlayerStore` 存档健壮性（235→238 项测试）

- **目标**：I5「稳定性/长时间运行/内存/存档损坏恢复」——原实现损坏主档只做 `.corrupt-*` 备份后新建角色（丢进度）；本轮加 `.bak` 轮转与自动回滚、原子写 + fsync、BOM 容忍，并做损坏恢复/短时长稳/重启循环实机。**结果：3 次损坏恢复实机 ✅、30s RSS 稳定 + 3 次重启循环 ✅；小时级长稳未做 ⚠️；238 测试通过**。
- **服务端改动**（`server/player_data.py::PlayerStore`）：`_bak_path`、`_read_player_file`（`utf-8-sig` + 根节点对象校验）、`_quarantine`（毫秒时间戳 + 冲突去重）；`save()`：仅当旧主档仍为合法 JSON 才轮转进 `.bak.json`（损坏主档不覆盖备份），随后 `.json.tmp` + `flush` + `fsync` + `os.replace` 原子替换；`get_or_create()`：主档损坏 → 隔离 → 尝试 `.bak` 回滚（打印 `recovered …`，回滚后重写主档）→ `.bak` 不可用才新建角色；主档缺失但 `.bak` 合法 → 从 `.bak` 恢复；`reload()` 改用 `_read_player_file`（损坏返回 None、不改主档）。
- **单测**（`Round183StabilityTests` +3 → **235→238 OK**）：轮转（两次 save 后 `.bak`=上一份/主档=最新、无 tmp）、主档损坏隔离+`.bak` 回滚（内容原样保留、主档重写、`.bak` 保留）、双坏新建角色+至少 2 份隔离、主档缺失从 `.bak` 恢复；30 次连续 save（主档逐次一致/`.bak`=29/无 tmp）+ `reload` 合法/损坏；BOM 容忍（不触发隔离）。
- **实机（01:10–01:15，r3013–r3017；图 953–956）**：
  - 01:10:10 干净档登录：`players/` 出现 `player-7116277387.bak.json`(15149B) + 主档 15222B；Login 552 正常（r3013）。
  - 损坏#1（BOM 40B）：`[player_store] failed to load … corrupt copy saved to player-7116277387.corrupt-1798564251542.json; trying backup` → `recovered … from player-7116277387.bak.json (uid=7116277387, heroes=15)` → Login+552 → r3014 干净主城。
  - 损坏#2（截断 54B）：`corrupt-1798564316527.json` 隔离 → `.bak` 回滚 heroes=15 → 主档重写 15222B → r3015。
  - 损坏#3（截断 45B）：`corrupt-1798564460796.json` 隔离 → `.bak` 回滚 heroes=15（stdout 两行留存 `analysis/r183_recovery_stdout.log`）→ r3016。
  - 长稳：30s 空闲 RSS 58.6/58.6/58.5MB（主档 15221B、tmp 0）；3 次停止→启动循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、15 英雄/22 道具/coins15=1000013746 不变、客户端 01:13:43 重连成功。
  - 收尾：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15/coins1/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]），清理测试 `.corrupt-*` → r3017 干净主城。
- **边界 ⚠️**：长稳仅分钟级采样（未做小时/天级与内存曲线）；`.bak` 仅上一份合法档（连续坏写/双坏退化新角色并保留 `.corrupt-*`）；`reload()` 不自动回滚；损坏为人工写坏（BOM/截断）模拟；I5 仍 ⚠️（改善未全绿）。
- **证据/文档**：`analysis/r183_stability_evidence.md`、`r183_stability_live_log.txt`（24 行，01:10:01–01:14:20）、`r183_recovery_stdout.log`、图 953–956；清单 I5/§CS Round 183、README §154、update-record §179。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。

## 155. Round 184（2027-01-01）：E3 宝箱/补给道具（type=18 useType=1，15 种奖励组）实机 ✅；随机符文石箱等 11 种缺奖励组 ⚠️——`item_boxes.json` + `use_item` 宝箱分支（238→239 项测试）

- **目标**：E3 剩余类型「宝箱/补给」：背包「打开」→ 178 → 按官方奖励组（`RewardConfData_*.pbin`）发放资源/道具。**结果：15 种宝箱（201–210/30001/30002/100506–100509）协议+单测+实机 5 次（201×2、202、205、100506 成功；25041 随机符文石箱因奖励组缺失被拒）✅；11 种缺奖励组 ⚠️；239 测试通过**。
- **配置**：`analysis/r184_build_box_config.py` → `server/item_boxes.json`（`ItemConfData` type=18 useType=1 field5=奖励组；`RewardConfData_*.pbin` field1=组 id、field5=repeated `{1:itemId,2:num}`）：201→木材101×50000+食物102×50000；202→+石头103×50000；203/30001/30002→木/食/石/金各 50000；205/206/207→木/石/金各 700000/850000/1000000；208/209/210→各 2000000/2500000/3000000；100506–100509→141/143/144（10 万木/石/金资源道具）×1/2/3/5。缺失组 11 种：25005–25008（1702801–1702804）、25038–25040（3000104–3000106）、25041/25042/25043/25046（3000111–3000115）→ `meta.missing_groups` ⚠️。
- **服务端改动**：`server/player_data.py` 新增 `_BOX_CONFIG`/`load_box_config()` 与 `use_item` 宝箱分支（扣宝箱；奖励 itemId∈`RESOURCE_ITEM_REWARDS` → `p.resources[key].stock += 每份×数量`（`resource_cap` clamp）；其它 itemId → `p.items[id] += num×数量`；成功 `reward-box`，日志 `UseItem id=… number=… -> ok (reward-box)`）。
- **单测**：`EconomyTests.test_use_item_178_reward_boxes_round184`（配置 15 种/奖励核对/missing 含 25041+25038；201×2、202、100506、205、208 资源增量与 cap clamp；7201 useType=4 不支持；不足拒绝；落盘）→ **238→239 OK**。
- **实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json` = 干净档 + 201×2/202/205/100506/25041；环境挂起 2 天 20 小时后恢复，服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连；离线产出结算 木168→220万 r3019）**：
  - 202「2级资源宝箱」（描述 5 万木/食/石）→「打开」→ **`178 seq=50 body=5 100108ca01`** → `ok (reward-box)` → HUD 木 220→225万 / 食 288→293万 / 石 295→300万；202→0（r3021/r3022）。
  - 205「高级战功补给」（70 万木/石/金）→ **`178 seq=56 body=5 100108cd01`** → ok → 木 225→295万 / 石 300→370万 / 金 219→289万；205→0（r3023）。
  - 25041「稀有随机符文石箱」（随机稀有方/圆/六角符文石）→ **`178 seq=65 body=6 100108d1c301`** → `ITEM_USE_UNSUPPORTED` → 客户端「protoId: 178 errorCode: 1」（r3024）；道具保持 1 ⚠️。
  - 201×2「1级资源宝箱」（使用数量 2/2）→ **`178 seq=72 body=5 100208c901`** → ok → 木 295→305万 / 食 293→303万；201→0（r3025/r3026）。
  - 100506「10万资源宝箱」（10 万木/石/金）→ **`178 seq=81 body=6 1001089a9106`** → ok → 木 305→315万 / 石 370→380万 / 金 289→299万；100506→0（r3027/r3028）。
  - 存档：resources 1=3152690/2=3037707/3=3806364/4=2999690；items 201/202/205/100506=0、25041=1。
- **边界 ⚠️**：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石游戏内获取途径）；资源类奖励直接入资源/其它入背包为自建规则（官方 178 宝箱处理未抓包；无「恭喜获得」明细弹窗，仅 HUD/背包刷新）；useType=4 的 type=18 道具（7201 生铁X30、17300 内政官宝箱等）不支持；测试为注入。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]）→ r3029 干净主城；`analysis/r184_box_evidence.md`、`r184_box_live_log.txt`（12 行）、图 957–967；清单 E3/D16/§CS Round 184、README §155、update-record §180。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。

## 156. Round 185（2027-01-01）：D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）——`Round173RefiningTests` 回归固化（239→240 项测试）

- **目标**：按优先级纠偏回到英雄/装备养成——完成 R173 未实机的精炼余下 11 节点（302–1001）直至「神兵/满精炼」，并实机验证满精炼后重复精炼拒绝与 `3659` 重置联动返还。**结果：11 节点全成功 + `curNodeId=1001/isFullRefining=True/15 节点` + `REFINING_FULL` 拒绝 + 重置返还 42+1+1+1 碎片与 25034×100/25035×20 材料，全部落盘 ✅**。服务端 **无代码改动**（R173 实现），仅新增 1 个回归单测。
- **测试档**：`analysis/_save_r185_refine_test.json` = R179 符文石测试档（6 件 hero_arms、arm1 `attrGroup` 4 行、`curveInfo`（curveTimes=1、totalCurveCosts 25034:100/25035:20、totalEffect 4 项）、材料 25034=2000/25035=500/25036=50）+ 注入 arm1 `refiningInfo`（`curNodeId=301`、`unlockedNodeId=[101,102,201,301]`、`usingCoreInfo` 4 项）+ 碎片 211050/211051/211052/211053/211055/211056 各 60。
- **实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982 + 终图 983）**：进入主城→铁匠铺→装备列表→百里剑详情→精炼区→`Menu_EquipageRefine`（r3033 自动选中「初锻二」302，需求碎片 2、360 可用）。每节点「精炼」(1500,997)→`PopupBox_EquipageRefineWeapon`（r3034：6 种碎片各 60、消耗 0/2）→「一键放入」(836,888)→「精炼」(1349,906)→成功界面→空白继续 (225,674)→返回 (78,44) 到详情→重进精炼区 (245,400) 刷新下一节点（r3037 正确显示「定型」401、58/2）。**实抓 3674 均为 `body=10 08011206 10<costNum> 08eaf00c`（`{1: armsId=1, 2:[{1:211050, 2:costNum}]}`）**：
  - 302 初锻二 `seq=47` ×2 → left 58 cur=302；401 定型 `seq=62` costType=1 ×2 → left 56 cur=401；501 定型一 `seq=71` ×3 → 53；502 定型二 `seq=80` ×3 → 50；601 砺锋 `seq=90` ×3 → 47；701 砺锋一 `seq=99` ×4 → 43；702 砺锋二 `seq=104` ×4 → 39；801 赋灵 `seq=113` ×4 → 35；901 赋灵一 `seq=123` ×5 → 30；902 赋灵二 `seq=132` ×5 → 25；**1001 神兵 `seq=141` ×5 → left=20 curNode=1001 full=True**（21:22:24）。每次成功服务端回 `3675`（21~22B，note=refining-u1-nXXX）+ `552`（~11925–12088B，note=`RootAttrNtf(refining arms)`）；11 节点共耗 211050 **40** 枚（60→20），r3048 图谱 15 节点全亮 + 神兵效果 + 专属效果。
  - **满精炼后再精炼被拒**：图谱缓存仍可点「精炼」，实抓 **`3674 seq=151 body=10 08011206100508eaf00c`**（211050×5）→ `Refining rejected armsId=1 node=None: REFINING_FULL` → `3675 (39B) note=REFINING_FULL` → 客户端「protoId: 3674 errorCode: 1」（r3049）；**存档未变**（211050=20、cur=1001、full=True）。
  - **3659 满精炼重置**：详情左下重置图标 (90,997) → `PopupBox_EquipageResetRight`（r3056：培养消耗 熔火石 100、乌金陨铁 20、百里剑碎片 42、太阿剑 1、凌太凤冠 1、六韬讲义 1；描述「重置后会将精炼和雕纹状态归零，卸下已镶嵌的符文石，并返还所有消耗材料和符文石」）→「重置」(1495,1000) → 确认弹窗 r3057（「本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置？」）→「确认重置」(1145,791) → **`3659 seq=179 body=2 0801`** → `ResetArms ok armsId=1 confId=200050 itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660 (74B) note=reset-arms` + `552 (11727B) note=RootAttrNtf(reset arms)` →「重置成功」r3058（神兵→神兵）。
  - **存档核对**：arm1 仅余 `[confId, createdAt, equippedHeroId, uniqueId]`（`refiningInfo/curveInfo/attrGroup/stoneInfo` 清空）；`items` 211050 20→62、211051/52/53 60→61、25034 2000→2100、25035 500→520。
  - **刷新展示**：重建详情 r3055 显示精炼「神兵」+「满」+ 神兵专属效果（「装备英雄处于连击状态时有30%概率普通攻击3次。装备英雄的装配追击技能触发概率提升1.5%。」+ 孙权专属冲锋/连击/暴击伤害 +2% 最多 5 层 6 秒）；重置后重进详情 r3060 显示「寻常」（连击 20% 初始效果）+ 雕纹四格「未解锁」。
- **客户端缓存 ⚠️**：成功界面点空白后图谱仍显示旧节点/精炼按钮；详情同会话不刷新（r3053 仍显示「初锻一」+ 25% 连击旧效果，实际服务端已神兵）；需返回重进才刷新（r3055）。满精炼后图谱缓存仍可点「精炼」，由服务端 `REFINING_FULL` 拒绝兜底。
- **单测**：`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（301 起 11 节点全用 211050→1001/full/15 节点/211050=20；`08011206100508eaf00c`→REFINING_FULL 不改档；`0801`→3660+552，itemRetRefining={211050:42,211051:1,211052:1,211053:1}、itemRet={25034:100,25035:20}，碎片 211050=62/211051-53=61、25034=2100/25035=520，arm 培养字段清空并落盘）→ **239→240 OK**（`Round173RefiningTests` 4→5 项）。
- **边界 ⚠️**：前 4 节点（101/102/201/301）为 R173 实机、本轮未重跑；`refiningInfo`/`attrGroup`/`curveInfo`/碎片为测试前置注入，未在同一会话从锻造一路跑到神兵+重置；精炼属性 attrId 战斗数值表 AOEPBIN 未还原→**未计入英雄/部队战斗数值**（仅客户端文案展示）；重置返还公式（usingCoreInfo/totalCurveCosts 原样返还）为自建、重置冷却/赛季前 2 次免费未实现；重置成功弹窗仅显示 神兵→神兵（无逐项返还明细，D16 既有口径保持）。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]/无 talents/无 211xxx）→ r3061 干净主城（图 983）；证据 `analysis/r185_refine_evidence.md`、`r185_refine_live_log.txt`（52 行）。
- **下一批**：D16 剩余（3651/3652 入口仍不可达=外部阻塞；随机符文石箱奖励组缺失；转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。

