# Round 147（2026-12-29）：D15 英雄天赋（统兵之才 8 节点）激活——1213/552 实现 + 实机（曹操 8/8、腓力四世 4/8）+ 特质/属性/技能槽 + D16 勘查（未实现）

## 0. 结论

- **D15 从 ❌ → 部分实机 ✅ / 官方对照 ⚠️**：找到真实入口（英雄页「尚无天赋」横幅 → `Menu_HeroTalentMain` 8 节点 + `PopupBox_HeroTalentDetail`；「激活」→ `Menu_HeroTalentActive` 信物背包/一键放入/激活）；实机抓包确认 **`1213 ActivateHeroTalent_C2S {1:heroId, 2:talentId, 3:items, 4:traitId}`**，talentId=1..8 对应节点 I–VIII（树全局共享：曹操 18 / 腓力四世 16 的节点 I 均 talentId=1）。
- **服务端已在 R147 完整实现激活链路**：`server/hero_talent.py` + `hero_talent.json`（8 节点名/描述/等级/前置/颜色/数量，附腓力四世 V 描述覆盖）、`talent_tokens.json`（官方 ItemConfData type 77/78：161 个信物；紫=品质4、橙=品质5）、`talent_traits.json`（官方 HeroTalentTraitConfData 25 个特质）；`1213` 校验（英雄/天赋/等级/前置/信物颜色/数量/拥有）→ 扣 clients 所选信物 → 写 `hero["talents"]`（含 `specialTalentTrait`）与 `talent_cost` → **552 `proto_Hero.talent(18)`**（`{1:id,2:activate,3:specialTalentTrait,4:level}`；空则 `talent_is_cleared(4018)=true`）+ `heroInfo`/道具全量；**1214 空包**（失败 `error_code=1` 带错误名）。
- **实机（最终代码，注入态：腓力四世/曹操 45 级、紫橙信物）**：
  - 腓力四世(16)：节点 I–IV 逐节点激活成功（`talent=1..4`，III 携带 `traitId=304002`）；**谋略 252.90 → 272.90（+20）**、面板「IV 英雄天赋」；已装配避芒击惰 200065（1018 slot=0）。
  - 曹操(18)：节点 **I–VIII 全部实机激活**（traits：III=304002、V=305008、VI=306003、VII=307001、VIII=308001；VII 混合紫信物 19201×4+23001×6=10 一键放入自动凑齐）；**守备 313.50→326.50（+13）、谋略 256.50→289.50（+20+13）**、战力 **9975→10435**、面板「VIII 英雄天赋」、天赋树 8 节点全金「已激活」。
  - 重登（服务端重启 13:40:25，552 10994B）：属性/横幅/技能/8 节点全部保持（r2289/r2290）。
  - 干净档恢复（13:41:37）：曹操 30 级「尚无天赋」、210/231/189/105、无 23001/19201/23002（r2292/r2294）。
- **天赋 II「技能修行」第二装配槽**：实机 `PopupBox_ItemGetWay`「解锁技能槽位」原文确认三条件——等级 20、激活天赋 II、**固有技能等级 10**；天赋 II 激活后「激活天赋II阶」显示**已达成**（客户端识别 552）。注入固有技能 Lv10（552 `skill7/skill13 level=10` 已核对）后弹窗仍显示「未达成」→ 客户端读数口径未明（可能按升阶/其他字段）；**第二装配槽实机装配未闭环**；服务端按三条件实现槽位（`equip_skill_slots`，1018 slot=1 仅天赋 II+等级20+固有Lv10 时允许，单测），**实机仅验证 slot=0 与弹窗条件**。天赋核心（841/843）与觉醒（5294+）未实现 ⚠️。
- **D16（装备/武器/将印/皮肤/坐骑/传承）：本轮仅勘查，未实现**（❌ 保持）。`HeroTalentConfData.pbin` 98KB 为 **AOEPBIN 不可读**（节点数据来自实机 UI + 抓包）；`HeroTalentTraitConfData` 可读（25 行）；武器/装备系列表**可读**（`HeroWeaponConf` 8559B 等 13 张）与协议 ID 已列出（见 §6），英雄页未找到武器/装备入口（右上双剑图标=兵种专精 tooltip）。
- **单测 177 → 179 项 OK**：新增 `Round147HeroTalentTests` 2 项。

