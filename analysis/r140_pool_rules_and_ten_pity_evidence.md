# Round 140（2026-12-29）：逐池 f39 规则表 + 池 19「10 次必赠史诗或传奇」实机阈值−1

## 1. 规则表（服务端权威配置）

来源：官方 `HeroRecruitGeneralPool_replace.pbin` f39 规则文本 + 客户端招募页展示逐池抽取（r2069 池 19 / r2083 池 600 / r2089 池 19）。服务端读取 `server/hero_recruit_rules.json`（`hero_recruit.POOL_RULES`），保底/上限/时长均由表派生。

| 池 | 名称 | 5 抽传奇 | 10 抽史诗/传奇 | 50 抽特选 | 上限 | 时长 | f39 原文要点 |
|---|---|---|---|---|---|---|---|
| 600 | 万里江山 | ✅ | — | — | 0 | 168h（自建 ⚠️，f39 无时长） | 每5次招募必得传奇英雄 |
| 15 | 潜龙出渊 | ✅ | — | — | 0 | 120h（f39：开服持续5日） | 开服持续5日；每5次招募必得传奇英雄 |
| 16 | 潜龙出渊 | ✅ | — | — | 0 | 120h（f39：开服持续5日） | 同 15 |
| 19 | 新人特选 | — | ✅ | ✅ | 50 | 720h（f39：服务器开启后30天内） | 50抽内必赠特选英雄之一（孙尚香/李广/廉颇/项楚/汉尼拔）；总计可抽取50次，抽取50次后卡池将自动隐藏 |

- 池 19 的「10次必赠史诗或传奇 / 50次必赠特选传奇英雄」来自客户端页面展示（r2069/r2089）；f39 的 50 抽特选与 50 抽上限见 R138。
- 其它池（1–14、17、18、201–203、414、512、700 等）f39 无上述保底文本 → 未列入规则表，仍走通用自建 5 抽/10 连保底（官方对照 ⚠️，见 §6）。

## 2. 服务端实现

`server/hero_recruit.py`：
- 新增 `import json`；`_RULES_FILE = server/hero_recruit_rules.json`，`POOL_RULES = json.loads(...)["pools"]`（缺失/损坏回退旧默认）。
- 规则表派生常量（实测）：`FIVE_PITY_LEGEND_POOLS=(15,16,600)`、`TEN_PITY_EPIC_POOLS=(19,)`、`RULE_POOL_IDS=(15,16,19,600)`、`NEWBIE_SPECIAL_POOL_ID=19`、`NEWBIE_SPECIAL_MAX_PULLS=50`、`NEWBIE_SPECIAL_HERO_IDS=(40,48,58,7,23)`；`POOL_DURATION_HOURS` 合并表内时长（15/16=120、19=720、600=168 不变）。
- `recruit_hero` 保底顺序（按池规则）：
  1. **5 抽传奇**：`FIVE_PITY_LEGEND_POOLS`（600/15/16）按池 `pityOrange` 逐抽计数，每满 5 抽强制 `_ensure_card(featured, allowed)` → 5★ 英雄卡（未拥有优先；全部已拥有→信物）；不再叠加通用规则（R139）。
  2. **规则表池不再走通用 5 抽保底**：`elif int(pool_id) in RULE_POOL_IDS: pass`——池 19 只按其官方 f39 规则（10 抽史诗/传奇 + 第 50 抽特选），避免旧「5 抽必得英雄」提前消耗 10 抽保底。
  3. **其它池**：旧通用 5 抽规则（整批未出新英雄且 `pity_before+count>=5` → 末抽必得英雄卡）。
  4. **10 抽史诗或传奇**：`TEN_PITY_EPIC_POOLS`（池 19）按池累计 `totalRecruitCnt` 每满 10 抽，把该抽替换为 `_ensure_card(featured, allowed)` → 必得史诗/传奇英雄卡（池 19 英雄均 5★ 传奇；未拥有优先，全部已拥有→featured 信物）；修复旧缺陷（池 19 十连把第 1 抽强改成 featured 英雄 12）。
  5. **其它池** `count>=10`：保留旧「10 连必得 featured」自建保底。
  6. **池 19 第 50 抽特选**：仍由 `NEWBIE_SPECIAL_MAX_PULLS` 后置覆盖末抽（R138），与第 10 抽同为 10 的倍数时只发一次特选；`specialGranted` 每池一次；达 50 抽后 `RECRUIT_LIMIT`。
- 返回 info 新增 `ten_epic`（强制抽下标列表）；`game_logic.py` 492 日志新增 `tenEpic=%s fiveLegend=%s`。

