# 阻塞报告与后续路线（2026-12-27 续作）

> 配套：`README.md`（§9 最终验收）、`docs/update-record-plan.md`（§32 收官验收）。本文件用于回答“**什么阻塞**”以及“**上传了什么/怎么继续**”。

> **2026-12-27 晚更新（Round 31）**：世界地图阻塞已解除——作者 CDN 动态 Puffer 资源包（14,930 文件 / 4.78GB）+ `Login_S2C.terrainVersion=817`/`resourceLandVersion=1697231488` 修复 + `WorldEntityNtf(994)`/`InViewEntityListNtf(1415)`/`FogMapGetNtf(695)` 与 `sceneUserAttr.castleEntity` 推送；实机已进入 `OutsideScene`，可平移地图、点击主城按钮渲染自有城池 3D 场景，世界资源零缺失（截图 120–122）。详见 `docs/world-map-progress.md`。下表 P0“世界地图”项已部分解除，剩余为远景地图图标/迷雾、资源地/蛮族/名城/部队实体、行军/采集/真实战斗协议。

## 1. 代码上传（GitHub）

- 仓库：<https://github.com/BobDog224/return-king>，分支 `main`。
- 提交历史：
  - `9a9db47` Initial commit（原有 LICENSE + 一行 README）
  - `0331b72` Import CFDG local backend: in-city economy, castle tech, hero growth, soldier training, items, mail & battle report (64 tests)
  - `3978ced` Add acceptance screenshots (rounds 1-30 evidence: 119 screenshots)
- 已上传（282 文件）：
  - `server/`：服务端源码（`player_data.py`/`game_logic.py`/`game.py`/`battle.py`/`sim_battle.py`/`proto.py` 等 12 个 .py）、`tests/`（`test_protocol.py`/`test_e2e.py`/`test_battle.py`，64 项测试）、服务端配置（`castle_tech.json`/`building_levelup.json`/`soldier_train.json`/`chapter_tasks.json`/`proto_pairs.json`/`requirements.txt`/`local-server.emulator.json`）
  - `scripts/`、根目录 `start-server*.cmd|ps1`、`stop-server*.cmd|ps1`、`run-tests.cmd`
  - `README.md`（653 行，含§9 最终验收）、`docs/update-record-plan.md`（605 行，含§32）、`docs/screenshots/`（1–119，119 张实机截图）
  - `analysis/`：协议/配置提取脚本（`proto_dump.py`/`decrypt_pbin.py`/`extract_*.py` 等）、`apk_net_pb/`（107 个协议描述 `.pb`）、`pc_proto_ids.json`、`sample_battle_report*.json`、`save_canonical_*_clean.json`
- **未上传（刻意排除）**：`chongfan1218.apk`（2.3GB）、`tools/`（2.3GB 逆向工具）、`analysis/decrypted_pbin/`（646 张解密配置表）、PC 客户端资源、内存 dump、运行日志/玩家数据、旧分析截图。原因：体积、版权/合规（README 合规声明：仓库不包含游戏资源分发）。
- 推送方式：Windows 凭据管理器已存 `git:https://github.com`（用户 BobDog224）；本机直连 github git 会被重置，需走本机代理 `http://127.0.0.1:7897`（克隆/推送到 `D:\Codes\_remote_return_king` 时已配置 `http.proxy`）。本地工作区 `D:\Codes\重返帝国测试服` 仍**不是** git 仓库；后续改动需复制到 `D:\Codes\_remote_return_king` 再 commit/push。
- 复现提示：`python -m unittest discover -s server\tests` 或 `cmd /c run-tests.cmd`（64 项）；解密/提取脚本需自备客户端 APK 后运行 `analysis/decrypt_pbin.py` 等生成 `analysis/decrypted_pbin/`。

## 2. 本轮继续：训练“加速”按钮诊断（新进展）

之前认为“加速”无响应；本轮用 **0.45 秒即时截图** 抓到客户端 toast：

> **今日可用加速不足，无法加速**（文本键 `Text_SpeedUpRunOutToday`）

