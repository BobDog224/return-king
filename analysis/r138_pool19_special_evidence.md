# Round 138（2026-12-29）：池 19「新人特选」官方 f39 规则实现——50 抽上限 + 第 50 抽必赠特选英雄（实机）

## 1. 官方 f39 规则（`HeroRecruitGeneralPool_replace.pbin` 池 19）
> 在50抽内，必赠以下特选英雄中的一个：孙尚香、李广、廉颇、项楚、汉尼拔。
> 奖池持续时间为服务器开启后30天内。
> 新人特选奖池总计可抽取50次，抽取50次后卡池将自动隐藏。

客户端页面（图 549/r2069、r2075）显示「特选英雄 50次内必得 / 剩余次数 50/50 / 招募5次 800 -20% / 10次必赠史诗或传奇 / 50次必赠特选传奇英雄」。

## 2. 服务端实现（`server/hero_recruit.py` / `game_logic.py`）
- 常量：`NEWBIE_SPECIAL_POOL_ID=19`、`NEWBIE_SPECIAL_MAX_PULLS=50`、`NEWBIE_SPECIAL_HERO_IDS=(40,48,58,7,23)`（孙尚香/李广/廉颇/项楚/汉尼拔；来自 `hero_data.HERO_NAMES`）。
- **50 抽上限**（`recruit_hero`，按池 19 独立累计 `extroByPool["19"].totalRecruitCnt`）：余量 `remain=50-total`；`remain<=0` → 493 error `RECRUIT_LIMIT`（不抽不扣）；`count>remain` → 截断为 `remain`（`limit_stopped=True`），后续扣费/发奖/计数按实际次数。
- **第 50 抽必赠特选英雄**：当本批后 `total>=50` 且 `specialGranted` 未置位时，把本批最后一抽替换为特选英雄卡（`_grant_hero_card_item`：未拥有优先→`ensure_hero` + 对应英雄卡道具 id（如孙尚香 1040、李广 1048）；全部已拥有→信物 19000+heroId）；置 `extroByPool["19"].specialGranted=True`，`extro`/日志记录 `specialHero`。候选顺序按 f39 列表，**已拥有者跳过**（自建选择：未拥有优先）。
- `_fresh_pool_state` 增 `specialGranted`；状态写入/迁移保留该字段；info 返回 `special_hero`/`limit_stopped`；`game_logic` 492 日志格式增 `limitStop=%s specialHero=%d`。
- 既有 5 抽/10 抽保底不变；本批 `orange_gained` 含强制特选英雄卡 → 该池 since 重置（50 抽时 before 0/next 25、gainedOrange 1）。

## 3. 单测（166→167 项 OK）
新增 `test_pool19_newbie_special_guarantee_round138`：
- 注入池 19 `totalRecruitCnt=48`、`specialGranted=False`；池 19 五连请求（800 金币）→ 只抽 **2** 次（493 pulls 2；`1040` 孙尚香卡在最后一抽；`newHeroes=[40]`）；`extroByPool["19"]={total50, specialGranted true, gainedOrange 1, sinceOrange 0}`；金币扣 `198*2=396`；552 池 19 `gained1/idx50/before0/next25`、池 600 不变；
- 再抽 → 493 error `RECRUIT_LIMIT`，不抽不扣、total 仍 50；存档保持；
- 另一场景：池 19 `total=49`、孙尚香(40)/项楚(7)已拥有 → 单抽第 50 抽强制 **李广(48)** 卡 `1048`、新英雄 48 激活；`specialGranted True`。

## 4. 实机（图 552–553；日志 `analysis/r138_pool19_live_log.txt` 9 行）
- 备份干净档 `analysis/_save_before_r138_pool19.json`；注入 `extroByPool["19"]={gainedOrange:0,totalRecruitCnt:48,sinceOrange:48,sincePurple:0,pityOrange:0,specialGranted:false}`、镜像 extro pool19、全局 total 90；11:09:20 重启重连（`Login_C2S`）。
- 进入招募页 → 选「新人特选」（图 r2075：剩余次数 50/50，官方规则文案）；点「招募5次」→ 金币确认弹窗「是否消耗 800宝石 购买物品？」（图 r2076）→ 11:10:17 **确定** → 客户端发 `492 body=16 38004001100220001804480008135000`（5 连）：
  - 日志：`RecruitHero pool=19 x2 free=False spentSilver=0 spentGold=396 … newHeroes=[40] orange=1 pity=0 skillPoint+20 pulls=[[(20057, 1)], [(1040, 1)]] continueReq=0 continueAct=2 continueStop=False limitStop=True specialHero=40 …`（请求 5 抽，距上限 2 抽 → **只抽 2 次**；第 50 抽强制 **孙尚香(1040)**）→ `493 (58 bytes)`。
  - 结果页（图 552/r2078）显示 **2 张**：谋略训练（2★技能）+ **孙尚香（新，5★英雄）**；技能点 1350→1370；金币 1000000019→999999623（−396）。
  - 存档：`extroByPool["19"]={gainedOrange:1,totalRecruitCnt:50,sinceOrange:0,sincePurple:0,pityOrange:0,specialGranted:true}`；英雄 15→16（含 40 孙尚香）；552 池 19：`gained1 / idx50 / before0 / next25`。
- **超上限拒绝**：11:11:11 再点「招募5次」→ 客户端发 `492`（seq=46）→ 日志 `RecruitHero rejected pool=19 x0: RECRUIT_LIMIT` → `493 (38 bytes) note=RECRUIT_LIMIT`（error_code=1）；存档不变（total 50、heroes 16、金币 999999623）。
- **重登保持**：11:11:46 重启重连后存档 `extroByPool["19"]` 同值、hero40 仍在；552 池 19 `gained1/idx50/before0/next25`。
- 恢复 `_save_before_r138_pool19.json` → 11:11:59 `Login_C2S` 重连；干净档（14 技能/15 英雄/extroByPool 仅 201/金币 1000000019）。

## 5. 边界与下一批
- 「50 抽内必赠特选英雄」在**第 50 抽**触发（“必赠”理解为不晚于 50 抽）；官方是否提前随机/保底触发未抓包；候选与未拥有优先为自建选择（f39 仅列 5 名）。
- 池 19 的「10 次必赠史诗或传奇」与官方「每5次招募必得传奇英雄」（池 600/15/16）当时仍未按官方语义重做（现为自建 5 抽必得英雄/10 抽 featured；池 19 10 连保底给 featured 英雄 12，非 5 特选）——**R139 已实现每5次传奇、R140 已实现逐池规则表与池 19 每 10 抽史诗/传奇，见 `analysis/r140_pool_rules_and_ten_pity_evidence.md`**。
- 客户端「剩余次数 50/50」为客户端配置/自身逻辑展示（服务端未驱动该文案；服务端以池 19 totalRecruitCnt 计数并拒抽）。
- 下一批：按官方 f39 实现「每5次招募必得传奇英雄」（600/15/16，必得 5★）与「10次必赠史诗或传奇」口径核对 → D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。
