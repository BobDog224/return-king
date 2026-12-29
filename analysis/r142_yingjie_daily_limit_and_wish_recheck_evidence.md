# Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）

## 1. 官方英杰池每日上限 200（服务端强制，实机）

### 1.1 规则来源
- 官方 story-65535 `HeroRecruitGeneralPool_replace.pbin` row 500 `f36=200`；客户端「传奇英杰」页右下显示 **「今日招募次数上限：200」**（R141 图 558/r2104 已实机）。
- R141 边界：该上限仅客户端展示、服务端未强制。本轮实现服务端强制。
- 规则写入 `server/hero_recruit_rules.json` 新顶层段：
  `"daily_limits": {"500": {"daily_limit": 200, "source": "story-65535 HeroRecruitGeneralPool_replace row 500 f36=200；客户端传奇英杰页显示“今日招募次数上限：200”", "rule": "每自然日（本地日期）最多招募 200 次；达上限后拒绝（RECRUIT_LIMIT，不抽不扣）；超出余量按余量执行；跨日归零"}}`
- 服务端 `hero_recruit.DAILY_LIMITS` 由表派生（缺表回退 `{500: 200}`）。

### 1.2 实现（`server/hero_recruit.py`、`game_logic.py`）
- 计数状态：`hero_recruit["dailyLimitCounts"][str(poolId)] = {"date": "YYYY-MM-DD", "count": N}`（权威、随存档持久化）；**本地日期变化自动归零**（`daily_limit_state`）；与 `poolDaily` 历史累计分开；对设了每日上限的池，`poolDaily[pool]` 同步为**当日计数**，使 552 `recruitLimit.dailyRecruitTimes` 与每日上限一致（`durationToFresh` 仍为到次日零点秒数）。
- `recruit_hero` 在池 19 上限块之后、英杰券预检之前插入每日上限块：
  - 当日余量 `remain=200-used`；`remain<=0` → 493 error `RECRUIT_LIMIT`（不抽不扣、计数/券/英雄不变；返回 info 带 `daily_limit=200/daily_used/daily_limit_stopped=True`）；
  - 请求次数 `count>remain` → 截断为 `remain`（`daily_limit_stopped=True`；扣费/券/发奖/计数按实际次数；与池 19 上限同口径）；
  - 实际抽完后 `dailyLimitCounts[500].count += count`；`poolDaily[500]=当日计数`。
- 返回 info 增 `daily_limit_stopped / daily_limit / daily_used`；`game_logic` 492 日志尾部增 `dailyStop=%s dailyUsed=%d dailyLimit=%d`（其它池打印 `False 0 0`）。
- 跨日：`daily_limit_state` 读到的 `date != 今天` → 视为 0；当日首次抽后写入今天日期与计数。

### 1.3 单测（170→171 项 OK）
新增 `test_yingjie_daily_limit_200_round142`：
- 断言 `DAILY_LIMITS[500]==200`、跨日 `daily_limit_state` 归零；
- **A 当日 199 → 单抽成功（第 200 次）**：`dailyLimitCounts.500={date:今天,count:200}`、2055 1000→999、女帝 15 新英雄、552 `recruitLimit[500].dailyRecruitTimes=200`、存档保持；**再抽 → 493 error `RECRUIT_LIMIT`**，2055 仍 999、英雄/计数/池累计均不变；
- **B 当日 198 + 五连请求（5 券）**：余量 2 → 只抽 2 次（`recruit pool=500 x2`）、扣 2 券（5→3）、新英雄 15/154、`dailyLimitCounts=200`、552 `dailyRecruitTimes=200`；再单抽 → `RECRUIT_LIMIT`、券仍 3；
- **C 跨日归零**：昨天 count=200 → 今天单抽成功、计数变 `{date:今天,count:1}`、券 5→4；池 500 当日已 200 时 **池 600 单抽仍成功**（其它池不受影响）。

