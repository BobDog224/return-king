# story-1004 覆盖表对齐审计（Round 126，2026-12-28）

监督要求：对 story-1004 `_merge/_replace/_tmerge` 覆盖表做系统性审计（逐表 diff、服务端消费路径、改用合并值+单测、可观测项实机/存档核对），至少覆盖 CityBuildingLevelUpConfData、MonsterUnitConf、HeroLvConfigData、MilestoneItemConfData、CombatHeroSkillConf_*、HeroLotteryPreview、HeroRecruit*。

## 0. 数据源 / 方法 / 复现
- 设备拉取：`adb pull /data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/protobuf/cfg/pbin_story/data_story_1004/. analysis/story1004/`（**217 个文件**，~10MB）与目标表 base：`pbin/<表>.pbin → analysis/base1004/`（22 个表）。
- 客户端合并语义（`Mgr/CfgMgr.lua` `merge cfg:`/`tmerge cfg:`；R124 已实证）：`_merge` = 按行叠加字段（同 id 覆盖字段，base 独有行保留，新 id 追加）；`_replace` = **整表替换**；`_tmerge` = 嵌套字段 patch（如 `MiscConf_tmerge`={1:1, 5:{48:700}} 仅改 outsideConf.48）。
- 审计脚本：`analysis/audit_story1004.py`（对 20 组 base/override 逐表统计 added/removed/changed 行与 field-change counts）。基线生成：`server/hero_lv.json`、`server/milestone_item.json`（本轮新增）。
- 回归测试：`server/tests/test_protocol.py::test_story1004_override_alignment`（+1 → **151 项全绿**）。

## 1. 建筑升级表：CityBuildingLevelUpConfData（_merge）——✅ 已对齐（生成器已叠加 merge）
- diff：base 427 行，merge 368 行（全为已有 id，无新 id）；**changed 336 行**；字段：`5 costSec` 334、`16 fightPower` 180、`7 costWood` 166、`9 costGold` 166、`8 costStone` 165、`23 buffs` 51、`18 name` 34、`20 needBuildingPower` 10、`17`/`19`/`13`/`14` 各 1。
- 服务端消费：`server/building_levelup.json`（`player_data.BUILDING_LEVELUP`）→ `building_levelup_row` / `upgrade_cost` / `upgrade_duration_sec` / `upgrade_block_reason`（繁荣度=needBuildingPower 门槛）/ `building_buff_values`。生成器 `analysis/extract_building_levelup.py` 文档明确 **base + story-1004 `_merge` 叠加**（例：TC 201 Lv16 合并 900,000×3 / 166,815s / needBuildingPower 220,000；base 旧值 2,500,000×3 / 252,908s / 160,000）。
- 机器复核：building_levelup.json 427 行 vs merged 427 行 **全量比对 cost_sec / need_building_power 失配 0**。
- **实机对照（23:47，冷启动 pid 17346）**：点城镇中心 → `Menu_EntityLevelup`（图 470/r1801 面板；图 471/r1802 升级页）：等级 15▶16；**资源 木90万 / 石90万 / 金90万**；**繁荣度 118,050/220,000** —— 逐项等于合并值（base 应为 250万×3、160,000）；且面板繁荣度 118,050 = 服务端 `building_prosperity_total(p)`=118050（一致）。因 118050 < 220000，服务端 `upgrade_block_reason`=`BUILDING_POWER_NOT_ENOUGH`（面板红字显示不足），未发起升级（存档不变）。
- 测试：合并 cost/cost_sec/need_power/fightPower、`upgrade_duration_sec(201 Lv15)=166815`、`(206 Lv10)=28305`、`upgrade_cost(206 Lv10)=216000×3`、`(203 Lv11) cost_sec=1573`；繁荣度门槛 118050 拦截 / 抬高后放行。

## 2. 建筑基础表：CityBuildingBasicConfData（_merge）——✅ 无逻辑差异（仅文本）
- base 34 行 / merge 1 行（id 229）：仅 field10/11（战争大厅 名称/描述文本）变化；服务端不读该表（建筑名称/数值由 building_levelup 与自建字段提供）→ 无影响。