## 3. 单测（168→169 项 OK）

新增 `test_round140_pool_rules_and_thresholds`：
- **规则表断言**：`POOL_RULES` 600/15/16 `five_pity_legend`、19 `ten_pity_epic_or_legend`/`fifty_pity_special`/`max_pulls=50`；`FIVE_PITY_LEGEND_POOLS={600,15,16}`、`TEN_PITY_EPIC_POOLS=(19,)`、`RULE_POOL_IDS={600,15,16,19}`、`NEWBIE_SPECIAL_MAX_PULLS=50`、`NEWBIE_SPECIAL_HERO_IDS=(40,48,58,7,23)`、时长 19=720/15=120/16=120/600=168。
- **池 19 十连（累计 0→10）**：第 1 抽保持自然抽技能卡 20053（**不再被强改 featured 12**）、第 10 抽 = 英雄 12 卡 1012；`ten_epic=[9]`；存档 `total=10/gained1/since0/pity0/specialGranted false`；552 池 19 `gained1/idx10/before0/next25`；池 600 不受影响。
- **池 19 阈值−1（累计 9→14）**：五连第 1 抽（累计第 10 抽）= 1012，其余 4 抽技能卡，第 5 抽不被通用 5 抽保底改成英雄；`total=14/gained1/since0/pity0`；552 `idx14/before0/next25`；再单抽 1 次（14→15）保持自然抽技能卡、`sinceOrange=1`、`pity=1`、552 `before1/next24`（不重复触发）。
- **池 15 阈值−1（pity=4）**：单抽 → 英雄 27 卡 1027（未拥有优先）；`extroByPool.15={total5,pity0,gained1,since0}`；552 池 15 `gained1/idx5/before0/next25`；池 16 仍 `total4/pity4/before4/next21`。
- **池 16 阈值−1（pity=4）**：单抽 → 英雄 1 卡 1001（27 已拥有后池内下一个未拥有）；`extroByPool.16={total5,pity0,gained1}`；池 15 不变；552 池 16 `gained1/idx5/before0/next25`。
- 更新 `test_all_recruit_pools_and_milestone`：规则表池按表断言——600/15/16 仍 5 连必出新英雄、10 连 featured；池 19 不再要求 5 连新英雄，10 连断言「第 10 抽为史诗/传奇英雄卡」。

## 4. 阈值−1 实机序列对照

| 保底 | 阈值 | 注入 | 实机/单测 | 结果 | 证据 |
|---|---|---|---|---|---|
| 池 600 每 5 抽传奇 | 5 | `pityOrange=4,total=4,since=4` | **实机 R139** 11:16:02 单抽 | 第 5 抽英雄 8（卡 1008）；`newHeroes=[8] orange=1 pity=0`；存档 total5/pity0；552 `gained1/idx5/before0/next25` | R139 证据、图 554–555 |
| 池 15/16 每 5 抽传奇 | 5 | `pityOrange=4,total=4` | **仅单测**（隐藏池，客户端无入口） | 15→英雄 27（1027）；16→英雄 1（1001）；pity→0、total→5 | 本文件 §3 |
| 池 19 每 10 抽史诗/传奇 | 10 | `totalRecruitCnt=9,since=2,pity=2`（一致态：第 7 抽出英雄，8/9 抽未出） | **实机 R140** 11:22:41 五连 | 五连第 1 抽＝累计第 10 抽＝英雄 12（卡 1012，萨拉丁）；其余 4 抽技能卡；`tenEpic=[0]`；`total 9→14`、`since→0/pity→0`；552 `0/25、0/5、gained1、idx14` | 本文件 §5、图 556–557 |
| 池 19 第 50 抽特选 | 50 | `total=48`（余量 2） | **实机 R138** 11:10:17 五连 | 只抽 2 次（limitStop=True）；第 50 抽孙尚香 1040；`newHeroes=[40]`；扣 396 非 800；552 `gained1/idx50/before0/next25`；再抽 `RECRUIT_LIMIT` | R138 证据、图 552–553 |
| 池 19 第 50 抽特选（单抽） | 50 | `total=49`，孙尚香/项楚已拥有 | 单测 R138 | 第 50 抽强制李广 1048；`specialGranted=true` | `test_pool19_newbie_special_guarantee_round138` |

## 5. R140 实机（池 19 累计 9 → 五连第 1 抽必得）