### 1.4 实机（图 560–562；`analysis/r142_yingjie_daily_live_log.txt` 13 行）
- 备份干净档 `analysis/_save_before_r142_yingjie_daily.json`；停服注入：`items["2055"]=5`、`hero_recruit.dailyLimitCounts={"500":{"date":"2026-12-29","count":199}}`；重启。
- **11:52:53 登录**：`Login_C2S` → 552(8968B) → 1379(73583B，热更表同 R141)；客户端恢复显示缓存的新英雄页（陆逊）→ 点「跳过全部」回到「传奇英杰」页（图 560/r2109：可招募 5、按钮「英杰招募 1（券）」、右下「今日招募次数上限：200」、底部官方文案）。
- **11:53:19 单抽（当日第 200 次）**：客户端 `492 body=17 38004001100120001808480008f4035000` → 日志：
  `RecruitHero pool=500 x1 free=False spentSilver=0 spentGold=0 spentItem={'item_id': 2055, 'amount': 1} spentRes={'resource_id': 0, 'amount': 0} newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154, 1)]] continueReq=0 continueAct=1 continueStop=False limitStop=False specialHero=0 autoStageUp=[] autoDecompose=[] autoCost={} decomposeNum=0 autoSkillPoint+0 tenEpic=[] fiveLegend=[] dailyStop=False dailyUsed=200 dailyLimit=200`
  → 493(41B) `hex=001308ed03101a28bdb7b9ffab343088b8b9ffab340a0e0a0508820910011084b8b9ffab34180a5001` → 552(9297B)。
  存档：`dailyLimitCounts.500={"date":"2026-12-29","count":200}`、`poolDaily.500=200`、2055 5→4、英雄 15→16（154 陆逊）、sp 1350→1360。
- **11:53:55 第 201 次尝试**：客户端仍发 `492 body=17 38004001100120001808480008f4035000` → 日志 **`RecruitHero rejected pool=500 x0: RECRUIT_LIMIT`** → 493(38B) `hex=002408ed0310241801220d524543525549545f4c494d49542894d3bbffab3430fbd3bbffab34`；客户端弹通用错误 `protoId: 492 errorCode: 1`（图 562/r2113）→ 点确定关闭。存档不变：`dailyLimitCounts=200`、2055=4、英雄 16、sp 1360。
- **重登保持（11:54:23）**：重启后 `Login_C2S` → 552(9266B) → 1379(73583B)；存档 `dailyLimitCounts.500={"date":"2026-12-29","count":200}`、2055=4、英雄 16（154 在）、sp 1360；552 `recruitLimit[500]`：`dailyRecruitTimes=200`、`totalRecruitTimes=1`、`durationToFresh=43527`（到次日零点秒数）。
- 恢复干净档 → **11:54:52** 重连；干净档：15 英雄/无 154/无 2055/`dailyLimitCounts` 无/`extroByPool` 仅 201/sp 1350/金币 1000000019。
- 图 560/r2109（上限前，可招募 5）、图 561/r2112（第 200 次后，可招募 4、今日上限 200 仍在）、图 562/r2113（第 201 次被拒的客户端通用错误弹窗）。

### 1.5 边界（如实）
- **客户端未本地化上限提示**：客户端对 493 错误只显示通用 `protoId: 492 errorCode: 1`（与 R138 池 19 超限同现象）；服务端确实返回 `RECRUIT_LIMIT` 并拒绝。客户端「今日招募次数上限：200」为 f36 静态文案，不显示已用/剩余日次数。
- 每日上限按**本地日历日**（服务器 `time.strftime("%Y-%m-%d")`）重置；跨日已单测（昨天→今天），未实机改系统日期。
- 五连在英杰池客户端隐藏（仅单测/协议验证）：B 用例验证余量截断（5 券请求余量 2 → 抽 2 扣 2）。
- 上限 200 只加在池 500（官方 f36=200）；官方行 f40=99999 的“总上限”未单独强制（数值 99999 视为不限制；未在文档/抓包中定位语义，记为遗留）。
- 客户端 0 券时本地拦截（R141 r2103）；每日上限由服务端强制（客户端仍会发 492，服务端拒绝）。

## 2. D10 心愿配置缺失复核（纠错：配置存在；本服未实现心愿池）

