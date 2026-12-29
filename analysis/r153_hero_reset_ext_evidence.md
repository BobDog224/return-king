# Round 153（2026-12-29）：D17 剩余——1948 兵种重置 / 2936 先天能力重置 / 1219 固有技能重置 / 1905 装配技能重置（服务端实现+单测；UI 入口未定位 ⚠️）

## 0. 结论

- **D17 剩余 4 个协议本轮全部实现**（`server/hero_reset_ext.py` + `game_logic` 路由 + 552 `proto_Hero` 51/52 字段），单测 **188→191 OK**；**客户端 UI 入口本轮未定位**（保持“单测+⚠️”，如实标注，不做假入口/假按钮）。
- 已实现/已有：
  - **1948 `ResetHeroSoldierType {1:heroId, 2:soldierType}` → 1949（空）+ 552**：重置英雄兵种选择。
  - **2936 `ResetHeroInbornAbility {1:heroId}` → 2937（空）+ 552**：重置英雄先天能力。
  - **1219 `ResetInherentHeroSkill {1:skillId, 2:heroId, 3:coinType}` → 1220（空）+ 552**：重置固有技能。
  - **1905 `ResetEquipSkill {1:skillId, 2:heroId, 3:coinType}` → 1906（空）+ 552**：重置装配（额外槽）技能。
  - （1346 技能升阶重置、5999 技能槽交换 已在 R110/R132 实现并有单测/实机记录。）
- **协议/字段依据**（`analysis/apk_net_pb`、`proto_dump`）：
  - `ResetHeroSoldierType {heroId, soldierType(SoldierType)}`；`ResetHeroInbornAbility {heroId}`；`ResetInherentHeroSkill {skillId, heroId, coinType(CoinType)}`；`ResetEquipSkill {skillId, heroId, coinType}`。
  - `proto_Hero`：`50 battleType(HeroBattleStyle)`、`51 selectSoldierAndStyleInfo(proto_HeroSelectSoldierAndStyleInfo{1:selectSoldierCnt,2:selectBattleTypeCnt,3:nextSelectSoldierTagSec,4:nextSelectBattleTypSec})`、`52 inbornAbilibyInfo(proto_InbornAbilibyInfo{1:totalInbornAbilibyPoint,2:usedInbornAbilibyPoint,3:repeated proto_HeroTalent inbornAbiliby,4:resetTimes,5:nextCanResetTimeSec,6:version})`。
  - 客户端文案：`Hero_Inherent_Reset_Fail`/`Hero_Skill_Unload_Fail`“3技能是1级默认技能或处于未装配时，才能重置固有技能/装配了3技能时无法重置固有技能”；`Hero_Unload_InherentSkill_Title`=“固有技能重置”；`Text_ResetSoldier`“重置兵种策略…重置后{1}内不可重新重置”。
- **自建规则 ⚠️（官方细则/费用未抓到）**：
  - 1948：`hero.select_soldier = {soldierType(0..5 合法), selectSoldierCnt +=1, nextSelectSoldierTagSec = now+3600}`；不扣费；552 下发 field51。
  - 2936：`hero.inborn_ability`：`usedInbornAbilibyPoint→0`、`inbornAbiliby` 清空（返还 used 点）、`resetTimes+=1`、`nextCanResetTimeSec = now+86400`（1 天冷却，冷却中拒绝 `INBORN_RESET_CD`）、`total` 保留、`version` 默认 1；552 下发 field52。
  - 1219：固有技能 = `HERO_SKILLS[heroId][1]`（如 18→200008）；要求该英雄额外装配槽（第三技能）为空或技能等级均 ≤1（文案口径），否则 `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL`；返还升级累计技能点（`hero_skill_spent_points(level, hero_skill_quality(id))`，R132 品质口径），等级→1，`skill_points += refund`；`coinType` 仅记录不扣费（自建）。
  - 1905：要求 `skillId` 在该英雄额外装配槽；返还该技能升级累计技能点、等级→1，**保持装配**（是否应卸下未从文案确认，自建）；`coinType` 仅记录不扣费（自建）。
  - 错误：`HERO_NOT_FOUND` / `SOLDIER_TYPE_INVALID` / `INBORN_RESET_CD` / `SKILL_NOT_INHERENT` / `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL` / `SKILL_AT_MIN_LEVEL` / `SKILL_NOT_EQUIPPED`；失败不存盘。