- 备份干净档 `analysis/_save_before_r140_pool19.json`；停服注入：保留 `extroByPool["201"]`，新增 `"19":{"gainedOrange":0,"totalRecruitCnt":9,"sinceOrange":2,"sincePurple":2,"pityOrange":2,"specialGranted":false}`；兼容镜像 `extro` 指向 19（`beforeOrange2/beforePurple2/nextOrange23/nextPurple3/since2`）；全局 `totalRecruitCnt=51`、`pityOrange=2`。
- **11:21:40 登录**：`Login_C2S openid=cfdg_9374ee4799ea0c859206cd06 uid=7116277387` → `S2C type=552 (8961 bytes)`。
  - 抽前 552 body（保存于 `analysis/r140_552_login_pre_hex.txt`，8947B，25 条 extroInfo）：**池 19 `beforeO2/nextO23/beforeP2/nextP3`、gained0、idx9**；池 201 `2/23、2/3`、gained0、idx42；池 600 `0/25、0/5`、idx0。与注入一致。
- 客户端：跳过开场剧情 → 退出缓存结果页 → 招募（1810,984）→ 新人特选（214,740）；页面（图 556/r2089）：**新人特选 / 特选英雄 50次内必得 / 剩余次数 50/50 / 招募5次 800 -20% / 底部“10次必赠 史诗或传奇 50次必赠特选传奇英雄”**，「招募5次」按钮中心 (961,930)。
- 点「招募5次」→ 金币确认弹窗（r2090）「是否消耗 800宝石 购买物品？」→ 点「确定」(1148,795)。
- **11:22:41 请求**：`492 body=16 38004001100220001804480008135000`（pool=19, recruitType=2 五连, payMode=1）→ 日志：
  `RecruitHero pool=19 x5 free=False spentSilver=0 spentGold=800 spentItem={'item_id': 0, 'amount': 0} spentRes={'resource_id': 0, 'amount': 0} newHeroes=[12] orange=1 pity=0 skillPoint+50 pulls=[[(1012, 1)], [(20004, 1)], [(20020, 1)], [(20057, 1)], [(20024, 1)]] continueReq=0 continueAct=5 continueStop=False limitStop=False specialHero=0 autoStageUp=[] autoDecompose=[] autoCost={} decomposeNum=0 autoSkillPoint+0 tenEpic=[0] fiveLegend=[]`
  → **`tenEpic=[0]`**：累计第 10 抽（本批第 1 抽）强制英雄卡 1012；其余 4 抽自然技能卡。
  → `493 (109 bytes) hex=001308ed03101f28e5a1c9feab3430d5a2c9feab340a0e0a0508f407100110cfa2c9feab340a0f0a0608a49c01100110cfa2c9feab340a0f0a0608b49c01100110cfa2c9feab340a0f0a0608d99c01100110cfa2c9feab340a0f0a0608b89c01100110cfa2c9feab3418325001`（5 个 PullResult + gainedSkillPoint 50；`32`=50）→ `552 (9283 bytes)`。
- **结果页（图 557/r2093）**：5 张卡 = **萨拉丁（5★ 新英雄，英雄 12）**、进裂（4★ 技能）、连击（4★ 技能）、谋略训练（2★ 技能）、怒不可遏（4★ 技能）；获得技能点 **50**（1350→1400）；右上金币 **999999219**；英雄 15→16。
- **存档（抽后原始）**：`extroByPool["19"]={"gainedOrange":1,"totalRecruitCnt":14,"sinceOrange":0,"sincePurple":0,"pityOrange":0,"specialGranted":false}`；`heroes` 含 12；`coins["1"]=999999219`（1000000019−800）；`dailyRecruitCnt` 42→47、全局 `totalRecruitCnt` 51→56、`totalGetHeroCnt` 11→12。
- **抽后 552**（`analysis/r140_552_after_pull_hex.txt`，9241B）：**池 19 `beforeO0/nextO25/beforeP0/nextP5`、gained1、idx14**；池 201 保持 `2/23、2/3`、gained0、idx42；池 600 `0/25、0/5`。
- **重登保持**：11:23:53 重启后 `Login_C2S` → `552 (9255 bytes)`；存档 `extroByPool["19"]` 同值（gained1/total14/since0/pity0/specialGranted false），英雄 12 仍在（16 英雄）；552 池 19 `0/25、0/5、gained1、idx14`。
- 恢复干净存档 → 11:24:22 重连（`552 8961B`）；干净档：14 技能 / 15 英雄 / 无英雄 12 / `extroByPool={"201":{gained0,total42,since2,sinceP2,pity2}}` / `coins["1"]=1000000019`。
- 日志摘录：`analysis/r140_pool19_ten_pity_live_log.txt`（10 行：抽前登录+552、492、RecruitHero、493、抽后 552、重登登录+552、恢复后登录+552）。

