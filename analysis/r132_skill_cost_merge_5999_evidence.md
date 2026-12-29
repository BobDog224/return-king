# Round 132（2026-12-29）：D12 技能费用按品质分档 + 技能效果按 `CombatHeroSkillConf_24_merge` 接入 + 5999 `ExchangeHeroEquipSkillLocation`

> 本轮三块：①D12 费用表从“Q4 套全部品质”改为按品质（Q2/Q3/Q4/Q5）+ 实机逐档核对；②技能效果合并表（12 技能）接入：数据/描述参数渲染 + 战斗模拟器真实技能套件；③5999 交换当前技能槽 ↔ 备用槽，实机打通。
> 证据：图 511–544；日志 `analysis/r132_skill_cost_server_log.txt`（92 行）、`analysis/r132_skill_merge_describe_log.txt`、`analysis/r132_skill_merge_battle_log.txt`、`analysis/r132_5999_server_log.txt`（8 行）、`analysis/r132_merge_battle_before.json` / `_after_lv1.json` / `_after_lv10.json`。
> 测试：**155 → 162 项 OK**（新增 `test_skill_level_cost_by_quality_1024_1025`、`test_hero_skill_merge.py` 5 项、`test_exchange_hero_equip_skill_location_5999`）。测试用种子后已恢复干净存档（14 技能 / sp 1350 / 200034 Lv1 / 孙武第三槽空 / 无 `skill_slot_backup`），10:43:02 重连 `Login_C2S`。

## 1. D12 费用表按品质分档（收紧口径）

### 1.1 官方配置不可读 → 实机 UI 读数还原
- `HeroSkillQualityConf.pbin` 为 AOEPBIN（AES-GCM），`pbin_rows` 读不了，`analysis/decrypt_pbin.py` 明确不处理 AOEPBIN。费用表全部由客户端技能页「强化」按钮上方技能点读数还原（均为真实 UI 显示，图 511–523）。
- 规律：**费用 = 品质基数 × 档位系数**；档位系数（L1→2 … L9→10）= `1, 2, 6, 10, 14, 18, 22, 26, 30`；品质基数 **Q2=40、Q3=50、Q4=60、Q5=80**。

| 品质 | 实机技能 | 实测档位（技能点） | 外推档位 | 证据 |
|---|---|---|---|---|
| Q4 | 持久战 200034（曹操） | 60 / 120 / 360 / 600 / 840 / 1080 / 1320 / 1560 / 1800（全 9 档） | 无 | r1930/r1944/r1946/r1932–r1936/r1985/r1989/r1990，图 511–512 |
| Q3 | 休整 200049（腓力四世） | 50 / 100 / 300 / 500 / 700（L1→2…L5→6） | 6→7=900、7→8=1100、8→9=1300、9→10=1500（+200） | r1996–r2000，图 513–517；下一档 900 在 r2023 实机显示（图 526） |
| Q5 | 蛮勇侵袭 200080（孙武） | 80 / 160 / 480 / 800（L1→2…L4→5） | 5→6=1120、6→7=1440、7→8=1760、8→9=2080、9→10=2400（+320） | r2005–r2007（图 518–519）、r2015/r2016（未归档） |
| Q2 | 激怒 200054（艳后） | 40 / 80 / 240 / 400 / 560（L1→2…L5→6） | 6→7=720、7→8=880、8→9=1040、9→10=1200（+160） | r2010–r2014，图 520–524；下一档 720 在 r2027 实机显示（图 532） |

### 1.2 修复前实机已暴露不一致（旧表把 Q4 套到所有品质）
10:16:58–10:18:56 的 1024 日志（旧代码）：休整(3★) 1→2 服务端扣 **60** 而 UI 显示 50；2→3 扣 **120** 而 UI 100；3→4 扣 **360** 而 UI 300；蛮勇侵袭(5★) 1→2 扣 **60** 而 UI 80；2→3 扣 **120** 而 UI 160；3→4 扣 **360** 而 UI 480。

### 1.3 实现
- `server/player_data.py`：`HERO_SKILL_QUALITY_BASE_POINTS={2:40,3:50,4:60,5:80}`、`HERO_SKILL_LEVEL_POINT_FACTORS=(1,2,6,10,14,18,22,26,30)`；`hero_skill_quality(skill_id)`（取 `hero_collect_data.SKILL_QUALITY`，未映射兜底 4★）；`hero_skill_level_cost(level, quality=4)`；`hero_skill_spent_points(level, quality=4)`；`level_up_hero_skill` 按技能品质扣费并在日志/返回值记录 `quality`；`unequip_hero_skill(one_key=True)` 按品质累计返还。
- 兼容：`HERO_SKILL_LEVEL_POINTS` 保留为 Q4 表。