## 1. 入口与 UI 数据（实机）

- **入口（r2238/r2239）**：英雄页（曹操 30 级）横幅「尚无天赋」可点 → `Menu_HeroTalentMain`（8 节点 I–VIII 树）+ `PopupBox_HeroTalentDetail`；节点未激活带锁，右下「激活」。
- **激活弹窗（r2240/r2242）**：点「激活」→ `Menu_HeroTalentActive`（信物背包 + 激活消耗 + 「一键放入」「激活」）。干净档无紫信物显示“信物不足，请前往招募获取”；注入 23001×4/19201×4 后列出两种紫信物；「一键放入」自动放入 23001×2 → 紫色信物 2/2（r2243a）→「激活」→ `PopupBox_HeroTalentActiveSuccess`。
- **8 节点表（实机 UI 原文，`server/hero_talent.json`；截图 633–640）**：

| talentId | 节点 | 名称 | 激活需求 | 描述（曹操 18） |
|---|---|---|---|---|
| 1 | I | 统兵之才 | Lv15；任意紫色信物×2 | 兵种专精激活后，自身全属性加成从5%提升至10%。我军每存在一个拥有该士兵专精的其他英雄，自身额外全属性加成从5%提升至10%。 |
| 2 | II | 技能修行 | Lv20；前置 I；任意橙色信物×2 | 激活天赋后，英雄解锁第二个技能槽位，英雄可以同时装配两个装配技能。 |
| 3 | III | 谋略专精 | Lv25；前置 II；任意紫色信物×5 | 英雄谋略属性提升20点（不享受阵容加成）。 |
| 4 | IV | 合众之力 | Lv30；前置 III；任意紫色信物×10 | 我军存在一个相同风格其他英雄，自身全属性加成从10%提升到20%；存在两个相同风格其他英雄，自身全属性加成从20%提升到30%。 |
| 5 | V | 统军战策 | Lv35；前置 IV；任意紫色信物×10 | 每隔9秒，随机获得以下效果之一：1. 我军受到武力伤害降低8%，持续3秒 2. 我军受到谋略伤害降低8%，持续3秒。 |
| 6 | VI | 兵法秘要 | Lv40；前置 V；任意紫色信物×10 | 我军主将获得4%全伤害提升（自身为主将时也生效）。 |
| 7 | VII | 谋守双绝 | Lv43；前置 VI；任意紫色信物×10 | 英雄的谋略属性和守备属性提升13点（不享受阵容加成）。 |
| 8 | VIII | 铁壁防线 | Lv45；前置 VII；任意橙色信物×4 | 我军受到的所有伤害降低1.8%。 |

- **描述随英雄不同**：腓力四世(16) 节点 V「统军战策」=“英雄自身的固有主动技能发动概率提升2.5%。”（r2266/r2255）；I–IV 文案与曹操相同（r2253a/r2254a）。`hero_talent.json` 用 `overrides.16.5` 覆盖；其它英雄其它节点未逐一核对（⚠️ 但节点/talentId/需求/消耗/前置为全局共享：实机曹操与腓力 talentId 1–4 相同、升级需求/前置/消耗一致）。
- **信物颜色/候选（r2252a）**：「任意橙色信物」列表显示 23002 通用传说信物×8、19014（孙武信物）×1、19052（芈月信物）×2 —— **不含将印 27052**；与 `talent_tokens.json`（type 77 英雄信物 / 78 通用信物，品质 field17）完全一致。紫=品质4（23001 通用史诗信物、19201–19216 史诗英雄信物）；橙=品质5（19001+ 传说信物、23002/23004）。
- **兵种专精 tooltip（r2293）**：英雄名右上双剑图标 → “兵种专精 - 剑士、弓兵：队伍中英雄的兵种专精与带领兵种相同时，根据队伍中存在该专精的人数获得全属性加成。1人提升5%，2人提升10%，3人提升15%。”——即天赋 I「统兵之才」所提升的“兵种专精全属性加成”；本服暂无该战斗/加成模型 → 天赋 I 仅存状态（⚠️）。

