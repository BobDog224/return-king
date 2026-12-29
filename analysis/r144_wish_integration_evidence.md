# Round 144（2026-12-29）：D10 心愿招募接入（26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡 + 实机）

## 0. 结论

- **D10 心愿：功能实机 ✅ / 官方对照 ⚠️（部分自建）**。官方 story-1004 的 **26 个心愿池（319..549，poolType=4）** 已进入服务端池体系；`WishRecruitControlConfig`（26 行）与 `WishSelectPoolConfig`（27 行/26 个被引用）已解析；**2199 ChooseRecruitWish（选/切换心愿）**、**2205 GetWishRecruitActiveReward（领档位奖励）** 已接入；**552 `extroInfo.wishControl(12)` / `wishPoolRewardIdSet(43)`**、**1288 26 池**、**493 `wishSlotInfo(14)`** 已下发。
- 实机：招募页出现 26 个官方心愿池页签（起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…）→ 打开「起航特选」(376) 心愿面板（2 槽：荆轲 0/90、张良 0/180；档位 50/100/160）→ 选心愿 2199 → 抽 160 次（两心愿均**提前抽到**完成）→ 领 50/100/160 档（帝国币 7003×100/×100/×200，背包 7003 150→550）→ 重登保持 → 恢复干净档（图 568–583；`analysis/r144_wish_live_log.txt` 127 行）。
- 单测 **171 → 175 项 OK**：新增 `WishRecruitRound144Tests` 4 项（配置/2199/抽卡+保底/2205+重登）。
- 数据来源全部官方（story-1004 / APK / RewardConfData_15/17），**未新增任何自建池行**（旧自建 700 已移除，R141 官方 500 保持）。**自建/未确定部分逐项标注**（§5），不冒充满额。

## 1. 官方配置来源 & 生成

生成脚本：`analysis/r144_build_wish_config.py` → `server/wish_recruit.json`（160,430B；`_meta.source` 列出全部来源）。

| 内容 | 官方来源 | 关键结果 |
|---|---|---|
| 26 个心愿池行 | `analysis/apk_story/s1004_HeroRecruitGeneralPool_replace.pbin`（115 行中 26 行 poolType=4） | 319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549 |
| 心愿控制配置 | `analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin`（26 行） | `{id, wishPool[]{wishId=1, slotCount, slotInfo[{slotId,guaranteedCount,wishPoolId,intoLimit}], activeRewardInfo[{recruitCnt,rewardId}], zoneInfo='0'}}` |
| 选愿候选 | `analysis/story1004/WishSelectPoolConfig_replace.pbin`（27 行，26 个被引用；wishPoolId 11 未被引用） | 80 个去重候选（英雄/技能） |
| 候选→物品/名称 | APK `pbin_story/data_story_1004/HeroRecruitGeneralConfig_replace.pbin` | `2000058→1058 廉颇(hero58)`；`2020072→20072 弱点进攻(skill)`；typeId 1=英雄/2=技能 |
| 档位奖励包 | `analysis/decrypted_pbin/RewardConfData_15.pbin`、`_17.pbin` | 2300222/223/224→30092 限时卡池招募券×1/×3/×5；2300311/312→7003 帝国币×100、2300313→×200、2300326/327/328→×100；2500285→42123 30天祥云祈愿头像框×1 |
| 客户端脚本证据 | `analysis/mem23/arena.bin`（base 0x4F14C000000） | 见 §3；详细反汇编见 `analysis/r144_wish_research_a.md`、`r144_wish_research_b.md` |

池字段（官方行原值）：`f2=4`、`f8` 价格（`{1:15}` 帝国币 198/928；`{1:1}` 金币 198/928；376 `{3:1,4:5,5:99103}` 特选招募券 1/5）、`f12` 名称、`f15` sort、`f18` 技能点 10、`f19=ui_n_menuhero`、`f20=wishstone`（376 `lottery02_qhtx1`）、`f28=4`、`f36` 今日上限 200/250、`f39` 规则文本（原样保存 `ruleText`）、`f44=wishConfigIdx=池id`、`f45-48=wishBgId*`、330/478 `f16=30 f50=1030`。26 池均无 `f16/f50`（场景成对缺省，CfgCheck 通过；`f44` 非空时校验 `wishBgId*`，热更 26 行 f45-48 均非空）。

