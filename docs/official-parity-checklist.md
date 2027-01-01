# 正式服级玩法验收清单（Official Parity Checklist）

> 权威验收清单 · 目标 `goal-aebfb24c-a975-4b9d-9d57-ec80bd1955fd`（active，自动续行）
> 规格来源：官方正版 1.28.0.66 客户端、真实抓包（`analysis/official_*`）、可读官方配置表（`analysis/decrypted_pbin`）、
> 更新记录与客户端 UI 实测。最后核对：**Round 185（2027-01-01）**：**D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）**——① 服务端：`server/equip_arms.py::refining()`（R173 既有实现，本轮**无服务端代码改动**）；`server/tests/test_protocol.py` +`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（固化实机序列）→ **239→240 OK**。② 实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982；测试档 `_save_r185_refine_test.json` = R179 测试档 + arm1 `refiningInfo` cur=301 + 碎片 211050/51/52/53/55/56 各 60）：百里剑 200050 余下 11 节点（302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵）全部用 211050：`3674` seq=47,62,71,80,90,99,104,113,123,132,141 → `Refining ok`+`3675`+`552`，211050 60→20，达成 `curNodeId=1001/isFullRefining=True/unlocked 15 节点/usingCoreInfo 15 项`；满精炼后再 `3674 seq=151 body=10 08011206100508eaf00c` → `Refining rejected … REFINING_FULL` → `3675 errorCode=1`+客户端「protoId: 3674 errorCode: 1」（r3049）、存档不变（211050=20/full=True）；`3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660`+`552`，碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520，arm1 `refiningInfo/curveInfo/attrGroup/stoneInfo` 清空；重置页 r3056 汇总培养消耗（熔火石 100/乌金陨铁 20/碎片 42+1+1+1）、确认弹窗 r3057、重置成功 r3058。③ 客户端刷新：重建详情 r3055 显示精炼「神兵」+「满」+神兵专属效果（连击 30% 概率普攻 3 次、装配追击技能触发概率 +1.5%、孙权专属等）；重置后 r3060 回「寻常」（连击 20%）+雕纹四格「未解锁」；图谱缓存需返回重进才刷新（r3053 同会话旧显示）。边界 ⚠️：前 4 节点（101/102/201/301）为 R173 实机、`refiningInfo`/`attrGroup`/`curveInfo`/碎片为测试前置注入（未同会话从锻造跑到神兵+重置）；精炼属性 attrId 对应战斗数值表 AOEPBIN 未还原→未计入英雄/部队战斗数值（仅客户端文案展示）；重置返还公式（usingCoreInfo/totalCurveCosts 原样返还）为自建、重置冷却/赛季前 2 次免费未实现；重置成功弹窗仅显示 神兵→神兵（无逐项返还明细）。既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。**下一批：D16 剩余（3651/3652 入口仍不可达=外部阻塞，随机符文石箱奖励组缺失 → 转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。**
>
> 状态图例：✅ 实机验收通过（有截图/日志证据） · 🧪 自动化测试通过/后台已实现但缺实机 · ⚠️ 部分完成/有已知缺口 ·
> ❌ 未实现或实机不可用 · 🧱 外部硬阻塞。**只有全部 ✅ 才可把目标标记 complete。**
>
> 证据位置：截图 `docs/screenshots/`；实机日志 `server/logs/server.log` 与 `analysis/`（本地，不入库）；
> 单测 `server/tests/`（当前 **154 项通过**，`run-tests.cmd` 全绿）；详细记录 `docs/update-record-plan.md`；缺口 `docs/blockers-report.md`。

## A. 账号 / 存档 / 基础框架

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| A1 | 盒子目录服、TGCP 握手/加解密、登录 108/109、选服、出生州、RootAttrNtf 552 | ✅ | 实机登录进城（多轮截图 1–140）；README §9 | — |
| A2 | 角色存档 `server/data/players/player-<uid>.json`、重载恢复、旧档迁移 | ✅ | 单测 `test_*`；实机多次重开恢复 | 长时间/多档压力未验 |
| A3 | 心跳/网络质量/客户端性能上报/聊天回显 | ✅ | 实机日志；`_PAIRS` 通用回复 | — |
| A4 | 断线重连/切后台恢复/客户端重开不丢档 | ⚠️ | 多次 `force-stop` 重开实测 | 自动重连未做（服务端重启需重开客户端） |
| A5 | 协议版本一致性（本地客户端 vs 官方 1.28.0.66 pb） | ✅ | APK 与热更 `res/main/protobuf/net/pb` MD5 全同（`analysis/net_pb_hot`） | — |
| A6 | 反作弊/封包校验/白名单/防重放 | ⚠️ | 私服本地无校验 | 私服可接受，标注 |

## B. 主城内城 / 经济 / 建筑 / 队列 / 时代

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| B1 | 内城 HUD（资源/货币/势力/战力/繁荣度/任务栏/仓库上限/税收） | ✅ | 实机 r140_0 等；README §9 | 部分数值为沙盒 |
| B2 | 资源产出/结算/仓库上限（7200/h、上限 clamp） | ✅ | 单测 `test_resource_settlement_and_cap` 等 | 固定跨天 flaky 已修 |
| B3 | 建筑升级 141/142（资源校验、18 帝国币立即升级、排队/完成 145） | ✅ | 实机截图 1–119；单测 `test_city_upgrade_dispatch` | — |
| B4 | 新建建筑 143/144、拆除 | ⚠️ | 新建已实现；拆除未做 | 拆除协议/退料未做 |
| B5 | 预约升级/取消 73/27（5 槽、自动晋升） | ✅ | 实机+单测 | — |
| B6 | 加速 454 / 取消 929 退款 | ✅ | 实机+单测（建筑侧） | 训练加速弹窗未通（见 C5） |
| B7 | 时代/文明升级、全盛时代 | ✅ | 实机（TC Lv15/全盛时代，图 133 等） | 时代任务链未接 |
| B8 | 城堡设施研究 202/203、预约、效果接入英雄/编队/战斗 | ✅ | 实机+单测 `test_castle_tech_effects*` | 2000xx 效果表仍沙盒 |
| B9 | 征税 1223、资源兑换 1229、贸易/市集 | ⚠️ | 征税/兑换已实现+单测；市集交易未做 | 交易/拍卖未做 |
| B10 | 训练村民 448、村民安排 | ✅ | 已实现+单测 | — |
| B11 | 城墙/城防/守军 | ❌ | — | 未做 |

## C. 部队 / 士兵 / 伤兵

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| C1 | 兵种编队/调兵/部队编辑（预设队伍 1423 保存、英雄槽解锁、带兵上限） | ✅ | 实机 r153_a 部队编辑；单测 | — |
| C2 | 剑士营训练 155 入队/追加/取消 929/完成 145/收集 619 | ✅ | 实机截图 1–119；单测 | — |
| C3 | 训练面板进行中 UI（occupiedQueueIds） | ✅ | 实机 r140_0“训练中 02:00:04”；单测 | 取消后同会话残留（P3，重登恢复） |
| C4 | 训练加速按钮/454 弹窗 | ❌（守卫 `remain==0` 仍拦；配置原值 48/240 非缺失；真实根因待续） | **Round 120 再调查（21:24–21:25；客户端冷启动 pid 1851）**：训练进行中（1000 精锐剑士）→ 剑士营建筑面板出现「加速」项（图 431/r1692），点建筑面板「加速」仅关面板（无弹窗/无 C2S）；进 `Menu_SoldierTraining` 进行中面板（训练中 840/剩余 01:10:00/已有 3760，图 432/r1695）点底部「加速」(1495,991) → 仍弹红字“今日可用加速不足，无法加速”（图 433/r1696），无 454。重读代码（mem22）：`SystemConfigDataCenter 0x3b51cd8de00` maxHour=`miscConfList[1].soldierMiscConf.maxAllowedSpeedHourPerDay`；`0x3b51cd8de80`=`cityQueueInfo.usedTrainSoldierSpeedTimeDayLimit`；`0x3b51cd8df80` tech=`innerCity.techMaxAllowedSpeedHourPerDay`；`PopupBoxUIUtil.ShowSpeedUpPopupBox 0x3b51a9fe800 L280-381`：`maxHour=GetSoldierMaxAllowedSpeedHourPerTime()`、`usedHour=ceil((cityQueueInfo.usedTrainSoldierSpeedTimeToday or 0)/1000)`（更正 R100 的 /3600000）、`remain=max(maxHour-usedHour,0)`、`remain==0`→`Text_SpeedUpRunOutToday`、否则 `floor(item:GetItemSpeedUp(IST_Speedup_Train))==0`→`ShowView(37)`、否则 `ShowStackUI(PopupBox_SpeedupSoldier)`。`proto_CityQueueInfo` 无 `usedTrainSoldierSpeedTimeToday`（仅 `usedTechSpeedTimeTodayMs(11)`/`usedBuilding...Ms(12/13)`/`usedTrainSoldierSpeedTimeDayLimit(21)`），服务端未发 11/12/13/21 → usedHour=0；6003×12 在包。**更正**：`analysis/ResMisc.pb`（配置描述符）解析：`MiscConf.soldierMiscConf=field6`→`SoldierMiscConf.maxAllowedSpeedHourPerDay=field8(float)`、`MiscConf.innerCity=field2`→`MiscInnerCityConf.techMaxAllowedSpeedHourPerDay=field4(float)`；设备原始 `MiscConf.pbin`（5893B，12-26 安装）与 analysis 副本均有 **48.0 / 240.0** → 配置非缺失、R100“缺失=0”推断不成立。曾生成 `MiscConf_replace.pbin`（追加 field8=5.0、field4=5.0）经 1379 热更（overlay 落盘 5896B、`update finish file length>>>3`）但冷启动仍被拦 → 方向错误，已全部回滚（hotfix 文件/生成脚本/设备 overlay 删除，`HOTFIX_FILES` 与登录断言恢复 2 项）。C4 仍 ❌，真实根因（客户端 maxHour 解析为 0 的原因）待查 `mgr.cfg:GetMiscConf()` 生成/命名与 `miscConfList[1].soldierMiscConf` 可达性。**Round 100（mem16，base 0x5a3a0000000）**：训练面板 `Menu_SoldierTraining` L1431-1436 点击「加速」→ `PopupBoxUIUtil.ShowSpeedUpPopupBox(PopupBox_SpeedupSoldier, building)`；`PopupBoxUIUtil` 0x5a3a08ee800：`remain = max(GetSoldierMaxAllowedSpeedHourPerTime() - ceil(usedTrainSoldierSpeedTimeToday/3600000),0)`，**remain==0 → ShowWarnMsg('Text_SpeedUpRunOutToday') 并 return**（实机 17:08:17 红色提示“今日可用加速不足，无法加速”，图 335/r1195）；否则检查 `GetItemSpeedUp(IST_Speedup_Train)`，再 `ShowStackUI(PopupBox_SpeedupSoldier)` 才发 454。服务端 `_city_queue_info` 未下发 usedTrainSoldierSpeedTimeToday/DayLimit，used=0；实机仍命中 remain==0 → max 当前为 0；实机 17:03:56 训练 559 剑士后，建筑面板/训练面板「加速」均无请求；背包训练加速 6003×12 无“使用”按钮（图 332/r1185）；证据 `analysis/c4_training_speedup_evidence.md` **Round 102 定位**：mem16 中 `GetSoldierMaxAllowedSpeedHourPerTime` 的 K 常量引用仅 2 处（PopupBoxUIUtil / Menu_Package 调用方），无 Lua 函数定义 → 非已加载 Lua 函数（疑 C#/XLua 绑定或配置层），服务端无法直接改 maxHour；C4 属客户端/配置层边界。 | 属客户端/配置层边界：需改客户端配置/官方修复（`GetSoldierMaxAllowedSpeedHourPerTime` 未在 Lua 定义，服务端/热更字段无法令 remain>0）；菜单/训练面板「加速」在得到该额度前不会弹窗、不会发 454；E3 训练加速服务端已就绪（仅单测）；C4 ❌ |
| C5 | 治疗房舍/伤兵/治疗 | ❌ | 建筑 222 配置有，建造菜单无卡片，无伤兵来源 | 接真实战斗伤亡后做 |
| C6 | 士兵解散/裁军/回城补兵 | ❌ | 编队有“不补兵”下拉 | 未做协议 |

## D. 英雄（养成 / 属性 / 技能 / 天赋 / 装备）

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| D1 | 英雄列表/详情（heroInfo/sceneUserAttr.heroData、3D 模型、属性 1478/1479） | ✅ | 实机 r140_a；单测 `test_hero_info_and_preset_team` | 模型缺资源已补（puffer0 173 文件） |
| D2 | 属性加点/洗点 1006/1040 | ✅ | 实机截图 96–99；单测 `test_hero_attr_points` | — |
| D3 | 英雄进阶/升星 246/247（信物；4★→5★ 满阶） | ✅ | 实机 r87_a（曹操 4→5★ 进阶成功 +20 属性点）；单测；**Round 86 复验**：腓力四世 3★→4★（`Menu_HeroUpStarN` → 246 body 08101004 → 247+552 → 进阶成功弹窗，图 279–281/r972–974；+0/+20 差异为客户端旧/新阶配置取值，见 `analysis/d13_star_up_evidence.md`；R145 已解决：R88 顺序后弹窗 +20/4→5 +0，服务端 4★ 发 attr_point +20） | 将印(270xx) 优先消耗未验；**Round 88**：246 成功回复顺序改 `[552, 247]` + `item_is_cleared` 清缓存；艳后 2★→3★ 实机（图 289–293/r1001–1005）：进阶后面板一~三阶金星、四阶选中 +20、需求 0/2 红色；0/2 点进阶→`PopupBox_ItemGetWay` 信物不足引导（无 246）；重登保持；+0/+20 差异保留为未解决 |
| D4 | 技能升阶 1026/1027（技能信物；1→2 阶） | ✅ | 实机 r115_a（避芒击惰 1→2 阶进阶成功）；单测 | — |
| D5 | 技能装配/卸下 1018/1020/1842（第三槽显示）+ 5999 交换当前/备用技能槽 | ✅（R130 实机：第三槽显示 + 1018 装配 + 1020 一键拆卸；**R132 实机：5999 交换当前↔备用槽**；1020 单技能卸下/1842 批量仅单测） | 实机 r106_a/r116_b；R130 证据见下 | **Round 130 修复（实机）**：根因 `proto_Hero.heroSkillSlot(21)` 从未下发——客户端 `HeroDataCtrl` 槽位解析按 `heroSkillSlot[index - slotIdOffset(2)]`（equipSkillIndex=3→[1]、tuPoIndex=4→[2]；mem16 L121-224/2887-2993/3166-3191）；服务端 `_hero_entry` 增写 21（extras 顺序）+ 空时 `heroSkillSlot_is_cleared(2021)`。实机：1018 曹操持久战 200034 `body=20e29a0c280008121000` → 第三槽显示 4★持久战（图 496/r1929）；1018 孙武巨石冲击 200002 `20c29a0c2800080e1000` → 第三槽显示并带等级（图 499/r1943、r1956）；1020 一键拆卸后第三槽回 `+` 且重连保持（图 502/r1958、r1954）。入口：第三槽 `+` → 带英雄上下文 `Menu_HeroSkillListN`（图 494/r1920）→ `可装配 1/1` 技能点「装配」（图 495/r1926）；已被他人装配的技能显示「已装配」按钮禁用。**R132 5999 实机**：圆形箭头 `m_BtnChange`/`m_BtnClick→OnClickSwitchBtn`（PopupBox_HeroSkillLevelUp L782-798）→ `5999 {1:heroId, 2:teamType}`；服务端交换 `heroSkillSlot(21)` 当前额外槽 ↔ `heroSkillSlotBackup(75)` 备用槽（`_hero_entry` 同时下发 75 与空时 2075；固有技能不动、只保留已学习技能），回 `6000`+`552`；实机 孙武第三槽 顺德明辉 200263 → 点箭头（抓包 `type=5999 body=4 080e1000`）→ 日志 `ExchangeHeroEquipSkillLocation hero=14 teamType=0 -> equipped=[200080] backup=[200263]` → UI 原地刷新为蛮勇侵袭，重连保持（图 542–544）；未知英雄 `6000 error_code=1 HERO_NOT_FOUND`。单测 `test_hero_equip_skill_protocol` 增 21/2021 断言、`test_exchange_hero_equip_skill_location_5999` 覆盖 75/2075/交换/换回/过滤/存档 |
| D6 | 英雄招募（活动/限定池） | ⚠️ | 活动池完成：17 活动池（普通池隐藏，图 136/137）、万里江山实机抽卡扣江山画令/技能点+10（图 138）；单测 24 池 | **与 D7 关系**：D6 仅指 17 个活动/限定池；问鼎/割据/群雄赛季卡包另见 D7（⚠️ 依赖客户端表补丁、选池/高级招募 10 连/条目去重未闭环），故 D6 不能标全绿；D8/D9 未做；**Round 133**：官方卡池规则文本（`HeroRecruitGeneralPool_replace` f39）——池 600“每5次招募必得传奇英雄”、池 15/16“开服持续5日；每5次招募必得传奇英雄”、池 19“50抽内必赠特选英雄（5选1）、总计可抽50次”；官方 552 extroInfo 保底计数默认橙 25/紫 5（池 4 橙 50）已对齐到服务端 extroInfo（见 D8/§CS Round 133）；抽卡保底/概率规则与限定池时间/内容逐项官方对照仍未做（D6 仍 ⚠️）；**Round 136 官方配置审计（图 549/r2069）**：逐池对照 `HeroRecruitGeneralPool_replace`（115 行）与 base：17 活动池/赛季池名称、价格（f8 coin/resource/item + 单抽/五连）、featured（f16+1000）全部一致；官方 f39 规则文本核对：600“每5次招募必得传奇英雄”、15/16“开服持续5日；每5次招募必得传奇英雄”、19“50抽内必赠特选英雄（孙尚香/李广/廉颇/项楚/汉尼拔 5选1）、服务器开启后30天内、总计可抽50次”；修正池 19 时长 168h→720h（官方30天），实机新人特选页显示「29天22小时 后结束」+“特选英雄 50次内必得/剩余次数 50/50/10次必赠史诗或传奇/50次必赠特选传奇英雄/招募5次 800 -20%”。**未做/⚠️**：抽卡保底仍自建（未按官方“每5次必得传奇英雄”“池19 50抽必赠特选”“每次必赠史诗或传奇”重做）；池 600 时长 168h 自建；官方开放/结束时间字段未定位；D6 仍 ⚠️；**Round 138 池 19 官方 f39 规则（实机，图 552–553）**：`NEWBIE_SPECIAL_POOL_ID=19/NEWBIE_SPECIAL_MAX_PULLS=50/NEWBIE_SPECIAL_HERO_IDS=(40,48,58,7,23)`；`recruit_hero` 按池 19 累计截断（余量不足只抽余量、`limitStop=True`），达 50 抽回 `RECRUIT_LIMIT` 不抽不扣；第 50 抽必赠 5 选 1 特选英雄卡（未拥有优先；已有→信物；`specialGranted` 一次）。实机：注入 total=48 → 5 连截断为 2 抽、第 50 抽强制 **孙尚香 1040**（日志 `newHeroes=[40] orange=1 pulls=[[(20057,1)],[(1040,1)]] limitStop=True specialHero=40`），结果页 2 张含孙尚香（新 5★，图 552/r2078）；存档 `extroByPool.19={gained1,total50,since0,specialGranted true}`、金币 −396；552 池 19 `gained1/idx50/before0/next25`；再抽 → `RecruitHero rejected pool=19 x0: RECRUIT_LIMIT` → 493 error（图 553/r2079）；重登保持；单测 `test_pool19_newbie_special_guarantee_round138`（截断 5→2 + 强制孙尚香；再抽 RECRUIT_LIMIT；49+单抽且孙尚香/项楚已拥有→强制李广 1048）。证据 `analysis/r138_pool19_special_evidence.md`、`analysis/r138_pool19_live_log.txt`（9 行）、图 552–553。**边界**：第 50 抽触发（不晚于 50）、候选/未拥有优先为自建；「每5次招募必得传奇英雄」（600/15/16）与「10次必赠史诗或传奇」未按官方重做（自建 5 抽/10 抽保底）；客户端“剩余次数 50/50”为客户端展示；**Round 139 官方 f39「每5次招募必得传奇英雄」（实机，图 554–555）**：`FIVE_PITY_LEGEND_POOLS=(600,15,16)`；`recruit_hero` 对这三池按池 `pityOrange` 逐抽计数，每满 5 抽强制 `_ensure_card(featured, allowed)` → 5★ 英雄卡（未拥有优先；全部已拥有→信物）；不受本批已出其它英雄影响、抽到重置；其它池旧规则；10 连 featured 保底保留。单测 `test_five_pity_legend_round139`（5 连第 1 抽已出英雄 1 仍第 5 抽传奇、+2 英雄；单抽前 4 无英雄→第 5 传奇/pity 0→第 6 不强制；10 连第 5/10 抽各传奇）。实机：注入池 600 `{total4,since4,pityOrange4}` → 万里江山页（r2083：底部“每次普通招募必赠史诗或传奇 / 每5次普通招募必赠传奇”，提示“再普通招募 2 次必赠史诗或传奇 / 22 次必赠传奇”）→ 11:16:02 单抽 → 日志 `RecruitHero pool=600 x1 … newHeroes=[8] orange=1 pity=0 skillPoint+10 pulls=[[(1008, 1)]]`（第 5 抽强制 5★ 英雄 8）→ 结果页（图 554/r2085）；存档 `extroByPool.600={gainedOrange1,totalRecruitCnt5,sinceOrange0,sincePurple0,pityOrange0}`、英雄 15→16；552 池 600 `gained1/idx5/before0/next25`；11:16:39 重登保持；恢复干净存档 11:17:00。证据 `analysis/r139_five_pity_legend_evidence.md`、`analysis/r139_pool600_live_log.txt`（10 行）、图 554–555。边界：池 pity 逐抽近似（抽到任何英雄重置）、10 连另保留自建 featured 保底、池 19 十连仍给 featured 12；“每次/10次必赠史诗或传奇”未逐抽限制；候选/未拥有优先自建；**Round 140 逐池 f39 规则表 + 池 19「10 次必赠史诗或传奇」实机（图 556–557）**：`server/hero_recruit_rules.json` 逐池收录规则（600/15/16 每5次传奇；19 每10抽史诗/传奇 + 50抽特选 + 上限50 + 720h；600=168h 自建、15/16=120h），服务端 `POOL_RULES` 派生 `FIVE_PITY_LEGEND_POOLS=(15,16,600)`、`TEN_PITY_EPIC_POOLS=(19,)`、`RULE_POOL_IDS=(15,16,19,600)`、`NEWBIE_SPECIAL_MAX_PULLS=50`/`HERO_IDS=(40,48,58,7,23)` 与时长；**修复池 19**：不再走通用 5 抽保底/10 连 featured 12，改为每满 10 抽必得史诗/传奇英雄卡（`_ensure_card`，未拥有优先；已有→featured 信物），第 50 抽特选后置覆盖；`tenEpic/fiveLegend` 入 492 日志。单测 `test_round140_pool_rules_and_thresholds`（规则表断言；19 十连第 1 抽保持技能卡、第 10 抽英雄 12；19 累计 9→五连第 1 抽英雄 12 且第 5 抽不被 5 抽保底；15/16 pity=4→单抽英雄 27/1、pity→0；552 分池）168→169，全池测试按规则表更新。实机：注入池 19 `{total9,since2,pity2}` → 新人特选页（图 556/r2089）→「招募5次」→ 确认 800 → 11:22:41 `492 body=16 38004001100220001804480008135000` → 日志 `RecruitHero pool=19 x5 … spentGold=800 newHeroes=[12] orange=1 pity=0 skillPoint+50 pulls=[[(1012,1)],[(20004,1)],[(20020,1)],[(20057,1)],[(20024,1)]] limitStop=False specialHero=0 tenEpic=[0]` → 结果页 5 张（萨拉丁 5★ 新 + 进裂/连击/谋略训练/怒不可遏，图 557/r2093）、技能点 +50、金币 1000000019→999999219；存档 `extroByPool.19={gained1,total14,since0,sinceP0,pity0,specialGranted false}`、英雄 15→16；552 池 19 抽前 2/23、2/3 gained0 idx9 → 抽后 0/25、0/5 gained1 idx14（池201 保持 2/23、池600 fresh）；11:23:53 重登保持；11:24:22 恢复干净档。证据 `analysis/r140_pool_rules_and_ten_pity_evidence.md`、`r140_pool19_ten_pity_live_log.txt`（10 行）、`r140_552_login_pre_hex.txt`、`r140_552_after_pull_hex.txt`、图 556–557。边界：15/16 仅单测；5/10 抽重置细则自建；池 19 页面仅五连（阈值−1 用五连，第 10 抽落第 1 张）；规则表池不叠加通用 5 抽（600/15/16 保留 10 连 featured）；其它池仍通用自建（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149） |
| D7 | 问鼎/割据/群雄赛季卡包入口与抽卡 | ⚠️（热更/去重/高级招募5连/选池2644→2645/重登保持 实机 ✅；选项卡片美术缺失、自建规则待官方对照 ⚠️） | **Round 66（2644→2645 选池实机打通）**：① **根因（新内存 dump 反汇编 `Menu_HeroesRallyRemake`，base 0x3836c000000，`analysis/dump_proto7.py`）**：`InitUIWithParam`（0x38372953e00）取 `cfg=GetRecruitPoolPackageConfigByPoolPackageId(self.data.data)`（data.data=HeroLotteryMgr 0x3836ededc00 L742-765 写入的 `v.packageId`）；`selectIndex` 由 `cfg.defaultSelectPools` 初始化；`RefreshUI`（0x38372953f80）：候选列表=`cfg.poolInfo` 过滤 `data.netInfo.forbidPoolId`，`m_LabNowNum=tostring(GetTableLength(selectIndex))`、`m_LabNextNum=cfg.totalSelectCnt`、`m_Btn:SetEnable(已选数 >= totalSelectCnt)`（L24：LE A=2 B=1 k=1 → total<=count）。本地 `RecruitPoolPackageConfig` 10201/10202/10203：`poolInfo=[201]/[202]/[203]`、`defaultSelectPools=[201]/[202]/[203]`、`totalSelectCnt=3` → 已选 1<3，确定永远灰显（“必选”标签=defaultSelectPools 中池的样式）。② **配置热更（自建规则）**：同一 1379 `configures` 追加 `RecruitPoolPackageConfig_replace.pbin`（`analysis/build_rppc_hotfix.py`：仅 3 行 `totalSelectCnt` 3→1，其余 11 行逐字节不变）；`server/hotfix/RecruitPoolPackageConfig_replace.pbin`（10722B，XOR encrypt 格式）入库；登录 1379 43272→**49715B**，客户端写入 2 个 overlay 文件（logcat `update finish, file length>>>2`）；热更后弹窗 **“卡池选择 1/1” + “确定”高亮可用**（图 217/r604）。③ **实机 2644→2645（默认配置，无 flag 文件）**：服务器默认启动 → 客户端重启登录 → 未选池状态 `1288` 390B（field1=19、field5=1、field7=3、field8=3）→ 列表 6 条（3 赛季卡 + 3 SelectPackage 带红点，图 214/r606）→ 点「赛季割据」SelectPackage actual≈(225,273) → logcat `Open stack UI, UIName: Menu_HeroesRallyRemake`（图 215/r607：定策王姬、1/1、确定高亮）→ 点确定 actual≈(960,908) → `12:13:31.005 CSHeader type=2644 body=7 08da4f1202ca01`（field1=10202、field2 packed [202]）→ `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `S2C 2645 (25 bytes) note=select-package-pool 202` → 客户端重新拉 `1288` 300B（field7/8 空）→ 弹窗关闭、列表刷新为 3 条赛季卡包「问鼎/割据/群雄卡包」（图 216/r608，割据页底部“普通招募 1 / 每 5 次普通招募必赠传奇”）；存档 `hero_recruit.season={selected:true,packageId:10202,poolId:202,selectPools:[202]}`。④ **默认开启**：`_season_package_select_enabled()` 改为默认 True（env `CFDG_SEASON_PACKAGE_SELECT=0` 可关闭；`server/data/season_package_select.flag` 保留作调试、已删除）。**Round 65（高级招募 5 连实机通过 + 2644 选池弹窗实机打开）**：① **高级招募 5 连实机**：千机绝妙（pool 7）页底部「普通招募 198」/「高级招募 928」（图 211）；点 928 → `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 928帝国币 开始招募？”（图 212）→ 确定 → 服务端 `11:57:18.689 CSHeader type=492 body=28 200110021804500038000807400148002a04100208022a0410020803` → `11:57:18.692 RecruitHero pool=7 x5 free=False spentSilver=928 newHeroes=[7, 9]` → `S2C 493 (108 bytes)`；客户端 `PopupBox_NewHeroN` → `Menu_HeroLotteryVideo` → 跳过全部 → `PopupBox_HeroLotteryShowReward`「招募结果」：新英雄**项楚、花木兰**（5 星、带“新”角标）、获得技能点 50、顶栏 9999071（图 213）。存档核对：`coins['15']` 999999999→999999071（**-928**）、`poolTotal['7']=5`、`poolDaily['7']=5`（newHeroes=[7,9]）。② **2644 选池弹窗实机打开**：此前 env 下看不到 SelectPackage 的真因——存档 `hero_recruit.season={selected:true,packageId:10203,poolId:203}`（Round 53 抽取遗留），`build_package_wait_select/info` 在已选池时返回空 → 1288 仅 301B 无 field7/8。重置 `season={selected:false,packageId:10201,poolId:0,selectPools:[201,202,203]}` 后 `1288` 391B（field1=19、field5=1、field7=3、field8=3）→ 左侧顶部 3 条 SelectPackage（赛季群雄/割据/问鼎，带红点，图 207/208）→ 点「赛季问鼎」→ logcat `Open stack UI, UIName: Menu_HeroesRallyRemake`（图 209：“定策王姬”、必选标签、奖池预览/奖池推荐 tab、“卡池选择 1/3”、“剩余复刻时间 29天23:58:00”、确定灰显）；点确定 actual≈(955,910) 无反应、无 2644 C2S/2645；back 关闭（图 210）。③ 1288 field7/8 开关为 `_season_package_select_enabled()`：env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag` 存在即启用，**Round 65 时默认关**（Round 66 起默认开启；未选池时 3 条赛季卡 + 3 条 SelectPackage 共 6 条）；flag 每次 1287 实时读取、免重启。**Round 64（纯服务端热更，解除“必须手工改设备表”）**：`ActivityConfigureUpdateConfData` 含 `HeroRecruitGeneralPool.pbin→HeroRecruitGeneralPool_replace.pbin`；客户端 `UpdateConfigMgr` 处理 1379 `ActivityConfigureUpdateNtf{configures[{filename,checksum,content,compress}]}` → `FileUncompressAndSave(content, _GetFileFullPath(filename), checksum)` 写 story overlay 目录 `files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004/`。服务端 `player_data`/`game_logic.build_recruit_hotfix_ntf()` 在**登录回复**附带 1379：filename=`HeroRecruitGeneralPool_replace.pbin`、content=`lz4.block(store_size=False)`、checksum=md5(raw)。实测：主配置保持原始 115 行（md5 `a0971fababd3955ab2b8727e3aef0691`，未改）；清空 overlay 后登录 → 服务端 `11:36:41 S2C type=1379 (43272 bytes)` → 客户端写入 overlay 55546B/118 行 → `11:36:5x` 打开招募页正常显示 **万里江山/问鼎卡包/群雄卡包/割据卡包/新人特选/潜龙出渊**（图 205、204）。无热更时页面回落错误池“周年限定·周瑜”（图 203）。**选中态重复修复**：`1288 field5 SeasonCardInfo` 为 singular；旧实现连发 3 次被合并成 1 条（poolIdList=[201,202,203]）+ field1 20 条（含 201-203）→ 4 条赛季条目（群雄重复）。改为 `_on_shelf_season_pool()`：field5 单条承载 on_shelf（默认 201 问鼎；选中其他池则为其已选池），field1 排除 on_shelf 只带其余 2 个赛季池 → 实机左侧恰好 **问鼎/群雄/割据 3 条**（图 199），点选分别显示 398 帝国币、20 技能点/抽、剩余次数/保底（图 200/201/202）。**赛季页 5 连/10 连核对**：反汇编 `Menu_HeroLotteryMain_UGUI`（0x4c9e2eb0d80）：`if showCfg.poolType == HRPT_SeasonCardPackage then m_BtnLotteryRight:SetVisible(false)`，`m_BtnLottery3` 开头即 SetVisible(false) → 赛季卡包页**只有单抽按钮 398**（图 200/201/206），底部“每 10 次普通招募必赠传奇”为累计单抽保底；`快速招募` 勾选只在活动池页出现（图 199/205）。服务端 492 仍支持 recruitType=2/3/5/10（5 连 2000×2=4000 等，单测 `test_season_card_package_entry_and_selection` 覆盖 10 连 featured 保底）。**2644 选池（Round 64 旧状态，已被 Round 65/66 取代）**：Round 64 时 env 下点群雄卡包仍直接进入 398 页面、未出现选池弹窗、无 2644 C2S（图 206）；Round 65 已打开选池弹窗（图 209），Round 66 已实机打通 2644→2645（图 214–217）；2644→2645 由单测覆盖。 | ① 选池成功依赖 `RecruitPoolPackageConfig` 热更 `totalSelectCnt=1`（自建规则：本地配置 10201-10203 poolInfo 仅 1 池却 totalSelectCnt=3）与选池流程默认开启（env=0 可关）；未选池时列表 6 条（3 赛季卡 + 3 SelectPackage）为自建规则；② 高级招募 10 连：客户端脚本级结论=无 10 连入口（`InitBtnUI` 0x3836eeb0d80 开头无条件 `m_BtnLottery3:SetVisible(false)`，全脚本仅 3 处引用且无 `SetVisible(true)`）；可见右侧按钮 `m_BtnLotteryRight`（HRT_Five，千机绝妙页=高级招募 928）5 连实机通过；服务端 492 仍支持 10 连（仅单测）；③ 选池弹窗候选卡片底图/文字美术字段在本地 `RecruitPoolPackageConfig.poolInfo` 缺失（仅「必选」标签+1/1 可见），未伪造，待官方资源对照；③ 删除 overlay 即回到原 115 行（热更仅内存/overlay，不写主配置）；复现命令见 §AH/`analysis/d7_evidence.md`；**Round 136 官方审计**：赛季卡包 201–203 名称/价格（帝国币 398/2000）/featured（f16+1000）/时长 720h（自建，30天）与官方 base 表一致；D7 既有热更/选池 2644→2645/高级招募 5 连/重登保持实机结论不变；赛季卡包时长官方文本未给（自建 ⚠️）；D7 仍 ⚠️ |
| D8 | 奖池预览：D8a 弹窗打开+无报错 ✅ / D8b 列表渲染 ✅ / **D8c 各池预览内容/概率/已有数量与官方同池一致 ⚠️** | **⚠️（功能✅ / 内容准确性：自建映射✅ 官方对照⚠️；R133：extroInfo 保底计数按官方 552 对齐（数据/协议层），R135：旧档 extro 归一 `extro_since` + 验收式实机（注入 since=2 → 登录 552 2/23 → 单抽后 3/22）；抽卡保底/概率规则仍自建）** | **D8a（Round 57 `32d3230`）**：`MilestoneNtf(682)` → `mgr.playerBaseInfo.milestoneInfo` 修复，实机弹窗无报错（图 168/169）。**D8b（Round 59 `7950265`）**：1337 `packageId` 改为 RewardConfData 奖励包 ID，列表真实渲染（图 173–176）。**D8c（Round 62 进展，仍 ⚠️）**：缺组池改用 `_missing_group_reward_ids` 专属映射：featured 英雄 + `AdvancedHeroRecruitPool` 10 英雄 + 分档技能（600/201 全档 57、202 51、203 45）；`_draw_pool_specific` 从同一列表按配置权重抽取（10% featured；英雄→卡/信物；技能→2000n 道具），5/10 连保底亦落在预览内；实机 600=芈月首位、203=亚瑟王、201=大流士一世、202=李舜臣（图 185–192），1337 分别 565/565/517/469B；`显示已有数量` 生效（图 186、r515）；单测 `RecruitPreviewTests`、`RecruitPoolPreviewContentTests`。**仍缺**：官方同池分组/1337 抓包逐项对照不可得（自建映射已在代码/文档明确标注）；「概率详情」点击无弹窗——客户端 handler 读 `GetHeroRecruitGeneralPoolById(lotteryId).probabilityDesc`，story-1004/65535 的 201-203/600 行无该字段（仅 600 f39 有保底规则文本，仍未显示） | **D8c 剩余**：补概率详情数据源（确认 `probabilityDesc` 映射/行字段或官方概率表）并实机弹出内容；若能取得官方 1337 则替换自建映射逐项对照。未达前 D8 仍不得写完整闭环。**Round 105**：确认 `probabilityDesc` = `ResHero.pb` 的 `HeroRecruitGeneralPool` field **21**（optional string）；`analysis/patch_s1004_probdesc.py` 给热更表 119 行补 f21 自建规则文案（设备 overlay 89082B 已更新、内存可见 119 份），实机仍无弹窗 → **Round 106 定位真正路径**：`OnClickProBtn` = cell 子 proto[15] 0x…b6580（L464-469）→ `UIUtil.OpenDropRatePage()`；`UIUtil_Other` 0x254628e6480 L141-155：`SysUtil.IsGlobal()` 真→toast「此处暂不开放…」/ 假→`MiscConf(1).platformJumpConf.urlDropRatePage`（MiscConf.pbin 行1 field36 = 官方 `https://dg.qq.com/webplat/.../900062.shtml`）→`OpenWebUrl(url)`。实机点击立即截屏无 toast、无浏览器 Intent、无报错/无 C2S → 模拟器无浏览器/外网，外链静默失败。**D8c 定性为官方外链环境边界（非游戏内弹窗、非缺 probabilityDesc）**；R105 的 f21 数据对当前按钮无效但无害（保留）。D8 仍 功能✅/官方概率⚠️（证据 `analysis/d8c_probability_evidence.md` §7；图 354）；**Round 133 保底计数官方对照（数据/协议层，图 545）**：官方 552 `analysis/official_rootattr_big/552_004.json` 的 `heroRecruit.extroInfo` 共 320 条（每池一条）；观测：池 600/15/16/19/202 默认 `beforeOrange=0,nextOrange=25,beforePurple=0,nextPurple=5`；池 2（idx 418, gainedOrange 28）`beforeOrange=1,nextOrange=24`；池 4 英雄祈愿（idx 50）`beforeOrange=0,nextOrange=50,beforePurple=2,nextPurple=3`；池 202 抽到英雄后 `before=0,next=25`；另含 `rareGroup{rareId,beforeSuper,intoCount,sycleCount,triggerCnt,lastReward}`、`newOrangeIdSet` 等。语义：before*=已累计未出橙/紫抽数，next*=距下次必得还差（before+next=阈值：橙默认 25、池 4 为 50、紫 5）。客户端 `Menu_HeroLotteryMain_UGUI` L2369 区块仅 `showTips==ShowNext/ZY` 时把 nextPurple/nextOrange 显示为“再抽 N 次必得”（m_LabHintNum1/2）；可见池 600/500（R141 前 700） 为规则文本模式（f39“每5次招募必得传奇英雄”），不显示该提示 → 本轮无 UI 文案变化。服务端：`hero_recruit._pity_cycle`（橙 25/池 4=50、紫 5）；`recruit_hero` extro 改为 before=since%P、next=P-before；`_recruit_extro_info`/`_hero_recruit_attr` 默认值 0/25/5，当前池按 since 重算（旧档 10 进制遗留重登归一）；1288 explicitInfo 默认 25/5。实机（10:51:47 池 600 单抽 20056 未出英雄）：抽前 552 池 600 `beforeO 0/nextO 25/beforeP 0/nextP 5`、池 4 `nextO 50`、池 201 旧值 `9/8`；抽后 552 池 600 `beforeO 3/nextO 22、beforeP 3/nextP 2`，池 4 `nextO 50`，池 201 归一 `0/25、0/5`；日志 `pulls=[[(20056,1)]] newHeroes=[] orange=0`。证据 `analysis/r133_pity_official_evidence.md`、`analysis/r133_official_extroinfo.json`、`analysis/r133_official_pool_rules.txt`、`analysis/r133_pity_live_log.txt`、图 545。**未做/⚠️**：抽卡保底规则仍自建（5 抽必得英雄/10 抽 featured/池 600 可出技能卡；官方“每5次必得传奇英雄”“每次必赠史诗或传奇”“池 19 50 抽内必赠 5 选 1”未实现）；rareGroup/newOrangeIdSet/wishControl 未下发；D8c 概率详情仍外链环境边界；**Round 135 证据矛盾核查 + 旧档归一（图 547–548）**：R133 记录“抽前 552 池 600 0/25”实为**非当前池默认值**——备份存档 `_save_before_r133_pity.json` extro 为 `{poolId:201, sinceOrange:2, sincePurple:2, beforeOrange:9, nextOrange:8(旧10进制)}`、`pityOrange=2`；R133 首版代码对当前池 201 直接发旧字段 9/8（未按 since 派生→当时缺陷，已由 R133 后补丁修复），池 600 发默认 0/25；单抽池 600 读共享 since=2→3（抽后 3/22）；日志 `pity=3` 是 `pityOrange` 2+1=3（与 since 2+1 数值同、含义异）→ 三数据点相容（B 类）。R135 补 `player_data.extro_since(e,kind)`（旧档无 since* 时由旧 next*/before* 反推 `(10-next)%10`），`_hero_recruit_attr` 当前池与 `recruit_hero` 计数均改用；单测 `test_extro_old_save_normalization_round135`（情况 A since=2+旧字段残留→2/23；情况 B 旧档无 since→反推 2/23；单抽→3/22、3/2；552/存档一致）。**验收式实机**：注入 `extro={poolId:600,sinceOrange:2,sincePurple:2,旧 before/next=9/8 保留},pityOrange=2,totalRecruitCnt=42` → 10:57:59 登录 552（8961B；body hex `analysis/r135_552_login_pre_hex.txt` 8947B）池 600 `beforeO 2/nextO 23、beforeP 2/nextP 3`、非当前池 201 `0/25`、池 4 `0/50`（图 547/r2064）→ 10:58:15 单抽 `body=17 38004001100120001804480008d8045000`，日志 `pulls=[[(20052,1)]] newHeroes=[] orange=0 pity=3` → 抽后 552（`analysis/r135_552_after_pull_hex.txt`）池 600 `3/22、3/2`、池 201 `0/25`，存档 sinceOrange=3/sincePurple=3/pityOrange=3（图 548/r2065）→ 恢复干净存档 10:58:44 重连。证据 `analysis/r135_extro_derivation_evidence.md`、`analysis/r135_extro_live_log.txt`、`analysis/r135_552_login_pre_hex.txt`、`analysis/r135_552_after_pull_hex.txt`、图 547–548；R133 证据 §5/README §104/update-record §129 已同步更正。边界：计数为共享单条 extro（非每池独立）、旧档反推以旧 10 进制公式为前提、抽卡保底/概率仍自建；**Round 137 分池持久化（图 550–551）**：修复“跨池共享 extro/pity”缺陷——权威状态 `hero_recruit.extroByPool={poolId:{gainedOrange,totalRecruitCnt,sinceOrange,sincePurple,pityOrange}}`（`hero_recruit.get_extro_states`：旧档无 extroByPool 时把旧单一 extro 归到其 poolId 池，since* 缺失由旧 10 进制 before/next 反推，pityOrange/池累计取旧全局值，其它池 fresh）；`recruit_hero` 只更新本次池（pity_before/after 按池、池累计独立、镜像 `extro`/`pityOrange` 仅兼容保留）；552 每池一条由对应池 state 派生（gainedOrange、recruitIndex=该池累计）；1288 explicit 取最近池（隐藏归一 600）state。实机：备份 `_save_before_r137_perpool.json`，注入 `extroByPool={"600":{since2,sinceP2,pity2,total42},"15":{fresh}}` → 11:05:01 登录 552（`r137_552_login_pre_hex.txt`）A 600 `2/23、2/3`、B 15 `0/25、0/5`、201 `0/25` → 11:05:20 A 池单抽 `492 body=17 38004001100120001804480008d8045000`（20058，未出英雄）日志 `orange=0 pity=3 pulls=[[(20058,1)]]` → 抽后 552（`r137_552_after_pull_hex.txt`）A `3/22、3/2`、B 仍 `0/25、0/5`、201 `0/25`；存档 `extroByPool.600={gained0,total43,since3,sinceP3,pity3}`、`15` 不变（图 550/r2071）→ 11:05:49 重登保持（图 551/r2072）→ 恢复干净存档 11:06:10 重连。单测 `test_extro_per_pool_independence_round137`（A 抽仅 A+1/B 仍 0/25、B 抽仅 B、隐藏池 2 独立、1288 同池、持久化、旧档迁移 A/B）；165→166 项 OK；更新旧用例（extro 断言改池 2 累计+池 600 fresh；三处 run() 同时清各池 pityOrange）。证据 `analysis/r137_perpool_extro_evidence.md`、`analysis/r137_perpool_live_log.txt`、`analysis/r137_552_login_pre_hex.txt`、`analysis/r137_552_after_pull_hex.txt`、图 550–551。边界：gainedOrange/recruitIndex 的每池语义为自建解释；552 仅下发 POOL_GROUP 25 池（官方 320 条）；抽卡保底/概率仍自建（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149） |
| D9 | 招募豪礼 / 英雄图鉴（Menu_HeroCollect） | 功能实机 ✅ / 官方对照 ⚠️ | **Round 103 实机**：根因 `GetHeroCollectNetInfo(id)` 读 `userAttr.heroInfo.atlasTask[id]`，补 `proto_HeroInfo.atlasTask(21)`（17 行：传说 1–10 / 史诗 13–19）后页面无报错；「进度豪礼」渲染 17 行（顶部 23/10、3/19；行阈值 1..5… / 1,2,3,5,8…；完成行高亮+红点）；点完成行发 **1466 `GrantAtlasReward_C2S{1:id}`** → 1467 items + 552 → 「恭喜获得」弹窗（id1 帝国金币×1、id13 霸主金币×2；自建奖励）→ 绿勾已领取；重登保持（图 336–343）。「赛季特权」页签可开（0级 0/20 等官方配置骨架）。**官方对照 ⚠️**：官方 AtlasRewardData 为 AOEPBIN 不可读 → 档位阈值/奖励内容自建，列表图标（官方 rewardId 胡须头像金币）与自建发放道具不一致；VIP 招募进度/权益未接 | 官方 AtlasRewardData 解密后可校正阈值/rewardId（同时惠及 D18 官方英杰池）；赛季特权 VIP 权益另项；**Round 141 AOEPBIN 阻塞复核（D9/D18b）**：`AtlasRewardData.pbin`(600B, md5 a261e725…) 与 `CollectorHeroConfData.pbin`(25215B, md5 803f3ab6…) 在 APK 与设备缓存完全一致（AOEPBIN/AES-256-GCM，64B 头：magic/ver/alg/keyId/plain len 520·25135/stored len 536·25151/salt 16B）；密钥需官方登录服务器凭证经 `PbinKeyProvider.InstallServerToken`+`PbinKeyDerivation`（HKDF info `AOE-PBIN-SERVER-ROOT-v1`/`AOE-PBIN-AESGCM-v1`、23 int32 key material）派生，沙盒/APK/配置/PlayerPrefs 无该凭证；Frida 扫描客户端 rw- 内存 12,869MB/5,063 区间：解密表头 0 命中（仅 IL2CPP 类型名与 AOEPBIN 密文）；导出 1GB Lua 堆（mem23）无 `showCfg` 明文行表；`Menu_HeroCollect` 显示数字全部来自服务端 `atlasTask.cur/num`，官方 `num`/`rewardId` 不在 UI 呈现；`CollectorHeroConfData` 字段为殿堂/激活配置（id/portraitFrame/numProps/itemId/itemNum/cardId/skillPoints/videoPath/isCollect 等），不含英杰池规则。→ D9 官方阈值/奖励仍 ⚠️（R141 时自建 30137×1/30136×2 保持；**R143 已按图标旁证对齐 23002 通用传说信物×1 / 23001 通用史诗信物×2**；本次误触 id=3 领取已恢复干净档）；D18b 官方池已由 story-65535 表取到（R141，见 D18b 行）。证据 `analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md`、`r141_frida_scan.py`、`r141_memscan*.out`、`r141_maps.txt`。；**Round 143 D9 奖励图标旁证对齐（实机，图 563–567）**：官方图鉴豪礼行图标（金/紫“胡须头像币”×1/×2，r2097/r2124）与 ItemConfData `23002 通用传说信物`(q5,金)/`23001 通用史诗信物`(q4,紫) 背包图标一致（r2121/r2122）；原自建 30137 帝国金币/30136 霸主金币 图标（金卷纹/另一紫币）不匹配。`ATLAS_TASK_REWARDS` 改 `{1..10:[(23002,1)]},{13..19:[(23001,2)]}`；单测 `test_hero_atlas_task_1466_grants_reward` 更新（id1→23002×1；新增 id13→23001×2；171 项 OK）。实机：进度豪礼页（图563/r2124）→ 12:02:54 领取 id=3 → 日志 `GrantAtlasReward id=3 granted=[{'id': 23002, 'n': 1}]` → 弹窗金胡须头像币×1（图564/r2125，与行图标一致）→ 12:03:09 领取 id=14 → `GrantAtlasReward id=14 granted=[{'id': 23001, 'n': 2}]` → 弹窗紫胡须头像币×2（图565/r2126）→ 存档 hasReward id1/2/3/13/14=true、items 23001 2→4、23002 1→2、旧 30136=30137=2 未动 → 12:03:38 重登保持（552 8981B，atlasTask id3/id14 hasReward=1，17 行）→ 12:04:08 恢复干净档（15 英雄/无 23001/23002/30136=30137=2/claimed 仅 1,2,13/金币 1000000019）。边界：奖励道具为**图标旁证**（非 AtlasRewardData 直读；官方 rewardId 数值仍未知）；档位阈值 num 仍自建 → D9 官方对照仍 ⚠️。 |
| D10 | 招聘扩展：连续招募滑块/自动分解/自动进阶/心愿/奖池推荐/复刻日历 | ⚠️（自动分解 R107 实机 ✅；**自动进阶 R131 实机 ✅（三星/四星）**；复刻日历可开；**心愿（R144 实机 ✅；**R146**：保底强制/539 三槽/330 intoLimit=2 重开实机 ✅、赛季跨赛季规则实现+实机、7003 道具→使用转帝国币核对；概率曲线仍自建、官方对照 ⚠️）：26 个官方心愿池（319–549）+ WishRecruitControlConfig + WishSelectPoolConfig 已接入；2199 选心愿 / 2205 领档位奖励（rewardIndex=recruitCnt 阈值）/ 552 wishControl+wishPoolRewardIdSet / 1288 26 池 / 493 wishSlotInfo；376 起航特选实机：选荆轲+张良、160 抽提前完成两心愿、领 50/100/160 档（7003×100/×100/×200，150→550）、重登保持；概率提升曲线/赛季跨赛季清空/intoCount 等自建（见 §CS Round 144）**；**R134 连续招募：continueRecruitNum 货币不足自动停止 协议+单测（实机入口未在可见池显示，未实机）**；连续招募滑块/奖池推荐未做；**R167 复刻池抽卡实机 ✅**：复刻池 512「决胜千里」在招募页限时列表可直接抽取（492 pool=512→493+552：扣 198 帝国币、技能点+10、poolTotal['512']=1、totalRecruitCnt 42→43、保底 10→9 重登保持；200 测试）；**R168 其余 5 个复刻池实机 ✅**：411 争锋集结1/412 四海月明/413 机算无遗/511 争锋集结2/513 照夜明玉 补入 1288 展示并逐一抽卡（492→493+552；各扣 198 帝国币、技能点+10、poolTotal 各=1；重登保持；203 测试）；**R169 连续招募：诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）**：入口=精锐招募（pool 1, HRPT_Base，默认隐藏）；诊断 env 下 10/51/687 三档 492（recruitType=4, continueRecruitNum=N）→ `RecruitHero pool=1 xN spentRes=铜币500×N` → 493（补 field6 realRecruitNumInContinue）→ 汇总页 完成N次/招募消耗/奖励总览（687 抽显示 4★李道玄）；207 测试；**R171 复刻池 5 连实机 ✅（6 池）**：411/412/413/511/512/513「高级招募 928 帝国币」→ 492 `recruitType=2 (HRT_Five)` → 各 5 抽（各扣 928、技能点+50、各出新英雄 36/37/38/41/42/44、poolTotal 各=5、total 42→72、重登保持；10 连该版本客户端无入口 ⚠️；212 测试）） | **Round 131 自动进阶（实机，图 505–510）**：入口=招募页右上「自动分解」下拉内「自动进阶 三星/四星」（HoverInfo 原文：1. 同时勾选自动进阶与自动分解时优先判断自动进阶，后判断自动分解；2. 升阶需两个信物时消耗背包中可用的一个信物；3. 自动进阶对连续招募不生效）。协议：`492` field9 `isBlueAutoStageUp`/field10 `isPurpleAutoStageUp`（实机 body `...4801...5001`）→ 服务端 `apply_auto_stage_up` 在自动分解前，按技能卡 20000+(skillId%100000)/信物 22000+(skillId%100000) 识别已学习且 阶<5 的 Q3/Q4 技能，`need=SKILL_STAGE_SACRED_COST`（2/3 阶升需 1、4/5 阶升需 2）：抽到卡/信物按 1 个信物等价计入，不足（仅 need=2）从背包信物补 1 个；成功→技能 stage+1、记录 `skill_cost_sacred`（与 1026 同口径）、被消耗卡/信物不分解不入包，并回 `493` field12 `levelUpStageInfo{1:skillId,2:heroId,3:stageLevel,4:rewardId,5:stageCurLevel,6:index}`（heroId=首位装配英雄、rewardId=0 为服务端映射）。实机：①单抽 20053 锐锋（3★）→ `autoStageUp=[{skillId:200053,from:1,to:2,need:1,usedFromPull:1,usedFromBag:0}]`，结果页卡片显示 **已进阶 1阶▶2阶**（图 508/r1973）；②预置该技能 3 阶+背包 22053×1 后抽 20053 → `from:3,to:4,need:2,usedFromPull:1,usedFromBag:1`，结果页 **已进阶 3阶▶4阶**（图 509/r1978）；存档 200053 stage=4、背包 22053 0、cost_sacred {'22053':3}；③同时开启「自动分解3星」：抽 20049（3★，3阶+背包22049×1）→ 进阶优先 `from:3,to:4`、`autoDecompose=[] autoCost={} decomposeNum=0`；再抽 20049（4 阶、背包信物已耗尽，需 2 不满足）→ 转自动分解 `autoDecompose=[20049] autoCost={2:50} decomposeNum=1 autoSkillPoint+20`（图 510/r1979）；④连续招募（recruitType 4/6 或 continueRecruitNum>1）跳过自动进阶：单测覆盖。**R107 自动分解**：下拉二星/三星铜币 x50/帝国币 x5、502/503 设置、结果页分解消耗/获得技能点/已分解（图 355–362）。**R119 心愿**：wishCfg 配置缺失→不伪造；复刻日历可开（r173_a）。详见 `analysis/r131_d10_auto_stage_up_evidence.md`、`analysis/e4b_auto_decompose_evidence.md` ｜ **R146 心愿剩余（实机）**：保底强制（539 50/50、373 25/25、330 60/60）、539 三槽 22 抽三心愿完成、7003 道具→178 使用转帝国币、373 跨赛季清空/everObtained 拒绝/再选屋大维、330 intoLimit=2 两轮保底+reopen；详见 §CS Round 146。；**Round 167（D10 复刻池抽卡实机）**：R155“复刻日历无选池/复刻抽卡入口”精确化为仅指**复刻日历弹窗**（PopupBox_ReplicaCalendar 内仍仅预览/推荐、点卡片无反应）；**复刻池作为限时池列在招募页左侧列表**：选中「决胜千里」（=复刻池 512）→普通招募（198 帝国币）→确认→实抓 `CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`={1:poolId=512,2:recruitType=1,3:poolType=4,7:0,8:payMode=1,9:0,10:0}→`RecruitHero pool=512 x1 spentSilver=198`→493(43B)+552→3★技能「锐锋」/技能点+10；存档 coins15 1000013746→1000013548（-198）、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连后仍「决胜千里」、保底 10→9（r2569）；单测 `Round167ReplicaPoolRecruitTests` +1（199→200 OK）。未完成：仅实机 512，511/513/411/412/413 未逐一；概率/保底仍自建 ⚠️；详见 §CS Round 167；**Round 168（D10 复刻池其余 5 个实机）**：`hero_recruit.py` 把 411/412/413/511/513 补入 `TIME_LIMIT_POOLS`、`POOL_GROUP`（官方 f50）、`POOL_NAMES`、`POOL_COST_CFG`（198/928 帝国币）、`MISSING_GROUP_POOL_IDS` → 1288 field1 46→51 条（984→1053 字节）、552 extroInfo/recruitLimit 51→56 池；实机列表可见 6 个复刻池，逐一普通招募：411→4★「战争祝福」（`492 seq=39 body=…9b032000`）、513→2★「攻城训练」（seq=55）、413→2★「防守训练」（seq=65）、511→2★「攻城训练」（seq=111）、412→3★「攻城战术」（seq=127），均 `RecruitHero pool=<pid> x1 spentSilver=198`→493(42B)+552；存档 coins15 1000013746→1000012558（含 1 次误触军神英姿池 8：`pool=8 newHeroes=[8]`）、sp 1350→1410、items 22→26（5 张复刻技能卡）、poolTotal +411/412/413/511/513 各 1（+8:1）、total 42→48；重启重连恢复结果页+四海月明保底 10→9（r2599/r2600）；单测 `Round168ReplicaPoolsDisplayTests` +3（200→203 OK）。未完成：复刻池抽取沿用自建缺组规则（概率/保底自建 ⚠️ D8）；复刻日历弹窗内仍无入口；每池仅单抽 1 次；详见 §CS Round 168；**Round 169（D10 连续招募实机）**：入口=**精锐招募（pool 1，HRPT_Base）** 看板第三按钮（r2618；pool 2/限时复刻池无，r2604/r2574）→ `PopupBox_HeroLotteryContinuous`（滑块 maxNum=铜币÷500，默认拉满 748/687）；诊断 env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 临时展示 1/2，默认仍隐藏；`hero_recruit.py`：493 增 field6 realRecruitNumInContinue（修复 `PopupBox_HeroLotteryNew.RefreshUI`→`HeroLotteryUtil.lua:758` nil 报错：修复前汇总页 完成0次/360,000,000（r2623））、`MAX_RECRUIT_COUNT` 30→9999；实机 10 抽（`492 seq=59 body=4800180138005000400110040801300a2000`，铜币−5000，493 192B，新英雄 83）、51 抽（`seq=31 …0130332000`，−25500，493 887B，heroes→21）、687 抽（`seq=62 …0130af052000`，−343500，493 11692B，poolTotal['1']→748、total→790、heroes→34、items→70）；汇总页修复后：完成51次/25500（r2628）、完成687次/343500/获得4星结果 李道玄 x1（r2636）；重连后 HUD 34.3万、弹窗默认 687/343,500、保底文案保持（r2629/r2632/r2635）；单测 `Round169ContinuousRecruitTests` +4（203→207 OK）。口径（监督验收 R169 修正）：**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）**；默认 51 池下精锐招募隐藏 → 连续招募常态入口不可达（诊断 env 临时展示 1/2 验证；常驻入口待用户决策）；自动停止仅入口余额判定+单测（未实机触发；官方“过程中因自动分解额外铜币耗尽提前停止”未对齐，自建一次性预扣招募费⚠️）；奖励总览只汇总绿/蓝/紫（样本仅 4★行）；autoCost>0 汇总未实机；详见 §CS Round 169；**Round 171（D10 复刻池 5 连实机，6 池；默认 51 池展示）**：6 复刻池逐一选中→「高级招募 928 帝国币」→ 确认「是否消耗 928帝国币 开始招募?」→ 492 `recruitType=2 (HRT_Five)` → 服务端 x5 发奖 → 493+552 → 5 卡结果页/新英雄展示：513 照夜明玉（`492 seq=198 body=17 4800180438005000400110020881042000`→`pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50`）、413 机算无遗（`seq=214 …089d032000`→newHeroes=[38]）、411 争锋集结1（`seq=240 …089b032000`→[36]）、511 争锋集结2（`seq=254 …08ff032000`→[41]）、412 四海月明（`seq=282 …089c032000`→[37]；结果 5 卡：战争祝福/正义裁决/铁壁/吕布/攻城训练，r2683）、512 决胜千里（`seq=311 …0880042000`→[44] 左慈，r2686）；存档 coins15 1000013746→1000008178（−5568=6×928）、skill_points 1350→1650（+300）、heroes 15→21、items 22→39（16 技能卡+信物 19007）、poolTotal 六池各=5、total 42→72；重启重连后 HUD 1000008178、poolTotal/total/sp 保持（r2686/r2687）；单测 `Round171ReplicaPoolsFivePullTests` +2（210→212 OK）。未完成 ⚠️：10 连客户端无入口（仅 HRT_Single/Five/Continue，无 HRT_Ten；HeroMainRecruit_TenMore=「高级招募」；看板仅普通/高级/快速）→ 仅实机 5 连；详见 §CS Round 171 | 连续招募滑块/`continueRecruitNum`“铜币不足自动停止招募”未做（自动进阶已按规则 3 对连续招募跳过）；心愿/奖池推荐未做；自动进阶的官方抽卡对照未做（本服按“抽到 200xx 卡/220xx 信物等价 1 信物”实现；官方未学习技能时卡是否自动解锁/先转信物未抓包，自建 ⚠️）；`levelUpStageInfo.rewardId` 官方语义未知（本服填 0）；连续招募 UI 入口本轮未定位（仅单测）；**Round 134 连续招募协议（仅协议+单测，未实机）**：入口线索 `Menu_HeroLotteryMain_UGUI` L2646 `CheckLotteryCnt(HRT_Continue)` → `ShowStackUI('PopupBox_HeroLotteryContinuous', lotteryId)`；`HeroLotteryUtil` L825 用 `HRT_Continue/HRPT_Advanced/coinCost3/HeroLotteryPayMode.Three`；可见池 600/500（R141 前 700） 仅「普通招募+快速招募」（图 546/r2059、r2058），无连续招募按钮，弹窗脚本未加载。服务端：新增 `_affordable_count`（按 `pool_cost` 5连价+单抽价找可全额支付次数）；`recruit_type in (4,6) or continueNum>1` → `count=min(30,continueNum)`；余额不足时 `continue_stopped=True` 只抽可支付次数，一次都抽不起回 493 error（`ITEM_NOT_ENOUGH`/`RESOURCE_NOT_ENOUGH`/`COIN_NOT_ENOUGH`）不抽不扣；info/log 增 `continueReq/continueAct/continueStop`。单测 `test_continue_recruit_auto_stop_round134`：池1 铜币1200 请求10→2抽（扣1000→200）；铜币300→RESOURCE_NOT_ENOUGH；池2 帝国币1000/type6/请求6→5抽（扣928→72）；0→COIN_NOT_ENOUGH；池600 券2→2抽；券0→ITEM_NOT_ENOUGH；存档保持。**边界**：连续招募按钮仅 HRPT_Advanced 池（隐藏）显示 → 未实机触发；弹窗字段/停止提示/剩余次数未抓包（本服以 493.pulls 条数=实际次数，无专门停止字段）；MAX_RECRUIT_COUNT=30、5连+单抽价（官方 coinCost3/三档价未对照）自建；普通单抽/五连余额不足仍 `min(cost,bal)` 未改。证据 `analysis/r134_continue_recruit_evidence.md`、图 546；**Round 142 心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）复核（纠错，未实现）**：官方 story-1004 存在 `WishRecruitControlConfig_replace.pbin`（26行；65535版81行）且 1004 `HeroRecruitGeneralPool_replace` 有 26 个心愿池行（id 319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549；319 心愿招募 type=4 帝国币198/928 f11=500 f15=96 f36=200；322 周年心愿/326 开拓心愿/368 起航心愿/549 新服心愿 f11=250 f36=250；f39 心愿招募卡池规则；Wish 行含 `3:{...}`、`4:[{1:48,2:2300222},{1:88,2:2300223},{1:148,2:2300224}]` 等档位/奖励包）；此前 R119“无心愿配置表”不完整（只搜 dev_cfg/device_pbin）。当时本服 `POOL_GROUP` 未含 319..549、未消费 WishRecruitControlConfig/2199/2205 → 当时心愿 ❌/未实现（R144 已接入，见下）；性质更正为“官方配置与池行存在（story-1004）、当时本服尚未接入 26 个心愿池与选心愿/2205 流程（R144 已接入）”；后续纳入心愿池行+解析 Wish 表+2199/2205+实机（证据 `analysis/r142_yingjie_daily_limit_and_wish_recheck_evidence.md` §2；R144 已接入见本行 R144 段与 §CS Round 144）。 **R144 心愿接入（实机，图 568–583；`analysis/r144_wish_integration_evidence.md`）**：① 26 个官方心愿池 319..549（story-1004 HeroRecruitGeneralPool；非自建行）加入 POOL_GROUP(25→51)/POOL_NAMES/POOL_COST_CFG/DISPLAY_POOL_IDS(20→46 条 field1)；WishRecruitControlConfig 26 行 + WishSelectPoolConfig 27 行（26 个被引用/80 候选）+ RewardConfData_15/17 奖励包由 `analysis/r144_build_wish_config.py` 生成 `server/wish_recruit.json`（160,430B）。② `server/wish_recruit.py`：2199 ChooseRecruitWish（池/槽/候选校验；未完成可切换并保留积分；完成/达 intoLimit 拒绝；330 intoLimit=2 可重开）、2205 GetWishRecruitActiveReward（**rewardIndex=档位 recruitCnt 阈值**，兼容 1-based；未达/重复/非法拒绝；官方奖励包入包；activeRewarded 追加）；552 extroInfo.wishControl(12)（wishId=1、slots 按 slotId 全量升序、guaranteed=官方 guaranteedCount、beforeGua=积分、intoCount、isFinishWish、finishWishReward、activeRewarded=已领阈值集合）+ wishPoolRewardIdSet(43)=finishWishReward 汇总；1288 26 池；493 field14 wishSlotInfo（本批命中/完成位；PopupBox 显示「心愿英雄/已实现」）。③ 抽卡：官方候选并集（等概率自建）；每抽+1 积分/五连 5 分；达 guaranteed 后下一抽必得；提前抽到同样完成；完成后停分；心愿池跳过通用 5 抽/10 连保底。④ 实机（`r144_wish_live_log.txt` 127 行；图 568–583）：26 池页签（退出重进刷新后）→ 376 起航特选 2 槽（0/90、0/180；档位 50/100/160；今日上限 250）→ 选愿页官方 6 候选（荆轲/SP关羽/吕布/黄忠/张飞/张良）→ `2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a` → 选荆轲+张良 → 抽 160 次（第 1 个五连 pull1 荆轲提前完成 `wishFinished=[1]`、第 2 个五连 pull4 张良提前完成 `wishFinished=[2]`；新英雄 88/37/81/70/53/59，技能点 1350→2950）→ 弹窗「心愿英雄/已实现/张良心愿 5/180」→ `2205 08f8021032`(50)→2300311 7003×100、`08f8021064`(100)→2300312 7003×100、`08f80210a001`(160)→2300313 7003×200；`items[7003]` 150→550；档位 50/100/160 依次绿勾 → 重登（552 12,916B）160/160/三档绿勾/两心愿 1/1 保持 → 恢复干净档（552 11,078B；15 英雄/sp 1350/7003=150/无 99103/无 wishState；面板 0/90、0/180、0/160）。⑤ 单测 171→175：`WishRecruitRound144Tests` 4 项（配置/2199/抽卡+保底+提前完成+493 field14/2205+重登+7003 包）。⑥ 边界（官方对照 ⚠️）：概率提升曲线未找到（候选等概率自建）；intoCount/isFinishWish/addTimeSec/finishWishReward 语义/时机自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制路径、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376（其余 25 池配置+单测）；resWishVersion 未发、rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读（按官方 552 样本语义）；7003 是道具入包（未自动转货币）；客户端 Popup 仅处理槽 1/2。（R146 更新：保底强制/330/539 已实机；跨赛季规则已实现并实机；7003 已核对为道具→178 使用转帝国币；概率曲线仍自建；2500285 228 档、高级招募心愿池、resWishVersion 仍未实机/未发；见 §CS Round 146）R146 证据：`analysis/r146_wish_remaining_evidence.md`、`r146_wish_remaining_live_log.txt`、图 598–628。（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149） |
| D11a | 英雄经验自动升级（打野/战斗经验→等级/属性/领兵刷新） | ✅ | **Round 69 实机**：连续两次计时打野（+600 exp/次；`tick: march arrived ... exp=600`）→ 英雄面板对照：**曹操/孙武 25→27 级、腓力四世 20→22 级**；曹操 领兵 10000→10800、武力 185→195、守备 203.5→214.5、谋略 166.5→175.5、摧城 92.5→97.5（图 226/227，r624→r635）；存档 `heroes 14:(27,0) 18:(27,0) 16:(22,0)`；经验满自动升级（面板无手动升级按钮）；`AddHeroExp 2897` 仅作为服务端经验入口在单测覆盖 | 自动升级无升级弹窗/特效（等级直接刷新）；`D11b` 材料升级未实机；**Round 129（D11）实机**：经验曲线改用 story-1004 合并 `HeroLvConfigData`（累计总经验，Lv1–50；Lv15=64,400/Lv20=137,400/Lv30=1,047,400/Lv50=28,697,400；上限 50）；实机 曹操 30级经验条 **0/220000**（图 488/r1890）、艳后 10级 **0/6000**（图 489/r1891；逐字对齐 `HeroDataCtrl.GetHeroLevel` 的 expNeed 迭代：Lv31−Lv30=220,000、Lv11−Lv10=6,000）；旧档迁移+重连保持（图 490/r1893）；**R69 旧实机 20→22/0/300 属旧 flat 300 曲线，已由 R129 取代**；新曲线下打野 +300 在 Lv20/30 只累计不升级（单测） |
| D11b | 材料/经验道具手动升级：`HeroLevelUp 248/6007`（→249/6008）、`AddHeroExp 2897` | ⚠️ | **仅单测/后台实现**：`game_logic` 248/6007→249/6008、2897→2898 已实现并有单测；`player_data.hero_level_up`/`add_hero_exp` 已实现；本地 `ItemConfData` 无经验道具；英雄面板（图 226/227）未见手动“升级”按钮/材料升级入口 → **无客户端入口实机证据** | 需找到官方材料/经验道具来源与手动升级入口（或确认此版本无手动入口仅自动升级）后实机验收；不得以单测冒充实机；**R126**：HeroLvConfigData 合并表（expId1/2×Lv1–50；expNeed 累计 Lv2=300/Lv30=1,047,400/Lv50=28,697,400）已固化 `server/hero_lv.json`；服务端英雄升级仍自建 flat 300/级、上限 30（官方对照 ⚠️，未消费该表）；**Round 129**：服务端已消费合并 HeroLv 曲线（累计经验/上限 50/迁移），但手动入口仍无——`ItemConfData` 名称/描述含「经验」的道具 **0 个**、设备 pbin 无 HeroExp 类表；英雄面板点经验条（1650,350/1850,350）无 UIName/无请求；`248/6007`、`2897/2898` 保持后台+单测（材料每单位 300 exp 自建）；D11b 继续 ⚠️（配置缺失/无入口，附可复核证据） |
| D12 | 技能等级升级 1024/1025（界面「强化」，第三槽装配技能） | **功能实机 ✅ / 费用表：Q4 全 9 档实机；Q3/Q5/Q2 前段实测 + 公式外推；其它品质未对照、官方对照 ⚠️**（`HeroSkillQualityConf` 为 AOEPBIN 不可读） | 后台已实现+单测（R132 费用按品质）；R130/R132 实机闭环 | **Round 130 真实入口（实机）**：英雄技能页第三槽先装配技能（1018，见 D5）→ 点选第三槽技能 → 显示「强化」+费用（技能等级 1▶2）；主将技/固有技（对酒当歌/天下归心、上兵伐谋/兵者诡道）不显示升级（非可升级对象）。点「强化」→ **1024 `HeroLvUpSkill` `{1:skillId, 2:heroId, 3:oneKeyLv=0}`**（抓包 `08c29a0c100e1800`）→ 服务端 `HeroLvUpSkill` → `1025`+`552` → 等级/描述/技能点刷新。**费用校正**：客户端读 `GetHeroSkillQualityCfg(skillId).lvNeedSkillPoints[level+1]-[level]`（mem16 L257 instr 726-741），只显示技能点；4★ 实机读数 1→2=60、2→3=120、3→4=360、4→5=600、5→6=840、6→7=1080、7→8=1320（8→9/9→10 按 +240 外推 1560/1800 ⚠️）；服务端 `HERO_SKILL_LEVEL_POINTS` 替换旧自建 10点+5000铜钱（现只扣技能点、铜钱 0）。**实机复验（孙武 巨石冲击 200002，09:48:23–09:48:43）**：1350→1290(-60)→1170(-120)→810(-360)→210(-600)，界面下一档 120/360/600/840 同步（图 497–500）；210<840 时点强化→打开 `PopupBox_HeroSkillResolve` 兑换技能点且**不发 1024**（图 503/r1950）；09:49:16 重启+重连后仍 Lv5▶6、技能点 210、费用 840（图 500/r1951）。**边界**：`HeroSkillQualityConf` 为 AOEPBIN 不可读（4★ 费用由 UI 还原，其它品质未对照）；`oneKeyLv>0` 多级入口未获 UI；`GetSkillLevelInMax`/天赋依赖保留说明；旧 R85–R102 记录见 `analysis/d12_skill_upgrade_evidence.md`（其中“按钮隐藏=R14 nil/缺函数”判断已被 R130 修正：定义在 main chunk 不可见；基础技本就不显示升级）；本轮详见 `analysis/r130_d12_d5_d17_evidence.md`；**Round 132 费用按品质（实机，图 511–533）**：`hero_skill_quality` 取 `SKILL_QUALITY`；费用 = 基数（Q2=40/Q3=50/Q4=60/Q5=80）× 档位系数（1,2,6,10,14,18,22,26,30）。Q4 持久战 200034 全 9 档 60/120/360/600/840/1080/1320/1560/1800（r1985/r1989 已满级 r1990）；Q3 休整 200049 实机 50/100/300/500/700（余 900/1100/1300/1500 外推）；Q5 蛮勇侵袭 200080 实机 80/160/480/800（余 1120…2400 外推）；Q2 激怒 200054 实机 40/80/240/400/560（余 720/880/1040/1200 外推）。**修复前旧 Q4 表套全部品质**（10:16–10:19 日志）：休整(3★) 实机扣 60/120/360 而 UI 50/100/300；蛮勇侵袭(5★) 实机扣 60/120/360 而 UI 80/160/480。修复后实机复验（10:24–10:26）：蛮勇侵袭 3→4 日志 `points=480, quality=5`（UI 480，sp 5000→4520，下一档 800）；休整 5→6 `points=700, quality=3`（UI 700，4520→3820，下一档 900）；激怒 5→6 `points=560, quality=2`（UI 560，5470→4910，下一档 720）；重启重连保持（激怒 Lv6/4910/720，图 533）。边界：Q3/Q5/Q2 后段与 Q4 为 UI 读数拟合 + 外推；`HeroSkillQualityConf` AOEPBIN；其它品质未对照（官方对照 ⚠️） |
| D13 | 一键升星 490、升红/指定道具进阶 1031、合成 244；碎片合成 1004；一键进阶 4739 | **⚠️（R145：属性点 +0/+20 已解决并实机——3★→4★ 发 attr_point +20、弹窗/预览均 +20、4★→5★ +0；1031/244/490 仅单测、入口仍未定位；246/4739/1004 实机）**；R155 入口核对仍无 1031/244/490 按钮（单测保持 ⚠️） | **Round 128**：**「一键进阶」实机闭环（4739 `OneClickLevelUp_C2S`，非旧 490）**——入口：主城→背包→左侧「**信物**」页顶部「一键进阶」（图 482/r1869）→ `PopupBox_RapidAdvancement`（英雄/技能两页签，图 483/r1876、486/r1880）→「确认进阶」→二次确认（图 484/r1871）→「确定」。**英雄页实机**：列出 腓力四世 3★→4★（信物×2）、大流士一世 1★→2★（信物×1）；客户端 `4739 body=14 1204081010041204081310020801`（upType=1, hero 16→4★, 19→2★）→ 服务端 `OneClickLevelUp upType=1 heroes=[(16,4),(19,2)]` → 552 + 4740 `note=one-click-level-up` → `PopupBox_AdvancementSuccess`「进阶成功」（图 485/r1877）；存档 `16:3→4★ cost_sacred={19016:2} base_star=3`、`19:1→2★ cost_sacred={19019:1} base_star=1`、`19016/19019` 清空；**技能页实机**：staged 22065=1 → 列 避芒击惰 2阶→3阶（信物×1，图 486/r1880）→ `4739 body=10 1a0608819b0c10030802`（upType=2, skill 200065→3）→ `stage 2→3` 扣 22065×1 → 「进阶成功」（3 红星，图 487/r1881）；存档 `skills[200065].stage=3, level=1`、`skill_cost_sacred={22065:2}`、技能点 1350 未动；重连后保持；服务端新增 `player_data.one_click_level_up`（先整体预校验：英雄逐级将印优先/信物补足、技能逐级升阶信物；任一不足/越界/不存在则整体拒绝不扣 → `SACRED_NOT_ENOUGH`/`BAD_AIM_STAR`/`BAD_AIM_LEVEL`/`HERO_NOT_FOUND`/`SKILL_NOT_FOUND`）+ `game_logic` 4739→4740+552；`test_one_click_level_up_4739`；**Round 127**：246 将印优先实机（芈月 1★→5★；面板「将印 8/信物 2」「芈月信物或将印 10/1」；246 依次 `used=[(27052,1/1/2/2)]`、`cost_sacred={27052:6}`、信物 19052=2 未动；图 472/473/477/478）；1004 碎片合成实机（花木兰碎片 32000×40→1009、布狄卡碎片 32001×40→1011、贞德碎片 32006 备；1005+552+「恭喜获得」弹窗；图 474–476）；`HERO_SACRED_ITEM` 4→158；**1031/244 仅单测**：1031 仅本英雄将印/信物且合计=需求（`INVALID_ITEM`/`ITEM_COUNT_MISMATCH`/`ITEM_NOT_ENOUGH` 不扣）；244 消耗英雄卡（无卡 `HERO_CARD_NOT_ENOUGH`；已拥有→信物×1）；490 后台保留连续将印优先；**1031/244 入口仍未定位**（mem13/mem22 全 Proto 常量+`mem_where`：`Req_HeroSurmount_A2S`/`Req_ComposeHero_A2S` 仅 HeroNet 定义、`RequestHeroSurmount`/`RequestComposeHero` 无已加载引用、`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 未加载；背包全部/信物页英雄卡无使用/长按、英雄列表普通+卡片网格、未拥有英雄「+」→请先获得英雄、5★+将印仍只有「已进阶」、长按进阶仍 246、传奇殿堂=PopupBox_AdvancedHeroPalace、筛选无合成/升红项）；**Round 86/87/113** 旧记录：腓力四世 3★→4★ 纯信物 246 实机（图 279–281）、满星曹操无升红/突破（图 284/r983）、英雄页星级「+」→`Menu_HeroUpStarN`（图 391/r1563）沿用 **R145 属性点对齐（实机，图 584–597；`analysis/r145_d13_attr_point_and_entry_evidence.md`）**：官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；由客户端运行时读数还原 `StarConfig.giveAttrPoint`：目标 4★=+20（进阶面板 r2169）、5★=+0（r2173/R87）；R88 的 `[552,247]` 顺序修复后成功弹窗读当前新阶：3★→4★ 显示 **+20**（r2170）、4★→5★ 显示 **+0**（r2174）（R86/R88 时 +0 是当时 `[247,552]` 下读旧阶 3=0 所致）。服务端新增 `HERO_STAR_ATTR_POINTS={4:20}` + `_grant_star_attr_points`，`star_up_hero`/`surmount_hero` 升到 4★ 时 `attr_point += 20`、`attr_point_from_star += 20`，`info` 返回 `attrPointGain/attrPoint`；246/490/4739/1031 全部经此生效；2★→3★、4★→5★ 不发；初始/旧档 4★+ 不追溯（官方对照 ⚠️）。单测 175→176：`Round145StarAttrPointTests`（246 3→4 10→30、4→5 不变；2→3 不变、3→4 +20；1031/490/4739 均 +20；4739 预校验失败不扣不发；直接 info；初始 5★/4★ 不追溯）。实机：注入 19004×4（注入态）→ 艳后 3★（战力 3570、加点 **10**，图 587/588）→ 进阶层四阶“属性点 +20/需求 4/2”（图 589）→ `246 body=4 08041004` → `HeroStarUp hero=4 star=3->4 item=19004 cost=2 used=[(19004,2)] attrPointGain=20 attrPoint=30`（图 590 弹窗 +20、战力 3710）→ 4★ 面板（图 591）、加点 **30**（图 592）→ 五阶“+0/需求 2/2”（图 593）→ `246 body=4 08041005` → `attrPointGain=0 attrPoint=30`（图 594 弹窗 +0、战力 3850）→ 5★ 加点仍 **30**（图 595）→ 重登（552 11,088B；hero4 `attrPoint(22)=30`）加点 30 保持（图 596）→ 恢复干净档（艳后 3★ attr 10、无 19004；加点 10，图 597）。**1031/244 入口复核（负结果，图 584–586）**：5★ 曹操进阶面板仅「已进阶」、无升红/一键升星（r2161）；背包英雄卡 1011 布狄卡仅说明、无「使用」（r2163）；信物页将印 27052 仅说明、无「使用」（r2165）；`mem23` 扫描 `RequestComposeHero`/`RequestHeroSurmount` 仅存在于 HeroNet 方法名表（`0x2e34688`/`0x2e34808`）、无已加载调用方，`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 仅 UIName 元数据；APK 无 Surmount 配置表、TextClient 无“升红”文案 → 当前客户端可见 UI 无 1031/244/490 入口，协议/服务端/单测保留、不伪造入口。 | **R155 入口核对**：背包信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡）；英雄信物满阶显示“已进阶至最高级5阶/转换技能点”；进阶面板曹操=已进阶、孙武=进阶(246)1/2 信物；无 1031/244/490 按钮；当前 server.log 中 244/490/1031/4739 计数 0（R128 早于窗口）→ 1031/244/490 保持单测+入口未定位 ⚠️（见 §CS Round 155）。
| D14 | 打野给经验/道具/铜币 + 英雄升级（982/990/1326） | ✅ | 实机全链路（Round 53）：1182→结算英雄 14/18 20→21、16 15→16（各 +300 exp），道具 2020×500/2021×500/7003×10 + 首胜 100/100/5，铜币 +1500；奖励弹窗图 165、怪消失/铜币+1500 图 166。**证据补齐（Round 57–60）**：英雄面板 170 曹操 21 级 / 171 孙武 21 级 / 172 腓力四世 16 级（均 0/300）；**客户端背包 UI**（主城右下展开箭头→背包，`Menu_Package`）：图 177 背包总览，点选 2020=**技术点数 600/600**（图 178）、2021=**文化点数 600/600**（图 179）、7003=**1帝国币 15/15**（图 180），与存档 600/600/15 完全一致。`hero_hunt.py` 31 项单测 + 1182 结算测试 | G3b（默认世界搜索/定位、“当前最高可挑战”）仍 ⚠️；`CFDG_HUNT_NEAR_CITY=1` 仅近城测试场景；真实行军动画/战报属 G4/G5；**Round 129 迁移说明**：英雄经验改为官方累计曲线后，打野每击杀 300 exp 不变，但 Lv20→21 需 30,000、Lv15→16 需 10,000 → 旧 R53/R69「+300/+600 即升 1~2 级」不再成立（当时为 flat 300 自建）；打野奖励/exp 累计与结算仍实机+单测，`test_hero_hunt` 已按累计 exp 更新（1500 兵/怪奖励不变） |
| D15 | 英雄天赋 837/1213/841-844、天赋核心、觉醒 | ⚠️ 部分实机 ✅（1213 天赋激活 8 节点：曹操 8/8、腓力四世 I–IV 4/8 实机；**R154 天赋核心 841/843 服务端+单测，UI 入口未定位**；839/觉醒/837 无 schema 未实现；第二装配槽实机未闭环）；R156：补 category(5)+孙武 Lv10/阶10 实机仍不达成；**R163**：第二装配槽条件构建定位（HeroMgr:590–820 → GetSkillLevelInMax；实现数据源待续；**R164**：Title2 条件 `finish=GetSkillLevelInMax(slotId,heroId)` 返回值（真值=已达成）；实现体待 R165；**R165**：GetSkillLevelInMax/GetHeroSKillSlotId 无定义 proto（表格/混入提供）；HeroSkillUtil 299/327 为满级辅助；实现数据源仍未定位 ⚠️；**R166**：GetSkillLevelInMax 实现体不在已加载 Lua proto（判定源仍未定位 ⚠️）；觉醒 5294+ 本版本无客户端文本/配置+无 schema → 不可实机（保持未实现 ⚠️）） | **Round 147 实机**：入口=英雄页「尚无天赋」横幅→`Menu_HeroTalentMain` 8 节点；1213 激活 8 节点（曹操 8/8、腓力四世 4/8），属性/战力/重登核对；`PopupBox_ItemGetWay` 技能槽解锁文案（20 级/固有 Lv10/天赋 II）。**Round 154（D15 后续）**：新增 `server/hero_talent_core.py` + `game_logic` 路由 + 552 `heroInfo.talentCoreItem(4)`：841 天赋核心镶嵌（`{heroId,talentId,coreItemId}`→842；同节点替换/改绑；自建 ⚠️）、843 吞噬升级（`{coreItemId,foodCoreItemId[]}`→844；经验=100×狗粮等级、L→L+1=100×L、上限 10、绑定/重复/自己不可作狗粮；自建 ⚠️）；空背包 552 发 `4004=true`。单测 191→193 OK（Round154TalentCoreTests 2 项）。**未实现 ⚠️**：839 `HeroTalentReset` 与觉醒 5294–5297/5377/5378 在 `apk_net_pb` 无 message schema（不伪造字段）；837 `HeroTalentUp` 未实现；841/843 UI 入口未定位（仅单测）；第二装配槽实机口径未复查。 **R156 第二装配槽口径**：补发 `proto_HeroSkill.category(5)`（1 主将/2 固有/3 装配）；实机 `PopupBox_ItemGetWay`：孙武注入 天赋 I–IV + 兵者诡道 Lv10/阶10 后 20级/天赋II 已达成、“兵者诡道技能达到10级”仍前往（552 已正确下发 level=10/stage=10/category=2）→ 判定源未明，**第二装配槽实机仍未闭环 ⚠️**（单测 194 OK；见 §CS Round 156）。；**Round 163（D15 第二装配槽判定源定位进展；仅勘查）**：条件文案 key `Text_Hero_Skill_GetPath_Title1/{0}达到{1}级`、`Title2/{0}技能达到{1}级`、`Title3/激活天赋{0}阶`；构建者 `HeroMgr.lua` proto line 590–820：英雄等级→`GetHeroSkillSlotUnlockLv`；**技能等级→`mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（disasm 224–236，slotId=`Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`）；天赋→`GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`。1GB 堆（r162mem）指针分析：`GetSkillLevelInMax` 仅 6 处引用（HeroMgr:590、HeroDataCtrl:3534/3535 转发、HeroDataCtrl:3061、HeroSkillData:1187、Menu_HeroSkillDetail:241）→ 非全局函数、实现为 table 字段/注册表（登记区见 GetSkillLevelInMax/GetSkillLevelInMaxNewData），**数据源待续定位**。另按监督口径：D16 重置改为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”，不称“重置闭环”（R162 仅定位 config nil 根因=合成雕纹 attId 非法）。详见 §CS Round 163；**Round 164（D15 判定源：Title2 finish 语义）**：`HeroMgr.lua:590–820` 反汇编：Title2（224–268）`slotId=Data:GetHeroSKillSlotId(heroId,Data.inherentIndex)` → `R27=mgr.hero.Data:GetSkillLevelInMax(slotId,heroId)` → `item.finish=R27`（真值即达成）；Title1 为 `unlockLv<=level` 布尔；`slotId`=该槽技能 id（HeroDataCtrl:3166–3191/HeroSkillData:1187 互证）；`GetSkillLevelInMax` 无全局定义，6 个引用 proto（HeroDataCtrl:3534/3535 为 `upval0.GetSkillLevelInMax` 转发包装）→ 实现体数据源待 R165。R156“前往”⇔其返回 nil/false。仅勘查无代码改动；另 D16 重置口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。详见 §CS Round 164；**Round 165（D15 判定源追查增量）**：`GetSkillLevelInMaxNewData` 仅 `HeroDataCtrl:3535` 包装引用；`GetHeroSKillSlotId` 被 10 个 proto（HeroDataCtrl/HeroMgr/BattleHeadUtil/OutsideUtilPresetTeam/LostRuinData）引用但**无定义 proto** → `mgr.hero.Data.*` 方法应为表格/混入提供；`HeroSkillUtil:299–319/327–344` 为“是否满级+maxLevel”辅助（GetSkillNetInfo/ByHeroData→qualityCfg.maxLevel/practice 等级），非 GetSkillLevelInMax 本体；判定数据源仍未定位 ⚠️（仅勘查，199 OK）。详见 §CS Round 165；**Round 166（D15 终判 + 觉醒可行性）**：两个 `GetSkillLevelInMax` TString 引用穷尽（tstr1 9 refs→5 K proto；tstr2 5 refs→仅 HeroDataCtrl:3535 包装）→ **无定义 proto**；HeroSkillUtil 27 proto 无该常量；实现体不在已加载 Lua 堆（疑 C#/xLua 侧）→ 判定数据源仍未定位 ⚠️。觉醒 5294+：`pc_proto_ids` 名=HeroAwakenLevelUp/UnlockSkill/ExchangeItem，`apk_net_pb` 无 schema；TextClient 含 awaken key 0 个、无 HeroAwaken 配置表、APK 仅名人觉醒贴图 → 本版本客户端无英雄觉醒 UI/数据 → **不可实机验收，保持未实现 ⚠️**。仅勘查（199 OK）；详见 §CS Round 166 | **Round 147–154 证据**：`analysis/r147_hero_talent_evidence.md`、`r154_talent_core_evidence.md`、`server/hero_talent_core.py`、`Round154TalentCoreTests`、图 638–661 等（R147）；R154 无新截图（如实） |
| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ⚠️（R148–150 已实机：铁匠铺入口+3D场景、装备锻造+装备列表、锻造工艺 x5；R151 协议族+3989；锻造结果卡空白、穿戴入口/精炼/符文石/分解/限时池/武器未做；**R159 穿戴实机闭环**：英雄页装备槽→装备列表「装配」→3620 EquipArms 实机成功+552+重登保持（196 测试）；**R160 卸下闭环**：已装备→「卸下」→3620 uniqueId=0 实机成功 + 552 显式 0 修复（197 测试）；**R161 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**：补 552 精炼/attrGroup + 3659→3660 主流程实机成功（重置成功界面、熔火石返还、重开精炼归零；成功弹窗返还明细仍报错 ⚠️，198 测试）；**R162 重置弹窗根因**：config nil=合成雕纹 attId 非法（合法 10101/10102…），非 3660；552 unlockedNodeId 容错；合成数据下 ResetSucc 仍报 line 160 局部错误 → **成功弹窗返还明细仍未对齐 ⚠️**；199 测试；**R170 装备碎片分解实机 ✅**：背包→装备碎片页签→「分解」→PopupBox_EquipageRefineResolve→3618→3619（熔火石/乌金陨铁）+552（稀有×3→熔火石3；传说×2+史诗×2→44/40；累计47/40 重登保持；碎片为注入；210 测试）；**R172 装备碎片来源实机 ✅**：锻造重复装备→转化为对应碎片（`ARM_TO_FRAGMENT` 61 项；3 批锻造五次，第 3 批全重复 arms=[]→5 碎片）→ 背包碎片 9/1000 → 分解 3618 → 熔火石/乌金陨铁 180/180（重登保持；材料注入；214 测试）；**R173 精炼实机 ✅**：3674 `{armsId, coreItem}` → 3675+552（`ArmsRefiningConfig` 59 武器/百里剑 15 节点链；4 节点：寻常一/寻常二/初锻/初锻一，同名/同品阶/混搭 2/2；重置页列 5 碎片、3659 返还 {211050:2,211051:1,211052:1,211053:1}；218 测试）；**R174 拓印实机 ✅**：3655 `{srcId,targetId}` → 3656+552；百里剑（寻常一）→同品质丈八蛇矛辟岳（耗 熔火石1200+乌金陨铁240）→ 目标继续精炼寻常二 → 重置返还 {211050:1,211056:1}；已培养目标凌天凤冠先自动重置返还 211052；220 测试；**R176 雕纹起步部分实机 ⚠️（未闭环）**：3649→[552,3650] 地图实机渲染（map 3/4/7/10/11/12、13~20/20 青石刻刀）；3653→3654 节点激活/扣刀/pointState/概率点亮实机；但激活节点 `Pan_EquipageCarveItem:78 attr nil`⚠️、属性/终点奖励/属性组/3698 未完成（224 测试））；**R177 雕纹主链路实机 ✅**：修 3 根因（全节点 pointState 消 Pan:78；`attrGroup(6)` 4 行消 Menu:442/453；prePoint 任一前置）+ map9 8 次激活到终点（109091）curveEnd→结束弹窗 消耗 8/激活 9 节点/属性 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.57%、谋略防御+0.52%；右下属性行 +0.14/4% 累计、重启保持、无 Lua 报错；仍 ⚠️：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换、详情页 4 槽「未解锁」、二次开雕/次数上限（225 测试）；**R178 雕纹次数循环实机 ✅**：3698 免费继承（`unlockedTimes 0→1→2`；弹窗“已解锁1次/2次…继承到1/2次”；阶段12/上限99）→ 二次/三次开雕（`curveTimes=1` 收 100+20、`=2` 收 200+40；消耗行改按客户端 `minTimes<=curveTimes<=maxTimes` 首次命中）+ `totalEffect` 跨次累计（`baseAttrs`+本图，实机 武力防御 +0.85/4%）+ `curveEnd` 清空 `currentCurve`（map11 全链 8 节点至 111091，结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%）+ 离开确认/结果弹窗 + 详情雕纹区 3 槽+1 槽「未解锁」（重进刷新）；仍 ⚠️：`ChooseCurveProperty 3651/3652` 属性组切换未实机/未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位）、属性上限 4%/满值 10% 未实现、英雄属性联动未验证（228 测试）；**R179 符文石/Cameo 起步实机 ✅（部分）**：符文石 3 槽 `Menu_EquipageCameoMess` + `PopupBox_EqiupageCameoChange` 选石（r2884 列出注入的 3 枚方石 辉石·旭等/词条 英雄谋略 0.25）+ 实抓 `3678 MountStone`（`1803100108012000` 镶嵌 opType=0 → r2887 左槽显示/基础属性/替换；`1803100108012001` 卸下 opType=1 → r2891 清空；确认框 r2885/r2886/r2890）+ 12h 冷却（`coolDownExpireSec=now+43200` → r2894「镶嵌冷却」）；`userAttr.stoneInfo(191)`+`arm.stoneInfo(8)` 实机下发；配置 APK 解密（ArmsStoneConf 10/Show 40/Slot 3/Prop 284 等）；仍 ⚠️：ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecompose 3684/3685、ChangeStoneLockState 3686/3687、获取途径（清剿秘宝盗贼/活动）、词条→属性/战力/评分/拍卖未做（注入）；3678 服务端规则自建（opType/替换/冷却/错误码）；收尾干净档文件核对通过但客户端自动重启进入引导巡游未截到主城终图（231 测试）；**R180 符文石收尾（分解/锁定/合成实机 ✅；3684 ⚠️）**：背包→符文石页 `Menu_Package_Cameo`（r2920 4 枚注入石+词条/锁按钮/批量分解）→ `PopupBox_EquipageCameoResolve` 分解（r2922/r2923 筛选「稀有符文石以下」/全部放入 铜币 2000/分解）；实抓 `3682 seq=65 body=4 0a020201`（packed [2,1]）；实现后 `3682 seq=25`→`DecomposeStone ok stoneIds=[1,2] num=2000 coin_added=2000 stones_left=2`→3683+552（coins2 376425→378425、stones=[3,4]；重进 r2934 2/300）；锁石排除：`3682 seq=26 body=3 0a0104`→num=1000（r2960 仅砂金石·月）→重进 r2963 1/300；`3686` 锁定/解锁：实抓 `10010802`/`10010803`/`10000803`/`10010808`→`ChangeStoneLockState ok stoneId=3/8 locked=True/False`→3687+552（r2935 锁形+批量分解置灰；重启 r2959 锁形保持）；合成：铁匠铺「符文石合成」`Menu_EquipageCameoSynthesis`（r2939/r2940；列表仅 rank≥1；r2947 预览品质 3%/97%、词条）→实抓 `3680 seq=34/26 body=6 120408031006`；实现后 `ComposeStone ok consumed=[3,6] results=[(8,112011,showId=7,rank=1,[英雄谋略0.25])]`→552 先+3681 `resItems{newStoneId=8,desc=Equipment_Stone_ComposeResult0}`→r2951 结果页（新石辉石·晖/「蒙尘」/基础属性 英雄谋略 0.25/去镶嵌/继续合成）、r2952 列表仅新石、r2957 背包 2/300；仍 ⚠️：3684 自动分解仅协议+单测（无 UI 入口/触发未做）、合成仅 ComposeResult0（传承/衍变/粹炼/点石成金 未实现）、合成/分解/锁定服务端规则自建、客户端预览词条 10%/10%/10%+RefreshRight L561 报错与分解弹窗不自动刷新（重进正确）、批量合成/快速合成/合成界面上锁/结果页去镶嵌/分享未实机、获取途径（注入）与词条→属性/战力/评分未做（233 测试；图 899–921）；**R181 符文石收尾 2（批量合成/快速合成/合成界面上锁实机 ✅；比较器词条限制、去镶嵌 ⚠️）**：合成界面「批量合成」→ `PopupBox_EquipageCameoBatch`（r2974/r2975：4 对配对+预览 属性范围 0.50~2.00/0.50%~2.00%、词条 2/1/0=0%/40%/60%、底部 (4/10)）→ 确认 r2976「将使用8枚符文石合成4枚符文石」→ 实抓 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`（4 对 `[(10,1),(4,5),(2,3),(7,8)]`）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])] stones_left=6` → 552+3681(165B, new=[11,12,13,14]) → 「合成成功」4 卡 r2977（弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ 列表刷新 r2979；快速合成（m_TogFast r2981✔）`3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ 新石 15（辉石·晖/英雄谋略 0.25）→ 结果页 r2982；合成界面「上锁」`3686 seq=73 body=4 080b1001`（{1:11,2:true}，字段序与背包页 `10010803` 不同）→ `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552（r2984/r2985）；结果页「去镶嵌」仅关闭合成界面回铁匠铺 r2983 ⚠️。关键限制 ⚠️：`PopupBox_EquipageCameoBatch` 比较器 `SortMatchTypeFirst`（r181mem chunk 452–495）要求每枚可合成石同时含英雄+兵种词条（缺兵种 `:483 troopA nil` r2971；缺英雄 `:481 heroB nil` r2973/r2978）否则列表空；统一「英雄谋略+剑士武力攻击」后 4 对正常；我方 R180 自建合成规则可产出 0/1 词条石（id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量重渲染再报 `heroB` nil（r2978）；客户端预览词条/属性范围与配置不符、`PopupBox_EquipageCameoSucc:132` Lua 报错不影响展示；服务端本轮无代码改动（R180 `compose_stone` 已支持多对），`test_protocol.py` +`test_batch_compose_round181` → **233→234 OK**；仍 ⚠️：官方合成词条类型/数量语义（含结果属性值按 rank 区间重随）、批量筛选/词条数量优先/详情/Plans、3684 自动分解入口、获取途径（注入）、词条→属性/战力/评分（234 测试；图 923–936）；**R185 精炼满链实机验收 ✅**——R173 既有实现无服务端改动；实机 arm1 从 curNode=301 起余下 11 节点（302 初锻二→401→501→502→601→701→702→801→901→902→1001 神兵）全部用百里剑碎片 211050 逐节点 `3674`（seq=47,62,71,80,90,99,104,113,123,132,141）→ `3675`+`552`，211050 60→20（本轮 40 枚），达成 `curNodeId=1001/isFullRefining=True/unlocked 15 节点/usingCoreInfo 15 项`；满精炼后再 `3674 seq=151 body=10 08011206100508eaf00c` → `REFINING_FULL` 拒绝（3675 errorCode=1 + 客户端「protoId: 3674 errorCode: 1」）、存档不变；`3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → 3660+552，碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520，arm1 `refiningInfo/curveInfo/attrGroup/stoneInfo` 清空；刷新详情 r3055 显示「神兵/满」+神兵专属效果，重置后 r3060 回「寻常」+雕纹未解锁；`Round173RefiningTests` +`test_refine_live_full_chain_all_211050_and_reset_round185` → **239→240 OK**；仍 ⚠️：前 4 节点为 R173 实机/测试档注入（未同会话从锻造到神兵+重置）、精炼属性未计入战斗数值（AOEPBIN 未还原）、重置返还公式自建、重置冷却未实现、成功弹窗无逐项返还明细 | **分轮实机进展**：**R148** 铁匠铺入口（主城菜单→`Menu_EquipageIronShop`）+Puffer-4 等资源→3D 场景；官方表/协议勘查；热更表 10001–10019+1288 武器池+552 44/45/48；**R149** 装备锻造实机闭环：`Menu_EquipageMakeLottery` 打开→快速填充 10/10→492 扣 25031 秘银/25032 白云母→官方 f78 六件 q4 等概率随机→`p.hero_arms`→552 `heroArmsInfo(190)`→装备列表 `Menu_Equipage` 已拥有（冷启动保留；根因：热更需冷启动、1288 field9/10 秒/小时、field1 保持 46）；**R150** 锻造工艺：锻造五次 `recruitType=2`（材料 0/10→0/50、25+25=50/50）、快速锻造 `field13=1`、自动分解稀有碎片 `field11=1`；服务端 x5/x10，两次 x5 共 10 件入包（材料 60→35→10，total=10），装备列表六件全已拥有；**R151** 装备协议族更正：真正穿戴/分解/重置/拓印/精炼为 **Arms 族 3620 EquipArms / 3618 DecomposeArms / 3659 ResetArms / 3655 InheritArm / 3607 ForgeArms / 3649–3654 Curve**，3989 `GetShowTimeArms`→3990 已实现（实机 armsId=[200052,200050,200051]）；发现锻造等级 UI `Menu_EquipageMakeTactics`。187 测试。**未完成 ⚠️**：穿戴入口未定位（3620 未实机；2966/2968 属 Equipmemt 旧套）；装备 3D 模型缺 `p_ao_nc_weapon_bllxj` 等 q4 武器 prefab（APK/puffer/设备均无，仅 13 把其他武器）→ 占位铁砧；礼盒/打铁学徒等级 552 语义未对上（注入 20/20 界面仍 0/20、等级 I；点礼盒 `allReward nil`）；`Menu_EquipageMakeResult` 结果卡片空白（载荷口径未还原）；3901/3902 预览空；限时池 10003–10019 拒绝；自动分解无蓝装；工艺等级校验未做；精炼/符文石/重置/分解/拓印/雕纹/装备碎片/神兵/坐骑/皮肤/觉醒/将印未实现；AOEPBIN 概率/保底/命定自建。；**Round 159（D16 穿戴实机闭环）**：更正 R150“英雄页无装备槽”误判——英雄页「尚无天赋」横幅右侧两格=装备槽（剑+，30 级解锁）/坐骑槽（马+，25 级解锁）；曹操(18,30级) 点装备槽→`Menu_Equipage`（英雄上下文，右下「详情」+「装配」）→「装配」实抓 **3620 body `10020812`={1:heroId=18,2:uniqueId=2 百里剑}**；服务端新增 `server/equip_arms.py`+`game_logic` 3620 分支（成功 `3621`+552；自建：等级≥30/每英雄一件/改绑自动卸旧）+`_hero_entry` 补 proto_Hero 48/68/74；18:07:47 `EquipArms ok hero=18 uid=2 confId=200050` → 百里剑卡片显示曹操头像（r2502）→ 英雄页装备槽显示百里剑（r2503）→ 重启重连仍显示（r2504）；单测 `Round159EquipArmsTests` 2 项（194→196 OK）。未完成：卸下 UI 未实抓、3618/3659/3655/3607 等未实现、3D 模型/视频资源缺口；详见 §CS Round 159；**Round 160（D16 卸下实机闭环）**：已装备态英雄页装备槽→`Menu_Equipage` 右下按钮变红色「卸下」（百里剑卡片显示曹操头像+“上次装备”）；点「卸下」实抓 **3620 body `10000812`={1:heroId=18,2:uniqueId=0}**（uniqueId=0 卸下）；修复前 `ARM_NOT_FOUND` → 客户端 `protoId: 3620 errorCode: 1`；`equip_arms.equip` 增 uid==0 分支（清 equippedHeroId/pop last_equip_arm_id、removed/unequip）+ `game_logic` 日志；18:15:26 `EquipArms ok hero=18 uid=0 ... removed=1 unequip=True` → 3621+552 → 列表重开按钮回「装配」、头像消失（r2519）；并修复 552 合并语义：`_hero_entry` 始终显式发 48/68/74（无装备=0）→ 重连后英雄页装备槽恢复空槽「剑+」（r2520，修复前 r2518 旧值残留）；单测 `Round159EquipArmsTests` +1（196→197 OK）。附带勘查：装备详情重置图标→`PopupBox_EquipageResetRight`「装备重置」界面（无培养仅“尚未进行任何培养”，未触发 3659）。未完成：同会话即时刷新未单验、重连后首次点装备槽偶发未响应、改绑/换装仅单测、3618/3659/3655/3607/精炼/符文石/雕纹未实现；详见 §CS Round 160；**Round 161（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️；监督口径 R163 修正，不称“重置闭环”）**：552 `heroArmsInfo(190)` 补 `refiningInfo(7)`（curNodeId/unlockedNodeId/usingCoreInfo）+`attrGroup(6)` → 详情页精炼“寻常一”（r2530）、重置页“培养消耗 熔火石 ×1”+「重置」按钮（r2533，usingCoreInfo 驱动；缺 attrGroup 点重置 Lua nil）；确认弹窗（r2535）→ 实抓 **`CSHeader type=3659 body=2 0802`={1: armsId=2}**；服务端 `equip_arms.reset_arm`+`game_logic` 3659：返还 `itemRetRefining`←usingCoreInfo.coreItemInfo、`itemRet`←curveInfo.totalCurveCosts（自建；符文石仅卸下）；清 refiningInfo/curveInfo/attrGroup/stoneInfo 并入包；3660+552；18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → 「重置成功」（r2538）→ 重开详情“寻常”（r2540b）→ 重开重置页“尚未进行任何培养”+HUD 熔火石 1（r2540c）；单测 +1（197→198 OK）。遗留：ResetSucc `config nil`（返还明细）、同会话刷新延迟、符文石返还/冷却/seasonResetCount、itemRet 路径仅单测；详见 §CS Round 161；**Round 162（D16 重置弹窗根因；主流程复验 ✅ / 成功弹窗返还明细仍 ⚠️）**：Frida 重导 Lua 堆（r162mem）→ `PopupBox_EquipageResetSucc.lua` 主 proto 按 `current.attrGroup.attId → GetArmCurveAttributeConfDataById(attId).slotId`；R161 注入 attId=1/2 不在 `ArmCurveAttributeConfData`（合法 10101/10102/10201…）→ line 161 `config nil`；换合法 attId 10101/10102 → config nil 消失（余 line 160 合成 curveArrts 字段不全局部报错，与 3660 无关）；`_hero_arms_info` 对 `unlockedNodeId` int 容错（误注入 int 致 552 TypeError/客户端连接失败 1000011，已修）；18:35:10 复验 3659→`ResetArms ok armsId=2 ... itemRetRefining={25034: 1}`→3660→「重置成功」（r2552）；单测 +1（198→199 OK）。详见 §CS Round 162；**Round 170（D16 装备碎片分解实机）**：装备碎片=ItemConfData type=196 `IT_HeroArmsCore`（itemId 211000–211972，61 项，q3/q4/q5，f5=装备 confId；描述“重复获取装备<X>时转化为<X>碎片，可用于装备精炼”）；背包 `Menu_Package` 左侧「装备碎片 n/1000」→有碎片时「分解」→ `PopupBox_EquipageRefineResolve`（品质筛选 全部/命定/专属/传说/史诗/稀有、待分解、获得材料 熔火石/乌金陨铁、全部放入/分解）；规则 `Equip_CoreItem_DecomposeRule`：q3→1 熔火石、q4→2 熔火石、q5→20 熔火石+20 乌金陨铁（25034/25035）；`equip_arms.py` 新增 `FRAGMENT_QUALITY`/`FRAGMENT_DECOMPOSE_REWARD`/`decompose_arms()`（校验 NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM 后扣碎片入包材料→3619 `{1:itemRet}`），`game_logic` 3618→3619+552+存档；实机（注入 211000×3/211004×2/211050×2 → 背包 7/1000）：首次实抓 `3618 seq=28 body=10 0a080a06100308b8f00c`（未实现时 generic-empty 3619）；实现后 `seq=24` 同 body → `DecomposeArms ok consume={211000:3} ret={25034:3}` → 3619(31B)+552（HUD 熔火石3，装备碎片 4/1000）；第二次 `3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c` → `consume={211050:2,211004:2} ret={25034:44,25035:40}` → 3619(39B)+552（HUD 47/40，装备碎片 0/1000，稀有筛选空显示“装备碎片不足以分解，锻造获得更多装备碎片”+前往锻造）；存档 `25034=47/25035=40`，重连后背包「全部」仍见 熔火石×47/乌金陨铁×40；单测 `Round170DecomposeArmsTests` +3（207→210 OK）。未完成 ⚠️：碎片为**注入**——装备碎片来源（重复获取装备→碎片转化 `EquipTransformDone`/锻造重复处理、`coreTotalCnt`、满仓 1000 提示与前往分解）未实现/未实机；不校验锁定；命定/专属特殊档未实机；弹窗左侧列表同会话不即时刷新；详见 §CS Round 170；**Round 172（D16 装备碎片来源：锻造重复→碎片→分解全链路实机）**：官方 ItemConfData type=196 描述“重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”；`equip_forge.py` 新增 `ARM_TO_FRAGMENT`（61 项；HeroArmsConf 200000–200087→碎片 211000–211972，f5=装备 confId），`forge()` 对已拥有 confId（含本批内先前获得）不再新增实例、改为 +1 对应碎片入包并累计 `fragments`，`game_logic` 日志/493 note 追加 fragments、空 arms 容错；实机（材料 25031/25032 各注入 200）：铁匠铺→装备锻造→快速锻造+锻造五次→快速填充 50/50→3 批「锻造五次」（492 `seq=45/57/64` 均 33B `6801100208914e58…`）：批1 `arms=[1:200050,2:200056,3:200053] fragments={211050:1,211053:1}`、批2 `arms=[4:200051,5:200055,6:200052] fragments={211053:1,211050:1}`、**批3 `arms=[] fragments={211050:2,211055:1,211052:2}`** → 6 件唯一装备 + 9 碎片（百里剑×4/六韬讲义×2/凌天凤冠×2/徐氏残虹×1，均 q5）；背包装备碎片 9/1000（r2701）→ 分解弹窗→全部装备碎片→全部放入（预计 180/180，r2703）→ 实抓 `3618 seq=105 body=34 0a200a06100208ecf00c0a06100208edf00c0a06100108eff00c0a06100408eaf00c` → `DecomposeArms ok consume={211052:2,211053:2,211055:1,211050:4} ret={25034:180,25035:180}` → 3619(41B)+552（HUD 180/180，r2704）；存档 mats 125/125、arms=6、碎片清空、25034=180/25035=180；重连（20:37:17）后背包全部仍见 180/180、装备碎片 0/1000（r2706/r2707）；单测 `Round172ForgeDuplicateFragmentsTests` +2 并同步 R150 两项 → 212→214 OK。未完成 ⚠️：锻造材料为注入（正常获取未实机）；锻造结果页卡片区仍空白（R150 遗留），未看到 EquipTransformDone“已转为装备碎片”文案实机显示（以背包/日志/分解/存档为准）；仅实机池 10001；coreTotalCnt/满仓提示未做；精炼消耗碎片与 3655 拓印未做；详见 §CS Round 172；**Round 173（D16 装备精炼 Refining 实机）**：`Refining_C2S(3674) {1:armsId, 2:repeated ItemInfo coreItem}` → `3675` 空 ack + 552；官方 `ArmsRefiningConfig` 59 武器线性链（百里剑 200050 15 节点 101 寻常一→102 寻常二→201 初锻→301 初锻一→302 初锻二→401 定型→…→1001 神兵）；costType=1 同名（本武器碎片 HeroArmsConf f22 refineGroup）、costType=2 同品阶（按武器品质 **f2**：1 稀有/2 史诗/3 传说/4 专属传说/5 命定 → 池 {1}/{2}/{3}/{3,4}/空；`NFUE_HeroArmsQualityChange` 未解锁自建）；`equip_arms.py` 新增 `load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`refining()`（校验→扣碎片→写 refiningInfo curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining；错误码 ARM_NOT_FOUND/NO_REFINING_CONFIG/REFINING_FULL/EMPTY_CORE_ITEM/BAD_CORE_ITEM/NOT_FRAGMENT/CORE_ITEM_NOT_SELF/CORE_ITEM_QUALITY/ITEM_NOT_ENOUGH/CORE_ITEM_COUNT_MISMATCH；先全量校验后扣减）；`server/arms_refining.json` 由 `analysis/r173_build_refining_config.py` 生成；`game_logic.py` +3674 分支（日志/3675/552）；`reset_arm` 返还键改 str；实机（测试前置注入 6 件装备+6 类碎片各 10；重置确认前注入 attrGroup）：21:17:29 `3674 seq=32 body=10 08011206100108eaf00c`（211050×1）→ `Refining ok node=101(寻常一) costType=2 costNum=1 consume={211050:1} left=9 curNode=101`；21:19:54 `seq=61`（211051×1 太阿剑碎片）→ `node=102(寻常二) consume={211051:1}`（同品阶任意；unlocked [101,102]）；21:22:22 `seq=37`（211050×1）→ `node=201(初锻) costType=1 consume={211050:1} left=8`（同名）；21:23:21 `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（211052×1+211053×1）→ `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left=9/9 curNode=301`；每步 `3675(21B)+552(11460/11474/11491/11515B)`；存档 curNodeId 101→102→201→301、unlocked 4 节点、usingCoreInfo 4 项、碎片 60→55；重开详情“寻常二”（r2745）、图谱刷新初锻解锁（需求“消耗同名装备碎片 9/1”，r2746）、初锻弹窗仅同名百里剑碎片（r2747）、初锻成功专属效果（r2749）、初锻一“消耗传说、专属或命定装备碎片 57/2”（r2750）、混搭 凌天凤冠×1+六韬讲义×1（2/2，r2752）、成功（r2753）；重置联动：ResetRight 培养消耗自动列出 六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2（r2754）→ 确认（r2756）→ 实抓 `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → `3660(55B)`+552；碎片恢复 10/10/10/10/10/10、refiningInfo/attrGroup 清空；重置成功 r2757、重置后与重连后（21:26:28）装备列表“寻常” r2758/r2759；单测 `Round173RefiningTests` +4（实抓 body；连续/拒绝/混搭/落盘；错误路径+全 15 节点神兵 isFullRefining+REFINING_FULL+3659 返还；品质池）并修 R149 随机偶发/R161 str 键 → 214→218 OK。未完成 ⚠️：装备/碎片与重置前 attrGroup 为测试前置注入（未同会话串联锻造→精炼）；精炼属性 attrId 战斗数值表 AOEPBIN 未还原→未计入英雄/部队属性（仅 refiningInfo+客户端文案展示）；实机 4/15 节点，神兵满精炼与 3–5 个多材料组合仅单测；品质池实机仅 q4 百里剑（q1/q2/q3/命定 q5 单测；NFUE_HeroArmsQualityChange 自建未解锁）；无雕纹时客户端 ResetRight.lua:188 attrGroup nil（R161 遗留；4006 attrGroup_is_cleared 实机无效已回退）；ResetSucc.lua:161 config nil 返还明细 ⚠️ 遗留；3655 拓印/3607 ForgeArms/Curve/符文石/雕纹未做；详见 §CS Round 173；**Round 174（D16 装备拓印 InheritArm 实机）**：`InheritArm_C2S(3655) {1:srcId, 2:targetId, 3:itemCore?}` → `InheritArm_S2C(3656)` 空 ack + 552；实抓 `body=4 08011006`（1 百里剑→6 丈八蛇矛辟岳）、`08011003`（1→3 凌天凤冠），客户端不传 itemCore；官方 HeroArmsConf f7=`inheritCost`（按目标 conf：q1 熔火石300/q2 600/q3–q5 熔火石1200+乌金陨铁240）、f2 同品质、HeroArmsMiscConf f62–f65（源需已培养、目标已培养先自动重置、12h CD/每赛季前 2 次无冷却）；`equip_arms.py` 新增 `load_inherit_config()/_arm_growth_keys()/inherit_arm()`（ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH；目标已培养先 reset_arm() 自动重置返还；扣目标 inheritCost；源 refiningInfo/curveInfo/attrGroup/stoneInfo 深拷贝到目标并清空源）；`server/arms_inherit.json` 由 `analysis/r174_build_inherit_config.py` 生成；`game_logic.py` +3655 分支（日志 InheritArm ok/3656/552）；实机（测试前置注入 6 装备+6 类碎片各 10、材料 25034=1300/25035=300、重置前 attrGroup）：21:39:27 修复前 `3655 seq=39 08011006`→generic-empty 仍本地“拓印成功”（r2770）；21:42:30 `3655 seq=37 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={} itemCore=None` → 3656(21B)+552；存档源清空、目标 `{curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:211050,num:1}]}]}`；材料 1300→100/300→60；源详情“寻常”（r2778）、目标“寻常一”（r2782）；目标继续精炼：21:45:00 `3674 seq=68 body=10 08061206100108f0f00c`（211056×1）→ `Refining ok armsId=6(丈八蛇矛辟岳) node=102(寻常二) consume={211056:1}` → 成功“寻常二 +2”（r2786），usingCoreInfo 含 211050×1+211056×1；目标重置页列 丈八蛇矛辟岳×1+百里剑×1（r2787）→ 确认（r2788）→ 21:46:24 `3659 seq=28 body=2 0806` → `ResetArms ok armsId=6 confId=200056 itemRetRefining={211050:1,211056:1}` → 3660(39B)+552；碎片 211050→11、211056→10（r2789 重置成功）；自动重置：21:48:42 `3655 seq=37 08011003`（→凌天凤冠，已培养 211052×1）→ `autoReset={'itemRet':{}, 'itemRetRefining':{211052:1}, 'cleared':['refiningInfo']}`、目标得源进度、211052 10→11、材料 1300→100/300→60（r2794 拓印成功 凌天凤冠 寻常一）；未培养太阿剑作源按钮灰+提示（r2790）；单测 `Round174InheritArmTests` +2 → 218→220 OK。未完成 ⚠️：装备/碎片/既有精炼进度/材料/重置前 attrGroup 为测试前置注入；拓印 12h 冷却、每赛季前 2 次无冷却、seasonInheritCount 未持久化（自建不校验冷却）；雕纹等比转化/符文石卸下镶嵌未实现（原样深拷贝，实机仅精炼）；目标自动重置未置重置冷却；源穿戴英雄驻防/战斗限制为自建近似（实机源均未穿戴）；实机仅 q4 目标（1200+240），q1/q2 成本与 q5→q5 成功未实机；3607 ForgeArms、3649–3654 Curve、符文石、图鉴/说明未做；ResetSucc.lua:161 config nil 与 ResetRight 无 attrGroup nil 为 R161 遗留；详见 §CS Round 174；**Round 176（D16 雕纹 Curve 起步·部分实机 ⚠️ 未闭环）**：`StartCurve_C2S(3649) {1:armId}` → `StartCurve_S2C(3650) {2:mapId}` + 552；`CurvePoint_C2S(3653) {1:armId,2:pointId}` → `CurvePoint_S2C(3654) {1:success,2:curveEnd}` + 552；552 恒发 `curveInfo(4)`（proto_CurveInfo：curveTimes/totalEffect/totalCurveCosts/currentCurve{mapId,pointState,effect,penNum,maxPenNum}/unlockedTimes；无数据 mapId=0 默认结构，缺失会触发 `Menu_EquipageCarve.OnUserAttrNtf:706`/`currentCurve nil`）；`server/arms_curve.json`（`analysis/r176_build_curve_config.py` 由 ArmCurve*.pbin 生成：20 地图/374 节点（kind 0 Start/1 Common/2 End、pre、attrBits）/20 属性/20 档位/4 行消耗/4 里程碑）；`analysis/r176_dump_mem.py` Frida 转储 r176mem（1GB，23s）得 `Menu_EquipageCarve`/`Pan_EquipageCarveItem`/`PopupBox_EquipageCarveExchange` 等脚本；`server/equip_curve.py` 新增 `start_curve()`/`curve_point()`/`_point_effect()`；`player_data.py` 新增 `_curve_effect_bytes()/_curve_info_bytes()` 并在 `_hero_arms_info` 恒发 curveInfo(4)；`game_logic.py` 新增 3649（成功顺序 **[552, 3650]**；失败 3650 errorCode=1 不改档）与 3653（失败 3654 `{1:false}`；成功 3654 `{1:true[,2:true]}`+552）分支与日志；实机（22:12–22:33，图 863–865；装备/材料为注入）：修复前 22:13:53 3649→generic-empty 3650→`Menu_EquipageCarve currentCurve nil`；`[3650,552]`→`pointCfg nil`、pointState 缺失→`pointStates nil`；修正后 StartCurve mapId=11/4/12/10/7/3（cost={25034:100,25035:20}、pen=13/16/14/16/15）、r2826 map12 干净渲染 16/20；22:27:27 `3653 seq=30 body=6 108ec4060801`（map7 point 107022）→ `CurvePoint ok armsId=1 confId=200050 mapId=7 pointId=107022 pen=15/20 curveEnd=False active=[107011,107022] totalAttrs=[{'attId':40101,'attVal':0.0014}]` → 3654(23B)+552、r2830 节点点亮/连线 100%/后继 60%/15/20；22:29:36 `10efa4060801`（map3 point 103023）；state=2 无报错但不点亮已回退；单测 `Round176CurveTests` +2 → 222→224 OK。未闭环 ⚠️：激活节点后 `Pan_EquipageCarveItem.lua:78 attempt to index a nil value (field 'attr')`（SetStates/self.attr/pointCfg.rank 与 effect 结构未对齐），节点属性标签/英雄属性加成未验证；自建：地图随机 1..12、赠 13~20 刀/上限 20（虚拟 penNum，不发扣 25036）、必成功（f7 权重/失败概率提升未用）、attId/档位/品质→cost 行；无 3651/3652 属性组、3698/3699 里程碑、curveEnd/`PopupBox_EquipageCarveResult` 奖励、次数上限/冷却；符文石 3678–3687、3607 ForgeArms 未做；详见 §CS Round 176；**Round 177（D16 雕纹 Curve 收尾·主链路实机 ✅）**：`server/equip_curve.py` 修 3 根因——① `start_curve` pointState 写地图全部节点（state=0+预计算 effect），供 `InitListCarveItem` 遍历调 `Pan:SetNetData/SetEndAttrData` 初始化 `self.attr`（消 `Pan_EquipageCarveItem:78 attr nil`）；② `start_curve` 写 `arm.attrGroup(6)` 4 行 `{attGroupId:1..4, attId:q*10000+101/102/201/301}`，供 `InitCarveArrts(equipData.attrGroup)` 建 `carveItemCtrl[attId]`/`curattrs[attId]`（消 `Menu_EquipageCarve:442 itemCtrlData nil`/`:453`）；③ `_last_active()` + `prePoint` 任一前置校验（客户端 `lastActivePointId`=最大 state==1 pointId，`OnClickCarveNode` 校验 `lastActivePointId ∈ pre`；旧 `all(pre)` 误拒 109061 → POINT_LOCKED 弹窗）与 `curveEnd` 后继判定；`curve_point` 激活置 state=1、`totalEffect` 仅汇总激活节点、缺失 attrGroup 兜底；实机（22:39–22:56，图 866–874；装备/材料为注入）：r2837 map2 逐节点属性/终点 +0.190% 无 Pan:78；r2839 map9 4 属性行 +0%；r2840 109022→谋略防御 +0.14/4%；r2846 重启保持（4 节点/13 刀/0.19/0.19/0.19/0.14）；r2847 6 节点 0.38/0.19/0.19/0.33；22:51:57 `3653 10a3d4060801`（109091）→ `CurvePoint ok pen=9/20 curveEnd=True` → 3654 25B `…08011001` → r2849 `PopupBox_EquipageCarveResult`（消耗 8、激活 9 节点、+0.57/+0.38/+0.57/+0.52%）；r2850 详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 seq=73 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11/激活 8 节点）但 unlockedTimes 未变 ⚠️；单测 `Round176CurveTests` 3 项 → 224→225 OK。未闭环 ⚠️：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（PopupBox_EquipageCarveReplace 未取得）、详情页雕纹区展示、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attId/档位/成本行、prePoint OR、attrGroup 固定映射；符文石 3678–3687、3607 ForgeArms 未做；详见 §CS Round 177；**Round 178（D16 雕纹续·次数循环实机 ✅）**：`UnlockMilestoneCurveTimes_C2S{armsId}→S2C{}`（实抓 `3698 body=2 0801`）；`ChooseCurveProperty_C2S{armId,propId,subsId}→S2C{}`（未实机）；客户端 `PopupBox_EquipageCarveExchange.InitUI`：`carveTime=curveTimes`、`carveMaxTimes`=里程碑锁表(stage 6/8/9/10→unlockNum 2/4/6/99)中 `stage<=playerBaseInfo.milestoneId` 最大值，`playerBaseInfo.milestoneId=Clamp(MilestoneNtf 14,1,#MilestoneOpenTimeConf 12)=12`→99；文案 {0}=curveTimes、{1}=阶段12、{2}=min(curveTimes,carveMaxTimes)；消耗行 `minTimes<=curveTimes<=maxTimes` 首次命中（r2861 100+20、r2871 200+40）；`server/equip_curve.py` +`curve_player_stage()`/`carve_max_times()`/`unlock_milestone_curve_times()`；`_cost_items_for` 区间首次命中；`start_curve` 写 `currentCurve.baseAttrs`（服务端私有）；`curve_point` `totalEffect=baseAttrs+本图 state==1 effect`、`end` 清空 `currentCurve`（mapId/penNum/maxPenNum=0、pointState=[]，保留 totalEffect/attrGroup/curveTimes/unlockedTimes/totalCurveCosts）；`game_logic.py` +3698 分支（失败 `3699 errorCode=1`；成功 `[3699(空),552]` + 日志 `UnlockMilestoneCurveTimes ok …`）；实机（22:58–23:17，图 875–886；测试档 `_save_r178_curve_test.json` 注入）：r2855 详情 3 槽（谋略攻击 +0.38/4.0%、武力防御 +0.57/4.0%、谋略防御 +0.52/4.0%）+未解锁；r2856 免费继承；23:06:53 `3698 seq=31 0801`→`ok unlockedTimes=1/1 curveTimes=1 maxTimes=99`→r2860 结果弹窗（消耗0/激活0节点/属性提升 0.57/0.38/0.57/0.52）；r2861 正常弹窗 当前次数1/100+20；23:08:49 `3649 seq=24 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863 map11 20/20；8 次 3653（`10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801/10d5e3060801/10dfe3060801/10e9e3060801/10f3e3060801`）pen 19→12 `curveEnd=True`→r2867 结束弹窗 消耗 8/激活 9 节点/+0.57/+0.38/+0.71/+0.38%；r2868 文案“已解锁2次…继承到2次”→23:13:35 `3698 seq=53 0801`→`unlockedTimes=2/2 curveTimes=2`→r2871 弹窗 当前次数2/200+40→23:14:18 `3649 seq=64 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→totalAttrs 40201:0.0085→r2873 武力防御 +0.85/4%（累计）；返回 r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2877 重进详情刷新 0.85/0.38；单测 `Round176CurveTests` 6 项 → 225→228 OK。未闭环 ⚠️：`ChooseCurveProperty 3651/3652` 未实机未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位，点击图标/弧/标题/红点均命中 m_BtnCarve→Exchange；脚本未在 r176mem）；3698 语义（unlockedTimes+=1；上限 min(curveTimes,carveMaxTimes)=99）与结束时清空 currentCurve 为自建/推断；属性上限 4%/满值 10% 未实现；英雄属性联动未验证；详情 4 槽第 4 槽（生命）未解锁、详情不随 552 自动刷新（重进刷新）；符文石 3678–3687、3607 未做；详见 §CS Round 178；**Round 179（D16 符文石/Cameo 起步·镶嵌/替换/卸下/12h 冷却实机 ✅）**：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→MountStone_S2C{}`（实抓 `1803100108012000` 镶嵌 opType=0、`1803100108012001` 卸下 opType=1）；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`（后四者未实现）；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{1:slotIdx,2:stoneId}],4001:cleared}`；配置 `analysis/r179_build_stone_config.py`（APK 解密 `ArmsStoneConfData` 10：`{1:tid,2:type 0方/1六角/2圆/3特殊,3:rank}`（实机证实 f2=type/f3=rank）、`ArmsStoneSlotConfData` 3：方[0,3]/六角[1,3]/圆[2,3]、`ArmsStoneShowConfData` 40、`StonePropConfData` 284、`StoneDecomposeConfData`、`StoneMiscConfData{2:43200}`、Compose 7/Entries 9/Attribute 3）→ `server/arms_stone.json`；`analysis/r179_dump_mem.py` 转储 `r179mem` 取 `PopupBox_EqiupageCameoChange`/`Menu_EquipageCameoMess`/`CameoUtil`/`Pan_EquipageCameoType`/`Menu_Package_Cameo` 并反汇编（`ReqMountStoneA2S`、`Req_ComposeStone_A2S`、`Req_DecomposeStone_A2S`、`Req_SetAutoDecomposeStone_A2S`、`Req_ChangeStoneLockState_A2S`、`Unload_Stone_Tip`、`Menu_EquipageCameoSynthesis`）；`server/equip_stone.py` 新增（`mount_stone`：卸下 opType=1 写 `coolDownExpireSec=now+43200`；镶嵌 opType=0 校验 arm/槽类型/锁定/已镶/冷却、同槽旧石自动卸下后替换；错误码 ARM_NOT_FOUND/STONE_NOT_FOUND/NO_MOUNT/STONE_LOCKED/STONE_MOUNTED/STONE_TYPE_MISMATCH/SLOT_INVALID/BAD_STONE/STONE_COOLDOWN）；`player_data.py` Player +`stones/stones_next_uid/stone_auto_decompose`、+`_stone_info` 发 191、arm field8；`game_logic.py` +3678 分支（失败 3679 errorCode=1；成功 `[3679(空),552]`）；实机（23:22–23:37，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石）：r2882 CameoMess 3 槽；r2883 空弹窗；r2884 列 3 方石（辉石·旭 英雄谋略 0.25）；r2885 绑定确认；r2886 12h 提示确认；23:33:08 `3678 seq=29 1803100108012000` → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → 3679+552 → r2887 左槽辉石·旭/基础属性 英雄谋略 0.25/替换；r2889 换石弹窗；r2890 卸下确认；23:34:10 `3678 seq=44 1803100108012001` → `ok … opType=1 removed=[3] mounts=[]` → r2891 清空；冷却：23:36:09 `3678 seq=35 …2001` → stone3 `coolDownExpireSec=1798601769` → r2894「镶嵌冷却」；单测 `Round179StoneTests` +3 → 228→231 OK。未闭环 ⚠️：ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecomposeStone 3684/3685、ChangeStoneLockState 3686/3687 未实现；符文石获取途径未做（注入）；词条→属性/战力/评分/拍卖绑定未验证；3678 服务端规则（opType 0/1、同槽替换旧石卸下、冷却 43200s、错误码）自建；槽位里程碑未验证；收尾恢复 `_save_before_r173.json` 干净档（15 英雄/22 道具/hero_arms=[]/stones=[]）但客户端自动重启进入引导巡游未截到主城终图；详见 §CS Round 179；**Round 180（D16 符文石收尾·分解/锁定/合成实机 ✅）**：`DecomposeStone_C2S{1:packed stoneIds}→S2C{1:num}`（实抓 `0a020201`=[2,1]、`0a0104`=[4]；3683 体 `08d00f`=2000/`08e807`=1000）；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`（实抓 `10010802/10010803/10000803/10010808`）；`ComposeStone_C2S{2:[{1:stoneId1,2:stoneId2}]}→S2C{3:[{1:newStoneId,2:desc}]}`（实抓 `120408031006`；3681 体 `1a220808121e`+`Equipment_Stone_ComposeResult0`）；`SetAutoDecomposeStone 3684/3685` 已实现未实机 ⚠️。r180mem/r180mem2（新 arena 基址 `0x31362000000`；`analysis/r180_dump_mem2.py`/`r180_dump_mem3.py`）反汇编 `Menu_EquipageCameoSynthesis` chunk 918–948/640–689 得 3681 回调按 newStoneId 取新石、desc 为状态文本 key → 回包顺序 `[552,3681]`；`PopupBox_EquipageCameoResolve` 26 chunks。配置：`StoneDecomposeConfData` rank→铜币 1000/2000/5000/10000（coins["2"]）；`ArmsStoneComposeConfData` 7 行 (rank1,rank2)→结果 rank 权重（(1,1)=0/9700/300/0，实机预览 ◆3%/◆97%）；`ArmsStoneEntriesComposeConfData` 9 行词条权重 f5/f6/f7=P(0/1/2 词条)；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金。自建 ⚠️：同类型/rank≥1/未锁/未镶；tid=112000+rank*10+(type+1)；showId 取该 rank 首组 4 个；词条取两石 properties 并集、propVal 取大；desc=ComposeResult0；多对批量原子校验。`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/_show_ids_of_rank/_parse_compose_items/_weighted/compose_stone`；`game_logic.py` +3680/3682/3684/3686 分支；`test_protocol.py` +`test_decompose_lock_auto_round180`/`test_compose_stone_round180` → **232→233 OK**。实机 23:54–00:28（图 899–921）：r2920 背包符文石 4/300→r2921 锁定→r2922/r2923 分解弹窗（铜币 2000）→r2926 未刷新→r2934 2/300→r2935 锁形→r2936 解锁→r2939/r2940 铁匠铺「符文石合成」→r2943 2 枚辉石→r2947 预览→r2948 占位结果页→r2951 结果页（辉石·晖/「蒙尘」/英雄谋略 0.25）→r2952 列表仅新石→r2957 背包 2/300→r2959 重启后锁形保持→r2960 排除锁定（铜币 1000）→r2961 未刷新→r2963 **1/300**。边界 ⚠️：3684 自动分解仅协议+单测（无 UI 入口/触发未做）；合成仅 ComposeResult0；客户端预览 r2947 词条 10%/10%/10%+「属性名字 9.99~99.99」+`RefreshRight` L561 报错、分解弹窗不自动刷新（重进正确）；批量合成 `PopupBox_EquipageCameoBatch`/快速合成/合成界面上锁/结果页去镶嵌/分享未实机；获取途径未做（注入）；词条→属性/战力/评分未验证；详见 §CS Round 180；**Round 181（D16 符文石收尾 2·批量合成/快速合成/合成界面上锁实机 ✅）**：`PopupBox_EquipageCameoBatch`（r181mem 44 chunks：_UpdatePanel 201–235、比较器 SortMatchTypeFirst 452–495、RefreshList 334–393、OnClickBatch 569–600、确认/奖励 553–610）；批量 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807` = 4 对 → consumed 8 → results 11–14（112021/2/11、112011/1/5、112011/1/6、112012/1/8）→ `[552, 3681(165B)]`；快速合成 `3680 seq=59 body=6 1204100d080c` → new 15（112011/1/7，英雄谋略 0.25）→ `[552, 3681(57B)]`；上锁 `3686 seq=73 body=4 080b1001` → `[3687, 552]`。r181mem/r181mem2 已含 `PopupBox_EquipageCameoBatch`（`analysis/r181_dump_mem.py`，pid 53406，基址 `0x44b8c000000`）。比较器限制：英雄+兵种词条缺一报 `heroB`/`troopA` nil（:481/:483），列表空；我方合成产物 0/1 词条会触发；预览数量/范围与配置不符（客户端）；`PopupBox_EquipageCameoSucc:132` 报错不影响展示。服务端无改动；`test_protocol.py` +`test_batch_compose_round181`（实抓批量/快速 body 解码、4 对结果/落盘、3686 字段序变体、锁定后批量 STONE_LOCKED）→ **233→234 OK**。实机 00:33–00:42（图 923–936）：r2970 列表 9 枚→r2971/r2972/r2973 批量空列表→r2974/r2975 4 对→r2976 确认→r2977 合成成功 4 卡→r2978 空（heroB nil）→r2979 列表刷新→r2981 快速合成✔→r2982 结果页→r2983 去镶嵌回铁匠铺→r2984/r2985 上锁。边界 ⚠️：官方词条语义/属性值重随未还原；批量筛选/词条数量优先/详情/Plans 未实机；去镶嵌仅回铁匠铺；3684 入口/获取途径/词条联动未做；详见 §CS Round 181；**Round 182（3651/3652 入口核查·仍不可达 ⚠️）**：详情雕纹区 `m_BtnChange` 被 `m_BtnCarve`（Exchange）覆盖——~70 点自动扫描（图标/名字/数值/红点/标题/边缘）几乎全部打开 `PopupBox_EquipageCarveExchange`（r2992）、余无响应；免费继承 3698 → 雕纹结束结果弹窗（r2996）4 卡点击仅关闭；属性总览（r2994）无更换入口；r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）确认 `PopupBox_EquipageCarveReplace` 未加载、`PopupBox_EquipageCarveResult` 仅 4 chunks 且 `m_BtnChange` 只 SetVisible 无 OnClick 绑定/无 Replace 引用 → 入口不可达、未实现（协议 `{armId,propId,subsId}` 已确认）；详见 §CS Round 182；**Round 184（符文石获取途径线索 ⚠️）**：发现官方随机符文石箱 `ItemConfData` type=18：25041 稀有随机符文石箱（组 3000111）/25042 史诗（3000112）/25043 传说（3000113）/25046（3000115）——描述「可以随机获得稀有方形、圆形或者六边形符文石」；但奖励组 3000111–3000115 不在已解密 `RewardConfData_*` 分片 → 未实现，实机 25041「打开」→`178 seq=65 100108d1c301`→`ITEM_USE_UNSUPPORTED`+客户端「protoId: 178 errorCode: 1」（r3024）；若补齐奖励组/语义即可作为符文石游戏内获取途径；**Round 185（D16 精炼满链实机验收 ✅）**：服务端无改动（R173 `equip_arms.refining()`）；`Round173RefiningTests` +`test_refine_live_full_chain_all_211050_and_reset_round185` → **239→240 OK**。实机 2027-01-01 21:15–21:28（r3030–r3061；图 968–982 + 终图 983；测试档 `_save_r185_refine_test.json`）：百里剑 200050 余下 11 节点 302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵全部用 211050（`3674` seq=47,62,71,80,90,99,104,113,123,132,141，`body=10 08011206 10<costNum> 08eaf00c`）→ `Refining ok`+`3675`+`552`，211050 60→20，`curNodeId=1001/isFullRefining=True/15 节点`；满精炼后 `3674 seq=151` → `REFINING_FULL`+客户端「protoId: 3674 errorCode: 1」（r3049）存档不变；`3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660`+`552`（r3056 重置页培养消耗 42+1+1+1 碎片/100+20 材料、r3057 确认弹窗、r3058 重置成功 神兵→神兵），碎片 211050 20→62、211051/52/53 60→61、25034 2000→2100、25035 500→520，arm1 培养字段清空。刷新：r3055 详情「神兵/满」+神兵专属效果；r3060 重置后「寻常」+雕纹未解锁；图谱缓存需返回重进刷新（r3053 旧显示）⚠️。边界 ⚠️：前 4 节点 R173 实机、测试档注入；精炼属性未计入战斗数值（AOEPBIN 未还原）；重置返还公式自建/冷却未实现；成功弹窗无逐项返还明细；详见 §CS Round 185 | **Round 148–151 证据**：`analysis/r148_equip_weapon_survey_evidence.md`、`r149_equip_forge_evidence.md`、`r150_equip_craft_evidence.md`、`r151_arms_protocol_evidence.md`、`r14*/r15*_live_log*.txt`、图 663–697 |
| D17 | 英雄重置/技能重置/无损重置（1333/1334、1346/1347、1563/1564、1040/1041、1948/2936/1219/1905、5999/6000） | ⚠️ 部分实机 ✅ / 扩展协议仅单测 ⚠️（1333 四路径、1563 冷却、1040 洗点、5999 技能槽交换 实机；1346 实现+单测入口不可达；**R153 新增 1948/2936/1219/1905 服务端+单测，UI 入口未定位**） | **Round 110–132 实机**：1333（2056 券/2057 无损/免费冷却/帝国币自建）、1563 冷却三态、1040 洗点、1020 一键拆卸返还技能点、5999 交换当前/备用技能槽；1346 实现+单测（实机入口不可达）。**Round 153（D17 剩余）**：新增 `server/hero_reset_ext.py` + `game_logic` 路由（成功 552+空 S2C、失败不存盘）+ `proto_Hero` 51/52 下发：1948 兵种重置（soldierType/selectSoldierCnt+1/1h 冷却）、2936 先天能力重置（used→0、清天赋、resetTimes+1、1 天冷却）、1219 固有技能重置（等级→1、返还技能点；第三技能须空或 Lv≤1）、1905 装配技能重置（等级→1、返还技能点、保持装配）；`coinType` 不扣费仅记录（自建 ⚠️）。单测 188→191 OK。**未完成 ⚠️：4 协议 UI 入口未定位（仅单测）；1346 实机入口未达。** | **Round 153 证据**：`analysis/r153_hero_reset_ext_evidence.md`、`server/hero_reset_ext.py`、`Round153HeroResetExtTests`（本轮无新截图/实机日志，如实） |
| D18 | 传奇殿堂 / 传奇英杰 / 传说信物兑换（`Menu_AdvancedSkillHallofLegends`、`PopupBox_AdvancedHeroExchange`） | 功能 ✅ / 官方对照 ⚠️（拆分见 D18a、D18b；英杰池=官方 500「传奇英杰」type=8、2055券 1/5、featured 赵云 26、57 英杰、每日上限 200 已服务端强制(R142；R141 时仅客户端展示)；概率/保底/优先顺序自建；700 已移除、依赖 1379 热更） | **Round 101 口径纠正**：按 D8 口径拆分为 D18a（传说信物兑换 1804/1805，实机 ✅，R89）与 D18b（传奇英杰招募/激活：**功能实机 ✅ / 官方等价 ⚠️**，R99–R101 为自建 700 实机、**R141 已改官方 500「传奇英杰」**）；D18 行不再整行只写 ✅。详细证据见 D18a/D18b 行与 `analysis/d18_collector_evidence.md` §6–§7；图 326–330 | D18 总状态 **功能 ✅ / 官方对照 ⚠️**：英杰池=官方 500「传奇英杰」（type=8、名称传奇英杰、2055 券 1/5、featured 26 赵云、57 英杰；R141 已对齐并实机；700 已移除、依赖 1379 热更）；概率/保底/优先顺序自建；每日上限 200 已服务端强制（R142；R141 时仅客户端展示）；五连仅单测（客户端隐藏按钮）；英杰秘宝仅 +10 属性点；1812/1813 无 Lua 调用点仅单测；传奇/神策战技页签空；官方 500 行无 f39 → 规则/概率仍自建；**Round 141 官方英杰池 500 纠错/对齐（实机，图 558–559）**：官方 type=8 英杰池在 `pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin` row 500（id=500、type=8、name=传奇英杰、cost{3:1,4:5,5:2055}、f11=1000、f15=4997、f16=26、f18=10、f20=legend、f28=3、f36=200、f40=99999、f50=1026）；story-1004 表（115行）无该行 → 此前“官方无 type=8 池”为误判。R141 把官方 500 行原样并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（删自建 700），服务端 `YINGJIE_POOL_ID=500`、`POOL_GROUP[500]=1026`（featured 26 赵云）、`POOL_NAMES[500]=传奇英杰`、cost 2055 1/5、`YINGJIE_HERO_IDS`=官方 57 名（1–56+154）；实机页签「传奇英杰 可招募 5」+官方文案+「今日招募次数上限：200」，单抽 `RecruitHero pool=500 x1 … 2055×1 newHeroes=[154] 陆逊 5★ 英杰状态`（图559）。AOEPBIN 复核：APK 与设备缓存密文一致、需登录服务器凭证派生（HKDF），运行时内存扫描 12.9GB 无解密明文；`CollectorHeroConfData` 字段（id/portraitFrame/numProps/itemId/itemNum/cardId/skillPoints/videoPath/isCollect/…）为殿堂/激活配置、不含英杰池规则；D9 官方阈值/奖励仍 ⚠️。 |
| D18a | 传说信物兑换（传奇殿堂「招募券兑换」1804/1805） | ✅ | **Round 89 实机**：1804 `SacredExchangeCollectorHero_C2S` → 1805 `{1: ItemArray}`；8 个满阶传说信物（孙武信物 19014×7 + 曹操信物 19018×1）→ 扣 8 信物发传奇英杰招募券 2055×1 + 英雄重置券 2056×1 → 552+1805 → 客户端「恭喜获得」两券、重登保持（图 297–299/r1024–1026）；单测覆盖满阶校验/8 倍数/不足/空；测试资源为沙箱注入 `19014+5`（已标注）；规则来自客户端 SacredExchange 配置 | 测试资源为沙箱注入（已标注）；当前存档 2055 已于 R99 英杰招募消耗、2056×1 仍保留；无其它缺口 |
| D18b | 传奇英杰招募 / 英杰激活（英杰招募池 `HRPT_YingJieRecruit`、英杰视频、殿堂卡片、英杰秘宝） | 功能实机 ✅ / 官方等价 ⚠️（英杰池=官方 500「传奇英杰」type=8、名称传奇英杰、2055券 1/5、featured 赵云 26、57 英杰、每日上限 200 已服务端强制(R142；R141 时仅客户端展示)；概率/保底/优先顺序自建；700 已移除、依赖 1379 热更） | **Round 99 实机（历史；R141 已改官方 500）**：自建行 700（type=8、cost {3:1,4:5,5:2055}、field16=52 沿用 600 通过 CfgCheck）随 1379 热更下发；`前往招募` 自动选中「英杰招募」（图 326/r1161；官方 500 行 name=传奇英杰）；16:58:22 单抽 `492 pool=700 x1 spentItem 2055×1` → 493(41B)+552(7181B) → `PopupBox_NewHeroN`+`Menu_HeroLotteryVideo` → **r1163「获得英雄女帝 / 女帝已激活传奇英杰状态」**（图 327）；r1166 殿堂女帝去锁红星、陆逊/亚历山大仍锁（图 329）；16:59:32 重登保持（图 330/r1167）；存档 hero15{1 级,5★,attr_point 10,is_collector_hero:true}、2055 消耗、skill_points=310；未出现 1812。**Round 101 边界核实**：五连按钮在 `poolType==HRPT_YingJieRecruit` 时被客户端强制隐藏（L103-114）→ 实机无五连入口，五连仅协议级单测（5 券→5 抽/首抽女帝/5 位英杰激活）；`ActiveCollectorHero` 在 mem14/mem16 无 Lua 调用点 → 1812/1813 仅单测；英杰秘宝仅 +10 属性点 | **（历史 R99–R101；R141 已改官方 500）** 自建池 700 当时：id/type=8、优先未拥有顺序、单抽 1 券/五连 5 券、激活 +10 属性点均自建；`field16=52` 复用 600 的 scene/poster 辅助配置，池背景/海报沿用 600（万里江山）美术；官方 story-1004 replace 表无 type=8 池（**R141 更正**：官方 type=8 池在 story-65535 row 500「传奇英杰」）；R141 已对齐官方 500（type=8、2055 券 1/5、featured 26 赵云、57 英杰、移除 700、依赖 1379 热更）；概率/保底/优先顺序仍自建；每日上限 200 已服务端强制（R142）；五连仅单测（客户端隐藏按钮）；英杰秘宝伤害/治疗 +3%、受伤 -1% 未接入战斗公式（需官方配置/抓包）；传奇战技/神策战技页签配置为空；官方 ActiveCollectorHero 触发路径未发现/不依赖；D18b 官方等价 ⚠️；**Round 141 官方英杰池 500 纠错/对齐（实机，图 558–559）**：官方行在 story-65535 replace 表 row 500（id=500/type=8/name=传奇英杰/cost 2055 1/5/f16=26 赵云/f18=10/f36=200/f50=1026），story-1004 表无该行（原“官方无 type=8 池”误判）；`analysis/r141_patch_pool500_yingjie.py` 把官方 500 行原样并入 1379 热更表（删 700；新表 88664B md5 9301dd1d…，设备 overlay md5 一致）；服务端 `YINGJIE_POOL_ID=500`、featured 26、57 英杰名单（1–56+154；前20实机枚举优先+其余官方表序）；实机：干净档+2055×5 → 重进招募 1288(315B) → 页签「传奇英杰 可招募 5」/官方文案/今日上限 200 → 11:47:38 `492 body=17 38004001100120001808480008f4035000` → 日志 `RecruitHero pool=500 x1 … spentItem={'item_id':2055,'amount':1} newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154,1)]]` → 新英雄/视频页「获得英雄陆逊 / 陆逊已激活传奇英杰状态 / 英杰 5★」（图559/r2106）→ 存档 `extroByPool.500={gained1,total1,since0,pity0}`、2055 5→4、英雄 15→16、陆逊 `is_collector_hero=true/attr_point=10`、sp 1350→1360；552 池 500 `0/25、0/5、gained1、idx1`；11:48:19 重登保持；11:48:51 恢复干净档。边界：概率/保底/优先顺序仍自建（官方 500 行无 f39）；「今日上限 200」仅客户端展示、服务端未强制；依赖 1379 热更（story-1004 原表无 500 行）；五连入口客户端隐藏仅单测；前 20 优先顺序自建。AOEPBIN 复核：`AtlasRewardData`/`CollectorHeroConfData` 无明文缓存、需官方服务器凭证，运行内存扫描无解密明文；`CollectorHeroConfData` 不含英杰池字段（见 D9/R141 证据）。；**Round 142 英杰每日上限 200 服务端强制（实机，图 560–562）**：规则表新增 `daily_limits.500={daily_limit:200}`（row 500 f36=200；客户端「今日招募次数上限：200」）；`hero_recruit.DAILY_LIMITS` 派生；`recruit_hero` 按池每日计数 `hero_recruit.dailyLimitCounts[pool]={date,count}`（本地日期跨日归零；与 poolDaily 分开，上限池同步 poolDaily=当日计数使 552 `recruitLimit.dailyRecruitTimes` 对齐）；余量≤0 → 493 `RECRUIT_LIMIT` 不抽不扣；count>余量 → 截断（`daily_limit_stopped`）；492 日志加 `dailyStop/dailyUsed/dailyLimit`。单测 `test_yingjie_daily_limit_200_round142`（199→单抽第200次成功/再抽 RECRUIT_LIMIT；198+五连→只抽2扣2券；跨日归零；池600不受影响；552 dailyRecruitTimes=200；存档保持）170→171。实机：干净档+2055×5+`dailyLimitCounts.500={2026-12-29,199}` → 11:52:53 登录 → 11:53:19 单抽（第200次）→ 日志 `RecruitHero pool=500 x1 … newHeroes=[154] … dailyStop=False dailyUsed=200 dailyLimit=200`、存档 count=200/poolDaily.500=200/2055 5→4/英雄16/sp1360（图561/r2112 可招募4）→ 11:53:55 第201次 → 客户端仍发492 → `RecruitHero rejected pool=500 x0: RECRUIT_LIMIT`（493 38B）→ 客户端通用弹窗「protoId: 492 errorCode: 1」（图562/r2113），存档不变 → 11:54:23 重登保持（552 recruitLimit[500] dailyRecruitTimes=200/totalRecruitTimes=1/durationToFresh=43527）→ 11:54:52 恢复干净档。边界：客户端未本地化上限文案（通用错误）；按本地日历日；五连客户端隐藏仅单测；f40=99999 总上限未强制；跨日仅单测。 |

## E. 背包 / 道具 / 货币

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| E1 | 背包展示 userAttr.itemInfo(67)、道具数量同步 | ✅ | 实机 r140_a 等；单测 `test_hero_items_starup_stageup` | 背包容量/整理未做 |
| E2 | 帝国币/金币/铜币/专用招募券（接近无限） | ✅ | 实机 r140_0/r170_a：帝国币 999999999、金币 999999999、券 9999；`Player.__post_init__`；单测 | 沙盒设定 |
| E3 | 通用道具使用（经验书/礼包/自选箱/加速道具） | ⚠️（R97 货币类、R115 铜币道具与领主发展方略点数 实机；R100 训练加速服务端+单测，UI 入口被 C4 拦截；其余类型待做）；**R182 E3 道具扩展**：**资源道具（ItemConfData type=1/2/3/4，24 种 101–154 木材/食物/石头/黄金 ×6 档）实机 ✅**——背包选中 → 使用数量/使用 → 确认 → `178`→`ok (resource)`→552+179；实机 121×2 木材+20000→173万（`178 seq=106 08791002`）、122 食物→186万（`seq=131 087a1001`）、123 石头→193万（`seq=140 087b1001`）、124 黄金→171万（`seq=144 087c1001`）、114 黄金→172万（`seq=154 08721001`），HUD/存档一致；**建造加速（6020–6025）/科技加速（6002,6030–6035）服务端+单测已实现，但背包选中仅描述无「使用」按钮（r3005/r3006）→ 未实机 ⚠️**（与 R100 训练加速同客户端限制）；技能点道具 type=69（20000）无使用按钮未实现；治疗加速 6050–6055 需 C5 → 仍不支持 ⚠️（235 测试）；**R184 宝箱/补给（ItemConfData type=18 useType=1，15 种奖励组）实机 ✅**——`server/item_boxes.json`（analysis/r184_build_box_config.py 由 ItemConfData + RewardConfData_*.pbin 生成）+ `use_item` 宝箱分支（奖励 itemId∈RESOURCE_ITEM_REWARDS → resources stock += 每份×数量（clamp）；其它入背包；返回 reward-box）；实机：202 2级资源宝箱→`178 seq=50 100108ca01`→木220→225万/食288→293万/石295→300万；205 高级战功补给→`178 seq=56 100108cd01`→木/石/金各+70万；201×2 1级资源宝箱→`178 seq=72 100208c901`→木305万/食303万；100506 10万资源宝箱→`178 seq=81 1001089a9106`→木315/石380/金299万（r3021–r3028）；25041 稀有随机符文石箱→`178 seq=65 100108d1c301`→`ITEM_USE_UNSUPPORTED`+客户端「protoId: 178 errorCode: 1」（r3024）⚠️；15 种可开、11 种缺奖励组（25005–25008/25038–25040/25041/25042/25043/25046）⚠️（239 测试） | **Round 115 实机**：type=79 铜币道具（`COPPER_ITEM_REWARDS`：6681/6682/7007/7008/7009/7213/7215）背包「使用」→ `178 {id,number}` → `[552,179]` note=`use-item-copper-coin`：7008×2→铜币 +2000（29.7万→29.9万，图 397–398/r1582–r1583）、7213×1→+50000（→34.9万，图 399/r1585），存档 `coins['2']` 297513→349513、`resources['7'].stock` 同步（settle/重载镜像）、`items['7008']/['7213']`→0；type=80 领主发展方略点数（`LORD_SKILL_POINT_ITEMS`：2020 技术/2021 文化/2022 传承）：2020×19500 → `ok (lord-skill-point)`、`lord_skill_points.techSkillPoints=19500`；2021×19500 → `cultureSkillPoints=19500`；`_lord_info` 新增 `lordSkillInfo(3)`（techSkillPoints 6/cultureSkillPoints 7/focusSkillPoints 8）→ 发展方略 `Menu_NationalStgyMain` 顶栏 1.95万 / 文化页 0→1.95万（图 401–406/r1588–r1599）；基线未实现时 178 被拒、客户端弹“protoId: 178 errorCode: 1”（图 400/r1586）；单测 `test_use_item_178_copper_coin_items_consume_and_add_copper`、`test_use_item_178_lord_skill_point_items_add_points_and_emit_lord_skill_info`；证据 `analysis/e3_item_use_evidence.md` §7。**Round 97 实机**：`178 UseItem_C2S{1:id,2:number}` → `179 UseItem_S2C{1:id,2:number}` + 552；背包「1帝国币」×1095（16:29:08）→ `UseItem id=7003 number=1095 -> ok`，顶部帝国币 1000000999→1000002094、重登保持（图 318–320）；type=19 共 12 种。**Round 100**：`TRAIN_SPEEDUP_ITEMS`（type=11；6003/6040–6045）接入 178；单测 `test_use_item_178_training_speedup_reduces_queue_and_gathers`；实机训练加速×12 无“使用”按钮（图 332/r1185）、面板「加速」被每日额度守卫拦截（图 335/r1195）→ 仅单测。；**Round 182（E3 通用道具扩展·资源道具实机 ✅；建造/科技加速协议+单测 ⚠️）**：`server/player_data.py` +`RESOURCE_ITEM_REWARDS`（24 项→(资源key,每份量)）/`BUILD_SPEEDUP_ITEMS`（6020–6025）/`TECH_SPEEDUP_ITEMS`（6002,6030–6035），`use_item` 资源（`resources[key].stock += 每份×数量`，`resource_cap` clamp）/建造（build_queue 最早到期 `speed_up_ms +=`→`finish_due_queues`）/科技（castle_tech_queue→`advance_castle_tech`）分支；NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣。`test_protocol.py` +`test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**。实机 00:59–01:04（图 938–951）：r3003 1万木材×2 使用数量 2/2 → 确认 → `178 seq=106 08791002` → `UseItem id=121 number=2 -> ok (resource)` → 木材 171万→173万（r3004）；122/123/124/114 依次 → 食物186万/石头193万/黄金171万/172万（r3009–r3011）；注入队列自然到期 building7 10→11（`CityEventFinish queue=1`）、castle_tech{'101':2}（`CityEventFinish(castle-tech) queue=18`，r3001「升级中 00:01:31」）。未实机 ⚠️：6020 选中仅描述无使用按钮（r3005/r3006）；技能点 20000 无按钮（r3007）；6050 不支持；队列加速实机路径仍 454（B6）；详见 §CS Round 182；**Round 184（E3 宝箱/补给道具实机 ✅；11 种缺奖励组 ⚠️）**：`server/item_boxes.json`（15 宝箱：201–210、30001/30002、100506–100509；奖励组来自 RewardConfData_*.pbin）；`server/player_data.py` +`_BOX_CONFIG`/`load_box_config()` + `use_item` 宝箱分支；`test_protocol.py` +`EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。实机 2027-01-01 21:06–21:11（图 957–966；测试档 `_save_r184_box_test.json`）：202→木220→225万/食288→293万/石295→300万（`178 seq=50 body=5 100108ca01`）；205→木/石/金各+70万（`seq=56 100108cd01`）；25041 随机符文石箱→`ITEM_USE_UNSUPPORTED`+客户端错误弹窗（`seq=65 100108d1c301`，r3024）；201×2→木305万/食303万（`seq=72 100208c901`）；100506→木315/石380/金299万（`seq=81 1001089a9106`）；存档 resources 1=3152690/2=3037707/3=3806364/4=2999690、items 201/202/205/100506=0、25041=1。环境挂起约 2 天 20 小时（2027-01-01 21:06 恢复），服务端常驻 RSS 16.4/42.9MB、客户端自动重连成功、离线产出按 7200/h 结算（木 168→220万，r3019）。边界 ⚠️：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石获取途径）；资源类奖励直接入资源为自建（无「恭喜获得」明细弹窗）；useType=4 的 type=18 不支持；测试注入；详见 §CS Round 184 | 训练加速仅单测（C4 守卫）；建造/科技/治疗加速（6020–6025/6002,6030–6035/6050–6055）未实现；礼包/自选箱（type=18/87/98）未做；发展方略改良/重置未做（H11） |
| E4 | **E4 总**：信物兑换技能点 / 招募自动分解 / 手动分解技能卡 / DecomposeHeroSkill 1022-1023 / 自动进阶（拆分见 E4a–E4d） | **⚠️ 部分功能✅ / 未完成项⚠️**（E4a 信物兑换 实机✅；E4b 自动分解 实机✅；E4c 手动分解技能卡〔1211〕实机✅；**E4d 自动进阶 功能实机✅ / 官方对照⚠️（R131 实机：492 field9/10 → 493 field12；三星/四星单抽）**；1022/1023 仅协议+单测、未实机；E4b 连续招募 R169 诊断展示精锐池下弹窗/请求/汇总实机✅（默认展示入口不可达、自动停止仅单测 ⚠️）→ E4 总仍 ⚠️（1022/1023 未实机、官方对照⚠️）） | **Round 109 口径纠正（监督验收意见）**：E4 不再写笼统“✅ 功能实机”，按 D18 方式拆分为 E4a/E4b/E4c/E4d 四行（见下）；已实机：E4a（R104 信物兑换 1211/1212 + R109 全部放入 7 件批量一次分解）、E4b（R107 自动分解 492/493 + 502/552 设置持久化）、E4c（R108 技能卡→转换技能点走 1211；R109 批量）；R131 已补实机：E4d 自动进阶（492 field9/10 → 493 field12，三星/四星单抽；连续招募跳过仅单测）；仍未完成：1022/1023 无真实请求（客户端实机走 1211）、E4b 连续招募 R169 诊断展示精锐池下弹窗/请求/汇总实机✅（默认展示入口不可达、自动停止仅单测 ⚠️；见 §CS Round 169）、多卡 index 核对；E4d 的卡→信物等价 1 信物与 rewardId=0 为自建、官方连续招募/卡转换语义未抓包对照（官方对照 ⚠️）。证据 `analysis/e4_skillpoint_resolve_evidence.md`、`e4b_auto_decompose_evidence.md`、`e4c_manual_skill_card_resolve_evidence.md`、`e4_status_split_and_batch_resolve_evidence.md`；图 344–378 | **剩余项（正文列明）**：① E4d 自动进阶：R131 已实机（492 field9/10 → 493 field12；三星/四星单抽；图 505–510）；剩余：连续招募跳过仅单测、抽到卡/信物按 1 信物等价与 rewardId=0 为自建、官方连续招募/卡转换语义未抓包对照（官方对照 ⚠️）；② DecomposeHeroSkill 1022/1023 已实现但客户端已加载脚本未见调用（仅单测，未实机）；③ E4b：连续招募 continueRecruitNum 铜币不足自动停止未做；多卡（10 连）newDecomposeItems.index 未逐卡实机；货币不足不分解入包为自建规则（仅单测）；④ E4c：手动分解实机覆盖 q2×帝国币、q4×铜币、批量混合；其余品质×币种由同公式/单测覆盖；⑤ 官方 SacredObjectTransferSkillPointConfData（AOEPBIN）可解后校对 5*2^(q-1) 与帝国币 ×2 公式（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §CS Round 150） |
| E4a | 信物兑换技能点（1211 TransSacredObject2SkillPoint → 1212；背包信物/全部放入） | 功能实机 ✅ / 官方对照 ⚠️（技能点公式自建） | **Round 104 实机**：英雄页技能点「+」/背包→兑换技能点→`PopupBox_HeroSkillResolve`；铜币分解 22065×1 → -50 铜币 +80 技能点（310→390）；帝国币分解 22054×1 → -5 帝国币 +20 技能点（390→410）；重登保持（图 344–351）。**Round 109 实机（全部放入多件）**：7 件（22008×1、22001×2、19003×1、22054×1、22048×2）帝国币一次分解：可获得 290、双倍→580、成本 35 帝国币；`coin=15 count=7 cost=35 gain=580`，技能点 650→1230、帝国币 1000002079→1000002044、信物背包 0/800；高品确认+货币确认双弹窗（图 373–376）；表值：每枚 50 铜币/5 帝国币，q5=80/q4=40/q3=20/q2=10，帝国币 ×2 | 官方表（AOEPBIN）可解后校对公式；单件各品质组合由 R104/R109+单测覆盖 |
| E4b | 招募自动分解（492 field4/5 → 493 autoCost/decomposeNum/newDecomposeItems；502/552 设置持久化） | 功能实机 ✅ / 官方对照 ⚠️（货币消耗为官方 MiscConf 值 50/5；技能点公式自建） | **Round 107 实机**：铜币 q2 铁壁（+20 总/-50 铜，图 356）、q3 冲击（+30 总/-50 铜，图 357）；帝国币 q2 激怒（+20 分解、总 +30、-5 帝国币，图 359）；关闭自动分解→卡片入包（背包铁壁×1，图 360/362）；重登设置/货币保持（图 361）；另修 502→503 echo+552 settingInfo(45) 持久化（78/79 号领主设置） | 连续招募铜币不足自动停止（D10）；多卡（10 连）newDecomposeItems.index 逐卡未实机；货币不足不分解入包为自建规则（仅单测）；q4/q5 自动分解未实机（下拉仅 2/3 星） |
| E4c | 手动分解技能卡（背包技能卡→右侧「转换技能点」→1211 技能卡 2000n；含 1022/1023 DecomposeHeroSkill 协议实现） | 功能实机 ✅（1211 路径 R108）/ 官方对照 ⚠️；1022/1023 仅协议+单测、**未实机**（客户端实机走 1211） | **Round 108 实机**：修复前 1211 对技能卡 20059 报 `NOT_SACRED_OBJECT`（客户端弹 protoId:1211 errorCode:1，图 366）；`trans_sacred_to_skill_point` 品质 fallback 到 `SKILL_ITEM_QUALITY`（85 张）后：铁壁 q2×1 帝国币 → -5 帝国币 +20 技能点（580→600，图 367–368）；剑盾突击 q4×1 铜币（史诗确认，图 371）→ -50 铜币 +40 技能点（610→650，图 370–372）；卡从背包移除；另实现 1022→[552,1023]（只收技能卡；单测）；**Round 109** 全部放入批量 7 件一次 1211（含 19003 英雄信物；图 373–376） | 1022/1023 未取得真实请求（客户端已加载脚本未见调用；实机手动分解走 1211）；实机覆盖 q2×帝国币、q4×铜币、批量混合；q2×铜币、q3/q5、q4×帝国币由同公式/单测覆盖 |
| E4d | 自动进阶（`isBlueAutoStageUp` / `isPurpleAutoStageUp`，492 field9/10；设置 128/129） | **功能实机 ✅ / 官方对照 ⚠️**（自动进阶已接入 492 field9/10 与 493 field12；三星/四星单抽实机） | R107 已实机 502→503+552 持久化 128/129（自动进阶 3/4 星开关，默认 0=OFF）。**Round 131 实机（图 505–510）**：招募页「自动分解」下拉内「自动进阶 三星/四星」（HoverInfo 3 条规则：①自动进阶优先于自动分解；②升阶需 2 信物时消耗背包 1 个可用信物；③连续招募不生效；图 505/r1964、507/r1971）；`492` field9 `isBlueAutoStageUp`/field10 `isPurpleAutoStageUp`（实机 `...4801...5001`）→ 服务端 `apply_auto_stage_up`（在自动分解前；Q3/Q4 已学习技能；`need=SKILL_STAGE_SACRED_COST{2:1,3:1,4:2,5:2}`；抽到卡/信物按 1 信物等价、need=2 时抽 1 + 背包补 1；成功 stage+1、`skill_cost_sacred` 记账；`recruitType in (4,6)` 或 `continueRecruitNum>1` 跳过）→ `493` field12 `levelUpStageInfo{skillId,heroId,stageLevel,rewardId,stageCurLevel,index}`。实机：池 600 单抽 20053 锐锋 1→2 → 结果页「已进阶 1阶▶2阶」（图 508/r1973）；预置 stage3+背包 22053×1 → 「已进阶 3阶▶4阶」（图 509/r1978）；同开自动分解3星时 20049 进阶优先（`decomposeNum=0`）、再抽回落自动分解（−50 铜币/+20 技能点）。单测 `test_recruit_auto_stage_up_492_493`。证据 `analysis/r131_d10_auto_stage_up_evidence.md`、`analysis/r131_auto_stage_up_server_log.txt` | 剩余/自建（官方对照 ⚠️）：自动进阶对连续招募不生效仅单测（未见实机连续招募请求）；抽到技能卡/信物按 1 信物等价、`rewardId=0`、`heroId` 取首位装配英雄、未学习技能卡处理未抓包对照；`isBlue/PurpleAutoStageUp` 对应三星/四星取自 UI 勾选项 |
| E5 | 装备分解/锻造/熔火石 | ❌ | — | 未做（历史记录；R148：铁匠铺入口/资源已通、D16 仍待实现，见 §CS Round 148） |

## F. 邮件 / 战报 / 通知

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| F1 | 邮件列表/已读/领奖/一键读取/删除/收藏/页签 | ✅ | 实机截图 1–119；单测 | 复杂附件/过期/重要分组/其它页签未做 |
| F2 | 战报邮件（type=3）continueBattle 概览 | ✅ | 实机截图 1–119；单测 | 非真实战斗结果 |
| F3 | 战报详情/“详情对比”/MVP/兵力曲线/子报告 | ⚠️ | **Round 83（部队加成实机）**：`BattleReportTeamPerformance.buffers(6)` 下发 `BattleReportSoldierTypeBuffer`：我方剑士(101) 五项 BRBT（0.05/0.02/0.03/0.02/0.05）、敌方枪兵(102)（0.02/0.01/0.02/0.01/0.03）；实机 14:55:26 `846` → 先 `1471(604B)` 后 `847` → **图 269/r942：队伍加成·兵种 剑士 vs 枪兵；武力攻击 +5.0%/+2.0%、谋略攻击 +2.0%/+1.0%、武力防御 +3.0%/+2.0%、谋略防御 +2.0%/+1.0%、生命 +5.0%/+3.0%**；无 Lua 报错；百分比格式=value×100（r940 图 270 首轮 5.0→+500.0% 后改小数）。**自建标注**：兵种名来自真实 SoldierType(101/102)，五项数值为自建百分比（非官方战斗回放/非真实英雄属性加成），仅“队伍加成”组有数据。**Round 79** 技能详情真实技能（6 个真实技能+每技能统计；图 262；每技能伤害 12000/18000 自建并标注）；数据统计 30000/22000/8000/2000 仍自建；**Round 75** 英雄 孙武/曹操/腓力四世+reply error 清除（图 245/246） | 部队加成数值为自建百分比、仅队伍加成组；英雄/技能/装备加成组（heroInfo property/buffInfo/armsBuffInfo、weapon）未下发；展开箭头未验；技能/英雄伤害非真实回合回放；MVP/兵力曲线/多子报告/观战未做；G5 ⚠️（历史记录；R148：铁匠铺入口/资源已通、D16 仍待实现，见 §CS Round 148） |
| F4 | 红点/通知推送（内置 RedDot/RedPointPush） | ⚠️ | 部分空回复/通用 | 系统红点未做 |
| F5 | 跑马灯/公告/系统消息 | ✅（仅 Outside/世界场景 HUD） | **Round 96 实机**：登录后每 45s 心跳重发 `MarqueeNtf(551)`（GM simpleText 欢迎公告，repeatCnt=3/间隔 6s/2 分钟有效）；16:20:54 起在 Outside 场景顶部横幅滚动显示「欢迎来到重返帝国测试服！祝各位领主武运昌隆！」，点右侧 X 可关闭（图 314–317/z1、z3、r1107→r1108）；城市场景不显示（R95 图 310 + R96 r1104）；`NFUE_NoticeMarquee=197` 已解锁；新增 `test_heartbeat_resends_marquee_periodically_after_login`；证据 `analysis/f5_marquee_evidence.md` Round 96 | 城市场景（City 内景）无跑马灯 HUD；仅自建 GM simpleText 文本，配置型 MarqueeType 未用；周期 45s/内容为自建规则；F5 ✅（限 Outside/世界场景） |

## G. 世界地图 / 行军 / 战斗 / 资源地 / 名城

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| G1 | 世界地图场景/相机/实体（1 城+4 怪+48 资源地）、s1004 坐标/格子 | ✅ | 实机截图 123–125；`world.py`；单测 | 资源地等级数字/图标、部分 WET 实体未做 |
| G2 | 怪物实体（conf 12 Lv15 / 211 Lv30，move/behavior 组件） | ✅ | 实机截图 123–125；单测 | 当前镜头下怪物未明确辨认 |
| G3a | 近城打野闭环（`CFDG_HUNT_NEAR_CITY=1` 场景）：1342/1042→1043 搜索、点怪面板、出征面板、1326→1327、1182→1183→1028/994/1415/552 | ✅ | 实机 Round 51–53：出征面板正常（图 161）→1326→1327→1182 ChangeEntityAction→1183(march id 9700773874931)→1028 MonsterRewardNtf→994 delete→1415→552→奖励弹窗（图 165）→怪消失/铜币 +1500（图 166），无 Lua 报错；`hero_hunt.py` 31 项单测 + `test_change_entity_action_1182_hunt_settlement` | 仅近城测试场景；默认世界见 G3b；真实行军动画/战报属 G4/G5 |
| G3b | 默认世界（不设 `CFDG_HUNT_NEAR_CITY`）搜索/定位/找到怪物 + “当前最高可挑战”等级显示 + 完整击杀 + 重复测试可复现 | ✅ | **Round 61**：`1056 BatchGetGridPointInfo → 1057` 修复网格/等级数据，面板「当前最高可挑战：3级/30级」+滑条（图 181/183），`1042→1043(775B)` 定位 (1304,1337) 并弹怪详情/攻击（图 182/184）。**Round 63（完整击杀闭环）**：默认世界搜索后点「攻击」→ `1326→1327(81B forecast-monster)` → `Menu_MarchFloat` 出征面板（图 194：1 孙武队、行军 00:00:12、体力 15、优势明显）→ `PopupBox_MarchConfirm` 风险提示（图 195：我军 1,749 vs 敌军 1,500）→ `PopupBox_Common2_h` 舰船装配提醒（图 196）→「坚持出征」→ **11:19:22.379 1182 ChangeEntityAction**（actionType=2 target=9100000001 presetTeam=1）→ `HeroHunt WIN(1182) entity=9100000001 conf=211 Lv30 teamPower=17919/12000 heroes=[14,18,16] exp=600`（14/18 21→23、16 16→18）→ `1183(36B)` + `1028 MonsterRewardNtf`（2020×500/2021×500/7003×30 + 首胜 200/200/10）+ `994 delete 9100000001` + `1415(52,killed)` + `552` → `PopupBox_GetItem2` 奖励弹窗（图 197：首胜 10/30 帝国币、200/500 技术/文化点）→ 确认后 `PopupBox_GetItem2` 关闭、**怪物消失、铜币 21.6万→21.9万（+3000）**（图 198）。存档核验：2020/2021=1300、7003=55；`hunt_state` kills `{211:1}` / dead `9100000001`。全链路无 Lua 报错 | 真实行军动画/计时/路线/撤回与战报属 G4/G5（本链路为服务端即时结算）；`server/data/hunt_state.json` 清空 `{}` 后可重复首胜/击杀测试 |
| G3b-kill | 默认世界完整击杀（点怪→攻击→出征→1182→结算/奖励/怪消失，不设 `CFDG_HUNT_NEAR_CITY`） | ✅ | ~~**Round 63（旧即时结算流程，已被 Round 68 取代）**：11:18:27 默认世界搜索定位到 9100000001(Lv30/conf211)；11:18:45 `1326→1327`；11:19:22 `1182` → `HeroHunt WIN conf=211 Lv30 exp=600`；`1183/1028/994(delete)/1415/552` → `PopupBox_GetItem2` 奖励弹窗 → 确认后怪消失、铜币 +3000；存档 2020/2021=1300、7003=55、14/18=23 级、16=18 级（图 194–198，`analysis/g3b_evidence.md` Round 63）~~。**Round 68 起（现行行为）**：1182 先登记 12s 计时行军（`HeroMarch START(1182) march=9700773946101 cost=12s`）→ 仅回 `1183 march-started`；到达时刻 tick 才结算并推 `1028/994/1415/552` → 奖励弹窗 → 确认后怪消失、铜币 +3000；复验见图 219–225（`analysis/g4_evidence.md`）；Round 69 第二次计时打野再次复验（图 226/227，`analysis/d11_evidence.md`）。旧流程仅作历史，勿当现行 | 已闭环（现行=计时行军后结算）；真实行军实体/路线与战报见 G4/G5 |
| G4 | 真实行军（行军实体/计时/路线/撤回 533/回城） | ⚠️ | **Round 85（G4 回城/撤回实机入口边界：Android 模拟器入口不可达，不再空转）**：综合 R76–R85 实机+静态——多选/操控 HUD（`Hud_Common_Army` `m_TogSelect`/`m_BtnRecall`；`OnClickBtnRecall` 不在 mem8–mem12 已加载脚本）、右侧部队列表 `HudCommon_RightPanelArmyList`/`OutsideRightPanel('armyList')` 未出现、WorldBtnConfig 16 召回行（id 275 全部回城 funType 3 / id 206 快速召回 funType 831）不在自队按钮 funType 集、F/F2 快捷键在模拟器未启用（R80/R81）、`NFUE_TroopsRecall=140` 不充分（R78）→ **回城/撤回操作入口不可达（外部客户端/模拟器限制）**；撤回/回城服务端仅单测（1182 `EA_Return(7)`/`EA_Retreat(5)`+`cancel_marches`）；**Round 82（多选/召回 HUD 静态核查，仍 ⚠️）**：`Hud_Common_Army`（`m_TogSelect`/TogMulSelect、`m_BtnRecall`/OnClickBtnRecall、`m_BtnDeFensive`、`m_TogBlockEnemy`；监听 `ArmyMultiSelect` 与 EnterControlMode）；`m_BtnRecall` 可见性(0x48868ca2480) 在 Outside 且非奇迹/阵营战时 SetVisible(true)；`OnClickBtnRecall` 不在 mem8/mem10；右侧 `HudCommon_RightPanelArmyList`/`HudCommon_OutsideRightPanel`('armyList') 为部队列表；实机选中单队仍无多选/召回 HUD，入口未定位；撤回/回城仍仅单测（EA_Return(7)/EA_Retreat(5)+cancel_marches）。**Round 81**：KEYCODE_M 不开邮件 → 模拟器快捷键未启用（图 267）；**Round 80**：WorldBtnConfig 16 行召回配置（“全部回城” funType3/“快速召回” funType831）、ArmyReturn 仅快捷键、头盔点击无效、F 键无效；**Round 79**：60s 选中 r880 倒计时 00:00:23；**Round 78**：选中态/倒计时（图 259–261）；**Round 77**：tick 域修正+207 → 移动/路线/到达（图 253–258） | **已实机**：移动/路线/到达（253–258）、选中态/倒计时（259–261、264、266）。残留（G4 ⚠️）：~~回城/撤回实机入口~~（**Round 85 边界：Android 模拟器入口不可达**）、实机撤回/回城、回城动画、行军文案、982 其它 action、多路径点/弯道；116 项测试全绿 |
| G5 | 真实战斗/战报/CSBattleResult/观战/多队 | ⚠️ | `server/battle.py` 沙盒 + 战报概览（F2 ✅）；**Round 73：战报详情“详情对比”UI 实机打开（F3：846/847+1471，英雄配置/数据统计真实渲染，图 239/240）；Round 75：数据修复——英雄 孙武/曹操/腓力四世 不重复、1471 先于 847 清除 reply error、四页签可切换（图 245–248）**；打野计时行军后到达即时判胜（G4） | 真实战斗协议/CSBattleResult/回放/多队/观战未接；战报详情数据来自战斗模拟器（每英雄伤害为自建分配）；技能明细/部队加成数值未下发；MVP/兵力曲线/多子报告未做 |
| G6 | 资源地占领/采集/驻扎/放弃/资源点战斗 | ❌ | 48 资源地仅渲染 | 未实现协议 |
| G7 | 名城/关卡/中立城/联盟城/攻防 | ❌ | — | 未做 |
| G8 | 蛮族/营地/活动野怪/体力/次数限制 | ⚠️（打野体力消耗 100→85 / 存档+552 同步 / 体力不足客户端置灰拦截 / 怪物重生 300s 边界（4:57.5 仍无、5:13.3 已恢复）实机 ✅；消耗、恢复与刷新时长均为自建规则；购买体力/次数限制/营地活动怪/世界 Boss 未做） | **Round 125（刷新边界实机 + 口径更正）**：`respawn_at_ms = 击杀+300s` 为**自建规则**（`DEFAULT_RESPAWN_SEC=300`、`CFDG_HUNT_RESPAWN_SEC` 可覆盖）。第二轮（23:34:48 `1182`：`ENERGY spend=15 left=58`、`HeroMarch START power=32731`）→ **23:35:01.308 击杀**（`killed_at_ms=1798472101300`、`respawn_at_ms=1798472401300`）→ **kill+4:57.5**（23:39:58.791）`1043 (593B)`=**3 怪**（数据层 primary=9100000003、无 9100000001；图 467/r1799）→ **kill+5:13.3**（23:40:14.630）`1043 (776B)`=**4 怪**（primary=9100000001 恢复；图 468/r1800）；逐秒 4:59.999/5:00.000 边界仅单测（+299999ms/=300000ms）。客户端显示边界：复活后 1043 已含该怪但场景不自动重绘（图 469/r1794），需刷新视图/重进世界。**Round 123 实机**：服务端实现 `LordInfo.lordEnergyInfo(4)` 真实体力：上限 100（LordLvUpdateConfigData 列4 maxEnergy 全等级 100）；`lord_energy_now` 按 `lastEnergyIncTime` 锚点 360s/点恢复（自建；`GetEnergyOnePointCostSecond` 定义脚本不在 mem6–mem22）封顶 100、满体清锚点；`spend_lord_energy`/`add_lord_energy`；`_lord_info` 下发 energy 与 lastEnergyIncTime；`hero_hunt.monster_energy_cost=ceil(level/2)`（Lv15→8 与 R51 图151「攻击 8」一致、Lv30→15 与图 441/r1744 一致；`PlayerMarchConf.consumeEnergyNumber=5` 未采信并记录）；`game_logic` 1182/982 打野先扣体力（不足：1182 回 1183 ret=1 不发兵 / 982 回 983 error_code=1 INSUFFICIENT_ENERGY；行军未成立退款）。**实机（23:11–23:15；冷启动客户端 pid 12427；服务端 23:10 重启）**：23:11:56 `1042→1043 (775B)` 4 怪全活（9100000001 22:46:30 被杀、23:11:56 仅观察到已复活（刷新 300s 为自建；边界见 R125））→ 23:12:02 `1326→1327 (80B)` field2=30393.0 → `Menu_MarchFloat`（图 452/r1761：行军 00:00:12、消耗体力 15）→ 确定出征/强行出征/舰船提醒 → 23:12:40.766 `1182` → **`HeroHunt ENERGY spend=15 left=85 target=9100000001 conf=211`** → `HeroMarch START(1182) march=9700773877667 power=30393` → 存档 `lord_energy=85`、`lord_energy_inc_ms=1798470760766` → 23:12:53 `arrived won=True items={2020:500,2021:500,7003:30} copper=3000`（图 455/r1765 怪消失/铜币 35.9万；items 1500/1500/90；coins['2']=359328；kills {211:4}）。**体力不足实机**：停服改存档 energy=5 → 重启冷启动 → 23:14:58 `1042→1043 (592B)`（3 怪）→ 面板「攻击 15」**置灰**（图 453/r1767）→ 点攻击**无 1326、不弹 Menu_MarchFloat**（图 454/r1768）→ 客户端按服务端 energy 自行拦截。恢复速率实机未等满 6 分钟：数据层核对 inc+359999ms→85、+360000ms→86、+720000ms→87；单测 +1（148 项）。日志摘录 `analysis/r123_stamina_server_log.txt`；证据 `analysis/g8_stamina_evidence.md`。 | 未完成：体力购买（LordEnergyPurConfigData 10/20/30 档与 552 buyTimes/action 语义）；打野次数限制；营地/活动野怪/世界 Boss；恢复速率实机长等待验证（R124 已实机观察到 85→87 +2 点；长等待仍数据层+单测）；刷新 300s 为自建规则（边界已实机 4:57.5/5:13.3；逐秒 4:59.999/5:00.000 仅单测）；C4 训练加速仍 ❌；世界 Boss/名城等不变 |
| G9 | 世界聊天/标记/坐标跳转/搜索 | ❌ | 内城聊天回显已通 | 世界地图交互未做 |

## H. 任务 / 成就 / 活动 / 社交 / 商业化

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| H1 | 主线/章节任务（26 章） | ⚠️ | **Round 84（204/205 任务领奖修复实机）**：旧档 `status=3, reward=0` 误拒 → 修复后实机 15:01:28 点序章宝箱 `204 → 205(rewarded)+552`，弹“恭喜获得”4×5000（图 272/r952），任务面板推进“第1章 重整旗鼓”（图 273/r953），存档 reward=2/chapter=2/210010、钻石+20/银币+1000；重登保持（图 274/r954）；防重复单测；26 章“每章首项默认领奖”；任务栏/奖励/章节推进实机 | 真实条件链未做（自定义压缩条件）；第2章面板显示章节奖励预览、其领取入口/显示待复核 |
| H2 | 支线/日常/周常/委托/悬赏（BountyTask） | ❌ | — | 未做 |
| H3 | 成就/里程碑（成长里程碑 19 项；**R126 审计**：story-1004 覆盖表 MilestoneItemConfData_merge 合并 66 行（base 44+新增 22：17奇迹玩法/19联盟艇坞/20联盟奇迹…，基线 `server/milestone_item.json`）；MilestoneChallengeConfData_replace 16 行（base 19，删 3/改 16）、MilestoneOpenTimeConfData_replace 12（base 15）、AllianceMilestoneChallengeConfData_replace 15（base 18）、ZoneMilestoneChallengeConfData_replace 13（base 16）；当前 552 milestoneInfo 18 personal+16 alliance 为旧自建形状、未消费 MilestoneItem → H3 须按 replace 重建） | ⚠️ | userAttr.milestoneInfo(62) 已下发 19 条（Round 32.2）；MilestoneChallengeConfData 已读 | 里程碑 UI/领奖/进度未做未验；**Round 114 入口调查**：成长里程碑/天下大势 UI `Menu_Event_TXDS` 由 `UI/Hud_Common/HudCommonRTBtn/HudCommonRTBtn_TXDS`（`m_BtnTXDS→BtnTXDSOnClick→milestone:OpenMenuView`）打开，按钮显隐依赖赛季状态 `GSS_Open`/赛季结算时间/`milestoneOpenTimeConfData{balanceTime}` 与 `closeTime`（0x3b522f03800 L13-54）；主城 HUD 实机未见该按钮；`Menu_EmpireMileStone` 属回归系统（NFUE_ReturningPlayer）；682 MilestoneNtf（milestoneId=14/timeline 16/state=1）与 userAttr.milestoneInfo(62)（18+16 条、进度 0）已发；H3 仍未打开/未验，不伪造进度与领奖 |
| H4 | 活动中心/限时活动/签到/七日/战令/回归/节日 | ❌ | 顶部“活动/新君专属/尊享/商城”入口可见；**Round 93（实机勘查）**：「活动」→ `Menu_EventNew`（活动中心，图 305/r1060）与「新君专属」→ `PopupBox_EventList_UGUI`（图 306/r1062）均可打开但**内容空白**（无活动条目、无 Lua 报错、服务端无请求）；服务端仅热更过 HeroRecruitGeneralPool(1379)，未提供活动配置/列表 | 活动系统为数据驱动：需活动配置表与协议；当前无活动数据，不伪造活动/假按钮；H4 ❌ |
| H5 | 联盟（创建/加入/捐献/科技/帮助/集结/领地） | ❌ | 聊天 JoinChatGroup 有 | 未做 |
| H6 | 好友/社交/邮件社交/个人主页/访客 | ❌ | 君主信息可开（r130_a） | 未做 |
| H7 | 排行榜 | ⚠️ 部分实机 ✅ / 其余榜未实现 ⚠️（**R175 个人-势力值榜实机 ✅**：主城「排行榜」→`Menu_Rank`；506 `LordRankDetail 08341000`(rankId=52)→507+936 简报→“我的势力值 848915/全榜排名 1/洲排名 1/本地领主 九野 848915”（r2802/r2812）；单机沙盒仅本角色 1 条（无 NPC 假榜）；个人战功(57)/首占(59)/联盟榜(11/58/5) 空榜不伪造数据（r2813/r2816/r2817）；222 测试） | **Round 175（H7 排行榜个人势力值榜实机）**：`LordRankDetail_C2S(506) {1:rankId,2:province,3:extraQueryInfo,4:seasonFaction}` → `LordRankDetail_S2C(507) {1:rankId,2:selfRankInfo,3:rankInfoArray,4:selfProvinceRank}`；DetailRankInfo {1:rankValue,2:rankNo,3:profileType,4:uid,8:modifyTime}；`LordRankOverview(504)→505`；实机页签 rankId：个人-势力值 52、个人-战功 57、个人-首占 59(+resourceLv 5/6/8/9)、联盟-势力值 11、联盟-战功 58、联盟-战力 5；`game_logic.py` 新增 504/506：仅 1/52/54 返回本角色（rankValue=totalPower=p.power+发展方略加成、rankNo=1、selfProvinceRank=1、profileType=2、uid=self），其余仅 `{1:rankId}` 空榜；936→937“本地领主”简报沿用既有；实机 22:00:48 修复前 506→generic-empty→“我的势力值 0/未上榜/暂无数据”（r2800 对照）；22:05:22 `506 seq=26 body=4 08341000` → `LordRankDetail rankId=52 province=0 -> self rankNo=1 rankValue=848915 uid=7116277387 entries=1` → 507(69B)；`936 uids=[7116277387]`→937(67B) → 界面“个人势力值排行榜/我所属洲 九野/我的势力值 848915/全榜排名 1/洲排名 1/本地领主 九野 -- -- 848915”（r2802/r2812）；初版全榜自报导致联盟榜假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”（r2804）、首占占位行（r2808/r2811）、战功列填 848915（r2803）→ 修正空榜：首占 r2813“全服/我的占领最高等级 0 级/未上榜/尚无人占领该等级资源点”、个人战功 r2816“我的战功 0/暂无数据”（全榜排名 1 为客户端默认）、联盟 r2817“您还未加入联盟…/暂无数据”；单测 `Round175LeaderboardTests` +2 → 220→222 OK。未完成 ⚠️：单机无其他真实玩家→仅自身 1 条（无 NPC 假榜）；仅个人势力值类 1/52/54 有数据（rankValue=totalPower 自建口径）；战功/首占/联盟榜空榜（对应系统未实现）；官方统计口径/奖励/周榜总榜/洲筛选未还原；504 已实现+单测但实机流程只发 506/936；D16 本轮仅勘查未实现：雕纹 `PopupBox_EquipageCarveExchange`（r2797）→ 实抓 `3649 StartCurve 0801` → `Menu_EquipageCarve.currentCurve nil`（缺 3650 mapId+552 curveInfo）；符文石 `Menu_EquipageCameoMess`（r2801）可开、3678–3687 未实现；3607 ForgeArms 无 UI 调用方；详见 §CS Round 175 | 未做 |
| H8 | 商城/礼包/交易/拍卖/市集/充值入口 | ❌ | 顶部“商城”可见 | 未做（私服不接真实支付） |
| H9 | 新手引导/教学/红点/活动日历 | ⚠️ | 序章任务可领奖；复刻日历可开 | 教学/红点体系未做 |
| H10 | 短视频 / ShortInfo 短信息（`PopupBox_Video`、`NewBieFlow`、`SubscribeEntity`） | ✅（ShortInfo 仅本角色简报；视频为片头动画） | **Round 96 实机闭环**：① 1445/1446 实为 `NewBieFlow`（非 ShortInfo）——R94 回 `0a00` 触发协议不一致，现回显 id/state（25B/27B）客户端接受；② ShortInfo 为 `936 → 937`：回 `{1: SubscribeEntityArray{2: PlayerBriefData(本角色)}}`（937 67B；基线 16:15 空 937 触发 `PlayerAndAllianceShortInfoMgr.lua:126` nil 报错）；③ 16:20 开 `PopupBox_Video` 播放片头动画（图 312/r1100）、跳过进入 Outside 世界地图（图 313/r1102），logcat 无 ShortInfo/`Network rsp callback` 报错；图 311–313、证据 `analysis/h10_shortinfo_evidence.md` §6 | 残留：ShortInfo 只回本角色，其它玩家/联盟（alliances 空）无数据；`PopupBox_Video` 仅资源内置片头 CG（无视频列表/配置型视频）；`936 notSubscribe` 未实现取消语义（走 938 仍 generic-empty）；H10 ✅（上述边界） |
| H11 | 领主发展方略（技术改良/文化发展，`Menu_NationalStgyMain`；技术/文化点数与改良树 40 节点） | ⚠️（学习/互斥/前置/重置/产量结算/屯兵上限解锁训练/英雄理财铜币/50401+60401+60601 打野战力 实机 ✅；门槛=story-1004 合并表（R124 修正）；训练速度/战力展示/61001 仅服务端+单测；**60401/60601/61001 生效规则为自建规则、官方对照 ⚠️**；其余节点效果未接入） | **Round 124 实机（门槛收口）**：根因=客户端 story-1004 `LordSkillBaseConfigData_merge.pbin` 覆盖两树 tier5–10 的 unlockPoints → **13000/16000/19000/22000/25000/28000**（与树上标签 6000/10000/13000/16000、19000/22000/25000/28000 逐项一致，图 456–457/r1781、r1778、466/r1771）；`lord_skill_data.py` 40 节点 threshold 与 `LORD_SKILL_TIERS` 改为合并值（校验/`techLevel`/`cultureLevel` 同步）。**19500 点实机**：60501 深水捕捞（tier5=13000，260 `08d5d8031000` total=10，图 458/r1772）→ 60601 独立作战（tier6=16000，260 `08b9d9031000` total=11，图 459/r1776：单人出战时攻击 +10%）→ 50601 采集术（tier6，260 `08a98b031000` total=12，图 460/r1779）→ **50701 灌溉术（tier7=19000，260 `088d8c031000` total=13，图 461/r1782；R122 同点数被旧门槛 25000 误拒 POINTS_NOT_ENOUGH）**；tier8 50801 弹窗「**还差 2500 点数可以改良该技艺**」+「前往获取」→ `PopupBox_ItemGetWay` 点数获取（图 462–463/r1784–1785；22000−19500=2500，客户端拦截未发 260；服务端 50801 POINTS_NOT_ENOUGH 单测覆盖）；存档 learned 13 节点（tech 50101/50201/50301/50401/50501/50601/50701 + culture 60102/60201/60301/60401/60501/60601）；**60601 战力实机**：1327 field2=**32731.0**、1182 `HeroMarch START power=32731`（=23379×1.4；图 464/r1788；23:26:30，23:26:42 arrived won=True，图 465/r1792；items 2000/2000/120，coins['2']=362425，kills {211:5}）；单测 149（旧断言 cultureLevel 5→7；新增 `test_lord_skill_thresholds_story_merge_tiers_and_boundaries`）；证据 `analysis/r124_lordskill_threshold_evidence.md`。**Round 122 实机**：学 **50501 采石术**（tier5，260 `08c58a031000`，total=8，图 439/r1733：每小时石头产量 +8000、战力 +1000；`build_resource_attr` 石头 eff 360→760=15200/时、`settle_resources` 253.3/分 vs 木金 120/分）→ 学 **60401 背水一战**（culture tier4，260 `08f1d7031000`，total=9，图 440/r1737：不处于保护状态时攻击 +10%、战力 +1000）；50701 灌溉术弹窗「改良技术→确定」被服务端按门槛 25000 拒绝 `POINTS_NOT_ENOUGH`（图 438/r1729，客户端显示 `protoId: 260 errorCode: 1`）；`effective_attack_power` 扩为 `team_power × (1 + 50401+60401+60601+61001 攻击加成之和)`（防御类/组队 60602/资源点 50101 不接线）；**实机打野链路打通**（冷启动→世界→视频自动结束→放大镜→搜索→自动弹出「稀有蛮族 0/5＋攻击 15」图 441/r1744、447/r1753→攻击 1343,281→1326/1327→`Menu_MarchFloat` 图 442/r1745、448/r1757→出征 1636,980→确定出征 719,808→强行出征 719,800→坚持出征 719,787→1182→12s 后到点结算）；**A/B 实机**：R121 代码 1327 field2=**28055.0**、`HeroMarch START(1182) power=28055`（=23379×1.2，22:40:05，22:40:18 won）→ R122 代码 1327=**30393.0**、`HeroMarch START power=30393`（=23379×1.3，22:46:18，22:46:30 won；图 443–450/r1746–r1760）；单测 +1（147 项）；**界面门槛显示差异**：树标签 tier5/6 显示 13000/16000（配置 field16=15000/20000）、tier7/8/9 显示 19000/22000/25000（配置 25000/30000/40000），待查（图 451/r1732）。**Round 121 实机**：学 50301 安抚（260 `100008fd8803`，层 3，total=6）→ 50401 野性呼唤（图 434/r1704：攻打野外蛮族时攻击 +20%、战斗力 +1000；260 `100008e18903`，learned total=7，存档 7 节点）；`hero_hunt.effective_attack_power` = 队伍战力×(1+attr20800) 接入 `resolve_hunt`/1327 预估/行军 teamPower（50402 不接线）；单测 +1（146 项）；实机打野未成：进世界→搜索（图 435/r1709“当前最高可挑战 30级”）→1042 聚焦 3 级怪（图 436/r1712）→点怪未发 990 详情（无 CS/UIName/Lua 报错）→无 1326/1327/1182 战力对照；**HUD 产量定论**：存档食物 rate 360→400 后服务端发 eff=800、结算 16000/时，冷启动 HUD 仍 +7200（图 437/r1700）→ “+N/h” 纯客户端本地计算（不读 efficiencyPerSec/buffer）；已恢复 rate=360。**Round 119 实机**：学 60201 战时急救（260 `08a9d6031000`，层 2）→ 60301 英雄理财（260 `088dd7031000`，图 428–430/r1682、r1684、r1685）；`lord_skill_copper_hour_bonus`（attr1324 +30×已招募英雄数）接入铜币产量；存档 tick 对账 54.36s 铜币 +6.357 → **≈421/小时** = 1+30×14 英雄（精确吻合）；60302 内政理财（内政官未实现）不加成；单测 +1（145 项）；证据 `analysis/h11_national_strategy_evidence.md` §10。**Round 118 实机（20:41–21:12 续）**：训练面板入口=冷启动→剑士营(1000,625)→建筑面板（图 422/r1660）→训练(1307,554)→`Menu_SoldierTraining`；基线“士兵总数已达当前屯兵上限：6000”+「提升屯兵上限」（图 423/r1661）；学 60102 空间管理（260 `08c6d5031000`，图 424/r1663）后仅发 3012=7000 面板仍 6000（图 425/r1674）→ **根因：屯兵上限文案绑定 buffer 1253（累积士兵上限）**；`_client_buffer_cache` 增 `buffer_is_cleared(4001)=true` 并把 attr3012 加成同额加 1253（6000→7000）→ 冷启动面板解锁：数量 1000/消耗 10万/「01:23:20 训练」（图 426/r1675）→ `155 10e80718072000280008abce9430` → `SoldierTraining queued queue=5 building=7 soldier=101001003 number=1000 cost={2: 100000} single_ms=5000`（食物 1528814→1428814，主城「训练中 01:23:02」图 427/r1677）。**HUD 产量根因**：`Pan_TopNCommonL 0x3b5207b5480` 汇总 `resources[].efficiencyPerSec`；`PlayerResCtrl 0x3b51cd82780` 城内输出=`commonEfficiency+efficiencyPerSec×GetPeasantWorkCnt+buildingEfficiency+raidResourceLandEfficiency`（铜币走 GetCopperEfficiencyPerSec_City，城外走 0x3b51cd82800）；服务端发 760 且结算 15200/时后 HUD 仍 +7200（含 4003 清缓存），待续。**Round 117**：效果接入（3000 训练速度/3012 屯兵上限/1089–1092 产量 8000 时/power+1000）；实机 50201 农耕（260 `089988031000`）存档 tick 对账食物 ≈15200/时 vs 其余 ≈7200/时（图 419–421/r1651、r1652、r1655）。**Round 116**：260→261 学习（60101/60201/60102/50101，同级互斥/跨层前置）、256→257 重置（200 帝国币）、`skillTreeGroup_is_cleared(4005)` 修复（图 407–418）。**Round 115**：入口与点数展示（图 403–406）。证据 `analysis/h11_national_strategy_evidence.md`（§1–§9）。 | HUD “+N/h” 文案为客户端本地计算（R121 定论，不随 eff 变）；60101 训练速度（+10%→4545ms）因与 60102 同级互斥且兵力满 6000 无法实机 A/B（仅单测）；**60401/60601/61001 生效口径为自建规则（官方对照 ⚠️）**：60401「本服无免战系统→城池恒不处于免战→生效」、60601「本服打野为单人出征→生效」、61001「通用士兵攻击」；61001 需 tier10=28000 点当前不可学（仅单测）；60601 已实机（32731，见上）；战斗力 +1000 的 UI 展示位未定位；其余节点 attr 未接入（20600/20630 资源点攻防、20830/21230/20230/20430 防御、20400 组队、3100 治疗速度、1325 内政理财、1321/1322/1326/1327 采集捕鱼、1062/1063/1064/1065 资源点产量、1072 全产量%、1257/19000/4009/3307/3106/3107/11000018/11000019 等）；界面门槛显示与 story-1004 合并表/服务端一致（R124 收口；基础表 field16 为未合并旧值）；`isFull` 语义未知；techLevel/cultureLevel 自建；focus 树未做 |

## I. 技术质量 / 长期可玩

| # | 项目 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| I1 | 自动化回归测试 | ✅ | 停止编辑后 `run-tests.cmd`（干净环境，不设 `CFDG_HUNT_NEAR_CITY`/`CFDG_MONSTER_MAX_LEVEL`/`CFDG_SEASON_PACKAGE_SELECT`）→ **Ran 154 tests … OK / All tests passed.**；`python -m unittest discover -s server\tests` 同样 **154 项 OK**（Round 129 新增 `test_hero_exp_curve_migration_and_levelups`（并更新 D11/打野用例）；Round 128 新增 `test_one_click_level_up_4739`；Round 127 新增 `test_d13_hero_star_up_surmount_compose_combine`（246 将印优先/490/1031/244/1004）；Round 126 新增 `test_story1004_override_alignment`；Round 125 新增 `test_hunt_respawn_boundary_300s_search_recommend`；Round 124 更新 `test_lord_skill_260_learn_tree_exclusivity_and_lord_skill_info`（19500 点 cultureLevel 5→7）+ 新增 `test_lord_skill_thresholds_story_merge_tiers_and_boundaries`；Round 123 新增 `test_lord_energy_spend_recover_and_march_deduction`；Round 122 新增 `test_lord_skill_more_attack_nodes_boost_hunt_power`；Round 121 新增 `test_lord_skill_50401_brute_attack_boosts_hunt_power`；Round 120 无净变更；Round 119 新增 `test_lord_skill_finance_60301_copper_production`；Round 117 新增效果用例、R118 更新 1253 断言；Round 116 新增 2 项；Round 115 新增 2 项） | 每轮保持全绿 |

| I2 | 实机可复现证据（截图/日志/抓包） | ✅ | `docs/screenshots/` 1–146；`server/logs/`；官方抓包 `analysis/official_*` | 每轮补；局部缺口见对应行 |
| I3 | 文档/对照表/缺口报告同步 | ✅ | README §1–§100；update-record-plan §1–§125；blockers-report；本清单 A–CS；`analysis/h11_national_strategy_evidence.md`（R115–R122：配置/协议/实现/实机/效果接入/训练面板/理财/50401+60401 打野 A/B/50501 产量/HUD 定论）、`analysis/r122_hunt_power_ab_server_log.txt`（R122 打野 A/B 日志摘录）、`analysis/g8_stamina_evidence.md`（R123 体力）、`analysis/r123_stamina_server_log.txt`（R123 体力实机日志摘录）、`analysis/r124_lordskill_threshold_evidence.md`（R124 门槛根因/修正/实机）、`analysis/r124_threshold_server_log.txt`（R124 实机日志摘录）、`analysis/r125_respawn_boundary_server_log.txt`（R125 刷新边界实机日志摘录）、`analysis/r126_story1004_audit.md`（R126 story-1004 覆盖表对齐审计）、`analysis/audit_story1004.py`（审计脚本）、`analysis/c4_training_speedup_evidence.md`（R100/R120）、`analysis/e3_item_use_evidence.md`（R97/R100/R115 §7）、`analysis/d17_hero_reset_evidence.md`（R110–R114）、`analysis/e4_status_split_and_batch_resolve_evidence.md`（R109）、`analysis/e4c_manual_skill_card_resolve_evidence.md`（R108）、`analysis/e4b_auto_decompose_evidence.md`（R107）、`analysis/d8c_probability_evidence.md`（R105–R106）、`analysis/e4_skillpoint_resolve_evidence.md`（R104）、`analysis/d9_herocollect_evidence.md`（R103）、`analysis/d7_evidence.md`、`analysis/g4_evidence.md`、`analysis/d11_evidence.md`、`analysis/d12_skill_upgrade_evidence.md`、`analysis/d13_star_up_evidence.md`、`analysis/legend_hall_evidence.md`、`analysis/star_up_refresh_evidence.md`、`analysis/legend_hall_exchange_evidence.md`、`analysis/event_center_recon.md`、`analysis/h10_shortinfo_evidence.md` |

| I4 | 客户端资源完整性（头像/模型/图标/场景） | ⚠️ | 头像/技能/天赋图标+英雄模型+16 场景已补（225 文件/820MB，图 132）；玩家头像恢复 | 招募演出视频 heroCompose_*.mp4、`icon_n_heroskill` bundle 未推 |
| I5 | 稳定性/长时间运行/内存/存档损坏恢复 | ⚠️（**R183 存档损坏自动回滚 `.bak` + 原子写/fsync 实机 ✅**；长稳仅分钟级采样 ⚠️） | 单测/多轮重启稳定；player-42 旧档损坏自动备份；**Round 183**：`PlayerStore` `.bak` 轮转（仅合法旧主档入备份）+ 损坏隔离（`corrupt-<ms>.json`）+ `.bak` 自动回滚 + 主档缺失从 `.bak` 恢复 + `utf-8-sig` BOM 容忍 + `.tmp`/`fsync`/`os.replace` 原子写；实机 3 次人为损坏（BOM 40B / 截断 54B / 截断 45B）均隔离并从 `.bak` 回滚到 15 英雄干净态、主档重写合法，Login+552 正常（r3014–r3016）；30s 空闲 RSS 58.6→58.5MB；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0、客户端重连成功；收尾主档与 `.bak` 均 15222B 干净档（r3017） | 长稳验收（小时/天级与内存曲线）未做 ⚠️；短时采样见 §CS Round 183 |
| I6 | 数据驱动/可配置/无硬编码假数据 | ⚠️（R133：官方 552 extroInfo 语义/默认值已消费（`_pity_cycle` 橙 25/池 4=50、紫 5；before/next 由 since 派生）；R132：`CombatHeroSkillConf_24_merge` 已消费（12 技能 JSON/描述渲染/5 技能真实战斗系数，7 技能 data-only）；D12 费用按品质 Q2–Q5（UI 拟合，后段外推）；R131：自动进阶规则取自客户端 HoverInfo 原文+道具说明（升阶/消耗复用 1026；493 `levelUpStageInfo` 已由实机结果页「已进阶 X阶▶Y阶」验证）；R130：D12 费用与 D17 一键拆卸返还按实机 UI 读数还原（`HERO_SKILL_LEVEL_POINTS` 可配置；`HeroSkillQualityConf`/`HeroTalentConfData` 为 AOEPBIN 未解，其它品质/8–10 外推 ⚠️；oneKey 100% 返还由弹窗文案+实机数字得出、未建模新手期）；R129：HeroLvConfigData 已消费（合并 expNeed 累计曲线 Lv1–50 + 旧档迁移；实机 30级 0/220000、10级 0/6000）；R127：英雄道具表/合成表由 ItemConfData/CombineItemConf 生成 `server/hero_items.json`（信物 158/将印 46/英雄卡 159）与 `server/combine_items.json`（1008 行）；R126 story-1004 覆盖表审计：建筑升级/城堡科技/兵种训练/招募池/抽卡奖励 已用合并/replace 值 实机+脚本核对 ✅；HeroLv 已消费（R129）/Milestone 基线入库；概率/消耗/经验值等仍沙盒自建） | **Round 126 审计**（`analysis/r126_story1004_audit.md`）：拉取 story-1004 217 文件逐表 diff；已对齐：CityBuildingLevelUpConfData（building_levelup.json 已叠加 `_merge`，427/427 行失配 0；实机 TC 升级面板 90万×3/繁荣度 118,050/220,000 = 合并值）、CastleTechConfData（`_replace`→castle_tech.json）、SoldierConf（无覆盖→soldier_train.json）、HeroRecruitTotalPool_1（奖励 55/55）、HeroRecruitGeneralPool（POOL_NAMES 21/21；hotfix=replace+{201,202,203,500}（R141 前 700））、RecruitPoolPackageConfig（hotfix==replace）；消费字段无差异：MonsterUnitConf（12/211 level/soldiers/rewardGroup 未变）、CityBuildingBasic（仅文本）；未消费/仅文本：HeroLotteryPreview、HeroRecommend_1、HeroRecruitMiscConf、BaseHeroRecruitPool、HeroOpenConf、GeneralRecruitController_1、BuildingPowerConf、InnerResourceLandConfData、CombatHeroSkillConf_24、MonsterHurtRewardGroupConfData；自建偏差：HeroLvConfigData（flat 300/cap30，未消费；基线 server/hero_lv.json）；H3 基线：MilestoneItem 合并 66 行（server/milestone_item.json）+ MilestoneChallenge/OpenTime/Alliance/Zone replace 16/12/15/13 行。 | 遗留：HeroLvConfig 未接（自建 flat 300）；H3 里程碑未实现（里程碑条件表 replace 16/12/15/13 与 552 milestoneInfo 旧 18/16 形状待 H3）；CombatHeroSkillConf 未消费（12 技能 diff）；MonsterUnit f6 语义未定；HeroRecruitGeneralConfig 177 新组未逐一验证；CombatHeroSkillConf_replace/_1_merge 未拆解；story-1004 其余 200+ 表（联盟/活动/任务/商城等）后续逐项审计；**Round 132**：`CombatHeroSkillConf_24_merge` 已消费——`analysis/gen_combat_hero_skill_merge.py` 生成 `server/data/combat_hero_skill_merge.json`（12 技能/描述模板/f7 效果条目/f17 参数块/与 base 差异）；`server/hero_skill_merge.py` 渲染描述（公式 value(L)=field2+field8+field3×L，百分比×100，`%.2f`；与客户端 Lv1/Lv10 读数一致：200256 27.75%▶30.00%/10级 48.00%、200263 92.50%▶100.00%/160.00%、200264 92.50%▶100.00%、200269 86.00%▶93.00%/149.00%、200300 61.00%▶66.00%/106.00%）；`server/hero_skill_kits.py` 5 个直接伤害/额外普攻技能按 merge 参数建真实 `battle.Skill`（其余 7 个 data-only，不伪造）；`sim_battle --merge-compare` 同种子对照 defender_win→attacker_win；`hero_skill_cost` 按品质（Q2–Q5 基数+档位系数，来自 UI 拟合）。`HeroSkillQualityConf`/`HeroTalentConfData` 仍 AOEPBIN；战报邮件/详情技能统计仍为自建分配（真实行军战斗未接） |

## J. 下一批优先队列（按影响排序）

1. **G3a 近城打野闭环**（已完成；G3b 默认世界与 D14 背包 UI 截图待补）：先静态反查 `SearchMapEntity 1042/1043`、`ForecastAutoFightMonster 2039/2051`、`CreateMarch 159/161` 与 990/1326/982 的真实使用；在世界地图/搜索面板捕获真实 C2S；再完成点怪→990 详情→1326 预览→982 出征→奖励/经验→怪物消失→回城，并验证英雄升级。
2. **D7 赛季卡包收尾**：选池弹窗确定（2644/2645 实机）、高级招募 2000/5 连与 10 连 featured 实机、剩余次数计数语义对齐。
3. **D8 奖池预览**：继续定位 `milestoneInfo` 真实来源（走官方只读抓包对照/解 `.tba` 字符串，不再盲塞字段）；同时查 **D9 招募豪礼 netInfo**。
4. **D11/D12 英雄升级/技能等级升级入口**：打野经验→英雄面板等级/经验条变化→升级；技能等级“升级”按钮实机。
5. **G4/G5 真实行军与战斗/战报**：打野若卡行军/战报，补 `BattleFinishNtf`/`BattleReport`/行军实体；再接资源地战斗。
6. **G6 资源地占领/采集** + 内城资源产出链路；**H1 任务真实条件链**；**C5 伤兵/治疗**；**F3 战报详情**。
7. **D12/D13/D15/D16 英雄成长扩展**（技能等级 UI/一键升星/升红/天赋/装备）。
8. 按 §O 完整玩法模式清单推进：新手战役/帝国军演/失落遗迹/海岛探索/巴别塔/全境远征/锋线护送/塔防、云游/市集/拍卖、帝国报纸、飞艇、观战、集结/攻城/迁城/驻防；联盟/社交/排行/商城（H4–H8）。
9. 每轮收尾：停止编辑后重跑 `run-tests.cmd` 给最终全绿结果 + 更新文档 + commit/push；不提前 complete。

## N. 客户端可见入口盘点表（HUD / 面板）

> 口径：入口名以实机截图/日志看到为准；“预期协议/状态”为进入后应走的协议与应有服务端效果；
> 状态只用 ✅ 实机闭环、🧪 仅单测/协议、⚠️ 部分、❌ 未实现或入口不可用。最终以“所有入口都能真实进入并产生服务端效果”为准。

| 入口 | 位置/预期协议·状态 | 当前状态 | 实机证据/备注 |
|---|---|---|---|
| 世界地图 | 内城左下大按钮；场景/实体同步 → 打野 990/1326/982（或 159/1042/2039） | ⚠️ | 可进世界地图；**主城旁可见普通蛮族并可点击**（图 150，临时 `CFDG_HUNT_NEAR_CITY=1` 场景）；点怪弹怪物面板（图 151）；点攻击开出征面板（图 152）但队伍 cfg nil/出征无 C2S |
| 招募（英雄招募） | 内城右下；1287/1288/492/493/2644/2645 | ⚠️ | 17 活动池+抽卡（图 136–138）✅；赛季卡包入口/免费抽/398 实扣（图 142–145）已通；选池确定、高级招募 2000/10 连、计数语义未闭环（D7）（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149） |
| 英雄 | 底部“英雄”；heroInfo/1478/1479/246/1026/1006 | ✅/⚠️ | 列表/详情、升星、技能升阶、属性加点实机（图 128/129/132）；**Round 85**：底栏“技能”技能管理界面修复（1743→1744，图 276）、技能详情/升阶弹窗可开（图 277–278）；升级/技能等级升级按钮入口未定位（D11/D12） |
| 编队 | 底部“编队”；1423 预设队伍 | ✅ | 编队/出征面板选队（图 141/153）；自动补兵等扩展未做 |
| 技能 | 底部“技能”；1018/1020/1842 | ⚠️ | 装配可、第三槽显示“+”未生效（D5）；英雄页顶部技能点「+」→ `PopupBox_HeroSkillResolve` 兑换技能点 1211/1212 实机 ✅（R104，E4a：铜币/帝国币分解、技能点与背包刷新、重登保持，图 344–351） |
| 联盟 | 底部“联盟”；联盟全协议 | ❌ | 仅入口可见；聊天 JoinChatGroup 有，联盟系统未实现（H5） |
| 议政厅 | 底部“议政厅”；建筑 141/142/143/144 等 | ✅ | 建筑升级/新建/预约/加速实机（图 1–119）；拆除未做（B4） |
| 邮件 | 左侧信封；邮件列表/战报 | ✅/⚠️ | 列表/领奖/战报概览实机；详情对比/MVP 未做（F3） |
| 序章/章节任务 | 左侧任务面板；主线/领奖 | ⚠️ | 可领奖/推进（图 213 序章）；真实条件链未接（H1） |
| 特权 / 社区 / 尊享 / 攻略 | 顶部左侧四个入口 | ❌ | 截图可见，未进入验证、无对应实现（H4/H8/其它） |
| 活动 / 新君专属 / 商城 | 顶部右侧三个入口 | ❌ | 截图可见；活动中心/商城/新君活动未实现（H4/H8） |
| 复刻日历 | 招募页左下；复刻池/自选池 | ⚠️（R152：弹窗+6 卡（411/412/413/511/512/513）+奖池预览（1338→1337）+奖池推荐 `PopupBox_LotteryPoster` 可开；海报内容偏暗待核实、复刻选池/复刻抽卡未做；R155：卡片本体点击无反应/无 C2S、海报深色模糊待定位；R157：奖池推荐为视频海报，补推 heroCompose_57.mp4+重建索引后视频播放成功；R158：第2/3页视频 story_05/heroCompose_59/60 补推+重建索引后均可实机播放；**R167**：复刻池 512 决胜千里在招募页限时列表可直接抽卡（“无抽卡入口”仅指复刻日历弹窗内；200 测试）；**R168**：其余 5 个复刻池 411/412/413/511/513 补入 1288 展示并逐一实机抽卡（203 测试）） | **Round 152 实机**：`PopupBox_ReplicaCalendar` 由官方 `RecruitTimeLinePreview` 驱动（row1 [511,512,513] 绝对档期、row2 [411,412,413] 相对档期）；热更表 138→142 行补齐 411/413/511/513（官方 65535 原始行）→ 缺失卡「奖池推荐」`lotteryCfg nil` 修复、`PopupBox_LotteryPoster` 打开（r2424/r2426）；「奖池预览」1338→1337 pool 511 正常（r2419）；详见 §CS Round 152 |；R155 复核：6 卡可显示、点卡片无反应、奖池推荐 Poster 深色模糊（无资源报错日志）；R157：PopupBox_LotteryPoster 为视频海报（点播放→Menu_HeroLotteryVideo 请求 heroCompose_57.mp4）；补推 puffer0/video/heroCompose_57.mp4 到设备 res/main/video + 删 MainResIndexCache 冷启动 → 视频播放成功（r2453）；R158：第2页（运昌隆!，播放键 (1245,594)）请求 story_05/heroCompose_59.mp4、第3页（欢迎来到重返帝国测试服!，播放键 (1108,562)）请求 story_05/heroCompose_60.mp4；补推 puffer0/video/story_05（58/59/60）+删 MainResIndexCache 冷启动 → 两页视频均播放成功（r2463/r2470），第3页继续→秦良玉英雄详情（r2471a）；R167：复刻日历弹窗内仍无选池/抽卡入口（R155 结论保持），但复刻池 512「决胜千里」作为限时池列于招募页可直接抽取（492 pool=512→493+552：-198 帝国币/技能点+10/保底 10→9 重登保持，r2565–r2569）；R168：411 争锋集结1/412 四海月明/413 机算无遗/511 争锋集结2/513 照夜明玉 作为限时复刻池列于招募页并逐一实机抽取成功（492→493+552，各扣 198 帝国币/技能点+10/poolTotal 各=1，r2573–r2602）；复刻日历弹窗内仍无选池/抽卡入口（保持）
| 招募豪礼 | 招募页左下宝箱；Menu_HeroCollect | 功能实机 ✅ / 官方对照 ⚠️ | R103：补 heroInfo.atlasTask(21) 17 行后页面正常；进度豪礼 17 行渲染+1466 领奖+弹窗+重登保持（图 336–343；D9）；阈值/奖励自建、官方 rewardId 未知 |
| 奖池预览 | 招募页右上；1337/1480/1802 | ❌ | 报 `Menu_HeroLotteryMain_UGUI.lua:2679 nil field 'milestoneInfo'`（D8，未解） |
| 赛季卡包（问鼎/割据/群雄） | 招募页左侧列表；recruitSeason(31)+1288 field5+2644/2645 | ⚠️ | 见 D7：3 条赛季卡包（图 153）、398 实扣、计数修正（图 154）；选中态重复（已修）、高级招募 5 连实机已通（图 211–213）、10 连/选池确定未通；1379 热更替代手工表补丁 |
| 打野搜索/托管 | 世界地图左下放大镜；SearchMapEntity 1042/1043、ForecastAutoFightMonster 2039/2051 | ⚠️ | 搜索发 1042 回 1043（610B，推荐怪/reqLevel=30，镜头移动）；“当前最高可挑战”仍空白；怪物可见可点（图 150）；**实测点“打野托管”→ 打开 Menu_MarchFloat（未发 2039）**，与攻击同一面板 |
| 出征面板 | 世界地图右上“+” / 点怪→攻击；ForecastMarch 1326/CreateMarch2 982 | ⚠️ | 面板可开（图 141/152：孙武队、1,749/24,000 兵、体力 50+50、出征按钮）；**报 `ListItem_MarchFloatTeam.lua:74/Menu_MarchFloat.lua:604 cfg nil`、`:950 teamData nil`**，队伍栏显示“空闲编队/复活中”，点出征无 C2S；未发 1326/982 |

## O. 完整玩法模式覆盖（客户端可见/官方模式逐项）

> 依据：`docs/update-record-plan.md` §1 模式总表、官方客户端配置/文本、本轮清单 A–N。**未实现/未实机的模式一律不标通过**；
> 目标为“所有入口都能真实进入并产生服务端效果”。

| 玩法模式 | 客户端入口/依据 | 状态 | 说明/证据 |
|---|---|---|---|
| 内城建设与经营 | 内城 HUD/议政厅/建筑面板 | ✅/⚠️ | B1–B10 已实机（升级/新建/预约/加速/征税/兑换）；拆除、市集交易未做 |
| 英雄招募与养成 | 招募/英雄/技能 | ⚠️ | D1–D14 部分实机；赛季卡包未闭环、奖池预览未修、招募豪礼 R103 已通（自建阈值/奖励，官方对照 ⚠️）、信物兑换技能点 R104 已通（E4a）、升级/技能升级入口未定、天赋/装备未做（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §CS Round 147）（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149） |
| 世界地图/打野/行军 | 世界地图/打野面板/出征 | ⚠️ | G1–G3 入口与面板可开，打野实机闭环未达；G4 真实行军未做 |
| 邮件/战报 | 邮件/战报页签 | ⚠️ | F1/F2 概览已实机；F3 详情/MVP/曲线未做 |
| 主线/章节任务 | 左侧任务面板/序章 | ⚠️ | H1 领奖/推进沙盒；真实条件链未接；支线/日常/周常/悬赏未做 |
| 成就/里程碑 | 荣耀之路/成就入口 | ⚠️/❌ | H3 milestoneInfo(62) 已下发 19 条但 UI/领奖未验；里程碑挑战条件未实现 |
| 新手战役 | 副本/玩法（update-record-plan 副本/玩法行） | ❌ | 未实现（无服务端协议/无实机） |
| 帝国军演 | 同上 | ❌ | 未实现 |
| 失落遗迹 | 同上 | ❌ | 未实现 |
| 海岛探索 | 同上（userAttr 有 islandExploreInfo 但未实现） | ❌ | 未实现 |
| 巴别塔 | 同上（客户端 `TowerOfBabelMgr.lua:25 nil data`） | ❌ | 未实现 |
| 全境远征 | 同上 | ❌ | 未实现 |
| 锋线护送 | 同上 | ❌ | 未实现 |
| 塔防 | 同上 | ❌ | 未实现 |
| 云游/市集/拍卖/交易 | 顶部商城/市集/拍卖入口 | ❌ | B9 仅征税/资源兑换；市集/拍卖/交易未做 |
| 帝国报纸 | 内城报纸入口 | ❌ | 未实现（update-record-plan §45 明确未做） |
| 飞艇 | 活动/玩法入口 | ❌ | 未实现 |
| 观战 | 战斗观战 WatchBattle 766/768 | ❌ | 未实现（G5） |
| 集结/攻城/迁城/驻防 | 世界地图/联盟/编队 | ❌ | G4–G7/H5 未实现（联盟集结/攻城/迁城/驻防） |
| 联盟/社交/排行/商城/充值 | 顶部/底部入口 | ❌ | H5–H8 未实现（私服不接真实支付） |
| 签到/七日/战令/回归/节日活动 | 活动中心 | ❌ | H4 未实现（当前主要活动=招募卡池） |
| 兵种训练/伤兵/治疗/解散 | 兵营/治疗房舍/编队 | ⚠️/❌ | C1–C3 训练已实机；C4 训练加速弹窗、C5 伤兵/治疗、C6 解散/补兵未做 |
| 时代/文明升级 | 内城时代 | ✅/⚠️ | B7 已实机；时代任务链未接、过场视频缺失 |

> 注：每轮实现后在 README/update-record-plan/blockers-report 与本清单同步状态与证据；本清单为唯一权威验收口径。

## K. Round 40 实机记录（2026-12-27 深夜）
- 世界地图可进（图 139）；打野搜索面板可开（图 140）；出征面板可开（图 141）。
- RootAttr 修复：`lordInfo.lordEnergyInfo(4)`、`userAttr.monsterInfo(81)`（field1 必须为 message，误写 bool 会导致 552 解析失败登录断开）；移除 milestoneInfo 候选字段后 RootAttrNtf 322KB→5.3KB。
- 当前卡点：搜索面板“当前最高可挑战”为空 → 搜索无 C2S；出征无目标无 C2S；未捕捉 990/1326/982。下一轮优先：定位怪物点击/搜索触发，打通 G3/D14 实机。
- 测试 100 项通过（新增 `test_user_attr_world_fields`）。

## L. Round 41 实机记录（2026-12-27 深夜）
- 监督验收（基于 2e7e73f）优先项：活动卡池（已 4a0c735 完成，图 136–138）、奖池预览（未解）、打野实机（未通）、英雄升级/技能升级入口（未定位）。
- 奖池预览调查：点击预览/招募豪礼均无 C2S；热更 Lua `mgr__ui.tba`/`modbundle_hero__ui.tba` 字符串混淆；配置 pb 1646 个无 milestoneInfo；Frida attach 后客户端退出、0 chunk dump。`milestoneInfo` 来源仍未定位（D8 保持 ❌）。
- 更正：登录 501 根因=monsterInfo(81) field1 误写 bool；已修复（D14/世界地图仍待实机）。
- 回归：`run-tests.cmd`（null 跳过 pause）→ 100 项全绿。

## M. Round 42 实机记录（2026-12-28 凌晨）
- **真实调用链定位**：官方 RootAttr 552_004 含 `heroRecruit.recruitSeason(31)`（poolId=0, selectPools=[2503,2603], packageId=10003 群雄, seasonProcess=8, seasonPoolEndTime ms）→ 客户端招募页据此渲染赛季卡包/选池；候选池来自 1288 `field5 seasonCardInfo`、`field7 packageWaitSelect`、`field8 packageInfo`；选择走 `SelectRecruitPackagePool 2644/2645`；客户端实际加载 `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（无 201-203 行）。
- **实机**：招募页左侧出现赛季群雄/赛季割据/赛季问鼎（图 142），下滑仍有 17 活动池；点赛季条目打开 `Menu_HeroesRallyRemake`（定策王姬/卡池选择 1/3/确定，图 143）——确定无响应未闭环；免费抽 `492 pool=203` 结果页出兰陵王新 5★、技能点+20（图 144）；免费耗尽后 398 帝国币单抽两次实扣（999999999→999999601→999999203，图 145）；全程无 Lua 报错（修复 extroInfo 后）。（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149）
- **已修**：`recruitSeason(31)`、1288 field5/7/8、2644/2645、extroInfo(26) 覆盖 24 池（修 `PopupBox_HeroLotteryShowReward.lua:615 nil extroInfo`）、赛季池 freeTimes/totalCount/used 跟踪。
- **未闭环**：高级招募/10 连实机入口（仅协议/单测验证 10 连 featured）、选池弹窗确定、剩余次数 UI 计数语义；活动卡池/复刻日历入口核对、奖池预览 milestoneInfo、打野实机、英雄升级/技能升级入口仍待办。
- **测试**：101 项全绿（新增赛季卡包测试）。

## P. Round 43 实机记录（2026-12-28，监督验收 Round 42 后）

- **清单口径修正**：页眉/页脚/I1 测试数统一为当前真实值（**102 项**）；D6 由 ✅ 改 ⚠️（活动池完成，赛季卡包/奖池预览/招募豪礼未闭环）；D14/G3/I2/I3 同步；新增 §N 客户端可见入口盘点表、§O 完整玩法模式覆盖（新手战役/帝国军演/失落遗迹/海岛探索/巴别塔/全境远征/锋线护送/塔防/云游/市集/拍卖/帝国报纸/飞艇/观战/集结/攻城/迁城/驻防等逐项列出，未实现一律 ❌）。
- **打野协议实证（静态+动态）**：
  - 客户端源码/协议表确认：`990=GetWorldEntityDetail`、`1326=ForecastMarch`、`982=CreateMarch2`、`159=CreateMarch`、`1042=SearchMapEntity`、`2039=ForecastAutoFightMonster`。
  - 实机点搜索面板“搜索”：`CSHeader type=1042 body=16 10681a0a0a0808011800100020010801`（含 `{1:type,2:level,3:condition.monster{rarity,isIdle}}`）；此前服务端无 1042 处理 → 空 1043 → 面板“当前最高可挑战”为空。**本轮已实现 1042→1043**（`server/hero_hunt.py::handle_search_map_entity` + `game_logic.py`）：返回 position、entityId、monsterSearchRecommendInfo(4 只存活怪)、reqLevel(30)；实机回包 610B，镜头移动到推荐怪附近、无 Lua 报错。
  - **怪物不显示/rarity nil 根因**：`server/world.py::_monster_attr` 把 `proto_MonsterAttr.confId/belongCityId` 写成 field 1/3，官方 994 抓包（`official_capture_world2/994_full_22.json`）+proto registry 为 **field 8/10**；已修复。修复前 1043 触发 `MapFloatUI_Monster.lua:213 IsFirstKillMonster arithmetic on nil rarity`，修复后该报错消失。
  - 仍未闭环：①“当前最高可挑战:”文本仍空白（1043.reqLevel=30 未被绑定，需继续找真正读取字段/消息，可能来自 2039 ForecastAutoFightMonster 或 RootAttr 其它字段）；②未点击到怪物（可能被左侧任务面板遮挡/需缩放），未捕捉 990/1326/982，未完成奖励/经验/怪物消失；③打野托管 2039 未触发；④出征面板无目标仍无 1326/982。
- **测试**：`run-tests.cmd` → **102 项全绿**（新增 `test_search_map_entity_recommends_monsters_and_req_level`；`test_hero_hunt.py` 30 项）。

## Q. Round 44 实机记录（2026-12-28，打野“怪物可见可点”落地）

- **修复 1：怪物实体组件**：官方 994 抓包怪物带 `troopComponent(205)`（heroes{7}/mainHeroId=7/soldiers{102002001:300}/monsterConfId=12）。`world.build_monster_world_entity` 新增 `_monster_troop_attr` 并加 `proto.message(205, ...)`；配合 Round 43 的 `proto_MonsterAttr` field8/10 修复。
- **修复 2：测试场景坐标**：`world.DEFAULT_MONSTERS` 支持 `CFDG_HUNT_NEAR_CITY=1` 时把第 1 只普通蛮族（conf 12, Lv15）临时刷新到主城附近 (261500,266650)（仅本地验收场景；默认世界/单测不变）。
- **实机结果**：重启（带 env）→ 进世界地图（图 150 `150-world-map-near-city-monster.png`）：主城左侧渲染出蛮族小队 + 绿色等级标记；**点击怪物**成功 → 弹出 `MapFloatUI_Monster`（普通蛮族、枪兵、描述、奖励预览、顶部“攻击 8（体力）”，图 151 `151-monster-info-panel.png`）；点“攻击”→ 打开 `Menu_MarchFloat` 出征面板（孙武队、1,749/24,000 兵、体力 50+50、出征按钮，图 152 `152-march-panel-from-monster.png`）。
- **新卡点（明确可复现）**：点“攻击”后日志报 `ListItem_MarchFloatTeam.lua:74 attempt to index nil (local 'cfg')`、`Menu_MarchFloat.lua:604 nil cfg`、`Menu_MarchFloat.lua:950 nil (local 'teamData')`；队伍栏显示“1 空闲编队 / 复活中 / 00:00”，点“出征”无任何 C2S（未发 990/1326/982）。推测 `proto_PresetTeam`/队伍数据缺字段或队伍配置（cfg=队伍配置/编队配置）不匹配，需下一轮对照 `Menu_MarchFloat` 所需字段补齐后重试。
- **测试**：`test_hero_hunt.py` 新增 `test_monster_entity_uses_official_monster_and_troop_fields`（31 项）；全量 **103 项**。

## R. Round 45 实机记录（2026-12-28，D7 收尾推进）

- **清单**：D7 由 🧪 改为 **⚠️** 并明确“依赖本地客户端 story-1004 表补丁，不算最终完成”；D6 写明与 D7 关系（活动池完成、赛季卡包未完成，D6 不标全绿）；页眉/I1 统一 **103 项**；G8、J、I3 同步；§N 赛季卡包行更新。
- **修复 1（重复条目）**：1288 的 `field7 packageWaitSelect`/`field8 packageInfo` 与 `heroRecruit.recruitPackageInfo(42)` 属于「自选卡包」流程，默认不再下发（env `CFDG_SEASON_PACKAGE_SELECT=1` 才开启，测试用同一开关）。实机：新状态左侧赛季条目由 6 条降为 **3 条**：问鼎卡包/群雄卡包/割据卡包（活动标签，图 153 `153-season-pools-3-entries.png`）。
- **修复 2（计数字义）**：实机反推客户端公式：`剩余招募次数 a/b`：`b = recruitSeason.totalCount`，`a = b - recruitList.poolTotal[pool]`；`剩余免费普通招募次数 = recruitSeason.freeTimes`。此前把 `totalCount` 当“剩余次数”递减下发，导致 b 越来越小、a 出现 -1（-1/5）。已改为 `totalCount = 总次数上限常量`（问鼎/割据 20、群雄 10）、`freeTimes = freeTimes - usedFree`。实机复测：选中群雄池显示 **“剩余普通招募次数：4 次 / 剩余招募次数 4/10”**（cap 10 - poolTotal 6 = 4），不再出现负数（图 154 `154-season-counters-fixed.png`）。单测同步更新（抽后 totalCount 仍为 20 上限）。
- **仍存在/未闭环（如实）**：
  1. 选中态（recruitSeason.poolId=203 已选）时左侧仍出现 **4 条赛季条目**（群雄/问鼎/群雄/割据）——可能是选中池额外插入一条 + field5 仍含 203；下一轮改为选中后不再下发/对齐对应赛季条目。
  2. 点击“快速招募”（右下 diamond）无反应、无 C2S → **高级招募 2000/5 连与 10 连实机入口仍未通**；10 连 featured 仅协议/单测。
  3. 选池/复刻弹窗“确定”仍无 C2S → 2644/2645 实机未达。
  4. **客户端表补丁口径**：入口依赖本地 story-1004 `HeroRecruitGeneralPool_replace.pbin` 追加 201–203；尚未验证 CDN/hotfix replace 表或切官方 story 使未修改客户端显示入口（Round 42 试过 story 65535，客户端进修复弹窗已回滚）。因此 D7 保持 ⚠️，不作为纯服务端已解决。
- **测试**：`run-tests.cmd` → **103 项全绿**。

## S. Round 46 实机记录（2026-12-28，打野：截图纠偏 + 数据源排除 + 打野托管实证）

- **截图纠偏**：`147-world-map-monster-entities.png` → 改名 `147-world-map-resource-lands-no-monsters-yet.png`，并在正文注明该图是 Round 43 历史图（当时怪物未渲染）；真正含怪物的实机截图为 Round 44 的 150/151/152。
- **“当前最高可挑战:”数据源排查（实测排除，不再盲猜）**：
  - 候选 A `1043.monsterSearchRecommendInfo / reqLevel`：已发 reqLevel=30（610B 回包），面板仍空白 → 排除（至少非直接绑定）。
  - 候选 B `sceneUserAttr.monsterInfo(27 proto_PlayerMonsterInfo).commonMonster.curMaxLevel(2)`：已发送 30（单测断言），重开客户端后仍空白 → 排除。
  - 候选 C `userAttr.worldInfo(6 proto_UserWorldInfo).monsterLevel(2)`：官方 552_004 的 worldInfo 含 monsterLevel(=0) 字段；已发送 30，仍空白 → 排除。
  - 结论：真正绑定字段仍未找到；下一步需官方只读抓包 1043/552 或静态反查 PopupBox_Search 使用的字段/消息。
- **“打野托管”实测**：点“打野托管”（225,652）后打开 `Menu_MarchFloat`（与点怪→攻击同一出征面板），日志同样报 `ListItem_MarchFloatTeam.lua:74 nil cfg`、`Menu_MarchFloat.lua:604 nil cfg`、`:950 nil teamData`；**并未直接发送 2039 ForecastAutoFightMonster**。故 2039/2051 链路需先修队伍面板后才会触发。
- **PresetTeamUnit 编码实验（失败已回退）**：尝试按 proto registry 重排 `_preset_team`（name→field3、soldierId→field6、auto→field8/9/10、去掉 field13/加 field16）后，实机队伍栏从“1 孙武/曹操/腓力四世 + 1,749/24,000”变成“1 空闲编队/复活中/00:00”。已回退到 Round 44 可正常显示队伍的兼容编码（保留新 1423 解析与单测）；`Menu_MarchFloat` cfg/teamData nil 根因仍未定位（需对照官方 `sceneUserAttr.presetTeam` 原始字节/客户端实际字段）。
- **测试**：`run-tests.cmd` → **103 项全绿**（新增 worldInfo.monsterLevel 与 sceneUserAttr.monsterInfo 断言；PresetTeam 测试同步兼容编码）。

> 注：单测须在未设置 `CFDG_HUNT_NEAR_CITY` 的干净环境运行（该 env 仅用于实机近城刷怪场景）；`run-tests.cmd` 干净环境 **103 项全绿**。

## T. Round 47 实机记录（2026-12-28，官方 sceneUserAttr 对齐 + 挑战等级候选继续排除）

- **官方 552_003 对照**：`official_rootattr_big/552_003.json` 的 `rootAttr.sceneUserAttr`（官方登录后下发）含：
  - `monsterInfo(27 proto_PlayerMonsterInfo).commonMonster{ dailyLimit[{rarity:1,cnt:3,rewardCount:3}], curMaxLevel:3, ... }`
  - `userSearchMonsterInfo(37 repeated proto_SceneUserSearchMonsterInfo){ rarityWithType:10102, level:3, armyType:102, rarity:1 }`
  - `presetTeam{teamCnt:1, presetTeamData{id:1, hero:[108], soldierNum:4000, soldierId:101001001, autoUseHeroSkill:1, autoReturnHome:1, ...}}`
- **已对齐下发并实测**：`player_data.build_scene_user_attr` 新增 `monsterInfo(27)`（commonMonster.curMaxLevel=30）与 `userSearchMonsterInfo(37)`（rarityWithType=10102, level=30, armyType=102, rarity=1），并把 `monsterLevel=30` 写入 `userAttr.worldInfo(6)`。重启后打开打野面板、点搜索（1042→1043 775B）、重开面板：**“当前最高可挑战:”仍为空白**。
- **结论（可复现新事实）**：已实测排除 4 类候选：①`1043.reqLevel=30`；②`sceneUserAttr.monsterInfo(27).commonMonster.curMaxLevel=30`；③`userAttr.worldInfo(6).monsterLevel=30`；④`sceneUserAttr.userSearchMonsterInfo(37).level=30`。真正绑定字段仍未找到，下一步只能对照官方点搜索的完整 1043/552/994/1415 抓包逐字段 diff。
- **其它**：搜索后地图镜头移动到推荐怪附近，实机可见另一只普通蛮族+资源点（图 156 `156-hunt-search-result-monsters-visible.png`）。`Menu_MarchFloat` 队伍 cfg/teamData nil 仍未解（Round 46 试排 PresetTeamUnit 字段失败已回退）；出征无 C2S；G3/D14 保持 ⚠️。
- **测试**：103 项全绿（新增 sceneUserAttr.monsterInfo(27)/userSearchMonsterInfo(37)/worldInfo.monsterLevel 断言）。

## U. Round 48 实机记录（2026-12-28，D7 选中态重复条目排查——未修复）

- **目标**：选中任意赛季卡包后左侧只出现一次问鼎/割据/群雄（Round 45 图 154 中重复“群雄”共 4 条）。
- **实验**：改 `build_recruit_season` 使下发客户端的 `recruitSeason` 不再暴露选中态：
  - 变体 A（r310_a）：`poolId=0, packageId=10201, selectPools=[201,202,203], rewardLevel=10, freeTimes=0, totalCount=10` → 仍有 4 条（群雄/问鼎/群雄/割据）。
  - 变体 B（r311_a）：`poolId=0, packageId=10203, selectPools=[203], rewardLevel=10, freeTimes=0, totalCount=10` → 仍有 4 条。
  - 对照 Round 45 r270_a（3 条）：当时为 `poolId=203, packageId=10203, selectPools=[203], freeTimes=2, totalCount=5`。
- **结论（新事实）**：重复条目**不是**由 `recruitSeason.poolId/packageId/selectPools` 触发；与选中态的剩余差异是 `freeTimes=0`、`totalCount=10`、`recruitLimit.poolTotal[203]=6`、`extroInfo.poolId=203`。下一步需官方客户端“已抽过/选中池”状态只读抓包对照（或逐项改 freeTimes/totalCount/extro 排查）。
- **未完成（如实）**：选中态重复条目未修；官方高级招募(2000/5 连/10 连)能力未核对；选池弹窗 2644→2645 实机未通；CDN/hotfix 补丁方案未验证；D8 奖池预览本轮零进展。
- **测试**：`run-tests.cmd` → 103 项全绿（测试更新为：服务端 state 记录 poolId/usedTotal，下发 `recruitSeason.poolId` 恒 0；selected 时 packageId/selectPools 取所选池）。

## V. Round 49 实机记录（2026-12-28，presetTeam 对齐官方 552_003——teamCnt 生效但 cfg 仍未解）

- 官方 552_003 `sceneUserAttr.presetTeam`：`teamCnt=1`、单个 `PresetTeamUnit{id:1,name:"",hero:[108],soldierNum:4000,soldierId:101001001,autoUseHeroSkill:1,autoAddSoldierWhenReturn:0,autoReturnHome:1,unAssemble:0,armyId:0,svrArmyId:0,autoGather:0,teamType:0}`；无 heroOwnerUids/maxSoliderNum。
- 按此最小变更：`_preset_team` 只下发 heroes 非空的队伍（过滤空队），`teamCnt=len(active)=1`，字段号改为 1/3/5/6/7/8/9/10/11/12/15/16/17（含 autoReturnHome=1、armyId/svrArmyId/autoGather=0）。单测同步（`test_hero_info_and_preset_team`/`test_batch_set_preset_team` 期望 teamCnt=1、字段 3/6/7/8/9/10/12）。
- 实机（图 158 `158-march-panel-teamcnt1-still-reviving.png`）：`Menu_MarchFloat` 队伍槽从 4 格变为 **2 格**（1 空闲编队 + 空闲编队/校场升级至 Lv.4）→ 说明 teamCnt=1 已生效；但第 1 队仍显示“**1 空闲编队 / 复活中 / 00:00**”，日志仍 `ListItem_MarchFloatTeam.lua:74 nil cfg`、`Menu_MarchFloat.lua:604 nil cfg`、`:950 nil teamData`；“攻击/打野托管”仍无法出征、无 990/1326/982。
- 结论/下一步：teamCnt 不一致不是唯一根因（已排除）；`cfg` 仍 nil 说明队伍数据/配置仍缺关键字段或客户端实际 schema 与 registry 不一致（官方 hero 无 status 字段，故“复活中”非 hero.status 直接导致）。需官方客户端点怪→攻击时下发/变更的 `sceneUserAttr` 原始字节（含 presetTeam 与队伍状态字段）做逐字节 diff；或反查 `ListItem_MarchFloatTeam.lua:74` 的 cfg 来源。
- 未推进（如实）：高级招募官方能力、选池 2644 实机、CDN/hotfix 补丁、D7 选中态重复、D8 奖池预览；G3/D14 保持 ⚠️。
- 测试：`run-tests.cmd` → 103 项全绿。

## W. Round 50 实机记录（2026-12-28，D7 选中态重复：两个单变量实验均回退）

- **实验 A（隐藏 field5 中当前选中池）**：state 选中 poolId=203 时，1288 field5 只发 201/202（问鼎/割据），其它字段不变。实机（图 159）左侧赛季条目：**群雄/问鼎/割据/割据**（仍 4 条，重复从“群雄”变成“割据”）。→ 隐藏 field5 当前池不能去重；多出的条目并非来自“当前池在 field5 中渲染一次”。
- **实验 B（field1 移除 201-203，仅保留 field5）**：1288 field1 只发 17 活动池，field5 发 2 条（A 的 skip 仍开）。实机（图 160）左侧仅出现 **1 条“割据卡包”**（且无“活动”标签、显示“29天23小时 后结束”），活动池正常；提示赛季条目的正常渲染需要 field1 含 201-203 + field5 共同参与。
- **结论**：未选中 3 条 = field1(201-203)+field5(3) 经客户端去重后的结果；选中后多出 1 条（白边选中项）来源仍未知，已排除“field5 里当前池重复渲染”的假设。下一步候选：`recruitLimit` 中 poolTotal>0 的池、`extroInfo.poolId`、`recruitSeason.packageId/selectPools`（选中态与未选中态的剩余差异），或官方选中态抓包对照。
- 两实验均已回退（代码恢复 Round 49 下发：field1 含 201-203、field5 3 条）；未改变未选中态 3 条/选中态 4 条的现状。
- **未完成（如实）**：选中态重复未修；官方高级招募(5 连/10 连)能力未核对；选池 2644 实机未通；CDN/hotfix 补丁未验；官方同值（level=3）复测“当前最高可挑战”未做；D8 奖池预览连续零进展。
- **附带真实修复（10 连 featured 保底）**：写测试时暴露 `_ensure_card(p, featured)` 在 featured 已拥有时会改送“其它未拥有英雄” → 10 连 featured 保底失效。已改为 `pulls[0]=[_apply_hero_card(p, featured)]`（未拥有→英雄卡 1000+id；已拥有→信物 19000+id）；测试改从 493 回包 pulls 判断 featured（1000+id 或 19000+id），连续 8 次全量运行 103 项稳定通过（此前偶发失败已修）。
- 测试：103 项全绿（连续 8 次稳定）。

## X. Round 51 实机记录（2026-12-28，presetTeam S2C schema 修复成功 + 1182 真实出征 C2S 捕获）

- **根因/纠错（监督指出）**：`sceneUserAttr.presetTeam` 的单元是 **S2C `proto_PresetTeamUnit`**（attr_combine.pb），字段 1 id、**2 name**、5 hero、6 heroOwnerUid(repeated)、7 soldierNum、**8 soldierId**、9 autoUseHeroSkill、10 autoAddSoldierWhenReturn、11 armyId、12 autoReturnHome、13 maxSoliderNum、14 unAssemble、15 svrArmyId、16 lastMoveFollowLeaderId、17 autoGather、22 teamType。此前把 C2S `PresetTeamUnit` 字段号（3 name/6 soldierId/8 auto…）套上去，导致队伍一直解析失败。
- **修复**：`_preset_team` 按 S2C 字段重写（teamCnt=非空队伍数=1）；旧档 team1 `soldier_id:0, hero_owner_uids:[101001003]` 迁移→`soldierId=101001003`、清空 heroOwnerUid；保留 C2S 1423 解析按 C2S 字段（1/3/5/6/7/8/9/10）。
- **实机（图 161 `161-march-panel-fixed.png`）**：出征面板完全正常——`1 孙武`（孙武/曹操/腓力四世）、枪兵图标、1,749/24,000、克制（绿色）、战斗后自动回城✓、行军时间 00:00:05、消耗体力 8、优势明显稳操胜券、出征按钮；**无 cfg/teamData nil 报错、无“复活中/00:00”、无 `_t` 错位占位**。
- **真实 C2S 顺序（实机日志 09:20/09:24）**：
  1. 点攻击打开面板：`CSHeader type=1326`（body `3a01000a010110041a0a12060880f69bf3210802`）→ 服务端 `1327 forecast-monster` 80B；
  2. 点“出征”→ `PopupBox_MarchConfirm`（风险提示：我军 1,749 vs 敌军 1,500，确定出征/再考虑下，图 162）；
  3. 确定出征 → `PopupBox_Common2_h`（“士兵数量差距悬殊…确定强行出征吗？”强行出征/返回）；
  4. 强行出征 → `PopupBox_Common2_h`（“舰船装配提醒…是否前往装配舰船？”坚持出征/装配舰船）；
  5. 坚持出征 → **`CSHeader type=1182 ChangeEntityAction_C2S`**（body `32021001420c76313a303b303b303b303b301a0a080212060880f69bf3213800` → `{6:[{2:presetTeamId=1}], 3:{1:actionType=2 EA_FightEntity, 2:{1:targetEntityId=9100000000}}, 8:"v1:0;0;0;0;0;0"}`）。**客户端实际发的不是 159/982，而是 1182**；此前无 1182 处理只回空 1183。
- **本轮已实现 1182→1183**（`game_logic.py`）：解析 entityAction/target entityId/presetTeamId，回 `ChangeEntityAction_S2C.resultList[{1:entityId=9100000000, 2:presetTeamId=1, 3:ret=0}]`。实机：客户端关闭所有弹窗并回到世界地图（图 163），但**未再发送 982**，怪物仍在、无 994 删除/1028 奖励/英雄经验变化。
- **仍未闭环/下一步**：1183 回包后客户端不再发 982 → 1182 很可能就是本版本“出征/攻怪”的最终 C2S（应在 1182 上执行打野结算并推送 983/1028/994/1415/552），或 1183.resultList 需要其它字段（如玩家 army entityId）才触发 982。下一步按 1182 接 `hero_hunt.resolve_hunt` + 通知推送并实机验证奖励/经验/怪物消失；若仍缺触发再核对官方 1182/1183 语义。
- 未推进（如实）：D8 奖池预览、D7 选中态重复/选池/高级招募/CDN 补丁；官方同值 level=3 复测未做。103 项测试全绿（presetTeam S2C 断言、1182 handler）。

## Y. Round 52 D8 专项记录（2026-12-28）

- 本轮按监督指令只做 D8 奖池预览。证据清单见 `analysis/d8_evidence.md`（含命令、logcat、server.log 时间窗、proto 搜索、Frida 崩溃）。
- 已确认可复现事实：
  1. 本地客户端点“奖池预览”→ logcat `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn nil (field 'milestoneInfo')`；
  2. 点击前后 server.log 无任何新 C2S（开页 1287→1288 之后只有心跳/ClientPerformance）→ 非缺请求回包；
  3. 全部 8268 条 proto 中 `milestoneInfo` 只存在于 `proto_UserAttr` field62；服务端已下发 19 条 challengeInfo 且 552 正常解析；
  4. Frida attach 后数秒 SIGSEGV（fault addr `0xdead1007`，人为反调试哨兵），且 347 模块中无 lua/xlua 模块；
  5. 目标脚本所在 bundle chunk 名/字符串被混淆（12 字节重复块模式，非单字节 XOR/单表替换），`milestoneInfo` 明文不可 grep。
- **未达 A/B**：尚未拿到 OnClickRewardBtn 中 `milestoneInfo` 的真实对象/字段与 nil 原因（需绕过反调试或解混淆 tba，或官方只读对照）。
- D7/G3/D8 其余项本轮未动；103 项测试全绿。

## Z. Round 53 实机记录（2026-12-28，打野全链路闭环）

- **1182 是真实最终攻击提交**：实机日志 09:32:40 `CSHeader type=1182 body=32 1a0a080212060880f69bf32132021001420c76313a303b3b3b3b303800`（actionType=2 target=9100000000 presetTeam=1）。1183.resultList.entityId 已改为 **march id 9700773874931**（hero_hunt 生成的真实部队/行军 id，不是怪物 id），presetTeamId=1、ret=0。
- **1182 复用打野结算**：`game_logic` 1182 handler 将 target/presetTeam 转为等价 CreateMarch2 请求调用 `hero_hunt.handle_create_march2`（resolve_hunt，不重复发奖）；实机服务端日志：
  `HeroHunt WIN(1182) entity=9100000000 conf=12 Lv15 teamPower=17394/6000 heroes=[14,18,16] exp=300 heroResults=[{'heroId':14,'levelFrom':20,'levelTo':21,'exp':0,'gainedExp':300},{'heroId':18,'levelFrom':20,'levelTo':21,'exp':0,'gainedExp':300},{'heroId':16,'levelFrom':15,'levelTo':16,'exp':0,'gainedExp':300}] items={2020:500,2021:500,7003:10} firstKill=True copper=1500 march=9700773874931`。
- **推送顺序（实机 server.log 09:32:40）**：`1183(35B) → 1028 MonsterRewardNtf(80B, conf12 items 2020×500/2021×500/7003×10 first 100/100/5) → 994 WorldEntityNtf(delete=[9100000000] reason=MOCR_MonsterKilled) → 1415 InViewEntityListNtf(52, killed=[9100000000]) → 552 RootAttrNtf(6281B, hero exp/level/items/copper)`。
- **客户端表现（实机）**：弹窗链自动关闭 → `PopupBox_GetItem2` 奖励弹窗“恭喜获得”（首胜 5/10/100/100/500/500，图 165 `165-hunt-reward-popup.png`）→ 点确认后回到世界地图：**主城旁怪物消失**、铜币 21.5万→21.6万（+1500，图 166 `166-monster-gone-after-hunt.png`）、领地资源上涨；logcat 无 Lua 报错。
- **英雄等级/经验**：孙武 20→21、曹操 20→21、腓力四世 15→16（各 +300 exp），由 552 下发；待下轮可截英雄面板等级条（已有日志/552 证据）。
- **验收口径**：G3/D14 标记 ✅（实机点怪→详情面板→出征预览 1326→出征确认→1182→奖励/经验/等级/怪物消失，截图+日志+包齐全）。`CFDG_HUNT_NEAR_CITY=1` 仅测试场景（默认世界怪物在 263300 等原位，最终需默认世界也能搜索/找到，待办）；战斗即时结算，无真实行军动画/战报（G4/G5 仍未做）。
- **测试**：新增 `test_change_entity_action_1182_hunt_settlement`（1183/1028/994/1415/552、march id≠怪物 id、怪物 dead、英雄等级/经验变化、奖励）；全量 **104 项**全绿。

## AA. Round 54 D8 专项记录（2026-12-28，官方 milestoneInfo 形状逐字段对齐后仍 nil）

- **官方 552_004 milestoneInfo 精确复刻**：
  - challengeInfo 18 条：IDs [1..14,40,41,50,51]（无 15）；milestoneId [1..14,7,7,13,13]；conditionType per official（1:185,2:187,3:185,4:185,5:191,6:185,7:191,8:187,9:191,10:191,11:185,12:185,13:185,14:187(confValue=3),40:185,41:187,50:185,51:187）；nested ConditionGroup{1 relation,2 conditions,5 status,6 completeNum=0,7 confNum=1}，Condition{1 id=0,2 conditionType,4 status=0,5 finish=0,6 canFinish=0,10 value=0,11 preFinish=0,12 confValue}，rewardStatus=0。
  - allianceChallengeInfo 16 条：[101..113,129,135,139] → milestone [1..13,13,7,13]，仅 {1,2,4:0}。
  - readMilestoneId=0、zoneChallengeCanClaimRewardCount=14。
  - 用 `proto_decode.Registry.decode('proto_MilestoneInfo', raw)` 与官方 JSON 对比：keys、challengeInfo[0]、allianceChallengeInfo[0]、计数/常量**完全一致**。
- **实机复测**：重启 server/client，09:36:16 打开招募页 → 09:36:24 点“奖池预览”→ 仍 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn: attempt to index a nil value (field 'milestoneInfo')`；server.log 点击前后仍无新 C2S。
  → **已排除“milestoneInfo 数据形状/条数不一致”**；该 UI 读取的 milestoneInfo 很可能不是 userAttr.milestoneInfo（或该字段在客户端某层被丢弃/来自另一数据源）。
- **官方登录 S2C 差集（启动）**：`official_capture_big/summary.json` 官方登录 S2C 含 552、2594、1890、634、182、1535、770、682、1336、1914、432、2893、1446、1325、1379、1691、328、292、304、1898、507、1732、560、937、184、1417。本地未实现/未下发：2594(8B gbody)、1890(2B)、634(27B)、1535(79B, strings quitAllianceCount/specialJoinAllianceStartMs)、770(288B)、682(629B)、1379(56KB, 活动配置清单 data_story_65535/CommonMall...)、1336/1914/2893/1446/1325/1691/328/1898/507/1732/560/937 中部分仅 generic-empty。下一步逐条解码 682/770/634/2594/1890（最可能为英雄/招募/UI 初始化数据）并补齐实机验证。
- 测试：104 项全绿（新增 milestoneInfo 18+16 条断言）。


## AB. Round 57（2026-12-28）D8 根因修复 + D14 英雄面板证据 + G3 拆分

- **D8 根因（A 已达成）**：客户端内存 dump + Lua 5.4 Proto 反汇编证明 `Menu_HeroLotteryMain_UGUI.lua:2679 OnClickRewardBtn` 实为 `mgr.milestone:GetMilestoneHeroLevel(mgr.playerBaseInfo.milestoneInfo.milestoneId)`；`mgr.playerBaseInfo.milestoneInfo` 是 `PlayerBaseInfoMgr.OnMilestoneNtf` 收到 **MilestoneNtf(682)** 后建立的客户端表（milestoneId=14 + 16 条 timeLine + milestoneState=1 + 44 条 heroInitLevel），与 `userAttr.milestoneInfo`(552) 无关。本地从未下发 682 → 该字段 nil。
- **修复**：`server/player_data.py::build_milestone_ntf()` 复刻官方抓包 682 gbody 首条 556 字节（sha256 `3971ac8c0283af0bf27355d2f1449b45b133b5d2f31024d82251bc2c91d826d6`，与官方字节完全一致）；`game_logic` 在登录 552 后下发 682，并在 1287（开招募页）先补发 682 再回 1288（实测仅登录下发会被清掉/丢失：10:04:50 登录有 682 → 10:05:57 点预览仍 nil；10:07:31 开页补发 682 → 10:07:41 正常打开）。
- **实机证据**：10:07:32 `Open stack UI, UIName: Menu_HeroLotteryMain_UGUI` → 点“奖池预览” → 10:07:41 `Open stack UI, UIName: Menu_HeroLotteryReward`，logcat 无 `milestoneInfo`/`OnClickRewardBtn` 报错；截图 `168-d8-preview-opened-fixed.png`（全黑标题/概率详情/显示已有数量/筛选）、`169-d8-preview-pool2-fixed.png`（切群雄池后含“赛季标识”）。**如实说明**：预览列表条目在截图中为空，作为后续外观/数据项，不影响本次“弹窗可正常打开且无 milestoneInfo 报错”的 A 验收。
- **D14 证据补齐**：英雄面板实机截图 `170-hero-cao-cao-21.png`（曹操 21 级 0/300）、`171-hero-sun-wu-21.png`（孙武 21 级 0/300）、`172-hero-philip-16.png`（腓力四世 16 级 0/300），与 Round 53 heroResults 一致；背包存档 `player-7116277387.json` 2020=600、2021=600、7003=15（默认无，首胜+普通=600/600/15）。因尚未截客户端背包 UI，D14 保持 ⚠️ 不标 ✅。
- **G3 拆分**：G3a（近城场景整链）✅；G3b（默认世界搜索/定位/“当前最高可挑战”/重复测试清理）⚠️。D7 保持 ⚠️。
- **测试**：`run-tests.cmd` 干净环境 **105 项全绿**（新增 `MilestoneNtfTests.test_milestone_ntf_official_bytes_and_login_push`；更新登录/1287 顺序断言与 e2e）。

## AC. Round 59（2026-12-28）D8b：奖池预览列表真实渲染（D8a+D8b 合并为 D8 ✅）

- **根因（D8b）**：`OnClickRewardBtn` → `HeroLotteryUtil.ShowLotterRewardView(showCfg.id, nil, nil, lv)` → `HeroLotteryMgr:GetAllRewardIdByType(poolId)` → `RequestGetHeroRecruitPoolPreview(poolId)`（发 1338 收 1337）。`allRewardId` 来自 **1337 `package` 列表的 packageId**；客户端 `Menu_HeroLotteryReward` 默认视图用 `GetRewardConfigByID(packageId)` 取奖励包 items，再按 `IT_Hero/IT_HeroSkillItem/IT_Common` 分到英雄/技能并 `Pan_HeroLotteryRewardCell:InitData`。旧服务端 1337 只回 packageId/sequence 存根（21B/28B；600 甚至为空）→ `allRewardId` 空 → 空列表。
- **数据映射**：`HeroRecruitGeneralPool.f50` = 总池 id（pool1→1001、2→1002、3→1003、5→1005、6/18→1006、7/17→1007…）；`HeroRecruitTotalPool_1_replace.pbin` 按 f2 分组、f3.field1 即奖励 ID（如 2000003=凯撒）。story-1004 配置分组 1001:55、1002:2、1003:6、1004:42、1005:4、1006:48、1007:8；600/201/202/203 的 f50(1052/1019/1020/1021) 无对应分组 → 回退 group 1001（55 个）。
- **改动**：`server/hero_recruit.py` 新增 `RECRUIT_TOTAL_POOL_REWARD_IDS`（内嵌 story-1004 TotalPool_1 的 7 组奖励 ID）、`POOL_TOTAL_POOL_ID`、`pool_preview_reward_ids()`；`build_pool_preview_s2c()` 返回 `repeated PackageInfo{1:rewardId,2:sequence}`（字段 2=`package`）。
- **实机**：10:28:46 1338(pool 600)→1337(461B) → 10:28:47 `Menu_HeroLotteryReward`；英雄 tab 凯撒/项楚/贞德/花木兰/康斯坦丁/弗德里希…20 级（图 173），技能 tab 泰山压顶/燎天之火/以战养战/百战之体/饥渴之刃/正义裁决…（图 174）；10:29:27 1338(203)→1337(461B) → 群雄卡包列表+赛季标识（图 175）；10:29:47 1338(201)→1337(461B) → 问鼎卡包列表（图 176）；全程无 milestoneInfo/OnClickRewardBtn 报错。
- **已知近似（如实）**：没有官方 1337 抓包，无法做同池逐项对照；600/201/202/203 当前显示 group 1001 的 55 个奖励包（真实英雄/技能内容但非各池专属），有 TotalPool 配置的奖池（1/2/3/5/6/7/17/18）为配置精确。后续若取得官方 1337 或补到 1052/1019-1021 分组配置，只需替换常量映射。
- **测试**：`RecruitPreviewTests.test_pool_preview_1337_returns_reward_packages`（600→55 个且首个 2000003；2→[2000006,2000002]；201/202/203→55 个）；`run-tests.cmd` 干净环境 **106 项全绿**。
- **D14/G3b**：D14 仍 ⚠️（英雄面板图 170–172、存档道具 600/600/15，缺背包 UI 截图）；G3a ✅ / G3b ⚠️；D7 ⚠️。

## AD. Round 60（2026-12-28）D14 收口：背包 UI 实机确认 2020/2021/7003

- **入口定位**：反汇编 `Hud_Common_Bottom.lua`（内存）确认 `OnClickPackage` → `mgr.ui:ShowStackUI(UIName.Menu_Package)`；主城界面右下展开箭头（`m_TogArrow`）→ 下拉菜单出现「背包」按钮（r446 截图）→ 点开 `Menu_Package`。
- **实机**：10:31:40 logcat `Open stack UI, UIName: Menu_Package`；背包总览（图 177）可见 技术点数/文化点数 各 600、1帝国币 15；点选详情：2020 技术点数 使用数量 **600/600**（图 178）、2021 文化点数 **600/600**（图 179）、7003 1帝国币 **15/15**（图 180）；与 `player-7116277387.json` 道具 600/600/15、Round 53 奖励（500+100/500+100/10+5）完全一致。
- **D14 标 ✅**；英雄面板 170–172、奖励弹窗 165、怪消失/铜币图 166 一并作为链路证据。G3b 仍 ⚠️（默认世界/“当前最高可挑战”）；D7 ⚠️。测试 106 项全绿。

## AE. Round 61（2026-12-28）G3b：1056→1057 网格信息修复「当前最高可挑战」+ 默认世界搜索定位

- **根因（客户端数据流）**：搜索面板「当前最高可挑战：」的数值标签 `m_PanNormalLabHint` 只在 `PopupBox_Search:RefreshSlider`（mem6 反汇编 0x4c9e72aa900）里写入，格式 `Text_Monster_Atk_Level_Max`="{0}级"；`RefreshMaxSearchLevel`（0x4c9e72ab480）先 `curMax=self:GetCurMaxMonsterLevel()`，为 0 时直接清空标签/滑条并 return。`GetCurMaxMonsterLevel` 依赖 `mgr.outsideMap.maxMonsterLevelInMap`，`RefreshMaxSearchLevel` 还读取 `gridInfoArray`/`cityInfo.belongProvinceConfId` 与 `sceneUserAttr.userSearchMonsterInfo`。客户端打开世界与搜索面板前发 **1056 `BatchGetGridPointInfo_C2S_Msg`**（实测 body `0a0b 189e0a 20b40a 08f508 1001`：gridArray[{zoneId:1141, sceneId:1, gridx:1310, gridy:1332}]）；旧服务端落入通用空回包 `1057`（21B），outsideMap 无网格/等级数据 → 标签空白且等级滑条锁死。
- **修复**：`server/world.py` 新增 `build_grid_point_info_response(body, max_monster_level, max_resource_level=15)`：按请求逐格回 `CSWorldGridInfo{1:proto_WorldGrid(zoneId,sceneId,gridx,gridy), 2:belongCityId=200380, 3:belongProvinceConfId=10}`；省归属用 `BigWorldProvinceConfData` 10 省中心（f10/f11）最近匹配（s1004 `MapGridInformation.bin`(1310,1332)=10 与实测一致）；下发 `2:maxMonsterLevel=player_data._monster_max_level(p)`、`3:maxResourceLevel=15`（BigWorldProvinceConfData f4..f8 均为 15）。`server/game_logic.py` 在通用回包前新增 `t==1056` 分支回 `1057 note=batch-get-grid-point-info`；`player_data._monster_max_level` 与 `hero_hunt.build_search_response` 支持 `CFDG_MONSTER_MAX_LEVEL` 覆盖（官方同值复测用）。
- **实机 A（官方同值 3）**：`hunt_state.json` 置 `{}`；服务端以 `CFDG_MONSTER_MAX_LEVEL=3` 启动；客户端重启后默认世界（未设 `CFDG_HUNT_NEAR_CITY`）→ 世界地图 → 放大镜。10:54:00.009 `1056 → 1057 (25B body / 46B frame): maxMonsterLevel=3, maxResourceLevel=15`；10:54:01 logcat `PopupBox_Search`；图 181 显示 **「当前最高可挑战：3级」「搜索等级 3/3级」**（滑条满格）。10:54:16.069 点「搜索」`1042 body=18B` → `1043(775B)`；10:54:17 面板关闭，镜头定位 **(1304,1337)**，弹出「稀有蛮族 0/5」+「攻击 15」+首胜奖励（图 182）。
- **实机 B（默认值）**：不设环境变量重启服务端（默认 `_monster_max_level` 按最强队伍战力 17919 vs 怪物战力算出 30）→ 10:56:13 `1056 → 1057: maxMonsterLevel=30`；图 183「当前最高可挑战：**30级**」「搜索等级 **30/30级**」；10:56:30 `1042→1043(775B)` 后定位 (1304,1337) 弹怪详情（图 184）。
- **可复现**：先 `Set-Content server/data/hunt_state.json '{}'`（或删除后让服务端重建），默认世界直接走 主城→世界→放大镜→搜索；`1056` 不再回空包。
- **测试**：`test_batch_get_grid_point_info_1056_returns_1057`（回显 4 字段、belongCityId=200380、province 10/7、maxMonster 3/30、maxResource 15）、`test_monster_max_level_env_override_official_value`（curMaxLevel=3 且 1043.reqLevel=3）；干净环境 `run-tests.cmd` **108 项全绿**。
- **残留/如实**：①默认世界「点攻击→出征确认→1182→结算/奖励/怪消失」整链本轮未复跑（两次点「攻击」仅关闭面板，未进入 1326/1182；记入 G3b-kill，下一轮随 G4/G5 做）；②`PlayerAndAllianceShortInfoMgr.lua.bytes:126 requestNetCallback` 在进世界时仍报一条 `data nil` Lua 异常（ShortInfo 响应字段待补，非“当前最高可挑战”根因）；③D8c ⚠️（600/201/202/203 仍回退 group 1001，各池专属/概率详情/已有数量未做）；④D7 ⚠️。证据截图 181–184。


## AF. Round 62（2026-12-28）D8c：缺组奖池专属预览 + 抽取一致（自建映射；官方对照仍 ⚠️）

- **背景/监督要求**：D8 拆 D8a ✅ / D8b ✅ / D8c ⚠️；D8c 需使 600/201/202/203 等缺组池预览内容不同且与该池抽取一致，并验证「概率详情」「显示已有数量」。
- **配置事实**：`HeroRecruitTotalPool_1_replace`（story-1004/65535）仅有 group 1001..1007；600(f50=1052)/201(1019)/202(1020)/203(1021) 无分组；`HeroRecruitPosterData`/`HeroRecruitGeneralConfig`/`GameSeasonRewardConfData` 无对应奖励包列表。真实存在 `AdvancedHeroRecruitPool.pbin`（67 个奖励包 = 10 英雄 + 57 技能，f2 权重：英雄 30/37/12/7、技能 5/75/333/467；技能 f7 档位 5/4/3/2）。featured 英雄取 `HeroRecruitGeneralPool.f16`（600=52 芈月、201=19 大流士一世、202=20 李舜臣、203=21 亚瑟王）。
- **实现（`server/hero_recruit.py`）**：
  - `MISSING_GROUP_POOL_IDS=(4,8,9,10,11,12,13,15,16,19,414,512,600,201,202,203)`；`_missing_group_reward_ids(pool)` = `[2000000+featured]` + `ADVANCED_HERO_REWARD_IDS`(10) + 技能按 `SEASON_SKILL_TIERS`（201 全档 57 / 202 五·四·三 51 / 203 五·四 45；600 及其它缺组池全档 57）。600=68、201=68、202=62、203=56 个奖励包；有分组池（1/2/3/5/6/7/17/18）仍用配置分组精确映射。
  - `_draw_pool_specific(p,pool,rng)`：10% featured 卡；其余从同一预览列表按 Advanced 权重抽取——英雄包 → `_apply_hero_card`（已拥有转 19000+heroId 信物）；技能包 2020nnn → 道具 2000n（即奖励包本身发放的道具）。`_ensure_card(..., allowed=_pool_hero_ids(pool))` 使 5 连保底优先给池内未拥有英雄；10 连保底仍必得 featured。
- **单测（110 项全绿）**：`RecruitPreviewTests.test_pool_preview_1337_returns_reward_packages`（600=68 首位 2000052、2→[2000006,2000002]、201/202/203→68/62/56 首位 2000019/2000020/2000021、600≠203、202≠203）；`RecruitPoolPreviewContentTests`：①预览首项/英雄集合含各池 featured，技能数 57/57/51/45 且 202≠203；②每池 300 次 `_draw_one` + 5 连/10 连整包结果全部可映射回预览奖励包（英雄卡 1000+id / 信物 19000+id / 技能道具 20000+n）。
- **实机（默认世界，客户端重启后）**：
  - 600 万里江山：11:09:10 `1338 body=08d804 → 1337(565B)`；图 185 英雄列表首位 **芈月** + 贞德/影武者/凯撒/关羽/亨利/项楚/康斯坦丁/花木兰/女帝/弗德里希；打开「显示已有数量」→ 图 186（贞德/影武者/凯撒/亨利 拥有1，芈月等未拥有）；技能 tab 图 187（怒火猛攻/风卷残云/天地无双斩/毁灭的预示/正义裁决/光明护佑…，部分带拥有数）。
  - 203 群雄卡包：11:09:41 `1338 08cb01 → 1337(469B)`；图 188 首位 **亚瑟王** + 赛季标识；技能 tab 图 192。
  - 201 问鼎卡包：11:10:22 `1338 08c901 → 1337(565B)`；图 189 首位 **大流士一世** + 赛季标识。
  - 202 割据卡包：11:10:54 `1338 08ca01 → 1337(517B)`；图 190 首位 **李舜臣** + 赛季标识；技能 tab 图 191（首屏与 203 相同，尾部少 6 个三档技能，总数 51 vs 45 由 1337 长度与单测验证）。
  - 全过程无 Lua 报错；四池 1337 长度 565/565/517/469B，不再相同。
- **未达/如实**：①官方 1337 抓包与 1019-1021/1052 分组不可得，以上为**自建映射**（配置真实存在的高级池奖励包+权重），不能宣称与官方同池逐项一致；②「概率详情」：客户端 `Menu_HeroLotteryReward` 脚本 handler（0x4c9ec231080/0x4c9ec231100）为 `UIUtil.ShowYes(cfg.probabilityDesc, true)`；本地 story-1004/65535 池行只有 600 f39 有规则文本（“1. 每5次招募必得传奇英雄。”），201-203 无规则/概率文本；实机点击 600 的「概率详情」无弹窗、无 C2S、无 Lua 报错 → `probabilityDesc` 字段映射/数据源待确认。③「显示已有数量」已实机生效（图 186/r515）。④D8 仍不得写“完整闭环”；D7 ⚠️；G3b-kill ⚠️。


## AG. Round 63（2026-12-28）G3b-kill：默认世界完整击杀实机闭环

- **前置**：Round 61 已修 `1056→1057` 网格信息（“当前最高可挑战”3级/30级、滑条）+ 默认世界 `1042→1043` 搜索镜头定位；Round 62 客户端重启后返回主城 → 世界地图 → 放大镜 → 搜索。
- **实机时间线（默认配置，未设 `CFDG_HUNT_NEAR_CITY`/`CFDG_MONSTER_MAX_LEVEL`；hunt_state 在 Round 61 已清空 `{}`）**：
  - 11:18:27 `1042→1043(775B)` 定位到 `(1304,1337)`；`PopupBox_Search` 关闭；镜头聚焦怪并弹出「稀有蛮族 0/5」详情与「攻击 15」按钮（图 193）。
  - 点击「攻击」→ `11:18:45.055 CSHeader type=1326 body=20` → `11:18:45.056 S2C 1327 (81B) forecast-monster` → `11:18:46.113 Open stack UI Menu_MarchFloat`（图 194：1 孙武队 3 英雄、克制、优势明显，行军时间 00:00:12、消耗体力 15、战斗后自动回城、出征按钮）。
  - 点击「出征」→ `11:19:01.897 PopupBox_MarchConfirm` 风险提示（图 195：我军总兵力 1,749 / 敌军总兵数 1,500，确定出征/再考虑下）。
  - 点击「确定出征」→ `11:19:12.879 Close PopupBox_MarchConfirm` → `11:19:12.894 PopupBox_Common2_h` 舰船装配提醒（图 196：孙武队伍未装配舰船…坚持出征/装配舰船）。
  - 点击「坚持出征」→ **`11:19:22.379 CSHeader type=1182`**（actionType=2, target=9100000001, presetTeam=1）→ `ChangeEntityAction actionType=2 target=9100000001 presetTeam=1` → **`HeroHunt WIN(1182) entity=9100000001 conf=211 Lv30 teamPower=17919/12000 heroes=[14,18,16] exp=600 heroResults=[14:21→23, 18:21→23, 16:16→18] items={2020:500,2021:500,7003:30} firstKill=True copper=3000 march=9700773893801`**。
  - 服务端推送：`1183 (36B) change-entity-action+resolved`、`1028 (82B) MonsterRewardNtf(conf=211 items={2020:500,2021:500,7003:30} first={2020:200,2021:200,7003:10})`、`994 (24B) delete=[9100000001] reason=MOCR_MonsterKilled`、`1415 (277B) InViewEntityListNtf(52, killed=[9100000001])`、`552 (6375B) RootAttrNtf(hero exp/level, items, copper)`。
  - 客户端 `11:19:23.577 Close Menu_MarchFloat`；`11:19:25.664 Open PopupBox_GetItem2` 奖励弹窗（图 197：首胜 1帝国币×10、帝国币×30、技术点数×200、文化点数×200、技术点数×500、文化点数×500）；确认后 `11:19:55.096 Close PopupBox_GetItem2`，镜头处怪物消失、铜币 21.6万→21.9万（+3000）（图 198）。
  - 存档核验：英雄 `(14,23),(18,23),(16,18)`；道具 `2020=1300, 2021=1300, 7003=55`；`server/data/hunt_state.json`：`kills {211:1}`、`dead 9100000001`。
- **结论**：G3b（默认世界搜索/定位/等级显示/完整击杀/可复现）与 G3b-kill 均 ✅；G4/G5（真实行军动画/路线/撤回、真实战斗回放/战报）仍未做，打野为服务端即时结算（与 Round 53 一致）。
- **复现**：`Set-Content server\data\hunt_state.json '{}'` → 默认启动服务端 → 重启客户端 → 主城→世界→放大镜→搜索→点「攻击」→出征→确定出征→坚持出征→1182→奖励弹窗→确认。注意「攻击」按钮的实际坐标约 `(1343,284)`（预览图 1708 宽 ×1.124）。


## AH. Round 64（2026-12-28）D7：1379 热更解除客户端表补丁依赖 + 选中态去重 + 赛季页 5/10 连确认

- **热更机制（真实客户端脚本 + 官方抓包）**：
  - `ActivityConfigureUpdateConfData.pbin`（227 行）列出可热更文件：`HeroRecruitGeneralPool.pbin → HeroRecruitGeneralPool_replace.pbin`、`HeroRecruitGeneralConfig.pbin → _replace` 等。
  - 官方 1379 抓包（official_capture_big）走 `notify`(field10) `SyncSessionNotify{channel, updates[{file, revision, url, sha1sum, compress:'lz4'}]}`（CDN 清单，421 项）；客户端 `UpdateConfigMgr._OnActivityConfigureUpdateNtfHandler` 同时支持**内联 `configures`(field1)** 路径：逐项 `FileUncompressAndSave(cfg.content, self:_GetFileFullPath(cfg.filename), cfg.checksum)`，成功写文件并 `NotifyCfgPbinUpdateEnd`。
  - 实测内联格式（多次试错）：filename 必须是**短名** `HeroRecruitGeneralPool_replace.pbin`（客户端自动拼 story overlay 路径）；content 必须为 **LZ4 block 无长度前缀**（`lz4.block.compress(raw, store_size=False)`）；checksum 为 **md5(raw) 小写 hex**。raw 必须是客户端磁盘格式（XOR "encrypt" pbin，即 `s1004_pool_plus3.pbin` 55546B / 118 行，md5 `a0c88bef59ed24bd4dd97c3f5f3c672`）。测试中 raw 与 lz4 block(store_size=True)/frame/big-endian len 均报 `fail_decompress`；`lz4ns` 成功：`update finish, file length>>>1`。
  - 落盘路径：`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（overlay；启动日志 `cfg base path>>>.../res/cfg/protobuf/cfg/pbin/`、`cfg story path>>>.../res/cfg/protobuf/cfg/pbin_story/data_story_1004/`，`_CheckAllFilesMd5 length>>>1` 表示命中 1 个热更文件）。
  - 服务端实现：`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（跟踪入库）；`game_logic.build_recruit_hotfix_ntf()` 构造 1379 body（`ActivityConfigureUpdateNtf{1: ActivityConfigureUpdate{1:filename,2:checksum,3:lz4 content,4:false}}`）；`handle_message` 的 `108 Login` 回复末尾追加 `Reply(1379, ntf)`（在 552/682/109/182 之后）。`game.py` 保留 dev push（`data/push_hotfix.flag`，spec=`mode|checksum_kind|filename`）供调试。
- **纯服务端实机验证（无手工改设备表）**：
  - 主配置确认：`main/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin` = 55075B / 115 行 / md5 `a0971fababd3955ab2b8727e3aef0691`（原始 APK 版本）。
  - 清空 overlay（`rm -rf .../res/cfg/protobuf/cfg/pbin_story/data_story_1004`）→ 重启服务端/客户端；11:36:41 服务端 `S2C type=1379 (43272 bytes) note=ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)`；客户端写 overlay 55546B（11:36）；11:36:5x 打开招募页 → 图 205：左侧 **万里江山/问鼎卡包/群雄卡包/割据卡包/新人特选/潜龙出渊**，与正常热更前一致；点选问鼎/群雄/割据均显示 398 帝国币、20 技能点/抽、剩余次数与保底（图 200–202）。无热更时（原始 115 行 + 空 overlay）页面回落“周年限定·周瑜”心愿池（图 203），证明该热更确为必要且生效。
- **选中态去重（1288 field5 singular）**：`GetTimeLimitRecruitPool_S2C_Msg` 定义 field5=`SeasonCardInfo`（singular，`{id,type,endTime,packageId,poolIdList}`），旧实现循环发 3 次 → 客户端合并成 1 条（packageId=10203，poolIdList=[201,202,203]）再叠加 field1 的 201-203 → 4 条（群雄重复，r526）。修复：`_on_shelf_season_pool()`（已选池优先，否则问鼎 201）；`build_time_limit_pool_s2c` field1 排除 on_shelf 的 17+2 条，field5 只发 on_shelf 单条 → 实机恰好 3 条（图 199：群雄/问鼎/割据各 1）。单测更新 `test_hero_recruit_and_growth`、`test_all_recruit_pools_and_milestone`、`test_season_card_package_entry_and_selection`（含切 203 后 field5=203、field1 含 201/202）。
- **赛季页 5 连/10 连确认（反汇编 0x4c9e2eb0d80）**：`showCfg.poolType == HRPT_SeasonCardPackage` → `m_BtnLotteryRight:SetVisible(false)`（五连按钮隐藏）；`m_BtnLottery3`（十连）开头即隐藏 → 赛季卡包页只有单抽“普通招募 398”（图 200/201/206），保底文案“每 10 次普通招募必赠传奇”按累计单抽计数；`快速招募` 勾选项仅在活动池页出现（图 199/205）。服务端 492 对 season 池仍支持 5/10 连（4000 帝国币、200 技能点、featured 保底，单测通过）。
- **2644 选池实机（Round 64 旧状态；已由 Round 65 打开弹窗、Round 66 实机打通 2644→2645 取代，见 §AI/§AJ）**：`CFDG_SEASON_PACKAGE_SELECT=1` 重启后 1288 带 field7/8；打开招募页（图 206）→ 点群雄卡包仍直接进入 398 抽卡页，无选池弹窗、无 2644 C2S/2645；`2644→2645` 仅单测覆盖。
- **残留**：① 2644/2645 实机未通；② 官方高级招募（隐藏普通池）5/10 连按钮实机未核对；③ 热更仅在 overlay 生效（删除 overlay 回到原始 115 行）、需要客户端已加载 `UpdateConfigMgr` 且登录时接收 1379；客户端首次打开配置可能已缓存，实测登录流程中 ntf 先于招募页懒加载，自动生效成立；④ D8c ⚠️、D8a/D8b ✅、D14 ✅、G3b/G3b-kill ✅；**110 项测试全绿**。

## AI. Round 65（2026-12-28）D7：高级招募 5 连实机通过 + 2644 选池弹窗已能打开（确定灰显待解）

> 注：本节为 Round 65 时点记录；“确定灰显/2644 未通”已由 Round 66 解决（见 §AJ）；“默认关”自 Round 66 起改为默认开启；当前结论以 §AJ/§AK 为准。

- **高级招募 5 连（千机绝妙 pool 7）实机链路**：
  - 页面底部两个按钮：「普通招募 198」、**「高级招募 928」**（图 211）；顶部“2 次普通招募内必得传奇（仅限1次）”“今日招募次数上限 200”。
  - 点「高级招募 928」→ `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 928帝国币 开始招募？”（取消/确定，图 212）。
  - 点确定 → 客户端日志 `Close PopupBox_CommonDiamondConfirm_UGUI` → `Open PopupBox_NewHeroN` → `Open Menu_HeroLotteryVideo`；服务端：
    - `11:57:18.689 CSHeader type=492 body=28 200110021804500038000807400148002a04100208022a0410020803`（recruitType=5 等）；
    - `11:57:18.692 RecruitHero pool=7 x5 free=False spentSilver=928 spentGold=0 ... newHeroes=[7, 9]`；
    - `11:57:18.694 S2C 493 (108 bytes) note=recruit pool=7 x5`。
  - 视频演出（项楚/花木兰 等）→ 点「跳过全部」→ `PopupBox_HeroLotteryShowReward`「招募结果」（图 213）：新英雄 **项楚、花木兰**（均 5 星、带“新”角标）、**获得技能点 50**、顶栏资源 9999071（= 9999999 − 928）。
  - 存档核对：`coins['15']` 999999999→**999999071**（-928）、`hero_recruit.poolTotal['7']=5`、`poolDaily['7']=5`、`newHeroes=[7,9]`。
- **2644 选池弹窗（Menu_HeroesRallyRemake）实机打开**：
  - 根因：存档 `hero_recruit.season={selected:true,packageId:10203,poolId:203}`（Round 53 抽取遗留）→ `build_package_wait_select/info` 在已选池时返回空 → 1288 只有 301B、无 field7/8 → 列表无 SelectPackage 条目。此前的 env 开关其实一直生效，只是被存档状态遮蔽。
  - 重置存档 `season={selected:false,packageId:10201,poolId:0,selectPools:[201,202,203]}`（写 `server/data/push_root_attr.flag` 让服务端重载）→ `1288` **391B**（field1=19、field3、field5=1、field7=3、field8=3）→ 招募页左侧 6 条：3 条赛季卡包（有倒计时）+ 3 条 SelectPackage（无倒计时、带红点，图 207/208）。
  - 点「赛季问鼎」SelectPackage（actual≈(225,273)）→ logcat `11:56:01.262 Open stack UI, UIName: Menu_HeroesRallyRemake`（图 209）：标题“定策王姬”、必选标签、奖池预览/奖池推荐 tab、“卡池选择 1/3”、“剩余复刻时间 29天23:58:00”、确定按钮灰显。
  - 点确定 actual≈(955,910) 无反应、服务端无 2644 C2S/2645；back 键关闭（11:56:42 `Close stack UI, UIName: Menu_HeroesRallyRemake`，图 210）。
  - 待查：`Menu_HeroesRallyRemake` 脚本未在现有 mem6 dump 中（`find ... -iname '*rallyremake*'` 无结果），弹窗“卡池选择”无选项可能因缺少脚本/配置数据源或 `RecruitPoolPackageConfig` 行；需在弹窗打开时做新内存 dump 定位确定按钮启用条件与选项渲染来源。
- **开关实现**：`server/hero_recruit.py::_season_package_select_enabled()`——env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag` 存在则 1288 增发 field7/8；默认关（保持 3 条赛季卡包）；flag 每次 1287 实时读取、免重启。
- **测试与残留**：`run-tests.cmd` 110 项全绿（本轮无新增测试；`server/hotfix/` 已跟踪，`server/data/*.flag` 不入库）；证据图 207–213。
  - 残留：① 选池弹窗“卡池选择 1/3”空、确定灰显 → 2644/2645 仍未实机通；② 高级招募 10 连实机未核对（千机绝妙页仅 198/928 两按钮）；③ 官方高级招募是否仅部分池/活动期出现 10 连按钮待对照；④ D8c ⚠️；D14/G3b/G3b-kill ✅。

## AJ. Round 66（2026-12-28）D7：2644→2645 选池实机打通（定策王姬 1/1 确定可用 + 配置热更）

- **新内存 dump（弹窗打开时）**：PID 40251（后 41797），弹窗开着时从 `/proc/<pid>/mem` 抓 1GB 匿名区 `0x3836c000000-0x383ac000000`（page=943112192）→ `analysis/mem7/arena.bin`（1GB，不提交）；新基址 0x3836c000000 下找到 `@./Module/HeroLottery/UI/Menu_HeroesRallyRemake.lua.bytes`（mem6 未加载该脚本）。新增 `analysis/dump_proto7.py`（Lua 5.4 反汇编：修正 SETFIELD/SETTABUP 操作数 B=键常量/C=值、长字符串（>40 字符）解码、JMP 目标）。
- **`Menu_HeroesRallyRemake` 逻辑**（mem7 地址）：
  - `InitUIWithParam` 0x38372953e00 L144-159：`self.data=ctrlData.data`；`self.cfg=mgr.herolottery.cfg:GetRecruitPoolPackageConfigByPoolPackageId(self.data.data)`；`isNotShowRecom=cfg.isNotShowRecom`；`selectIndex={}`；`totalSelectCnt, defaultSelectPools = self:GetTableInfo()`；`for _,v in pairs(defaultSelectPools) do selectIndex[v]=true end`；`RefreshUI()`。
  - `GetTableInfo` 0x38372953d80 L119-142：先查 `mgr.userAttr.seasonData.playerHistoryStoryInfo.joinStorys` 与 `cfg.storyInfo` 匹配（storyId + intoCnt 的 beginZone/endZone 区间）→ 返回该条目的 totalSelectCnt/defaultSelectPools；无匹配则回退 `cfg.totalSelectCnt, cfg.defaultSelectPools`。
  - `RefreshUI` 0x38372953f80 L161-188：`cacheAllPool={}`；`for _,v in ipairs_safe(cfg.poolInfo) do if not TblUtil.Contains(data.netInfo.forbidPoolId, v.poolId) then table.insert(cacheAllPool,v) end end`；`m_ListBox:DelAllItems(); m_ListBox:AddItem(255, cacheAllPool)`；`a=GetTableLength(selectIndex)`；`m_LabNowNum:SetTextContent(tostring(a))`、颜色 `(total<=count)`；`m_LabNextNum:SetTextKey('Lottery_Wish_Num_Limit'); SetDataNumber(totalSelectCnt)`；`m_Btn:SetEnable(总选数 <= 已选数)`（L24 LE A=2 B=1 k=1）。
  - 列表项 show 0x38372954300 L252-311：`isDefault` = `defaultSelectPools` 里是否有 `v == item.poolId`；`m_PanBi:SetVisible(isDefault)`（“必选”标签）、`m_PanTogImg:SetVisible(not isDefault)`；`if isDefault then m_Tog.isOn = (selectIndex[item.poolId] == true)`；`cfg=GetHeroRecruitGeneralPoolById(item.poolId)`、`cfg.param`、`isNotShowRecom` 控制推荐按钮。
  - `OnClickSelect` 0x38372633e00 L36-58：`tips` 非空时弹 `PopupBox_Hero_Reset`（逐条消费）；为空直接 `ReqSelectPool()`（0x38372952780 L65-81）→ `mgr.herolottery.Net:SelectRecruitPackagePool(self.data.data, pools)`，pools 来自 `pairs(selectIndex)`。
  - `HeroLotteryMgr` 0x3836ededc00 L742-765：`data={data=v.packageId, netInfo=v, listItemType=SelectPackage, sort=cfg.sort}`。
- **配置根因与热更（自建规则）**：`RecruitPoolPackageConfig` story-1004（设备 `main/.../data_story_1004/RecruitPoolPackageConfig_replace.pbin` = `analysis/apk_story/s1004_...`，md5 `dcd027d6e21541a895657076311e097b`，14 行）——10201/10202/10203 行：`f1=id`、`f2 poolInfo=[{1:201,5:1,6:3998}]`、`f3 totalSelectCnt=3`、`f4 defaultSelectPools=[201]`（packed varint `c9 01`）、`f7=20`、`f8=2`、`f9..=名称/图标/场景`。单池却要求选 3 个 → 确定不可用。`analysis/build_rppc_hotfix.py` 解密后仅把三行 `18 03`→`18 01`（其余 11 行不变），重新加密为 `server/hotfix/RecruitPoolPackageConfig_replace.pbin`（10722B）。`game_logic.build_recruit_hotfix_ntf()` 同一 1379 内按 `HOTFIX_FILES` 发两条 configure；实测 1379 43272→49715B，客户端 overlay 两文件（`HeroRecruitGeneralPool_replace.pbin` 55546B + `RecruitPoolPackageConfig_replace.pbin` 10722B），logcat `update finish, file length>>>2`。
- **实机（默认配置、无 flag）**：12:12 重启 → 12:13:09 `1288 (390 bytes)`（field7=3/field8=3）→ 图 214 列表 6 条 → 点「赛季割据」→ `12:13:27 Open stack UI, UIName: Menu_HeroesRallyRemake` → 图 215 “卡池选择 1/1、确定高亮” → 点确定 → `12:13:31.005 CSHeader type=2644 body=7 08da4f1202ca01` → `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `S2C 2645 (25 bytes)` → `1288 (300 bytes)` → `12:13:32.382 Close stack UI` → 图 216 三张赛季卡（问鼎/割据/群雄卡包）+ 割据页“普通招募 1 / 每 5 次普通招募必赠传奇”；存档 `season={selected:true,packageId:10202,poolId:202,selectPools:[202],selectedAt:1798431211}`。上一次 flag 模式同流程（r604/r605，2644 `12:10:52 body=7 1202ca0108da4f`，字段顺序 field2 先/field1 后）也通过。
- **代码/测试**：`_season_package_select_enabled()` 默认 True（env `CFDG_SEASON_PACKAGE_SELECT=0` 关闭；flag 强制开）；`server/data/season_package_select.flag` 已删；`test_protocol.py` 登录 1379 断言增加第二条 configure（`RecruitPoolPackageConfig_replace.pbin`、md5 32 字符、lz4>1000B）；干净 `run-tests.cmd` **110 项全绿**。
- **残留**：① `totalSelectCnt=1` 为自建规则（本地 10201-10203 配置与单池矛盾），待官方对照；未选池时列表 6 条（3 赛季卡 + 3 SelectPackage）为自建规则（选中后 3 条）；② 高级招募 10 连实机未核对（千机绝妙页仅 198/928，无十连按钮）；③ D8c ⚠️；D14/G3b/G3b-kill ✅。

## AK. Round 67（2026-12-28）D7：监督纠正 + 重登保持 + 10 连按钮脚本级结论 + 选池可选项呈现说明

- **旧结论纠正（保留历史、标注取代）**：`analysis/d7_evidence.md` §5 标题/首行、§6 残留项改为“Round 64 旧状态，已被 Round 65/66 取代”；D7 行 Round 64 句改为“**2644 选池（Round 64 旧状态，已被 Round 65/66 取代）**”；§AI 顶部加注“确定灰显/2644 未通已由 Round 66 解决”；§AH 2644 条目标注 Round 64 时点。当前结论：2644→2645 实机通过（§AJ）。
- **重登保持实机**：`12:15:08.482 Login_C2S uid=7116277387` → `12:16:04.892 1287` → `12:16:04.894 S2C 1288 (300 bytes)`；`hero_recruit.season={selected:true,packageId:10202,poolId:202,selectPools:[202]}` 保持；图 218/r609 仍为 `万里江山/问鼎卡包/割据卡包/群雄卡包/新人特选/潜龙出渊`，割据页“普通招募 1 / 每 5 次普通招募必赠传奇”（与选池后图 216 一致）。
- **高级招募 10 连脚本级结论（无 10 连入口）**：`Menu_HeroLotteryMain_UGUI`（mem7 0x3836eeb0d80 `InitBtnUI` L2369-2561）instr 12-15 无条件 `m_BtnLottery3:SetVisible(false)`（同时隐藏 m_LabDiscount_Lottery3/m_PicDiscount_Lottery3/m_LabLevelup3）；instr 62-65 仅设 GID；全脚本 `m_BtnLottery3` 仅 3 处引用（初始字段配置 0x3836ee6cf80、OnCreate 监听 0x3836ee6d000 instr 302、InitBtnUI 隐藏/GID），**无任何 `SetVisible(true)`**。可见按钮：instr 67-75 `m_BtnLotteryLeft`（单抽 198）与 `m_BtnLotteryRight`（HRT_Five，高级招募 928）默认可见；赛季卡包/ YingJie/ hideFiveBtn 隐藏 Right；unlockBtnNum 规则只对 Right SetVisible(true)。无 `m_BtnLotteryTen`/`BtnTen`/`LotteryTen` 常量。→ 客户端没有十连按钮；最高为五连（实机通过，图 211–213）；服务端 492 仍支持 10 连（单测，无客户端入口）。
- **选池弹窗“可选项”呈现（如实）**：图 215/r607 显示顶部「必选」标签（`m_PanBi`，`defaultSelectPools` 命中 `item.poolId`）+「卡池选择 1/1」+「确定」高亮可点；点击→2644→2645→刷新→重登保持（§AJ + §AK 上条）。本地 `RecruitPoolPackageConfig` 10201–10203 `poolInfo` 项仅有 `poolId/5:1/6:3998`，缺 `bgAtlas/bgSprite_h/bgSprite_v`（item 字段 2/3/4）与 `textAtlas/textSprite_h/v`（7/8/9），故卡片底图/文字不渲染，仅「必选」标签可见；arena 中无问鼎/割据/群雄专用 `artfont_n_txds_*` 文字 sprite，不伪造美术 → 记 ⚠️ 残留（候选卡片美术资源待官方对照）。
- **结论**：D7 保持 ⚠️（功能链路 2644→2645→落盘→重登保持已实机通过；自建规则 `totalSelectCnt=1`、未选池 6 条列表、候选卡片美术缺失待官方对照）；D8c 保持 ⚠️（未变）；测试保持 110 项全绿。

## AL. Round 68（2026-12-28）G4：服务端计时行军 → 到达时刻结算（打野）

- **实现**：`hero_hunt` 新增 `MARCH_KEY/march_cost_time/start_march/start_attack_march/pending_marches/pending_march_count/advance_marches/advance_due_marches`；`HuntStore.get` 恢复 `marches`；`game_logic` 1182 活怪 → `start_attack_march` 回 `1183 resultList{1:marchId,2:teamId,3:0}`（不立即推 1028/994/1415/552）；`game.py` `_tick_loop` 1s 唤醒条件加 `pending_march_count`，`_tick_once` 调 `advance_due_marches` 推通知帧+552 并记 `tick: march ... arrived`。1327 `costTime` 与行军耗时共用 `march_cost_time`（默认 120 world units/s；`CFDG_HUNT_MARCH_SECONDS` 覆盖）。
- **单测 112 项全绿**：`test_change_entity_action_1182_hunt_settlement` 重写为两阶段（1183-only → early 不结算 → arriveAt 结算 1028/994/1415/552 + dead + 经验/经验物品）；新增 `TimedMarchTests` 2 项（持久化/新 Store 实例恢复/到期前不结算/到期清空+杀怪+升级；1327 cost==march cost + env 覆盖）。
- **实机时间线**（默认配置；`hunt_state.json={}`；12:21:5x 重启登录）：`12:22:19 1042→1043` → 点攻击 `12:22:30 1326→1327`、`Menu_MarchFloat` 显示行军时间 **00:00:12**（图 219/r614）→ 出征 → 确定出征（`PopupBox_MarchConfirm` 图 220/r616 为“强行出征”确认：士兵数量差距悬殊，3s 倒计时；原 R63 “确定出征”坐标 719,809 命中）→ 强行出征 → 舰船装配提醒（图 221/r617）→ 坚持出征 (718,794) → **`12:23:17.609 1182 body=32`** → `12:23:17.611 HeroMarch START(1182) march=9700773946101 target=9100000001 conf=211 cost=12s arriveAt=1798431809610 heroes=[14,18,16] power=18969` → `12:23:17.612 S2C 1183 (35 bytes) march-started(in 12s)`。
  - 行军中：`12:23:18.813 Close PopupBox_Common2_h`、`12:23:18.828 Close Menu_MarchFloat`；r618（+2s，图 222）与 r619（+5s，图 223）世界画面停在 (1304,1337)、怪物仍在，**无可见行军部队实体/路线/进度动画**。
  - `12:23:30.432 tick: march 9700773946101 arrived target=9100000001 won=True heroes=[14,18,16] exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000`（到达后 ~0.8s 命中）；`12:23:33.713 Open PopupBox_GetItem2`「恭喜获得」奖励弹窗（图 224/r621：首胜帝国币 10/30、2020×200/500、2021×200/500）→ 确认 (955,820) → `12:23:51.896 Close` → 怪物消失、铜币 21.9万→**22.2万**（图 225/r622）。
  - 存档：`heroes 14:(25,0) 18:(25,0) 16:(20,0)`、`items 2020=2000,2021=2000,7003=95`、`coins['2']=222805`；`hunt_state.json` kills {211:1}、dead 9100000001、marches []、march_seq 2。
- **结论**：G4 由 ❌ → ⚠️（服务端计时/到达结算/奖励延迟出现已实机；G3b/G3b-kill 复验 ✅）；残留：客户端行军实体/路线/动画（需 MarchInfo/实体/路线推送）、撤回 533/回城行军、982 其它 action。G5 仍 ⚠️（真实战斗/战报/多队未做）。D7 ⚠️（Round 67 结论）、D8c ⚠️ 未变。

## AM. Round 69（2026-12-28）D11 英雄升级实机闭环 + D12 技能升级弹窗定位

- **D11 实机 before/after**：先在英雄面板（`Menu_HeroListN`）记录 before（图 226/r624）：曹操 25 级(0/300)、孙武 25 级、腓力四世 20 级；曹操领兵 10000、武力 185.00、守备 203.50、谋略 166.50、摧城 92.50。重置 `hunt_state.json={}` 后触发 `UpdatePlayerView`（拖动地图）→ 服务端 `12:26:49 S2C 994 (3544B) full=53` + `1415 (282B)` 重新渲染怪物 → 点怪/攻击 (1150,170) → `12:27:21 1326→1327` → 出征/确定出征/强行出征/舰船提醒/坚持出征 → `12:28:03.911 1182` → `12:28:03.913 HeroMarch START(1182) march=9700773909111 target=9100000001 conf=211 cost=12s` → `12:28:15.928 tick: march arrived won=True exp=600 items 2020:500/2021:500/7003:30 copper=3000` → `12:28:19.180 PopupBox_GetItem2` 奖励弹窗 → 确认 → 重新打开英雄面板（12:28:31 `Menu_HeroListN`，图 227/r635）：**曹操 27 级(0/300)、孙武 27 级、腓力四世 22 级**；领兵 **10800**、武力 **195.00**、守备 **214.50**、谋略 **175.50**、摧城 **97.50**。存档 `heroes 14:(27,0) 18:(27,0) 16:(22,0)`、items 2020=2700/2021=2700/7003=135、coins['2']=225805。→ D11 ✅（经验满自动升级；248/6007 材料升级仅单测）。
- **D12 弹窗定位（仍 ⚠️）**：英雄面板点技能“对酒当歌”(actual≈(1228,961)) → `12:28:48.995 Open stack UI, UIName: PopupBox_HeroSkillLevelUp`（图 228/r636）：标题“技能/曹操”，技能位 对酒当歌（主将技，已选）/天下归心(1)/+/锁；对酒当歌 怒气消耗 400.0、描述回复率 630.00% 谋略加成、全体 20.00% 武力谋略 15s、初始怒气 200；右下圆形箭头图标。滑动说明区、点圆形箭头图标 (1695,416) 无变化、无 1024/1025 C2S、无新弹窗；页面未见“升级”按钮 → 升级入口未定位；`PopupBox_HeroSkillLevelUp` 脚本未在现有 mem7 dump（弹窗打开后才加载），需弹窗打开时新 dump 反汇编。
- **附注（运维）**：手动重置 `hunt_state.json={}` 后，客户端因已收到 1415 删除不会自动重新渲染怪物；需触发 `UpdatePlayerView`（拖动地图/重进世界）让服务端重推 994 full + 1415（12:26:49 实测）。或重启客户端。
- 本轮无代码/测试改动（仅文档+实机证据）；`run-tests.cmd` 112 项保持全绿。D7 ⚠️、G4 ⚠️、G5 ⚠️、D8c ⚠️ 未变。

## AN. Round 70（2026-12-28）G4 客户端可见行军部队实体·第一版 + G3b-kill 行纠正

- **G3b-kill 行纠正**：按监督意见，G3b-kill 证据列改为：~~Round 63 旧即时结算（划除保留历史）~~ + “**Round 68 起（现行行为）**：1182 先登记 12s 计时行军 → 仅回 1183 → 到达 tick 才结算并推 1028/994/1415/552 → 奖励弹窗 → 怪消失、铜币 +3000；复验图 219–225，Round 69 再次复验图 226/227”。
- **WET_Army 实体推送**：`world.build_march_world_entity`（WET_Army=4、MS_Moving=1、army 组件 4 + position 206；moveAttr 含 srcPoint/dstPoint/pathPoint{xArray=[262100,260900],yArray=[266500,267400]}/startTick/endTick/targetInfo、combatAttr(5){combatState=0}、presetTeamId=1、posAttr）；`game_logic` 1182 行军分支：`1183` 后追加 `994 (full=54 + march)` + `1415 (54 + march)`（`HeroMarch ENTITY push march=9700773890711 WET_Army armyState=MS_Moving path=(262100,266500)->(260900,267400) team=1`）；`game.py` 到达 tick 追加 `994 deleteInfo[marchId]`；env `CFDG_MARCH_ENTITY=0` 关闭。单测 `test_change_entity_action_1182_hunt_settlement` 更新为 `[1183, 994, 1415]` 并断言 994 full 含 WET_Army(4) 实体（compat 含 4、206）与 1415 含 marchId/monsterId；112 项全绿。
- **实机（两次）**：12:35:32 与 12:38:18 两次打野，行军中世界地图 (1304,1337) 出现 **部队 BattleHead**：圆形头像（红环）+ “备军” + “[联盟]简玩家名称七个字” + “100K” + “x2” + **“前往驾乘中”**（图 229–231/r645、r646、r651）；怪物仍在。到达 `12:38:30.646 tick: march arrived won=True exp=600 copper=3000` → `12:38:33.863 PopupBox_GetItem2` 奖励弹窗（图 232/r652）→ 确认 → 部队标记与怪物都消失、铜币 22.8万→23.1万（图 233/r653）。
- **残留（G4 保持 ⚠️）**：① 客户端 Lua 报错 `Outside/Army/Entity/OutsideNormalArmyEntity.lua.bytes:1419: attempt to index a nil value (field 'combatAttr')`，`BattleHeadItemNamePreIcon.lua:25`、`BattleHeadItemBase.lua:86/105` 同类；补 `army.combatAttr(5){combatState=0}` 后仍报 → 需在部队实体加载时新内存 dump `OutsideNormalArmyEntity.lua` 定位 `combatAttr` 来源；② 铭牌为占位数据（“简玩家名称七个字”/100K/x2），未带真实 hero/troop/兵力；③ 部队图标停在目标点，无路径插值移动/路线描边（未用 marchPathPoint/marchInfo 等真实行军表现字段）；④ 撤回 533/回城行军、`CreateMarch2 982` 其它 action 未做；`_tick_once` 删除帧无单测（实机验证）。
- G4 仍 ⚠️；G5 ⚠️、D7 ⚠️、D8c ⚠️ 未变；测试 112 项全绿。

## AO. Round 71（2026-12-28）D11 口径纠正：D11a 经验自动升级 ✅ / D11b 材料升级 ⚠️

- 监督指出：Round 69 把 D11 整行由 ⚠️ 改 ✅，但验收栏自述“HeroLevelUp 248/6007 材料升级仅单测、本地无经验道具、面板无手动入口”，且行标题含 AddHeroExp 2897，均无实机证据；本轮实际只验证了“打野经验→自动升级→英雄面板刷新”。
- 纠正：D11 拆为两行——
  - **D11a 英雄经验自动升级 ✅**：打野 +600 exp ×2 → 曹操/孙武 25→27 级、腓力四世 20→22 级；领兵 10000→10800、武力 185→195、守备 203.5→214.5、谋略 166.5→175.5、摧城 92.5→97.5（图 226/227）；存档 heroes 27/27/22；面板无手动升级按钮（经验满自动升级）。
  - **D11b 材料/经验道具手动升级（HeroLevelUp 248/6007→249/6008、AddHeroExp 2897→2898）⚠️**：仅后台实现+单测；本地 `ItemConfData` 无经验道具；面板未见手动“升级”入口 → 无客户端入口实机证据，不以单测冒充实机；待找到官方道具来源/入口或确认此版本无手动入口后再实机验收。
- 同步：`analysis/d11_evidence.md` 标题/小节改为 D11a/D11b；README §40、更新记录 §65 的 “D11 ✅” 表述补注拆分纠正。

## AP. Round 71（2026-12-28）G4：mem8 定位 combatAttr 来源（ECT_Common_BaseCombat=201）+ 组件修复（报错消除；可见性待查）

- **mem8**：`CFDG_HUNT_MARCH_SECONDS=120` 重启服务端（forecast/march 均 120s），`12:42:38.731 HeroMarch START march=9700773957291 cost=120s`；行军中抓 pid 46354 的 1GB 匿名区 `0x4885c000000-0x4889c000000`（page=1216724992）→ `analysis/mem8/arena.bin`（1GB，不提交）；`analysis/dump_proto8.py`（base=0x4885c000000）。mem8 含 `@./Outside/Army/Entity/OutsideNormalArmyEntity.lua.bytes`（250 protos）。
- **反汇编**：`OutsideNormalArmyEntity.OnRefresh_combatState`（0x48867dff500 L1410-1499）instr 6-19：`wrap=ArmyDataFactory.GetCombatDataWrap(mapEntityData)`；nil 时 `StaticCombatArmy(wrap)`；`combatAttr=R3.combatAttr`。`OutsideArmyDataBase.RefreshByEntityAttr`（0x48867a94c80 L67-168）常量 `WorldUtil.GetAttrComponent(attr, EntityComponentType.ECT_Common_Move/ECT_Common_Position/ECT_Common_BaseCombat/ECT_Common_Troop/ECT_Common_Group/ECT_Common_Plunder/ECT_Self_Army...)`。`ResKeywords.pb`：`ECT_Common_BaseCombat=201`（union.201=proto_CombatAttr）、`ECT_Common_Troop=205`、`ECT_Common_Position=206`、`ECT_Common_Move=207`、`ECT_Self_Army=4`。→ 根因：WET_Army 实体缺 `201 baseCombat` 组件（此前把 combatAttr 放在 army(4) 内无效）。
- **修正 `world.build_march_world_entity`**：compat 增 `201 proto_CombatAttr{6:0}`、`205 proto_TroopAttr{heroes{mainHero:CombatHero{heroId,level}}, mainHeroId, soldiers{id,number,alive}, dressUp{} }`（主将=march.heroIds[0]=14 及 player.heroes 等级；士兵=req soldiers 合计 1500、soldier_id=player.soldier_counts[0].id）、`207 proto_MoveAttr`（同 army.moveAttr）；保留 4 army 与 206 position。
- **实机复测（默认 12s；清 hunt_state；12:45:2x 客户端重启）**：`12:45:50 1326→1327`、`Menu_MarchFloat` → 出征/确定出征（12:46:04 关闭）/强行出征（12:46:11 弹出）→ `12:46:16.912 1182` → `12:46:16.914 HeroMarch START march=9700773939121 target=9100000001 conf=211 cost=12s power=22819` → `12:46:16.915 ENTITY push` → `1183/994(full=54+march)/1415(54+march)`；`12:46:18.112 Close Common2_h`、`12:46:18.128 Close Menu_MarchFloat`。**logcat：`OutsideNormalArmyEntity.lua:1419 combatAttr nil`、`BattleHeadItemNamePreIcon.lua:25`、`BattleHeadItemBase.lua:86` 全部消失**（仅余无关既有 `COCRaidMgr.lua:224 playerRaidScene nil`）。`12:46:29.027 tick arrived won=True exp=600 copper=3000` → `12:46:32.246 PopupBox_GetItem2` 奖励（图 235/r671）。
- **新问题**：行军中截图 r670（约 12:46:26，图 234）未见部队 BattleHead/部队图标（R70 未补 201 时同一时段可见 BattleHead“前往驾乘中”但伴随 Lua 报错）。判断：补 `207 move`/`baseCombat` 后 `OnRefresh_combatState`/`OnRefresh_moveComponent` 正常执行；BattleHead 可见性受 `combatState=CS_None` 或 `CanShowBatttleHead`/`ArmyUIState` 或 moveAttr 时间基数（gameTick vs startTick/endTick）影响，需下一轮做对照实验（仅 201 不补 207 / combatState=CS_Fighting / 补 enemyEntityId 等）定位。
- **结论**：G4 仍 ⚠️（`combatAttr` 根因已解、Lua 报错消除、到达结算正常；行军中部队可见表现/路线/移动插值/撤回 533/回城未完成）。G5/D7/D8c 未变。

## AQ. Round 72（2026-12-28）G4：对照实验（201+205、去 207）→ BattleHead 可见 + 真实玩家名 + Lua 报错消除

- **实验**：compat 保留 `4 army` + `201 baseCombat{combatState=0}` + `205 troop`（主将 14/等级、士兵 101001003×1500）+ `206 position`，去掉 `207 move`；单测 112 项全绿。
- **实机（默认 12s；清 hunt_state；12:49:3x 重启客户端 pid 47833）**：`12:50:00.731 1326→1327`、`Menu_MarchFloat`；出征/确定出征/强行出征/坚持出征 → `12:50:26.339 1182` → `12:50:26.341 HeroMarch START march=9700773933391 target=9100000001 conf=211 cost=12s heroes=[14,18,16] power=23169` → `12:50:26.342 ENTITY push WET_Army MS_Moving` → `1183/994(full=54+march)/1415(54+march)`。
  - **r681（图 236，约 +3s）**：世界地图 (1304,1337) 怪物处出现 **部队 BattleHead**：圆形头像（红环）+ 下方 **真实玩家名“本地领主”**；logcat 无 `combatAttr nil`、无 BattleHeadItemNamePreIcon/BattleHeadItemBase 报错（仅既有无关 `COCRaidMgr.lua:224`）。
  - **r682（图 237，约 +8s）**：BattleHead 不再显示（仅怪物/资源/城）；可见性短暂/间歇。
  - **到达**：`12:50:39.339 tick: march 9700773933391 arrived won=True exp=600 items 2020:500/2021:500/7003:30 copper=3000` → `12:50:42.612 PopupBox_GetItem2` 奖励弹窗 → 确认 → r684（图 238）怪物与部队均消失；存档 heroes 14/18/16=(30,0)/(30,0)/(30,0)、coins['2']=237805（+3000）。
- **结论**：G4 仍 ⚠️——BattleHead 可见（真实玩家名、无 Lua 报错）是相对 R70（可见但有报错）/R71（无报错但不可见）的改善，但可见性不持久、无路线描边/移动插值/“前往驾乘中”行军文案、撤回 533/回城与 982 其它 action 未做。G5/D7/D8c 未变；测试 112 项全绿。

## AR. Round 73（2026-12-28）F3/G5：战报详情“详情对比”真实 UI 打通（846/847 + 1471；F3 ❌→⚠️）

- **客户端研究（mem8）**：`MailDataCenter.GetBattleDetailReport`（0x4885f9fd480）→ `RequestGetBattleReport`（0x4885f9fd500）发 `Req_GetBattleReportDetail_A2S`(846)；新消息 `Req_GetBattleReportDetailNew_A2S`(2782) 由 `m_UseNewDetailMsg` 控制；`_OnBattleReportDetailNtf`（0x4885f9fbb00）处理 1471：`key.subReportId` 须等于 `m_CurSubReportId`，`m_BattleDetailInfo.leftSide/rightSide` 来自 `subReport.leftSide/rightSide`（repeated BattleReportTeamPerformance），`hasMore` 控制续拉。协议 ID：846/847、2782/2783、1471（`hunt_msg_ids.py` 对齐）。
- **请求取证（修复前）**：12:55:13 点“详情对比” → `846 body=8 0a06180108012000`（zoneId=1,subReportId=1,gmCopyOnline=false）+ `727`（含 m_BtnDetail 点击上报）；旧服务回 `847 generic-empty` → 客户端 `reply ‘RequestGetBattleReport’ error!` 无 UI。
- **服务端实现**：`player_data.build_battle_report_detail`（847/2783 + 1471；`PlayerBattleReportStatistic` 我方 join1500/kill560/die61/serious56/minor57/left1326，敌方 join1600/kill61/die560/serious520/minor520/left0；`BattleReportTeamPerformance{soldierResults, heroInfo{3:mainHero,4:heros,5/6 damages}, profiles, uid, battleTimeMs}`；**两端显式 heroInfo**：我方 3 英雄 14/18/16（30 级，star=5），敌方空 message）；`game_logic` `t in (846,2782)` → 回 847/2783 + 推 1471。单测新增 `test_battle_report_detail.py` 2 项（114 项全绿）。
- **实机演进**：12:58:18 首次 `846 → 847(84B)+1471(197B)`，`PopupBox_MailBattleAssemblyDetail` 打开但 `heroInfo nil`（`Pan_MailBattleAssemblyDetail_P1.lua:163`）→ 模板占位（r701）；13:00:30 仅我方 heroInfo → 仍报错（敌方 nil）；13:02:18 两端 heroInfo → `847(84B)+1471(357B)`，UI 打开且**无 heroInfo Lua 报错**。
  - 图 239/r703：标题“详情对比”；领主 1500 精锐剑士 vs 资源地守军·一队 1600；战斗时长 00:00:42；英雄配置：**孙武 30 级 / 孙武 30 级 / 曹操 30 级**，敌方 3 格“无英雄”。
  - 图 240/r704：数据统计：出手顺位 孙武/孙武/曹操 vs 无英雄×3；总伤害 30000/30000/30000；普攻总伤害 22000；真实伤害 0；武力技能总伤害 8000；谋略技能总伤害 2000；总治疗 0；沉默 0。
- **残留**：① `MailDataCenter reply ‘RequestGetBattleReport’ error! ---curIndex>>>0---total>>>1` 日志仍出现（UI 正常打开；疑 847 的 errorCode/totalPartNum 判定口径 {m_CurIndexPackage vs totalPartNum}，待查）；② 技能详情/部队加成页签未逐项验收；③ 每英雄伤害为沙盒自建分配（总 30000/普攻 22000/武力 8000/谋略 2000），非真实回合回放统计；④ 概览 `BattleReportMvp`/“城池英雄未驻防”仍占位；兵力曲线/多子报告/`GetBattleReportV2(1225)`/观战未做；⑤ G5 仍 ⚠️（真实战斗协议/CSBattleResult/回放/多队未接）。

## AS. Round 74（2026-12-28）G4：BattleHead 持续可见 + 白色行军路线（CS_Fighting + enemyEntityId）

- **精确时序复核（修正 R72 口径）**：设备 `date +%H:%M:%S` 打点截图——R72 模式（201+205、无 207、combatState=0）：`13:06:28.198 HeroMarch START march=9700773951981 cost=12s`，arriveAt 13:06:40.198（tick 到达 40.546）；r710（约 31.3，+3.1s）头像+“本地领主”可见；**r712（约 36.3，+8.1s，仍在行军中）已消失**；r715（+15s）奖励弹窗（Open 13:06:43.796）。→ `ArmyUIState.Name` 名牌约数秒后自动隐藏；监督“+8s 消失”判断正确（R72 r682 也是同类现象而非到达后）。
- **修正**：`world.build_march_world_entity` 的 `4 army.combatAttr(5)` 与 `201 baseCombat` 由 `combatState=0` 改为 `proto_CombatAttr{6:CS_Fighting(1), 7:enemyEntityId=march.targetEntity, 10:firstEnemyEntityId=target}`（`ResKeywords`: CS_None=0/CS_Fighting=1/CS_Defeated=2/CS_Finish=3）；`OnRefresh_combatState` 在 Fighting 时 `CanShowBatttleHead`→`SwitchUIState(ArmyUIState.Battle)`，不再按 Name 名牌计时隐藏。无 207 move（保持 R72 的 201+205）。单测 114 项全绿。
- **实机 Run A（13:09；清 hunt_state；13:08 重启客户端）**：`13:09:32.374 1182` → `13:09:32.376 HeroMarch START(1182) march=9700773893741 target=9100000001 conf=211 cost=12s arriveAt=1798434584374 heroes=[14,18,16]` → `13:09:32.377 ENTITY push WET_Army MS_Moving` → `13:09:44.653 tick: march arrived won=True exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000` → `13:09:47.913 Open PopupBox_GetItem2`。
  - r720（约 13:09:41.5，**+9.1s**，图 241）：**BattleHead 持续可见**（红环头像+血条 1500+“本地领主”）+ **白色行军路线**从左侧（城方向）连到部队头部；r721（约 42.5，**+10.1s**，图 242）同见；r723（约 45.3，**+12.9s**，到达后 0.6s，图 244）：头像+路线消失，部队到达怪物点。
- **实机 Run B（13:12；13:11 重启客户端）**：`13:12:08.146 1182` → `HeroMarch START march=9700773951471 cost=12s` → `13:12:20.938 tick arrived won=True exp=600 copper=3000` → `13:12:24.214 Open PopupBox_GetItem2`；r731（约 13:12:19.3，**+11.2s**，到达前 ~1.6s，图 243）：头像+血条 1500+“本地领主”+白色路线仍在；r730（+9.3s）同见；r733 之后消失。
- **残留（G4 仍 ⚠️）**：① 部队头部/图标位置固定在目标点（+9.1/+10.1/+11.2s 位置相同），未见沿路线的位置插值移动动画；② 路线为城方向到部队的白色直线（未用 marchPathPoint、是否随移动更新未验证）；③ 撤回 533/回城行军、`CreateMarch2 982` 其它 action 未做；④ 早期 +1~+8s 未逐秒截图（R72 无战斗态 +3.1s 可见；本模式 +9.1~+11.2 覆盖中后段至到达前）；⑤ 无“前往驾乘中”行军文案（当前为战斗态血条 UI）。
- 证据图 241–244；G5/D7/D8c 未变。

## AT. Round 75（2026-12-28）F3/G5：战报详情修复——英雄重复/缺失（孙武/曹操/腓力四世）+ reply error 清除 + 四页签验收

- **监督验收（Round 73）指出的数据错误**：图 239/240 三格“孙武/孙武/曹操”，腓力四世被挤掉。根因 `heroInfo = mainHero(entries[0]) + heros(全部 entries)`，客户端按“mainHero + heros 前两项”渲染 3 格 → entries[0] 重复。修复 `heros = entries[1:]`；伤害数组仍给 3 项（沙盒自建分配）。
- **reply error 根因**（反汇编 `MailDataCenter`）：`RequestGetBattleReport` 在 847 回调校验 `m_CurIndexPackage == totalPartNum`；`_OnBattleReportDetailNtf` 收到 1471 才把 `m_CurIndexPackage` 0→1。此前先 847 后 1471 → 回调时 curIndex=0/total=1 → 报错。修复：`game_logic` `t in (846,2782)` 回复顺序改为 **[1471, 847/2783]**。
- **单测**：`test_battle_report_detail.py` 更新——顺序 [1471,847]/[1471,2783]；heroInfo 断言 mainHero=14、heros=[18,16]（14/18/16 互不重复）、伤害数组 3 项、敌方 heroInfo 空 message；**114 项全绿**。
- **实机（13:15 重启服务端+客户端；默认配置）**：`13:16:53,199 846 body=8 0a06200008011801` → 服务端先 `S2C type=1471 (323 bytes)` 后 `S2C type=847 (84 bytes)`；logcat `13:16:54.428 GetBattleDetailReport index>>>0---zoneId>>>1---subId>>>1` → `13:16:54.461 _OnBattleReportDetailNtf>>>false` → `13:16:54.462 Open stack UI PopupBox_MailBattleAssemblyDetail`；**无 `reply ‘RequestGetBattleReport’ error!`**。
  - 图 245/r740 英雄配置：**孙武 30 / 曹操 30 / 腓力四世 30**（与 player.heroes 14/18/16 一致），敌方无英雄×3。
  - 图 246/r743 数据统计：出手顺位 **孙武/曹操/腓力四世** vs 无英雄×3；总伤 30000×3、普攻 22000、真实 0、武力 8000、谋略 2000、治疗 0、沉默 0；战斗时长 00:00:42。
  - 图 247/r741 技能详情：列头 孙武/曹操/腓力四世 vs 无英雄×3；技能行为空（未下发 skillInfos/技能统计）。
  - 图 248/r742 部队加成：显示“队伍加成/兵种”行与蓝/红条；兵种名/数值空（未下发 buffers/兵种名）。
- **残留（F3/G5 仍 ⚠️）**：技能详情无技能明细、部队加成无兵种名/数值；每英雄伤害仍为相同自建分配（非真实回合回放）；MVP/兵力曲线/多子报告/观战未做；G4 保持 Round 74 状态 ⚠️。

## AU. Round 76（2026-12-28）G4：207 ECT_Common_Move 插值实验（回退）+ 行军注册 marchInfo/armies（点选仍 Cant find army）

- **207 实验**：`world.build_march_world_entity` 追加 `207 ECT_Common_Move`（完整 `pathPoint.coordPath{zoneId,xArray=[sx,dx],yArray=[sy,dy]}` + `moveTickOffset=[0,dur]`、`targetInfo`），默认 `CFDG_MARCH_MOVE_COMPONENT=0` 回退。实机 13:23（Run A，12s）与 13:26（Run B，`CFDG_MARCH_END_PAD_MS=3600000`）：出现 **3D 兵模型+白色选中环+蓝色“3”徽标+橙色目标标记**，但 **BattleHead 不显示、无白色路线、位置在 +7.4s~到达后完全不变（无插值）**；无新增 Lua 报错。默认 R74 模式 13:33 r770（图 252）仍见 BattleHead+白色路线。
- **点选部队取证**：点选报 `Cant find army, entityId: <marchId>`（13:44:05.796 / 13:48:42.512 / 13:55:13.129）；mem9（1GB，base 0x3de86000000，120s 行军中点选后抓取）与客户端 Lua tba 包（175 文件）→ `ArmyDataUtil.GetArmiesData` 读 `sceneUserAttr.armies:Get()`；`OutsideNormalArmyEntity.OnArmySelect`（0x48868623100）→ `UtilArmyEntity.IsMyselfArmyById`、`StaticGetArmyPos`；`Cant find army` 不在 Lua 堆（疑 native）。
- **行军注册**：`userAttr.marchInfo(48)`（`march_is_cleared` 4001 + `proto_March{id, generals[14,18,16], soldiers[101001003×1500], active=1, category=0, action=22}`）+ `sceneUserAttr.armies(4)`（`armies_is_cleared` 4004 + `SelfArmyAttr{id, armyAttr{armyId, MS_Moving, posAttr}, actionType=2}`）；1182 回复 [1183,552,994,1415]；实机 552 6740/6788B 下发，但点选仍 `Cant find army` → 撤回/回城仍不可达。
- **测试**：`test_protocol` 1182 用例更新（552 顺序 + marchInfo/armies 断言 + 到达后清空），**114 项全绿**。
- **残留（G4 仍 ⚠️）**：点选/`Cant find army`、207 插值、撤回 272/279 & 回城 533/534（schema 缺失）、982 其它 action；默认 R74 行为保持（图 249–252）。

## AV. Round 77（2026-12-28）G4：tick 域修正（ms//20）+ 207 默认 → 部队沿路线移动/路线随动/BattleHead 随行；撤回 1182 EA_Return 处理（单测）

- **根因（tick 域）**：`mgr.time.gameTick = serverUTCTsInMs / defalutMsPerTick(20)`（TimeMgr L95-123/129-175；官方 552_013 `statusStartTick=89867686836`、`defalutMsPerTick=20`；官方怪物 `startTick/endTick≈89918910560/10947`）。R70 起服务端把 epoch ms(~1.79e12) 写入 `startTick/endTick` → `gameTick(≈8.99e10) << endTick`，永远“移动中”、插值进度负 → 位置固定在目标点；207 的 `OnMoveBegin` 永续（BattleHead 被切走）。R76 的 endTick 外扩 1h 试验因此无效。
- **修正**：`world.build_march_world_entity` 用 `startTick=startedAt//20`、`endTick=arriveAt//20`、`moveTickOffset=[0,end-start]`（tick）；`cur` 覆盖窗口 `[now_tick-50, now_tick]`；**207 默认启用**（`CFDG_MARCH_MOVE_COMPONENT=0` 回退）；994 逐秒位置推送默认关闭（`CFDG_MARCH_POSITION_UPDATES=1` 开启）。
- **实机 Run A（14:09；207 开、994 关）**：`14:09:00.637 march=9700773876351 cost=12s` → `14:09:13.098 arrived won=True exp=600 copper=3000`；r820（+4.7s，图 253）部队+BattleHead 在右（x≈1480）+绿色虚线到目标 → r823（+8.5s，图 254）x≈1210 → r825（+10.6s，图 255）x≈1100 → r827（到达，图 256）与目标重合、路线消失。无移动/Lua 报错。
- **实机 Run B（默认；14:11）**：`14:11:47.955 march=9700773949531 cost=12s` → `14:12:00.384 arrived` → `14:12:01.888 PopupBox_GetItem2`；r830（+4.5s，图 257）→ r834（+9.0s，图 258）→ r838（到达）复现移动/路线/到达。行军中右上角出现头盔+“!”图标（新）；点 (1821,259) 未开 UI。
- **撤回/回城（仅单测）**：`hero_hunt.cancel_marches` + `game_logic` 1182 `action_type in (7,5)`（`EA_Return/EA_Retreat`）→ 回 `1183[resultList: entityId=marchId, presetTeamId, ret=0]` + `994 deleteInfo(marchId)` + `1415` + `552`（marchInfo/armies 清空），不结算/不杀怪/不发奖励；无匹配 pending → `1183 ret=0 noop`。`test_change_entity_action_1182_recall_cancels_march`；**116 项全绿**。实机两次点选移动部队未命中 → 无请求/无 UI，撤回 UI 未实机验收；回城动画未做。
- **残留（G4 仍 ⚠️）**：撤回/回城 UI 实机链路（点选命中/按钮）、回城行军动画、行军倒计时/“前往…”文案、`CreateMarch2 982` 其它 action、多路径点/弯道；272/533 在 1.28 业务层零调用（仅 ReqResFunc 表项）。

## AW. Round 78（2026-12-28）G4：行军中点选移动部队实机成功（选中环/主将头像/行军倒计时）+ `Cant find army` 语义 + NFUE_TroopsRecall(140) 解锁实验

- **实机选中移动部队**：12s 行军 `march=9700773915561`（start 14:22:44.558，arrive 14:22:56.556）：设备 `date +%s` 等到 start+6.0s，在测得头部位置 (1485,390) 点击 → **r860（约 14:22:52.5，+8.0s，图 259）**：绿色选中环、BattleHead 换主将头像（绿框）、**倒计时 `00:00:04`**、1500/本地领主、“行军规划”菱形按钮、顶部 “i”/聊天图标、右上头盔面板；**logcat 无 `Cant find army`、无 Lua 报错**；**r861（+9.0s，图 260）** 倒计时 `00:00:03`。60s 行军 `march=9700773885531`（`CFDG_HUNT_MARCH_SECONDS=60`，start 14:27:11.553）：+36.9s 点 (1429,392) → **r873（图 261）** 倒计时 `00:00:23`。
- **`Cant find army` 语义**：14:23:26.628 `Cant find army, entityId: 9700773915561` 出现在该行军 14:22:56.988 到达并删除实体之后点击残留头部/旧位置时 → 该日志=点击位置找不到部队实体（已删除/位置不符），非注册缺失；按当前部队位置点击可正常选中。
- **`NFUE_TroopsRecall=140`**：`Float_ArmyOptionBtn` 自队 WET_Army 的 `funcTypeCallbackFloatOption`（文案 `ArmyReturn`）受 `IsUnlock(NFUE_TroopsRecall)` 门控；已把 140 加入 `WORLD_FEATURE_UNLOCK_IDS`（`player_data._feature_unlock`；`test_protocol` 断言 `(140,1)`）。实机选中态仍只显示“行军规划”，未见回城/撤回按钮；且 `NFUE_MarchPathPlanning=800` 未在解锁表也显示“行军规划”→ IsUnlock 对缺省 ID 可能默认放行，仅补 140 不充分；回城/撤回入口候选：多选模式 HUD `Hud_Common_Army.m_BtnRecall`、`moreBtnList`/“更多”、顶部头盔面板。
- **未闭环**：回城/撤回按钮未出现、实机未发出 1182 `EA_Return(7)`；撤回/回城仍仅单测（R77 `test_change_entity_action_1182_recall_cancels_march`）；回城动画、行军文案、982 其它 action、多路径点未做；**116 项测试全绿**；G4 仍 ⚠️；图 259–261。

## AX. Round 79（2026-12-28）F3：技能详情真实技能明细实机（6 个真实技能 + 自建伤害标注）；G4：回城/撤回入口探索（“i”=取消选中，按钮仍未出现）

- **F3 技能详情（已实机）**：`HeroForBattle.skillInfos(5)` 写英雄真实已学技能（孙武 200016/200063、曹操 200065/200008、腓力四世 200064/200060；等级/阶来自 `player.skills`）；`HeroStatistic4Report.skills(1)` 每技能 `HeroSkillStatistic4Report{1:skillId,2:triggerCnt(首技能2/其余1),3:controlCnt=0,4:damage}`。**伤害自建分配**：总伤 30000 → 首技能 40%=12000、其余 60%=18000（和=30000），非真实回合回放，逐项标注。单测 `test_battle_report_detail.py` 追加断言。
- 实机 14:36:08 `846 body=8 0a06200008011801` → 先 `1471(465B)` 后 `847(84B)` → `PopupBox_MailBattleAssemblyDetail`；**图 262/r891 技能详情**：孙武 军神赠礼（发动2；技能概率↑/谋略伤害↑）、灵光乍现（发动1；跳过准备）；曹操 避芒击惰（发动2；武力免伤/伤害提升）、毁灭的预示（发动1；伤害数 18000）；腓力四世 胜利的代价（发动2；主动概率↑）、炼天之火（发动1；伤害数 18000）；其余 3 格“未学习”；无 Lua 报错。数据统计（r893）无回归；**部队加成仍空**（图 263/r892：仅“队伍加成/兵种”+蓝红条，无兵种名/数值）。
- **G4 回城/撤回入口探索（未通）**：60s 行军 `march=9700773929161` +35.1s 选中（图 264/r880，倒计时 `00:00:23`）→ 约 +3s 点顶部 “i”(1282,191) → **取消选中**（绿环/倒计时/行军规划/i/聊天消失，无面板、无 1182 请求）；`NFUE_TroopsRecall=140` 已解锁仍未见回城/撤回按钮；`funcTypeWithdrawFloatOption` 位于 relation/敌方分支（`0x48867108380`）。撤回/回城仍**仅单测**。
- 测试 **116 项全绿**；F3/G4/G5 仍 ⚠️；图 262–264。

## AY. Round 80（2026-12-28）G4：回城/撤回入口静态核查（WorldBtnConfig 召回行 / 自队 funType 集 / 头盔图标实机无效）+ EA_Retreat(5) 单测补齐

- **WorldBtnConfig（`analysis/decrypted_pbin/WorldBtnConfig.pbin`，284 行）**：`icon_zhaohui`/`icon_zhaohui_l`/`icon_recall` 行 16 条——id 8 `TE_12220002` funType 775、id 10/130/280 `TE_12220032` 731、id 62 `TE_12220075` 400、id 82 `TE_12220032` 400、id 100 `TE_12220002` 725、id 112-115 `TE_12220105/95/96/97` 721-724、id 131 `TE_12220002` 999、id 275 “全部回城” funType 3、id 300 funType 1、id 206 “快速召回” `icon_recall` funType 831；`ArmyReturn` 不在 WorldBtnConfig（仅 KeyBoardConfig + `InitBtnList` keyBoardItem/快捷键）。
- **自队按钮构建（`Float_ArmyOptionBtn` 0x48867108680）**：funType 集含 CallbackFloatOption/CallbackAll/RoutePlanning/CmdSkill/Atk/CarryDragonScale/MarchDetail/BattleDetails/Scout/TeamAtk/WastelandPartrol/GroupDelegateRepatriate，**不含 funcTypeWithdrawFloatOption**（后者在 relation/敌方分支 0x48867108380）；`IsUnlock(NFUE_TroopsRecall)` 门控 Callback 类入 btnList（前置布尔参数 A=4/A=8）；`NFUE_MarchPathPlanning=800` 未解锁也显示 → IsUnlock 对未下发 ID 疑默认放行。
- **实机（60s 行军 `march=9700773964521`，start 14:40:39.454）**：+12.5s 点右上头盔+“!”图标 (1772,264) → **r900（图 265）** 无选中/无面板/无请求；当时部队在屏幕右边缘（头部被裁）。头盔图标非召回入口。
- **单测**：`test_change_entity_action_1182_recall_cancels_march` 增 `EA_Retreat(5)` 分支（再次出征→actionType=5→[1183,994,1415,552]、pending 清空、怪物未死）；**116 项全绿**。
- **残留**：回城/撤回实机入口未通（候选：多选 HUD `Hud_Common_Army.m_BtnRecall`/`TogMulSelect`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城”(id275,funType3)/“快速召回”(id206,funType831) 前端绑定、`ArmyReturn` 快捷键）；实机未发 1182 `EA_Return(7)`；撤回/回城仍仅单测；KeyBoardConfig 行19 F=选中部队返回主城(ArmyReturn)/行20 F2=多选所有部队；实机 keyevent F 未生效（r910，图 266）；图 265–266。

## AZ. Round 81（2026-12-28）G4：键盘快捷键接收诊断（KEYCODE_M 不开邮件 → 模拟器快捷键未启用，F/F2 回城路线不可用）

- 诊断：14:46:20 关闭奖励弹窗后发 `adb shell input keyevent 41`（M=邮件快捷键，KeyBoardConfig 行3 M→OpenMail）→ **r922（图 267）** 仍世界地图（确认键二次点击误选金矿显示金矿/攻占/侦察/开荒攻略/影夺 面板）；logcat 无新的 Open stack UI/Menu_MailList；服务端无 137/170/1554 邮件请求。
- 源码：`GameKeyBoardMgr.InputKeyboardHanlder`（0x4885dc8ed00 L51-101）首行 `if not IsOpenKeyBoardInput() then return end`；`OnInit` 仅 `IsOpenKeyBoardInput()` 为真时 `ScheduleEntity(OnUpdate)`；`GameKeyBoardUtil`（0x4885dcf1900 L30-37）含 `SysUtil.IsEmulatorDevice`/`isCastrateRightArmyFun` 模拟器门控；存在 `GM_DebugOpenKeyBoard`。→ adb 按键事件未送达快捷键处理，R80 F 键负结果一致；**F=选中部队返回主城(ArmyReturn)/F2=多选所有部队** 路线在 Android 模拟器不可用（除非开启快捷键/PC 模式）。
- 回城/撤回实机入口仍未通；候选仅剩：多选/召回 HUD `Hud_Common_Army.m_BtnRecall`/`TogMulSelect`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城”(id275,funType3)/“快速召回”(id206,funType831) 前端绑定、PC 模式/`GM_DebugOpenKeyBoard` 开启快捷键。撤回/回城仍**仅单测**；实机未发 1182 EA_Return(7)/EA_Retreat(5)；116 项测试全绿；图 267。

## BA. Round 82（2026-12-28）F3：mem10 定位“部队加成”数据源；G4：`Hud_Common_Army` 多选/召回 HUD 核查；新发现 204 任务领奖弹窗

- **mem10**：`详情对比` 弹窗/部队加成页打开时抓 1GB Lua 堆（base `0x5613e000000`，源 1482，含 `Pan_MailBattleAssemblyDetail_P1/P4`、`PopupBox_MailBattleAssemblyDetail` 等 16 新脚本；本地不提交）。
- **部队加成数据源**（`Pan_MailBattleAssemblyDetail_P4`）：`_ParseHeroProperty`(0x56146868800) 读各英雄 `HeroForBattleReport.property(4)`（HeroPropertyForBattle{type(HeroAttrType),value}）→ `_buffers[type]={value}`；`_ParseDataTemplate` 读 `buffInfo(5)`/`armsBuffInfo(6)`（HeroBufferCollectInfo{type,value,modules}）；`buffers` → `BattleReportTeamPerformance.buffers(6)`（BattleReportSoldierTypeBuffer{SoldierType,buffers}，疑“兵种”行）；`_buffers`(0x56146868d80) 按 BattleReportBuffType 归类（BRBT_PhysicalAttack=1/MagicalAttack=2/PhysicalDefend=3/MagicalDefend=4/Hp=5）；列表类型 GROUP_TYPE_BUFF/HERO/SKILL/WEAPON。服务端目前均未下发 → 页签仍空（图 263）。
- **G4**：`Hud_Common_Army` 为多选/操控 HUD：`m_TogSelect`(TogMulSelect)、`m_BtnRecall`(OnClickBtnRecall)、`m_BtnDeFensive`、`m_TogBlockEnemy`，监听 `ArmyMultiSelect` 快捷键/EnterControlMode；`m_BtnRecall` 可见性 0x48868ca2480：Outside 且非奇迹/阵营战时 SetVisible(true)；`OnClickBtnRecall` 不在 mem8/mem10；右侧 `HudCommon_RightPanelArmyList`（188 protos）与 `HudCommon_OutsideRightPanel`('armyList') 为部队列表；实机选中单队仍无多选/召回 HUD，入口未定位；撤回/回城仍仅单测。
- **新缺口**：误触任务星标 `204 GetTaskReward` → 客户端弹 `protoId: 204 errorCode: 1`（r930，图 268）。（**Round 84 更正**：204/205 handler 原本已存在，根因是旧档 `task_status=3` 且 `task_reward_status=0` 被误拒 `TASK_NOT_CLAIMABLE`；Round 84 已修并实机通过，见 §BC。）
- 116 项测试全绿；F3/G4/G5 ⚠️；图 268（新）、263（旧）。

## BB. Round 83（2026-12-28）F3：“部队加成”页签实机显示兵种名 + 五项加成（buffers(6)；自建百分比）

- 实现：`_battle_side_performance` 增 `buffers` → `BattleReportTeamPerformance.buffers(6)` = `BattleReportSoldierTypeBuffer{1:SoldierType, 2:BattleReportBufferInfo{1:BattleReportBuffType, 2:double value}[]}`；我方剑士(101) [0.05,0.02,0.03,0.02,0.05]、敌方枪兵(102) [0.02,0.01,0.02,0.01,0.03]。
- 实机 14:55:26 `846` → 先 `1471(604B)` 后 `847` → **图 269/r942 部队加成**：兵种 **剑士 vs 枪兵**；**武力攻击加成 +5.0%/+2.0%、谋略攻击 +2.0%/+1.0%、武力防御 +3.0%/+2.0%、谋略防御 +2.0%/+1.0%、生命加成 +5.0%/+3.0%**；无 Lua 报错；数据统计/技能详情无回归。
- 百分比格式：value×100（首轮 5.0→+500.0%，r940 图 270；改小数后正确）。
- **自建标注**：兵种名来自真实 SoldierType（101 剑士/102 枪兵）；五项数值为自建百分比（非官方战斗回放、非英雄真实属性加成），仅“队伍加成”组有数据；英雄/技能/装备加成组（property/buffInfo/armsBuffInfo/weapon）未下发；展开箭头未验。
- 单测 116 项全绿（断言更新）；F3/G5 仍 ⚠️；图 269–270。

## BC. Round 84（2026-12-28）204/205 任务领奖修复实机通过（旧档 rewardStatus=0 误拒）

- **根因**：204/205 handler 原本已存在（`game_logic.py`），但要求 `task_status==3 and task_reward_status==1`；实机误触任务星标 `CSHeader type=204 body=4 08badb06`（`{1:taskId=110010}`）→ `GetTaskReward rejected task=110010 status=3 reward=0` → 205 `TASK_NOT_CLAIMABLE` errorCode=1 → 客户端 `protoId: 204 errorCode: 1`（r930，图 268）。**更正 Round 82 的“204/205 未实现”表述**。
- **修复**：旧档迁移（`Player.__post_init__`：status=3 且 reward∉{1,2} → 1）；`_task_info` 归一 reward_status；204 受理 status=3/reward∈{0,1}，未完成/已领（reward=2）返回 205 errorCode=1 `TASK_NOT_CLAIMABLE`；发奖入账（资源 1..4 封顶、银币15+1000、钻石1+20）；`reward_status=2`；主线领奖推进下一章（旧章记录保留合并）；205 = `{1:taskId, 2:ItemArray{1:ItemInfo{1:101..104, 2:5000}×4, 2:time}}`；回 `[205(rewarded), 552(RootAttrNtf)]`；存档保存。
- **实机 15:01:28**：`204 seq=57` → `GetTaskReward task=110010 granted {...}` → `task chain advanced to chapter 2 (main task 210010)` → `205 (55B) note=rewarded` + `552 (6785B)` → 客户端 `PopupBox_GetItem2`“恭喜获得”木材/肉/石料/金矿各 **5000**（图 272/r952）；**无 `protoId: 204 errorCode: 1` 弹窗、无 Lua 报错**。
- **存档写回**：`chapter_id=2, main_task_id=210010, last_complete_main_task_id=110010`；`chapter_tasks=[210010,211000,212000,213000]`；`task_reward_status={'110010':2,'111000':0,'112000':0,'210010':1,...}`；资源 1..4 1387006→1392137 等（+5000 领奖 + 产出）；钻石 999999999→1000000019（+20）、银币 999999999→1000000999（+1000）。
- **客户端反馈**：确认弹窗（15:01:37 `Close stack UI, PopupBox_GetItem2`）后左侧任务面板推进为“第1章 重整旗鼓 (1/1)”（图 273/r953），顶栏余额更新。
- **防重复**：`reward_status['110010']=2`、旧章宝箱消失；单测第二次 204 → 仅 205 errorCode=1 `TASK_NOT_CLAIMABLE`、资源/货币不变。
- **重登保持**（15:01:59 force-stop → 15:02:55 r954）：`Login_C2S uid=7116277387`，面板“第1章 重整旗鼓”、余额 1000000019/1000000999、存档 chapter=2/210010/reward['110010']=2；15:02 后无 204/205 请求（图 274/r954）。
- **测试**：新增 `test_get_task_reward_204_claim_duplicate_and_persist` → **117 项全绿**；`analysis/task_reward_evidence.md`；图 271–274。
- **残留**：H1 仍 ⚠️（真实条件链未做，仍为每章首项默认可领的沙盒推进）；第 2 章（客户端“第1章 重整旗鼓”）面板显示章节奖励预览而非“点击领取奖励”宝箱，其领取入口/显示条件待后续核对；205 itemArray 只含资源道具 101–104，银币/钻石走 552 余额；H2/H3 未做。

## BD. Round 85（2026-12-28）D12：技能管理界面 refreshTime nil 修复（1743→1744）实机打开；升级弹窗反汇编定位；G4 回城/撤回入口边界声明

- **新发现/修复（1743→1744）**：主城底栏“技能”打开 `Menu_HeroSkillListN` 时 logcat 报 `HeroSkillData.lua.bytes:73: attempt to perform arithmetic on a nil value (local 'refreshTime')`（`Menu_HeroSkillListN.lua:196 OnCreate`，图 275/r964 为修复前）。根因：登录时客户端发 **1743 `SacredExchangeSkillOpenSkillId_C2S`**，服务端此前 generic-empty 回 1744 → 客户端 `heroSkillData.advanceSkillNetInfo` 缺 `resetTimestamp`/`skillInfo`，`CheckAdvanceSkillNetInfo` 里 `resetTimestamp - serverUTCTs` 报错。实现 1743→1744：`{2: repeated SacredExchangeSkillInfo skillInfo(空——圣物兑换技能活动未开放，自建边界), 3: int64 resetTimestamp = now+7d(自建)}`。实机 15:12:08 登录：`1743 seq=5` → `1744 (27 bytes) resetTimestamp=1799046728`；15:12:57 `Open stack UI, UIName: Menu_HeroSkillListN`，**无任何 Lua 报错**（图 276/r965）。
- **技能管理界面（修复后实机）**：已获得 14 技能（避芒击惰/恩泽庇护/毁灭的预示/军神赠礼/炼天之火/灵光乍现…）、类型/概率/可装配/简述列、搜索与筛选、右侧技能卡与描述、“查看”按钮（图 276/r965）。点“查看” → `Menu_HeroSkillDetail`（避芒击惰：类型/触发概率/目标/描述、满阶效果/10级效果、推荐英雄、“通过英雄招募获得”，图 277/r966）；技能详情“+” → `Popubox_HeroSkillStage`（阶段星、升级效果 5.75%→6.15%、升级需求 避芒击惰信物 1/1、进阶按钮；D4 升阶已 ✅，图 278/r967）。
- **D12 等级升级入口（仍 ⚠️）**：在 `PopupBox_HeroSkillLevelUp` 打开时抓 **mem11**（base 0x30b0c000000；脚本 `PopupBox_HeroSkillLevelUp` 57 protos）；技能管理/详情/升阶弹窗打开时抓 **mem12**（base 0x20f16000000，含 `Menu_HeroSkillListN` 80 protos、`Popubox_HeroSkillStage` 22 protos、`Menu_HeroSkillDetail` 38 protos、`Pan_HeroSkillItemL/S`）。静态结论：
  - `PopupBox_HeroSkillLevelUp.InitTeamplateBox`（0x30b18706500）：`m_BtnR` → `OnClickLevelUpBtn`；`OnClickLevelUpBtn`（0x30b18707780）：`enough` 否 → `JumpUtil.JumpHeroSkillResolve`；是 → 播 `Play_ui_hero_skill_upgrade` + `GetHeroSkillSlot` → `HeroUtil.CheckStrengThen(heroId, cb)` → cb 调 `allSkillItem[selctIndex]:OnLevelUpClick()`。
  - `HeroUtil.RequestHeroSkillLevelUp`（0x30b0ca51380 L194-249）：校验 `NewbieBuff NBT_OnekeyLvUpSkill`、`GetSkillNetInfo.level`、`GetHeroPrelvBySkillId`、`skillPoints`；随后 `OpenStrengThen` → `Net.RequestHeroSkillLevelUp`（HeroNet L87-95：`Req_HeroSkillLevelUp_A2S {heroId, skillId, consume}`，消息 250/251）。
  - `HeroSkillUtil.GetHeroSkillLevelUpCost`（L370-398）用 `GetHeroSkillQualityCfg(skillQuality).lvNeedSkillPoints` 差值；另有 `HeroNet.Req_HeroLvUpSkill_A2S {heroId, skillId, oneKeyLv}`（1024/1025 `HeroLvUpSkill`，服务端已实现+单测）。
  - `RefreshUI`（0x30b18706f00）：`m_BtnR:SetVisible(not <GetSkillLevelInMax(...) 返回/默认 true>)`；当前 `PopupBox_HeroSkillLevelUp`（r962）未见升级按钮/费用文本 → 条件未满足，`GetSkillLevelInMax`/`GetSkillStatus` 所需数据或字段仍待定位；`Menu_HeroSkillListN` 按钮仅 `m_BtnView`(查看)/`m_BtnLearning`/`m_BtnReplace`/`m_BtnReset`/`m_BtnRefresh`，无等级升级按钮；`Menu_HeroSkillDetail` 的“+”打开的是升阶（`Popubox_HeroSkillStage`，D4）。→ **D12 仍 ⚠️**（等级升级 UI 入口未通；后台 1024/1025 与单测保留）。
- **G4 回城/撤回入口边界（不再空转）**：R76–R85 多轮实机 + 静态核查结论：① 多选/操控 HUD（`Hud_Common_Army` `m_TogSelect`/`m_BtnRecall`，`m_BtnRecall` 可见性 0x48868ca2480 在 Outside 且非奇迹/阵营战；`OnClickBtnRecall` 不在 mem8–mem12 已加载脚本）；② 右侧部队列表 `HudCommon_RightPanelArmyList`/`HudCommon_OutsideRightPanel('armyList')` 实机未出现；③ WorldBtnConfig 16 个召回行（id 275 “全部回城” funType 3、id 206 “快速召回” funType 831 等）不在自队 `Float_ArmyOptionBtn` funType 集（R80）；④ 快捷键 F/F2 回城/多选在 Android 模拟器不启用（`GameKeyBoardMgr.InputKeyboardHanlder` 首行 `if not IsOpenKeyBoardInput() then return end`；R80 keyevent 34、R81 KEYCODE_M 均无反应）；⑤ `NFUE_TroopsRecall=140` 解锁不充分（R78）。→ **回城/撤回操作入口在 Android 模拟器/当前官方客户端不可达（外部限制）**；撤回/回城服务端（`hero_hunt.cancel_marches` + 1182 `EA_Return(7)/EA_Retreat(5)` → 1183+994 delete+1415+552、不结算/不杀怪）**仅单测**。G4 仍 ⚠️：回城动画、行军倒计时/“前往…”文案、CreateMarch2 982 其它 action、多路径点未做。
- **测试**：新增 `test_sacred_exchange_skill_open_1743_replies_reset_timestamp`（1743→1744、resetTimestamp≈now+7d、skillInfo 空）→ **118 项全绿**；图 275–278；`analysis/d11_evidence.md`（Round 85）、`analysis/g4_evidence.md` §17。

## BE. Round 86（2026-12-28）D13：升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位**（R145：属性点已解决，见 §CS Round 145；入口仍无）**

- **实机 15:16–15:20**：英雄面板 `Menu_HeroListN` 选腓力四世（hero 16，星 3）→ 点星级“+”(1821,270) → `Menu_HeroUpStarN`（图 279/r972）：一~三阶金星、四阶选中、五阶白星；进阶效果“腓力四世属性点 **+20**”；进阶需求“腓力四世信物 **2/2**”。点“进阶”(1434,978) → `CSHeader type=246 body=4 08101004`（heroId=16, aimStar=4）→ 服务端 `HeroStarUp hero=16 star=3->4 item=19016 cost=2 left=0` → `247(21B)` + `552(6777B)` → 客户端 `PopupBox_HeroStageUpSuccess_UGUI`“**进阶成功**”（图 280/r973：属性点 **+0**、战力 7070）；存档 `star_level=4`、`items['19016'] 2→0`、`attr_point` 30 不变；点屏继续后回进阶面板（五阶选中，提示“请先进阶到四阶”，图 281/r974，面板未随 552 刷新）。
- **“属性点 +0/+20”差异（mem13，base 0x20f16000000）**：成功弹窗 `InitUIWithParam{_starClassLvOld=oldLv,_starClassLvNew=newLv}`；`RefreshUI` 的 +N 取 `GetStarCfgDataByKey(_starClassLvOld).giveAttrPoint`（旧阶=3→0）；调用方 `Menu_HeroUpStarN` 传 `{newLv=selectIndex, oldLv=starLevel}`；进阶预览取 `GetStarCfgDataByKey(selectIndex).giveAttrPoint`（目标阶=4→+20）。→ 同一进阶显示 +0 与 +20 是客户端旧/新阶配置取值差异，**非服务端字段缺失**；服务端 246 不改 `attr_point`。官方是否在升星时发放属性点（预览称 +20）属未解密 HeroStar 配置，待核对，暂不臆造数值。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **D13 其余入口**：一键升星 490（`HeroOneKeyStarUp`/`Req_HeroOneKeyStarUp_A2S`）在已加载 UI 脚本中无调用；`Menu_HeroListN.m_BtnStar`→`OnClickStarBtn` 打开的是 `Menu_HeroUpStarN`，按钮仅 进阶/详情/前往/信物来源 等，无一键升星/升红按钮 → 490 入口未定位（仅单测）；升红 1031（`Req_HeroSurmount_A2S`）UI 未实机；合成 244 未实机。
- 无代码改动；118 项测试保持全绿；图 279–281；`analysis/d13_star_up_evidence.md`。

## BF. Round 87（2026-12-28）D12 继续收尾（负结果+脚本级证据）；D13 满星“已进阶”；新发现 传奇殿堂/英杰/传说信物兑换入口实机可开（D18）

- **D12（仍 ⚠️）**：曹操技能弹窗切到 1 号技能“天下归心”（固有技能）：详情显示“技能等级 1 / 类型 被动 / 触发概率 100% / 描述 16.10% ▶ 17.20%”，仍无升级按钮与费用（图 282/r981）；艳后（10 级 2★）打开同一弹窗同样无按钮（图 283/r982）→ 非个别英雄问题。脚本级证据（mem11 `PopupBox_HeroSkillLevelUp` RefreshUI 0x30b18706f00）：`m_BtnR:SetVisible(not A21)`、`m_LabNumAfter:SetVisible(not A21)`、`m_PanHint:SetVisible(A21)`；`A21 := HeroDataCtrl:GetSkillLevelInMax(...)`；技能网数据 `R14 = HeroTeamUtil.GetHeroSkillNetDataByTeamType(skillId, teamType, R5, heroData)`（默认分支 `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；`GetSkillLevelInMax`（`HeroSkillData.lua` L1187-1267）返回 `equipSkillIndex`/`tuPoIndex` 或 nil（与 `HTET_SkillUnlock` 天赋/槽位等级相关）；当前 `A21` 为真 → 按钮/费用隐藏。`OnClickLevelUpBtn`/`RequestHeroSkillLevelUp`/`Req_HeroSkillLevelUp_A2S`(250/251) 与 1024/1025 服务端实现均在；**1024/1025 仍未实机**，条件细节待打通。（历史记录；R147：D15 天赋激活已实机、D16 仍待做，见 §CS Round 147）
- **D13（仍 ⚠️）**：满星曹操（5★）星标区/“满阶”→ `Menu_HeroUpStarN`：五阶全金、五阶选中、“曹操属性点 +0”、底部“**已进阶**”（图 284/r983）→ 进阶面板内无升红/突破/一键升星按钮；490 仅 net 绑定（`Req_HeroOneKeyStarUp_A2S`），1031/244 UI 仍未通。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **新发现 D18（⚠️，入口与静态展示可开、玩法未通）**：英雄面板左上“传奇殿堂” → `Menu_AdvancedSkillHallofLegends`（15:23:50，无 Lua 报错，图 285/r984）：传奇战技（空，图 286/r985）/ 传奇战将（女帝、陆逊、亚历山大…5★“英杰”卡，“英杰状态未激活”，右上招募券 0，提示“获取招募券，招募英雄并激活传奇英杰状态”，右下“招募券兑换”）/ 神策战技（空，图 287/r987）；点“招募券兑换”→ `PopupBox_AdvancedHeroExchange`（15:24:37，图 288/r989）：兑换数量 1、传说信物 **0/8**、兑换获得 **传奇英杰招募券×1 + 英雄重置券×1**、奖池预览。切页签/开弹窗服务端无对应请求（仅 1743、727 点击上报）→ 数据为客户端默认/配置，服务端**未实现**传奇殿堂/英杰/招募券/传说信物与兑换协议 → 记 ⚠️，列为下一批候选。
- 无代码改动；118 项测试全绿；`analysis/legend_hall_evidence.md`；图 282–288。

## BG. Round 88（2026-12-28）修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异**（R145 已解决：R88 顺序后弹窗读当前阶 → 3→4 +20、4→5 +0；服务端发 +20，见 §CS Round 145）**

- **根因**：① 246 成功此前回复 `[247, 552]`，客户端在 247 回调里立刻 `OnClickSelect→RefreshUI`，此时星级仍是旧值（进阶成功后回面板仍提示“请先进阶到四阶”、五阶选中越界）；② `itemInfo.item` 被客户端 `UserAttrMerger` 按 id 增量合并、保留旧条目，已消耗信物（19016/19004）从 552 列表消失但客户端仍显示旧数量（`_city_queue_info` 早有 `*_is_cleared` 处理，`_item_info` 遗漏）。
- **修复**：`game_logic` 246 成功回复顺序改为 **`[552 RootAttrNtf, 247]`**；`player_data._item_info` 在道具列表前加 **`item_is_cleared(4001)=true`**（全量同步先清缓存再写当前道具）。
- **客户端核实（mem13 `Menu_HeroUpStarN`）**：`OnClickUpgrade`（0x20f17dce100）按 `owned = GetPackDataNumByID(sacredObjectId)+commonSacredObjectNum` 与 `need = GetStarCfgDataByKey(selectIndex,heroId).needHeroSacredObjectCnt` 比较，不足则 `getPath:ShowView(83)` 并 return（不发 246）；`OnClickSelect`（0x20f17dce300）`Math.Clamp(…, GetHeroMaxStar(heroId))` → `RefreshUI`。
- **实机 15:31–15:34（重启服务端/客户端）**：选艳后（2★）→ `Menu_HeroUpStarN`（图 289/r1001：三阶选中、需求 艳后信物 1/1）→ 15:32:05 点进阶 → `246 body 08041003` → `HeroStarUp hero=4 star=2->3 item=19004 cost=1 left=0` → **552 (6773B) → 247 (21B)** → 成功弹窗“进阶成功”（图 290/r1002：属性点 +0、战力 3570）→ 关闭后回面板（图 291/r1003）：**一~三阶金星、四阶选中（+20 预览）、需求“艳后信物 0/2”红色刷新、无“请先进阶到四阶”**；0/2 点进阶 → 客户端 `PopupBox_ItemGetWay`“进阶需要的信物不足…前往点将台【招募】获得”（图 292/r1004；无 246、无错误框）；重登（15:34:06 图 293/r1005）保持 3★、0/2。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **测试**：新增 `test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache` + 更新 `test_hero_items_starup_stageup` → **119 项全绿**。
- **未解决差异（R145 已解决，见 §CS Round 145）**：成功弹窗“属性点 +0” vs 预览“+20”仍在（客户端成功弹窗按旧阶配置 `giveAttrPoint`、预览按目标阶；服务端 246 不改 `attr_point`；官方是否升星发属性点待未解密 HeroStar 配置/抓包确认，本轮未改数值）。D13 490/1031/244 未通；D12 1024/1025 未实机；G4 撤回仅单测/模拟器边界。

## BH. Round 89（2026-12-28）D18：传奇殿堂「招募券兑换」1804/1805 实现并实机通过（8 传说信物 → 传奇英杰招募券+英雄重置券）

- **定位（mem14，base 0x402ae000000）**：`Menu_AdvancedSkillHallofLegends`/`PopupBox_AdvancedHeroExchange`/`PopupBox_AdvancedExchangeConsume`/`ListItem_AdvancedSkillHallofLegends1`；「+」→ `PopupBox_AdvancedExchangeConsume` 只列满阶英雄信物；「兑换」→ 确认框 → `RequestSacredExchangeCollectorHero`。`SacredExchangeSkillData.pbin`/`SacredExchangeSkillOpenData.pbin` 仅 56B（空表）→ 传奇战技/神策战技为空（非服务端缺口）。道具配置：2055=传奇英杰招募券、2056=英雄重置券、2057=英杰无损重置券；英雄信物 subType=英雄 id（19014→14 孙武、19018→18 曹操、19016→16 腓力四世、19004→4 艳后）。
- **协议**：1804 `SacredExchangeCollectorHero_C2S {1: repeated SacredExchangeConsumeItemInfo{2: repeated ConsumeItemElem{1:itemId,2:itemNum,3:itemType,4:lockAfterExchange}}}`；1805 `{1: ItemArray itemList}`。实机 1804 体：`0a14 1208 1007 08c69401 1801 1208 1001 08ca9401 1801`（elems 19014×7、19018×1，type=1）。**自建口径**：8 个满阶英雄信物（传说信物）= 1 次兑换 → 传奇英杰招募券×1 + 英雄重置券×1（依据客户端弹窗显示“传说信物 8”与“兑换获得 1/1”及确认框文案）。
- **实现**：`game_logic` 1804→1805：识别真实信物道具 id（兼容 type 1/3 传英雄 id），校验满阶（`HERO_STAR_MAX=5`）/总数 8 倍数/数量/非空，扣信物、发券、回 `[552, 1805]`、存档。
- **实机 15:41:35**（沙箱注入 `items['19014'] +5`，使孙武信物 7 + 曹操信物 1 = 8；已如实标注）：`1804 seq=65 body=22` → `SacredExchangeCollectorHero consumed={19014:7, 19018:1} times=1 granted=[{2055:1},{2056:1}]` → `552 (6771B)` → `1805 (37B)` → 客户端「恭喜获得」传奇英杰招募券×1+英雄重置券×1（图 297/r1024）；回传奇殿堂招募券 0→1（图 298/r1025）；存档 19014/19018 归 0、2055=1、2056=1；重登（15:43:12 图 299/r1026）保持；全程无 Lua 报错。
- **测试**：新增 `test_sacred_exchange_collector_hero_1804_consumes_legendary_shards`（正例/非满阶/非 8 倍数/不足/空/重载）→ **120 项全绿**；图 294–299、`analysis/legend_hall_exchange_evidence.md`。
- **残留（D18 仍 ⚠️）**：英杰状态激活（需 `isCollectorHero=true` 收藏英雄；CollectorHero/HeroConfig 未解密）；「前往招募」/传奇英杰招募；传奇战技/神策战技客户端配置为空。

## BI. Round 90（2026-12-28）D12：补发 `equipHero(6)` 后升级按钮仍隐藏（负结果）；`GetSkillLevelInMax` 条件仍未满足

- **改动**：`player_data._skill_equip_heroes` + `_hero_entry`（`proto_Hero.skill(7)`）与 `_hero_info`（`heroInfo.skill(13)`）补发 **`proto_HeroSkill.equipHero(6)`**（装备该技能的英雄 id 列表）：200065→[18] 曹操、200016→[14] 孙武、200008→[18]、200064/200060→[16] 腓力四世等。客户端 `HeroDataCtrl.GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`。
- **实机 15:46**（重启服务端/客户端，默认配置）：英雄面板→曹操→技能弹窗 `PopupBox_HeroSkillLevelUp`（图 300/r1030）：仍只有 对酒当歌/天下归心/+/锁、怒气消耗 400.0、描述；**无升级按钮/费用**；无 Lua 报错。→ `equipHero` 不是唯一缺失条件。
- **已排除**：技能点 290 正常显示（heroInfo.skillPoints(8)）；固有技能 天下归心 显示 技能等级 1 与下一级 16.10%▶17.20%（R87 图 282）；曹操（5★30 级）与艳后（2★→3★ 10 级）均无按钮。
- **仍待定位**：`RefreshUI` 的 `A21 := HeroDataCtrl:GetSkillLevelInMax(...)`（实现涉及 `GetHeroSkillNetDataBySlotId(inherentIndex)`、`GetHeroTalentFirstOnType(HTET_SkillUnlock)`、`GetTalantActive`、`GetCombatHeroSkillConfById(...).skillQuality`，返回 `equipSkillIndex`/`tuPoIndex` 或 nil）；`GetSkillStatus`；候选数据 `proto_Hero.heroSkillSlot(21)`、`proto_HeroSkill.category(5)`。`OnClickLevelUpBtn`/`HeroUtil.RequestHeroSkillLevelUp`/`Req_HeroSkillLevelUp_A2S`(250/251) 与 1024/1025 服务端实现+单测均在；**1024/1025 仍未实机**。
- **测试**：新增 `test_hero_skill_equip_hero_field_sent` → **121 项全绿**；证据 `analysis/d12_skill_upgrade_evidence.md`；图 300。
- 其余未变：D18 招募券兑换（R89 实机 ✅，英杰激活/前往招募未做，D18 ⚠️）；+0/+20 差异（R145 已解决，见 §CS Round 145）；D13 490/1031/244 未通（R145 复核入口仍无）；G4 撤回仅单测/模拟器边界；F3 仅队伍加成自建；D7/D8c/H 未做。

## BJ. Round 91（2026-12-28）D12/D13/D18 入口排查（负结果+新线索，无代码改动）

- **D12（仍 ⚠️）**：`HeroDataCtrl.GetHeroSkillSlot(heroId, index)`（0x402b0e4a080 L3166-3191）：先按配置 `GetHeroSKillSlotId(cfg, generaIndex/inherentIndex)` 匹配 主将/固有 槽位；其余槽位遍历 `heroData.heroSkillSlot(21)`（repeated int32）匹配。服务端未下发 `heroSkillSlot(21)`（现有英雄仅 2 技能=主将+固有，与配置一致，暂未改）。`equipHero(6)` 已补发仍不显示升级按钮；`m_BtnR` 隐藏原因仍待定位（`R14 = GetHeroSkillNetDataByTeamType(...)` 是否为 nil，或 `A21:=GetSkillLevelInMax(...)` 为真）。1024/1025 未实机。证据追加 `analysis/d12_skill_upgrade_evidence.md` §7。
- **D13（仍 ⚠️）**：曹操英雄面板右上两个圆形图标：(1753,161) 点击显示「兵种专精 - 剑士、弓兵」说明 tooltip（图 302/r1041，说明“队伍中英雄的兵种专精与带领兵种相同时按人数获得全属性加成 5%/10%/15%”）；(1837,161) 无新 UI。→ 均非升红/一键升星入口；490/1031/244 入口仍未找到（R145 复核仍无入口，见 §CS Round 145）。
- **D18（⚠️）**：传奇殿堂-传奇战将点「前往招募」(1646,974) → `Menu_HeroLotteryMain_UGUI`（图 303/r1044）：常规点将台「英雄招募」（万里江山/问鼎卡包/割据卡包/群雄卡包/新人特选/潜龙出渊/普通招募/快速招募/复刻日历），未见解锁的专属“传奇英杰”池；招募券(2055) 在背包计数 1。英杰激活仍需 `isCollectorHero=true` 收藏英雄（CollectorHero/HeroConfig 未解密，未伪造）。证据追加 `analysis/legend_hall_exchange_evidence.md` §5。
- **观察**：`Menu_HeroSkillListN` 带英雄上下文（图 301/r1040）：可装配 0/1 / 已装配（避芒击惰·曹操）、查看推荐阵容、详情——数据刷新正常。
- 无代码改动；**121 项测试保持全绿**；图 301–303。

## BK. Round 92（2026-12-28）D12 最后一轮聚焦定位 + 边界结论（无代码改动）

- **实验**：停服后在存档把候选技能 200067（TextClient TE_10780067=天下归心）加入 曹操(18) `heroes[].skills` 与 `p.skills`（→[200065, 200008, 200067]）；重启服务端/客户端后打开曹操技能弹窗（图 304/r1050）：仍无升级按钮/费用、无 Lua 报错；实验后已回退（hero18 skills=[200065, 200008]、p.skills 14 条）并重启恢复。
- **已核对输入**：`HeroDataCtrl.GetHeroSkillSlot(heroId, index)`（0x402b0e4a080）按配置 `GetHeroSKillSlotId(cfg, generaIndex/inherentIndex)` 取主将/固有槽位、其余遍历 `heroData.heroSkillSlot(21)`；`GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`（R90 已补发仍不足）；ResKeywords 中 `HeroSkillCategory`：HSC_Unknown=0、HSC_InherentSkill=1（固有）、HSC_GeneralSkill=2（主将）、HSC_EquipSkill=3（装配）、HSC_TalentTraitSkill=4…；`GetSkillStatus` 为弹窗自身方法（RefreshUI 开头调用）。
- **边界结论（D12 保持 ⚠️）**：服务端 1024/1025 `HeroLvUpSkill`（1→2 级扣 10 技能点+5000 铜钱）与 250/251 `HeroSkillLevelUp` 已实现+单测；客户端脚本存在升级按钮 `m_BtnR`→`OnClickLevelUpBtn`→`HeroUtil.CheckStrengThen`→`Pan_HeroSkill:OnLevelUpClick`→`HeroUtil.RequestHeroSkillLevelUp`→`Req_HeroSkillLevelUp_A2S`。在当前存档数据下 `m_BtnR` 始终隐藏（`RefreshUI` 的 `A21:=GetSkillLevelInMax(...)` 条件未满足或 `R14` 技能网数据为 nil），**根因未明；1024/1025 未实机；不宣称技能升级已完成**。后续不在本项空转，转 H3/H4 等可实机功能；若取得官方技能数据/抓包再复核。
- 无代码改动；**121 项测试保持全绿**；证据追加 `analysis/d12_skill_upgrade_evidence.md` §8；图 304。

## BL. Round 93（2026-12-28）H3/H4 入口勘查：活动中心/新君专属打开空白；新缺口 ShortInfo 回调 nil（1445/1446）

- **活动中心**：主城顶部「活动」(1590,124) → `Menu_EventNew`（15:55:00，图 305/r1060）：标题“活动中心”、右上 9999M/腾讯客服、左侧竖线/底部箭头，**无任何活动条目**；无 Lua 报错；服务端无请求 → 活动数据未下发（活动系统数据驱动；私服仅热更过 HeroRecruitGeneralPool 1379）。
- **新君专属**：顶部「新君专属」(1731,124) → `PopupBox_EventList_UGUI`（15:55:35，图 306/r1062）：同样空白，无报错、无请求。
- **势力**：顶部「势力」(180,28) → `Menu_PowerValueDetail`（15:55:14，势力详情，正常打开，非里程碑入口）。
- **新缺口 H10（ShortInfo）**：主城左下卷轴 (84,933) → `PopupBox_Video`（15:55:53）；客户端报 `./Data/ShortInfo/PlayerAndAllianceShortInfoMgr.lua.bytes:126: attempt to index a nil value`（`requestNetCallback`）；同时服务端对 `1445` 两次回 generic-empty `1446`（seq 79/80，body 6，图 307/r1063）。`apk_net_pb` 中未见 ShortInfo 消息定义 → 需在弹窗打开时新 dump 反汇编 `PlayerAndAllianceShortInfoMgr` 补字段。
- **H3 里程碑**：主城顶部（势力/活动/新君专属/尊享/商城）均未找到里程碑入口，仍待定位（任务/活动等面板未含）。
- 结论：H4 记 ❌（入口可开、无活动数据，不伪造）；H10 新增 ❌；H3 仍 ⚠️（入口未知）；无代码改动，**121 项测试保持全绿**；证据 `analysis/event_center_recon.md`；图 305–307。

## BM. Round 94（2026-12-28）H10 ShortInfo 修复：1445→1446 回 data 子消息，客户端 `requestNetCallback` nil 报错消除

- **定位（mem15，base 0x56e12000000）**：`PlayerAndAllianceShortInfoMgr.requestNetCallback`（0x56e15abf780 L123-138）读 `result.errorCode` / `result.data.players` / `result.data.alliances`；`ShortInfoNet.Req_SubscribeEntity_A2S` 参数 `{type, uid, allianceId, notSubscribe}`；协议 `SubscribeEntity_S2C_Msg{1: SubscribeEntityArray data}`、`SubscribeEntityArray{1: repeated AllianceBriefData alliances, 2: repeated PlayerBriefData players}`。此前 1446 空回复 → `result.data`=nil → 第 126 行 `attempt to index a nil value`。
- **修复**：`game_logic` 增 `t == 1445`：`Reply(1446, proto.message(1, b""), note="short-info-subscribe")`（`{1: data}` 空消息；沙盒无其它玩家/联盟订阅对象 → alliances/players 空列表）。单测 `test_short_info_subscribe_1445_replies_data_message`（样本 `{1: 212005, 2: 2}` → `[1446]`、data 子消息存在且列表为空）→ **122 项测试全绿**。
- **实机 16:00:39**（重启服务端/客户端，默认配置）：登录后客户端 `CSHeader type=1445(cmd1445) seq=14 body=4 10010801` → 服务端 `ShortInfo subscribe(1445) -> 1446 empty data message` → `S2C type=1446 (23 bytes) note=short-info-subscribe hex=...0a00`（修复前 21 bytes 无 body）；16:00–16:02 logcat **无** `PlayerAndAllianceShortInfoMgr`/`requestNetCallback` 报错（修复前 15:55:53 同流程出现）；城市场景正常（图 308/r1080）。
- **残留**：ShortInfo 数据仍为空（无其它玩家/联盟可订阅），本次仅消除 nil 报错；936 `SubscribeEntity` 仍 generic-empty（此前未报错，未改）；如需展示他人/联盟简报需按 `PlayerBriefData`/`AllianceBriefData` 下发真实数据 → H10 由 ❌ 调整为 ⚠️。
- 证据 `analysis/h10_shortinfo_evidence.md`；图 308。

## BN. Round 95（2026-12-28）更正 R94：1445→1446 带 body 触发「协议不一致(1446)」已回退；F5 MarqueeNtf(551) 下发但未显示

- **R94 更正**：R94 的 1445→1446 `{1: SubscribeEntityArray data}`（23B）实机并未消除报错——重登后客户端弹「尊贵的领主大人：斥候发现协议不一致(1446)，请至应用商店下载安装最新版本。」（r1080 即该弹窗，R94 误标为 post-fix city；R95 复现 r1090）。1446 非客户端注册 S2C（`proto_pairs.json` 1445→1446 映射不可靠），带 body 回复触发协议不一致弹窗。
- **已回退**：`game_logic` 移除 1445 自定义处理 → generic-empty 1446（21B 无 body）；16:07:30 重登 `1445 seq=14 body=4 08011001` → `1446 (21B) generic-empty` → 正常城市（图 309/r1093），无协议不一致弹窗。单测 `test_short_info_subscribe_1445_stays_generic_empty`（`[1446]`、note=generic-empty、body 为空）。**H10 回退为未解决/❌**：ShortInfo nil 报错仍在，1445 真实响应类型未明。
- **F5 跑马灯尝试**：`MarqueeNtf(551)`=`{1: repeated MarqueeMsg}`，`MarqueeMsg{1:confId,3:marqueeId,4:expireMillSec,5:simpleText,6:repeatCnt,7:timeInterval,8:startMillSec,9:sendSec}`；`MarqueeType.MT_GM=1`、`NFUE_NoticeMarquee=197`（ResKeywords）；客户端 `MarqueeDataCenter`（mem15 0x56e13c88d00）在 OnLoggedIn 注册 MarqueeNtf、GM 类型用 simpleText。服务端：`WORLD_FEATURE_UNLOCK_IDS` 加 197、新增 `build_marquee_ntf()`、登录 682 之后发 551（117B）。实机 16:10:30 客户端接受无报错，但 a3(+6s)/a4(+10s)/r1093 城市场景**未见跑马灯**（图 310/a4）→ F5 仍 ❌（已下发未显示；需 Outside 场景或配置型 MarqueeType 复验，或反汇编展示条件）。
- 测试：`test_login_includes_marquee_ntf_and_notice_marquee_unlock` 新增；登录顺序相关测试（`test_login_emits_rootattr_then_login`、`test_mail_system`、e2e）更新为 `[552,682,551,109,182,1379]` → **123 项全绿**。
- 证据：`analysis/h10_shortinfo_evidence.md` §5（更正）、`analysis/f5_marquee_evidence.md`；图 308（协议不一致弹窗）、309（回退后正常城市）、310（551 已发但无跑马灯）。

## BO. Round 96（2026-12-28）H10 闭环 + F5 跑马灯实机：1445/1446 更正为 NewBieFlow；ShortInfo 936→937 回本角色简报；PopupBox_Video 片头可播/跳过；551 在 Outside 滚动并可关闭

### 1. 1445/1446 更正：是 NewBieFlow，不是 ShortInfo
- 1.28 MessageType 锚定：**1445 = `NewBieFlow_C2S_Msg`、1446 = `NewBieFlow_S2C_Msg`**（`cs_common.pb`：`{1:int32 id, 2:int32 state}` 同构）；实机 body `08a5f80c1001`={1:212005,2:1}、`08a5f80c1002`={1:212005,2:2}、`08a6f80c1001`={1:212006,2:1}、登录 `08011001`={1:1,2:1}。
- **R94 协议不一致(1446) 根因**：R94 回 `1446` body `0a00`（field1 是 length-delimited 空 bytes），而 `NewBieFlow_S2C.field1` 是 int32（varint）→ 客户端 protobuf 解码类型不匹配 → 弹窗；**不是 1446 未注册**。
- 修复：`game_logic` `t == 1445` → 回显 `{1:id, 2:state}`（note=`newbie-flow-ack`）。实机 16:17:39 登录 `1445 body=4 08011001` → `1446 (25B) ...08011001`；16:18/16:20 视频/场景切换 `1445 {1:212005,2:1/2}`、`{1:212006,2:1}` → `1446 (27B)` 对应回显；无协议不一致弹窗。

### 2. ShortInfo 真正根因与修复：936 → 937
- 基线（16:15，generic-empty 937）：点左下卷轴 `PopupBox_Video` 时 16:15:38.146 客户端发 `936`（`0a058b8da7c11a18001200` = uid 7116277387、allianceId 空、notSubscribe=0）→ generic-empty `937`（21B）→ 客户端 `PlayerAndAllianceShortInfoMgr.lua.bytes:126 attempt to index a nil value`（`requestNetCallback` 读 `result.data.players`，data 为 nil）。
- **时钟核对**：模拟器时钟比主机慢约 0.48s；logcat 报错 16:15:37.643(emu) ≈ 主机 16:15:38.12，正对应 `937` 回复 16:15:38.147（而非更早的 1446）→ 真正响应是 **937 `SubscribeEntity_S2C_Msg`**。
- 修复：`game_logic` `t == 936` → `_packed_ints` 解析 uid/allianceId → `player_data.build_subscribe_entity_reply(p, uids)` 回 `937` `{1: SubscribeEntityArray data}`；请求本角色 uid 时带 `PlayerBriefData`（`build_player_brief`：uid/name/portrait/gender/ageLevel/civilType/province/bornProvinceId 等，与 profile 同源）；alliances 为空、其它 uid 不返回。
- 实机（16:17–16:22）：16:18:35 与 16:20:49 `SubscribeEntity(936) uids=[7116277387] -> 937 briefs (46 bytes)`，`S2C type=937 (67 bytes) note=subscribe-entity`；**logcat 无 ShortInfo/`requestNetCallback`/`Network rsp callback` 报错**（修复前同流程必报）。

### 3. `PopupBox_Video` 实机效果
- 16:20:48 点 (84,933) → `PopupBox_Video` 播放片头动画（“自从皇城易主之后，战火无处不在…”；图 312/r1100），16:20:53 点右上「点击此处跳过」(1740,38) → 关闭并进入 Outside/世界地图「我的城堡」（图 313/r1102）；登录后城市正常（图 311/r1104）。R96 期间其余 Lua 报错为历史既有项（TowerOfBabel/ CityFlagCtrl），非本次回归。

### 4. F5 跑马灯实机 ✅（仅 Outside/世界场景 HUD）
- 增量：`player_data.MARQUEE_RESEND_SEC=45`；登录记录 `state.extras["last_marquee_sec"]`；心跳 183 handler 在已登录且 `now-last>=45` 时追加 `Reply(551, build_marquee_ntf(now), ntf=True, note="MarqueeNtf(periodic GM marquee)")`。
- 实机 16:20:54.926 心跳触发 `S2C type=551 (117 bytes)`；16:21:17（z1，图 314）顶部横幅滚动显示「欢迎来到重返帝国测试服！祝各位领主…」，16:21:22（z3，图 315）「重返帝国测试服！祝各位领主武运昌隆！」；16:21:55 再发 551，16:22:01（r1107，图 316）文字从右进入；16:22:02 点关闭 X(1293,147) → r1108（图 317）横幅消失 → **关闭按钮可用**。
- 对照：R95 城市场景收到 551 不显示（图 310/a4）；R96 城市场景 r1104 亦无横幅 → 结论：**跑马灯仅在 Outside/世界场景 HUD 显示**；F5 ✅（限 Outside）。

### 5. 测试与文档
- 新增/替换单测 3 项（见 I1）→ **125 项全绿**；`analysis/h10_shortinfo_evidence.md` §6、`analysis/f5_marquee_evidence.md` Round 96；截图 311–317；README §67；update-record §92。

## BP. Round 97（2026-12-28）E3 通用道具使用首个实机闭环（UseItem 178→179）：背包使用「1帝国币」×1095 → 扣道具/加帝国币/重登保持

### 1. 协议与配置定位
- `UseItem_C2S_Msg`(178) `{1:int32 id, 2:int64 number, 3:int64 expire}`；`UseItem_S2C_Msg`(179) `{1:int32 id, 2:int64 number, 3: ItemArray itemArray}`。
- 客户端 `ItemNet.lua`（mem15 `0x56e14df4b00` L5-94）：`mgr.net.game:Req_UseItem_A2S({id, number})` → 读 `errorCode`；对货币/资源类（`ItemUIUtil.IsItemRes(type)`）用本地配置 `GetItemRewardValue(id) * number` 显示 `Item_GetSuccess`，不读 `itemArray`；背包/货币刷新由 552 `RootAttrNtf` 驱动（`item_is_cleared(4001)` 全量 items + `money(3)`）。
- 配置 `analysis/decrypted_pbin/ItemConfData.pbin`：字段 4=itemType、5=奖励参数、6=每份数量、7=每份数值(double)、22=useType。type=19 & useType=2 共 12 种：7000/7001 宝石→CoinType 1；7002/7003「1帝国币」、7004=10、7005=50、7006=100→CoinType 15；7025→37；7103→22；7104→23；7105→25；7127→28。服务端 `COIN_SILVER=15` 即顶部“帝国币”（存档 1000000999）。

### 2. 实现
- `server/player_data.py`：`COIN_ITEM_REWARDS`（12 种 → `(coinType, per)`）；`use_item(p, item_id, number)` 校验 `number>0`、道具存在且足够、类型已支持，扣道具并加 `p.coins[coinType] += per*number`。
- `server/game_logic.py`：`t == 178` → 成功：存盘 + `[552 RootAttrNtf, 179 {1:id,2:number}]`（note=`use-item-coin`）；失败：`179` error_code=1（`ITEM_NUMBER_INVALID`/`ITEM_NOT_ENOUGH`/`ITEM_USE_UNSUPPORTED`）。

### 3. 实机（默认配置，重启服务端/客户端）
- 基线 16:26:54：背包选「1帝国币」1095/1095 → 点「使用」(1500,995) → `178 body=6 08db3610c708`（{1:7003,2:1095}）→ `179 (21B) generic-empty` → 无变化（r1116），无报错也无效果。
- 修复后 16:29:08：`178 body=6 10c70808db36`（字段序不同、同为 {1:7003,2:1095}）→ 服务端 `UseItem id=7003 number=1095 -> ok (coin item)` → `S2C 179 (27 bytes) note=use-item-coin hex=...08db3610c708` + 552；logcat 无 UseItem/异常（仅既有 TowerOfBabel/CityFlagCtrl）。
- 画面：r1118（图 318）使用前：背包「1帝国币」1095、顶部帝国币 1000000999、使用数量 1095/1095；r1119（图 319）使用后：「1帝国币」从背包消失（选中自动跳到技术点数），顶部帝国币 **1000002094**（+1095），无弹窗/错误。
- 存档：`items['7003']=0`、`coins['15']=1000002094`；16:29:32 重登 → 打开背包（图 320/r1122）：顶部仍 1000002094、无「1帝国币」条目 → 重登保持。

### 4. 测试与残留
- 新增 `test_use_item_178_coin_item_consumes_and_adds_currency`、`test_use_item_178_partial_and_rejections`（7004×2→+20；0 数量/超量/不支持类型拒绝且不改档）→ **127 项全绿**。
- 残留：仅 type=19 货币类；type=11 加速、type=80 技术/文化/传承点数（服务端无点数池）、type=69 技能点、type=76 信物、type=39/94/108/110 券、type=153/154 活动券、礼包/自选箱未做；未支持类型会显示错误而非静默成功；点击瞬间的“获得帝国币”浮动提示未截到（截图 +3s），以背包/货币/重登为准；本次实机消耗存档 7003×1095（真实持有，非注入）。证据 `analysis/e3_item_use_evidence.md`；截图 318–320。

## BQ. Round 98（2026-12-28）D18 调研 + 部分实现：isCollectorHero(34) 映射验证；1812/1813 已实现仅单测；英杰招募池被 CfgCheck sceneId 拦截（实验已回退）

### 1. 定位（mem14 base 0x402ae000000）
- **激活字段**：`proto_Hero.isCollectorHero` = field 34（`attr_combine.pb`）；`HeroDataCtrl.lua` L2438 `GetHeroIsCollector` → `HeroCollectorData.lua` L33-40 读 `GetHeroDataById(heroId).isCollectorHero`；`HeroLotteryDataCtrl.lua` L266-289 `cacheAdvanceState[heroId].isCollect = hero.isCollectorHero`。
- **「前往招募」**：`Menu_AdvancedSkillHallofLegends` `OnClickLotteryBtn`（0x402b5724c80 L364-367）→ `OpenHeroMainLotter(HRPT_YingJieRecruit=8)`；`Menu_HeroLotteryMain_UGUI.SelectType(poolType)`（0x402b0e7eb00 L825-835）遍历 allCfg 找 `cfg.poolType==poolType`，找不到回退 `OnSelectType(1)`（普通点将台）。
- **配置校验**：`HeroLotteryMgr.GetTimeLotteryInfo`（0x402b0dfd880 L546-562）对 1288 field1 每池 `GetHeroRecruitGeneralPoolById(id)` + `Data:CfgCheck(cfg)` + `CfgMutexCheck`；`CfgCheck`（HeroLotteryDataCtrl 0x402b0e40300 L410-477）要求 `sceneId`/`scenePathId`（`scenePathId % 10 == sceneId`）、posterId、sort 等，失败 `zongheLog.Error('lotteryCfg <id> ...')`。
- **英杰详情**：点击卡片 → `PopupBox_AdvancedHeroPalace`（陆逊 焚猷刀、自由分配属性点 +10、伤害和治疗 +3.0%、我军受伤降低 +1.0%；未激活提示“点将台使用英杰招募券，概率获得英雄并激活英杰秘宝”）。
- **传奇战将枚举**（r1131/r1137–r1141）：女帝15、陆逊154、亚历山大22、汉尼拔23、兰陵王27、列奥尼达13、孙武14、孙尚香40、萨拉丁12、查士丁尼10、秦叔宝30、凯撒3、虞姬28、赵云26、亨利6、贞德1、尉迟恭31、花木兰9、艳后4、影武者2（至少 20 位）；右上招募券 1（2055，R89 兑换所得）。

### 2. 实机（16:41–16:54）
- 16:41:52 传奇殿堂：全部“英杰状态未激活”，招募券 1（图 321/r1131）；点击陆逊 → `PopupBox_AdvancedHeroPalace`（图 322/r1135）。
- 16:42:04/16:51「前往招募」→ `Menu_HeroLotteryMain_UGUI` 仅 1287→1288+682；页面回退普通点将台（图 324/r1150），无英杰池。
- **isCollectorHero 沙箱验证**：停服为孙武(14)、兰陵王(27) 写 `is_collector_hero=true`；16:45 重登滑到第二屏（图 323/r1142）：**兰陵王卡片“英杰状态未激活”锁定条消失**，同屏汉尼拔/列奥尼达仍锁定 → field34 → 激活态映射成立。验证后清除注入并复查（图 325/r1153 全锁、券仍 1）。
- **自建 pool 700 尝试（已回退；R141 已改官方 500）**：`analysis/patch_s1004_pool_yingjie.py` 向 story-1004 热更表追加行 700（type=8、cost {3:1,4:5,5:2055}、name 英杰招募、field16=15、group 1052，模板取 600）；服务端 `YINGJIE_POOL_ID=700`、1288/1481 含 700（301→314B）、单抽 1 券/五连 5 券、优先未拥有英杰 + isCollectorHero +10 属性点；单测曾通过。实机需第三次启动才加载热更表；打开点将台客户端报 **`[zonghe] - lotteryCfg 700 sceneId Error`** → CfgCheck 因缺 sceneId/scenePathId 辅助配置拒绝，池仍回退。未能定位按池 id 对应的 scene/poster 辅助配置；按口径恢复 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（118 行无 700）与 `server/hero_recruit.py`，重登两次后无该报错（图 325/r1153）。
- 普通万里江山单抽（16:52:33）：`492` → 39002×1（9999→9998）、技能点 +10、技能卡“攻城战术”（`PopupBox_HeroLotteryShowReward`，r1152）；**未**出现 1812 → 普通招募不触发英杰激活。

### 3. 保留的代码（D18 部分进展）
- `server/player_data.py`：`_hero_entry` 在 `is_collector_hero=True` 时写 `proto_Hero.isCollectorHero(34)`；`activate_collector_hero(p, hero_id)`（仅已拥有；首次 +10 `attr_point`；幂等；`HERO_NOT_FOUND`）。
- `server/game_logic.py`：`t == 1812`（`ActiveCollectorHero_C2S{1:heroId}`）→ 成功 `[552 RootAttrNtf, 1813]`（note=`active-collector-hero:activated|already-active`），失败 `1813 error_code=1`；存档保存。
- 测试：`test_active_collector_hero_1812_sets_flag_attr_and_persists`、`test_hero_entry_serializes_collector_flag_only_when_true` → **129 项全绿**。

### 4. 如实状态 / 残留
- **D18 仍未闭环（⚠️）**：`ActiveCollectorHero 1812/1813` **仅单测**；客户端触发点未定位（普通抽/传奇殿堂/前往招募均未观察到 1812；推测在英杰池抽中英雄后的英杰视频流程）。
- 传奇英杰招募未通：前往招募回退普通池；自建 type=8 池被 CfgCheck `sceneId` 拦截（不保留报错配置）；需补齐该池在场景/海报等辅助配置（或解密 CollectorHeroConfData/找到官方英杰池 id 与配置）后继续。 **（R141 更正：根因是 story-1004 表无 type=8 行；官方行在 story-65535 row 500；R141 已并入热更并走通官方 500 池单抽，见 §CS Round 141）**
- 英杰秘宝仅“自由分配属性点 +10”；伤害/治疗 +3%、受伤 -1% 未接入战斗公式。
- 沙箱注入验证已清除；普通单抽消耗 39002×1/技能点 +10/技能卡“攻城战术”为真实操作结果。
- 截图 321–325；证据 `analysis/d18_collector_evidence.md`；实验脚本 `analysis/patch_s1004_pool_yingjie.py`（未应用）。

## BR. Round 99（2026-12-28）D18 核心闭环：英杰招募+激活实机（自建英杰池 700；2055 券单抽→女帝 5★+isCollectorHero+10 属性点；传奇殿堂去锁；重登保持）（R141 已改官方 500；以下为历史记录）

### 1. 配置/协议修复
- **CfgCheck sceneId 根因**：池行的 `sceneId/scenePathId/poster` 等辅助配置按 `field16`（英雄 id）关联；R98 行 700 用 `field16=15` 时客户端报 `lotteryCfg 700 sceneId Error`；改为沿用 600 的 `field16=52` 后 `CfgCheck` 通过、无报错。（历史 R98/R99；R141 已改官方 500）
- 热更 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（`analysis/patch_s1004_pool_yingjie.py` 生成，118→119 行）：行 700 = `{1:700, 2:8(HRPT_YingJieRecruit), 8:{3:1,4:5,5:2055}, 12:'英杰招募', 13:自建说明, 15:501, 16:52, 18:10, 50:1052, 其余沿用 600}`；随登录 `1379 ActivityConfigureUpdateNtf` 下发（r1160 前 1379 约 50KB），**第二次启动**才加载新表。（历史 R99；R141 已改官方 500）
- （历史 R99；R141 已改官方 500）服务端 `hero_recruit`：`YINGJIE_POOL_ID=700`、`YINGJIE_TICKET_ITEM=2055`、`YINGJIE_HERO_IDS`（20 位，顺序女帝15/陆逊154/亚历山大22/汉尼拔23/兰陵王27/列奥尼达13/孙武14/孙尚香40/萨拉丁12/查士丁尼10/秦叔宝30/凯撒3/虞姬28/赵云26/亨利6/贞德1/尉迟恭31/花木兰9/艳后4/影武者2）；`DISPLAY_POOL_IDS` 含 700；`POOL_GROUP[700]=1015`（featured 女帝）；`POOL_COST_CFG[700]={item:2055,single:1,five:5}`；`MISSING_GROUP_POOL_IDS` 含 700；`_draw_yingjie` 优先未拥有，新英雄 `star_level=5`、`is_collector_hero=True`、`attr_point+=10`（`_activate_collector`）；券不足（单抽<1、五连<5）在抽卡前回 `ITEM_NOT_ENOUGH`；`game_logic` 492 对 `info["error"]` 直接回 `493 error_code=1`。

### 2. 实机全流程（16:56–16:59，默认配置）
- 16:56:40 登录（1379 下发新热更表）；16:56:44 `前往招募` → `Menu_HeroLotteryMain_UGUI` **自动选中「英杰招募」**（r1160/r1161，图 326）：左侧首项“英杰招募 活动 可招募 1”，底部按钮“英杰招募”（2055 券×1），顶部招募券 1；logcat 无 `lotteryCfg`/`sceneId` 报错。
- 16:58:22 单抽：`492 body=29 08bc0538001808200148004001500010012a04080210022a0408031002`（pool=700、recruitType=1）→ `RecruitHero pool=700 x1 free=False spentItem={'item_id':2055,'amount':1}` → `S2C 493 (41 bytes)`（英雄卡 1015=女帝）+ `S2C 552 (7181 bytes)` RootAttrNtf → 客户端 `PopupBox_NewHeroN` + `Menu_HeroLotteryVideo`（英杰视频，r1162）→ 16:58:46 关闭。（历史 R98/R99；R141 已改官方 500）
- **r1163（图 327）**：英杰立绘界面“**获得英雄女帝**”“**女帝已激活传奇英杰状态**”，右下“英杰 ★★★★★”，右上“跳过全部”。
- 16:58:49 返回点将台（r1164，图 328）：左侧“英杰招募 可招募 0”、顶部招募券 **0**。
- 16:59:14 传奇殿堂（r1166，图 329）：**女帝卡片无“英杰状态未激活”锁定条、星级为红色 ★★★★★**；陆逊/亚历山大仍锁定条+金 ★★★★★；招募券 0；底部仅“招募券兑换”。
- 16:59:32 重登 → 16:59:48（r1167，图 330）：女帝仍激活（无锁、红星），陆逊/亚历山大仍锁，招募券 0。
- 存档：`heroes` 含 `{id:15, level:1, star_level:5, attr_point:10, is_collector_hero:true}`；`items` 无 2055（已消耗）；`skill_points=310`；logcat 仅既有 TowerOfBabel/CityFlagCtrl。
- **全程未出现 1812**：激活由服务端 492 发奖时写 `is_collector_hero` 并经 552 的 `proto_Hero.isCollectorHero(34)` 下发；`1812/1813` 协议保留（仅单测，UI 触发点未定位）。

### 3. 测试（131 项全绿）
- （历史 R99；R141 已改官方 500）`test_yingjie_pool_700_recruit_uses_ticket_and_activates_collector`：单抽 → 493+552、1015 女帝卡、2055→0、hero15 flag/5★/attr 10、552 field34=1、1288/1481 含 700、1337 预览含 2000015。
- `test_yingjie_pool_rejects_without_enough_tickets`：0 券单抽 / 1 券五连 → 493 error_code=1、不抽不扣不激活。
- 数量断言更新：1288 field1 19→20、extroInfo 24→25、recruitLimit 24→25、POOL_COST_CFG 24→25；通用 25 池循环跳过 500（R141 前 700）。

### 4. 边界 / 残留（如实）
- **（历史 R99–R101；R141 已改官方 500）** 英杰池当时为自建：id=700、type=8 行、单抽 1 券/五连 5 券、优先未拥有顺序/概率为自建；池背景/海报沿用 600（万里江山）资源；顶部说明为自建文案；官方英杰池 id/概率/保底/奖励/美术当时未知——**R141 已从 story-65535 表取到官方池 500（id/type/name/cost/featured/57 英杰名单/上限 200 均对齐实机）；概率/保底/优先顺序仍自建 ⚠️**。 **（R141：已改为官方 500「传奇英杰」行并实机；57 英杰名单对齐；概率/保底/优先顺序仍自建）**
- 仅**单抽**实机；**五连（5 券）未实机**（存档已无 2055；可由 1804 兑换或后续注入再验）。
- 传奇战技/神策战技页签仍空（客户端配置为空）；英杰秘宝仅“自由分配属性点 +10”，伤害/治疗 +3%、受伤 -1% 未接入战斗公式。
- 1812/1813 无 UI 触发点（仅单测）；本次流程不依赖 1812。
- 测试消耗 2055×1（R89 兑换所得，真实持有）；当前存档女帝已激活。
- 证据：`analysis/d18_collector_evidence.md` §6；截图 326–330。

## BS. Round 100（2026-12-28）C4 训练加速按钮根因定位（每日额度守卫 toast）+ E3 训练加速道具服务端支持（132 项测试）

### 1. 服务端：E3 训练加速（UseItem 178，单测已过 / 实机无可达入口）
- `player_data.TRAIN_SPEEDUP_ITEMS`：ItemConfData type=11、useType=2 训练类道具（field5=4；field7 秒）：6003=60、6040=300、6041=3600、6042=7200、6043=28800、6044=43200、6045=86400。
- `use_item`：货币类保持（detail=`coin`）；训练加速要求存在 `soldier_num>gather_num` 的队列（否则 `NO_TRAINING_QUEUE` 不扣道具），取 `end_ms` 最小队列：`speed_up_ms += 秒*数量*1000`、`last_gather_ms -= 同值`、`advance_soldier_training(now)` 立即结算到期士兵（与 CityEventSpeedUp 训练分支同机制）→ detail=`train-speedup`；不足 `ITEM_NOT_ENOUGH`；其它加速类型 `ITEM_USE_UNSUPPORTED`。
- `game_logic` 178：成功 `[552 RootAttrNtf, 179 {1:id,2:number}]`，note=`use-item-train-speedup`；失败 179 error_code=1。
- 测试 `test_use_item_178_training_speedup_reduces_queue_and_gathers`：6003×2（120s）→ 队列 `speed_up_ms=120000`、`gather_num=2`、`in_city+2`、存档重载保持；无队列/数量不足拒绝且不扣不改 → **132 项全绿**。

### 2. 实机（17:03–17:08）
- 17:03:36 剑士营→训练面板：559 精锐剑士、消耗 5.59 万食物、00:46:35（r1182）；17:03:56 点「训练」→ `155` → 服务端 `SoldierTraining queued queue=5 building=7 soldier=101001003 number=559 cost={2:55900} single_ms=5000` → `156`；存档出现训练队列；城市气泡/面板“训练中 534 / 剩余 00:44:25”（r1183/r1186/r1191/r1193，图 331/333/334）。
- 背包选中「训练加速 1分钟 ×12」：右侧仅有说明“使用后减少计时器中1分钟剩余时间”，**无使用数量/使用按钮**（图 332/r1185；对比 7003 帝国有使用按钮）。
- 建筑面板（训练中）出现「加速」项（图 333/r1191），点击后面板关闭、无 UI/无 454/145；训练面板底部黄色「加速」点击同样无 UI/无请求；17:08:17 即时截图捕获红色提示 **“今日可用加速不足，无法加速”**（图 335/r1195）。
- 存档：训练队列进行中（559 剑士，逐步 gather）；`items['6003']=12` 未消耗。

### 3. C4 根因（mem16，base 0x5a3a0000000；训练面板打开时 dump）
- `Menu_SoldierTraining.lua` L1431-1436（`./Module/Soldier/UI/Menu_SoldierTraining.lua.bytes`）：`if self.menuType ~= 'Speed' then return end; PopupBoxUIUtil.ShowSpeedUpPopupBox(UIName.PopupBox_SpeedupSoldier, self.building)` —— 加速按钮确实调用了弹窗工具。
- `PopupBoxUIUtil.ShowSpeedUpPopupBox`（`./Util/PopupBoxUIUtil.lua.bytes` 0x5a3a08ee800 L280-381）：
  1. `maxHour = mgr.systemCfgData:GetSoldierMaxAllowedSpeedHourPerTime()`；
  2. `usedHour = ceil((userAttr.query.userAttr.cityQueueInfo.usedTrainSoldierSpeedTimeToday or 0) / 3600000)`；
  3. `remain = max(maxHour - usedHour, 0)`；**`remain == 0` → `UIUtil.ShowWarnMsg('Text_SpeedUpRunOutToday')` 并 return**（实机红字即该分支）；
  4. 否则 `floor(#mgr.item:GetItemSpeedUp(IST_Speedup_Train))`；为 0 → `mgr.getPath:ShowView(37)` 并 return；
  5. 都满足才 `mgr.ui:ShowStackUI(UIName.PopupBox_SpeedupSoldier, building, ...)`，弹窗内才发 `454 CityEventSpeedUp`。
- 服务端 `_city_queue_info` 目前未下发 `usedTrainSoldierSpeedTimeToday`/`DayLimit`（proto_CityQueueInfo 字段 11/12/13/21），used=0；实机仍命中 remain==0 → `GetSoldierMaxAllowedSpeedHourPerTime()` 当前返回 0。该 getter 的定义/数据源本轮未定位（mem16 扫描 Cfg/Config/System/Util 命名脚本仅见调用处与函数名表；需全量源码扫描或反查 systemCfgData 表）。

### 4. 结论 / 残留
- **C4 仍 ❌**：根因已定位到客户端每日额度守卫（remain==0 直接 toast 返回）；需定位 `GetSoldierMaxAllowedSpeedHourPerTime` 实现/配置（或确认是否由服务端字段驱动）令 remain>0 后，弹窗与 454 才会出现；弹窗出现后还需校验 454 `CityEventSpeedUp` 的 speedUpType/speedUpSec 与加速道具扣减（服务端训练加速分支当前只平移计时、不扣道具）。
- **E3 仍 ⚠️**：训练加速服务端已支持但无可达 UI 入口（背包无使用按钮 + 加速按钮被守卫拦截），仅单测，不标实机；建造/科技/治疗加速、经验书/礼包/自选箱未做。
- 训练队列 559 精锐剑士真实进行中（约 46 分钟，会自动逐人完成）；6003×12 未消耗。
- 证据：`analysis/c4_training_speedup_evidence.md`；截图 331–335；mem16 dump `analysis/mem16/arena.bin`（base 0x5a3a0000000）、`analysis/dump_proto16.py`。

## BT. Round 101（2026-12-28）D18 口径纠正：拆分 D18a/D18b（功能 ✅ / 官方对照 ⚠️）；英杰五连仅单测（客户端隐藏按钮）、1812 无 Lua 调用点

### 1. 状态口径纠正（监督意见）
- 原 D18 整行标 ✅ 与 D7/D8c 自建映射保持 ⚠️ 的口径不一致；现按 D8 拆分：
  - **D18a 传说信物兑换（1804/1805）**：✅（R89 实机；8 传说信物→2055×1+2056×1；测试资源沙箱注入已标注）。
  - **D18b 传奇英杰招募/激活**：**功能实机 ✅ / 官方等价 ⚠️**。**（历史 R99–R101；R141 已改官方 500）** 自建英杰池 700：id/type=8 行、`field16=52` 复用 600 的 scene/poster 辅助配置与美术、优先未拥有顺序、单抽 1 券/五连 5 券、激活 +10 属性点均自建；官方 story-1004 replace 表无 type=8 池（**R141 更正**：官方 type=8 池在 story-65535 replace 表 row 500「传奇英杰」；R141 已并入 story-1004 热更并实机，见 §CS Round 141）；概率/保底/优先顺序仍自建 ⚠️，美术/封面已用官方 f16=26（赵云）。
  - **D18 总状态**：**功能 ✅ / 官方对照 ⚠️**。

### 2. 英杰五连：客户端隐藏按钮（仅单测）
- `Menu_HeroLotteryMain_UGUI.lua`（mem14 0x402b0ec0e80 L2369-2561）：L103-114 `if showCfg.poolType == HRPT_YingJieRecruit(8) then m_BtnLotteryRight:SetVisible(false) end` → 英杰池强制隐藏五连按钮；实机 r1161 仅见单抽按钮。
- 新增单测 `test_yingjie_pool_five_pull_with_five_tickets_unit`（沙箱 2055=5，recruitType=2）：5 抽、消耗 5 券、首抽 1015 女帝、5 位未拥有英杰全部 5★/is_collector_hero/attr_point=10、技能点 +50、存档保持 → **五连仅单测**；未做五连实机（无 UI 入口）。

### 3. ActiveCollectorHero 1812/1813：无 Lua 调用点
- mem14（传奇殿堂）与 mem16（训练面板/英杰视频同进程）中 `ActiveCollectorHero` 仅出现于协议表、生成 API 名（`Req_ActiveCollectorHero_A2S/Async`）、引导/日志键（`GET_ActiveCollectorHero`/`ICR_ActiveCollectorHero`）；无脚本常量/调用点；R99 实机也未发 1812。
- 激活由服务端 492 发奖写 `is_collector_hero` + 552 的 `proto_Hero.isCollectorHero(34)` 完成；`1812/1813` 保留（仅单测），官方触发路径未发现/不依赖。

### 4. 英杰秘宝 / 战技页签
- 英杰秘宝仅实现 +10 自由属性点；卡片所示“自身造成伤害和治疗 +3.0% / 我军受到伤害降低 +1.0%”未接入战斗公式（需官方配置/抓包还原具体规则）→ 列边界。
- 传奇战技/神策战技页签配置为空。

### 5. 测试与文档
- 新增五连单测 → **133 项全绿**；证据 `analysis/d18_collector_evidence.md` §6–§7；清单 D18/D18a/D18b 行；README §72；update-record §97；截图 326–330（未变）。

## BU. Round 102（2026-12-28）C4 判定客户端/配置边界 + D12 技能升级按钮隐藏根因定位（调查轮，133 项测试保持）

### 1. C4：`GetSoldierMaxAllowedSpeedHourPerTime` 非 Lua 定义 → 客户端/配置层边界
- mem16（base 0x5a3a0000000）中该字符串 TString 的 K 常量引用仅 2 处：`PopupBoxUIUtil` 0x5a3a08ee800（ShowSpeedUpPopupBox 调用方）与 `Menu_Package` 0x5a3ad4f0600 L1193-1213（调用方）。
- 以 K 表索引反查 proto 归属，两处分别属于上述调用方；**没有任何 Lua 函数 proto 以常量形式定义该方法** → `mgr.systemCfgData:GetSoldierMaxAllowedSpeedHourPerTime` 不是已加载 Lua 脚本函数（疑 C#/XLua 绑定或配置层）。
- 因此 `remain = max(maxHour - usedHour, 0)` 的 `maxHour` 在本客户端为 0，服务端无法通过已下发字段/热更改动它；C4 属客户端/配置层边界（❌ 保持）。`usedTrainSoldierSpeedTimeToday` 服务端未下发（used=0）。E3 训练加速 UseItem 178 服务端实现保留（仅单测，UI 入口被该守卫阻断）。

### 2. D12：`m_BtnR` 隐藏根因 → `GetHeroSkillNetDataByTeamType` 返回 nil
- `PopupBox_HeroSkillLevelUp.lua` 刷新函数 0x5a3a73c9580 L257-606：
  - `R21=true; if R14~=nil then ... GetSkillLevelInMax ... end`；`m_BtnR:SetVisible(not R21)`（instr 719-723）、`m_PanHint:SetVisible(R21)`、`m_LabNumAfter:SetVisible(not R21)`。
  - **R14 为 nil → R21 保持 true → m_BtnR 隐藏**（实机 r1171 无升级按钮）。
- R14 来自内部 helper 0x5a3ae4b5200 L955-994：`GetHeroSkillSlot` → `GetSkillNetInfo` 取当前等级；当 `selctIndex == mgr.hero.Data.generaIndex` 且参数有效时 `teamType = ConvertHeroListNViewTypeToTeamType(nowType)`，`R14 = HeroTeamUtil:GetHeroSkillNetDataByTeamType(selctIndex, teamType, heroData)`。
- 服务端数据核对：曹操(18) `hero.skills=[200065,200008]`（200065=对酒当歌，文本 TE_10780065），`p.skills` 含两者，`p.teams[0].heroes=[14,18,16]` 含曹操；实机仍隐藏 → helper 返回 nil（入参/heroData 结构/索引待核）。
- `GetHeroSkillNetDataByTeamType` 定义未在已加载 Hero*/Team* 源码中找到（仅调用处/函数名表；`HeroTeamUtil.lua` chunk 常量中无该定义）→ 需继续定位实现或反查入参；D12 仍 ⚠️。

### 3. 状态
- 本轮无代码/测试变更（133 项保持全绿）；C4 ❌（客户端/配置边界）、D12 ⚠️（根因定位到 helper 返回 nil）、E3 ⚠️、D18b 功能✅/官方对照⚠️ 均不变。
- 证据：`analysis/c4_training_speedup_evidence.md` §6、`analysis/d12_skill_upgrade_evidence.md` Round 102。

## BV. Round 103（2026-12-28）D9 招募豪礼实机闭环（heroInfo.atlasTask 21 修复 netInfo nil + 1466/1467 领奖；自建阈值/奖励；134 项测试）

### 1. 根因（mem17，base 0x3c0de000000）

- `Menu_HeroCollect.InitUIWithParam`（0x3c0e8deb100 L242-292）L260 与 `OnListItemShow`（0x3c0e8deb900 L610-640）L625 读 `collectData:GetHeroCollectNetInfo(id)`；`HeroCollectData` 0x3c0e0e4da80（L37-42）实现为 `mgr.userAttr.query.userAttr.heroInfo.atlasTask:Get()[id]`；服务端未下发 `proto_HeroInfo.atlasTask(21)` → netInfo=nil → 报错。`mgr.userAttr.query` 来自 `UserAttrMgr` OnInit（`query = common_query`），数据为登录 552 根属性。
- 列表项：`m_LabName = tostring(netInfo.num)`；`m_PicAlready:SetVisible(hasReward)`；完成行显示 `m_eff_HeroCollectCell`/`m_BtnDetail`；完成且未领取时 `HeroDataCtrl` 置红点 `RPK_Hero_Collect_Book`。领奖：`m_BtnDetail` → `mgr.hero.Net:RequestCollectGetRewardA2S(qualityCfg.id)`。

### 2. 配置行反推（实机探针）

- id 1–3000、cur=0、num=1：页面不再报 260/625；「赛季特权」默认页签正常渲染（r1211，图 337）。
- num=id 探针 + 横向滑动列表：传说（橙，HeroQuality 5）**id 1–10**（10 行）；史诗（紫，HeroQuality 4）**id 13–19**（7 行），共 **17 行**（r1223/r1224，图 342/343）。
- 仅下发 10 行（1–5、13–17）→ `OnListItemShow` 625 行 netInfo nil（隐藏行未覆盖）；顶部 `x/max` 的 max=各行 num 最大值（10 / 19）。
- 正式默认数据（17 行，cur=已拥有英雄+技能合并计数 23 / 3）：顶部 `23/10`、`3/19`；行标签 `1,2,3,4,5` 与 `1,2,3,5,8`；完成行高亮、红点出现（r1230，图 336）。

### 3. 服务端实现

- `server/hero_collect_data.py`（生成）：`HERO_QUALITY`（HeroRecruitGeneralConfig：字段2=1000+heroId，字段3=品质；heroId 1..999）/ `SKILL_QUALITY`（ItemConfData 技能信物 22000+(skillId-200000) field17）。
- `server/player_data.py`：`ATLAS_TASK_DEFS`（17 行，自建阈值：传说 1..10；史诗 1,2,3,5,8,12,19）、`ATLAS_TASK_REWARDS`（**R143 对齐：23002×1 / 23001×2**；R103 原自建 30137×1 / 30136×2）、`Player.hero_atlas_tasks`、`hero_atlas_counts`、`ensure_hero_atlas_tasks`、`claim_hero_atlas_reward`；`_hero_info` 追加 `proto_HeroInfo.atlasTask(21)`（id/cur/num/hasReward）。
- `server/game_logic.py`：`t == 1466`（`GrantAtlasReward_C2S{1:id}`）→ 校验行存在/未领取/cur>=num → hasReward=true → add_item → save → `[552 RootAttrNtf, 1467 {1:ItemArray}]`；拒绝 `ATLAS_TASK_UNKNOWN/CLAIMED/NOT_COMPLETE` 回 1467 空包。
- 协议：`GrantAtlasReward_C2S=1466` / `GrantAtlasReward_S2C=1467`（cs_player.pb：C2S{1:id}，S2C{1:ItemArray items}；hunt_msg_ids 对齐）。

### 4. 实机（18:04–18:06，干净存档、默认规则）

- 18:04:48 领取 id=1：`CSHeader type=1466 body=2 0801` → `GrantAtlasReward id=1 granted=[{'id': 30137, 'n': 1}]`（历史 R103；R143 后为 23002×1） → 552（7376B）+ 1467；`PopupBox_GetItem2`「恭喜获得」帝国金币×1（r1251，图 338）；确认后该行绿勾已领取（r1253，图 340）。
- 18:04:53 领取 id=13：`080d` → `GrantAtlasReward id=13 granted=[{'id': 30136, 'n': 2}]`（历史 R103；R143 后为 23001×2） → 弹窗 霸主金币×2（r1252，图 339）；确认后绿勾（r1253）。
- 存档：`hero_atlas_tasks` 17 行，claimed=[1,13]；`items['30137']=1`、`items['30136']=2`（历史 R103；R143 后为 23002=1、23001=2）。
- 18:06 冷启动重登：进度豪礼 id1/id13 仍绿勾已领取（r1254，图 341）；其余可领行高亮、页签红点保留（尚有可领行）。
- 全程无 `Menu_HeroCollect` Lua 报错（logcat 仅登录期既有 TowerOfBabel/CityFlag 旧项）。

### 5. 边界与自建口径（D9 = 功能实机 ✅ / 官方对照 ⚠️）

- 官方 `AtlasRewardData.pbin`（及 CollectorHeroConfData 等）为 **AOEPBIN(AES-GCM)**，CfgMgr 经 `PbinKeyProvider.InstallServerToken`/native 读取，服务端解不出官方档位 `num` 与 `rewardId`；`GetHeroCollectCfg/ScheduleByQuality/ProQuality` 在 1183 个已加载脚本中均无定义（客户端/配置层）。
- 自建：阈值（见上）；奖励（帝国金币 30137×1 / 霸主金币 30136×2）；cur 计数口径（英雄+技能按品质合并）。客户端列表图标来自官方 rewardId（橙/紫胡须头像金币），与自建发放道具图标不一致；已用 ItemArray 探针比对 40+ 候选（帝国币/铜币/交易币/战功/技能点/勋章/金币类/徽记类/英雄信物等）未匹配 → 官方奖励道具当时未知——**R143 已按图标旁证对齐为 23002 通用传说信物×1 / 23001 通用史诗信物×2**（官方 rewardId 仍不可直读；阈值仍自建 ⚠️）。
- 「赛季特权」页签可开并显示官方配置骨架（0级、活动卡池招募次数 0/20、当前无专属权益），VIP 招募进度/权益发放未接（另项）。

### 6. 测试与文档

- 新增 `test_hero_atlas_task_1466_grants_reward`（17 行下发/cur 计数、1466 id=1 → [552,1467]、ItemArray=(30137,1)、552 中 atlasTask id1 hasReward=1、重复/未完成/未知拒绝、存档保持）→ **134 项全绿**。
- 文档：清单页眉/D9/D10/I1/I3/入口表/摘要 + §BV；README §74；update-record §99；证据 `analysis/d9_herocollect_evidence.md`；截图 336–343。

## BW. Round 104（2026-12-28）E4a 信物兑换技能点实机闭环（TransSacredObject2SkillPoint 1211/1212；表值实机读数；135 项测试）

### 1. 入口与脚本（mem18，base 0x48e9e000000）

- 主城底栏「英雄」→ `Menu_HeroListN` 顶部右侧「获得技能点 x +」→ 点「+」→ `PopupBox_HeroSkillResolve`（兑换技能点，`Module/Hero/UI/Skill/PopupBox_HeroSkillResolve.lua.bytes`，46 protos；r1303/r1330）。
- 弹窗：`信物背包 (n/800)`（筛选项：全部信物 / 传说信物以下 / 史诗信物以下 / 稀有信物以下 / 优良信物以下）+ 选中信物 →「可获得 技能点」+ 底部「帝国币分解」（标“双倍获取”）/「铜币分解」；高品信物（`GetItemQuaility(quality) >= Q_Purple`）先弹 `Hero_Skillpoint_HighTip`，点分解后再弹 `UseCopperConfirm`（“是否消耗 N 帝国币 分解信物?”）。
- `0x48e9ede4c80 L376-400`：构造 `{sacredObjectId=item.id, num=count}` 调 `mgr.hero.Net:RequestSacredObject2SkillPoint(list, coinType)`；成功提示 `Hero_Skill_Resolve_Success_Tip`：`CT_Silver(15)` 时 `cacheGetNum*2`，否则 `cacheGetNum`。
- `Menu_HeroLotteryMain_UGUI`（`GetHeroLotterDecompositionSetting`/`SetHeroLotterDecompositionSetting`/`SaveSort`，L1239-1241）：「自动分解 2星&3星」为本地设置，未观察到 C2S。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §CS Round 150）

### 2. 协议与抓包

- `TransSacredObject2SkillPoint_C2S_Msg=1211` `{1: repeated SacredObject{1:sacredObjectId, 2:num}, 2: coinType}` → `1212`（空 S2C）。
- 实机（旧服务端 generic-empty）：铜币分解 `body=10 0a0608b1ac0110011002`（22065 避芒击惰信物×1, coinType=2）；帝国币分解 `body=10 0a0608b1ac011001100f`（同信物, coinType=15）。
- `DecomposeHeroSkill_C2S_Msg=1022` `{1:SkillItemInfo,2:CoinType}` → 1023（未做）。

### 3. 官方表值（UI 读数还原；AOEPBIN 表不可读）

- 每枚信物消耗固定：铜币 50 / 帝国币 5（与品质无关；r1321/r1322/r1323/r1331：1 枚=5/50，3 枚=15/150，5 枚=25/250）。
- 基础技能点（铜币分解）：q5=80、q4=40、q3=20、q2=10（5*2^(q-1)；q1 无信物，外推 5）。读数：q5×1=80（r1331）；q4×1=40（r1321）；q4×2+q3×1=100（r1322）；q4×2+q3×2+q2×1=130（r1323）；q2×1=10（r1334）。
- 帝国币分解（CT_Silver=15）= 基础 ×2（客户端“双倍获取”提示乘 2）。

### 4. 服务端实现

- `server/hero_collect_data.py`：`SACRED_ITEM_QUALITY`（ItemConfData type 76/77 信物 → field17 品质；446 条：q5=375,q4=59,q3=6,q2=6）。
- `server/player_data.py`：`SACRED_RESOLVE_COST_COPPER=50`、`SACRED_RESOLVE_COST_SILVER=5`、`SACRED_RESOLVE_SILVER_MULT=2`、`sacred_skill_point_value`、`trans_sacred_to_skill_point`（校验 coinType/num/信物/库存/货币 → 扣信物+货币（铜币 `_spend_copper` 同步资源 #7；帝国币 coins[15]）→ `skill_points += gain`；失败不改档：`COIN_TYPE_INVALID/NUM_INVALID/NOT_SACRED_OBJECT/ITEM_NOT_ENOUGH/EMPTY/COIN_NOT_ENOUGH`）。
- `server/game_logic.py`：`t == 1211` → 解析 → 调用 → 保存 → `[552 RootAttrNtf, 1212]`；失败 1212 error_code=1。

### 5. 实机（18:18–18:20）

- 图 344：弹窗 5 个信物（避芒击惰 q5×1、毁灭的预示 q5×1、火球轰击 q4×2、冲击 q3×2、激怒 q2×2）。
- 18:18:40 铜币分解 22065×1：选中显示“可获得 80 / 帝国币 5 / 铜币 50”（图 345）、高品确认（图 346）→ `1211 body=10 0a0608b1ac0110011002` → 日志 `TransSacredObject2SkillPoint coin=2 count=1 cost=50 gain=80 consumed={22065: 1} skillPoints=390` → 552(7344B)+1212 → 技能点 310→390、背包 8/800→7/800（图 347）。
- 18:18:57 帝国币分解 22054×1：选中显示“可获得 10”（图 348）→ 帝国币 5 确认（图 349）→ `1211 body=10 0a0608a6ac011001100f` → `coin=15 count=1 cost=5 gain=20 consumed={22054: 1} skillPoints=410` → 技能点 390→410、背包 7/800→6/800、帝国币 1000002094→1000002089、激怒 2→1（图 350）。
- 存档：`skill_points=410`；22065 无、22054=1、22001=2、22048=2、22008=1；coins[2]=297761/资源#7≈297761；coins[15]=1000002089。
- 18:20 冷启动重登：英雄页技能点 410 保持（图 351）。
- 沙箱注入了 q2/q3/q4 信物（22001×2/22048×2/22054×2）用于读表值与实机验证（测试资源）。

### 6. 口径与边界

- **E4a 信物兑换技能点（1211/1212）**：功能实机 ✅；表值由实机 UI 读数还原（官方 `SacredObjectTransferSkillPointConfData` AOEPBIN 不可读）。
- **E4b 招募自动分解（1022/1023）**：未做（本地设置；未抓到 C2S）。E4 总状态 ⚠️。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §CS Round 150）
- 若后续解密 AOEPBIN，可校对 q1 与公式。

### 7. 测试与文档

- 新增 `test_trans_sacred_to_skill_point_1211`（铜币分解 +160/-150 铜币；帝国币分解 +200/-10 帝国币；5 类拒绝不改档；存档保持；帝国币沙盒接近无限重载补足）→ **135 项全绿**。
- 文档：清单页眉/E4/I1/I3/技能入口/摘要 + §BW；README §75；update-record §100；证据 `analysis/e4_skillpoint_resolve_evidence.md`；截图 344–351。

## BX. Round 105（2026-12-28）D8c「概率详情」根因定位 + 热更补 probabilityDesc(field 21)（未闭环；135 项测试）

### 1. 现象与脚本（mem19，base 0x41a38000000）

- 实机：招募页「奖池预览」→ `Menu_HeroLotteryReward` 正常（英杰池 500（R141 前 700）：英雄/技能页签 + 10 位英杰卡，图 352）；点左上「概率详情」（约 316,326；另试 260/370/316,310）→ 无弹窗、无 Lua 报错、无 C2S。
- `Menu_HeroLotteryReward`：两个 handler（0x41a3b687700 L83-86 / 0x41a3b687780 L92-95）= `row = mgr.cfg:GetHeroRecruitGeneralPoolById(lotteryId)`；`UIUtil.ShowYes(row.probabilityDesc, true)`。
- `Pan_HeroLotteryRewardCell`：`OnCreate` 0x41a3b68bb00 L59-99 `AddBtnListener(m_BtnProbability, OnClickProBtn)`；`OnClickProBtn` 0x41a3b68dd80 L191-193 调 upvalue `clickProCall`；另有 0x41a3b68eb80 L464-469 `UIUtil.OpenDropRatePage()`。
- 即预期路径：`m_BtnProbability → clickProCall → MenuLotteryReward handler → ShowYes(probabilityDesc)`；`probabilityDesc` 为 nil 时静默无弹窗（与旧 D8c 判断一致）。

### 2. 字段定位（ResHero.pb）与数据缺口

- 从设备拉取 `res/main/protobuf/cfg/pb/ResHero.pb`（70733B）：`HeroRecruitGeneralPool` 消息中 **field 21 = `probabilityDesc`**（optional string，json_name 同名；紧随 tagAtlas(19)/tagSprite(20)，后接 guaranteedOrange(22)/guaranteedPurple(23)）。
- 原 `HeroRecruitGeneralPool_replace.pbin`（story-1004，119 行）全部无 field 21；600 行 f39（“1. 每5次招募必得传奇英雄。”）是另一字段，不用于概率详情。

### 3. 本轮热更数据（analysis/patch_s1004_probdesc.py）

- 给 119 行逐行写入 f21 `probabilityDesc`（自建规则文案，标【本服自建规则】；官方概率表未解密）：
  - **500 传奇英杰（R141 前自建 700；官方行 type=8、名称传奇英杰、2055 券单抽 1/五连 5、featured 26 赵云、57 英杰、每日上限 200 已服务端强制 R142；概率/保底/优先顺序自建）**：2055×1 必得未拥有传奇英杰（5★、激活英杰状态 +10 自由属性点），全拥有转信物，每次 +10 技能点（五连×5 客户端未开放入口）。
  - 1 精锐招募：12% 随机英雄 / 50% 英雄信物 / 38% 技能信物；+0 技能点。
  - 缺组活动池（201-203、600、19 等）：10% 当期 UP；其余按奖池预览清单权重（重复英雄转信物、技能包发技能道具）；连续 5 次未出新英雄必得未拥有英雄（优先 UP）；10 连必得 UP 本体；201-203 每次 +20 技能点、其余 +10。
  - 其它普通池：10% UP / 22% 随机英雄 / 36% 英雄信物 / 32% 技能信物；5 抽保底；+10 技能点。
- 下发验证：18:36:12 登录 1379 `ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)` 73975B；设备 overlay `res/cfg/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin` = 89082B（含 119 处文案）；重启后内存（mem20）可见 119 份文案 → **f21 已下发并被载入**。

### 4. 未闭环（诚实记录）

- 18:36 与 18:46（补数据后冷启动重登）两次点击「概率详情」仍无弹窗/无报错/无 C2S。
- 说明除缺 f21 外还有一层：当前预览页左上按钮的点击回调链（`OnClickProBtn→clickProCall→ShowYes`）未触发（`Menu_HeroLotteryReward.OnCreate` 未见 m_BtnProbability 绑定/`SetClickProCall` 字符串，可能由父级/模板回调或 prefab 绑定）；或 `UIUtil.ShowYes` 实现/入参不同（其定义未在已扫描源码中找到，疑 C#/XLua/主 chunk）；或 `lotteryId` 上下文问题。
- **D8 状态不变**：功能（预览/列表）✅ / 内容准确性（官方概率）⚠️；D8c 仍未实机弹出，不得记闭环。
- 下一轮：在 mem20 追踪 `m_BtnProbability`/`OnClickProBtn`/`clickProCall` 的实际绑定与 `SetClickProCall` 调用方；或验证 `OpenDropRatePage` 通用概率页入口；并核实 `UIUtil.ShowYes` 实现。

### 5. 测试与文件

- 无 Python 逻辑/测试变更 → **135 项保持全绿**。
- 新增 `analysis/patch_s1004_probdesc.py`、`analysis/d8c_probability_evidence.md`；更新 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119 行 f21，89082B）；截图 352/353。

## BY. Round 106（2026-12-28）D8c 定性：概率详情 = 官方外链（OpenDropRatePage→OpenWebUrl），非游戏内弹窗；135 项测试

### 1. 子 proto 映射（mem20，base 0x25462000000）

- `Pan_HeroLotteryRewardCell` 类 proto（0x254653b5480）children 数组（ptrs[2]=0x254694d3720，索引 1..18）：
  - child[15] = **0x254653b6580（L464-469）**：`UIUtil.OpenDropRatePage()`；
  - 类 proto `SETFIELD key='OnClickProBtn'`（instr 118）的 CLOSURE 为 Bx=15（instr 117）→ **OnClickProBtn → OpenDropRatePage()**。
- 因此「概率详情」按钮不读取 `probabilityDesc`；MenuReward L83-86/L92-95 的 `clickProCall` 回调是其它路径（R105 补的 f21 对当前按钮不起作用，保留无害）。

### 2. OpenDropRatePage 实现（UIUtil_Other 0x254628e6480 L141-155）

- `if SysUtil.IsGlobal() then UIUtil.ShowMsg('Text_ProvinceSelect_NotOpen_Des'); return end`（文案“此处暂不开放，请领主大人换一处试试吧。”）；
- 否则 `row = mgr.cfg:GetMiscConfById(1)`；默认 URL `https://dg.qq.com/webplat/info/news_version3/58876/58877/m22333/202109/900062.shtml`；若 `row.platformJumpConf.urlDropRatePage` 非空则取其值；最后 `OpenWebUrl(url)`。
- `MiscConf.pbin` 行 1：field **36**（platformJumpConf）内含 `urlDropRatePage = https://dg.qq.com/webplat/info/news_version3/58876/58877/m22333/202109/900062.shtml`（官方概率公示页）。
- `SysUtil.IsGlobal`（0x254628a9f80 L4-9）：缓存 `CS.SysUtil.IsGlobal()` 返回值。

### 3. 实机证据（18:51）

- 点「概率详情」后**立即截屏**（图 354/r1382）：无“此处暂不开放”toast → `IsGlobal()==false`；
- logcat 无浏览器/Intent/URL 记录，`topResumedActivity` 仍为 `com.chongfn.tmaoe/com.tencent.tmaoe.MainActivity` → `OpenWebUrl` 在模拟器（无默认浏览器/无外网）静默失败；
- 全程无 Lua 报错、无 C2S。

### 4. 结论与口径

- D8c“点击无弹窗”= **官方概率公示为外链网页**，客户端内不渲染概率文本/弹窗；离线/模拟器不可达属**环境边界**，不是缺数据、也不是服务端可修复的弹窗。
- D8c 不再按“补弹窗数据”推进（若未来要游戏内概率说明只能新增自建 UI，需另立项并标注）；D8 状态保持 **功能（预览/列表/已有数量）✅ / 内容准确性（官方外链不可达 + 自建映射）⚠️**。
- R105 的 f21 `probabilityDesc` 热更数据保留（当前按钮不使用，无害）。

### 5. 测试与文件

- 无 Python 逻辑/测试变更 → **135 项保持全绿**。
- 证据 `analysis/d8c_probability_evidence.md` §7；截图 354；README §77；update-record §102。

## BZ. Round 107（2026-12-28）E4b 招募自动分解实机闭环（492 field4/5 → 493 autoCost/decomposeNum/newDecomposeItems；137 项测试）

### 1. 结论

- **E4b 功能实机 ✅**：铜币自动分解（q2/q3）、帝国币自动分解（q2，×2 技能点）、关闭自动分解（卡片入包）、重登保持；抽到的信物/技能卡现在真实入包。
- **官方对照 ⚠️**：技能点 `5*2^(q-1)` 与帝国币 ×2 沿用 R104 UI 还原值（官方 `SacredObjectTransferSkillPointConfData` AOEPBIN 不可读）；
  每张货币消耗 50 铜币 / 5 帝国币为官方 `MiscConf.heroConf` 值。
- **E4 口径**：E4a（R104 1211/1212 实机 ✅）+ E4b（R107 自动分解实机 ✅）；`DecomposeHeroSkill 1022/1023` 手动分解未实机；自动进阶在该时点未做——**Round 131 已实机接入（492 field9/10 → 493 field12，见 E4d/D10 行，R131 更新）**。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §CS Round 150）
- **附带修复**：`502 LordSettingInfoSet` 原走 generic-empty 503 不入档 → 客户端自动分解勾选不生效；已实现 `502 → 503 echo + 552 userAttr.settingInfo(45)` 并持久化 `lord_settings`。

### 2. 客户端读取规则（mem21，base 0x25462000000）

- `PopupBox_HeroLotteryShowReward` RefreshUI（0x254689c5600 L726-858）：`m_LabNumSkill=tostring(floor(netInfo.gainedSkillPoint or 0))`；
  遍历 `netInfo.autoCost`：`coinType==CT_Copper` 累加进 m_LabNumCoin（铜币），`CT_Silver` 累加进 m_LabNumCoin2（帝国币），两标签显示汇总；
  `m_PanCoin1/m_PanCoin2` 显隐由 `GetHeroLotterDecompositionSetting()` 决定（与 autoCost 是否存在无关）；两项均未勾选时 `m_LabHintGroup` 显示“未设置自动分解”。
- `ListItem_HeroLotteryShowRewardCell` InitSkill（0x254689c9a00 L92-178）：遍历 `netInfo.newDecomposeItems`，`itemId==skillId` 且 `index==单元格序号-1`（0 基）→ `m_PicResolve` 显示“已分解”；卡片仍由 `items` 展示。
- `HeroLotteryMgr.SetHeroLotterDecompositionSetting`（0x25464dfe880 L1175-1202）：`LST_LotteryDecomposition1/2`（78/79）值 1=铜币、2=帝国币、0=未设置；128/129=自动进阶 3/4 星。`Req_RecruitHero`（0x25464dfed80 L7-73）据此生成 492 field4/field5。

### 3. 数值与实现

- `MiscConf.pbin` 行1 field11 `heroConf`：`heroRecruitAutoCopperCost=50`、`heroRecruitAutoSilverCost=5`（`ResMisc.pb` `HeroConf` f10/f11）；
  r1412 下拉与 r1423 确认弹窗（“2星技能卡 … 帝国币 x5”）印证。
- `hero_collect_data.SKILL_ITEM_QUALITY`（85 张，type70→field17：q2×6/20054-20059、q3×6/20048-20053、q4×25、q5×48）。
- `hero_recruit.py`：`parse_auto_decompose`（field4 为真才解析 field5）；`apply_auto_decompose`（抽到的信物 19000+/22000+ 与未分解技能卡入包；
  自动分解按张扣 50 铜币或 5 帝国币、加 `sacred_skill_point_value(q, coinType)` 技能点、卡不入包；货币不足不分解入包——自建规则）；
  `recruit_hero` 在招募扣费后调用；493 写 field3（卡池固定 + 分解总量）、field4（autoCost 按币种汇总）、field5（decomposeNum）、
  field13（newDecomposeItems 0 基序号+itemId），field1 保留被分解卡用于展示。
- `player_data.py`：`Player.lord_settings`；`_setting_info`；非空时 `userAttr field45 settingInfo{1:{1:id,2:value}}`。
- `game_logic.py`：`502` → 保存 + `503 {1:key,2:value}` + `552`；RecruitHero 日志追加 `autoDecompose/autoCost/decomposeNum/autoSkillPoint`。

### 4. 单测（137）

- 新增 `test_recruit_auto_decompose_492_493`（铜币 q2/q3、帝国币 q2、设置不匹配、field4=0、铜币不足、信物入包、存档保持）。
- 新增 `test_lord_setting_502_503_persists_and_user_attr_setting_info`（502→[503 echo,552]；settingInfo(45)；重登/重载保持）。
- 调整 `test_hero_recruit_and_growth`：因信物真实入包、5 连随机可能抽到 19016/19004 信物，490/1031 前固定信物数量为 2/1。
- `python -m unittest discover -s server\tests` → **Ran 137 tests … OK**（连跑 6 次均 OK）。

### 5. 实机（2026-12-28，19:14–19:23）

- 铜币 q2：19:14:21 20058、19:14:30 20059 铁壁 → `autoCost={2:50}`、`decomposeNum=1`、`autoSkillPoint+10`、`skillPoint+20`；结果页 分解消耗 铜币 50 / 获得技能点 20 / 已分解（图 356/r1415）；493 hex 含 `1814 220408021032 2801 5001 6a06080010db9c01`。
- 铜币 q3：19:15:15 20048 冲击 → `autoSkillPoint+20`、`skillPoint+30`；图 357/r1419「分解消耗 铜币 50 / 获得技能点 30 / 已分解」；493 hex 含 `181e 220408021032 2801 5001 6a06080010d09c01`；存档 技能点 510、铜币 297612。
- 根因定位：19:15:43 改勾选后 502 只回 generic-empty 503 → 19:16:13 的 492 仍发铜币（`autoCost={2:50}`）。
- 补 502 支持后重启（19:18:56）：19:20:20 勾选二星帝国币 → 日志 `LordSettingInfoSet key=78 value=2 → {'78':2,'79':1,'128':0,'129':0}`；
  19:20:31 单抽 20054 激怒，492 `field5=[{2,15},{3,2}]`，`autoCost={15:5}`、`autoSkillPoint+20`、`skillPoint+30`；
  493 hex 含 `181e 2204080f1005 2801 5001 6a06080010d69c01`；图 359/r1433「分解消耗 帝国币 5 + 铜币 0 / 获得技能点 30 / 已分解」；顶栏帝国币 1000002089→1000002084；存档 技能点 560、铜币 297562、银币 1000002084、20054 不在背包。
- 关闭两项（78=0/79=0）→ 19:21:18 单抽 20059，492 `field4=0`/无 field5，`autoCost={}`、`skillPoint+10`；493 `…180a 5001`；
  图 360/r1437「未设置自动分解 / 获得技能点 10 / 铁壁 无已分解」；20059 入包（图 362/r1443 背包 铁壁×1）。
- 19:22:27 冷重启重登：图 361/r1438 顶栏 帝国币 1000002084、下拉 自动分解(未设置) 全未勾 → 设置与货币持久。
- 最终存档：`skill_points=580`、`coins['2']=297562`、`coins['15']=1000002084`、`lord_settings={'78':0,'79':0,'128':0,'129':0}`、
  `items` 含 `20059:1`、`19003:1`；20048/20054/20056/20058 不在背包。

### 6. 剩余缺口

`DecomposeHeroSkill 1022/1023` 手动分解；自动进阶 `isBlue/PurpleAutoStageUp`（492 field9/10，R107 抓包均 OFF；**R131 已实现并实机，见 D10/E4d**）；
连续招募 `continueRecruitNum` 铜币不足自动停止；货币不足不分解入包仅单测；多张卡（10 连）`newDecomposeItems.index` 未实机逐卡核对；
493 `decomposeItems(7)`/`extraItems(11)` 未用；官方技能点表可解后校对 q2/q3=10/20 与帝国币 ×2。

## CA. Round 108（2026-12-28）E4c 手动分解技能卡实机闭环（1211 扩展 SKILL_ITEM_QUALITY + 1022/1023 协议补齐；138 项测试）

### 1. 结论

- **手动分解技能卡功能实机 ✅**：入口是 **背包→技能卡→右侧「转换技能点」→ `PopupBox_HeroSkillResolve`**；客户端发 **1211**（不是 1022）。
- 修复前根因：`trans_sacred_to_skill_point` 只认 `SACRED_ITEM_QUALITY`（19000+/22000+ 信物），技能卡 2000n 被判 `NOT_SACRED_OBJECT`；
  实机 `1211 body=10 0a0608db9c0110011002`（铁壁 20059 ×1, coinType=2）被拒 → 客户端弹 `protoId: 1211 errorCode: 1`（图 366/r1453）。
- 修复：品质查找 fallback 到 `SKILL_ITEM_QUALITY`（ItemConfData type=70，85 张）；与信物同表：每张铜币 50 / 帝国币 5；q2=10、q3=20、q4=40、q5=80；帝国币 ×2。
- 另补齐 `1022 DecomposeHeroSkill_C2S → 1023`（只收技能卡；单测；客户端已加载脚本未见调用，实机入口走 1211）。

### 2. 客户端入口/读数（实机）

- 背包点技能卡 → 详情文案“获得后，将解锁技能X。如果已经解锁，将获得X信物。”+ 按钮「转换技能点」（图 363/r1450）。
- `PopupBox_HeroSkillResolve`：左侧信物背包默认筛选「稀有信物以下」（4★/5★ 需切「全部信物」）；选中卡后：
  - 铁壁 q2：可获得 **10**，帝国币分解 **5**（双倍获取）/ 铜币分解 **50**（图 365/r1452）；
  - 剑盾突击 q4：可获得 **40**，帝国币分解 5 / 铜币分解 50（图 370/r1471）。
- 确认弹窗：帝国币 → `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 [帝国币] 5帝国币 分解信物?”（图 367/r1462）；
  q4 铜币 → “传说信物和史诗信物十分珍贵，可用于激活英雄天赋。是否确认分解?”（图 371/r1472）。

### 3. 服务端改动

- `player_data.trans_sacred_to_skill_point`：`quality = SACRED_ITEM_QUALITY.get(id) or SKILL_ITEM_QUALITY.get(id)`；其余校验/扣费/技能点逻辑不变（20000 技能点道具、6003 仍 `NOT_SACRED_OBJECT`）。
- `game_logic`：新增 `t == 1022` 处理器：`{1: repeated SkillItemInfo{1:skillItemId,2:cnt}, 2:coinType}` → 校验币种/技能卡 → `trans_sacred_to_skill_point` → 保存 → `[552, 1023]`；错误 `COIN_TYPE_INVALID`/`NOT_SKILL_ITEM`/`EMPTY`/`ITEM_NOT_ENOUGH`/`COIN_NOT_ENOUGH`。
- 1211 路径不改协议，仅扩展可分解品质表。

### 4. 单测（138）

新增 `test_skill_card_convert_to_skill_points_1211_and_1022`：
1211 铜币 q2（20059：+10/-50 铜币）、帝国币 q3（20048：+40/-5）、帝国币 q2（20054：+20/-5）；拒绝 20000/6003、数量不足、货币不足（不改档）；
1022 铜币 q2（+10/-50）、非技能卡 `NOT_SKILL_ITEM`、空 `EMPTY`、非法币种 `COIN_TYPE_INVALID`；存档重载 `sp0+80`、三卡为 0、铜币 `cu0-100`。
`python -m unittest discover -s server\tests` → **Ran 138 tests … OK**（连跑 3 次）。

### 5. 实机（2026-12-28 19:33–19:39）

- 19:33:42 修复前：铁壁 20059 铜币分解 → 1211 → `NOT_SACRED_OBJECT` → 报错弹窗（图 366/r1453）。
- 19:34:47 服务端重启（含修复）；19:35:46 客户端冷启动（pid 51267）。
- 19:36:23 铁壁 q2 帝国币分解（图 367/r1462 确认）：`1211 coin=15 count=1 cost=5 gain=20 consumed={20059:1} skillPoints=600`；
  信物背包 8→7、铁壁消失、可获得 0；顶栏 获得技能点 **600**、帝国币 **1000002079**（图 368/r1463）；存档 `skill_points=600, silver=1000002079, 20059 不在背包`。
- 19:36:51 未设置自动分解单抽（池 600）：抽到 4★ **剑盾突击 20043**，`autoDecompose=[] autoCost={}`、`skillPoint+10`；结果页「未设置自动分解 / 获得技能点 10 / 新」（图 369/r1464）；顶栏 610；20043 入包。
- 19:38:41 剑盾突击 q4 铜币分解（图 371/r1472 史诗确认）：`1211 coin=2 count=1 cost=50 gain=40 consumed={20043:1} skillPoints=650`；
  信物背包 7/800（卡消失）、可获得 0；顶栏 获得技能点 **650**（图 372/r1473）；存档 `skill_points=650, copper=297512 (-50), silver=1000002079 不变, 20043 不在背包`。
- 最终存档：`skill_points=650`、`coins['2']=297512`、`coins['15']=1000002079`、`lord_settings={78:0,79:0,128:0,129:0}`；20043/20059 不在背包；19003 信物仍在。

### 6. 剩余缺口

自动进阶 `isBlue/PurpleAutoStageUp`（492 field9/10；**R131 已实机，见 D10/E4d**）；连续招募铜币不足自动停止；`1022/1023` 未实机（客户端走 1211）；
手动分解实机覆盖 q2×帝国币、q4×铜币，其余品质×币种与「全部放入」多张/混合信物一次分解由同公式与单测覆盖；
官方技能点表可解后校对公式；自动分解货币不足入包仍为自建规则（仅单测）。

## CB. Round 109（2026-12-28）E4 状态拆分纠正 + 「全部放入」批量转换实机 + D17 重置入口调查（138 项测试）

### 1. E4 状态拆分纠正（监督验收 Round 107 意见）

此前 E4 行把 E4a/E4b 的实机结果与 E4c（1022/1023 手动分解）、自动进阶等未完成项合并在一个“✅ 功能实机”状态里，容易被读成全部完成。Round 109 拆为五行（E4 总 + E4a–E4d），逐项标状态/证据/剩余项：

| 子项 | 内容 | 状态 |
| --- | --- | --- |
| **E4 总** | 信物兑换 / 自动分解 / 手动分解技能卡 / 1022-1023 / 自动进阶 | **⚠️ 部分功能✅ / 未完成项⚠️**（E4d 自动进阶已由 R131 实机接入；1022/1023、连续招募自动停止等仍未完成）（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §CS Round 150） |
| E4a | 信物兑换技能点（1211/1212；信物、全部放入） | 功能实机 ✅ / 官方对照 ⚠️（公式自建） |
| E4b | 招募自动分解（492/493；502/552 设置） | 功能实机 ✅ / 官方对照 ⚠️（消耗 50/5 为官方值；公式自建） |
| E4c | 手动分解技能卡（1211 技能卡 2000n；含 1022/1023 协议） | 1211 路径功能实机 ✅ / 官方对照 ⚠️；1022/1023 **仅协议+单测未实机** |
| E4d | 自动进阶（isBlue/PurpleAutoStageUp，492 field9/10） | **功能实机 ✅ / 官方对照 ⚠️（R131 实机：492 field9/10 → 493 field12；连续招募跳过仅单测、卡→信物等价与 rewardId=0 为自建）** |

**E4 剩余项**：① E4d 自动进阶：**R131 已实机接入（492 field9/10 → 493 field12；原“未做/无实机”记录作废）**；连续招募跳过仅单测、卡→信物等价与 rewardId=0 为自建、官方对照 ⚠️；② `DecomposeHeroSkill 1022/1023` 已实现+单测，但客户端已加载脚本未见调用、无真实 1022 请求（实机手动分解走 1211）；③ E4b：连续招募 `continueRecruitNum` 铜币不足自动停止；多卡（10 连）`newDecomposeItems.index` 未逐卡实机；货币不足不分解入包为自建规则（仅单测）；④ E4c：手动分解实机覆盖 q2×帝国币、q4×铜币、批量混合；其余品质×币种由同公式/单测覆盖；⑤ 官方 `SacredObjectTransferSkillPointConfData`（AOEPBIN）可解后校对 `5*2^(q-1)` 与帝国币 ×2。

### 2. Round 109 实机：全部放入 + 多对象一次 1211（补强 E4a/E4c）

- 19:50:31 背包（信物 7/800）→ 点「转换技能点」→ `PopupBox_HeroSkillResolve` → 筛选「全部信物」→「全部放入」：
  兑换消耗 = 毁灭的预示×1、火球轰击×2、孙武信物×1、激怒×1、冲击×2（7 件）；可获得 **290**（铜币基准）；**帝国币分解 35**（7×5，双倍→580）；**铜币分解 350**（图 373/r1493）。
- 点「帝国币分解」→ 高品确认“传说信物和史诗信物十分珍贵…”（图 374/r1494）→ 确定 → 货币确认“是否消耗 [帝国币] 35帝国币 分解信物?”（图 375/r1495）→ 确定。
- 19:51:06 服务端收到 1211 `body=42`：`100f`（coin=15）+ 5 个 SacredObject：`(22008,1)(22001,2)(19003,1)(22054,1)(22048,2)`；
  日志 `TransSacredObject2SkillPoint coin=15 count=7 cost=35 gain=580 consumed={22008:1,22001:2,19003:1,22054:1,22048:2} skillPoints=1230`；1212 成功。
- 弹窗刷新：信物背包 **0/800**（“信物不足以分解，招募获得更多信物”+ 前往招募）；顶栏 获得技能点 **650→1230**、帝国币 **1000002079→1000002044**、铜币 29.7万不变（图 376/r1496）。
- 存档：`skill_points=1230`、`coins['15']=1000002044`、`coins['2']=297512`；7 件全部扣清；`lord_settings={78:0,79:0,128:0,129:0}` 不变。

### 3. D17 英雄重置/技能重置入口调查（仍未实现，不占位）

- 协议：`1333 ResetHero_C2S{1:heroId,2:useItem,3:useNoLoseItem,4:useSilver}→1334`（空 S2C）、`1900 ResetHeroSkill_C2S→1899`、`1948→1949`、`2936→2937`、`1040 ResetHeroAttr（洗点，已实现）→1041`、`3339/3340`、`4068/4069`。
- 规则文本（TextClient 解码）：`Reset_Hero_Des_1` 英雄等级保留、返还所有养成消耗信物、重置装配技能、新手 100%/其他 80% 技能点、冷却 2h→2h→2h→12h→1天→2天→5天（全英雄共用）；`Reset_Skill_Des_1` 返还技能进阶信物、不影响装配状态、恢复到 0 阶、冷却 2h→2h→1天（全技能共用）；`Hero_PureReset_Title`=无损重置英雄。
- 入口（mem22，base 0x3b51a000000，英雄页/技能页已加载）：
  - 英雄页底部 ↺ → `PopupBox_HeroHistoryN_UGUI`（英雄简介）：`m_BtnReset→OnClickResetBtn→PopupBox_Hero_Reset`；实机曹操显示“培养消耗：兵种韬略 剑士韬略”“尚未消耗任何信物”，重置按钮未出现（依赖“已消耗信物/培养消耗”记录；服务器未记录升星/进阶消耗历史）——图 377/r1481；
  - 技能页：`Menu_HeroSkillDetail` `m_BtnRefresh→OnClickResetBtn`；`PopupBox_HeroSkillLevelUp` `m_BtnReset→OnClickResetBtn→PopupBox_Hero_Reset`；`Pan_HeroSkill` `m_BtnReset→OnClickUnloadBtn`（卸下）；图 378/r1482；实机点 ↻ 无响应/无 C2S（未满足条件或未走该按钮）。
- 下轮实现：记录英雄升星/技能升阶“已消耗信物”历史（返还依据）；下发 `userAttr.heroInfo.resetInfo{heroResetCnt,skillResetCnt}` 与 GetResetCdTime；实现 1333/1900/1040 的返还/冷却/无损券/帝国币；实机验收真实 1333/1900 请求、返还、存档/重登。

### 4. 测试与文档

- 本轮无服务端逻辑/测试变更：`python -m unittest discover -s server\tests` → **Ran 138 tests … OK**（连跑 3 次）。
- 文档：清单页眉 Round 109；E4 → 总行 + E4a/E4b/E4c/E4d 四行；D17 行更新；I1/I3 更新；新增 §CB；README §80；update-record §105；截图 373–378；证据 `analysis/e4_status_split_and_batch_resolve_evidence.md`。

## CC. Round 110（2026-12-28）D17 英雄重置 1333 实机闭环 + 1346 技能重置/1563 冷却查询实现（139 项测试）

### 1. 结论与状态

- **D17 = ⚠️ 部分功能✅ / 未完成项⚠️**：**1333 ResetHero 实机 ✅**（真实 1333 请求、返还信物、扣 2056 重置券、星级回退、等级保留、resetInfo、重登保持）；
  **1346 HeroSkillStageReset / 1563 GetResetCdTime** 实现+单测（1346 实机入口未定位，无真实 1346 请求）；1040 洗点此前已实现。
- 未做：2057 无损重置券实机、冷却中免费/倒计时完整表现、技能点 100%/80% 返还、装配技能卸载、兵种韬略/金印返还、1948/2936/1219/1905。

### 2. 协议/字段/入口

- `1333 {1:heroId,2:useItem,3:useNoLoseItem,4:useSilver} → 1334`（空）+552；`1346 {1:skillId} → 1347`；`1563 {1:type,3:resetCnt} → 1564 {1:cdTime}`（英雄重置 type=0；技能 type=2）。
- `proto_Hero`：26 costHeroSacredObject / 27 costSkillSacredObject / 28 costCommonSacredObject（repeated proto_SacredObject），空列表清标志 4026/4027/4028；
  `proto_HeroInfo.resetInfo(23)`：heroResetCnt/heroCoolingEnd/skillResetCnt/skillCoolingEnd/cleanCdFlag/skillLevelResetCnt。
- 入口（mem22，base 0x3b51a000000）：英雄页 ↺ → `PopupBox_HeroHistoryN_UGUI`（英雄简介，`m_BtnReset` 仅在 26/27/28 非空时显示）→ `PopupBox_Hero_Reset` → 1333；
  技能页 `PopupBox_HeroSkillLevelUp.m_BtnReset` 仅霍去病专属；`Pan_HeroSkill.m_BtnReset→OnClickUnloadBtn`（卸下）；`Menu_HeroSkillDetail.m_BtnRefresh→OnClickResetBtn` 未找到打开路径 → 1346 实机入口未定位。

### 3. 服务端实现

- `player_data.py`：`Player.hero_reset_info`、`Player.skill_cost_sacred`；246/1031 记录 `cost_sacred`+`base_star`；1026 记录 `skill_cost_sacred`；
  `_hero_entry` 输出 26/27/28 + 空列表 `*_is_cleared`；`_hero_info` 输出 resetInfo(23)；`hero_reset()`、`hero_skill_stage_reset()`、`reset_cd_time()`。
- `game_logic.py`：`1563→1564`、`1333→[552,1334]`、`1346→[552,1347]`；日志 GetResetCdTime/ResetHero/HeroSkillStageReset。
- 自建简化：`useSilver` 1000 帝国币；冷却按文本表；`base_star`=首次记录消耗前星级；技能点返还/装配卸载/韬略重置未做。

### 4. 单测（139）

新增 `test_d17_hero_reset_and_skill_stage_reset`：246/1026 消耗记录与 552 字段；1563 未重置=0；1333 免费重置（返还 19004、星级回 1、等级保留、cost 清空+4026 标志、resetInfo=1）；
冷却中用 2056（曹操 5→4★、返还 19018×2、2056→0）；冷却中无支付 `RESET_CD`、无券 `RESET_ITEM_NOT_ENOUGH`；帝国币 1000 路径（孙武 5→4★、返还 19014）；
1346 返还 22065、stage→1、重复 `RESET_CD`；1563 type=1/2 均>0；存档重载保持。`Ran 139 tests … OK`。

### 5. 实机（20:01–20:05）

- 种子（说明）：存档补记曹操(18) `base_star=4, cost_sacred={'19018':2}`；预置 `skill_cost_sacred={'200065':{'22065':1}}`（供 1346 后续）；真实消耗记录逻辑由单测覆盖（R109 批量分解后背包信物为空，无法再 UI 升星）。
- 20:02:44 英雄页 → ↺ → 英雄简介（图 379/r1510）：培养消耗 兵种韬略/剑士韬略 + 曹操信物×2；无损重置（灰）/重置英雄（黄）。
- 20:03:04 点重置英雄 → `1563 body=08001801` → `GetResetCdTime type=0 resetCnt=1 -> cdTime=0` → `PopupBox_Hero_Reset`（图 380/r1511）。
- 20:03:19 点“重置”（2056×1）→ **1333 body=08121001** → `ResetHero hero=18 star=5->4 refund={19018: 2} paid={'item': 2056} resetCnt=1 coolingSec=7200 skillPoints=1230`。
- 存档：2056 1→0、19018 +2、曹操 star=4、level=30、base/cost 清空、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599315}`、skill_points=1230、copper=297513、silver=1000002044。
- 修复前重开简介仍显示旧“曹操信物×2”（图 381/r1512）→ 补 `*_is_cleared(4026/4027/4028)`；重启/重登后：曹操 4★（图 382/r1515）、英雄简介“尚未消耗任何信物”+按钮消失（图 383/r1517）。

### 6. 剩余缺口

1346 实机入口；2057 无损券实机；冷却中免费倒计时；技能点 100%/80% 返还与装配技能卸载；兵种韬略/金印返还；1948/2936/1219/1905；旧档无历史时按钮不出现；`base_star` 自建规则。

## CD. Round 111（2026-12-28）D17 补强：2057 无损重置实机 + 1563 冷却查询实机 + 1346 入口调查（139 项测试）

### 1. 结论

- **2057 无损重置券实机 ✅**：1333 `body=1801080e`（heroId=14, useNoLoseItem=1）→ 返还 19014×1、2057→0、孙武 5★→4★、等级 30 保留、`heroResetCnt`/`heroCoolingEnd` **不变**（按文本“重置后不会触发冷却时间”）。
- **1563 冷却查询实机 ✅**：英雄冷却中查询返回 `cdTime=6848/6745`（>0），未冷却时 0。
- **552 清缓存即时生效**：无损重置后英雄简介立即“尚未消耗任何信物”、按钮消失（图 387/r1523），无需重登。
- **1346 技能重置**：入口链 `m_BtnDetail → OnClickHeroSkillDetail`（0x3b52582c300）→ `Menu_HeroSkillDetail`；技能页画面按钮/显隐未定位、`m_BtnRefresh→OnClickResetBtn` 弹窗流程未取得 → **1346 仍仅单测，未实机**。

### 2. 服务端修正

- `hero_reset`：`pay['item']==HERO_NOLOSE_RESET_ITEM(2057)` 分支不增加 heroResetCnt、不改变 heroCoolingEnd（`coolingSec=0`）；2056 券 / 帝国币(自建 1000) 路径仍按 2h→2h→2h→12h→1天→2天→5天推进冷却。
- 单测 `test_d17_hero_reset_and_skill_stage_reset` 增 2057 用例（腓力四世 4★→3★、返还 19016×2、2057→0、计数/冷却不变）→ 仍 139 项 OK。

### 3. 实机（20:08–20:11；服务端重启含 2057 修正；客户端冷启动 pid 55330/55838）

- 种子：存档补记孙武(14) `base_star=4, cost_sacred={"19014":1}` + `items["2057"]=1`（测试夹具；真实消耗记录逻辑由单测覆盖）。
- 20:08:52 英雄页→孙武→↺ 英雄简介（图 384/r1520）：培养消耗 孙武信物×1 + **无损重置（可用）/ 重置英雄**。
- 20:09:10 点无损重置 → `1563 body=18020800`（type=0, resetCnt=2）→ `GetResetCdTime type=0 resetCnt=2 -> cdTime=6848` → `PopupBox_Hero_Reset` 无损模式（图 385/r1521）：标题“无损重置英雄”、正文“消耗无损英雄重置券进行无损重置，本次重置将 100% 返还技能点（普通重置返还 80%）。重置后不会触发冷却时间。”、按钮带 2057×1。
- 20:11:06 点「无损重置英雄」→ **1333 `body=1801080e`** → `ResetHero hero=14 star=5->4 refund={19014: 1} paid={'item': 2057} resetCnt=1 coolingSec=0 skillPoints=1230`；存档 2057 清空、19014=1、孙武 4★、等级 30、base/cost 清空、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599315}` 未变。
- 20:11:09 简介即时刷新“尚未消耗任何信物”、按钮消失（图 387/r1523）。
- 最终存档：`skill_points=1230`、`coins['2']≈297513`、`coins['15']=1000002044`、2056/2057 均无、`19018=2`、`19014=1`、曹操/孙武/腓力四世均 4★、`skill_cost_sacred={'200065':{'22065':1}}`（供 1346 后续）。

### 4. 剩余缺口

1346 技能重置实机入口/弹窗流程；1333 技能点 100%/80% 返还与装配技能卸载、兵种韬略/金印返还；1948/2936/1219/1905；冷却中免费倒计时完整表现；旧档无消耗历史时按钮不出现；`base_star` 自建规则。

## CE. Round 112（2026-12-28）D17 冷却单位修正（毫秒→秒）+ 冷却中无券 UI 实机 + 1346 入口再调查（139 项测试）

### 1. 发现与修正

- R111 后 `heroCoolingEnd` 存毫秒（1798466599315）；客户端打开重置弹窗时将 `resetInfo.heroCoolingEnd` 与 `serverUTCTs`（秒）相减 → 显示 **“20794770天 03:06:44后免费重置”**（图 389/r1543）。
- 修正：`hero_reset()`/`hero_skill_stage_reset()`/`reset_cd_time()` 统一 **秒级时间戳**（`cool_end=now_s+secs`、`cooling=heroCoolingEnd>now_s`、`reset_cd_time=max(0,end-now_s)`）；单测断言 `heroCoolingEnd > int(time.time())`；存档旧毫秒值 ÷1000 迁移。

### 2. 实机（20:14–20:17；20:16 重启含秒修正；客户端冷启动 pid 56528/57132）

- 种子：腓力四世(16) `base_star=3, cost_sacred={'19016':2}`，无 2056/2057（冷却中无券场景）。
- 20:14:54 英雄页→腓力四世→↺：简介“培养消耗 腓力四世信物×2”+ 无损重置(灰)/重置英雄(黄)（图 388/r1542）。
- 20:15:07 点重置英雄 → `1563 type=0,resetCnt=2 -> cdTime=6491` → 弹窗（图 389/r1543 修正前“20794770天 03:06:44后免费重置”；左「重置」券图标 0、右「免费重置」灰）。
- 20:17:01 秒修正后重登：`cdTime=6378` → 弹窗显示 **“01:46:14后免费重置”**；左「重置」券图标 **0** 禁用、右「免费重置」灰（冷却中）；顶栏 2056=0（图 390/r1550）。

### 3. 1346 入口再调查

- `PopupBox_HeroSkillLevelUp` RefreshUI 的 `m_BtnDetail` 位于 `SysUtil.IsGlobal()`/`GetHeroUnlockReplaceSkill` 分支；实机孙武技能页点击技能槽/描述面板/标题/“主”徽标/↻ 图标均未打开 `Menu_HeroSkillDetail`（无 UIName/无 C2S）；1346 仍仅单测、未实机。
- 最终存档：`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}`、`skill_cost_sacred={'200065':{'22065':1}}`、`skill_points=1230`、`coins['15']=1000002044`、2056/2057 空；曹操/孙武/腓力四世 4★（腓力四世为种子历史，未重置）。

### 4. 剩余缺口

1346 实机入口；1333 技能点 100%/80% 返还、装配技能卸载、兵种韬略/金印返还；1948/2936/1219/1905；冷却结束后的“免费重置”实机；旧档无历史时按钮不出现；`base_star` 自建规则。

## CF. Round 113（2026-12-28）D17 收尾：真实 246 写入消耗记录 + 1346 入口最终结论 + D13 进阶面板勘查（139 项测试）

### 1. 真实 246 进阶写入消耗记录（非种子，20:19:22）

- R110 重置后曹操 4★、背包返还 19018×2；英雄页点星级「+」(1832,270) → `Menu_HeroUpStarN` 进阶面板（图 391/r1563：一阶~五阶链、进阶需求 曹操信物 2/2、单个「进阶」按钮）。
- 点「进阶」→ **246 `body=10050812`**（field2=5 aimStar、field1=18 heroId）→ 服务端 `HeroStarUp hero=18 star=4->5 item=19018 cost=2 left=0` → `PopupBox_HeroStageUpSuccess_UGUI`“进阶成功”（图 392/r1564）。
- 存档：`19018` 2→0、曹操 5★、**`base_star=4, cost_sacred={'19018':2}` 由真实 UI 246 自动写入**（非种子）；关闭弹窗/面板后 ↺ 英雄简介显示 **培养消耗 曹操信物×2（满阶）**（图 393/r1565）、无损重置灰/重置英雄黄 → 246→cost_sacred→英雄简介链路真实可用。

### 2. 1346 技能重置入口最终结论

- `PopupBox_HeroSkillLevelUp` RefreshUI（0x3b52582bd00）：`SysUtil.IsGlobal()` 真 → `m_BtnDetail:SetVisible(false)`；假 → `m_BtnL=false` 且 `GetHeroUnlockReplaceSkill(heroId, selctIndex)` 后可替换技能分支才显示 `m_BtnDetail`。
- 本服 IsGlobal=false 且孙武/曹操技能不满足可替换条件 → 技能页 `m_BtnDetail` 实际不显示/不可点（实机点击技能槽/描述面板/标题/“主”徽标/↻ 均无响应），`Menu_HeroSkillDetail` 未打开 → **1346 无真实请求**，保持协议+单测；`skill_cost_sacred={'200065':{'22065':1}}` 留档。

### 3. D13 进阶面板勘查（20:19:04）

- 英雄页星级「+」→ `Menu_HeroUpStarN` 可开（图 391/r1563），但面板仅有一个「进阶」按钮（=246，已实机）；**未见“一键升星(490)”“升红(1031)”“合成(244)”按钮/入口** → D13 仍 ⚠️（490/1031/244 仅单测未实机）。

### 4. 存档与测试

- 存档：`19018` 空、曹操 5★（`base_star=4, cost_sacred={'19018':2}` 真实）、孙武/腓力四世 4★、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}`、`skill_cost_sacred={'200065':{'22065':1}}`、`skill_points=1230`、`coins['15']=1000002044`。
- 本轮无服务端逻辑/测试变更 → **139 项全绿**。证据 `analysis/d17_hero_reset_evidence.md` §9；图 391–393。

## CG. Round 114（2026-12-28）D17 免费重置路径实机（冷却结束）+ H3 里程碑入口调查（139 项测试）

### 1. 免费重置实机（20:27）

- 前置：存档把 `hero_reset_info.heroCoolingEnd` 设为过去（模拟冷却结束）；腓力四世(16) 4★、种子 `base_star=3, cost_sacred={'19016':2}`；无 2056/2057。服务端 20:27 重启、客户端冷启动 pid 58325。
- 英雄页（图 1570/r1570：曹操 5★、腓力四世 4★、孙武 4★、艳后）→ 选腓力四世 → ↺ 英雄简介（培养消耗 腓力四世信物×2、无损重置灰/重置英雄黄）。
- 点重置英雄 → **`1563 type=0 resetCnt=2 -> cdTime=0`**（冷却已结束）→ 弹窗“重置后冷却00秒”：右按钮先“6秒”倒计时（图 394/r1572），倒计时结束变 **「免费重置」高亮可用**（图 395/r1573）；左「重置」保持灰（2056=0）。
- 点「免费重置」→ **1333 `body=08101000`**（field1=16 heroId；field2/3/4 全 0 → 无支付）→ 服务端 `ResetHero hero=16 star=4->3 refund={19016: 2} paid={} resetCnt=2 coolingSec=7200 skillPoints=1230`。
- 存档：`19016` 0→2（返还）、腓力四世 4★→3★、等级 30 保留、`base_star`/`cost_sacred` 清空、`hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}`（now+7200）；图 396/r1574 为重置后界面。
- **D17 实机总览**：1333 四路径 = 2056 重置券(R110) / 2057 无损券(R111，不触发冷却) / **免费重置(R114，冷却结束)** / 帝国币自建兜底（逻辑+单测，实机未点）；1563 三态 = 0 / 6491→6378 / 0；552 清缓存、倒计时与禁用 UI 均实机；1346 仍单测（入口不可达）。

### 2. H3 里程碑入口调查（未完成，记录）

- 成长里程碑/天下大势 UI：`MilestoneMgr.OpenMenuView` 打开 `Menu_Event_TXDS`（另有 `PopupBox_Event_TXDS_Start`）；入口 `UI/Hud_Common/HudCommonRTBtn/HudCommonRTBtn_TXDS.lua`：`m_BtnTXDS → BtnTXDSOnClick → milestone:OpenMenuView(txdsBtnMilestoneId, ...)`；按钮显隐依赖 `GetNowSeasonState()==GSS_Open`、赛季结算时间、`milestoneOpenTimeConfData{balanceTime}` 与 `GetMilestoneNetInfoByMilestoneId(...).closeTime`（0x3b522f03800 L13-54）。
- 主城 HUD 实机（r1442/r1466/r1570）未见 TXDS/天下大势按钮；`HudCommonRTBtn_Milestone → Menu_EmpireMileStone` 属回归玩家系统（NFUE_ReturningPlayer），不是成长里程碑。
- 已下发：682 `MilestoneNtf`（milestoneId=14、16 条 timeline、state=1、44 条英雄初始等级）初始化 `playerBaseInfo.milestoneInfo`；`userAttr.milestoneInfo(62)` 18 challengeInfo + 16 allianceChallengeInfo（进度值 0=未完成）。→ H3 里程碑 UI/领奖/进度仍未打开未验；不伪造进度/领奖。

### 3. 存档与测试

- 存档：曹操 5★（真实 cost 记录）、孙武 4★、腓力四世 3★、艳后 3★；`19018` 空、`19016=2`、`19014` 空、2056/2057 空；`hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}`；`skill_cost_sacred={'200065':{'22065':1}}`；`skill_points=1230`、`coins['15']=1000002044`。
- 本轮无服务端逻辑/测试变更 → **139 项全绿**。证据 `analysis/d17_hero_reset_evidence.md` §10–§11；图 394–396。

## CH. Round 115（2026-12-28）E3 通用道具扩展：铜币道具（type=79）+ 领主发展方略点数道具（type=80）实机（141 项测试）

### 1. 配置依据（`analysis/decrypted_pbin/ItemConfData.pbin` + mem22）
- **type=79 IT_Resource_Copper（useType=2，背包可「使用」）**：6681/6682=1、7007=100、7008=1000、7009=10000、7213=50000、7215=100000 铜币（field7 每份数量）。客户端 `ItemNet.UseItem`（`0x3b51cdf4b00`）对 type=79 走 `IsItemRes` 分支，用本地配置 `GetItemRewardValue(id)*number` 显示“获得 铜币×N”。
- **type=80 IT_LordSkillPoint（useType=3，背包仍显示「使用」）**：2020 技术点数（field5=1）、2021 文化点数（field5=2）、2022 传承点数（field5=3），field7=1/份；背包详情“增加技术点数/文化点数，可用于发展方略”，使用数量滑块 19500/19500。
- 客户端 `LordDataCtrl`（`0x3b51cfb1900` L823-837）读取 `userAttr.lordInfo(18).lordSkillInfo(3)` 的 techSkillPoints(6)/cultureSkillPoints(7)/focusSkillPoints(8)；`proto_LordSkillInfo` 另有 techLevel(9)/cultureLevel(10)/skillTreeGroup(5)。
- 铜币镜像：`coins['2']` ↔ RT_Copper 资源 #7 `resources['7'].stock`（`settle_resources`/重载以 stock 回写 coins[2]）。

### 2. 服务端改动
- `player_data.py`：`COPPER_ITEM_REWARDS`（7 项）+ `LORD_SKILL_POINT_ITEMS`（2020/2021/2022）；`use_item` 分支扣道具并加铜币（+资源 #7 stock）/加领主点数；新增 `Player.lord_skill_points`；`_lord_skill_info(p)` 输出 6/7/8 并作为 `_lord_info(p)` 的 `lordSkillInfo(3)` 随 552 下发。
- `game_logic.py`：178 处理无需改动（成功 `[552,179]`，note=`use-item-copper-coin` / `use-item-lord-skill-point`）。
- 单测 +2（**141 项全绿**）：铜币道具（7008×2/7007×1/7213×2、552 money/itemInfo、超量/不支持拒绝、重载保持 103100）；领主点数（2020×19500→tech 19500、2021×2→culture 2、2022×5→focus 5、552 `lordInfo.lordSkillInfo` 字段校验、拒绝与重载保持）。

### 3. 实机（20:34–20:40；服务端 20:37 重启载入新代码；客户端冷启动 pid 59234）
- **铜币道具**：背包选 1000 铜币（图 397/r1582）→ 使用 → 178 `100208e036`（{1:7008,2:2}）→ `UseItem id=7008 number=2 -> ok (copper-coin)`；顶部铜币 29.7万→29.9万（图 398/r1583）；选 50000 铜币 → 使用 → 二次确认“确认使用道具 50000铜币” → 确定 → 178 `100108ad38` → 顶部 29.9万→34.9万（图 399/r1585，两件铜币道具均消失）；存档 `coins['2']=349513`、`resources['7'].stock≈349513.6`。
- **type=80 基线**（20:36:10，未实现）：选技术点数 → 使用 → 178 `10ac980108e40f`（{1:2020,2:19500}）→ `ITEM_USE_UNSUPPORTED` → 客户端错误弹窗“protoId: 178 errorCode: 1”（图 400/r1586）。
- **技术点数**（20:37:40）：点使用 → `UseItem id=2020 number=19500 -> ok (lord-skill-point)`；2020 从背包消失（图 402/r1589）；存档 `lord_skill_points={'techSkillPoints':19500}`；主城展开菜单→发展方略→`Menu_NationalStgyMain` 技术改良页顶栏 **1.95万**（图 403/r1592）。
- **文化点数**（20:39:18）：背包选文化点数（图 405/r1596）→ 使用 → 178 `10ac980108e50f` → `UseItem id=2021 number=19500 -> ok (lord-skill-point)`；存档 `cultureSkillPoints=19500`；文化发展页顶栏 **0→1.95万**、树节点点亮（图 404/r1593 → 图 406/r1599）。
- **发展方略交互探测**：点 1000 阈值节点(888,438) 与“1000”标签(776,519) 无 UIName/无 C2S → 改良选择/重置未通（新增 H11 ⚠️）。

### 4. 结论与存档
- E3：type=19（R97）、type=79（R115）、type=80（R115）实机；type=11 训练加速仅单测（C4 守卫）；建造/科技/治疗加速、礼包/自选箱未做。
- 存档：`items` 2020/2021/7008/7213 均为 0；`coins['2']=349513`；`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`。
- 测试 141 项全绿；证据 `analysis/e3_item_use_evidence.md` §7；图 397–406；README §86；清单 §CH。

## CI. Round 116（2026-12-28）H11 领主发展方略闭环：260 学习（同级互斥/跨层前置）+ 256 重置（200 帝国币）+ is_cleared 修复（143 项测试）

### 1. 配置与协议
- `LordSkillBaseConfigData.pbin`（59 行）：方略节点 40 行——技术改良 50101–51002、文化发展 60101–61002，10 层×2 选 1；门槛 1000/3000/6000/10000/15000/20000/25000/30000/40000/50000（点数累计不消耗）；效果 field2{15: attr id, 16: value, 8: 战斗力}。固化于 `server/lord_skill_data.py`。
- 260 `SetSkillGroup_C2S_Msg{1:skillId,2:isFull}` → 261 空 ack + 552；256 `ResetSkillGroup_C2S_Msg{1:type}` → 257 空 ack + 552。实机样本：260 `08c5d5031000`、`08a9d6031000`、`08c6d5031000`、`08b587031000`；256 `0802`。
- 552 合并陷阱：`skillTreeGroup` 为 repeated，空列表不清缓存 → `_lord_skill_info` 先发 `skillTreeGroup_is_cleared(4005)=true` 再写当前节点；修复前重置后旧 ✓ 残留（图 414/r1636）。

### 2. 服务端
- `server/lord_skill_data.py`：`LORD_SKILL_NODES`（40）、`LORD_SKILL_TIERS`、`LORD_SKILL_TREES`、`lord_skill_node()`、`lord_skill_tier_nodes()`。
- `server/player_data.py`：`Player.lord_skill_learned`；`learn_lord_skill`（SKILL_NOT_FOUND/ALREADY_LEARNED/POINTS_NOT_ENOUGH/TIER_ALREADY_CHOSEN/PRE_SKILL_NOT_LEARNED）；`reset_lord_skill_group`（SKILL_TREE_INVALID/NOTHING_TO_RESET/COIN_NOT_ENOUGH；扣 200 帝国币、清该树节点、点数不变）；`_lord_skill_info` 新增 4005/5/9/10。
- `server/game_logic.py`：`t==256`→`[552,257]`、`t==260`→`[552,261]`；失败回 257/261 `error_code=1`。
- 单测 +2 → **143 项全绿**。

### 3. 实机（20:41–20:51；客户端 pid 59234；服务端 20:46/20:49/20:50 重启）
- 60101 野外集训：260 `08c5d5031000` → learned；✓+同级 60102 变灰+「已发展该文化」（图 407–409/r1611、r1612、r1624）。
- 60201 战时急救（层 2）：260 `08a9d6031000` → learned(total=2)；双 ✓（图 411–412/r1628、r1630）。
- 重置：确认“是否消耗 200帝国币 重置文化？”（图 413/r1632）→ 256 `0802` → `ResetSkillGroup tree=2 -> reset (cost silver=200, silverLeft=1000001844, learnedLeft=0)`；修复后 ✓ 原地清除（图 415/r1637 重连、图 417/r1640 二重置）。
- 重置后改选 60102 空间管理：260 `08c6d5031000` → ✓（图 416/r1639）；二次重置 → 帝国币 1000001644。
- 技术树 50101 攻城掠地：260 `08b587031000` → ✓「已改良该技艺」（图 418/r1642）。

### 4. 残留
- 节点数值效果未接入公式（仅记录+下发）；`isFull` 未知；techLevel/cultureLevel 自建；focus 树无配置未做；技术树重置仅单测。
- 存档：`lord_skill_learned={'50101':1}`、`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`、`coins['15']=1000001644`；143 项测试全绿；证据 `analysis/h11_national_strategy_evidence.md`；图 407–418；README §87；清单 §CI。

## CJ. Round 117（2026-12-28）H11 节点数值效果接入：训练速度/屯兵上限/城市产量/战斗力 + buffer 下发，实机产量对账（144 项测试）

### 1. 效果解码（LordSkillBaseConfigData field2）
- 3000 训练速度（60101 野外集训 +0.10）；3012 屯兵上限=服务端 `BUFFER_ID_ARMY_TRAININGCAPACITY`（60102 空间管理 +1000 → 6000→7000）；
- 1089/1090/1091/1092 城市产量 食物/木材/石头/黄金 +8000/小时（50201 农耕 / 50202 伐木斧 / 50501 采石术 / 50502 淘金术）；
- power 每节点 +1000（`powerInfo.totalPower`）；其余 attr（20600/20630 资源点攻防、20800/20830 蛮族攻防、3100 治疗、1324/1325 理财、1321/1322/1326/1327 采集捕鱼、1072 全产量%、1257/19000/4009 等）暂未接入对应系统。

### 2. 服务端
- `player_data.py`：`lord_skill_learned_nodes/lord_skill_attr_sum/lord_skill_power_bonus/lord_skill_production_rate_bonus`；
- `start_soldier_training`：单兵时长 `round(cost_sec*1000/(1+attr3000))`（精锐剑士 5000→4545ms）；屯兵上限检查 `ARMY_TRAININGCAPACITY + attr3012`（6000→7000）；
- `settle_resources` / `build_resource_attr`：rate + 每小时加成/20（食物/石头 360→760）；`build_resource_attr` 增 `resources_is_cleared(4003)=true`；
- `_power_info`：`totalPower = p.power + lord_skill_power_bonus`；
- `_client_buffer_cache`：已发展节点 `(attr,value)` 叠加进 buffer（3012=7000、3000=0.10、1089=8000.0 等）。
- 单测 +1 → **144 项全绿**：`test_lord_skill_effects_training_production_power_and_buffers`。

### 3. 实机（20:56–21:00；客户端 pid 59234；服务端 20:56/20:58 重启）
- 20:56:34 技术改良第 2 层 50201 农耕（图 419/r1651：每小时食物产量 +8000、战斗力 +1000）→ 260 `089988031000` → `SetSkillGroup skill=50201 isFull=False -> learned (total=2)`；存档 `{'50101':1,'50201':1}`（图 420/r1652）。
- **产量对账（存档 tick）**：两次读取存档（`last_settle_ms` 差 60096ms）：食物 +253.8（≈15200/时）、木材/石料/黄金各 +120.1（≈7200/时）→ 50201 +8000/小时 真实生效。
- **HUD 边界**：主城顶栏各资源仍 “+7200”（图 421/r1655）——客户端本地计算，不读服务端 efficiencyPerSec，也不随 buffer 1089/4003 变化；服务端已按 760 下发且结算 +15200/h。
- 未实机：60101 训练速度 / 60102 屯兵上限（未定位兵营面板点击，仅单测+服务端验证）；战斗力 +1000 UI 展示位未定位。

### 4. 存档与文档
- `lord_skill_learned={'50101':1,'50201':1}`、`lord_skill_points` 各 19500、`coins['15']=1000001644`；144 项测试全绿；证据 `analysis/h11_national_strategy_evidence.md` §8；图 419–421；README §88；清单 §CJ。

## CK. Round 118（2026-12-28）H11 训练面板实机对照：60102 屯兵上限 → buffer 1253 修复 + 155 入队 1000；HUD 产量根因定位（144 项测试）

### 1. 训练面板入口（冷启动稳定路径）
- 冷启动 → 主城点 **剑士营 (1000,625)** → 建筑面板（升级/训练/改造/移动，图 422/r1660）→ 点「训练」(1307,554) → `Menu_SoldierTraining`（图 423/r1661）。
- 从发展方略等界面返回后镜头偏移且单击不响应多；坐标仅在冷启动默认镜头下稳定。

### 2. 60102 空间管理实机失效→修复
- 基线：已有 3600 精锐剑士 + 800×3 = 6000 满编，面板显示“士兵总数已达当前屯兵上限：6000”+「提升屯兵上限」（图 423/r1661、图 425/r1674）。
- 20:41–21:04 学 60102（260 `08c6d5031000` → learned total=3，图 424/r1663）后，仅发 3012=7000（含 `4001` 清缓存）时冷启动仍 6000（图 425/r1674）。
- 根因：面板文案绑定 **累积士兵上限 buffer 1253**（`BUFFER_ID_ACCUMULATESOLDIERS_LIMIT`，基础 6000），不是 3012。
- 修复：`_client_buffer_cache` 中 attr3012 加成同额加到 1253（1253=7000、3012=7000），并加 `buffer_is_cleared(4001)=true`；单测补 1253 断言。
- 修复后（21:12 冷启动 pid 64741）：面板解锁——数量 1000、消耗 10万食物、「01:23:20 训练」（图 426/r1675）→ `155 10e80718072000280008abce9430` → `SoldierTraining queued queue=5 building=7 soldier=101001003 number=1000 cost={2: 100000} single_ms=5000`（食物 1528814→1428814；主城「训练中 01:23:02」图 427/r1677）。

### 3. HUD 产量文案根因（mem22）
- `UI/Pan_TopNCommonL.lua` `0x3b5207b5480`：从 `sceneUserAttr.resourceAttr.resources` 汇总 `efficiencyPerSec`（+shadowArmyPerSec）。
- `Module/PlayerBaseInfo/PlayerResCtrl.lua` `0x3b51cd82780`：城内输出=`commonEfficiency + efficiencyPerSec×GetPeasantWorkCnt(resType) + buildingEfficiency + raidResourceLandEfficiency`；铜币走 `GetCopperEfficiencyPerSec_City`；城外 `0x3b51cd82800`。
- 服务端已发食物 efficiencyPerSec=760 且结算 15200/时，但 HUD 仍 +7200 → 客户端取数/缓存待续。

### 4. 未实机 / 存档
- 60101 训练速度（4545ms）未实机 A/B：与 60102 同级互斥+兵力满 6000（只有 60102 解锁训练），仍单测；战力 +1000 展示位未定位。
- 存档：`lord_skill_learned={'50101':1,'50201':1,'60102':1}`、`lord_skill_points` 各 19500、`coins['15']=1000001644`、`soldier_train_queue=[{queue_type:5, soldier_id:101001003, soldier_num:1000, single_ms:5000, ...}]`、食物 ≈142.9 万；证据 `analysis/h11_national_strategy_evidence.md` §9；图 422–427；README §89；清单 §CK；144 项测试全绿。

## CL. Round 119（2026-12-28）H11 60301 英雄理财实机（铜币 421/时对账）+ D10 心愿勘查（历史：当时误判配置缺失；R142 更正为配置存在/本服未接入）（145 项测试）

### 1. H11 60301 英雄理财
- 服务端：`LORD_SKILL_FINANCE_HERO_ATTR = 1324`；`lord_skill_copper_hour_bonus(p) = attr1324 之和 × len(p.heroes)`（30×英雄数）；`lord_skill_production_rate_bonus(p, rid)` 扩展到铜币资源 #7（每小时加成/20），`settle_resources`/`build_resource_attr` 统一调用；60302 内政理财（attr 1325，内政官数量）暂不加成（内政官体系未实现）。
- 单测 +1 → **145 项全绿**：`test_lord_skill_finance_60301_copper_production`（无理财 1/时；学 60301 后 1+30×英雄数；resourceAttr 铜币 efficiencyPerSec 0.05+30×英雄数/20；settle 1h 铜币 +（1+30×英雄数）；60302 不加成）。
- 实机（21:16；客户端 pid 64741；服务端 21:15 重启）：文化发展树学 **60201 战时急救**（图 428/r1682）→ `260 08a9d6031000` → learned(total=4)；学 **60301 英雄理财**（图 429/r1684：每个英雄增加铜币产量 +30、战斗力 +1000）→ `260 088dd7031000` → learned(total=5)；存档 `lord_skill_learned={'50101':1,'50201':1,'60102':1,'60201':1,'60301':1}`（图 430/r1685）。
- **存档 tick 对账**（21:17，`last_settle_ms` 推进 54360ms）：铜币资源 #7 349515.517→349521.874，**+6.357 → ≈421/小时** = 1 + 30×14（存档 `heroes` 14 名：14,18,16,4,2,1,3,27,6,7,9,15,52,5）精确吻合。

### 2. D10 心愿勘查（历史：当时误判配置缺失，R142 更正为配置存在/本服未接入；R144 已接入，见 §CS Round 144） **（R142 更正：官方配置存在——story-1004 有 `WishRecruitControlConfig_replace` 26 行与 26 个心愿池行 319..549；见 §CS Round 142）**
- 协议：2199 `ChooseRecruitWish_C2S` / 2200 S2C、2205 `GetWishRecruitActiveReward_C2S` / 2206 S2C。
- 客户端：`HeroLotteryNet 0x3b51cdff200` `Req_ChooseRecruitWish_A2S(poolId, slots)`、`0x3b51cdff280` `Req_GetWishRecruitActiveReward_A2S(poolId, rewardIndex)`；`Menu_HeroLotteryMain_UGUI 0x3b51ce7e580` `OnClickWishBtn2` 检查 `showCfg`→`wishControl/wishDataMissing`→`GetWishCfgByPoolId`，缺失即 LogWarning 不跳转；`0x3b51ce7f880` 展示 wishInfo/slots。
- 配置：全 pbin + puffer/hot_lua/dev_cfg/device_pbin 搜索 wishControl/wishPoolId/WishRecruit/wishCfg 仅协议 tba 命中 → 无心愿配置表 → 心愿 UI 不可开；不实现不伪造；D10 心愿仍 ❌，奖池推荐待后续勘查。 **（R142 更正：该搜索未覆盖 story-1004 `_replace` 表；`s1004_WishRecruitControlConfig_replace.pbin` 26 行 + `s1004_HeroRecruitGeneralPool_replace` 中 26 个心愿池行 319..549 均存在；当时本服未实现这些池 → 当时心愿 ❌；R144 已接入，见 §CS Round 144）**

### 3. 存档与文档
- 存档：`lord_skill_learned={'50101':1,'50201':1,'60102':1,'60201':1,'60301':1}`、`lord_skill_points` 各 19500、`coins['15']=1000001644`、铜币 ≈349522（421/时增长中）、训练队列 1000 精锐剑士进行中；145 项测试全绿；证据 `analysis/h11_national_strategy_evidence.md` §10；图 428–430；README §90；清单 §CL。

## CM. Round 120（2026-12-28）C4 训练加速再调查：config 原值 48/240（非缺失）、守卫与取数代码重读、MiscConf 热更实验已回滚（145 项测试，净变更 0）

### 1. 实机复现（21:24–21:25；客户端冷启动 pid 1851；训练队列 1000 精锐剑士进行中）
- 剑士营建筑面板（点 955,483 命中上沿）：出现「加速」项（升级/加速/训练/改造/移动，图 431/r1692）；点建筑面板「加速」仅关面板、无 UIName/无 C2S。
- 剑士营→「训练」(1304,625) → `Menu_SoldierTraining` 进行中：已有 3760、训练中 840、剩余 01:10:00，底部黄色「加速」(1495,991)（图 432/r1695）→ 点击后 1 秒内红字“今日可用加速不足，无法加速”（图 433/r1696），无 454/无 `PopupBox_SpeedupSoldier`。

### 2. 代码重读（mem22）
- `SystemConfigDataCenter.lua`：`0x3b51cd8de00` L297-300 `miscConfList[1].soldierMiscConf.maxAllowedSpeedHourPerDay`（nil→0）；`0x3b51cd8de80` L303-306 `cityQueueInfo.usedTrainSoldierSpeedTimeDayLimit`；`0x3b51cd8df80` L313-316 `miscConfList[1].innerCity.techMaxAllowedSpeedHourPerDay`。
- `PopupBoxUIUtil.ShowSpeedUpPopupBox`（`0x3b51a9fe800` L280-381）训练分支：maxHour=GetSoldierMaxAllowedSpeedHourPerTime()；usedHour=ceil((cityQueueInfo.usedTrainSoldierSpeedTimeToday or 0)/1000)；remain=max(maxHour-usedHour,0)；remain==0→Text_SpeedUpRunOutToday；否则 floor(GetItemSpeedUp(IST_Speedup_Train))==0→ShowView(37)；否则 ShowStackUI(PopupBox_SpeedupSoldier)。科技分支：maxHour=GetTechMaxAllowedSpeedHourPerDay()*3600；usedHour=ceil(usedTechSpeedTimeTodayMs/1000)。
- `proto_CityQueueInfo`：无 `usedTrainSoldierSpeedTimeToday`（只有 usedTechSpeedTimeTodayMs 11 / usedBuilding...Ms 12,13 / usedTrainSoldierSpeedTimeDayLimit 21 等）；服务端未发 11/12/13/21 → usedHour=0。

### 3. 更正：配置原本有值 48/240
- `analysis/ResMisc.pb` 解析：MiscConf.soldierMiscConf=6 → SoldierMiscConf.maxAllowedSpeedHourPerDay=8(float)；MiscConf.innerCity=2 → MiscInnerCityConf.techMaxAllowedSpeedHourPerDay=4(float)（另有 buildingMaxAllowedSpeedPoolPerDay=22、buildingMaxAllowedSpeedSliverPerDay=23 int32）。
- analysis 副本与设备原始 MiscConf.pbin（5893B，mtime 2026-12-26 23:24）均：48.0 / 240.0 → R100 “maxHour=0/缺失”推断不成立；实机仍弹 remain==0 → 客户端 maxHour 实际解析为 0 的原因待查。

### 4. 热更实验与回滚
- 构造 `MiscConf_replace.pbin`（field6+field8=5.0、field2+field4=5.0）→ 1379 热更落盘成功（overlay 5896B；`update finish, file length>>>3`）→ 冷启动后仍被拦；发现原值 48/240 后确认方向错误 → 回滚：删除 `server/hotfix/MiscConf_replace.pbin` 与 `analysis/build_misc_hotfix.py`、恢复 `HOTFIX_FILES`（2 项）与 `test_login_emits_rootattr_then_login` 断言（2 项）、删除设备 overlay、服务端重启。145 项测试全绿，本轮净代码变更 0。

### 5. 结论与下一步
- C4 仍 ❌；下一步查 `mgr.cfg:GetMiscConf()` 生成/命名与 `miscConfList[1].soldierMiscConf` 可达性（或实机取 miscConfList 实值），再决定修配置/协议路径。

## CN. Round 121（2026-12-28）H11 50401 野性呼唤接入打野有效战力 + HUD 产量“客户端本地计算”定论（146 项测试）

### 1. 服务端接线（hero_hunt.py）
- 新增 `LORD_SKILL_BRUTE_ATTACK_ATTR=20800`、`effective_attack_power(player, hero_ids, soldiers)` = `team_power × (1 + attr20800 之和)`（50401“攻打大地图蛮族时士兵攻击增加 +20%”；自建规则：本服大地图怪物战斗均视为攻打蛮族）。
- 三处改用有效战力：`resolve_hunt`（outcome.team_power/won）、`build_forecast_march_response`（1327 预估 power/overbear/isStrongOverbear）、行军登记 `teamPower`。50402 蛇行走位（attr 20830，被蛮族攻击防御）不接线（怪物不主动进攻）。
- 单测 +1 → **146 项全绿**：`test_lord_skill_50401_brute_attack_boosts_hunt_power`。

### 2. 实机学习（21:34–21:35；客户端 pid 2908）
- 技术改良：50301 安抚（层 3，`260 100008fd8803` → total=6）→ 50401 野性呼唤（层 4，图 434/r1704：攻打野外蛮族时攻击 +20%、战斗力 +1000；`260 100008e18903` → total=7）；存档 learned 7 节点（tech 50101/50201/50301/50401 + culture 60102/60201/60301）。

### 3. 实机打野对照（未完成，如实）
- 21:35:45 进世界（OutsideScene）→ 21:36:32 `PopupBox_Search`（图 435/r1709：当前最高可挑战 30级）→ 21:36:47 `1042` 搜索 → 镜头聚焦 3 级怪（图 436/r1712）；点怪物徽标 (955,562)/本体 (958,505) 均未发 `990 GetWorldEntityDetail`（无 CS/UIName/Lua 报错）→ 无 1326/1327 预估、无 1182 结算对照 → 50401 打野加成**仅单测+服务端验证**。下一步查世界实体点击命中/客户端为何未发 990。

### 4. HUD 产量定论（受控实验）
- 停服改存档 `resources['2'].rate` 360→400（+50201 400 → 服务端 `efficiencyPerSec=800`、结算 16000/时），冷启动后主城 HUD 食物仍 **+7200**（图 437/r1700）→ “+N/h” 纯客户端本地计算，不读服务端 efficiencyPerSec（也不受 buffer 1089/4003 影响）；服务端生效部分为 efficiencyPerSec 字段与 settle 结算（15200/时 R117 对账）。已恢复 rate=360（服务端重启确认）。

### 5. 存档与文档
- 存档：learned 7 节点、`lord_skill_points` 各 19500、`coins['15']=1000001644`、`resources['2'].rate=360`、训练队列 1000 精锐剑士进行中；146 项测试全绿；证据 `analysis/h11_national_strategy_evidence.md` §11；图 434–437；README §92；清单 §CN。



## CO. Round 122（2026-12-28）H11 60401 背水一战等攻击加成接入 + 实机打野链路打通（1327/1182 A/B 28055→30393）+ 50501 采石术产量

- **服务端（hero_hunt.py）**：`LORD_SKILL_HUNT_ATTACK_ATTRS=(20800,21200,20200,20000)`；`effective_attack_power` = `team_power × (1 + 可适用攻击加成之和)`（50401 野性呼唤 +20%、60401 背水一战 +10%（本服无免战系统→恒生效）、60601 独立作战 +10%（本服打野为单人出征）、61001 力量训练 +10%）；防御类（50402/60402/60901/60902/50102）、组队（60602）、资源点（50101）、描述空（50801/50802）不接线。单测 +1 → **147 项全绿**（`test_lord_skill_more_attack_nodes_boost_hunt_power`）。
- **实机学习（22:34–22:37；冷启动客户端 pid 7238）**：技术改良树左拖露出 tier5+；tier7 灌溉术 50701 被服务端拒 `POINTS_NOT_ENOUGH`（260 `088d8c031000`，图 438/r1729：客户端 `protoId: 260 errorCode: 1`）→ 学 **50501 采石术**（tier5，260 `08c58a031000`，total=8，图 439/r1733）→ 文化发展页学 **60401 背水一战**（culture tier4，260 `08f1d7031000`，total=9，图 440/r1737）；点数各 19500 不变；存档 9 节点。
- **50501 产量对账**：`build_resource_attr` 石头 eff 360→760（15200/时）；`settle_resources` 60s：食物/石头 +253.3、木/金 +120.0；铜币 eff 21.05（421/时）。
- **实机打野链路打通（关键：冷启动后从主城正常进世界；此前重连/非冷启动状态点怪与搜索选中均无反应）**：主城 (62,950) → 世界（等 `PopupBox_Video` 自动结束约 22s）→ 放大镜 (222,875) → 搜索 (663,652) → `1042→1043` → 自动弹出「稀有蛮族 0/5＋攻击 15」（图 441/r1744、447/r1753）→ 攻击 (1343,281) → `1326→1327`、`Menu_MarchFloat`（图 442/r1745、448/r1757：1 孙武队、克制、优势明显、行军 00:00:12、体力 15、1,749/24,000）→ 出征 (1636,980) → `PopupBox_MarchConfirm` 风险提示（图 443/r1746）→ 确定出征 (719,808) → 「强行出征」3s 倒计时（图 444/r1747，点 719,800）→ 舰船装配提醒（图 445/r1748、449/r1758）→ 坚持出征 (719,787) → `1182` → `1183`+行军中 → 12s 后 tick 结算。
- **A/B 实机对照（同存档、同队 [14,18,16]、1,749 兵、base team_power=23379）**：
  - 22:38:38（R121 代码，仅 50401）：`1326→1327` field2=**28055.0**；22:40:05 `HeroMarch START(1182) march=9700773927533 ... power=28055`；22:40:18 `tick: march ... arrived won=True exp=600 items={2020:500,2021:500,7003:30} first=False copper=3000`；图 446/r1750 怪消失、铜币 34.9万→35.3万。
  - 22:45:35（R122 代码，已学 50401+60401）：`1326→1327` field2=**30393.0**；22:46:18 `HeroMarch START(1182) march=9700773952405 ... power=30393`；22:46:30 `arrived ... won=True`；图 450/r1760 怪消失、铜币 35.6万。
  - 1327 hex：R121 `15002edb46`=28055.0；R122 `150072ed46`=30393.0。
- **存档**：`items 2020/2021/7003=1000/1000/60`；`coins['2']=356143`、`coins['15']=1000001644`；英雄 14/18/16 均 Lv30（exp 0，两战各 +600）；`hunt_state.json` kills `{211:3}`、dead `["9100000001"]`、marches `[]`；`lord_skill_learned` 9 节点。
- **发现/待查**：界面门槛标签 tier5/6=13000/16000、tier7/8/9=19000/22000/25000，与配置 field16（15000/20000/25000/30000/40000）不一致（图 451/r1732）；服务端仍按 field16 校验。另：搜索后自动弹面板有偶发失败（22:43:49 一次未弹），重新冷启动可复现。
- **证据**：`analysis/h11_national_strategy_evidence.md` §12；`analysis/r122_hunt_power_ab_server_log.txt`（16 行）；图 438–451；README §93；update-record §118。



## CP. Round 123（2026-12-28）G8 打野体力（lordEnergyInfo）消耗/恢复/不足拦截 实机闭环

- **客户端模型/配置（mem22 反汇编 + 配置解析）**：`LordDataCtrl.GetEnergyNowFloat`（0x3b51cf4fa00 L351-372）= `energy + (serverUTCTsInMs-lastEnergyIncTime)/1000/GetEnergyOnePointCostSecond()` 封顶 `GetEnergyMax()`（`GetLvUpdateConfig(level).maxEnergy`，0x3b51cf4fb00 L378-386）；`LordLvUpdateConfigData` 列 4 `maxEnergy`=100（全等级；当前 lord_level=20）；`GetEnergyOnePointCostSecond`/`GetLvUpdateConfig` 定义脚本不在 mem6–mem22 → 恢复 360s/点自建；消耗：面板 Lv15 普通蛮族 8（R51 图151）、Lv30 稀有蛮族 15（图 441/r1744）→ `ceil(level/2)` 自建（`PlayerMarchConf.consumeEnergyNumber=5` 未采信，记录）。
- **服务端**：`player_data.Player` 新增 `lord_energy=100`/`lord_energy_inc_ms=0`；`LORD_ENERGY_MAX=100`、`LORD_ENERGY_RECOVER_SEC=360`；`lord_energy_now(p, now_ms)`（按锚点恢复、封顶、满体清锚点）、`spend_lord_energy`、`add_lord_energy`；`_lord_info` 下发 `energy` 与 `lastEnergyIncTime`；`hero_hunt.monster_energy_cost`；`game_logic` 1182/982 先扣（不足 1183 ret=1 / 983 error_code=1，不发兵；行军未成立退款，日志 `HeroHunt ENERGY spend/refund/INSUFFICIENT_ENERGY`）。
- **单测 +1 → 148 项全绿**：`test_lord_energy_spend_recover_and_march_deduction`（初始 100/锚点 0；cost 12→8、211→15、fallback→8；扣 15→85+锚点 t0；_lord_info energy=85/inc=t0；+359999ms 仍 85、+360000ms→86、+3 周期→88；不足拒绝；封顶 100 锚点 0；返还封顶；1182 实扣 100→85 + 552 带 energy=85/inc>0；energy=5 再 1182 → 仅 1183 ret=1、无新行军、体力不变）。
- **实机（23:11–23:15；客户端冷启动 pid 12427；服务端 23:10 重启载入 R123）**：23:11:56 `1042→1043 (775B)` 4 怪全活（9100000001 22:46:30 被杀；23:11:56 仅观察到已复活，刷新 300s 为自建规则；边界实机见 R125 §CR）；23:12:02 `1326→1327 (80B)` field2=**30393.0**；`Menu_MarchFloat`（图 452/r1761：行军 00:00:12、消耗体力 15、1,749/24,000）→ 确定出征 → 强行出征 → 舰船提醒 → 坚持出征 → 23:12:40.766 `1182 body=32` → **`HeroHunt ENERGY spend=15 left=85 target=9100000001 conf=211`** → `HeroMarch START(1182) march=9700773877667 power=30393`；存档 `lord_energy=85`、`lord_energy_inc_ms=1798470760766`；23:12:53.358 `arrived won=True exp=600 items={2020:500,2021:500,7003:30} first=False copper=3000`（图 455/r1765）；存档 items 2020/2021/7003=1500/1500/90、coins['2']=359328、coins['15']=1000001644、heroes 14/18/16 Lv30、learned 9 节点、kills {211:4}、dead ["9100000001"]、marches []。
- **体力不足实机**：停服改存档 `lord_energy=5`、`inc=0` → 重启 → 冷启动 → 23:14:58 `1042→1043 (592B)`（3 怪，9100000001 冷却中）→ 自动面板「稀有蛮族 0/5」**「攻击 15」置灰**（图 453/r1767）→ 点攻击**未发 1326、未弹 Menu_MarchFloat**（面板关闭，图 454/r1768）→ 客户端按服务端 `lordEnergyInfo.energy=5` 自行拦截（反证 552 体力字段生效）。
- **恢复**：实机未等满 6 分钟；数据层以 `inc=1798470760766` 核对 `+359999ms→85`、`+360000ms→86`、`+720000ms→87`，与单测一致。
- **收尾**：恢复存档 `lord_energy=85`、`lord_energy_inc_ms=1798470760766` 并重启服务端；kills `{211:4}`、dead `["9100000001"]`、marches `[]`。
- **附：C4 再查（无净变更，仍 ❌）**：解析 `ResMisc.pb` 得 `MiscConf{2:innerCity,5:outsideConf,6:soldierMiscConf}`；`MiscConf_tmerge.pbin`={1:1, 5:{48:700}} 仅 patch outsideConf.48=700（不清 soldierMiscConf）；`ShowSpeedUpPopupBox` 训练分支确认 `remain=max(maxHour-usedHour,0)`、`remain==0` 才提示；`GetSoldierMaxAllowedSpeedHourPerTime`（0x3b51cd8de00）在 `miscConfList[1].soldierMiscConf.maxAllowedSpeedHourPerDay` 缺失时兜底返回 0（不报 Lua 错）；`GetMiscConf`=CfgFunc `GetOrLoadCfg(CfgId.MiscConf)`；发展方略/体力等 UI 脚本（Module 下）不在 mem6–mem22，无法继续反汇编；`maxHour=0` 的真实原因仍未定位。
- **证据**：`analysis/g8_stamina_evidence.md`；`analysis/r123_stamina_server_log.txt`（10 行）；图 452–455；README §94；update-record §119。



## CQ. Round 124（2026-12-28）H11 门槛缺陷收口：story-1004 合并表来源 + 服务端修正 + 19500 点实机（tier5/6/7 学习、tier8「还差 2500 点数」）+ 60601 实机战力 32731

- **根因（监督项 ①）**：客户端运行 story 1004，配置加载器（`Mgr/CfgMgr.lua` `merge cfg:`/`tmerge cfg:`）合并 `pbin_story/data_story_1004/LordSkillBaseConfigData_merge.pbin`（20424B，59 行）：覆盖两棵树 tier5–10 共 24 个节点的 `field16 = unlockPoints` → **13000/16000/19000/22000/25000/28000**（tier1–4 仍 1000/3000/6000/10000）。与实机树上标签逐项一致（3× 放大核对：6000/10000/13000/16000、19000/22000/25000/28000，图 456–457/r1781、r1778、466/r1771）。基础表 `pbin/LordSkillBaseConfigData.pbin` 的 field16=15000/20000/25000/30000/40000/50000 为**未合并旧值**（R116–R123 服务端误用）→ 19500 点时 tier6/tier7 被服务端误拒（R122 的 50701 POINTS_NOT_ENOUGH 即此缺陷）。合并表仅改 field16/文案，节点效果 field2（attr/value/power）未变（base vs merge 逐行 diff）。
- **修正**：`server/lord_skill_data.py`：40 节点 `threshold` → 合并值；`LORD_SKILL_TIERS` → `(1000,3000,6000,10000,13000,16000,19000,22000,25000,28000)`；docstring 记录数据源与旧值说明；`learn_lord_skill` 校验与 `_lord_skill_tree_level`（techLevel/cultureLevel）自动同步。**单测 149 全绿**：更新 `test_lord_skill_260_learn_tree_exclusivity_and_lord_skill_info`（19500 点 cultureLevel 5→**7**）；新增 `test_lord_skill_thresholds_story_merge_tiers_and_boundaries`（40 节点门槛/层表=合并值；树层边界 999…28000；19500 点两树 tier1–7 可学、tier8 拒；260 帧实学 60601/50701 成功、50801 POINTS_NOT_ENOUGH）。
- **19500 点实机（23:19–23:27；冷启动客户端 pid 14009；服务端 23:19 重启载入 R124）**：
  - 学 **60501 深水捕捞**（culture tier5=13000）：`260 08d5d8031000` → `SetSkillGroup skill=60501 learned (total=10)`（23:21:53；图 458/r1772）。
  - 学 **60601 独立作战**（culture tier6=16000）：`260 08b9d9031000` → learned (total=11)（23:22:49；图 459/r1776：单人出战时攻击 +10%、战力 +1000）。
  - 学 **50601 采集术**（tech tier6=16000）：`260 08a98b031000` → learned (total=12)（23:23:30；图 460/r1779：资源点采集速度 +100%）。
  - 学 **50701 灌溉术**（tech tier7=19000）：`260 088d8c031000` → **learned (total=13)**（23:24:09；图 461/r1782：19000 高亮；**R122 同 19500 点被误拒 POINTS_NOT_ENOUGH**，修正后被接受 = 监督要求的 UI 标签/客户端/服务端一致性实机证据）。
  - **tier8 边界**：点 50801 独行精兵（tier8=22000）→ 弹窗底部 **「还差 2500 点数可以改良该技艺」** + 按钮「前往获取」（图 462/r1784；22000−19500=2500）→ `PopupBox_ItemGetWay`「发展方略技术点数获取」（图 463/r1785）；**未发 260**（客户端按合并门槛自行拦截；服务端对 50801 的 POINTS_NOT_ENOUGH 拒绝由单测覆盖）。
  - 存档：learned 13 节点（tech 50101/50201/50301/50401/50501/50601/50701 + culture 60102/60201/60301/60401/60501/60601）；点数 19500/19500 不变。
- **60601 实机战力（1327/1182）**：攻击节点 50401+60401+60601 = ×1.4；base 23379 → 32731。23:25:47 `1326→1327 (81B)` hex `…1500b6ff46…` → field2=**32731.0**（图 464/r1788：`Menu_MarchFloat` 行军 00:00:12、体力 15）→ 确认链 → 23:26:30.029 `HeroMarch START(1182) march=9700773870309 power=32731` → 23:26:42.437 `arrived won=True exp=600 items={2020:500,2021:500,7003:30} copper=3000`（图 465/r1792）；存档 items 2000/2000/120、coins['2']=362425、coins['15']=1000001644、kills {211:5}、dead ["9100000001"]、marches []。
- **体力恢复实机旁证**：23:26:30 `HeroHunt ENERGY spend=15 left=72` → 消耗前体力 87（23:12:40 时 85，+2 点/13m50s，锚点推进到 1798471480766）→ 360s/点恢复实机对账成立（补 R123 仅有数据层/单测的缺口）。
- **H11 行标注（监督项 ②）**：新增「**60401/60601/61001 生效规则为自建规则、官方对照 ⚠️**」（60401 无免战→恒生效；60601 单人出征→恒生效；61001 通用士兵攻击）；60601 现已实机，61001 需 28000 点不可学（仅单测）；60101 训练速度仅单测维持如实标注。
- **未完成（如实）**：防御/组队/资源点/采集/城墙/寻访/领地节点仍未接（监督项 ③）；「战力 +1000」展示位未定位；`_merge`/`_replace`/`_tmerge` 对其它配置表（CityBuildingLevelUp/HeroLv/MonsterUnit/MilestoneItem 等）的影响未逐一对齐（已记录清单，后续大项时处理）。
- **下一批（按监督要求转向整服大缺口）**：D13 490/1031/244、H3 成长里程碑入口与条件链、E3 礼包/自选箱及建造/科技/治疗加速、G5 真实战报/多队、D12 技能升级入口、C4。
- **证据**：`analysis/r124_lordskill_threshold_evidence.md`；`analysis/r124_threshold_server_log.txt`（16 行）；图 456–466；README §95；update-record §120。



## CR. Round 125（2026-12-28）G8 刷新边界实机（4:57.5 仍无 / 5:13.3 已恢复）+ 口径更正：300s 为自建规则，23:11:56 仅证“已复活”

- **口径更正（监督意见）**：此前证据/清单/README 写“9100000001 在 22:46:30 被杀，22:51:30 重生 → 5 分钟刷新策略实机旁证”不成立——实际观测点为 23:11:56 的 1043（4 怪全活），距击杀约 25 分钟，只能证明“在该时刻前已重生”；且 `respawn_at_ms = 击杀 + 300000` 是**自建规则**（`DEFAULT_RESPAWN_SEC=300`，可被 `CFDG_HUNT_RESPAWN_SEC` 覆盖）。已统一改为：“respawn_at_ms=击杀+300s（自建）；23:11:56 观察到已复活；未做 5 分钟边界实机观测（本轮补边界）”，并在 g8 证据 §6.1、G8 行、README §94/§96、update-record §119/§121 同步。
- **边界实机（满足验收标准）**：23:34:48.322 提交 `1182`（`HeroHunt ENERGY spend=15 left=58`、`HeroMarch START power=32731`）→ **23:35:01.308 击杀**（`tick: march 9700773953231 arrived target=9100000001 won=True`；`killed_at_ms=1798472101300`、`respawn_at_ms=1798472401300`，delta=**300000**）。
  - **kill+4:57.5**（23:39:58.791，`now_ms < respawn_at_ms`）：`1042 → 1043 (593 bytes)` = **3 怪（仍无 9100000001）**；数据层同刻解码 primary=**9100000003**、ids `[9100000000, 9100000002, 9100000003]`；客户端镜头 (1306,1340)、面板「稀有蛮族 0/5＋攻击 15」（图 467/r1799）。
  - **kill+5:13.3**（23:40:14.630，`now_ms ≥ respawn_at_ms`）：`1042 → 1043 (776 bytes)` = **4 怪（已恢复）**；数据层 primary=**9100000001**、ids `[9100000000, 9100000002, 9100000001, 9100000003]`；客户端镜头回 (1304,1337)、复活怪可见 + 面板恢复（图 468/r1800）。
  - 逐秒边界 4:59.999 / 5:00.000 未做实时客户端观测 → 单测覆盖（`respawn_at_ms-1` 仍 3 怪 / `respawn_at_ms` 恢复 4 怪）；边界落在 (4:57.5, 5:13.3) 与 300s 自建值一致。
  - 过程如实：首轮（23:26:42 击杀）23:31:39 仅截到画面怪缺失（r1793），因长时间空闲后首击仅唤醒屏幕、搜索未发出（无 1042/UIName），未取得 4:50 的 1043；23:32:04（+5:22）`1043 (776B)`=4 怪。
  - 客户端显示边界：复活后 1043 已含 9100000001 但场景不自动重绘（23:32:04 后 r1794 镜头处无怪），需刷新视图/重进世界（23:33 冷启动后 4 怪可见）。
- **单测 +1 → 150 项全绿**：`test_hunt_respawn_boundary_300s_search_recommend`（DEFAULT=300；respawn_ms_from_env=300000；CFDG_HUNT_RESPAWN_SEC=10→10000；+299999ms 3 怪无 9100000001/primary=9100000003；+300000ms 4 怪/primary=9100000001；字节数恢复变大）。
- **顺带实机**：`ENERGY spend=15 left=58`（72+1 恢复点(8m18s)=73→58）；到点后存档 items 2500/2500/150、coins['2']=365529、kills {211:6}、能量 58（23:40:48 恢复 1 点后存档 59、inc=1798472200766）。
- **本轮无服务端逻辑变更**（H11 门槛修正保持 R124 已提交状态；本轮为 G8 口径更正 + 边界证据 + 单测）。
- **未完成（如实）**：体力购买（LordEnergyPurConfigData 10/20/30 档、552 buyTimes/action）、打野次数限制、营地/活动怪/世界 Boss；恢复速率长等待未实机；服务端“体力不足拒绝”仅单测（实机被客户端先行拦截）；C4 ❌。
- **下一批**：按监督意见转整服大缺口——D13 490/1031/244、H3 成长里程碑入口与条件链、E3 礼包/自选箱及建造/科技/治疗加速、G5 真实战报/多队、D12 技能升级入口、C4。
- **证据**：`analysis/g8_stamina_evidence.md` §6；`analysis/r125_respawn_boundary_server_log.txt`（12 行）；图 467–469（r1799、r1800、r1794）；README §96；update-record §121。



## CS. Round 126（2026-12-28）story-1004 覆盖表对齐审计：建筑升级已对齐（实机=合并值）、怪物消费字段无差异、HeroLv 自建偏差、H3 基线固化、招募池/奖励映射对齐

- **方法**：`adb pull pbin_story/data_story_1004/ → analysis/story1004/`（217 文件，~10MB）+ 目标 base → `analysis/base1004/`（22 表）；`analysis/audit_story1004.py` 逐表 diff（`_merge` 字段级叠加 / `_replace` 整表替换 / `_tmerge` 嵌套 patch）。详细逐表 diff、消费路径、核对与遗留见 `analysis/r126_story1004_audit.md`。
- **已对齐（实机/脚本核对）**：
  - **CityBuildingLevelUpConfData_merge**（base 427 / merge 368，changed 336 行；字段 costSec 334 / fightPower 180 / wood 166 / gold 166 / stone 165 / buffs 51 / name 34 / needBuildingPower 10…）：`server/building_levelup.json` 由 `extract_building_levelup.py` **已叠加 `_merge`**；机器复核 427/427 行 `cost_sec`/`need_building_power` 失配 **0**。**实机（23:47，冷启动 pid 17346）**：城镇中心 → `Menu_EntityLevelup` 升级页（图 470–471/r1801–r1802）：**木/石/金 各 90万、繁荣度 118,050/220,000**（=合并值；base 为 250万×3、160,000）；服务端 `building_levelup_row(201,16)` cost 900000×3、cost_sec 166815、need 220000；`building_prosperity_total`=118050（与面板一致）< 220000 → `BUILDING_POWER_NOT_ENOUGH`（红字门槛，未发起升级、存档不变）；剑士营 206 Lv11 合并 216000×3 / 28305s、204 Lv12 7150/14850/14850/2336s 亦在测试断言。
  - **CastleTechConfData_replace** → `castle_tech.json` 由 `extract_castle_tech.py` 按 story-1004 replace 生成；**SoldierConf** 无 story-1004 覆盖 → `soldier_train.json` 不受影响。
  - **HeroRecruitGeneralPool_replace**（base 24 → 115：+94 新池、-201/202/203、18 行变动）：`hero_recruit.POOL_NAMES` 21 池 **0 失配**；`server/hotfix/HeroRecruitGeneralPool_replace.pbin`=story replace+**{201,202,203,700}**（历史；R141 已改 {201,202,203,500}）（119 行）；`RecruitPoolPackageConfig_replace` hotfix 与 story replace 完全一致（14 行）；**HeroRecruitTotalPool_1_replace**（162→165）：`RECRUIT_TOTAL_POOL_REWARD_IDS[1001]`（55 id）与 replace group=1001 **55/55 一致**。
- **消费字段无差异**：**MonsterUnitConf_merge**（base 8617 / merge 1376，268 新 id；diff：name 1060、desc 1060、f6 270、f26 48、f15 30、f16 24、f12 6）：conf 12/211 的消费字段 `8 level`=15/30、`9 soldiers`=1500、`14 rewardGroup`=1700621/1700623 **base=merge 未变**（12 仅 f2/f17 文本 + f6 10108→10112；211 仅文本）；`RewardConfData_3_merge` 0 行变化 → 奖励不变；`hero_hunt.MONSTER_DEFS` 与合并值一致（测试断言）。**CityBuildingBasicConfData_merge** 仅 id229 文本。
- **未消费/仅文本**（无旧值逻辑下发）：HeroLotteryPreview_replace（1→2 行：106501/109401 技能展示视频+文案）、HeroRecommend_1_merge（41/42 文本+新 49）、HeroRecruitMiscConf_replace（+f10）、BaseHeroRecruitPool_replace（68 行文本）、HeroOpenConf_replace（base 空→132）、GeneralRecruitController_1_replace（9 行）、BuildingPowerConf_replace（7 行）、InnerResourceLandConfData_replace（4 行 f8）、CombatHeroSkillConf_24_merge（**12 技能** 200256…200265 的 desc/效果 f2/f7 变更；服务端仅 id 引用、不读字段）、MonsterHurtRewardGroupConfData_merge（210 行全改）。
- **自建偏差 ⚠️ HeroLvConfigData**（base 为 AOEPBIN 不可解析；merge 100 行=expId1/2×Lv1–50，字段 expNeed/power/marchSoliderLimitUp/talentPoint/…）：expNeed 为累计曲线（Lv2 300、Lv15 64400、Lv30 1,047,400、Lv50 28,697,400）。服务端**未读取**——`_apply_hero_level_ups` 自建 flat 300/级、cap 30（D11 实机 +600exp→+2 级基于此）；已固化 `server/hero_lv.json`（100 行）+ 测试断言（1:2=300、1:30=1047400、2:50=28697400、1:30 march=12000/power=570）；切换配置曲线会显著改变沙盒节奏与既有 D11 证据 → 暂不改，明确标注“自建/官方对照⚠️”。
- **H3 基线**：**MilestoneItemConfData_merge**（base 44 / merge 42（22 新 id）/ 合并 **66 行**；changed 20 行 text/type；新行 17 奇迹玩法、19 联盟艇坞、20 联盟奇迹…）→ `server/milestone_item.json`（66 行）+ 测试；H3 另 4 表 replace：`MilestoneChallengeConfData_replace` **16 行**（base 19，删3/改16，含条件字段 2/4/5/10/11）、`MilestoneOpenTimeConfData_replace` **12**（base 15）、`AllianceMilestoneChallengeConfData_replace` **15**（base 18）、`ZoneMilestoneChallengeConfData_replace` **13**（base 16）。⚠️ 当前 552 `milestoneInfo` 为旧自建形状（18 personal+16 alliance），未消费 MilestoneItem → H3 实现时须按上述 replace 表重建（已写入 H3 行与审计文档）。
- **新增**：`analysis/audit_story1004.py`、`server/hero_lv.json`（100 行）、`server/milestone_item.json`（66 行）、`test_story1004_override_alignment`（测试 150→**151 全绿**）；实机图 470–471/r1801–r1802；存档未变（build_queue 空、建筑等级不变；energy 61、items 2500/2500/150、coins['2']=365585、kills {211:6}）。
- **遗留（如实）**：CombatHeroSkillConf_replace/_1_merge 未逐个拆解；HeroRecruitGeneralConfig_replace 新增 177 组与 94 池逐一对应未验证；MonsterUnitConf f6 语义未定（服务端未消费）；story-1004 其余 200+ 文件（联盟/活动/任务/商城/赛季等）不在本轮 7 类范围，后续对应项目逐表审计。
- **下一批**：转整服大缺口——D13 490/1031/244、H3 成长里程碑（按本轮基线/replace 表对齐 MilestoneChallenge/OpenTime/Item）、E3 礼包/自选箱与建造/科技/治疗加速、G5 真实战报/多队、D12 技能升级入口、C4。
- **证据**：`analysis/r126_story1004_audit.md`；`analysis/audit_story1004.py`；图 470–471；README §97；update-record §122。

## CS. Round 127（2026-12-29）D13：英雄进阶将印优先（实机 芈月 1★→5★）、碎片合成 1004 实机、490/1031/244 规则修正与入口扫描

- **246 将印优先实机**：芈月(52) 1★→5★；面板显示将印 8/信物 2、「芈月信物或将印 10/1」；246 `10020834`→`star=1->2 cost=1 used=[(27052,1)] leftSurmount=7`；续 `10030834`→2→3（cost 1）、`10040834`→3→4（cost 2）、`10050834`→4→5（cost 2）；存档 star=5、cost_sacred={"27052":6}、27052=2、19052=2 未动；属性点+15 仅客户端展示（服务端不改 attr_point）。图 472/473/477/478（r1828/r1830/r1852/r1857）。
- **1004 碎片合成实机**：花木兰碎片 32000×40→1009；布狄卡碎片 32001×40→1011；1004→1005（targetItem{1:id,2:num}）+552；客户端「恭喜获得」弹窗。图 474–476（r1832/r1833/r1838）。`CombineItemConf` 1008 行全量（35 行英雄卡）→`server/combine_items.json`。
- **规则修正（仅单测，152 项全绿）**：`HERO_SACRED_ITEM` 4→158；新增 `HERO_SURMOUNT_ITEM`（46）`HERO_CARD_ITEMS`（159）`COMBINE_ITEMS`（1008）；`star_up_hero` 将印优先/信物补足+记录实际消耗；`one_key_star_up` 复用；`surmount_hero` 严格校验；`combine_item` 新增；`hero_recruit.compose_hero` 消耗英雄卡（无卡拒绝/已拥有转信物）；`game_logic` 244/1004 处理。
- **入口扫描（490/1031/244 未实机；R145 复核仍无入口，见 §CS Round 145）**：`analysis/mem_find_users.py`（numpy 一次扫描 1GB 堆、枚举全部 Proto K 常量）：mem13 37952 / mem22 38596 源指针（1387/1365 脚本）；`Req_HeroSurmount_A2S`/`Req_ComposeHero_A2S` 仅 `HeroNet.lua` 定义；`Req_HeroOneKeyStarUp_A2S` 无已加载脚本引用；`RequestHeroUpStar` 仅 `Menu_HeroUpStarN` L635；`RequestHeroSurmount`/`RequestComposeHero` 无引用；`Menu_HeroSurmountSuccess_UGUI` 未加载。面板/长按/5★+将印/背包英雄卡/未拥有英雄页/合成后均无 490/1031/244 入口（图 478–481）。
- **测试**：`test_d13_hero_star_up_surmount_compose_combine` → **154 项 OK**（`run-tests.cmd` 同）。
- **证据**：`analysis/r127_d13_evidence.md`、`analysis/r127_d13_server_log.txt`、`analysis/mem_find_users.py`、`analysis/extract_hero_items.py`、图 472–481。
- **遗留**：490/1031/244 实机入口未定位；1031 客户端真实 item 组合/490 客户端期望未经实机；combineNum>1 仅单测；HeroStarConfigData(AOEPBIN) 未解密；D13 仍 ⚠️。

## CS. Round 128（2026-12-29）D13：一键进阶 4739 OneClickLevelUp 实机闭环（英雄 16→4★/19→2★、技能避芒击惰 2阶→3阶）+ 1031/244 入口仍未定位（R145 复核仍无入口）

- **入口**：背包 →「信物」页 → 顶部「一键进阶」→ `PopupBox_RapidAdvancement`（英雄/技能页签）→ 确认进阶 → 二次确认 → 确定（图 482–484、486）。
- **英雄页实机**：`4739 body=14 1204081010041204081310020801`（upType=1, hero 16→4★, 19→2★）→ `OneClickLevelUp upType=1 heroes=[(16,4),(19,2)]` → 552+4740 → 进阶成功（图 485）；存档 19016/19019 清空、16=4★ cost_sacred={19016:2}、19=2★ cost_sacred={19019:1}。
- **技能页实机**：`4739 body=10 1a0608819b0c10030802`（upType=2, skill 200065→3）→ stage 2→3 扣 22065×1 → 进阶成功（图 486–487）；技能等级/技能点不变（技能升阶≠1024 等级）。
- **服务端**：`player_data.one_click_level_up`（预校验后应用；英雄逐级将印优先/信物补足、技能逐级升阶信物；错误 `SACRED_NOT_ENOUGH`/`BAD_AIM_STAR`/`BAD_AIM_LEVEL`/`HERO_NOT_FOUND`/`SKILL_NOT_FOUND` 不扣）+ `game_logic` 4739→4740+552；`test_one_click_level_up_4739` → **154 项 OK**。
- **旧 490**：本客户端一键进阶实际用 4739；490 无调用方（后台保留+单测）。
- **1031/244**：仍仅单测、入口未定位（证据见 `analysis/r128_d13_oneclick_evidence.md` §4）。
- **证据**：`analysis/r128_d13_oneclick_evidence.md`、`analysis/r128_d13_oneclick_server_log.txt`（12 行）、图 482–487。

## CS. Round 129（2026-12-29）D11：英雄经验曲线迁移到 story-1004 合并 HeroLvConfigData（累计 expNeed，Lv1–50）+ 旧档迁移 + 实机经验条 0/220000 / 0/6000；D11b 无经验道具/无入口证据

- **客户端反汇编**：`Menu_HeroListN` L1947 Proto（1714-1721 调 `GetHeroLevel(heroId, data.exp)`；1726-1728 等级文字用 `data.level`；1785-1827 exp 条用 R22=级内经验/R23=下一级需求、R24=isMax；1830 领兵取 `GetHeroLvConfigDataById(level).marchSoliderLimitUp`）；`HeroDataCtrl` L2064-2087：`exp` 为累计总经验，按 `expNeed` 迭代求 level/cur/need，超出 → Lv50 isMax。→ 旧服务端 exp=0 被当累计 0 → 恒显 0/300（根因）。
- **服务端**：`hero_lv.json` → `HERO_LV_EXP`；`HERO_LEVEL_MAX=50`；`hero_exp_need`/`hero_level_from_exp`；`migrate_hero_exp`（`expNeed[level]+old_exp`，cap `expNeed[50]`，`hero_exp_version=1`，幂等，写 `cfdg.data` 日志）；`Player.__post_init__` 末尾迁移；`_apply_hero_level_ups` 累计曲线 + 每 10 级 attr_point+10 + Lv50 封顶；`add_hero_exp`/`hero_level_up` 沿用（材料 300 exp/单位自建）。
- **实机**：09:11 重启+重连；09:12 英雄列表 曹操 30级 **0/220000**（图 488/r1890）、艳后 10级 **0/6000**（图 489/r1891）；09:13-09:14 旧档（移除 version、exp=0）→重启→重连 → 日志 `hero_exp_migration uid=7116277387 heroes=15 -> HeroLvConfigData cumulative exp (v1, cap Lv50, Lv30 expNeed=1047400)`；存档 `hero_exp_version=1`、14/18/16 exp=1,047,400、4 exp=27,900；重连后仍 0/6000（图 490/r1893）。
- **D11b**：`ItemConfData`「经验」道具 0 个；无 HeroExp 类表；点经验条无 UI/网络 → 手动经验/材料升级入口不存在（配置缺失）；248/2897 后台+单测保持。
- **测试**：`test_hero_exp_curve_migration_and_levelups` 新增；`test_hero_recruit_and_growth` 248/2897 改累计（Lv15 64,400→65,000→65,300→+31×300→Lv16 74,600）；`test_story1004_override_alignment` 断言服务端消费；`test_hero_hunt.py` 累计 exp 断言 → **154 项 OK**。
- **证据**：`analysis/r129_d11_exp_curve_evidence.md`、`analysis/r129_d11_exp_curve_server_log.txt`、图 488–490。

## CS. Round 130（2026-12-29）D12 技能强化 1024 真实入口（第三槽装配技能）+ D5 第三槽 heroSkillSlot(21) 修复 + D17 一键拆卸 100% 技能点返还

- **D12 真实入口（实机，图 491–504）**：技能页第三槽必须先经 1018 装配技能（持久战 200034 / 巨石冲击 200002），点选第三槽技能后出现「强化」按钮（费用=技能点，等级 1▶2）；主将技/固有技不显示升级按钮。点「强化」→ 客户端真实发 **1024 `HeroLvUpSkill`**（`{1:skillId,2:heroId,3:oneKeyLv=0}`；曹操 200034 body `08e29a0c10121800`、孙武 200002 body `08c29a0c100e1800`）→ 服务端 `HeroLvUpSkill` 日志 → `1025`+`552` → 技能点/等级/描述/下一档费用刷新。修正 R85–R102 的“按钮条件不满足”判断：基础技本就不显示升级；`GetSkillLevelInMax`/天赋非本轮阻断；main-chunk 定义不可见导致“函数缺失”判断作废（5999 抓包 `teamType=0` 证明默认/部队视图无预设队伍类型）。
- **费用校正（实机 + 反汇编）**：`PopupBox_HeroSkillLevelUp` L257 instr 726-741 `GetHeroSkillQualityCfg(skillId).lvNeedSkillPoints[level+1]-[level]`；4★ 实机读数 60/120/360/600/840/1080/1320（L1→2..L7→8；L3 起 +240，8→9=1560、9→10=1800 外推 ⚠️）；界面只显示技能点、无铜钱 → 服务端 `HERO_SKILL_LEVEL_POINTS`（`hero_skill_level_cost` 返回 `(points, 0)`）替换旧自建 10×level + 5000×level 铜钱。
- **干净实机复验（孙武 巨石冲击 200002，09:48:23–09:48:43）**：L1→2 扣 60（1350→1290，下一档 120，图 499/r1946）；2→3 扣 120（→1170，下一档 360）；3→4 扣 360（→810，下一档 600）；4→5 扣 600（→210，下一档 840，图 500/r1951）；210<840 时点「强化」→ 客户端跳 `PopupBox_HeroSkillResolve`（兑换技能点）且不发 1024（图 503/r1950）；09:49:16 重启+重连后 Lv5▶6、技能点 210、费用 840 保持（图 500/r1951）；铜钱不变（旧费用首次发现轮 09:43–09:44 已留档并回滚测试种子）。
- **D5 第三槽修复**：客户端 `heroSkillSlot[index-slotIdOffset(2)]`（mem16 L121-224 / 2887-2993 / 3166-3191）；`_hero_entry` 增写 `proto_Hero.heroSkillSlot(21)`（extras，空时 `2021` 清除）。实机：1018 曹操持久战 `20e29a0c280008121000`（09:39:47）→ 重开技能页第三槽显示 4★持久战（图 496/r1929）；1018 孙武巨石冲击 `20c29a0c2800080e1000`（09:46:39/09:51:33）→ 第三槽显示（图 499/r1943、r1956）；1020 一键拆卸后第三槽回 `+`、重连保持（图 502/r1958、r1954）。入口链路：第三槽 `+` → `Menu_HeroSkillListN`（带英雄上下文）→ 选 `可装配 1/1` →「装配」；他人已装配技能按钮禁用（图 494/r1920、495/r1926、r1922）。**当时新发现未实现（R132 已实机实现，见 D5/§CS Round 132）**：5999 `ExchangeHeroEquipSkillLocation`（圆形箭头 `m_BtnChange`/`OnClickSwitchBtn`，`body=08121000` → 服务端 generic-empty 6000）。
- **D17 一键拆卸 + 100% 返还**：技能页底部「一键拆卸」→ `PopupBox_Hero_Reset`（“新手期间可一键拆卸所有装备技能并重置固有技能，且返还100%技能点…可返还技能点数：1140”，图 501/r1957）→「继续拆卸」→ 1020 oneKey `body=1801100e2800` → 修复后日志 `HeroUnloadSkill hero=14 skill=0 oneKey=True removed=[200002] left=[200016, 200063] refund=1140 skillPoints=1350`；存档 200002 Lv5→1、技能点 210→1350、第三槽 `+`（图 502/r1958）；修复前首次 09:49:51 无返还。实现 `hero_skill_spent_points` + `unequip_hero_skill(one_key=True)`；单技能卸下不返还。
- **测试（154 项 OK）**：`test_hero_equip_skill_protocol` 增 21/2021 断言、`hero_skill_spent_points(1/5)=0/1140`、oneKey 返还 180 并重置等级；`test_hero_recruit_and_growth` 的 1024 用例改为 60 技能点/铜钱不变 + 费用表断言；`run-tests.cmd` All tests passed。
- **边界（如实）**：`HeroSkillQualityConf`/`HeroTalentConfData` 为 AOEPBIN 不可读；4★ 费用由 UI 还原、8–10 外推、其它品质未对照；`oneKeyLv>0` 多级与 1018/1020 单卸/1842 批量仅后台+单测；5999 当时未实现（**R132 已实机实现，见 D5/§CS Round 132**）；一键拆卸“非新手期禁用/80%”未建模（服务端当前 oneKey 一律 100%），阶/信物不重置；D12 的 `GetSkillLevelInMax`/天赋上限依赖保留说明。
- **证据**：`analysis/r130_d12_d5_d17_evidence.md`、`analysis/r130_skill_evidence_server_log.txt`（47 行）、图 491–504；README §101、update-record §126。

## CS. Round 131（2026-12-29）D10 招募「自动进阶」三星/四星实机打通（492 field9/10 → 493 field12 levelUpStageInfo）

- **入口/规则（实机）**：招募页右上「自动分解」下拉 → 「自动进阶 三星/四星」两勾选（图 507/r1971）；`ⓘ` 原文 3 条：①同时勾选时优先自动进阶、后自动分解；②升阶需 2 信物时消耗背包 1 个可用信物；③对连续招募不生效（图 505/r1964）。道具文案：技能卡 20034「获得后，将解锁技能持久战。如果已经解锁，将获得持久战信物」；信物 22034「可以用于进阶技能持久战提升技能的效果」（TextClientzh_CN）。
- **协议**：`492` field9 `isBlueAutoStageUp`/field10 `isPurpleAutoStageUp`（实机 body `...4801...5001`；配合 field4/5 自动分解时 `...2a0410020803...`）；`493` field12 `levelUpStageInfo{1:skillId,2:heroId,3:stageLevel,4:rewardId,5:stageCurLevel,6:index}`（抓包尾部 `620e08f59a0c10001802200028013000`）。结果页卡片显示「已进阶 X阶 ▶ Y阶」（图 508/r1973、509/r1978）。
- **服务端（`server/hero_recruit.py` / `game_logic.py`）**：`apply_auto_stage_up` 在 `apply_auto_decompose` 之前；按 20000+(sid%100000)/22000+(sid%100000) 映射已学习技能；Q3↔blue、Q4↔purple；`need=SKILL_STAGE_SACRED_COST{2:1,3:1,4:2,5:2}`；抽到卡/信物等价 1 信物，`pulled+bag>=need` 才进阶；先扣抽到、不足扣背包（规则 2）；成功 stage+1、`skill_cost_sacred` 记账（同 1026）、卡/信物不分解不入包；`is_continue = recruitType in (4,6) or continueRecruitNum>1` 跳过（规则 3）；493 写 field12；日志新增 `autoStageUp`。
- **实机（万里江山 pool 600 单抽，图 505–510；日志 `analysis/r131_auto_stage_up_server_log.txt`）**：
  - 10:06:06 抽 20053 锐锋（3★，stage1）→ `autoStageUp=[{skillId:200053,from:1,to:2,need:1,usedFromPull:1,usedFromBag:0}]`；结果页「已进阶 1阶▶2阶」（图 508/r1973）；卡片未入包；`cost_sacred{'22053':1}`。
  - 10:07:36 抽 20053（测试种子 stage3 + 背包 22053×1）→ `from:3,to:4,need:2,usedFromPull:1,usedFromBag:1`；结果页「已进阶 3阶▶4阶」（图 509/r1978）；200053 stage=4、背包 22053 0、`cost_sacred{'22053':3}`。
  - 10:08:43 同时开「自动分解3星」抽 20049（3★，stage3 + 背包 22049×1）→ 进阶优先 `from:3,to:4`、`autoDecompose=[] autoCost={} decomposeNum=0`；10:08:48 再抽 20049（4 阶、背包信物耗尽）→ `autoStageUp=[] autoDecompose=[20049] autoCost={2:50} decomposeNum=1 autoSkillPoint+20`（规则 1 前后两向均实机）。
  - 测试种子验证后已恢复干净存档并重启重连（10:09:34 Login_C2S，552 8839B）；干净存档：14 技能、200034 Lv1/阶1、sp 1350、无测试信物。
- **单测（154→155 项 OK）**：`test_recruit_auto_stage_up_492_493`（8 组：四星 1→2 及 field12/记账；仅三星不进阶；2→3；3→4 抽 1+背包 1；4→5 不足入包；连续招募跳过；自动进阶优先于自动分解且 decomposeNum=0；存档保持）。
- **边界（如实）**：本服“抽到 200xx 卡按 1 信物等价进阶”为自建还原（官方卡→信物转换/未学习技能解锁未抓包）；`levelUpStageInfo.rewardId/heroId` 语义未对照（本服 heroId=首位装配英雄、rewardId=0）；连续招募 UI 入口未定位（仅单测）；D10 其余（连续招募滑块/自动停止、心愿、奖池推荐）仍未做。
- **证据**：`analysis/r131_d10_auto_stage_up_evidence.md`、`analysis/r131_auto_stage_up_server_log.txt`（42 行）、图 505–510；README §102、update-record §127。

## CS. Round 132（2026-12-29）D12 费用按品质 + 技能效果按 `CombatHeroSkillConf_24_merge` 接入 + 5999 `ExchangeHeroEquipSkillLocation`

- **D12 费用按品质（实机，图 511–533）**：`HERO_SKILL_QUALITY_BASE_POINTS={2:40,3:50,4:60,5:80}` × 档位系数 `(1,2,6,10,14,18,22,26,30)`；`hero_skill_quality`（`SKILL_QUALITY`）；Q4 全 9 档实机 60/120/360/600/840/1080/1320/1560/1800（持久战 200034）；Q3 实机 50/100/300/500/700（休整 200049）；Q5 实机 80/160/480/800（蛮勇侵袭 200080）；Q2 实机 40/80/240/400/560（激怒 200054）；后段外推。修复前旧 Q4 表在 3★/5★ 上已暴露扣费与 UI 不符（60/120/360 vs 50/100/300 与 80/160/480）。
- **修复后实机复验（10:24–10:26，图 525–533）**：蛮勇侵袭 3→4 `points=480, quality=5`（UI 480，sp 5000→4520，下一档 800）；休整 5→6 `points=700, quality=3`（UI 700，4520→3820，下一档 900）；一键拆卸弹窗 1650 → 1020 oneKey `refund=1650 skillPoints=5470`（3820→5470、休整 Lv6→1、第三槽 +）；激怒 5→6 `points=560, quality=2`（UI 560，5470→4910，下一档 720）；重启重连保持。
- **技能效果 merge 接入（数据/描述）**：`analysis/gen_combat_hero_skill_merge.py` → `server/data/combat_hero_skill_merge.json`（12 技能 200256/200258/200259/200263/200264/200265/200269/200275/200276/200279/200289/200300；f2 模板/f7 效果/f17 参数块/base 差异）；`server/hero_skill_merge.py` 渲染（`{N:i}` → entries[N].params[i]；value(L)=field2+field8+field3×L，百分比×100，`%.2f`）。实机读数逐项一致：200256（追击 26%）Lv1 27.75%▶Lv2 30.00%、10级 48.00%，{10:0} 5.00%▶5.40%、10级 8.60%，{12:0} 12.50%▶13.50%、10级 21.50%，{15:0} 70.00% 恒定（r2033/r2035/r2043/r2044，图 534–537）；200263（主动 41%）92.50%▶100.00%、10级 160.00%（图 538）；200264（追击 36%）92.50%▶100.00%、10级 160.00%（图 539）；200269（追击 36%）86.00%▶93.00%、10级 149.00%（图 540）；200300（追击 30%）61.00%▶66.00%、10级 106.00%（图 541）。其余 7 技能仅公式渲染、未逐技能实机读数（⚠️）。
- **战斗模拟器落点**：`server/hero_skill_kits.py` 5 技能真实 `battle.Skill`：200256 追击 26%（额外普攻倍率 1.0，ignore_defense 0.2775→0.48）；200263 主动 41%（0.925→1.6 谋略）；200264 追击 36%（0.925→1.6 武力）；200269 追击 36%（0.86→1.49 武力）；200300 追击 30%（0.61→1.06 武力）；其余 7 技能 data-only。`sim_battle --merge-compare 20261228`：未接入 defender_win/28 回合/剩余 0/无技能 → Lv1 attacker_win/16 回合/剩余 691（碎旌饮沙 2 次 2539、顺德明辉 2 次 1380、漠北扬威 2 次 2991）→ Lv10 attacker_win/13 回合/剩余 745（漠北扬威 2 次 5173 等）；报告 `analysis/r132_merge_battle_{before,after_lv1,after_lv10}.json`、日志 `analysis/r132_skill_merge_battle_log.txt`、`analysis/r132_skill_merge_describe_log.txt`。
- **5999 实机（图 542–544）**：孙武第三槽=顺德明辉 200263、备用槽=蛮勇侵袭 200080 → 点圆形箭头 → `type=5999 seq=33 body=4 080e1000`（hero=14, teamType=0）→ `ExchangeHeroEquipSkillLocation hero=14 teamType=0 -> equipped=[200080] backup=[200263]` → 6000+552 → UI 原地刷新为蛮勇侵袭；存档 `skills=[200016,200063,200080]`、`skill_slot_backup=[200263]`；重启重连（10:42:26）保持。`_hero_entry` 下发 `heroSkillSlotBackup(75)`/空时 `2075`。
- **测试**：155→162 项 OK（+`test_skill_level_cost_by_quality_1024_1025`、`test_hero_skill_merge.py` 5 项、`test_exchange_hero_equip_skill_location_5999`）。测试种子后恢复干净存档（14 技能/sp 1350/200034 Lv1/第三槽空/无备用槽），10:43:02 重连。
- **边界（如实）**：D12 Q2/Q3/Q5 后段外推、`HeroSkillQualityConf` AOEPBIN、其它品质未对照；技能效果 7/12 仅数据、5 个只映射主伤害/无视防御/触发概率，附加效果未建模；`stageAddNonLinear`/阶未验证；真实行军战斗与战报字段未接（仍沙盒）；5999 其它 `teamType` 枚举与备用槽官方来源未验证；D17 新手期/80%/禁用未建模。
- **证据**：`analysis/r132_skill_cost_merge_5999_evidence.md`、`analysis/r132_skill_cost_server_log.txt`、`analysis/r132_skill_merge_describe_log.txt`、`analysis/r132_skill_merge_battle_log.txt`、`analysis/r132_5999_server_log.txt`、`analysis/r132_merge_battle_*.json`、图 511–544。
- **文档一致性修正（R131 验收意见，R132 收尾）**：把 `E4d`（清单主行 + §CB 表）、`E4 总` 行、README/R109 的 E4d 记录由“❌ 未做”统一为 **功能实机✅ / 官方对照⚠️**，与 D10 行一致；每轮收尾执行全库一致性 grep（`自动进阶|E4d|未做|5999|合并` 等）。

## CS. Round 133（2026-12-29）抽卡线：官方 552 `extroInfo` 保底计数对照与对齐（D8/D6）

- **官方证据**：`analysis/official_rootattr_big/552_004.json` heroRecruit.extroInfo 320 条（每池一条）。默认池 600/15/16/19/202：`beforeOrange=0,nextOrange=25,beforePurple=0,nextPurple=5`；池 2：`beforeOrange=1,nextOrange=24`；池 4 英雄祈愿：`beforeOrange=0,nextOrange=50,beforePurple=2,nextPurple=3`；池 202 抽到英雄后 `before=0,next=25`。语义 before*=已累计未出橙/紫、next*=距下次必得还差（before+next=阈值：橙 25、池4=50、紫 5）。证据 `analysis/r133_official_extroinfo.json`、`analysis/r133_official_pool_rules.txt`（f39 规则文本：600“每5次招募必得传奇英雄”、15/16“开服持续5日；每5次招募必得传奇英雄”、19“50抽内必赠5选1特选英雄、总计50次”）。
- **客户端**：`Menu_HeroLotteryMain_UGUI` L2369 区块：`showTips==ShowNext/ZY` 时 `nextPurple→m_LabHintNum1`、`nextOrange→m_LabHintNum2`（“再抽N次必得”）；可见池 600/500（R141 前 700） 为规则文本模式（底部“每次普通招募必赠史诗或传奇 每5次普通招募必赠传奇”，图 r2058/r2059）→ 计数字段在可见池不显示，本轮对齐为**数据/协议层**（UI 提示未实机，如实标注）。
- **服务端**：`hero_recruit.py` 增 `ORANGE_PITY_DEFAULT=25`、`ORANGE_PITY_BY_POOL={4:50}`、`PURPLE_PITY_DEFAULT=5`、`_pity_cycle`；`recruit_hero` extro：before=since%P（0..P-1）、next=P-before（before=0→P）；`build_explicit_info` 默认 25/5；`player_data._recruit_extro_info` 默认 before 0/next 25/5；`_hero_recruit_attr` 每池一条：当前池按 since 重算 before/next（旧档 10 进制遗留归一），其它池给官方默认（池 4 橙 50）。
- **实机（图 545/r2061；`analysis/r133_pity_live_log.txt`）**：10:51:33 重启重连 → 抽前 552：池 600 `0/25、0/5`（**R135 更正：池 600 为非当前池默认；当前池 201 since=2 仍发旧字段 9/8，系当时未按 since 派生的缺陷**），池 4 `nextO 50`，池 201 旧档 `9/8`；10:51:47 池 600 单抽（`492 body=17 38004001100120001804480008d8045000`）→ 日志 `pulls=[[(20056,1)]] newHeroes=[] orange=0` → 抽后 552：池 600 `beforeO 3/nextO 22、beforeP 3/nextP 2`（3+22=25、3+2=5），池 4 `nextO 50`，池 201 归一 `0/25、0/5`；恢复 `_save_before_r133_pity.json` 后 10:52:27 重连。
- **测试（162→163 项 OK）**：新增 `test_recruit_pity_counters_official_alignment_round133`（fresh 552 每池 25 条：600/15→25、4→50、紫 5；1288 explicit (600,25,5)；mock 单抽池 600：before/next 1/24→2/23、紫 1/4→2/3；抽英雄卡 1001 → before 0/next 25、紫 0/5、gainedOrange=1；552 同值）；更新 `test_hero_recruit_and_growth` explicit 断言 → (600,25,5)。
- **边界（如实）**：抽卡保底/概率规则仍自建（5 抽必得英雄/10 抽 featured/池 600 可出技能卡/信物），与官方“每5次必得传奇英雄”“每次必赠史诗或传奇”“池 19 50 抽特选”不一致 → 官方对照 ⚠️；官方 `rareGroup`/`newOrangeIdSet`/`wishControl` 未下发/未实机；D8c 概率详情仍外链边界；D6/D8 仍 ⚠️。
- **下一批**：连续招募（`CheckLotteryCnt(HRT_Continue)` → `PopupBox_HeroLotteryContinuous`；可见池仅普通招募+快速招募，推测仅 HRPT_Advanced 池显示）→ D6/D7 限定/赛季池官方内容核对 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## CS. Round 134（2026-12-29）D10 连续招募协议：`continueRecruitNum` 货币/道具不足自动停止（协议+单测；未实机）

- **入口线索**：`Menu_HeroLotteryMain_UGUI` L2646 `CheckLotteryCnt(HRT_Continue)` → `PopupBox_HeroLotteryContinuous(lotteryId)`；`HeroLotteryUtil` L825 `HRT_Continue/HRPT_Advanced/coinCost3/HeroLotteryPayMode.Three`；可见池 600/500（R141 前 700） 仅「普通招募+快速招募」（图 546/r2059、r2058），无连续招募按钮 → 未实机触发（如实标注）。
- **服务端**：`hero_recruit._affordable_count`（按 `pool_cost` 5连价+单抽价）；`recruit_type in (4,6) or continueNum>1` → `count=min(30,continueNum)`；余额不足 `continue_stopped=True` 只抽可支付次数；一次都抽不起回 493 error `ITEM_NOT_ENOUGH/RESOURCE_NOT_ENOUGH/COIN_NOT_ENOUGH` 不抽不扣；info/log 增 `continueReq/continueAct/continueStop`（`game_logic` 492 日志）。
- **单测（163→164 项 OK）**：`test_continue_recruit_auto_stop_round134`：池1 铜币1200 请求10→2抽扣1000→200（池1 技能点0/抽）；铜币300→RESOURCE_NOT_ENOUGH；池2 帝国币1000 type6 请求6→5抽扣928→72、技能点+50；帝国币0→COIN_NOT_ENOUGH；池600 券2→2抽、券0→ITEM_NOT_ENOUGH；存档保持。
- **实机范围**：仅重启+重连（10:55:39 `Login_C2S`，干净存档 14 技能/sp 1350/39002=9999）；连续招募未实机（入口不可见）。
- **边界**：`PopupBox_HeroLotteryContinuous` 脚本未加载 → 弹窗请求字段（recruitType/continueNum 档位/上限）、停止提示与剩余次数、493 是否需专门停止字段均未抓包；本服以 493.pulls 条数=实际次数、无专门停止字段（自建）；MAX_RECRUIT_COUNT=30、5连+单抽价（官方 coinCost3/三档价未对照）自建；普通单抽/五连余额不足仍 `min(cost,bal)` 未改。
- **证据**：`analysis/r134_continue_recruit_evidence.md`、图 546/r2059。
- **下一批**：D6/D7 限定/赛季池官方内容与价格核对 → 连续招募入口可见条件（热更/隐藏池）→ D9/D18b（AOEPBIN 复核）→ D13 悬项 → D15/D16。

## CS. Round 135（2026-12-29）R133 保底计数证据矛盾核查 + 旧档 extro 归一（`extro_since`）+ 验收式实机

- **核查结论（B 类：真实代码缺陷 + R133 记录表述错误）**：备份存档 extro=`{poolId:201, sinceOrange:2, sincePurple:2, beforeOrange:9, nextOrange:8(旧10进制)}`、`pityOrange=2`；R133 抽前 552 池 600 `0/25` 是**非当前池默认**；当前池 201 发旧字段 9/8（当时未按 since 派生，缺陷；R133 已在补丁修正为按 since 重算）。抽 1 次池 600 读共享 since=2→3 得 3/22；日志 `pity=3` 是 `pityOrange` 2+1（与 since 2+1 数值同含义异）。三数据点相容，非 A 类记录错误。
- **修复**：`player_data.extro_since(e,kind)`（旧档无 since* 由旧 `next*`/`before*` 反推 `(10-next)%10`）；`_hero_recruit_attr` 当前池与 `recruit_hero` 计数均使用。单测 `test_extro_old_save_normalization_round135`：A（since=2+旧残留 9/8 → 552 2/23、紫 2/3）；B（旧档无 since → 反推 since=2 → 2/23）；单抽→3/22、紫 3/2；552/存档一致；**164→165 项 OK**。
- **验收式实机**：注入 `extro={poolId:600,sinceOrange:2,sincePurple:2,before/next 旧 9/8 保留},pityOrange=2,totalRecruitCnt=42` → 10:57:59 `Login_C2S`+552（8961B；`r135_552_login_pre_hex.txt` 8947B body）→ 池 600 **2/23、2/3**（图 547/r2064）；10:58:15 单抽 `492 body=17 38004001100120001804480008d8045000` → 日志 `pulls=[[(20052,1)]] newHeroes=[] orange=0 pity=3` → 抽后 552（`r135_552_after_pull_hex.txt`）池 600 **3/22、3/2**、池 201 0/25，存档 since=3/sinceP=3/pity=3（图 548/r2065）；恢复干净存档 10:58:44 重连。
- **证据/更正**：`analysis/r135_extro_derivation_evidence.md`、`analysis/r135_extro_live_log.txt`（8 行）、`analysis/r135_552_login_pre_hex.txt`、`analysis/r135_552_after_pull_hex.txt`、图 547–548；`r133_pity_official_evidence.md` §5 已更正，README §104/§106、update-record §129/§131 同步。
- **边界**：计数为共享单条 extro（非每池独立累计）；旧档反推以旧 10 进制公式为前提；抽卡保底/概率仍自建。
- **下一批**：D6/D7 限定/赛季池官方内容与价格对照与实机 → 连续招募入口可见条件（隐藏池/热更）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## CS. Round 136（2026-12-29）D6/D7 限定/赛季池官方配置审计——池 19「新人特选」时长修正为 30 天（实机）

- **审计**：`analysis/story1004/HeroRecruitGeneralPool_replace.pbin`（115 行）+ base（24 行，补 201–203）逐池对照服务端 `POOL_NAMES/POOL_COST_CFG/POOL_GROUP/POOL_DURATION_HOURS`：26 池名称、价格（f8 语义 1=coin/2=resource/5=item + 单抽/五连）、featured（f16+1000==POOL_GROUP）全部一致；500 传奇英杰官方行在 story-65535（R141 已对齐；旧自建 700 已移除）。原始输出 `analysis/r136_pool_config_audit.txt`。
- **修正**：官方 f39 池 19「新人特选」写明“奖池持续时间为服务器开启后30天内”→ `POOL_DURATION_HOURS[19]` 由 168h（7天自建）改为 **720h**；池 15/16 “开服持续5日”→120h 已一致；池 600 f39 无时长（168h 自建 ⚠️）；201–203 720h（自建 ⚠️）。
- **实机（图 549/r2069）**：11:01:24 重启重连 → 退出旧缓存招募页重进（11:02:00 客户端发 `1287` → 服务端 `1288` 315B，池 19 durationTime=720h）→ 选中「新人特选」：左侧「**29天22小时 后结束**」（修正前 r2059 为“6天22小时”）；页面主体显示官方规则文案“特选英雄 50次内必得 / 剩余次数 50/50 / 招募5次 800 -20% / 10次必赠史诗或传奇 / 50次必赠特选传奇英雄”（客户端配置展示）。未抽卡未改档，实机后干净存档在线。
- **测试**：1288 用例增 `pools[19].durationTime==720`、`POOL_DURATION_HOURS[19]==720` 断言；**165 项 OK**。
- **边界**：抽卡保底/概率仍自建（未按“每5次必得传奇英雄”“池19 50抽必赠特选（5选1）”“每次必赠史诗或传奇”重做）；池 600/201–203 时长为自建；官方开放/结束时间字段未在可读表中定位；D6/D7 仍 ⚠️。
- **下一批**：按官方 f39/保底规则实现池 19“50 抽内必得特选（5 选 1）”与“每 5 次必得传奇英雄”保底（先核对池内容/信物转换口径）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## CS. Round 137（2026-12-29）`hero_recruit.extro`/pity 改为按 poolId 分池持久化 + 实机验收

- **改动**：权威状态 `hero_recruit.extroByPool={str(poolId):{gainedOrange,totalRecruitCnt,sinceOrange,sincePurple,pityOrange}}`；`get_extro_states` 旧档迁移（旧单一 extro 归到其 poolId 池；缺 since* 由旧 before/next 反推；pityOrange/池累计取旧全局；其它池 fresh）；`recruit_hero` 仅读写本次池（池 pity、池累计、池 gained）；552 extroInfo(26) 每池一条由对应池 state 派生；1288 explicit 取最近池（隐藏归一 600）state；`extro`/`pityOrange` 仅作最近池兼容镜像、全局计数保留。
- **单测（165→166 OK）**：`test_extro_per_pool_independence_round137`：fresh；A 池 600 抽 1 → 仅 A `1/24、1/4`、B 15 仍 `0/25、0/5`、1288 `(600,24,4)`；B 池 15 抽 1 → 仅 B `1/24`、A 保持、1288 `(15,24,4)`；隐藏池 2 独立、A 不变、1288 `(600,24,4)`；存档/重建 Player 持久化；旧档迁移 A（201 since2/gained1/旧9/8/全局42/pity2 → 201 `2/23、2/3`、gained1、idx42、pity2；600 fresh；抽 600 → 201 保持、600 `1/24`）；旧档迁移 B（无 since* → 反推 2）。更新 `test_hero_recruit_and_growth`（池 2 累计、池 600 fresh）及 auto_decompose/auto_stage/continue 的 run() 清各池 pityOrange。
- **实机（图 550–551；日志 `analysis/r137_perpool_live_log.txt` 6 行；hex `r137_552_login_pre_hex.txt`/`r137_552_after_pull_hex.txt`）**：注入 `extroByPool={"600":{since2,sinceP2,pity2,total42},"15":{fresh}}`、镜像 extro pool600 旧9/8、pityOrange 2、全局 total 42 → 11:05:01 登录 552（8961B）A 600 `2/23、2/3`、B 15 `0/25、0/5`、201 `0/25` → 11:05:20 A 池单抽（20058 技能卡未出英雄）日志 `orange=0 pity=3 skillPoint+10 pulls=[[(20058,1)]]` → 抽后 552（8955B）A `3/22、3/2`、B 仍 `0/25、0/5`、201 `0/25`；存档 `extroByPool.600={gainedOrange0,totalRecruitCnt43,sinceOrange3,sincePurple3,pityOrange3}`、`15` 不变（图 550/r2071）→ 11:05:49 重启重登：存档一致、552 同值（图 551/r2072）→ 恢复 `_save_before_r137_perpool.json` 后 11:06:10 重连。
- **边界**：gainedOrange/recruitIndex 每池语义为自建解释；552 仅下发 POOL_GROUP 25 池（官方 320 条）；抽卡保底/概率当时仍自建（**R138 池19 50抽特选、R139 每5次必得传奇、R140 规则表+池19每10抽史诗/传奇均已实现**；每次必赠史诗或传奇仍未逐抽限制）；R136 已修池 19 时长 30 天（720h）。
- **下一批**：按官方 f39/保底规则实现池 19「50 抽内必得特选（5 选 1）」与「每 5 次必得传奇英雄」保底 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## CS. Round 138（2026-12-29）池 19「新人特选」官方 f39 规则实现——50 抽上限 + 第 50 抽必赠特选英雄（实机）

- **规则（官方 f39）**：50 抽内必赠特选英雄之一（孙尚香/李广/廉颇/项楚/汉尼拔）；总计可抽 50 次，抽满后卡池自动隐藏。
- **实现**：`hero_recruit` 常量 `NEWBIE_SPECIAL_POOL_ID=19/MAX_PULLS=50/HERO_IDS=(40,48,58,7,23)`；`recruit_hero`：按池 19 累计截断（`count>remain` → 只抽 remain、`limit_stop=True`）；`remain<=0` → 493 error `RECRUIT_LIMIT`（不抽不扣）；第 50 抽强制特选英雄卡（`_grant_hero_card_item`：未拥有优先→`ensure_hero`+英雄卡道具 1040/1048/1058/1007/1023；已有→信物）；`specialGranted` 每池一次；`_fresh_pool_state`/状态/`info`/日志（`limitStop/specialHero`）同步。
- **单测（166→167 OK）**：`test_pool19_newbie_special_guarantee_round138`：total=48 五连→2 抽、末抽 1040 孙尚香、`newHeroes=[40]`、`extroByPool.19={total50,specialGranted true,gained1,since0}`、金币 −396、552 `gained1/idx50/before0/next25`、池 600 不变；再抽→`RECRUIT_LIMIT`；total=49 单抽且孙尚香/项楚已拥有→强制李广 1048。
- **实机（图 552–553；`analysis/r138_pool19_live_log.txt` 9 行）**：注入池 19 total=48 → 11:09:20 重连 → 新人特选 → 「招募5次」→ 金币确认 → 11:10:17 `492 body=16 38004001100220001804480008135000` → 日志 `RecruitHero pool=19 x2 … spentGold=396 newHeroes=[40] orange=1 pity=0 skillPoint+20 pulls=[[(20057,1)],[(1040,1)]] limitStop=True specialHero=40` → 结果页 2 张：谋略训练 + **孙尚香（新 5★）**（图 552/r2078）；存档 `extroByPool.19={gained1,total50,since0,specialGranted true}`、英雄 16、金币 1000000019→999999623 → 11:11:11 再抽 → `RecruitHero rejected pool=19 x0: RECRUIT_LIMIT` → 493 error（图 553/r2079），存档不变 → 11:11:46 重登保持 → 恢复干净存档 11:11:59 重连。
- **边界**：第 50 抽触发（不晚于 50 抽）；候选/未拥有优先为自建；「每5次招募必得传奇英雄」（600/15/16）与「10次必赠史诗或传奇」当时未按官方重做——**R139 已实现每5次传奇、R140 已实现规则表与池19每10抽史诗/传奇**（见 §CS Round 140）；客户端“剩余次数 50/50”为客户端展示。
- **下一批**：实现「每5次招募必得传奇英雄」（600/15/16，必得 5★）与「10次必赠史诗或传奇」口径核对 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。

## CS. Round 139（2026-12-29）官方 f39「每 5 次招募必得传奇英雄」（池 600/15/16）实现 + 实机

- **规则**：f39 池 600「每5次招募必得传奇英雄」；15/16「开服持续5日；每5次招募必得传奇英雄」；客户端万里江山页底部「每次普通招募必赠史诗或传奇 / 每5次普通招募必赠传奇」（图 555/r2083）。
- **实现**：`FIVE_PITY_LEGEND_POOLS=(600,15,16)`；`recruit_hero` 对这三池按池 `pityOrange` 逐抽计数，每满 5 抽强制 `_ensure_card(featured, allowed)`（5★ 英雄卡；未拥有优先；全部已拥有→信物），不受本批是否已出其它英雄影响、抽到重置；记录 `_five_legend`；其余池旧规则；既有 10 连 featured 保底保留。
- **单测（167→168 OK）**：`test_five_pity_legend_round139`：Case A 5 连第 1 抽自然出英雄 1 → 第 5 抽仍强制传奇（+2 英雄、gained≥2、pity 0）；Case B 单抽 4 次无英雄（pity 4）→ 第 5 抽传奇、pity 0 → 第 6 抽不强制（技能卡 20053、pity 1）；Case C 10 连全技能卡 → 第 5、第 10 抽各传奇 + 10 连 featured 保底。
- **实机（图 554–555；`analysis/r139_pool600_live_log.txt` 10 行）**：注入池 600 `{gainedOrange0,totalRecruitCnt4,sinceOrange4,sincePurple4,pityOrange4}` → 11:14:28 重连 → 万里江山页提示 2/22 → 11:16:02 单抽 `492 body=17 38004001100120001804480008d8045000` → 日志 `RecruitHero pool=600 x1 … newHeroes=[8] orange=1 pity=0 skillPoint+10 pulls=[[(1008, 1)]] continueAct=1 limitStop=False specialHero=0`（第 5 抽强制 5★ 英雄 8）→ 结果页（图 554/r2085 新英雄 8）；存档 `extroByPool.600={gainedOrange1,totalRecruitCnt5,sinceOrange0,sincePurple0,pityOrange0}`、英雄 15→16；552 池 600 `gained1/idx5/before0/next25` → 11:16:39 重登保持 → 恢复干净存档 11:17:00 重连。
- **边界**：池 pity 逐抽近似（抽到任何英雄重置）；10 连另保留自建 featured 保底（十连可能多于官方 2 张传奇）；池 19 十连当时仍给 featured 英雄 12（**R140 已修复**：改为累计每 10 抽必得史诗/传奇，见 §CS Round 140）；「每次/10次必赠史诗或传奇」未逐抽限制（仍可出技能卡/信物）；候选/未拥有优先/已有→信物自建。
- **下一批**：按官方「每次必赠史诗或传奇 / 10次必赠史诗或传奇」核对抽卡内容保底 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。



## CS. Round 140（2026-12-29）逐池 f39 规则表 + 池 19「10 次必赠史诗或传奇」（实机阈值−1）

- **规则表**：`server/hero_recruit_rules.json`（`_source`=f39 + 客户端页面逐池抽取）——600：每5次传奇、168h 自建；15/16：每5次传奇、120h；19：每10抽史诗/传奇、50抽特选、上限50、720h、特选 (40,48,58,7,23)。`hero_recruit.POOL_RULES` 加载并派生 `FIVE_PITY_LEGEND_POOLS=(15,16,600)`、`TEN_PITY_EPIC_POOLS=(19,)`、`RULE_POOL_IDS`、`NEWBIE_SPECIAL_*` 与 `POOL_DURATION_HOURS`。
- **实现**：5 抽传奇（600/15/16，R139）；规则表池不再叠加通用 5 抽；池 19 每满 10 抽强制 `_ensure_card(featured, allowed)` → 史诗/传奇英雄卡（未拥有优先；已有→信物），替代旧「10 连 featured 12」；第 50 抽特选后置覆盖末抽；`info.ten_epic` + 492 日志 `tenEpic/fiveLegend`。
- **单测（168→169 OK）**：`test_round140_pool_rules_and_thresholds`：规则表断言；19 十连第 1 抽技能 20053、第 10 抽 1012（`ten_epic=[9]`）；19 累计 9→五连第 1 抽 1012、第 5 抽技能 20053、total14/since0/pity0、再单抽 15→since1/pity1；15/16 pity=4→27/1027、1/1001、pity0、total5、552 分池；更新 `test_all_recruit_pools_and_milestone`。
- **实机（图 556–557；`analysis/r140_pool19_ten_pity_live_log.txt` 10 行）**：注入池 19 `{total9,since2,sinceP2,pity2,gained0,specialGranted false}`（+保留 201）→ 11:21:40 登录 552 池 19 `2/23、2/3、idx9`；新人特选页（图 556）→ 招募5次 → 确认 800 → 11:22:41 `492 body=16 38004001100220001804480008135000` → 日志 `spentGold=800 … newHeroes=[12] orange=1 pity=0 skillPoint+50 pulls=[[(1012,1)],[(20004,1)],[(20020,1)],[(20057,1)],[(20024,1)]] tenEpic=[0]` → 493(109B) → 552(9283B) → 结果页 5 张（图 557：萨拉丁 5★ 新 + 进裂/连击/谋略训练/怒不可遏）、技能点 +50、金币 999999219；存档 `extroByPool.19={gained1,total14,since0,sinceP0,pity0,specialGranted false}`；抽后 552 池 19 `0/25、0/5、gained1、idx14`；11:23:53 重登保持（552 9255B）；11:24:22 恢复干净档（552 8961B）。
- **扣费**：本次满 5 抽实扣 800（确认框 800，原始档 1000000019→999999219，日志 spentGold=800），无 396 差异；396 只出现在 R138 total=48 被上限截断为 2 抽（198×2）的场景。重登后原始档金币显示 999999999 系 `Player.__post_init__` 沙盒补足（非扣费差异）。
- **边界**：15/16 仅单测；5 抽（pity 逐抽、抽到英雄重置）与 10 抽（按池累计每满 10 抽）重置细则为按文本自建；池 19 页面只有「招募5次」→ 阈值−1 以五连执行（第 10 抽落本批第 1 张）；规则表池不再叠加通用保底（600/15/16 保留 10 连 featured）；池 19 全部已拥有时给 featured 信物而非英雄卡；其它池仍通用自建 5 抽/10 连；「每次普通招募必赠史诗或传奇」未逐抽限制。
- **下一批**：D9 招募豪礼 / D18b 英杰池 AOEPBIN 阻塞项（AtlasRewardData、CollectorHeroConfData 运行时内存/缓存）→ D10 心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）复核 → D13 悬项 → D15/D16。


## CS. Round 141（2026-12-29）官方英杰池 500 纠错/对齐（实机）+ AOEPBIN 阻塞复核

- **官方配置发现**：`pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin`（330行）row 500：`{1:500,2:8,8:{3:1,4:5,5:2055},11:1000,12:'传奇英杰',13:'每次普通招募获得10点技能点，并赠送随机英雄或技能',15:4997,16:26,18:10,19:'ui_n_menuhero',20:'legend',28:3,36:200,38:1,40:99999,50:1026}`；`HeroRecruitGeneralConfig_replace`（65535）57 行「传奇英杰」（heroId 1–56+154）。story-1004 replace（115行）无该行 → 此前“官方无 type=8 池”误判；该行无 f39。
- **实现**：`analysis/r141_patch_pool500_yingjie.py` 把官方 500 行原样并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin` 并删旧 700 行（119行/88664B/md5 9301dd1d5f3612e75751267a6407da42；改前备份 `analysis/_hotfix_before_r141_pool500.pbin`）；`hero_recruit.YINGJIE_POOL_ID=500`、`POOL_GROUP[500]=1026`（featured 26）、`POOL_NAMES[500]='传奇英杰'`、`POOL_COST_CFG[500]={'item':2055,'single':1,'five':5}`、`MISSING_GROUP_POOL_IDS` 700→500、`YINGJIE_HERO_IDS`=官方 57 名（前20实机枚举优先+其余37官方表序）。抽取/激活逻辑不变。
- **单测（169→170 OK）**：`test_yingjie_official_pool500_config_round141`：常量/57名单；热更表 row 500 逐字段（2=8、8={3:1,4:5,5:2055}、11=1000、12=传奇英杰、13原文、15=4997、16=26、18=10、19/20、28=3、36=200、38=1、40=99999、50=1026）且 700 已删、600/201保留；单抽池 500→女帝1015、2055 5→4、`is_collector_hero`+`attr_point=10`；1288/1481 含500不含700；1337 含 2000026/2000015；552 extroInfo 含500。旧 yingjie 测试的 note/列表/预览断言改为 500。
- **实机（图 558–559；`analysis/r141_pool500_live_log.txt` 22 行）**：恢复干净档+注入 2055×5 → 11:45:45 登录 552(8961B)+1379(73583B) → 设备 overlay md5 9301dd1d… 一致 → 重进招募 11:46:39 `1287`→`1288(315B)` → 左侧「传奇英杰 可招募 5」、选中页官方按钮「英杰招募 1（券）」、官方文案「每次传奇英杰招募必赠 传奇 英雄并激活该英雄的 传奇英杰状态」、右下「今日招募次数上限：200」（官方 f36=200）（图558/r2104）；券 0 时客户端弹「传奇英杰招募券不足」（r2103，未发 492）；11:47:38 `492 body=17 38004001100120001808480008f4035000` → 日志 `RecruitHero pool=500 x1 free=False spentSilver=0 spentGold=0 spentItem={'item_id': 2055, 'amount': 1} … newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154, 1)]] … limitStop=False specialHero=0` → 493(41B) `hex=001308ed0310162885d2a4ffab3430d0d2a4ffab340a0e0a05088209100110cbd2a4ffab34180a5001` → 552(9296B) → 新英雄/视频页「获得英雄陆逊 / 陆逊已激活传奇英杰状态 / 陆逊 5★ 英杰」（图559/r2106）。存档：`extroByPool.500={gained1,total1,since0,sinceP0,pity0}`、2055 5→4、英雄 15→16、陆逊 `is_collector_hero=true/attr_point=10/star5`、sp 1350→1360、金币不变；552 池 500 `0/25、0/5、gained1、idx1`（600 仍 fresh、201 保持 2/23）。11:48:19 重登保持（552 9265B、1379 73583B）；11:48:51 恢复干净档（15英雄/无2055/`extroByPool` 仅201/金币1000000019）。
- **AOEPBIN 复核（D9/D18b）**：`AtlasRewardData.pbin`(600B, md5 a261e725…) / `CollectorHeroConfData.pbin`(25215B, md5 803f3ab6…) 在 APK 与设备缓存完全一致，AOEPBIN/AES-256-GCM（64B 头：magic/ver/alg/keyId/plain len 520·25135/stored len 536·25151/salt 16B/保留8B）；密钥需官方登录服务器凭证经 `PbinKeyProvider.InstallServerToken` + `PbinKeyDerivation`（HKDF info `AOE-PBIN-SERVER-ROOT-v1`/`AOE-PBIN-AESGCM-v1`、23 int32 key material、`AOE-PBIN-AAD-v1`）派生；沙盒/APK/config/local-server/PlayerPrefs 均无凭证。Frida 17.17 attach pid 23683 扫描 rw- 12,869MB/5,063 区间：解密表头 `table_AtlasRewardData\n`/`table_CollectorHeroConfData\n`/`table_HeroSkillQualityConf\n` **0 命中**（仅 IL2CPP 类型名与 AOEPBIN 密文缓冲）；导出 1GB Lua 堆（mem23，base 0x4f14c000000）无 `showCfg` 明文行表；`Menu_HeroCollect` 显示数字全部来自服务端 `atlasTask.cur/num`（UI 不显示官方 num）；`CollectorHeroConfData` 字段（ResHero.pb CollectorHeroConf：id/portraitFrame/numProps/desc/itemId/portraitId/itemNum/cardId/skillPoints/effectIndex/videoPath/sortIndex/portraitEffect/isCollect/battleHeadFrame/headFrame）为殿堂/激活配置、不含英杰池规则。→ D9 官方阈值/奖励仍 ⚠️（自建 30137×1/30136×2 保持；本次点击奖励图标误触发 1466 领取 id=3，已恢复干净档）；D18b 官方池 id/名称/价格/封面/上限/57名单已对齐，概率/保底/优先顺序仍 ⚠️。证据 `analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md`、`r141_frida_scan.py`、`r141_memscan2/3.out`、`r141_maps.txt`、`mem23/arena.bin`（仅本地）。
- **边界**：官方 500 行无 f39 → 概率/保底/优先顺序自建；「今日上限 200」仅客户端展示、服务端未强制；依赖 1379 热更（story-1004 原表无 500 行；未修改客户端不会出现）；五连入口客户端隐藏仅单测；前 20 优先顺序自建；其余 37 英杰未逐一激活实机；D10/D13/D15/D16 本轮未推进。
- **下一批**：D9 官方奖励/阈值（AOEPBIN 保持 ⚠️）→ D10 心愿配置缺失（历史误判；R142 更正为配置存在、R144 已接入）复核 → D13 悬项（1031/244、属性点 +0/+20）→ D15/D16 天赋装备；英杰每日上限 200 服务端强制（可选）。


## CS. Round 142（2026-12-29）官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）**（R144 已接入心愿，见 §CS Round 144）**

- **规则表**：`server/hero_recruit_rules.json` 新增顶层 `daily_limits: {"500": {"daily_limit": 200, "source": "story-65535 HeroRecruitGeneralPool_replace row 500 f36=200；客户端传奇英杰页显示“今日招募次数上限：200”", "rule": "每自然日（本地日期）最多招募 200 次；达上限拒绝（RECRUIT_LIMIT，不抽不扣）；超出余量按余量执行；跨日归零"}}`；`hero_recruit.DAILY_LIMITS` 派生（缺表回退 `{500: 200}`）。
- **实现**：`hero_recruit` 新增 `_today_key/daily_limit_state/_set_daily_limit_count` 与 `recruit_hero` 每日上限块（池 19 上限块之后、英杰券预检之前）：状态 `hero_recruit.dailyLimitCounts[str(pool)]={date,count}` 随存档持久化、本地日期变化自动归零；`remain<=0` → 493 error `RECRUIT_LIMIT`（不抽不扣）；`count>remain` → 截断为余量（`daily_limit_stopped=True`）；抽后 `count += 实际次数`，并令 `poolDaily[500]` 同步为当日计数（552 `recruitLimit.dailyRecruitTimes` 对齐；`durationToFresh` 仍到次日零点）；info 增 `daily_limit_stopped/daily_limit/daily_used`；492 日志尾部增 `dailyStop=%s dailyUsed=%d dailyLimit=%d`。
- **单测（170→171 OK）**：`test_yingjie_daily_limit_200_round142`：规则/跨日 state；A 当日 199→单抽第 200 次成功（count=200、2055 1000→999、女帝15、552 dailyRecruitTimes=200、存档保持）→ 再抽 `RECRUIT_LIMIT`（券/英雄/计数/池累计不变）；B 当日 198+五连 5 券→余量 2 只抽 2（`recruit pool=500 x2`）、扣 2 券（5→3）、英雄 15/154、count=200、再抽 RECRUIT_LIMIT；C 跨日昨天 200→今天单抽成功 count=1、券 5→4，池 500 满 200 时池 600 单抽仍成功。
- **实机（图 560–562；`analysis/r142_yingjie_daily_live_log.txt` 13 行）**：干净档 `_save_before_r142_yingjie_daily.json` + `items["2055"]=5` + `dailyLimitCounts.500={"date":"2026-12-29","count":199}` → 11:52:53 登录 552(8968B)+1379(73583B) → 跳过缓存陆逊展示回传奇英杰页（图560/r2109：可招募5、今日上限200）→ 11:53:19 单抽（当日第200次）`492 body=17 38004001100120001808480008f4035000` → 日志 `RecruitHero pool=500 x1 … spentItem={'item_id': 2055, 'amount': 1} … newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154, 1)]] … tenEpic=[] fiveLegend=[] dailyStop=False dailyUsed=200 dailyLimit=200` → 493(41B)+552(9297B)；存档 `dailyLimitCounts.500={date:2026-12-29,count:200}`、`poolDaily.500=200`、2055 5→4、英雄 15→16、sp 1350→1360（图561/r2112：可招募4）→ 11:53:55 第201次客户端仍发 492 → `RecruitHero rejected pool=500 x0: RECRUIT_LIMIT` → 493(38B) `hex=002408ed0310241801220d524543525549545f4c494d49542894d3bbffab3430fbd3bbffab34` → 客户端通用弹窗「protoId: 492 errorCode: 1」（图562/r2113）→ 存档不变 → 11:54:23 重登保持（`dailyLimitCounts=200`、2055=4、英雄16、sp1360；552 `recruitLimit[500]` `dailyRecruitTimes=200/totalRecruitTimes=1/durationToFresh=43527`）→ 11:54:52 恢复干净档（15英雄/无154/无2055/无dailyLimitCounts/`extroByPool` 仅201/金币1000000019）。
- **D10 心愿配置复核（纠错，未实现；R144 已接入，见 §CS Round 144）**：`analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin`（1635B/26行；65535 版 4634B/81行）可读（表头 `WishRecruitControlConfig`）；story-1004 `HeroRecruitGeneralPool_replace`（115行）含 26 个心愿池行 id 319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549（与 Wish 表 id 一一对应；65535 池表反而不含）；样例 319 心愿招募 type=4 cost{1:15,3:198,4:928} f11=500 f15=96 f18=10 f20=wishstone f28=4 f36=200；322 周年心愿/326 开拓心愿/368 起航心愿/549 新服心愿 f11=250 f36=250；Wish 行 319 `{1:1,2:1,3:{1:1,2:160,3:10,4:1},4:[{1:48,2:2300222},{1:88,2:2300223},{1:148,2:2300224}],5:'0'}`，368 `…4:[{1:25,2:2300222},{1:50,2:2300223},{1:80,2:2300224}]`；协议 2199 `ChooseRecruitWish_C2S`/2205 `GetWishRecruitActiveReward_C2S`。当时本服 `POOL_GROUP` 未含 319..549、未消费 Wish 表/2199/2205 → **D10 心愿当时 ❌/未实现（R144 已接入，见 §CS Round 144）**；性质由“配置缺失”更正为“官方配置与池行存在（story-1004），当时本服尚未接入 26 个心愿池与选心愿/领奖流程（R144 已接入）”；R119 旧结论已补注更正。
- **边界**：英杰每日上限客户端未本地化错误文案（仅通用 `protoId: 492 errorCode: 1`），客户端「今日招募次数上限：200」为静态文案不显示已用/剩余；按本地日历日；五连客户端隐藏仅单测；f40=99999 总上限未强制（语义未定位）；跨日仅单测；心愿仅复核未实现，不冒充完成（R144 已接入，见 §CS Round 144）。（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149）
- **下一批**：D10 心愿池接入（26 个心愿池 + WishRecruitControlConfig 字段语义 + 2199/2205 + 实机）→ D9 官方奖励/阈值（AOEPBIN 保持 ⚠️）→ D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §CS Round 145）→ D15/D16 天赋装备。

## CS. Round 143（2026-12-29）清单/D18b 状态列与旧句修正 + D9 图鉴领奖奖励按图标旁证对齐（实机）

- **状态列修正**：D18 状态列「英杰池 700 为自建方案」→「英杰池=官方 500「传奇英杰」type=8、2055券 1/5、featured 赵云 26、57 英杰、每日上限 200 已服务端强制(R142；R141 时仅客户端展示)；概率/保底/优先顺序自建；700 已移除、依赖 1379 热更」；D18b 状态列「自建英杰池 700」→「英杰池=官方 500「传奇英杰」type=8、名称传奇英杰、2055券 1/5、featured 赵云 26、57 英杰、每日上限 200 已服务端强制(R142；R141 时仅客户端展示)；概率/保底/优先顺序自建；700 已移除、依赖 1379 热更」。D18/D18b 正文 R99 段与 D18b 自建池 700 描述改「历史；R141 已改官方 500」并补官方 500 事实。
- **旧句清理**：清单/README/update-record：`可见池 600/700`→`600/500（R141 前 700）`；`hotfix=replace+{201,202,203,700}`→`{201,202,203,500}`；`700 英杰招募官方无行（自建）`→`500 传奇英杰官方行在 story-65535（R141 已对齐；旧自建 700 已移除）`；`700 英杰招募：…`→`500 传奇英杰（R141 前自建 700；…每日上限 200 已服务端强制 R142…）`；R98/R99 历史段逐条加「历史/R141 已改官方 500」标记；d18 证据加顶部当前状态横幅、d8c/r133/r134/r136 证据同步修正；`patch_s1004_pool_yingjie.py` 保留 R141 取代横幅。保留的「官方无 type=8」仅为纠错语境（“此前误判”）。
- **D9 奖励图标旁证对齐**：官方图鉴豪礼行图标（金/紫“胡须头像币”，数量 1/2；r2097/r2124）与 ItemConfData **23002 通用传说信物**（q5，金，icon 23002）/ **23001 通用史诗信物**（q4，紫，icon 23001）背包图标一致（图 566/r2121、567/r2122）；原自建 30137 帝国金币/30136 霸主金币 图标（金卷纹/另一紫币）不匹配。`player_data.ATLAS_TASK_REWARDS` 改 `{1..10:[(23002,1)]},{13..19:[(23001,2)]}`；`test_hero_atlas_task_1466_grants_reward` 更新（id1→[(23002,1)]、新增 id13→[(23001,2)]；171 项 OK）。
- **实机（图 563–567；`analysis/r143_d9_reward_icon_live_log.txt` 12 行）**：进度豪礼页（图 563/r2124）→ 12:02:54 领取 id=3 `1466 body=2 0803` → 日志 `GrantAtlasReward id=3 granted=[{'id': 23002, 'n': 1}]` → 1467(31B) `hex=001308bb0b101c28f5c9dcffab3430aecadcffab340a080a0608dab3011001` → 弹窗金胡须头像币×1（图 564/r2125，与官方行图标一致）→ 12:03:09 领取 id=14 `1466 body=2 080e` → `GrantAtlasReward id=14 granted=[{'id': 23001, 'n': 2}]` → 1467(31B) `hex=001308bb0b102528b9bdddffab34308fbeddffab340a080a0608d9b3011002` → 弹窗紫胡须头像币×2（图 565/r2126）→ 存档 `hero_atlas_tasks` hasReward id1/2/3/13/14=true（id15=false）；items 23001 2→4、23002 1→2；旧 30136=2、30137=2 未动 → 12:03:38 重登保持（552 8981B；atlasTask id3/id14 hasReward=1、17 行；items 同值）→ 12:04:08 恢复干净档（15 英雄/无 23001/23002/30136=30137=2/claimed 仅 1,2,13/无 2055/金币 1000000019）。
- **边界**：奖励道具身份为**图标旁证**（非 AtlasRewardData 直读；官方 rewardId 数值仍未知）；档位阈值 num 仍自建 → **D9 官方对照仍 ⚠️**；本次实机在注入 23001/23002 的存档上验证增量（2→4、1→2），干净档从 0 起新增由逻辑/单测保证；背包图标对照图 566/567 为注入态（已恢复干净档）。R142 英杰每日上限 200 已完成（§CS Round 142），监督“下一批”项已实机。
- **下一批**：D10 心愿池接入（26 个心愿池 319..549 + WishRecruitControlConfig 字段语义 + 2199/2205 + 实机）；奖池推荐/复刻日历；D13 悬项（1031/244、属性点 +0/+20）；D15/D16 天赋装备。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）

## CS. Round 144（2026-12-29）D10 心愿招募接入：26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡（实机，175 项测试）

- **目标**：把 D10 心愿真正接入——① 26 个官方心愿池（319–549，story-1004 行，非自建 700 式替代）加入服务端池体系；② 解析 WishRecruitControlConfig/WishSelectPoolConfig 并接入 2199 选心愿、2205 领档位奖励、552/1288（wishControl/extroInfo/wishPoolRewardIdSet）；③ 实机看到/打开心愿池页签、选心愿、抽卡、领档位奖励并重登保持；④ 单测覆盖配置/选择/领取/重复/不足；字段语义不确定处标自建并保持官方对照 ⚠️。
- **官方配置（`analysis/r144_build_wish_config.py` → `server/wish_recruit.json` 160,430B）**：26 个心愿池行（`analysis/apk_story/s1004_HeroRecruitGeneralPool_replace.pbin`：319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549；f2=4、f8 价格、f12 名称、f15 sort、f18=10、f19=ui_n_menuhero、f20=wishstone（376 lottery02_qhtx1）、f28=4、f36 今日上限 200/250、f39 规则文本、f44=wishConfigIdx、f45-48=wishBgId*）；`s1004_WishRecruitControlConfig_replace.pbin` 26 行（wishId=1；slotInfo{slotId,guaranteedCount,wishPoolId,intoLimit}；activeRewardInfo{recruitCnt,rewardId}）；`analysis/story1004/WishSelectPoolConfig_replace.pbin` 27 行（26 个被引用，80 个去重候选：71 英雄 2000xxx + 9 技能 2020xxx；typeId 1=英雄/2=技能；候选元数据取 HeroRecruitGeneralConfig_replace 1004：2000058→1058 廉颇 hero58、2020072→20072 弱点进攻）；`RewardConfData_15/17` 奖励包：2300222/223/224→30092 限时卡池招募券×1/×3/×5；2300311/312→7003 帝国币×100、2300313→×200、2300326/327/328→×100；2500285→42123 30 天祥云祈愿头像框×1。26 池 f16/f50 成对缺省、f45-48 非空（CfgCheck 通过）；hotfix `HeroRecruitGeneralPool_replace.pbin`（119 行）已含 26 行的 f44-48/价格/名称等。
- **服务端**：`server/wish_recruit.py`（加载 JSON；wishState 持久化 `hero_recruit.wishState[poolId]`；`build_wish_control`：wishId=1、slots 按 slotId 升序全量、guaranteed=guaranteedCount、beforeGua、intoCount、isFinishWish、finishWishReward、activeRewarded packed；`choose_wish`（2199）；`claim_active_reward`（2205）；`wish_reward_id_set`=finishWishReward 汇总）；`hero_recruit.py`：WISH_POOL_IDS 并入 POOL_GROUP(25→51)/POOL_NAMES/POOL_COST_CFG/POOL_SKILL_POINTS/DISPLAY_POOL_IDS(20→46 条 field1)、`_draw_wish_one`（官方候选并集等概率）、`_wish_draw_batch`（逐抽积分/保底/提前完成/完成停分/多槽；跳过通用 5 抽/10 连保底）、493 field14 `wishSlotInfo`、`pool_preview_reward_ids` 心愿池=候选并集、返回 `wish`（日志 `wishGuaranteed/wishFinished/wishSlots`）；`player_data.py`：extroInfo field12 wishControl（51 池，未选也发 slots 全奖励 0）、heroRecruit field43 wishPoolRewardIdSet（packed；官方 552 样本语义）；`game_logic.py`：2199→2200+552、2205→552+2206{1:ItemArray}（错误 error_code=1）；492 日志追加 wish 字段。
- **字段语义（官方证据）**：`WhetherToDisplayWishPool` 仅判池行 f44；`GetWishCfgByPoolId` 用 extro.wishControl.wishId(1) 匹配 wishPool[].wishId；`GetWishConvertNum`/`GetWishGuaValue` 以 slotId 作数组下标（→ slots 稠密升序）；`guaranteed`=官方 guaranteedCount（48/48 槽与 f39 一致）；`beforeGua`=心愿积分（f39：每抽+1、高级招募 5 点；达阈值后下一抽必得；提前抽到同样完成；完成后不再加分）；`GetWishRewardState(poolId,index)` = `activeRewarded[activeRewardInfo[index].recruitCnt]==true`（activeRewarded 存已领阈值；官方 552 样本 [10,20]/[10,20,40]/[5,10,20]）；`2205 rewardIndex` 实为 recruitCnt 阈值（Menu L3623→L2711→L2711 调用；抓包 50/100/160 证实），1-based 序号仅作兼容；领奖条件 `extro.recruitIndex >= recruitCnt`（=该池累计招募，非顶层 totalRecruitCnt）；493 field14 用于 Popup 显示「心愿英雄/已实现/必得」（493 先于 552 到达，读上一份 extro + 本字段）；`wishPoolRewardIdSet` 官方样本=[2000038,2000040,2000163]=finishWishReward 汇总（已加载 Lua 不读）。
- **单测（171→175 OK）**：旧断言更新（1288 field1 20→46、552 extro/recruitLimit 25→51、POOL_GROUP/COST 25→51）；`WishRecruitRound144Tests`：`test_wish_pool_config_round144`（26 池/价格/配置/48 槽/80 候选/奖励包/1337 预览/1288 46 条/552 51 池/wishControl 默认槽）；`test_choose_recruit_wish_2199`（选/切换保留积分/清空/多槽 376/重登/非法 6 类/intoLimit=1 拒绝/330 intoLimit=2 重开）；`test_wish_draw_progress_and_guarantee_round144`（五连=5 分；**保底** beforeGua=158 → 5 连第 3 抽强制目标 + 493 field14；完成后停分；**提前完成**；未选不积分）；`test_wish_active_reward_2205`（首抽提前完成→wishPoolRewardIdSet=[2000083]；未达/非法/非心愿池拒绝；25/50/80 领 30092×1/×3/×5；重复拒绝；1-based 兼容；552 activeRewarded=[25,50,80]/field43 重登；539 20 档 7003×100、未选心愿→field43 空）。
- **实机（图 568–583；`analysis/r144_wish_live_log.txt` 127 行；logcat 摘录 `r144_wish_live_logcat.txt`）**：① 登录 12:17:42（1379 73,583B）；首次进招募页仍旧 6 池，退出重进（12:18:30 1287→1288 679B，46 条 field1）后出现 26 心愿池：起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…（图 568）→ 点 376（图 569）→ 心愿面板两槽 0/90、0/180、档位 50/100/160、上限 250（图 570）→「许下心愿」→ `Menu_ChooseWishHero`（官方 6 候选：荆轲/SP关羽/吕布/黄忠/张飞/张良；文案“更换后心愿值不清零”，图 571）→ 选荆轲+张良（图 572）→ 确定 `2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a` → 日志 `ChooseRecruitWish pool=376 changed=[{slot1,2000088,select},{slot2,2000059,select}]` → 2200（21B）+552；面板显示两英雄/概率提升/0/90、0/180（图 573）。② 注入 99103=200（注入态）重启重登保持选择（552 12,916B）。③ 12:20:58 首个五连：`RecruitHero pool=376 x5 spentItem={'99103',5} newHeroes=[88,37,81,70] pulls=[[1088 荆轲],[1037 吕布],[1081 黄忠],[19088 荆轲信物],[1070 SP关羽]] wishFinished=[1]`；槽1 isFinishWish=true intoCount=1 beforeGua=0 finishWishReward=2000088；槽2 beforeGua=5；493 114B（含 field14 `{1,2000088}`）+552 → 新英雄视频 → `PopupBox_HeroLotteryShowReward`：荆轲卡「心愿英雄」、右上 荆轲「已实现」+ 张良「心愿 5/180」（图 574）。④ 12:21:45 第 2 个五连：newHeroes=[53 张飞,59 张良]、pull4=1059 张良 → `wishFinished=[2]`；槽2 beforeGua=8 intoCount=1 finishWishReward=2000059；弹窗两者「已实现」、张良卡「心愿英雄」（图 575）。⑤ 12:22:12–12:23:08 再 8 个五连（共 10 个五连=50 抽；newHeroes=[]、wishFinished=[]；券 200→150；累计 50）→ 面板 50/160、50 档发光（图 576）→ `2205 body=5 08f8021032`（rewardIndex=50）→ 日志 `matched=recruitCnt rewardId=2300311 recruitCnt=50 total=50 granted=[{'id':7003,'n':100}] activeRewarded=[50]` → 2206 30B `…0a070a0508db361064` →「恭喜获得」帝国币×100（图 577）→ 确认后 50 档绿勾（图 578）。⑥ 抽到 100（券 100；7003=250）：`2205 08f8021064` → `rewardId=2300312 recruitCnt=100 total=100 granted=[7003×100] activeRewarded=[50,100]` → 2206 31B → 弹窗×100。⑦ 抽到 160（券 40；7003=350）：`2205 08f80210a001` → `rewardId=2300313 recruitCnt=160 total=160 granted=[7003×200] activeRewarded=[50,100,160]` → 2206 32B `…08db3610c801` → 弹窗×200（图 580）→ 三档全绿勾（图 581；7003=550）。⑧ 按官方 552 样本修正 wishPoolRewardIdSet 语义后重启重登（12:28:15；552 12,916B）：客户端 160/160、三档绿勾、两心愿 1/1 保持（图 582）；离线解码 552：wishControl wishId=1 activeRewarded=[50,100,160]；slot1 {2000088, g90, beforeGua0, intoCount1, isFinish1, finishWishReward2000088}；slot2 {2000059, g180, beforeGua8, intoCount1, isFinish1, finishWishReward2000059}；field43=[2000088,2000059]。⑨ 恢复干净档（`analysis/_save_before_r144_wish.json`）重登（12:29:03；552 11,078B）：15 英雄/sp 1350/7003=150/无 99103/无 wishState；面板 0/90、0/180、0/160、许下心愿（图 583）。存档对账：干净→实机后：英雄 15→21（+88/37/81/70/53/59）；sp 1350→2950（+160×10）；7003 150→550（+100+100+200）；99103 无→40（注入 200−160）；376 累计 0→160。
- **边界（官方对照 ⚠️）**：① 官方“概率逐步提升”曲线未找到→候选等概率（自建）；② intoCount/isFinishWish/addTimeSec/finishWishReward 写入时机自建；③ 赛季池（351/361/367/373/385）跨赛季清空积分/每赛季 2 英雄/每英雄 1 次未实现；④ 保底强制路径（单测 beforeGua=158 第 3 抽强制）、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；⑤ 实机仅 376（其余 25 池配置+单测）；⑥ resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用（rareId 实测非固有稀有度）；⑦ wishPoolRewardIdSet 客户端不读（按官方 552 样本语义）；⑧ 7003 为道具入包（未自动转货币）；⑨ 客户端 Popup 仅处理槽 1/2；⑩ 1379 热更在登录后到达：首次进招募页可能仍旧池列表，退出重进（再次 1287）后显示 26 心愿池（实机观察）。（**R146 更新**：保底强制/330 intoLimit=2/539 三槽已实机 ✅；③ 跨赛季已实现并实机（官方对照 ⚠️）；7003 已核对为道具→178 使用转帝国币；2500285 228 档、高级招募心愿池、resWishVersion 仍未实机/未发；概率曲线仍自建；详见 §CS Round 146）
- **证据**：`analysis/r144_wish_integration_evidence.md`、`r144_wish_research_a.md`（89KB）、`r144_wish_research_b.md`、`r144_wish_data.json`、`r144_build_wish_config.py`、`r144_wish_live_log.txt`（127 行）、`r144_wish_live_logcat.txt`、`_save_before_r144_wish.json`、`_save_after_r144_wish_live.json`；图 568–583；`server/wish_recruit.py`、`server/wish_recruit.json`、`server/hero_recruit.py`、`server/player_data.py`、`server/game_logic.py`、`server/tests/test_protocol.py`、`analysis/mem_lua.py`。
- **下一批**：D9 官方阈值（AOEPBIN 保持 ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20；R145：属性点已解决、入口仍无，见 §CS Round 145）→ D15/D16 天赋装备 → 奖池推荐/复刻日历；心愿后续：概率提升曲线/赛季跨赛季规则/330 技能心愿与 539 三槽实机、其余 25 池抽卡抽查。

## CS. Round 145（2026-12-29）D13 悬项：升星属性点 +0/+20 解决并实机对齐（4★ +20）+ 1031/244 入口复核（负结果，176 项测试）

- **目标**：D13 悬项「1031/244 入口、属性点 +0/+20」——定位并解决升星属性点差异；复核 1031（HeroSurmount）/244（ComposeHero）/490 入口。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **属性点结论（已解决，实机 ✅ / 官方对照 ⚠️）**：官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；由客户端运行时读数闭合 `StarConfig.giveAttrPoint`：**仅 4★=20，其余 0**（进阶面板预览：目标 4★“属性点 +20”r2169、目标 5★“+0”r2173/R87；成功弹窗在 R88 `[552,247]` 修复后读当前新阶：3★→4★ **+20** r2170、4★→5★ **+0** r2174；R86/R88 的 +0 为当时 `[247,552]` 读旧阶 3=0 所致）。**+0/+20 不是服务端字段缺失，但服务端此前未发放 giveAttrPoint**；R145 起升到 4★ 发放 `attr_point +20`。
- **服务端**：`player_data.HERO_STAR_ATTR_POINTS={4:20}`、`_grant_star_attr_points(hero, aim)`（`attr_point += gain`；`attr_point_from_star += gain` 记录来源）；`star_up_hero`（246）与 `surmount_hero`（1031）调用；`one_key_star_up`（490）与 `one_click_level_up`（4739）逐级复用 `star_up_hero` 自动生效；`info` 追加 `attrPointGain/attrPoint`；`game_logic` 246 日志追加 `attrPointGain=%d attrPoint=%d`。未改 `hero_attr_pool`/加点/洗点逻辑；初始/旧档 4★+ 不追溯。
- **单测（175→176 OK）**：`Round145StarAttrPointTests.test_star_up_attr_point_round145`——A 246 腓力四世 3★→4★ attr 10→30、from_star 20、存档/属性池；4★→5★ 不变；B 艳后 2★→3★ 不变、3★→4★ →30；C 1031 3★→4★ +20；D 490 3★→4★ +20；E 4739 3★→4★ +20 + 失败预校验 `SACRED_NOT_ENOUGH` 不扣不发；F 直接 info（star_up/surmount/one_key）与初始 5★/4★ 不追溯（attr 20/20）。
- **实机（图 584–597；`analysis/r145_attr_point_live_log.txt` 14 行）**：① 干净档 `_save_before_r145_attr.json`（15 英雄/22 道具；艳后 3★ Lv10 attr_point 10）→ 注入 `19004=4`（注入态）→ 12:39:55 重登（552 11,086B）。② 艳后 3★：英雄面板 3 红星/战力 3570（图 587）；加点面板 **剩余可分配点数 10**（图 588）；进阶层四阶“艳后属性点 +20/需求 4/2”（图 589）。③ 12:40:56 `246 body=4 08041004` → `HeroStarUp hero=4 star=3->4 item=19004 cost=2 used=[(19004, 2)] left=2 attrPointGain=20 attrPoint=30` → 552(11,096B)+247 → 弹窗「进阶成功」**艳后属性点 +20**、战力 3710（图 590）→ 4★ 面板（图 591）→ 加点 **30**（图 592）。④ 五阶预览 “+0/需求 2/2”（图 593）→ 12:41:51 `246 body=4 08041005` → `HeroStarUp hero=4 star=4->5 ... left=0 attrPointGain=0 attrPoint=30` → 552(11,088B)+247 → 弹窗 **+0**、战力 3850（图 594）→ 5★ 加点仍 **30**（图 595）。⑤ 12:42:35 重登：552 11,088B、hero4 `attrPoint(22)=30`、加点 30、战力 3850 保持（图 596）；存档 `star_level=5, attr_point=30, attr_point_from_star=20, cost_sacred={19004:4}`。⑥ 12:43:15 恢复干净档重登：15 英雄/无 19004、艳后 3★ attr 10、加点 **10**、战力 3570（图 597）。
- **1031/244 入口复核（负结果，更新证据；图 584–586）**：5★ 曹操（满阶）→ `Menu_HeroUpStarN` 五阶全金、“曹操属性点 +0”、底部仅「已进阶」，无升红/突破/一键升星（r2161）；背包“全部”选英雄卡 1011 布狄卡（type=72）仅立绘+说明“获得后，将解锁英雄布狄卡…”，无「使用」（r2163）；“信物”页选芈月将印 27052（type=206）说明“仅能用于英雄进阶”，无「使用」/进阶按钮（r2165）；`mem23/arena.bin` 扫描：`RequestComposeHero` 仅 `0x2e34688`、`RequestHeroSurmount` 仅 `0x2e34808`（均 HeroNet 方法名表），无已加载调用方；`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 仅 UIName 元数据（未加载）；APK `cfg` 无 Surmount 配置表；TextClient 无“升红/超越”按钮文案；前轮已排除背包/英雄列表/长按/传奇殿堂/筛选等（R128）。结论：当前客户端可见 UI 不暴露 1031/244/490 入口；协议/服务端/单测保留，不伪造入口 → **D13 仍 ⚠️**。（历史记录；R145：属性点已解决、入口仍无，见 §141/§CS Round 145/§116）
- **边界（如实）**：① `giveAttrPoint` 非官方表直读（AOEPBIN），由客户端 UI 运行时读数还原（4★=20、2/3/5★=0），无官方升星抓包 → 官方对照 ⚠️；② 初始/旧档 4★+ 不追溯（默认孙武5★ attr20、曹操4★ attr20、腓力四世3★ attr10、艳后2★ attr10；`test_hero_attr_points` 保持 [20,20,10,10]）；仅 R145 起 4★ 升星发放；③ `attr_point_from_star` 为本服新增来源记录字段（客户端不读）；④ 19004×4 为测试注入态（已恢复干净档）；⑤ 1031/244/490 入口无；服务端规则沿用 R127/R128 自建、仅单测。
- **证据/文档**：`analysis/r145_d13_attr_point_and_entry_evidence.md`、`r145_attr_point_live_log.txt`（14 行）、`_save_before_r145_attr.json`、`_save_after_r145_attr_live.json`、图 584–597；`server/player_data.py`、`server/game_logic.py`、`server/tests/test_protocol.py`；清单 D13/§CS Round 145、README §116、update-record §141。
- **下一批**：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续（概率提升曲线/赛季跨赛季规则/330 与 539 实机）。

## CS. Round 146（2026-12-29）：D10 心愿剩余——保底强制/539 三槽/330 intoLimit=2 实机 + 赛季跨赛季规则（实现+实机）+ 7003 道具→货币核对（177 项测试）

- **目标**：收口 R144 心愿剩余高优项：保底强制路径、330 技能心愿 intoLimit=2 重开、539 三槽、赛季池（351/361/367/373/385）跨赛季规则；核对 7003 道具→货币与顶栏；复核概率提升曲线未用字段。
- **服务端实现**：`server/wish_recruit.py`：`SEASON_WISH_POOLS=(351,361,367,373,385)`、`SEASON_HEROES_MAX=2`、`current_season_id()`（env > `server/wish_season.json` > `"10087"`）、`ensure_wish_season(rec)`、`mark_wish_finished`；进入新赛季清空 5 池 wishState/extroByPool/poolDaily/poolTotal、`obtained=[]`、保留 `everObtained`、重算 `wishPoolRewardIdSet`；`choose_wish` 赛季池 `WISH_SEASON_HERO_USED`/`WISH_SEASON_LIMIT`（`WISH_CONVERT_MAX` 保持）。`server/hero_recruit.py` 完成位记录 `wishSeason`。`server/player_data.py` 552 首包前 ensure。`server/wish_season.json` 默认 10087。官方对照 ⚠️（f39 文本依据；官方赛季切换协议/抓包未取得，赛季标识与滚动为自建）。
- **单测（176→177 OK）**：`Round146WishSeasonTests.test_season_wish_cross_season_rules_round146`（367 两槽完成→obtained/everObtained；everObtained 拒绝；每赛季 2 英雄 `WISH_SEASON_LIMIT`；非赛季 376 不受影响；env 10088 清空 5 池/保留 376/552 首包默认；新赛季再选/完成/上限/重登；`wishPoolRewardIdSet` 重算）。
- **实机（12:48–13:11；图 598–628；`analysis/r146_wish_remaining_live_log.txt` 78 行）**：
  - **539 三槽+保底强制（图 598–604）**：三槽 0/50、0/200、0/100；2199 选芈月 2000052/嬴政 2000079/陆逊 2000154；注入 slot1=49→第 1 抽 50/50「下抽必得」`pulls=[[(1162,1)]]`→第 2 抽 `pulls=[[(19052,1)]]`、`wishGuaranteed=[1] wishFinished=[1]`、beforeGua=50/intoCount=1/isFinishWish=true/finishWishReward=2000052；4 个五连共 22 抽：嬴政（`wishFinished=[2]`）、陆逊（`[3]`）提前完成，三心愿 1/1、招募 22/80。
  - **7003（图 605–607）**：2205 领 20 档→`granted=[{'id':7003,'n':100}]`、items[7003] 150→250、coins[15] 1000013746 不变；背包 178 使用 86 个→items 164、coins[15]→1000013832、顶栏同步 → **7003 道具入包、使用后转帝国币**。
  - **373 跨赛季（图 608–615）**：0/25、0/50、0/40；曹操 2000018+吕布 2000037；注入 24→第 1 抽 25/25→第 2 抽 `pulls=[[(19018,1)]]`、`wishGuaranteed=[1]`、finishWishReward=2000018；`wishSeason={10087, obtained:[2000018], everObtained:[2000018]}`；`wish_season.json`→10088 重启重登 → 373 0/25、0/50、0/40、两槽空；再选曹操→`WISH_SEASON_HERO_USED`（2200 46B，客户端 `protoId: 2199 errorCode: 1`）；改选屋大维 2000034 成功、`wishSeason={10088, obtained:[], everObtained:[2000018]}`；539 状态保留（activeRewarded [20]/三槽完成/total 22/7003 164/coins[15] 1000013832）；恢复 10087+干净档。
  - **330 技能心愿（图 616–628）**：0/60、心愿实现次数 0/2、档位 40/80/120、0/120；9 技能候选；选沉默誓言 2020012；注入 59→60/60「下抽必得」→第 2 抽 `pulls=[[(20012,1)]]`、`wishGuaranteed=[1]`、intoCount=1、1/2；2199 选波澜攻势 2020079→`action='reopen'`、beforeGua=0、intoCount=1、0/60；再注入 59→第 3 抽普通 20012、第 4 抽保底 `pulls=[[(20079,1)]]`、intoCount=2、2/2、4/120；2/2 后无「下抽必得」；点已实现卡片客户端 `Menu_ChooseWishHero.lua:1151 selectWishPoolCfg nil` 空选愿页未发 2199；注入 intoCount=2/rewardId=0 显示「心愿已实现」无许愿入口 → `WISH_CONVERT_MAX` 仍仅单测。
- **概率曲线/未用字段（负结果，⚠️ 自建）**：1004 26 池 `guaCntFluctuation` 全缺省/0；65535 `WishRecruitControlConfig` 81 行非 0 仅 14 行（IDs 10004+，不含 319..549）；65535 `WishSelectPoolConfig` 72 行 `rareId` {3:38,2:1474,1:318}、`needRedDot` 全=1、我方仅用 wishPoolId {10,11,86,89,90,91,92}；mem23 扫描仅元数据（guaCntFluctuation 1、rareId 1、needRedDot 0），无 Lua 读取 → 概率提升曲线仍不可还原；`resWishVersion(39)` 未发。
- **边界（如实）**：官方对照 ⚠️（赛季协议未取得/配置模拟、概率曲线自建、resWishVersion 未发、rareId/needRedDot/guaCntFluctuation 未用）；`WISH_CONVERT_MAX`、`WISH_SEASON_LIMIT` 兜底、2500285 228 档、高级招募(928)心愿池抽卡、其余 22 池仅配置/单测；实机覆盖 376/539/373/330；beforeGua 注入态已恢复；330 客户端卡片点击 Lua 边界；重启金币沙盒补足（999999999）。
- **证据/文档**：`analysis/r146_wish_remaining_evidence.md`、`analysis/r146_wish_remaining_live_log.txt`、`_save_before_r146_wish.json`、`_save_after_r146_wish_live.json`、`_save_after_r146_season_10088.json`、图 598–628；清单 D10/本 §CS Round 146、README §117、update-record §142。
- **下一批**：D15/D16 天赋装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募路径、官方概率提升曲线。

## CS. Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（179 项测试）

- **目标**：按监督批次勘查 D15/D16（`HeroTalentConfData` 可读性/入口）并落地可做项；不伪造。
- **入口与 UI 数据（实机）**：英雄页「尚无天赋」→ `Menu_HeroTalentMain` 8 节点 I–VIII（锁）+ `PopupBox_HeroTalentDetail`；「激活」→ `Menu_HeroTalentActive`（信物背包/一键放入/激活）→ `PopupBox_HeroTalentActiveSuccess`。8 节点（talentId 1..8）：I 统兵之才(Lv15/紫×2)/II 技能修行(Lv20/前置I/橙×2)/III 谋略专精(Lv25/前置II/紫×5)/IV 合众之力(Lv30/前置III/紫×10)/V 统军战策(Lv35/前置IV/紫×10)/VI 兵法秘要(Lv40/前置V/紫×10)/VII 谋守双绝(Lv43/前置VI/紫×10)/VIII 铁壁防线(Lv45/前置VII/橙×4)（图 633–640）。描述随英雄不同：腓力四世 V=“固有主动技能发动概率提升2.5%”（r2266），曹操 V=“每隔9秒随机获得减伤…”；`hero_talent.json` 以 overrides 支持。信物候选=官方 ItemConfData type 77/78（紫=品质4、橙=品质5；将印 27052 不在列表，r2252a）。
- **协议/抓包**：`1213 ActivateHeroTalent_C2S {1:heroId, 2:talentId, 3:repeated ItemInfo, 4:traitId}` → 1214 空包 + 552；实机：腓力 I `100108101a0608d9b3011002`、II `100208101a0608dab3011002`、III `2082c712100308101a0608d9b3011005`（traitId=304002）、IV `100408101a0608d9b301100a`；曹操 I–VIII 全激活（trait：III=304002、V=305008、VI=306003、VII=307001、VIII=308001；VII items=[[19201,4],[23001,6]]）；552 `proto_Hero.talent(18)`。`837 HeroTalentUp` 无 UI 入口；服务端显式 `838 TALENT_UP_NOT_SUPPORTED`。
- **服务端**：`hero_talent.py`/`hero_talent.json`/`talent_tokens.json`（161 信物）/`talent_traits.json`（25 trait）；`game_logic` 1213（12 类错误码）/837；`player_data` talent(18)/4018、属性（III 谋略+20、VII 谋略/守备+13）、`equip_skill_slots`（槽1 等级≥5；槽2 等级≥20+天赋 II+固有技能 Lv≥10）。
- **单测（177→179 OK）**：`Round147HeroTalentTests` 2 项（8 节点链式激活/混合信物/trait/552/属性/战力/1018 三条件门控/837 拒绝/他英雄独立/重登；全部拒绝路径不部分写入）。
- **实机（13:29–13:42；图 629–662；`analysis/r147_hero_talent_live_log.txt` 315 行）**：注入态腓力/曹操 45 级+紫橙信物。腓力 I–IV → 谋略 252.90→272.90、横幅「IV 英雄天赋」、装配避芒击惰 200065（1018 slot=0）；曹操 I–VIII → 守备 313.50→326.50、谋略 256.50→289.50、战力 9975→10435（r2283 弹窗 10435）、横幅「VIII 英雄天赋」、树 8 节点全金「已激活」；重登保持（552 10994B；r2289/r2290）；信物 23001 60→0/19201 30→26/23002 12→4，将印未动；恢复干净档（r2292/r2294）。
- **技能槽位**：`PopupBox_ItemGetWay`「解锁技能槽位」三条件——等级 20（已达成）/固有技能 Lv10（未达成→前往）/激活天赋II阶（已达成，r2271）；注入固有技能 200060 Lv10（552 skill7/skill13 已核对）后客户端仍显示未达成 → 口径未明，**第二装配槽实机装配未闭环**；服务端按三条件实现+单测。
- **D16 勘查（未实现，❌ 保持）**：HeroWeaponConf 8559B 等 13 表可读；协议已列（2545/2595/2603/2605/2628/2630/2660–2669、3663–3701/3901/4017、2964–2971、1382/1383/1398/1399、2816/2817、5294–5297/5377/5378、5951–5953）；英雄页右上双剑=兵种专精 tooltip（r2293），未找到武器/装备入口。（历史记录；R148：铁匠铺入口/资源已通、D16 仍待实现，见 §CS Round 148）（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149）
- **边界（如实）**：官方对照 ⚠️（AOEPBIN；节点数据=UI 原文；trait 选择/1215 未实现；I/IV/V/VI/VIII 无战斗/加成模型仅存状态）；实机覆盖曹操 8/8、腓力 4/8，其它英雄未逐一点击；第二装配槽 1018 slot=1 仅单测；天赋核心/重置/觉醒未实现；注入态已恢复。干净档重登后曾残留 Menu_HeroTalentMain 栈（r2291，客户端缓存显示），返回即正常。
- **证据/文档**：`analysis/r147_hero_talent_evidence.md`、`analysis/r147_hero_talent_live_log.txt`、`_save_before_r147_talent.json`、`_save_after_r147_talent_live.json`、图 629–662；清单 D15/D16/本 §CS Round 147、README §118、update-record §143。
- **下一批**：D16 武器/装备（先定位入口；2628/2630 + 552 字段或 2964–2971）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余；D15 后续：天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径。

## CS. Round 148（2026-12-29）：D16 装备/锻造——铁匠铺入口/资源补齐（3D 场景实机）+ 表/协议勘查 + 1288/552/热更表武器池（装备锻造 UI 未闭环，180 项测试）（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149）

- **目标**：按监督批次主攻 D16；定位入口与官方表/协议，能闭环的做实机，不伪造。
- **入口/资源（实机，图 663–667）**：主城展开菜单「铁匠铺」（(1557,573)）→ `Menu_EquipageIronShop`；建筑 239=铁匠铺。补推 **Puffer-4**（267 文件 151MB；`bundle/scenes/blacksmith_shop` 170 文件）、puffer0 `characters/a/object`（60 文件，含 `p_ao_nc_weapon_jwys.prefab`）、puffer1 `characters/a/soldier`（403 文件）+ `ui/atlas/{module,puffer}`（1429 文件）→ chown u0_a51/chmod a+rX + 删 `DynamicResIndexCache.txt` 重建 + 冷启动 → 铁匠铺 3D 场景与「装备锻造」渲染正常（r2316）。`adb push dir remote/` 平铺内容，已 mv 归位（soldier→`characters/a/soldier`；atlas→`module/`、`puffer/`）。
- **官方表/协议勘查**：`HeroArmsConf` 61 行（200000+ 竹节弓/乌金枪/精铁剑…；f2 兵种、f6/f7 材料 25034/25035、f9 品质、f22 精炼组、f23/f24 名/描述、f16 属性）、`HeroArmsMiscConf`、`ArmsRefiningConfig` 59 行、`HeroWeaponConf` 32 行、`HeroWeaponBlueprintConf` 4、`HeroWeaponFetterConf` 17、`HeroWeaponPropConf` 36、`HeroWeaponRefineLevelConf` 17、`HeroWeaponTalentConf` 8、`HeroWeaponTalentMatchingDegreeConf` 8、`WeaponRecruitRewardData` 18、`WeaponRecruitGiftData` 3、`WeaponLuckyModeConf` 2、`WeaponBuildViewConf` 5（可读）；`GeneralLotteryPoolConf/Control`、`LotteryMiscConf`、`OnlineLotteryConfData`（AOEPBIN）。装备锻造池=65535 `HeroRecruitGeneralPool` **10001–10019**（type20 常驻 10001 善工利器/10002 大匠用材；type21 限时 10003 断玉熔金…10019 坐钓龙泉；198/928）。协议：`492` 武器扩展 11–16；`2628/2630/2660`、`2545/2595/2603/2605`、`2662–2669`、`2964–2971`、`1382/1383/1398/1399`、`2816/2817`、`5294–5297/5377/5378`、`5951–5953`；`1288 field9/10`；`552 heroRecruit 44/45/48`、`userAttr.heroArmsInfo(190)`、`heroWeaponInfo(152)`、`proto_Hero 48/55/57`。
- **服务端（R148）**：`r148_build_hotfix_pool.py` 将 10001–10019 原始行并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119→138；原 26 心愿池/row500 保留；备份 `.r147.bak`；1379 79228B 实机推送）；`1288` field9（10001/10002 isNeverEnd=1）+ field10（10003–10019，时间自建 ⚠️）；`552` field44（19 条，随 `hero_recruit.weaponRecruit`）/45/48；field1 保持 46（试加 19 条 46→65 且无效已回退）。
- **单测（179→180 OK）**：`Round148WeaponEquipPoolTests.test_equip_pool_hotfix_and_1288_552_fields_round148`。
- **未闭环（如实）**：`Menu_EquipageMakeLottery`（装备锻造）仍报 `拉取奖池 服务器下发数据为空` 自关（图 666/r2322）；补 1288/552/热更表后仍未解决 → 奖池数据源未完全定位（`GeneralLotteryPoolConf` AOEPBIN / 另一活动奖池；`modbundle_weapon.tba` 混淆字节码）。未实现：492 锻造抽卡/装备背包/装备/精炼/符文石/重置/分解/武器天赋/武器招募/坐骑/皮肤/觉醒/神兵 → D16 保持 ❌/⚠️，无假按钮/假成功。（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149）
- **边界**：资源变更仅模拟器 IFS、未改仓库 APK/Puffer 源、未触碰官方包；旧 MakeLottery 实例 OnUpdate 刷屏为客户端自关未销毁边界；未注入/未改玩家存档（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit）。（历史记录；R149：装备锻造已实机闭环，见 §CS Round 149）
- **证据/文档**：`analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`（117 行）、`r148_equip_weapon_live_logcat.txt`（40 行）、`r148_build_hotfix_pool.py`、`r148_HeroRecruitGeneralPool_replace.r147.bak`、图 663–667；清单 D16/本 §CS Round 148、README §119、update-record §144。
- **下一批**：D16 续（定位装备锻造奖池数据源；或先做 heroWeaponInfo(152)+2628/2630 装备/卸下与装备列表）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。

## CS. Round 149（2026-12-29）：D16 装备锻造实机闭环——装备锻造 UI 打开 + 492 武器池锻造（秘银/白云母 → 官方装备集 → heroArmsInfo(190) → 装备列表已拥有，184 项测试）

- **目标**：续 R148 D16；把装备锻造从“开页报奖池为空自关”推进到实机可锻造/入包/查看/持久化。
- **根因链**：① 1379 热更表（138 行含 10001–10019）需**客户端冷启动**才生效；② 1288 `WeaponRookiePoolInfo` field9/10 的 `openTimeSpePoint(3)/durationTime(4)` 须为**秒/小时**（R148 毫秒/秒 → 客户端判全池未开放 → 拉取奖池为空自关）；③ 552 需 `heroArmsInfo(190)`+`heroWeaponInfo(152)`；④ **field1 不可混入武器池**（46→65 会污染英雄招募页：页签全变坐钓龙泉/副标题错乱/背景空白，r2363→已回退，r2365 恢复、r2368 装备锻造仍可开）。
- **材料**：`CT_WeaponRecruitCoin=35`/`CT_WeaponRecruitCommonCoin=36` 非材料（注入后仍 0/0）；`ItemConfData` **25031 秘银 / 25032 白云母**（type198，“锻造装备的材料之一”）；`HeroArmsMiscConf` f43 总材料 10。注入 500/500 → 顶栏 500/500（r2337）。
- **协议/流程**：点「锻造」发 **492** 33 字节 `100158004004181462100a06100508c8c3010a06100508c7c30108914e68003800` = `{1:10001,2:1,3:20,7:0,8:4,11:0,12:[{1:25032,2:5},{1:25031,2:5}],13:0}`；装备锻造→打铁过场→`Menu_EquipageMakeSucc` 锻造台（可再次锻造）→顶栏 500→495→490；装备列表 `Menu_Equipage` 显示已拥有，跨冷启动重登保留。
- **官方奖池**（`analysis/r149_build_equip_pools.py` → `server/equip_forge_pools.json`）：10001 善工利器/10002 大匠用材 type20，f76 材料 25031/25032 总 10 单种≤50，f78 六件 q4（200050 百里剑/200051 太阿剑/200052 凌天凤冠/200053 六韬讲义/200055 徐氏残虹/200056 丈八蛇矛辟岳）；10003–10019 type21 限时 f78 空（装备集 AOEPBIN）；f8 `{1:15,3:198,4:928}` 实机未扣银币。
- **服务端（R149）**：`server/equip_forge.py`（校验/扣材料/等概率随机/写 `p.hero_arms`/更新 weaponRecruit 状态/493 body；7 种错误不扣）；`player_data` Player 新字段 `hero_arms`/`arms_next_uid` + `_hero_arms_info(190)`（cleared + 装备实例）；`game_logic` 492 路由（成功 493+552、失败 493 error 不存盘）；`hero_recruit` field9/10 秒/小时、field1=46。
- **单测（180→184 OK）**：`Round149EquipForgeTests` 4 项（池配置/成功闭环+552+存盘重登/第二件+配比/7 种拒绝）；`Round148WeaponEquipPoolTests` 更新 field9/10 断言与 field1 教训；`run-tests.cmd` All tests passed。
- **规则缺口/未完成（如实）**：逐件概率/保底/命定/幸运值（AOEPBIN → 自建等概率 ⚠️）；限时池 10003–10019 → `LIMITED_POOL_NOT_RESTORED` 拒绝不扣；打铁学徒礼盒 0/20 界面变化未验证到（552 44/45/48 已发并持久化，gift=total%20 自建）；锻造工艺（快速锻造/自动分解稀有碎片/锻造五次，r2359）未实现；装备穿戴/精炼/符文石/重置/分解/拓印/雕纹/神兵/坐骑/皮肤/觉醒/将印未实现；`Menu_EquipageMakeSucc` 无独立“获得装备”卡片（以 552 190+装备列表体现）。D16 记 ⚠️ 部分闭环。（历史记录；R150：锻造工艺 x5/快速/自动分解已实机+服务端，见 §CS Round 150）（历史记录；R151：真正穿戴/分解/重置协议为 Arms 族 3620/3618/3659/3655，穿戴入口仍未定位，见 §CS Round 151）
- **边界**：测试期注入 25031/25032=500 等（含 R148 遗留与误走普通招募的 198×3 银币/22065/22068）；**已恢复** `analysis/_save_before_r149_equip.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins 35/36，wish_season=10087；r2369/r2370）。后台 adb，未触碰官方包；资源仅模拟器 IFS。logcat 被 1879/性能日志冲刷，14:12–14:38 客户端行未全量落盘。
- **证据/文档**：`analysis/r149_equip_forge_evidence.md`、`r149_equip_forge_live_log.txt`（174 行）、`r149_equip_forge_live_logcat.txt`（6 行）、`r149_build_equip_pools.py`、`r149_update_docs.py`、图 668–680；清单 D16/本 §CS Round 149、README §120、update-record §145。
- **下一批**：D16 续（装备穿戴/卸下 2966/2968、精炼、符文石合成、重置/分解、锻造工艺、礼盒）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## CS. Round 150（2026-12-29）：D16 锻造工艺实机——锻造五次（x5）/快速锻造/自动分解稀有碎片（492 recruitType=2、field13、field11；材料 50；5 件装备入包，186 项测试）

- **目标**：续 R149 装备锻造闭环，落地「锻造工艺」三项（快速锻造/自动分解稀有碎片/锻造五次），并勘查装备穿戴入口。
- **实机（图 681–693）**：装备锻造→「锻造工艺」弹窗三项可勾选（r2383）；勾选自动分解稀有碎片 → ✓（r2384）；三勾选 → 材料需求 **0/50**（r2386）；材料 60/60（r2387）；快速填充 **25+25=50/50**、按钮「锻造五次」（r2388）；修复前 x5 → `MATERIAL_TOTAL_MISMATCH` + 客户端 `protoId: 492 errorCode: 1`（r2389，确定 (958,790)）；修复后 x5 成功、材料 60→35→10（r2393 就绪 / 日志 14:56:01、14:58:09）。
- **492 抓包**：`{1:10001,2:2(锻造五次),3:20,7:0,8:4,11:1(自动分解稀有碎片),13:1(快速锻造),12:[{25032:25},{25031:25}]}`；单次 `{2:1,11:0,13:0,12:[5+5]}`。
- **服务端（R150）**：`equip_forge` 支持 `recruitType` 2→count 5（3→10 预留）、材料 total=10×count、单种上限 50×count、逐件随机、进度按 count 累加；`fast`/`auto_decomp` 记录；错误不扣不存；`game_logic` 日志 `EquipForge pool=10001 x5 fast=True autoDecomp=True spent={25032:25,25031:25} -> arms=[...] names=[...]`。
- **实机结果**：两次 x5 共 10 件入包（4–8：徐氏残虹×2/凌天凤冠/太阿剑×2；9–13：百里剑×2/丈八蛇矛辟岳/凌天凤冠/太阿剑）；材料 60→35→10；存档 13 件 + `recruitCnt=10/total=10/gift=10`；冷启动重登后「装备列表」**六件全已拥有**（r2405）。
- **遗留 ⚠️**：`Menu_EquipageMakeResult`（锻造结果，x5+快速时打开，r2395）卡片区模糊空白；尝试 493 items=confId 触发 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation itemConf nil` → 回退 493 最小形状（仅 field10 payMode），结果载荷口径未还原；自动分解无蓝装可分解（f78 全 q4）；锻造工艺解锁等级未校验（进度 0 可勾）；礼盒 0/20 未变化；限时池 10003–10019 仍拒绝；**装备穿戴入口未定位**（装备详情 r2373 / 英雄页 r2375 / 部队编辑 r2378 均无装备槽；APK 有 `menu_selectheroequip_ugui.prefab.k` 但触发未知）→ 2966/2968 未实机未实现；精炼/符文石/重置/分解/拓印/雕纹/神兵/坐骑/皮肤/觉醒/将印未实现。D16 仍 ⚠️ 部分闭环。（历史记录；R151：真正穿戴/分解/重置协议为 Arms 族 3620/3618/3659/3655，穿戴入口仍未定位，见 §CS Round 151）
- **单测（184→186 OK）**：`Round150EquipForgeCraftTests` 2 项（x5+fast+autoDecomp 闭环/552/存盘；x5 拒绝不扣 + 单次仍正常 + rt=3 十次预留）；`run-tests.cmd` All tests passed。
- **边界**：测试注入 hero_arms 1–3 + 25031/25032=60；已恢复 `_save_before_r150_equip.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；r2408 主城干净；r2406 重连旧缓存）。后台 adb，未触碰官方包；资源仅模拟器 IFS。logcat 被冲刷，R150 仅保留 15:02 后 7 行。
- **证据/文档**：`analysis/r150_equip_craft_evidence.md`、`r150_equip_craft_live_log.txt`（23 行）、`r150_equip_craft_live_logcat.txt`（7 行）、图 681–693；清单 D16/本 §CS Round 150、README §121、update-record §146。
- **下一批**：D16 续（结果卡片载荷/穿戴入口 Menu_SelectHeroEquip→2966/2968/精炼/符文石/重置/分解/礼盒/等级/限时池）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## CS. Round 151（2026-12-29）：D16 装备协议族勘查（Arms 3620/3659/3618/3655/3607/3989 等）+ 3989 GetShowTimeArms→3990 + 锻造等级/礼盒探测（187 项测试）

- **目标**：续 R150 D16；定位穿戴/精炼/分解/重置等协议与入口；补客户端轮询的 3989。
- **协议族勘查（更正）**：`cs_hero_arms.pb`：**3620 EquipArms {1:heroId,2:uniqueId,3:teamType,4:heroIndex}→3621**（穿戴）、**3618 DecomposeArms {1:coreItem}→{1:itemRet}**、**3659 ResetArms {1:armsId}→{1:itemRet,2:itemRetRefining}**、**3655 InheritArm {1:srcId,2:targetId,3:itemCore}**、**3607 ForgeArms {1:poolId,2:cnt}→{1:armsGet}**、**3649/3651/3653 Curve**、**3989 GetShowTimeArms→3990 {1:repeated int32 armsId}**；武器招募 **3663/3669/3671/3695/3700/3901/4017**；旧 2966/2968/2964/2970 属 Equipmemt 套。**穿戴 UI 入口仍未定位**（APK 有 `menu_selectheroequip_ugui`/`menu_equipheroteam_ugui`）→ 3620 等未实机未实现。
- **服务端 R151**：`game_logic` 3989 分支 → 3990（`p.hero_arms` confId 去重保序；`_SHOWTIME_LAST` 防轮询刷屏；无装备空）；`Round151ShowTimeArmsTests` 1 项；**186→187 OK**。
- **实机**：15:11:10 `GetShowTimeArms -> 3990 armsId=[200052,200050,200051]`（arms 1–3 注入）；装备列表按 200050 加载 `p_ao_nc_weapon_bllxj.prefab.k` → 资源不存在（APK/puffer/设备无，puffer0 weapon 仅 13 把其他武器）→ 占位铁砧（r2411，外部资源缺口）；点礼盒 → `Menu_EquipageMakeLottery.lua:619 allReward nil` 无 C2S；点打铁学徒进度条 → `Menu_EquipageMakeTactics` 锻造等级（5 档/晋升奖励/当前，r2413）；注入 552 weaponRecruit 20/20（15:12:37 登录）后礼盒仍 0/20、等级仍 I（r2412/r2413）→ 552 44/45/48 界面消费口径未还原；15:12:57 `3901 {1:10001}` 仍回空 3902。
- **未完成 ⚠️**：3620/3618/3659/3655/Curve/3663/3669/3700 未实现未实机；装备 3D 模型资源缺口；礼盒/进度字段；3901/3902；限时池、自动分解蓝装、工艺等级、R150 结果卡片载荷。
- **边界**：测试注入 `hero_arms` 1–3 + weaponRecruit 20/20；已恢复 `_save_before_r151_showtime.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；r2414 主城）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r151_arms_protocol_evidence.md`、`r151_arms_showtime_live_log.txt`（6 行）、`r151_arms_showtime_live_logcat.txt`（4 行）、图 694–697；清单 D16/本 §CS Round 151、README §122、update-record §147。
- **下一批**：D16 续（3620 入口/穿戴/分解/重置/拓印/Curve、礼盒字段、模型资源、结果卡片）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。

## CS. Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 池（411/413/511/513）→ 奖池推荐 `PopupBox_LotteryPoster` 打开（188 项测试）

- **目标**：按监督批次转 D10 抽卡线剩余（奖池推荐/复刻日历）；D16 收住。
- **配置链**：复刻日历 `PopupBox_ReplicaCalendar` ← 官方 `RecruitTimeLinePreview.pbin`：row1 绝对档期 2023-5-6~5-18 f3 `ff0380048104`=[511,512,513]；row2 相对档期 f6=12h/f7=48h f3 `9b039c039d03`=[411,412,413]；官方 `HeroRecruitGeneralPool` 行：411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉（type4）。
- **根因/修复**：热更表 138 行只含 412/512 → 缺失卡「奖池推荐」`Menu_HeroLotteryReward.lua:229 lotteryCfg nil`；`analysis/r152_build_hotfix_pool.py` 并入官方 65535 原始 4 行 → **142 行**（备份 `.r151.bak`；1379 79,914B；设备覆盖表 md5 `99a5b0dcad0a355ff99f5505d3d7756d`=本地；冷启动 15:20:35）。
- **实机（图 698–701）**：复刻日历弹窗两档 3 卡（r2416）；「奖池预览」→ 客户端 1338 `{1:511}` → 服务端 1337 `pool-preview 511`(461B) → 奖池预览界面正常（英雄/技能/概率详情/筛选/凯撒等，r2419）；修复后「奖池推荐」→ **`PopupBox_LotteryPoster` 打开**（15:45:55；r2424/2425/2426，3 页海报轮播+左右箭头+3 页码点+分享/X，无 nil）；关闭顺序 LotteryPoster→ReplicaCalendar→HeroLotteryMain（15:58:43/45/48）→ 主城（r2427）。海报画面偏暗/模糊待核实 ⚠️。
- **单测（187→188 OK）**：`Round152ReplicaCalendarPoolTests`（142 行、6 复刻池 id/type/名称、R148 行保留）；`Round148WeaponEquipPoolTests` 138→142。
- **未完成 ⚠️**：海报内容待核实；复刻卡选池/复刻抽卡未做；`RecruitTimeLineControl` 官方仅 24 条（含 512/414，不含 511/413/411）；复刻池 511/513 实际可招募性待确认（1288 仍 46 条；复刻卡点击未触发 C2S）；`RecruitTimeLinePreview` 为本地静态表。
- **D16 状态列口径修正（监督指正）**：第 3 列由单个「⚠️」改为明示「R148–150 已实机…；R151 协议族+3989；锻造结果卡空白、穿戴入口/精炼/符文石/分解/限时池/武器未做」；本轮不续做 D16。
- **边界**：未注入/未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r152_replica_calendar_evidence.md`、`r152_replica_calendar_live_log.txt`（10 行）、`r152_replica_calendar_live_logcat.txt`（10 行）、`r152_build_hotfix_pool.py`、`r152_HeroRecruitGeneralPool_replace.r151.bak`、图 698–701；清单 D10/复刻日历/本 §CS Round 152、README §123、update-record §148。
- **下一批**：D10 剩余（海报内容/复刻选池抽卡）→ D17 剩余（1948/2936/1219/1905/1346、5999 teamType）→ D13 1031/244/490 入口 → D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽）→ D16 仅入口线索明确时续做。

## CS. Round 153（2026-12-29）：D17 剩余——1948/2936/1219/1905 英雄重置扩展协议服务端+单测（UI 入口未定位 ⚠️，191 项测试）

- **目标**：推进 D17 剩余（1948 兵种重置、2936 先天能力重置、1219 固有技能重置、1905 装配技能重置）；1346/5999 已在 R110/R132 实现。
- **协议/字段**：`ResetHeroSoldierType{heroId,soldierType}`、`ResetHeroInbornAbility{heroId}`、`ResetInherentHeroSkill{skillId,heroId,coinType}`、`ResetEquipSkill{skillId,heroId,coinType}`；`proto_Hero` 51 `selectSoldierAndStyleInfo`、52 `inbornAbilibyInfo`。文案：“3技能是1级默认技能或处于未装配时，才能重置固有技能/装配了3技能时无法重置固有技能”；“重置兵种策略…重置后{1}内不可重新重置”。
- **服务端（R153）**：`server/hero_reset_ext.py`（新增 4 函数）+ `game_logic` 路由（成功 `552+1949/2937/1220/1906`；失败 `error_code=1` 不存盘；日志 `ResetExt …`）+ `player_data._hero_entry` 下发 field51/52。
- **自建规则 ⚠️**：1948 `select_soldier{soldierType(0..5),selectSoldierCnt+1,next+3600s}`；2936 `used→0`/清天赋/`resetTimes+1`/`next+86400s`（冷却 `INBORN_RESET_CD`）；1219 固有技能（`HERO_SKILLS[heroId][1]`）等级→1、返还技能点、第三技能须空或 Lv≤1（否则 `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL`）；1905 装配技能等级→1、返还技能点、保持装配；`coinType` 仅记录不扣费。
- **单测（188→191 OK）**：`Round153HeroResetExtTests` 3 项（1948 成功+552 51+非法参数；2936 清空/返还/冷却+552 52；1219 成功/阻断/非固有/最低级 + 1905 成功/最低级/未装配；技能点 +1520/+540）；`run-tests.cmd` All tests passed。
- **未完成 ⚠️**：**UI 入口未定位** → 4 协议仅服务端+单测（无实机画面/日志/存档证据）；本轮未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）；D17 仍 ⚠️ 部分完成。
- **证据/文档**：`analysis/r153_hero_reset_ext_evidence.md`、`server/hero_reset_ext.py`、`Round153HeroResetExtTests`；清单 D17/本 §CS Round 153、README §124、update-record §149。（无新截图/实机日志，如实。）
- **下一批**：D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径）→ D10 剩余（海报内容、复刻选池/抽卡）→ D17 实机入口 → D16 仅入口线索明确时。

## CS. Round 154（2026-12-29）：D15 后续——天赋核心 841 镶嵌 / 843 吞噬升级（服务端+单测；UI 入口未定位 ⚠️，193 项测试）

- **目标**：推进 D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽口径）。
- **协议/字段**：`cs_hero.pb` 841 `HeroTalentCorePositionSet{heroId,talentId,coreItemId}→842`、843 `HeroTalentCoreEat{coreItemId,foodCoreItemId[]}→844`、837 `HeroTalentUp{heroId,talentId,auto}`；`proto_HeroInfo.talentCoreItem(4)` `proto_HeroTalentCoreItem{1:id,2:confId,3:level,4:exp,5:subAttrId,6:bindHeroId}`（空 `4004=true`）；官方 core 无 talentId 字段。839 `HeroTalentReset` / 觉醒 5294–5297/5377/5378 在 `apk_net_pb` 无 schema → 未实现（不伪造字段 ⚠️）。
- **服务端（R154）**：`server/hero_talent_core.py`（新增 `set_core_position`/`eat_core`）+ `game_logic` 路由（成功 `552+842/844`、失败 error 不存盘、日志 `TalentCore`）+ `player_data`（`Player.talent_cores` + `_hero_info` 发 field4/4004）。
- **自建规则 ⚠️**：841 talentId 1..8、同节点替换核心解绑旧核心、核心改绑；843 狗粮经验=100×狗粮等级、L→L+1=100×L、上限 10、绑定/重复/自己不可作狗粮、失败不扣；节点位置仅服务端内部保存。
- **单测（191→193 OK）**：`Round154TalentCoreTests` 2 项（552 空 4004=true + field4 解析；841 镶嵌/同节点替换/改绑/3 错误；843 吞噬 Lv1→2 exp100/继续 Lv3 exp0 + 6 错误不扣）；`run-tests.cmd` All tests passed。
- **未完成 ⚠️**：841/843 UI 入口未定位（仅单测，无实机画面/日志/存档证据）；839/觉醒/837 未实现；第二装配槽实机口径未复查；本轮未改存档（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms；wish_season=10087）。
- **证据/文档**：`analysis/r154_talent_core_evidence.md`、`server/hero_talent_core.py`、`Round154TalentCoreTests`；清单 D15/本 §CS Round 154、README §125、update-record §150。（本轮无新截图/实机日志，如实。）
- **下一批**：D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D10 剩余（海报内容/复刻选池抽卡）→ D15 剩余（839/觉醒 schema、第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。

## CS. Round 155（2026-12-29）：D10 复刻日历/奖池海报 + D13 入口核对（实机勘查；无新实现，193 项测试保持）

- **目标**：核对 D13 1031/244/490 入口（如确无入口保持单测+⚠️）；核实 D10 复刻日历选池/抽卡入口与奖池海报内容。
- **D10 实机（图 702–703）**：复刻日历 `PopupBox_ReplicaCalendar` 6 卡（411/412/413/511/512/513），每卡仅「奖池预览」「奖池推荐」；**点卡片本体无反应、无 C2S** → 复刻日历不提供选池/复刻抽卡入口。「奖池推荐」`PopupBox_LotteryPoster` 再次打开正常（无 nil、无资源缺失日志；3 页轮播），画面仍深色模糊、无可辨识文案（非加载中；APK 87 个 `pan_lotterypostercell*` 海报格；原因未定位 ⚠️）。「奖池预览」1338→1337 正常（R152）。
- **D13 入口核对（图 704–705，仍未定位 → 保持单测+⚠️）**：背包→信物页顶部「一键进阶」=4739（R128 已实机；被横幅遮挡）；英雄信物（半月）显示“已进阶至最高级5阶/转换技能点”；进阶面板 `Menu_HeroUpStarN`：曹操 5★=“已进阶”，孙武未满阶=「进阶」1/2 信物（246）→ 无升红/一键升星/合成按钮。当前 `server.log`（约 12:41 起）244/490/1031/4739 等 CSHeader 计数 0（R128 4739 实机早于窗口）。
- **无代码改动、无存档改动**（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/talent_cores=[]；wish_season=10087）；测试保持 **193 OK**（无新功能故未新增单测，如实）。
- **证据/文档**：`analysis/r155_d10_d13_entry_probe_evidence.md`、`r155_probe_live_log.txt`（115 行）、`r155_probe_live_logcat.txt`（2 行；17:17–17:25 Open stack 行被冲刷，以当时工具输出+截图为准）、图 702–706；清单 D13/复刻日历/本 §CS Round 155、README §126、update-record §151。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位 → D15 剩余（839/觉醒 schema、第二装配槽口径）→ D17 实机入口 → D16 仅入口线索明确时。

## CS. Round 156（2026-12-29）：D15 第二装配槽口径——`proto_HeroSkill.category(5)` 补发 + 孙武天赋 I–IV/兵者诡道 Lv10 实机复核（仍不达成 ⚠️，194 项测试）

- **目标**：排查“第二装配槽”实机未解锁口径（R147：注入固有技能 Lv10 后客户端仍显示未达成）。
- **代码修正**：`player_data._hero_entry` / `_hero_info` 在 `hero.skill(7)` 与 `heroInfo.skill(13)` 补发 `category(5)`（HeroSkillCategory：1 主将技 / 2 固有技能 / 3 装配技能；按 `HERO_SKILLS[hero]` index0→1、index1→2、其余→3）。
- **实机（图 707–710，`PopupBox_ItemGetWay`「解锁技能槽位」）**：孙武初始=20级已达成/兵者诡道前往/天赋II前往（r2443）；注入 `talents I–IV` + `200063 level=10` → 20级 已达成、**天赋II 已达成**、兵者诡道仍「前往」（r2444）；再补 `200063 stage=10`、`200016 stage=10`+category → 仍 已达成/前往/已达成（r2446）。本地核对 552：`hero14 skill7` 200063 `{level:10, stage:10, category:2}` 正确下发、`heroInfo.skill(13)` 同 → **客户端“固有技能等级达到10级”判定源未明，第二装配槽实机未闭环 ⚠️**；R147 注入对象本身正确（孙武固有=兵者诡道=200063、腓力四世=200060）。
- **单测（193→194 OK）**：`Round156HeroSkillCategoryTests`（hero.skill(7) category `{200016:1,200063:2,200034:3}`；heroInfo.skill(13) 同）；`run-tests.cmd` All tests passed。
- **存档**：注入 孙武 talents I–IV / 200063 Lv10 阶10 / 200016 阶10（及前一步腓力四世 16 talents I–IV、200060 Lv10）；已恢复 `analysis/_save_before_r156_slot2.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 均 Lv1 阶1；wish_season=10087）；客户端退回主城（r2447）。
- **边界**：本轮为口径排查+字段修正+单测，无实机功能闭环；无 1018/1213 请求（注入态直接改存档）；第二装配槽判定源待内存定位（Menu_HeroListN/PopupBox_ItemGetWay Lua 常量）。
- **证据/文档**：`analysis/r156_slot2_category_evidence.md`、`r156_slot2_live_log.txt`（5 行 Login_C2S）、图 707–710；清单 D15/本 §CS Round 156、README §127、update-record §152。
- **下一批**：D10 `PopupBox_LotteryPoster` 内容定位 → D15 第二装配槽判定源/839/觉醒 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。

## CS. Round 157（2026-12-29）：D10 奖池推荐海报视频修复——补推 `heroCompose_57.mp4` + 重建 `MainResIndexCache` → 实机视频播放成功（194 项测试保持）

- **目标**：定位 R155 遗留 `PopupBox_LotteryPoster` 深色模糊原因。
- **根因**：海报为**视频海报**（`pan_lotterypostercell*` 含 `btn_n__bofang_001` 播放键）；点播放 → `Menu_HeroLotteryVideo` 请求 `heroCompose_57.mp4`（logcat `video GetFullUrl can't find , heroCompose_57.mp4`；并试 `_low` 与 story_16001/15001/10002/… 子目录）；设备 `res/main/video/` 缺该视频 → 深色占位。
- **修复（设备 IFS，同 R148 补推模式）**：push 本地 `analysis/puffer/dynamic/puffer0/video/heroCompose_57.mp4`（2,712,105B；puffer0/video 共 110 个 heroCompose）→ 设备 `res/main/video/`（chown u0_a51/chmod 644）；备份 `analysis/_r157_MainResIndexCache.bak` 后删除设备 `MainResIndexCache.txt` → **冷启动**（17:35:59 登录；17:37:13 索引重建 2,453,342B、含 heroCompose_57）。
- **实机（图 711–714）**：修复前 17:34:31–17:35:24 海报深色（r2448）+ 点击播放 `Menu_HeroLotteryVideo` 缺失日志；冷启动后 17:38:27 复刻日历→奖池推荐→点播放 → **视频播放成功**（r2453：白发角色 CG + “点击屏幕继续”）；播放结束回海报（r2454）；关闭顺序 LotteryPoster→ReplicaCalendar→HeroLotteryMain（17:39:23/25/28）→ 主城（r2456）。
- **边界 ⚠️**：设备侧修复不在仓库镜像（换设备需重做）；`heroLottery_new_low.mp4`（招募页背景 low）本地无仍缺；第 2/3 页视频未逐一核对；`heroCompose_57` 归属英雄未核对；复刻日历卡片本体仍不可点（无选池/抽卡入口）。
- **存档/测试**：存档未改（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；wish_season=10087）；无代码改动，测试保持 **194 OK**。
- **证据/文档**：`analysis/r157_lottery_poster_video_evidence.md`、`r157_lottery_poster_live_log.txt`（4 行）、`r157_lottery_poster_live_logcat.txt`（4 行）、图 711–714；清单 复刻日历/本 §CS Round 157、README §128、update-record §153。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 第 2/3 页海报视频核对 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。

## CS. Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐——补推 `story_05/heroCompose_59/60.mp4` + 重建 `MainResIndexCache` → 三页视频均可播（194 项测试保持）

- **目标**：续 R157——第 1 页 `heroCompose_57.mp4` 已可播；补齐第 2/3 页并验证全部可播。
- **第 2 页**：右箭头 (1798,545) 切页（第 2 点高亮、标题“运昌隆!”）；播放键 ≈(1245,594)（page1 为 (1157,758)）→ `Menu_HeroLotteryVideo` 请求 **`story_05/heroCompose_59.mp4`**（logcat `video GetFullUrl can't find , story_05/heroCompose_59.mp4` 等；17:41:38）；本地 `puffer0/video/story_05/heroCompose_59.mp4` 3,493,578B。
- **第 3 页**：再切（第 3 点高亮、标题“欢迎来到重返帝国测试服！祝各位领主武运昌隆”）；播放键 ≈(1108,562) → 请求 **`story_05/heroCompose_60.mp4`**（17:42:12）；本地 `heroCompose_60.mp4` 2,419,329B。
- **修复（设备 IFS，同 R148/R157 补推模式）**：push 本地 `puffer0/video/story_05/` 3 个视频（58/59/60，共 9,276,701B）→ 设备 `res/main/video/story_05/`（chown -R u0_a51、chmod -R a+rX）；删设备 `MainResIndexCache.txt` → **冷启动**（17:42:37 起；17:43:52 索引重建 2,453,471B，`grep -c story_05/heroCompose = 3`）。
- **实机（图 715–719）**：第 2 页 17:44:29 点播放 → `Menu_HeroLotteryVideo`；仅 `story_05/heroCompose_59_low.mp4` 缺失 → **视频播放成功**（r2463：男角色 CG +“点击屏幕继续”）；继续 → `Menu_HeroListN`（17:44:44；后见廉颇 r2466a）。第 3 页 17:47:27 切页（r2469）→ 17:47:32 点播放 → 仅 `story_05/heroCompose_60_low.mp4` 缺失（×3）、无 `heroCompose_60.mp4` 缺失 → **视频播放成功**（r2470：角色举剑 CG +“点击屏幕继续”）；17:47:44 继续 → `Menu_HeroListN` 秦良玉详情（r2471a）。关闭顺序 HeroListN→LotteryPoster→ReplicaCalendar→HeroLotteryMain（17:47:55/58、17:48:01/05）→ 干净主城（r2471）。
- **边界 ⚠️**：设备侧修复不在仓库镜像（换设备需重做：push `story_05/` + R157 `heroCompose_57.mp4` → 删索引 → 冷启动）；`_low.mp4` 本地无仍缺（高码率正常播放）；`heroCompose_58.mp4` 已推未触发；`heroLottery_new_low.mp4` 仍缺；复刻日历卡片本体仍不可点（无选池/抽卡入口）。
- **存档/测试**：存档未改（干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；wish_season=10087）；无代码改动，测试保持 **194 OK**。
- **证据/文档**：`analysis/r158_poster_pages_evidence.md`、`r158_poster_pages_live_log.txt`（51 行）、`r158_poster_pages_live_logcat.txt`（4 行）、图 715–719；清单 复刻日历/本 §CS Round 158、README §129、update-record §154。
- **下一批**：D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。

## CS. Round 159（2026-12-29）：D16 装备穿戴实机闭环——英雄页装备槽 + 3620 `EquipArms` 实抓 + 服务端实现（194→196 项测试）

- **目标**：续 R151 遗留——定位 3620 `EquipArms` 的 UI 入口并实现服务端，实机闭环。
- **入口更正（R150“英雄页无装备槽”系误判）**：英雄页 `Menu_HeroListN`「尚无天赋」横幅右侧两格 = **装备槽（剑形 +，30 级解锁）** 与 **坐骑槽（马形 +，25 级解锁）**（r2486 曹操 30 级带红点；r2467 廉颇 1 级显示“30级解锁/25级解锁”）。文本：`Hero_Weapon_Lock_Tip`“英雄{0}级时解锁装备系统”；`Menu_EquipageIronShop_TipsContent`“当英雄达到30级时，即可装配一件装备”。
- **实机路径**：主城「英雄」→ 曹操（30 级）→ 点装备槽 ≈(1660,500) → `Open stack UI Menu_Equipage`（英雄上下文：右下「详情」+「装配」；铁匠铺「装备列表」进入仅「详情」）→ 选中百里剑 → 点「装配」→ 3620。
- **实抓 3620**：18:04:01 `CSHeader type=3620 seq=170 body=4 10020812` = `{1:heroId=18, 2:uniqueId=2}`；旧服务端 generic-empty 无效果。协议 `EquipArms_C2S {1:heroId,2:uniqueId(int64),3:teamType,4:heroIndex}` → `EquipArms_S2C` 无字段（空 ack 3621）。
- **客户端链路（R159 Frida 内存导出 1GB Lua 堆 + mem_lua 反汇编）**：`Menu_Equipage`: `m_BtnEquip → OnClickBtnEquipOp → weapon.Net:RequsetEquipArmsA2S`；`Menu_HeroListN`: `m_BtnEquipAdd → OnBtnWeaponAddClick → ShowStackUI('Menu_Equipage', {heroId,...})`；`WeaponDataCtrl.GetHeroEquipWeapon(heroId)` 读 `lastEquipArmId` → `GetEquipDataByUId`；`GetUserAllWeaponsData` 按 `heroArmsInfo.arms[].equippedHeroId`。
- **服务端实现**：新增 `server/equip_arms.py`（`equip`/`unequip`；自建⚠️：等级≥30、每英雄同时一件、旧装备自动卸下、改绑自动换归属、失败 errorCode=1 不改档）；`game_logic` `t==3620` → 成功 `[3621 空 ack, RootAttrNtf(552)]`；`player_data._hero_entry` 按 `equippedHeroId` 写 proto_Hero **48/68/74**（equippedWeaponUniqueId/armsUniqueId/lastEquipArmId）。
- **实机（图 720–725）**：18:07:47 `3620 seq=25 body=10020812` → `EquipArms ok hero=18 uid=2 confId=200050 teamType=0 heroIndex=0 prevArm=0 prevHero=0` → 3621+552 → 装备列表**百里剑卡片左下显示曹操头像**（r2502）→ 英雄页**装备槽显示百里剑+“寻常”**、红点消失（r2503）→ 重启服务端重连（18:08:30 Login_C2S）后仍显示（r2504）。存档 `hero_arms=[(1,200052,0),(2,200050,18),(3,200051,0)]`、`heroes[18].last_equip_arm_id=2`。
- **单测**：`Round159EquipArmsTests` 2 项 → **196 OK**（194→196）：基本穿戴+552；换装/改绑/拒绝（HERO_NOT_FOUND/ARM_NOT_FOUND/HERO_LEVEL_LOCKED）。
- **客户端点击 quirk（如实）**：可见按钮区 (1320–1860,740–800)，有效命中在下沿 **(1700,785)**；点 (1700,770)/(1650,765)/(1750,770)/(1500,770) 无反应；点 (1360,770) 误开 `Menu_EquipageRefine`（精炼）→ 疑隐藏按钮命中区重叠，未继续定位。
- **边界 ⚠️**：卸下装备 UI 未实抓（`unequip` 仅服务端辅助）；teamType/heroIndex（预设队伍）未验证；换装/改绑/拒绝仅单测；装备 3D 模型缺 `p_ao_nc_weapon_bllxj` 等（占位铁砧）、详情视频 `heroarm_200050.mp4` 缺；3618/3659/3655/3607/3649–3654、精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒、礼盒/等级、限时池未实现。
- **干净态/测试**：测试注入 `hero_arms` 1–3；收尾恢复 `_save_before_r159_equip.json` 并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores/无 weaponRecruit；重连后回主城（r2506）；服务端运行中。**196 OK**。
- **证据/文档**：`analysis/r159_equip_arms_evidence.md`、`r159_equip_arms_live_log.txt`（9 行）、`r159_equip_arms_live_logcat.txt`（2 行）、`r159_dump_mem.py`、`r159mem/arena.bin`（仅本地）、图 720–725；清单 D16/本 §CS Round 159、README §130、update-record §155。
- **下一批**：D16 续（卸下实抓、3618/3659/3655/3607、3D 模型/视频资源、礼盒/等级、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## CS. Round 160（2026-12-29）：D16 装备卸下实机闭环——`3620 uniqueId=0` 卸下 + 552 显式 0 修复 + 装备重置界面勘查（196→197 项测试）

- **目标**：补 R159 边界——实抓/实现装备「卸下」；顺带细探装备详情页重置入口。
- **卸下实抓**：已装备（曹操 18 穿百里剑 uid2）→ 英雄页装备槽 → `Menu_Equipage`（英雄上下文）：右下按钮由金色「装配」变**红色「卸下」**，百里剑卡片显示**曹操头像 + “上次装备”**（r2514）；点「卸下」(有效命中 (1700,785)) → `CSHeader type=3620 seq=35 body=4 10000812` = `{1:heroId=18, 2:uniqueId=0}` → **uniqueId=0 表示卸下**。
- **修复前**：`EquipArms rejected hero=18 uid=0: ARM_NOT_FOUND` → 客户端 `protoId: 3620 errorCode: 1`（r2516）。
- **服务端实现**：`server/equip_arms.py::equip` 增 `uid==0` 卸下分支（清该英雄全部 `equippedHeroId`、pop `last_equip_arm_id`、`removed`/`unequip=True`）；`game_logic` 3620 成功回 `[3621 空 ack, RootAttrNtf(552)]`；日志 `EquipArms ok hero=18 uid=0 confId=0 ... removed=1 unequip=True`。
- **实机（图 726–730）**：18:15:26 卸下成功 → 3621+552；存档 `hero_arms` 全 0、`last_equip` 清空；列表重开（18:15:46）按钮回「装配」、卡片头像消失（r2519）。
- **552 合并语义修复**：卸下后旧代码不再发 proto_Hero 48/68/74（552 对 optional 字段为合并语义，缺省不清旧值）→ 英雄页装备槽仍显示百里剑（r2518）；改为 `_hero_entry` **始终显式下发 48/68/74**（无装备=0）→ 重启重连（18:16:37）后英雄页装备槽恢复空槽「剑+」（r2520）。
- **单测**：`Round159EquipArmsTests` 新增 `test_equip_arms_unequip_round160` → **197 OK**（196→197）：卸下清 equippedHeroId/last_equip、552 48/68/74=[0]、卸下后可再穿戴、未穿戴英雄卸下无副作用。
- **附带勘查**：装备详情左下重置图标 (78,950) → `PopupBox_EquipageResetRight` **「装备重置」**界面（“可以重置已培养的装备…”，无培养时仅“尚未进行任何培养”，r2512）→ 未触发 3659 `ResetArms`（需精炼/雕纹进度）；`PopupBox_EquipageChange`=拓印、`PopupBox_EquipageStory`/`PopupBox_EquipageMess`=图鉴/说明。
- **边界 ⚠️**：同会话内卸下后英雄页即时刷新未单独验证（经重连验证）；重连后首次点装备槽偶发未响应（未深究）；改绑/换装仅单测；3618 分解/3659 重置/3655 拓印/3607 ForgeArms/3649–3654/精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒/礼盒/等级/限时池未实现；3D 模型/视频资源缺。
- **干净态/测试**：备份 `_save_before_r160.json`；注入 arms 1–3 及 equipped 态；收尾恢复并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores；重连后主城（r2522）；服务端运行中。**197 OK**。
- **证据/文档**：`analysis/r160_equip_unequip_evidence.md`、`r160_equip_unequip_live_log.txt`（11 行）、`r160_equip_unequip_live_logcat.txt`（1 行）、图 726–731；清单 D16/本 §CS Round 160、README §131、update-record §156。
- **下一批**：D16 续（3618 分解、3659 重置〔需精炼/雕纹进度〕、3655 拓印、3607 ForgeArms、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## CS. Round 161（2026-12-29）：D16 装备重置主流程实机（成功弹窗返还明细 ⚠️）——补 552 精炼/雕纹字段 + 3659 `ResetArms` → 3660 返还/清零（197→198 项测试）

- **目标**：续 R160——`PopupBox_EquipageResetRight`（装备重置）需“培养”进度才出「重置」；打通注入精炼→重置→返还并实现 3659。
- **552 补字段**：`_hero_arms_info` 原只发 1/2/3；补 `proto_HeroArms.refiningInfo(7)`（`{1:curNodeId,2:unlockedNodeId,3:usingCoreInfo,4:isFullRefining}`）→ 详情页精炼 **“寻常一”**（r2530；`ArmsRefiningConfig` 200050 节点 101）；补 `attrGroup(6)`（`{attGroupId, attId}`）→ 缺失时点「重置」在 `OnClickSure` 报 `attrGroup` nil（ResetRight.lua:188）。
- **重置页“培养消耗”**：依赖 `refiningInfo.usingCoreInfo[].coreItemInfo[]`；非法 2999015 → `itemCfg nil`（r2532）；合法 **25034 熔火石 ×1** → “培养消耗 熔火石 ×1”+「重置」按钮（r2533）。
- **确认弹窗**（r2535）：“装备重置后，返还所有材料和装备碎片，卸下镶嵌的符文石。本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置?” → 点确认 → 实抓 **`CSHeader type=3659 seq=27 body=2 0802` = {1: armsId=2}**（18:25:45，旧服务端 generic-empty → ResetSucc `config nil`）。
- **服务端实现**：`server/equip_arms.py::reset_arm` + `game_logic` `t==3659`：自建⚠️ `itemRetRefining` ← `usingCoreInfo[].coreItemInfo[]`、`itemRet` ← `curveInfo.totalCurveCosts[]`（符文石仅卸下）；清 `refiningInfo/curveInfo/attrGroup/stoneInfo`；返还入 `p.items`；`3660={1:itemRet,2:itemRetRefining}`（非空才发）+552；不校验冷却/次数。
- **实机（图 732–737）**：18:27:44 `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes) hex=…12080a0608cac3011001`；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`；客户端 **「重置成功」**（r2538）→ 重开详情页精炼 **“寻常”**（r2540b）→ 重开重置页 **“尚未进行任何培养” + HUD 熔火石 `1+`**（r2540c）。
- **单测**：`Round159EquipArmsTests.test_reset_arms_round161` → **198 OK**（197→198）：3660 itemRet `{25035:2}`/itemRetRefining `{25034:1}`、arm 清 4 字段、items 25034 +1/25035 +2、552 无 field7/6、存盘重读、未知 armsId → 仅 3660 errorCode=1。
- **遗留 ⚠️**：`PopupBox_EquipageResetSucc.lua:161 config nil`（成功弹窗打开时返还明细渲染报错；主画面“重置成功”已显示、重开界面数据已生效；3660 返还项字段/结构未完全对上）；同会话内详情/重置页仍显示旧值（关闭重开正常，客户端缓存）；符文石返还、冷却/次数（`seasonResetCount`/`resetExpireSec`）未实现；`itemRet`（雕纹材料）路径仅单测；3655 拓印/3618 分解/3607 ForgeArms/3649–3654 未实现。
- **干净态/测试**：备份 `_save_before_r161.json`；注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；主城（r2541）；服务端运行中。**198 OK**。
- **证据/文档**：`analysis/r161_reset_arms_evidence.md`、`r161_reset_arms_live_log.txt`（11 行）、`r161_reset_arms_live_logcat.txt`（5 行）、图 732–738；清单 D16/本 §CS Round 161、README §132、update-record §157。
- **下一批**：D16 续（ResetSucc 返还项、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms、精炼/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## CS. Round 162（2026-12-29）：D16 重置弹窗 `config nil` 根因定位 + 552 字段健壮性 + 重置主流程复验（成功弹窗返还明细仍 ⚠️）（198→199 项测试）

- **目标**：收尾 R161 遗留 `PopupBox_EquipageResetSucc.lua:161 config nil`；确认是否 3660 返还项结构问题。
- **根因（Frida 重导 Lua 堆 `r162mem`，`ResetSucc` 脚本已载入内存）**：主 proto（line 36–210）对 `current.attrGroup` 执行 `config = mgr.cfg.GetArmCurveAttributeConfDataById(attId)` → `config.slotId`（disasm 295–331）；注入的 `attId=1/2` **不在 `ArmCurveAttributeConfData`**（合法 10101/10102/10201/10301/10401/20101…，20 行）→ nil → line 161 `config nil`。换合法 **attId 10101（武力攻击）/10102（谋略攻击）** → `config nil` 消失（余 `ResetSucc.lua:160` 合成 `curveArrts` 字段不全的局部报错）→ **非 3660 问题**。
- **重置复验（18:35:10）**：`CSHeader type=3659 seq=36 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)` → 「重置成功」（r2552）；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`。
- **健壮性**：`_hero_arms_info` 对 `refiningInfo.unlockedNodeId` int 容错（误注入 int 曾致 552 `TypeError`、客户端“连接服务器失败(1000011)”（r2550a）；修复后重连正常）。
- **单测**：`test_hero_arms_refining_attrgroup_emitted_round162` → **199 OK**（198→199）：552 arm field6 attrGroup `(1,10101)/(1,10102)`、field7 refiningInfo `curNodeId=101`、`unlockedNodeId=[101]`（int 容错）、usingCoreInfo `{nodeId:101, coreItemInfo{25034:1}}`。
- **遗留 ⚠️**：`ResetSucc` 合成 attrGroup 下仍 `line 160` 局部报错（合成字段不全；真实雕纹数据未还原）；同会话刷新延迟、符文石返还/冷却/次数、itemRet 路径仅单测等 R161 边界保持；3655 拓印/3618 分解/3607 ForgeArms 未实现。
- **干净态/测试**：基于干净档注入 arms 1–3 + uid2 精炼/attrGroup/穿戴；收尾恢复并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 25034；退出 5 层回主城（r2553）；服务端运行中。**199 OK**。
- **证据/文档**：`analysis/r162_reset_succ_probe_evidence.md`、`r162_reset_succ_probe_live_log.txt`（6 行）、`r162_reset_succ_probe_live_logcat.txt`（5 行）、`r162_dump_mem.py`（`r162mem` 仅本地）、图 739–740；清单 D16/本 §CS Round 162、README §133、update-record §158。
- **下一批**：D16 续（ResetSucc 合成字段/真实雕纹、符文石返还/冷却、3655 拓印、3618 分解、3607 ForgeArms）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。

## CS. Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽判定源定位进展（199 项测试保持）

- **监督口径修正（立即执行，提交 `1bc128e`）**：D16 行改为“**R161 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️**”（R162 段：“成功弹窗返还明细仍未对齐 ⚠️”）；CS Round 161/162 标题、HEADER、README §132/§133、update-record §157/§158 同步，并加注记：**成功弹窗无报错实机验证前不称“重置闭环”**。R161 已实机：3659→3660 主流程、重置成功界面、熔火石返还、重开精炼归零；未对齐：`PopupBox_EquipageResetSucc` 返还明细（R162 仅定位 `config nil`=合成雕纹 `attId` 非法；合成数据下 `ResetSucc.lua:160` 仍报错）。
- **D15 第二装配槽判定源（定位进展；仅勘查，无代码改动）**：
  - 文案 key：`Text_Hero_Skill_GetPath_Title1` `{0}达到{1}级` / `Title2` `{0}技能达到{1}级` / `Title3` `激活天赋{0}阶`（TextClient）。
  - 构建者：`@./Module/Hero/HeroMgr.lua.bytes` proto **line 590–820**（k=102/code=552）：`GetHeroSkillSlotUnlockLv`→Title1；**技能等级 = `mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（disasm 224–236：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`）；`GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`→Title3。
  - `GetSkillLevelInMax` 引用（1GB 堆 `r162mem` 指针分析）仅 6 处：`HeroMgr:590`、`HeroDataCtrl:3534`（`<table>.GetSkillLevelInMax(a,b,c,d)` 转发）、`HeroDataCtrl:3535`（`...NewData` 转发）、`HeroDataCtrl:3061`、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → 非全局函数、实现体为 table 字段/注册表（内存登记区见 `GetSkillLevelInMax`、`GetSkillLevelInMaxNewData`、`GetHeroSKillStageBySacredNum`…）；**数据源待续定位**。
- **测试**：无代码改动，保持 **199 OK**；证据 `analysis/r163_supervision_and_slot2_probe_evidence.md`、`r163_wording_fix.py`；文档 清单 D16/D15/本 §CS Round 163、README §134、update-record §159。
- **下一批（按监督优先级）**：**D15 第二装配槽判定源**（GetSkillLevelInMax 实现→552→实机“兵者诡道技能达到10级 已达成”+1018 slot=1）→ 觉醒 5294+（schema 可补时）→ D10 复刻/抽卡剩余项；D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印。

## CS. Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 `finish = GetSkillLevelInMax(slotId, heroId)` 语义与调用链定位（仅勘查；199 项测试保持）

- **判定语义（`HeroMgr.lua` line 590–820 反汇编）**：Title1 英雄等级=`GetHeroSkillSlotUnlockLv`→`unlockLv<=level` 布尔 finish（187–212）；**Title2（224–268）**：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)` → **`R27=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`** → `skillId=Data:GetHeroSkillSlot(...)` → `cfg:GetCombatHeroSkillConfById(skillId).skillName` → **`item.finish=R27`（直接取返回值；真值即“已达成”）**；Title3 由 `GetHeroTalentFirstOnType(HTET_SkillUnlock)`+`GetTalantActive`。→ R156“兵者诡道技能达到10级 前往” ⇔ `GetSkillLevelInMax` 返回 nil/false（非阈值/category 问题）。
- **`slotId`**：`HeroDataCtrl:3166–3191`（slotId→索引映射）+`HeroSkillData:1187`（`GetSkillLevelInMax(slotData.id, heroId)`）互证 = 该槽**技能 id**（孙武固有 200063）。
- **`GetSkillLevelInMax` 实现未拿到**：指针分析仅 6 个引用 proto（HeroMgr:590、HeroDataCtrl:3534/3535 转发、HeroDataCtrl:3061、HeroSkillData:1187、Menu_HeroSkillDetail:241）；表项 key="GetSkillLevelInMax"→closure `0x28760e93680`（proto=HeroDataCtrl:3534 转发包装）→ 真正实现 `upval0.GetSkillLevelInMax`（邻近常量 `HeroSkillUtil`/`GetSkillLevelInMaxNewData`；HeroSkillUtil.lua 27 proto 未见定义）。**R165 继续**：定位 upval0 表/实现体 → 读取源 → 补 552 → 实机“已达成”+1018 slot=1。
- **测试/干净态**：仅勘查无代码改动，**199 OK**；存档未改（15 英雄/22 道具/7003=150/coins15=1000013746）；证据 `analysis/r164_slot2_condition_flow_evidence.md`；文档 清单 D15/本 §CS Round 164、README §135、update-record §160。
- **下一批**：R165 D15 判定源继续 → 若受阻转觉醒 5294+（schema 可补时）/D10 复刻抽卡；D16 仅入口明确且一轮可闭环时做 3618/3655。

## CS. Round 165（2026-12-29）：D15 第二装配槽判定源——`GetSkillLevelInMax` 实现体追查增量（仅勘查；199 项测试保持）

- **增量**：`GetSkillLevelInMaxNewData` 全堆仅 `HeroDataCtrl:3535` 包装引用；`GetHeroSKillSlotId` 被 10 个 proto（`HeroMgr:590`、`HeroDataCtrl:2836/2870/3005/3061/3166`、`BattleHeadUtil:55`、`OutsideUtilPresetTeam:1449/1489`、`LostRuinData:591`）引用且**无定义 proto** → `mgr.hero.Data.*` 方法应为**表格/混入**提供（与 `GetSkillLevelInMax` 同现象）。
- `HeroSkillUtil:299–319/327–344` 反汇编=“是否满级+maxLevel”辅助（`GetSkillNetInfo/GetSkillNetInfoByHeroData`→`qualityCfg.maxLevel`/practice 等级）→ 非 `GetSkillLevelInMax` 本体；HeroSkillUtil 其余 proto 无其定义。
- → Title2 `finish=GetSkillLevelInMax(slotId,heroId)` 数据源仍未定位 ⚠️（仅调用点+转发包装+表项→wrapper closure）。
- **仅勘查**：无代码/单测/存档改动，**199 OK**；证据 `analysis/r165_slot2_impl_followup_evidence.md`；文档 清单 D15/本 §CS Round 165、README §136、update-record §161。
- **下一批**：R166 D15 再试 1 轮（upvalue 表/运行时打点）→ 若仍不可得按监督转觉醒 5294+（schema 可补时）或 D10 复刻/抽卡剩余项；D16 仅入口明确一轮闭环时做 3618/3655，D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。

## CS. Round 166（2026-12-29）：D15 判定源终判（`GetSkillLevelInMax` 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（仅勘查；199 项测试保持）

- **D15 终判（未定位 ⚠️）**：两个 `GetSkillLevelInMax` TString（`0x28760e32ff0`：9 refs→5 个 K proto；`0x28760e50a80`：5 refs→仅 `HeroDataCtrl:3535` NewData 包装）→ **无定义 proto**；`HeroSkillUtil` 全 27 proto 无该常量；表项→closure `0x28760e93680` 为 `HeroDataCtrl:3534` 转发包装，`upval0.GetSkillLevelInMax` 实现体不在已加载 Lua 堆（疑 C#/xLua 侧或非当前堆）→ R156 现象根因数据源仍未定位；按监督不再无限扩展（后续可 Frida 运行时打点/内存表扫描）。
- **觉醒 5294+（不可实机 → 保持未实现 ⚠️）**：`pc_proto_ids` 5294/5295=`HeroAwakenLevelUp`、5296/5297=`HeroAwakenUnlockSkill`、5377/5378=`HeroAwakenExchangeItem`、839=`HeroTalentReset`、837=`HeroTalentUp`；`apk_net_pb` 无 descriptor；APK 仅名人觉醒贴图 3 个；`TextClient` 含 `awaken` key **0 个**（“觉醒”文本均 `Celebrity_Awake_*`/`Mingren_Huiji_Juexing_*`）；`decrypted_pbin` 无 HeroAwaken 配置表（`TextErrorCode` 有 awaken 错误码）；内存 `HeroAwaken*` 仅 net 协议名注册表 → 本版本客户端无英雄觉醒 UI/文本/配置，schema 不可补。
- **仅勘查**：无代码/单测/存档改动，**199 OK**；证据 `analysis/r166_d15_final_negative_and_awaken_feasibility.md`；文档 清单 D15/本 §CS Round 166、README §137、update-record §162。
- **下一批**：R167 **D10 复刻/抽卡剩余项**（核实复刻池 411/412/413/511/512/513 招募页限时池抽卡入口，有入口则实机验证复刻抽卡）；D16 仅入口明确且一轮可闭环时做 3618/3655；D16 口径维持“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。

## CS. Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（199→200 项测试）

- **目标**：核实复刻池/复刻抽卡是否无入口（R155：复刻日历弹窗内仅预览/推荐、点卡片无反应）。
- **实机（图 741–747）**：招募页左侧列表滚动可见限定/复刻池：**决胜千里（复刻池 512）**、军神英姿、千机绝妙、乱世枭雄、雄绝千军、霸王降世等（r2564）；点选「决胜千里」→ 秋奥多拉/张良、10 次普通招募内必得传奇、普通招募 198 / 高级招募 928（r2565）；点普通招募 → 确认「是否消耗 198 帝国币 开始招募?」（r2566）→ 确定 → 实抓 **`CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`** = `{1:poolId=512, 2:recruitType=1, 3:poolType=4, 7:0, 8:payMode=1, 9:0, 10:0}`；`RecruitHero pool=512 x1 free=False spentSilver=198` → `S2C 493 (43B) note=recruit pool=512 x1` → `PopupBox_HeroLotteryShowReward` 3★技能「锐锋」、技能点+10（r2567）。
- **存档/重登**：coins15 1000013746→1000013548（-198）、skill_points 1350→1360、items 22→23、poolTotal['512']=1、totalRecruitCnt 42→43；重启重连（18:56:57 Login）后仍「决胜千里」、保底 10→9、货币/技能点保持（r2569）→ 关闭回主城（r2570）。
- **单测**：`Round167ReplicaPoolRecruitTests`（实抓 492 body 字段、`[493,552]`、errorCode 0、金币-198/技能点+10/poolTotal['512']=1/total+1、落盘 JSON 复核）→ **200 OK**（199→200）。
- **口径精确化**：R155“复刻日历不提供选池/复刻抽卡入口”仅指**复刻日历弹窗**（仍仅预览/推荐、点卡片无反应）；**复刻池作为限时池列于招募页，可直接抽取**。
- **边界 ⚠️**：仅实机 pool 512；511/513/411/412/413 未逐一实机（列表未见其名，是否未滚到/其它名称未知）；概率/保底仍自建（D8 ⚠️）；无服务端代码改动（仅单测）。
- **干净态**：备份 `_save_before_r167.json`；收尾恢复并核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal 无 512/totalRecruitCnt=42；主城（r2570）；服务端运行中。**200 OK**。
- **证据/文档**：`analysis/r167_replica_pool_recruit_evidence.md`、`r167_replica_pool_recruit_live_log.txt`（10 行）、`r167_replica_pool_recruit_live_logcat.txt`（2 行）、图 741–747；清单 D10/复刻日历/本 §CS Round 167、README §138、update-record §163。
- **下一批**：D10 其余复刻池核查/连续招募滑块 → D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印 → D15 判定源（如需运行时打点）。

## CS. Round 168（2026-12-29）：D10 复刻池其余 5 个补入 1288 展示并逐一实机抽卡（203 项测试）

- **目标**：R167 仅实机复刻池 512「决胜千里」；本轮把官方复刻池 411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、513 照夜明玉 补入招募页展示并逐一实机抽卡。
- **服务端改动（`server/hero_recruit.py`）**：`TIME_LIMIT_POOLS` 加入 5 池（22 个）→ `DISPLAY_POOL_IDS` 47→52 → 1288 field1 **46→51** 条（984→**1053 字节**）；`POOL_GROUP` 新增 `411:1036,412:1037,413:1038,511:1041,513:1042`（官方 f50=1000+f16）→ 552 extroInfo/recruitLimit 51→**56**；`POOL_NAMES`/`POOL_COST_CFG`（198/928 帝国币）/`MISSING_GROUP_POOL_IDS` 新增 5 池；412 组 1037 与心愿池 549 同组（同一 featured 英雄 37），仅共享奖励组不冲突。
- **实机（19:02–19:11，图 748–767）**：列表可见 6 个复刻池（活动，29天22小时后结束）；逐一普通招募（198 帝国币，确认弹窗→确定）：
  - 411 争锋集结1：`492 seq=39 body=480018043800500040011001089b032000` → `RecruitHero pool=411 x1 spentSilver=198` → 493(42B)+552 → 4★技能「战争祝福」（r2574–r2577）；
  - 513 照夜明玉：`492 seq=55 …0881042000` → `pool=513` → 2★技能「攻城训练」（r2581–r2583）；
  - 413 机算无遗：`492 seq=65 …089d032000` → `pool=413` → 2★技能「防守训练」（r2584–r2585）；
  - 511 争锋集结2：`492 seq=111 …08ff032000` → `pool=511` → 2★技能「攻城训练」（r2594–r2595）；
  - 412 四海月明：`492 seq=127 …089c032000` → `pool=412` → 3★技能「攻城战术」（r2597–r2598）。
  - 看板：411 吞天鬼谋 / 513 白杆长缨（秦良玉）/ 413 吞天鬼谋 / 511 运筹帷幄 / 412 鬼谷子·芈月，均“10 次普通招募内必得传奇”、198/928。
  - 误触说明：19:07:09 一次点击命中**军神英姿（池 8）**（滚动后位置变化）→ `RecruitHero pool=8 x1 newHeroes=[8] orange=1`（新英雄 8，汉尼拔/赵云动画）；如实记录，随干净存档还原。
- **存档差异**：heroes 15→16（英雄 8）；coins15 1000013746→1000012558（6×198=−1188）；skill_points 1350→1410（+60）；items 22→26（20015×1/20058×2/20056×1/20052×1）；poolTotal 新增 411/412/413/511/513 各 1（+8:1）；totalRecruitCnt 42→48；skills 14 不变。
- **重登保持**：19:09:47 重启→重连恢复结果页（攻城战术/sp1410/帝国币1000012558，r2599）→ 四海月明仍选中、保底 10→9、货币/技能点保持（r2600）→ 列表仍见争锋集结1/2（r2602）。
- **单测**：`Round168ReplicaPoolsDisplayTests` +3（6 池配置+1337 预览 featured；5 新池逐一 492→493+552+落盘 JSON 核对；1288/552 含 6 池）；同步既有池计数断言（46→51、51→56、47→52）→ **200→203 OK**。
- **边界 ⚠️**：复刻池抽取沿用既有自建缺组规则（10% featured + AdvancedHeroRecruitPool 10 英雄/分档技能；5 连/10 连自建保底），概率/保底自建（D8 ⚠️）；复刻日历弹窗内仍无选池/抽卡入口；每池仅单抽 1 次；连续招募滑块未做。
- **干净态**：备份 `_save_before_r168.json`；收尾恢复并核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/totalRecruitCnt=42/hero_arms=[]/无 talents；主城（r2603）；服务端运行中。**203 OK**。
- **证据/文档**：`analysis/r168_replica_pools_display_evidence.md`、`r168_replica_pools_live_log.txt`（22 行）、`r168_replica_pools_live_logcat.txt`、图 748–767；清单 D10/复刻日历/本 §CS Round 168、README §139、update-record §164。
- **下一批**：D10 连续招募滑块/复刻池 5 连 10 连抽查 → D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印 → D15 判定源（如需运行时打点）。

## CS. Round 169（2026-12-29）：D10 连续招募——诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（入口=精锐招募 pool 1, HRPT_Base、493 补 field6、汇总页修复；207 项测试）

- **结论（监督验收 R169 修正）**：D10 连续招募从“协议+单测（R134，入口未定位）”推进为**诊断展示精锐池下实机 ✅**（弹窗→492→493→汇总页）；**默认 51 池下精锐招募隐藏 → 连续招募常态入口不可达；自动停止实机与官方预扣规则 ⚠️；不称闭环**；并修正 R134 入口结论。
- **入口**：连续招募按钮仅在**精锐招募（pool 1，HRPT_Base）** 看板（r2618：普通 500 / 高级 2500 / 连续招募）；传奇现世 pool 2 与 type=4 限时/复刻池无该按钮（r2604/r2574）。`Menu_HeroLotteryMain_UGUI.InitBtnUI` m_BtnContinuous 条件=HRPT_Base；`PopupBox_HeroLotteryContinuous` maxNum=min(上限, GetCostMaxCount)=铜币÷500（`HeroLotteryUtil.GetCostCoinByType` 读 `GetResNumberByType(7)`，与服务器同源）。
- **诊断展示**：env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 临时展示 1/2（1288 1079B/53 池）；默认仍隐藏普通池（1053B/51 池，R32 用户要求不变）。
- **服务端**：① 493 增 `field6 realRecruitNumInContinue`=实际完成次数；② `MAX_RECRUIT_COUNT` 30→9999；③ 诊断展示 env 开关。
- **实机（图 768–781）**：
  - 10 次：`492 seq=59 body=18 4800180138005000400110040801300a2000`={1:1,2:4,3:1,4:0,6:10,7:0,8:1,9:0,10:0} → `RecruitHero pool=1 x10 … spentRes={'resource_id':7,'amount':5000} newHeroes=[83] continueReq=10 continueAct=10 continueStop=False` → 493 192B；铜币−5,000、poolTotal['1']=10、heroes 15→16、items 22→31。
  - 51 次：`492 seq=31 …0130332000`（6:51）→ `x51 … amount=25500 newHeroes=[21,58,41,8,37]` → 493 887B；铜币→343,903、poolTotal['1']=61、total=103、heroes 21、items 48。
  - 687 次：`492 seq=62 body=19 …0130af052000`（6:687）→ `x687 … amount=343500 newHeroes=[17,10,20,88,42,44,12,201,11,39,26,38,36]` → 493 11,692B；铜币→~453、poolTotal['1']=748、total=790、heroes 21→34、items 48→70。
  - 汇总页：修复前 r2623 显示 完成0次/360,000,000（logcat `HeroLotteryUtil.lua:758 nil count`←`PopupBox_HeroLotteryNew.RefreshUI:135`）；补 field6 后 r2628 显示 **完成招募51次/招募消耗25500/分解消耗0·0**；r2636 显示 **完成招募687次/招募消耗343500/分解消耗0·0/获得4星结果：李道玄 x1**。
  - 重登：51 抽后重启（19:29:41 Login）→ HUD 铜币 34.3万（r2629）、精锐招募三按钮+保底文案（r2632）、连续招募弹窗默认 **687次/343,500**（r2635）；`extroByPool['1']={gainedOrange:5,totalRecruitCnt:61,sinceOrange:0,sincePurple:0,pityOrange:0}`。
- **单测**：`Round169ContinuousRecruitTests` +4（实抓 492 字段语义+10 抽→field6=10/铜币/池累计；60 抽>旧上限+普通单抽不写 field6；自动停止 1200 请求 10→2 抽 field6=2；默认隐藏 1/2+诊断 53 池）→ **203→207 OK**。
- **边界 ⚠️（口径：诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️，不称闭环）**：① 精锐招募默认隐藏 → 默认 51 池下连续招募常态入口不可达（本轮诊断 env 实机验证；常驻入口待用户决策）；② 自动停止仅入口余额判定（正常 UI 滑块上限=余额/500，未自然触发；`continueStop` 由 R134+R169 单测覆盖）；官方“过程中自动分解额外铜币耗尽提前停止”未对齐，本服一次性预扣招募费（自建 ⚠️）；③ 奖励总览只汇总绿/蓝/紫英雄/技能卡（10/51 抽仅 5★卡与信物→仅技能点行；687 抽 4★李道玄已渲染；绿/蓝行样本未出现）；④ autoCost>0 汇总未实机（池 1 不产技能卡，autoCost=0/0）；⑤ 748 未提交，687 已覆盖大批量与 MAX 上调。
- **干净态**：备份 `_save_before_r169.json`；恢复后默认模式重启（19:32:57 Login）→ 主城 r2637；开招募 1288=1053B、51 池、无精锐招募（r2638）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/totalRecruitCnt=42/hero_arms=[]/无 talents；服务端运行中。**207 OK**。
- **证据/文档**：`analysis/r169_continuous_recruit_evidence.md`、`r169_continuous_recruit_live_log.txt`（19 行）、`r169_continuous_recruit_live_logcat.txt`（11 行）、`r169_dump_mem.py`、图 768–781；清单 D10/E4/本 §CS Round 169、README §140、update-record §165。
- **下一批**：D16 3618 分解/3655 拓印（装备碎片/分解入口线索）→ D10 复刻池 5 连/10 连 → D15 判定源。

## CS. Round 170（2026-12-29）：D16 装备碎片分解实机闭环——背包「装备碎片」→ 分解弹窗 → 3618 → 3619（熔火石/乌金陨铁）+552（210 项测试）

- **结论**：D16 装备碎片分解（3618 DecomposeArms → 3619 itemRet）从“仅协议/schema（R151）”推进为**实机闭环 ✅**。
- **对象/入口**：装备碎片=ItemConfData type=196 `IT_HeroArmsCore`（itemId 211000–211972 共 61 项，f5=装备 confId 200xxx，q3 稀有/q4 史诗/q5 传说；描述“重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”）。背包 `Menu_Package` 左侧「装备碎片 7/1000」→有碎片时右下「分解」→ `PopupBox_EquipageRefineResolve`（品质筛选：全部/命定/专属/传说/史诗/稀有；待分解/获得材料 熔火石·乌金陨铁；全部放入/分解）。
- **规则**：`Equip_CoreItem_DecomposeRule`：q3→1 熔火石；q4→2 熔火石；q5→20 熔火石+20 乌金陨铁（25034/25035）。
- **服务端**：`equip_arms.py` 新增 `FRAGMENT_QUALITY`/`FRAGMENT_DECOMPOSE_REWARD`/`decompose_arms()`；`game_logic.py` 3618 分支→失败 3619 errorCode=1（NOT_FRAGMENT/ITEM_NOT_ENOUGH/EMPTY_CORE_ITEM）；成功 3619 + 552 + 存档；日志 `DecomposeArms ok consume={…} ret={…}`。
- **实机（图 782–796）**：注入碎片 `211000×3` 竹节弓(q3)、`211004×2` 洞幽羽扇(q4)、`211050×2` 百里剑(q5) → 背包 7/1000；
  - 首次（未实现）实抓 **`3618 seq=28 body=10 0a080a06100308b8f00c`** = `{1:coreItem ItemArray{items:[{itemId:211000,itemNum:3}]}}`（当时回 generic-empty 3619）；
  - 实现后稀有筛选→全部放入（待分解竹节弓×3、预计熔火石3/乌金陨铁0，r2647）→ 19:48:26 `3618 seq=24` 同 body → **`DecomposeArms ok consume={211000:3} ret={25034:3}`** → 3619(31B)+552；HUD 熔火石 3（r2650）、背包装备碎片 4/1000（r2651）；
  - 全部装备碎片筛选（r2653）→全部放入（百里剑×2+洞幽羽扇×2、预计 44/40，r2655）→ 19:52:12 **`3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c`** → **`DecomposeArms ok consume={211050:2, 211004:2} ret={25034:44, 25035:40}`** → 3619(39B)+552；HUD **熔火石 47 / 乌金陨铁 40**（r2656）、背包装备碎片 0/1000（r2657）；稀有筛选空显示 DecomposeTips+前往锻造（r2652）。
  - 存档：碎片键移除，`25034=47`、`25035=40`；**重连保持**：19:53:31 重启重连→背包「全部」见 熔火石×47、乌金陨铁×40（r2660）。
- **单测**：`Round170DecomposeArmsTests` +3（实抓 body→3 熔火石+落盘核对；三品质 47/40；错误请求拒绝且不改档）→ **207→210 OK**。
- **边界 ⚠️**：① 碎片为**注入**——装备碎片来源（重复获取装备→碎片 `EquipTransformDone`/锻造重复处理、`heroArmsInfo.coreTotalCnt`、满仓 1000 提示与「前往分解」跳转）未实现/未实机；② 3618 不校验锁定；命定/专属碎片按品质同表（_Fate 档未单独实机）；itemRet 未附 time（与 reset 同口径）；③ 弹窗左侧列表同会话不即时刷新（关开正确）；④ 未实机 全部取消/逐项点选/满仓/说明弹窗。
- **干净态**：备份 `_save_before_r170.json`；恢复后默认重启（19:56:28 Login）→ 主城 r2661；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/skill_points=1350/poolTotal 同 R168/totalRecruitCnt=42/hero_arms=[]/无 talents；无 211000/211004/211050/25034/25035；服务端运行中。**210 OK**。
- **证据/文档**：`analysis/r170_decompose_arms_evidence.md`、`r170_decompose_arms_live_log.txt`（16 行）、`r170_scan_coreitem_scripts.py`、图 782–796；清单 D16/本 §CS Round 170、README §141、update-record §166。
- **下一批**：D10 复刻池 5/10 连抽查（6 池）→ D16 仅入口明确且一轮可闭环时做 → D15 判定源。

## CS. Round 171（2026-12-29）：D10 复刻池 5 连实机抽查（6 池）——高级招募 928 → recruitType=2 → 5 抽（212 项测试）+ R169 口径修正

- **R169 口径修正（监督验收）**：连续招募统一口径为“**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️**”，**不称闭环**；D10 行、README §140、update-record §165、§CS Round 169、E4、HEADER、证据文件均已修正（`analysis/r171_fix_r169_wording.py`，提交 `1fb8677`）。
- **本轮实机（默认 51 池、无 env，20:13–20:24，图 798–805）**：6 复刻池逐一「高级招募 928 帝国币」→ 确认「是否消耗 928帝国币 开始招募?」（r2666）→ 492 `recruitType=2 (HRT_Five)` → 服务端 x5 → 493+552 → 结果页/新英雄展示：
  - 513 照夜明玉：`seq=198 body=17 4800180438005000400110020881042000` → `pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50`；
  - 413 机算无遗：`seq=214 …089d032000` → `x5 spentSilver=928 newHeroes=[38] skillPoint+50`；
  - 411 争锋集结1：`seq=240 …089b032000` → `x5 … newHeroes=[36]`；
  - 511 争锋集结2：`seq=254 …08ff032000` → `x5 … newHeroes=[41]`；
  - 412 四海月明：`seq=282 …089c032000` → `x5 … newHeroes=[37]`；结果 5 卡：战争祝福/正义裁决/铁壁/吕布/攻城训练（r2683）；
  - 512 决胜千里：`seq=311 …0880042000` → `x5 … newHeroes=[44]`（左慈展示 r2686）。
  - 存档：coins15 1000013746→**1000008178**（−5568=6×928）；skill_points 1350→**1650**（+300）；heroes 15→**21**（36/37/38/41/42/44）；items 22→**39**；poolTotal 六池**各=5**；total 42→**72**；extroByPool 各 gainedOrange=1/total=5。
  - 重登保持：重启重连（20:23:10）→ 左慈展示→列表仍选决胜千里、HUD 1000008178、poolTotal/total/sp 保持（r2686/r2687）。
- **10 连 ⚠️ 不可达**：客户端仅 HRT_Single/HRT_Five/HRT_Continue（无 HRT_Ten）；HeroMainRecruit_TenMore 文案=「高级招募」；看板仅 普通 198/高级 928/快速招募开关（r2684）→ 10 连无入口（本轮实机仅 5 连 recruitType=2；服务端 recruitType=3 仅既有单测）。
- **单测**：`Round171ReplicaPoolsFivePullTests` +2（实抓 492 body 字段→`[493,552]`/5 抽/无 field6/金币−928/技能点+50/poolTotal['513']=5/total+5/落盘核对；6 池逐一 5 连合计 −5568/+300/+30、poolTotal 各 5）→ **210→212 OK**。
- **干净态**：恢复 `_save_before_r171.json` → 默认重启（20:24:28 Login）→ 主城 r2688；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；服务端运行中（默认模式）。**212 OK**。
- **证据/文档**：`analysis/r171_replica_pools_five_pull_evidence.md`、`r171_replica_pools_five_pull_live_log.txt`（20 行）、`r171_fix_r169_wording.py`、图 798–805；清单 D10/本 §CS Round 171、README §142、update-record §167。
- **下一批**：D16 仅入口明确且一轮可闭环时做（装备碎片来源/3655 拓印）→ D15 判定源 → D10 剩余（连续招募常态入口待用户决策；10 连无入口）。

## CS. Round 172（2026-12-29）：D16 装备碎片来源闭环——锻造重复装备→转化为碎片→背包分解（3618）→熔火石/乌金陨铁 180/180（214 项测试）

- **结论**：补齐 R170 边界“碎片为注入”——实现并实机验证**重复获取装备→转化为对应装备碎片**，与 R170 分解串成完整链路（无碎片注入）。
- **服务端**：`equip_forge.py` 新增 `ARM_TO_FRAGMENT`（61 项；HeroArmsConf 200000–200087→ItemConfData type=196 碎片 211000–211972，f5=装备 confId）；`forge()` 维护 owned_confs（现有 arms + 本批前面新获得），重复 cid 不再新增实例、改为 +1 碎片入包并累计 `fragments`；`game_logic` 日志/493 note 追加 `fragments=…`、空 arms 容错。
- **实机（20:30–20:38，图 806–815；仅锻造材料 25031/25032 各 200 为注入）**：
  - 铁匠铺→装备锻造（r2690）→ 快速锻造+锻造五次 → 快速填充 50/50（r2693）→ 3 批「锻造五次」，492 均 33B `6801100208914e580062100a06101908c8c3010a06101908c7c301380018144004`（`seq=45/57/64`）：
    - 批1：`arms=[1:200050,2:200056,3:200053] fragments={211050:1,211053:1}`；
    - 批2：`arms=[4:200051,5:200055,6:200052] fragments={211053:1,211050:1}`；
    - 批3：**`arms=[] fragments={211050:2,211055:1,211052:2}`**（5 次全重复）。
  - 合计：6 件唯一装备（200050/200056/200053/200051/200055/200052，无重复实例）+ 9 个碎片（百里剑×4/六韬讲义×2/凌天凤冠×2/徐氏残虹×1，均 q5）；材料 200→125/125。
  - 背包→装备碎片 **9/1000**（r2701，4 类）→「分解」→切「全部装备碎片」→全部放入（r2703：待分解 9、预计 **熔火石 180 / 乌金陨铁 180**）→ 分解：实抓 `3618 seq=105 body=34 0a200a06100208ecf00c0a06100208edf00c0a06100108eff00c0a06100408eaf00c` → `DecomposeArms ok consume={211052:2,211053:2,211055:1,211050:4} ret={25034:180,25035:180}` → 3619(41B)+552；HUD 180/180（r2704）。
  - 存档：mats 125/125、hero_arms=6、碎片清空、`25034=180、25035=180`；重连（20:37:17）后装备碎片 0/1000（r2706）、背包「全部」见 白云母125/熔火石180/乌金陨铁180/秘银125（r2707）。
- **单测**：`Round172ForgeDuplicateFragmentsTests` +2（直接 forge 两批确定性 rng：新装备 [200056]、碎片 {211050:2,211051:1,211052:1}、6 件唯一 confId、材料 150/150；handler 两批 patch random.choice：第二批 5 重复→arms 仍 5、碎片 {211050:2,211051:1,211052:1,211055:1}、落盘 JSON 核对）。同步更新 R150 两项（`len(arms)+frags==次数` 等）→ **212→214 OK**。
- **边界 ⚠️**：① 锻造材料为注入（25031/25032 各 200；正常获取未实机）；② 客户端锻造结果页卡片区仍空白（R150 遗留），未看到 `EquipTransformDone`“已转为装备碎片/已转化”文案实机展示——转化以背包碎片计数/服务端日志 fragments/分解/存档重登为准；③ 仅实机池 10001（6 件 q4），10002/限时池未实机；自动分解蓝色精粹不触发（无蓝装）；④ `heroArmsInfo.coreTotalCnt` 仍留空、满仓 1000/前往分解未实机；⑤ 精炼消耗碎片与 3655 拓印未做。
- **干净态**：恢复 `_save_before_r172.json` → 默认重启（20:38:17 Login）→ 主城 r2708；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；无 25031/25032/25034/25035/211xxx；服务端运行中。**214 OK**。
- **证据/文档**：`analysis/r172_forge_duplicate_fragments_evidence.md`、`r172_forge_duplicate_fragments_live_log.txt`（15 行）、图 806–815；清单 D16/本 §CS Round 172、README §143、update-record §168。
- **下一批**：D16 精炼消耗碎片 或 3655 拓印（入口明确且一轮可闭环时）→ D15 判定源 → D10 剩余。

## CS. Round 173（2026-12-29）：D16 装备精炼 Refining 实机——3674→3675+552、同名/同品阶碎片、节点链、重置返还（218 项测试）

- **结论**：装备详情「精炼」→`Menu_EquipageRefine` 节点图→`PopupBox_EquipageRefineWeapon` 选碎片→**3674**→服务端真实扣碎片/推进节点/写 `refiningInfo`→**3675 空 ack+552**；修复前 generic-empty 仅客户端本地成功（r2714 对照）已消除。
- **协议/配置**：`3674 {1: armsId, 2: repeated ItemInfo}`；实抓 `08011206100108eaf00c`、`08011206100108ecf00c1206100108edf00c`。`ArmsRefiningConfig` 59 武器线性链（百里剑 15 节点 101→102→201→301→302→401→…→1001）；costType1 同名（HeroArmsConf f22）、2 同品阶（武器品质 f2：q1→{1}、q2→{2}、q3→{3}、q4→{3,4}、q5 命定未解锁→空；`REFINING_SAME_LEVEL_POOL`）；costNum；prev 前置。
- **服务端**：`equip_arms.py` +`refining()`/`load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`_fragment_arm_quality()`；`server/arms_refining.json`（`analysis/r173_build_refining_config.py` 生成）；`game_logic.py` +3674 分支；`reset_arm` 返还键 str。
- **实机（20:57–21:32，图 816–835；测试前置注入 6 装备+6 类碎片各 10；重置确认前注入 attrGroup）**：
  - 21:17:29 `3674 seq=32`（211050×1）→ `Refining ok node=101(寻常一) costType=2 costNum=1 consume={211050:1} left=9 curNode=101`；3675(21B)+552(11460B)。
  - 21:19:54 `seq=61`（211051×1 太阿剑碎片）→ `node=102(寻常二) consume={211051:1} left=9 curNode=102`；unlocked [101,102]（同品阶任意）。
  - 21:22:22 `seq=37`（211050×1）→ `node=201(初锻) costType=1 consume={211050:1} left=8 curNode=201`（同名）。
  - 21:23:21 `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（211052×1+211053×1）→ `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left=9/9 curNode=301`；unlocked 4 节点、usingCoreInfo 4 项。
  - 存档碎片 60→55；重开详情“寻常二”（r2745）；图谱刷新初锻解锁“消耗同名装备碎片 9/1”（r2746）、初锻弹窗仅百里剑碎片（r2747）、初锻成功专属效果文案（r2749）；初锻一“消耗传说、专属或命定装备碎片 57/2”（r2750）、混搭 2/2（r2752）、成功（r2753）。
  - 重置联动：ResetRight 培养消耗 **六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2**（r2754）→ 确认（r2756）→ `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → 3660(55B)+552；存档 arm1 基础字段、碎片恢复 10×6；重置成功 r2757、列表/重连后“寻常” r2758/r2759。
- **单测**：`Round173RefiningTests` +4（实抓 body 原样；连续/拒绝/混搭/落盘；错误路径+全 15 节点神兵 isFullRefining+REFINING_FULL+3659 返还；品质池）→ **214→218 OK**；修 R149 固定随机、R161 str 键。
- **边界 ⚠️**：① 装备/碎片与重置前 attrGroup 为测试前置注入（未同会话串“锻造→精炼”）；② 属性 attrId 战斗数值表 AOEPBIN 未还原，未计入英雄/部队属性（仅 refiningInfo+客户端文案展示）；③ 实机 4/15 节点（神兵满精炼/3–5 个多材料仅单测）；实机仅 q4 百里剑品质池（q1/q2/q3/命定 q5 单测；NFUE_HeroArmsQualityChange 自建未解锁）；④ 无雕纹时客户端 ResetRight.lua:188 attrGroup nil（R161 遗留；4006 is_cleared 实机无效已回退）；ResetSucc.lua:161 config nil 返还明细 ⚠️ 遗留；⑤ 3655 拓印/3607 ForgeArms/Curve/符文石/雕纹未做；⑥ 客户端本地成功文案沿用图谱选中节点（第 2 次显示“寻常一”，服务端已推进 102；重开/图谱刷新正确）。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:32:15 重连）→ 主城 r2760/r2765；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；无 25031/25032/25034/25035/211xxx；服务端运行中。**218 OK**。
- **证据/文档**：`analysis/r173_refining_evidence.md`、`r173_refining_live_log.txt`（31 行）、`r173_build_refining_config.py`、图 816–835；清单 D16/本 §CS Round 173、README §144、update-record §169。
- **下一批**：D16 3655 拓印 或 3607 ForgeArms（入口明确且一轮可闭环时）→ D15 判定源 → D10 剩余。

## CS. Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机——3655→3656+552、同品质 100% 迁移、自动重置、目标继续精炼、重置返还（220 项测试）

- **结论**：装备详情左下「拓印」→`PopupBox_EquipageChange`（当前装备/目标装备/同品质列表/消耗材料 熔火石1200 乌金陨铁240）→ 确认弹窗 → **3655** → 服务端真实扣材料/迁移养成/清空源/目标已培养先自动重置返还 → **3656 空 ack+552** → “拓印成功”；修复前 generic-empty 仅客户端本地成功（r2770 对照）已消除。
- **协议/配置**：`InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore?}` → `InheritArm_S2C` 空；实抓 `body=4 08011006`（1 百里剑→6 丈八蛇矛辟岳）、`08011003`（1→3 凌天凤冠），itemCore 未传。HeroArmsConf f7 inheritCost（按目标 conf：q1 熔火石300/q2 600/q3–q5 熔火石1200+乌金陨铁240）；f2 同品质；HeroArmsMiscConf f62–65（源需已培养、目标已培养先自动重置、12h CD/每赛季前 2 次无冷却）。
- **服务端**：`equip_arms.py` +`load_inherit_config()/_arm_growth_keys()/inherit_arm()`（ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH；目标已培养先 reset_arm 返还；扣目标 inheritCost；源 refiningInfo/curveInfo/attrGroup/stoneInfo 深拷贝到目标并清空源）；`server/arms_inherit.json`（`analysis/r174_build_inherit_config.py` 生成）；`game_logic.py` +3655 分支。
- **实机（21:37–21:49，图 836–852；测试前置注入 6 装备+6 类碎片各 10、材料 25034=1300/25035=300、重置前 attrGroup）**：
  - 弹窗：消耗 0/0 红 1200/240（r2767）；材料注入后 HUD 1300/300 变绿 + 预览（r2774）；确认弹窗 r2768；材料不足客户端仍发 3655 → 服务端校验。
  - 21:39:27 `3655 seq=39 08011006` → generic-empty（修复前，r2770 本地“拓印成功”无效果）。
  - 21:42:30 `3655 seq=37 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={} itemCore=None` → 3656(21B)+552；源清空、目标 cur101/usingCoreInfo 211050×1；材料 1300→100/300→60；源详情“寻常”（r2778）、目标“寻常一”（r2782）。
  - 目标继续精炼：21:45:00 `3674 seq=68 body=10 08061206100108f0f00c`（211056×1）→ `Refining ok armsId=6(丈八蛇矛辟岳) node=102(寻常二) consume={211056:1}` → 成功“寻常二 +2”（r2786）；usingCoreInfo=[{101:211050×1},{102:211056×1}]。
  - 目标重置：重置页培养消耗 丈八蛇矛辟岳×1 + 百里剑×1（r2787，HUD 100/60）→ 确认（r2788）→ 21:46:24 `3659 seq=28 body=2 0806` → `ResetArms ok armsId=6 confId=200056 itemRetRefining={211050:1,211056:1}` → 3660(39B)+552；碎片 211050→11、211056→10；重置成功 r2789。
  - 自动重置：21:48:42 `3655 seq=37 08011003`（→凌天凤冠 已培养 211052×1）→ `autoReset={'itemRetRefining':{211052:1},'cleared':['refiningInfo']}`、目标得源进度、211052 10→11、材料 1300→100/300→60（r2794 拓印成功 凌天凤冠 寻常一）。
  - 未培养太阿剑作源：按钮灰+提示“该装备没有进行任何培养，无法进行拓印”（r2790，未发请求）。
- **单测**：`Round174InheritArmTests` +2（实抓 body 原样→迁移/扣材料/552 解码/落盘/目标继续精炼 102/重置返还；自动重置返还 211052、品质不匹配 q4→q1/q3/q5、源未培养、同 arm、未知装备/目标、材料不足 1199）→ **218→220 OK**。
- **边界 ⚠️**：① 装备/碎片/既有精炼进度/材料 25034/25035/重置前 attrGroup 为测试前置注入；② 12h 冷却/每赛季前 2 次无冷却/`seasonInheritCount` 未持久化（自建不校验冷却，实机走无冷却分支）；③ 雕纹等比转化/符文石卸下镶嵌未实现（原样深拷贝，实机仅精炼）；④ 自动重置未使重置功能进入冷却；⑤ 源穿戴英雄驻防/战斗限制为自建近似（实机源均未穿戴）；⑥ 实机仅 q4 目标（1200+240），q1/q2 成本与 q5→q5 成功未实机；⑦ 3607 ForgeArms、3649–3654 Curve、符文石、图鉴/说明未做；ResetSucc.lua:161 config nil 与 ResetRight 无 attrGroup nil 为 R161 遗留；⑧ 成功面板阶段文案可能缓存滞后（r2776 显示“寻常”，重开详情/下一次成功 r2794 为“寻常一”）。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:49:12 重连）→ 主城 r2795；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；无 25031/25032/25034/25035/211xxx；服务端运行中。**220 OK**。
- **证据/文档**：`analysis/r174_inherit_arm_evidence.md`、`r174_inherit_arm_live_log.txt`（19 行）、`r174_build_inherit_config.py`、图 836–852；清单 D16/本 §CS Round 174、README §145、update-record §170。
- **下一批**：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石（入口明确且一轮可闭环时）→ D15 判定源 → D10 剩余。

## CS. Round 175（2026-12-29）：H7 排行榜个人势力值榜实机——506→507+936 简报、单机自身 1 条、其余榜空榜（222 项测试）

- **结论**：主城「排行榜」→ `Menu_Rank`；实抓 `506 LordRankDetail seq=53/26 body=4 08341000`（rankId=52, province=0）→ 507 `{rankId, selfRankInfo, rankInfoArray, selfProvinceRank}` + `936 SubscribeEntity uids=[self]` → 937 简报 → “个人势力值排行榜 / 我的势力值 848915 / 全榜排名 1 / 洲排名 1 / 本地领主 九野 848915”（r2802/r2812）；修复前 generic-empty 507 → 我的势力值 0/未上榜/暂无数据（r2800 对照）。
- **协议/页签 rankId**：`506 {1:rankId,2:province,3:extraQueryInfo,4:seasonFaction}` → `507 {1:rankId,2:selfRankInfo,3:rankInfoArray,4:selfProvinceRank}`；DetailRankInfo {1:rankValue,2:rankNo,3:profileType,4:uid,8:modifyTime}；`504→505` overview。实机：个人-势力值 52、个人-战功 57、个人-首占 59（+`queryOccupyResource.resourceLv` 5/6/8/9 级：`083b10001a040a020805/06/09`）、联盟-势力值 11、联盟-战功 58、联盟-战力 5。
- **服务端**：`game_logic.py` +504/506：仅 rankId 1/52/54 返回本角色（rankValue=totalPower=p.power+发展方略加成、rankNo=1、selfProvinceRank=1、profileType=2、uid=self）；联盟榜/个人战功/首占仅 `{1:rankId}` 空榜；日志 `LordRankDetail rankId=… -> self …/empty`。
- **实机（22:00–22:10，图 853–862）**：个人-势力值 52 → 自身第 1 行（r2812）；初版全榜自报导致联盟榜假联盟行“联盟名字最多八个字_七水流域_t 999 999 848915”（r2804）、首占占位行“01-22 03:35:53/安德里_t/100000/5”（r2808/r2811）、战功列填 848915（r2803）→ 修正空榜：首占 r2813 “全服/我的占领最高等级 0 级/未上榜/尚无人占领该等级资源点”；个人战功 r2816 “我的战功 0/洲排名 未上榜/暂无数据”（全榜排名 1 为客户端默认）；联盟 r2817 “您还未加入联盟…/暂无数据”。
- **单测**：`Round175LeaderboardTests` +2（实抓 08341000→507 字段/self/entries/selfProvinceRank/504→505/936→937 本地领主；联盟 11/58/5、战功 57、首占 59 extra → 空榜）→ **220→222 OK**。
- **D16 勘查（未实现 ⚠️）**：雕纹 `PopupBox_EquipageCarveExchange`（r2797，消耗 熔火石100+乌金陨铁20/当前雕纹次数 0/进入雕纹）→ 实抓 `3649 StartCurve body=2 0801` → 3650 generic-empty → `Menu_EquipageCarve.lua:306 currentCurve nil`（缺 3650 mapId+552 curveInfo；地图/节点/属性组/青石刻刀/里程碑多层，未实现）；符文石点槽位 → `Menu_EquipageCameoMess`（r2801，3 槽+镶嵌）可开、3678–3687 未实现；3607 ForgeArms 无 UI 调用方（实机锻造走 492）。
- **边界 ⚠️**：① 单机无其他真实玩家 → 仅本角色 1 条（无 NPC 假榜，全榜/洲排名=1 因仅 1 人）；② 仅个人势力值类 1/52/54 有数据（rankValue=totalPower 自建）；战功/首占/联盟榜空榜（对应系统未实现）；官方统计口径/奖励/周榜总榜/洲筛选未还原；③ 504 已实现+单测但实机流程只发 506/936；④ 空榜战功页“全榜排名 1”为客户端默认；⑤ 本轮排行榜在干净存档实机，装备/材料注入仅用于 D16 勘查；收尾恢复 `_save_before_r173.json` → 默认重启（22:10:05 重连）→ 主城 r2819；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035/25036。**222 OK**。
- **证据/文档**：`analysis/r175_leaderboard_evidence.md`、`r175_leaderboard_live_log.txt`（76 行）、图 853–862；清单 H7/本 §CS Round 175、README §146、update-record §171。
- **下一批**：D16 雕纹 Curve（需内存转储取 Menu_EquipageCarve/地图脚本 + 552 curveInfo）或符文石 → D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 176（2026-12-29）：D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649→552+3650 地图实机渲染；3653→3654 节点激活/青石刻刀（224 项测试）

- **结论（部分实机，不称闭环）**：装备详情「雕纹」→ `PopupBox_EquipageCarveExchange`（当前雕纹次数 0/消耗 熔火石100+乌金陨铁20/进入雕纹）→ 实抓 `3649 body=2 0801` → 服务端扣材料/选图/赠刀/写 curveInfo → **[552, 3650]** → `Menu_EquipageCarve` **正常打开并渲染雕纹地图**（map 11/4/12/10/7/3 实机；r2826 map12 16/20 青石刻刀无报错）；点节点 → 实抓 `3653 body=6 108ec4060801`（map7 point 107022）/`10efa4060801`（map3 point 103023）→ `CurvePoint ok pen 15→14/20、pointState 激活、totalAttrs 汇总` → `3654(23B)`+552 → r2830 节点点亮、连线 100%/后继 60%。**但激活节点后客户端 `Pan_EquipageCarveItem.lua:78 attr nil`（SetStates）→ 节点属性展示/英雄属性/终点奖励/属性组/3698 未完成 ⚠️**。
- **协议/配置**：3649 `{1:armId}`→3650 `{2:mapId}`+552；3653 `{1:armId,2:pointId}`→3654 `{1:success,2:curveEnd}`+552；552 恒发 `curveInfo(4)`（无数据 mapId=0）；`server/arms_curve.json`（`analysis/r176_build_curve_config.py`：20 地图/374 节点/20 属性/20 档位/4 消耗行/4 里程碑）；`analysis/r176_dump_mem.py` 转储 r176mem 得 carve 脚本。
- **服务端**：`server/equip_curve.py` +`start_curve/curve_point/_point_effect`；`player_data.py` +`_curve_info_bytes` 恒发 curveInfo；`game_logic.py` +3649（失败 3650 errorCode=1；成功 `[552, 3650]`）/3653（失败 3654 `{1:false}`；成功 3654 `{1:true}`+552）与日志。
- **实机（22:12–22:33，图 863–865；装备/材料注入）**：修复前 22:13:53 3649→generic-empty→`currentCurve nil`；顺序 `[3650,552]`→pointCfg nil、pointState 缺失→pointStates nil；修正后 StartCurve map 11/4/12/10/7/3（cost={25034:100,25035:20}，pen 13/16/14/16/15）；22:27:27 `3653 seq=30 108ec4060801`→`CurvePoint ok mapId=7 pointId=107022 pen=15/20 active=[107011,107022] totalAttrs=[{attId:40101,attVal:0.0014}]`→3654(23B)+552、r2830 点亮/100%/60%；22:29:36 `10efa4060801`→map3 point 103023；state=2 无报错但不点亮已回退。
- **单测**：`Round176CurveTests` +2（StartCurve→[552,3650]/字段/材料 1300→1200/300→280/552 解码/落盘/CURVE_IN_PROGRESS/ITEM_NOT_ENOUGH；CurvePoint→[3654,552]/success/pen/pointState/effect 40201/totalEffect/552 解码/POINT_LOCKED/ALREADY_ACTIVE/NOT_FOUND/NO_PEN/NO_CURVE）→ **222→224 OK**。
- **边界 ⚠️**：**未闭环**——激活节点 `Pan:78`、节点属性/英雄属性未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum，不发扣 25036）、必成功（f7/失败概率提升未用）、attId/档位/品质→cost 行；无 3651/3652 属性组、3698/3699 里程碑、curveEnd/结束奖励、次数上限/冷却；装备/材料注入；符文石 3678–3687、3607 未做；收尾恢复 `_save_before_r173.json` → 默认重启（22:32:31 重连）→ 主城 r2836；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。**224 OK**。
- **证据/文档**：`analysis/r176_curve_evidence.md`、`r176_curve_live_log.txt`（42 行）、`r176_build_curve_config.py`、`r176_dump_mem.py`、图 863–865；清单 D16/本 §CS Round 176、README §147、update-record §172。
- **下一批**：D16 雕纹收尾（对齐 SetStates 属性结构→节点属性/totalEffect/终点奖励/属性组/3698）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 177（2026-12-29）：D16 雕纹 Curve 收尾【主链路实机 ✅】——修 Pan:78 / Menu:442·453 / prePoint OR；map9 全链路终点+结束弹窗；属性累计/重启保持（225 项测试）

- **结论（主链路实机 ✅；其余 ⚠️ 未闭环）**：修掉 3 处根因后，雕纹「装备详情→PopupBox_EquipageCarveExchange→3649→[552,3650]→Menu_EquipageCarve 地图→逐节点 3653 激活→右下属性行累计→终点 curveEnd→PopupBox_EquipageCarveResult」**完整实机通过、全程无 Lua 报错**；map 9 实机 8 次激活（109022/031/041/051/061/071/081/091）pen 17→9/20，结束弹窗 消耗 8、激活 9 节点、属性提升 武力攻击+0.57%、谋略攻击+0.38%、武力防御+0.57%、谋略防御+0.52%，与存档 totalEffect 完全一致；重启后重进状态保持（r2846）。
- **根因/修复**（`server/equip_curve.py`）：
  1. `Pan_EquipageCarveItem.lua:78 attr nil`：`InitListCarveItem` 遍历 pointState 调 `SetNetData/SetEndAttrData` 初始化 `self.attr`（取 effect 首项）；→ `start_curve` 写地图**全部节点**到 pointState（state=0+预计算 effect），激活置 state=1，effect 汇总仅 state==1。
  2. `Menu_EquipageCarve.lua:442 itemCtrlData nil`/`:453`：`InitCarveArrts(equipData.attrGroup)` 建 `carveItemCtrl[attId]` 与 `carveResultData.curattrs[attId]`；`RefreshTotalEffect`/`AddAttrs` 按 attId 查表。→ `start_curve` 写 `arm.attrGroup(6)` 4 行 `{attGroupId:1..4, attId:q*10000+101/102/201/301}`（品质4→40101/40102/40201/40301），552 随 arm 下发；`curve_point` 兜底补写。
  3. `prePoint` 语义：`lastActivePointId`=最大 state==1 pointId；`OnClickCarveNode` 校验 `lastActivePointId ∈ prePoint`（文本“只能选择与当前节点相连的下一列节点进行激活”）；多前置=路径汇入“任一”。→ `_last_active()` + `if pre and last_active not in pre → POINT_LOCKED`；`curveEnd` 后继判定同规则。
- **服务端**：`equip_curve.py` +`_ATTR_SLOTS`/`attr_group_for`/`_last_active`，start_curve/curve_point 修改如上；`game_logic.py` 3649/3653 分支结构不变（仍 `[552,3650]`、`3654+552`）。
- **实机（22:39–22:56，图 866–874；装备/材料为测试前置注入）**：阶段 A：22:40:24 3649→map2 `…1002` pen 20/20，r2837 逐节点属性/终点 +0.190% 无 Pan:78；22:40:46 `3653 10869d060801`（102022）→ ok pen 19/20、r2838 点亮/100%/60%，但 Menu:442/453（attrGroup 缺失）。阶段 B：22:45:17 `3649 0801`→map9 `…1009` pen 17/20、r2839 4 行属性 +0%；22:45:38 `10ded3060801`（109022）→ pen 16/20、r2840 谋略防御 +0.14/4%；22:46:13/24/30 `10e7d3060801`/`10f1d3060801`/`10fbd3060801`（109031/041/051）→ pen 15/14/13；22:46:36 `1085d4060801`（109061）旧规则 POINT_LOCKED（r2843 弹窗）；试点 109023 被客户端本地校验拦截（无请求）。阶段 C：22:49:51 重启重进 r2846 状态保持（4 节点/13 刀/0.19/0.19/0.19/0.14）；22:51:23/30/45 `1085d4060801`/`108fd4060801`/`1099d4060801`（109061/071/081）→ pen 12/11/10、r2847 链 6 节点 属性 0.38/0.19/0.19/0.33；22:51:57 `10a3d4060801`（109091 终点）→ `CurvePoint ok pen=9/20 curveEnd=True` → 3654 25B `…08011001` → r2849 结束弹窗（消耗 8、激活 9 节点、+0.57/+0.38/+0.57/+0.52%）；存档 totalEffect `40101:0.0057/40102:0.0038/40201:0.0057/40301:0.0052`。阶段 D：r2850 回详情 4 槽「未解锁」⚠️；r2851 免费继承弹窗；22:53:21 `3698 seq=73 0801`→generic-empty 3699→r2852 结果弹窗（消耗 11、激活 8 节点）但 unlockedTimes 未变 ⚠️。
- **单测**：`Round176CurveTests` 断言同步（全节点 pointState 19 条/attrGroup 4 行/552 解码/落盘/激活 totalEffect）＋新增 `test_curve_chain_or_pre_and_curve_end_round177`（图 2 全链 8 节点 OR 前置至终点 102091、回头拒绝 POINT_LOCKED、pen 15→7、curveEnd 仅终点、totalEffect 累加、落盘/552）→ **224→225 OK**。
- **边界 ⚠️**：未闭环：3698 免费继承/`unlockedTimes`、3651/3652 属性组切换（`PopupBox_EquipageCarveReplace` 未在 r176mem 取得）、详情页雕纹区 4 槽「未解锁」展示、雕纹结束不清 currentCurve（二次开雕/次数上限/冷却未验证）、英雄属性加成数值联动未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功（f7/失败概率未用）、attId/档位/品质→cost 行、prePoint OR、attrGroup 4 行固定映射；装备/材料为注入；符文石 3678–3687、3607 ForgeArms 未做；收尾恢复 `_save_before_r173.json` → 默认重启（22:55:37 重连）→ 主城 r2854；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。**225 OK**。
- **证据/文档**：`analysis/r177_curve_evidence.md`、`r177_curve_live_log.txt`（43 行）、图 866–874；清单 D16/本 §CS Round 177、README §148、update-record §173。
- **下一批**：D16 剩余（3651/3652、3698/`unlockedTimes`、详情页雕纹区、二次开雕/上限）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 178（2026-12-29）：D16 雕纹续【次数循环实机 ✅】——3698 免费继承、二次/三次开雕、消耗行区间修正、totalEffect 跨次累计、结束时清空 currentCurve（228 项测试）

- **结论（次数循环实机 ✅；3651/3652 仍 ⚠️ 未实机）**：3698 免费继承（`unlockedTimes 0→1→2`）、继承后弹窗转正常态、二次/三次开雕（`curveTimes=1` 收 100+20、`=2` 收 200+40）、消耗行按客户端区间规则修正、`totalEffect` 跨次累计（实机 武力防御 +0.85/4%）、`curveEnd` 清空 `currentCurve`（map11 全链至终点、结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%）、离开未结束雕纹确认→结果弹窗、详情雕纹区 3 槽+1 槽「未解锁」（重进刷新）均实机通过、全程无 Lua 报错；`ChooseCurveProperty 3651/3652` 属性组切换未实机/未实现 ⚠️。
- **协议/配置**：`UnlockMilestoneCurveTimes_C2S{armsId}→S2C{}`（实抓 3698 `body=2 0801`）；`ChooseCurveProperty_C2S{armId,propId,subsId}→S2C{}`（未实机）；客户端 `PopupBox_EquipageCarveExchange.InitUI`：`carveTime=curveTimes`、`carveMaxTimes`=里程碑锁表（stage 6/8/9/10→unlockNum 2/4/6/99）中 `stage<=playerBaseInfo.milestoneId` 最大值；`playerBaseInfo.milestoneId=Clamp(MilestoneNtf 14,1,#MilestoneOpenTimeConf 12)=12` → carveMaxTimes=99；文案 `EquipCarve_CarveCanInherit_#2` 的 {0}=curveTimes、{1}=阶段12、{2}=min(curveTimes,carveMaxTimes)（r2856=1/12/1、r2868=2/12/2）；消耗行 `minTimes<=curveTimes<=maxTimes` 首次命中（r2861 100+20、r2871 200+40）。
- **服务端**：`server/equip_curve.py` +`_CURVE_MILESTONE_NTF_ID=14`/`_MILESTONE_OPEN_TIME_ROWS=12`/`curve_player_stage()`/`carve_max_times()`/`unlock_milestone_curve_times()`；`_cost_items_for` 区间首次命中；`start_curve` 写 `currentCurve.baseAttrs`；`curve_point` `totalEffect=baseAttrs+本图 state==1 effect`、`end` 清空 `currentCurve`（mapId/penNum/maxPenNum=0、pointState=[]）；`game_logic.py` +3698 分支（失败 `3699 errorCode=1`；成功 `[3699(空),552]` + 日志）。
- **实机（22:58–23:17，图 875–886；测试档 `_save_r178_curve_test.json` 注入）**：r2855 详情 3 槽+未解锁；r2856 免费继承；23:06:53 `3698 seq=31 0801`→`UnlockMilestoneCurveTimes ok armsId=1 unlockedTimes=1/1 curveTimes=1 maxTimes=99`→3699+552→r2860 结果弹窗（消耗0/激活0节点/属性提升 0.57/0.38/0.57/0.52）；r2861 正常弹窗 当前次数1/100+20；23:08:49 `3649 seq=24 0801`→`StartCurve ok mapId=11 curveTimes=2 cost={25034:100,25035:20} pen=20/20`→r2863 map11 20/20、属性行保留 0.57/0.38/0.57/0.52；23:10:48–23:12:53 8 次 3653：`10ade3060801/10b7e3060801/10c1e3060801/10cbe3060801/10d5e3060801/10dfe3060801/10e9e3060801/10f3e3060801`（111021/031/041/051/061/071/081/091，pen 19→12）→`curveEnd=True`→3654 25B→r2867 结束弹窗 消耗 8/激活 9 节点/属性 +0.57/+0.38/+0.71/+0.38%；存档 currentCurve mapId=0、totalEffect 0.0057/0.0038/0.0071/0.0038；r2868 文案“已解锁2次…继承到2次”→23:13:35 `3698 seq=53 0801`→`ok unlockedTimes=2/2 curveTimes=2 maxTimes=99`→r2871 弹窗 当前次数2/200+40→23:14:18 `3649 seq=64 0801`→`StartCurve ok mapId=11 curveTimes=3 cost={25034:200,25035:40} pen=17/20`；23:14:33 `10ade3060801`→totalAttrs 40201:0.0085→r2873 武力防御 **+0.85/4%**；返回→r2874 确认→r2875 结果弹窗（消耗1/激活2节点/+0.14%）；r2876 旧值→r2877 重进详情刷新 0.85/0.38。
- **单测**（`Round176CurveTests` 3→6 项 → **225→228 OK**）：chain 更新（结束清 currentCurve/totalEffect 保留/552/存档）；+`test_unlock_milestone_curve_times_round178`（阶段/上限、3698→[3699,552]、field7、落盘、NO_CURVE_TIMES、NO_CURVE、ARM_NOT_FOUND）；+`test_cost_row_selection_and_second_start_round178`（区间选行、二次开雕实收 100/20、costs 200/40、ITEM_NOT_ENOUGH）；+`test_curve_total_effect_accumulates_across_carves_round178`（base+本图=0.0071、552/落盘）。
- **边界 ⚠️**：① `ChooseCurveProperty 3651/3652` 未实机未实现（`m_BtnChange`→`PopupBox_EquipageCarveReplace` 未定位；点击图标/弧/标题/红点均命中 m_BtnCarve→Exchange；脚本未在 r176mem）；② 3698 自建（unlockedTimes+=1；上限 min(curveTimes,carveMaxTimes)=99；错误码 ARM_NOT_FOUND/NO_CURVE/UNLOCK_LIMIT/NO_CURVE_TIMES）；③ 结束时清空 currentCurve 为推断自建；④ 属性上限（attrUpLimit 0.04=4% 封顶/满值 10%）未实现，累计超 4% 未验证；⑤ 英雄属性加成联动未验证；⑥ 详情 4 槽由 cfg.idx 1..4 定位（攻击/武力防御/谋略防御/生命），第 4 槽生命无数据→「未解锁」，详情不随 552 自动重建（重进刷新）；⑦ 自建保持：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum 不扣 25036）、激活必成功、attrId/档位映射、prePoint OR、attrGroup 4 行固定映射；装备/材料注入；符文石 3678–3687、3607 未做；⑧ 收尾恢复 `_save_before_r173.json` → 默认重启（23:16:55 重连）→ 主城 r2880；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。
- **证据/文档**：`analysis/r178_curve_evidence.md`、`r178_curve_live_log.txt`（45 行）、图 875–886；清单 D16/本 §CS Round 178、README §149、update-record §174。
- **下一批**：D16 收尾（3651/3652 属性组切换、属性上限/满值、英雄属性联动）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 179（2026-12-29）：D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️】——3 槽/选择弹窗 + 3678 MountStone（231 项测试）

- **结论（镶嵌/替换/卸下/冷却实机 ✅；3680–3687 等 ⚠️ 未闭环）**：装备详情「符文石」3 槽 → `Menu_EquipageCameoMess` → 槽 → `PopupBox_EqiupageCameoChange`（按槽类型过滤 `userAttr.stoneInfo.stones`，r2884 列出注入的 3 枚方石 辉石·旭 等 + 词条 英雄谋略 0.25）→ `3678 MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}` → 3679（空）+552：实抓 `1803100108012000`（镶嵌 opType=0）→ `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → r2887 左槽显示辉石·旭/基础属性 英雄谋略 0.25/按钮「替换」；实抓 `1803100108012001`（卸下 opType=1）→ `removed=[3] mounts=[]` → r2891 槽清空；卸下写 `coolDownExpireSec=now+43200` → r2894 辉石·旭显示「镶嵌冷却」；镶嵌/卸下前确认框 r2885/r2886/r2890 实机。
- **配置**（APK 解密 `analysis/r179_build_stone_config.py` → `server/arms_stone.json`）：ArmsStoneConf 10（`{1:tid,2:type,3:rank}`；实机 r2884 证实 f2=type/f3=rank）、ArmsStoneShowConf 40（showId→名称/图标，5=辉石·旭）、ArmsStoneSlotConf 3（方[0,3]/六角[1,3]/圆[2,3]）、StonePropConf 284、StoneScoreRank 6、StoneDecompose（1000/2000/5000/10000）、StoneMisc（f2=43200=12h）、Compose 7/Entries 9/Attribute 3。
- **协议**：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→S2C{}`；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{1:slotIdx,2:stoneId}],4001:cleared}`。
- **服务端**：新增 `server/equip_stone.py`（`mount_stone` 镶嵌/替换/卸下/冷却/错误码；`add_stone` 测试辅助；`slot_types`/`cooldown_seconds`）；`server/player_data.py` Player +`stones/stones_next_uid/stone_auto_decompose`、`_stone_info(p)` 发 `stoneInfo(191)`（cleared 全量）、`_hero_arms_info` 发 arm field8（cleared+mountStones）；`server/game_logic.py` +`t==3678` 分支（失败 3679 errorCode=1 不改档；成功 `[3679(空),552]` + 日志）；`server/arms_stone.json`；`analysis/r179_dump_mem.py` 转储 `analysis/r179mem`（1GB 本地）取 Cameo 脚本。
- **实机（23:22–23:37，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石）**：r2881 详情符文石槽 → r2882 CameoMess 3 槽（左方/上六角/右圆）→ 左槽 r2883「方形符文石镶嵌」空弹窗（暂无符文石…）；下发 stoneInfo 后 r2884 列出 3 方石（辉石·旭/英雄谋略 0.25）；镶嵌 → r2885 绑定提示 → r2886 `PopupBox_EquipageCameoHint`（12小时冷却提示）→ 23:33:08 `3678 seq=29 body=8 1803100108012000` → `MountStone ok slot=1 stoneId=3 opType=0` → 3679+552 → r2887；点槽 r2888 → 替换 r2889（左已镶嵌/右请选择/前往合成/卸下/替换）→ 卸下 r2890 确认 → 23:34:10 `3678 seq=44 body=8 1803100108012001` → `removed=[3] mounts=[]` → r2891 清空；冷却重挂/卸下（23:35:44 `3678 seq=26 …2000`、23:36:09 `3678 seq=35 …2001`）→ stone3 `coolDownExpireSec=1798601769` → r2894「镶嵌冷却」。
- **单测**（`Round179StoneTests` +3 → **228→231 OK**）：配置/slot/conf/show/props/decompose；stoneInfo(191)（字段、properties double、locked、未镶嵌无 armsId/weared、arm 无 field8、干净档仅 cleared）；3678 镶嵌/类型不符/已镶他处/锁定/替换/六角→slot2/卸下/12h 冷却 & STONE_COOLDOWN/ARM_NOT_FOUND/SLOT_INVALID/STONE_NOT_FOUND/BAD_STONE/NO_MOUNT/552 与落盘。
- **边界 ⚠️**：① 未实现 ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecomposeStone 3684/3685、ChangeStoneLockState 3686/3687（`Req_*Stone_A2S` 与 `Menu_EquipageCameoSynthesis`/`Menu_Package_Cameo` 未实机）；② 符文石获取途径（清剿秘宝盗贼/活动/合成/分解产出）未做 → 注入；③ 词条数值→英雄/部队属性/战力/评分/拍卖绑定未验证；④ 官方 3678 处理未抓到：opType 0/1、同槽替换旧石自动卸下、冷却 43200s、错误码自建 ⚠️；⑤ 槽位里程碑解锁未验证；⑥ 收尾恢复 `_save_before_r173.json`（期间误触招募/引导致存档短暂污染 52 英雄/197 抽，已重新恢复）→ 默认重启 → 文件核对干净档 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/stones=[]/无 211xxx、25031/25032/25034/25035、25036；客户端自动重启进入新手引导巡游（HeroTrial/MilitaryExercise/ProfessionMain…），**本轮未截到干净主城终图** ⚠️。
- **证据/文档**：`analysis/r179_stone_evidence.md`、`r179_stone_live_log.txt`、`r179_build_stone_config.py`、`r179_dump_mem.py`、图 887–897；清单 D16/本 §CS Round 179、README §150、update-record §175。
- **下一批**：D16 符文石收尾（3680–3687 + 获取途径 + 词条联动）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 180（2026-12-30）：D16 符文石收尾【3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 仅协议+单测 ⚠️】——背包符文石页 + 分解弹窗 + 合成界面（233 项测试）

- **结论（分解/锁定/合成实机 ✅；3684 自动分解等 ⚠️ 未闭环）**：背包符文石页 `Menu_Package_Cameo`（r2920）→ `PopupBox_EquipageCameoResolve` 分解（r2922/r2923）→ `3682` 实机；`3686` 锁定/解锁实机（锁形/批量分解置灰/重启保持 r2959）；铁匠铺「符文石合成」`Menu_EquipageCameoSynthesis`（r2939/r2940）→ `3680` → 结果页 r2951 + 列表刷新 r2952/r2957。
- **配置/规则**（`server/arms_stone.json`，APK 解密）：`StoneDecomposeConfData` rank→铜币 1000/2000/5000/10000（`coins["2"]`）；`ArmsStoneComposeConfData` 7 行 (rank1,rank2)→结果 rank 权重（(0,0) 9500/500、(0,1) 7000/3000、(0,2) 4000/4000/2000、(1,1) 0/9700/300、(1,2) 0/5000/5000、(2,2) 0/0/9700/300、(3,3) →3；实机 r2947 预览 ◆3%/◆97%）；`ArmsStoneEntriesComposeConfData` 9 行 (rank1,rank2)→词条数权重 f5/f6/f7=P(0/1/2 词条)；`ArmsStoneShowConfData` 按 f2=rank 分组（rank1 showId 5–8 辉石·旭/曦/晖/炽）；`StoneMiscConfData{10..14}`=蒙尘/传承/衍变/粹炼/点石成金。自建 ⚠️：同类型、rank≥1、未锁/未镶；结果 tid=112000+rank*10+(type+1)（rank3→112031）、showId 取该 rank 首组 4 个、词条从两石 properties 并集随机取 k 个（propVal 取大）、productScore=100+100*rank、desc 固定 `Equipment_Stone_ComposeResult0`；一次多对批量原子校验；分解/锁定/自动分解错误码与优先级自建。
- **协议**：`DecomposeStone_C2S{1:repeated int64 stoneId(packed)}→S2C{1:int64 num}`；`ChangeStoneLockState_C2S{1:stoneId,2:bool state}→S2C{}`；`SetAutoDecomposeStone_C2S{1:bool autoDecompose}→S2C{}`；`ComposeStone_C2S{2:repeated ComposeStoneItem{1:stoneId1,2:stoneId2}}→S2C{3:repeated ComposeStoneResItem{1:newStoneId,2:desc}}`。实抓：`3682 seq=65/25 body=4 0a020201`、`3682 seq=26 body=3 0a0104`；`3686 seq=57 10010802`、`seq=61 10010803`、`seq=68 10000803`、`seq=81 10010808`；`3680 seq=34/26 body=6 120408031006`；实现后 3683 体 `08d00f`=2000/`08e807`=1000；3681 体 `1a220808121e`+`Equipment_Stone_ComposeResult0`；响应组合 `[3683,552]`/`[3687,552]`/`[3685,552]`/`[552,3681]`。
- **服务端**：`server/equip_stone.py` +`_varints_from_field/decompose_stone/change_lock_state/set_auto_decompose/_show_ids_of_rank/_parse_compose_items/_weighted/compose_stone`；`server/game_logic.py` +3680/3682/3684/3686 分支（日志 `ComposeStone ok …`/`DecomposeStone ok …`/`ChangeStoneLockState ok …`/`SetAutoDecomposeStone ok …`）；`server/tests/test_protocol.py` +`test_decompose_lock_auto_round180`/`test_compose_stone_round180`。
- **实机（23:54–00:28，图 899–921；测试档 `_save_r179_stone_test.json` 补 1 枚辉石）**：r2920 符文石 4/300→r2921 锁形→r2922 分解弹窗→r2923 全部放入 铜币 2000→r2926 分解后弹窗未刷新→r2934 重进 2/300→r2935 锁形（3687+552）→r2936 解锁→r2939 铁匠铺「符文石合成」→r2940 合成界面→r2943 2 枚辉石→r2946/r2947 添加+预览→r2948 占位结果页（generic-empty 3681）→r2951 结果页（新石辉石·晖/「蒙尘」/英雄谋略 0.25）→r2952 列表仅新石→r2957 背包 2/300→r2959 重启后锁形保持→r2960 全部放入仅未锁（铜币 1000）→r2961 弹窗未刷新→r2963 **1/300**（仅锁定辉石·晖）。
- **单测**（`Round179StoneTests` +2 → **232→233 OK**）：3686 锁/解锁/552 field7、锁石分解 STONE_LOCKED、已镶分解 STONE_MOUNTED、`3682 0a020201`→num=3000/铜币/落盘、3684 true/false 与 autoDecompose field2；合成确定性 rng（rank/词条/并集/showId/tid/desc/newId/consumed）、`send(3680)`→`[552,3681]` 解出 newStoneId=9+desc、失败 STONE_LOCKED/STONE_TYPE_MISMATCH/BAD_STONE/STONE_NOT_FOUND/STONE_RANK_TOO_LOW/空体/STONE_MOUNTED、多对批量原子拒绝与两对成功（resItems 14,15）。
- **边界 ⚠️**：① 3684 自动分解仅协议+单测，无实机 UI 入口（r180mem 全量脚本未见 `SetAutoDecomposeStone` 调用，仅 C# 名 + 红点键 `MCR_AutoDecomposeStone`），自动分解触发未做；② 合成仅 ComposeResult0「蒙尘」，传承/衍变/粹炼/点石成金 未实现；③ 客户端现象（非服务端）：r2947 预览词条显示 10%/10%/10%（配置 (1,1)=1000/8000/1000）+「属性名字 9.99~99.99」+ `RefreshRight` L561 Lua 报错（不影响合成）；分解弹窗 3683+552 后不自动移除条目（r2926/r2961，重进/重启正确 r2934/r2963）；④ 批量合成 `PopupBox_EquipageCameoBatch`、快速合成 `m_FastFlag`、合成界面「上锁」`m_BtnLock`、结果页「去镶嵌」、分享 `Menu_Share` 未实机；⑤ 获取途径未做 → 符石为测试档注入；词条→属性/战力/评分/拍卖未验证。
- **证据/文档**：`analysis/r180_stone_evidence.md`、`r180_stone_live_log.txt`（37 行）、`r180_dump_mem2.py`/`r180_dump_mem3.py`、图 899–921；清单 D16/本 §CS Round 180、README §151、update-record §176。
- **下一批**：D16 剩余收尾（3684 入口/自动分解触发、合成其余状态/批量/快速合成、词条联动、获取途径）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 181（2026-12-30）：D16 符文石收尾 2【批量合成 4 对→4 石 / 快速合成 / 合成界面上锁 实机 ✅；比较器词条限制、去镶嵌 ⚠️】——`PopupBox_EquipageCameoBatch` + `PopupBox_EquipageCameoSucc`（234 项测试）

- **结论（批量/快速/上锁实机 ✅；官方合成词条语义、去镶嵌等 ⚠️）**：`Menu_EquipageCameoSynthesis`「批量合成」→ `PopupBox_EquipageCameoBatch`（4 对配对+预览）→ 确认 → `3680` 一次 4 对 → 4 枚新石 → `PopupBox_EquipageCameoSucc`「合成成功」4 卡 → 列表刷新；快速合成开关（m_TogFast）→ 单对 3680 → 结果页直接呈现；合成列表「上锁」→ `3686`；「去镶嵌」仅关闭合成界面回铁匠铺。
- **实机（00:33–00:42，图 923–936；10 枚测试石）**：r2970 列表 9 枚（多词条）→ r2971/r2972/r2973 批量弹窗空列表（`troopA`/`heroB` nil）→ r2974/r2975 批量列表 4 对+预览 → r2976 确认「将使用8枚符文石合成4枚符文石」→ r2977「合成成功」4 卡（弈石·山/辉石·旭/辉石·曦/辉石·炽 + 蒙尘）→ r2978 重渲染空（heroB nil）→ r2979 列表刷新 5 枚 → r2981 快速合成✔+两石预览 → r2982 结果页（辉石·晖/蒙尘/英雄谋略 0.25）→ r2983 去镶嵌回铁匠铺 → r2984/r2985 合成界面选中+上锁。
- **抓包**：批量 `3680 seq=33 body=24 12041001080a120410050804120410030802120410080807` = 4 对 `[(10,1),(4,5),(2,3),(7,8)]` → `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,show11,rank2,[propId4]),(12,112011,show5,rank1,[propId4]),(13,112011,show6,rank1,[propId2]),(14,112012,show8,rank1,[])]` → `[552(11917B), 3681(165B: 4×{1:newStoneId, 2:"Equipment_Stone_ComposeResult0"})]`；快速 `3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ `[552, 3681(57B: new=15)]`；上锁 `3686 seq=73 body=4 080b1001`（{1:11,2:true}）→ `[3687, 552]`。
- **客户端比较器限制 ⚠️**（r181mem `PopupBox_EquipageCameoBatch` 44 chunks；`SortMatchTypeFirst` chunk 452–495）：每枚可合成石须同时含英雄词条与兵种词条，缺兵种 → `:483 troopA nil`；缺英雄 → `:481 heroB nil`；否则列表空「无可合成的符文石」。统一配置「英雄谋略 propId2 + 剑士武力攻击 propId4」后正常。我方 R180 自建合成规则可产出 0/1 词条石（本轮 id11/12 仅兵种、id13 仅英雄、id14 无词条）→ 批量弹窗重渲染再报 `heroB` nil（r2978）；官方词条类型/数量语义待对照（后续可考虑保证结果 ≥1 英雄 + 1 兵种）。
- **客户端预览/报错**：单合成预览 r2981 品质 ◆0%◆3%◆97%◆0%（与 (1,1) 权重吻合）但「属性名字 9.99~99.99 100%」+词条 10%/10%/10%；批量预览词条 2/1/0 词条=0%/40%/60%、属性范围 0.50~2.00 / 0.50%~2.00%（与配置 1000/8000/1000 不符，客户端）；`PopupBox_EquipageCameoSucc:132` Lua 报错不影响 4 卡展示；无词条产物显示空白属性行。
- **服务端/测试**：本轮无服务端代码改动（R180 `compose_stone` 已支持 repeated pairs/原子校验/`[552,3681]`）；`server/tests/test_protocol.py` +`Round179StoneTests.test_batch_compose_round181`（实抓批量/快速报文解码、4 对结果与 tid/rank/showId/desc、剩余 [6,9,11,12,13,14] 与落盘、`3686 080b1001`→3687+552/locked、锁定后批量整体拒 STONE_LOCKED）→ **233→234 OK**。
- **边界 ⚠️**：官方合成语义未完全还原（类型限制/tid-showId/词条并集与 propVal 取大/desc=ComposeResult0 自建；仅 ComposeResult0「蒙尘」；未做结果属性值按 rank 区间重随）；批量弹窗「筛选」/「词条数量优先」/「详情>」/`PopupBox_EquipageCameoPlans` 未实机；结果页「去镶嵌」仅回铁匠铺；3684 自动分解无 UI 入口（R180）；获取途径未做（注入）；词条→属性/战力/评分未验证。
- **证据/文档**：`analysis/r181_stone_evidence.md`、`r181_stone_live_log.txt`（15 行）、`r181_dump_mem.py`、图 923–936；清单 D16/本 §CS Round 181、README §152、update-record §177。
- **下一批**：D16 剩余（合成词条语义/结果规则、3684 入口、获取途径、词条联动）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 182（2026-12-30）：E3 通用道具扩展【资源道具实机 ✅；建造/科技加速协议+单测 ⚠️】＋ D16 雕纹 3651/3652 入口仍不可达 ⚠️（235 项测试）

- **结论**：E3 资源道具（type=1/2/3/4，24 种）实机 ✅（背包使用→178→552→HUD/存档）；建造/科技加速道具（type=11 f5=2/3）服务端+单测已实现，但客户端背包无「使用」按钮 → 未实机 ⚠️；技能点道具（type=69/20000）无使用按钮未实现；治疗加速 6050–6055 不支持（C5 未做）。D16 雕纹 `ChooseCurveProperty 3651/3652` 入口仍不可达（r182mem 确认无绑定）→ 未实现、未实机 ⚠️。
- **配置**（ItemConfData 解密）：资源道具 101/111/121/131/141/151=1/1000/10000/50000/100000/200000（木材），食物 102 系、石头 103 系、黄金 104 系同理（f22=1）；type=11 f5=2 建造 6020–6025（300/3600/7200/28800/43200/86400s）、f5=3 科技 6002=60s/6030–6035、f5=4 训练 6003/6040–6045、f5=5 治疗 6050–6055；type=69 技能点 20000（f22=9999）。
- **服务端**：`server/player_data.py` +`RESOURCE_ITEM_REWARDS`/`BUILD_SPEEDUP_ITEMS`/`TECH_SPEEDUP_ITEMS`；`use_item` 资源（stock += 每份×数量、`resource_cap` clamp）/建造（build_queue 最早到期事件 speed_up_ms += → finish_due_queues）/科技（castle_tech_queue → advance_castle_tech）；无队列 NO_BUILD_QUEUE/NO_TECH_QUEUE 不扣道具；6050 仍 ITEM_USE_UNSUPPORTED。`test_protocol.py` +`EconomyTests.test_use_item_178_resource_build_tech_speedup_round182` → **234→235 OK**。
- **实机（00:59–01:04，r2991–r3011，图 938–951；测试档 `_save_r182_item_test.json` 注入）**：r3003「1万木材×2」使用数量 2/2 → 使用 → 确认 → `178 seq=106 body=4 08791002`（{1:121,2:2}）→ `UseItem id=121 number=2 -> ok (resource)` → `[552,179]`；HUD 木材 171万→173万（r3004）、items 121→0；食物 `178 seq=131 087a1001`→186万（r3009）；石头 `seq=140 087b1001`→193万；黄金 `seq=144 087c1001`→171万；黄金 114 `seq=154 08721001`→172万（r3010/r3011）；存档 resources 1732302/1862443/1931100/1720302、items 121/122/123/124/114 均 0。注入队列自然到期：r3001「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101,2)]`、`CityEventFinish queue=1 completed=[7]` → building7 10→11、castle_tech{'101':2}。
- **未实机 ⚠️**：6020「5分钟建造加速×2」选中右栏仅描述「使用后减少计时器中5分钟剩余时间」（r3005）、无使用数量/使用按钮（r3006）；技能点 20000 同样无按钮（r3007）；治疗加速 6050 未支持 → 队列加速实机路径仍为 454（B6）。
- **D16 3651/3652 ⚠️**：详情雕纹区 `m_BtnChange` 被 `m_BtnCarve`（Exchange）覆盖：~70 点自动扫描（图标/名字/数值/红点/标题/边缘）几乎全部打开 `PopupBox_EquipageCarveExchange`（r2992），余无响应；免费继承 3698 → 雕纹结束结果弹窗（r2996）4 卡点击仅关闭；属性总览（r2994）无更换入口。r182mem（`analysis/r182_dump_mem.py`，pid 55255，基址 `0x469ca000000`）：`PopupBox_EquipageCarveReplace` 未加载；`PopupBox_EquipageCarveResult` 仅 4 chunks（`m_BtnChange` 只 SetVisible，无 OnClick 绑定/无 Replace 引用）→ 入口不可达、未实现。
- **边界 ⚠️**：建造/科技加速 178 自建规则未实机（客户端限制）；技能点道具未实现；资源加算/上限 clamp 自建、测试注入；3651/3652 未实现（协议 `{armId,propId,subsId}` 已确认）。
- **证据/文档**：`analysis/r182_item_evidence.md`、`r182_item_live_log.txt`（13 行，00:59:53–01:04:29）、`r182_dump_mem.py`、图 938–951；清单 E3/D16/本 §CS Round 182、README §153、update-record §178。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 183（2026-12-30）：I5 稳定性/存档损坏恢复【`.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅；长稳仅分钟级 ⚠️】——`PlayerStore` 存档健壮性（238 项测试）

- **结论**：`PlayerStore` 新增 `.bak` 轮转、损坏隔离（毫秒时间戳防覆盖）、`.bak` 自动回滚、主档缺失从 `.bak` 恢复、`utf-8-sig` BOM 容忍、`.tmp`+`fsync`+`os.replace` 原子写；实机 3 次人为损坏（BOM 40B / 截断 54B / 截断 45B）均在服务启动/登录时隔离损坏档并从 `.bak` 回滚到干净档（15 英雄/22 道具/coins15=1000013746），主档被重写合法；30s RSS 58.6→58.5MB 稳定；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0、客户端重连成功。小时级长稳未做 ⚠️，I5 仍 ⚠️（改善未全绿）。
- **改动**（`server/player_data.py::PlayerStore`）：`_bak_path`、`_read_player_file`（`utf-8-sig` + 根节点对象校验）、`_quarantine`（`corrupt-<ms>[-n].json`）；`save()` 合法旧主档轮转入 `.bak.json`（损坏主档不覆盖备份），`.json.tmp` + `flush` + `fsync` + `os.replace`；`get_or_create()` 损坏→隔离→`.bak` 回滚（`recovered …`）→否则新建；主档缺失但 `.bak` 合法→恢复；`reload()` 损坏返回 None。
- **单测**（`Round183StabilityTests` +3 → **235→238 OK**）：轮转（`.bak`=上一份/主档=最新、无 tmp）、主档损坏隔离+回滚（7003=5、主档重写、`.bak` 保留、内容原样）、双坏新建角色+≥2 份隔离、主档缺失从 `.bak` 恢复；30 次连续 save（主档逐次一致/`.bak`=29/无 tmp）+ `reload` 合法/损坏；BOM 容忍（不触发隔离）。
- **实机（01:10–01:15，r3013–r3017；图 953–956）**：01:10:10 登录生成 `.bak`(15149B)+主档(15222B)；损坏#1 BOM 40B → `corrupt-1798564251542.json` + `recovered … heroes=15` → Login+552 → r3014；损坏#2 截断 54B → `corrupt-1798564316527.json` + `.bak` 回滚 → 主档重写 15222B → r3015；损坏#3 截断 45B → `corrupt-1798564460796.json` + `.bak` 回滚（`analysis/r183_recovery_stdout.log` 留存两行 `player_store` 日志）→ r3016；长稳 30s RSS 58.6/58.6/58.5MB；3 次重启循环 RSS 57.5/57.5/57.0MB、主档 15221B 合法、15 英雄/22 道具/coins15 不变、tmp 0、客户端 01:13:43 重连成功；收尾恢复干净档（主档与 `.bak` 均 15222B 干净）+ 清 `.corrupt-*` → r3017。
- **边界 ⚠️**：长稳仅分钟级（未做小时/天级与内存曲线）；`.bak` 仅上一份合法档（连续坏写/双坏退化为新角色并保留 `.corrupt-*`）；`reload()` 不自动回滚；损坏为人工写坏模拟（BOM/截断）；测试 `.corrupt-*` 已清理。
- **证据/文档**：`analysis/r183_stability_evidence.md`、`r183_stability_live_log.txt`（24 行，01:10:01–01:14:20）、`r183_recovery_stdout.log`、图 953–956；清单 I5/本 §CS Round 183、README §154、update-record §179。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、获取途径、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余；I5 可补小时级长稳。

## CS. Round 184（2027-01-01）：E3 宝箱/补给道具实机 ✅（15 种奖励组）＋ 随机符文石箱等 11 种缺奖励组 ⚠️——`item_boxes.json` + `use_item` 宝箱分支（239 项测试）

- **结论**：E3 新增「宝箱/补给」道具（ItemConfData type=18 useType=1）——背包「打开」→ `178` → 服务端按官方奖励组发放资源/道具 → `[552,179]`；实机 5 次（201×2、202、205、100506 成功，25041 随机符文石箱因奖励组 3000111 缺失被拒并弹错）；15 种可开、11 种缺奖励组 ⚠️。
- **配置**：`analysis/r184_build_box_config.py` → `server/item_boxes.json`：201→101×50000+102×50000；202→+103×50000；203/30001/30002→木/食/石/金各 50000；205/206/207→木/石/金各 700000/850000/1000000；208/209/210→各 2000000/2500000/3000000；100506–100509→141/143/144（10 万木/石/金资源道具）×1/2/3/5。缺失组 11 种：25005–25008（1702801–1702804）、25038–25040（3000104–3000106）、25041/25042/25043/25046（随机符文石箱 3000111–3000115）→ `meta.missing_groups`。
- **服务端/测试**：`server/player_data.py` +`_BOX_CONFIG`/`load_box_config()` + `use_item` 宝箱分支（奖励 itemId∈`RESOURCE_ITEM_REWARDS` → `resources[key].stock += 每份×数量`（`resource_cap` clamp）；其它 → 入背包；返回 `reward-box`）；`test_protocol.py` +`EconomyTests.test_use_item_178_reward_boxes_round184` → **238→239 OK**。
- **实机（2027-01-01 21:06–21:11，r3018–r3028；图 957–966；测试档 `_save_r184_box_test.json` 注入 201×2/202/205/100506/25041）**：202「2级资源宝箱」→ `178 seq=50 body=5 100108ca01` → `ok (reward-box)` → HUD 木220→225万/食288→293万/石295→300万（r3021/r3022）；205「高级战功补给」→ `178 seq=56 100108cd01` → 木/石/金各+70万→295/370/289万（r3023）；25041「稀有随机符文石箱」→ `178 seq=65 100108d1c301` → `ITEM_USE_UNSUPPORTED` → 客户端「protoId: 178 errorCode: 1」（r3024）⚠️；201×2「1级资源宝箱」→ `178 seq=72 100208c901`（{1:201,2:2}）→ 木305万/食303万（r3025/r3026）；100506「10万资源宝箱」→ `178 seq=81 1001089a9106` → 木315/石380/金299万（r3027/r3028）；存档 resources 1=3152690/2=3037707/3=3806364/4=2999690、items 201/202/205/100506=0、25041=1。
- **环境注记**：R183 收尾后环境挂起约 2 天 20 小时（2027-01-01 21:06 恢复）；服务端常驻 RSS 16.4/42.9MB、客户端 21:06:55 自动重连 Login 成功；离线产出按 7200/h 结算（木 168→220 万，r3019）。
- **边界 ⚠️**：11 种缺奖励组宝箱未实现（含随机符文石箱=符文石游戏内获取途径，奖励组 3000111+ 在已解密分片缺失）；资源类奖励直接入资源/其它入背包为自建规则（官方 178 宝箱处理未抓包；无「恭喜获得」明细弹窗，仅 HUD/背包刷新）；useType=4 的 type=18 道具（7201 生铁X30/17300 内政官宝箱等）不支持；测试为注入。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]）→ r3029 干净主城；`analysis/r184_box_evidence.md`、`r184_box_live_log.txt`（12 行）、图 957–967；清单 E3/D16/本 §CS Round 184、README §155、update-record §180。
- **下一批**：D16 剩余（3651 入口再探/官方合成词条语义、随机符文石箱奖励组补全、词条联动）→ D15 判定源 → H7 其余榜 → D10 剩余。

## CS. Round 185（2027-01-01）：D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）——`Round173RefiningTests` 回归固化（240 项测试）

- **结论**：R173 已实现精炼（3674→3675+552）并实机前 4 节点（101/102/201/301）；本轮实机推进余下 **11 节点（302→1001 神兵）** 至 `isFullRefining=True`，验证满精炼后重复精炼 `REFINING_FULL` 拒绝与 `3659` 重置返还联动；服务端**无代码改动**，新增 1 个回归单测固化全链序列（239→240 OK）。
- **实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982 + 终图 983；测试档 `_save_r185_refine_test.json` = R179 测试档 + arm1 `refiningInfo` cur=301 + 碎片 211050/51/52/53/55/56 各 60）**：百里剑 200050 详情→精炼区→`Menu_EquipageRefine`（r3033 自动选中初锻二 302）→每节点「精炼」→`PopupBox_EquipageRefineWeapon`→「一键放入」→「精炼」→成功→空白继续→返回详情→重进刷新（r3037 定型 401）。**实抓 3674 均为 `body=10 08011206 10<costNum> 08eaf00c`（211050×costNum）**：
  - **302 初锻二** `seq=47` ×2 → left=58 cur=302（r3036）；**401 定型** `seq=62` costType=1 ×2 → 56 cur=401（r3038）；**501 定型一** `seq=71` ×3 → 53（r3039）；**502 定型二** `seq=80` ×3 → 50（r3040）；**601 砺锋** `seq=90` ×3 → 47（r3041）；**701 砺锋一** `seq=99` ×4 → 43（r3042）；**702 砺锋二** `seq=104` ×4 → 39（r3043）；**801 赋灵** `seq=113` ×4 → 35（r3044）；**901 赋灵一** `seq=123` ×5 → 30（r3045）；**902 赋灵二** `seq=132` ×5 → 25（r3046）；**1001 神兵** `seq=141` ×5 → left=20 `curNode=1001 full=True`（21:22:24，r3047/r3048）。每次成功服务端回 `3675`（21~22B，note=refining-u1-nXXX）+ `552`（~11925–12088B，note=`RootAttrNtf(refining arms)`）；11 节点耗 211050 40 枚（60→20）。
  - 存档：`refiningInfo={curNodeId:1001, isFullRefining:true, unlockedNodeId:[101,102,201,301,302,401,501,502,601,701,702,801,901,902,1001], usingCoreInfo:[15 项]}`；211050=20、211051/52/53/55/56=60。
  - **满精炼后再精炼被拒**：图谱缓存仍可点精炼，实抓 **`3674 seq=151 body=10 08011206100508eaf00c`**（211050×5）→ `Refining rejected armsId=1 node=None: REFINING_FULL` → `3675 (39B) note=REFINING_FULL` → 客户端「protoId: 3674 errorCode: 1」（r3049）；存档未变（211050=20、cur=1001、full=True）。
  - **3659 满精炼重置**：详情左下重置图标 (90,997) → `PopupBox_EquipageResetRight`（r3056：培养消耗 熔火石 100、乌金陨铁 20、百里剑碎片 42、太阿剑 1、凌太凤冠 1、六韬讲义 1）→「重置」(1495,1000) → 确认弹窗 r3057（「本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置？」）→「确认重置」(1145,791) → **`3659 seq=179 body=2 0801`** → `ResetArms ok armsId=1 confId=200050 itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660 (74B) note=reset-arms` + `552 (11727B) note=RootAttrNtf(reset arms)` →「重置成功」r3058（神兵→神兵）；碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520；arm1 `refiningInfo/curveInfo/attrGroup/stoneInfo` 清空（仅余 confId/createdAt/equippedHeroId/uniqueId）。
  - **刷新展示**：重建详情 r3055 精炼「神兵」+「满」+ 神兵专属效果（「装备英雄处于连击状态时有30%概率普通攻击3次。装备英雄的装配追击技能触发概率提升1.5%。」+ 孙权专属冲锋/连击/暴击伤害 +2% 最多 5 层 6 秒）；重置后 r3060 精炼「寻常」（连击 20% 初始效果）+ 雕纹四格「未解锁」。
- **客户端缓存 ⚠️**：成功界面点空白后图谱仍显示旧节点/精炼按钮；详情同会话不刷新（r3053 仍显示「初锻一」+ 25% 连击旧效果，实际服务端已神兵）；需返回重进详情/图谱才刷新（r3055）。满精炼后图谱缓存仍可点「精炼」，由服务端 `REFINING_FULL` 拒绝兜底。
- **单测**：`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（301 起 11 节点全用 211050→1001/full/15 节点/211050=20；`08011206100508eaf00c`→REFINING_FULL 不改档；`0801`→3660+552，itemRetRefining={211050:42,211051:1,211052:1,211053:1}、itemRet={25034:100,25035:20}，碎片 211050=62/211051-53=61、25034=2100/25035=520，arm 培养字段清空并落盘）→ **239→240 OK**（`Round173RefiningTests` 4→5 项）。
- **边界 ⚠️**：前 4 节点（101/102/201/301）为 R173 实机、本轮未重跑；`refiningInfo`/`attrGroup`/`curveInfo`/碎片为测试前置注入（未在同一会话从锻造一路跑到神兵+重置）；精炼属性 attrId 战斗数值表 AOEPBIN 未还原→**未计入英雄/部队战斗数值**（仅客户端文案展示）；重置返还公式（usingCoreInfo/totalCurveCosts 原样返还）为自建、重置冷却/赛季前 2 次免费未实现；重置成功弹窗仅显示 神兵→神兵（无逐项返还明细，D16 既有口径「重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️」保持）。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]/无 talents/无 211xxx）→ r3061 干净主城（图 983）；日志 `analysis/r185_refine_live_log.txt`（52 行，21:15:29–21:25:41）、证据 `analysis/r185_refine_evidence.md`。
- **下一批**：D16 剩余（3651/3652 入口仍不可达=外部阻塞，R178/R182 已实证；随机符文石箱奖励组 3000111–3000115 缺失；转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。