## 2. 协议与抓包

- 协议定义（`analysis/apk_net_pb/cs_hero.pb`，`proto_dump.py`）：
  - `1213 ActivateHeroTalent_C2S {1:heroId int32, 2:talentId int32, 3:repeated ItemInfo{1:id,2:num}, 4:traitId int32}` → `1214`（空 S2C，仅 errorCode；成功弹 `PopupBox_HeroTalentActiveSuccess`）。
  - `837 HeroTalentUp_C2S {1:heroId, 2:talentId, 3:auto}` → 838；`839/841/843/1215` 同表；`proto_Hero.talent(18) repeated proto_HeroTalent{1:id,2:activate,3:specialTalentTrait,4:level}`；`talent_deleted(2018)`、`talent_is_cleared(4018)`。
- **实机 1213 抓包**（`analysis/r147_hero_talent_live_log.txt`）：
  - 腓力 I：`100108101a0608d9b3011002` = heroId 16、talentId 1、items=[{23001,2}]、trait 0。
  - 腓力 II：`100208101a0608dab3011002` = heroId 16、talentId 2、items=[{23002,2}]。
  - 腓力 III：`2082c712100308101a0608d9b3011005` = **traitId=304002**、heroId 16、talentId 3、items=[{23001,5}]。
  - 腓力 IV：`100408101a0608d9b301100a` = heroId 16、talentId 4、items=[{23001,10}]。
  - 曹操 I–VIII 由日志确认 talent=1..8；VII items=[[19201,4],[23001,6]]；服务端日志 `ActivateHeroTalent hero=18 talent=7(谋守双绝) items=[[19201, 4], [23001, 6]] trait=307001 -> active=[1..7]`。
  - 客户端自动携带 `traitId`（`specialTalentTrait`）：III 两名英雄均 304002；曹操 V=305008、VI=306003、VII=307001、VIII=308001；I/II/IV=0。`talent_traits.json` 为官方 25 个特质白名单（304001–304004/305001–305009/306001–306008/307001–307003/308001）。
- `837`：当前树无等级/无升级入口，客户端未发 837；服务端显式 `838 error TALENT_UP_NOT_SUPPORTED`（不用 generic empty 假成功）。

## 3. 服务端实现（R147）