- **单测（`Round153HeroResetExtTests` 3 项，188→191 OK）**：
  1. `test_reset_soldier_type_1948_round153`：1948 {heroId:18, soldierType:1} → [552,1949]；`select_soldier{soldierType:1,selectSoldierCnt:1,next…}`；552 hero 51 字段解析为 cnt=1、next=存档值；HERO_NOT_FOUND / SOLDIER_TYPE_INVALID。
  2. `test_reset_inborn_ability_2936_round153`：预置 total=5/used=2/2 个天赋；2936 → [552,2937]；used=0、天赋清空、resetTimes=1、next>0；552 52 字段 {1:5,2:0,4:1,(5:next)} 且无 field3；冷却中 `INBORN_RESET_CD`；HERO_NOT_FOUND。
  3. `test_reset_inherent_and_equip_skill_1219_1905_round153`：固有 200008 Lv5 + 第三技能 200034 Lv1 → 1219 → [552,1220]、等级 1、技能点 +1520；第三技能 Lv2 → `INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL`；非固有 → `SKILL_NOT_INHERENT`；等级 1 → `SKILL_AT_MIN_LEVEL`；装配技能 200034 Lv4 → 1905 → [552,1906]、等级 1、技能点 +540、仍装配；再次 → `SKILL_AT_MIN_LEVEL`；未装配技能 → `SKILL_NOT_EQUIPPED`。
- `run-tests.cmd` → All tests passed。

## 1. 边界 / 未完成（如实）

- **UI 入口未定位**：1948/2936/1219/1905 只有服务端+单测，没有客户端实机画面/日志/存档证据；1350/1346 实机入口亦未定位（历史）。本轮未修改玩家存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms）。
- `coinType` 语义未还原（当前不扣费）；`ResetHeroSoldierType` 的 `soldierType` 取值域、`nextSelectSoldierTagSec`（1h）与 `nextCanResetTimeSec`（1d）冷却、`inbornAbilibyInfo` 天赋数据结构均为自建 ⚠️。
- 1219/1905 的 `skill_points` 返还按现有 `hero_skill_spent_points`（技能点 100% 返还；`hero_skill_level_cost` 当前 copper=0）口径；官方是否部分返还/是否收手续费未知。
- 1905 是否应同时卸下技能、1219 是否影响主将技等级等未证实。
- 无新增截图/实机日志（本轮为协议层实现+单测）；D17 仍 ⚠️ 部分完成（1333/1563/1040/5999 实机；1346/1948/2936/1219/1905 单测）。

## 2. 代码/证据

- `server/hero_reset_ext.py`（新增，4 个状态函数）；`server/game_logic.py`（`import hero_reset_ext` + `if t in (1948, 2936, 1219, 1905)` 分支：校验→存盘→`552+空S2C`；失败 `error_code=1` 不存盘；日志 `ResetExt …`）；`server/player_data.py::_hero_entry` 新增 field51 `selectSoldierAndStyleInfo` 与 field52 `inbornAbilibyInfo` 下发。
- `server/tests/test_protocol.py`：`Round153HeroResetExtTests` 3 项；全量 191 项 OK。
- 文档更新脚本 `analysis/r153_update_docs.py`；清单 D17 行、§CS Round 153、README §124、update-record §149。

## 3. 下一批

D13 1031/244/490 入口核对（如确无入口保持单测+⚠️）→ D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽实机口径）→ D10 剩余（海报内容、复刻选池/抽卡）→ D17 实机入口（如后续定位到 1346/1948/2936/1219/1905 界面再补实机证据）→ D16 仅在入口线索明确时（Menu_SelectHeroEquip → 3620 EquipArms）。