### 1.4 实机复验（受控种子：sp=5000；休整 Lv5、蛮勇侵袭 Lv3、激怒 Lv5、持久战 Lv10）
| 时间 | 操作 | UI 显示 | 服务端日志 | UI/存档结果 |
|---|---|---|---|---|
| 10:24:50 | 孙武·蛮勇侵袭(5★) 3→4 | 480（r2020，图 529） | `points=480, copper=0, quality=5, skillPoints=4520` | 5000→4520，下一档 800（r2021，图 530） |
| 10:25:16 | 腓力四世·休整(3★) 5→6 | 700（r2022，图 525） | `points=700, quality=3, skillPoints=3820` | 4520→3820，下一档 900（r2023，图 526） |
| 10:25:30 | 腓力四世·一键拆卸（1020 oneKey） | 弹窗「可返还技能点数：**1650**」（r2024，图 527；=50+100+300+500+700） | `HeroUnloadSkill hero=16 skill=0 oneKey=True removed=[200049] left=[200064,200060] refund=1650 skillPoints=5470` | 3820→5470；休整 Lv6→1；第三槽回 `+`（r2025，图 528） |
| 10:25:56 | 艳后·激怒(2★) 5→6 | 560（r2026，图 531） | `points=560, quality=2, skillPoints=4910` | 5470→4910，下一档 720（r2027，图 532） |
| 10:26:20 | 重启重连 | — | `Login_C2S` + 552 | 激怒 Lv6▶7、技能点 4910、费用 720 保持（r2028，图 533） |

### 1.5 口径（收紧后）
- **功能实机 ✅ / 费用表：Q4 全 9 档实机；Q3 前 5 档、Q5 前 4 档、Q2 前 5 档实机，其余档按 +4×基数 公式外推；`HeroSkillQualityConf` 为 AOEPBIN 不可读；其它品质（若有）与官方逐档对照 ⚠️**。
- 客户端弹窗「可返还」由客户端按自身品质表计算（r2017/analysis 目录：3★ 休整 Lv5 显示 950），服务端按同口径返还（R132 实机 1650）。
- D17 仍是自建规则：一对一键拆卸一律 100% 返还，未建模「新手期间」条件与非新手期 80%/禁用；本轮仅把返还改为按品质，仍未完成 D17。

## 2. 技能效果按 `CombatHeroSkillConf_24_merge` 接入

### 2.1 数据与语义（pbin 反解 + 实机拟合）
- 合并表：base `analysis/decrypted_pbin/CombatHeroSkillConf_24.pbin` 1749 行 / merge `analysis/story1004/CombatHeroSkillConf_24_merge.pbin` 12 行；12 个技能（均 5★）：
  200256 碎旌饮沙、200258 封经断络、200259 焰锁江流、200263 顺德明辉、200264 漠北扬威、200265 明空凰姿、200269 狂戟碎穹、200275 破釜反戈、200276 雄姿英发、200279 龙行沛泽、200289 栖凤悲歌、200300 云龙风虎。
- merge 相对 base：为缺参数的 effect 条目补全 `f17` 参数块（200256 +5、200259 +11、200275 +17、200263 +1、200264 +2、200269 +1、200289 +2、200300 +1 等；200258 删 2 条并改描述；200276 改描述）。**接入前服务端不读该表任何字段、没有任何技能效果参数**。
- 描述模板占位符 `{N:i}` = `entries[N].params[i]`（f7 第 N 条效果的第 i 个 f17 参数块）；`f17` 字段含 `basic`/`levelAdd`/`stageAdd`/`stageAddNonLinear`（客户端 `HeroSkillDescHelper.lua` mem16 常量），描述数值统一 `%.2f` 格式化（百分比×100 后加 `%`）。
- 拟合公式（技能阶=1）：`value(level) = field2 + field8 + field3 × level`，百分比占位符显示为 `value×100`。