| 文件 | 内容 |
|---|---|
| `server/hero_talent.json`（新） | 8 节点表（talentId/index/roman/name/description/reqLevel/prereq/costColor/costCount）+ 腓力四世 V 描述 overrides + colors（purple=4/orange=5）；`_meta` 标注来源与官方 ⚠️。 |
| `server/talent_tokens.json`（新） | 官方 ItemConfData type 77（158 行）/78（3 行）→ 品质 field17：161 个信物（q4=17、q5=144）；23001=4、23002=5、23004=5。 |
| `server/talent_traits.json`（新） | 官方 HeroTalentTraitConfData 25 个 traitId。 |
| `server/hero_talent.py`（新） | `token_quality/is_token/hero_talents/active_ids/talent_config/target_hero/activate_talent(p,hero_id,talent_id,items,trait_id)`（校验顺序：英雄→天赋→已激活→等级→前置→trait 合法性→items 非空/数量/信物/颜色→总数量→拥有；全通过才扣、写 `talents`+`talent_cost`）与 `proto_fields(h)`（talent18 + 4018）。 |
| `server/game_logic.py` | `1213` 处理：解析 field1/2/3/4 → `hero_talent.activate_talent` → 失败 `1214 error_code=1`（`HERO_NOT_FOUND/TALENT_INVALID/TALENT_ALREADY_ACTIVE/TALENT_LEVEL_NOT_ENOUGH/TALENT_PREREQ_NOT_MET/TALENT_TRAIT_INVALID/TALENT_ITEM_EMPTY/ITEM_INVALID/TALENT_ITEM_INVALID/TALENT_ITEM_COLOR_MISMATCH/TALENT_ITEM_COUNT_MISMATCH/ITEM_NOT_ENOUGH`）→ 成功 `save` + **552 → 1214**（先 552 后 1214，日志含 active/count/quality/specialTrait）；`837` 显式拒绝。 |
| `server/player_data.py` | `_hero_entry` 追加 `hero_talent.proto_fields(h)`（talent 18/4018）；`hero_property_values` 天赋固定属性：III 谋略+20、VII 谋略+13 守备+13（实机 UI 原文“不享受阵容加成”→ 固定加点；战力由 `sum(props)*10` 自动 +200/+260）；`equip_skill_slots(hero,p)`（槽1 等级≥5；槽2 等级≥20+天赋 II+固有技能 Lv≥10）并接入 `_hero_entry` heroSkillSlot(21)/backup(75) 与 `equip_hero_skill` 1018、`__post_init__` 规整。 |
| `server/tests/test_protocol.py` | `Round147HeroTalentTests` 2 项（见 §7）。 |

**552 实测（解析当前存档；`proto.as_dict(build_user_attr)`）**：曹操(18) `talent18=[(1,1,0,1),(2,1,0,1),(3,1,304002,1),(4,1,0,1),(5,1,305008,1),(6,1,306003,1),(7,1,307001,1),(8,1,308001,1)]`、`power=10435`、无 4018；腓力(16) `[(1,1,0,1),(2,1,0,1),(3,1,304002,1),(4,1,0,1)]`、`power=10035`、`heroSkillSlot=[200065]`；无天赋英雄 `cleared4018=1`。

## 4. 实机结果（最终代码运行，13:29–13:42）

- 注入态（`_r147_inject_test_state.py`，备份 `_save_before_r147_talent.json`）：腓力四世(16)/曹操(18) 等级 45；items 23001=60、19201=30、23002=12。
- **腓力四世(16)**（13:30:36–13:31:38）：I（`hero=16 talent=1 items=[[23001,2]]`，r2259 成功弹窗）→ II（`talent=2 items=[[23002,2]]`，r2262 树 I/II 已激活、III 解锁）→ III（`talent=3 items=[[23001,5]] trait=304002`，r2263）→ IV（`talent=4 items=[[23001,10]]`，r2266 树 I–IV、V 解锁且显示腓力版描述）。英雄页：**谋略 252.90→272.90**、横幅「IV 英雄天赋」（r2267）；战力 9835→10035。
- **曹操(18)**（13:36:36–13:39:39）：I `[[23001,2]]` → II `[[23002,2]]` → III `[[23001,5]] trait=304002` → IV `[[23001,10]]` → V `[[23001,10]] trait=305008` → VI `[[23001,10]] trait=306003` → VII `[[19201,4],[23001,6]] trait=307001`（r2277a：一键放入自动 19201×4+23001×6=10/10）→ VIII `[[23002,4]] trait=308001`（r2283 成功弹窗「我军受到的所有伤害降低1.8%。」战力 **10435**；r2284 树 8 节点全金、右「已激活」）。
- 英雄页（r2285）：**武力 285.00、守备 313.50→326.50、谋略 256.50→289.50、摧城 142.50**；横幅「**VIII 英雄天赋**」；技能 对酒当歌/天下归心/持久战。战力 9975（285+313.5+256.5+142.5=997.5×10）→ **10435**（+200 III、+260 VII）。
- 消耗核对：23001 由 60 降到 0（腓力 2+5+10=17，曹操 2+5+10+10+10+6=43）；19201 由 30 降到 26（腓力 0、曹操 4）；23002 由 12 降到 4（腓力 2、曹操 2+4）；27052 将印 2 未动；7003 150 未动。
- **重登**（13:40:25 服务端重启后重连；552 10994B）：r2289 英雄页「VIII 英雄天赋」+ 326.50/289.50 保持；r2290 天赋树 8 节点全金「已激活」；存档 `_save_after_r147_talent_live.json`：hero16 talents `[(1,0),(2,0),(3,304002),(4,0)]`、skills [200064,200060,200065]；hero18 `[(1,0),(2,0),(3,304002),(4,0),(5,305008),(6,306003),(7,307001),(8,308001)]`；`talent_cost` 记录每节点实扣信物。
- **恢复干净档**（13:41:37）：曹操 30 级「尚无天赋」、210.00/231.00/189.00/105.00、技能 对酒当歌/天下归心/持久战、无 23001/19201/23002（r2292/r2294）；`_save_before_r147_talent.json` 与当前存档一致（15 英雄/22 道具/7003=150/coins15=1000013746）。

