# 《重返帝国》更新记录复原计划与对照表

本文把记忆中保存的《重返帝国更新记录》（含 rc44.12、多次更新公告与“野外战斗/战斗规则/英雄技能/名城联盟”等完整公告）作为**玩法规则与验收清单**，逐类映射到自建服务端（CFDG Local Backend）的实现计划与当前状态。

> 说明：更新记录是“原私服在已有完整服务端上做的修复与平衡调整”。我们只有客户端 APK，因此必须**先重建被修复之前的整套玩法与协议**，再按更新记录逐项落实。当前处于重建基础阶段，下表状态会随每次迭代更新。
>
> 状态图例：✅ 已验证；🟡 部分/仅数据展示；⬜ 未开始；🔍 需先解密配置或确认协议。

## 0. 总体判断：完整可玩需要重建什么

| 层 | 内容 | 现状 |
|---|---|---|
| 传输/账号 | TGCP 握手、盒子 HTTP 账号、CDN 指针、目录服、登录 | ✅ 已打通（2026-12-26） |
| 玩家状态 | 资源/货币/领主/势力/领地/任务状态/建筑列表/繁荣度 + 存档 + RootAttrNtf 下发 + 调试推送 | 🟡 存档、HUD、资源定时结算、升级扣费、时代/征税/村民/仓库上限 buffer、**繁荣度（powerInfo.modulePower 1003）**已通；缺真实任务条件、英雄/部队状态等 |
| 内城 | 建筑渲染/交互面板、建筑升级/新建/加速/预约队列、资源产出、上限、村民、征收、时代升级、资源兑换、繁荣度 | 🟡 渲染/面板/`141` 升级（立即 + **普通排队升级实机，含城镇中心** + **预约升级实机：队列满→预约扣款→取消退款→自动晋升**）/`143` 新建/资源结算/`145` 完成（预约幂等应答）/`454` 加速/`929` 取消（预约实机退款）；**建造队列 UI 已对齐（Idle=0/Busy=1、type=1、type=72 预约槽、tmpLevel=待升级层数、显式 0 清除）**；**升级费用/时长由 `CityBuildingLevelUpConfData` base + story-1004 `_merge` 生效表驱动（427 行、覆盖 342 行，`server/building_levelup.json`）并校验 `needBuildingPower` 繁荣度门槛（TC Lv15→16=90万×3/166,815s/220,000）**；征税（含免费）、训练村民、升级时代（**时代 4 全盛时代已达成**）、资源兑换（含每日额度）、资源上限（**第十五轮改为配置驱动 buff 1252**：Lv10=180万、Lv12=250万、Lv14=400万、Lv15=**600万**、Lv16=700万；HUD 实机 `120万/600万`）、**繁荣度（沙盒近似）**已实机验证；**城堡设施预约（`CQT_CastleTechResearchReady`）**、拆除、拍卖、精确繁荣度配置未完成；**第二十三轮（Round 20）建筑移动**：`CityMoveBuilding 149/150` 实机完成（剑士营拖拽确定 `(22,0,-16)→(36,-0.0009,-42)`，重启后持久化，截图 69–71）；**第二十四轮（Round 21）城堡设施研究**：`ResearchTech 202/203` 实机完成（后勤营 0→1→2→4；研究队列/倒计时进度/立刻升级 18 帝国币/计时完成/空闲刷新，截图 72–75；`server/castle_tech.json` 228 行/18 设施）；**第二十五轮（Round 22）城堡设施预约**：5 个 `CQT_CastleTechResearchReady(73)` 槽 + 事件 27 实机完成（预约排队中/取消退款/重启保留/预约中立刻升级/完成后自动晋升，截图 76–81）；**第二十六轮（Round 23）城堡设施效果接入**：英雄三维/编队出征上限/兵种攻防%/战斗引擎（实机+单测，截图 82–86，见 §25） |
| 任务 | 领奖、章节推进、条件判定、红点 | 🟡 简化为“每章首项任务可领奖”→`204/205`→进入下一章（26 章任务表已导出）；无真实条件判定，`itemArray` 为空；红点未实现 |
| 英雄/部队 | 英雄获得与养成、技能、编队、士兵训练/治疗、战力 | 🟡 **英雄列表/详情（第八轮）+ 编队保存（第九轮）+ 英雄槽解锁（第十一轮）+ 兵种/士兵编队闭环（第十二轮）+ 英雄属性沙盒下发（第十三轮）+ 英雄技能（第十七轮）**：英雄 `heroInfo(25)`/`sceneUserAttr.heroData(10)` 4 名（14/18/16/4）；`BatchSetPresetTeam 1423/1424` 实机保存；`UNLOCKHEROSLOTLIMIT=8025=3` 解锁三英雄卡；`marchSoliderLimitUp(10)=8000`→带兵上限 24,000；真实兵种 ID（精锐剑士 101001003 等，库存 1500/800/800/800）；`property(19)` 四项属性 + `power(9)` 实机孙武 160/176/144/80；技能面板“已获得 8”。**第二十一轮（Round 18）士兵训练**：`SoldierTraining 155`（`{id=soldierID, number, buildingID}`）入队并扣 100 食物/人、`GatherTrainingSoldier 619/620`、`929` 取消按未训练比例退款、再次 155 追加；`server/soldier_train.json` 62 条可训练兵种（精锐剑士=100 食物/5s/剑士营 Lv10）；`cityEventSoldierTraining(3)` + `cityQueue` `CQT_ShieldTraining(5)` Busy；`BUFFER_ID_ARMY_TRAININGCAPACITY=3012` 等屯兵上限 buffer；tick 每 5s 入账；**实机**：剑士营→训练面板 2100/21万/02:55:00 → 点击后食物 150万→129万、已有数量 1500→1507→…→1530。⚠️ 训练面板进行中状态/取消按钮未切换显示（客户端未识别进行中队列 UI；队列/取消/追加以服务端+单测验证）；士兵治疗、其它兵营实机、英雄升级/升星/天赋仍未实现；真实基础属性/天赋/技能点在 AOEPBIN（`HeroConfigData`/`HeroTalentConfData` 未解密）；**第二十六轮（Round 23）城堡设施效果**：英雄 `property(19)` 叠加设施三维（孙武 160/176/144→163/179/147、曹操 156/171.6/140.4→159/174.6/143.4），`marchSoliderLimitUp(10)` 叠加 6001 部队出征上限（每名英雄 8000→10000，编队上限 24,000→30,000，实机）；**第二十七轮（Round 24）训练面板进行中 UI**：建筑 `occupiedQueueIds(8)` 补发后面板显示“训练中 2100 / 剩余时间 02:54:55 / 进度条 / 已有数量 1500 / ✕取消 / 加速”，实机取消 929 退款与完成入账（见 §26）；**第二十八轮（Round 25）英雄属性点**：`HeroAddAttr 1006` 四维绝对计数加点（孙武 武力+3/守备+2/摧城+1 → 163/178/144/81 实机）、`ResetHeroAttr 1040` 洗点 20 帝国币返还全部点数（恢复 160/176/144/80、币 215269→215249 实机）、`GetHeroProperty 1478→1479` propertyMap（见 §27）；**第二十九轮（Round 26）道具背包+英雄进阶/技能升阶**：`userAttr.itemInfo(67)` 道具背包；`HeroStarUp 246/247` 曹操 4★→5★ 消耗曹操信物×2（四维 156/171.6/140.4/78→160/176/144/80、满阶，实机）；`HeroSkillStageUp 1026/1027` 避芒击惰 1→2→3 阶（消耗信物 22065×2、3 红★，实机）；技能装配 1018/1020/1842 协议已实现（客户端第三槽显示未实机，见 §28）；**第三十轮（Round 27）邮件系统**：`SyncMailListNtf 182`（登录推送 3 封初始邮件 unread=3）、列表 170/1554、已读 137、领奖 510（木材/食物 +3000、训练加速 ×2，实机）、一键读取 508、一键删除 512、删除 172，`SyncMailStatusNtf 1428`/`DeletedMailListNtf 689`；战报邮件 `type=3` 在战争页签显示“胜利 / 与资源地守军·一队”（见 §29）；**第三十一轮（Round 28）战报邮件详情**：`ReadMail_S2C.extraData.continueBattle`（`MailExtraContinueBattle`+`BattleSubReportSummaryInfo`+`BattleReportStatistics`+`BattleReportAnalysis` id=3“大获全胜/横扫敌军”），实机右侧战报卡（领主 vs 资源地守军·一队、总战力 -174/-1600、战损比 1:9.2、精锐剑士 1500 阵亡 61/重伤 56/轻伤 57/剩余 1326、守军 1600 阵亡 560/重伤 520/轻伤 520/剩余 0，截图 113–114）；`BattleSideInfo` 按客户端 `common_battle.pb` 真实结构修正（见 §30）；**第三十二轮（Round 29）邮件收藏**：`CollectMail 514/515`（`{1:opType, 2:type packed, 3:id packed}`）+ 收藏页签（`mails_for_tab(tab=5)` 按 `collected` 过滤、`1428.collectStatus`），实机收藏/取消收藏（截图 115–117）；另完成任务条件/治疗房舍/训练加速三项调研（负结果，见 §31）（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §143）（历史记录；R149：装备锻造已实机闭环，见 §145） |
| 大地图/行军 | 世界场景实体同步、资源地、蛮族、城池、行军、采集、占领、迁城 | ⬜ **第二十轮（Round 17）进展：地图 bytes 已可加载，剩余缺 Android 版世界场景 bundle**。从本机 PC 参考客户端取得 `bytes_story/story_1004` 的 21 个地图字节（`ManorLineEdgeInfo.bin` 3.2MB、`MapGridInformation/MapGridExtraInformation/WildObstacleBytes` 各 6.25MB、`ResLandConfDataBytes.bin` 7.0MB、`ViewTreeInfoBytes.bin` 14.3MB、`TreeGridConfBits.bin` 等）并推入模拟器 IFS（`scripts/stage-world-bytes.ps1`）；重启后 `资源文件不存在 bytes/*` 与 `Cant get story file` 报错全部消失，世界入口不再崩溃，客户端继续请求 `bundle/environment/world/s1004/worldtile/p_world.prefab.k`。PC 端 `main-win-hd-china/bundle/environment/world/s1004`（290 文件/169MB）经临时改写 `AbListFbBin_Split.bin` 大小后仍被 Unity 拒绝：`not built with the right version or build target`（Windows 目标）。**剩余阻塞 = Android 目标 `main-android-hd/bundle/environment/world/s1004/*`（及可能的故事专属 effects/building bundle）**；之后才可继续世界实体同步/行军协议（详见 §19） |
| 战斗/战报 | 野外/攻城/集结/副本战斗模拟、技能 Buff 引擎、战报生成与推送 | 🟡 **第十六轮（Round 13）战斗引擎核心落地**：`server/battle.py`（纯 Python/确定性随机种子）实现更新记录 R1–R9 规则：同秒同时行动与同秒全灭攻方负；增伤/减伤相加与 80% 上限/20% 保底；指挥技能第 1/2/3 秒、英雄 1/2/3 位轮流行動；准备技能 3 秒可被打断；主动/追击软保底；暴击/DoT 暴击/无视防御；普攻同秒合并；AoE 最多 N 目标与按敌分页（伤害/击杀/技能次数）；护盾先吸收；眩晕/沉默/治疗/Buff 按秒；撤离/回合上限=BATTLE_END；阵亡/重伤/轻伤拆分；经验按击杀比例分配；`BattleReport`+`to_dict()`；`tests/test_battle.py` 20 项（含 1 项沙盒队伍实战模拟）。⬜ 未接：世界/行军/攻城/集结协议、战报 Ntf/合并/分享/邮件、真实英雄技能配置（`HeroConfigData` AOEPBIN 未解；`CombatHeroSkillConf` 可读部分待接入）、技能具体数值/英雄专属机制 |
| 副本/玩法 | 新手战役、帝国军演、失落遗迹、海岛探索、巴别塔、全境远征、锋线护送、塔防等 | ⬜ 未开始 |
| 联盟/社交 | 联盟、领地、联盟建筑/科技/仓库、标记/邮件、分组聊天、名城 | ⬜ 未开始 |
| 商城/抽卡 | 商城、招募/卡池（含神策特选、赛季心愿、女帝卡池等）、活跃/签到 | ⬜ 未开始 |
| 配置解密 | `encrypt` 645 张、`AOEPBIN` 240 张、其余 1,095 张可读/半可读 | 🟡 `encrypt` 645 张已解（第十二轮，64 字节 XOR 密钥，`analysis/decrypt_pbin.py`→`decrypted_pbin/`）；`AOEPBIN` 240 张已逆向出 64 字节头 + AES-256-GCM + server token（`mgr.tba`）/HKDF 标签，密钥派生待续（内存 dump 未取得明文）；其余可读/半可读；story-1004 `_merge` 覆盖表（如 `CityBuildingLevelUpConfData_merge.pbin`，与 `specialLoad/...0313_merge.pbin`）于第十九轮确认并纳入导出（同为 encrypt/XOR 格式） |

## 1. 分阶段路线（单人可玩优先）

### M1 基础（已完成）
- 登录、自动跳过新手、出生州、进入内城、稳定心跳。
- 真实玩家存档与 HUD：资源/货币/势力、主线章节与任务条目、10 座内城建筑（坐标由服务端下发）。
- 建筑交互面板可打开；`CityUpgradeBuilding` 141/142、`CityCreateBuilding` 143/144 的 schema 已确认。
- 开发工具：`push_root_attr.flag` 热推送；`analysis/proto_dump.py` 查 1.28 消息；`ResTask.pb` 等配置描述可用于解表。

### M2 内城可玩（进行中，已完成第 1、2（普通队列 + 预约队列，含城镇中心）、3、5、6 部分）
1. ✅ **已实现并实机验证** `CityUpgradeBuilding_C2S_Msg(141)`：按 `buildingID` 定位；校验资源；扣木材/石料/黄金（自第十九轮起按 base + story-1004 `_merge` 生效表查目标等级行：城镇中心 Lv11=30万×3、Lv13=67万×3、Lv16=90万×3；磨坊 Lv10→11=9,000×3/1,573s；无配置行回退旧公式），并校验 `needBuildingPower`（繁荣度门槛：TC Lv13=67,000、Lv14=100,000、Lv15=150,000、Lv16=220,000，不足返回 `BUILDING_POWER_NOT_ENOUGH`）及“立即升级”的 18 帝国币（`CoinType CT_Silver=15`）；建筑 `level+1`；重算城堡等级/势力/战力；回 `142` 并推送 `RootAttrNtf`。实测：磨坊 Lv10→11、Lv11→12 面板与 HUD 资源同步更新。
2. ✅ 普通建造队列与**预约队列**均已实机跑通（第四、五、十九轮，含城镇中心）：`build_queue`、`start_building_upgrade`/`finish_due_queues`、`cityQueueInfo`（**2 个 `CQT_Building(1)` 槽，空闲 state=0，忙碌 state=1** + **5 个 `CQT_BuildingReady(72)` 预约槽**）+ `cityEventBuilding` + `cityEventBuildingReady(26)`、`tmpLevel`=**待升级层数**、`occupiedQueueId`、`141` 无立即完成走队列/队列满转入预约、`145` 完成/预约幂等应答、`454` 加速、`929` 取消（预约退款）、tick 到期升级并**自动晋升预约**。实机：伐木场 Lv10→11 与城镇中心 Lv12→13（扣 67万×3，时长 16:52:23）普通入队/完成；**第十九轮预约闭环**（TC 临时 Lv13→14，队列 2/2 满）：面板“预约升级”（75万×3、繁荣度 106,250/100,000、1天03:25:07）→ `141` → 服务端 `CityUpgradeBuilding(ready-queue)` 扣 75万×3 → “排队中”出现“城镇中心13级” → `929` 取消全额退款 → 重新预约 + 繁忙队列到期 → tick 自动晋升 TC 到“升级中”（`from_ready_id=101`、倒计时 1天03:24:23，合并配置时长 98,707s）。关键点：①空闲普通槽 `type` 必须为 1；②`tmpLevel` 是 `+N` 增量 1；③RootAttrNtf 为合并语义，完成后显式下发 0 值；④`cityQueue` 必须含 5 个 type-72 槽，否则 `maxReadyQueueNumber=0`、按钮只弹队列弹窗；⑤占用预约槽需 Busy+occupiedBuildingId 才能显示“排队中”；⑥预约事件 `endMillSec` 取远期（30 天），否则客户端反复发 `145`；⑦TC 升级要求繁荣度门槛（生效值 220,000 等）。**未做**：城堡设施预约（`CQT_CastleTechResearchReady`）、`454` 加速实机点按、普通队列取消实机点按。
3. ✅ 资源结算与上限：按 `rate×20/小时` 定时累加 `stockAmount`；**第十五轮起仓库上限改为配置驱动**：`CityBuildingLevelUpConfData.array(23)` 的建筑 buff 中 **1252=`BUFFER_ID_WAREHOUSE_LIMIT`** 给出城镇中心各等级上限（Lv10=180万、Lv11=200万、Lv12=250万、Lv13=300万、Lv14=400万、Lv15=**600万**、Lv16=700万…Lv20=1100万），`player_data.building_buff_values(201, level)[1252]` → `resource_cap()`，缺失时回退旧里程碑公式；`clientBufferCacheMap` 继续下发 `WOODSTORAGELIMIT=1276 / GRAINSTORAGELIMIT=1277 / STONESTORAGELIMIT=1278 / GOLDSTORAGELIMIT=1279 / WAREHOUSE_LIMIT=1252` = `resource_cap()`；实机 HUD 显示 `120万/600万`（Lv15）。每 30 秒推送 RootAttrNtf。铜币为 `RT_Copper` 资源 #7（1/小时）。产出速率仍未配置化（沙盒近似）。第十九轮确认建筑 buff 亦来自 base+story-1004 `_merge` 生效表（Lv15/Lv16 仓库上限仍为 600万/700万）。
4. 🟡 `CityCreateBuilding_C2S_Msg(143/144)` 已实现（新 id、位置、成本按配置 Lv1 行如民居 202=300 木，无配置行回退 50k×3、响应 `buildingID`+`delResourceID` 列表并推送），尚未在真实 UI 中触发验证；拆除/加速未实现；建筑移动 `149/150` 已于第二十三轮实机验证（见 §22）；城堡设施研究 `202/203` 已于第二十四轮实机验证（见 §23）。
5. 🟡 任务推进：已实现 `taskStatus/taskRewardStatus`、完成/进行中两套 `conditionGroup`、`GetTaskReward 204/205` 发奖（资源+银币/钻石）与章节链（`chapter_tasks.json` 26 章；章首任务默认可领奖，领奖后切下一章）；实机验证第1章→第2章→第3章与银币到账。**尚未**：真实任务条件判定（目前恒真）、奖励 `itemArray`（暂为空，无道具弹窗）、红点、章节标题热刷新、支线/日常/帝国委托。
6. 🟡 建筑面板其它动作（第三、四轮实机验证）：
   - ✅ 征税：`GetTaxBonus 1304/1305`（+100% 加成由 buffer 1330 下发）、`TaxCopper 1223/1224`（付费扣 30 帝国币，铜币 +8 入账资源 #7，客户端提示“铜币 x8”一致，`taxInfo.paidTaxCntToday` 递增，3 次/日后面板置灰）。**免费征税已实机验证**：buffer `DAILYFREETAXNUM=1331=3` 在面板打开前生效时显示 `免费征收(3/3)`，点击发 `1223 body 0801`（`isFree=true`）→ 铜币 +8、帝国币不变、次数 3/3→2/3；每日 3 次上限与跨天重置由服务端校验。若面板在补发 buffer 前已打开可能仍显示 0/0，重开面板/重登恢复。
   - ✅ 训练村民：`TrainingPeasant 448/449` + `cityQueueInfo.cityEventPeasantTraining`；上限 buffer `PEASANT_CAPACITY=1200=40`；实机 20/40 → 训练 20 人扣 200 食物、57 秒倒计时（剩余 20/20）→ 到期服务端 tick 入账 → 40/40。上限固定 40，民居升级提升上限未接入。
   - 🟡 升级时代：`CityAgeLevelUp 443/444`；时代 2→3 扣 60万木/石；实机触发后客户端播放缺失视频 `FR_Feudal_to_Castle_5500.mp4` 黑屏（重启客户端进入时代 3 新模型）；**时代 3→4 已实机走通**：城镇中心 Lv15 + 资源 270万 → 时代面板显示“全盛时代 IV”（260万木/石/金、TC 15/15 达标）→ `443` → 服务端扣 260万×3、`civil_age 3→4` → 重启客户端进入全盛时代（夜景新建筑、扩展菜单、HUD `/500万` 正常）；时代 3/4 会显示未实现模块占位浮层（城堡名字争夺/观战/托管战斗等）；**时代 5 超出客户端配置**：`civil_age=5` 时城市场景黑屏、时代 4 的下一级面板显示占位乱码，已回退 4；时代 4 下英雄卡槽曾锁，第十一轮已查明由 buffer `8025` 控制并解锁（见 §10）。
   - ✅ 资源兑换：`ResourceExchange 1229/1230`；`TRADEPROPORTION_PER=1328=1.0`（100%）、`DAILYTRADELIMIT=1329=10000`、`SPECIALDAILYTRADELIMIT=1334=5000`；实机木→石 3497 与 5 两笔按 1:1 成交（`1229 body 18a91b080110032000` / `1805080110032000`），HUD 与面板同步；服务端记录 `trade_used_today` 并下发 `cityInfo.failDailyTradeMargin(6)`，面板 **今日剩余成交量 10000→9995**；超额拒绝、跨天重置已实现并单测。
   - ✅ 繁荣度与城镇中心升级（第五轮）：`powerInfo(33).modulePower(2)` 下发 `{id:1003 GMI_CityBuildingManager, power:building_prosperity_total}`；面板“繁荣度”从 0 显示为 100,350/67,000（绿色达标）并出现升级按钮；城镇中心 Lv12→13 入队扣 67万×3、时长 16:52:23，完成后 Lv13、繁荣度 106,250、仓库上限 300万→400万、势力 2,625、战力 821,225。繁荣度按 `PROSPERITY_PER_LEVEL` 简化求和（城镇中心 5900/级等），客户端预览“下一级 +N”（TC Lv13→14 +7700）与服务端固定 5900/级存在近似差异，精确 `BuildingPowerConf` 待解包。
   - ⬜ 帝国报纸、城池增益、市集拍卖/移动、拆除建筑、精确繁荣度配置。
7. 验收：连续升级 2 座建筑并看到资源扣除与重启后保留 ✅；任务领奖与章节推进 ✅（第1→2→3章，银币 100000→100500）；城镇中心征税（含免费）/训练村民/升级时代/资源兑换实机闭环 ✅（截图 `docs/screenshots/19..29`、`35..37`）；**普通排队升级**实机闭环 ✅（伐木场 Lv10→11，截图 `docs/screenshots/30..34`；城镇中心 Lv12→13，截图 `docs/screenshots/41..44`）；**时代 3→4 全盛时代实机** ✅（截图 `docs/screenshots/49`、`50`）；**预约升级**（排队中列、取消退款、自动晋升）实机闭环 ✅（截图 `62..65`）。

### M3 英雄、技能与部队
1. 🟡 攻克配置：`HeroConfigData`/`CombatHeroSkillConf`/`SoldierConf` 等仍为 AES PBIN/AOEPBIN 未解密；**已用可读表绕过 ID 依赖**——`HeroFactionRecommend` 的 `RecommendHero.heroId` 给出真实英雄 ID（14/18/16/4/205/33…），`HeroFactionConf`/`HeroRecruitTotalPool`/`HeroShowConf` 等可读表辅助；`ResHero.pb` 给出 `HeroConfig`/`HeroLvConfig` 等字段名，后续解包属性/技能仍需要数据。
2. ✅🟡 英雄数据下发（第八轮实机）…**第十二轮（Round 9）**：①解密 `encrypt` 配置表（XOR 密钥 `stE87…` 来自 `global-metadata.dat`，`analysis/decrypt_pbin.py` 解出 645 张表），从 `SoldierConf_1.pbin` 得到真实兵种 ID：精锐剑士 `101001003`、见习枪兵 `102001001`、见习骑士 `103001001`、见习弓兵 `104001001`；②`userAttr.soldier(27)`/`sceneUserAttr.soldierData(3)` 使用真实兵种 ID 后编队库存显示正常（2,020 探测值验证 101001003；2031/2046/2061 对应其余三兵种）；③英雄补 `proto_Hero.marchSoliderLimitUp(10)=8000` 后客户端算出上限 **24,000**（3×8000），登录自动补兵并回写 `1423`（`soldierNum=2020`、`heroOwnerUid=101001003`），界面 `2,020/24,000`、负重 20,200；④实测切“见习弓兵”保存（`1423` field6=`104001001`、`soldierNum=800`）→ `800/24,000`、优秀 50%、负重 6400，重开面板保持；`−` 按钮每次减 1（800→798）；干净初始状态“精锐剑士 1,500/24,000、卓越 90%、负重 15,000”已实机。**未完成**：3D 模型占位（扩展资源包缺失）、基础属性 0.00（缺 `property(19)`/`attrPoint`/天赋）、`skillPoints=0`、士兵训练/治疗未实现；**第十七轮（Round 14）**：`userAttr.heroInfo.skill(13)` 与 `proto_Hero.skill(7)` 接入 8 个技能（ID 来自可读 `HeroFactionRecommend`：孙武 200016/200063、曹操 200065/200008、腓力四世 200064/200060、英雄4 200020/200074；经 `CombatHeroSkillConf_14`/`SkillDetail_*` 验证），技能面板实机“已获得 8”；技能升级/装配/天赋协议未实现；`AOEPBIN`（`HeroConfigData` 等）未解密；**第十三轮（Round 10）**：`proto_Hero.property(19)` 下发 武力/守备/谋略/摧城（HeroAttrType 1–4）+ `power(9)`，英雄面板孙武 20 级 5 星显示 160.00/176.00/144.00/80.00（原 0.00），成长值 (+0.97/+1.76/+2.15/+1.33) 由客户端配置显示；数值为沙盒公式 `base=40+5×level+4×star` 与 1.1/0.9/0.5 系数。AOEPBIN 已确认 64 字节头 + AES-256-GCM 与 server token，派生细节待续（见 §12）。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §143）（历史记录；R149：装备锻造已实机闭环，见 §145）
3. ✅🟡 编队（英雄+兵种+士兵数）已实机并持久化（`BatchSetPresetTeam 1423/1424` + buffer 8025=3 + `marchSoliderLimitUp(10)` + 真实 SoldierConfData 兵种 ID）；**第二十一轮士兵训练**：`SoldierTraining 155` → `soldier_train_queue`（`CQT_ShieldTraining=5`，`cityEventSoldierTraining(3)` + `cityQueue` Busy）→ tick 每 5 秒入账 → `soldier_counts`；`GatherTrainingSoldier 619/620`、`929` 取消按未训练比例退食物、二次 155 追加；`SoldierConfData` 导出 `server/soldier_train.json` 62 条（精锐剑士 100 食物/5s/剑士营 Lv10）；屯兵上限 buffer `3012=6000`（+1253/3013/3014/3015 沙盒值）后面板显示可训练数量 2100；实机面板训练 2100 扣 21 万食物、tick 入账 1507…1530、缩短队列后完成并清空队列（详见 §20）。⬜ 编队出征、英雄升级/升星/技能/属性、士兵治疗、训练加速实机、英雄战力计入总战力。
4. 招募/卡池（`AdvancedHeroRecruitPool` 等可读表已能给出英雄池与 ID）。
5. 验收：可编队、可训练士兵、英雄属性面板与战力真实变化。

### M4 大地图、行军与战斗（更新记录核心）
1. ⬜ 世界场景切换与实体同步（`cs_world.pb`/`new_cs_world.pb`/`cs_march.pb`）；资源地、蛮族、NPC 城、玩家城。**Round 17**：地图 bytes 已可从 PC 参考客户端补齐并成功加载（世界入口不再崩溃）；缺 **Android 版** `bundle/environment/world/s1004/*` 世界场景 bundle（PC 端为 Windows 目标不可用），需完整 Android CDN 镜像或自建 bundle 后才能继续。
2. 行军、采集、占领、回城、迁城、驻防；`MarchDetail` 与战报协议（`cs_battle.pb`、`common_battle.pb`）。
3. 🟡 战斗引擎核心：`server/battle.py` 已实现更新记录 R1–R9 规则与 20 项单测（见 §2/§15）；⬜ 接入英雄/技能真实配置、战报协议。
4. 🟡 战报数据：引擎内已生成多敌军分页（伤害/击杀/技能次数/普攻）、战损/杀敌/治疗/护盾/时间线，`BattleReport.to_dict()` 可序列化；⬜ 战报协议 Ntf、合并战报、分享/邮件。
5. 验收：出征资源地/蛮族，产生战报；撤回得到“战斗结束”；战报统计与规则测试一致。

### M5 玩法与运营系统
- 新手战役/帝国军演/失落遗迹/海岛探索/巴别塔/全境远征/锋线护送/名城与联盟建筑（按更新记录逐项）。
- 帝国委托、日常/周常、挑战任务、成就与红点。
- 商城、活跃活动、卡池补开（神策特选、赛季心愿、天剑/天枪/天骑礼包、女帝卡池）与开服时间轴（11 月 30 日）。
- 联盟/分组/标记/邮件/仓库、名城攻防、飞艇等（可先做单机模拟版）。

## 2. 更新记录逐项对照

### A. 战斗表现与结算规则

| 更新记录条目 | 规则要点 | 目标实现 | 状态 |
|---|---|---|---|
| 内城资源点/巴别塔/军演战斗状态、主将技显示 | 战斗状态、怒气、技能图标、主将技自动释放均表现正常 | 战斗回放/战报 Ntf；客户端侧已由 APK 自带 1.28 资源 | ⬜（依赖 M4） |
| 刘彻/折锋护盾显示 | 护盾生效并同步：层数图标、`汉祚无疆 xN`、护盾特效、血条蓝色护盾段 | 战斗引擎护盾 Buff + 回放事件 | ⬜ |
| SP 吕布/虓虎吕布单挑面板与特效 | 阵前决斗/对决正常显示 | 技能效果与战斗事件 | ⬜ |
| 虞姬突袭冲锋/孙权绝尘只对玩家部队生效 | 对蛮族 NPC 不冲锋（官服一致） | 目标类型判定 | ⬜ |
| 两队守军同时集火；支持第 2、3 支部队加入野外战斗 | 多守军/多攻方同一战场 | 战场管理器（多部队加入/脱离） | ⬜ |
| 受到伤害降低上限 80%；敌方“造成伤害降低”同样有上限；同类增益触发次数限制 | 多减伤不再叠加到 >100%；同阵容正常战损 | 属性引擎：加法区间 + 上限 | ⬜ |
| 中途撤离/改道/拉开＝“战斗结束”，不算失败；打满回合双方“战斗结束” | 新增结果类型；撤离前伤亡照常结算；多守军领地不误报“大获全胜” | 战斗结果枚举 + 结算 | ⬜ |
| 范围技能命中最多 N 支正在交战敌军，战报按敌分别显示；单体仍只打主目标 | 约 1/3 群伤主将技与部分群伤被动；甄姬碎寒扩散、兵种技生效 | 目标选择器 + 战报分页 | ⬜ |
| 军演实时战斗，可切主目标，全波次显示兵力 | 全波次敌人 | 军演战场 | ⬜ |
| 多守军领地 0 伤害统计错误 | 按目标分别统计、各页相加=总伤害 | 伤害统计 | ⬜ |
| 双方每秒同时行动；同秒全军覆没判进攻方失败 | 去除先手依赖 | 战斗循环（tick 秒） | ⬜ |
| 控制/增益/减益持续秒数按描述 | Buff 计时 | Buff 引擎 | ⬜ |
| “准备”类技能 3 秒后释放，沉默/眩晕/目标被击败打断 | 准备条与打断 | 技能施放状态机 | ⬜ |
| 指挥技能在第 1/2/3 秒首次释放（三英雄各对应） | 指挥型技能时序 | 技能时序 | ⬜ |
| 主动/追击技能概率稳定化（连败补偿/刚发动后降低，描述概率不变） | 伪随机/冷却 | 技能发动率模型 | ⬜ |
| 伤害提升与降低改为相加后结算（30% 增与 30% 减互相抵消） | 原为乘法 91% | 伤害公式 | ⬜ |
| 无视防御计算修正；普攻同秒合并显示；持续伤害可暴击（催心绝脉等）显示暴击 | 公式与显示 | 伤害公式/战报 | ⬜ |
| 6 秒内切目标保留状态与冷却；攻击范围内无敌人怒气 -10%/秒；击败最后敌人后新战斗清状态、怒气 -18%/秒、技能间隔继续 | 目标切换/怒气规则 | 战斗状态机 | ⬜ |
| 范围技能命中待命/行军/占领/交战中的敌军；被波及不反击、各一封战报；行军中被攻击继续行军；战斗后行军速度仅战斗中生效 | 大世界多部队交互 | 世界战斗系统 | ⬜ |
| 箭塔对未战斗过部队无伤害；新手保护免雷云/弩炮等；占领兵力耗尽立即溃退回城并释放地块；目标丢失提示 | 攻城器械/保护/溃退 | 世界战斗系统 | ⬜ |
| 野外战斗取消 5 分钟上限，直到一方溃败/主动撤退；蛮族守军追击一段；脱离接触 6 秒结束 | 野外战斗生命周期 | 战场管理器 | ⬜ |
| 多攻城/集结/驻防/援军/战报合并/逐回合刷新/攻守结算 | 见“第二部分”“野外战斗”公告 | 攻城与集结系统 | ⬜ |
| 经验按实际击杀比例分配；集结各拿自己一份；经验池校准；50 级封顶不溢出 | 经验结算 | 战报结算 | ⬜ |

### B. 英雄与技能（节选，均需 M3 配置 + M4 技能引擎）

| 更新记录条目 | 状态 |
|---|---|
| 小乔恩泽庇护/芈月狂怒血脉/姬发恃武兴邦接入活动与赛季被动，战报中体现 | ⬜ |
| 陆逊火烧连营补易燃/引燃，周瑜、鲁肃同类；修正“X 伤害提升”识别 | ⬜ |
| 嬴政焰锁江流/都督类技能连击强袭按官服判定 | ⬜ |
| 坐骑加成单独显示、战报按英雄分组；臻藏皮肤头像/部队显示；大地图部队位置与行军同步 | ⬜ |
| 张良/扁鹊主将技群攻；26 名英雄主将技效果修正；张良明哲养气 | ⬜ |
| 同一技能两个同类数值同时生效（关羽/刘彻/李牧/李靖/卓文君/女帝/甄姬等） | ⬜ |
| 额外普攻按完整普攻计算并计入战报（吕布/李牧/吕玲绮/碎旌饮沙） | ⬜ |
| 坐骑技能“普攻伤害/追击触发概率/武力谋略技能伤害/全队减伤”实际生效 | ⬜ |
| 技能释放设置开关生效（孙权/刘彻/霍去病/虞姬） | ⬜ |
| 马超锦将天威、马云禄乘云势起、尉迟恭/周瑜/黄月英易伤、姬发、平阳昭公主回怒、花木兰、御阵斗敌、李广/穆罕默德二世/列奥尼达/赵云/查理曼/王翦/狄仁杰/勾践/李靖、钟无艳/夏侯惇/廉颇、夫差/理查一世、项楚/弗德里希、聚势、败逃 等逐条技能修正 | ⬜ |
| SP 吕布踏霄摧陷/萨拉丁以一退三、霍去病/孙权/虞姬冲锋、虞姬别君吟、花木兰等 | ⬜ |
| 女帝卡池、神策特选、赛季心愿、天剑/天枪/天骑礼包 | ⬜ |

### C. 建筑与内城

| 更新记录条目 | 规则要点 | 状态 |
|---|---|---|
| 征兵/治疗期间可升级建筑；学院研究不可 | 队列互斥规则 | ⬜ |
| 建筑与城堡设施各可预约 5 个升级 | 预约队列（`CQT_BuildingReady=72`，`cityEventBuildingReady`） | 🟡 **建筑预约已实机**（5 个预约槽 + 事件 26、141 入预约、929 取消退款、tick 自动晋升；Round 16，截图 62–65）；城堡设施预约（`CQT_CastleTechResearchReady`）未做 |
| 城镇大厅/名城内建造地基、联盟发展类建筑 | 大地图建造 | ⬜ |
| 蛮兵营寨随主城迁移；已迁城玩家登录自动修正 | 位置同步 | ⬜ |
| 多支部队采集状态分别显示；终止采集按比例返还资源 | 采集队列 | ⬜ |
| 有伤兵未治疗时建筑/兵营升级限制（后续已修复为不限制） | 队列校验 | ⬜ |
| 帝国委托击败普通蛮族进度/额外奖励；日常/挑战/委托/成就红点 | 任务与红点 | ⬜ |
| 旅店升级仅提高人气上限与恢复量（正常设定） | 数值规则 | ⬜ |

### D. 大地图、行军、名城与联盟

| 更新记录条目 | 状态 |
|---|---|
| 缩放可见其他玩家队伍/城池/名城；部队画面卡住与实际位置同步 | ⬜ |
| 野外战败部队自动回城保护；撤回/改道；战斗后回城开关失效问题修复（默认勾选） | ⬜ |
| 行军加成显示为“个性装扮”，出征预览包含；坐骑/装备加成分列 | ⬜ |
| 行军停滞自动检测与纠正；行军时间向下取整；进攻途中目标迁城/侦察返回 | ⬜ |
| 5 级城墙实体：名城城墙内不刷野怪、必须从城门进入、城门归属判定 | ⬜ |
| 锋线护送：响马/怪物攻击马车、陆路距离、波次难度、交战响马打完再撤离 | ⬜ |
| 富矿存续/刷新/产量规则；铜矿富矿产量（按配置）；高级城周边富矿 | ⬜ |
| 名城攻城：集结车/成员逐回合兵力刷新、分别计算伤害、士气（仅本联盟完好建筑）、城门重建 12 小时、系统建筑燃烧 | ⬜ |
| 联盟领地/资源田/仓库产出来源、科技缩短、箭塔/投石车/奇迹建造范围、失去名城刷新 | ⬜ |
| 联盟标记/群组聊天/联盟邮件/主动技能/退出联盟与部队自动回城、战斗中不可退出 | ⬜ |
| 全境远征首领、联盟艇坞、烽火台预警、观星诸葛亮副将等 | ⬜ |

### E. 副本与其它

| 更新记录条目 | 状态 |
|---|---|
| 军演跳过结算、失落遗迹/海岛探索跳过与结算、自动战斗 | ⬜ |
| 帝国军演第 3/4 编队、预编编队同步 | ⬜ |
| 活跃活动/卡池时间轴（开服 11 月 30 日）/荣耀之路 | ⬜ |
| 武将语音资源约 196MB（客户端下载）、红点/界面项 | ⬜（客户端资源/界面为主） |

> 注：表中“⬜”表示尚未实现，不是已修复或已忽略。每完成一项会在本表更新为 ✅ 并补对应自动化测试/实机截图。

## 3. 配置表解密（M3/M4 的前置）

客户端 `assets/res/main/protobuf/cfg/pbin/` 共 1,980 张表：

| 格式 | 数量 | 例子 | 计划 |
|---|---|---|---|
| `com.tencent.nk.xlsRes.table_X`（明文 protobuf 行） | 793 | MainTaskConf、MainChapterConf、AdvancedHeroRecruitPool、BigWorldProvinceConfData | ✅ 已有解析方式（`Res*.pb` 描述给出字段名/类型） |
| `encrypt`（XOR 流） | 645 | SoldierConf 三分片、MiscConf、CityBuildingBasicConfData、CityBuildingLevelUpConfData、TextClientzh_CN 等 | ✅ **第十二轮已攻克**：`b"encrypt"` 魔数 + 64 字节 ASCII 密钥 XOR（密钥 `stE87SXqBEYf2PA4qsvSeKbXuRVuP9qAOXp1SJiCOmGs813LYWz5RHe3uv0AlyZs` 位于 `global-metadata.dat`）；`analysis/decrypt_pbin.py` 一键解密到 `analysis/decrypted_pbin/`（645 张，19.5MB） |
| `AOEPBIN` | 240 | HeroConfigData、HeroTalentConfData、HeroAddAttrStrategyConf、部分 CombatHeroSkillConf 等 | 🟡 **第十三轮逆向进展**：64 字节头（`AOEPBIN\0`、version/container/flags、headerSize=64、keyId=2、metadataLen、明文长度、密文长度=明文+16 tag、16 字节 FileSalt）+ **AES-256-GCM** 密文；客户端 `mgr.tba` 硬编码 **server token** `2|ealgJkXndd0644pr62YuwHkv0YzD8/Uh66I4HK/XqwU=`（32 字节）；元数据含 `AOE-PBIN-SERVER-ROOT-v1`/`AOE-PBIN-AESGCM-v1`/`AOE-PBIN-AAD-v1`、`PbinKeyDerivation.{DeriveServerBaseKey,DeriveBaseKey,DeriveFileKey,Hkdf}`；常见 HKDF+GCM 组合未命中，待从 IL2CPP 侧确认派生 |
| 其它/变体（story 覆盖、多文明等） | 302 | `_replace`、`_stream`、`_c1` 等 | 按需解析 |

已确认可直接利用的数据：
- `MainTaskConf` / `MainChapterConf`（章节与主线 ID/章节映射；序章/第 1 章任务 110010/111000/112000）
- `MainSubTaskConf`（子任务与条件配置）
- `BigWorldProvinceConfData`（10 个出生州 ID 1..10 与坐标等）
- `AdvancedHeroRecruitPool` 等招募池表（英雄池与 ID）
- `CityElementType` 等枚举（建筑/场景类型）
- `Res*.pb` 描述文件给出所有配置表字段名与类型（例如 `ResTask.pb` 中 `MainTaskConf{id, taskName, chapterId, common, clientClick, clientType}`），可用于解包后的结构校验。

## 4. 每次迭代的验收方式

1. **协议/规则单元测试**：`python -m unittest discover -s server\tests -v`（当前 64 项，新增规则必须带测试）。
2. **实机验证**：`start-server-background.cmd` + `scripts\adb-connect.ps1`；客户端日志出现对应 `ORIGINAL_*` 或界面变化，`server\logs\server.log` 出现对应 C2S/S2C。
3. **热迭代**：修改 `server/data/players/player-<uid>.json` 后写 `server/data/push_root_attr.flag`，无需重启客户端即可观察 HUD/面板变化。
4. 每个更新记录条目完成后在本文档标记并附证据（日志行/截图路径/测试名）。

## 5. 实机验收证据（2026-12-27 第五轮 / Round 3）

| 动作 | 客户端请求/日志 | 服务端结果 | 截图 |
|---|---|---|---|
| 征税加成 | `GetTaxBonus 1304` → `1305` 四项 double | buffer `ADDTAX_PER=1330=1.0`，面板显示 +100.00%、征收可获得 8 | `19-tax-panel-bonus.png` |
| 征税 | 确认框“是否消耗 30 帝国币？”→ `TaxCopper 1223 body 0800` | 铜币资源 #7 `+8`、`paidTaxCntToday=1`、银币 `100500→100470`；`taxInfo={1:0,2:1,3:0,4:1,5:0}` | `20-tax-copper-reward.png` |
| 训练村民 | `TrainingPeasant 448 body 0814`（cnt=20） | 食物 `-200`，`cityEventPeasantTraining` `{total:20,finish:0,start,end}`；57 秒后 `peasant_bonus 0→20`（`peasantCnt 20→40`） | `22-peasant-training-countdown.png`、`23-peasant-training-done.png` |
| 升级时代 | `CityAgeLevelUp 443`（空 body） | 木/石各 `-600000`，`civil_age 2→3`，回 `444 + RootAttrNtf`；日志 `CityAgeLevelUp civil_age 2 -> 3`；重登后时代 3 新模型与新面板 | `24-age-upgrade-panel.png`、`25-age3-next-requirements.png`、`26-age3-city-resource-caps.png` |
| 仓库上限 | HUD 资源条 | `clientBufferCacheMap` 存储上限 184万；HUD `90.2万/184万`、`150万/184万`、`90.9万/184万`、`150万/184万` | `26-age3-city-resource-caps.png` |
| 资源兑换 | 滑块 3497 → 确认 → `ResourceExchange 1229 body 18a91b080110032000` | `ResourceExchange 1 -> 3 amount=3497`，木 `905612→902115`、石 `905612→909109`，回 `1230 + RootAttrNtf` | `27-market-exchange.png`、`28-exchange-confirm.png`、`29-exchange-done.png` |

> 失败尝试与修正记录：①最初铜币记在 `money.coin[CT_Copper=2]`，HUD 不显示——改为 `RT_Copper` 资源 #7 后 HUD/征税面板正常；②征税奖励曾按 1200/小时发 9600，与客户端提示 x4 不一致——按面板公式校准为 1/小时×4h×(1+100%)=8，提示 x8 一致；③资源兑换二次确认框“超过仓库上限”会把数量重置为 0 导致 `resourceError`——下发 `*STORAGELIMIT` 后解决；④4 次服务重启后客户端均自动重连并重新拉取 RootAttrNtf。

## 6. 实机验收证据（2026-12-27 第六轮 / Round 4）

| 动作 | 客户端请求/日志 | 服务端结果 | 截图 |
|---|---|---|---|
| 队列 UI 对齐 | 伐木场升级面板：提示“建造队列已满”消失，按钮由“预约升级”变为可用的“升级（00:26:13）” | `cityQueue` 空闲槽位 `type=1(CQT_Building), state=0(Idle)`；忙碌 `state=1(Busy)`；`tmpLevel`=待升级层数 | `30-queue-available.png` |
| 建造菜单 | 建造（Menu_EntityBuild）显示“升级中/排队中”两列，两个槽位均“空闲中”；城市左下角队列计数 `0/2` | `cityQueueInfo.cityQueue` 2 个空闲槽位 + `BUFFER_ID_CITYEXTRABUILDINGQUEUE=10003700=2.0` | `31-queue-build-menu-idle.png` |
| 普通排队升级 | 点击“升级”→ `CityUpgradeBuilding 141 body 08051000`（buildingID=5，无 isOneClickFinish） | 入队：`queue=[{queue_id:1,building_id:5,target_level:11,end≈now+26:13}]`，扣木/石/金各 9000；回 `142+RootAttrNtf`；面板 `10+1 ▶ 11+1`、队列计数 `1/2` | `32-queue-busy-1of2.png`、`33-queue-in-progress-10plus1.png` |
| 队列到期完成 | 将 end 缩短至 now+10s 并推送；tick 到期完成并推送 `RootAttrNtf`（显式 `tmpLevel=0/occupiedQueueId=0`） | 伐木场 `level 10→11`、`build_queue=[]`、槽位回到 `state=0`；面板 `11 ▶ 12`、队列计数 `0/2`、势力 2,575→2,600、战力 813,880 | `34-queue-complete-11.png`、`38-city-queue-idle-250w.png`、`39-profile-power.png` |
| 免费征税 | 打开面板 `免费征收(3/3)` → 点击 → `TaxCopper 1223 body 0801`（`isFree=true`） | 铜币资源 #7 `215259→215267 (+8)`，银币保持 `100440`，`free_tax_today 0→1`、`total_tax_cnt 0→1`；面板 `免费征收(2/3)`、提示“铜币 x8” | `35-free-tax-3of3.png`、`36-free-tax-2of3.png` |
| 交易每日额度 | `ResourceExchange 1229 body 1805080110032000`（木→石 5） | `ResourceExchange 1 -> 3 amount=5 special=False used_today=5/10000`；`cityInfo.failDailyTradeMargin=5`；面板“今日剩余成交量 10000→9995” | `37-trade-remaining-9995.png` |
| 仓库上限校准 | 城镇中心升级面板显示“仓库上限 250万→300万”；HUD 资源条 | `resource_cap = 500,000×(城镇中心等级−7)` → Lv12=250万；`*STORAGELIMIT/WAREHOUSE_LIMIT` buffer 更新为 2,500,000；HUD `89.5万/250万` 等 | `38-city-queue-idle-250w.png` |
| 伐木场扣费对齐 | 伐木场 Lv10→11 面板显示 5340 木 / 1.08万 石 / 1.08万 金 | `upgrade_cost(204, Lv10)` 按客户端显示返回 `{1:5340, 3:10800, 4:10800}`（此前入队的一笔按旧值 9000×3 扣除） | `30-queue-available.png`、`33-queue-in-progress-10plus1.png` |

> 队列对齐的失败尝试与结论：①最初把空闲槽位 `type` 设为 0、`state` 猜为 1/2，客户端始终“建造队列已满”——`RefreshQueueInfo` 只统计 `type==CQT_Building(1)` 的槽位，空闲槽位 type=0 导致 `maxQueueNumber=0`（0>=0 判满）；②`tmpLevel` 先发目标等级 11，面板显示 `10+11 ▶ 11+11`，改为待升级层数 1 后显示 `10+1 ▶ 11+1`；③队列完成后客户端仍残留 `+1`，因 RootAttrNtf 对缺席字段按合并处理，显式下发 `tmpLevel=0/occupiedQueueId=0` 后恢复 `11 ▶ 12`；④队列首次推送后客户端先弹“伐木场升级完成”并显示 `10+1`，实际等级在 tick 到期前仍为 Lv10（服务端 `build_queue` 仍挂起），到期后才变 Lv11。
>
> 其它修正：仓库上限此前按 `160万+2万×等级`（Lv12=184万）估算，与客户端城镇中心面板 250万→300万 不符，第四轮改为 `500,000×(等级−7)` 并更新 buffer；`DAILYFREETAXNUM=1331` 在打开征税面板前下发才会显示 3/3（面板先开后热补 buffer 仍显示 0/0，重开/重登恢复）；资源每 30 秒的结算推送会让交易所滑块重置为 0，需设定数量后立刻点“交易”（属客户端 UI 行为）。

## 7. 实机验收证据（2026-12-27 第七轮 / Round 5）

| 动作 | 客户端请求/日志 | 服务端结果 | 截图 |
|---|---|---|---|
| 繁荣度定位 | 城镇中心升级面板“繁荣度 0/67,000”，升级按钮缺失 | 先验证 `powerInfo.buildingPower.level=70000` 无效；改为 `powerInfo.modulePower(2)` 条目 `{id:1003(GMI_CityBuildingManager), power:70000}` → 面板显示 **70000/67,000**（绿色）、“繁荣度 70000 +5900”，底部出现“立即升级/升级（16:52:23）” | `40-prosperity-70000.png` |
| 繁荣度计算 | 面板“繁荣度 100350 +5900”“繁荣度 100,350/67,000” | `building_prosperity_total()` 按建筑求和（TC Lv12 70800 + 城堡 13000 + 磨坊 3520 + 伐木场 1430 + 采石场 3200 + 兵营 3200 + 民居/农田/仓库/市集各 1300 = 100,350） | `41-prosperity-tc-ready.png` |
| 城镇中心排队 | 点击“升级”→ `CityUpgradeBuilding 141 body 08011000`（buildingID=1，无 isOneClickFinish） | 入队：`queue=[{queue_id:2,building_id:1,target_level:13,start,end=now+60,743s}]`，扣 `{1:670000,3:670000,4:670000}`（HUD 木 89.6万→22.6万、石 90.3万→23.3万、金 149万→82.9万）；回 `142+RootAttrNtf`；面板 `12+1 ▶ 13+1`、仓库上限 `250万+50万 ▶ 300万+50万`、领地/建造上限同步 `+1/+2` | `42-tc-queue-12plus1.png` |
| 城镇中心到期完成 | 将 end 缩短至 now+8s 并推送；tick 到期完成并推送 `RootAttrNtf`（显式 `tmpLevel=0`） | 城镇中心 `level 12→13`、`castle_level=13`、`build_queue=[]`、`building_power=106250`、`power=821225`、`territory_power=2625`；面板 `13 ▶ 14`、繁荣度 106,250、仓库上限 `300万 ▶ 400万`、资源需求 75万×3（木材不足置灰）；HUD `22.6万/300万`、`150万/300万`、`23.3万/300万`、`83万/300万` | `43-tc-lv13-prosperity.png`、`44-city-lv13-300w.png` |
| 仓库上限里程碑 | 城镇中心面板显示 Lv12→13 “仓库上限 250万→300万”、Lv13→14 “300万→400万” | `resource_cap` 更新为 Lv12=250万、Lv13=300万、Lv14=400万；Lv13 HUD 上限 `/300万` 与客户端一致 | `43-tc-lv13-prosperity.png`、`44-city-lv13-300w.png` |

> 失败尝试与结论：①最初把繁荣度写到 `powerInfo.buildingPower.level`，面板仍为 0——逆向客户端字符串确认 `GetBuildingTotalPower()` 读的是 `powerInfo.modulePower` 中 `GMI_CityBuildingManager(1003)` 的 `power`，改发 `modulePower` 后即刻生效；②城镇中心升级面板曾因繁荣度 0 不显示按钮，且点击“升级”坐标需落在按钮中心（y≈476）否则只关闭菜单；③城镇中心 `升级` 按钮在队列可用时叫“升级”，在满队列时才变“预约升级”并打开 `PopupBox_EntityLevelupQueue`；预约队列数据结构已确认（`cityEventBuildingReady(26)` / `CQT_BuildingReady=72`），留待第六轮实现；④城镇中心升级后沙盒资源按测试服惯例补回（120万木/石/金、150万食），HUD 与存档一致（`x/300万`）。

## 8. 实机验收证据（2026-12-27 第八轮 / Round 6）

| 动作 | 客户端表现 | 服务端/协议 | 截图 |
|---|---|---|---|
| 英雄 ID 探明 | 英雄面板只显示默认预览英雄“安德莉娅 1级 5星”（无可控数据） | 先用 1001 段（实为 `HeroFactionConf`/`HeroFactionRecommend` 的推荐组 ID）下发，客户端忽略；解析 `ResHero.pb` 与可读 `HeroFactionRecommend`：`RecommendHero{1:heroId, 2:skillId[], 3:horseId}` 中 `heroId` 为 14/18/16/4/205/33…，行 ID 1001 只是推荐组 | `46-hero-panel-owned.png` 对比历史 `analysis/r6_h5.png` |
| 英雄数据下发 | 英雄面板左侧 4 名已拥有英雄（等级 20/20/15/10、星级 5/4/3/2）；首位 **孙武**，20 级 5 星、体力 180/180、领兵 8000，技能“上兵伐谋/兵者诡道”；中央显示“英雄资源还未下载完毕，待扩展包下载完成后即可显示对应的英雄” | `userAttr.heroInfo(25).heroData` 4 条 `proto_Hero{id,level,starLevel,exp}` + `skillPoints=0`；`sceneUserAttr.heroData(10)` 同步 4 条；英雄 ID `[14,18,16,4]` 来自 `HeroFactionRecommend` | `46-hero-panel-owned.png` |
| 编队数据 | 部队编辑面板“保存”由灰变黄可用，底部两个队伍槽出现红点；三个英雄卡槽仍为锁定（点击提示“该英雄槽位尚未解锁，请前往升级至全盛时代解锁”） | `sceneUserAttr.presetTeam(15)`：`teamCnt=3` + 队伍 id=1“主力部队” heroes `[14,18,16]`，`soldierNum=0/soldierId=0/maxSoliderNum=0`；`soldierData/soldier` 尚未下发 | `47-formation-presetteam.png`、`48-formation-slot-locked.png` |
| 英雄面板数据来源验证 | 错误 ID（1001 段）时重开面板/重启客户端均仍为预览英雄；改为 14/18/16/4 后重启客户端重新登录，英雄面板即显示已拥有英雄 | `getSortedHeroDataList` 读 `userAttr:query("heroInfo").heroData`；`GetPresetTeamDatas`/`teamCnt` 驱动编队；客户端对英雄数据有登录期缓存，重登最可靠 | — |

> 失败尝试与结论：①误把 `HeroFactionConf.field5`/`HeroFactionRecommend.id`（1001 段）当英雄 ID，下发 4 条后英雄面板毫无变化；通过 `ResHero.pb` 描述符确认 `RecommendHero.heroId` 才是英雄 ID，真实值是小整数 14/18/16/4 等，换用后立即生效。②编队英雄槽位锁定并非 presetTeam 缺失——下发 `teamCnt=3` 后保存可用但槽位仍提示需“全盛时代”（时代 4）；因此编队保存/士兵分配需先把文明时代推进到 4（当前为时代 3，城镇中心 Lv13，尚未达成 TC15 + 260万×3）。③英雄 3D 模型加载失败是 base-only CDN 缺扩展资源包，不是协议问题；列表/星级/技能等 UI 正常。④英雄面板数据在客户端有缓存，修改英雄后需重启客户端重登；`ROOT_ATTR_552` 热推送不足以刷新已打开的英雄详情。

## 9. 实机验收证据（2026-12-27 第十轮 / Round 7）

| 动作 | 客户端请求/日志 | 服务端结果 | 截图 |
|---|---|---|---|
| 时代 4 条件 | 城镇中心 Lv15（面板 `15/15`）、资源 270万×3；时代面板“全盛时代 IV”，升级按钮黄色可点 | `AGE_UPGRADE_RULES[3]` = `{cost:{1:2600000,3:2600000,4:2600000}, center_level:15}`；sandbox 先把 TC 调 15、资源 270万（沙盒资源） | `50-age4-upgrade-panel.png` |
| 时代 3→4 | 点击“升级”→ `CityAgeLevelUp 443`（空 body）→ 过场视频缺失黑屏；强制重启客户端 | 服务端 `CityAgeLevelUp civil_age 3 -> 4 cost={1:2600000,3:2600000,4:2600000}`、回 `444 + RootAttrNtf`；资源余 10万；重启后 `civil_age=4` 城市夜景新建筑、扩展菜单、HUD `10万/500万`（后补回 120万） | `49-age4-city.png`、`50-age4-upgrade-panel.png` |
| 时代 5 探测 | 把 `civil_age` 设为 5 后重启客户端：城市场景黑屏（仅 UI 浮层）；时代面板显示 `启蒙时代_t/11111/22222/0/0` 占位乱码 | 确认客户端配置只到时代 4；回退 `civil_age=4` 并重启，城市恢复 | — |
| 编队保存请求 | 部队编辑面板选“见习枪兵”→“保存”→ 客户端发 `BatchSetPresetTeam_C2S 1423 body 0a16 400130e9d2d130 2a030e1210 0801 5000 3800 7800 4801 1000 1000`（`soldierId=1`、packed heroes `[14,18,16]`、`soldierNum=0`、`autoUseHeroSkill=1`、`heroOwnerUid=101001003`） | 服务端 `BatchSetPresetTeam teamType=0 updated=1 teams=[{id:1,name:'主力部队',heroes:[14,18,16],soldier_id:1,soldier_num:0,max_soldier_num:0,hero_owner_uids:[101001003],auto_use_hero_skill:True,auto_add_soldier_when_return:False}]`；回 `1424 + RootAttrNtf`；写档 | `51-formation-saved-45pct.png`、`52-formation-age4-reopen.png` |
| 编队保存结果 | 保存后界面实力加成由“卓越 90%”变为“优秀 45%”，兵种高亮“见习枪兵”；关闭重开面板兵种高亮回默认“精锐剑士（90%）”，英雄卡槽仍锁 | 存档 `teams[0].soldier_id=1`、`heroes=[14,18,16]`；重开不回显疑客户端本地缓存/兵种 ID 映射；`userAttr.soldier`/`soldierData` 未接入，士兵数 0/0 | `51-formation-saved-45pct.png`、`52-formation-age4-reopen.png` |

> 失败尝试与结论：①误以为进入时代 4 即可解锁编队英雄卡槽——`civil_age=4` 重登后槽位仍显示锁定；再把 `civil_age` 设为 5 时城市直接黑屏（客户端无该时代配置），说明解锁条件不是简单 `civil_age>=4`，更可能由 `GetPresetTeamHeroLimit` / FeatureUnlock / 校场等级等决定，待逆向（修改时必须回退 4）。②首次保存 `BatchSetPresetTeam` 时客户端 payload 里 `heroes` 为空（`2a00`），服务端当时保留旧 heroes `[14,18,16]` 导致客户端认为数据不一致、退出时再次提示“修改尚未保存”；改为按 payload 覆盖后，第二次保存 payload 已含 `2a03 0e1210`（`[14,18,16]`）并成功写档。③编队保存后重开面板兵种高亮回默认“精锐剑士”，服务端存的 `soldierId=1` 未回显；需进一步核对 `soldierId` 与客户端兵种 tab 的映射（保存请求 field8=1 对应见习枪兵 tab；`heroOwnerUid` 字段实测出现 `102001001`/`101001003` 两种值，疑为客户端填充的兵种/模型 ID，暂按原样回传保存）。④英雄槽锁定提示的“全盛时代”文本属静态提示；实际解锁时机未验证。


## 10. 实机验收证据（2026-12-27 第十一轮 / Round 8）

| 动作 | 客户端请求/日志 | 服务端结果 | 截图 |
|---|---|---|---|
| 英雄槽根因定位 | 逆向客户端字节码字符串（`modbundle_soldier.tba`）：`GetTeamUnlockCnt ... math.min / floor / mgr.playerBaseInfo:GetBufferValueByID(GameBufferId.BUFFER_ID_UNLOCKHEROSLOTLIMIT)` | 解析 `ResKeywords.pb` 的 `GameBufferId` 枚举：`BUFFER_ID_UNLOCKHEROSLOTLIMIT = 8025`、`BUFFER_ID_MARCHINGHERO_NUM = 1251`；此前未下发 8025 ⇒ `GetPresetTeamHeroLimit()` 为 0；`_preset_team` 此前未回传 `heroOwnerUid(6)` 且自动标志写死 | — |
| 下发缓存 buffer | `clientBufferCacheMap(73)` 增加 `8025=3.0`、`1251=3.0`；停服改档并重启客户端登录（`ORIGINAL_LOGIN109`）；打开编队 `Menu_ArmyMarch` | 三张英雄卡锁图标与“升级至全盛时代”提示消失，显示 **孙武（20级5星）、曹操（20级4星）、腓力四世（15级3星）**，体力 180/180、技能图标/主将标记正常 | `53-formation-hero-slots-unlocked.png` |
| 点击英雄卡 | 点首张英雄卡 → 客户端 `Open stack UI, UIName: Menu_HeroListN` | 进入英雄列表/详情：孙武 20 级 5 星、体力 180/180、领兵 8000、尚无人赋；中央“英雄资源还未下载完毕”占位（扩展资源包缺失） | `54-hero-list-from-formation.png` |
| 队伍士兵字段测试 | 下发 `teams[0].soldier_num=800, max_soldier_num=24000`（3 英雄领兵 8000×3）；登录约 2s 后客户端自动发 `1423 body 0a11 0801 4800 4001 2a030e1210 7800 3001 3800`（id=1、soldierNum=0、maxSoliderNum=0、heroOwnerUid=1、autoUseHeroSkill=0、heroes [14,18,16]） | 自动保存把 `soldier_num/max_soldier_num` 归零，说明“编队士兵数量 0/0”由客户端本地计算（依赖未接入的士兵库存/英雄数据），非服务端字段直出 | `analysis/r8_x1.png`（未归档） |
| 士兵 ID 探测 | `userAttr.soldier(27)` + `sceneUserAttr.soldierData(3)` 下发多组候选：`SoldierResData` 全部 146 个 ID（10101–11408，`in_city=id`）、1..3000、101..104、`SoldierMulCivilData` 101001001–104001001 | 编队右侧“精锐剑士 0”与“编队士兵数量 0/0”均无变化；客户端 `GetSoldiersDict()` 对每个 id 调 `GetSoldierConf_1ById`（表 `SoldierConf_1.pbin` 4.8KB 为 `encrypt` 加密，未解密）；可读本地化仅 `soldier_name_101..104` | `analysis/r8_z2.png`（未归档） |

> 失败尝试与结论：①曾以为英雄槽锁是 `civil_age` 条件（时代 4 仍锁、设 5 会黑屏）；实际由 `GetPresetTeamHeroLimit()` 读取的 buffer **8025** 决定，与时代值无关；下发 8025=3 后三槽解锁。②服务端曾下发 `soldier_num=500/max=8000`、`800/24000` 均被客户端登录后自动回写的 `1423` 覆盖为 0（`heroOwnerUid=1`、`autoUseHeroSkill=0`）；解锁英雄槽后若服务端仍发非默认队伍值，客户端也会先归零再回写，因此不要让服务端单方面“补”士兵数。③`userAttr.soldier` 的真实 id 不属于任何可读表：`GetSoldiersDict` 用 `GetSoldierConf_1ById`（加密 `SoldierConf_1`）解析；`SoldierResData`/`SoldierMulCivilData` 是图标/模型表；101–104 来自本地化 `soldier_name_101..104` 但探测无反应。下一步优先解密 `SoldierConf_1`（或从客户端解密例程取密钥），再接入真实兵种库存、训练与编队兵数。④`_preset_team` 修复后（packed heroes、回传 heroOwnerUid、按存档写自动标志）客户端自动保存的 payload 与服务端一致，避免“修改尚未保存”反复提示；`BatchSetPresetTeam` 处理器继续按 payload 覆盖 `hero_owner_uids`。

## 11. 实机验收证据（2026-12-27 第十二轮 / Round 9）

| 动作 | 客户端请求/日志 | 服务端结果 | 截图 |
|---|---|---|---|
| 配置解密 | `encrypt` pbin 前 7 字节为 `b"encrypt"`；用已知明文 `com.tencent.nk.xlsRes.table_` 反推出 64 字节 ASCII XOR 密钥流，在 `global-metadata.dat` 的 `AES PBIN header` 旁找到密钥 `stE87SXqBEYf2PA4qsvSeKbXuRVuP9qAOXp1SJiCOmGs813LYWz5RHe3uv0AlyZs` | `analysis/decrypt_pbin.py` 解密 645 张表中 645 张 → `analysis/decrypted_pbin/`（19.5MB）；`SoldierConf_1.pbin` → `SoldierConfData` 32 行（ID `101001001`–`105003005` 等）；三分片合计 1,429 行 | — |
| 真实兵种 ID | 以全部 1,429 个 SoldierConfData ID 写 `userAttr.soldier(27)`+`sceneUserAttr.soldierData(3)`（`in_city=2000+索引`） | 编队右侧“精锐剑士 **2,020**”（索引 20 → **101001003**）；切页签“见习枪兵 11 / 见习骑士 26 / 见习弓兵 41”（=2031/2046/2061−已编入 2020）→ **102001001 / 103001001 / 104001001** | `55-formation-soldiers-2020-of-24000.png`、`58-soldier-tabs-counts.png` |
| 英雄领兵上限 | 4 名英雄加 `marchSoliderLimitUp(10)=8000` 后重启客户端；登录后客户端自动补兵并回 `1423 body 0a17 4800 30abce9430 2a030e1210 0801 7800 5000 38e40f 4001 1000`（heroes [14,18,16]、soldierNum=2020、heroOwnerUid=101001003、soldierId=1） | 编队 `编队士兵数量 **2,020/24,000**`、负重 20,200、卓越 90%；服务端写档 `soldier_num=2020`、`hero_owner_uids=[101001003]` | `55-formation-soldiers-2020-of-24000.png` |
| 切兵种+保存 | 点“见习弓兵”→ 保存 → `1423 body 0a17 4800 30e9dbcb31 2a030e1210 0801 7800 5000 38a006 4001 1000`（field6=`104001001`、soldierNum=800、soldierId=1） | 服务端写档 `soldier_num=800`、`hero_owner_uids=[104001001]`；界面 `800/24,000`、优秀 50%、负重 6,400；关闭重开面板保持“见习弓兵 800/24,000 优秀 50%” | `56-formation-archer-800-persisted.png` |
| 滑块 −/+ | 点“−”2 次 → `1423` 中 `soldierNum=798` | 服务端保存 `soldier_num=798`（每次点击 ±1） | `analysis/r9_h1.png`（未归档） |
| 干净初始状态 | 兵员 精锐剑士 1500 / 见习枪兵 800 / 见习骑士 800 / 见习弓兵 800，队伍选 精锐剑士 1500；客户端登录自动回写 `1423` `soldierNum=1500`（`38dc0b`=1500） | 编队 `1,500/24,000`、卓越 90%、负重 15,000、右侧“精锐剑士 0”（全部已编入） | `57-formation-sword-1500-of-24000.png` |

> 失败尝试与结论：①可读表 `SoldierResData`（10101–11408）与 `SoldierMulCivilData`（101001001 段）都不是库存兵种 ID；解密后 `SoldierConf_1` 分片（`SoldierConfData`）才是 —— ID 如 `101001003`（精锐剑士，field2=101 group、field3=3 tier）、`102001001`、`103001001`、`104001001`。②“精锐剑士 2,020”显示的是城内可用数=库存−已编入士兵总数（4 个页签都减同一 2020，验证了 11/26/41）；③`编队士兵数量 0/0` 根因是英雄 `proto_Hero.marchSoliderLimitUp(10)` 为 0——补 8000/英雄后上限 24,000，客户端登录会自动补兵并回写 `1423`；④`PresetTeamUnit.heroOwnerUid(6)` 实为所选兵种 ID（101001003/104001001…），不是玩家 UID；客户端在默认/重置时写 1；⑤`AOEPBIN`（`HeroConfigData` 等 240 张）与“士兵训练/治疗、英雄属性/天赋/技能”尚未实现；⑥`civil_age=5` 仍不可用（客户端无配置，城市黑屏）。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §143）（历史记录；R149：装备锻造已实机闭环，见 §145）

## 12. 实机验收证据（2026-12-27 第十三轮 / Round 10）

| 动作 | 客户端/协议 | 服务端结果 | 截图 |
|---|---|---|---|
| 英雄属性下发 | 英雄面板（`Menu_HeroListN`）此前武力/守备/谋略/摧城均为 `0.00 (+成长)`；服务端在 `proto_Hero` 增加 `property(19)` 4 条（type 1 武力/2 守备/3 谋略/4 摧城，float value）与 `power(9)`；重启服务端+客户端重登 | 孙武（20 级 5 星）：武力 **160.00** (+0.97)、守备 **176.00** (+1.76)、谋略 **144.00** (+2.15)、摧城 **80.00** (+1.33)；沙盒公式 `base=40+5×level+4×star`（160），守备×1.1、谋略×0.9、摧城×0.5；成长值由客户端 `HeroLvConfig` 显示 | `59-hero-attributes-sandbox.png` |
| 英雄属性单测 | `test_soldier_roster_and_hero_march_limit` 增加断言 | 4 个 hero 均含 `property(19)` type `[1,2,3,4]`、值>0、`power(9)`>0；30 项测试通过 | — |
| AOEPBIN 格式分析 | 240 张 `AOEPBIN` 表：`AOEPBIN\0` + 64 字节头；`bytes[13]=0x40`(headerSize=64)、`[15]=2`(keyId)、BE u64 `[16:24]=1`、`[24:32]=明文长度`（如 245）、`[32:40]=密文长度`（=明文+16）、`[40:56]`=16 字节 FileSalt、`[56:64]=0`；`d[64:]`=密文+末 16 字节 tag | 元数据错误串给出：`AOE-PBIN-SERVER-ROOT-v1`、`AOE-PBIN-AESGCM-v1`、`AOE-PBIN-AAD-v1`、`AES-256-GCM`、`HKDF`、`PbinKeyDerivation.{DeriveServerBaseKey,DeriveBaseKey,DeriveFileKey,Hkdf}`、`PbinKeyProvider.{InstallServerToken,GetBaseKey,GetKeyMaterial}` | — |
| AOEPBIN server token | 客户端 `mgr.tba`（Lua 字符串表）在 `PbinKeyProvider | InstallServerToken` 后紧跟 token 字符串 | token `2|ealgJkXndd0644pr62YuwHkv0YzD8/Uh66I4HK/XqwU=` → `keyId=2` + 32 字节 (`79a96026…afd7ab05`，base64 解码)；已枚举 HKDF 根/基/文件密钥与 nonce/AAD 组合做 AES-GCM 解密，未命中 | — |

> 失败尝试与结论：①英雄面板的 `0.00` 是服务端 `property(19)` 缺失导致，补 4 条 `proto_HeroProperty{type,value}` 后即显示；`(+0.97/+1.76/+2.15/+1.33)` 来自客户端 `HeroLvConfig`，与 `marchSoliderLimitUp` 同源；②真实基础属性/天赋在 AOEPBIN 表（`HeroConfigData` 286KB、`HeroTalentConfData` 98KB 等）中；③AOEPBIN 的解密：头 64 字节、payload 明文长度 = `fileLen-64-16`，密文末尾 16 字节为 GCM tag；token 在 `mgr.tba` 硬编码（不是从服务端获取），`PBIN server credential` 可能用于另一层/线上配置；未能在本轮确定 `DeriveServerBaseKey/DeriveBaseKey/DeriveFileKey` 的精确 HKDF salt/info 与 nonce/AAD 构造，下轮可继续（例如定位 `libil2cpp.so` 中 `PbinKeyDerivation` 方法或穷举 AAD 字段）；④`decrypted_pbin/` 现已含 `CityBuildingLevelUpConfData`、`MiscConf` 等 645 张可读表，下轮可将建筑升级成本/时长等从近似公式改为配置驱动。

## 13. 实机/配置验收证据（2026-12-27 第十四轮 / Round 11）

| 动作 | 数据来源/计算 | 服务端结果 | 验证 |
|---|---|---|---|
| 建筑升级配置导出 | 解密 `analysis/decrypted_pbin/CityBuildingLevelUpConfData.pbin`（表头 `table_CityBuildingLevelUpConfData`，427 行、33 种建筑；字段名由 `ResCity.pb` 的 `CityBuildingLevelUpConfData` 给出：id/buildingType/level/costSec/costFood/costWood/costStone/costGold/needAge/lordExp/fightPower/needBuildingPower…）。**第十九轮修正**：客户端在 story 1004 下叠加 `pbin_story/data_story_1004/CityBuildingLevelUpConfData_merge.pbin`（368 行，覆盖 342 行）与 `specialLoad/...0313_merge.pbin`；本表下方数字已改为生效值 | `analysis/extract_building_levelup.py` 按 base+merge 重导出 `server/building_levelup.json`（427 行；`_meta` 记录 base=427/merge=368/overridden=342/effective=427）；`player_data.BUILDING_LEVELUP` 加载 | `server/building_levelup.json` |
| 城镇中心费用/时长 | 生效（base+merge）目标等级行 (201, Lv)：Lv11 300k×3/31,450s；Lv12 440k×3/46,725s；Lv13 **670k×3/60,743s**；Lv14 750k×3/98,707s；Lv15 850k×3/128,319s；Lv16 **900k×3/166,815s**（基础表原为 470k/76,143s、760k/102,792s、1.2M/138,770s、1.8M/187,339s、2.5M/252,908s；客户端实际用 merge 值，与面板 90万×3 一致） | `upgrade_cost`/`upgrade_duration_sec` 实测算例与生效配置一致；Round 16 已改正测试期望 | 单测 `test_prosperity_and_town_center_costs` |
| 磨坊/伐木场/民居 | 生效值：磨坊(203) Lv10→11=9,000×3、**1,573s**；伐木场(204) Lv10→11=5,340 木+10,800 石/金、**1,573s**；民居(202) Lv10→11=110,000 木+36,000 石/金、6,291s；新建民居(202) Lv1=300 木（旧固定 50k×3） | `test_build_queue_lifecycle` 磨坊 9,000 仍通过；新建成本取 Lv1 行；Round 16 改正磨坊/伐木场时长期望 | 单测 |
| 繁荣度门槛 | 生效 `needBuildingPower`：TC Lv13=67,000、Lv14=100,000、Lv15=150,000、Lv16=220,000（基础表为 60,000/82,000/110,000/160,000） | 当前存档繁荣度 118,050 → TC Lv15→16 被 `upgrade_block_reason` 返回 `BUILDING_POWER_NOT_ENOUGH`、不扣资源不改等级（与面板 118,050/220,000 一致）；测试默认 Player（TC Lv15、仅 TC 建筑时繁荣度 88,500<220,000）验证被拒 | 单测 |
| 测试 | Round 11 当时 30 项；Round 16 全套 53 项 | `run-tests.cmd` 通过（53 tests OK） | — |

> 说明与结论：①`CityBuildingLevelUpConfData.level` 是**目标等级**（到达该级所需费用/时长/需求），服务端统一按 `current_level+1` 查表；②**第十九轮更正**：Round 11 当时只读了基础表，误把基础表数值当作生效值；客户端在 story 1004 下用 `_merge` 覆盖，生效值为 TC Lv12→13=67万×3/60,743s、生产建筑 1,573s（与 Round 5 界面观测一致），现导出脚本、`server/building_levelup.json` 与单测均已按 base+merge 生效值修正，详见 §18；③`207/208/231/400` 在配置中没有 Lv>1 行（沙盒建筑类型与真实可升级建筑 ID 不完全对应），仍走旧回退公式，后续可按 `CityBuildingBasicConfData`/可建列表修正类型；④`needAge`/`lordExp`/`fightPower` 已导出备用，`needAge` 因与当前沙盒时代规则（AGE_UPGRADE_RULES）冲突暂未强校验；`needBuildingPower` 已启用；⑤英雄 `property(19)`/AOEPBIN 与上一轮相同，本轮未改。

## 14. 实机/配置验收证据（2026-12-27 第十五轮 / Round 12）

| 动作 | 数据来源/计算 | 服务端/客户端结果 | 截图 |
|---|---|---|---|
| 仓库上限配置提取 | `CityBuildingLevelUpConfData.array(23)`：`{1: buffId, 2: double}`；城镇中心 buff **1252 (`BUFFER_ID_WAREHOUSE_LIMIT`)**：Lv1=200k、Lv2=300k、Lv3=400k、Lv4=600k、Lv5=800k、Lv6=1M、Lv7=1.2M、Lv8=1.4M、Lv9=1.6M、Lv10=1.8M、Lv11=2.0M、Lv12=2.5M、Lv13=3.0M、Lv14=4.0M、**Lv15=6.0M**、Lv16=7.0M、Lv17=8M、Lv18=9M、Lv19=10M、Lv20=11M | `extract_building_levelup.py` 追加 `buffs` 并重导出 `server/building_levelup.json`；`player_data.building_buff_values` 读取；`resource_cap()` 改为配置优先（旧实现 Lv15=500万） | `server/building_levelup.json` |
| HUD 验证 | 重启服务端（回归登录 RootAttrNtf 2063 bytes，buffers 含 6,000,000），启动客户端登录（PID 55199，`ORIGINAL_LOGIN109`） | HUD 显示 **120万/600万（木）、150万/600万（食）、120万/600万（石）、120万/600万（金）**；铜币 21.5万、银币 100440、钻石 5000 正常 | `60-hud-warehouse-cap-600w.png` |
| 单测 | `test_resource_settlement_and_cap`：默认 Player（TC Lv10）cap=1,800,000；`test_prosperity_and_town_center_costs`：Lv12→2.5M、Lv13→3.0M、Lv14→4.0M、Lv15→6.0M、Lv16→7.0M、`building_buff_values(201,15)[1252]==6000000.0` | 30 项测试全部通过 | — |
| AOEPBIN 内存探查 | adb root 后扫描 `/proc/<pid>/mem`（2704 个 rw 区、5.6GB）：dumping 1GB 匿名堆区后发现 26 张已解密 XOR 表的明文头（StreamConfig、ActivityNavigateCompositeConfig、InitialProcessConf、ReturningMiscConf、ExplictDressUpConf、AudioRoleEventInfo 等）与运行期表目录（含 `table_HeroConfigData`/`table_HeroAddAttrStrategyConf`/`table_HeroTalentConfData` 名称+指针） | 对全部 rw 区搜索 `com.tencent.nk.xlsRes.table_HeroConfigData` 明文头无命中；目录项后的指针指回索引区而非明文；结论：AOEPBIN 表解密后以结构体/行对象驻留，原始 pbin 文本未保留，内存 dump 法无法直接取出 HeroConfigData（本轮未解，仍需 HKDF/AES-GCM 派生） | — |

> 失败尝试与结论：①初始尝试读取 `/proc/pid/mem` 用 shell 十六进制算术 `$((0x4000.../4096))` 超 32 位导致 dd 读出 0 字节，改为十进制 skip/count 后成功；②扫描匿名区后在 1GB 堆区找到 26 张 XOR 表明文，但 AOEPBIN 三张目标表只有目录名，扩大扫描到全部 rw 区（含 dalvik/scudo/libc）仍无 `com.tencent...table_HeroConfigData` 明文；③因此本轮把可验证收益落在配置驱动仓库上限（HUD `/600万` 实机）并导出其它建筑 buff 备用（8026 资源地上限、1202/1205/1209/1210/1237 建筑容量、1015/1017 磨坊/伐木场速度、1200 村民容量、3000 练兵速度、3013 兵营训练量）。

## 15. 战斗引擎核心验收（2026-12-27 第十六轮 / Round 13）

`server/battle.py` 为纯 Python、确定性随机种子的战斗模拟核心；`server/tests/test_battle.py` 20 项测试全部通过（当时全套 51 项通过；Round 16 全套 53 项）。规则→测试对照：

| 更新记录规则 | 引擎实现 | 单测 |
|---|---|---|
| 双方每秒同时行动；同秒全军覆没判进攻方失败 | 计划阶段从同一快照生成双方全部动作，统一结算；`_outcome()` 双灭→DEFENDER_WIN | `test_same_second_wipe_attacker_loses` |
| 伤害提升/降低相加（30% 增与 30% 减抵消）；减伤上限 80% | `_mitigate`：`1+up-red-outdown`、`red/outdown` 各 cap 0.8、最终乘数下限 0.2 | `test_damage_bonus_and_reduction_are_additive`、`test_damage_reduction_capped_at_80_percent` |
| 无视防御修正 | `eff_def = defense*(1-ignore)`，`mitigation=1-eff_def/(eff_def+300)` | `test_ignore_defense_improves_against_high_defense` |
| 指挥技能在英雄行动秒（1/2/3 位→第 1/2/3 秒） | `COMMANDER` 在 `t==slot+1` 自动释放；英雄行动秒 `(t-1)%3==slot` | `test_commander_skills_fire_at_seconds_1_2_3`、`test_heroes_act_on_their_own_second_every_three_seconds` |
| 准备技能 3 秒后释放，沉默/眩晕/目标丢失打断 | `PREPARED` 记录 `release_at=t+prepare_time`；起始检查 stun/silence/无目标→`interrupt` 事件 | `test_prepared_skill_releases_after_three_seconds`、`test_prepared_skill_interrupted_by_stun` |
| 主动/追击技能发动更稳定（连败补偿、刚发动后更难） | `effective_proc_chance`：连败≥3 每层 +0.08；发动后 3 秒内 ×0.5；名义概率不变 | `test_proc_pity_formula` |
| 暴击、DoT 可暴击 | 暴击 `crit_rate/crit_damage`；DoT tick 走同一暴击掷骰并在事件标 `crit` | `test_dot_can_crit` |
| 同秒普攻合并显示 | `_normal_acc` 按 (side, target) 聚合为单条 `normal` 事件（hits/damage） | `test_normal_attacks_merged_per_second_per_target` |
| 范围技能命中最多 N 支敌军；战报按敌分别统计、各页相加=总伤害 | `TargetKind.AOE` + `max_targets`；每目标独立 `PageStats`（伤害/击杀/技能次数/普攻） | `test_aoe_hits_multiple_enemies_and_pages_sum` |
| 护盾生效并显示层数/吸收 | `SHIELD`：护盾先吸收、`shield_layers`、`shield_absorbed` 统计 | `test_shield_absorbs_before_hp` |
| 中途撤离/回合上限=“战斗结束”，撤离前伤亡照常结算 | `request_retreat` → `BATTLE_END` 且保留已造成伤亡；`max_rounds` → `BATTLE_END` | `test_retreat_is_battle_end_and_keeps_casualties`、`test_round_limit_is_battle_end` |
| 控制/增益持续秒数按描述 | 眩晕跳过行动；沉默只禁技能不禁普攻；Buff/DoT 按秒过期 | `test_stun_skips_hero_actions`、`test_silence_blocks_skills_but_not_normal_attacks` |
| 阵亡/重伤/轻伤拆分；经验按实际击杀比例分配（集结各拿一份） | `compute_casualties`（默认 dead 35%、重伤占伤员 50% 沙盒值）；`allocate_experience` 按击杀占比、余数给击杀最高 | `test_casualties_split_dead_heavy_light`、`test_experience_allocated_by_kill_share` |

> 说明与边界：①本轮只实现引擎与单元测试，**未接入协议/UI/世界地图**；世界实体同步、行军、攻城/集结、战报 Ntf 属 M4 下一步；②英雄专属机制（护盾显示/单挑/冲锋/易燃引燃等）为后续在技能配置与事件层扩展；③DoT 持续秒数、技能倍率/冷却/怒气消耗、阵亡/重伤比例目前由调用方/Skill 定义，真实英雄技能表需接入 `CombatHeroSkillConf`（可读/可解密部分）与 `HeroConfigData`（AOEPBIN 未解）；④R9 的“攻击范围内无敌人怒气 -10%/秒、击败最后敌人后新战斗怒气 -18%/秒”需多战场/目标切换场景，在战斗引擎中以单战场为粒度暂未启用（已记录在 §2 待世界层实现）。

## 16. 第十七轮验收（2026-12-27 / Round 14）

| 动作 | 数据来源 | 服务端/客户端结果 | 截图 |
|---|---|---|---|
| 技能 ID 映射 | 可读 `HeroFactionRecommend`（`RecommendHero{1:heroId, 2:skillId[]}`）+ `CombatHeroSkillConf_14` 可读数据含 varint 200008、本地化 key `SkillDetail_200016/200020/200060/200063/200064/200065/200074` | 孙武(14)：200016,200063；曹操(18)：200065,200008；腓力四世(16)：200064,200060；英雄4：200020,200074 | — |
| 技能数据下发 | `player_data.HERO_SKILLS`/`Player.skills`；`_hero_info` 输出 `heroInfo.skill(13)` 8 条 `proto_HeroSkill{1:id,2:level=1,3:stage=1}`；`_hero_entry` 输出 `proto_Hero.skill(7)` 每英雄 2 条 | 重启服务端+客户端（PID 56043）登录后打开技能面板（`Menu_HeroSkillListN`）：**已获得 8**，列表显示 避芒击惰（被动/100%/武力免伤·伤害提升）、毁灭的预示（主动/21%/准备·谋略伤害）、军神赠礼（被动/主动发动概率提升·谋略增伤）、燎天之火（主动/25%/谋略伤害·燃烧）、灵光乍现、胜利的代价…；右侧技能详情正常；技能点 0 | `61-skill-panel-8-skills.png` |
| 单测 | `test_hero_skills`（`test_protocol.py`） | `heroInfo.skill(13)` 8 个 id 顺序与映射一致、首英雄 `proto_Hero.skill(7)` 2 个、sceneUserAttr.heroData 同步；50 项测试通过 | — |
| 大地图入口实测 | 点击城市左下角地图按钮 | 客户端日志 `MapVisualMgr.AddAllChild → OnEnteringOutside → SwitchScene 2.Entering end`；随后 Lua 报错于 `Outside/Map/Core/MapVisualMgr.lua:538 InitOutsideBigCityManorLine` 并退出到桌面；服务端仅收到 `NewBieFlow 1445`、`ClientProfilerReport 2131` | `analysis/r14_a2.png`（桌面） |

> 结论与下一步：①技能面板已由空列表变为 8 个已获得技能，验证了 `HeroFactionRecommend` 技能映射与 `heroInfo.skill(13)` 协议；技能升级/装配/重置协议、技能点获取、天赋仍需后续；②世界地图入口会切到 Outside 场景，但需要世界/地图实体数据（`userAttr.worldInfo`、`sceneUserAttr` 场景实体/地块/资源点等）才能不崩溃；下一轮优先分析 `OnEnteringOutside` 所需数据与 `cs_world.pb`/`cs_march.pb` 实体同步，先让世界场景可进入，再接行军/资源地战斗与战报。

## 17. 第十八轮验收（2026-12-27 / Round 15）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 大地图入口崩溃定位 | logcat：`[m:res] 资源文件不存在…resFileUrl: bytes/ManorLineEdgeInfo.bin` → 在 IFS 放空占位后继续报 `bytes/ResLandConfDataBytes.bin`、`WildObstacleBytes.bytes`、`MapGridInformation.bin`、`MapGridExtraInformation.bin`、`TreeGridConfBits.bin`、`ViewTreeInfoBytes.bin`、`bytes_story/story_1004/ManorLineEdgeInfo.bin` 缺失，并 `OutsideViewBigCityManorLine.ParseBin: Unable to read beyond the end of the stream`（`AOE.Outside.OutsideViewBigCityManorLine:ParseBin`），随后客户端崩溃回桌面（"重返帝国屡次停止运行"）；APK 内仅含 `p_manorlinetemplate.prefab.k`，无任何地图 bytes 数据 | **M4 世界地图被外部资源阻塞**：需作者完整 CDN（4.78GB Puffer 可选资源）或自建世界地图二进制；非服务端协议缺失。已删除占位文件并重启客户端恢复城市场景（PID 57153） |
| 沙盒队伍实战模拟 | 新增 `server/sim_battle.py`：读取当前存档队伍（英雄 14/18/16，精锐剑士 1500；属性用 `hero_property_values` 沙盒值，技能用按技能面板命名的沙盒系数：上兵伐谋/军神赠礼/胜利的代价/毁灭的预示/避芒击惰/燎天之火）vs 两队资源地守军（900+700，各有主将/主动技能）；seed=20261227 | **attacker_win，7 回合**；攻方 initial 1500 / remaining 1326 / losses 174（dead 61, heavy 56, light 57）/ kills 1600 / dmg 15999；分页：一队 dmg 8999 kills 900（技能 上兵伐谋/军神赠礼/胜利的代价/避芒击惰 各 1，普攻 5 hit）、二队 dmg 7000 kills 700（上兵伐谋/军神赠礼/毁灭的预示）；守方 kills 174 / dmg 2640 / shield 900；两页伤害合计 15999=总伤害，击杀 1600=守方损失，守方击杀 174=攻方损失；样例写入 `analysis/sample_battle_report.json`（含 timeline 16 条事件） |
| 测试 | 新增 `test_sandbox_team_battle_report`（`test_battle.py` 第 20 项） | 当时全套 **51 项通过**（`test_protocol` 27 + `test_e2e` 4 + `test_battle` 20）；Round 16 现为 53 项（`test_protocol` 29 + `test_e2e` 4 + `test_battle` 20） |
| 技能面板复验 | 客户端重启后 `heroInfo.skill(13)` 8 条仍生效 | 技能面板“已获得 8”保持（截图 `61-skill-panel-8-skills.png`） |

> 说明与结论：①世界地图不是“服务端回包不对”而是缺地图数据资源；下一步若要推进 M4，需要用户提供完整 CDN/Apache Puffer 镜像（或至少上述 `bytes/*.bin` 世界地图二进制），否则只能做纯服务端的行军/战斗模拟与协议层设计；②`sim_battle.py` 的模拟验证了战斗引擎、分页战报、多守军集火、护盾、AoE、DoT、技能时序等在真实队伍数据上的端到端输出，也为后续资源地战斗协议（战报 Ntf）准备好数据结构；③技能系数目前为沙盒，真实技能表在 `CombatHeroSkillConf.pbin`（AOEPBIN 3MB）中未解密。

## 18. 第十九轮验收（2026-12-27 / Round 16）

| 动作 | 数据来源/协议 | 服务端/客户端结果 | 截图/证据 |
|---|---|---|---|
| story-1004 `_merge` 覆盖表发现 | 城镇中心 Lv15→16 面板显示“90万×3、繁荣度 118,050/220,000”，与 base `CityBuildingLevelUpConfData`（250万/160,000）不符；排查 APK：`assets/res/main/protobuf/cfg/pbin_story/data_story_1004/CityBuildingLevelUpConfData_merge.pbin`（encrypt/XOR，368 行）与 `specialLoad/CityBuildingLevelUpConfData0313_merge.pbin`（368 行；仅 212/227 的 buff 不同） | 客户端用 merge 覆盖 base：`TC Lv11=300k×3/31,450s/needPower 35,000`、`Lv12=440k×3/46,725s/47,000`、`Lv13=670k×3/60,743s/67,000`、`Lv14=750k×3/98,707s/100,000`、`Lv15=850k×3/128,319s/150,000`、`Lv16=900k×3/166,815s/220,000`；磨坊/伐木场 Lv11=1,573s；民居 Lv11=110k 木+36k 石/金、6,291s；TC Lv15 buff 1252=6,000,000、Lv16=7,000,000 | `analysis/extract_building_levelup.py`（base+merge 导出，`_meta`：base 427 / merge 368 / overridden 342 / effective 427） |
| 配置纠错与测试 | `server/building_levelup.json` 重导出；`test_prosperity_and_town_center_costs` 期望更新为生效值：TC Lv12→13=670,000×3/60,743s；磨坊 Lv10→11=9,000×3/1,573s；伐木场 Lv10→11=5,340 木+10,800 石/金/1,573s；TC Lv16 needPower=220,000；仓库上限 Lv12–Lv16 仍为 250万/300万/400万/600万/700万 | 全套 53 项通过；README 与 §13 的 base 表数值已更正 | `test_protocol.py::test_prosperity_and_town_center_costs` |
| 预约队列协议实现 | `cityQueueInfo.cityQueue` 增加 **5 个 `CQT_BuildingReady(72)` 槽**（id 101–105；占用时 `state=Busy(1)` + `occupiedBuildingId`，空闲 `state=0`）；`cityEventBuildingReady(26)` 事件 `{id, cityEventCommonData{start,end,queueID=id,buildingID,costResource}, updateTime}`；`CityUpgradeBuilding(141)` 队列满时调用 `enqueue_ready_upgrade` 并即时扣款；`CityEventCancel(929)` 支持按预约 id 取消并全额退款；`finish_due_queues` 完成后调用 `promote_ready_queue`，把最早预约移入空闲建造槽（`from_ready_id`）；`CityEventFinish(145)` 对仍在等待的预约幂等应答 `ready-queued`（不改状态、不弹错） | 单测 `test_ready_queue_appointment_and_cancel`：填满 TC+磨坊 → 民居入预约（扣 11万木+3.6万石/金）→ type72 槽位/事件 26 字段 → 上限 5 再预约返回 `READY_QUEUE_FULL` → 929 取消退款 → 繁忙完成后自动晋升并到期升级 Lv11；`test_corrupt_save_is_backed_up_before_fresh_player` 验证坏档备份 | `server/tests/test_protocol.py` |
| 预约升级实机（面板→排队中） | 为触发预约，将 TC 临时设为 Lv13、`build_queue` 预置 2 条忙碌（磨坊/伐木场 Lv11→12，2 小时），资源 120万/150万/120万/120万；重启服务端+客户端（`ORIGINAL_LOGIN109`）；打开 TC→升级（`Menu_EntityLevelup`） | 面板显示“队列已满”+“立即升级/预约升级”，资源 **75万×3**、繁荣度 **106,250/100,000**（绿色）、仓库上限 300万→400万、时长 **1天03:25:07**（=98,707s，与 merge 一致）→ 点击“预约升级”发 `CityUpgradeBuilding 141 body 10000801` → 服务端日志 `CityUpgradeBuilding(ready-queue) id=1 ready_id=101 target=14 cost={1:750000,3:750000,4:750000}`、扣款后资源 45万/450k/450k、`ready_queue=[{id:101,building_id:1,target_level:14,...}]`；建造菜单（`Menu_EntityBuild`）“排队中”列出现 **城镇中心13级** 卡片（带取消“−”按钮），升级中列仍为伐木场/磨坊倒计时 | `62-tc-panel-appointment-button.png`、`63-build-menu-appointment-queued.png` |
| 取消预约（929 退款） | 在建造菜单点击“城镇中心13级”卡片上的“−” | 客户端发 `CityEventCancel 929 body 0865`（id=101）；服务端日志 `CityEventCancel(ready) id=101 building=1 refund={1:750000,3:750000,4:750000}`、退款入账；客户端“排队中”列清空 | `64-build-menu-appointment-cancelled.png` |
| 自动晋升实机 | 重新写入预约（id 101，TC 13→14，事件 `start_ms=now/end_ms=now+30天`）并把两条忙碌队列 `end_ms` 置为已到期，重启服务端+客户端让 tick 处理 | tick 日志 `tick: build queue completed for client #3: [(4, 12), (5, 12)]`；完成后自动晋升：`build_queue=[{queue_id:1,building_id:1,target_level:14,from_ready_id:101,end≈now+98,666s}]`、`ready_queue=[]`；客户端建造菜单“升级中”显示 **城镇中心13级**（倒计时 1天03:24:23），另一空闲槽显示“空闲中”；TC 实际等级在到期前保持 13（预期） | `65-build-menu-appointment-promoted.png` |
| 存档健壮性 | 发现 `PlayerStore.get_or_create` 在存档反序列化异常时静默回退默认新档并覆盖旧档；改为先写 `player-<uid>.corrupt-<ts>.json` 备份、打印告警、再回退新档 | `server/player_data.py` + 回归测试；本轮实机实验结束后已恢复标准存档：TC Lv15、磨坊/伐木场 Lv11、时代 4、资源 120万/150万/120万/120万+铜币 215,267、银币 100,440、钻石 5,000、势力 2,675、战力 835,915、繁荣度 118,050、英雄 20/20/15/10（星 5/4/3/2）、队伍精锐剑士 1,500/24,000、兵员 1500/800/800/800 | `ORIGINAL_LOGIN109`；HUD 实机 `势力 2,675 / 120万/600万 / 150万/600万 / 100440 / 5000` |
| 测试与文档 | 新增 `test_ready_queue_appointment_and_cancel`、`test_corrupt_save_is_backed_up_before_fresh_player`；更新 `test_prosperity_and_town_center_costs`、`test_build_queue_lifecycle`/`test_e2e` 适配 type-72 槽 | 全套 **53 项通过**（`test_protocol` 29 + `test_e2e` 4 + `test_battle` 20）；README 与本文档已更新/更正 | `run-tests.cmd` |

> 说明与结论：①**预约队列已从“未实现”变为实机闭环**：普通队列满 → 面板“预约升级” → `141` 进入 `cityEventBuildingReady` 并即时扣款 → 建造菜单“排队中”卡片 → `929` 取消退款 → 繁忙队列完成时 tick 自动晋升为“升级中”。②关键协议点：`cityQueue` 必须带 **5 个 type-72 预约槽**（否则客户端 `maxReadyQueueNumber=0`，点击预约只弹 `PopupBox_EntityLevelupQueue`）；占用预约槽需 **Busy + occupiedBuildingId** 才进“排队中”列表；等待中的预约事件 `endMillSec` 必须设为远期（实现取 30 天），否则客户端会把它当到期队列每 tick 发 `CityEventFinish(145)`，导致 `protoId: 145 errorCode: 1` 弹窗；`145` 对等待中的预约返回成功（`ready-queued`）作为兜底。③**配置纠错**：Round 11 只读基础表得到的 TC Lv13=76万/102,792s、TC Lv16=160,000、磨坊 2,820s 等并非客户端生效值；story-1004 `_merge` 覆盖后才与面板 90万/220,000 及 Round 5 观测的 67万/60,743s、1,573s 一致；导出脚本已按 base+merge 叠加，附录 §13 已同步更正。④**未完成**：城堡设施预约（`CQT_CastleTechResearchReady`/`CQT_ExploreTechResearch`）、`454` 加速实机点按、普通队列取消实机点按、精确繁荣度（`BuildingPowerConf`）、世界地图仍受 Puffer 地图资源阻塞（§17 不变）。⑤下一轮优先：AOEPBIN 密钥派生（HeroConfigData/CombatHeroSkillConf 主表）、技能升级/装配协议、士兵训练/治疗，或在获得完整 CDN 后推进世界场景/行军/资源地战斗与战报协议。

## 19. 第二十轮验收（2026-12-27 / Round 17）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 地图 bytes 来源发现 | 本机 PC 参考客户端 `D:\AOECloud\hybrid\2\4649\win64\AoE_Data\StreamingAssets\res\main\bytes_story\story_1004` 含完整故事地图数据：`ManorLineEdgeInfo.bin`（3,225,236）、`MapGridInformation.bin`（6,250,000）、`MapGridExtraInformation.bin`（6,250,000）、`WildObstacleBytes.bytes`（6,250,000）、`ResLandConfDataBytes.bin`（7,034,238）、`ResLandConfData.pbin`（7,683,083）、`TreeGridConfBits.bin`（781,250）、`ViewTreeInfoBytes.bin`（14,284,064）、`TreeConnectInfo.bin`（2,306,908）、`BigWorldCityMapInfo.bin`（954,502）、`GridsOfOpenedStateData.bin`（781,250）、`EnvEffectConfClient.pbin`（582,472）等 21 个文件（约 55MB）；模拟器 APK 基础资源只有其中 8 个配置/城市表 | 新增 `scripts/stage-world-bytes.ps1`：把这些文件 `adb push` 到 `/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/bytes_story/story_1004/` 并 chown/chmod（模拟器 IFS 位于 `files/doc/ifs`） |
| 补字节后的世界入口实测 | 重启客户端（重新 `IndexResFiles` 扫描 IFS）后点击城市左下角地图按钮（`85,950`），logcat 记录 `SwitchScene 3.loadScene_GroupTask start`；此前反复出现的 `[m:res] 资源文件不存在 resFileUrl: bytes/ManorLineEdgeInfo.bin`、`bytes/ResLandConfDataBytes.bin`、`bytes/WildObstacleBytes.bytes`、`bytes/MapGridInformation.bin`、`bytes/MapGridExtraInformation.bin`、`bytes/TreeGridConfBits.bin`、`bytes/ViewTreeInfoBytes.bin` 与 `[ace] - Cant get story file bytes_story/story_1004/...` **全部消失**；客户端不再在 `InitOutsideBigCityManorLine/ParseBin` 处崩溃（PID 存活） | **地图 bytes 阻塞已解除**；剩余错误变为：`[m:res] 资源文件不存在 ... resFileUrl: bundle/environment/world/s1004/worldtile/p_world.prefab.k` |
| PC 端 s1004 世界 bundle 试验 | PC 端 `main-win-hd-china/bundle/environment/world/s1004` 含 290 个文件（约 169.4MB；`worldtile/p_world.prefab.k` 37,423、`p_world.prefab.art.k` 1,846,389、`tilepack000..063.t.k/.art.k` 等），其容器头与 Android `.k` 同为 `ce b1 00 00 ...`。把 s1004 推入 IFS `res/main-android-hd/bundle/environment/world/s1004` 后 `MainResIndexCache.txt` 索引到 290 文件；重启进世界时先报 `AB文件大小与清单不一致 ... p_world.prefab.k (37423/28773)`；通过 PC `AbListCustomJson.json`（abUrl→顺序）+ `AbListFbBinHash_Split.bin`（第 idx 条 16 字节哈希）映射，逐一在 Android `AbListFbBin_Split.bin` 中定位哈希并临时把期望大小改为 PC 实际大小（290 项全部命中） | 大小校验绕过成功，但随后 Unity 报 `The AssetBundle 'p_scenestaticeffect.prefab.k' can't be loaded because it was not built with the right version or build target`（`p_world.prefab.art.k`、`p_world.prefab.k` 同样），`MapTerrainMgr.lua:142: attempt to index a boolean value (local 'asset')`；**PC 端 bundle 为 Windows 目标，Android 客户端不可用** |
| 恢复现场 | 重新推送原始 `AbListFbBin_Split.bin`（本地备份）覆盖临时修改；`rm -rf` IFS `main-android-hd/bundle/environment/world/s1004` 删除 PC bundle；重启客户端登录 `ORIGINAL_LOGIN109` → `ORIGINAL_SCENE_POST_ENTERED CityScene`，城市场景正常；保留已推送的地图 bytes（它们为平台无关数据，不再造成报错） | 不留下修改过的清单/不兼容 bundle；城市玩法不受影响 |
| 队列动作加固 | `server/game_logic.py`：`929 CityEventCancel` 普通队列取消新增 `_refund_resources(target.cost)` 全额退款（与预约取消一致，受仓库上限钳制），日志增加 `refund=...`；`454 CityEventSpeedUp` 维持 `speed_up_ms += speedUpSec*1000` 后 `finish_due_queues`；`145 CityEventFinish` 将 end 置为 now-1 后完成并推送 `RootAttrNtf`；`make_frame` 补测试 `test_queue_speedup_finish_and_cancel_refund`：磨坊 141→454(2000s)→455+552、磨坊 Lv11；伐木场 141→145→146+552、伐木场 Lv11；民居 141→929→930+552、退款 110k 木/36k 石/金、等级保持 10、预约队列为空 | 这是协议/单测级验证（实机按钮未逐点；预约取消/晋升已在 Round 16 实机） |
| 测试与运行 | `run-tests.cmd` / `python -m unittest discover -s server\tests` | Round 17 当时 **54 项通过**（`test_protocol` 30 + `test_e2e` 4 + `test_battle` 20；Round 18 为 55 项、Round 20 为 56 项、Round 21 为 57 项、Round 22 为 58 项、Round 23 为 59 项、Round 24 为 60 项、Round 25 为 61 项、Round 26 为 63 项、Round 27 为 64 项、Round 28 仍为 64 项（`test_mail_system` 扩充 extraData 断言）、Round 29 仍为 64 项（`test_mail_system` 增补 514 收藏断言）、Round 30 仍为 64 项（收官回归），见 §20/§22/§23/§24/§25/§26/§27/§28/§29/§30/§31/§32）；服务端 PID 32148、客户端 PID 2310 在线；标准存档 TC Lv15、磨坊/伐木场 Lv11、时代 4、资源 120万/150万/120万/120万、势力 2,675、战力 835,915、繁荣度 118,050、仓库上限 600万 |

> 说明与结论：①**世界地图结论修正**：Round 15/16 的“base-only 缺全部地图数据”只对了一半——**地图字节（bytes_story/story_1004 等）可从本机 PC 参考客户端补齐并在 Android 加载**，补后缺失字节报错与 `InitOutsideBigCityManorLine` 崩溃均消失；真正剩余的是**平台相关的世界场景 bundle**。②PC 端 `main-win-hd-china/bundle/environment/world/s1004` 是 Windows AssetBundle，不能跨平台给 Android 客户端使用（Unity 明确报 build target 不符）；临时改写 `AbListFbBin_Split.bin` 仅用于证实这一点，已恢复。③**下一步解除 M4 阻塞需要**：Android 目标的 `main-android-hd/bundle/environment/world/s1004/*`（290 文件；可能还需 `effects_s4`、故事专属 `building_*` 等，按 logcat 继续补齐）——可从完整 Android CDN 镜像/备份获取，或按 Prefab 结构自建占位 bundle；拿到后可继续世界实体同步（`userAttr.worldInfo`/`sceneUserAttr` 场景实体、资源地、蛮族、行军）与战报协议。④队列的 454/145/929（普通队列退款）本轮为单测级验证；`GatherTrainingSoldier`/`SoldierTraining` 等 M3 士兵训练、英雄升级/升星仍未接入（本轮调研了 `SoldierTrainingConf`/`SoldierConf` 与客户端 `modbundle_soldier` 的请求链路，留下轮实现：`SoldierConfData` 给出 精锐剑士 costfood=100/costtime=5s/needbuildingtype=206/needbuildinglevel=10，`SoldierTraining_C2S(155)` 字段 `{id,number,buildingID,isOneClickFinish,barrackId}`，`cityEventSoldierTraining` 队列类型 `CQT_ShieldTraining=5`）。⑤`scripts/stage-world-bytes.ps1` 已加入项目脚本；`analysis/r17_ab` 为临时分析产物（非运行必需）。

## 20. 第二十一轮验收（2026-12-27 / Round 18）

| 动作 | 数据来源/协议 | 服务端/客户端结果 | 截图/证据 |
|---|---|---|---|
| 训练配置导出 | 解密 `analysis/decrypted_pbin/SoldierConf_*.pbin`（`ResBattleCore.pb` → `SoldierConf{1:id,2:type,3:level,5:attack,6:defence,7:hp,8:movespeedinmap,9:collectload,10:fightvalue,13:costfood,14:costwood,15:coststone,16:costgold,17:costtime,23:needbuildingtype,24:needbuildinglevel}`）；仅导出需 206/232/209/224 兵营的兵种 | `analysis/extract_soldier_train.py` → `server/soldier_train.json`（62 行）；精锐剑士 `101001003`：cost `{2:100}`、`cost_sec=5`、need 206/Lv10、queue_type=5；`101001002` 需 Lv5、`101001001` 需 Lv1；枪/骑/弓兵营分别 232/209/224 → queue_type 8/7/6 | `server/soldier_train.json` |
| 屯兵上限 buffer 定位与补齐 | `SoldierUtil.GetTrainLimitNum` / `GetTrainSolder…` 读取 `BUFFER_ID_ARMY_TRAININGCAPACITY=3012`（以及 1253 `ACCUMULATESOLDIERS_LIMIT`、3013/3014/3015 各兵营训练数量加成）；此前无这些 buffer | 首次打开 `Menu_SoldierTraining`（剑士营 Lv10、已有 精锐剑士 1500）显示“**士兵总数已达当前屯兵上限: 0**”+“提升屯兵上限”，无滑块；在 `clientBufferCacheMap` 增加 3012=6000（并加 1253/3013/3014/3015=6000 沙盒值）后面板出现滑块：**数量 2100、消耗 21万食物、时长 02:55:00**（=2100×5s，验证 `costfood=100`、`costtime=5s`） | `66-train-panel-2100.png` |
| 训练请求 `155` 实测 | 城市点击剑士营（1000,625）→ 菜单“训练”（1337,551）→ `Menu_SoldierTraining`；点“训练”（1495,1017）→ `SoldierTraining_C2S` body `20 00 08 abce9430 18 07 28 00 10 b410` = `{4:isOneClickFinish=0, 1:id=soldierID=101001003, 3:buildingID=7, 5:barrackId=0, 2:number=2100}` | 服务端日志 `SoldierTraining queued queue=5 building=7 soldier=101001003 number=2100 cost={2:210000} single_ms=5000 oneclick=0 barrack=0`；回 `156 note=training` + `RootAttrNtf`；食物 **150万→129万**（扣 210,000），`soldier_train_queue=[{id:5,queue_type:5,building_id:7,soldier_id:101001003,soldier_num:2100,gather_num:0,single_ms:5000,cost:{'2':210000}}]`；`cityQueueInfo` 下发 `cityQueue` 忙碌项 `{id:5,type:5,state:1,occupiedBuildingId:7}` + `cityEventSoldierTraining(3)`（soldierID/soldierNum/gatherNum/lastGatherMillSec/singleCostMillSec/unTrainedSoldierWhenCancle）+ `cityBuilding(7).occupiedQueueId=5` + `cityInfo.barrackInfo={buidingType:206,soldierId:101001003,presetTeamId:1}` | `analysis/r18_l2.png` 等 |
| tick 逐兵入账 | `advance_soldier_training` 在 `_tick_once` 中执行（每 5 秒 1 人；存在训练队列时 tick 间隔降到 1 秒） | 日志 `tick: soldier training progressed for client #3: [(5, 101001003, 4, 4, 2100)]`、随后 `[(5, 101001003, 1, 5, 2100)]`、`…(1, 6, 2100)`、`…(1, 7, 2100)`；`soldier_counts[101001003].in_city 1500→1507`，面板“已有数量”同步 **1500→1507**；食物 129万 | `67-training-progress-1507.png` |
| 训练完成（缩短队列验证） | 将训练队列缩短为 `soldier_num=30,gather_num=29,in_city=1529,last_gather_ms=now-5000` 后重启；tick 收集最后 1 人 | 日志 `tick: soldier training progressed for client #3: [(5, 101001003, 1, 30, 30)]`；`soldier_train_queue=[]`、`soldier_counts[101001003].in_city=1530`；重启客户端打开训练面板“已有数量 **1530**”（训练完成已入账；队列清空） | `68-training-complete-1530.png` |
| 协议单测 | 新增 `test_soldier_training_queue_and_cancel`（`test_protocol.py`） | 覆盖：155 入队扣 100 食物/人、队列字段、cityEventSoldierTraining(3) 字段、cityQueue type5 Busy/occupiedBuildingId=7、`occupiedQueueId=5`、tick 每 5s 入账 1 人、完成入账 10 人、二次 155 追加（4+2 → soldier_num=6、cost=600）、929 取消退未训练 4 人 400 食物且已训练 2 人保留、错误兵营 `WRONG_BARRACKS`、`GatherTrainingSoldier 619→620 + RootAttrNtf` 收集；全套 **55 项通过**（test_protocol 31 + e2e 4 + battle 20） | `run-tests.cmd` |
| 标准存档恢复 | 实机验证后恢复 `analysis/save_canonical_r18_clean.json`（=Round 17 标准档） | 服务端 PID 33784、客户端 PID 8183 在线；TC Lv15、时代 4、资源 120万/150万/120万/120万、精锐剑士 **1500**、兵员 1500/800/800/800、`soldier_train_queue=[]` | 城市 HUD 截图 `analysis/r18_final.png` |

> 说明与限制：①**已实现并实机**：剑士营→训练面板→训练 2100 精锐剑士→扣 21 万食物→tick 每 5 秒入账→已有数量实时增长→缩短队列后 tick 完成至 1530、队列清空。②**已知 UI 限制**：训练进行中时 `Menu_SoldierTraining` 仍显示输入区（滑块/数量/训练按钮）而非“训练中进度/取消/加速”状态；排查中尝试过 `cityQueue`/事件 id=5 与 7、`cityBuilding.occupiedQueueId`、`cityInfo.barrackInfo`，仍未使客户端把 `cityEventSoldierTraining` 识别为进行中训练队列（`GetTrainLimitNum` 未扣除在训人数，仍按库存算 2093/2100）。再次点击“训练”客户端未发出 `155`（无报错弹窗），因此“追加训练”UI 未实测；队列进度展示、取消/收集按钮、加速训练待后续定位客户端 `GetTrainingEventByBuildingQueueID`/`GetTrainingQueueID` 的键映射（第二十二轮/ Round 19 继续排查，见 §21）。③**协议侧已具备**：`155` 校验/扣费/入队/追加、tick 入账、`619/620` 收集、`929` 取消退款；其它兵营（枪/骑/弓）配置已导出（62 行）但实机只验证剑士营（206）。④士兵治疗（医院/伤兵）仍未实现；`SoldierTrainingConf` 的 `speedUpSecond`/`roadOfHonor` 尚未接入加速。⑤世界地图仍阻塞于 Android 版 `s1004` 世界 bundle（§19 不变）。⑥**第二十七轮（Round 24）已解决**：根因是训练面板依赖建筑 `occupiedQueueIds(8)`；补发后“训练中/倒计时/进度条/取消/加速”正常显示，取消→929 退款与自然完成气泡消失均实机（见 §26）；同一会话内取消后面板残留旧状态为已知问题（重登恢复）。

## 21. 第二十二轮验收（2026-12-27 / Round 19）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| tick 唤醒延迟问题 | 日志：训练入队 `SoldierTraining queued 14:06:11.651`（2100 精锐剑士），首个士兵入账 `tick: soldier training progressed ... [(5,101001003,4,4,2100)] 14:06:35.735`——延迟约 24 秒；原因：`_tick_loop` 在 30 秒结算周期开始前计算 `wait`，若训练队列在睡眠中段创建，下一次 tick 最迟 30 秒后才执行 | 训练刚开始时面板“已有数量”长时间不动；队列/单兵 5 秒规则本身正确 |
| tick 唤醒修复（`server/game.py`） | `_tick_loop` 将等待拆为 ≤1 秒切片；每个切片检查所有在线玩家是否有 `peasant_train_queue` 或 `soldier_train_queue`，有则立即结束等待并 `_tick_once()`；无队列时仍按 `interval`（默认 30s）结算，不增加无谓的资源结算日志 | 空闲时保持 30s 节奏；任一训练/村民队列存在时 1 秒节拍，队列创建后 ≤1s 内开始 tick，首个士兵按 5 秒规则准时入账 |
| 修复后实机复测 | 恢复标准档并重启服务端/客户端；点击剑士营→训练→“训练”发 `155`：`SoldierTraining queued 14:19:43.548` → 日志 `tick: soldier training progressed ... [(5,101001003,1,1,2100)] 14:19:49.196`（+5.65s）→ `[(5,101001003,1,2,2100)] 14:19:54.215`（+5.02s）；存档 `soldier_train_queue=[{id:5,gather_num:2,soldier_num:2100}]`、`in_city 1500→1502`；面板“已有数量”同步 1502、食物余 129万 | 首个士兵延迟由 ~24 秒降到 ~5.7 秒；训练入账节奏正确 |
| 训练进行中 UI 键映射排查（负结果） | 为在训练进行中让 `Menu_SoldierTraining` 显示进度/取消/加速界面，新增诊断字段并热推送（`push_root_attr.flag`）测试 15 组组合：`queue_id/event_id/commonData.queueID/occupiedQueueId` 取 5、7、101、101001003、1、0 等（含 `(5,5,5,5)`、`(5,7,5,5)`、`(7,5,7,7)`、`(7,7,5,7)`、`(5,5,7,7)`、`(101,101,101,7)`、`(7,101,101,7)`、`(7,101001003,101001003,7)` 等）；另加 `cityInfo.barrackInfo={buidingType:206,soldierId:101001003,presetTeamId:1}`、`cityBuilding(7).occupiedQueueId`、`soldier_train_queue` 的 `single_ms=3600000`（暂停推进以观察 UI） | 所有组合下面板仍显示训练输入区（数量 2100 / 消耗 21万 / 02:55:00 / 训练按钮），“已有数量”只随 tick 入账增长；`GetTrainLimitNum` 未把在训 30 人计入（仍显示 2100 而非 2070/4470）；再次点击“训练”客户端不发 `155`、无报错。判定 `GetTrainingEventByBuildingQueueID`/`GetTrainingQueueID` 依赖的键/字段并非上述简单组合，需进一步反编译客户端 Lua 或抓官方包对照；本轮未解决 |
| 诊断字段/代码 | `server/player_data.py` 序列化训练 `cityQueue`/事件时支持可选 `queue_id`、`event_id`、`common_queue_id`、`occupied_queue_id`（缺省回退 `id`），便于后续继续试验；`server/game.py` tick 唤醒修复 | 不影响默认行为；全套测试 55 项通过 |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r19_clean.json`（=Round 18 标准档）；服务端 PID 35280、客户端 PID 10517 在线；TC Lv15、时代 4、资源 120万/150万/120万/120万、精锐剑士 1500、无训练/建造/预约队列 | 城市 HUD 正常（`analysis/r19_final.png`） |

> 说明与下一步：①**已修复并实机验证**：训练入队后 tick 及时唤醒，首个士兵约 5.7 秒入账（此前最坏 ~30 秒）。②**仍未解决**：客户端训练进行中进度/取消/加速 UI；已排除 queue/event/common/occupied 的 15 组 id 组合及 barrackInfo/occupiedQueueId 的影响，下一步应从 `modbundle_soldier.tba`/`city__ctrl.tba` 反编译 `GetTrainingEventByBuildingQueueID`、`GetTrainingQueueID`、`GetTrainQueue` 或对照官方抓包确认键；服务端队列/扣费/入账/追加/取消/收集逻辑已有单测，训练数值与库存实机可见。③其余待办：士兵治疗、英雄升级/升星/天赋、世界地图 Android bundle（§19）、AOEPBIN。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §143）（历史记录；R149：装备锻造已实机闭环，见 §145）

## 22. 第二十三轮验收（2026-12-27 / Round 20）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 移动协议核对 | 149 `CityMoveBuilding_C2S_Msg`：`{1:buildingID int32, 2:newPos proto_BuildingPos{x,y,z float}, 3:delResourceID, 4:layoutId, 5:subType, 6:angleY}`；150 `CityMoveBuilding_S2C_Msg`：`{1:delResourceID, 2:newPos, 3:buildingID}`；`proto_CityBuilding` 支持 `subType(6)`/`angleY(18)` | 字段明确后实现 |
| 服务端实现（`server/game_logic.py`） | 新增 `t == 149`：解析 buildingID、newPos float32(x/y/z)、subType、angleY；校验建筑存在（否则 150 `error=1 BUILDING_NOT_FOUND`）、不在 `build_queue`（`BUILDING_IN_QUEUE`）、不在 `soldier_train_queue`（`TRAINING_IN_PROGRESS`）；更新存档 `x,y,z`（有值写 `sub_type/angle_y`）；回 150 `{1:0, 2:newPos, 3:buildingID}` + `RootAttrNtf` | 实机客户端实发 body 仅含 `2:newPos` 与 `1:buildingID`：`12 0f 0d 00001042 15 000069ba 1d 000028c2 08 07`（newPos=(36, -0.0008888, -42), buildingID=7）；`angleY=0, subType=0` |
| 序列化（`server/player_data.py`） | `cityBuilding` 在 `pos(4)` 后新增可选 `subType(6)`、`angleY(18)`（存档无键则省略，不影响既有 10 座建筑） | 重启后坐标从存档加载 |
| 协议单测 | 新增 `test_city_move_building`（`test_protocol.py`）：移动 id7 到 (30.5,0,-8.25)、angleY=90；断言 150+552、回复/UA 位置与 angleY(18)、未知建筑 999→`BUILDING_NOT_FOUND`、建造队列中→`BUILDING_IN_QUEUE` | 全套 **56 项通过**（`test_protocol` 32 + `test_e2e` 4 + `test_battle` 20） |
| 实机步骤 1：进入移动模式 | 恢复 `analysis/save_canonical_r19_clean.json` 并重启（服务端 PID 35108、客户端 PID 11096）；城市点击剑士营（1000,625）→ 菜单“移动”（1337,720）→ 进入移动模式：提示“点击建筑进行拖拽移动”，底部“放弃/确定”（截图 69 为拖拽后画面） | 移动模式 UI 正常；底部“确定”实际坐标约 **(880,1006)**（预览 783,895），此前记录的 (1057,697) 实测无效 |
| 实机步骤 2：拖拽与确定 | swipe (900,500)→(700,760)；点击“确定”(880,1006)：日志 `14:25:55,170 CSHeader type=149(cmd149) seq=61 err=0 body=19 120f0d0000104215000069ba1d000028c20807` → `14:25:55,172 CityMoveBuilding id=7 old=(22.0, 0.0, -16.0) new=(36.0, -0.000888824462890625, -42.0) angleY=0 subType=0` → `14:25:55,173 sent S2C type=150 note=moved hex=0013089601103d28acb3b5b1ab3430e4b3b5b1ab340800120f0d0000104215000069ba1d000028c21807` | 客户端发送 149 与 150 回复均验证；150 字段 `delResourceID=0`、`newPos`、`buildingID=7` |
| 实机步骤 3：落位与持久化 | 存档 `building 7: x=36.0, y=-0.000888824462890625, z=-42.0`；客户端建筑落位到新位置、移动按钮消失、无回弹（截图 70）；强制停止客户端并重启（新 PID 11670，`ORIGINAL_SCENE_POST_ENTERED CityScene`）后建筑仍在新位置（截图 71）；客户端仅出现既有的 `CityFlagCtrl`/`TowerOfBabelMgr` 非致命 Lua 报错 | 移动已持久化，重登按存档坐标渲染 |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r19_clean.json` 为 `server/data/players/player-7116277387.json`（另存 `analysis/save_canonical_r20_clean.json`）；服务端 PID 44924、客户端 PID 12100 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、资源 120万/150万/120万/120万、精锐剑士 1500、无任何队列、建筑 7 回到 (22,-16) | 标准档 HUD 正常 |
| 前置排查（负结果） | ① 客户端 `.tba` Lua 包（`modbundle_soldier.tba` 353KB、`city__ctrl.tba` 473KB、`city.tba` 959KB）头部 `4e 61 bc 00` + 字符串混淆（明文 `RequestBuildingMoveA2S` 等可见，但函数体为自定义混淆字节码），本机无 lua/luac/unluac/ghidra/r2，无法反编译 `GetTrainingEventByBuildingQueueID`；② PC 参考客户端与 APK 的 `HeroConfigData.pbin`(286KB)、`CombatHeroSkillConf.pbin`(3.0MB)、`HeroTalentConfData.pbin`(98KB) 为 AOEPBIN/encrypt，可读分片 `CombatHeroSkillConf_14/15/18/20/21/23` 的 ID 区间不含 2000xx（孙武等 8 个技能）；PC `doc/ifs/res` 缓存只含 `cfg`，无解密缓存 | 训练进行中 UI 键映射、真实英雄/技能数据仍待反编译或官方抓包；本轮转向已确认协议的建筑移动并完成 |

> 说明与限制：①**已实现并实机验证**：单座内城建筑（剑士营 id7）从“移动”→拖拽→确定→落位→重启持久化的完整闭环，服务端按存档坐标持久化并回包。②客户端实发包只带 `newPos` 与 `buildingID`（未发 `subType`/`angleY`/`delResourceID`/`layoutId`），故本次实机仅验证位置移动；`angleY`/`subType` 路径为单测覆盖。③未测试：多次移动/多建筑移动、拖拽越界或非法位置的客户端校验、移动资源消耗（`delResourceID` 恒 0，当前无成本）、拆除 `RecycleBuilding`、城堡设施预约。④其余已知限制同 §21（训练进行中 UI、士兵治疗、英雄升级、世界地图 Android bundle、AOEPBIN）。

## 23. 第二十四轮验收（2026-12-27 / Round 21）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 城堡设施入口 | 城市→城堡（id2，type 208，屏幕约 955,317）→菜单“城堡设施”（1327,348）→`Menu_CastleTech_UGUI`；界面显示设施卡片与页签 1/2/3…（后勤营、英雄训练场/防具所/补给站、兵工坊…）；进入前无任何设施协议请求 | 客户端已有完整 UI，入口可达；数据全部由 `userAttr` 提供 |
| 配置导出 | story-1004 `pbin_story/data_story_1004/CastleTechConfData_replace.pbin`（`com.tencent...` 可读，228 行；base 298 行不用于 story 1004）→ 新增 `analysis/extract_castle_tech.py` → `server/castle_tech.json`：18 个 tech（101/201/202/203/301/401-404/501-503/601/701-704/801）、8 个页面；费用 field11/12/13→木/石/金，耗时 field9 秒，需求 field7={201 城镇中心, 11..20}，效果 field34{attr,value}（101 Lv1→attr 6001 +2000 出征上限），名称/描述 field19/22/40/23/56；立刻升级固定 18 帝国币 | 与面板逐项一致：101 Lv1 4.1万/4.1万/5.5万/00:16:20；201 Lv1 1.6万/2.5万/4.1万/00:21:50；301 Lv1 10万×3/1天16:00:00 |
| 协议/校验 | `ResearchTech 202` 实包 `180008651002`（{1:101,2:2,3:0}）与 `086510021801`（{1:101,2:2,3:1}）；服务端校验：行存在/未满级（`TECH_MAX_LEVEL`）、建筑存在且为城堡 208（`WRONG_BUILDING`）、城镇中心等级（`NEED_BUILDING_LEVEL`）、同科技/队列占用（`TECH_RESEARCHING`/`TECH_QUEUE_BUSY`）、资源（`RESOURCE_NOT_ENOUGH`）、帝国币（`COIN_NOT_ENOUGH`）；成功回 `203`+`RootAttrNtf` | 单测与实机一致 |
| 数据下发 | `userAttr.castleTech(71)`：techInfo(1) `{id, level, occupiedQueueID, isEffet, effectLv}` + totalResearchCnt(2)；`cityQueue` **始终**含 type18 槽（Busy/occupiedBuildingId=2 或 Idle/0）；`cityEventCastleTechResearch(9)`={1:id=18, 2:techID, 3:commonData{start, speedUp, end, queueID=18, buildingID=2, cost}}；`cityBuilding(2).occupiedQueueId=18` 与 `occupiedQueueIds=[18]` | 面板显示“正在升级”、倒计时与进度条；完成后 Idle 槽清除残留忙碌状态 |
| 实机：队列研究 Lv1 | 后勤营“升级”→ `202 {tech:101, building:2, oneclick:0}` → 日志 `ResearchTech tech=101 building=2 level=1 oneclick=False cost={1:41000,3:41000,4:55000}`；HUD 木 120.8万→116.8万、石同、金 120.8万→115.4万；`castle_tech_queue=[{id:18, tech_id:101, level:1, end-start=980000}]`；面板显示“正在升级”+进度条；缩短到 90s 后打开面板显示 `00:00:12`、进度约 96% | 入队、扣费、倒计时/进度 UI 验证。注：若**在面板已打开的状态下**点击升级，首次倒计时曾显示 `22:00:00`/`1天00:00:01` 静态异常（服务端 end-start 正确为 980000ms）；之后每次“面板打开前研究已进行/重开面板”均显示正确（00:08:44、00:00:12），属客户端面板刷新时序问题，待后续复查 |
| 实机：研究中“立刻升级” | 点“立刻升级”→ `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 18 帝国币 立刻完成设施升级?”→确定 → 客户端发 `454 body 0812180010022012` = `{1:18, 2:ESUT_DIAMOND=2, 3:speedUpSec=0, 4:money=18}`（speedUpSec=0，需服务端按 money 立即完成）→ 服务端 `CityEventSpeedUp(castle-tech) queue=18 type=2 sec=0 money=18 completed=[(101,1)]`；帝国币 215268→215250；面板 1/15、等级 1→2、部队出征上限 2000→4000、下一级 5.1万/5.1万/6.8万/00:20:30 | 实机闭环。期间发现并修复两处：①帝国币只扣 `coins[2]` 会被下一 tick 按资源 #7 镜像回滚 → 新增 `_spend_copper` 同步扣资源 #7；②完成 RootAttrNtf 不含 type-18 槽导致“正在升级”残留 → 改为始终下发 Idle 槽 |
| 实机：计时完成 | 升到 Lv2（`202 level=2 cost={1:51000,3:51000,4:68000}`，1230s）后将存档 end 缩短到 90s 并重启；打开面板显示“正在升级 00:00:12”；到期由客户端发 `145` → `CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`；面板**无需重开**即切回空闲：后勤营 2/15、等级 2→3、上限 4000→6000、需求 6.4万/6.4万/8.5万、升级 00:25:40；存档 `castle_tech={'101':2}`、队列空 | 完成、145 路径与 UI 自动刷新验证 |
| 实机：空闲态立刻升级 | 空闲点“立刻升级”→确认 → `202 body 086510021801` oneclick=True → `ResearchTech tech=101 building=2 level=4 oneclick=True cost={1:80000,3:80000,4:110000} coin=18` → 后勤营 4/15、等级 4→5、上限 8000→10000、需求 10万/10万/13万/00:40:00；帝国币与资源 #7 均为 215250（同步扣 18）；无错误弹窗 | 202 oneclick 即时完成实机验证；另观察到空闲态偶发先发探测 454，服务端对 `ESUT_DIAMOND + money>0` 且无队列请求回 noop 成功（避免 `protoId: 454 errorCode: 1` 弹窗） |
| 持久化与重启 | 完成 Lv1 后强制停止客户端/服务端并重启，重新进入城堡设施：后勤营仍 1/15、等级 1→2、上限 2000→4000、升级 00:20:30 | 等级写入存档并随 RootAttrNtf 正确恢复 |
| 单测 | 新增 `test_castle_tech_research`（`test_protocol.py`）：TC Lv10 拒绝 `NEED_BUILDING_LEVEL`、错误建筑 `WRONG_BUILDING`、Lv1 入队扣 4.1万/4.1万/5.5万、castleTech(71)/occupiedQueueID=18、cityQueue type18 与事件 9 字段、TECH_RESEARCHING/TECH_QUEUE_BUSY、454 加速完成 Lv1、929 取消全额退款、空闲 454 探测 noop、202 oneclick 扣 18 币并完成 201、454 ESUT_DIAMOND 完成 Lv2（币与资源 #7 同步扣）、币不足 `COIN_NOT_ENOUGH`、满级 `TECH_MAX_LEVEL`、资源不足 | 全套 **57 项通过**（`test_protocol` 33 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r20_clean.json` 为 `server/data/players/player-7116277387.json`（另存 `analysis/save_canonical_r21_clean.json`）；服务端 PID 36192、客户端 PID 17433 在线；TC Lv15、时代 4、资源 120万/150万/120万/120万、帝国币 215268、精锐剑士 1500、`castle_tech={}`、无队列 | 标准档 HUD 正常 |

> 说明与限制：①**已实机验证**：城堡设施面板、研究入队扣费、研究中进度条/倒计时、立刻升级（454 帝国币立即完成）、计时完成（145）并自动回到空闲、空闲态立刻升级（202 oneclick）、重启后等级持久化。②配置来自 story-1004 `_replace` 表（228 行），未叠加 base 298 行（story 1004 整体替换，无 `_merge`）。③未完成/限制：**城堡设施预约**（`CQT_CastleTechResearchReady=73`、`cityEventCastleTechResearchReady(27)`、5 个预约槽、预约请求与自动晋升）未实现；研究队列固定单槽（id=18）；设施效果（如 6001 出征上限 +2000）已导出并在面板显示（客户端按配置计算），`castle_tech_effects()` 可按属性求和，但尚未接入行军/战斗系统（世界地图仍阻塞）；仅实机操作后勤营（101），其它设施只核对配置与面板数值；454 加速滑块（speedUpSec>0）与 929 取消仅单测。

## 24. 第二十五轮验收（2026-12-27 / Round 22）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 预约按钮条件 | `Menu_CastleTech_UGUI` 的 `m_BtnReservation` 受 `NFUE_ReservedFeature6(1006)` 与 `CheckHasEmptyReadyCastleQueue` 控制；`cityQueueInfo` 需 5 个 `CQT_CastleTechResearchReady(73)` 槽以计算 `maxReadyCastleNumber=5` | `_feature_unlock()` 增加 feature id 1006 `isUnlock=true`；`cityQueue` 始终下发 5 个 type-73 槽（id 201–205；Busy 时 occupiedBuildingId=2，空闲 Idle/0） |
| 预约请求抓包 | 研究中选中英雄训练场：底部出现“预约升级 00:21:50”；点击发 `202 body 1002180008c901` = `{1:techID=201, 2:buildingID=2, 3:isOneClickFinish=0}`（与开始研究同结构）；服务端在 `castle_tech_queue` 非空时走预约分支 → `ResearchTech(ready) tech=201 building=2 level=1 ready_id=201 cost={1:16000,3:25000,4:41000}`，回 203 `ready=201` + RootAttrNtf；HUD 木 117万→115万、石 117万→114万、金 115万→111万 | 预约入队/扣款/界面识别验证 |
| 预约 UI | 英雄训练场卡片显示“预约排队中 1”；底部按钮变为“立刻升级(18)”+“取消预约”；`castleTech(71)` 中 101 occupied=18、201 occupied=201；`cityQueue` 槽 201 Busy/occupiedBuildingId=2，其余 4 槽 Idle；`cityEventTechResearchReady(27)`={id=201, commonData{start,end=+30天,queueID=201,buildingID=2,cost}, updateTime, techID=201} | 客户端全部识别 |
| 取消预约 | 点击“取消预约”发 `929 body 08c901`（{1:201}）→ `CityEventCancel(castle-ready) id=201 tech=201 level=1 refund={1:16000,3:25000,4:41000}` → 930；预约清空、资源退回、卡片恢复、底部恢复“预约升级 00:21:50” | 退款与槽位释放验证 |
| 预约持久化 | 重新预约（ready_id=201）后强制停止客户端/服务端并重启：打开城堡设施，后勤营卡片倒计时 `00:13:22`、英雄训练场仍“预约排队中 1” | 预约写入存档并恢复 |
| 预约中“立刻升级” | 选中预约中的英雄训练场点立刻升级→确认 → 客户端发 `202 body 1002180108c901`（{1:201, 2:2, 3:isOneClickFinish=1}）→ `ResearchTech(ready-instant) tech=201 level=1 ready_id=201 coin=18` → 英雄训练场 1/15、等级 1→2、英雄武力值 3→6、下一级 2.1万/3.1万/5.1万/00:27:20；预约清空；**后勤营研究继续进行**（剩余 777s，卡片倒计时 00:12:58）；帝国币 215268→215250 与资源 #7 同步 | 预约中立即完成实机验证（Round 21 时此路径误回 `TECH_ALREADY_READY`，本轮按客户端语义实现） |
| 自动晋升 | 再预约英雄防具所 202 Lv1（`ResearchTech(ready) tech=202 ... ready_id=201`）→ 选中后勤营点立刻升级→确认 → `454 body 0812100218002012` → `CityEventSpeedUp(castle-tech) queue=18 type=2 sec=0 money=18 completed=[(101,1)]` → 后勤营 1/15、等级 1→2、上限 2000→4000；预约的英雄防具所自动晋升为研究中（卡片倒计时 `00:21:47`），预约清空，`castle_tech={'201':1,'101':1}`、active=[(202,1,1310s)]、coins 215232 | 完成→自动晋升实机验证；取消当前研究→晋升由单测覆盖 |
| 单测 | 新增 `test_castle_tech_reservation`：featureUnlock 1006、5 个 type-73 空槽、研究中 202 转预约扣 1.6万/2.5万/4.1万、事件 27 字段（end 远期/queueID=buildingID=2）、castleTech occupied=18/预约槽、同科技可预约下一级、重复预约 `TECH_ALREADY_READY`、错误建筑、满 5 `READY_QUEUE_FULL`、929 取消预约退款、槽位复用、145 预约幂等 `ready-queued-research`（回 146）、145 完成当前研究自动晋升（201，1310s）、929 取消当前研究退款并晋升（101 Lv2，1230s）、454 完成并晋升（203，1310s）、预约中 202 oneclick 立即完成（`instant-ready`，仅扣 18 币、active 不变）、未预约科技 202 oneclick 立即完成（`instant-while-busy`，扣资源+18 币）、币不足 `COIN_NOT_ENOUGH`；并更新 `test_castle_tech_research` 中“研究中再次 202”由拒绝改为预约后取消 | 全套 **58 项通过**（`test_protocol` 34 + `test_e2e` 4 + `test_battle` 20） |
| Round 21 倒计时异常复查 | 本轮在“始终下发 type-18 槽”后，于面板打开状态下点击升级：倒计时立即显示 `00:16:16` 并随时间递减（`00:16:03`、`00:15:52`…），未再出现 `22:00:00`/`1天00:00:01` | 该异常与本轮修复的槽位合并残留相关，视为已消除 |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r21_clean.json`（另存 `analysis/save_canonical_r22_clean.json`）；服务端 PID 44516、客户端 PID 19442 在线；TC Lv15、时代 4、资源 120万/150万/120万/120万、帝国币 215268、精锐剑士 1500、`castle_tech={}`、无研究/预约/建造/训练队列 | 标准档 HUD 正常 |

> 说明与限制：①**已实机验证**：预约按钮出现、预约入队扣款与“预约排队中”UI、取消预约退款、重启后预约保留、预约中立刻升级（202 oneclick，不影响进行中研究）、454 完成后预约自动晋升。②未实机：145 计时完成后晋升、取消当前研究后晋升、未预约科技在研究中 oneclick 立即完成（均单测覆盖）；预约上限 5 已单测（未实机排满 5 个）。③研究仍固定单槽（id=18）；设施效果（出征上限等）未接入行军/战斗；预约结束时间取 30 天后（与建筑预约一致，等待晋升时客户端不发 145；145 对预约幂等 ack）。④“学院研究中仍不可升级建筑”的规则属于学院科技（CQT_TechResearch），本服务端未实现学院科技，本轮未覆盖；征兵/城堡设施研究期间升级建筑未加限制。

## 25. 第二十六轮验收（2026-12-27 / Round 23）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 效果映射 | `CastleTechConfData` field34 的 GameBufferId：30220/30230/30240 全体英雄武力/守备/谋略（英雄训练场/防具所/补给站，+3/级）；30221/30222/30223 勇武型/统率型/智谋型英雄武力+守备+谋略（英勇之剑/统御皇冠/谋略之杖，+1.5/级）；6001 `BUFFER_ID_VN_MARCHSOLDIERLIMIT` 部队出征上限（后勤营，+2000/级）；20001–20004 剑/枪/骑/弓攻击 +1.5%/级（刀剑坊/长枪坊/战马营/弓弩营）；20031–20034 兵种防御 +1.5%/级（盾墙/枪靶/驰道/箭垛）；2917/2918 精英兵种解锁仅导出 | 效果值是该等级的总加成（101 Lv1=2000、Lv2=4000），`castle_tech_effects` 改为按当前等级取值（原逐级累加会得到 6000，已修正并更新测试） |
| 英雄类型确认 | 实机英雄面板逐个查看：孙武(14)“智谋超群 攻击·准备”、曹操(18)“智谋超群 辅助·被动”、腓力四世(16)“智谋超群 攻击·准备”、艳后(4)“智谋超群 辅助·追击” → 4 名英雄均为智谋型；`HERO_TYPE_BY_ID={14:3,18:3,16:3,4:3}` | 503 谋略之杖对 4 名英雄生效；501/502 对未拥有的勇武/统率型英雄保留映射 |
| 领兵/出征上限语义确认 | 对照实验：把英雄 14 的 `march_solider_limit_up` 改 0、曹操改 16000、腓力四世改 12000 后热推送：英雄面板“领兵”仍显示 8000（来自 `HeroLvConfigData` 等级值：Lv20=8000、Lv15=6000、Lv10=4000）；编队界面“编队士兵数量”变为 `1,500/28,000`（=0+16000+12000），恢复标准档（各 8000）为 `1,500/24,000` | 编队上限 = 队伍英雄 `marchSoliderLimitUp(10)` 之和；6001 出征上限按每名英雄 +value 计入字段 10 |
| 实现（英雄/编队） | `server/player_data.py`：`hero_property_values(h, p)` 叠加 `hero_castle_tech_bonus`（30220/30230/30240 + 类型 30221–30223 加到武力/守备/谋略，四舍五入保留 2 位）；`_hero_entry(h, p)` 的 `property(19)` 与 `marchSoliderLimitUp(10)` 同步注入（`userAttr.heroInfo` 与 `sceneUserAttr.heroData` 均用）；新增 `castle_tech_march_limit`、`arm_type_of_soldier`（101/102/103/104→剑/枪/骑/弓；占位 soldier_id=1 按精锐剑士）、`castle_tech_arm_mods` | 单测 `test_castle_tech_effects_on_heroes_and_army` 覆盖 UA/scene 字段与清零恢复 |
| 实现（战斗引擎） | `server/sim_battle.py`：`_hero_from_save(h, player)` 使用加成后的三维；`build_attacker` 将兵种攻击%→`extra_damage_up`、兵种防御%→`extra_damage_down`；`run_sample_battle(..., castle_tech=...)` 可指定设施等级；`main()` 输出基线 `analysis/sample_battle_report.json` 与加成对照 `analysis/sample_battle_report_tech.json` | 战斗伤害 = 英雄属性 × 技能倍率 × damage_scale × 减伤 × (1+增伤-减伤)；设施加成通过属性与增伤/减伤进入现有规则，不改变原公式 |
| 实机：英雄三维 | 重新恢复标准档并重启（客户端 PID 20288/服务端 35444）：研究前 孙武 160.00/176.00/144.00/80.00、曹操 156.00/171.60/140.40/78.00；依次“立刻升级”后勤营 Lv1、英雄训练场 Lv1、英雄防具所 Lv1、英雄补给站 Lv1（共 4×18=72 帝国币；资源木 -4.1万-1.6万×3、石 -4.1万-2.5万×3、金 -5.5万-4.1万×3）；`castle_tech={'101':1,'202':1,'201':1,'203':1}`；英雄面板更新为 **孙武 武力 163.00、守备 179.00、谋略 147.00、摧城 80.00**；**曹操 武力 159.00、守备 174.60、谋略 143.40、摧城 78.00**；领兵仍 8000 | 全体英雄三维加成实机验证（截图 82、84、86） |
| 实机：编队上限 | 研究前编队界面 `1,500/24,000`；后勤营 Lv1 后 `1,500/30,000`（每名英雄 8000+2000=10000，三名英雄合计 30000） | 6001 部队出征上限实机验证（截图 83、85） |
| 战斗对照 | `python server/sim_battle.py`（seed=20261227，1500 精锐剑士+孙武/曹操/腓力四世 vs 两队守军共 1600）：无设施 `attacker_win` 7 回合、攻方剩余 1326（损 174、死 61）、守军伤害 2640、攻方总伤害 15999；设施 `{101:2,201:1,202:1,203:1,503:1,401:2,701:1}` → `attacker_win` 6 回合、攻方剩余 1359（损 141）、守军伤害 2208、攻方总伤害 16002 | 设施加成（英雄三维 +4.5、剑士攻击 +3%、剑士防御 +1.5%）在战斗引擎中生效：更快获胜、战损更低；单测断言同种子伤害提升且承受伤害/战损不增 |
| 单测 | 新增 `test_castle_tech_effects_on_heroes_and_army`：基础三维/效果为空、201/202/203+503 后 孙武 164.5/180.5/148.5/80、曹操同步、101 Lv2→出征上限 4000→UA heroInfo/scene heroData `marchSoliderLimitUp`=12000、`arm_type_of_soldier` 四兵种、401 Lv2+701 Lv1→剑士 (0.03,0.015)/枪兵 (0,0)、`build_attacker` 的 force/strategy/defense/extra_damage_up/extra_damage_down、同种子战斗对照（攻方伤害更高、守军伤害与攻方战损不增）、清空科技恢复基线 | 全套 **59 项通过**（`test_protocol` 35 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r22_clean.json`（另存 `analysis/save_canonical_r23_clean.json`）；服务端 PID 37876、客户端 PID 21435 在线；TC Lv15、时代 4、资源 120万/150万/120万/120万、帝国币 215268、精锐剑士 1500、`castle_tech={}`、英雄 `march_solider_limit_up=8000`、无队列 | 标准档 HUD 正常 |

> 说明与限制：①**已实机验证**：设施研究后英雄三维在英雄面板即时变化（孙武/曹操）、编队上限由 24,000 提升到 30,000（后勤营 Lv1）。②**已单测/模拟验证**：503 类型加成、兵种攻防%、战斗引擎对照（设施加成使 7→6 回合、剩余 1326→1359、守军伤害 2640→2208）。③沙盒解释：6001 部队出征上限按“每名英雄 +value 计入 `marchSoliderLimitUp`”，3 人队合计 +3×value（官方可能按总上限结算，未能在客户端外验证）；英雄类型映射 14/18/16/4→智谋型依据英雄面板标签“智谋超群”，其它英雄未映射。④设施效果尚未接入行军/大地图系统（世界地图缺 Android 版本 `s1004` 世界 bundle）；战斗目前仍为 `battle.py`/`sim_battle.py` 离线引擎与战报样本，未与城市/世界协议打通。⑤英雄升级/升星/技能升级、士兵治疗、训练进行中 UI、AOEPBIN 未完成。

## 26. 第二十七轮验收（2026-12-27 / Round 24）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 根因定位（训练面板进行中 UI） | Round 18/19/21 只补了 `cityBuilding.occupiedQueueId(5)` 并试验队列/事件 id 组合，面板始终停在输入区；Round 21 为建筑补发 `occupiedQueueIds(8)`（repeated int32，建造/训练/研究占用）后，点击“训练”即切换为“训练中 2100 / 剩余时间 02:54:55 / 进度条 / ✕取消 / 加速”；`cityQueue` 始终下发训练槽 type 5–8 与 `*_is_cleared` 清除标记后仍正常显示 | 根因 = 缺少 `occupiedQueueIds(8)`；仅 `occupiedQueueId(5)` 不够 |
| 实机：进入训练中 | 恢复标准档重启（多次验证：服务端 34392/37936、客户端 22174/23480 等）；剑士营→训练→点击“训练” → `CSHeader type=155 body 20001807280010b41008abce9430` → `SoldierTraining queued queue=5 building=7 soldier=101001003 number=2100 cost={2:210000} single_ms=5000`；食物 151万→130万；面板：已有数量 1500、训练中 2100、剩余时间 02:54:55、进度条、底部“加速”、右侧 ✕ | 进行中 UI 实机显示（截图 87） |
| 实机：实时刷新 | 约 13 秒后同面板（未重开）：已有数量 1506、剩余时间 02:54:25；日志 `tick: soldier training progressed ...` 每 5 秒入账 1 人；存档 in_city 1500→1506 | 倒计时/已有数量/进度随 tick 刷新（截图 88） |
| 实机：取消训练 | 点 ✕ → 确认框“取消训练后，将根据队列中未完成的士兵数量返还100%未使用训练资源，本次取消资源返还 20.9万” → 确定 → `929 body 0805` = {1:5} → `CityEventCancel(training) id=5 soldier=101001003 gathered=7/2100 refund={2:209300}` → 930；食物 130万→151万（+209300）；已训练 7 人保留（in_city 1507）；队列空 | 取消/退款实机（截图 89）；此前仅单测 |
| 同一会话残留（已知问题） | 取消后 5–6 秒截图：面板仍显示“训练中 2099 / 剩余时间 02:54:51”（已有数量已更新 1501）；重新打开面板显示“待收取 0/0 / 剩余时间 03:47:15”；服务端队列为空。尝试 `cityEventSoldierTraining_deleted(2003)` 与 `*_is_cleared=true`（4001/4002/4003/4006/4009/4026/4027，开头先清后发）两种全量同步，客户端 `DataMerger` 未清除已打开面板/本地缓存；重新登录（全新 RootAttrNtf）后恢复输入态 | 服务端数据正确；客户端会话内缓存残留待后续处理；截图 92 |
| 实机：自然完成 | 构造 3 人训练队列（`last_gather_ms=+70s`，完成于 +85s），tick 在 15:33:32/37/42 入账 3 人（`tick: soldier training progressed [(5,101001003,1,1,3)]`…）；完成前城市剑士营上方显示气泡“训练中 00:00:18”，完成后气泡消失；精锐剑士 1500→1503、队列空 | 完成状态与城市气泡实机（截图 90、91） |
| 训练加速按钮 | 进行中面板底部“加速”点击后无请求、无弹窗（logcat 无新 UI、服务端无 454）——无加速道具（道具系统未实现）；服务端已补 `454` 训练分支（ESUT_ITEM：`speed_up_ms` 累加 + `last_gather_ms` 前移结算）与 `145` 训练完成/幂等 ack，由单测覆盖 | 加速 UI 未实机 |
| 协议补全与序列化 | `cityQueue` 始终下发训练槽 type 5–8（Idle/Busy，id=队列类型，Busy occupiedBuildingId=兵营 id）；`cityQueueInfo` 开头发送 `cityQueue_is_cleared(4001)`、`cityEventBuilding_is_cleared(4002)`、`cityEventSoldierTraining_is_cleared(4003)`、`cityEventPeasantTraining_is_cleared(4006)`、`cityEventCastleTechResearch_is_cleared(4009)`、`cityEventBuildingReady_is_cleared(4026)`、`cityEventTechResearchReady_is_cleared(4027)`；`cityEventSoldierTraining_deleted(2003)` 不再使用 | 训练中状态仍正常显示；清除标记未破坏进行中合并 |
| 单测 | 新增 `test_soldier_training_speedup_and_finish`：454 ESUT_ITEM 20s → gather 4 人（in_city 1504, speed_up_ms=20000）；再 100s → 完成余 6 人（1510，队列空）；type-5 槽 Idle（5,0,0）与 4003/4001 清除标记；145 {1:5} → 完成训练入账 4 人（`finished-training`，1514）；再次 145 幂等 ack（`finished-training-idle`）；并在 `test_soldier_training_queue_and_cancel` 增加 4003/4001 断言 | 全套 **60 项通过**（`test_protocol` 36 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r23_clean.json`（另存 `analysis/save_canonical_r24_clean.json`）；服务端 PID 38652、客户端 PID 25079 在线；TC Lv15、时代 4、资源 120万/150万/120万/120万、精锐剑士 1500、无训练/建造/预约/研究队列 | 标准档 HUD 正常 |

> 说明与限制：①**已实机验证**：训练进行中面板（训练中 N / 倒计时 / 进度条 / 已有数量 / ✕取消 / 加速按钮）、实时刷新、取消确认框与 929 退款（保留已训练士兵）、自然完成后城市“训练中”气泡消失与入账。②**已知残留**：取消/完成后同一登录会话内已打开（或重开）的训练面板仍显示旧“训练中 N / 待收取 0/0”；服务端状态正确，重新登录即恢复输入态；`_deleted(2003)` 与 `*_is_cleared` 全量同步均未被该 UI 缓存采用，后续可尝试 145/619 收尾刷新或事件 id 轮换。③“加速”按钮因无加速道具（道具系统未实现）实机无响应；454 训练加速（ESUT_ITEM）与 145 训练完成/幂等由单测覆盖。④其它兵营（枪/骑/弓）与其它训练类型未实机；队列追加（二次 155）UI 未再实测。⑤世界地图 Android bundle 仍缺；设施效果尚未接入行军；英雄升级/士兵治疗/邮件战报未做。

## 27. 第二十八轮验收（2026-12-27 / Round 25）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 协议字段 | `HeroAddAttr_C2S(1006)` `{1:heroId, 2:attrAddCnt{1:type(HeroAttrType),2:cnt} repeated, 3:teamType}`；`ResetHeroAttr_C2S(1040)` `{1:heroId, 2:teamType}`；`GetHeroProperty_C2S(1478)` → `GetHeroProperty_S2C(1479)` `{1:propertyMap repeated PropertyMapEntry{1:key=int64, 2:value=double}}`（`analysis/apk_net_pb/cs_hero.pb` 确认 map entry 线型）；`HeroAttrType`：1 武力 / 2 守备 / 3 谋略 / 4 摧城；`proto_HeroProperty.addPointCnt(3)`、`proto_Hero.attrPoint(22)` | 客户端发**四维绝对计数**（含 0 值项），1479 为 double 值 |
| 沙盒规则 | 每 10 级获得 10 点：孙武 Lv20→20、曹操 Lv20→20、腓力四世 Lv15→10、Lv10→10；每点 +1 对应四维（加点面板预览 160▶163(+3)/176▶178(+2)/80▶81(+1) 证实）；洗点固定 20 帝国币（面板“洗点 20”与确认框“是否消耗 20帝国币 洗点，返还全部属性点?”一致）并返还全部点数；洗点扣币同步扣 `resources["7"]` 防 tick 回滚 | 规则为反推沙盒值，已单测+实机闭环 |
| 实现文件 | `server/player_data.py`：`HERO_ATTR_POOL_PER_10_LEVELS=10`、`HERO_ATTR_RESET_COIN=20`、`HERO_ATTR_TYPES=(1,2,3,4)`、`hero_attr_adds`/`hero_attr_pool`/`apply_hero_attr_points`/`reset_hero_attr`/`hero_property_map`；`Player.__post_init__` 初始化 `attr_add`/`attr_point`（旧档按 `level//10*10 - 已分配` 补齐）；`hero_property_values` 叠加每点 +1；`_hero_entry` 写 `property.addPointCnt(3)` 与 `hero.attrPoint(22)`；`server/game_logic.py` 新增 `1006`（失败回 `1007 error_code=1`：`HERO_NOT_FOUND`/`BAD_COUNT`/`ATTR_POINT_NOT_ENOUGH`）、`1040`（`COIN_NOT_ENOUGH`/`HERO_NOT_FOUND`）、`1478→1479` | 加点/洗点均 `state.store.save()` 并回 `RootAttrNtf` |
| 实机：接口入口 | 重启新代码（服务端 32772、客户端 25858）；点英雄（1236,989）→ 英雄面板属性区“+”出现红点（截图 93）；点“+”(1832,725) → `Menu_HeroPropertyUp_UGUI`；客户端发 `1478 body 3000080e`，服务端回 1479（73 bytes，含 160/176/144/80 double）→ 面板显示“剩余可分配点数 20”、孙武 160/176/144/80（截图 94） | `1478→1479` propertyMap 实机正确 |
| 实机：分配预览 | 点 +：武力×3、守备×2、摧城×1 → 面板 160▶163(+3)、176▶178(+2)、144▶144(+0)、80▶81(+1)、剩余 14（截图 95） | 每点 +1、剩余点数预览正确 |
| 实机：保存与生效 | 点“保存”(1641,991) → `CSHeader type=1006 body 120408011003120408021002120408031000120408041001080e` = `{heroId:14, attrAddCnt:[{1,3},{2,2},{3,0},{4,1}]}` → 日志 `HeroAddAttr hero=14 adds={1: 3, 2: 2, 3: 0, 4: 1} total=6 unspent=14` → `1007 note=attr-added`；客户端再发 1478 → 1479 值 163/178/144/81；存档 `hero14 attr_point=14, attr_add={'1':3,'2':2,'4':1}`；关面板回英雄面板：武力 163.00、守备 178.00、谋略 144.00、摧城 81.00（未重复叠加 addPointCnt，截图 97）；重开加点面板显示“剩余可分配点数 14”（截图 96） | 加点保存/属性生效/持久化实机 |
| 实机：洗点 | 点“洗点”(1292,989) → `PopupBox_CommonDiamondConfirm_UGUI`：“是否消耗 20帝国币 洗点，返还全部属性点?”（截图 98）→ 确定(1140,796) → `CSHeader type=1040 body 080e` → 日志 `ResetHeroAttr hero=14 cost=20 unspent=20` → `1041 note=attr-reset`；1478→1479 恢复 160/176/144/80；存档 `attr_point=20, attr_add={}`；coins 215269→215249、资源 #7 同步 215249；重开加点面板“剩余可分配点数 20”、四维 160/176/144/80(+0)（截图 99） | 洗点 20 帝国币、点数返还、持久化实机 |
| 已知残留 | 加点/洗点后**同一打开期间**面板“剩余可分配点数”不即时刷新（保存后仍显 20、洗点后仍显 14；数值/预览即时更新）；关闭重开面板或重登后正确。原因：该 UGUI 面板只在打开时按 `attrPoint(22)` 初始化剩余点数，未响应 1007/1041/1479 重新计算 | 如实记录；不影响服务端与英雄面板数值 |
| 单测 | 新增 `test_hero_attr_points`：默认池 20/20/10/10、1478→1479 propertyMap 160/176/144/80、1006 绝对值加点武力 2 点→162 与 UA hero14 `addPointCnt=2`/`attrPoint=18`、与城堡设施 +4.5 叠加、超额 `ATTR_POINT_NOT_ENOUGH`、未知英雄 `HERO_NOT_FOUND`、全部改点谋略 5 点、1040 洗点扣 20 帝国币与资源 #7、币不足 `COIN_NOT_ENOUGH`、重载存档保持 `attr_add`/`attr_point`/属性值 | 61 项全部通过（`test_protocol` 37 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r24_clean.json`（另存 `analysis/save_canonical_r25_clean.json`）；服务端 PID 33800、客户端 PID 26547 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、资源 120万/150万/120万/120万、coins `{1:5000,2:215269,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄 `attr_point` 20/20/10/10、`attr_add={}`、无训练/建造/预约/研究队列 | 标准档 HUD 正常 |

> 说明与限制：①**已实机验证**：英雄面板“+”红点、加点面板（剩余 20）、武力+3/守备+2/摧城+1 预览、保存（1006 四维绝对计数）→ 1007 → 英雄面板 163/178/144/81、存档 `attr_point=14/attr_add={1:3,2:2,4:1}`、重开面板剩余 14、洗点确认框 20 帝国币 → 1040 → 恢复 20 点与 160/176/144/80（币 215269→215249）。②**沙盒解释**：每 10 级 10 点、每点 +1、洗点 20 帝国币均为面板/配置反推的沙盒值（真实每级点数成长与四维成长公式在 AOEPBIN `HeroConfigData`/`HeroTalentConfData` 中未解密）；仅孙武（hero 14）实机，曹操/腓力四世/其余英雄由单测覆盖。③**已知残留**：加点/洗点后同一打开期间“剩余可分配点数”不即时刷新，重开面板即正确。④**未完成**：英雄升级/升星/天赋/技能升级与装配、设施效果接入行军/大地图（世界地图缺 Android `s1004` 世界 bundle）、士兵治疗（医院不可建造）、邮件/战报（`SyncMailListNtf` 未在 proto id 表、战报结构复杂）、AOEPBIN 表、训练取消同一会话面板残留、训练“加速”按钮无道具；沙盒队伍模拟与 20 项战斗引擎单测保持通过。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §143）

## 28. 第二十九轮验收（2026-12-27 / Round 26）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 道具背包 `userAttr.itemInfo(67)` | 结构 `proto_ItemInfoDb.item(1)` repeated `proto_Item{1:id, 2:number(int64)}`；道具名从已解密 `analysis/decrypted_pbin/ItemConfData.pbin`（7664 行）+ `TextClientzh_CN.pbin`（44855 条）反查：`19018 曹操信物`、`19016 腓力四世信物`、`19004 艳后信物`、`19014 孙武信物`、`22065 避芒击惰信物`、`22008 毁灭的预示信物`、`6003 训练加速`、`20000 技能点`；标准档沙盒初始 `19018×3 / 19016×2 / 19004×1 / 19014×2 / 22065×2 / 22008×1 / 6003×10 / 20000×10`（`DEFAULT_ITEMS`，旧档 `items=None` 时补发，用尽后不补） | 实机：进阶面板显示“曹操信物 **3/2**”；技能升阶面板显示“避芒击惰信物 **2/1**”，客户端读到的即为服务端 `itemInfo` |
| 英雄进阶协议/规则 | `HeroStarUp_C2S(246)` `{1:heroId, 2:aimStar}` → `HeroStarUp_S2C(247)` + `RootAttrNtf`；实机抓包 `body 10050812` = `{2:aimStar=5, 1:heroId=18}`。沙盒规则：目标星级 = 当前 +1；5★ 满阶（面板“满阶”）；信物消耗按目标星级 `{2:1, 3:1, 4:2, 5:2}`（进阶面板读数：艳后 2★→3★ 需 1、腓力四世 3★→4★ 需 2、曹操 4★→5★ 需 2）；失败码 `HERO_MAX_STAR`/`BAD_AIM_STAR`/`SACRED_NOT_ENOUGH`/`HERO_NOT_FOUND`/`SACRED_ITEM_NOT_FOUND`；四维按既有公式 `40+5×等级+4×星级` 重算（`hero_property_values`） | 进阶新增 `star_up_hero`；`_hero_entry` 无存储 `power` 时按四维×10 重算战力 |
| 实机：曹操 4★→5★ | 重启标准档（服务端 44608、客户端 29221）；英雄→曹操→星级“+”(1834,267) → `Menu_HeroUpStarN`：曹操信物 **3/2**（截图 100）→ 点“进阶”(1495,995) → `CSHeader type=246 body=10050812` → 日志 `HeroStarUp hero=18 star=4->5 item=19018 cost=2 left=1` → `247 note=hero-star-up` + RootAttrNtf → 客户端弹“进阶成功 / 曹操属性点 +20 / 战力 +5460”（`PopupBox_HeroStageUpSuccess_UGUI`，截图 101）；存档 `heroes[18].star_level=5`、`items.19018=1`；返回英雄面板：**5 红★ + 满阶**，四维 156.00/171.60/140.40/78.00 → **160.00/176.00/144.00/80.00**（截图 102） | 英雄进阶实机闭环（消耗信物→升星→属性/面板更新→持久化） |
| 技能升阶协议/规则 | `HeroSkillStageUp_C2S(1026)` `{1:skillId}` → `HeroSkillStageUp_S2C(1027)` + `RootAttrNtf`；实机抓包 `body 08819b0c` = `{1:skillId=200065}`；信物 itemId = `22000 + (skillId % 100000)`（200065→22065 避芒击惰信物；200008→22008、200016→22016、200063→22063、200064→22064、200060→22060）；按目标阶消耗 `{2:1, 3:1, 4:2, 5:2}`（面板读数：1 阶→2 阶 2/1 需 1；3 阶→4 阶 1/2 需 2）；共 5 阶（面板 1 红 4 黄）；失败码 `SKILL_NOT_FOUND`/`SKILL_STAGE_MAX`/`SACRED_NOT_ENOUGH`；`p.skills[].stage` 更新并同步到 UA `heroInfo.skill(13).stage` 与 `hero.skill(7).stage` | 技能升阶新增 `stage_up_skill`/`skill_sacred_item`；`_hero_entry` 技能等级/阶级改为读取 `p.skills` |
| 实机：避芒击惰 1→3 阶 | 技能列表→避芒击惰→“详情”(1436,995)→`Menu_HeroSkillDetail`→星级“+”(1834,230)→`Popubox_HeroSkillStage`：避芒击惰信物 **2/1**、效果 5.35%→5.75%（截图 103）→ 点“进阶”(1495,995) → `1026 body=08819b0c` → 日志 `HeroSkillStageUp skill=200065 stage=1->2 item=22065 cost=1 left=1` → `1027 note=skill-stage-up` → `Menu_HeroSkillStageSuccess`“进阶成功”2 红★（截图 104）；存档 `skills[200065].stage=2`、`items.22065=1`；再开升阶面板点“进阶” → `stage=2->3 item=22065 cost=1 left=0` → 成功；详情 3 红★ 2 黄★、效果 6.15%→6.55%、下次需求“避芒击惰信物 **1/2**”（截图 105）；再点“进阶”→ 客户端弹“获取更多信物 / 获取更多信物途径”并**未发送 1026**（截图 106） | 技能升阶实机闭环；信物不足由客户端拦截，服务端 `SACRED_NOT_ENOUGH` 由单测覆盖 |
| 技能装配协议（部分） | `HeroEquipSkill_C2S(1018)` `{1:heroId, 2:skillSlot, 3:skillItemId, 4:skillId, 5:teamType, 6:heroIndex}`（实机抓包 `20819b0c080e1000` = `{4:200065, 1:14, 2:0}`，由技能列表“装配”发送）；`HeroUnloadSkill_C2S(1020)` `{1:skillId, 2:heroId, 3:oneKeyUnload, 4:skills}`；`BatchEquipHeroSkill_C2S(1842)` `{1:equipUnit{1:heroId,2:skillSlot,3:skillId}}`。已实现 `equip_hero_skill`/`unequip_hero_skill`/`hero_equipped_skills`/`hero_skill_equip_map`：基础 2 技能固定，额外槽 1 个（`HERO_EQUIP_SKILL_SLOTS=1`），装配写入 `hero.skills`；1019/1021/1843 应答 + RootAttrNtf；错误码 `SKILL_NOT_FOUND`/`SKILL_SLOT_LOCKED`/`SKILL_ALREADY_EQUIPPED`/`SKILL_CANNOT_UNLOAD`/`SKILL_NOT_EQUIPPED` | ⚠️ **实机未生效**：抓包显示“装配”请求与 1019 应答成功（`HeroEquipSkill hero=14 slot=0 skill=200065`、存档 `skills=[200016,200063,200065]`），但英雄面板第三槽仍为“+”；排查：`equipHero(6)` 字段会被客户端用于技能列表“已装配”（置位后显示“已装配/可装配 0/1”、按钮禁用；“可装配 1/1”为可装配），第三槽占位由未解密的 `CombatHeroSkillConf_14/15/18/20/21/23`（2000xx 技能）与英雄星级/技能槽配置决定；为避免列表态异常，`equipHero` 不再下发，保留协议与存档实现 |
| 单测 | 新增 `test_hero_items_starup_stageup`：itemInfo(67) 含 19018×3/22065×2/6003×10 等 8 个道具、曹操 4★→5★（19018 3→1、四维上升）、曹操/孙武满阶 `HERO_MAX_STAR`、腓力四世 3★→4★（19016 2→0）后 4★→5★ `SACRED_NOT_ENOUGH`、艳后 2★→3★（19004 1→0）、避芒击惰 1→2→3 阶（22065 2→0、`p.skills`/UA stage=2→3 同步）、3→4 阶 `SACRED_NOT_ENOUGH`、未知技能/英雄拒绝、重载存档保持（星级 5/4/3、stage=3、items 19018=1/6003=10）；新增 `test_hero_equip_skill_protocol`：1018 装配→1019+552、重复 `SKILL_ALREADY_EQUIPPED`、未知 `SKILL_NOT_FOUND`、槽位 `SKILL_SLOT_LOCKED`、1020 卸下→1021+552、基础技能 `SKILL_CANNOT_UNLOAD`、1842 批量装配→1843+552、1020 一键卸下 | 63 项全部通过（`test_protocol` 39 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r25_clean.json`（另存 `analysis/save_canonical_r26_clean.json`，含初始道具）；服务端 PID 41920、客户端 PID 30605 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、资源 120万/150万/120万/120万、coins 215269、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、技能阶级全 1、`items` 8 种、无训练/建造/预约/研究队列 | 标准档 HUD 正常 |

> 说明与限制：①**已实机验证**：道具背包 `itemInfo(67)` 在进阶/技能升阶面板显示正确数量；曹操 4★→5★（曹操信物 3/2→消耗 2→满阶，四维 156/171.6/140.4/78→160/176/144/80，进阶成功弹窗）；避芒击惰 1→2→3 阶（信物 2→1→0、2 红★→3 红★ 2 黄★、效果 5.35%→6.15%）；信物不足时面板 1/2 与“获取更多信物”拦截。②**沙盒解释**：信物消耗 1/2/2（进阶目标星 2/3/4/5）与技能升阶 1/1/2/2 为进阶面板读数反推，真实表在 `HeroStarConfigData`/`CombatHeroSkillConf` 未解密分片；信物道具 id 由 `ItemConfData`+`TextClientzh_CN` 反查（曹操信物 19018、避芒击惰信物 22065 等）；“进阶效果 曹操属性点 +20/战力 +5460”为客户端配置表现，服务端仅按既有四维公式重算并重算战力（`_hero_entry`），未把“属性点 +20”计入 `attr_point` 池（加点面板仍为每 10 级 10 点，见 §27）。③**技能装配**：1018/1020/1842 协议、校验、存档与单测已完成，但客户端第三技能槽显示未生效（依赖未解密配置），实机“装配”后英雄面板仍为 2 技能 + “+”；`equipHero(6)` 下发会使 8 个可装配技能在列表显示“已装配/可装配 0/1”，故保持不下发。④**未完成**：英雄升级（经验道具 `248`）与技能升级（技能点 `1024`）实机（背包有 20000 技能点×10、6003 训练加速×10，但技能页“升级”入口/训练“加速”点击仍无弹窗或请求，未定位）；道具使用协议；设施效果接入行军/大地图、士兵治疗、邮件/战报、AOEPBIN 表、训练取消同一会话面板残留。

## 29. 第三十轮验收（2026-12-27 / Round 27）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 协议 ID 发现 | PC 的 `pc_proto_ids.json` 只有邮件 C2S/S2C，没有推送 ID；客户端 `net.tba` 在名称字符串后跟 `03` + 8 字节小端 ProtoId：`SyncMailListNtf`→`b6 00…`=**182**、`SyncMailStatusNtf`→**1428**、`DeletedMailListNtf`→**689**（`HeartBeat_C2S b7`=183 对照）；C2S/S2C：`GetHistoryMailList 170/171`（body `opLevel{tab}`，S2C 仅回 opLevel）、`GetImportantMailList 1554/1555`、`ReadMail 137/138`、`GetMailReward 510/511`、`DeleteMail 172/173`、`ReadAllMail 508/509`、`DeleteAllMail 512/513`、`MailExist 1357/1358` | 列表本体只走 `SyncMailListNtf(182)`；170/1554 的响应只回 opLevel，需再推 182 |
| 数据模型与初始邮件 | `Player.mails`（`None` → `default_mails()`）：1001 `Mail_Type_Sys(1)` 欢迎信（`CustomBriefContent` 标题/正文；附件 `ItemArray`：101 木材×3000、102 食物×3000、6003 训练加速×2；important=true）、1002 `Mail_Type_Battle(3)` 战报（`continueBattle` brief）、1003 `Mail_Type_Sys` 维护公告；道具↔资源：101 木材→res1、102 食物→res2、103 石头→res3、104 黄金→res4，其它走背包（`add_item`）；`MailListItem{1:id,2:type,3:configId,4:sendTime,5:status(MailStatus{read,reward,collect,delete}),6:briefData,10:mailRewardInfo,11:important}`；`MailStatus.readStatus 0/1`、`rewardStatus 0/1` | 实机客户端正确显示列表、附件与“已领取”状态 |
| 登录推送与列表 | 登录返回 `[RootAttrNtf 552, Login_S2C 109, SyncMailListNtf 182(806B, unread=3)]`（`game_logic.LOGIN_C2S`）；实机日志 `sent ? S2C type=182 (806 bytes) note=SyncMailListNtf(unread=3)`；打开邮件面板：首封自动已读 `137 {1:1,2:1001}` → `ReadMail id=1001 type=1` → `138` + `SyncMailStatusNtf 1428` + `182`；随后 `170 opLevel{tab:1}` → `171` + `182`、`1554 opLevel{tab:1}` → `1555` + `182`；切到战争页签 `137 {type:3,id:1002}` + `170 opLevel{tab:2}` → 182 仅含 1002 | 列表按 `opLevel.tab`（MailTab：1 系统/2 战争）过滤；登录红点/未读数来自 182 |
| 实机：系统邮件与领奖 | 系统页签列表：“欢迎来到…（带附件信封图标）”“维护公告”，页签红点；右侧详情：发送时间 `2026-12-27 16:11:37`、获得奖励 木材 3000 / 食物 3000 / 训练加速（1分钟）×2、按钮“领取”（截图 107）→ 点“领取”(1690,992)：`510 body 080110e907`={1:1,2:1001} → 日志 `GetMailReward id=1001 type=1 rewards=[{'id': 101, 'n': 3000}, {'id': 102, 'n': 3000}, {'id': 6003, 'n': 2}]` → `511(49B) + RootAttrNtf + 1428 + 182`；按钮变“已领取”，HUD 木材 121万→122万、食物 151万→152万；存档 `resources.1/2 +3000`、`items.6003 10→12`、`mails[1001].read=true,rewarded=true`（截图 108） | 领奖实机闭环（附件按 ItemArray 发放、状态与按钮同步） |
| 实机：一键读取（508，含修复） | 首次点击“一键读取”(146,1012)：客户端发 `508 body 1204e907eb070a020801`（`readMailId` 为 **packed repeated int64** `[1001,1003]` + opLevel{tab:1}），旧实现 `first_varint(fields,2)` 对 bytes 做 `int()` 抛 `ValueError: invalid literal for int() with base 10: b'\xe9\x07\xeb\x07'`，日志 `game client #3 failed` → 连接断开、客户端重连（client #4）。修复：`_packed_ints` 逐 varint 解析，并把“一键读取”实现为“全部已读 + 自动领取未领附件”，`509 {1:opLevel, 3:rewardInfo, 5:readSuccessId}`；复测：`ReadAllMail tab=1 ids=[1001, 1003] claimed=[1001] rewards=[101×3000,102×3000,6003×2]` → `509(51B)` + `RootAttrNtf` + `1428` + `182` → 客户端弹 `PopupBox_GetItem2`“恭喜获得 木材 3000/食物 3000/加速×2”（截图 110）；存档 `1001/1003 read=true`、`6003=12` | 一键读取实机闭环；bug 已修并加单测 |
| 实机：一键删除（512） | 点击“一键删除”(326,1012) → 确认框“是否删除已读邮件 / 取消 / 确定”（截图 111）→ 确定(1141,791)：`512 body 1204e907eb070a020801`（`deleteMailId` 同为 packed `[1001,1003]`）→ 日志 `DeleteAllMail tab=1 removed=[(1, 1001), (1, 1003)]` → `513` + `DeletedMailListNtf 689`×2 + `182(22B)`；系统页签“当前没有邮件哦”、红点清除，战报邮件仍在战争页签（截图 112）；存档 `mails=[1002]`。实现只删**已读**邮件（与确认框文案一致），未读保留由单测覆盖 | 一键删除实机闭环 |
| 单封删除/存在性/全部已读 | 单封删除 `172 {1:type,2:id}` → `173` + `689 {1:type,2:mailId}` + `182`；`MailExist 1357 {1:mailId}` → `1358 {1:exist}`；`ReadAllMail` 未列 id 的未读邮件不被一键删除；未知邮件 `MAIL_NOT_FOUND`；重复领奖 `MAIL_ALREADY_REWARDED`；无附件 `MAIL_NO_REWARD`（均单测） | 协议分支与错误码由单测覆盖 |
| 战报邮件（战争页签） | `Mail_Type_Battle(3)`：`briefData` 不放 custom，而是 `MailBriefData{26: MailBriefContinueBattle{1:enemyProfile, 2:result, 3:enemyTeamCount, 4:selfProfile, 5:isOwner, 6:position, 7:classification}}`；`enemyProfile = ContinueBattleProfile{1:WET_Army(4), 2:player{DisplayProfileInfo{1:uid=900001, 2:PlayerProfileInfo{1:idName=资源地守军·一队, 4:allianceShortName=守军, 5:allianceName=资源地守军}}}, 128:CBPT_Player(1)}`；`result=1(BR_Win)`；`position{zoneId=1,sceneId=1,x=612,y=384}`；`classification{isResourceLand=true}`；实机战争页签列表卡片：**“胜利 / 与资源地守军·一队”**（截图 109）；右侧详情卡仍显示客户端模板占位：“战斗胜利_t / 与[联盟简]玩家名字七个字发生了战斗_t / 2018-12-12|11:11:11 (999,999)”——该面板读取 `ReadMail_S2C.extraData.continueBattle`（`MailExtraContinueBattle`：result、selfSideTotal/oppositeSideTotal `BattleReportStatistics`、subReports、lineCharts、profiles、position）与 `BattleReportDetailNtf(1471)`/`GetBattleReport(428)`，未构造 | 战报“列表卡片”实机；“战报详情页”未完成（如实记录，不声称完整战报） |
| 单测 | 新增 `test_mail_system`：登录 182 三封邮件 unread=3、170/1554 按 tab 过滤（战争 1002/系统 1001+1003）、战报 continueBattle（result=1、敌方圆桌、坐标 612,384）、137 已读→138+1428+182、510 领奖→511 rewardInfo + 资源/道具到账 + 重复/无附件错误、1357 exist、508 packed [1001,1003,1004] 一键读取自动领 103×500 + readSuccessId=1004 + unread=0、172 删除→173+689+182、512 packed 只删已读（未读 1005 保留）、重载存档保持；`test_login_emits_rootattr_then_login` 与 `test_e2e` 登录序列新增 182 断言 | 64 项全部通过（`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r26_clean.json`（另存 `analysis/save_canonical_r27_clean.json`，含 3 封初始邮件）；服务端 PID 24068、客户端 PID 32974 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、资源约 122万/152万/122万/122万（tick 增长）、coins `{1:5000,2:215269,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、技能阶级全 1、`items` 8 种、`mails` 3 封（1001/1002/1003 均未读）、无训练/建造/预约/研究队列 | 标准档 HUD 与邮件红点正常 |

> 说明与限制：①**已实机验证**：登录推送 182 + 系统页签红点与列表；首封自动已读（137→138+1428+182）；单封领取（510→511+RootAttrNtf+1428+182，资源 101/102 +3000 与道具 6003 +2 到账、按钮“已领取”）；“一键读取”（508 packed→509 rewardInfo + 自动领奖 + “恭喜获得”弹窗）；“一键删除”（512→513+689×2+182，系统页签清空、只删已读）；战报邮件在战争页签的列表卡片“胜利 / 与资源地守军·一队”。②**已知限制**：战报邮件**右侧详情卡**仍为模板占位（`extraData.continueBattle`/`BattleReportDetailNtf` 未构造），点击卡片无响应；侦察/联盟/政令/收藏页签无邮件；`CollectMail 514`（收藏）、邮件过期、`important` 分组、`GetHistoryMailList` 游标分页未实现；附件只支持 101–104 资源与普通背包道具，不支持货币/英雄/技能等复杂 ItemArray。③**修复记录**：`508/512` 的 `readMailId`/`deleteMailId` 是 packed repeated int64（不是单值），此前按单值 `int()` 解析导致 `game client #3 failed` 断线，现已用 `_packed_ints` 解析并补单测。④**沙盒解释**：初始 3 封邮件、附件数值、战报对手“资源地守军·一队/守军”、坐标 (612,384) 均为自建沙盒内容，非官方配置；战报类型邮件仅复用战斗模拟器结论（attacker_win），未接入真实行军战斗。⑤**未完成**：战报详情页与完整 `MailExtraContinueBattle`、设施效果接入行军/大地图、英雄升级/技能升级、士兵治疗、AOEPBIN 表、训练取消同一会话面板残留、训练“加速”按钮（背包已有 6003 但仍无响应）。

## 30. 第三十一轮验收（2026-12-27 / Round 28）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 战报详情数据链 | 战报邮件 `MailListItem.hasExtraData(7)=1`；客户端选中战报邮件自动发 `137 ReadMail {1:3, 2:1002}` → 服务端 `138 ReadMail_S2C {1:type=3, 2:id=1002, 3:extraData: MailExtraData{18: continueBattle: MailExtraContinueBattle}}`（368B；`extraData` 322B）。`MailExtraContinueBattle{1:zoneId=1, 2:result=1(BR_Win), 4:selfSideTotal, 5:oppositeSideTotal, 8:analysisId=3, 102:subReports, 105:profiles, 106:position, 107:countSubRep=1}`；`BattleReportStatistics{1:losePower, 2:joinNum, 3:dieNum, 4:seriouslyInjured, 5:minorInjured, 6:retreat, 8:leftNum, 13:soldierId, 14:militaryNum}`；`BattleSubReportSummaryInfo{1:id=1, 2:startTimeMs=send-42000, 3:endTimeMs=send, 4:selfSide, 5:oppositeSide, 6:result=1, 7:enemyEntityId=0, 103:position}`；`profiles[0]=我方“领主”(uid 7116277387, 城市 WET_PlayerCity)`, `profiles[1]=敌方“资源地守军·一队”(uid 900001, WET_Army)` | 客户端 `DoMarkReadAndGetExtraInfo` 仅对 `hasExtraData=1` 的邮件取 `138.extraData`；战报详情卡片改读 `extraData.continueBattle`（`GetMailExtraData(id).continueBattle`） |
| 关键修复：`BattleSideInfo` 结构 | 首版按 `{1:teamCount(vint), 2:leaderProfile(msg)}` 编 `subReports[].selfSide/oppositeSide`，客户端 logcat：`网络协议解包失败 protoId:138 protoName:ReadMail_S2C_Msg`、`Response PacketError protoId:(137)(170)(1554)` → 整封已读响应被丢弃。核对 `analysis/apk_net_pb/common_battle.pb`：`BattleSideInfo` 真实字段为 `{1:reward, 7:teamNum, 16:statistics, 17:mvp, 18:isAttacker, 104:position, 105:entityType, 106:isLeftSide, 107:profileIndex(BattleReportProfileIdx{1:profileIndex, 2:uid})}`（`proto_dump` 短名冲突掩盖了它）；改为 `side_self={16:stats_self, 18:true, 104:pos, 105:1, 106:true, 107:{1:0, 2:7116277387}}`、`side_enemy={16:stats_enemy, 18:false, 104:pos, 105:4, 106:false, 107:{1:1, 2:900001}}` 后 `138` 解码正常（无 PacketError） | 修复后战报详情面板正常渲染；`BattleSideInfo` 字段错误会导致 `138` 解码失败 |
| 战报数据来源 | 统计取自 `sim_battle` 无设施基线（`analysis/sample_battle_report.json`）：我方 1500 精锐剑士 → 阵亡 61 / 重伤 56 / 轻伤 57 / 剩余 1326、losePower 174；守军 1600 → 阵亡 560 / 重伤 520 / 轻伤 520 / 剩余 0、losePower 1600；7 回合 attacker_win。标题/副标题取自 `BattleReportAnalysis` 配置（PC `res/main/protobuf/cfg/pbin/BattleReportAnalysis.pbin` + `TextClientzh_CN`）：id=3 “大获全胜 / 领主大人用兵如神，横扫敌军。”（id 1/2/11=险胜、3/12=大获全胜、4–7=战斗结束、8/9/17=战败、10/18=惜败）；brief 与 extra 的 `analysisId=3`，`result=1` | 标题/结果/伤亡/战损比均为真实演算与配置映射，非占位文本 |
| 实机：战报邮件详情 | 重启标准档（服务端 38152、客户端 34684）；打开邮件→战争页签（自动选中 1002）：列表卡 **“大获全胜 / 与资源地守军·一队”**；右侧详情卡：**“大获全胜 / 领主大人用兵如神，横扫敌军。/ 2026-12-27 16:27:24 (3,1)”**（`(3,1)` 为世界坐标 (612,384) 按地图网格换算后的显示）、战报标题 **“与资源地守军·一队的战报”**、**领主 vs 资源地守军·一队**、**总战力 -174 vs -1600**、**战损比 1:9.2**、**精锐剑士 1500：阵亡 61 / 重伤 56 / 轻伤 57 / 剩余 1326**、**士兵总数 1600：阵亡 560 / 重伤 520 / 轻伤 520 / 剩余 0**（截图 113）；向下滚动：城池英雄区域显示“城池英雄未驻防”占位（截图 114） | 战报概览详情实机闭环（Round 27 的“战斗胜利_t / 玩家名字七个字 / (999,999)”占位已消失） |
| 残留与限制 | ① “详情对比”按钮点击后无新 UI/请求（未实现，可能依赖 `BattleReportDetailNtf(1471)`/`GetBattleReport(428)` 子报告详情与 `BattleReportLineChart`）；② `BattleReportMvp`/`BattleReportHeroInfo`（英雄伤害/技能统计）未填 → 显示“城池英雄未驻防”；③ `selfLine`/`otherLines` 曲线、`BattleReportFocusChart`、`countSubRep` 仅 1 条子报告；④ 战报内容为沙盒演武摘要（`sim_battle` 基线），未接入真实行军战斗；坐标显示由客户端按地图网格换算为 (3,1) | 如实记录，不声称完整战报系统 |
| 单测 | `test_mail_system` 增补：战报邮件 item `hasExtraData(7)=1`；`137 {type:3,id:1002}` → `[138, 1428, 182]`；`138.extraData.continueBattle`：result=1、selfSideTotal(joinNum 1500, dieNum 61, leftNum 1326)、oppositeSideTotal(1600, 560, 0)、countSubRep=1、profiles×2 且名称“领主”/“资源地守军·一队”、subReports×1 且 `BattleSideInfo` 含 `18:isAttacker`、`16:statistics`、`107:profileIndex{1:0/1, 2:uid}` | 64 项全部通过（`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20） |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r26_clean.json`（另存 `analysis/save_canonical_r28_clean.json`，含 3 封初始邮件，其中 1002 带 `battle.analysis=3` 与真实统计）；服务端 PID 40720、客户端 PID 35207 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、资源约 122万/152万/122万/122万、coins `{1:5000,2:215270,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、技能阶级全 1、`items` 8 种、`mails` 3 封均未读、无训练/建造/预约/研究队列 | 标准档 HUD 与邮件红点正常 |

> 说明与限制：①**已实机验证**：战报邮件在战争页签的列表卡（“大获全胜 / 与资源地守军·一队”）与右侧战报概览（标题/副标题来自 `BattleReportAnalysis` id=3、双方名称与位置、总战力、战损比、双方兵种与阵亡/重伤/轻伤/剩余），数值来自 `sim_battle` 基线（7 回合 attacker_win）。②**关键坑**：`BattleSideInfo` 在客户端 `common_battle.pb` 中不是 `{teamCount, leaderProfile}`；`proto_dump.load_all()` 按短名索引会被同名的另一条 `BattleSideInfo`（`common_battle.pb` vs 其它消息）覆盖，引用时需按所在文件/真实结构编码，否则 `138 ReadMail_S2C` 解包失败并连带丢弃 137/170/1554 响应。③**未完成**：战报“详情对比”页面、MVP/英雄伤害（`BattleReportMvp`/`BattleReportHeroInfo`）、兵力曲线（`BattleReportLineChart`）、多子报告与 `BattleReportDetailNtf(1471)`/`GetBattleReport(428)` 详情请求；战报仍为沙盒演武摘要而非真实行军战斗；坐标显示经客户端网格换算为 (3,1)。④**邮件其余限制同 §29**：仅系统/战争页签；收藏/过期/重要分组未做；附件仅 101–104 资源与普通道具。⑤**其它未完成**：设施效果接入行军/大地图、英雄升级/技能升级、士兵治疗、AOEPBIN 表、训练取消同一会话面板残留、训练“加速”按钮（背包已有 6003 仍无响应）。

## 31. 第三十二轮验收（2026-12-27 / Round 29）

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 邮件收藏协议与模型 | `CollectMail_C2S(514)` / `CollectMail_S2C(515)`：`{1:opType(MailOpType: MOT_Collect=1 / MOT_Uncollect=2), 2:type repeated MailType, 3:id repeated int64}`（实机 `514 body 1201011a02e9070801`：field2 packed `[1]`、field3 packed `[1001]`、opType=1）；`Player.mails[].collected`；`MailStatus.collectStatus(3)`=1（`MRS_Collected`）；`mails_for_tab(tab=5 MCT_Collect)` 按 `collected` 跨 `MailType` 过滤（`170 opLevel{tab:5}` 返回收藏邮件）；`collect_mails(p, op_type, types, ids)` 逐个 (type,id) 设置 `collected` | 收藏是 `MailStatus.collectStatus` 维度，不是 `MailType`；收藏页签独立于系统/战争等类型页签 |
| 实机：点星标收藏 | 重启标准档（服务端 5396、客户端 35974）；打开邮件（系统页签，首封欢迎邮件已自动已读）→ 点详情卡右侧星标（1795,309）：`514 body 1201011a02e9070801` = `{2:[1], 3:[1001], 1:1}` → 日志 `CollectMail op=1 ids=[1001] changed=[(1, 1001)]` → `515(28B, note=mail-collected)` + `SyncMailStatusNtf 1428`（`collectStatus=1`：`...100018012000`）+ `SyncMailListNtf 182`；存档 `mails[1001].collected=true`；系统页签列表只剩“维护公告”（已收藏邮件移入收藏页签，截图 115） | 收藏请求/应答/状态推送/存档实机闭环 |
| 实机：收藏页签 | 点“收藏”页签（1495,152）：`170 body 0a020805 28e907 1000` = `opLevel{tab:5}` → 日志 `MailList request tab=5 mails=[1001]` → 推送 `182`；收藏页签显示“欢迎来到…（星标高亮、附件 木材 3000/食物 3000/加速×2、领取按钮）”（截图 116）；`1554` 同样以 tab=5 请求 | 收藏页签实机生效（跨类型按 collected 过滤） |
| 实机：取消收藏 | 再点星标（1800,303）：`514 body 1201011a02e9070802` = `{2:[1], 3:[1001], 1:2}` → 日志 `CollectMail op=2 ids=[1001] changed=[(1, 1001)]` → `515` + `1428` + `182`；存档 `collected=false`；切回收藏页签显示“当前没有邮件哦”（截图 117） | 取消收藏实机生效 |
| 单测 | `test_mail_system` 增补：514 opType=1 收藏 1003 → `[515, 1428, 182]`；`515` opType=1 且 id=1003；`1428` `collectStatus(3)=1`；`170 opLevel{tab:5}` → 182 只含 `[1003]`；514 opType=2 取消 → `collectStatus=0`、收藏页签 182 为空；重载存档后 `collected` 保持 | 64 项全部通过（`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20） |
| 调研：任务真实条件（负结果，未落地） | 可从 PC `res/main/protobuf/cfg/pbin/MainSubTaskConf.pbin`（314 行）解析任务名/描述/条件字节，`MainTaskConf`（64 行）/`MainChapterConf`（26 行）给出章节映射；但主线任务大多依赖未实现系统：`211010 在点将台招募获得1个英雄`、`213010 城外搜索任意类型资源点1次`、`213020 攻占1个1级或更高级的资源点`、`612010 建造1个治疗房舍`、`512020 分解信物获得500技能点`、`511010 攻占资源点`…；条件字节为自定义压缩编码（如 110010 `08 04 62 09 08 01 12 05 0a 00 f0 3d 01`；111010 含任务 id 111010 与 183/7920/8002 等嵌套），无 `ResCondition*.pb` 描述可直接映射 | 整链真实条件推进不现实；维持“每章首项任务默认领奖”，如实记录 |
| 调研：士兵治疗/治疗房舍（负结果，未落地） | `analysis/decrypted_pbin/CityBuildingBasicConfData.pbin`：`222` = 治疗房舍（`TE_10690026` / `TL_104766`），字段 `{2:1203, 5:6, 6:6, 7:4, 8:4}`；`server/building_levelup.json` 有 `222:1..N`（Lv1 成本 `{1:600}`、`cost_sec=1`、`need_age=1`；buff `3102=30000` 伤兵上限、`3100=0.04`、`3311/3312` 治疗相关）；`player_data.create_building` 无类型白名单，服务端可建档；但实机建造菜单（`Menu_EntityBuild`）战斗类仅 精锐营/城堡/剑士营、资源类仅 居民房舍/磨坊/伐木场/石矿场/农田/市集，**无治疗房舍卡片**（滑屏也无） | 无法从客户端发起建造 222；士兵治疗仍缺（且无真实战斗伤亡来源） |
| 调研：训练“加速”按钮（负结果，未定位） | 在背包已有 `6003 训练加速×10`（tier1）基础上，再注入 `6040/6041/6042/6043/6044/6045` 各 5（tier 2/4/5，`ItemConfData` 字段 17=1/1/2/2/4/4/5、字段 19 同族 6003、`19:18xx` 配置 206003–206045）并 `push_root_attr`；开始训练 2100 精锐剑士（队列 `id=5, speed_up_ms=0`）后面板显示“训练中 2099 / 剩余 02:54:50 / 加速”按钮，点加速（1495,992）仍无弹窗、无 `454` 请求、无 logcat 报错、物品数量不变 | 训练加速按钮无响应原因仍未定位（可能依赖队列事件缺字段或加速配置）；服务端 `454` 训练加速/`145` 完成仍由单测覆盖 |
| 调研：英雄升级入口（负结果） | 点英雄面板经验条（1371,365）无反应；客户端 Lua 搜索 `HeroLevelUp`：`modbundle_hero.tba` 仅有 `Req_HeroLevelUp_A2S`（行军/战斗内升级），`net.tba` 有 `HeroLevelUp_C2S_Msg` 与 `HeroLevelUpNew_C2S_Msg`，无独立升级面板/按钮 | 英雄升级（经验书）无手动 UI 入口；不做 |
| 标准存档与运行 | 实验后恢复 `analysis/save_canonical_r28_clean.json`（另存 `analysis/save_canonical_r29_clean.json`）；服务端 PID 38472、客户端 PID 36508 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、资源约 122万/152万/122万/122万、coins `{1:5000,2:215270,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、`items` 8 种、`mails` 3 封均未读/未收藏、无训练/建造/预约/研究队列 | 标准档 HUD 与邮件红点正常 |

> 说明与限制：①**已实机验证**：邮件详情卡星标 → `514` 收藏（`515+1428+182`、`collectStatus=1`）；收藏页签按 `tab=5` 请求并显示已收藏邮件；再次点星标取消收藏后收藏页签为空；已收藏邮件从系统页签移出。②**已单测**：514 收藏/取消收藏两向、收藏页签 182 过滤、状态推送与重载保持。③**负结果/未完成**：任务真实条件（依赖招募/世界资源点/治疗房舍等未实现系统，维持章首任务默认领奖）；治疗房舍=建筑 222 在客户端建造菜单无卡片，士兵治疗未做；训练“加速”按钮补 6040–6045 后仍无响应；英雄升级无手动入口；战报“详情对比”/MVP/曲线、设施效果接入行军/大地图、技能升级、AOEPBIN 表、训练取消同一会话面板残留仍未完成。④**邮件其余限制同 §29/§30**：侦察/联盟/政令页签为空；邮件过期/重要分组未做；附件仅 101–104 资源与普通道具。

## 32. 第三十三轮收官验收（2026-12-27 / Round 30）与最终结论

| 动作 | 证据/数据 | 结论 |
|---|---|---|
| 全量自动化回归 | `cmd /c run-tests.cmd` → **All tests passed / OK，64 项**（`test_protocol` 40 + `test_e2e` 4 + `test_battle` 20）；覆盖登录/目录/根属性、内城经济与队列、任务领奖与章节链、城镇中心动作、英雄属性点、道具背包/进阶/技能升阶、技能装配协议、邮件（列表/已读/领奖/一键读取/一键删除/收藏/战报 continueBattle extraData）、城堡设施研究/预约/效果、训练加速/完成、战斗引擎规则与 `sim_battle` | 全部通过 |
| 实机冒烟：登录/HUD | 标准档干净重启（服务端 38472、客户端 36508 测试）：`ORIGINAL_LOGIN109 uid=7116277387` → `ORIGINAL_SCENE_POST_ENTERED CityScene`；HUD 势力 2,675、领地 0/0、资源 122万/152万/122万/122万（上限 600万、+7200/小时）、帝国币 21.5万、铜币 100440、5000；任务栏“序章 增援皇城 (1/1)”；邮件红点 **3**（README 截图 118） | 登录进城与 HUD 正常 |
| 实机冒烟：邮件领奖 | 系统页签列表“欢迎来到…/维护公告”与附件 木材 3000/食物 3000/训练加速×2（截图 119）；点“领取”：`510 body 10e9070801` → `GetMailReward id=1001 type=1 rewards=[101×3000,102×3000,6003×2]` → `511(49B) + 1428 + 182`；HUD 木材 122万、食物 152万；`items.6003 10→12`；按钮“已领取” | 邮件领奖冒烟通过 |
| 实机冒烟：战报详情 | 战争页签：`137 {1:3,2:1002}` → `ReadMail id=1002 type=3` → `138(368B, extraData) + 182`，无 `解包失败/PacketError`；列表“大获全胜 / 与资源地守军·一队”，右侧“大获全胜 / 领主大人用兵如神，横扫敌军。/ 2026-12-27 16:29:19 (3,1) / 与资源地守军·一队的战报 / 领主 vs 资源地守军·一队 / 总战力 -174 vs -1600 / 战损比 1:9.2 / 精锐剑士 1500（阵亡 61/重伤 56/轻伤 57/剩余 1326）/ 士兵总数 1600（阵亡 560/重伤 520/轻伤 520/剩余 0）”（与截图 113 一致） | 战报概览冒烟通过 |
| 实机冒烟：训练/取消 | 剑士营→训练→“训练”：`155` 入队 2100 精锐剑士（`id=5, gather=1, end≈02:55:00`）；面板“训练中 2099 / 剩余 02:54:50 / 加速”；✕→确认→`929 body 0805` → `CityEventCancel(training) id=5 soldier=101001003 gathered=1/2100 refund={2: 209900}`；队列 `[]`、食物回到 152.6万、精锐剑士 1500→1501（已训练 1 人保留） | 训练入队/取消退款冒烟通过 |
| 标准档与最终运行状态 | 实验后恢复 `analysis/save_canonical_r29_clean.json`（另存 `analysis/save_canonical_r30_clean.json`）；最终服务端 PID **44980**（`/healthz` 正常）、客户端 PID **37150** 在线；TC Lv15、磨坊/伐木场 Lv11、时代 4、势力 2,675、战力 835,915、资源约 122万/152万/122万/122万、coins `{1:5000,2:215270,12:1000,15:100440,26:100}`、`castle_tech={}`、精锐剑士 1500、英雄星级 5/4/3/2、技能阶级全 1、`items` 8 种、`mails` 3 封未读/未收藏、无训练/建造/预约/研究队列 | 最终标准档 HUD 正常 |

### 32.1 30 轮累计实现（摘要，逐项证据见 §5–§31 与 README）
1. **账号/登录/进城/HUD**：盒子目录服、TGCP 握手/加解密、`Login 108/109`、`RootAttrNtf 552`、出生州、心跳、聊天回显、场景 `CityScene`、HUD 资源/货币/势力/战力/繁荣度/任务栏/仓库上限/税收 buffer。
2. **内城经济与建筑**：升级 `141/142`（资源校验、18 币立即升级、普通排队 2 槽、待升级层数、`145` 完成）、新建 `143/144`、预约升级 `73` 5 槽（预约→取消退款→自动晋升）、取消 `929`、加速 `454`、tick 结算（7200/小时、仓库上限）、资源兑换 `1229`、征税 `1223`、训练村民 `448`、升级时代 `443`、建筑移动 `149/150`。
3. **城堡设施**：研究 `202/203`、预约 `73/27`、效果接入英雄三维/编队上限/战斗引擎（`sim_battle` 对照）、立即完成/取消退款。
4. **英雄**：列表/详情、编队保存 `1423`、槽解锁、属性点分配/洗点（`1006/1040/1478→1479`）、进阶升星（`246/247`）、技能升阶（`1026/1027`）、技能装配/卸下协议（`1018/1020/1842`，第三槽显示未生效）。
5. **部队/训练**：兵种编队与调兵、剑士营训练 `155`/取消 `929`/加速 `454`/完成 `145`/收集 `619`、训练面板进行中 UI（根因 `occupiedQueueIds(8)`）、训练村民 `448/449`。
6. **道具背包**：`userAttr.itemInfo(67)`（19018/19016/19004/19014/22065/22008/6003/20000 等）。
7. **邮件/战报**：`SyncMailListNtf=182` 登录推送/列表、已读 `137/138`、领奖 `510/511`、一键读取 `508/509`（packed、自动领奖）、一键删除 `512/513`（只删已读）、删除 `172/173`、`SyncMailStatusNtf=1428`、`DeletedMailListNtf=689`、`MailExist 1357`、收藏 `514/515` + 收藏页签；战报邮件 `type=3`：`continueBattle` brief + `extraData.continueBattle`（`BattleReportAnalysis`、`sim_battle` 统计、`BattleSideInfo` 修正）。
8. **配置表/协议研究**：645 张 encrypt 表解密；`ItemConfData`/`TextClientzh_CN`/`BattleReportAnalysis`/`MainTaskConf`/`MainSubTaskConf`/`CityBuildingBasicConfData` 等解析；客户端 `net.tba` 名称→ProtoId 表解出邮件推送 ID；`apk_net_pb` 结构化解析。

### 32.2 剩余缺口与阻塞（最终清单）
1. **世界地图/行军/资源点占领/真实战斗协议**：Android 客户端缺 `s1004` 世界 bundle，无法进入世界地图；战斗引擎与 `sim_battle` 仅沙盒/战报概览；战报为演武摘要而非真实行军战斗结果。
2. **真实任务条件链**：`MainSubTaskConf` 可解析，但主线任务依赖招募、世界资源点、治疗房舍、联盟、方略、捕鱼等未实现系统，条件字节为自定义压缩编码；维持 26 章“章首任务默认领奖”。
3. **英雄升级/技能升级**：英雄升级无手动 UI 入口（`HeroLevelUp` 仅行军升级）；技能升级（技能点）入口未定位；技能装配第三槽显示依赖未解密 2000xx 技能/槽位配置。
4. **士兵治疗/治疗房舍**：治疗房舍=建筑 222（Lv1 木材 600/1s/伤兵上限 30000），但客户端建造菜单无该卡片；无真实战斗伤亡来源。
5. **训练加速按钮**：背包已有 6003 与 6040–6045 仍无弹窗/454 请求；训练取消后同一会话面板残留旧“训练中”（重登恢复）。
6. **战报详情**：“详情对比”无响应；`BattleReportMvp`/`BattleReportHeroInfo`（城池英雄未驻防）、兵力曲线、多子报告、`BattleReportDetailNtf(1471)` 未做。
7. **其它**：联盟、招募/抽卡、商城/支付、副本/军演、世界聊天内容、邮件侦察/联盟/政令页签、过期/重要分组/复杂附件；AOEPBIN 表（`HeroConfigData`/`HeroTalentConfData` 等）未解密，英雄成长/天赋/技能数值为沙盒。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §143）
8. **沙盒说明**：英雄四维公式（`40+5×等级+4×星级`）、属性点/信物消耗、训练速度与消耗、设施效果映射、邮件与战报内容均为自建沙盒值，非官方配置还原。

### 32.3 结论
- 30 轮内把服务端从“可登录进城”推进为**内城经营 + 设施研究/预约/效果 + 英雄养成（属性点/升星/技能升阶）+ 士兵训练/取消 + 道具背包 + 邮件（系统/战报详情/收藏）+ 沙盒战斗模拟与战报概览**的可玩单机沙盒；**世界地图/行军/真实战斗/真实任务链**等核心“完整可玩”要素因 Android 缺包与范围限制未达成。
- 因此目标未全部达成：**goal 保持 active，不标记 complete**；已达成部分均有单测与实机日志/截图证据（截图 1–119，本计划 §5–§32；README §2/§9）。

---

## 33. Round 31 续作（2026-12-27 晚）：世界地图打通 + 私服 Puffer 资源包

### 33.1 背景与结论

- 之前判定“Android 缺 `s1004` 世界 bundle”并不准确：世界场景是 **动态 Puffer 资源**
  `dynamic/puffer1004/...`，从作者 CDN 下载，不在 APK。另需 `puffer1` 的
  `bundle/environment`+`scenes`+`prefabs`（世界公共美术）。
- 从 `chongfan1218.apk` 内 `assets/cfdg-meta/1.28.0.10090/manifest-*.json` 读到 14,930 个
  资源条目的 `key/bytes/md5`，作者 CDN `http://box2.0h7cf7.com/cfdg/` 仍在线；
  `analysis/fetch_puffer.py` 全量下载 + 逐文件 MD5 校验：**14,930 / 4,782.0 MB / 0 失败**。
  （资源保存在本机 `analysis/puffer/`，未上传 GitHub。）
- 修复 `Login_S2C_Msg` 版本号：`terrainVersion(9)=817`、`resourceLandVersion(17)=1697231488`
  （此前均为 1，客户端弹 “Wild Terrain / Outside Resources Version not match”）。
- 实机结果：点击地图按钮 → `ORIGINAL_SCENE_POST_ENTERED OutsideScene` → 世界地图 HUD；
  拖拽平移发出 `UpdatePlayerView(115)` 且坐标变化；点击左下角主城按钮 →
  自有城池 3D 场景（城墙/建筑/草地/树木正常），世界资源日志**零缺失**。

### 33.2 服务端改动

- `server/game_protocol.py`：`build_login_response` 的 `terrainVersion=817`、
  `resourceLandVersion=1697231488`。
- `server/world.py`（新增）：大世界实体构建。
  - `WorldEntityNtf=994`、`SceneEventNtf=995`、`InViewEntityListNtf=1415`、`FogMapGetNtf=695`
    协议号由客户端 IL2CPP `MessageType` 字段序列 + 已知 ProtoId 偏移插值推得。
  - 玩家城实体：`WET_PlayerCity(1)` + `componentMap`{`ECT_Self_PlayerCity(1)`→`city`，
    `ECT_Common_Position(206)`→`positionComponent`}；位置 `(250100,250100)`（约 200 单位/格）。
  - `build_world_entity_ntf` / `build_in_view_entity_list_ntf` / `build_fog_map_ntf`。
- `server/player_data.py`：`_world_info` 增 `bigScenePos(18)`/`currentScenePos(19)`；
  `build_scene_user_attr` 增 `castleEntity(17)`（无限缩放地图读取）。
- `server/game_logic.py`：收到 `UpdatePlayerView(115)` 时回 `116` 并节流 2s 推送
  `994` + `1415` + `695`。
- 测试：`run-tests.cmd` → **64 项全部通过**。

### 33.3 证据与后续

- 截图：`docs/screenshots/120-world-map-outside.png`、`121-world-map-main-city-button.png`、
  `122-world-own-city-3d.png`；分析原图 `analysis/r32_world4.png`、`r36_world1.png`、
  `r36_citybtn.png`。
- 详细记录：`docs/world-map-progress.md`。
- 后续：远景地图图标/迷雾（`FogMapGetNtf` 参数）、资源地/蛮族/名城/部队实体、
  `CreateMarch` 等行军/采集/真实战斗协议、真实战报 Ntf；私服账号的真实客户端抓包可作对照。
- 用户提供的私服账号已在玩家中心登录成功（`cfdg.ytxzty.cn`，S1 / 领主2098 / 商城可达）；
  但 `aiff.fun` 的 Android/iOS 客户端经核实都是 CFDG 本地单机模式构建，在线游戏客户端/入口待确认。
  详见 `docs/private-server-login-notes.md`。


## 34. Round 32（2026-12-27 晚）：官方客户端流量解密 + 世界实体格式/坐标修正

### 34.1 做了什么

- 在模拟器用 `tcpdump` 抓官方腾讯客户端（`com.tencent.tmaoe` 1.28.0.66 / 资源 1.28.0.10131）
  的 TGCP 流量，写 `analysis/pcap_tgcp_decode.py` 解出：TCP 重组、ACK 取 key（key_mode=2）、
  AES-128-CBC（IV 00..0f、TSF4G padding）、LZ4 raw block、带 tag 子帧解析。
- 写 `analysis/proto_decode.py`（用 `analysis/apk_net_pb/*.pb` 做 schema 感知 protobuf 树解码）
  与 `analysis/official_rootattr_report.py`，解出真实 `RootAttrNtf(552)`、`WorldEntityNtf(994)`、
  `SubscribeEntity_S2C(937)`、`UpdatePlayerView(116)`、1560/2302 等真实回包。
- 发现并落地：
  1. 游戏负载是 `[u8 tag][u8 head_len][head][body]` 子帧序列：tag `0x00` 普通、`0x20`=2302
     EntityMoveNtf 移动批、`0x40`=994 完整实体快照批；`game_protocol` 增加 tag 支持并兼容旧编码。
  2. 世界实体完整快照用 `compatibleComponentMap(51)`（字段号=EntityComponentType），
     RootAttr 的 `sceneUserAttr.castleEntity` 才用 `componentMap(50)`；`world.py` 按两种分别构造。
  3. 官方 `(375,157)`（`zoneId=1141,x=75100,y=31500`）属更新版世界；本地 s1004 用
     `MapGridInformation.bin`（2500×2500）选中央陆地格 `(1310,1332)`→`(262100,266500)`。
  4. 官方 `puffer2`（世界建筑美术）补装到模拟器；`adb push` 后因属主 `system:system`、目录 `771`
     未被 App 索引，`chown u0_a51` + `chmod a+rX` 后 `DynamicResIndexCache` 收录 427 条。
- 实机验证：本地 `OutsideScene` 在 `(1310,1332)` 渲染真实 3D 陆地地形 + 城堡/护盾/等级/
  名字/`免`；`找不到AB文件=0`、`WorldTileTerrainData/StaticMeshData not exists=0`；
  服务端推送 `WorldEntityNtf(full=5,viewLayer=1)`（tag 0x40）+ `InViewEntityListNtf(5)` +
  `FogMapGetNtf(fullOpen)`。
- 测试：`run-tests.cmd` → **68 项全部通过**（新增 `WorldEntityWireTests` 4 项：tag 帧往返、
  compatibleComponentMap 结构、castleEntity componentMap、s1004 陆地坐标）。

### 34.2 证据与文档

- 新文档：`docs/official-tgcp-decrypt-notes.md`（方法、字段、s1004 坐标坑、puffer2 权限坑；
  不含账号/密码/官方登录名/服务器 IP/会话密钥/原始 pcap）。
- 截图：`docs/screenshots/123-world-s1004-land-castle.png`（陆地 3D + 城堡）、
  `124-world-official-coord-is-sea.png`（官方坐标在 s1004 是海面）。
- 本机分析产物（未上传）：`analysis/official_capture_*`、`analysis/official_rootattr_*`、
  `analysis/cap_*.pcap`、`analysis/dev_cfg/`。

### 34.3 未完成/下一步

- 资源地(`WET_Resource`+`ResourceLandAttr`)与怪物(`WET_Monster`+`MonsterAttr`)实体的地图
  渲染尚未出现：需验证客户端实体层是否消费了 tag 0x40 的 994 完整实体批（可临时去掉
  `castleEntity` 对照），并确认 `ResLandConfData` 的 conf/sub/level 与 `ResourceLandAttr`
  字段（id/resourceLandCombineConfId）的对应、s1004 的 `MonsterUnitConf` 有效 confId。
- 官方 `FogMapGetNtf(695)` 实际字段未抓到；资源地/玩家城/部队的 `fullUpdateEntity` 样本、
  C2S 加密载荷、1560/935/1565/273/507 等业务含义仍待继续抓包确认。

### 34.4 Round 32 续（资源地/名城/富矿样本 + 本地资源地渲染）

- 第二次抓官方客户端（多方向拖动/缩放）新增 `fullUpdateEntity`：`WET_Resource(2)`×8、
  `WET_RichResource(3)`×1、`WET_BigWorldCity(11)`×1、`WET_Monster(7)`×4；确认
  `resourceLand.id = 格X*10000+格Y`、`resourceLandCombineConfId = ResLandConfData.f21`，
  `ResLandConfData` 行 key 即 `格X*10000+格Y`（官方 story_6003 逐项验证；s1004 之前按
  `y*2500+x` 误算导致客户端查不到行、报 `cfgId 1437/1438`）。
- 本地：`world.py` 资源地实体（`resourceLand{id,combineId,...}`+wall+position entitySize=1）
  48 块外圈（18..39 格、12 方向）；怪物补 `moveComponent/behaviorComponent`；加
  `CFDG_WORLD_*` 调试开关。实机日志 `GetOrLoadCfgByKey Failed`、`服务器未下发 moveComponent`、
  `OnCombatArmy … null` 均清零；镜头移到 `(1303,1325)` 可见资源地 3D 模型
  （图 `docs/screenshots/125-world-resource-lands.png`）。
- 未完成：资源地等级数字/图标显示、怪物当前镜头下未明确辨认、官方 `FogMapGetNtf`、
  `WET_BigWorldCity/WET_RichResource` 本地推送、`WET_Army` 样本。

## 35. Round 32 续（2026-12-27 晚）：英雄招募 / 升级 / 技能 / 升红修复

用户优先指令「优先修复英雄抽卡和升级、技能、升红等和英雄有关的」；本轮在
`world.py` 世界地图完成后集中处理英雄线。全程不触碰官方客户端 `com.tencent.tmaoe`
（观景/只读），不花官方宝石/帝国币；仅在本地测试客户端 `com.chongfn.tmaoe` 上操作
（本轮服务端重启 3 次、本地客户端重开 3 次；adb 操作均合并进单次 PowerShell 调用）。

### 35.1 根因：英雄功能被剧情章节 / FeatureUnlock 门控
- `TextClientzh_CN.pbin` 文案：`TE_10950002` 第1章解锁英雄玩法、`TE_10950027` 第1章解锁英雄招募、
  `TE_10950018/19/17` 第2章解锁英雄升星/加点/天赋、`TE_10950020/21` 第4章解锁技能学习/升级。
  本地存档停在“序章”，英雄面板/技能页所有操作按钮被隐藏。
- 修复：`player_data.HERO_FEATURE_UNLOCK_IDS`（68 个 `FeatureUnlockEnum` 中与英雄/招募/技能/
  升星/一键升级相关的 NFUE，含 123 Recruit、145 Hero、151 Skill、183 HeroTalent、184 HeroUpStar、
  185 HeroAddPoint、186 HeroSkillStudy、187 HeroSkillUp、252 HeroRecruitment、348 AdvanceHeroUnlock、
  425/460 等）全部在 `featureUnlock` 中置 `isUnlock=True`；重开本地客户端后生效：英雄面板出现
  技能槽“+”、一键装配/技能页签，曹操/腓力等显示“+”进阶按钮。

### 35.2 英雄招募（抽卡）
- 新增 `server/hero_recruit.py`：读取可读配置 `HeroRecruitGeneralPool.pbin`（24 池）、
  `HeroRecruitGeneralConfig.pbin`（group→rewardId 2000000+group-1000）、`RewardConfData_12.pbin`
  （rewardId→item 1000+heroId）、`ItemConfData.pbin`（1000+heroId 英雄卡；19000+heroId 信物；
  22000+skill 技能信物）、`HeroStrategyDetail.pbin`（heroId→主将技/固有技）。
- 协议：`1287→1288`（限时池 17 + resident 2 + 赛季卡包 3 + 英雄祈愿 + `ifRookieRecruitOpen` +
  `explicitInfo` 保底计数）、`1480→1481`、`1338→1337`、`492→493`。
- `492` 实测：普通免费单抽 `pool=2, recruitType=1, isFree=1`（20:02:59 招到 5★ 影武者，
  493 41B，技能点 +10）；高级招募 5 连 `recruitType=2`（928 帝国币，招到贞德/凯撒）。
  实现：单抽/五连/十连/连续、5 连保底至少 1 名未拥有英雄、10 连保底 featured、重复卡转信物、
  技能点按池配置累加、帝国币扣费（pool2 198/928，pool1 500/2500，赛季 398/2000，免费不扣）、
  每池每日/累计次数 (`poolDaily`/`poolTotal`)。
- 修复两个 Lua nil 报错（打开招募页/出结果时）：
  1. `HeroLotteryMgr.lua:240 attempt to index a nil value (local 'netInfo')` →
     `heroInfo.heroRecruit.recruitLimit(25)` 按池推送 `HeroRecruitPoolLimit{poolId,
     dailyRecruitTimes, totalRecruitTimes, durationToFresh}` 24 条 + 1288 `explicitInfo(3)`。
  2. `PopupBox_HeroLotteryShowReward.lua:615 attempt to index a nil value (local 'extroInfo')` →
     `heroInfo.heroRecruit.extroInfo(26)` 推送 `RecruitExtroInfo{poolId, gainedOrange,
     recruitIndex, beforeOrange, beforePurple, nextOrange, nextPurple, closeTime, confirmatSet…}`。
  重开客户端后：打开招募页/选“传奇现世”/付费五连/结果页均无 Lua 报错（`logcat` 清零）。
- 实机字段：`1288` 373B；付费五连 `492 body 4001200138001002180248005000…`（isFree=0, payMode=1,
  recruitType=2, poolId=2）→ `RecruitHero pool=2 x5 free=False spentSilver=928 newHeroes=[3]
  orange=1 skillPoint+50`；结果页：凯撒“新”，技能点 110，帝国币 100440→99512
  （图 `126`/`127`）。
- 新英雄入列表：`ensure_hero` 把新英雄（Lv1/1★/8000 领兵）加入 `p.heroes`，并补学主将技/固有技到
  `p.skills`；重开客户端后英雄列表滚动可见影武者（Lv1）、贞德（Lv1）（图 `130`）。

### 35.3 升级 / 技能 / 升红
- 已实机验证（原服务端已有逻辑，本轮验证/修复）：
  - 英雄进阶（升红/升星）`246/247`：曹操 4★→5★ 消耗曹操信物×2（`19018` 3→1），
    “进阶成功 +20 属性点，战力 5460”（图 `128`）。
  - 技能升阶 `1026/1027`：避芒击惰 1 阶→2 阶消耗信物×1（`22065` 2→1），
    “进阶成功”（图 `129`）。
  - 技能装配/卸下 `1018/1020/1842` 已实现（`+` 槽打开技能列表“装配/详情”，图 `131`）。
- 本轮新增后台逻辑（实机 UI 未定位到入口，见 §35.4；均有离线/单测覆盖）：
  - `248 HeroLevelUp` / `6007 HeroLevelUpNew`（消耗材料→经验→自动升级，每 10 级 +10 属性点）、
    `2897 AddHeroExp`（经验道具/ItemArray→加经验升级）。
  - `1024 HeroLvUpSkill`（技能等级 1→10；消耗技能点 `10×等级` + 铜钱 `5000×等级`；支持 `oneKeyLv`
    对英雄全部技能连升）。
  - `490 HeroOneKeyStarUp`（连续消耗信物进阶至满阶/信物不足）。
  - `1031 HeroSurmount`（升红/进阶：按 C2S 指定道具 `{1:itemId,2:num}` 消耗并 +1 星）。
  - `244 ComposeHero`（合成/解锁未拥有英雄并学技能）。
  - `1288` 的 `explicitInfo`、`heroRecruit.extroInfo(26)`、`recruitLimit(25)` 见 §35.2。

### 35.4 尚未解决 / 如实说明
- **英雄升级与技能等级升级的按钮入口未在实机 UI 找到**：英雄面板“等级/经验条”点击只弹说明
  （“每1级提升400领兵值，每10级获得10点可分配属性点”），无升级按钮；英雄技能页（点固有技进入）
  只有技能装配“+”、技能升阶“+”（阶级 1→5）与圆形切换按钮，无“升级”按钮。
  `ItemConfData` 中 `IT_HeroExp=5`/`IT_HeroExpItem=169` 无任何行（无经验道具），结合文案
  “清剿蛮族获得英雄经验”，英雄等级经验应来自战斗/打野；本私服尚未接真实战斗经验，
  故 `248/2897/6007` 与 `1024` 目前仅有后台逻辑与单测，未能由 UI 触发。
- `HeroLotteryMgr` 的 `netInfo` 报错清零后，仍有极少数启动时序下出现
  `Menu_HeroLotteryMain_UGUI.lua:2679 nil 'milestoneInfo'`（招募主界面里程碑进度），
  打开招募页并切到“传奇现世”时未复现、不影响招募流程；`milestoneInfo` 未在 1.28 pb 中找到对应字段。
- 卡池底部“再普通招募 11 次必赠史诗或传奇/传奇”与 `explicitInfo` 计数映射仍为近似（显示 11 次而非 10 次）。
- 抽卡概率、保底阈值（5/10 连）、技能升级消耗（技能点/铜钱）为沙盒自建值，非官方数值；
  AOEPBIN 表仍未解密。招募扩展（连续招募滑块、自动分解、心愿、奖池预览 1337/1480/1802 等）未做。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §146）
- 未触碰官方客户端、未花官方货币；官方客户端进程保持停止。

### 35.5 验证
- `python -m unittest discover -s server\tests`：**69 项通过**（新增
  `test_hero_recruit_and_growth`，覆盖 1287/1288 卡池/保底 netInfo、免费单抽、付费 5 连扣费 928、
  5 连保底、`extroInfo`/`recruitLimit`、1024/490/1031/248/2897/244 及错误分支）。
- 实机（本地测试客户端）：`1287→1288` → 免费单抽（影武者）→ 高级招募 5 连（贞德）→
  切“传奇现世” → 付费 5 连（凯撒，帝国币扣 928）→ 结果弹窗/主界面 Lua 报错清零；
  英雄面板：曹操 4★→5★ 进阶成功；技能：避芒击惰 1→2 阶进阶成功；英雄列表出现影武者/贞德。
- 截图：`docs/screenshots/126-hero-recruit-main.png` ~ `131-hero-skill-panel.png`。
- 全量测试输出中的 `player-42.json` 旧档字段 `prosperity` 警告为既有测试夹具噪声，不影响 69 项通过。

## 36. Round 32 续2（2026-12-27 深夜）：全卡池 / 帝国币≈无限 / 英雄头像 / 打野 / 奖池预览

用户追加四条：「把各种卡池搞，并且帝国币搞多一点要接近无限」「英雄头像都搞出来」
「奖池预览搞出来」「打野功能搞出来」。本轮并行：主控做货币/卡池/奖池预览踩坑；
teammate `hunt-dev` 做打野协议+模块+29 项单测；teammate `avatar-scout` 做头像资源根因+补推。

### 36.1 帝国币/金币接近无限
- `server/player_data.py`：`NEAR_INFINITE_COIN = 999_999_999`；`Player.__post_init__` 读档/新建时
  将帝国币 `COIN_SILVER(15)`、金币 `COIN_DIAMOND(1)` 补到 999,999,999；`NEAR_INFINITE_ITEMS`
  补足 2005 英雄招募券 / 2025 英雄祈愿券 / 39002 江山画令 / 39003 传奇现世招募券 各 9999。
- 实机 HUD：铜币 21.5万、帝国币 `999999999`、金币 `999999999`、券 `9999`（图 133）。
- 说明：潜龙出渊(15/16)、新人特选(19) 在 `HeroRecruitGeneralPool.f8` 里以 **金币(1)** 计价
  （198/928、198/800），所以金币也一并补到接近无限；传奇现世持有 39003 时客户端优先扣券。

### 36.2 24 个卡池全部打通
- `server/hero_recruit.py`：
  - `POOL_COST_CFG` 按配置 f8 逐池定价：2/5-13/17/18/414/512 帝国币 198/928；15/16 金币 198/928；
    19 金币 198/800；600 江山画令 1/5；1 铜币(资源7) 500/2500；3 英雄招募券 1/5；4 英雄祈愿券 1/5；
    201-203 帝国币 398/2000。`recruit_hero` 按币种/资源/道具扣费并记录 `spent_coin/spent_resource/spent_item`。
  - 5 抽保底（含单抽累计 `pityOrange`）：连续 5 抽未出新英雄 → 必得未拥有英雄；10 连保底 featured
    （已拥有则转信物/或改给未拥有英雄）。
  - 限时池 `durationTime` 按“小时”下发（实测发 5184000 显示 215999 天）：默认 720h=30 天，潜龙出渊
    120h=5 天（配置文案“持续5日”），万里江山/新人特选 168h=7 天；实机显示 6天22小时 / 4天22小时。
- 新增 `server/hero_data.py`：由 `HeroStrategyDetail.pbin` 生成 176 名英雄技能表、由 `ItemConfData`+
  `TextClientzh_CN` 生成 159 名英雄名；`RECRUIT_HERO_IDS` 扩为 24 池 featured + 4 starter/41/201。
- 实机：招募主界面（图 134）、潜龙出渊（图 135：金币 198、每 5 次必得传奇、剩余 20/20）。
- 单测：`test_all_recruit_pools_and_milestone` 对 24 池逐池做 5 连（必出新英雄）与 10 连（必得 featured）
  并按配置校验扣费；`test_hero_recruit_and_growth` 保留。

### 36.3 英雄头像/立绘全部恢复（avatar-scout）
- 根因：头像不是服务端字段，而是客户端图集 `icon_herohead.smash`/`icon_herohead_n.smash`（实际精灵名
  `icon_herohead_XXX`）与卡面 `icon_hero.smash`。本地测试客户端 base 仅有 `main-hd/smash/module/
  icon_baseatlas.smash`（16 个旧头像 + `*_def` 金色盾牌占位），缺 `dynamic/puffer1/smash/module/`
  36 个图标图集（179MB）与 `dynamic/puffer0/bundle/characters/a/hero/` 173 个模型文件（639MB）及
  16 个 `herorecruitmentmap` 场景（2.3MB）。logcat 报 `Can not find image icon_herohead_038`、
  `RetainGameObjectA2S failed ... p_ah_sw` 即此。
- 修复：avatar-scout 按 `chongfan1218.apk` manifest MD5 核对后补推 225 文件 / 820MB 到模拟器
  `/data/data/com.chongfn.tmaoe/files/doc/ifs/res/dynamic/...`（chown u0_a51、chmod a+rX），
  重开客户端后 `DynamicResIndexCache.txt` +225 条、图集/模型/场景全部收录。详见
  `docs/hero-avatar-notes.md`、`analysis/avatar_pushed_files.txt`、`analysis/avatar_push_result.json`。
- 实机：曹操/孙武/腓力四世/艳后头像不再是金色盾牌，技能图标（对酒当歌/天下归心）、天赋底图、玩家头像
  全部正常（图 132）。

### 36.4 打野（hunt-dev）
- 协议：`CreateMarch2 982→983`（`entityAction.actionType=2 EA_FightEntity`、`target.entityId=怪物实体ID`）、
  `GetWorldEntityDetail 990→991`、`ForecastMarch 1326→1327`；结算推 `MonsterRewardNtf(1028)`、
  `WorldEntityNtf(994).deleteInfo{entityId, reason=22 MOCR_MonsterKilled}`、`InViewEntityListNtf(1415)`、
  `RootAttrNtf(552)`。配置：`MonsterUnitConf` f8 等级(12→15, 211→30)、f14 奖励组
  `RewardConfData_7` 1700621/1700623 → 2020×500、2021×500、7003×10/30。
- `server/hero_hunt.py`（新增，约 700 行）：990/1326/982 纯函数 + 报文构造 + HuntStore
  （击杀/首杀/刷新，`server/data/hunt_state.json`，默认 300s，`CFDG_HUNT_RESPAWN_SEC` 可调）。
  英雄经验直接 `player_data.add_hero_exp`（每 300 经验 1 级；打野经验=等级×20，Lv15→300=1 级），
  铜币=等级×100，道具 2020/2021/7003 入包；失败只回 983+552。
- 集成：`game_logic.py` 加 `import hero_hunt`；`UpdatePlayerView(115)` 用
  `hero_hunt.alive_world_entities` 过滤已击杀怪物；`CHAT_STATE_SYNC_C2S` 前插入 990/1326/982 三个分支
  （非怪物目标 fall through 到原 generic empty）。未改 `player_data`/`world` 既有逻辑。
- 测试：`server/tests/test_hero_hunt.py` 29 项；全量 **99 项通过**。
- 未实机：尚未进世界地图点怪确认客户端真实 C2S（日志与检查点见 `docs/hero-hunt-notes.md` §6；
  若客户端发 159 CreateMarch 或卡“行军中/等待战报”，需按日志补战报/行军链）。

### 36.5 奖池预览：未解决（如实）
- 已做：`userAttr.milestoneInfo(62)`（19 条 `MilestoneChallengeConfData` 挑战，解码验证通过）；
  另在 `recruitLimit` 字段 5..20、`explicitInfo` 4..20、`heroRecruit` 53..100、`extroInfo` 22..35
  冗余塞同一份 `proto_MilestoneInfo`（1.28.0.66 pb 中这些字段未使用/忽略）。
- 现象：点击“奖池预览”仍报 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679: attempt to index a nil value
  (field 'milestoneInfo')`（`OnClickRewardBtn`），弹窗不打开；打开招募主界面/切换卡池/抽卡正常无报错。
- 排查：1.28.0.66 pb（APK 与热更 `res/main/protobuf/net/pb` MD5 一致）中只有 `proto_UserAttr.milestoneInfo`；
  官方 RootAttr 抓包 `analysis/official_rootattr_big/552_004/007.json` 路径 `.rootAttr.userAttr.milestoneInfo`；
  Lua 源码字符串在 `.tba` 中加密（全盘 grep 仅 attr_combine.pb 命中 milestoneInfo），Frida dump 脚本
  未在本地客户端挂到 `libxlua.so`（messages=0）。推测 Lua 读的是客户端内部表（如招募 VIP/里程碑缓存）
  而非直接读 userAttr；待后续用 Frida/反编译定位第 2679 行。
- 另：`Menu_HeroLotteryMain_UGUI.lua:2679` 报错不影响其它招募操作。

### 36.6 验证与交付
- 全量单测：`python -m unittest discover -s server\tests` → **99 项通过**（70+29），含新增
  `test_all_recruit_pools_and_milestone`、`test_hero_hunt.py`。
- 实机截图：`132-hero-avatars-fixed.png`、`133-hud-near-infinite-currency.png`、
  `134-recruit-pools-times-fixed.png`、`135-recruit-qianlong-pool-gold.png`。
- 队友报告：`docs/hero-avatar-notes.md`、`docs/hero-hunt-notes.md`。
- 服务端当前运行中（最新代码），本地测试客户端 PID 14705（在招募界面）；官方客户端未触碰。

## 37. Round 32 续3（2026-12-27 深夜）：招募只保留限定/活动卡池

用户澄清：要的是**限定活动卡池、各种活动卡池以及问鼎卡池**，普通卡池（老卡池）没必要摆出来。

### 37.1 改动
- `hero_recruit.py`：新增 `DISPLAY_POOL_IDS = TIME_LIMIT_POOLS + (201,202,203)`、`DEFAULT_DISPLAY_POOL = 600`。
  `build_time_limit_pool_s2c(1288)`：`field1` 只发 17 个活动池 + 问鼎/割据/群雄；不再发
  `ifRookieRecruitOpen`(启程之光)、`residentList`(精锐招募/传奇现世)、`otherCardInfo`(英雄祈愿)；
  `field5 seasonCardInfo` 保留。`build_all_pool_info_s2c(1481)` 只返回 `DISPLAY_POOL_IDS`。
  `build_explicit_info` 默认池/非展示池归一到 600。
- `player_data._recruit_extro_info` / `_hero_recruit_attr`：默认 poolId=600，非展示池归一 600；
  新增 `heroRecruit.recruitPackageInfo(42)`（onShelfTime + 3 个 RecruitSinglePackage{packageId 10201/10202/10203,
  expireTime, selectPools=201/202/203}）；`userAttr.seasonData(96)`（seasonId 10087/storyId 6003/showSeasonId 10087）。
- 测试：`test_hero_recruit_and_growth`、`test_all_recruit_pools_and_milestone` 更新为 20 页签（17 活动 + 3 赛季）、
  普通池隐藏、explicit/extro 默认 600；另修复 `test_resource_settlement_and_cap` 临近午夜跨天导致的既有 flaky
  （固定 `daily_reset_date` 到结算目标日）。全量 **99 项通过**。

### 37.2 实机验证
- 打开招募页：默认选中“万里江山（活动）”，左侧列表全部为活动池（万里江山、新人特选 -20%、潜龙出渊×2、
  玲珑红颜、九州元功、……、霸王降世），普通卡池（传奇现世/精锐招募/启程之光/英雄祈愿）全部不显示
  （图 `136-activity-only-pools.png`、`137-activity-pools-bottom.png`，滚到底最后一项为霸王降世）。
- 活动池抽卡：在“万里江山”点“普通招募（1 江山画令）” → 服务端日志
  `CSHeader type=492 body 40013800200150002a04…1001480008d8041804`（field1=600, field2=1, field3=4, field7=0, field8=1）
  → `RecruitHero pool=600 x1 free=False spentItem={'item_id': 39002, 'amount': 1} skillPoint+10 pity=1`
  → 结果页显示技能点 110→120、江山画令 9999→9998、帝国币 999999999（图 `138-wanli-pull-result.png`）。

### 37.3 问鼎/割据/群雄卡包：入口未定位（未完成）
- 服务端已支持 201/202/203：`POOL_COST_CFG` 帝国币 398/2000、`POOL_SKILL_POINTS` 20/抽、
  featured 19/20/21、10 连保底 featured；单测覆盖 24 池含 201-203。
- 已尝试让客户端露出赛季卡包：1288 `field1` 含 201-203（被客户端按 config `f2=3` 过滤掉，不在活动列表显示）；
  1288 `field5 seasonCardInfo`（id/type=1/endTime/packageId/poolIdList）；`heroRecruit.recruitPackageInfo(42)`；
  `userAttr.seasonData(96)`；均未在招募页/复刻日历出现问鼎卡包入口。
- 线索：`SelectRecruitPackagePool(2644/2645)`（{packageId, poolId[]}→{poolId[]}）用于赛季卡包选池；
  `RecruitPoolPackageConfig` 10201-10203 ↔ 卡池 201-203；`RecruitTimeLineControl` 中 201-203 为 type=3；
  `RecruitPackageTimeLineControl` 列 10201-10203；赛季卡包 UI 应为独立 Package 入口（未找到触发条件，
  可能与赛季阶段/`recruitSeason`/`SeasonCardInfo.type` 匹配玩家赛季奖励类型有关）。下一步可继续定位该入口。

## 38. Round 40（2026-12-27 深夜）：权威验收清单 + 打野/世界地图实机探索

用户把总目标升级为「完整正式服级玩法验收」并取消轮数限制（goal active，续行 armed，
maxGoalRounds=9007199254740991）。本轮先建权威清单，再推进最高影响批次：**世界地图打野实机**。

### 38.1 权威验收清单
- 新建 `docs/official-parity-checklist.md`：A 账号/存档/基础、B 主城经济/建筑/队列/时代、C 部队/士兵/伤兵、
  D 英雄（招募/养成/技能/天赋/装备）、E 背包/货币、F 邮件/战报、G 世界地图/行军/战斗/资源地/名城、
  H 任务/成就/活动/联盟/社交/排行/商城、I 技术质量；逐项状态（✅/🧪/⚠️/❌/🧱）+ 证据 + 缺口/下一步；
  末尾给出按影响排序的下一批优先队列。**唯一权威验收口径；全部 ✅ 才可 complete。**

### 38.2 RootAttr 修复（登录/世界地图）
- 加 `lordInfo.lordEnergyInfo(4)`：`{energy:100, buyTimes:0, ...}`（官方 552_004 体力=100）；世界地图
  打野搜索/出征面板需要体力字段。
- 加 `userAttr.monsterInfo(81)`：**踩坑记录**——`proto_SimplePlayerMonsterInfo.field1` 是
  `proto_ManzuGroupMonsterAllianceDailyLimit` **message** 而非 bool；首版误写 `message(1, boolean(1,false))`
  导致客户端 RootAttrNtf(552) 解析失败、登录报“连接中断(501)”并断开（`AoeExtend=(552)`）；改为只发
  `field2=false`（`manzuGroupMonsterFirstKilled`）后登录恢复正常（`CityFlagCtrl` 警告为既有噪声）。
- 移除上轮为 `milestoneInfo` 试验塞入 recruitLimit(5..20)/explicitInfo(4..20)/heroRecruit(53..100)/
  extroInfo(22..35) 的候选字段：RootAttrNtf **322KB → 5.3KB**（322KB 时客户端同样登录失败 501）。
  保留 `userAttr.milestoneInfo(62)`（19 条里程碑）、`seasonData(96)`、`recruitPackageInfo(42)`。
- 测试：新增 `test_user_attr_world_fields`（lordEnergy=100、monsterInfo 仅 field2、seasonData、
  milestoneInfo 19 条、RootAttrNtf<50KB 防膨胀回归）；全量 **100 项通过**。

### 38.3 世界地图 / 打野实机探索（进行中，未打通）
- 实机进入世界地图：内城左下大图标 → 播放转场 → 右上“点击此处跳过” → 世界地图（图 139：
  我的城堡 Lv15、坐标 1310,1332、领地 0/0、世界资源/帝国币/金币 HUD、左下放大镜等工具、右上“+”）。
- **打野搜索面板**（图 140，点左下放大镜）：普通/稀有、剑士/枪兵/骑兵/弓兵、搜索等级滑块、
  “当前最高可挑战:”（当前为空）、打野托管 / 搜索 按钮；下方“击败蛮族部队可获得英雄经验和随机道具”
  与奖励预览（蛮族/军械蛮族/食物/木头/石头/黄金）。
- **出征面板**（图 141，点右上“+”）：编队 1 孙武/曹操/腓力四世（1749/24000 兵）、2/3/空闲编队、
  “战斗后自动回城”“不消耗体力”、出征按钮。
- 卡点：搜索面板“当前最高可挑战”为空、点“搜索”**无 C2S**；点“出征”**无 C2S**；尚未出现
  `990 GetWorldEntityDetail` / `1326 ForecastMarch` / `982 CreateMarch2`。需要继续：
  ① 找到怪物实体在镜头中的可见/可点位置（怪物世界坐标 (263300,267100)/(260900,267400)/
  (263700,265300)/(261200,268000)，城 (262100,266500)；实测拖屏到坐标 (1316,1326) 附近仍未见怪物/资源地）；
  ② 或找出“搜索等级/当前最高可挑战”的数据来源（可能需补 LordInfo 其它字段或搜索协议），让搜索发出请求。
- 本轮未新增打野协议改动（`hero_hunt.py` 已就绪）；世界地图实机仍待打通。

### 38.4 证据与交付
- 截图：`139-world-map.png`、`140-hunt-search-panel.png`、`141-march-panel.png`。
- 测试：100 项通过；文档：本清单 + README §13 + 本节 + blockers 更新；提交并推送。

## 39. Round 41（2026-12-27 深夜）：监督验收反馈处理 + 奖池预览深挖（仍未解）

监督验收基于 `2e7e73f` 指出：①奖池预览未修（用户中途明确追加指令）；②打野仅服务端/单测；
③英雄升级/技能升级入口未找到；④收尾需稳定态重跑 `run-tests.cmd` 并给最终全绿。要求优先：
(A) 活动卡池实机验收 → 已在 `4a0c735` 完成（普通池隐藏、17 活动池、默认万里江山、活动池抽卡；
图 136–138）；(B) 奖池预览；(C) 打野实机；(D) 英雄升级/技能升级入口；(E) 按清单持续推进。

### 39.1 奖池预览 milestoneInfo 调查（本轮未解，已排除多条路径）
- 实机点击“奖池预览”/“招募豪礼”：`server.log` 无任何新 C2S（仅聊天/心跳/1287 等），属纯客户端本地读表；
  报错固定为 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn nil (field 'milestoneInfo')`。
- 热更 Lua：从模拟器拉取 `res/main/bundle/lua/mgr__ui.tba`（48KB，10 chunks，含 UI 注册名
  `Menu_HeroLotteryMain_UGUI`）与 `modbundle_hero__ui.tba`（553KB，132 chunks）；Lua 字符串为混淆
  编码（样例 `jfplisqhx%hbo`、`ov"feaxgo*enxj"~c*...`，单字节 XOR 尝试无效），全盘 grep
  `milestoneInfo` 仅在 `attr_combine.pb` 命中。脚本本体所在 bundle 尚未定位/解混淆。
- 配置描述符：`res/main/protobuf/cfg/pb` 1646 个 .pb 文件均无 `milestoneInfo` 字段名 → 该名字只可能来自
  网络协议层（`proto_UserAttr` field 62 `proto_MilestoneInfo`）。
- Frida：`dev.spawn(["com.chongfn.tmaoe"])` 默认入口退出（本地客户端需 `com.localxx.BootActivity`）；
  按 PID attach 成功（`attached … waiting`），但挂上后客户端进程退出；`frida_lua_dump.py` 未捕获任何
  chunk（0 chunks）。修改版 `libxlua.so`/反调试使运行时 dump 不可用。
- 结论：仍需通过官方客户端只读抓包对照或静态解码 `.tba` 字符串/C# 生成类反查来确定
  `milestoneInfo` 真实来源；本轮未修通，不盲塞候选字段。

### 39.2 更正与状态
- 更正 §38.2：登录“连接中断(501)”是 `userAttr.monsterInfo(81)` 的 field1 误写 bool（应为 message）
  导致 RootAttrNtf(552) 解析失败；修复后登录恢复。移除候选字段后 RootAttrNtf 322KB→5.3KB（保留
  `userAttr.milestoneInfo(62)`、`seasonData(96)`、`recruitPackageInfo(42)`、`lordEnergyInfo(4)`、`monsterInfo(81)`）。
- 收尾回归：停止编辑后执行 `cmd /c "run-tests.cmd < nul"`（`pause` 由 null 输入跳过）→ **100 项全绿**。
- 下一轮优先：奖池预览（官方只读抓包/解 tba）、打野搜索/点怪实机、英雄升级/技能升级入口。

## 40. Round 42（2026-12-28 凌晨）：问鼎/割据/群雄赛季卡包实机打通（入口 + 抽卡 + 398 实扣）

监督验收（基于 4a0c735）要求：问鼎/割据/群雄卡包入口与选池页实机可见、492 真实扣 398/2000
帝国币、10 连 featured 保底、复刻日历/活动入口核对、奖池预览/打野/英雄升级入口继续。

### 40.1 真实调用链（不再盲塞）
- 官方 RootAttr 抓包 `analysis/official_rootattr_big/552_004.json` 的
  `rootAttr.userAttr.heroInfo.heroRecruit.recruitSeason` = `{poolId:0, rewardLevel:2418,
  freeTimes:2, seasonProcess:8, seasonPoolEndTime:1798381013428(ms), extraAddCount:0,
  totalCount:20, packageId:10003, selectPools:[2503,2603]}` → 赛季卡包状态由
  `proto_SeasonPoolControl`（heroRecruit field 31）驱动；`2503/2603` 是 story-65535
  的争锋群雄 22/23（type=3），package 10003=群雄（RecruitPackageTimeLineControl）。
- `GetTimeLimitRecruitPool_S2C(1288)`：field5 `seasonCardInfo{id,type(GameSeasonPlayerRewardType:
  1问鼎/2割据/4群雄),endTime,packageId,poolIdList}`、field7 `packageWaitSelect{packageId,
  endTimeSec,forbidPoolId}`、field8 `packageInfo{packageId,poolInfo[]}`。
- `SelectRecruitPackagePool_C2S(2644){packageId,poolId[]}` → `S2C(2645){poolId[]}`。
- 加载实验：把主表 `HeroRecruitGeneralPool.pbin` 池 600 改名后客户端仍显示“万里江山” →
  客户端实际加载 `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（115 行；
  `res/cfg/...` 为空，`res/main/...` 生效）。该表无 201/202/203 行，导致此前仅补主表/
  仅发字段都看不到入口。
- 尝试把服务端 storyId 切 65535 载入 s65535 配置（含争锋卡池）：客户端 UpdateConfigMgr
  确实切到 65535，但随后进入“游戏修复”弹窗未能登录，已回滚（不改 story）。

### 40.2 服务端实现
- `server/hero_recruit.py`：`SEASON_POOL_CFG`（201↔10201 问鼎 rewardType1 free5 total20；
  202↔10202 割据 rewardType2 free4 total20；203↔10203 群雄 rewardType4 free3 total10；
  seasonProcess=8、毫秒到期）；`_season_state`（player.hero_recruit["season"]：
  selected/packageId/poolId/selectPools/usedFree/usedTotal）；`build_recruit_season`、
  `season_card_infos`、`build_package_wait_select`、`build_package_info`、
  `select_recruit_package_pool`（校验 packageId/poolId，2645 body）；`build_time_limit_pool_s2c`
  增加 field5/7/8；`recruit_hero` 更新赛季池已用次数/当前池（免费次数单独记账）。
- `server/player_data.py`：`_hero_recruit_attr` 加 field31 `recruitSeason`；**extroInfo(26)
  改为覆盖全部 24 池**（原因：结果弹窗 `PopupBox_HeroLotteryShowReward.RefreshWishInfo:615`
  按当前池查 extroInfo，原只推 poolId=600 一条 → 赛季池 203 抽卡必报 nil extroInfo）。
- `server/game_logic.py`：新增 2644 处理（校验失败回 2645 error_code=1；成功回 2645 + 552）。
- 测试：新增 `test_season_card_package_entry_and_selection`（recruitSeason 初值、extroInfo
  24 池、1288 field5/7/8、2644→2645、非法池拒绝、492 单抽扣 398、10 连扣 4000+featured 19
  保底、抽后状态）；更新 `test_hero_recruit_and_growth` extroInfo 断言。**101 项全绿**。

### 40.3 本地测试客户端沙盒配置补丁（如实标注）
- `analysis/patch_s1004_pool_plus3.py`：将主表 201/202/203 原始行（type=3/f28=2 未改语义）
  追加到 `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（115→118 行）。
  生成 `analysis/hot_lua/cfg2/s1004_pool_plus3.pbin`。设备原文件备份
  `/sdcard/s1004_HeroRecruitGeneralPool_replace.pbin.orig`；回滚：push 回原路径 + chown/chmod。
- 说明：这是本地测试客户端的沙盒数据补丁（非服务端字段），用于让 story-1004 客户端能解析
  201/202/203；服务端 2644/1288/recruitSeason 均为正式协议实现。

### 40.4 实机验收结果（1920×1080 模拟器）
- 入口：招募页左侧 6 条赛季卡包：赛季群雄[群雄]/赛季割据[割据]/赛季群雄[群雄]/
  赛季问鼎[问鼎]/赛季割据[割据]/赛季问鼎[问鼎]；顶部“每次普通招募获得20点技能点”；
  底部“剩余免费普通招募次数：5 次 / 免费普通招募 / 剩余招募次数 20/20”；
  向下滑仍见 17 个活动池（兵扫六合/军神英姿/千机绝妙/乱世枭雄/雄绝千军/霸王降世…）。
  截图 `docs/screenshots/142-season-card-entries.png`、`146-activity-pools-below-season.png`。
- 选池/复刻页：点击赛季条目打开 `Menu_HeroesRallyRemake`（定策王姬，必选，卡池选择 1/3，
  奖池预览/奖池推荐，确定，剩余复刻时间 29天23:59:xx；点击空白可关闭）。**确定点击无 C2S、
  未完成选池切换** → 如实记为未闭环。截图 `143-season-card-select-page.png`。
- 抽卡：免费单抽 `492 {1:203,2:1,7:1}` → `RecruitHero pool=203 x1 free=True ... skillPoint+20`；
  结果页 `144-season-recruit-reward.png`：兰陵王（新 5★）、技能点 140→160；无 Lua 报错。
- 付费单抽：免费耗尽后按钮=398 帝国币 普通招募 → 确认弹窗“是否消耗 398帝国币 开始招募？”
  → 确定 → `RecruitHero pool=203 x1 free=False spentSilver=398`；帝国币
  `999999999 → 999999601 → 999999203`（两次各扣 398）。截图 `145-season-recruit-paid-398.png`。
- **未闭环（如实）**：①赛季页只露出普通招募(398)单抽，未找到高级招募(2000/5 连)入口 →
  实机未触发 2000 档与 10 连（服务端 2000/五连与 10 连 featured 19 已由单测覆盖）；
  ②客户端“剩余普通招募次数/剩余招募次数”计数与服务器 `freeTimes/totalCount` 语义未对齐
  （出现 -1 次与 20→9 偏差），需继续核对；③选池弹窗确定无响应；④“定策王姬”弹窗是复刻/
  自选池 UI，非独立赛季卡包选池页，赛季卡包真正选池页仍需继续定位。
- 下一步优先：修赛季页剩余次数语义、找高级招募/10 连实机入口、打通选池 2644 实机；
  复刻日历/活动入口逐项核对；奖池预览 milestoneInfo；打野实机；英雄升级/技能升级入口。

## 41. Round 43（2026-12-28）：清单修正（监督验收 Round 42 后）+ 打野 1042/1043 实证与 MonsterAttr 修复

监督验收（基于 Round 40 交付）要求：①统一清单陈旧/矛盾项（页眉、I1、G8、D6 等）；②补全完整玩法模式覆盖 + 客户端可见入口盘点表；③继续打野 G3/D14 实机（对照官方 552/抓包、静态反查 proto/net 确认真正 C2S，不要再按假设）；④优先级 G3/D14 → D7 → D8 → D11/D12。

### 41.1 清单口径修正与补全（本轮先做）
- `docs/official-parity-checklist.md`：页眉更新为 Round 43；页脚/单测统一为 **102 项**（旧“99 项”“70+29”删除）；D6 改 ⚠️ 并明确“活动池完成、赛季卡包未闭环”；D14/G3 更新为最新实证；G8 改为 `lordEnergyInfo(4)` 已下发（体力 100，Round 40 修复），实机未观察消耗；I1/I2/I3 更新（截图 1–146）。
- 新增 **§N 客户端可见入口盘点表**：世界地图、招募、英雄、编队、技能、联盟、议政厅、邮件、序章任务、特权/社区/尊享/攻略、活动/新君专属/商城、复刻日历、招募豪礼、奖池预览、赛季卡包、打野搜索/托管、出征面板 —— 入口 → 预期协议/状态 → 当前状态 → 实机证据。
- 新增 **§O 完整玩法模式覆盖**：内城/英雄/世界地图/邮件/任务/成就（✅/⚠️）之外，逐项列 ❌：新手战役、帝国军演、失落遗迹、海岛探索、巴别塔、全境远征、锋线护送、塔防、云游/市集/拍卖/交易、帝国报纸、飞艇、观战、集结/攻城/迁城/驻防、联盟/社交/排行/商城/充值、签到/七日/战令/回归/节日、伤兵/治疗/解散等。
- J 优先队列按监督要求重排：G3/D14 打野 → D7 赛季卡包收尾（选池/10 连/计数）→ D8 奖池预览/D9 招募豪礼 → D11/D12 英雄升级/技能升级入口 → G4/G5 → 其它。

### 41.2 打野协议实证（静态 + 动态）
- 协议表核对：`990=GetWorldEntityDetail`（cs_world）、`1326=ForecastMarch`（cs_march）、`982=CreateMarch2`、`159=CreateMarch`、`1042=SearchMapEntity`、`2039=ForecastAutoFightMonster`（2051 S2C：presetTeamPower/monsterPower/eneryCost）。`hero_hunt.py` 既有 990/1326/982 方向正确；搜索面板真正发送的是 **1042**。
- 实机复测（00:08/00:14）：点“搜索”→ `CSHeader type=1042 seq=… body=16 10681a0a0a0808011800100020010801`；此前服务端无 1042 处理 → `1043 generic-empty`，面板“当前最高可挑战:”一直为空。
- 实现 `hero_hunt.handle_search_map_entity` + `game_logic` 1042 分支：解析 type/level/condition；按最强预设队伍战力 vs 怪物战力计算 `reqLevel`（当前队伍战力 17394 → 最高可挑战 Lv30 稀有蛮族）；返回 `1 position`（推荐怪坐标）、`2 entityId`、`3 monsterSearchRecommendInfo{entityArray[4 只存活怪，各带 monster WorldEntityAttr]}`、`4 reqLevel=30`。实机验证：1043 回包 610B（`note=search-map-entity(monster recommend)`），地图镜头随搜索移动到推荐怪附近，无 Lua 报错。
- **关键根因**：`world._monster_attr` 把 `proto_MonsterAttr` 的 `confId/belongCityId` 写成 field 1/3；官方 994 抓包 `official_capture_world2/994_full_22.json`（`proto_MonsterAttr{confId:12, belongCityId:200380}`）+ proto registry = **field 8/10**。修复前客户端读不到 confId → 怪物不渲染/MapFloatUI_Monster nil rarity（日志 `MapFloatUI_Monster.lua:213 arithmetic on nil value (local 'rarity')`）；修复后该错误消失。`world._monster_attr` 改为 `vint(8,confId)+vint(10,belongCityId)`。
- **仍未闭环**：①“当前最高可挑战:”仍为空白（1043.reqLevel=30 未被该文本读取；需继续找真正绑定字段/消息，候选：2039 ForecastAutoFightMonster 或 RootAttr 其它字段）；②尚未实机点到怪物（可能被左侧任务面板遮挡/需缩放/点地图标记），未捕捉 990/1326/982，未完成详情→预览→出征→奖励/经验→怪物消失；③打野托管 2039 未触发；④出征面板无目标时仍不发 1326/982。
- 测试：新增 `test_search_map_entity_recommends_monsters_and_req_level`（1042 请求解析→1043 position/entityId 与推荐怪一致、reqLevel 按战力计算、entityArray 4 只怪、弱队 reqLevel=0、空 body 可回）；`test_hero_hunt.py` 30 项；全量 **102 项**。

## 42. Round 44（2026-12-28）：打野怪物“可见可点”实机落地 + 出征面板卡点定位

监督验收（Round 41 e06ef86）要求：每项至少一个可验证进展；打野可把怪物临时放到主城镜头内直接点怪；奖池预览用官方只读抓包/Frida 正确入口；清单口径统一。

### 42.1 清单口径（已在 Round 43 修正并延续）
- `docs/official-parity-checklist.md` 当前：页眉/页脚 Round 44、单测 **103 项**；D6 ⚠️（活动池完成、赛季卡包未闭环）；G8 已更新 `lordEnergyInfo(4)` 已下发体力 100；I1=103 项、I2 截图 1–152、I3 文档同步；含 §N 入口盘点、§O 完整玩法模式覆盖、§P/§Q 实机记录。

### 42.2 打野：怪物可见可点（本轮落地）
- 根因补齐：Round 43 修 `proto_MonsterAttr` confId/belongCityId=field8/10；本轮发现官方 994 怪物还带 `troopComponent(205)`，`world.build_monster_world_entity` 新增 `_monster_troop_attr`（heroes{7}/mainHeroId=7/soldiers{102002001:300}/monsterConfId=confId/dressUpAttr{}）+ message(205)。
- 测试场景：`world.py` 新增 `CFDG_HUNT_NEAR_CITY=1` → 第 1 只普通蛮族(conf12,Lv15) 临时刷新到主城镜头内 (261500,266650)；默认世界/单测不受影响；`hero_hunt.monster_spawns` 跟随 `world.DEFAULT_MONSTERS`。
- 实机（server 以 env 重启 + client 重开）：世界地图主城左侧出现蛮族小队+绿色等级标记（图 150）；**点击怪物** → `MapFloatUI_Monster` 面板：普通蛮族/枪兵/描述/奖励预览/顶部“攻击 8”体力（图 151）；点“攻击” → `Menu_MarchFloat` 出征面板（孙武队、1,749/24,000 兵、体力 50+50、出征按钮，图 152）。
- **新卡点**：点攻击后 `ListItem_MarchFloatTeam.lua:74 nil cfg`、`Menu_MarchFloat.lua:604 nil cfg`、`Menu_MarchFloat.lua:950 nil teamData`；队伍栏显示“1 空闲编队/复活中”，点“出征”无 C2S → 未捕捉 990/1326/982。推测 `proto_PresetTeam`/队伍配置缺字段（cfg 为编队/队伍配置，teamData 为空）；下一轮修 `_preset_team`/队伍数据后重试完整链路。
- 说明：奖池预览（D8）本轮未继续；上轮已确认 1042/1043 搜索链路与 reqLevel=30，但“当前最高可挑战”文本仍空，待继续找绑定字段（候选 2039 ForecastAutoFightMonster / RootAttr）。
- 测试：`test_hero_hunt.py` 31 项（新增怪物 attr/troop 断言）；全量 **103 项** 全绿。

## 43. Round 45（2026-12-28）：D7 计数字义/条目去重修复 + 补丁口径确认

监督验收（8b13f1d）要求：①计费/次数显示对齐、核对 6 条重复条目；②高级招募 2000/5 连与 10 连实机入口、选池 2644/2645 实机；③客户端配置补丁口径（能否由服务端/CDN 提供官方 hotfix replace 表或切官方 story）；④清单口径统一、D7 改 ⚠️。

- **计数字义（实机反推）**：`剩余招募次数 a/b`：`b = recruitSeason.totalCount`（总上限常量），`a = b - recruitLimit.poolTotal[pool]`；`剩余免费普通招募次数 = recruitSeason.freeTimes`。之前把 totalCount 递减下发导致 b 渐小、a 出现 -1（-1/5）。修正 `build_recruit_season`：`totalCount=cfg.totalCount` 常量、`freeTimes=cfg.freeTimes-usedFree`。实机复测显示 **4/10**（cap10 - poolTotal6），不再负数（图 154）。单测更新（抽后 totalCount 仍 20）。
- **重复条目**：1288 field7/field8 与 `recruitPackageInfo(42)` 是自选卡包流程，默认关闭（env `CFDG_SEASON_PACKAGE_SELECT=1` 才开，测试用同开关）。实机新状态赛季条目 **6→3**（问鼎卡包/群雄卡包/割据卡包，图 153）；**选中态仍 4 条**（多一条群雄）待续修。
- **口径**：D7 改 ⚠️；D6/D7 关系写明；依赖 story-1004 客户端表补丁（追加 201–203）不算纯服务端完成；CDN/hotfix replace 表或切官方 story 方案未验证（story 65535 尝试进修复弹窗已回滚）。
- **未闭环**：高级招募 2000/5 连与 10 连实机（快速招募点击无反应）、选池确定 2644/2645 实机、选中态重复条目、补丁替代方案。
- **测试**：103 项全绿。

## 44. Round 46（2026-12-28）：打野截图纠偏 + “当前最高可挑战”候选实测排除 + 打野托管实证

监督验收（4284249）要求：147/148 未见可辨认怪物须改名或补真图；不要再猜 reqLevel，需查 1043 与客户端真实绑定；“打野托管”是否发 2039 需实测；继续 G3/D14 实机闭环。

- **截图改名**：147 → `147-world-map-resource-lands-no-monsters-yet.png`（历史图说明写清）；Round 44 的 150–152 才是真正含怪物与点怪/出征面板的实机截图。
- **“当前最高可挑战:”实测排除**：①`1043.reqLevel=30` 已发（610B）仍空白；②`sceneUserAttr.monsterInfo(27 proto_PlayerMonsterInfo).commonMonster.curMaxLevel=30` 已发仍空白；③`userAttr.worldInfo(6).monsterLevel=30` 已发仍空白（官方 552 worldInfo 确有该字段）。三者均实测排除，不再盲猜；真正绑定字段待官方只读抓包/静态反查。
- **打野托管实测**：点“打野托管”→ 打开 `Menu_MarchFloat`（与点怪→攻击同一面板），同样报 `ListItem_MarchFloatTeam.lua:74 cfg nil`/`Menu_MarchFloat.lua:604 cfg nil`/`:950 teamData nil`；**未发 2039**。故 2039/2051 并行链路需先修 `Menu_MarchFloat` 队伍数据。
- **PresetTeamUnit 编码实验（失败已回退）**：按 registry 重排 `_preset_team`（field3 name、field6 soldierId、field8/9/10 flags、去 field13/加 field16）后，实机队伍栏由“1 孙武/曹操/腓力四世 + 1,749/24,000”变“1 空闲编队/复活中/00:00”→ 判定该 schema 与客户端实际不符，已回退兼容编码（保留新 1423 解析/单测）。`cfg/teamData nil` 根因仍未定位（需对照官方 `sceneUserAttr.presetTeam` 原始字节；官方 552_004 只含 userAttr，无 sceneUserAttr）。
- 测试：103 项全绿（新增 worldInfo.monsterLevel、sceneUserAttr.monsterInfo 断言）。

## 45. Round 47（2026-12-28）：官方 sceneUserAttr 对齐 + “当前最高可挑战”候选继续排除

- 官方 552_003 的 sceneUserAttr 含 monsterInfo(27)、userSearchMonsterInfo(37)、presetTeam、userSearchResourceInfo 等；本轮对齐下发 monsterInfo(27 commonMonster.curMaxLevel=30) 与 userSearchMonsterInfo(37 {10102,30,102,1})，并补 userAttr.worldInfo(6).monsterLevel=30。
- 实测（重启+打开打野面板+搜索 1042→1043 775B+重开面板）：**“当前最高可挑战:”仍空白** → 与 1043.reqLevel 一并排除共 4 类候选；真正绑定字段待官方只读抓包 diff。
- 打野：搜索后镜头移动可见怪（图 156）；怪物可点、点怪面板、攻击/打野托管→Menu_MarchFloat（cfg/teamData nil 仍卡、出征无 C2S）；G3/D14 ⚠️。D8/D11/D12 本轮仍未推进。
- 测试：103 项全绿（新增 worldInfo/monsterInfo/userSearchMonsterInfo 断言）。注意单测须在未设置 CFDG_HUNT_NEAR_CITY 的干净环境运行。

## 46. Round 48（2026-12-28）：D7 选中态重复条目排查（未修复）

- 监督验收（3d118d6）要求：修选中态重复并给选中态截图+测试；核对官方是否真有高级招募 2000/5 连/10 连；选池 2644 实机；CDN 补丁；D8 必须兑现。
- 本轮实测：下发 `recruitSeason` 变体 A（poolId=0, packageId=10201, selectPools=[201,202,203], freeTimes=0, totalCount=10）与变体 B（poolId=0, packageId=10203, selectPools=[203]）后，选中态左侧仍 4 条（群雄重复）→ 排除 poolId/packageId/selectPools 三个变量；与 3 条状态（r270_a）差异剩 freeTimes/totalCount/poolTotal/extroInfo.poolId。需要官方选中态只读抓包继续。
- 未完成：选中态重复（未修）、高级招募官方能力核对（未做）、选池 2644 实机（未通）、CDN/hotfix 补丁（未验）、D8 奖池预览（零进展）。
- 测试 103 项全绿（测试更新：state 记录 poolId/usedTotal；下发 poolId 恒 0；selected 时 packageId/selectPools 取所选池）。

## 47. Round 49（2026-12-28）：presetTeam 对齐官方 552_003（teamCnt=1 生效；cfg nil 仍未解）

- 监督验收（6280450/aa53d81）给出现成官方 `552_003.json` sceneUserAttr 样本；本轮据此做最小变更：`_preset_team` 过滤空队、`teamCnt=1`、字段 1/3/5/6/7/8/9/10/11/12/15/16/17（自动回城=1 等）。
- 实机：出征面板队伍槽 4→2 格（teamCnt 生效）；但队伍仍“1 空闲编队/复活中/00:00”，`ListItem_MarchFloatTeam:74 cfg nil`、`Menu_MarchFloat:604 cfg nil`、`:950 teamData nil` 仍在（图 158）。teamCnt 不是唯一根因。
- 仍未推进：高级招募官方能力、选池 2644 实机、CDN 补丁、D7 选中态重复、D8 奖池预览。G3/D14 ⚠️、D7 ⚠️。
- 测试 103 项全绿（presetTeam 断言更新为 teamCnt=1/官方字段布局）。注：单测须在干净环境（不设 CFDG_HUNT_NEAR_CITY）。

## 48. Round 50（2026-12-28）：D7 选中态重复——单变量实验 A/B（均回退，未修好）

- 监督验收（46b2cc0）建议：选中态把当前赛季池从 field5 移除，看是否 3 条。
- 实验 A（skip 已选池 field5，其它不动）：实机 4 条“群雄/问鼎/割据/割据”——重复从群雄变割据，未减少 → 假设“当前池在 field5 重复渲染”不成立。
- 实验 B（field1 仅 17 活动池 + field5 2 条）：实机仅 1 条“割据卡包”（无活动标签）→ field1 含 201-203 是赛季条目正常渲染的必要条件。
- 已回退两实验。选中态多出条目的来源仍未定位；下一步查 recruitLimit/extroInfo/recruitSeason 差异或官方选中态抓包。D7 ⚠️。
- 未完成：高级招募官方能力核对、选池 2644 实机、CDN 补丁、官方同值 level=3 复测、D8（连续零进展）。
- 测试 103 项全绿。

### 48.1 附带真实修复：10 连 featured 保底失效
- 新增赛季卡包测试偶发失败（10 连未触发 featured 保底）：根因 `_ensure_card(p, featured)` 在 featured 已拥有时改送其它未拥有英雄；改为 `pulls[0]=[_apply_hero_card(p, featured)]`（未拥有→英雄卡；已拥有→信物 19000+id）。测试改为从 493 回包 pulls 判断。连续 8 次全量 103 项稳定 OK。

## 49. Round 51（2026-12-28）：presetTeam S2C 修复成功 + 1182 ChangeEntityAction 真实出征 C2S

- 监督纠错：sceneUserAttr.presetTeam 用 S2C proto_PresetTeamUnit（2 name/8 soldierId/9 autoUse/10 autoAdd/12 autoReturnHome/14 unAssemble/22 teamType）；C2S PresetTeamUnit 才用 3/6/8/9/10。已按 S2C 重写 `_preset_team`，并把旧档 team1 的 `soldier_id:0, hero_owner_uids:[101001003]` 迁移为 `soldierId=101001003`、清空 heroOwnerUid。
- 实机：出征面板正常（见图 161），无 cfg/teamData nil、无复活中、无 _t 错位。
- 实机包序列：1326→1327 forecast-monster(80B)；出征确认链（风险提示→强行出征→舰船装配提醒→坚持出征）→ **1182 ChangeEntityAction_C2S**（actionType=2,target=9100000000,presetTeam=1），不是 982/159。已实现 1182→1183 resultList；客户端关闭弹窗回地图但未发 982，怪物未消失/无奖励。
- 下一步：1182 上接打野真实结算与通知推送，或核对 1183 期望字段。G3/D14 ⚠️；D8/D7 未推进；103 项全绿。

## 50. Round 52（2026-12-28）：D8 奖池预览专项（未达 A/B）

- 按监督指令本轮只做 D8。证据：`analysis/d8_evidence.md`。
- 事实：①点击“奖池预览”稳定报 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn nil (field 'milestoneInfo')`；②server.log 对照点击前后无新 C2S；③全量 proto 中 milestoneInfo 仅 userAttr.62（已下发 19 条 challengeInfo、552 正常）；④Frida attach 后数秒 SIGSEGV @0xdead1007（反调试），347 模块无 lua 模块；⑤脚本/chunk 名在混淆 tba（12 字节重复块，未解）。
- 未达到 A（修复）或完整 B（确切根因）：milestoneInfo 真实对象仍未知。D7/G3/D14 未动；103 项测试全绿。

## 51. Round 53（2026-12-28）：打野全链路实机闭环

- 按监督语义：1182 是最终攻击提交（非 982/159）；1183.resultList.entityId 改为真实 march id（非怪物 id），复用 hero_hunt.resolve_hunt 结算并按真实顺序推送 1028/994/1415/552。
- 实机（09:32:40）：1182 → HeroHunt WIN entity=9100000000 conf12 Lv15 exp=300；heroes 14/18 20→21、16 15→16；items 2020×500/2021×500/7003×10（首胜 100/100/5）；copper +1500；march=9700773874931。推送 1183(35B)/1028(80B)/994(delete 9100000000)/1415(52)/552(6281B)；客户端弹“恭喜获得”（图 165）→确认后地图怪物消失、铜币 +1500（图 166）；logcat 无 Lua 报错。
- G3/D14 ✅；G4/G5（真实行军动画/战报）未做；`CFDG_HUNT_NEAR_CITY` 仅场景。新增 1182 集成测试（104 项全绿）。

## 52. Round 54（2026-12-28）：D8 专项——官方 milestoneInfo 逐字段复刻仍 nil

- 按监督步骤 1：精确复刻官方 552_004 milestoneInfo（18 challengeInfo：IDs 1-14,40,41,50,51、映射 40/41→7、50/51→13、challenge14 cond187 confVal3；16 allianceChallengeInfo 101-113/129/135/139；readMilestoneId=0；zoneChallengeCanClaimRewardCount=14），与官方逐字段对比完全一致。
- 实机重启后点击“奖池预览”仍报原错误（09:36:24），点击前后无 C2S → 排除“形状不一致”。
- 启动官方登录 S2C 差集分析：官方有 2594/1890/634/182/1535/770/682/1336/1914/2893/1446/1325/1379/1691 等本地未实现/未下发消息；1379 为 56KB 活动配置清单；682/770/634/2594/1890 待解码。下一步逐条解码补齐并实机验证。
- 未达 A/B；104 项测试全绿。

## 53. Round 57（2026-12-28）：D8 根因修复（MilestoneNtf 682）+ D14 英雄面板证据 + G3 拆分

- 用 root 只读 `/proc/<pid>/mem` 抓取客户端 Lua 堆（1GB），解析 165 个 Proto：`Menu_HeroLotteryMain_UGUI:2679 OnClickRewardBtn` 常量表为 `mgr / milestone / GetMilestoneHeroLevel / playerBaseInfo / milestoneInfo / milestoneId / HeroLotteryUtil / ShowLotterRewardView / showCfg / id`，实际读取 `mgr.playerBaseInfo.milestoneInfo.milestoneId`；`mgr.playerBaseInfo.milestoneInfo` 含客户端字段 `milestoneId/timeline/milestoneState/heroInitLevel`，由 `PlayerBaseInfoMgr.OnMilestoneNtf` 收到 MilestoneNtf 初始化。
- 官方登录抓包 682 gbody 首条 556B 解码为 `MilestoneNtf{milestoneId:14, timeline:16, milestoneState:1, heroInitLevel:44}`，与客户端所需字段完全吻合；本地从未下发 → nil。
- 修复：`player_data.build_milestone_ntf()` 复刻该 556B（与官方逐字节一致）；登录 552 后下发 682；开招募页 1287 先补发 682 再回 1288（仅登录下发实测会被清掉/丢失）。
- 实机：10:07:32 开招募页 → 10:07:41 `Open stack UI, UIName: Menu_HeroLotteryReward`，无 milestoneInfo 报错（图 168/169）；D8 ✅（列表条目为空列为后续外观项）。
- D14：补英雄面板图 170 曹操 21 级 / 171 孙武 21 级 / 172 腓力四世 16 级；背包存档 2020=600/2021=600/7003=15；缺背包 UI 截图，D14 暂 ⚠️。G3 拆 G3a ✅ / G3b ⚠️；D7 ⚠️。测试 105 项全绿。

## 54. Round 58（2026-12-28）：D8 A 复核 + D14 背包 UI 入口尝试

- 本轮监督意见针对 `88b955e`（Round 54）的 D8 第 2/3 步，但 Round 57（`32d3230`）已以 **A** 修复：根因缺 `MilestoneNtf(682)`（`mgr.playerBaseInfo.milestoneInfo` 来源，非 `userAttr.milestoneInfo`），官方 682 首条 556B 逐字节复刻并在登录+开招募页下发；实机 10:07:41 打开 `Menu_HeroLotteryReward`，无 milestoneInfo 报错（图 168/169）。故无需再解码 682/770/634/2594/1890 或走 Frida spawn/tba 解密。
- 打野证据补齐：英雄面板图 170–172（曹操/孙武 21 级、腓力四世 16 级）；背包数量 2020=600/2021=600/7003=15（玩家存档 + 奖励弹窗图 165）。
- Round 58 尝试从主城/君主信息/更多玩法/商城入口打开背包 UI，未定位到入口（商城点击实际进入 EventList/新君专属）；背包 UI 截图仍缺，D14 保持 ⚠️；G3a ✅ / G3b ⚠️；D7 ⚠️。测试 105 项全绿。

## 55. Round 59（2026-12-28）：D8b 奖池预览列表真实渲染（D8a/D8b ✅；D8c ⚠️）

- 反汇编 mem5：`ShowLotterRewardView`→`GetAllRewardIdByType`→`RequestGetHeroRecruitPoolPreview`（1338/1337）；`Menu_HeroLotteryReward` 默认视图遍历 `allRewardId` 并 `GetRewardConfigByID(id)→item→GetItemConfDataById` 按 Hero/HeroSkillItem/Common 分类渲染 `Pan_HeroLotteryRewardCell`。
- 旧 1337 存根导致 `allRewardId` 空 → 空列表。修复：`hero_recruit.py` 内嵌 story-1004 `HeroRecruitTotalPool_1_replace` 分组奖励 ID（1001:55,1002:2,1003:6,1004:42,1005:4,1006:48,1007:8），按 `HeroRecruitGeneralPool.f50` 映射；600/201/202/203 回退 1001（55）。1337 返回 repeated PackageInfo{packageId=rewardId,sequence}。
- 实机：600 万里江山英雄/技能列表（图 173/174）、203 群雄卡包（图 175）、201 问鼎卡包（图 176）；无 Lua 报错。D8a/D8b ✅；D8c 内容准确性 ⚠️（Round 61 按监督意见拆分）。
- 已知近似：无官方 1337 抓包，600/201-203 为回退组非专属；D14 ⚠️（缺背包 UI）、G3b ⚠️、D7 ⚠️；测试 106 项全绿。

## 56. Round 60（2026-12-28）：D14 收口（背包 UI 实机）

- 入口定位：`Hud_Common_Bottom.lua` `ShowStackUI(UIName.Menu_Package)`；主城右下展开箭头→背包。
- 背包总览（图 177）+ 详情：2020 技术点数 600/600（图 178）、2021 文化点数 600/600（图 179）、7003 1帝国币 15/15（图 180）；与存档/结算一致。
- D14 标 ✅；G3b ⚠️（默认世界/“当前最高可挑战”）；D7 ⚠️；测试 106 项全绿。

## 57. Round 61（2026-12-28）：G3b——1056→1057 网格信息修复「当前最高可挑战」+ 默认世界搜索定位

- 根因（mem6 反汇编 `PopupBox_Search`）：标签 `m_PanNormalLabHint` 只在 `RefreshSlider` 写（`Text_Monster_Atk_Level_Max`="{0}级"）；`RefreshMaxSearchLevel` 先看 `GetCurMaxMonsterLevel()`，为 0 则清空标签并 return；它依赖 `outsideMap.maxMonsterLevelInMap`。客户端进世界/开面板前发 `1056 BatchGetGridPointInfo_C2S_Msg`，旧服务端通用空回包 `1057`（21B）→ outsideMap 无数据 → 空白/滑条锁死。
- 修复：`world.build_grid_point_info_response()` 回 `1057`（回显请求格+belongCityId=200380+belongProvinceConfId=10+maxMonsterLevel+maxResourceLevel=15）；`game_logic.py` 1056 分支；`player_data._monster_max_level`/`hero_hunt.build_search_response` 支持 `CFDG_MONSTER_MAX_LEVEL`。
- 实机（官方同值 3，hunt_state={}）：10:54:00 `1056→1057 maxMonsterLevel=3`；图 181「当前最高可挑战：3级」「搜索等级 3/3级」；10:54:16 1042→1043(775B)→镜头 (1304,1337)+攻击面板（图 182）。
- 实机（默认 30）：10:56:13 `1056→1057 maxMonsterLevel=30`；图 183「30级/30/30级」；图 184 定位。
- D8 拆分为 D8a ✅ / D8b ✅ / D8c ⚠️（600/201/202/203 回退 group 1001；概率详情/已有数量未验）；D14 ✅；G3b-kill（默认世界完整击杀）⚠️；D7 ⚠️。新增 2 项单测，**108 项全绿**。

## 58. Round 62（2026-12-28）：D8c 缺组奖池专属预览 + 抽取一致（自建映射；D8c 仍 ⚠️）

- 配置：TotalPool_1_replace 仅 group 1001..1007，600/201/202/203 无分组；AdvancedHeroRecruitPool.pbin 67 奖励包（10 英雄 + 57 技能，权重/档位）为真实可读配置；featured 英雄取 GeneralPool.f16（52 芈月/19 大流士/20 李舜臣/21 亚瑟王）。
- 实现：`_missing_group_reward_ids`：featured + 10 英雄 + 分档技能（600/201 57、202 51、203 45；600=68、201=68、202=62、203=56 个奖励包）；`_draw_pool_specific` 与预览共用列表（10% featured；其余按 Advanced 权重：英雄→卡/信物、技能包→2000n 道具）；5 连保底 `_ensure_card(allowed=_pool_hero_ids)`、10 连保底 featured 均落在预览内；有分组池（1/2/3/5/6/7/17/18）不变。
- 测试：`RecruitPreviewTests` 更新 + 新增 `RecruitPoolPreviewContentTests`（预览互异/featured/分层；300 次单抽 + 5/10 连结果全部可映射回预览）→ **110 项全绿**。
- 实机：1337 长度 565/565/517/469B；图 185（600 芈月首位）、186（显示已有数量：贞德/影武者/凯撒/亨利 拥有1）、187（600 技能）；188（203 亚瑟王）；189（201 大流士一世）；190（202 李舜臣）；191/192（202/203 技能）；无 Lua 报错。
- 如实：官方 1337/分组不可得→自建映射（不能称官方同池一致）；「概率详情」点击无弹窗（`cfg.probabilityDesc` 本地池行缺失/仅 600 f39 规则文本），待确认数据源 → D8c 仍 ⚠️。D14 ✅；G3b 搜索定位/等级显示 ✅（Round 61）；G3b-kill ⚠️；D7 ⚠️。

## 59. Round 63（2026-12-28）：G3b-kill 默认世界完整击杀实机闭环

- 默认世界搜索定位 9100000001（Lv30/conf211）：11:18:45 `1326→1327(81B)` → `Menu_MarchFloat`（图 194）→ `PopupBox_MarchConfirm` 风险提示（图 195）→ `PopupBox_Common2_h` 舰船提醒（图 196）→「坚持出征」→ 11:19:22.379 `1182`（target=9100000001）→ `HeroHunt WIN conf=211 Lv30 exp=600`（14/18 21→23、16 16→18）→ `1183(36B)`/`1028(82B)`/`994(24B delete)`/`1415(277B,52)`/`552(6375B)` → `PopupBox_GetItem2` 奖励弹窗（图 197）→ 确认后怪消失、铜币 21.6万→21.9万（+3000，图 198）。
- 存档：2020/2021=1300、7003=55；`hunt_state` kills `{211:1}` / dead `9100000001`。
- **G3b / G3b-kill ✅**；G4/G5 真实行军/战报仍 ⚠️；D8c ⚠️（自建映射✅/官方对照+概率详情⚠️）；D7 ⚠️；110 项全绿。

## 60. Round 64（2026-12-28）：D7——1379 热更解除客户端表补丁依赖 + 赛季条目去重 + 5/10 连确认

- 热更：`ActivityConfigureUpdateConfData` 可热更 `HeroRecruitGeneralPool.pbin→_replace`；官方 1379 为 CDN `notify`（SyncSessionNotify）而客户端同时支持内联 `configures{filename,checksum,content}`。试错确认：filename 短名 `HeroRecruitGeneralPool_replace.pbin`、content=`lz4.block(store_size=False)`、checksum=md5(raw)；写 overlay `res/cfg/protobuf/cfg/pbin_story/data_story_1004/`（55546B/118 行，`update finish`）。服务端 `server/hotfix/…` + 登录回复附带 1379（`game_logic.build_recruit_hotfix_ntf`）。主配置保持原始 115 行（md5 a0971fab…）未改；清空 overlay + 重启登录 → 图 204/205 正常 3 赛季卡包；无热更回落“周年限定·周瑜”（图 203）。
- 去重：field5 SeasonCardInfo singular 语义修正（on_shelf 单条 + field1 其余 2 赛季池）→ 实机 3 条（图 199），选池页 398/20 技能点（图 200–202）；单测更新。
- 5/10 连：反汇编确认赛季页隐藏五连(right)/十连(3)按钮，仅单抽 398 + “每10次必赠传奇”累计保底；492 的 5/10 连服务端支持仍由单测覆盖。
- 2644 选池实机未触发（env 下无弹窗/无 2644，图 206）；D7 仍 ⚠️。测试 110 项全绿。

## 61. Round 65（2026-12-28）：D7——高级招募 5 连实机通过 + 2644 选池弹窗已能打开（确定灰显待解）

- 高级招募 5 连：千机绝妙 pool 7，点「高级招募 928」（图 211）→ `PopupBox_CommonDiamondConfirm_UGUI`（图 212）→ 确定 → 服务端 `11:57:18 492` → `RecruitHero pool=7 x5 free=False spentSilver=928 newHeroes=[7,9]` → `S2C 493 (108 bytes)`；客户端 `PopupBox_NewHeroN`/`Menu_HeroLotteryVideo` → `PopupBox_HeroLotteryShowReward` 结果页：项楚、花木兰（5 星新英雄）、获得技能点 50（图 213）；存档 `coins['15']` 999999999→999999071（-928）、`poolTotal['7']=5`、`poolDaily['7']=5`。
- 2644 选池弹窗：根因为存档 `season.selected=true,poolId=203`（R53 遗留）使 1288 field7/8 为空；重置为未选池后 1288 为 391B（field7=3/field8=3）→ 3 条 SelectPackage 条目（图 207/208）→ 点「赛季问鼎」→ `Menu_HeroesRallyRemake`（图 209）；但“卡池选择 1/3”无选项、确定灰显无响应、无 2644 C2S/2645（图 210）。
- `_season_package_select_enabled()`：env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag`；默认关；flag 可免重启实时生效。测试 110 项全绿（无新增）。
- 残留：弹窗数据源/确定启用条件待查（新内存 dump）；高级招募 10 连实机未核对；D7 仍 ⚠️。

## 62. Round 66（2026-12-28）：D7——2644→2645 选池实机打通 + 配置热更 totalSelectCnt=1（自建规则）

- 新内存 dump（弹窗打开时，base 0x3836c000000）反汇编 `Menu_HeroesRallyRemake`：`InitUIWithParam` 取 `cfg=GetRecruitPoolPackageConfigByPoolPackageId(data.data)`、`selectIndex` 由 `cfg.defaultSelectPools` 初始化；`RefreshUI` 用 `cfg.poolInfo` 建列表、`m_LabNowNum=已选数`、`m_LabNextNum=cfg.totalSelectCnt`、`m_Btn:SetEnable(已选数 >= totalSelectCnt)`。本地配置 10201–10203：poolInfo=[201]、default=[201]、totalSelectCnt=3 → 弹窗 1/3、确定灰显。
- 配置热更：1379 追加 `RecruitPoolPackageConfig_replace.pbin`（仅三行 totalSelectCnt 3→1，其余 11 行不变）；1379 43272→49715B，客户端写 2 个 overlay。热更后弹窗 1/1、确定高亮（图 217）。
- 实机（默认无 flag）：1288 390B → 6 条列表（图 214）→ 点「赛季割据」→ 弹窗（图 215）→ 确定 → `2644 body=7 08da4f1202ca01` → `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `2645 (25 bytes)` → 1288 300B → 3 条赛季卡包（图 216）；存档 season 选中 202。
- 选池流程默认开启（env=0 可关）；`test_protocol.py` 登录 1379 增加第二条 configure 断言；干净测试 110 项全绿。
- 残留：totalSelectCnt=1（自建规则）、未选池 6 条列表（自建规则）、高级招募 10 连实机、D8c ⚠️。

## 63. Round 67（2026-12-28）：D7 监督纠正（旧结论标注）+ 重登保持 + 10 连按钮脚本级结论

- 旧文档纠正：d7_evidence §5/§6、checklist D7 行 Round 64 句、§AI/§AH 历史记录标注“Round 64 旧状态，已被 Round 65/66 取代”；当前结论统一为 2644→2645 实机通过。
- 重登保持：`12:15:08 Login_C2S` → `12:16:04 1287` → `1288 (300 bytes)`；season selected=true/packageId=10202/poolId=202 保持；图 218/r609 3 条赛季卡包（割据选中页）。
- 10 连脚本级：`InitBtnUI` 0x3836eeb0d80 instr 12-15 无条件隐藏 `m_BtnLottery3`；全脚本 3 处引用、无 `SetVisible(true)`；可见 `m_BtnLotteryRight`（HRT_Five，5 连实机通过）；服务端 492 支持 10 连（单测）。→ 客户端无十连入口，D7 写明结论。
- 可选项呈现：图 215「必选」标签 + 1/1 + 确定可点；本地 poolInfo 缺卡片美术字段（2/3/4/7/8/9）→ 卡片不渲染，仅必选标签可见；不伪造，记 ⚠️ 残留。
- 结论：D7 ⚠️（功能链路已通，自建规则/美术待官方对照）；D8c ⚠️ 未变；测试 110 项全绿。

## 64. Round 68（2026-12-28）：G4 真实行军第一步——服务端计时行军→到达结算（打野）

- `hero_hunt`：pending march（`marches` 入库 hunt_state；`march_cost_time` 与 1327 costTime 共用；`start_attack_march` 登记不结算；`advance_due_marches` 到期结算）；`HuntStore.get` 恢复 marches。
- `game_logic` 1182：活怪 → `start_attack_march`，立即回 `1183 resultList{1:marchId,2:teamId,3:0}`；死亡/无英雄回退即时错误路径。`game.py`：tick 1s 唤醒条件加 `pending_march_count`，`_tick_once` 推通知帧并记 `tick: march ... arrived`。
- 单测 112 项全绿：1182 两阶段重写；新增 `TimedMarchTests` 2 项。
- 实机：12:23:17 1182 → `HeroMarch START(1182) march=9700773946101 target=9100000001 cost=12s` → 1183 (35B)；行军中怪物仍在、无可见实体/路线；12:23:30 tick 到达 won=True exp=600 copper=3000；12:23:33 客户端奖励弹窗；确认后怪消失、铜币 22.2万；存档 heroes 25/25/20、items 2020=2000/2021=2000/7003=95、hunt_state kills/dead/marches[]。
- 结论：G4 ❌→⚠️（计时/到达结算已实机；客户端行军实体/路线/动画、撤回 533/回城、982 其它 action 未做）；G3b/G3b-kill 复验 ✅；G5/D7/D8c 未变。

## 65. Round 69（2026-12-28）：D11a 英雄经验自动升级实机（D11b 仅单测，Round 71 拆分纠正）+ D12 技能升级弹窗定位

- D11 实机 before/after：英雄面板 before 曹操/孙武 25、腓力 20（图 226）；重置 hunt_state + 拖动地图触发 994 full=53/1415 → 二次计时打野（12:28:03 1182 → HeroMarch march=9700773909111 cost=12s → 12:28:15 tick arrived exp=600 copper=3000 → 12:28:19 奖励弹窗）→ after 曹操/孙武 27、腓力 22；领兵 10000→10800、武力 185→195、守备 203.5→214.5、谋略 166.5→175.5、摧城 92.5→97.5（图 227）；存档 heroes 27/27/22、items 2020/2021=2700、7003=135、coins['2']=225805。D11a ⚠️→✅（经验满自动升级）；D11b（248/6007 材料升级、AddHeroExp 2897 手动入口）保持 ⚠️（仅单测/无客户端入口实机；Round 71 拆分纠正）。
- D12：英雄面板技能“对酒当歌” → `PopupBox_HeroSkillLevelUp`（图 228：技能详情，怒气消耗 400.0、谋略加成 630.00%）；未见升级按钮，滑动/箭头点击无 1024/1025 C2S → 仍 ⚠️。
- 运维注：清 hunt_state 后需触发 UpdatePlayerView（拖地图/重进世界）或重启客户端重推 994 full+1415。
- 无代码改动；测试 112 项全绿。D7/G4/G5/D8c 未变。

## 66. Round 70（2026-12-28）：G4 客户端可见行军部队实体·第一版（WET_Army）+ G3b-kill 行纠正

- G3b-kill 行：按监督意见补“Round 63 为旧即时结算（划除保留历史）；Round 68 起 1182 先登记 12s 行军、到达后结算，复验图 219–225；Round 69 再次复验图 226/227”，避免旧流程当现行行为。
- WET_Army 实体：`world.build_march_world_entity`（WET_Army=4/MS_Moving=1；army 组件 4 + position 206；moveAttr/pathPoint/startTick/endTick/combatAttr/presetTeamId/posAttr）；1182 → 1183 + 994(full=54+march) + 1415(54+march)；到达 tick 追加 994 deleteInfo[marchId]；env CFDG_MARCH_ENTITY=0 可关。单测 112 项全绿。
- 实机：12:35:32、12:38:18 两次打野行军中世界地图出现部队 BattleHead（头像+“备军”+“前往驾乘中”，图 229–231）；到达 12:38:30 tick 结算→12:38:33 奖励弹窗（图 232）→确认后部队与怪物消失、铜币 23.1万（图 233）。
- 残留：`OutsideNormalArmyEntity.lua:1419 combatAttr nil` Lua 报错（补 army.combatAttr 后仍报）；铭牌占位（简玩家名称七个字/100K/x2）；停在目标点无路线/移动插值；撤回 533/回城、982 其它 action 未做。G4 保持 ⚠️；G5/D7/D8c 未变。

## 67. Round 71（2026-12-28）：D11 拆分纠正 + G4 mem8 定位/修复 combatAttr（Lua 报错消除；可见性待查）

- D11 拆分：D11a 经验自动升级 ✅（图 226/227、日志 exp=600、存档 heroes 27/27/22）；D11b 材料/手动升级（HeroLevelUp 248/6007、AddHeroExp 2897）⚠️ 仅后台+单测、本地无经验道具、面板无手动入口，无实机证据；清单/证据/README/更新记录同步。
- G4：`CFDG_HUNT_MARCH_SECONDS=120` 下抓 mem8（base 0x4885c000000，行军 march=9700773957291 期间）；反汇编 `OutsideNormalArmyEntity.OnRefresh_combatState` 与 `OutsideArmyDataBase.RefreshByEntityAttr`：combatAttr 来自组件 ECT_Common_BaseCombat=201（proto_CombatAttr），非 army(4) 内字段。WET_Army 实体补 201 baseCombat、205 troop（真实主将/士兵）、207 move 后实机 12:46:16.912 1182 → march=9700773939121 cost=12s → 12:46:29.027 tick arrived → 12:46:32 奖励；`combatAttr nil`/BattleHead Lua 报错全部消失；但行军中 r670 未见部队头像（可见性/位置条件待对照定位）。G4 保持 ⚠️；G5/D7/D8c 未变；测试 112 项全绿。

## 68. Round 72（2026-12-28）：G4 对照实验（201+205、去 207）→ BattleHead 可见+真实玩家名，Lua 报错消除

- 实验：WET_Army compat 保留 4 army + 201 baseCombat + 205 troop + 206 position，去掉 207 move；单测 112 项全绿。
- 实机：12:50:26.339 1182 → HeroMarch START march=9700773933391 cost=12s → ENTITY push；r681（+3s，图 236）BattleHead 头像 + 真实名“本地领主”，无 combatAttr/BattleHead 报错（仅既有 COCRaidMgr）；r682（+8s，图 237）头像不再显示；12:50:39.339 tick arrived won exp=600 copper=3000 → 12:50:42.612 奖励弹窗 → 确认后 r684（图 238）怪+部队消失，heroes 30/30/30、coins['2']=237805。
- 残留：头像可见性短暂/间歇、无路线/移动插值/行军文案、撤回 533/回城、982 其它 action；G4 保持 ⚠️；G5/D7/D8c 未变。

## 69. Round 73（2026-12-28）：F3/G5 战报详情“详情对比”真实 UI 打通（846→847 + 1471）

- 研究：MailDataCenter.GetBattleDetailReport → RequestGetBattleReport 发 846 `{zoneId=1,subReportId=1}`；`_OnBattleReportDetailNtf` 处理 1471（subReport.leftSide/rightSide → m_BattleDetailInfo；hasMore 续拉）；新消息 2782/2783 由 m_UseNewDetailMsg 控制。
- 实现：`player_data.build_battle_report_detail`（847/2783 + 1471；PlayerBattleReportStatistic 我方 join1500/kill560/die61/serious56/minor57/left1326、敌方 join1600/kill61/die560/serious520/minor520/left0；BattleReportTeamPerformance 含 soldierResults/heroInfo/profiles/uid/battleTimeMs；两端显式 heroInfo）；`game_logic` 846/2782 → 847/2783 + 1471。单测 `test_battle_report_detail.py` 2 项（114 项全绿）。
- 实机：12:55:13 首次捕获 846 body=8 0a06180108012000（修复前 generic-empty → reply error 无 UI）；12:58:18 打开 PopupBox_MailBattleAssemblyDetail 但 heroInfo nil（模板占位）；13:02:18 两端 heroInfo → 847(84B)+1471(357B)，UI 正常：图 239（英雄配置 孙武30/孙武30/曹操30，敌方无英雄）、图 240（数据统计 总伤 30000×3/普攻 22000/武力 8000/谋略 2000），战斗时长 00:00:42。
- 残留：reply error 日志仍出现（UI 已打开）、技能详情/部队加成页签未验收、伤害为自建分配、MVP/兵力曲线/多子报告/观战未做；F3 ❌→⚠️；G5 仍 ⚠️。

## 70. Round 74（2026-12-28）：G4 BattleHead 持续可见 + 白色行军路线（CS_Fighting + enemyEntityId）

- 时序复核：设备时间打点确认 combatState=0 时名牌仅数秒（13:06:28.198 march=9700773951981 cost=12s；r710 +3.1s 可见 → r712 +8.1s 已消失，仍在行军中）。
- 修正：world.build_march_world_entity 的 4 army.combatAttr(5) 与 201 baseCombat 设 proto_CombatAttr{6:CS_Fighting(1), 7:enemyEntityId=target, 10:firstEnemyEntityId=target}（无 207 move）；客户端 Fighting → CanShowBatttleHead → ArmyUIState.Battle，名牌不再计时隐藏。
- 实机：Run A 13:09:32.374 1182 → march=9700773893741 cost=12s → 13:09:44.653 tick arrived（exp=600 copper=3000）→ 13:09:47.913 奖励弹窗；r720(+9.1s)/r721(+10.1s) 与 Run B 13:12:08.146 1182 → march=9700773951471 → 13:12:20.938 tick arrived → 13:12:24.214 奖励弹窗 的 r731(+11.2s) 均见 BattleHead（头像+血条 1500+“本地领主”）+ 白色行军路线；到达后 r723 头像/路线消失、部队到达目标点；无 combatAttr/BattleHead Lua 报错。
- 残留：头部固定目标点无位置插值移动、白色直线路线未用 marchPathPoint、无“前往驾乘中”文案、早期 +1~+8s 未逐秒取证、撤回 533/回城/982 其它 action 未做；G4 保持 ⚠️；114 项测试全绿。

## 71. Round 75（2026-12-28）：F3/G5 战报详情修复（英雄重复/缺失 + reply error 清除 + 四页签验收）

- 英雄修复：`player_data._battle_side_performance` 的 `heroInfo` 改为 `mainHero=entries[0]` + `heros=entries[1:]`（不含 mainHero）；实机 13:16 英雄配置/数据统计均显示 **孙武/曹操/腓力四世**（与 player.heroes 14/18/16 一致），不再“孙武/孙武/曹操”。
- reply error：反汇编 `MailDataCenter.RequestGetBattleReport` 证实 847 回调校验 `m_CurIndexPackage == totalPartNum`，`_OnBattleReportDetailNtf` 收到 1471 才 +1；`game_logic` 改为先推 1471 再回 847/2783。实机 logcat 13:16:54 无 reply error，`GetBattleDetailReport index>>>0` → `_OnBattleReportDetailNtf>>>false` → `PopupBox_MailBattleAssemblyDetail`。
- 页签：技能详情（孙武/曹操/腓力四世列 vs 无英雄，技能行为空）、部队加成（队伍加成/兵种行蓝红条，兵种名/数值空）可切换；图 245–248。
- 测试 114 项全绿；F3/G5 仍 ⚠️；G4 保持 Round 74 状态 ⚠️。

## 72. Round 76（2026-12-28）：G4 207 ECT_Common_Move 插值实验（默认回退）+ 行军注册 marchInfo/armies

- 207 实验：`world.build_march_world_entity` 追加 207 `ECT_Common_Move`（完整 `pathPoint.coordPath` + `moveTickOffset`、targetInfo）；实机 13:23/13:26：3D 兵模型+选中环+橙色目标标记出现，但 BattleHead 隐藏、无白色路线、位置不变；endTick 外扩 1h 对照无效 → 默认 `CFDG_MARCH_MOVE_COMPONENT=0` 回退 R74；r770（13:33）验证 R74 BattleHead+路线仍正常。
- 点选部队：`Cant find army, entityId`；mem8 `ArmyDataUtil.GetArmiesData` → `sceneUserAttr.armies`；补 `userAttr.marchInfo(48)` + `sceneUserAttr.armies(4)`、1182 回复 [1183,552,994,1415]；实机 552 6740/6788B 下发但点选仍报错 → 撤回/回城 UI 不可达；RecallMarch 272/279、ReturnMarch 533/534 未实现（schema 缺失）。
- 取证：mem9（base 0x3de86000000）+ 客户端 Lua tba 175 文件（本地）；测试 114 项全绿；G4 仍 ⚠️；图 249–252。

## 73. Round 77（2026-12-28）：G4 tick 域修正（ms//20）+ 207 默认 → 部队沿路线移动/路线随动；撤回 1182 EA_Return 处理（单测）

- tick 域：客户端 gameTick=serverUTCTsInMs/20；服务端 epoch ms 导致永远移动中/进度负/位置固定；改 startTick/endTick=ms//20、moveTickOffset=[0,dur] tick、207 默认开、994 位置推送默认关。
- 实机：Run A 14:09 march=9700773876351 cost=12s：r820(+4.7s)/r823(+8.5s)/r825(+10.6s)/r827(到达) 部队+BattleHead 沿绿色虚线路线从右移到目标、路线随动/消失；到达 14:09:13.098 exp=600/copper=3000；Run B 默认 14:11 march=9700773949531：r830(+4.5s)→r834(+9.0s)→r838(到达) 复现；右上角新头盔+“!”图标。
- 撤回/回城：cancel_marches + 1182 EA_Return(7)/EA_Retreat(5) → 1183+994 delete+1415+552（清空 marchInfo/armies）、不结算；新单测 test_change_entity_action_1182_recall_cancels_march；实机点选移动部队未命中，撤回 UI/回城动画未实机。
- 116 项测试全绿；G4 仍 ⚠️；图 253–258、g4_evidence §11。

## 74. Round 78（2026-12-28）：G4 行军中点选移动部队实机成功（选中环/倒计时）+ Cant find army 语义 + NFUE_TroopsRecall(140) 实验

- 12s 行军 march=9700773915561：设备时钟 +6.0s 点 (1485,390) → r860（+8.0s，图 259）选中态（绿环/主将头像/倒计时 00:00:04/行军规划按钮/i/聊天/头盔），r861（+9.0s，图 260）00:00:03；60s 行军 march=9700773885531 +36.9s → r873（图 261）00:00:23；无 Cant find army/Lua 报错。
- Cant find army 语义：点击已到达删除后的残留部队位置（14:23:26.628 对 14:22:56.988 已到达 march）→ 找不到实体；按当前位置点选正常。
- NFUE_TroopsRecall=140 加入 userAttr.featureUnlock(37)（WORLD_FEATURE_UNLOCK_IDS；断言 (140,1)）；选中态仍只有“行军规划”（800 未解锁也显示），回城/撤回按钮未出现、未发出 1182 EA_Return；撤回/回城仍仅单测。
- 116 项测试全绿；G4 仍 ⚠️；图 259–261、g4_evidence §12。

## 75. Round 79（2026-12-28）：F3 技能详情真实技能明细（实机）+ G4 回城/撤回入口探索

- F3：`HeroForBattle.skillInfos(5)`（真实已学技能）+ `HeroStatistic4Report.skills(1)`（HeroSkillStatistic4Report{skillId,triggerCnt,controlCnt,damage}）；每技能伤害自建分配（首技能 12000/其余 18000，和 30000）；单测断言。
- 实机 14:36:08 846 → 1471(465B)+847(84B) → 技能详情（图 262/r891）6 个真实技能（军神赠礼/灵光乍现/避芒击惰/毁灭的预示/胜利的代价/炼天之火；发动 2/1、增益效果、伤害数 18000）；无 Lua 报错；数据统计无回归；部队加成仍空（图 263/r892）。
- G4：60s 行军 march=9700773929161 +35.1s 选中（图 264/r880，倒计时 00:00:23）；点“i”(1282,191) → 取消选中（无面板/无请求）；140 解锁仍未见回城/撤回按钮；撤回/回城仍仅单测。
- 116 项测试全绿；F3/G4/G5 仍 ⚠️；图 262–264。

## 76. Round 80（2026-12-28）：G4 回城/撤回入口静态核查 + EA_Retreat(5) 单测补齐

- WorldBtnConfig 284 行中 16 行 icon_zhaohui/icon_recall（含“全部回城” funType 3、“快速召回” funType 831、id 8/10/62/82/100/112-115/130/131/280 等）；ArmyReturn 仅 KeyBoardConfig/快捷键；自队按钮构建函数 funType 集不含 funcTypeWithdrawFloatOption（仅 relation/敌方分支）。
- 实机 60s 行军 march=9700773964521 +12.5s 点头盔图标 (1772,264) → r900 无选中/无面板/无请求；部队在右边缘头部被裁。
- KeyBoardConfig（34 行）：行19 “选中部队返回主城”=F（KB_SelectArmyGoHome→ArmyReturn）、行20 “多选所有部队”=F2（ArmyMultiSelect）；实机 14:44 60s 行军 march=9700773938301 选中后 input keyevent 34(F) 无效（r910 选中保持、无请求）。
- 测试：recall 用例增 EA_Retreat(5) 分支断言；116 项全绿；撤回/回城仍仅单测；G4 ⚠️；图 265–266、g4_evidence §14.5。

## 77. Round 81（2026-12-28）：G4 键盘快捷键接收诊断（KEYCODE_M 不开邮件 → 快捷键未启用）

- 14:46:20 关弹窗后发 input keyevent 41 (M=邮件) → r922 世界地图（误选金矿）、无 Menu_MailList、无邮件请求。
- 源码：InputKeyboardHanlder 首行 if not IsOpenKeyBoardInput() then return；OnInit 仅 IsOpenKeyBoardInput() 才调度 OnUpdate；GameKeyBoardUtil 含 IsEmulatorDevice/isCastrateRightArmyFun 门控、GM_DebugOpenKeyBoard。→ F/F2 快捷键在模拟器不可用。
- 回城/撤回入口仍未通；撤回/回城仍仅单测；116 项测试全绿；G4 ⚠️；图 267、g4_evidence §15。

## 78. Round 82（2026-12-28）：F3 部队加成数据源定位（mem10）+ G4 多选/召回 HUD 核查 + 204 任务领奖弹窗

- mem10（base 0x5613e000000，源 1482）：Pan_MailBattleAssemblyDetail_P4 读 HeroForBattleReport.property(4)/buffInfo(5)/armsBuffInfo(6) 与 BattleReportTeamPerformance.buffers(6)；BRBT 枚举 1-5；服务端未下发 → 部队加成空（图 263）。
- Hud_Common_Army 多选/操控 HUD：m_TogSelect/m_BtnRecall（可见性 0x48868ca2480，Outside 且非奇迹/阵营战）/OnClickBtnRecall 不在 mem8；右侧 HudCommon_RightPanelArmyList；实机入口未定位；撤回/回城仅单测。
- 新缺口：204 GetTaskReward 弹窗 protoId 204 errorCode 1（r930 图 268）。（**Round 84 更正**：handler 原本已存在，根因是旧档 `task_status=3, task_reward_status=0` 被误拒 `TASK_NOT_CLAIMABLE`；Round 84 已修并实机通过，见 §80。）
- 116 项测试全绿；F3/G4/G5 ⚠️。

## 79. Round 83（2026-12-28）：F3 部队加成实机（buffers(6)：剑士/枪兵 + 五项 BRBT 百分比）

- `_battle_side_performance` 新 buffers → BattleReportTeamPerformance.buffers(6)：剑士101 [0.05,0.02,0.03,0.02,0.05]、枪兵102 [0.02,0.01,0.02,0.01,0.03]；BRBT 1 武力攻击/2 谋略攻击/3 武力防御/4 谋略防御/5 生命。
- 实机 14:55:26 846 → 1471(604B)+847 → 部队加成（图 269/r942）：兵种 剑士 vs 枪兵；武力攻击 +5.0%/+2.0%、谋略攻击 +2.0%/+1.0%、武力防御 +3.0%/+2.0%、谋略防御 +2.0%/+1.0%、生命 +5.0%/+3.0%；无 Lua 报错；数值为自建百分比（逐项标注）；百分比=value×100（r940 图 270 验证）。
- 单测 116 项全绿；F3/G5 仍 ⚠️；图 269–270、f3_battle_report_evidence §9。

## 80. Round 84（2026-12-28）：204/205 任务领奖修复实机（旧档 rewardStatus=0 误拒 → 可领；205 rewarded + 552；奖励入账/存档/重登/防重复）

- 根因并更正 R82 表述：204/205 handler 原本已存在，条件 `status==3 and reward==1`；旧档 `110010` 为 status=3、reward=0 → 拒 `TASK_NOT_CLAIMABLE` → `protoId: 204 errorCode: 1`（图 268）。
- 修复：`Player.__post_init__` 旧档迁移（status=3 且 reward∉{1,2} → 1）、`_task_info` 归一；204 受理 status=3/reward∈{0,1}，拒未完成/已领；发奖入账（资源 1..4 封顶、银币15+1000、钻石1+20）；reward=2；主线领奖推进下一章（旧章记录保留合并）；205 = taskId + ItemArray（资源 101..104 ×5000）；回 `[205(rewarded), 552 RootAttrNtf]`；存档。
- 实机 15:01:28：`204 seq=57` → `GetTaskReward task=110010 granted {...}` → `task chain advanced to chapter 2 (main task 210010)` → `205 (55B) note=rewarded` + `552 (6785B)` → 客户端 `PopupBox_GetItem2`“恭喜获得”4 种资源各 5000（图 272/r952）；无 204 错误弹窗、无 Lua 报错；确认后任务面板推进“第1章 重整旗鼓”（图 273/r953）。
- 存档：`chapter_id=2, main_task_id=210010, last_complete_main_task_id=110010`；`task_reward_status['110010']=2, ['210010']=1`；资源 1..4 1387006→1392137 等；钻石 +20、银币 +1000。防重复单测；重登保持（图 274/r954）。
- 新增 `test_get_task_reward_204_claim_duplicate_and_persist` → **117 项测试全绿**；H1 仍 ⚠️；图 271–274、`analysis/task_reward_evidence.md`。

## 81. Round 85（2026-12-28）：D12 技能管理界面 refreshTime nil 修复（1743→1744）实机；升级弹窗反汇编定位；G4 回城/撤回入口边界

- 修复：1743 `SacredExchangeSkillOpenSkillId` → 1744 `{2: skillInfo(空), 3: resetTimestamp(now+7d，自建)}`；此前 generic-empty 导致技能管理界面 `HeroSkillData.lua:73` refreshTime nil。
- 实机 15:12:08 1743→1744 (27B) resetTimestamp=1799046728；15:12:57 `Menu_HeroSkillListN` 打开无 Lua 报错（图 276/r965；修复前图 275/r964）。技能管理界面已获得 14 技能/查看 → `Menu_HeroSkillDetail`（图 277/r966）→ “+” `Popubox_HeroSkillStage`（图 278/r967，D4 已 ✅）。
- mem11/mem12：`PopupBox_HeroSkillLevelUp` 的 `m_BtnR`→`OnClickLevelUpBtn`→`CheckStrengThen`→`OnLevelUpClick`；`HeroUtil.RequestHeroSkillLevelUp` → `Req_HeroSkillLevelUp_A2S`（250/251；1024/1025 HeroLvUpSkill 服务端已实现）；`m_BtnR` 当前隐藏 → D12 仍 ⚠️。
- G4：R76–R85 实机+静态结论 → 回城/撤回操作入口在 Android 模拟器不可达（边界）；服务端撤回/回城仅单测；G4 仍 ⚠️。
- 新增 `test_sacred_exchange_skill_open_1743_replies_reset_timestamp` → **118 项测试全绿**；图 275–278。

## 82. Round 86（2026-12-28）：D13 升星/进阶面板实机（腓力四世 3★→4★ 246）；属性点 +0/+20 来源定位；一键升星/升红 UI 仍未定位**（R145：属性点已解决，见 §141；入口仍无）**

- 实机 15:16 英雄面板选腓力四世（星 3）→ `Menu_HeroUpStarN`（四阶选中、属性点 +20、信物 2/2，图 279/r972）→ 点进阶 → `246 body 08101004` → `HeroStarUp hero=16 star=3->4 item=19016 cost=2 left=0` → 247+552 → `PopupBox_HeroStageUpSuccess_UGUI` 进阶成功（属性点 +0、战力 7070，图 280/r973）；存档 star=4、19016 2→0；继续后五阶选中+提示（图 281/r974）。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- mem13：成功弹窗按旧阶配置 `giveAttrPoint` 取 +N（旧阶 3→0），预览按目标阶（4→+20）；服务端 246 不改 attr_point；官方是否升星发属性点待核对。
- 一键升星 490 无已加载 UI 调用（仅 net 绑定/单测）；升红 1031 UI 未实机；合成 244 未实机；D13 仍 ⚠️。
- 无代码改动；118 项测试全绿；图 279–281、`analysis/d13_star_up_evidence.md`。

## 83. Round 87（2026-12-28）：D12 继续收尾（负结果+脚本级证据）；D13 满星“已进阶”；新发现 传奇殿堂/英杰/传说信物兑换

- D12：天下归心（固有）详情显示技能等级 1、16.10%▶17.20%（图 282/r981）但无升级按钮；艳后同样无（图 283/r982）；RefreshUI 脚本：`m_BtnR:SetVisible(not A21)`，`A21:=GetSkillLevelInMax(...)`（返回 equipSkillIndex/tuPoIndex 或 nil），技能网数据来自 `HeroTeamUtil.GetHeroSkillNetDataByTeamType`→`HeroDataCtrl:GetHeroSkillNetData`；当前 A21 为真→隐藏；1024/1025 未实机，D12 ⚠️。
- D13：满星曹操进阶面板“已进阶”（图 284/r983），无升红/突破/一键升星；490/1031/244 UI 未通，D13 ⚠️。
- 新发现 D18：`Menu_AdvancedSkillHallofLegends`（传奇战技空/传奇战将 女帝·陆逊·亚历山大 英杰状态未激活/神策战技空，图 285–287/r984–987）→ `PopupBox_AdvancedHeroExchange`（传说信物 0/8、传奇英杰招募券×1、英雄重置券×1，图 288/r989）；无 Lua 报错、无服务端请求（客户端默认数据）；D18 ⚠️。
- 无代码改动；118 项测试全绿；`analysis/legend_hall_evidence.md`；图 282–288。

## 84. Round 88（2026-12-28）：修复 246 进阶后面板刷新与信物数量（[552,247] + item_is_cleared）；属性点 +0/+20 差异**（R145 已解决：R88 顺序后弹窗读当前阶 → 3→4 +20、4→5 +0；服务端发 +20，见 §141）**

- 根因：247 先于 552（回调 RefreshUI 时星级旧）；itemInfo.item 被客户端按 id 合并保留旧条目（已消耗信物仍显示旧数量）。
- 修复：246 回复顺序 `[552, 247]`；`_item_info` 加 `item_is_cleared(4001)=true`。
- 实机：艳后 2★→3★（15:32:05）`246 body 08041003` → `HeroStarUp hero=4 star=2->3 item=19004 cost=1 left=0` → 552(6773B) → 247(21B) → 成功弹窗（+0、战力 3570）→ 回面板：一~三阶金星、四阶选中 +20、需求“艳后信物 0/2”红色刷新（图 291/r1003）；0/2 点进阶→`PopupBox_ItemGetWay` 信物不足引导（无 246，图 292/r1004）；重登保持（图 293/r1005）。
- 测试 119 项全绿（新增 test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache；更新 test_hero_items_starup_stageup）。
- 未解决差异保留：成功弹窗 +0 vs 预览 +20（待官方配置/抓包确认）；D13 490/1031/244、D12 1024/1025 未通；G4 撤回仅单测/模拟器边界。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）

## 85. Round 89（2026-12-28）：D18 传奇殿堂「招募券兑换」1804/1805 实现并实机

- 定位（mem14）：`Menu_AdvancedSkillHallofLegends`/`PopupBox_AdvancedHeroExchange`/`PopupBox_AdvancedExchangeConsume`；`SacredExchangeSkillData.pbin`/`SacredExchangeSkillOpenData.pbin` 56B 空表 → 传奇战技/神策战技空；2055=传奇英杰招募券、2056=英雄重置券；英雄信物 subType=英雄 id。
- 协议：1804 `SacredExchangeCollectorHero_C2S{1: repeated SacredExchangeConsumeItemInfo{2: repeated ConsumeItemElem{1:itemId,2:itemNum,3:itemType,4:lockAfterExchange}}}` → 1805 `{1: ItemArray}`；自建口径 8 满阶英雄信物 → 两券各 1。
- 实现 `game_logic` 1804→1805（校验/扣/发/回 `[552,1805]`/存档）；新增单测 → **120 项全绿**。
- 实机 15:41:35（沙箱注入 19014 +5 → 7+1=8）：`1804 body=22` → `consumed={19014:7,19018:1} times=1 granted=[{2055:1},{2056:1}]` → 552(6771B)+1805(37B) → 「恭喜获得」两券（图 297/r1024）；招募券 0→1（图 298/r1025）；存档/重登保持（图 299/r1026）。
- 残留：英杰激活/前往招募/传奇英杰招募未做；D18 仍 ⚠️。

## 86. Round 90（2026-12-28）：D12 补发 equipHero(6) 后升级按钮仍隐藏（负结果）

- `_skill_equip_heroes` + `_hero_entry`/`_hero_info` 补发 `proto_HeroSkill.equipHero(6)`（200065→[18]、200016→[14] 等）；客户端 GetSkillNetInfo 读取该字段。
- 实机 15:46 曹操技能弹窗仍无升级按钮（图 300/r1030），无 Lua 报错 → equipHero 非唯一条件；已排除技能点/等级显示问题。
- 仍待定位 `A21:=GetSkillLevelInMax(...)`/`GetSkillStatus`/`heroSkillSlot(21)`/`category(5)`；1024/1025 未实机；D12 ⚠️。
- 新增 `test_hero_skill_equip_hero_field_sent` → **121 项全绿**；`analysis/d12_skill_upgrade_evidence.md`。

## 87. Round 91（2026-12-28）：D12/D13/D18 入口排查（负结果+新线索，无代码改动）

- D12：GetHeroSkillSlot（0x402b0e4a080）按配置取主将/固有槽位，其余遍历 heroData.heroSkillSlot(21)（服务端未下发）；equipHero 补发仍不显示升级按钮；1024/1025 未实机，D12 ⚠️。
- D13：曹操面板右上图标 = 兵种专精 tooltip（图 302/r1041）与另一无响应图标；升红/一键升星/合成入口仍未找到，D13 ⚠️。
- D18：前往招募 → Menu_HeroLotteryMain_UGUI（常规点将台，图 303/r1044），无专属传奇英杰池；英杰激活未做，D18 ⚠️（兑换已实机）。
- 技能管理界面带英雄上下文正常（图 301/r1040）；121 项测试保持全绿；图 301–303。

## 88. Round 92（2026-12-28）：D12 最后一轮聚焦定位 + 边界结论

- 实验：加 200067（天下归心）到曹操技能/p.skills 重启 → 弹窗仍无升级按钮（图 304/r1050），已回退。
- 核对 GetHeroSkillSlot/heroSkillSlot(21)/GetSkillNetInfo/equipHero/HeroSkillCategory/GetSkillStatus；仍无法显示 m_BtnR。
- 边界：服务端 1024/1025 已实现+单测；客户端升级入口脚本存在但条件不满足、根因未明；1024/1025 未实机；D12 ⚠️，后续转 H3/H4。
- 无代码改动；121 项测试全绿；`analysis/d12_skill_upgrade_evidence.md` §8；图 304。

## 89. Round 93（2026-12-28）：H3/H4 入口勘查（活动中心/新君专属空白；ShortInfo 1445/1446 缺口）

- 活动中心 Menu_EventNew（图 305/r1060）与新君专属 PopupBox_EventList_UGUI（图 306/r1062）打开空白，无报错/无请求；活动数据未下发。
- 势力 → Menu_PowerValueDetail；左下卷轴 → PopupBox_Video + ShortInfo 回调 nil（1445→1446 generic-empty，图 307/r1063）→ 新增 H10 ❌。
- H3 里程碑入口未找到；H4 ❌；无代码改动；121 项测试全绿；`analysis/event_center_recon.md`。

## 90. Round 94（2026-12-28）：H10 ShortInfo 修复尝试（**Round 95 更正：导致协议不一致(1446)弹窗，已回退，见 §91**）

- mem15 反汇编 PlayerAndAllianceShortInfoMgr.requestNetCallback 读 result.data.players/alliances；1446 空回复致 data nil 报错。
- 修复：game_logic 1445 → 1446 `{1: data(SubscribeEntityArray)}` 空消息；新增单测 → 122 项全绿。
- 实机 16:00:39 1445 body=4 → 1446 (23B, ...0a00)；16:00–16:02 logcat 无 ShortInfo 报错（修复前 15:55:53 有）；图 308/r1080。
- 残留：ShortInfo 数据为空；936 仍 generic-empty；H10 ⚠️；`analysis/h10_shortinfo_evidence.md`。

## 91. Round 95（2026-12-28）：更正 R94（回退 1445→1446 带 body）；F5 MarqueeNtf(551) 尝试（已发未显示）

- R94 的 1446(23B, 含 data) 实机触发「协议不一致(1446)」弹窗（r1080 即该弹窗）；已回退为 generic-empty 1446（21B），16:07:30 重登正常城市（图 309/r1093）；H10 回退为未解决/❌。
- MarqueeNtf(551)：`MarqueeType.MT_GM=1`、`NFUE_NoticeMarquee=197`；服务端 featureUnlock 加 197、登录 682 后发 551（117B）；16:10:30 实机客户端接受无报错但城市场景未显示跑马灯（图 310/a4）→ F5 ❌（已下发未显示）。
- 测试：新增 marquee 单测、改 1445 测试与登录顺序断言 → 123 项全绿；证据 `analysis/h10_shortinfo_evidence.md` §5、`analysis/f5_marquee_evidence.md`；图 308–310。

## 92. Round 96（2026-12-28）：H10 闭环 + F5 跑马灯实机

- **1445/1446 = NewBieFlow**（非 ShortInfo）：`NewBieFlow_C2S/S2C{1:int32 id,2:int32 state}`；R94 的 `0a00` 为 field1 wiretype 错配才触发协议不一致(1446)；现回显 id/state（16:17 登录 25B、视频/切换 27B 实机接受、无弹窗）。
- **ShortInfo 936→937 真修复**：基线 16:15 空 937 触发 `PlayerAndAllianceShortInfoMgr.lua:126` nil（emu 时钟慢 0.48s，报错≈主机 16:15:38.12 对应 937 回复 16:15:38.147）；现回 `{1: SubscribeEntityArray{2: PlayerBriefData(本角色)}}`；实机 16:18/16:20 `SubscribeEntity(936) uids=[7116277387] -> 937 briefs`、937 67B，logcat 无 ShortInfo/Network rsp 报错。
- **PopupBox_Video**：16:20 打开播放片头动画（图 312/r1100），跳过(1740,38)进入 Outside 世界地图「我的城堡」（图 313/r1102）；城市正常（图 311/r1104）。
- **F5 跑马灯 ✅（仅 Outside）**：每 45s 心跳重发 `MarqueeNtf(551)`；16:20:54 起 Outside 顶部横幅滚动「欢迎来到重返帝国测试服！祝各位领主武运昌隆！」（图 314/z1、315/z3），点 X 关闭（图 316/r1107→317/r1108）；城市场景不显示。
- 测试：新增 3 项、替换 1 项 → **125 项全绿**；证据 `analysis/h10_shortinfo_evidence.md` §6、`analysis/f5_marquee_evidence.md` Round 96；截图 311–317。

## 93. Round 97（2026-12-28）：E3 通用道具使用首个实机闭环（UseItem 178→179 货币类）

- 协议/配置：`178 UseItem_C2S{1:id,2:number}` → `179 UseItem_S2C{1:id,2:number,3:itemArray}`；`ItemConfData` type=19 货币类 12 种（7002/7003「1帝国币」→ CoinType 15 等）；背包/货币靠 552 RootAttrNtf 刷新。
- 实现：`player_data.COIN_ITEM_REWARDS`/`use_item`；`game_logic` 178 handler 成功 `[552,179]`、失败 179 error_code=1。
- 实机基线 16:26:54：`178 body 08db3610c708` → generic-empty 179 → 无变化（r1116）。修复后 16:29:08：`178 body 10c70808db36` → `UseItem id=7003 number=1095 -> ok` → 179(27B)+552；背包「1帝国币」消失、顶部帝国币 1000000999→1000002094（图 318→319）；存档 items['7003']=0、coins['15']=1000002094；16:29:32 重登保持（图 320/r1122）；logcat 无新错误。
- 测试：新增 2 项 → 127 项全绿；E3 ❌→⚠️（仅货币类；加速/点数/技能点/信物/礼包/活动券待做）；证据 `analysis/e3_item_use_evidence.md`；截图 318–320。

## 94. Round 98（2026-12-28）：D18 调研 + 部分实现（未闭环）

- 定位 `proto_Hero.isCollectorHero(34)`；沙箱为孙武(14)/兰陵王(27) 写 flag 后重登，传奇殿堂兰陵王锁定条消失（图 323/r1142），验证后清除注入（r1153）。
- 「前往招募」→ `OpenHeroMainLotter(HRPT_YingJieRecruit=8)`，story-1004 无 type=8 池回退普通点将台（r1150）；枚举传奇战将 20 位与英杰详情（r1131/r1135）。（**R141 更正**：官方 type=8 池在 story-65535 replace 表 row 500「传奇英杰」，R141 已并入热更并实机，见 §137）
- 自建 type=8 池 700 尝试（历史 R98；R141 已改官方 500，700 已移除）：热更追加行 + 服务端券/抽卡/激活（1288 301→314B）；客户端报 `lotteryCfg 700 sceneId Error`（CfgCheck 缺 sceneId/scenePathId 辅助配置）→ 已回退热更表与池代码，重登无报错（r1153）。
- 保留：`_hero_entry` field34、`activate_collector_hero`（+10 属性点/幂等）、`1812→1813+552`（仅单测）；新增 2 项测试 → 129 项全绿。
- 普通万里江山单抽：39002×1、技能点 +10、技能卡“攻城战术”（r1152），未触发 1812。D18 仍 ⚠️；证据 `analysis/d18_collector_evidence.md`；图 321–325。

## 95. Round 99（2026-12-28）：D18 核心闭环——英杰招募+激活实机

- 修复自建英杰池行 700：field16 改沿用 600 的 52 → CfgCheck 通过；点将台“前往招募”自动选中「英杰招募」（r1160/r1161，图 326）。（历史 R98/R99；R141 已改官方 500）
- 服务端 700 池：2055 券单抽 1/五连 5；优先未拥有英杰（女帝 15 首位）；新英雄 5★、is_collector_hero=True、attr_point+10；券不足拒绝不抽不扣。（历史 R98/R99；R141 已改官方 500）
- 实机 16:58:22 单抽：`492 pool=700 x1 spentItem 2055×1` → 493(41B)+552(7181B) → `PopupBox_NewHeroN`+`Menu_HeroLotteryVideo`（r1162）→ r1163“获得英雄女帝 / 女帝已激活传奇英杰状态”；r1164 券 0；r1166 传奇殿堂女帝去锁红星，陆逊/亚历山大仍锁；16:59:32 重登 r1167 保持；存档 hero15{1级,5★,attr 10,is_collector_hero:true}、2055 消耗、skill_points=310。（历史 R98/R99；R141 已改官方 500）
- 测试：新增 2 项 + 数量断言更新 → 131 项全绿；D18 核心标 ✅（自建池/美术沿用 600/仅单抽实机/五连未实机/战技页签空/秘宝仅 +10 属性点/1812 仅单测等边界保留）。
- 证据 `analysis/d18_collector_evidence.md` §6；截图 326–330。

## 96. Round 100（2026-12-28）：C4 训练加速按钮根因 + E3 训练加速服务端

- E3：`TRAIN_SPEEDUP_ITEMS`（6003/6040–6045）接入 UseItem 178（优先队列、提前时钟、立即结算、无队列/不足拒绝）；单测 +1 → 132 项全绿。
- 实机：训练 559 剑士（155→156，队列 5，00:46:35）；背包训练加速×12 无使用按钮；建筑/训练面板「加速」无请求；即时截图捕到“今日可用加速不足，无法加速”。
- C4 mem16 根因：`Menu_SoldierTraining` → `PopupBoxUIUtil.ShowSpeedUpPopupBox`；`remain = max(GetSoldierMaxAllowedSpeedHourPerTime() - ceil(usedTrainSoldierSpeedTimeToday/3600000),0)`，remain==0 → ShowWarnMsg('Text_SpeedUpRunOutToday') 返回；否则检查 GetItemSpeedUp(IST_Speedup_Train) 后 ShowStackUI(PopupBox_SpeedupSoldier) 才发 454。服务端未下发 used 字段，实机仍 remain==0 → max 为 0；getter 来源待定位。
- 结论：C4 仍 ❌（根因定位）；E3 仍 ⚠️（训练加速仅单测，无 UI 入口）；证据 `analysis/c4_training_speedup_evidence.md`；图 331–335；mem16/dump_proto16。

## 97. Round 101（2026-12-28）：D18 口径纠正（D18a/D18b，功能✅/官方对照⚠️）+ 五连/1812 边界

- D18 拆分：D18a 兑换 1804/1805 ✅；D18b 英杰招募/激活 功能实机 ✅ / 官方等价 ⚠️（**R141 已改官方 500「传奇英杰」**：type=8、名称传奇英杰、2055券 1/5、featured 26 赵云、57 英杰、移除 700、依赖 1379 热更；**概率/保底/优先顺序自建**；每日上限 200 已服务端强制 R142；官方 500 行无 f39）；D18 总状态「功能 ✅ / 官方对照 ⚠️」。
- 五连：客户端 `Menu_HeroLotteryMain_UGUI` L103-114 对 `HRPT_YingJieRecruit` 隐藏 `m_BtnLotteryRight` → 无实机入口；新增五连协议级单测（5 券→5 抽，首抽女帝，5 英杰 5★/激活/属性+10，技能点+50，存档保持）→ 仅单测。
- 1812：mem14/mem16 无 `ActiveCollectorHero` Lua 调用点，实机未发；激活由 492+552 field34 完成；1812/1813 仅单测。
- 英杰秘宝仅 +10 属性点（+3% 伤害治疗/+1% 减伤未接战斗）；传奇/神策战技页签空。
- 测试 133 项全绿；证据 `analysis/d18_collector_evidence.md` §7；README §72；清单 §BT。

## 98. Round 102（2026-12-28）：C4 判定客户端/配置边界；D12 根因定位（调查轮）

- C4：mem16 中 `GetSoldierMaxAllowedSpeedHourPerTime` 仅调用方 K 引用（PopupBoxUIUtil/Menu_Package），无 Lua 函数定义 → 非已加载 Lua 函数（疑 C#/XLua 或配置层），服务端无法改 maxHour；C4 客户端/配置边界，❌ 保持；E3 训练加速仅单测。
- D12：`PopupBox_HeroSkillLevelUp` 0x5a3a73c9580 L257-606 `m_BtnR:SetVisible(not R21)`；R14 来自 helper 0x5a3ae4b5200 L955-994 的 `HeroTeamUtil:GetHeroSkillNetDataByTeamType(selctIndex, teamType, heroData)`；曹操(18) skill 200065/200008 与 preset team 均在，实机仍隐藏（r1171）→ helper 返回 nil；定义未在已加载 Hero*/Team* 源码中找到；D12 ⚠️。
- 无代码/测试变更，133 项保持全绿；证据 c4 §6、d12 Round 102；README §73；清单 §BU。


## 99. Round 103（2026-12-28）：D9 招募豪礼实机闭环（atlasTask 21 + 1466/1467；自建阈值/奖励）

- 根因：`Menu_HeroCollect` L260/L625 `GetHeroCollectNetInfo(id)` → `HeroCollectData` 0x3c0e0e4da80 = `userAttr.heroInfo.atlasTask:Get()[id]`；补 `proto_HeroInfo.atlasTask(21)` 后不再报 nil。
- 反推：17 行（传说 id 1–10 / 史诗 id 13–19）；顶部 x/max 的 max=max(num)；cur=已拥有英雄+技能按品质合并计数（现有 23 / 3）。
- 服务端：`hero_collect_data.py`（品质映射）、`player_data.py`（atlasTask 下发/自建阈值与奖励/领奖校验）、`game_logic.py` 1466→1467+552；实机 id1（0801）、id13（080d）领奖弹窗、绿勾、重登保持（图 336–343）。
- 自建边界：官方 AtlasRewardData AOEPBIN 不可读 → 阈值 1..10 / 1,2,3,5,8,12,19、奖励 30137×1 / 30136×2 当时自建；列表图标与发放道具不一致；VIP 招募权益未接；D9 = 功能实机 ✅ / 官方对照 ⚠️。（**R143 更新**：奖励已按图标旁证对齐 23002 通用传说信物×1 / 23001 通用史诗信物×2；阈值仍自建 ⚠️；见 §139）
- 测试 134 项全绿（新增 test_hero_atlas_task_1466_grants_reward）；证据 analysis/d9_herocollect_evidence.md；README §74；清单 §BV。


## 100. Round 104（2026-12-28）：E4a 信物兑换技能点实机闭环（1211/1212；135 项测试）

- 入口：英雄页顶部技能点「+」→ PopupBox_HeroSkillResolve（mem18 base 0x48e9e000000）；信物背包（全部/品质筛选）→ 选信物 → 帝国币分解/铜币分解（高品确认+货币确认）。
- 协议：1211 TransSacredObject2SkillPoint_C2S {1: repeated SacredObject{1:sacredObjectId,2:num}, 2:coinType} → 1212 空；抓包 coinType=2 铜币 / 15 帝国币。
- 表值（UI 读数还原，官方 SacredObjectTransferSkillPointConfData 为 AOEPBIN）：每枚 铜币 50 / 帝国币 5；基础技能点 q5=80、q4=40、q3=20、q2=10；帝国币分解 ×2。
- 服务端：hero_collect_data.SACRED_ITEM_QUALITY（446 条：q5=375/q4=59/q3=6/q2=6）；player_data.trans_sacred_to_skill_point；game_logic 1211 → [552 RootAttrNtf, 1212]。
- 实机：18:18 铜币分解 22065×1 → 310→390 技能点、铜币 -50、背包 8→7；帝国币分解 22054×1 → 390→410、帝国币 -5、背包 7→6；18:20 重登 410 保持（图 344–351）。
- 测试 135 项全绿（新增 test_trans_sacred_to_skill_point_1211）；证据 analysis/e4_skillpoint_resolve_evidence.md；README §75；清单 §BW。
- 未做：E4b 自动分解 1022/1023（本地设置；未抓到触发 C2S）。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §146）


## 101. Round 105（2026-12-28）：D8c 概率详情根因 + 热更补 probabilityDesc(field 21)（未闭环）

- 现象与脚本：奖池预览正常；点「概率详情」无弹窗/无报错/无 C2S；`Pan_HeroLotteryRewardCell` m_BtnProbability→OnClickProBtn→clickProCall；`Menu_HeroLotteryReward` handler 读 `row.probabilityDesc` 并 `UIUtil.ShowYes(row.probabilityDesc,true)`（mem19 base 0x41a38000000）。
- 字段：`ResHero.pb` 中 `HeroRecruitGeneralPool` field 21 = probabilityDesc（optional string）；原 119 行热更表缺该字段。
- 数据：`analysis/patch_s1004_probdesc.py` 为 119 行补 f21 自建规则文案；1379 73975B；设备 overlay 89082B；mem20 可见 119 份文案。
- 结果：补数据后冷启动重登仍无弹窗 → 回调链/ShowYes 仍有未通层；D8c 未闭环，D8 保持 功能✅/官方概率⚠️。证据 analysis/d8c_probability_evidence.md；图 352/353；README §76；清单 §BX。
- 测试 135 项保持全绿（无逻辑/测试变更）。


## 102. Round 106（2026-12-28）：D8c 定性为官方外链（非游戏内弹窗）；135 项测试

- mem20（base 0x25462000000）：Pan_HeroLotteryRewardCell 类 proto children 数组 child[15]=0x254653b6580（L464-469）→ UIUtil.OpenDropRatePage()；OnClickProBtn 的 CLOSURE Bx=15 → 按钮实为 OpenDropRatePage（非 probabilityDesc 回调）。
- UIUtil_Other 0x254628e6480 L141-155：IsGlobal() 真→toast Text_ProvinceSelect_NotOpen_Des；假→MiscConf(1).platformJumpConf.urlDropRatePage（MiscConf.pbin 行1 field36 = 官方 https://dg.qq.com/webplat/.../900062.shtml）→ OpenWebUrl。
- 实机 18:51 点击立即截屏无 toast（IsGlobal=false）、无浏览器 Intent、无报错/无 C2S → 模拟器外链不可达；D8c=环境边界，不再补弹窗；R105 f21 保留无害；D8 保持 功能✅/官方概率⚠️。
- 无逻辑/测试变更，135 项全绿；证据 analysis/d8c_probability_evidence.md §7；图 354；README §77；清单 §BY。

## 103. Round 107（2026-12-28）：E4b 招募自动分解实机闭环（492/493 autoCost/decomposeNum/newDecomposeItems）+ 502 领主设置持久化（137 项测试）

- 客户端：mem21（base 0x25462000000）PopupBox_HeroLotteryShowReward 0x254689c5600 L726-858 读 gainedSkillPoint/autoCost（按 coinType 累加）/本地设置显隐；ListItem_HeroLotteryShowRewardCell 0x254689c9a00 L92-178 读 newDecomposeItems{itemId,index}（0 基）→ 已分解印章；HeroLotteryMgr 0x25464dfe880 L1175-1202 502 设置值 1=铜币/2=帝国币/0=未设置（78/79 号）。
- 数值：MiscConf.pbin 行1 field11 heroConf（ResMisc.pb HeroConf f10/f11）heroRecruitAutoCopperCost=50 / heroRecruitAutoSilverCost=5；技能点沿用 R104 自建还原 5*2^(q-1) 与帝国币 ×2；SKILL_ITEM_QUALITY 85 张（q2×6/q3×6/q4×25/q5×48）。
- 服务端：hero_recruit parse_auto_decompose/apply_auto_decompose（信物/技能卡入包；自动分解扣 50 铜币或 5 帝国币、加技能点、卡不入包；货币不足入包）；493 field3/4/5/13；player_data.lord_settings + userAttr.settingInfo(45)；game_logic 502→503 echo+552；RecruitHero 日志扩展。
- 实机：19:14–19:15 铜币 q2 铁壁（+20）/q3 冲击（+30）图 356/357；19:15:43 发现 502 generic-empty 致勾选不生效；19:18 重启后 19:20 切二星帝国币 → 20054 激怒（-5 帝国币、+20 分解/+30 总、图 359）；19:21 关闭 → 20059 铁壁入包、未设置自动分解、+10（图 360/362）；19:22 重登保持（图 361）；最终存档 技能点 580、铜币 297562、帝国币 1000002084、lord_settings 78/79=0、20059:1 入包、20048/20054/20056/20058 不在背包。
- 测试 137 项全绿（新增 2 项；调整 test_hero_recruit_and_growth 固定随机信物）；证据 analysis/e4b_auto_decompose_evidence.md；图 355–362；README §78；清单 §BZ。

## 104. Round 108（2026-12-28）：E4c 手动分解技能卡实机闭环（1211 扩展 SKILL_ITEM_QUALITY + 1022/1023 协议补齐）；138 项测试

- 入口/抓包：背包点技能卡→「转换技能点」→PopupBox_HeroSkillResolve→选卡（铁壁 q2 可获得 10、5/50；剑盾突击 q4 可获得 40、5/50）→ 客户端发 1211 `{1:{1:20059,2:1},2:2}`；修复前 `NOT_SACRED_OBJECT` → 弹 `protoId:1211 errorCode:1`（图 363–366）。
- 服务端：player_data.trans_sacred_to_skill_point 品质 fallback 到 SKILL_ITEM_QUALITY（85 张，ItemConfData type70）；game_logic 新增 1022 DecomposeHeroSkill→1023（只收技能卡；单测；客户端未走）。
- 实机：19:36:23 铁壁×1 帝国币分解 → coin=15 cost=5 gain=20 consumed={20059:1} skillPoints=600；信物背包 8→7、铁壁消失；顶栏 600 / 帝国币 1000002084→1000002079（图 367–368）。19:36:51 未设置自动分解单抽得 4★ 剑盾突击 20043 入包（图 369）。19:38:41 剑盾突击×1 铜币分解（史诗确认，图 371）→ coin=2 cost=50 gain=40 consumed={20043:1} skillPoints=650；顶栏 650 / 铜币 297562→297512（图 370–372）。最终存档 skill_points=650、copper=297512、silver=1000002079、20043/20059 不在背包。
- 单测 138 项（新增 test_skill_card_convert_to_skill_points_1211_and_1022）；证据 analysis/e4c_manual_skill_card_resolve_evidence.md；图 363–372；README §79；清单 §CA。

## 105. Round 109（2026-12-28）：E4 状态拆分纠正（监督意见）+ 全部放入批量 1211 实机 + D17 重置入口调查；138 项测试

- E4 拆分（清单 E4 总 + E4a/E4b/E4c/E4d）：E4 总状态改为“⚠️ 部分功能✅ / 未完成项⚠️”；E4a 信物兑换 功能实机✅/官方对照⚠️；E4b 自动分解 功能实机✅/官方对照⚠️；E4c 手动分解技能卡（1211）实机✅、1022/1023 仅协议+单测未实机；E4d 自动进阶当时 ❌ 未做（**Round 131 已实机接入，见 §127/清单 E4d+D10，原记录作废**）。剩余项：1022/1023 真实请求、连续招募自动停止、多卡 index 逐卡核对、E4d 卡→信物等价/rewardId=0 自建与官方对照⚠️。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §146）
- 全部放入实机（19:50–19:51）：7 件信物（22008×1、22001×2、19003×1、22054×1、22048×2）一次帝国币分解；可获得 290/双倍→580/成本 35；1211 `coin=15 count=7 cost=35 gain=580`，技能点 650→1230、帝国币 1000002079→1000002044、信物背包 0/800；高品+货币双确认（图 373–376）。
- D17 调查（mem22 base 0x3b51a000000）：协议 1333/1334、1900/1899、1040/1041、1948/1949、2936/2937；Reset_Hero_Des/Reset_Skill_Des 规则；入口 PopupBox_HeroHistoryN_UGUI（m_BtnReset→OnClickResetBtn→PopupBox_Hero_Reset，依赖培养消耗记录）、Menu_HeroSkillDetail m_BtnRefresh、PopupBox_HeroSkillLevelUp m_BtnReset；实机曹操“尚未消耗任何信物”无重置按钮（图 377–378）；仍 ❌ 未实现，下轮补培养消耗记录/resetInfo/GetResetCdTime/1333/1900 返还与冷却。
- 测试 138 项全绿（本轮无逻辑/测试变更）；证据 analysis/e4_status_split_and_batch_resolve_evidence.md；图 373–378；README §80；清单 §CB。

## 106. Round 110（2026-12-28）：D17 英雄重置 1333 实机闭环 + 1346 技能重置/1563 冷却查询实现（139 项测试）

- 状态：D17 ⚠️ 部分功能✅/未完成项⚠️（1333 实机✅；1346 实现+单测、入口未定位；1040 洗点已实现）。
- 服务端：Player.hero_reset_info + skill_cost_sacred；246/1031 记录 cost_sacred+base_star；1026 记录 skill_cost_sacred；_hero_entry 输出 26/27/28 且空时 *_is_cleared(4026/4027/4028)（修复 552 合并残留旧培养消耗）；_hero_info 输出 resetInfo(23)；hero_reset()（2056/2057/帝国币自建1000/冷却 RESET_CD/券不足 RESET_ITEM_NOT_ENOUGH、返还信物、星级回 base_star、等级保留、冷却表 2h→2h→2h→12h→1天→2天→5天）；hero_skill_stage_reset()（1346 返还、stage→1、冷却 2h→2h→1天）；reset_cd_time()（1563）；game_logic 1563→1564、1333→[552,1334]、1346→[552,1347]。
- 实机（20:01–20:05）：英雄简介（培养消耗 曹操信物×2、图 379/r1510）→重置英雄→1563 body=08001801→PopupBox_Hero_Reset（图 380/r1511）→点重置（2056×1）→1333 body=08121001→ResetHero hero=18 star=5->4 refund={19018:2} paid={'item':2056} resetCnt=1 coolingSec=7200；存档 2056→0、19018+2、star=4、level=30、reset_info={heroResetCnt:1,heroCoolingEnd:1798466599315}；修复 is_cleared 后重登 4★（图 382/r1515）与“尚未消耗任何信物”（图 383/r1517；修复前旧值残留图 381/r1512）。种子数据说明：为验证链路在存档补记曹操历史消耗 base_star=4/cost_sacred={'19018':2}；真实消耗记录逻辑由单测覆盖。
- 1346 实机入口未定位（技能页 m_BtnReset 仅霍去病专属、另有卸下按钮；Menu_HeroSkillDetail 未找到打开路径）；未做：2057 实机、冷却免费倒计时、技能点 100%/80% 返还、装配技能卸载、兵种韬略/金印返还、1948/2936/1219/1905。
- 单测 139 项（新增 test_d17_hero_reset_and_skill_stage_reset）；证据 analysis/d17_hero_reset_evidence.md；图 379–383；README §81；清单 §CC。

## 107. Round 111（2026-12-28）：D17 补强——2057 无损重置实机 + 1563 冷却查询实机 + 1346 入口调查（139 项测试）

- 2057 无损重置实机（20:08–20:11）：存档种子 孙武(14) base_star=4/cost_sacred={'19014':1}+2057×1；英雄简介（图 384/r1520）→无损重置→1563 body=18020800→cdTime=6848（图 385/r1521）→1333 body=1801080e（heroId=14,useNoLoseItem=1）→ResetHero hero=14 star=5->4 refund={19014:1} paid={'item':2057} resetCnt=1 coolingSec=0；2057→0、19014=1、孙武 4★、等级 30、hero_reset_info 不变；简介即时清空（图 387/r1523）。
- 修正：hero_reset 的 2057 分支不增加 heroResetCnt、不改 heroCoolingEnd（文本“重置后不会触发冷却时间”）；单测增 2057 用例。
- 1346：PopupBox_HeroSkillLevelUp.OnClickHeroSkillDetail 0x3b52582c300 由 m_BtnDetail/m_BtnL 触发打开 Menu_HeroSkillDetail；画面按钮/弹窗流程未定位，1346 仍单测未实机。
- 测试 139 项全绿；证据 analysis/d17_hero_reset_evidence.md §7；图 384–387；README §82；清单 §CD。

## 108. Round 112（2026-12-28）：D17 冷却单位修正（毫秒→秒）+ 冷却中无券 UI 实机 + 1346 入口再调查（139 项测试）

- 发现：heroCoolingEnd 毫秒被客户端按秒解析 → 重置弹窗“20794770天 03:06:44后免费重置”（图 389/r1543）；改为秒级时间戳（hero_reset/hero_skill_stage_reset/reset_cd_time 统一；单测断言改 > int(time.time())；存档旧值 ÷1000=1798466599）。
- 实机（20:14–20:17；20:16 重启含修正；pid 56528/57132）：种子 腓力四世(16) base_star=3/cost_sacred={'19016':2}、无 2056/2057；简介（图 388/r1542）→重置英雄→1563→cdTime=6491→修正前异常弹窗（图 389/r1543）；修正后重登 cdTime=6378→“01:46:14后免费重置”；左重置(券0)禁用、右免费重置灰（图 390/r1550）。
- 1346：m_BtnDetail 位于 IsGlobal/GetHeroUnlockReplaceSkill 分支，实机孙武技能页多点点击未打开 Menu_HeroSkillDetail；1346 仍单测。
- 测试 139 项全绿；证据 analysis/d17_hero_reset_evidence.md §8；图 388–390；README §83；清单 §CE。

## 109. Round 113（2026-12-28）：D17 收尾——真实 246 写入消耗记录 + 1346 入口最终结论 + D13 进阶面板勘查（139 项测试）

- 真实 246 进阶实机（20:19:22）：英雄页星级+→Menu_HeroUpStarN（图 391/r1563，曹操信物 2/2）→点进阶→246 body=10050812→HeroStarUp hero=18 star=4->5 item=19018 cost=2 left=0→进阶成功（图 392/r1564）；存档自动写入 base_star=4/cost_sacred={'19018':2}（非种子）；↺ 英雄简介显示真实“培养消耗 曹操信物×2（满阶）”（图 393/r1565）。
- 1346 最终结论：PopupBox_HeroSkillLevelUp RefreshUI 的 m_BtnDetail 在 IsGlobal=true 时隐藏、IsGlobal=false 仅在可替换技能分支显示；本服英雄不可达（多点无响应/Menu_HeroSkillDetail 未打开）→ 1346 无真实请求，保持单测；skill_cost_sacred 留档。
- D13 勘查：Menu_HeroUpStarN 仅「进阶」按钮(246)；未见 490/1031/244 入口；D13 仍 ⚠️。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- 存档：19018 空、曹操 5★（真实 cost）、孙武/腓力四世 4★、hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}、skill_cost_sacred={'200065':{'22065':1}}、skill_points=1230、coins['15']=1000002044；本轮无逻辑变更 139 项全绿；证据 analysis/d17_hero_reset_evidence.md §9；图 391–393；README §84；清单 §CF。

## 110. Round 114（2026-12-28）：D17 免费重置路径实机（冷却结束）+ H3 里程碑入口调查（139 项测试）

- 免费重置实机（20:27；服务端重启、客户端冷启动 pid 58325）：存档 heroCoolingEnd 设过去；腓力四世(16) 4★/种子 cost_sacred={'19016':2}/无 2056/2057；点重置英雄→1563 type=0 resetCnt=2→cdTime=0→弹窗“重置后冷却00秒”：右按钮 6 秒倒计时（图 394/r1572）→「免费重置」高亮（图 395/r1573）、左重置灰→点免费重置→1333 body=08101000（heroId=16、无支付）→ResetHero hero=16 star=4->3 refund={19016: 2} paid={} resetCnt=2 coolingSec=7200；19016 0→2、4★→3★、等级 30、hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}（图 396/r1574）。
- D17 实机总览：1333 四路径（2056/2057/免费/帝国币仅单测）与 1563 三态均实机；1346 仍单测（入口不可达）。
- H3 调查：成长里程碑 UI Menu_Event_TXDS 由 HudCommonRTBtn_TXDS 打开（m_BtnTXDS→BtnTXDSOnClick→milestone:OpenMenuView），显隐依赖 GSS_Open/赛季结算时间/milestoneOpenTimeConfData{balanceTime}/closeTime；主城 HUD 未见按钮；Menu_EmpireMileStone 为回归系统；682 MilestoneNtf 与 userAttr.milestoneInfo(62) 已发；H3 仍未打开未验。
- 存档：曹操 5★（真实 cost）、孙武 4★、腓力四世 3★、艳后 3★；19016=2、19018 空、2056/2057 空；hero_reset_info 如上；skill_cost_sacred={'200065':{'22065':1}}；skill_points=1230、coins['15']=1000002044；本轮无逻辑变更 139 项全绿；证据 analysis/d17_hero_reset_evidence.md §10–§11；图 394–396；README §85；清单 §CG。

## 111. Round 115（2026-12-28）：E3 通用道具扩展——铜币道具（type=79）+ 领主发展方略点数道具（type=80）实机（141 项测试）

- 铜币道具实机（20:35；客户端冷启动 pid 59234）：背包选中 1000 铜币×2（图 397/r1582）→使用→178 body=5 100208e036→UseItem id=7008 number=2 -> ok (copper-coin)→顶部铜币 29.7万→29.9万（图 398/r1583）；50000 铜币×1→二次确认→178 body=5 100108ad38→ok (copper-coin)→顶部 29.9万→34.9万（图 399/r1585）；存档 coins['2']=349513、resources['7'].stock≈349513.6、7008/7213→0。铜币镜像：coins[2] 与资源 #7 stock 同步，settle/重载以 stock 回写。
- 领主发展方略点数实机（20:37:40/20:39:18；服务端 20:37 重启载入新代码）：基线 2020×19500 被拒 ITEM_USE_UNSUPPORTED、客户端弹 protoId:178 errorCode:1（图 400/r1586）；实现后 2020×19500→178 10ac980108e40f→ok (lord-skill-point)→lord_skill_points.techSkillPoints=19500；2021×19500→178 10ac980108e50f→ok→cultureSkillPoints=19500；发展方略 Menu_NationalStgyMain 技术改良页顶栏 1.95万（图 403/r1592）、文化发展页 0→1.95万 节点点亮（图 404/r1593→406/r1599）。
- 服务端：player_data.py 新增 COPPER_ITEM_REWARDS/LORD_SKILL_POINT_ITEMS、use_item 两分支、Player.lord_skill_points、_lord_skill_info（lordInfo.lordSkillInfo 6/7/8）；game_logic 178 无需改；单测+2（141 项全绿）。
- 发展方略交互探测：点 1000 阈值节点(888,438)/标签(776,519) 无 UIName/无 C2S → 改良选择/重置未通，新增清单 H11 ⚠️（点数池+展示 实机）。
- 存档：items 2020/2021/7008/7213=0、coins['2']=349513、lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}；证据 analysis/e3_item_use_evidence.md §7；图 397–406；README §86；清单 §CH。

## 112. Round 116（2026-12-28）：H11 领主发展方略闭环——260 学习（同级互斥/跨层前置）+ 256 重置（200 帝国币）+ is_cleared 修复（143 项测试）

- 协议/配置：`SetSkillGroup_C2S{1:skillId,2:isFull}`(260)→261+552；`ResetSkillGroup_C2S{1:type}`(256)→257+552；实机样本 260 body=6 08c5d5031000/08a9d6031000/08c6d5031000/08b587031000、256 body=2 0802。`LordSkillBaseConfigData` 40 个方略节点（技术 50101–51002、文化 60101–61002，10 层×2，门槛 1000..50000）固化 `server/lord_skill_data.py`。
- 服务端：Player.lord_skill_learned；learn_lord_skill（未知/已学/门槛/同级互斥/跨层前置）；reset_lord_skill_group（扣 200 帝国币、清该树节点、点数不变）；_lord_skill_info 发 skillTreeGroup(5) + techLevel/cultureLevel + skillTreeGroup_is_cleared(4005)；game_logic 256/260；单测+2（143 项全绿）。
- 实机（20:41–20:51；pid 59234；服务端 20:46/20:49/20:50 重启）：60101 野外集训（图 407–409/r1611、r1612、r1624）；60201 战时急救（图 411–412）；重置确认“是否消耗 200帝国币 重置文化？”（图 413/r1632）→ 首实现旧 ✓ 残留（图 414/r1636）→ is_cleared 修复后重连清除（图 415/r1637）、改选 60102（图 416/r1639）、二次重置原地清除且帝国币 1000002044→1000001844→1000001644（图 417/r1640）；技术树 50101 攻城掠地「已改良该技艺」（图 418/r1642）。
- 残留：节点数值效果未接入公式；isFull 未知；techLevel/cultureLevel 自建；focus 树未做；技术树重置仅单测。
- 存档：lord_skill_learned={'50101':1}、lord_skill_points 各 19500、coins['15']=1000001644；证据 analysis/h11_national_strategy_evidence.md；图 407–418；README §87；清单 §CI。

## 113. Round 117（2026-12-28）：H11 节点数值效果接入——训练速度/屯兵上限/城市产量/战斗力 + buffer 下发，实机产量对账（144 项测试）

- 效果解码：attr 3000 训练速度（60101 +10%）、3012 屯兵上限（60102 +1000→6000→7000）、1089/1090/1091/1092 城市产量（50201/50202/50501/50502 +8000/时）、power 每节点 +1000（powerInfo.totalPower）。
- 服务端：lord_skill_learned_nodes/attr_sum/power_bonus/production_rate_bonus；start_soldier_training（single_ms ÷(1+加速) 5000→4545、屯兵上限 6000+attr3012）；settle_resources/build_resource_attr（rate +产量加成/20，食物/石头 360→760；新增 resources_is_cleared(4003)）；_power_info totalPower；_client_buffer_cache 叠加已发展节点 buffer（3012=7000、3000=0.10、1089=8000.0）；单测+1（144 项全绿）。
- 实机（20:56–21:00；pid 59234；服务端 20:56/20:58 重启）：50201 农耕弹窗（图 419/r1651）→ 260 089988031000 → learned(total=2)（图 420/r1652）；存档 tick 对账（last_settle 差 60096ms）：食物 +253.8（≈15200/时）、木材/石料/黄金各 +120.1（≈7200/时）→ +8000/时 生效；HUD 文案仍 +7200（图 421/r1655，客户端本地计算，不读 efficiencyPerSec/buffer 1089/4003）。
- 残留：HUD 产量文案对应未明；60101/60102 缺训练面板实机对照（未定位兵营）；战力 +1000 UI 展示位未定位；其余 attr 未接入。
- 存档：lord_skill_learned={'50101':1,'50201':1}、lord_skill_points 各 19500、coins['15']=1000001644；证据 analysis/h11_national_strategy_evidence.md §8；图 419–421；README §88；清单 §CJ。

## 114. Round 118（2026-12-28）：H11 训练面板实机对照——60102 屯兵上限 → buffer 1253 修复 + 155 入队 1000；HUD 产量根因定位（144 项测试）

- 入口：冷启动→剑士营(1000,625)→建筑面板（图 422/r1660）→训练(1307,554)→Menu_SoldierTraining（图 423/r1661：已达当前屯兵上限 6000 + 提升屯兵上限）。
- 60102 空间管理（260 08c6d5031000→learned total=3，图 424/r1663）后仅发 3012=7000 时冷启动仍 6000（图 425/r1674）→ 根因：面板文案绑定 buffer 1253（累积士兵上限）；修复 _client_buffer_cache：attr3012 加成同额加 1253（6000→7000）+ buffer_is_cleared(4001)=true；单测补 1253 断言（144 项全绿）。
- 修复后（21:12 冷启动 pid 64741）：面板解锁 数量 1000/消耗 10万/01:23:20（图 426/r1675）→ 155 10e80718072000280008abce9430 → SoldierTraining queued number=1000 single_ms=5000、食物 1528814→1428814、主城训练中 01:23:02（图 427/r1677）。
- HUD 产量根因：Pan_TopNCommonL 0x3b5207b5480 汇总 resources[].efficiencyPerSec；PlayerResCtrl 0x3b51cd82780 城内输出=commonEfficiency+efficiencyPerSec×GetPeasantWorkCnt+buildingEfficiency+raidResourceLandEfficiency；仍 +7200 待续。
- 未实机：60101 训练速度（与 60102 互斥+兵力满 6000，仅单测）；战力 +1000 展示位未定位。存档：learned {'50101':1,'50201':1,'60102':1}、coins['15']=1000001644、soldier_train_queue 1000 精锐剑士 single_ms=5000、食物≈142.9 万；证据 analysis/h11_national_strategy_evidence.md §9；图 422–427；README §89；清单 §CK。

## 115. Round 119（2026-12-28）：H11 60301 英雄理财实机（铜币 421/时对账）+ D10 心愿勘查（历史：当时误判配置缺失；R142 更正为配置存在/本服未接入）（145 项测试）

- 服务端：LORD_SKILL_FINANCE_HERO_ATTR=1324；lord_skill_copper_hour_bonus=30×英雄数；lord_skill_production_rate_bonus(rid=7) 并入铜币产量；60302 内政理财不加成；单测+1（145 项全绿）。
- 实机（21:16；pid 64741；服务端 21:15 重启）：文化发展树 60201 战时急救（图 428/r1682，260 08a9d6031000，learned total=4）→ 60301 英雄理财（图 429/r1684，260 088dd7031000，learned total=5）→ 存档 learned {'50101':1,'50201':1,'60102':1,'60201':1,'60301':1}（图 430/r1685）。
- 存档 tick 对账（54.36s）：铜币 +6.357 → ≈421/小时 = 1+30×14 英雄，精确吻合。
- D10 心愿勘查（历史；R144 已接入，见 §140）：2199 ChooseRecruitWish / 2205 GetWishRecruitActiveReward；OnClickWishBtn2 需 showCfg.wishControl + GetWishCfgByPoolId；当时误判无心愿配置表（仅协议 tba 命中；R142 更正：story-1004 有 WishRecruitControlConfig 26 行 + 26 个心愿池 319..549，本服未接入）→ 心愿不可开、不实现不伪造；D10 心愿仍 ❌。 **（R142 更正：story-1004 实际有 WishRecruitControlConfig_replace 26 行 + 26 个心愿池行 319..549；R119 只搜 dev_cfg/device_pbin 故误判；当时本服未接入心愿池 → 当时 ❌；R144 已接入，见 §140；§138 为 R142 记录）**
- 存档：learned 5 节点、coins['15']=1000001644、铜币≈349522（421/时）、训练队列 1000 精锐剑士进行中；证据 analysis/h11_national_strategy_evidence.md §10；图 428–430；README §90；清单 §CL。

## 116. Round 120（2026-12-28）：C4 训练加速再调查——config 原值 48/240（非缺失）、守卫/取数重读、MiscConf 热更实验已回滚（145 项测试，净变更 0）

- 实机（21:24–21:25；客户端 pid 1851；训练队列 1000 精锐剑士进行中）：剑士营建筑面板含「加速」（图 431/r1692）；训练面板进行中（已有 3760/训练中 840/剩余 01:10:00，图 432/r1695）点底部「加速」(1495,991) → 红字“今日可用加速不足，无法加速”（图 433/r1696），无 454。
- 代码：SystemConfigDataCenter 0x3b51cd8de00 maxHour=miscConfList[1].soldierMiscConf.maxAllowedSpeedHourPerDay；0x3b51cd8de80 used=cityQueueInfo.usedTrainSoldierSpeedTimeDayLimit；0x3b51cd8df80 tech=innerCity.techMaxAllowedSpeedHourPerDay；PopupBoxUIUtil.ShowSpeedUpPopupBox 0x3b51a9fe800 L280-381：usedHour=ceil((usedTrainSoldierSpeedTimeToday or 0)/1000)（更正 R100）、remain==0→提示、否则 6003 检查→PopupBox_SpeedupSoldier。proto_CityQueueInfo 无 usedTrainSoldierSpeedTimeToday（仅 11/12/13/21），服务端未发 → usedHour=0；6003×12 在包。
- 更正：analysis/ResMisc.pb 解析字段号（MiscConf.soldierMiscConf=6→SoldierMiscConf.maxAllowedSpeedHourPerDay=8 float；innerCity=2→MiscInnerCityConf.techMaxAllowedSpeedHourPerDay=4 float）；设备原始 MiscConf.pbin（5893B，12-26 安装）与 analysis 副本均 48.0/240.0 → 配置非缺失。
- 热更实验（MiscConf_replace.pbin 追加 field8/field4）经 1379 落盘成功（overlay 5896B、update finish file length>>>3）但冷启动仍被拦 → 方向错误，已回滚（删 hotfix/脚本/设备 overlay；HOTFIX_FILES 与登录断言恢复 2 项；服务端重启）；145 项测试全绿、净变更 0。C4 仍 ❌，下一步查 GetMiscConf 生成/命名与 miscConfList[1].soldierMiscConf 可达性。
- 证据 analysis/c4_training_speedup_evidence.md §6；图 431–433；README §91；清单 §CM。

## 117. Round 121（2026-12-28）：H11 50401 野性呼唤接入打野有效战力 + HUD 产量“客户端本地计算”定论（146 项测试）

- 服务端：hero_hunt.py 新增 LORD_SKILL_BRUTE_ATTACK_ATTR=20800、effective_attack_power=team_power×(1+attr20800)（50401 攻打蛮族攻击 +20%）；resolve_hunt/1327 预估/行军 teamPower 改用；50402 不接线；单测+1（146 项全绿）。
- 实机（21:34–21:35；客户端 pid 2908）：技术改良学 50301 安抚（260 100008fd8803，total=6）→ 50401 野性呼唤（图 434/r1704；260 100008e18903，total=7）→ 存档 learned 7 节点。
- 实机打野未成：进世界→PopupBox_Search（图 435/r1709）→1042 聚焦 3 级怪（图 436/r1712）→点怪未发 990 详情（无 CS/UIName/报错）→ 无 1326/1327/1182 战力对照；50401 仅单测+服务端。
- HUD 产量定论：存档食物 rate 360→400（+50201→eff 800、结算 16000/时），冷启动 HUD 仍 +7200（图 437/r1700）→ 纯客户端本地计算；恢复 rate=360。
- 存档：learned 7 节点、coins['15']=1000001644、resources['2'].rate=360、训练队列 1000 精锐剑士进行中；证据 analysis/h11_national_strategy_evidence.md §11；图 434–437；README §92；清单 §CN。

## 118. Round 122（2026-12-28）：H11 60401 背水一战等攻击加成接入 + 实机打野链路打通（1327/1182 A/B 28055→30393）+ 50501 采石术产量

- 服务端：hero_hunt.py 新增 LORD_SKILL_HUNT_ATTACK_ATTRS=(20800,21200,20200,20000)、effective_attack_power=team_power×(1+可适用攻击加成之和)（50401 +20%/60401 +10%/60601 +10%/61001 +10%；防御/组队/资源点/描述空不接线）；单测 +1 → 147 项全绿。
- 实机（22:34–22:37；冷启动客户端 pid 7238）：50701 灌溉术被拒 POINTS_NOT_ENOUGH（图 438/r1729）→ 学 50501 采石术（260 08c58a031000，total=8，图 439/r1733）→ 学 60401 背水一战（260 08f1d7031000，total=9，图 440/r1737）；存档 9 节点；石头 eff 360→760（15200/时）、settle 253.3/分对账。
- 实机打野链路打通（22:37–22:46；冷启动→主城→世界→等视频结束→放大镜→搜索自动弹「稀有蛮族 0/5＋攻击 15」图 441/r1744、447/r1753→攻击→1326/1327→Menu_MarchFloat 图 442/r1745、448/r1757→确定出征/强行出征/坚持出征→1182→12s 到点结算）。
- A/B：R121 代码 1327=28055.0、HeroMarch START power=28055（=23379×1.2，22:40:05，22:40:18 won，图 446/r1750）→ R122 代码 1327=30393.0、HeroMarch START power=30393（=23379×1.3，22:46:18，22:46:30 won，图 450/r1760）；1327 hex 15002edb46→150072ed46。
- 存档：items 2020/2021/7003=1000/1000/60；coins['2']=356143；coins['15']=1000001644；英雄 14/18/16 均 Lv30；hunt_state kills {211:3}、dead ["9100000001"]；learned 9 节点。
- 发现：界面门槛标签 13000/16000/19000/22000/25000 与配置 field16（15000/20000/25000/30000/40000）不一致待查（图 451/r1732）；搜索自动弹面板偶发失败（22:43:49 一次），冷启动可复现。
- 证据 analysis/h11_national_strategy_evidence.md §12、analysis/r122_hunt_power_ab_server_log.txt、图 438–451、README §93、清单 §CO。

## 119. Round 123（2026-12-28）：G8 打野体力（lordEnergyInfo）消耗/恢复/不足拦截 实机闭环

- 服务端：player_data 新增 lord_energy/lord_energy_inc_ms + lord_energy_now/spend_lord_energy/add_lord_energy（上限 100=LordLvUpdateConfigData.maxEnergy；恢复 360s/点自建）；_lord_info 下发 energy/lastEnergyIncTime；hero_hunt.monster_energy_cost=ceil(level/2)（Lv15→8、Lv30→15）；game_logic 1182/982 打野扣体力、不足拒绝（1183 ret=1 / 983 error_code=1）、未成立退款；单测 +1 → 148 项全绿。
- 实机（23:11–23:15；冷启动 pid 12427；服务端 23:10 重启）：1042→1043 775B 4 怪全活（9100000001 22:46:30 被杀、23:11:56 仅观察到已复活；刷新 300s 为自建规则，边界见 §121）→ 1326→1327 field2=30393 → Menu_MarchFloat（图 452/r1761）→ 1182 → HeroHunt ENERGY spend=15 left=85 → HeroMarch START power=30393 → 23:12:53 arrived won=True（图 455/r1765 怪消失/铜币 35.9万）；存档 lord_energy=85、inc=1798470760766。
- 体力不足实机：存档 energy=5 → 冷启动搜索 1043 592B（3 怪）→ 面板「攻击 15」置灰（图 453/r1767）→ 点攻击无 1326、不弹 Menu_MarchFloat（图 454/r1768）→ 客户端按服务端 energy 拦截。
- 恢复数据层：inc+359999ms→85、+360000ms→86、+720000ms→87；封顶 100 清锚点（单测）。
- 收尾：恢复 lord_energy=85/inc 原值并重启；kills {211:4}、dead ["9100000001"]、items 1500/1500/90、coins['2']=359328。
- C4 再查无净变更（MiscConf 字段/tmerge/守卫/maxHour 兜底 0；UI 脚本不在 mem6–mem22）仍 ❌。
- 证据 analysis/g8_stamina_evidence.md、analysis/r123_stamina_server_log.txt、图 452–455、README §94、清单 §CP。

## 120. Round 124（2026-12-28）：H11 门槛缺陷收口（story-1004 合并表）+ 60601 实机战力 32731

- 根因：客户端 story-1004 `LordSkillBaseConfigData_merge.pbin` 覆盖两树 tier5–10 共 24 节点 unlockPoints → 13000/16000/19000/22000/25000/28000（=UI 标签）；基础表 field16（15000/20000/25000/30000/40000/50000）为未合并旧值；R116–R123 服务端误用。
- 修正：lord_skill_data.py 40 节点 threshold + LORD_SKILL_TIERS 改合并值；校验/techLevel/cultureLevel 同步；单测 149（旧断言 5→7；新增合并门槛边界/260 用例）。
- 实机（23:19–23:27；冷启动 pid 14009）：UI 标签 6000/10000/13000/16000、19000/22000/25000/28000（图 456–457、466）→ 60501 深水捕捞（260 08d5d8031000，total=10，图 458）→ 60601 独立作战（260 08b9d9031000，total=11，图 459）→ 50601 采集术（260 08a98b031000，total=12，图 460）→ 50701 灌溉术（260 088d8c031000，total=13，图 461；R122 同点数被误拒）→ tier8 50801 弹窗「还差 2500 点数」+前往获取→ItemGetWay（图 462–463；未发 260）。
- 60601 战力：1327 field2=32731.0（图 464/r1788）→ HeroMarch START power=32731（23:26:30）→ 23:26:42 arrived won=True（图 465/r1792）；items 2000/2000/120、coins['2']=362425、kills {211:5}。
- 体力恢复实机旁证：ENERGY spend=15 left=72（85→87→72，锚点 1798471480766）。
- H11 行标注自建规则/官方对照⚠️（60401/60601/61001）。
- 证据 analysis/r124_lordskill_threshold_evidence.md、analysis/r124_threshold_server_log.txt、图 456–466、README §95、清单 §CQ。

## 121. Round 125（2026-12-28）：G8 刷新边界实机（4:57.5 仍无 / 5:13.3 已恢复）+ 口径更正（300s 自建规则）

- 口径更正：删除“22:46:30 被杀→22:51:30 重生→5 分钟旁证”表述；改为“respawn_at_ms=击杀+300s（自建；DEFAULT_RESPAWN_SEC=300，CFDG_HUNT_RESPAWN_SEC 可覆盖）；23:11:56 观察到已复活（距击杀约 25 分钟），不能证明恰好 300 秒”；g8 证据 §6.1/清单 G8/README §94/本条同步。
- 边界实机：23:34:48 1182（ENERGY spend=15 left=58，HeroMarch START power=32731）→ 23:35:01.308 击杀（killed_at_ms=1798472101300、respawn_at_ms=1798472401300，delta=300000）→ kill+4:57.5（23:39:58.791）1043 593B=3 怪（primary=9100000003、无 9100000001；图 467/r1799）→ kill+5:13.3（23:40:14.630）1043 776B=4 怪（primary=9100000001 恢复；图 468/r1800）。逐秒 4:59.999/5:00.000 仅单测。
- 客户端显示边界：复活后 1043 含该怪但场景不自动重绘（图 469/r1794），需刷新视图/重进世界。
- 单测 +1 → 150 项全绿（test_hunt_respawn_boundary_300s_search_recommend）；本轮无服务端逻辑变更。
- 顺带：ENERGY spend=15 left=58（72+1 恢复点→58）；到点后存档 items 2500/2500/150、coins['2']=365529、kills {211:6}、energy 59（23:40:48 恢复 1 点）。
- 证据 analysis/g8_stamina_evidence.md §6、analysis/r125_respawn_boundary_server_log.txt、图 467–469、README §96、清单 §CR。

## 122. Round 126（2026-12-28）：story-1004 覆盖表对齐审计（建筑升级实机=合并值、MonsterUnit 消费字段无差异、HeroLv 自建偏差、H3 基线、招募池/奖励对齐）

- 方法：拉取 data_story_1004 217 文件 + base 22 表；analysis/audit_story1004.py 逐表 diff（_merge/_replace/_tmerge）。
- 已对齐：CityBuildingLevelUpConfData（building_levelup.json 已叠加 _merge；427/427 行失配 0；实机 TC 升级页 90万×3/繁荣度 118,050/220,000，图 470–471/r1801–r1802；服务端 prosperity 118050、门槛 220000、时长 166815s 一致；BUILDING_POWER_NOT_ENOUGH 未提交升级）；CastleTechConfData 用 _replace；HeroRecruitGeneralPool（POOL_NAMES 21/21；hotfix=replace+{201,202,203,700}（历史；R141 已改 {201,202,203,500}））、HeroRecruitTotalPool_1（55/55）、RecruitPoolPackageConfig（hotfix==replace）、SoldierConf 无覆盖。
- 消费字段无差异：MonsterUnitConf（12/211 level/soldiers/rewardGroup 未变；仅文本/f6；RewardConfData_3_merge 0 差异）；CityBuildingBasic 仅文本。
- 未消费/仅文本：HeroLotteryPreview、HeroRecommend_1、HeroRecruitMiscConf、BaseHeroRecruitPool、HeroOpenConf、GeneralRecruitController_1、BuildingPowerConf、InnerResourceLandConfData、CombatHeroSkillConf_24（12 技能 desc/效果改动）、MonsterHurtRewardGroupConfData（210 行全改）。
- 自建偏差：HeroLvConfigData（merge 100 行 expId1/2×Lv1–50；expNeed 累计 Lv2=300/Lv30=1,047,400/Lv50=28,697,400；服务端未消费 flat 300/cap30）；基线 server/hero_lv.json。
- H3 基线：MilestoneItem 合并 66 行（server/milestone_item.json）；MilestoneChallenge/OpenTime/Alliance/Zone replace 16/12/15/13 行；552 milestoneInfo 旧 18/16 形状待 H3 对齐。
- 新增：analysis/audit_story1004.py、server/hero_lv.json、server/milestone_item.json、test_story1004_override_alignment（150→151 全绿）；存档未变（build_queue 空；energy 61、items 2500/2500/150、coins['2']=365585、kills {211:6}）。
- 遗留：CombatHeroSkillConf_replace/_1_merge 未拆解；HeroRecruitGeneralConfig 177 新组未逐一验证；MonsterUnit f6 语义未定；其余 200+ 表后续逐项审计。
- 证据 analysis/r126_story1004_audit.md、analysis/audit_story1004.py、图 470–471、README §97、清单 §CS。

## 123. Round 127（2026-12-29）：D13 将印优先 246 实机 1★→5★、1004 碎片合成实机、490/1031/244 规则修正与入口扫描

- 协议：cs_hero.pb 244/245 ComposeHero、246/247 HeroStarUp、490/491 HeroOneKeyStarUp、1031/1032 HeroSurmount、1004/1005 CombineItem。
- 配置/文本：ItemConfData 信物 type77（19000+heroId，158）、将印 type206（27000+heroId，46；27052 芈月将印「仅能用于英雄进阶」）、英雄卡 type72（1009/1011/1041/800xx/9xxxx，159 人）；Text `Menu_HeroUpStarN_Detail`=「有将印时，将优先使用将印完成英雄进阶」；CombineItemConf 1008 行（35 行英雄卡：32000×40→1009、32001×40→1011、32006×40→1001…）。
- 新增数据：`analysis/extract_hero_items.py` → `server/hero_items.json`（sacred 158/surmount 46/card 159）、`server/combine_items.json`（1008 行）。
- 服务端：HERO_SACRED_ITEM 4→158；HERO_SURMOUNT_ITEM/HERO_CARD_ITEMS/COMBINE_ITEMS；star_up_hero 将印优先+信物补足+实际消耗记账；one_key_star_up 复用；surmount_hero 严格校验（INVALID_ITEM/ITEM_COUNT_MISMATCH/ITEM_NOT_ENOUGH）；combine_item；hero_recruit.compose_hero（消耗英雄卡/已拥有转信物）；game_logic 244/1004（→1005+552）。
- 实机：08:37 服务端重启（staged 27052=8/19052=2/32000=40/32001=40/32003=40/32006=40/1041=1）；08:37:49 冷启动 pid 21128；08:39:21 芈月 246 `10020834`→1→2（used 27052×1，leftSurmount 7）；08:40:19 花木兰碎片 1004→1009；08:43:50 布狄卡碎片 1004→1011；08:48:37 长按进阶→仍 246→2→3；08:48:49→3→4（27052×2）；08:48:55→4→5（27052×2）；5★ 面板「已进阶」+将印 2/信物 2 无升红/突破/一键升星。存档 star=5、cost_sacred={"27052":6}、27052=2、19052=2、1009=1、1011=1。
- 入口扫描：`analysis/mem_find_users.py`（numpy）：mem13/mem22 全 Proto 常量引用；`Req_HeroOneKeyStarUp_A2S` 无引用；`RequestHeroSurmount`/`RequestComposeHero` 无引用；`Menu_HeroSurmountSuccess_UGUI` 未加载；`Menu_HeroUpStarN` 仅 RequestHeroUpStar；背包/英雄页/合成后均无 244。
- 测试：`test_d13_hero_star_up_surmount_compose_combine` → 152 项 OK。
- 证据：`analysis/r127_d13_evidence.md`、`analysis/r127_d13_server_log.txt`、图 472–481、README §98、清单 §CS。

## 124. Round 128（2026-12-29）：D13 一键进阶 4739 OneClickLevelUp 实机闭环（背包信物页→PopupBox_RapidAdvancement）

- 新发现：背包「信物」页顶部「一键进阶」→ PopupBox_RapidAdvancement（英雄/技能）→ 确认 → 二次确认 → 客户端发 4739 OneClickLevelUp_C2S（{1:upType, 2:heroLevelUp[{1:heroId,2:heroStar}], 3:skillLevelUp[{1:skillId,2:skillLevel}]} → 4740 空），不是旧 490。
- 实机-英雄：4739 body=14 `1204081010041204081310020801`（16→4★, 19→2★）→ 服务端 OneClickLevelUp upType=1 → 552+4740 → 进阶成功；存档 19016/19019 清空、cost_sacred、base_star 记录（图 482–485）。
- 实机-技能：4739 body=10 `1a0608819b0c10030802`（200065→3 阶）→ stage 2→3 扣 22065×1 → 进阶成功（图 486–487）；技能等级/技能点不变；skillLevel=目标阶。
- 改前对照：旧服务端 generic-empty 4740 时客户端也弹成功但存档未变。
- 服务端：player_data.one_click_level_up（预校验→应用；英雄逐级将印优先/信物补足、技能逐级升阶；错误 SACRED_NOT_ENOUGH/BAD_AIM_STAR/BAD_AIM_LEVEL/HERO_NOT_FOUND/SKILL_NOT_FOUND 不扣）+ game_logic 4739；test_one_click_level_up_4739 → 153 项 OK。
- 1031/244：继续全 Proto 常量+UI 勘察未定位（背包英雄卡无使用/长按；列表/网格/未拥有+/5★+将印/长按进阶/传奇殿堂/筛选均无）；490 无调用方。
- 证据：analysis/r128_d13_oneclick_evidence.md、analysis/r128_d13_oneclick_server_log.txt、图 482–487、README §99、清单 §CS。D13 仍 ⚠️。

## 125. Round 129（2026-12-29）：D11 英雄经验曲线迁移（HeroLvConfigData 累计 expNeed / Lv1–50 / 旧档迁移）+ 实机经验条 0/220000、0/6000；D11b 无经验道具/无入口证据

- 客户端反汇编：Menu_HeroListN L1947（GetHeroLevel(heroId,data.exp)，经验条 R22/R23，等级文字 data.level，领兵 GetHeroLvConfigDataById）；HeroDataCtrl L2064-2087（exp=累计总经验，expNeed 迭代；Lv50 isMax）→ 旧 flat 300 级内经验导致 0/300。
- 服务端：HERO_LV_EXP/HERO_LEVEL_MAX=50/hero_exp_need/hero_level_from_exp/migrate_hero_exp/hero_exp_version；Player.__post_init__ 迁移；_apply_hero_level_ups 累计曲线+attr_point+10/10级+Lv50 封顶；add_hero_exp/hero_level_up 沿用（300/单位自建）。
- 实机：09:11 重启+重连；曹操 30级 0/220000（图 488/r1890）、艳后 10级 0/6000（图 489/r1891）；旧档 exp=0/无版本 → 重启+重连 → 日志 hero_exp_migration uid=7116277387 heroes=15 -> ... Lv30 expNeed=1047400；存档 version=1、exp=1,047,400/27,900；重连后 0/6000（图 490/r1893）。
- D11b：ItemConfData「经验」道具 0 个、无 HeroExp 表、点经验条无请求 → 无手动入口（⚠️）。
- 测试：新增 test_hero_exp_curve_migration_and_levelups；更新 test_hero_recruit_and_growth / test_story1004_override_alignment / test_hero_hunt.py → 154 项 OK。
- 证据：analysis/r129_d11_exp_curve_evidence.md、analysis/r129_d11_exp_curve_server_log.txt、图 488–490、README §100、清单 §CS。

## 126. Round 130（2026-12-29）：D12 技能强化 1024 真实入口 + D5 第三槽 heroSkillSlot(21) 修复 + D17 一键拆卸 100% 返技能点

- D12：真实入口为第三槽装配技能（1018 装入后选中）→「强化」→ 1024 {skillId,heroId,oneKeyLv=0} → 1025+552；主将/固有技不显示升级；纠正 R85–R102 误判。
- 费用：界面读 lvNeedSkillPoints 差值（只技能点）；4★ 实机 60/120/360/600/840/1080/1320；服务端 HERO_SKILL_LEVEL_POINTS 取代 10点+5000铜钱，copper=0。
- 复验：孙武巨石冲击 200002 1350→1290→1170→810→210（费用 60/120/360/600 与界面一致），210<840 跳兑换技能点不发 1024；重登后 Lv5▶6/210/840 保持。
- D5：_hero_entry 补 proto_Hero.heroSkillSlot(21)（extras）+ 空时 2021；1018 曹操持久战/孙武巨石冲击实机第三槽显示；1020 oneKey 后回 + 且重连保持。
- D17：一键拆卸弹窗（返还100%技能点=1140）→ 1020 oneKey（body=1801100e2800）→ 服务端 refund=1140、技能点 210→1350、200002 Lv5→1；hero_skill_spent_points + unequip oneKey 实现；单卸不返还。
- 新发现：5999 ExchangeHeroEquipSkillLocation（teamType=0，当时 generic-empty 未实现；**R132 已实机实现，见 §128**）。
- 测试 154 项 OK：test_hero_equip_skill_protocol（21/2021、返还/重置）、1024 用例费用修正。
- 证据：analysis/r130_d12_d5_d17_evidence.md、analysis/r130_skill_evidence_server_log.txt、图 491–504、README §101、清单 §CS。

## 127. Round 131（2026-12-29）：D10 招募「自动进阶」三星/四星实机 + 服务端实现

- 规则来源：客户端 HoverInfo 3 条 + ItemConfData/TextClient 技能卡/信物文案；492 field9/10；493 field12 levelUpStageInfo。
- 服务端：hero_recruit.apply_auto_stage_up（优先于自动分解；Q3/Q4；need=SKILL_STAGE_SACRED_COST；抽到卡/信物等价 1 信物，need=2 时背包补 1；stage+1 & skill_cost_sacred 记账；连续招募跳过）；493 field12；日志 autoStageUp。
- 实机：20053 锐锋 1→2（已进阶 1阶▶2阶）；预置 stage3+背包信物 3→4（usedFromBag=1，已进阶 3阶▶4阶）；同开自动分解3星时 20049 进阶优先、再抽回落分解（-50 铜币/+20 技能点）。
- 测试：新增 test_recruit_auto_stage_up_492_493；154→155 项 OK。测试种子后恢复干净存档（14 技能/sp 1350/200034 阶1）。
- 证据：analysis/r131_d10_auto_stage_up_evidence.md、analysis/r131_auto_stage_up_server_log.txt、图 505–510、README §102、清单 §CS。

## 128. Round 132（2026-12-29）：D12 技能费用按品质（Q2/Q3/Q4/Q5 实机读数）+ 技能效果按 `CombatHeroSkillConf_24_merge` 接入 + 5999 `ExchangeHeroEquipSkillLocation` 实机

- D12：费用 = 基数(Q2=40/Q3=50/Q4=60/Q5=80) × 档位系数(1,2,6,10,14,18,22,26,30)；Q4 全 9 档实机 60…1800；Q3 实机 50/100/300/500/700、Q5 实机 80/160/480/800、Q2 实机 40/80/240/400/560（后段外推）；`HeroSkillQualityConf` AOEPBIN。修复前旧 Q4 表在 3★/5★ 扣费与 UI 不符，修复后实机：蛮勇侵袭 3→4 扣 480、休整 5→6 扣 700、激怒 5→6 扣 560（日志 quality=5/3/2，UI 一致），重连保持。
- D17：返还改为按品质；3★ 休整 Lv6 弹窗 1650 → 1020 oneKey `refund=1650 skillPoints=5470`；自建 100% 返还/新手期与 80%/禁用未建模（仍未完成）。
- 技能效果：`CombatHeroSkillConf_24_merge` 12 技能生成 `server/data/combat_hero_skill_merge.json`；`hero_skill_merge.py` 渲染描述（value=field2+field8+field3×L，%。实机 200256 27.75%▶30.00%/10级 48.00% 等 5 技能逐项一致）；`hero_skill_kits.py` 5 技能真实 `battle.Skill`（其余 7 个 data-only）；`sim_battle --merge-compare` 同种子 defender_win（28 回合/剩余 0）→ attacker_win（16 回合/691）→ attacker_win（13 回合/745）。
- 5999：交换 `heroSkillSlot(21)` ↔ `heroSkillSlotBackup(75)`；实机孙武第三槽 顺德明辉→蛮勇侵袭（`080e1000` → equipped=[200080] backup=[200263]），6000+552，重连保持。
- 测试：155→162 项 OK（+test_skill_level_cost_by_quality_1024_1025、test_hero_skill_merge 5 项、test_exchange_hero_equip_skill_location_5999）。测试种子后恢复干净存档（14 技能/sp 1350/200034 Lv1/第三槽空/无备用槽），10:43:02 重连。
- 证据：analysis/r132_skill_cost_merge_5999_evidence.md、analysis/r132_skill_cost_server_log.txt、analysis/r132_skill_merge_describe_log.txt、analysis/r132_skill_merge_battle_log.txt、analysis/r132_5999_server_log.txt、analysis/r132_merge_battle_*.json、图 511–544、README §103、清单 §CS Round 132。
- 文档一致性修正（R131 验收）：清单 E4d 主行/§CB 表、E4 总行、README §80 的 E4d 记录统一为“功能实机✅/官方对照⚠️（492 field9/10 → 493 field12）”，与 D10 一致；收尾全库 grep 校验。

## 129. Round 133（2026-12-29）：抽卡线——官方 552 extroInfo 保底计数对照与对齐（D8/D6）

- 官方 552 (`official_rootattr_big/552_004.json`) heroRecruit.extroInfo 320 条：默认 before 0/next 橙 25/紫 5；池 2 before=1/next=24；池 4 橙 50（before0/next50）、紫 2/3；池 202 抽到英雄后 before0/next25。语义：before=已累计未出橙/紫，next=距下次必得还差，before+next=阈值。
- 官方 f39 规则文本：600“每5次招募必得传奇英雄”；15/16“开服持续5日；每5次招募必得传奇英雄”；19“50抽内必赠5选1特选英雄、总计50次”。
- 客户端：Menu_HeroLotteryMain L2369 仅 showTips==ShowNext/ZY 时显示 nextPurple/nextOrange 为“再抽N次必得”；可见池 600/500（R141 前 700） 为规则文本模式 → 计数对齐为数据/协议层（UI 未实机）。
- 服务端：hero_recruit `_pity_cycle`（橙 25/池4=50、紫 5）、extro before=since%P/next=P-before；player_data 552 默认 0/25/5、当前池按 since 重算归一；1288 explicit 默认 25/5。
- 实机：10:51:47 池 600 单抽 20056（未出英雄）→ 552 池 600 beforeO 3/nextO 22、beforeP 3/nextP 2；池 4 nextO 50；池 201 旧档 9/8 归一 0/25。
- 测试：162→163 项 OK（+test_recruit_pity_counters_official_alignment_round133；显式 default (600,10,10)→(600,25,5)）。
- 边界：抽卡保底/概率规则仍自建（5 抽/10 抽/池 600 可出技能卡），与官方每5次必得传奇/每次必赠史诗或传奇/池 19 特选不一致；rareGroup 未下发；D8c 外链边界。
- R135 更正：R133 抽前 552 池 600 0/25 为非当前池默认（当前池 201 since=2/旧字段 9/8）；pity=3 是 pityOrange 2+1；详见 §131。
- 证据：analysis/r133_pity_official_evidence.md、r133_official_extroinfo.json、r133_official_pool_rules.txt、r133_pity_live_log.txt、图 545/r2061、README §104、清单 §CS Round 133。

## 130. Round 134（2026-12-29）：D10 连续招募协议——`continueRecruitNum` 货币/道具不足自动停止（协议+单测；未实机）

- 入口线索：Menu_HeroLotteryMain L2646 CheckLotteryCnt(HRT_Continue)→PopupBox_HeroLotteryContinuous；HeroLotteryUtil L825 HRT_Continue/HRPT_Advanced/coinCost3/Three；可见池 600/500（R141 前 700） 仅普通招募+快速招募（图 546/r2059）→ 未实机。
- 服务端：_affordable_count 按 pool_cost（5连+单抽价）算可支付次数；recruit_type 4/6 或 continueNum>1 → min(30,continueNum)；不足只抽可支付次数并置 continue_stopped；0 次回 493 error（ITEM/RESOURCE/COIN_NOT_ENOUGH）不抽不扣；日志 continueReq/continueAct/continueStop。
- 单测：test_continue_recruit_auto_stop_round134（池1 1200→2抽/1000；300→RESOURCE_NOT_ENOUGH；池2 1000/6→5抽/928→72；0→COIN_NOT_ENOUGH；池600 券2→2抽；券0→ITEM_NOT_ENOUGH；存档保持）；163→164 项 OK。
- 实机：仅重启重连（10:55:39 Login_C2S，干净存档）；连续招募未实机（入口不可见、弹窗脚本未加载）。
- 边界：弹窗字段/停止提示/剩余次数未抓包；493 无专门停止字段（以 pulls 条数=实际次数）；MAX_RECRUIT_COUNT=30、5连+单抽价自建；普通单抽/五连余额不足仍 min(cost,bal) 未改。
- 证据：analysis/r134_continue_recruit_evidence.md、图 546/r2059、README §105、清单 §CS Round 134。

## 131. Round 135（2026-12-29）：R133 保底计数证据矛盾核查 + 旧档 extro 归一（extro_since）+ 验收式实机

- 核查：R133 备份存档 extro={poolId:201, sinceOrange:2, sincePurple:2, beforeOrange:9, nextOrange:8, ...}、pityOrange=2。抽前 552 池 600 0/25 为非当前池默认；当前池 201 发旧字段 9/8（补丁前未按 since 派生，缺陷）；抽池 600 用共享 since=2→3 得 3/22；日志 pity=3 是 pityOrange 2+1。三数据点相容（B 类+记录表述错误）。
- 修复：player_data.extro_since（旧档无 since* 由旧 next*/before* 反推 (10-next)%10）；_hero_recruit_attr 当前池与 recruit_hero 计数改用；单测 test_extro_old_save_normalization_round135（A/B/单抽），164→165 项 OK。
- 验收式实机：注入 poolId=600,since=2,sinceP=2,pityOrange=2（保留旧 9/8）→ 10:57:59 登录 552 池 600 2/23、2/3（原始 hex analysis/r135_552_login_pre_hex.txt）→ 10:58:15 单抽 20052（orange=0,pity=3）→ 抽后 552 3/22、3/2，存档 since=3/pityOrange=3（r135_552_after_pull_hex.txt）→ 恢复干净存档 10:58:44 重连。
- 文档更正：r133 证据 §5、清单 §CS Round 133/D8/§CS Round 135、README §104/§106、update-record §129/§131；图 547–548；日志 analysis/r135_extro_live_log.txt。
- 边界：共享单条 extro（非每池独立）、旧档反推以旧 10 进制公式为前提、抽卡保底/概率仍自建。

## 132. Round 136（2026-12-29）：D6/D7 限定/赛季池官方配置审计——池 19「新人特选」时长修正为 30 天（实机）

- 审计：HeroRecruitGeneralPool_replace(115)+base(24) 逐池对照：26 池名称/价格（f8 1=coin/2=resource/5=item + single/five）/featured（f16+1000==POOL_GROUP）全部一致；700 自建；原始输出 analysis/r136_pool_config_audit.txt。
- 修正：f39 池 19“服务器开启后30天内”→ POOL_DURATION_HOURS[19] 168→720h；15/16=120h 已一致；600=168h 自建、201–203=720h 自建（⚠️）。
- 实机：11:01:24 重启重连，退出旧缓存招募页重进（11:02:00 1287→1288 315B，19 durationTime=720）→ 新人特选页显示「29天22小时 后结束」（前 r2059 为 6天22小时）+ 官方规则文案（50次内必得/剩余 50/50/招募5次 800 -20%/10次必赠史诗或传奇/50次必赠特选传奇英雄）；图 549/r2069；未抽卡未改档。
- 测试：1288 用例增 pools[19].durationTime==720 断言；165 项 OK。
- 边界：抽卡保底/概率当时仍自建（R138 池19 50抽特选、R139 每5次必得传奇、R140 规则表+池19每10抽史诗/传奇均已实现；见 §134–§136）；600/201–203 时长自建；官方开放/结束时间字段未定位；D6/D7 仍 ⚠️。
- 证据：analysis/r136_d6d7_pool_audit_evidence.md、analysis/r136_pool_config_audit.txt、图 549/r2069、README §107、清单 §CS Round 136。

## 133. Round 137（2026-12-29）：extro/pity 按 poolId 分池持久化 + 实机验收

- 修复跨池共享保底计数：extroByPool={poolId:{gainedOrange,totalRecruitCnt,sinceOrange,sincePurple,pityOrange}}；get_extro_states 旧档迁移（归到 poolId 池、缺 since* 反推、pity/池累计取旧全局、其它池 fresh）；recruit_hero 仅更新本次池；552 每池一条由对应池派生；1288 explicit 取最近池 state；extro/pityOrange 仅兼容镜像。
- 单测 test_extro_per_pool_independence_round137（A 抽仅 A+1/B 仍 0/25；B 抽仅 B；隐藏池 2 独立；1288 同池；持久化；旧档迁移 A/B）；165→166 项 OK；更新 extro 断言与三处 run() 清各池 pity。
- 实机：注入 A=600 since2、B=15 fresh → 11:05:01 登录 552 A 2/23、2/3；B 0/25、0/5 → 11:05:20 A 池单抽 20058（orange=0,pity=3）→ 抽后 552 A 3/22、3/2；B 仍 0/25、0/5；存档 extroByPool.600 since3/total43/pity3、15 不变 → 11:05:49 重登保持 → 恢复干净存档 11:06:10。
- 证据：analysis/r137_perpool_extro_evidence.md、r137_perpool_live_log.txt、r137_552_login_pre_hex.txt、r137_552_after_pull_hex.txt、图 550–551、README §108、清单 §CS Round 137。
- 边界：每池 gained/recruitIndex 语义自建；552 仅 25 池（官方 320 条）；抽卡保底/概率仍自建。

## 134. Round 138（2026-12-29）：池 19「新人特选」官方 f39 规则——50 抽上限 + 第 50 抽必赠特选英雄（实机）

- 规则：50 抽内必赠特选英雄之一（孙尚香/李广/廉颇/项楚/汉尼拔）；总计可抽 50 次。
- 实现：NEWBIE_SPECIAL_POOL_ID=19/MAX_PULLS=50/HERO_IDS=(40,48,58,7,23)；recruit_hero 按池 19 累计截断 + 达 50 抽 RECRUIT_LIMIT；第 50 抽强制特选英雄卡（未拥有优先→卡 1040/1048/1058/1007/1023；已有→信物）；specialGranted；日志 limitStop/specialHero。
- 单测 test_pool19_newbie_special_guarantee_round138（total48 五连→2 抽+孙尚香 1040；再抽 RECRUIT_LIMIT；total49 单抽且孙/项已拥有→李广 1048）；166→167 项 OK。
- 实机：注入 total=48 → 新人特选「招募5次」→ 金币确认 → 11:10:17 日志 `RecruitHero pool=19 x2 … newHeroes=[40] orange=1 pulls=[[(20057,1)],[(1040,1)]] limitStop=True specialHero=40` → 结果页 2 张含孙尚香（新 5★，图 552/r2078）；存档 extroByPool.19 total50/specialGranted true/gained1；金币 −396；552 池 19 gained1/idx50/before0/next25 → 11:11:11 再抽 RECRUIT_LIMIT（图 553/r2079），存档不变 → 11:11:46 重登保持 → 恢复干净存档 11:11:59。
- 证据：analysis/r138_pool19_special_evidence.md、r138_pool19_live_log.txt（9 行）、图 552–553、README §109、清单 §CS Round 138。
- 边界：第 50 抽触发；候选/未拥有优先自建；每5次必得传奇（600/15/16）与 10次必赠史诗或传奇当时未重做（R139/R140 已实现，见 §135/§136）。

## 135. Round 139（2026-12-29）：官方 f39「每5次招募必得传奇英雄」（池 600/15/16）实现 + 实机

- FIVE_PITY_LEGEND_POOLS=(600,15,16)；recruit_hero 按池 pity 逐抽，每满 5 抽强制 _ensure_card(featured, allowed)→5★ 英雄卡（未拥有优先/已有→信物）；不受本批已出英雄影响、抽到重置；其余池旧规则；10 连 featured 保留。
- 单测 test_five_pity_legend_round139（5 连第1抽已出英雄仍第5抽传奇；单抽 4→第5传奇并重置/第6不强制；10 连第5/10各传奇）；167→168 项 OK。
- 实机：注入池 600 pityOrange=4 → 万里江山页（r2083 规则文本与 2/22 提示）→ 11:16:02 单抽 → 日志 newHeroes=[8] orange=1 pity=0 pulls=[[(1008,1)]] → 结果页新英雄 8（554/r2085）；存档 extroByPool.600 total5/pity0；552 gained1/idx5/before0/next25；11:16:39 重登保持；恢复干净存档 11:17:00。
- 边界：池 pity 逐抽近似；10 连额外自建 featured 保底；池19十连当时为 featured 12（R140 已改为每10抽史诗/传奇，见 §136）；每次/10次必赠史诗或传奇未逐抽限制。
- 证据：analysis/r139_five_pity_legend_evidence.md、r139_pool600_live_log.txt、图 554–555、README §110、清单 §CS Round 139。

## 136. Round 140（2026-12-29）：逐池 f39 规则表 + 池 19「10 次必赠史诗或传奇」实机阈值−1

- 规则表：server/hero_recruit_rules.json（f39 + 客户端展示逐池抽取）——600/15/16 每5次传奇、19 每10抽史诗/传奇 + 50抽特选 + 上限50 + 720h；服务端 POOL_RULES 派生 FIVE_PITY_LEGEND_POOLS=(15,16,600)、TEN_PITY_EPIC_POOLS=(19,)、RULE_POOL_IDS、NEWBIE_SPECIAL_* 与 POOL_DURATION_HOURS。
- 实现：规则表池只按 f39 执行；池 19 移除通用 5 抽保底与 10 连 featured 12，改为累计每满 10 抽强制 _ensure_card(featured, allowed)→史诗/传奇英雄卡（未拥有优先/已有→信物）；第 50 抽特选后置覆盖；ten_epic 入 info 与 492 日志 tenEpic/fiveLegend。
- 单测 test_round140_pool_rules_and_thresholds：规则表断言；19 十连第 1 抽技能 20053/第 10 抽 1012（ten_epic=[9]）；19 累计9→五连第 1 抽 1012、第 5 抽技能、total14/since0/pity0、再抽 15→since1/pity1；15 pity4→27/1027、16 pity4→1/1001、pity0/total5、552 分池；更新全池测试；168→169 项 OK。
- 实机：注入池 19 {total9,since2,pity2,gained0,specialGranted false}（保留 201）→ 11:21:40 登录 552 池 19 2/23、2/3、idx9 → 新人特选页（图 556/r2089）→ 招募5次 → 确认 800 → 11:22:41 日志 `RecruitHero pool=19 x5 … spentGold=800 newHeroes=[12] orange=1 pity=0 skillPoint+50 pulls=[[(1012,1)],[(20004,1)],[(20020,1)],[(20057,1)],[(20024,1)]] … limitStop=False specialHero=0 … tenEpic=[0] fiveLegend=[]` → 493(109B) → 552(9283B) → 结果页 5 张（萨拉丁 5★ 新 + 进裂/连击/谋略训练/怒不可遏，图 557/r2093）、技能点 +50、金币 1000000019→999999219；存档 extroByPool.19={gained1,total14,since0,sinceP0,pity0,specialGranted false}、英雄 15→16；552 池 19 0/25、0/5、gained1、idx14（池201 2/23、池600 fresh）；11:23:53 重登保持；11:24:22 恢复干净档。
- 扣费：满 5 抽实扣 800（无 396 差异）；396 仅 R138 total=48 截断为 2 抽场景；重登金币 999999999 为沙盒补足。
- 证据：analysis/r140_pool_rules_and_ten_pity_evidence.md、r140_pool19_ten_pity_live_log.txt（10 行）、r140_552_login_pre_hex.txt、r140_552_after_pull_hex.txt、图 556–557、README §111、清单 §CS Round 140。
- 边界：15/16 仅单测；5/10 抽重置细则自建；池 19 页面仅五连（第 10 抽落第 1 张）；规则表池不叠加通用 5 抽（600/15/16 保留 10 连 featured）；其它池仍通用自建；每次必赠史诗或传奇未逐抽限制。

## 137. Round 141（2026-12-29）：官方英杰池 500 纠错/对齐（D18b，实机）+ AOEPBIN 阻塞复核（D9/D18b）

- 官方配置发现：pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin（330行）row 500 = {1:500,2:8,8:{3:1,4:5,5:2055},11:1000,12:传奇英杰,13:每次普通招募获得10点技能点，并赠送随机英雄或技能,15:4997,16:26,18:10,19:ui_n_menuhero,20:legend,28:3,36:200,38:1,40:99999,50:1026}；HeroRecruitGeneralConfig_replace(65535) 57 行传奇英杰（heroId 1–56+154）。story-1004 replace(115行) 无该行 → 此前“官方无 type=8 池”误判。
- 实现：analysis/r141_patch_pool500_yingjie.py 把官方 500 行原样并入 server/hotfix/HeroRecruitGeneralPool_replace.pbin 并删旧 700 行（119行/88664B/md5 9301dd1d5f3612e75751267a6407da42；改前备份 _hotfix_before_r141_pool500.pbin）；hero_recruit YINGJIE_POOL_ID=500、POOL_GROUP[500]=1026（featured 26 赵云）、POOL_NAMES[500]=传奇英杰、POOL_COST_CFG[500]={item:2055,single:1,five:5}、MISSING_GROUP_POOL_IDS 700→500、YINGJIE_HERO_IDS=官方 57 名（前20实机枚举优先+其余37官方表序）；抽取/激活逻辑不变。（历史 R98/R99；R141 已改官方 500）
- 单测 test_yingjie_official_pool500_config_round141（常量/57名单；热更表 row500 逐字段、700已删、600/201保留；单抽女帝1015+2055 5→4+is_collector_hero+attr_point=10；1288/1481 含500不含700；1337 含2000026/2000015；552 extroInfo 含500）；旧 yingjie 测试 note/列表/预览改 500；169→170 项 OK。
- 实机：恢复干净档+注入2055×5 → 11:45:45 登录 552(8961B)+1379(73583B) → 设备 overlay md5 9301dd1d… 一致 → 回主城重进招募 11:46:39 1287→1288(315B) → 左侧「传奇英杰 可招募 5」/按钮「英杰招募 1（券）」/官方文案「每次传奇英杰招募必赠传奇英雄并激活该英雄的传奇英杰状态」/「今日招募次数上限：200」（图558/r2104）；券0时客户端弹「传奇英杰招募券不足」（r2103，未发492）；11:47:38 492 body=17 38004001100120001808480008f4035000 → 日志 RecruitHero pool=500 x1 spentItem={'item_id':2055,'amount':1} newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154,1)]] → 493(41B) → 552(9296B) → 新英雄/视频页「获得英雄陆逊/陆逊已激活传奇英杰状态/陆逊5★英杰」（图559/r2106）；存档 extroByPool.500={gained1,total1,since0,sinceP0,pity0}、2055 5→4、英雄15→16、陆逊 is_collector_hero=true/attr_point=10/star5、sp 1350→1360；552 池500 0/25、0/5、gained1、idx1（600 fresh、201 保持 2/23）；11:48:19 重登保持；11:48:51 恢复干净档。
- AOEPBIN 复核：AtlasRewardData.pbin(600B md5 a261e725…) / CollectorHeroConfData.pbin(25215B md5 803f3ab6…) APK 与设备缓存一致，AOEPBIN/AES-256-GCM（64B 头，plain 520·25135/stored 536·25151/salt 16B）；密钥需官方登录服务器凭证经 PbinKeyProvider.InstallServerToken+PbinKeyDerivation（HKDF AOE-PBIN-SERVER-ROOT-v1/AOE-PBIN-AESGCM-v1、23 int32、AOE-PBIN-AAD-v1）派生，沙盒无凭证；Frida 扫 rw- 12,869MB/5,063 区间解密表头 0 命中（仅类型名与 AOEPBIN 密文）；1GB Lua 堆（mem23）无 showCfg 明文行表；UI 数字全部来自服务端 atlasTask；CollectorHeroConfData 字段为殿堂/激活配置、不含英杰池规则。D9 官方阈值/奖励仍 ⚠️；D18b 官方池已对齐、概率/保底/优先顺序仍自建 ⚠️。
- 证据：analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md、r141_pool500_live_log.txt（22行）、r141_patch_pool500_yingjie.py、_hotfix_before_r141_pool500.pbin、r141_frida_scan.py、r141_memscan2/3.out、r141_maps.txt、mem23/arena.bin（仅本地）、图 558–559、README §112、清单 §CS Round 141。
- 边界：官方500行无f39→概率/保底/优先顺序自建；今日上限200仅客户端展示、服务端未强制；依赖1379热更（story-1004原表无500行）；五连入口客户端隐藏仅单测；前20优先顺序自建；其余37英杰未逐一激活实机；D10/D13/D15/D16本轮未推进。

## 138. Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）；R144 已接入心愿（§140）

- 规则：row 500 f36=200「今日招募次数上限：200」；server/hero_recruit_rules.json 新增 daily_limits.500={daily_limit:200,source,rule}；hero_recruit.DAILY_LIMITS 派生（缺表回退 {500:200}）。
- 实现：recruit_hero 每日上限块（池19上限后、英杰券预检前）：状态 hero_recruit.dailyLimitCounts[pool]={date,count} 持久化、本地日期跨日归零；remain<=0 → 493 RECRUIT_LIMIT 不抽不扣；count>remain → 截断（daily_limit_stopped）；抽后计数同步 poolDaily[500]=当日计数（552 recruitLimit.dailyRecruitTimes 对齐）；info daily_limit_stopped/daily_limit/daily_used；492 日志 dailyStop/dailyUsed/dailyLimit。
- 单测 test_yingjie_daily_limit_200_round142（199→单抽第200次成功、count=200、552 dailyRecruitTimes=200、再抽 RECRUIT_LIMIT；198+五连→只抽2扣2券；跨日归零；池600不受影响；存档保持）170→171 项 OK。
- 实机：干净档+2055×5+dailyLimitCounts.500={2026-12-29,199} → 11:52:53 登录 552(8968B)+1379(73583B) → 11:53:19 单抽（第200次）492 body=17 38004001100120001808480008f4035000 → 日志 RecruitHero pool=500 x1 … newHeroes=[154] … dailyStop=False dailyUsed=200 dailyLimit=200 → 493(41B)+552(9297B)；存档 dailyLimitCounts.500={date:2026-12-29,count:200}、poolDaily.500=200、2055 5→4、英雄15→16、sp1350→1360（图560/r2109 上限前、图561/r2112 第200次后可招募4）→ 11:53:55 第201次 → 客户端仍发492 → RecruitHero rejected pool=500 x0: RECRUIT_LIMIT（493 38B hex=002408ed0310241801220d524543525549545f4c494d49542894d3bbffab3430fbd3bbffab34）→ 客户端通用弹窗「protoId: 492 errorCode: 1」（图562/r2113），存档不变 → 11:54:23 重登保持（552 recruitLimit[500] dailyRecruitTimes=200/totalRecruitTimes=1/durationToFresh=43527）→ 11:54:52 恢复干净档。
- D10 心愿复核（纠错；R144 已接入，见 §140）：s1004_WishRecruitControlConfig_replace.pbin（1635B/26行；65535版4634B/81行）可读；story-1004 HeroRecruitGeneralPool_replace 含26个心愿池行 id 319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549；样例319心愿招募 type=4 帝国币198/928 f11=500 f15=96 f36=200；322周年心愿/326开拓心愿/368起航心愿/549新服心愿 f11=250 f36=250；Wish 行 319 {1:1,2:1,3:{1:1,2:160,3:10,4:1},4:[{1:48,2:2300222},{1:88,2:2300223},{1:148,2:2300224}],5:'0'}、368 门槛 25/50/80；协议 2199/2205。R119“无心愿配置表”不完整（只搜 dev_cfg/device_pbin）。当时本服 POOL_GROUP 未含319..549、未消费 Wish 表/2199/2205 → D10 心愿当时 ❌/未实现（R144 已接入，见 §140）；性质更正为“官方配置与池行存在（story-1004），当时本服尚未接入 26 个心愿池与选心愿/领奖流程（R144 已接入）”。
- 证据：analysis/r142_yingjie_daily_limit_and_wish_recheck_evidence.md、r142_yingjie_daily_live_log.txt（13行）、_save_before_r142_yingjie_daily.json、图560–562、README §113、清单 §CS Round 142。
- 边界：客户端未本地化上限文案（通用 protoId:492 errorCode:1）；今日上限200为静态文案；本地日历日；五连隐藏仅单测；f40=99999总上限未强制；跨日仅单测；心愿仅复核未实现（R144 已接入，见 §140）。（历史记录；R149：装备锻造已实机闭环，见 §145）
- 下一批：D10 心愿池接入（26池+Wish表+2199/2205+实机）→ D9 官方奖励/阈值（AOEPBIN ⚠️）→ D13 悬项 → D15/D16。

## 139. Round 143（2026-12-29）：清单/D18b 状态列与旧句修正（700/type=8）+ D9 图鉴领奖奖励按图标旁证对齐（实机）

- 状态列修正：D18 状态列「英杰池 700 为自建方案」、D18b「自建英杰池 700」→ 官方 500「传奇英杰」事实（type=8、名称传奇英杰、2055 券 1/5、featured 26 赵云、57 英杰、每日上限 200 已服务端强制(R142；R141 时仅客户端展示)；概率/保底/优先顺序自建；700 已移除、依赖 1379 热更）；D18/D18b 正文 R99 段/自建 700 描述加历史标记并补官方 500 事实。
- 旧句清理：清单/README/update-record 中 `可见池 600/700`→`600/500（R141 前 700）`、`hotfix=replace+{201,202,203,700}`→`{201,202,203,500}`、`700 英杰招募官方无行（自建）`→`500 传奇英杰官方行在 story-65535`、`700 英杰招募：…`→`500 传奇英杰（R141 前自建 700；…）`；R98/R99 历史段逐条加「历史/R141 已改官方 500」；d18 证据顶部加当前状态横幅；d8c/r133/r134/r136 证据同步修正；保留的「官方无 type=8」仅纠错语境。收尾一致性 grep 加入 700/type=8/英杰池。
- D9 奖励对齐（图标旁证）：官方图鉴豪礼行图标（金/紫“胡须头像币”×1/×2，r2097/r2124）与 ItemConfData 23002 通用传说信物(q5,金)/23001 通用史诗信物(q4,紫) 背包图标一致（r2121/r2122）；原自建 30137/30136 图标不一致。player_data.ATLAS_TASK_REWARDS 改 {1..10:[(23002,1)]},{13..19:[(23001,2)]}；单测 test_hero_atlas_task_1466_grants_reward 更新（id1→[(23002,1)]；新增 id13→[(23001,2)]）；171 项 OK。
- 实机（图 563–567；r143_d9_reward_icon_live_log.txt 12 行）：进度豪礼页（图563/r2124）→ 12:02:54 领取 id=3（1466 body=2 0803）→ 日志 GrantAtlasReward id=3 granted=[{'id': 23002, 'n': 1}] → 弹窗金胡须头像币×1（图564/r2125）→ 12:03:09 领取 id=14（080e）→ GrantAtlasReward id=14 granted=[{'id': 23001, 'n': 2}] → 弹窗紫胡须头像币×2（图565/r2126）→ 存档 hasReward id1/2/3/13/14=true、items 23001 2→4、23002 1→2、旧 30136=30137=2 未动 → 12:03:38 重登保持（552 8981B、atlasTask id3/id14 hasReward=1、17 行）→ 12:04:08 恢复干净档（15 英雄/无 23001/23002/30136=30137=2/claimed 仅 1,2,13/金币 1000000019）。
- 边界：奖励道具为图标旁证（非 AtlasRewardData 直读；官方 rewardId 数值仍未知）；档位阈值 num 仍自建 → D9 官方对照仍 ⚠️；图 566/567 为注入态（已恢复干净档）。R142 英杰每日上限 200 已完成实机（§138；即监督“下一批”项）。
- 证据：analysis/r143_checklist_corrections_d9_reward_icon_evidence.md、r143_d9_reward_icon_live_log.txt（12 行）、图 563–567、README §114、清单 §CS Round 143。
- 下一批：D10 心愿池接入（26 池 319..549+WishRecruitControlConfig+2199/2205+实机）；奖池推荐/复刻日历；D13 悬项；D15/D16。

## 140. Round 144（2026-12-29）：D10 心愿招募接入（26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡；实机，175 项测试）

- 目标：D10 心愿真正接入——26 个官方心愿池（319–549，story-1004，非自建行）加入服务端池体系；WishRecruitControlConfig/WishSelectPoolConfig 解析；2199 选心愿、2205 领档位奖励、552/1288（wishControl/extroInfo/wishPoolRewardIdSet）、493 field14；实机看到/打开心愿池页签、选愿、抽卡、领档位奖励并重登保持；单测覆盖；不确定处标自建、官方对照 ⚠️。
- 官方配置（analysis/r144_build_wish_config.py → server/wish_recruit.json 160,430B）：26 池行（f2=4/f8 价格/f12 名称/f15 sort/f18=10/f19/f20/f28/f36=200|250/f39 规则文本/f44=wishConfigIdx/f45-48 wishBgId；330/478 f16=30 f50=1030）；WishRecruitControlConfig 26 行（wishId=1；slotInfo{slotId,guaranteedCount,wishPoolId,intoLimit}；activeRewardInfo{recruitCnt,rewardId}）；WishSelectPoolConfig 27 行（26 个被引用/80 候选；typeId 1=英雄/2=技能）；奖励包：2300222/223/224→30092 限时卡池招募券×1/3/5；2300311/312→7003×100、2300313→×200、2300326/327/328→×100；2500285→42123 30天祥云祈愿头像框×1。
- 服务端：新增 server/wish_recruit.py（wishState/choose_wish/claim_active_reward/build_wish_control/wish_reward_id_set）；hero_recruit.py（WISH_POOL_IDS 并入 POOL_GROUP 25→51/NAMES/COST_CFG/SKILL_POINTS/DISPLAY_POOL_IDS 20→46 条 field1；_draw_wish_one 官方候选等概率；_wish_draw_batch 逐抽积分/保底/提前完成/完成停分/多槽；跳过通用 5 抽/10 连保底；493 field14 wishSlotInfo；预览=候选并集；wish 日志字段）；player_data.py（extroInfo field12 wishControl 51 池、未选也发 slots 全 0；heroRecruit field43 wishPoolRewardIdSet packed）；game_logic.py（2199→2200+552；2205→552+2206{1:ItemArray}；错误 error_code=1）。
- 语义：WhetherToDisplayWishPool 仅判池行 f44；GetWishCfgByPoolId 用 wishControl.wishId(1) 匹配 wishPool[].wishId；slots 以 slotId 作数组下标→稠密升序全量；guaranteed=官方 guaranteedCount；beforeGua=心愿积分（每抽+1/五连 5 分；达阈值下一抽必得；提前抽到同样完成；完成后停分）；GetWishRewardState=activeRewarded[recruitCnt]==true；2205 rewardIndex=recruitCnt 阈值（实机 50/100/160 证实；兼容 1-based）；领奖条件 extro.recruitIndex>=recruitCnt；wishPoolRewardIdSet=finishWishReward 汇总（官方 552 样本语义；客户端不读）；493 field14 供 Popup 显示「心愿英雄/已实现/必得」。
- 单测（171→175 OK）：旧断言 1288 20→46、552 25→51、POOL 25→51；WishRecruitRound144Tests 4 项（配置/2199/抽卡+保底+提前完成+493 field14/2205+重登+7003 包）。
- 实机（图 568–583；r144_wish_live_log.txt 127 行）：26 心愿池页签（起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…；需重进刷新 1379）→ 376 起航特选两槽（0/90、0/180；档位 50/100/160；上限 250）→ 选愿页官方 6 候选（荆轲/SP关羽/吕布/黄忠/张飞/张良）→ 2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a → 选荆轲+张良 → 抽 160 次（第1个五连 pull1 荆轲提前完成 wishFinished=[1] beforeGua=0 intoCount=1；第2个五连 pull4 张良提前完成 wishFinished=[2] beforeGua=8；新英雄 88/37/81/70/53/59；sp 1350→2950）→ 弹窗「心愿英雄/已实现/张良 5/180」→ 2205 50/100/160（08f8021032/08f8021064/08f80210a001）→ 2300311/312/313 → 7003×100/×100/×200（2206 30/31/32B）→ 弹窗×100/×100/×200；items[7003] 150→550；档位依次绿勾；重登（552 12,916B）160/160/三档绿勾/两心愿 1/1 保持；恢复干净档（552 11,078B）15 英雄/sp 1350/7003=150/无 99103/无 wishState，面板 0/90、0/180、0/160。
- 边界（官方对照 ⚠️）：概率提升曲线未找到→候选等概率自建；intoCount/isFinishWish/addTimeSec/finishWishReward 语义/时机自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读；7003 是道具入包；Popup 仅槽 1/2。（**R146 更新**：保底强制/330/539 已实机；跨赛季已实现并实机；7003 已核对；概率曲线仍自建、resWishVersion 仍未发；见 §142）
- 证据：analysis/r144_wish_integration_evidence.md、r144_wish_research_a.md、r144_wish_research_b.md、r144_wish_data.json、r144_build_wish_config.py、r144_wish_live_log.txt（127 行）、r144_wish_live_logcat.txt、_save_before_r144_wish.json、_save_after_r144_wish_live.json；图 568–583；清单 D10/§CS Round 144；README §115。
- 下一批：D9 官方阈值（AOEPBIN ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §141）→ D15/D16 天赋装备 → 奖池推荐/复刻日历。

## 141. Round 145（2026-12-29）：D13 悬项——升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果，176 项测试）

- 属性点结论：HeroStarConfigData.pbin 为 AOEPBIN 不可读；客户端运行时读数：StarConfig.giveAttrPoint 仅 4★=20、其余 0（预览 4★=+20 r2169/5★=+0 r2173；R88 [552,247] 后成功弹窗读当前新阶：3★→4★ +20 r2170、4★→5★ +0 r2174；R86/R88 的 +0 是当时 [247,552] 读旧阶 3=0）。+0/+20 非服务端字段缺失，但服务端此前未发放 giveAttrPoint。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- 服务端：player_data.HERO_STAR_ATTR_POINTS={4:20}、_grant_star_attr_points(attr_point += gain; attr_point_from_star += gain)；star_up_hero(246)/surmount_hero(1031) 调用，one_key_star_up(490)/one_click_level_up(4739) 复用之；info attrPointGain/attrPoint；game_logic 246 日志追加；初始/旧档 4★+ 不追溯（官方对照 ⚠️）。
- 单测 175→176 OK：Round145StarAttrPointTests.test_star_up_attr_point_round145（246 3→4 10→30/4→5 不变；2→3 不变、3→4 +20；1031/490/4739 均 +20；4739 失败预校验不扣不发；直接 info；初始 5★/4★ 不追溯）。
- 实机（图 584–597；r145_attr_point_live_log.txt 14 行）：干净档+注入 19004=4 → 艳后 3★ 战力 3570/加点 10（r2167/r2168）→ 四阶面板 +20/需求 4/2（r2169）→ 246 body=4 08041004 → HeroStarUp hero=4 star=3->4 cost=2 used=[(19004,2)] left=2 attrPointGain=20 attrPoint=30 → 弹窗 +20/战力 3710（r2170）→ 4★/加点 30（r2171/r2172）→ 五阶 +0/需求 2/2（r2173）→ 246 08041005 → attrPointGain=0 attrPoint=30 → 弹窗 +0/战力 3850（r2174）→ 5★ 加点仍 30（r2175）→ 重登 552 11,088B/hero4 attrPoint=30/加点 30（r2176；存档 star_level=5, attr_point=30, attr_point_from_star=20）→ 恢复干净档（3★ attr 10/加点 10，r2177）。
- 1031/244 入口复核（负结果，图 584–586）：5★曹操进阶面板仅已进阶（r2161）；英雄卡 1011 无使用（r2163）；将印 27052 无使用（r2165）；mem23 扫描 RequestComposeHero/RequestHeroSurmount 仅 HeroNet 方法名表（0x2e34688/0x2e34808）、无已加载调用方；Menu_HeroSurmountSuccess_UGUI/Menu_HeroDetails 仅 UIName 元数据；APK 无 Surmount 配置表、TextClient 无“升红”文案 → 当前客户端无 1031/244/490 入口；协议/服务端/单测保留 → D13 仍 ⚠️。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- 证据：analysis/r145_d13_attr_point_and_entry_evidence.md、r145_attr_point_live_log.txt（14 行）、_save_before_r145_attr.json、_save_after_r145_attr_live.json、图 584–597、清单 D13/§CS Round 145、README §116。
- 下一批：D15/D16 天赋装备（先勘查可做项）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余；心愿后续。

## 142. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）

- 目标：收口 R144 心愿剩余高优项（保底强制实机、330 intoLimit=2 重开、539 三槽、赛季池跨赛季规则），核对 7003 道具→货币，复核概率曲线字段。
- 服务端：`wish_recruit.py` 新增赛季规则（`current_season_id/ensure_wish_season/mark_wish_finished`、2199 `WISH_SEASON_HERO_USED`/`WISH_SEASON_LIMIT`）；`hero_recruit.py` 每赛季 2 英雄记录；`player_data.py` 552 首包前 ensure；`server/wish_season.json`（默认 10087）；`tests` 新增 `Round146WishSeasonTests`（176→177 OK）。
- 实机（12:48–13:11；图 598–628；日志 78 行）：① 539 三槽（芈月 2000052/嬴政 2000079/陆逊 2000154）+保底强制（注入 49→50/50→`wishGuaranteed=[1] wishFinished=[1]`、`pulls=[[(19052,1)]]`）+4 五连 22 抽三心愿完成；2205 领 20 档→7003×100、items 150→250、顶栏帝国币不变；178 使用 86→items 164、coins[15] 1000013746→1000013832。② 373 赛季心愿：曹操 2000018+吕布 2000037、注入 24→第 2 抽保底 `pulls=[[(19018,1)]]`、wishSeason obtained/everObtained；切 10088 后 0/25、0/50、0/40；再选曹操 `WISH_SEASON_HERO_USED`（客户端 errorCode 1）；改选屋大维 2000034 成功；非赛季 539 保留（activeRewarded [20]/total 22/7003 164/coins15 1000013832）。③ 330 技能心愿：0/2、选沉默誓言、59→60/60→保底 `pulls=[[(20012,1)]]`（intoCount=1）；2199 选波澜攻势 `action='reopen'`（0/60、intoCount=1）；再保底 `pulls=[[(20079,1)]]`（intoCount=2、2/2、4/120）；2/2 后客户端无许愿入口；点已实现卡片客户端 Lua 报 `selectWishPoolCfg` nil 未发 2199 → `WISH_CONVERT_MAX` 仍仅单测。
- 概率曲线负结果：1004 26 池 guaCntFluctuation 全 0；65535 仅 14 行非 0 不含 26 池；rareId 分布 {3:38,2:1474,1:318}、needRedDot 全 1；mem23 无 Lua 读取 → 仍自建 ⚠️；resWishVersion 未发。
- 边界：官方对照 ⚠️（赛季协议/滚动模拟、概率曲线、resWishVersion、rareId/needRedDot/guaCntFluctuation 未用）；`WISH_CONVERT_MAX`/`WISH_SEASON_LIMIT` 兜底/2500285 228 档/高级招募/其余 22 池仅单测/配置；beforeGua 注入态；330 客户端 Lua 边界；干净档已恢复（15 英雄/22 道具/7003=150/coins[15]=1000013746/无 wishState/wishSeason=None）。
- 证据/文档：`analysis/r146_wish_remaining_evidence.md`、`r146_wish_remaining_live_log.txt`、三份存档快照、图 598–628；清单 D10/§CS Round 146、README §117、本 §142。
- 下一批：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募、概率提升曲线。

## 143. Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（179 项测试）

- 目标：D15/D16 勘查与可做项落地；HERO 天赋表 HeroTalentConfData 为 AOEPBIN（不可读），HeroTalentTraitConfData 可读 25 行；武器/装备系列表可读。
- 入口/协议：英雄页「尚无天赋」→ `Menu_HeroTalentMain`（8 节点）→「激活」`Menu_HeroTalentActive`（信物背包/一键放入）→ `1213 ActivateHeroTalent {1:heroId,2:talentId,3:items,4:traitId}`（1214 空包 + 552）；talentId=1..8=节点 I..VIII；traitId 自动携带（曹操 III/V/VI/VII/VIII=304002/305008/306003/307001/308001）；837 未由 UI 发出（服务端显式拒绝）。
- 服务端：`hero_talent.py`/`hero_talent.json`/`talent_tokens.json`（官方 type77/78→161 信物）/`talent_traits.json`（官方 25 trait）；game_logic 1213/837；player_data talent(18)+属性（III 谋略+20、VII 谋略/守备+13）与 equip_skill_slots（槽2 三条件）；147 新测试 2 项 → 179 OK。
- 实机（13:29–13:42；图 629–662；日志 315 行）：腓力四世 I–IV（谋略 252.90→272.90；已装配 200065；1018 slot=0）；曹操 I–VIII 全部激活（守备 313.50→326.50、谋略 256.50→289.50、战力 9975→10435、树全金「已激活」）；重登保持（552 10994B）；信物扣减 23001 60→0/19201 30→26/23002 12→4；恢复干净档。
- 技能槽位：`PopupBox_ItemGetWay`「解锁技能槽位」三条件（等级20/固有技能Lv10/天赋II）实机；天赋 II 已达成；注入固有 Lv10 后客户端仍显示未达成 → 第二装配槽实机未闭环，仅单测。
- D16 勘查（未实现）：HeroWeapon 等 13 表可读、协议 20+ 已列；英雄页双剑=兵种专精 tooltip，未找到武器/装备入口。（历史记录；R148：铁匠铺入口/资源已通、D16 仍待实现，见 §144）（历史记录；R149：装备锻造已实机闭环，见 §145）
- 边界：官方对照 ⚠️；描述随英雄不同（腓力 V 覆盖）；天赋效果仅 III/VII 面板生效；天赋核心/重置/觉醒未做；注入态已恢复（`_save_before_r147_talent.json`）。
- 证据/文档：`analysis/r147_hero_talent_evidence.md`、`r147_hero_talent_live_log.txt`、`_save_after_r147_talent_live.json`、图 629–662；清单 D15/D16/§CS Round 147、README §118、本 §143。
- 下一批：D16 武器/装备（先定位入口；2628/2630 + 552 字段或 2964–2971）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。

## 144. Round 148（2026-12-29）：D16 装备/锻造——铁匠铺入口/资源补齐（3D 场景实机）+ 表/协议勘查 + 1288/552/热更表武器池（装备锻造 UI 未闭环，180 项测试）（历史记录；R149：装备锻造已实机闭环，见 §145）

- 入口：主城展开菜单「铁匠铺」→ `Menu_EquipageIronShop`（建筑 239；官方文本“铁匠铺锻造装备/30级装配一件”）。
- 资源（I4）：补推 Puffer-4（267 文件 151MB；blacksmith_shop 170 文件）、puffer0 characters/a/object（60 文件）、puffer1 characters/a/soldier（403 文件）+ ui/atlas/{module,puffer}（1429 文件）→ chown/chmod + 重建 DynamicResIndexCache + 冷启动 → 铁匠铺 3D 场景/装备锻造入口渲染（图 665/r2316）。平铺风险：`adb push dir remote/` 会平铺，已 mv 归位；后续先 mkdir 再 push dir/.。
- 勘查：HeroArmsConf 61 行/ArmsRefiningConfig 59 行/HeroWeapon* 13 张/WeaponRecruit* 可读；GeneralLottery*/Lottery* AOEPBIN；装备锻造池 10001–10019（type20/21）；协议 1288 field9/10、552 heroRecruit 44/45/48、heroArmsInfo(190)、heroWeaponInfo(152)、2628/2630/2545/2595/2603/2605/2662–2669、2964–2971、492 武器扩展 11–16。
- 服务端：hotfix HeroRecruitGeneralPool 119→138 行（并入 10001–10019 原始行；备份 .r147.bak；1379 79228B 实机）；1288 field9/10；552 field44/45/48（weaponRecruit 状态）；field1 保持 46（试加后回退）；180 测试 OK（Round148WeaponEquipPoolTests）。
- 未闭环：Menu_EquipageMakeLottery 仍“拉取奖池 服务器下发数据为空”自关（数据源未定位；GeneralLotteryPoolConf AOEPBIN/module_weapon.tba 混淆）；492 锻造/装备背包/装备/精炼/符文石/重置未实现（D16 ❌/⚠️）。（历史记录；R149：装备锻造已实机闭环，见 §145）
- 干净态：未注入存档（15 英雄/22 道具/7003=150/无 talents/无 weaponRecruit）；证据 `analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`、`r148_equip_weapon_live_logcat.txt`、图 663–667；文档 清单 D16/§CS Round 148、README §119、本 §144。
- 下一批：D16 续（奖池数据源/武器状态与装备）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。

## 145. Round 149（2026-12-29）：D16 装备锻造实机闭环（492 武器池→扣秘银/白云母→官方装备集→heroArmsInfo(190)→装备列表已拥有，184 项测试）

- 根因链：1379 hotfix 需冷启动；1288 WeaponRookiePoolInfo field9/10 的 open/duration 须秒/小时（R148 毫秒/秒致全池“未开放”→拉取奖池为空自关）；552 需 heroArmsInfo(190)+heroWeaponInfo(152)；field1 混入 10001–10019 会污染英雄招募页（已回退 46）。
- 材料：25031 秘银/25032 白云母（ItemConfData type198；HeroArmsMiscConf f43 总 10）；非 CT_WeaponRecruitCoin(35)/CommonCoin(36)。
- 协议：492 `{1:10001,2:1,3:20,7:0,8:4,12:[{25032:5},{25031:5}]}`；流程 装备锻造→锻造→打铁过场→锻造台 Menu_EquipageMakeSucc→装备列表 Menu_Equipage；顶栏材料 500→495→490。
- 官方奖池：10001 善工利器/10002 大匠用材 f78 六件 q4（200050 百里剑/200051 太阿剑/200052 凌天凤冠/200053 六韬讲义/200055 徐氏残虹/200056 丈八蛇矛辟岳）；限时 10003–10019 f78 空（AOEPBIN）。
- 服务端：新增 `server/equip_forge.py` + `server/equip_forge_pools.json`（`analysis/r149_build_equip_pools.py` 生成）；`player_data` Player 新字段 hero_arms/arms_next_uid + `_hero_arms_info(190)`；`game_logic` 492 武器池路由（成功 493+552/失败 493 error 不扣）；`hero_recruit` field9/10 秒/小时、field1=46。
- 实机：r2334 UI 打开、r2337 材料 500/500、r2339 快速填充 10/10、r2341 锻造台、r2346 495/495、r2360 490/490、r2357/r2362 装备列表已拥有（凌天凤冠、百里剑）、冷启动保留、r2365 招募页恢复、r2368 field1=46 仍可开、r2369/r2370 干净态。日志 EquipForge arm uid=1 conf=200052(凌天凤冠)、uid=2 conf=200050(百里剑)。
- 规则缺口 ⚠️：逐件概率/保底/命定/幸运值 AOEPBIN → 自建等概率；限时池拒绝不扣；打铁学徒礼盒界面变化未验证；锻造工艺/装备穿戴/精炼/符文石/重置/分解/神兵未实现（D16 ⚠️ 部分闭环）。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §146）（历史记录；R151：真正穿戴/分解/重置协议为 Arms 族 3620/3618/3659/3655，穿戴入口仍未定位，见 §147）
- 单测 180→184 OK（Round149EquipForgeTests 4 项 + Round148 断言更新）；证据 `analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`、`r149_equip_forge_live_logcat.txt`、图 668–680；文档 清单 D16/§CS Round 149、README §120、本 §145。
- 下一批：D16 续（装备穿戴/精炼/符文石/重置/分解/锻造工艺/礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## 146. Round 150（2026-12-29）：D16 锻造工艺实机（锻造五次 x5/快速锻造/自动分解稀有碎片；492 recruitType=2、field13、field11；5 件入包，186 项测试）

- 实机：装备锻造「锻造工艺」三项可勾选；勾选锻造五次→材料需求 0/10→0/50、快速填充 25+25=50/50、按钮「锻造五次」；顶部材料 60→35→10。
- 492 抓包：`08914e18144004680158013800100262100a06101908c8c3010a06101908c7c301` = {1:10001,2:2(五次),3:20,8:4,13:1(快速),11:1(自动分解稀有碎片),12:[{25032:25},{25031:25}]}。
- 服务端：`equip_forge` 支持 recruitType 2→5/3→10（预留），总材料/上限 ×count，逐件随机生成 count 个 hero_arms，进度按 count 累加；x5 修复前 MATERIAL_TOTAL_MISMATCH→客户端 `protoId: 492 errorCode: 1` 弹窗（r2389）；修复后两次 x5：14:56:01 arms 4..8（徐氏残虹×2/凌天凤冠/太阿剑×2）、14:58:09 arms 9..13（百里剑×2/丈八蛇矛辟岳/凌天凤冠/太阿剑）；材料 60→35→10；total=10；冷启动后装备列表六件全已拥有（r2405）。
- 遗留 ⚠️：`Menu_EquipageMakeResult` 锻造结果卡片空白；493 items=confId 触发 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation itemConf nil` → 回退 493 最小形状；自动分解无蓝装可分解；锻造工艺等级校验未做；礼盒 0/20 未变化；限时池拒绝；穿戴 2966/2968 入口未定位（装备详情/英雄页/部队编辑均无装备槽；APK `menu_selectheroequip_ugui` 触发未知）；精炼/符文石/重置/分解/神兵等未实现。（历史记录；R151：真正穿戴/分解/重置协议为 Arms 族 3620/3618/3659/3655，穿戴入口仍未定位，见 §147）
- 单测 184→186 OK（Round150EquipForgeCraftTests 2 项）；证据 `analysis/r150_equip_craft_evidence.md`、`r150_equip_craft_live_log.txt`（23 行）、`r150_equip_craft_live_logcat.txt`（7 行）、图 681–693；文档 清单 D16/§CS Round 150、README §121、本 §146。
- 干净态：恢复 `_save_before_r150_equip.json`（15 英雄/22 道具/7003=150/coins15=1000013746/无 hero_arms/无 weaponRecruit），r2408 主城干净。
- 下一批：D16 续（结果卡片/穿戴入口+2966/2968/精炼/符文石/重置/分解/礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## 147. Round 151（2026-12-29）：D16 装备协议族（Arms 3620/3659/3618/3655/3607/3989 等）+ 3989→3990 + 锻造等级/礼盒探测（187 项测试）

- 协议族更正：真正装备协议为 Arms 族：3620 EquipArms{heroId,uniqueId,teamType,heroIndex}、3618 DecomposeArms、3659 ResetArms、3655 InheritArm、3607 ForgeArms{poolId,cnt}、3649–3654 Curve（精炼曲线）、3989/3990 GetShowTimeArms；武器招募 3663/3669/3671/3695/3700/3901/4017；2966/2968/2964/2970 属 Equipmemt 旧套。
- 服务端：`game_logic` `3989` → `3990`（`p.hero_arms` confId 去重；`_SHOWTIME_LAST` 去重日志；无装备空）。实机 15:11:10 `armsId=[200052,200050,200051]`。
- 实机发现：装备列表 3D 按 200050 加载 `p_ao_nc_weapon_bllxj.prefab.k` → 资源不存在（APK/puffer/设备仅 13 把其他武器模型）→ 占位铁砧（外部资源缺口）；点礼盒 → `Menu_EquipageMakeLottery.lua:619 allReward nil` 无 C2S；点打铁学徒进度条 → `Menu_EquipageMakeTactics` 锻造等级 UI（5 档/晋升奖励/当前，r2413）；注入 552 weaponRecruit 20/20 后礼盒仍 0/20、等级仍 I → 552 44/45/48 界面消费口径未还原；3901→3902 仍空（PackageInfo/AOEPBIN）。
- 单测 186→187 OK（Round151ShowTimeArmsTests）；证据 `analysis/r151_arms_protocol_evidence.md`、`r151_arms_showtime_live_log.txt`（6 行）、`r151_arms_showtime_live_logcat.txt`（4 行）、图 694–697；文档 清单 D16/§CS Round 151、README §122、本 §147。
- 干净态：恢复 `_save_before_r151_showtime.json`（15 英雄/22 道具/7003=150/coins15=1000013746/无 hero_arms/无 weaponRecruit），r2414 主城。
- 下一批：D16 续（3620 入口/穿戴/分解/重置/拓印/Curve、礼盒字段、模型资源、结果卡片）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## 148. Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 池（411/413/511/513）→ PopupBox_LotteryPoster 打开（188 项测试）

- 配置链：复刻日历 PopupBox_ReplicaCalendar ← 官方 RecruitTimeLinePreview：row1 绝对档期 f3=[511,512,513]、row2 相对(+12h~+48h) f3=[411,412,413]；官方池名 411 争锋集结1/412 四海月明/413 机算无遗/511 争锋集结2/512 决胜千里/513 照夜明玉。
- 根因：138 行热更表只含 412/512 → 缺失卡「奖池推荐」Menu_HeroLotteryReward 报 `lotteryCfg nil`（15:17:40）；修复：`analysis/r152_build_hotfix_pool.py` 并入官方 65535 原始 4 行 → 142 行（备份 .r151.bak；1379 79,914B；设备 md5 99a5b0dc…）。
- 实机：复刻日历两档 3 卡（r2416）；「奖池预览」1338 {1:511}→1337 pool-preview 511（461B）正常（r2419）；冷启动后「奖池推荐」→ PopupBox_LotteryPoster 打开（r2424/2426，3 页轮播，无 nil；画面偏暗/模糊待核实）；关闭顺序 LotteryPoster→ReplicaCalendar→HeroLotteryMain。
- 单测 187→188 OK（Round152ReplicaCalendarPoolTests；Round148 行数 138→142）；证据 `analysis/r152_replica_calendar_evidence.md`、`r152_replica_calendar_live_log.txt`（10 行）、`r152_replica_calendar_live_logcat.txt`（10 行）、图 698–701；文档 清单 D10/复刻日历/§CS Round 152、README §123、本 §148。
- D16 状态列口径修正（监督指正）：第 3 列由单个「⚠️」改为明示 R148–150/151 进展与未做项；本轮不续做 D16。
- 干净态：未改存档；r2427 主城干净。下一批：D10 剩余（海报/复刻选池）→ D17 剩余 → D13 入口 → D15 后续 → D16 仅线索明确时。

## 149. Round 153（2026-12-29）：D17 剩余 1948/2936/1219/1905 服务端+单测（UI 入口未定位 ⚠️，191 项测试）

- 协议/字段：ResetHeroSoldierType{heroId,soldierType}、ResetHeroInbornAbility{heroId}、ResetInherentHeroSkill{skillId,heroId,coinType}、ResetEquipSkill{skillId,heroId,coinType}；proto_Hero 51 selectSoldierAndStyleInfo、52 inbornAbilibyInfo。
- 实现：新增 `server/hero_reset_ext.py`（4 函数）；`game_logic` 路由（成功 552+空 S2C、失败 error 不存盘、日志 ResetExt）；`player_data._hero_entry` 下发 51/52。
- 自建 ⚠️：coinType 不扣费仅记录；1948 冷却 1h、2936 冷却 1 天、天赋结构自建；1219 第三技能须空或 Lv≤1、返还技能点；1905 保持装配、返还技能点。
- 单测 188→191 OK（Round153HeroResetExtTests 3 项：成功/错误分支 + 552 51/52 解析 + 技能点 +1520/+540）；run-tests.cmd 全过。
- 未完成 ⚠️：UI 入口未定位 → 仅单测（无实机画面/日志）；本轮未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 hero_arms）；D17 仍 ⚠️（1333/1563/1040/5999 实机；1346/1948/2936/1219/1905 单测）。
- 证据 `analysis/r153_hero_reset_ext_evidence.md`；文档 清单 D17/§CS Round 153、README §124、本 §149。
- 下一批：D13 1031/244/490 入口 → D15 后续（天赋核心/839/觉醒/第二装配槽）→ D10 剩余 → D17 实机入口 → D16 仅线索明确时。

## 150. Round 154（2026-12-29）：D15 后续 天赋核心 841/843 服务端+单测（UI 入口未定位 ⚠️，193 项测试）

- 协议：841 HeroTalentCorePositionSet{heroId,talentId,coreItemId}→842；843 HeroTalentCoreEat{coreItemId,foodCoreItemId[]}→844；proto_HeroInfo.talentCoreItem(4) proto_HeroTalentCoreItem{id,confId,level,exp,subAttrId,bindHeroId}（空 4004=true）；839/觉醒 5294+ 无 message schema → 未实现。
- 实现：新增 `server/hero_talent_core.py`（set_core_position/eat_core）；`game_logic` 路由（成功 552+842/844、失败不存盘、日志 TalentCore）；`player_data` Player.talent_cores + _hero_info 下发 field4/4004。
- 自建 ⚠️：狗粮经验 100×等级、升级 100×L、上限 10、绑定不可作狗粮；节点位置仅服务端保存（官方 core 无 talentId）。
- 单测 191→193 OK（Round154TalentCoreTests 2 项：552 4004/field4、841 镶嵌/替换/改绑/错误、843 吞噬/升级/错误不扣）；run-tests.cmd 全过。
- 未完成 ⚠️：UI 入口未定位（仅单测）；839/觉醒/837 未实现；第二装配槽口径未复查；本轮未改存档（干净）。
- 证据 `analysis/r154_talent_core_evidence.md`；文档 清单 D15/§CS Round 154、README §125、本 §150。
- 下一批：D13 入口核对 → D10 剩余 → D15 剩余 → D17 实机入口 → D16 仅线索明确时。

## 151. Round 155（2026-12-29）：D10 复刻日历/海报 + D13 入口核对（实机勘查；无新实现，193 项测试保持）

- D10：复刻日历 6 卡仅「奖池预览/奖池推荐」；点卡片本体无反应无 C2S → 无复刻选池/抽卡入口；奖池推荐 PopupBox_LotteryPoster 再次打开正常（无 nil/无资源报错、3 页轮播），画面仍深色模糊无可辨识文案（APK 有 87 个 pan_lotterypostercell* 海报格；原因未定位 ⚠️）。
- D13：背包→信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡）；英雄信物满阶=“已进阶至最高级5阶/转换技能点”；进阶面板曹操=已进阶、孙武=进阶(246) 1/2 信物 → 无 1031/244/490 按钮；当前 server.log 中 244/490/1031/4739 计数 0（R128 证据早于日志窗口）→ 保持单测+⚠️。
- 无代码/存档改动；测试保持 193 OK；证据 `analysis/r155_d10_d13_entry_probe_evidence.md`、`r155_probe_live_log.txt`（115 行）、`r155_probe_live_logcat.txt`（2 行）、图 702–706；文档 清单 D13/复刻日历/§CS Round 155、README §126、本 §151。
- 下一批：D10 海报内容定位 → D15 剩余（839/觉醒、第二装配槽口径）→ D17 实机入口 → D16 仅线索明确时。

## 152. Round 156（2026-12-29）：D15 第二装配槽口径——proto_HeroSkill.category(5) 补发 + 实机复核（仍不达成 ⚠️，194 项测试）

- 代码：`player_data._hero_entry`/`_hero_info` 给 skill(7)/skill(13) 补发 `category(5)`（1 主将/2 固有/3 装配）；单测 Round156HeroSkillCategoryTests（193→194 OK）。
- 实机（PopupBox_ItemGetWay 解锁技能槽位）：孙武初始=20级已达成/兵者诡道前往/天赋II前往（r2443）；注入天赋 I–IV → 天赋II 已达成、兵者诡道仍前往（r2444）；再补 200063 Lv10/阶10+category → 仍前往（r2446）；552 核对 200063 `{level:10,stage:10,category:2}` 正确下发 → 客户端判定源未明，第二装配槽未闭环 ⚠️；R147 注入对象本身正确。
- 存档：注入 孙武 talents/200063 等；已恢复 `_save_before_r156_slot2.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/200063&200060 Lv1/无 talents）；客户端回主城 r2447。
- 证据 `analysis/r156_slot2_category_evidence.md`、`r156_slot2_live_log.txt`（5 行）、图 707–710；文档 清单 D15/§CS Round 156、README §127、本 §152。
- 下一批：D10 海报内容定位 → D15 第二装配槽判定源/839/觉醒 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。

## 153. Round 157（2026-12-29）：D10 奖池推荐海报视频修复（补推 heroCompose_57.mp4 + 重建 MainResIndexCache；194 项测试保持）

- 根因：PopupBox_LotteryPoster 为视频海报；点播放 → Menu_HeroLotteryVideo 请求 heroCompose_57.mp4；设备 res/main/video 缺 → `video GetFullUrl can't find`，海报深色占位。
- 修复（设备 IFS）：push 本地 puffer0/video/heroCompose_57.mp4（2,712,105B）→ 设备 res/main/video/（chown u0_a51/chmod 644）；备份并删设备 MainResIndexCache.txt → 冷启动重建（2,453,342B 含 heroCompose_57）。
- 实机：修复前 r2448 深色海报 + 缺失日志；冷启动后 17:38:27 复刻日历→奖池推荐→点播放 → **视频播放成功**（r2453 白发角色 CG + 点击屏幕继续）→ 回海报（r2454）→ 主城（r2456）。
- 边界：设备侧修复不入镜像；heroLottery_new_low.mp4 仍缺；第 2/3 页视频未逐一核对；复刻日历卡片仍不可点（无选池/抽卡）。
- 存档未改（干净）；测试 194 OK；证据 `analysis/r157_lottery_poster_video_evidence.md`、`r157_lottery_poster_live_log*.txt`、图 711–714；文档 清单 复刻日历/§CS Round 157、README §128、本 §153。
- 下一批：D15 第二装配槽判定源/839/觉醒 → D10 第 2/3 页海报视频 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。

## 154. Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐（story_05/heroCompose_59/60 + 重建索引；194 项测试保持）

- 定位：第 2 页（“运昌隆!”，播放键 ≈(1245,594)）请求 `story_05/heroCompose_59.mp4`；第 3 页（“欢迎来到重返帝国测试服！”，播放键 ≈(1108,562)）请求 `story_05/heroCompose_60.mp4`；设备缺 `res/main/video/story_05/`。
- 修复（设备 IFS）：push 本地 `puffer0/video/story_05/`（58/59/60，共 9,276,701B）→ 设备 `res/main/video/story_05/`（chown u0_a51/chmod 644）；删 `MainResIndexCache.txt` → 冷启动（17:42:37 起）→ 索引 2,453,471B、含 3 条 story_05/heroCompose。
- 实机：第 2 页 17:44:29 点播放 → `Menu_HeroLotteryVideo` 视频播放成功（r2463，仅 `_low` 缺）；第 3 页 17:47:32 点播放 → 视频播放成功（r2470，仅 `_low` 缺×3）→ 17:47:44 继续 → 秦良玉英雄详情 `Menu_HeroListN`（r2471a）→ 17:47:55–17:48:05 逐层退栈 → 干净主城（r2471）。
- 边界：设备侧修复不入镜像；`_low.mp4` 本地无仍缺（高码率可播）；`heroCompose_58` 已推未触发；`heroLottery_new_low.mp4` 仍缺；复刻日历卡片仍不可点（无选池/抽卡）。
- 存档未改（干净）；测试 194 OK；证据 `analysis/r158_poster_pages_evidence.md`、`r158_poster_pages_live_log*.txt`、图 715–719；文档 清单 复刻日历/§CS Round 158、README §129、本 §154。
- 下一批：D15 第二装配槽判定源/839/觉醒 → D10 复刻选池线索 → D13 入口线索 → D17 实机入口 → D16 仅线索明确时。

## 155. Round 159（2026-12-29）：D16 装备穿戴实机闭环（英雄页装备槽→「装配」→3620 EquipArms 服务端+单测；196 项测试）

- 入口更正：英雄页「尚无天赋」横幅右侧两格 = 装备槽（剑形 +，30 级解锁）/ 坐骑槽（马形 +，25 级解锁）；R150“英雄页无装备槽”系误判。曹操(18,30级) 点装备槽 → `Menu_Equipage`（英雄上下文，右下「详情」+「装配」）。
- 实抓 3620：`body=10020812` = {heroId=18, uniqueId=2 百里剑}（18:04:01）；协议 `EquipArms_C2S {1:heroId,2:uniqueId,3:teamType,4:heroIndex}` → S2C 空 ack 3621。
- 实现：`server/equip_arms.py`（自建：等级≥30、每英雄一件、改绑自动卸旧、失败 errorCode=1 不改档）+ `game_logic` 3620 分支（成功 `[3621, RootAttrNtf]`）+ `player_data._hero_entry` 补 proto_Hero 48/68/74（依据 Frida 内存反汇编：WeaponDataCtrl.GetHeroEquipWeapon 读 lastEquipArmId；Menu_HeroListN 读 armsUniqueId）。
- 实机：18:07:47 `EquipArms ok hero=18 uid=2 confId=200050` → 百里剑卡片显示曹操头像（r2502）→ 英雄页装备槽显示百里剑（r2503）→ 重启重连仍显示（r2504）；存档 equippedHeroId=18、last_equip_arm_id=2。
- 单测 `Round159EquipArmsTests` 2 项（194→196 OK）；客户端点击 quirk：有效命中在下沿 (1700,785)、点 (1360,770) 误开精炼页（如实）。
- 边界：卸下 UI 未实抓；teamType/heroIndex 未验证；换装/改绑/拒绝仅单测；3D 模型/视频资源缺；3618/3659/3655/3607 等未实现。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 talents）；证据 `analysis/r159_equip_arms_evidence.md`、`r159_equip_arms_live_log*.txt`、图 720–725；文档 清单 D16/§CS Round 159、README §130、本 §155。
- 下一批：D16 续 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## 156. Round 160（2026-12-29）：D16 装备卸下实机闭环（3620 uniqueId=0 + 552 显式 0 修复；197 项测试）

- 实抓：已装备态英雄页装备槽→`Menu_Equipage`（英雄上下文）按钮变红色「卸下」；点 (1700,785) → `CSHeader type=3620 body=4 10000812` = {1:heroId=18, 2:uniqueId=0} → uniqueId=0 即卸下。
- 修复前 ARM_NOT_FOUND → 客户端 `protoId: 3620 errorCode: 1`（r2516）；服务端 `equip_arms.equip` 增 uid==0 分支（清 equippedHeroId、pop last_equip_arm_id、removed/unequip）；`game_logic` 日志追加 removed/unequip。
- 实机 18:15:26 `EquipArms ok hero=18 uid=0 confId=0 ... removed=1 unequip=True` → 3621+552；存档全 0；列表重开按钮回「装配」、卡片头像消失（r2519）。
- 552 合并语义修复：`_hero_entry` 始终显式发 proto_Hero 48/68/74（无装备=0）；修复前 r2518 英雄页仍显示百里剑，修复后重连 r2520 恢复空槽「剑+」。
- 单测 `Round159EquipArmsTests` +1（197 OK）；附带勘查 `PopupBox_EquipageResetRight`=装备重置界面（无培养时“尚未进行任何培养”，未触发 3659）。
- 边界：同会话即时刷新未单独验证；重连后首次点装备槽偶发未响应；改绑/换装仅单测；3618/3659/3655/3607/精炼/符文石/雕纹未实现。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 talents）；证据 `analysis/r160_equip_unequip_evidence.md`、`r160_equip_unequip_live_log*.txt`、图 726–731；文档 清单 D16/§CS Round 160、README §131、本 §156。
- 下一批：D16 续 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## 157. Round 161（2026-12-29）：D16 装备重置主流程实机（成功弹窗返还明细 ⚠️）（552 精炼/雕纹字段 + 3659 ResetArms → 3660；198 项测试）

- 552 `heroArmsInfo(190)` 补发 `refiningInfo(7)`（curNodeId/unlockedNodeId/usingCoreInfo）与 `attrGroup(6)` → 详情页精炼“寻常一”（r2530）、重置页“培养消耗 熔火石 ×1”+「重置」（r2533）；缺 attrGroup 点重置会 Lua nil（ResetRight:188）。
- 确认弹窗（r2535）→ 实抓 `CSHeader type=3659 body=2 0802` = {1: armsId=2}；旧服务端 generic-empty → ResetSucc `config nil`。
- 服务端 `equip_arms.reset_arm` + `game_logic` 3659：返还 itemRetRefining ← usingCoreInfo.coreItemInfo、itemRet ← curveInfo.totalCurveCosts；清 refiningInfo/curveInfo/attrGroup/stoneInfo；返还入 p.items；3660 + 552；未做冷却/次数/符文石返还（自建）。
- 实机 18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 3660 (31B) → 「重置成功」（r2538）→ 重开详情“寻常”（r2540b）→ 重开重置页“尚未进行任何培养”+HUD 熔火石 1（r2540c）。
- 单测 +1（198 OK）；遗留 ResetSucc config nil、同会话刷新延迟、符文石返还/冷却、3655/3618/3607 等。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 25034）；证据 `analysis/r161_reset_arms_evidence.md`、`r161_reset_arms_live_log*.txt`、图 732–738；文档 清单 D16/§CS Round 161、README §132、本 §157。
- 下一批：D16 续（ResetSucc 返还项、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## 158. Round 162（2026-12-29）：D16 重置弹窗 config nil 根因定位 + 552 健壮性 + 重置主流程复验（成功弹窗返还明细仍 ⚠️）（199 项测试）

- Frida 重导 Lua 堆（r162mem）：`PopupBox_EquipageResetSucc.lua` 主 proto 用 `attrGroup.attId → GetArmCurveAttributeConfDataById(attId).slotId`；注入的 attId=1/2 非法（合法 10101/10102/10201…）→ line 161 `config nil`；换合法 10101/10102 后 config nil 消失（余 line 160 合成字段局部报错，与 3660 无关）。
- `_hero_arms_info` 对 `unlockedNodeId` int 容错（误注入 int 致 552 TypeError→客户端连接失败 1000011，修复后正常）。
- 18:35:10 复验：`CSHeader 3659 seq=36 body=0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 3660 → 「重置成功」（r2552）；存档 arm2 清空培养、items[25034]=1。
- 单测 +1（198→199 OK）：552 arm field6 attrGroup、field7 refiningInfo（int 容错 + usingCoreInfo）。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 25034）；证据 `analysis/r162_reset_succ_probe_evidence.md`、`r162_reset_succ_probe_live_log*.txt`、图 739–740；文档 清单 D16/§CS Round 162、README §133、本 §158。
- 下一批：D16 续（ResetSucc 合成字段/真实雕纹、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

- 监督口径（R163 修正）：R161/R162 为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”（成功弹窗返还明细未对齐）。

## 159. Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽定位进展（199 项测试保持）

- 口径修正（提交 `1bc128e`）：D16 行/README §132–133/update-record §157–158/CS Round 161–162 → “重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”；R162 仅证明 config nil 根因=合成雕纹 attId 非法，合成数据下 ResetSucc.lua:160 仍报错。
- D15：定位 `HeroMgr.lua:590–820` get-path 条件构建（Title1/2/3）；技能等级条件 = `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`；指针分析仅 6 个引用 proto（HeroMgr:590、HeroDataCtrl:3534/3535/3061、HeroSkillData:1187、Menu_HeroSkillDetail:241）；实现体为 table 字段（登记区见 GetSkillLevelInMax/GetSkillLevelInMaxNewData），数据源待续。
- 无代码/单测改动（199 OK）；证据 `analysis/r163_supervision_and_slot2_probe_evidence.md`、`r163_wording_fix.py`；文档 清单 D16/D15/§CS Round 163、README §134、本 §159。
- 下一批：D15 判定源继续（GetSkillLevelInMax 实现→552→实机）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡；D16 仅入口明确一轮闭环时做 3618/3655。

## 160. Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 finish=GetSkillLevelInMax(slotId,heroId) 语义定位（仅勘查；199 项测试保持）

- `HeroMgr.lua:590–820`：Title2 条目 `slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → `R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)` → `item.finish=R27`（直接取返回值，真值即达成）；Title1 为 `unlockLv<=level` 布尔；Title3 由天赋解锁+GetTalantActive。
- `slotId`=该槽技能 id（HeroDataCtrl:3166–3191 与 HeroSkillData:1187 互证）；`GetSkillLevelInMax` 无全局定义，6 个引用 proto（HeroDataCtrl:3534/3535 转发包装等），表项→closure→转发包装→实现为 upval0.GetSkillLevelInMax；实现体数据源待 R165。
- 仅勘查无代码改动（199 OK）；证据 `analysis/r164_slot2_condition_flow_evidence.md`；文档 清单 D15/§CS Round 164、README §135、本 §160。
- 下一批：R165 D15 判定源（upval0 表/实现→552→实机）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡；D16 仅入口明确一轮闭环时做 3618/3655。

## 161. Round 165（2026-12-29）：D15 判定源追查增量——GetSkillLevelInMax/GetHeroSKillSlotId 无定义 proto（表格/混入）；HeroSkillUtil 299/327 为满级辅助（仅勘查；199 项测试保持）

- 指针分析：GetSkillLevelInMaxNewData 仅被 HeroDataCtrl:3535 包装引用；GetHeroSKillSlotId 被 10 个 proto（5 个脚本）引用但无定义 proto → 应为表格/混入提供的 mgr.hero.Data.* 方法。
- HeroSkillUtil:299–319/327–344 反汇编=“是否满级+maxLevel”辅助（GetSkillNetInfo/ByHeroData→qualityCfg.maxLevel/practice 等级），非 GetSkillLevelInMax 本体；实现体数据源仍未定位。
- 仅勘查无代码改动（199 OK）；证据 `analysis/r165_slot2_impl_followup_evidence.md`；文档 清单 D15/§CS Round 165、README §136、本 §161。
- 下一批：R166 D15 再试 1 轮（upvalue 表/运行时打点）→ 若不可得转 觉醒 5294+（schema 可补时）/D10 复刻抽卡；D16 仅入口明确一轮闭环时做 3618/3655。

## 162. Round 166（2026-12-29）：D15 判定源终判（GetSkillLevelInMax 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（本版本无文本/配置）（仅勘查；199 项测试保持）

- D15：两个 GetSkillLevelInMax TString 引用穷尽（tstr1→5 K proto；tstr2→仅 HeroDataCtrl:3535 包装）→ 无定义 proto；HeroSkillUtil 27 proto 无该常量；实现体不在已加载 Lua 堆（疑 C#/xLua 侧/非当前堆）→ 判定数据源仍未定位；不再无限扩展。
- 觉醒 5294+：pc_proto_ids 名=HeroAwakenLevelUp/UnlockSkill/ExchangeItem；apk_net_pb 无 schema；TextClient awaken key 0；无 HeroAwaken 配置表；APK 仅名人觉醒贴图 → 不可实机验收，保持未实现。
- 仅勘查（199 OK）；证据 `analysis/r166_d15_final_negative_and_awaken_feasibility.md`；文档 清单 D15/§CS Round 166、README §137、本 §162。
- 下一批：R167 转 D10 复刻/抽卡剩余项（核实复刻池 411/412/413/511/512/513 招募页限时池抽卡入口）；D16 仅入口明确一轮闭环时做 3618/3655。

## 163. Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（200 项测试）

- 招募页左侧列表滚动可见「决胜千里」（复刻池 512）等限定/复刻池；点选→普通招募 198 帝国币→确认→实抓 `492 seq=221 body=4800180438005000400110010880042000` = {1:poolId=512,2:recruitType=1,3:poolType=4,7:0,8:payMode=1,9:0,10:0}。
- 服务端 `RecruitHero pool=512 x1 spentSilver=198` → 493(43B)+552 → 结果 3★技能「锐锋」/技能点+10；存档 coins15 -198(→1000013548)、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连后仍显示决胜千里/保底 10→9（r2569）。
- 单测 `Round167ReplicaPoolRecruitTests` +1（199→200 OK）；口径精确化：R155“无复刻抽卡入口”仅指复刻日历弹窗内；复刻池作为限时池在招募页可直接抽。
- 边界：仅实机 pool 512；511/513/411/412/413 未逐一实机；概率/保底仍自建。
- 存档恢复干净（coins15 1000013746/sp 1350/items 22/poolTotal 无 512/total 42）；证据 `analysis/r167_replica_pool_recruit_evidence.md`、`r167_replica_pool_recruit_live_log*.txt`、图 741–747；文档 清单 D10/复刻日历/§CS Round 167、README §138、本 §163。
- 下一批：D10 其余复刻池/连续招募滑块 → D16 仅入口明确一轮闭环时做 3618/3655 → D15 判定源（如需运行时打点）。

## 164. Round 168（2026-12-29）：D10 复刻池其余 5 个补入 1288 展示并逐一实机抽卡（203 项测试）

- 热更表 6 个官方复刻池：411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉；R167 仅 512 在 1288 展示列表。
- `server/hero_recruit.py`：`TIME_LIMIT_POOLS` +411/412/413/511/513；`POOL_GROUP` +411:1036/412:1037/413:1038/511:1041/513:1042（官方 f50=1000+f16）；`POOL_NAMES`/`POOL_COST_CFG`（198/928 帝国币）/`MISSING_GROUP_POOL_IDS` +5 池 → 1288 field1 46→51（984→1053 字节）、552 extroInfo/recruitLimit 51→56。
- 实机（19:02–19:11，图 748–767）：列表可见 6 复刻池；逐一普通招募 198 帝国币：411→4★战争祝福、513→2★攻城训练、413→2★防守训练、511→2★攻城训练、412→3★攻城战术；实抓 492 seq=39/55/65/111/127 → `RecruitHero pool=411/513/413/511/412 x1 spentSilver=198` → 493(42B)+552。
- 存档：coins15 1000013746→1000012558（6×198，含误触军神英姿池 8 一次）、sp 1350→1410、items 22→26（5 张复刻技能卡 20015/20058×2/20056/20052）、poolTotal +411/412/413/511/513 各 1（+8:1）、heroes 15→16（误触池 8 新英雄）。误触如实记录。
- 重登保持：19:09:47 重启→重连恢复结果页（攻城战术/sp1410/帝国币1000012558，r2599）→ 四海月明仍选中、保底 10→9（r2600）、列表仍见争锋集结1/2（r2602）。
- 单测：`Round168ReplicaPoolsDisplayTests` +3（配置/预览 featured、5 池逐一 492→493+552+落盘核对、1288/552 覆盖）；同步池计数断言 46→51/51→56/47→52 → **203 OK**。
- 边界：复刻池抽取沿用自建缺组规则（概率/保底自建 ⚠️ D8）；复刻日历弹窗内仍无选池/抽卡入口；每池仅单抽 1 次。
- 存档恢复干净（15 英雄/22 道具/coins15 1000013746/sp 1350/poolTotal 无复刻池新增/total 42）；证据 `analysis/r168_replica_pools_display_evidence.md`、`r168_replica_pools_live_log*.txt`、图 748–767；文档 清单 D10/复刻日历/§CS Round 168、README §139、本 §164。
- 下一批：D10 连续招募滑块/复刻池 5 连 10 连抽查 → D16 仅入口明确一轮闭环时做 3618/3655 → D15 判定源（如需运行时打点）。

## 165. Round 169（2026-12-29）：D10 连续招募——诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（入口=精锐招募 pool 1、493 补 field6、汇总页修复；207 项测试）

- 入口：连续招募按钮仅在精锐招募（pool 1，HRPT_Base）看板（普通 500/高级 2500 铜币 + 连续招募，r2618）；传奇现世/限时复刻池无（r2604/r2574）。修正 R134“仅 HRPT_Advanced”。
- 诊断：env CFDG_RECRUIT_SHOW_BASE_POOLS=1 临时展示 1/2（1288 1079B/53 池）；默认仍隐藏（1053B/51 池）。
- 服务端：493 增 field6 realRecruitNumInContinue（连续招募实际完成次数；自动停止=实际抽数）；MAX_RECRUIT_COUNT 30→9999。
- 实机 19:19–19:33（图 768–781）：10 次（`492 seq=59 body=4800180138005000400110040801300a2000`，铜币−5000，493 192B，新英雄 83）；51 次（`seq=31 …0130332000`，−25500，493 887B，heroes→21）；687 次（`seq=62 …0130af052000`，−343500，493 11692B，poolTotal['1']→748，total→790，heroes→34，items→70）。
- 汇总页缺陷：缺 field6 → PopupBox_HeroLotteryNew.RefreshUI→HeroLotteryUtil.lua:758 nil 报错（完成0次/360,000,000，r2623）；补 field6 后 51 抽显示 完成51次/25500（r2628）、687 抽显示 完成687次/343500 + 获得4星结果 李道玄 x1（r2636）。
- 重登保持：19:29:41 重启重连 → HUD 铜币 34.3万（r2629）、精锐招募看板三按钮（r2632）、连续招募弹窗默认 687/343,500（r2635）；extroByPool['1'] total=61。
- 单测：Round169ContinuousRecruitTests +4（203→207 OK）。干净存档恢复（15 英雄/22 道具/coins15=1000013746/poolTotal 无 1/2/total 42）；默认模式重启 1288=1053B（r2637/r2638）。
- 边界（口径：诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️，不称闭环）：精锐招募默认隐藏 → 默认 51 池下连续招募入口不可达；自动停止仅入口判定+单测（未实机触发）；奖励总览仅绿/蓝/紫；autoCost>0 未实机。
- 证据：analysis/r169_continuous_recruit_evidence.md、r169_continuous_recruit_live_log*.txt、r169_dump_mem.py、图 768–781；文档 清单 D10/E4/§CS Round 169、README §140、本 §165。
- 下一批：D10 复刻池 5 连/10 连抽查（6 池）→ D16 仅入口明确且一轮可闭环时做 → D15 判定源。

## 166. Round 170（2026-12-29）：D16 装备碎片分解实机闭环——3618→3619+552（210 项测试）

- 装备碎片=ItemConfData type=196 IT_HeroArmsCore（211000–211972，61 项，q3/q4/q5，f5=装备 confId）；背包 Menu_Package 左侧「装备碎片 n/1000」→有碎片时「分解」→PopupBox_EquipageRefineResolve（品质筛选/全部放入/预计材料/分解）。
- 规则 Equip_CoreItem_DecomposeRule：q3→1 熔火石；q4→2 熔火石；q5→20 熔火石+20 乌金陨铁（25034/25035）。
- 服务端：equip_arms.py +FRAGMENT_QUALITY/FRAGMENT_DECOMPOSE_REWARD/decompose_arms；game_logic 3618→3619+552；校验 NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM。
- 实机 19:43–19:56（图 782–796）：注入碎片 211000×3/211004×2/211050×2 → 背包 7/1000；首次实抓 `3618 seq=28 body=0a080a06100308b8f00c`（当时 generic-empty 3619）；实现后 `seq=24` 同 body → `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552，HUD 熔火石 3，背包装备碎片 4/1000；第二次 `seq=66 body=0a100a06100208eaf00c0a06100208bcf00c` → `consume={211050:2,211004:2} ret={25034:44,25035:40}` → 3619(39B)+552，HUD 47/40，装备碎片 0/1000；重连后背包「全部」见 熔火石×47/乌金陨铁×40（r2660）。
- 单测 Round170DecomposeArmsTests +3（207→210 OK）。干净存档恢复（15 英雄/22 道具/无碎片与 25034/25035），默认重启回主城 r2661。
- 边界：碎片为注入（重复装备→碎片转化/锻造产碎片/coreTotalCnt/满仓提示未做）；不校验锁定；命定/专属特殊档未实机；弹窗左侧同会话刷新延迟。
- 证据：analysis/r170_decompose_arms_evidence.md、r170_decompose_arms_live_log.txt（16 行）、图 782–796；文档 清单 D16/§CS Round 170、README §141、本 §166。
- 下一批：D10 复刻池 5/10 连抽查（6 池）→ D16 仅入口明确且一轮可闭环时做 → D15 判定源。

## 167. Round 171（2026-12-29）：D10 复刻池 5 连实机（6 池）+ R169 口径修正（212 项测试）

- R169 口径修正（监督验收）：连续招募 = “诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️”，不称闭环；D10/README §140/plan §165/CS169/E4/HEADER/证据已统一（`r171_fix_r169_wording.py`，1fb8677）。
- 默认 51 池展示下 6 池 5 连实机（20:13–20:24，图 798–805）：高级招募 928 → 确认弹窗「是否消耗 928帝国币」→ 492 `recruitType=2`：513（`seq=198`，新英雄42）、413（`seq=214`，38）、411（`seq=240`，36）、511（`seq=254`，41）、412（`seq=282`，37；结果 5 卡含吕布）、512（`seq=311`，44 左慈）；各 `RecruitHero pool=<pid> x5 spentSilver=928 skillPoint+50`。
- 存档：coins15 1000013746→1000008178（−5568）、sp 1350→1650（+300）、heroes 15→21（36/37/38/41/42/44）、items 22→39、poolTotal 六池各=5、total 42→72；重连后 HUD 1000008178、poolTotal/total/sp 保持（r2686/r2687）。
- 10 连：客户端仅 HRT_Single/Five/Continue、无 HRT_Ten；HeroMainRecruit_TenMore=「高级招募」；看板无 10 连按钮 → 不可达 ⚠️（未实机；recruitType=3 仅既有单测）。
- 单测：Round171ReplicaPoolsFivePullTests +2（210→212 OK）；干净存档恢复（15 英雄/22 道具/coins15 1000013746/total 42），主城 r2688。
- 证据：analysis/r171_replica_pools_five_pull_evidence.md、r171_replica_pools_five_pull_live_log.txt（20 行）、图 798–805；文档 清单 D10/§CS Round 171、README §142、本 §167。
- 下一批：D16 仅入口明确且一轮可闭环时做 → D15 判定源 → D10 剩余（连续招募常态入口待用户决策；10 连无入口）。

## 168. Round 172（2026-12-29）：D16 装备碎片来源闭环——锻造重复→碎片→分解 180/180（214 项测试）

- `equip_forge.py`：+`ARM_TO_FRAGMENT`（61 项 200000–200087→211000–211972）；`forge()` 重复 confId（含本批内）不再新增实例，改+1 碎片入包，返回 fragments/fragment_confs/fragment_names；`game_logic` 锻造日志/note 加 fragments；空 arms 容错。
- 单测：`Round172ForgeDuplicateFragmentsTests` +2；R150 两项同步为“新装备+碎片=次数/无重复 confId”→ **214 OK**。
- 实机（材料注入 25031/25032=200）：3 批锻造五次（492 `seq=45/57/64` body 33B）：批1 `arms=[1:200050,2:200056,3:200053] fragments={211050:1,211053:1}`；批2 `arms=[4:200051,5:200055,6:200052] fragments={211053:1,211050:1}`；批3 `arms=[] fragments={211050:2,211055:1,211052:2}` → 6 件唯一装备+9 碎片。
- 背包装备碎片 9/1000（r2701）→ 分解弹窗→全部装备碎片→全部放入（预计 180/180，r2703）→ `3618 seq=105 body=34 0a200a06100208ecf00c…` → `DecomposeArms ok consume={211052:2,211053:2,211055:1,211050:4} ret={25034:180,25035:180}` → 3619(41B)+552（HUD 180/180，r2704）；存档 mats 125/125、arms 6、frags {}、25034=180/25035=180；重连（20:37:17）后背包全部 180/180、碎片 0/1000（r2706/r2707）。
- 边界：材料注入；结果页卡片仍空白/未看到 EquipTransformDone 文案（以背包/日志/分解为准）；仅池10001；coreTotalCnt/满仓/精炼/3655 未做。
- 干净存档恢复（15 英雄/22 道具/无材料碎片熔火石），默认重启主城 r2708；证据 `analysis/r172_forge_duplicate_fragments_evidence.md`、`r172_forge_duplicate_fragments_live_log.txt`（15 行）、图 806–815；文档 清单 D16/§CS Round 172、README §143、本 §168。
- 下一批：D16 精炼消耗碎片 或 3655 拓印 → D15 判定源 → D10 剩余。

## 169. Round 173（2026-12-29）：D16 装备精炼 Refining 实机——3674→3675+552、同名/同品阶碎片、节点链、重置返还（218 项测试）

- 协议/配置：`3674 Refining_C2S {1: armsId, 2: repeated ItemInfo coreItem}` → `3675` 空 + 552；`ArmsRefiningConfig` 59 武器线性链（百里剑 15 节点 101 寻常一→…→1001 神兵）；costType1 同名（HeroArmsConf f22）、2 同品阶（按武器品质 f2 池 {1}/{2}/{3}/{3,4}/空）；costNum 数量；prev 前置。
- 服务端：`equip_arms.py` +`load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`refining()`（校验→扣碎片→写 refiningInfo curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining；错误码 10 种；先校验后扣减）；`reset_arm` 返还键 str；`arms_refining.json` 由 `analysis/r173_build_refining_config.py` 生成；`game_logic.py` +3674 分支（日志/3675/552）。
- 单测：`Round173RefiningTests` +4（实抓 body→101；连续 101/102/201/301+拒绝+落盘；错误路径+全 15 节点神兵 isFullRefining+REFINING_FULL+3659 返还；品质池）→ **214→218 OK**；修 R149 随机偶发、R161 str 键。
- 实机（21:17–21:23，注入 6 装备+6×10 碎片）：`3674 seq=32 08011206100108eaf00c`→`node=101(寻常一) costType=2 consume={211050:1}`；`seq=61`（211051×1 太阿剑碎片）→`node=102(寻常二)`；`seq=37`（211050×1）→`node=201(初锻) costType=1`；`seq=52 08011206100108ecf00c1206100108edf00c`（211052+211053）→`node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1}`；每步 3675(21B)+552；存档 curNodeId 101→102→201→301、unlocked [101,102,201,301]、usingCoreInfo 4 项、碎片 60→55；重开详情“寻常二”（r2745）、图谱初锻解锁（r2746）、初锻弹窗仅同名碎片（r2747）、初锻一 57/2 混搭 2/2（r2750/r2752）、成功界面（r2749/r2753）。
- 重置：ResetRight 培养消耗列出 六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2（r2754）；注入 attrGroup（测试前置）→ 确认（r2756）→ `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → 3660(55B)+552；碎片恢复 10/10、refiningInfo/attrGroup 清空；重置成功 r2757、重置后/重连列表“寻常” r2758/r2759。边界：无 attrGroup 时 ResetRight.lua:188 nil（4006 is_cleared 实机无效已回退）；ResetSucc config nil 遗留；属性 attrId 数值未计入战斗；实机 4/15 节点；品质池仅 q4 实机、q1/q3/命定 q5 单测；3655 拓印/3607/Curve/符文石/雕纹未做。
- 干净存档恢复（15 英雄/22 道具/无材料碎片熔火石），默认重启主城 r2760/r2765；证据 `analysis/r173_refining_evidence.md`、`r173_refining_live_log.txt`（31 行）、图 816–835；文档 清单 D16/§CS Round 173、README §144、本 §169。
- 下一批：D16 3655 拓印 或 3607 ForgeArms → D15 判定源 → D10 剩余。

## 170. Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机——3655→3656+552、同品质迁移、自动重置、目标继续精炼、重置返还（220 项测试）

- 协议/配置：`3655 InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore?}` → `3656` 空 + 552；实抓 `08011006`（1→6）、`08011003`（1→3），itemCore 未传；HeroArmsConf f7 inheritCost（目标 conf：q1 300/q2 600/q3–5 1200+240）、f2 同品质；HeroArmsMiscConf f62–65 规则（源已培养、同品质、目标已培养先自动重置、12h CD/赛季前 2 次无冷却）。
- 服务端：`equip_arms.py` +`load_inherit_config()/_arm_growth_keys()/inherit_arm()`（错误码 8 种；目标已培养先 reset_arm 返还；扣目标 inheritCost；养成字段深拷贝到目标并清空源）；`server/arms_inherit.json`（`analysis/r174_build_inherit_config.py`）；`game_logic.py` +3655 分支（日志/3656/552）。
- 单测：`Round174InheritArmTests` +2（实抓 body 原样→迁移/材料/552 解码/落盘/目标继续精炼/重置返还；自动重置+品质/未培养/同 arm/未知/料不足拒绝）→ **218→220 OK**。
- 实机（21:39–21:48，注入 6 装备+6×10 碎片、材料 1300/300、重置前 attrGroup）：21:39 修复前 generic-empty 仍本地“拓印成功”（r2770）；21:42:30 `3655 seq=37 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={}` → 3656(21B)+552；源清空、目标 cur101/usingCoreInfo 211050×1；材料 1300→100/300→60；源详情“寻常”（r2778）、目标“寻常一”（r2782）；目标继续精炼 `3674 seq=68 08061206100108f0f00c` → 寻常二 +2、usingCoreInfo [211050×1, 211056×1]（r2786）；目标重置页 丈八蛇矛×1+百里剑×1（r2787）→ `3659 seq=28 0806` → `ResetArms ok itemRetRefining={211050:1,211056:1}`（r2789）；21:48:42 `3655 seq=37 08011003`（→凌天凤冠 已培养）→ `autoReset={'itemRetRefining':{211052:1},'cleared':['refiningInfo']}`、目标得源进度、211052 10→11（r2794）；未培养太阿剑源按钮灰+提示（r2790）。
- 边界：注入前置；冷却/赛季次数未实现（自建不校验）；雕纹等比转化/符文石卸下镶嵌未实现（原样拷贝）；自动重置未置重置冷却；源穿戴驻防/战斗为自建近似；实机仅 q4 目标；3607 ForgeArms/Curve/符文石未做；ResetSucc config nil 遗留。
- 干净存档恢复（15 英雄/22 道具/无材料碎片熔火石），默认重启主城 r2795；证据 `analysis/r174_inherit_arm_evidence.md`、`r174_inherit_arm_live_log.txt`（19 行）、图 836–852；文档 清单 D16/§CS Round 174、README §145、本 §170。
- 下一批：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石 → D15 判定源 → D10 剩余。

## 171. Round 175（2026-12-29）：H7 排行榜个人势力值榜实机——506→507+936 简报、单机自身 1 条、其余榜空榜（222 项测试）

- 协议/配置：`506 LordRankDetail {1:rankId,2:province,3:extraQueryInfo,4:seasonFaction}` → `507 {1:rankId,2:selfRankInfo,3:rankInfoArray,4:selfProvinceRank}`；`DetailRankInfo {1:rankValue,2:rankNo,3:profileType,4:uid,8:modifyTime}`；`504→505` overview；RankRuleData 110 行、RankIdEnum。实机页签 rankId：个人-势力值=52、战功=57、首占=59(+resourceLv)、联盟-势力值=11、战功=58、战力=5。
- 服务端：`game_logic.py` +504/506 分支：仅 rankId 1/52/54 返回本角色（rankValue=totalPower、rankNo=1、selfProvinceRank=1、profileType=2），其余仅 `{1:rankId}` 空榜；936→937 沿用既有简报。
- 单测：`Round175LeaderboardTests` +2（507 字段/936 简报/505；联盟/战功/首占空榜）→ **220→222 OK**。
- 实机（22:00–22:10）：修复前 506→generic-empty（r2800 我的势力值 0/未上榜/暂无数据）；实现后 `506 seq=26 08341000` → `LordRankDetail rankId=52 -> self rankNo=1 rankValue=848915` → 507(69B) + 936(uids=[self]) → 937(67B) → “个人势力值排行榜/我的势力值 848915/全榜排名 1/洲排名 1/本地领主 九野 848915”（r2802/r2812）；初版全榜自报导致联盟榜假行（r2804）、首占占位行（r2808）、战功列填势力值（r2803）→ 修正为空榜：首占 r2813（未上榜/尚无人占领该等级资源点）、个人战功 r2816（我的战功 0/暂无数据）、联盟 r2817（未加入联盟/暂无数据）。
- D16 勘查（未实现）：雕纹 `PopupBox_EquipageCarveExchange`（r2797）→ 3649 StartCurve `0801` 实抓 → `Menu_EquipageCarve` currentCurve nil（缺 3650 mapId+552 curveInfo）；符文石 `Menu_EquipageCameoMess`（r2801）；3607 ForgeArms 无 UI 调用方。
- 边界：单机仅自身 1 条（无 NPC 假榜）；仅个人势力值类有数据；官方统计口径/奖励/周榜总榜/洲筛选未还原；504 实机未调用。
- 干净存档恢复，默认重启主城 r2819；证据 `analysis/r175_leaderboard_evidence.md`、`r175_leaderboard_live_log.txt`（76 行）、图 853–862；文档 清单 H7/§CS Round 175、README §146、本 §171。
- 下一批：D16 雕纹 Curve / 符文石 → D15 判定源 → H7 其余榜 → D10 剩余。

## 172. Round 176（2026-12-29）：D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649→552+3650 地图渲染；3653→3654 节点激活/青石刻刀（224 项测试）

- 协议/配置：`3649 StartCurve {1:armId}` → `3650 {2:mapId}` + 552；`3653 CurvePoint {1:armId,2:pointId}` → `3654 {1:success,2:curveEnd}` + 552；552 恒发 `curveInfo(4)`（curveTimes/totalEffect/totalCurveCosts/currentCurve{mapId,pointState,effect,penNum,maxPenNum}/unlockedTimes）；`server/arms_curve.json`（r176_build_curve_config.py：20 地图/374 节点/20 属性/20 档位/4 消耗行/4 里程碑）；r176mem 转储（Frida 1GB 23s）得 Menu_EquipageCarve/Pan_EquipageCarveItem/PopupBox_EquipageCarveExchange 脚本。
- 服务端：`equip_curve.py` +start_curve/curve_point/_point_effect；`player_data.py` +curveInfo 编码恒发；`game_logic.py` +3649（[552,3650] 顺序）/3653 分支与日志。
- 单测：`Round176CurveTests` +2（StartCurve 字段/扣材料/552 解码/落盘/CURVE_IN_PROGRESS/ITEM_NOT_ENOUGH；CurvePoint 激活/pen/效果/totalEffect/552 解码/POINT_LOCKED/ALREADY_ACTIVE/NOT_FOUND/NO_PEN/NO_CURVE）→ **222→224 OK**。
- 实机（22:12–22:33，注入装备/材料）：修复前 3649→generic-empty→currentCurve nil；实现后 StartCurve map 11/4/12/10/7/3（cost 25034:100+25035:20，pen 13/16/14/16/15）；r2826 map12 干净渲染 16/20；22:27:27 `3653 seq=30 body=6 108ec4060801`→`CurvePoint ok mapId=7 pointId=107022 pen=15/20 totalAttrs=[{40101:0.0014}]`→3654(23B)+552、r2830 点亮 100%/60%；22:29:36 `10efa4060801`同；state=2 不点亮已回退。
- 未闭环 ⚠️：激活节点 `Pan_EquipageCarveItem.lua:78 attr nil`（SetStates/self.attr/pointCfg.rank 与 effect 结构未对齐）；节点属性展示/英雄属性/3651-3652 属性组/3698-3699 里程碑/curveEnd 奖励/次数冷却未做；自建：随机图1..12、13~20刀/上限20、必成功、attId/档位/品质→cost行；符文石/3607 未做。
- 干净存档恢复，默认重启主城 r2836；证据 `analysis/r176_curve_evidence.md`、`r176_curve_live_log.txt`（42 行）、图 863–865；文档 清单 D16/§CS Round 176、README §147、本 §172。
- 下一批：D16 雕纹收尾（SetStates 属性结构→节点属性/终点奖励/属性组/3698）→ 符文石 → D15 判定源 → H7 其余榜 → D10 剩余。

## 173. Round 177（2026-12-29）：D16 雕纹 Curve 收尾【主链路实机 ✅】——修 Pan:78 / Menu:442·453 / prePoint OR；map9 全链路至终点+结束弹窗；属性行累计/重启保持（225 项测试）

- 根因（r176mem 反汇编）：① pointState 须写全节点（InitListCarveItem 遍历 pointState 调 Pan SetNetData/SetEndAttrData 初始化 self.attr → 否则 Pan:78）；② `arm.attrGroup(6)` 4 行供 InitCarveArrts 建 `carveItemCtrl[attId]`/`curattrs[attId]` → 否则 Menu:442/453；③ `lastActivePointId`=最大 state==1 pointId，`OnClickCarveNode` 校验 `lastActivePointId ∈ prePoint` → prePoint 为任一前置（旧 all(pre) 误拒 109061 → POINT_LOCKED 弹窗）。
- 服务端 `server/equip_curve.py`：+`_ATTR_SLOTS`/`attr_group_for`/`_last_active`；`start_curve` 写全节点 pointState（state=0+effect）+ `attrGroup` 4 行；`curve_point` OR 前置校验、state=1、totalEffect 仅激活节点、curveEnd 按“最后激活节点的后继”/终点/无刀；缺失 attrGroup 兜底。
- 单测：`Round176CurveTests` 断言同步 + 新增 `test_curve_chain_or_pre_and_curve_end_round177`（图 2 全链 8 节点至终点 102091、OR 前置、回头拒绝、pen 15→7、totalEffect 累加、落盘/552）→ **224→225 OK**。
- 实机（22:39–22:56，图 866–874，注入装备/材料/测试档）：map 2 r2837 逐节点属性/终点 +0.190%；map 9 r2839 4 属性行 +0% → 22:45:38 `10ded3060801`（109022）→ +0.14/4%（r2840）→ 22:46:13/24/30 109031/109041/109051（pen 15/14/13）；22:46:36 109061 旧规则 POINT_LOCKED（r2843）；22:49:51 重启重进 r2846 状态保持（4 节点/13 刀/0.19/0.19/0.19/0.14）；22:51:23/30/45 `1085d4060801`/`108fd4060801`/`1099d4060801`（109061/109071/109081，pen 12/11/10，r2847 6 节点 0.38/0.19/0.19/0.33）；22:51:57 `10a3d4060801`（109091）→ `curveEnd=True` pen 9/20 → 3654 25B → r2849 结束弹窗（消耗 8/激活 9 节点/+0.57/+0.38/+0.57/+0.52%）；r2850 回详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11/8 节点）但 unlockedTimes 未变 ⚠️。
- 未闭环 ⚠️：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（PopupBox_EquipageCarveReplace 未取得）、详情页雕纹区「未解锁」、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attId/档位/成本行、prePoint OR、attrGroup 固定映射；符文石/3607 未做。
- 干净存档 `_save_before_r173.json` 恢复，默认重启（22:55:37 重连）主城 r2854；证据 `analysis/r177_curve_evidence.md`、`r177_curve_live_log.txt`（43 行）、图 866–874；文档 清单 D16/§CS Round 177、README §148、本 §173。
- 下一批：D16 剩余（3651/3652、3698、详情页、二次开雕/上限）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。

## 174. Round 178（2026-12-29）：D16 雕纹续【次数循环实机 ✅】——3698 免费继承、二次/三次开雕、消耗行区间修正、totalEffect 跨次累计、结束时清空 currentCurve（228 项测试）

- 协议：`UnlockMilestoneCurveTimes{armsId}→空`（实抓 3698 `0801`）；`ChooseCurveProperty{armId,propId,subsId}→空`（未实机）；客户端弹窗 `carveTime=curveTimes`、`carveMaxTimes`=里程碑锁表(stage≤12)最大 unlockNum=99（`playerBaseInfo.milestoneId=Clamp(14,1,12)=12`）、`min(carveTime,carveMaxTimes)`；消耗行 `minTimes<=curveTimes<=maxTimes` 首次命中（`curveTimes=1`→100+20、`=2`→200+40）。
- 服务端：`equip_curve.py` +`curve_player_stage/carve_max_times/unlock_milestone_curve_times`；`_cost_items_for` 区间选行；`start_curve` 存 `baseAttrs`；`curve_point` 累计 totalEffect、`end` 清空 currentCurve（mapId=0）；`game_logic.py` +3698 分支（`[3699,552]`、失败 errorCode=1）。
- 单测：`Round176CurveTests` 3→6 项（chain 更新 + 3698 + 消耗行/二次开雕 + 跨次累计）→ **225→228 OK**。
- 实机（22:58–23:17，图 875–886，测试档注入）：r2855 详情 3 槽（谋略攻击 0.38/武力防御 0.57/谋略防御 0.52）+未解锁；r2856 免费继承→23:06:53 `3698 0801`→`ok unlockedTimes=1/1 curveTimes=1 maxTimes=99`→r2860 结果弹窗（0/0 节点+0.57/0.38/0.57/0.52）；r2861 正常弹窗 100+20；23:08:49 `3649 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863；map11 8 次 3653（`10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801/10d5e3060801/10dfe3060801/10e9e3060801/10f3e3060801`，111021/031/041/051/061/071/081/091，pen 19→12）→`curveEnd=True`→r2867 结束弹窗 消耗 8/激活 9 节点/+0.57/+0.38/+0.71/+0.38%；存档 currentCurve mapId=0、totalEffect 0.0057/0.0038/0.0071/0.0038；r2868 文案“已解锁2次…继承到2次”→23:13:35 `3698 0801`→`unlockedTimes=2/2 curveTimes=2`→r2871 弹窗 当前次数2/200+40→23:14:18 `3649 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→totalAttrs 40201:0.0085→r2873 武力防御 +0.85/4%（累计）；返回 r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2876 旧值→r2877 重进详情 0.85/0.38。
- 未闭环 ⚠️：`ChooseCurveProperty 3651/3652` 属性组切换未实机/未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位，点击均命中 m_BtnCarve→Exchange；脚本未在 r176mem）；属性上限 4%/满值 10% 未实现；英雄属性联动未验证；3698 语义、结束清空 currentCurve 为自建/推断；详情 4 槽第 4 槽（生命）未解锁、详情不随 552 自动刷新；符文石/3607 未做。
- 干净存档 `_save_before_r173.json` 恢复，默认重启（23:16:55 重连）主城 r2880；证据 `analysis/r178_curve_evidence.md`、`r178_curve_live_log.txt`（45 行）、图 875–886；文档 清单 D16/§CS Round 178、README §149、本 §174。
- 下一批：D16 收尾（3651/3652、属性上限/满值、英雄属性联动）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。

## 175. Round 179（2026-12-29）：D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️】——3 槽/选择弹窗 + 3678 MountStone（231 项测试）

- 配置：APK 提取解密 ArmsStone*/Stone* pbin（`analysis/r179_build_stone_config.py` → `server/arms_stone.json`：conf 10/show 40/slots 3/compose 7/entries 9/props 284/decompose/misc 43200…）；实机证实 ArmsStoneConf f2=type、f3=rank；slot typeList 方[0,3]/六角[1,3]/圆[2,3]。
- 协议：MountStone 3678 {1:armsId,2:slotIdx,3:stoneId,4:opType}→3679 空（实抓 `1803100108012000`/`1803100108012001`）；3680–3687 字段确认未实现；userAttr.stoneInfo(191) 与 arm.stoneInfo(8) 结构见清单。
- 服务端：`server/equip_stone.py`（mount_stone：镶嵌/替换/卸下/冷却/错误码）；`player_data.py` +stones 字段 +`_stone_info` 发 191 + arm field8；`game_logic.py` +3678 分支；`analysis/r179_dump_mem.py` 转储 r179mem 取 Cameo 脚本（1GB 本地）。
- 单测：`Round179StoneTests` +3（配置/stoneInfo 下发/3678 全流程与错误）→ **228→231 OK**。
- 实机（23:22–23:37，图 887–897，测试档 `_save_r179_stone_test.json` 注入 4 石）：详情的符文石槽 → r2882 `Menu_EquipageCameoMess` 3 槽；左槽 → r2883 空弹窗；注入+下发后 r2884 列出 3 方石（辉石·旭 英雄谋略 0.25）；镶嵌→r2885 绑定确认→r2886 12h 提示→23:33:08 `3678 seq=29 1803100108012000` → `MountStone ok slot=1 stoneId=3 opType=0` → r2887 左槽显示/基础属性/替换；替换 r2889→卸下 r2890→23:34:10 `3678 seq=44 1803100108012001` → `removed=[3] mounts=[]` → r2891 清空；冷却→23:36:09 卸下 `3678 seq=35 …2001` → stone3 coolDownExpireSec=1798601769 → r2894「镶嵌冷却」。
- 未闭环 ⚠️：3680–3687 合成/分解/自动分解/锁定未实现；获取途径未做（注入）；词条→属性/战力/评分/拍卖未验证；3678 服务端规则自建（opType/替换/冷却/错误码）；槽位里程碑未验证；收尾干净档文件核对通过但客户端自动重启进入引导巡游未截到主城终图。
- 干净存档 `_save_before_r173.json` 恢复，默认重启；证据 `analysis/r179_stone_evidence.md`、`r179_stone_live_log.txt`、图 887–897；文档 清单 D16/§CS Round 179、README §150、本 §175。
- 下一批：D16 符文石收尾（3680–3687 + 获取 + 词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。

## 176. Round 180（2026-12-30）：D16 符文石收尾【3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 仅协议+单测 ⚠️】——背包符文石页/分解弹窗/合成界面（233 项测试）

- 配置/规则：`StoneDecomposeConfData`（0→1000/1→2000/2→5000/3→10000 铜币=coins["2"]）；`ArmsStoneComposeConfData` 7 行按 (rank1,rank2) 给结果 rank 权重（(1,1)=0/9700/300/0，实机预览 3%/97%）；`ArmsStoneEntriesComposeConfData` 9 行词条数权重（f5/f6/f7=P(0/1/2 词条)）；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金。自建 ⚠️：同类型/rank≥1/未锁/未镶；tid=112000+rank*10+(type+1)；showId 取该 rank 首组 4 个；词条取两石 properties 并集、propVal 取大；desc=ComposeResult0；多对批量原子校验。
- 协议：`DecomposeStone 3682{1:packed stoneIds}→3683{1:num}`（实抓 `0a020201`=[2,1]、`0a0104`=[4]）；`ChangeStoneLockState 3686{1:stoneId,2:state}→3687{}`（实抓 `10010802/10010803/10000803/10010808`）；`ComposeStone 3680{2:[{1:stoneId1,2:stoneId2}]}→3681{3:[{1:newStoneId,2:desc}]}`（实抓 `120408031006`）；`SetAutoDecomposeStone 3684/3685` 未实机 ⚠️。
- 客户端依据：r180mem/r180mem2 转储（新 arena 基址 `0x31362000000`，`analysis/r180_dump_mem2.py`/`r180_dump_mem3.py`）反汇编 `Menu_EquipageCameoSynthesis`（chunk 918–948 合成请求/回调、640–689 结果页）与 `PopupBox_EquipageCameoResolve`（chunk 223–233 分解请求等）→ 3681 回调按 newStoneId 取新石、desc 为状态文本 key，故回包 `[552, 3681]`。
- 服务端：`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/_show_ids_of_rank/_parse_compose_items/_weighted/compose_stone`；`server/game_logic.py` +3680/3682/3684/3686 分支；`server/tests/test_protocol.py` +2 测试 → **232→233 OK**。
- 实机（23:54–00:28，r2913–r2963，图 899–921）：r2920 背包符文石页 4/300→r2921 首次锁定抓包→r2922/r2923 分解弹窗+全部放入（铜币 2000）→r2934 重进 2/300→r2935 锁形（3686→3687+552）→r2936 解锁→r2939/r2940 铁匠铺「符文石合成」→r2943 2 枚辉石→r2947 预览→r2948 占位结果页→r2951 结果页（辉石·晖/「蒙尘」/英雄谋略 0.25）→r2952 列表仅新石→r2957 背包 2/300→r2959 重启后锁形保持→r2960 排除锁定仅 1000→r2963 **1/300**。
- 未闭环 ⚠️：3684 自动分解无实机 UI 入口/触发未做；合成仅 ComposeResult0「蒙尘」；批量合成 `PopupBox_EquipageCameoBatch`/快速合成/合成界面上锁/结果页去镶嵌/分享未实机；客户端预览 r2947 词条 10%/10%/10% 与属性名字 9.99~99.99 + RefreshRight L561 报错、分解弹窗不自动刷新（重进正确）；获取途径未做（注入）；词条→属性/战力/评分未验证。
- 干净存档恢复（`_save_before_r173.json`）+ 默认重启 + 干净主城终图；证据 `analysis/r180_stone_evidence.md`、`r180_stone_live_log.txt`、图 899–921；文档 清单 D16/§CS Round 180、README §151、本 §176。
- 下一批：D16 剩余收尾（3684 入口/自动分解触发、合成其余状态/批量/快速合成、词条联动、获取途径）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。

## 177. Round 181（2026-12-30）：D16 符文石收尾 2【批量合成 4 对→4 石 / 快速合成 / 合成界面上锁 实机 ✅；比较器词条限制、去镶嵌 ⚠️】——`PopupBox_EquipageCameoBatch` + `PopupBox_EquipageCameoSucc`（234 项测试）

- 实机（00:33–00:42，r2968–r2985，图 923–936；10 枚测试石）：合成界面「批量合成」→ `PopupBox_EquipageCameoBatch`（筛选/属性优先/词条数量优先/4 对配对+预览/底部 (4/10)，r2974/r2975）→ 确认 r2976「将使用8枚符文石合成4枚符文石」→ `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`（4 对 `[(10,1),(4,5),(2,3),(7,8)]`）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])] stones_left=6` → 552+3681(165B) → 「合成成功」4 卡 r2977 → 列表刷新 r2979；快速合成（m_TogFast r2981✔）`3680 seq=59 body=6 1204100d080c` → 新石 15（辉石·晖/英雄谋略 0.25）→ 结果页 r2982；合成界面「上锁」`3686 seq=73 body=4 080b1001` → locked=True（r2984/r2985）；「去镶嵌」仅回铁匠铺 r2983 ⚠️。
- 客户端限制 ⚠️：`PopupBox_EquipageCameoBatch` 比较器 `SortMatchTypeFirst`（r181mem chunk 452–495）要求每枚可合成石同时含英雄+兵种词条（缺兵种 `:483 troopA nil` r2971；缺英雄 `:481 heroB nil` r2973/r2978），否则列表空；统一「英雄谋略+剑士武力攻击」后 4 对正常并批量成功。我方 R180 自建合成规则可能产出 0/1 词条石（本轮 id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量弹窗重渲染再报 `heroB` nil（r2978）；官方词条类型/数量语义待对照。预览：批量 2/1/0 词条=0%/40%/60%、属性范围 0.50~2.00 / 0.50%~2.00%（与 (1,1) 配置 1000/8000/1000 不符，客户端）；`PopupBox_EquipageCameoSucc:132` Lua 报错不影响展示。
- 客户端脚本：`analysis/r181_dump_mem.py`（pid 53406，arena 基址 `0x44b8c000000`，1024MB）→ `PopupBox_EquipageCameoBatch` 44 chunks（_UpdatePanel 201–235、比较器 452–495、RefreshList 334–393、OnClickBatch 569–600、确认/奖励 553–610）、`Menu_EquipageCameoSynthesis` 74 chunks（OnClickBtnGoEquip/OnClickTogFast/OnClickTogLockCameo）。
- 服务端/测试：无服务端代码改动（R180 `compose_stone` 已支持 repeated pairs）；`test_protocol.py` +`test_batch_compose_round181`（实抓批量/快速报文解码、4 对结果/落盘、3686 字段序变体、锁定后批量 STONE_LOCKED）→ **233→234 OK**。
- 未闭环 ⚠️：官方合成语义（类型限制/tid-showId/词条并集与取值/desc 状态/属性值重随）；批量弹窗筛选/词条数量优先/详情/Plans 未实机；3684 自动分解无 UI 入口；获取途径未做（注入）；词条→属性/战力/评分未验证。
- 干净存档恢复 + 默认重启 + 干净主城终图；证据 `analysis/r181_stone_evidence.md`、`r181_stone_live_log.txt`（15 行）、图 923–936；文档 清单 D16/§CS Round 181、README §152、本 §177。
- 下一批：D16 剩余（合成词条语义/规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。

## 178. Round 182（2026-12-30）：E3 资源道具实机 ✅ / 建造·科技加速道具协议+单测 ⚠️；D16 雕纹 3651/3652 入口仍不可达 ⚠️——ItemConfData type=1/2/3/4 + type=11 f5=2/3（235 项测试）

- 配置：ItemConfData 解密——type=1/2/3/4 资源道具 24 种（101/111/121/131/141/151=1/1000/10000/50000/100000/200000；食物+1、石头+2、黄金+3；f22=1）；type=11 f5=2 建造 6020–6025、f5=3 科技 6002/6030–6035、f5=4 训练 6003/6040–6045、f5=5 治疗 6050–6055；type=69 技能点 20000（f22=9999）。
- 服务端：`server/player_data.py` +`RESOURCE_ITEM_REWARDS`/`BUILD_SPEEDUP_ITEMS`/`TECH_SPEEDUP_ITEMS`；`use_item` 资源（stock += 每份×数量，`resource_cap` clamp）、建造（build_queue 最早到期 speed_up_ms += → finish_due_queues）、科技（castle_tech_queue → advance_castle_tech）分支；NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣；6050 仍 ITEM_USE_UNSUPPORTED。`test_protocol.py` +`EconomyTests.test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**。
- 实机（00:59–01:04，r2991–r3011；图 938–951；测试档 `_save_r182_item_test.json`）：资源道具 5 次实机——121×2（`178 seq=106 08791002`→木材 +20000→173万）、122×1（`seq=131 087a1001`→食物→186万）、123×1（`seq=140 087b1001`→石头→193万）、124×1（`seq=144 087c1001`→黄金→171万）、114×1（`seq=154 08721001`→黄金→172万）；背包条目消失、HUD/存档一致（resources 1732302/1862443/1931100/1720302）。注入队列自然到期：r3001「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`、`CityEventFinish queue=1 completed=[7]` → building7 10→11、castle_tech{'101':2}。
- 未实机 ⚠️：6020 选中仅描述无使用按钮（r3005/r3006，与 R100 训练加速同客户端限制）；技能点 20000 无使用按钮（r3007）未实现；治疗加速不支持。
- D16 3651/3652 入口核查 ⚠️：详情 `m_BtnCarve` 覆盖雕纹区，~70 点扫描仅触发 Exchange/无响应（r2992）；r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）确认 `PopupBox_EquipageCarveReplace` 未加载、`PopupBox_EquipageCarveResult` 4 chunks 无 `m_BtnChange` 绑定；结果弹窗（r2996）点卡仅关闭；属性总览（r2994）无入口 → 仍不可达、未实现。
- 边界 ⚠️：加速道具自建规则/178 路径未实机；资源 clamp 自建、注入测试；3651/3652 未实现。收尾恢复干净存档；证据 `analysis/r182_item_evidence.md`、`r182_item_live_log.txt`（13 行）、图 938–951；文档 清单 E3/D16/§CS Round 182、README §153、本 §178。
- 下一批：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。

## 179. Round 183（2026-12-30）：I5 稳定性/存档损坏恢复【`.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级 ⚠️】——`PlayerStore`（238 项测试）

- 背景：旧 `PlayerStore` 主档损坏只做 `.corrupt-*` 备份后新建角色（丢进度）；本轮加 `.bak` 轮转与自动回滚。
- 服务端（`server/player_data.py::PlayerStore`）：`_bak_path/_read_player_file(utf-8-sig)/_quarantine(ms+去重)`；`save()` 仅当旧主档合法才轮转入 `.bak`，`.json.tmp`+`flush`+`fsync`+`os.replace` 原子替换；`get_or_create()` 损坏 → 隔离 → `.bak` 回滚（重写主档）→ 否则新建；主档缺失但 `.bak` 合法 → 恢复；`reload()` 损坏返回 None。
- 单测：`Round183StabilityTests` +3（轮转/损坏回滚/双坏新建/缺失恢复；30 次 save+reload；BOM 容忍）→ **235→238 OK**。
- 实机（01:10–01:15，r3013–r3017；图 953–956）：01:10:10 登录生成 `.bak`(15149B)+主档(15222B)；损坏#1 BOM 40B → `corrupt-1798564251542.json` + `recovered … heroes=15` → r3014；损坏#2 截断 54B → `corrupt-1798564316527.json` + `.bak` 回滚 → r3015；损坏#3 截断 45B → `corrupt-1798564460796.json` + `.bak` 回滚（stdout 留存 `analysis/r183_recovery_stdout.log`）→ r3016；30s RSS 58.6/58.6/58.5MB；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0、客户端 01:13:43 重连成功；收尾恢复干净档（主档与 `.bak` 均 15222B 干净）、清 `.corrupt-*` → r3017。
- 边界 ⚠️：长稳仅分钟级；`.bak` 仅上一份合法档；`reload()` 不回滚；人工写坏模拟；I5 仍 ⚠️。
- 证据 `analysis/r183_stability_evidence.md`、`r183_stability_live_log.txt`（24 行）、`r183_recovery_stdout.log`、图 953–956；文档 清单 I5/§CS Round 183、README §154、本 §179。
- 下一批：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。

## 180. Round 184（2027-01-01）：E3 宝箱/补给道具（type=18 useType=1，15 种）实机 ✅；随机符文石箱等 11 种缺奖励组 ⚠️——`item_boxes.json` + `use_item` 宝箱分支（239 项测试）

- 配置：`analysis/r184_build_box_config.py` → `server/item_boxes.json`（ItemConfData type=18/useType=1/f5=奖励组 + RewardConfData_*.pbin 组→奖励）：15 种宝箱（201–210/30001/30002/100506–100509）；缺失组 11 种（25005–25008、25038–25040、25041/25042/25043/25046 随机符文石箱）记 meta.missing_groups。
- 服务端：`server/player_data.py` +`_BOX_CONFIG`/`load_box_config()` 与 `use_item` 宝箱分支（奖励 itemId∈RESOURCE_ITEM_REWARDS → resources stock += 每份×数量（clamp）；其它→背包）；`test_protocol.py` +`EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。
- 实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json`）：202 → `178 seq=50 100108ca01` → 木220→225万/食288→293万/石295→300万；205 → `178 seq=56 100108cd01` → 木/石/金各+70万（295/370/289万）；25041 → `178 seq=65 100108d1c301` → `ITEM_USE_UNSUPPORTED` + 客户端「protoId: 178 errorCode: 1」（r3024）⚠️；201×2 → `178 seq=72 100208c901` → 木305万/食303万；100506 → `178 seq=81 1001089a9106` → 木315/石380/金299万；items 201/202/205/100506=0、25041=1。
- 环境注记：R183 收尾后环境挂起约 2 天 20 小时（2027-01-01 21:06 恢复）；服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连成功；离线产出按 7200/h 结算（木 168→220万，r3019）。
- 边界 ⚠️：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石获取途径）；资源类奖励直接入资源为自建；useType=4 的 type=18 不支持；无「恭喜获得」明细弹窗；测试注入。收尾恢复干净档（主档/`.bak` 15222B、15 英雄/22 道具/coins2=375085）→ r3029 干净主城。
- 证据 `analysis/r184_box_evidence.md`、`r184_box_live_log.txt`（12 行）、图 957–967；文档 清单 E3/D16/§CS Round 184、README §155、本 §180。
- 下一批：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。

## 181. Round 185（2027-01-01）：D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）——`Round173RefiningTests` 回归固化（240 项测试）

- 服务端无代码改动（`server/equip_arms.py::refining()` R173 实现）；`server/tests/test_protocol.py` +`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185` → **239→240 OK**（`Round173RefiningTests` 4→5 项）。
- 实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982；测试档 `_save_r185_refine_test.json` = R179 测试档 + arm1 `refiningInfo` cur=301 + 碎片 211050/51/52/53/55/56 各 60）：百里剑 200050 余下 11 节点 302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵，全部用 211050：`3674` seq=47,62,71,80,90,99,104,113,123,132,141（`body=10 08011206 10<costNum> 08eaf00c`）→ `Refining ok`+`3675`+`552`，211050 60→20（本轮耗 40 枚）；达成 `curNodeId=1001/isFullRefining=True/unlocked 15 节点/usingCoreInfo 15 项`。
- 满精炼拒绝：`3674 seq=151 body=10 08011206100508eaf00c` → `REFINING_FULL`（3675 errorCode=1，39B）+客户端「protoId: 3674 errorCode: 1」（r3049），存档不变 211050=20/full=True。
- 3659 满精炼重置：重置页 r3056 培养消耗 熔火石 100/乌金陨铁 20/百里剑 42/太阿剑 1/凌太凤冠 1/六韬讲义 1 → 确认弹窗 r3057（每赛季前 2 次重置无冷却）→ `3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660`+`552` →「重置成功」r3058；碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520，arm1 培养字段清空并落盘。
- 刷新展示：重建详情 r3055 精炼「神兵」+「满」+ 神兵专属效果（连击 30% 概率普攻 3 次、装配追击技能触发概率 +1.5%、孙权专属等）；重置后 r3060「寻常」（连击 20%）+ 雕纹四格「未解锁」；客户端图谱需返回重进才刷新（r3053 同会话旧显示）⚠️。
- 边界 ⚠️：前 4 节点为 R173 实机；测试前置注入（未同会话从锻造跑到神兵+重置）；精炼属性未计入战斗数值（AOEPBIN 未还原）；重置返还为自建、冷却未实现；成功弹窗无逐项返还明细。收尾恢复干净档（主档/`.bak` 15222B、15 英雄/22 道具、coins2=375085）→ r3061 干净主城（图 983）。
- 证据 `analysis/r185_refine_evidence.md`、`r185_refine_live_log.txt`（52 行）、图 968–983；文档 清单 D16/§CS Round 185、README §156、本 §181。
- 下一批：D16 剩余（3651/3652 入口仍不可达=外部阻塞；随机符文石箱奖励组缺失；转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。