**服务端池体系**：`hero_recruit.WISH_POOL_IDS`（26）加入 `POOL_GROUP`（25→51，group=1000+首个官方候选英雄，自建仅用于通用展示/预览回退）、`POOL_NAMES`、`POOL_COST_CFG`、`POOL_SKILL_POINTS`、`DISPLAY_POOL_IDS`（20→46 条 field1，另 field5=201）；`pool_preview_reward_ids(心愿池)=该池 WishSelect 候选 rewardId 并集`（1337 预览）。

## 2. 实机抓包 / 日志（2026-12-29 12:17–12:29；`analysis/r144_wish_live_log.txt` 127 行）

| 时间 | 方向 | 协议/内容 |
|---|---|---|
| 12:17:42 | S2C | 登录 552（旧代码/干净档）；1379 热更 73,583B（HeroRecruitGeneralPool_replace 含 26 心愿池）；**注意**：登录后首次进招募页仍是旧 6 池，退出重进（12:18:30 再次 1287）后 1288 才渲染 26 心愿池 → 1379 生效时序 |
| 12:18:30 | C2S→S2C | `1287` → `1288`（679B）：field1 46 条（含 26 心愿池；field5=201） |
| 12:18:42–12:19:05 | UI | 点「起航特选」(376) → 心愿面板（0/90、0/180、档位 50/100/160、今日上限 250、开启心愿池/许下心愿）→ `Menu_ChooseWishHero`（官方 6 候选：荆轲/SP关羽/吕布/黄忠/张飞/张良；文案“更换后心愿值不清零”） |
| 12:19:36 | C2S | `2199` `body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a` → poolId=376；slot1 rewardId=2000088（荆轲）；slot2 rewardId=2000059（张良） |
| 12:19:37 | S2C | `ChooseRecruitWish pool=376 changed=[{1,2000088,select},{2,2000059,select}]` → `2200`（21B）+ `552`；面板显示两英雄/概率提升/心愿值 0/90、0/180 |
| 12:20:41 | — | 重启服务端（新代码，含 493 field14）；注入 99103=200（注入态）；重登后 376 心愿选择保持（552 12916B 含 wishControl/field43） |
| 12:20:58 | C2S→S2C | `492` 五连（pool=376；`spentItem={'99103',5}`）→ `RecruitHero pool=376 x5`：newHeroes=[88,37,81,70]，pulls=[[1088 荆轲],[1037 吕布],[1081 黄忠],[19088 荆轲信物],[1070 SP关羽]]；**wishFinished=[1]**（pull1 提前命中荆轲）→ 槽1 `isFinishWish=true intoCount=1 beforeGua=0 finishWishReward=2000088`；槽2 `beforeGua=5`；`493` 114B（含 field14 `wishSlotInfo{slotId=1,rewardId=2000088}`）+ 552 |
| 12:21:13–12:21:32 | UI | 新英雄视频/NewHeroN（4 名）→ `PopupBox_HeroLotteryShowReward`：荆轲卡带「心愿英雄」紫色标；右上角 荆轲「已实现」+ 张良「心愿 5/180」（493 field14 + 552 生效；图 574） |
| 12:21:45 | C2S→S2C | 第 2 个五连：newHeroes=[53 张飞,59 张良]，pulls=[19070,1053,19088,1059 张良,19081]；**wishFinished=[2]** → 槽2 `beforeGua=8 intoCount=1 isFinishWish=true finishWishReward=2000059`；弹窗两者均「已实现」（图 575） |
| 12:22:12–12:23:08 | C2S→S2C | 再抽 8 个五连（共 10 个五连=50 抽）；newHeroes=[]，pulls 为信物；`wishFinished=[]`；累计 50 |
| 12:23:49 | C2S→S2C | `2205 body=5 08f8021032`（pool=376，**rewardIndex=50 = recruitCnt 阈值**）→ `GetWishRecruitActiveReward pool=376 key=50 matched=recruitCnt rewardId=2300311 recruitCnt=50 total=50 granted=[{'id':7003,'n':100}] activeRewarded=[50]` → `2206` 30B `…0a070a0508db361064`（7003×100）→ `PopupBox_GetItem2`「恭喜获得」帝国币×100（图 577）→ 确认后面板 50 档绿勾（图 578） |
| 12:25:23 | C2S→S2C | 抽到 100：`2205 body=5 08f8021064`（rewardIndex=100）→ `rewardId=2300312 recruitCnt=100 total=100 granted=[7003×100] activeRewarded=[50,100]` → `2206` 31B → 弹窗 ×100 |
| 12:27:06 | C2S→S2C | 抽到 160：`2205 body=6 08f80210a001`（rewardIndex=160=0xa0 0x01）→ `rewardId=2300313 recruitCnt=160 total=160 granted=[7003×200] activeRewarded=[50,100,160]` → `2206` 32B `…08db3610c801` → 弹窗 ×200（图 580）→ 面板三档全绿勾（图 581） |
| 12:28:15 | — | 重启（新代码含 `wishPoolRewardIdSet=finishWishReward` 语义修正）并重登：552 12,916B；客户端 160/160、三档绿勾、两心愿 1/1 保持（图 582） |
| 12:29:03 | — | 恢复干净档（`analysis/_save_before_r144_wish.json`）重启重登：552 11,078B；面板 0/90、0/180、0/160、许下心愿；存档 15 英雄/sp 1350/7003=150/无 99103/无 wishState（图 583） |