客户端逻辑（`util.tba` → `ShowSpeedUpPopupBox` 的 `PopupBox_SpeedupSoldier` 分支；`city.tba` `PopupBox_SpeedupSoldier.InitSlider` 同源）：

- `maxSpeedTime = systemCfgData.GetSoldierMaxAllowedSpeedHourPerTime()`（`math.ceil`）
- `toDayInventoryTime = userAttr.query.cityQueueInfo.usedTrainSoldierSpeedTimeToday or 0`
- 当 `used >= max` → `UIUtil.ShowWarnMsg(Text_SpeedUpRunOutToday)` 并 return：**不打开 `PopupBox_SpeedupSoldier`，也不发 `454 CityEventSpeedUp`**。
- 服务端 `_city_queue_info` 目前发送 `cityQueueInfo` 的 cityQueue 槽位与 1–9 类事件等，**没有发送** `proto_CityQueueInfo` 的 field 17 `isDailyFillTrainPoolUsed`、21 `usedTrainSoldierSpeedTimeDayLimit`、22 `dailyExtraGatherTrainingSoldier`；而 `GetSoldierMaxAllowedSpeedHourPerTime` 在 `ResMisc.pb` 里只有 `techMaxAllowedSpeedHourPerDay`/`buildingMaxAllowedSpeedPoolPerDay`，没有 soldier 字段——上限来源可能来自另一张系统配置/每日池，尚未定位。
- 结论：训练加速并非按钮无响应，而是被**每日训练加速额度/池**卡住（客户端侧判断）。服务端 `454` 训练加速分支（ESUT_ITEM：`speed_up_ms` 累加 + `last_gather_ms` 前移）已实现并有 `test_soldier_training_speedup_and_finish` 覆盖；只要弹窗能打开，即可实机联调。
- 后续定位方向：① 实验 `cityQueueInfo` 字段 17/21/22（例如 `usedTrainSoldierSpeedTimeDayLimit=0`、`isDailyFillTrainPoolUsed=true`）是否改变该判断；② 在客户端配置中定位 `GetSoldierMaxAllowedSpeedHourPerTime` 的取值表（`modbundle_systemdata` / `ResMisc` / `pbin_story` merge）；③ 给 `itemInfo` 加对应训练加速道具家族（6003/6040–6045，已试过，不改变该判断）。

## 3. 阻塞清单（按优先级）