## 5. 技能槽位与天赋 II 的实机边界

- 已实机装配第一装配槽：腓力英雄页 `+` → `Menu_HeroSkillListN`（r2269）→ 选避芒击惰 → 装配 → **1018 `20 81 9b 0c 08 10 10 00`**（skillId 200065、heroId 16、slot 0）→ `HeroEquipSkill hero=16 slot=0 skill=200065 equipped=[200064,200060,200065]`；英雄页显示第三技能「避芒击惰」（r2270）；重登保持（r2272，552 heroSkillSlot=[200065]）。
- 第 4 个技能圈（锁）点击 → `PopupBox_ItemGetWay`「解锁技能槽位」（r2271/r2273）原文：“英雄等级达到5级时解锁技能槽位1。英雄在20级后激活天赋II‘技能修行’可解锁装配技能槽位2。解锁技能槽位2，同时固有技能等级达到10级，即可装配第二个技能技能。” 要求：腓力四世达到20级（已达成）/ 至高王权技能达到10级（r2271 未达成 → 前往）/ **激活天赋II阶（已达成，绿色）**。
  - r2271 时天赋 II 已激活、固有技能 Lv1 → 第三项已达成，第二项未达成 → 第 4 圈仍锁（一致）。
  - 注入 `p.skills` 中 200060（至高王权，HERO_SKILLS[16]=[200064,200060] 的固有技能）与 200008 level=10 后重启重登：552 `heroInfo.skill13 200060: level 10 stage 1 equipHero [16]`、`hero16.skill7 200060: level 10` 已核对；但 r2273 弹窗仍显示「至高王权技能达到10级 [前往]」→ **客户端判定“技能等级”口径未明**（可能取升阶/突破/其他字段，而非 skill.level）。→ **第二装配槽实机装配未闭环（⚠️）**；服务端按弹窗三条件实现槽位（单测：等级<5 → 0 槽；天赋 II + 固有 Lv1 → 仍 1 槽、1018 slot=1 `SKILL_SLOT_LOCKED`；固有 Lv10 → 2 槽、1018 slot=1 成功、552 heroSkillSlot 2 项）。
- 英雄页横幅右侧两个 `+` 框（天赋核心位置）点击无 UI/无请求（r2294）；`841/843`（天赋核心位置/吞噬）与 `839`（天赋重置）、`5294–5297/5377`（觉醒）未实现 ⚠️。

## 6. D16 勘查（未实现；❌ 保持）