**完整日志**：`analysis/r144_wish_live_log.txt`（127 行：Login_C2S / 1379 / 1287/1288 / 2199/2200 / ChooseRecruitWish / 492 / RecruitHero pool=376 全字段 / 493 / 552 / 2205 / GetWishRecruitActiveReward / 2206）。**logcat 摘录**：`analysis/r144_wish_live_logcat.txt`（`Menu_ChooseWishHero` 12:19:05；`PopupBox_NewHeroN`+`Menu_HeroLotteryVideo` 12:20:59；`PopupBox_HeroLotteryShowReward` 12:21:32；`PopupBox_GetItem2` 12:23:50/12:25:24/12:27:06）。

## 3. 字段语义（官方证据 + 自建标注）

| 项 | 结论 | 证据 | 性质 |
|---|---|---|---|
| `wishControl.wishId` | 必须 =1（1004 26 行 wishPool[].wishId 全 1） | `GetWishCfgByPoolId`（HeroLotteryUtil L236-253）用 `wishControl.wishId` 匹配 `WishRecruitControlConfig.wishPool[].wishId`；不匹配→`wishCfg is nil` | 官方 |
| `WhetherToDisplayWishPool` | 仅 `pool 行存在 && wishConfigIdx~=nil`，不检查 wishControl | A 报告 L197-208 | 官方 |
| `wishControl.slots` | **必须按 slotId 升序全量下发**（未选槽 rewardId=0）；客户端以数组键=slotId 索引 config.slotInfo 与 wishControl.slots | `GetWishConvertNum`/`GetWishGuaValue`（L256-316）；`Menu_HeroLotteryMain` L1712/L1249 | 官方 |
| `slot.rewardId` | 玩家所选 WishSelect 候选 rewardId（2000xxx 英雄/2020xxx 技能）；0=未选 | 2199 抓包 `2000088/2000059`；候选页显示 6 英雄 | 官方 |
| `slot.guaranteed` | 官方 `guaranteedCount`（48 槽与 f39 文本 48/48 一致；如 90/180/160/100/25/50） | `GetWishGuaValue` 返回 `(min(beforeGua,guaranteed), guaranteed)`；UI 显示 0/90、0/180 | 官方 |
| `slot.beforeGua` | 当前心愿积分（每抽+1，五连=5；完成后不再增加）；达到 guaranteed 后“下一抽必得”；提前抽到同样完成 | 26 池 f39 规则文本；`GetWishGuaValue`；实机 0/90→5/180→提前完成 | 官方阈值/文本；**推进曲线自建 ⚠️** |
| `slot.intoCount/intoLimit` | `GetWishConvertNum` 返回 (intoCount, intoLimit)，`CheckWishConvertIsMax = intoLimit<=intoCount`；intoLimit 来自官方 config（330 为 2 次许愿机会；376 两槽各 1）；intoCount 本服自建=该位完成次数（含提前/保底）→ 完成后不可再选；330 intoLimit=2 可重开一轮 | A 报告 L256-289、Popup/Menu 用法 | 官方上限；**intoCount 语义自建 ⚠️** |
| `slot.isFinishWish` | 已加载 Lua 无读取（仅元数据）；本服自建=该位完成 | A 报告 U3 | **自建 ⚠️** |
| `slot.finishWishReward` | Popup/CheckIfIsWish 作为目标 rewardId 兜底与匹配；本服完成时写入所选 rewardId（如 2000088/2000059） | Popup L90-106、HeroLotteryUtil L350-388 | 官方字段；**写入时机自建 ⚠️** |
| `slot.addTimeSec` | 已加载 Lua 无读取；本服记选择/切换时间（秒） | A 报告 U | 自建 ⚠️ |
| `activeRewarded` | 已领档位的 **recruitCnt 阈值**集合（如 [50,100,160]）；客户端按阈值索引（C#→Lua 呈集合） | `GetWishRewardState(poolId,index)`（L319-331）；官方 552 样本 [10,20]/[10,20,40]/[5,10,20]；实机领取后 50 档变绿勾 | 官方 |
| 2205 `rewardIndex` | **= 档位 recruitCnt 阈值**（48/88/148/228/40/80/120/25/50/80/50/100/160/20/40/80/10/20/40/5/10/20），不是序号；序号为 1-based（`GetIndex()+1`） | Menu L3623→L2711、HeroLotteryNet L176；实机 `08f8021032`→50、`1064`→100、`10a001`→160 | 官方；本服兼容 1-based 索引 |
| 领奖累计抽数 | `extro.recruitIndex`（per-pool 累计，=extroByPool.totalRecruitCnt）≥ recruitCnt；非顶层 totalRecruitCnt | Menu L2711 LE / L3639 红点 | 官方 |
| `wishPoolRewardIdSet(43)` | 官方 552 样本 = [2000038,2000040,2000163] = 各池 `finishWishReward` 汇总；已加载 Lua 不读 | `analysis/official_rootattr_big/552_004.json`；B 报告；实机修正后 [2000088,2000059] | 官方样本语义（客户端不读） |
| `resWishVersion(39)` | 已加载 Lua 不读；未下发（置 0 等价） | A 报告 U6 | 未实现 ⚠️ |
| 493 `wishSlotInfo(14)` | repeated `WishSlotInfo{slotId,rewardId}`：本批命中/完成的心愿位；PopupBox 用其匹配 slot 并显示「心愿英雄/已实现/必得」；493 先于 552 到达 | PopupBox L612-724；`CheckIfIsWish` 第4参；实机弹窗 荆轲「心愿英雄/已实现」、张良「5/180」 | 官方字段；**发送时机（整批完成位）自建/无官方抓包 ⚠️** |
| 抽卡候选/概率 | 候选 = 各槽 WishSelect 官方候选并集；**等概率**抽取；英雄→英雄卡（重复转 19000+heroId 信物）、技能→技能道具 20000+skillId | WishSelect 官方；`_draw_wish_one` | 候选官方；**概率/权重自建 ⚠️**（官方“概率逐步提升”曲线未找到） |
| 保底触发 | 抽前 `beforeGua>=guaranteed` → 本抽强制给该槽目标；同一抽最多触发一个保底位（slotId 升序）；其余未完成槽照常+1 | 26 池 f39 + 本服 `_wish_draw_batch` | 官方阈值；**多槽并推/一抽一保底自建 ⚠️** |