### 2.2 实机 UI 读数验证（孙武临时装配 200256 等；测试种子后恢复）
| 技能（实机类型/触发概率） | 占位符 | Lv1 | Lv2 | 10级 | 公式值（Lv1/Lv2/Lv10） | 证据 |
|---|---|---|---|---|---|---|
| 200256 碎旌饮沙（追击 26%） | {2:0}% | 27.75% | 30.00% | 48.00% | 27.75/30.00/48.00 | r2033/r2035/r2043，图 534–536 |
| 200256 | {10:0}% | 5.00% | 5.40% | 8.60% | 5.00/5.40/8.60 | r2043（图 536） |
| 200256 | {12:0}% | 12.50% | 13.50% | 21.50% | 12.50/13.50/21.50 | r2043/r2044（图 536–537） |
| 200256 | {15:0}% | 70.00% | — | 70.00% | 70.00（field3 缺省恒定） | r2044/r2037（图 537） |
| 200263 顺德明辉（主动 41%） | {0:0}% / {1:0}% | 92.50% / 2.50% | 100.00% / 2.70% | 160.00% / 4.30% | 一致 | r2049（图 538） |
| 200264 漠北扬威（追击 36%） | {0:0}% / {15:0}% | 92.50% / 3.70% | 100.00% / — | 160.00% / 6.40% | 一致 | r2050（图 539） |
| 200269 狂戟碎穹（追击 36%） | {1:0}% / {8:0}% / {3:0}% | 86.00% / 3.05% / 37.00% | 93.00% / 3.30% / 40.00% | 149.00% / 5.30% / 64.00% | 一致 | r2051（图 540） |
| 200300 云龙风虎（追击 30%） | {0:0}% / {1:0}% | 61.00% / 3.70% | 66.00% / 4.00% | 106.00% / 6.40% | 一致 | r2052（图 541） |

- 未单独截图：200256 的 `{6:0}`（描述中段；与 `{10:0}` 同参 → 预测 5.00%/5.40%/8.60%）；其技能详情 10 级效果见 r2035（图 535）与 r2037（未归档）。
- 200258/200259/200265/200275/200276/200279/200289 的 Lv1/10级数值为同一公式渲染，**未逐技能实机读数**（如实标注）；阶>1 的 `stageAdd` 未验证。

### 2.3 实现与落点
1. **数据/描述渲染（代码）**：`analysis/gen_combat_hero_skill_merge.py` → `server/data/combat_hero_skill_merge.json`（12 技能/条目/参数块/与 base 差异）；`server/hero_skill_merge.py`：`render_description(skill_id, level)`、`description_values`、`param_raw`。输出 `analysis/r132_skill_merge_describe_log.txt`（12 技能 × Lv1/Lv2/Lv10 全文）。
2. **战斗模拟器（真实战斗改变，受控对照）**：`server/hero_skill_kits.py` 把 **5 个直接伤害/额外普攻类**技能按合并表参数建成真实 `battle.Skill`（系数/无视防御随等级 1–10；类型与触发概率取实机读数 r2033/r2049–r2052）：
   - 200256 碎旌饮沙：追击 26%，额外普攻倍率 1.0，`ignore_defense={2:0}`（0.2775→0.48）；
   - 200263 顺德明辉：主动 41%，`multiplier={0:0}`（0.925→1.6），谋略；
   - 200264 漠北扬威：追击 36%，`multiplier={0:0}`（0.925→1.6），武力；
   - 200269 狂戟碎穹：追击 36%，`multiplier={1:0}`（0.86→1.49），武力；
   - 200300 云龙风虎：追击 30%，`multiplier={0:0}`（0.61→1.06），武力。
   其余 7 个（被动/条件/反击/异常状态/连击等，引擎无机制）**仅数据与描述接入**，不伪造战斗效果（`MERGE_DATA_ONLY_IDS`）。`server/sim_battle.py` 新增 `merge_kits_for` 装配、`run_merge_battle`、`skill_stats_from_report`、`--merge-compare`。
3. **对照结果（同种子 20261228，1 英雄 vs 2 队守军；`r132_merge_battle_*.json` + `r132_skill_merge_battle_log.txt`）**：
   - 未接入（无技能，仅普通攻击）：`defender_win`，28 回合，我方剩余 0，击杀 1563；
   - 接入 Lv1：`attacker_win`，16 回合，剩余 691；技能：碎旌饮沙 2 次/2539、顺德明辉 2 次/1380、漠北扬威 2 次/2991；
   - 接入 Lv10：`attacker_win`，13 回合，剩余 745；漠北扬威 2 次/5173、碎旌饮沙 1 次/2685、顺德明辉 1 次/2387。
   → 接入前后战果翻转（defender_win→attacker_win）、回合 28→16→13、剩余 0→691→745、技能伤害随等级上升；同种子重跑一致（单测）。
4. **未接入的落点（如实）**：真实行军/大地图战斗尚未接入，**战报邮件/详情字段（`HeroStatistic4Report.skills` 等）仍为自建分配**，本轮的“生命落点”= 模拟器 `battle.py` + 报告 JSON（timeline 中技能施放/伤害、`skill_stats_from_report`）；技能描述数值落点 = 服务端渲染器与客户端 Lv1/Lv10 读数逐项一致（客户端 UI 仍由客户端配置自行渲染，未改为服务端下发描述）。