- 官方表：`HeroTalentConfData.pbin` 98,558B = **AOEPBIN**（不可读；节点数据只能来自实机 UI/抓包）；`HeroTalentTraitConfData.pbin` 302B 可读（25 行 id→id）；`HeroWeaponConf` 8,559B、`HeroWeaponFetterConf` 6,530B、`HeroWeaponPropConf` 3,443B、`HeroWeaponRefineLevelConf` 366B、`HeroWeaponTalentConf` 1,973B、`HeroWeaponTalentMatchingDegreeConf` 532B、`HeroWeaponBlueprintConf` 463B、`WeaponRecruitRewardData` 4,541B、`WeaponRecruitGiftData` 90B、`WeaponLuckyModeConf` 76B、`WeaponBuildViewConf` 807B、`HeroWeaponMiscConf` 160B、`HeroWeaponPropConf_1` 227B —— 均为可读 com.tencent 表（尚未消费）。
- 协议（`pc_proto_ids.json`）：武器 `2545/2546 ForgeWeapon`、`2595/2596 RefineWeapon`、`2603/2604 ResetWeapon`、`2605/2606 DecomposeWeapon`、`2628/2629 EquipWeaponForHero`、`2630/2631 UnEquipWeaponForHero`、`2660/2661 EquipWeaponForAnotherHero`、`2662–2669` 武器天赋候选/刷新/选择/匹配度；武器招募 `3663/3664`、`3669/3670`、`3671–3673`、`3695/3696`、`3700/3701`、`3901/3902`、`4017/4018`；装备 `2964–2971 LevelUp/Equip/Unload/AddNewEquipmemt`；坐骑 `1382/1383`、`1398/1399`；皮肤 `2816/2817`；觉醒 `5294–5297`、`5377/5378`；神兵 `5951–5953`。字段 schema 可经 `analysis/proto_dump.py` 从 `apk_net_pb/*.pb` 取得（`cs_hero.pb`、`cs_heroweapon.pb`）。
- 入口勘查：英雄页右上双剑图标=**兵种专精 tooltip**（r2293），非武器/装备；英雄简介/技能/天赋页未发现武器或装备入口；武器/装备可能经独立系统（武器招募/锻造等）进入，本轮未定位。
- 结论：D16 本轮仅完成表/协议/入口勘查，**未实现**（不冒充）；下一轮可从武器系统（读表 + 2628/2630 装备/卸下 + 552 武器字段）或装备 `2964–2971` 切入。

## 7. 单测（177 → 179 OK）

`Round147HeroTalentTests`（`server/tests/test_protocol.py`）：
1. `test_talent_tree_config_and_1213_chain_round147`：配置 8 节点（等级/前置/颜色/数量/名称/描述）；token 品质（23001=4、23002=5、19201=4、19014=5、27052/20012=0）；初始 552 空 talent + 4018；曹操 I→II→III(trait 304002)→IV(混合紫 19201×4+23001×6)→V→VI→VII→VIII 全链 1213 成功（[552,1214]）；错误前置 II、重复 I 被拒；552 talent18 值含 trait；III 谋略+20、战力+200；VII 谋略/守备+13；英雄 II 后固有 Lv1 时 1018 slot=1 `SKILL_SLOT_LOCKED`、固有 Lv10 后 `equip_skill_slots=2` 且 1018 slot=1 成功、552 heroSkillSlot 含新技能；他英雄独立（腓力 I 橙信物拒、紫信物成功后 II 缺前置被拒）；837 拒绝 `TALENT_UP_NOT_SUPPORTED`；重登 talents/talent_cost/items 保持。
2. `test_talent_rejections_no_partial_write_round147`：`TALENT_INVALID`（9/0）、`TALENT_ITEM_EMPTY`、`TALENT_ITEM_INVALID`（7003/27052/13001）、`TALENT_ITEM_COLOR_MISMATCH`、`TALENT_ITEM_COUNT_MISMATCH`（1/3/4/负数）、`ITEM_NOT_ENOUGH`、`TALENT_PREREQ_NOT_MET`、`TALENT_LEVEL_NOT_ENOUGH`（艳后 10 级）、`HERO_NOT_FOUND`、`TALENT_TRAIT_INVALID`（999）、数量 0 `ITEM_INVALID` —— 全部拒绝且 items/hero.talents 完全不变；随后正常激活 I 成功、V 缺 IV 前置仍拒。