## 4. 服务端改动

- **`server/wish_recruit.py`（新）**：加载 `wish_recruit.json`；`WISH_POOL_IDS`(26)、`wish_cfg`、`candidates_for_pool/slot`、`default_featured_hero`；状态 `hero_recruit.wishState[poolId]={wishId,slots{slotId:{...}},activeRewarded[]}`（`get_wish_state` 规整/旧档迁移）；`build_wish_control`（slots 稠密、wishId=1、activeRewarded 阈值 packed）；`wish_reward_id_set`（finishWishReward 汇总）；`choose_wish`（2199：池/槽/候选校验、未完成可切换并保留积分、完成后不可再选、330 intoLimit=2 重开、清空保留积分、重复/非法拒绝）；`claim_active_reward`（2205：按阈值匹配并兼容 1-based、重复/未达/非法拒绝、官方奖励包 `add_item`、activeRewarded 追加、wishPoolRewardIdSet 重算）。
- **`server/hero_recruit.py`**：`WISH_POOL_IDS` 并入 `POOL_GROUP/NAMES/COST_CFG/SKILL_POINTS/DISPLAY_POOL_IDS`；`_draw_wish_one`（官方候选等概率）；`_wish_candidate_pull`/`_pull_has_candidate`；`_wish_draw_batch`（逐抽积分/保底/提前完成/完成停分/多槽/493 field14 数据）；`recruit_hero` 心愿池走专属抽卡、跳过通用 5 抽/10 连/10 抽 featured 保底；493 追加 field14 `wishSlotInfo`；返回 `wish` 信息（日志 `wishGuaranteed/wishFinished/wishSlots`）；`pool_preview_reward_ids` 心愿池=候选并集。
- **`server/player_data.py`**：`_recruit_extro_info` 追加 `field12 wishControl`；`_hero_recruit_attr` 每池传 `wishControl`（51 池）；`heroRecruit.wishPoolRewardIdSet(43)`（packed varints）。
- **`server/game_logic.py`**：新增 `t==2199`（→2200 + 552；错误 2200 error_code=1）与 `t==2205`（→552 + 2206 `{1:ItemArray}`；错误 2206 error_code=1）；492 日志追加 wish 字段。
- **`server/wish_recruit.json`（新，160,430B）**；生成脚本 `analysis/r144_build_wish_config.py`（官方表→JSON，非自建行）。
- **`server/tests/test_protocol.py`**：旧断言更新（1288 field1 20→46、552 extro/recruitLimit 25→51、POOL_GROUP/COST 25→51）；新增 `WishRecruitRound144Tests`（4 项）：
  1. `test_wish_pool_config_round144`：26 池 id/名称/价格/排序/配置/48 槽/候选（80 个）/奖励包（含 2500285→42123）/预览/492?（1288 46 条、552 51 池、wishControl 默认槽、1337 预览）；
  2. `test_choose_recruit_wish_2199`：选/切换保留积分/清空/多槽 376/重登/非法（池/槽/候选/空/重复）/intoLimit=1 拒绝/330 intoLimit=2 重开；
  3. `test_wish_draw_progress_and_guarantee_round144`：五连=5 分；**保底路径**（beforeGua=158，5 连第 3 抽强制目标，`wishSlotInfo`）；完成后停分；**提前完成**（普通抽取直接给目标，beforeGua=0、intoCount=1）；未选心愿不积分；493 field14；
  4. `test_wish_active_reward_2205`：首抽提前完成（wishPoolRewardIdSet=[2000083]）；未达/非法/非心愿池拒绝；达标 25/50/80 领 30092×1/×3/×5；重复拒绝；1-based key=2 兼容；552 activeRewarded/field43/重登；539 20 档领 7003×100（未选心愿→wishPoolRewardIdSet 空）。