- **此前结论**（R119，清单 §CL Round 119 / README §90）：“dev_cfg/device_pbin 搜索 wishControl/wishPoolId/WishRecruit/wishCfg 仅协议 tba 命中 → 无心愿配置表 → 心愿 UI 不可开”。本轮复核发现该结论**不完整**：
  - APK `assets/res/main/protobuf/cfg/pbin_story/data_story_1004/WishRecruitControlConfig_replace.pbin`（`analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin`，1635B，**26 行**）与 `data_story_65535/...`（4634B，**81 行**）均存在且为 `encrypt`-XOR 可读表（表头 `WishRecruitControlConfig`）。
  - story-1004 `HeroRecruitGeneralPool_replace.pbin`（115 行）里**存在 26 个心愿池行**：id **319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549**（与 Wish 表 26 行 id 一一对应）；story-65535 的 330 行池表反而不含这些 id。
  - 行样例（1004）：`319 心愿招募 type=4 cost{1:15,3:198,4:928} f11=500 f15=96 f18=10 f20=wishstone f28=4 f36=200`；`322 周年心愿 f11=250 f36=250`；`326 开拓心愿 f11=250 f36=250`；`368 起航心愿 f15=4051 f11=250 f36=250`；`549 新服心愿 f15=4053 f11=250 f36=250`；f13 同“每次普通招募获得10点技能点，并赠送随机英雄或技能”，f39 文案以“1. 心愿招募卡池开…”开头（心愿望池规则）。
  - `WishRecruitControlConfig` 行样例：`319 → {1:1, 2:1, 3:{1:1,2:160,3:10,4:1}, 4:[{1:48,2:2300222},{1:88,2:2300223},{1:148,2:2300224}], 5:'0'}`；`368 → {1:1,2:1,3:{1:1,2:100,3:80,4:1}, 4:[{1:25,2:2300222},{1:50,2:2300223},{1:80,2:2300224}], 5:'0'}`（含心愿档位/奖励包 2300222/2300223/2300224、门槛 48/88/148 或 25/50/80 等；字段语义待按 ResHero.pb schema/客户端脚本逐项确认）。
  - 协议：R119 已定位 2199 `ChooseRecruitWish_C2S` / 2205 `GetWishRecruitActiveReward_C2S`；`HeroLotteryNet` `Req_ChooseRecruitWish_A2S(poolId,slots)`。
- **本服现状**：`hero_recruit.POOL_GROUP` 不含 319..549；1288/1481 不列出这些池 → 客户端无「心愿招募」入口；`WishRecruitControlConfig`/心愿池行未被服务端消费。**D10 心愿仍 ❌/未实现**，但性质由“配置缺失”更正为 **“官方配置/池行存在（story-1004），本服尚未接入 26 个心愿池与 2199/2205 心愿流程”**。
- **后续实现路径（R143+）**：把 26 个心愿池行按需纳入 `POOL_GROUP`/1288（或先做 1–2 个活动池实机）；解析 `WishRecruitControlConfig`（ResHero.pb schema + 客户端脚本确认字段：心愿槽位、保底/门槛、奖励包 2300222–2300224）；实现 2199 选心愿英雄（`slots`）、心愿计数/必得、2205 领取；`HeroRecruitTotalPool`/`AdvancedHeroRecruitPool` 预览映射；实机验证。本轮仅完成复核与纠错，未实现，不冒充完成。

## 3. 证据与下一批

- 证据：本文件；`analysis/r142_yingjie_daily_live_log.txt`（13 行）；截图 560（`docs/screenshots/560-r142-yingjie-daily-before-200-r2109.png`）、561（`docs/screenshots/561-r142-yingjie-daily-after-200-tickets4-r2112.png`）、562（`docs/screenshots/562-r142-yingjie-daily-201-rejected-r2113.png`）；`analysis/_save_before_r142_yingjie_daily.json`；`server/hero_recruit_rules.json`（daily_limits 段）；`server/hotfix/HeroRecruitGeneralPool_replace.pbin` 同 R141。
- 文档：清单 D18b/D10 行 + §CS Round 142；README §113；update-record §138；R119 心愿“配置缺失”表述在清单/README §90 补 R142 更正。
- 下一批：D10 心愿池接入（26 个心愿池 + WishRecruitControlConfig + 2199/2205）→ D9 官方奖励/阈值（AOEPBIN 保持 ⚠️）→ D13 悬项（1031/244、属性点 +0/+20）→ D15/D16 天赋装备。