## 8. 边界（如实）

1. **官方对照 ⚠️**：`HeroTalentConfData` 为 AOEPBIN 不可读；节点名/描述/等级/前置/颜色/数量来自实机 UI 原文（曹操 8 节点、腓力四世 I–V 实读；描述随英雄不同仅验证腓力 V）；traitId 由客户端自动携带（其选择逻辑未定位、`ChooseSpecialTalentTrait 1215` 未实现）；天赋效果中仅 III/VII 的固定属性在本服属性/战力中生效，I/IV/V/VI/VIII 为兵种专精/全属性加成%/战斗效果（本服无战斗/加成模型，仅存状态 ⚠️）。
2. **实机覆盖**：曹操 18 节点 I–VIII（8/8）、腓力四世 16 节点 I–IV（4/8；V–VIII 因信物分配未逐一点击激活，但 V 解锁与描述已实机读取）；其它 13 名英雄未逐一点击（talentId/需求/消耗按全局树，⚠️ 描述覆盖未知）。
3. **注入态**：等级 45（腓力/曹操）、紫橙信物（23001/19201/23002）、固有技能 Lv10、`beforeGua` 无关；已全部恢复干净档（`_save_before_r147_talent.json`）。
4. **仅单测**：1018 slot=1 第二装配槽成功路径（实机卡在固有技能等级判定口径）；837/839/841/843/1215 拒绝或未实现；中低等级英雄的槽位门槛（等级<5 → 0 槽）。
5. 天赋重置/返还（839）、天赋核心（841/843）、觉醒（5294+）、天赋升级（837）未实现。
6. 客户端在干净档重登后曾残留 `Menu_HeroTalentMain` 栈（r2291：节点锁但右下仍显示旧「已激活」文案），点返回即回英雄页正常（r2292）；为客户端缓存显示边界，不影响服务端状态。

## 9. 证据清单

- 截图（`docs/screenshots/`）：**629–662**（34 张；包含 8 节点 UI 原文、橙/紫信物列表、激活成功弹窗、树状态、属性/战力、重登保持、干净恢复、D16 勘查 tooltip）。
- 日志：`analysis/r147_hero_talent_live_log.txt`（315 行；13:17–13:43；含 1213/1214/1018/552、`ActivateHeroTalent` 全字段、`HeroEquipSkill`、`Login_C2S`；13:25–13:27 为首次探索（trait 未存前），13:30–13:39 为最终代码运行）。
- 存档：`_save_before_r147_talent.json`（干净档）、`_save_after_r147_talent_live.json`（实机后：hero16 4 天赋/技能 200065；hero18 8 天赋；items 剩余）；
- 代码：`server/hero_talent.py`、`server/hero_talent.json`、`server/talent_tokens.json`、`server/talent_traits.json`、`server/game_logic.py`（837/1213）、`server/player_data.py`（talent18/属性/槽位）、`server/tests/test_protocol.py`；
- 辅助：`analysis/_r147_inject_test_state.py`、`analysis/r147_update_docs.py`；
- 文档：清单 D15/D16/§CS Round 147、README §118、update-record §143。

## 10. 下一批

**D16 装备/武器**（先做可读武器表 + 2628/2630 装备/卸下 + 552 武器/坐骑字段与英雄页/背包入口；装备 2964–2971 视入口）→ **奖池推荐/复刻日历** → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余（1346、1948/2936/1219/1905、5999）→ D15 剩余（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽 1018 slot=1 实机口径、其它英雄描述核对）。