- **`analysis/mem_lua.py`** 已含 `mem23` base（离线反汇编 Lua）。

## 5. 边界 / 未确定项（如实）

**实机已验**：26 池页签显示；376 心愿面板（2 槽/进度/档位/今日上限）；选愿页官方 6 候选；2199 选 2 心愿；492 心愿抽卡（荆轲、张良提前完成；共 160 抽）；493 field14 弹窗「心愿英雄/已实现/进度 5/180」；2205 领 50/100/160 三档（2206 弹窗 ×100/×100/×200，items 7003 150→550）；重登保持；干净档恢复。
**仅单测（未实机）**：保底强制路径（`beforeGua>=guaranteed` 占位覆盖）；`intoLimit=2`（330 技能心愿）重开；多槽并推/一抽一保底；1-based rewardIndex 兼容；539 三槽（客户端 Popup 仅处理槽 1/2）。实机 376 三档奖励包 2300311/312/313 即 7003 帝国币道具（100/100/200），已实机领取；539 的 2300326（7003×100）为单测覆盖。

> 注：376 的 2300311/312/313 奖励包均为 7003（100/100/200）帝国币**道具**；实机 2206 弹窗显示帝国币图标×100/×100/×200，背包 `items['7003']` 150→550；未使用 7003 道具兑换为货币（另行 UseItem）。