| 优先级 | 阻塞项 | 现状/证据 | 需要什么才能解除 | 暂时绕过 |
|---|---|---|---|---|
| P0 | **世界地图/行军/资源点占领/真实战斗** | ✅ **Round 31：世界地图阻塞已解除**——补齐 `puffer1004` + `puffer1` 世界美术（资源零缺失）、`Login_S2C.terrainVersion=817`/`resourceLandVersion=1697231488`、`WorldEntityNtf(994)`/`InViewEntityListNtf(1415)`/`sceneUserAttr.castleEntity` 后，实机进入 `OutsideScene` 并可进入自有城池 3D 场景（截图 120–122）。**剩余**：远景地图图标/迷雾显示、资源地/蛮族/名城/部队实体、`CreateMarch` 等行军/采集/真实战斗协议与真实战报 Ntf 未实现 | 参考真实私服 `WorldEntityNtf`/`FogMapGetNtf` 回包与实体配置；行军/战斗协议（`cs_march.pb`/`cs_world.pb`）；真实战斗结算接入 | 沙盒战斗推演与战报概览保留 |
| P0 | **真实任务条件推进** | `MainSubTaskConf`（314 行）/`MainTaskConf`（64 行）/`MainChapterConf`（26 行）可解析；但条件字节是自定义压缩编码（如 110010 `08 04 62 09 08 01 12 05 0a 00 f0 3d 01`；111010 嵌套 111010/183/7920/8002），无 `ResCondition*.pb` 描述；且主线依赖招募、世界资源点、治疗房舍、联盟、方略、捕鱼等未实现系统 | 条件编码/配置表格式（或允许自建条件语义：建筑等级/训练/研究/征税/英雄进阶等里程碑） | 维持 26 章“每章首项任务默认领奖”，其余任务显示进行中 |
| P1 | **训练“加速”弹窗/454** | 见 §2：toast「今日可用加速不足，无法加速」；`GetSoldierMaxAllowedSpeedHourPerTime` 来源未定位；`cityQueueInfo` 17/21/22 未发送 | 定位每日训练加速额度/池配置或对应的 `cityQueueInfo` 字段，让 `used < max` | 454 训练加速/145 完成由单测覆盖；训练入队/取消/完成/面板进行中 UI 已实机 |
| P1 | **英雄升级/技能等级升级入口** | 已解锁 `featureUnlock` 全部英雄/招募/技能 NFUE（68 项）；英雄升级（`248/6007/2897`）与技能等级升级（`1024`）服务端已实现并单测覆盖；**打野模块 `server/hero_hunt.py` 已实现 982 攻怪后直接给参战英雄加经验（每 300 经验 1 级）并升级**，全量 99 项单测通过；但实机 UI 仍未定位到“升级/技能升级”按钮：英雄面板“等级/经验条”仅弹说明、无升级按钮；英雄技能页无“升级”按钮（仅有技能装配与技能升阶入口）；打野尚未在世界地图实机点怪验证（客户端可能发 159 或卡行军/战报） | 找到隐藏的升级按钮条件（可能与剧情/教学/英雄等级上限或未解密 2000xx 技能配置有关）；实机进世界地图确认攻怪 C2S（日志见 `docs/hero-hunt-notes.md` §6） | 后台逻辑+单测就绪；技能升阶 1026、英雄进阶 246 实机成功；打野 29 项单测 + 集成 probe 21/21 |
| P1 | **奖池预览（奖池预览/奖励按钮）** | 点击“奖池预览”报 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679: attempt to index a nil value (field 'milestoneInfo')`（`OnClickRewardBtn`），弹窗不打开；已下发 `userAttr.milestoneInfo(62)`（19 条 `MilestoneChallengeConfData`）并在 `recruitLimit(5..20)`/`explicitInfo(4..20)`/`heroRecruit(53..100)`/`extroInfo(22..35)` 冗余下发，仍 nil；1.28.0.66 pb 中仅 `proto_UserAttr` 有 `milestoneInfo` 字段；Lua 字符串加密，Frida spawn dump 未挂到 `libxlua.so` | 抓热更 Lua `Menu_HeroLotteryMain_UGUI.lua:2679` 源码/Frida 定位 `milestoneInfo` 真实来源（推测为客户端内部招募 VIP/里程碑缓存或热更网络定义新字段） | 打开招募页/切池/抽卡正常无报错；仅预览弹窗不可用 |
| P1 | **技能装配第三槽显示** | `1018/1020/1842` 协议与存档已实现（实机抓包 `20819b0c080e1000`，回 1019+RootAttrNtf）；但英雄面板第三槽仍显示“+”；`equipHero(6)` 置位只让技能列表显示“已装配/可装配 0/1”并禁用装配 | 解密 `CombatHeroSkillConf_14/15/18/20/21/23`（2000xx 技能类别/槽位/星级配置）或技能槽位配置，才能让客户端把技能放进第三槽 | 协议/单测保留，`equipHero` 不下发 |
| P2 | **战报“详情对比”/MVP/曲线** | 战报概览已实机（标题“大获全胜/横扫敌军”、领主 vs 资源地守军·一队、总战力 -174/-1600、战损比 1:9.2、双方阵亡/重伤/轻伤/剩余）；“详情对比”按钮点击无新 UI/无请求；`BattleReportMvp`/`BattleReportHeroInfo` 未填 → “城池英雄未驻防”；`selfLine/otherLines`、多子报告、`BattleReportDetailNtf(1471)`/`GetBattleReport(428)` 未实现 | `BattleSubReportDetailInfo`/`BattleReportHeroInfo`/`BattleReportLineChart` 结构、子报告请求流程；以及英雄伤害/技能统计（可从 `sim_battle` timeline 生成） | 保留概览战报 |
| P2 | **士兵治疗/治疗房舍** | 治疗房舍=建筑 **222**（`CityBuildingBasicConfData` 命中 `TE_10690026`；`building_levelup.json` `222:1` 木材 600/1s；buff 3102=30000 伤兵上限、3100=0.04、3311/3312）；`create_building` 无白名单可建档，但客户端建造菜单（战斗类：精锐营/城堡/剑士营；资源类：居民房舍/磨坊/伐木场/石矿场/农田/市集；滑屏无更多）**没有治疗房舍卡片**；且无真实战斗伤亡来源 | 建造菜单该建筑的解锁/功能配置（或自建前置建筑/等级）；真实伤兵来源（战斗） | 仅配置分析，未实机 |
| P2 | **AOEPBIN 配置未解密** | `HeroConfigData`/`HeroTalentConfData`/`CombatHeroSkillConf` 2000xx 等为 AOEPBIN/encrypt 未解密；英雄四维公式（40+5×等级+4×星级）、属性点规则、信物消耗表、设施效果映射、抽卡概率、技能升级消耗等为沙盒值 | 解密密钥/可读分片或官方 dump；或接受沙盒自建数值 | 沙盒值已在 README §9.4/§32.2 如实标注 |
| P2 | **邮件完整度** | 系统/战争/收藏页签可用；侦察/联盟/政令页签为空；邮件过期、重要邮件分组、复杂附件（货币/英雄/技能）未做；`MailExtraData` 仅实现 continueBattle | 各 `MailType` 的配置与 `MailBriefData/MailExtraData` 结构（侦察/联盟等） | 现有 3 封初始邮件 + 战报邮件 + 收藏 |
| P3 | **训练取消后同一会话面板残留** | 服务端 929 退款/队列/士兵正确；`cityEventSoldierTraining_deleted(2003)` 与 `*_is_cleared` 全量同步未被 `Menu_SoldierTraining` 缓存采用；重开/重登恢复 | 客户端缓存刷新机制（重登已恢复，暂按重登规避） | 取消后重开面板/重登 |
| P1 | **问鼎/割据/群雄赛季卡包入口** | **Round 45**：D7 标 ⚠️（依赖本地测试客户端 story-1004 表补丁，不算最终完成）。①条目：默认关闭 1288 field7/8 与 recruitPackageInfo(42) 后新状态左侧赛季条目 6→3（问鼎/群雄/割据卡包，图 153）；②计数：实机反推 totalCount=总上限常量、剩余=b-poolTotal；修正后显示“剩余普通招募次数 4 次 / 剩余招募次数 4/10”不再 -1（图 154）；③398 实扣/免费抽/兰陵王/技能点+20 已实机；单测 103 项 | **未闭环**：①选中态仍 4 条（重复群雄）需去重；②快速招募点击无反应→高级招募 2000/5 连与 10 连实机未通；③选池/复刻弹窗确定 2644/2645 实机未通；④入口依赖客户端表补丁，CDN/hotfix 或官方 story 方案未验证 | 计数字义/新状态去重已实机修复；选中态/高级招募/选池/补丁方案待继续 |
| P1 | **打野实机入口（搜索/点怪）** | **Round 44/46 实机**：怪物可见可点（图 150，`troopComponent(205)`+MonsterAttr 8/10+`CFDG_HUNT_NEAR_CITY`），点怪弹 `MapFloatUI_Monster`（图 151），点“攻击”/“打野托管”均打开 `Menu_MarchFloat`（图 152/155）；搜索 1042→1043 已通（回包 610B、reqLevel=30、镜头移动）；“当前最高可挑战:”候选已实测排除：1043.reqLevel、sceneUserAttr.monsterInfo(27).curMaxLevel、userAttr.worldInfo(6).monsterLevel 均仍空白 | **未闭环**：①`Menu_MarchFloat` 报 `ListItem_MarchFloatTeam:74/Menu_MarchFloat:604 cfg nil`、`:950 teamData nil`，队伍显示“空闲编队/复活中”，点出征无 C2S → 未发 990/1326/982；尝试重排 PresetTeamUnit 字段后队伍显示更差已回退，根因待对照官方 presetTeam 原始字节；②“打野托管”实测未发 2039 而是开 MarchFloat 面板；③“当前最高可挑战”真实绑定字段未找到；④未完成战斗/奖励/经验/怪物消失 | 怪物可见可点、搜索链路已实机；队伍面板 cfg/teamData + 990/1326/982 闭环待下轮 |
| P3 | **其它未实现系统** | 联盟、商城/支付、副本/军演、世界聊天内容、帝国报纸、城池增益、拆除、市集拍卖与移动等；招募已实现活动/限时 17 池 + 赛季 201-203 服务端支持（按配置扣帝国币/金币/铜币/专用券、5 抽保底新英雄、10 抽保底 featured，限时池时间正常，普通池已隐藏）；连续招募滑块/自动分解/心愿/奖池预览（1337/1480/1802 等）扩展未做（奖池预览见上） | 对应协议/配置/资源 | 不涉及当前核心链路 |

## 4. 继续工作的优先顺序（建议）

1. **训练加速额度（P1，最小可闭环）**：试验 `cityQueueInfo` 的 17/21/22 字段与客户端 `GetSoldierMaxAllowedSpeedHourPerTime` 来源；如果让 `used < max`，弹窗打开后联调 `454` 训练加速（已有单测）。
2. **战报详情对比/MVP**：用 `sim_battle` timeline 生成 `BattleReportHeroInfo`/MVP/兵力曲线与子报告；能补全“战报”这条线的大部分观感。
3. **英雄升级/技能升级/技能装配槽位**：取决于能否拿到 `CombatHeroSkillConf` 2000xx 与功能解锁字段；若无法解密，则做替代：把 `featureUnlock` 相关项逐个试验（`NFUE_*`），观察技能页升级按钮是否出现。
4. **世界地图/任务真实条件**：需要 Android 完整资源（`s1004` 世界 bundle）与任务条件编码/系统依赖；没有这些只能做自建简化版（另外的场景/工具），无法用现客户端实机验收。
5. 若希望把本仓库作为主工作区：把 `D:\Codes\重返帝国测试服` 改为 git 仓库（或直接把 `D:\Codes\_remote_return_king` 当工作区），后续每轮直接 commit/push。

## 5. 当前运行状态（本轮结束时）

- 服务端 PID **33732**（`/healthz` 正常）、客户端 PID **45264** 在线；标准档已恢复（`analysis/save_canonical_r31_clean.json`）：TC Lv15、磨坊/伐木场 Lv11、时代 4、资源约 123.6万/153.6万/123.6万/123.6万（tick 自然增长）、coins `{1:5000,2:215272,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、`items` 8 种、`mails` 3 封未读/未收藏、无训练/建造/预约/研究队列。
- 测试：`cmd /c run-tests.cmd` → 64 项通过（`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20）。

## Round 57（2026-12-28）状态更新
- **D8 已解除**：根因是缺 `MilestoneNtf(682)`（客户端 `mgr.playerBaseInfo.milestoneInfo` 数据源），非 `userAttr.milestoneInfo`；已补齐登录 + 1287 双点下发并实机打开奖池预览（图 168/169，无 milestoneInfo 报错）。D8 ✅。
- **D14**：英雄面板截图已补（图 170–172）；背包 2020/2021/7003 存档为 600/600/15；背包 UI 截图未补 → 保持 ⚠️。
- **G3**：拆 G3a ✅（近城）/ G3b ⚠️（默认世界搜索/定位/“当前最高可挑战”/清理 hunt_state 重复测试）。
- **D7** 保持 ⚠️（选中态重复/官方高级招募/选池 2644/CDN）。测试 105 项全绿。