## 3. 怪物表：MonsterUnitConf（_merge）——✅ 服务端消费字段无差异（客户端文本/模型由客户端读合并表）
- diff：base 8617 行 / merge 1376 行（**268 个新 id**，如 20107/20108/20207…）；changed 1108 行；字段：`2 name` 1060、`17 desc` 1060、`6` 270、`26` 48、`15` 30、`16` 24、`12` 6。
- 对服务端消费的 4 只怪 conf 12 / 211 逐字段比对：**消费字段未变**——`8 level` 15/30、`9 soldierCount` 1500/1500、`14 rewardGroup` 1700621/1700623 均 base=merge；变化仅：conf 12 `2/17`（名称/描述文本：普通蛮族…）、`6` 10108→10112、conf 211 `2/17` 文本；两者 `53` 在 merge 缺省（保留 base）。`RewardConfData_3_merge` 覆盖 10 行但 **0 行变化**（与 base 相同）→ 奖励表未变。
- 服务端消费：`hero_hunt.MONSTER_DEFS[12/211]`（level/soldier_count/reward_group/items/first_kill_items）→ `monster_def` / `monster_power` / 结算奖励 / 实体 attr。**值与合并表消费字段一致**（tests 断言 12:15/1500/1700621/items(2020:500,2021:500,7003:10)、211:30/1500/1700623/(7003:30)）。
- 说明：field `6`（conf 12: 10108→10112）语义未在现有描述符中确认（ResMonster 类 descriptor 不在本地产物），服务端未消费；新 id 268 个/文本改动为客户端展示数据，客户端按 confId 读自身合并表；若后续扩展怪物（DEFAULT_MONSTERS 增加 conf）必须从合并表取值。

## 4. 英雄等级表：HeroLvConfigData（_merge）——⚠️ 服务端未消费（自建 flat 300/cap 30），已固化合并基线
- base `pbin/HeroLvConfigData.pbin` 为 **AOEPBIN 打包格式**（2161B，pbin_rows 无法解析）；merge 表可解析：**100 行 = expId 1/2 × Lv1–50**。字段（ResHero.pb `HeroLvConfig`）：1 id、3 level、4 **expNeed**、5 power、6 marchSoliderLimitUp、7 expId、8 buildReqId、9 buildReqLv、10 talentPoint、11 unlockSkillIndex、12 propertyPoint、13 inbornAbilityPoint、14 unlockSkillLv。
- 合并值示例：Lv1 expNeed 0 / Lv2 **300** / Lv3 900 / Lv4 2400 / Lv15 64400 / Lv30 **1,047,400** / Lv50 **28,697,400**（累计经验曲线）；power 0→1000；marchSoliderLimitUp 400→20000（Lv30=12000）。
- 服务端消费：**未读取该表**——`player_data._apply_hero_level_ups` 用自建 `HERO_EXP_PER_LEVEL=300`（每级固定 300）、`HERO_LEVEL_MAX=30`；D11 实机（R63/R69）打野 +600 exp → +2 级即基于此自建规则。
- 结论：非“旧值未合并”型缺陷，而是**自建偏差（官方对照 ⚠️）**：官方 Lv30 需累计 1,047,400 exp（当前打野 +600/次），切到配置曲线会显著改变沙盒升级节奏并影响既有 D11 实机证据 → 本轮**不改升级逻辑**，但已把合并表固化为 `server/hero_lv.json`（100 行，含全部字段）+ 回归断言（1:2=300、1:30=1047400、2:50=28697400、1:30 march=12000/power=570）+ 标注自建。后续若对齐：`expNeed` 为累计值、需处理 expId 切换与上限 50。

## 5. 里程碑表（H3 相关）——⚠️ 未实现/未消费；已固化 MilestoneItem 合并基线并盘点 H3 全部覆盖表
- `MilestoneItemConfData_merge`：base 44 行；merge 42 行（**22 个新 id**：17,19,20,66,123,142,145,146,147,148,161,164,168,170,171,172,173,174,178,180,184,199）；changed 20 行（`3` type/category、`4` title、`8` desc、`9` order）；**合并结果 66 行**。字段：1 id、2 type、3 category、4 title、5/6/7 icons、8 desc、9 order。新行示例：17 奇迹玩法、19 联盟艇坞、20 联盟奇迹。
- 服务端：H3 未实现（`build_milestone_ntf` 仅下发自建 `milestoneInfo`：18 personal + 16 alliance challengeInfo，供 D8 奖池预览初始化）；未读 MilestoneItem → 无旧值下发；已固化 `server/milestone_item.json`（66 行）+ 测试（17/19/20 title 等）。
- **H3 另 4 张覆盖表（_replace；本轮只做 diff 盘点，H3 实现时按此对齐）**：
  - `MilestoneChallengeConfData_replace`：base 19 → replace **16 行**（删除 3、16 行全改；字段 2/4/5/10/11 条件与 6/7/8/12 文本）；例 #1：个人挑战 / 个人势力值达到1000 / 领土扩张 / 势力值，16 由 0→缺省。
  - `MilestoneOpenTimeConfData_replace`：base 15 → replace **12**（删除 3、12 改）。
  - `AllianceMilestoneChallengeConfData_replace`：base 18 → replace **15**（删 3、15 改；条件字段 2/4/5/10/11/14 等）。
  - `ZoneMilestoneChallengeConfData_replace`：base 16 → replace **13**（删 3、13 改）。
  - ⚠️ 当前 552 `milestoneInfo` 的 18 personal + 16 alliance 为旧自建形状，H3 落地时须按上述 replace 表（16/15/13 与开启时间）重做。