### 2.4 单测（新增 5 项，`server/tests/test_hero_skill_merge.py`）
数据 12 行/名称/品质/“merge 补参数”断言；渲染与实机读数逐项断言（200256/200263/200264/200269/200300，及 200289/200258 公式值）；12 技能 × Lv1–10 无未解析占位符；套件系数随等级变化 & data-only 不建技能；同种子对照（defender_win→attacker_win、Lv10 回合更少/剩余更多/技能伤害更高、确定性）。

## 3. 5999 `ExchangeHeroEquipSkillLocation`（实机打通）

### 3.1 客户端依据
- 技能页 `PopupBox_HeroSkillLevelUp` 圆形箭头 `m_BtnChange` / `m_BtnClick→OnClickSwitchBtn`（L782-798）：`HeroNet:RequestExchangeHeroEquipSkillLocation(heroId, teamType)` → `Req_ExchangeHeroEquipSkillLocation_A2S {1:heroId, 2:teamType}`；成功后 `RefreshUI()`。
- `proto_Hero`：`heroSkillSlot(21)` 当前额外装配槽；**`heroSkillSlotBackup(75)` 备用技能槽**（`heroSkillSlotBackup_is_cleared(2075)`）；`HeroSkillData.lua` L1366 / `HeroUtil.lua` L1742/1820 等读二者；`HeroNet.lua` L232 `Req_HeroEquipSkill_A2S` 也带 `teamType`/`RPTT_Backup`。
- 语义（自建还原）：**交换该英雄当前额外装配槽（hero.skills 中非固有技能）↔ 备用槽（hero.skill_slot_backup）**；固有技能不参与；只保留已学习技能；`teamType` 仅记录（实机入口 0）。

### 3.2 实现
- `server/player_data.py`：`_hero_entry` 下发 `heroSkillSlotBackup(75)` 与空时 `2075`；`hero_skill_slot_backup`、`exchange_hero_equip_skill_location`（交换并返回 info）。
- `server/game_logic.py`：`if t == 5999` → 校验/交换/存档/日志 `ExchangeHeroEquipSkillLocation hero=%d teamType=%d -> equipped=%s backup=%s` → `6000`（空）+ `552`；未知英雄回 `6000 error_code=1 HERO_NOT_FOUND`。

### 3.3 实机（测试种子：孙武第三槽=顺德明辉 200263，备用槽=蛮勇侵袭 200080）
- 前（r2053/r2054，图 542）：孙武第三槽图标=**顺德明辉**（200263，主动 41%）。
- 点圆形箭头（1700,400）：抓包 `type=5999 seq=33 body=4 080e1000`（field1=14，field2=0）→ 日志 `ExchangeHeroEquipSkillLocation hero=14 teamType=0 -> equipped=[200080] backup=[200263]` → `6000`（21B，success）+ `552`。
- 后（r2055，图 543）：**UI 原地刷新为蛮勇侵袭（200080，指挥 100%）**；存档 `hero14.skills=[200016,200063,200080]`、`skill_slot_backup=[200263]`。
- 重启+重连（10:42:26 `Login_C2S`）：仍显示 **蛮勇侵袭**（r2056，图 544），交换结果持久化。
- 单测 `test_exchange_hero_equip_skill_location_5999`：21/75/2021/2075 下发、5999→6000+552、正向交换与换回、未知英雄报错不改状态、备用槽未学习技能被过滤、存档保持。

## 4. 边界与下一批
- D12：Q2/Q3/Q5 后段为公式外推；`HeroSkillQualityConf` AOEPBIN；其它品质未对照；客户端「强化」入口对 200256 等传奇技能也可用（80 点，r2033 显示），但传奇技能升至 10 级后的实战效果只做了 5 技能主伤害映射。
- 技能效果：7 个复杂机制技能仅数据/描述；5 个已建模技能只映射主伤害/无视防御/触发概率，附加效果（暴击率提升、连击、再次释放、减伤、怒气等）未建模；`stageAddNonLinear`/技能阶未验证；真实行军战斗与战报字段未接入（仍沙盒）。
- 5999：teamType 其它枚举值（RPTT_MiracleCompetition/FamilyGlory/ZeroRuins/IslandWarDefense/IslandWarAttack/Backup）未见实机入口，未验证其差异化；备用槽的官方来源（如何写入 heroSkillSlotBackup）未定位，本服以存档字段 `skill_slot_backup` 自建。
- D17：非新手期 80%/禁用未建模；本轮只完成按品质返还。
- 下一批：抽卡线 D6/D7/D8/D9/D10/D18b 官方对照与实机（限定卡池、概率/保底计数、心愿配置复核、招募豪礼、英杰池）；D13 悬项（1031/244、属性点 +0/+20）；D15/D16 天赋装备。