## 6. 扣费核对与 800 vs 396 说明

- **R140 本次**：累计 9 抽，距 50 上限余 41 → 请求 5 连全部执行（`count=5`，`limitStop=False`）→ 池 19 五连价 **800**；确认框显示 800；日志 `spentGold=800`；原始存档 `coins["1"]` 1000000019→**999999219**（−800）；结果页右上显示 999999219。**恰好扣 800，无 396 差异**。一次 492 / 一次 493 / 一次 552 / 一次扣费，无重复扣费。
- **800 vs 396 差异只在 R138 的截断场景**：注入 total=48 → 距 50 上限仅 2 抽；客户端仍按五连价显示确认框「800宝石」，服务端按余量截断为 `count=2`（`limitStop=True`），扣费按实际 2 次 = 198×2 = **396**（日志 `spentGold=396`、存档 1000000019→999999623），结果页只出 2 张。确认框 800 是客户端五连标价，实扣以服务端实际执行次数为准。
- **沙盒金币补足**：`Player.__post_init__` 对金币(1)/帝国币(15) 低于 `NEAR_INFINITE_COIN=999999999` 的档在载入时补到 999,999,999（用户要求“接近无限”）。因此重登后原始档 `coins["1"]` 读为 999999999（由 999999219 被补足）；这不是扣费差异，抽后当次会话与原始存档均为 999999219。

## 7. 边界（如实）

- **池 15/16 仅单测**：隐藏池（无客户端入口），f39 规则已纳入规则表并由 `test_round140_pool_rules_and_thresholds` 验证阈值−1（15→27，16→1）；未实机。
- **池 19 页面只有「招募5次」按钮**（无单抽按钮），故阈值−1 实机采用五连：累计第 10 抽落在本批第 1 抽（`tenEpic=[0]`）。`sinceOrange=2/pity=2/total=9` 为一致态（第 7 抽出英雄、8/9 未出），且规则表池已不叠加通用 5 抽保底，故本批第 5 抽为自然技能卡，可明确归因于「10 次」保底。
- 「每 5 次必得传奇」按池 `pityOrange` 逐抽近似（抽到任何英雄即重置）；「10 次必赠史诗或传奇」按池累计每满 10 抽触发（自然出英雄不重置该 10 抽节奏）；官方 f39 未给出重置细则/概率，二者均为按文本的自建实现。池 19 英雄均 5★（满足“史诗或传奇”），候选按 featured→池内未拥有优先，全部已拥有→featured 信物（此时不是英雄卡）。
- **规则表池（600/15/16/19）只执行表内 f39 规则**：池 19 不再走通用 5 抽/10 连 featured；池 600/15/16 保留 R139 的 10 连 featured 自建保底（十连可能多于官方 2 张传奇，边界同 R139）。
- **其它池**（f39 无保底文本）仍用通用自建 5 抽必得英雄 + 10 连必得 featured，未与官方概率/保底逐池对照（D6/D7 仍 ⚠️）。
- 官方「每次普通招募必赠史诗或传奇」（万里江山页文案）未逐抽限制，抽卡仍可能出技能卡；池 19 页面「剩余次数 50/50」为客户端自身展示，服务端以池 19 累计计数并拒抽。
- 池 600 时长 168h 为自建；201–203 时长 720h 自建。

## 8. 证据与下一批

- 证据：`server/hero_recruit_rules.json`、本文件、`analysis/r140_pool19_ten_pity_live_log.txt`（10 行）、`analysis/r140_552_login_pre_hex.txt`、`analysis/r140_552_after_pull_hex.txt`、图 556（`docs/screenshots/556-r140-pool19-newbie-page-total9-r2089.png`）、图 557（`docs/screenshots/557-r140-pool19-10th-pull-hero12-salading-r2093.png`）；R139 证据（池 600 阈值−1）、R138 证据（第 50 抽特选 + 396 截断）。
- 下一批：D9 招募豪礼 / D18b 英杰池 AOEPBIN 阻塞项（尝试从客户端运行时内存/已解码缓存取得 `AtlasRewardData`、`CollectorHeroConfData` 的官方阈值/池配置；能读则对齐实机，不能则给出可复核证据保持官方对照 ⚠️）；D10 心愿配置缺失复核；D13 悬项（1031/244、属性点 +0/+20）；D15/D16 天赋装备。