## 6. 战斗英雄技能表：CombatHeroSkillConf_24（_merge，另见 CombatHeroSkillConf_replace / _1_merge）——未消费（仅 id 列表引用）
- `CombatHeroSkillConf_24_merge`：base 1749 行 / merge 12 行 → **12 个技能改动**（ids 200256,200258,200259,200263,200264,200269,200275,200276,200279,200300,200289,200265；字段 `2` 描述/参数 12、`7` 等级效果数组 10）。
- 服务端：未读取该表字段；12 个 id 中 11 个仅作为技能 id 出现在 `HERO_SKILLS`/`hero_recruit.py` 技能预览列表（`string in code` 检查；275 未出现）→ 无字段/效果消费、无旧值下发；`battle.py`/`sim_battle.py` 为自建战斗模型、`level_up_hero_skill` 自建消耗。客户端技能面板/战报读自身合并表。⚠️ 若后续做真实技能效果，须以上述 12 行合并值为准。
- `CombatHeroSkillConf_replace` / `CombatHeroSkillConf_1_merge`：base 表名/分表结构不同（base `CombatHeroSkillConf.pbin` + `_14…_27` 分表），本轮未逐个拆解（遗留，见 §9）。

## 7. 抽卡预览/推荐/受击奖励/其它
- `HeroLotteryPreview_replace`：base 1 行（id 200036）→ replace **2 行**：106501（“激活后，对范围内敌军造成持续烬灭伤害…”·herovideo_65）、109401（刘彻护盾技能描述·liuche_shence）。服务端未消费（D8 奖池预览走 `RECRUIT_TOTAL_POOL_REWARD_IDS`/AdvancedHeroRecruitPool）；仅客户端预览文案/视频引用 → 无影响。
- `HeroRecommend_1_merge`：base 66 / merge 3 行（41/42 field2 文本、新 id 49）→ 服务端未消费。
- `MonsterHurtRewardGroupConfData_merge`：base 567 / merge 210 行，**210 行全改**（`5` 210：1700307→1708307 等；`7` 105：{1:13,2:1700590}→{1:6,2:1700590}）；服务端未消费（怪物奖励取 `RewardConfData_7`/MONSTER_DEFS items）；⚠️ 后续做受击奖励须按合并表。
- `RewardConfData_3_merge`：覆盖 10 行、**0 行变化** → 无差异。
- `HeroRecruitMiscConf_replace`：base=replace 1 行，仅新增 `10`=1 → 未消费（自动分解消耗 50/5 来自 MiscConf，不是本表）。
- `BaseHeroRecruitPool_replace`：68=68，68 行仅 `9/10` 文本变化 → 未消费（展示文本）。
- `HeroOpenConf_replace`：base 空（AOEPBIN/无）→ replace 132 行；英雄开放条件未实现（未消费）。
- `GeneralRecruitController_1_replace`：164=164，9 行变化（`4/5/6/8`：如 10009 1→0、10020 0→1+{1:2020061}、10023 f6 1003→1006）→ 未消费。
- `BuildingPowerConf_replace`：7=7，7 行变化（文本 `4/10/11` + `2/3` 各 3 行）→ 未消费（繁荣度由 `building_prosperity_total` 计算；面板 118050 与服务端一致，见 §1）。
- `InnerResourceLandConfData_replace`：32=32，4 行变化（`8`：1012000→1011000，id 1/9/17/25）→ 未消费（内城资源田为自建）。
- `HeroRecruitGeneralPool_replace`（_replace）：base 24 → **115 行**：added **94** 新池（20,21,22,23,319,322,326,330…）、**removed 201/202/203**、changed 18 行（65:13、42:11、43:11、58:4、26:3、15:2、38:2、27/94/39/66/67/68/69 各 1）。服务端：`hero_recruit.POOL_NAMES` 21 个在用池与 replace **逐项 0 失配**；`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119 行）= story replace + **{201,202,203}（赛季池，story-1004 原表缺）+ 700（英杰池自建）**（added in hotfix [201,202,203,700]）；`POOL_COST_CFG`/`POOL_GROUP`/池 600 名称「万里江山」等对齐。
- `HeroRecruitTotalPool_1_replace`：base 162 → 165（+3：10163–10165）；162 行变化（`9/10` 文本 162/159、`3` 奖励项 154、`6` 40、`5` 34、`2` 17、`12` 8）。服务端：`hero_recruit.RECRUIT_TOTAL_POOL_REWARD_IDS[1001]`（55 个奖励 id）与 replace 中 group=1001 的 55 行 **55/55 完全一致**（脚本核对）；`DEFAULT_PREVIEW_TOTAL_POOL_ID=1001`；D8 预览奖励走该映射 → 已对齐（文本字段为客户端展示）。
- `HeroRecruitGeneralConfig_replace`：base 275 → **452**（added 177 组，如 2000064…；275 行全改：`5` 275、`6` 211、`13` 12 均为名称/品质等文本或字段）；服务端抽卡英雄集合来自 `AdvancedHeroRecruitPool`/`HeroRecruitTotalPool_1_replace`（按 R62–66 实现），本表新增组对应新卡池（20–23/319…）的展示；未开放池不参与抽卡。**遗留**：新增 177 组与 94 新池的逐一对应未在本轮验证（D7 范围）。
- `RecruitPoolPackageConfig_replace`：base 3 → **14**（+11）；`server/hotfix/RecruitPoolPackageConfig_replace.pbin` 与 story-1004 replace **完全相同**（14 行、0 added/removed）→ 已对齐。

## 8. 实机/可观测核对汇总
- 建筑升级消耗/门槛：**实机** `Menu_EntityLevelup`（城镇中心 Lv15→16）显示 木/石/金 90万、繁荣度 118,050/220,000 = story-1004 合并值（图 470–471/r1801、r1802）；服务端 `building_levelup_row(201,16)`/`upgrade_duration_sec`/`upgrade_block_reason` 同值；`building_prosperity_total`=118050 与面板一致；因不足门槛未提交升级（存档不变）。
- 怪物属性：服务端消费字段（conf 12/211 的 level/soldiers/rewardGroup/items）base=merge，`MONSTER_DEFS` 一致（测试断言）；名称/描述文本由客户端读合并表（如「普通蛮族」「稀有蛮族」实机面板已见）。
- 抽卡：池名 21/21、TotalPool 奖励 55/55 与 replace 一致（脚本核对）；hotfix 招募池/replace 包与 story-1004 差异仅 {201,202,203,700}（自建/必补）。

## 9. 结论/遗留（如实）
- 监督点名的 7 类表：**已对齐/unaffected**：CityBuildingLevelUpConfData（生成器已叠加 merge，实机对照通过）、MonsterUnitConf（消费字段无差异）、HeroRecruit*（replace 已用：池名/奖励映射/hotfix 核对）；**仅文本/未消费**：CityBuildingBasic、HeroLotteryPreview、HeroRecommend、HeroRecruitMiscConf、BaseHeroRecruitPool、HeroOpenConf、GeneralRecruitController、BuildingPowerConf、InnerResourceLandConfData、CombatHeroSkillConf_24、MonsterHurtRewardGroupConfData；**自建偏差（⚠️）**：HeroLvConfigData（flat 300/cap30，未消费；基线已入库）；**未实现（H3）**：MilestoneItem（基线 66 行已入库）+ MilestoneChallenge/OpenTime/Alliance/Zone replace 表（16/12/15/13 行）已盘点、当前 552 milestoneInfo 旧形状 18/16 待 H3 重构。
- 本轮新增：`server/hero_lv.json`（100 行）、`server/milestone_item.json`（66 行）、`analysis/audit_story1004.py`、`test_story1004_override_alignment`（测试 150→151）。
- 遗留：`CombatHeroSkillConf_replace`/`_1_merge` 与 base 分表名不一致未逐个拆解；`HeroRecruitGeneralConfig_replace` 新增 177 组与 94 池逐一对应未验证；MonsterUnitConf field6 语义未定；story-1004 其余 200+ 文件（联盟/活动/任务/商城/赛季等）不在本轮 7 类范围，后续对应项目时逐表审计。
- 证据：本文件；`analysis/audit_story1004.py`；图 470–471（r1801、r1802）；清单页眉/I1/I3/I6 + §CS；README §97；update-record §122。