**未实现 / 官方对照 ⚠️**：
- 官方“招募到许愿道具的概率逐步提升”曲线未找到（WishSelect/权重表未定位）→ 当前候选**等概率**（自建）。
- 官方 f39 赛季池（351/361/367/373/385）"进下赛季清空积分、每赛季仅 2 英雄、每英雄全赛季 1 次"跨赛季约束未实现（自建：按普通池处理）。
- `intoCount` 语义、`isFinishWish`、`addTimeSec`、`finishWishReward` 写入时机、`wishPoolRewardIdSet` 官方用途、`resWishVersion`、`rareId`/`needRedDot`/`guaCntFluctuation`（1004 全未配置）未确定/未用（A 报告 U1–U17）。
- 候选 `rareId` 实测非固有稀有度（同英雄在不同池 2/3 变化；已加载 Lua 不读）→ 未用于概率/展示。
- 试炼/跨池规则：多槽同时达保底时仅按 slotId 升序触发一个（自建）；愿望完成后 `beforeGua` 冻结（实机提前完成 beforeGua=0/8）。
- 心愿池仅实机 376；其余 25 池配置/候选/单测覆盖，未逐池实机抽卡。
- 2205 `rewardIndex` 按阈值（实机证实）；若其它版本按序号，仅本服兼容 1-based（未证）。
- 旧存档：`wishState` 缺失自动按配置初始化；`wishPoolRewardIdSet` 旧值 2300xxx 被忽略（按 finishWishReward 重算）。

## 6. 存档与重登对账

| 项 | 干净档（`_save_before_r144_wish.json`） | 实机完成后（`_save_after_r144_wish_live.json`） |
|---|---|---|
| 英雄 | 15 | 21（新增 88 荆轲、37 吕布、81 黄忠、70 SP关羽、53 张飞、59 张良） |
| 技能点 | 1350 | 2950（+160 抽×10） |
| items 7003 帝国币道具 | 150 | 550（+100+100+200） |
| items 99103 特选招募券 | 无 | 40（注入 200 −160 抽） |
| 376 累计招募 | 无 | 160 |
| 376 wishState | 无 | slot1 {rewardId:2000088,guaranteed:90,beforeGua:0,intoCount:1,isFinishWish:true,finishWishReward:2000088}；slot2 {rewardId:2000059,guaranteed:180,beforeGua:8,intoCount:1,isFinishWish:true,finishWishReward:2000059} |
| activeRewarded | — | [50,100,160] |
| wishPoolRewardIdSet(43) | — | [2000088,2000059]（finishWishReward 汇总；官方 552 样本语义） |
| 552 | 11,078B | 12,916B |

重登（12:28:15）后客户端 160/160、三档绿勾、两心愿 1/1 保持；恢复干净档（12:29:03）后 15 英雄/sp 1350/7003=150/无 99103/无 wishState，面板 0/90、0/180、0/160（图 583）。

## 7. 截图（`docs/screenshots/`）

568 招募页 26 心愿池（r2132）· 569 376 未开启面板（r2133）· 570 心愿面板 0/90 0/180（r2134）· 571 选愿页官方候选（r2135）· 572 选荆轲+张良（r2137）· 573 选愿后面板（r2138）· 574 首抽弹窗 荆轲「心愿英雄/已实现」+张良 5/180（r2142）· 575 第二抽两者已实现（r2144）· 576 50/160 档位可领（r2149）· 577 领 50 档帝国币×100（r2150）· 578 50 档绿勾（r2151）· 579 160/160 档位 50/100 已领（r2154）· 580 领 160 档 ×200（r2155）· 581 三档全绿勾（r2156）· 582 重登保持（r2157）· 583 干净档恢复（r2158）。

## 8. 证据/附属文件

- `analysis/r144_wish_research_a.md`（89KB：奖励包/候选/37 函数反汇编/字段语义/未确定项）、`analysis/r144_wish_data.json`（机器可读数据）
- `analysis/r144_wish_research_b.md`（页签/选愿/领奖流程/官方 552 样本/1288 过滤/实机路径；见该文件）
- `analysis/r144_build_wish_config.py`、`server/wish_recruit.json`
- `analysis/r144_wish_live_log.txt`（127 行）、`analysis/r144_wish_live_logcat.txt`
- `analysis/_save_before_r144_wish.json`、`analysis/_save_after_r144_wish_live.json`
- 单测 175 项：`python -m unittest discover -s server\tests` → OK

## 9. 下一批

D9 官方阈值（AOEPBIN 阻塞保持 ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20）→ D15/D16 天赋装备 → 奖池推荐/复刻日历；心愿后续：概率提升曲线/赛季跨赛季规则/330 技能心愿与 539 三槽实机、其余 25 池抽卡抽查。
