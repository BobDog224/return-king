# Round 146（2026-12-29）：D10 心愿剩余——保底强制实机（539/373/330）+ 539 三槽 + 7003 货币行为 + 赛季心愿跨赛季规则（实现+实机）+ 330 技能心愿 intoLimit=2 重开（实机）+ 概率曲线负结果

## 0. 结论（一句话每条）

- **保底强制路径：实机 ✅**。三池（539 三槽、373 两槽、330 单槽）均实机在 `beforeGua` 达阈值后下一抽必得所选心愿：539 芈月 50/50 → `wishGuaranteed=[1] wishFinished=[1]`、`pulls=[[(19052,1)]]`（已拥有→信物）；373 曹操 25/25 → `pulls=[[(19018,1)]]`；330 沉默誓言 60/60 → `pulls=[[(20012,1)]]` 技能卡、波澜攻势 60/60 → `pulls=[[(20079,1)]]` 技能卡。
- **539 神策心愿三槽：实机 ✅**（官方 f39“分别从三个英雄列表中各选一个英雄”；左/右槽 wishPoolId=89 → 芈月 2000052 / 陆逊 2000154；中槽 wishPoolId=90 → 嬴政 2000079；三槽并行计分、一抽最多保底一位）。
- **7003 行为说明：实机核对 ✅**。`7003 帝国币`为**道具入包**（2206 / 背包 items[7003] 150→250），不自动入货币；顶栏中间槽 `coins[15]` 不变（1000013746）；在背包用「使用」178 消耗 86 个 → `items[7003] 250→164`、`coins[15] 1000013746→1000013832（+86）`、顶栏同步变化。→ 与 ItemConf/RewardConf 设计一致：奖励发的是 7003 道具，玩家使用后转帝国币。
- **赛季心愿跨赛季规则：实现 + 实机 ✅（官方对照 ⚠️）**。5 个赛季池（351/361/367/373/385）按官方 f39 第 5/9 条实现：进入新赛季清空积分/许愿状态/档位领取/该池累计招募；`wishSeason.everObtained` 跨赛季保留 → 每英雄所有赛季仅 1 次（`WISH_SEASON_HERO_USED`）、每赛季最多 2 英雄（`WISH_SEASON_LIMIT`，另有 2 槽×intoLimit=1 天然约束）。实机：373 完成曹操 → 切 `wish_season.json` 10087→10088 重启重登 → 373 重置 0/25、0/50、0/40、两槽空；再选曹操被拒 `WISH_SEASON_HERO_USED`（客户端 `protoId: 2199 errorCode: 1`）；改选屋大维 2000034 成功；非赛季池 539 状态（3 槽完成/activeRewarded [20]/total 22/7003=164/coins15=1000013832）保留。
- **330 技能心愿 intoLimit=2：实机 ✅**。面板「心愿实现次数 0/2」；选沉默誓言 2020012 → 59/60 → 普通抽 60/60「下抽必得」→ 保底 `pulls=[[(20012,1)]]`（intoCount=1、`isFinishWish=true`、道具 20012×1）→ 2199 选波澜攻势 2020079：`action='reopen'`、`beforeGua=0`、`intoCount=1` 保留 → 再次保底 `pulls=[[(20079,1)]]`（intoCount=2、2/2、招募 4/120）。第 3 次许愿：客户端在 2/2 后不提供许愿入口（面板「心愿已实现」2/2、无「下抽必得」；注入 `rewardId=0/intoCount=2` 显示「心愿已实现」且无许愿按钮），服务端 `WISH_CONVERT_MAX` 仍仅单测。期间在 `rewardId=2020079/intoCount=2` 点已实现心愿卡时客户端自身报 `Menu_ChooseWishHero.lua:1151 attempt to index a nil value (field 'selectWishPoolCfg')`、弹出空白选愿页（可选英雄 0/3）、未发 2199（见 §3.5，客户端边界）。
- **官方“概率逐步提升”曲线：仍无法还原（负结果，⚠️ 自建）**；`guaCntFluctuation/rareId/needRedDot` 复核后继续不参与逻辑；`resWishVersion(39)` 未发（已加载 Lua 不读）。
- **单测 176 → 177 项 OK**：新增 `Round146WishSeasonTests.test_season_wish_cross_season_rules_round146`。

## 1. 服务端实现（R146 代码改动）

| 文件 | 改动 |
|---|---|
| `server/wish_recruit.py` | 新增 `SEASON_WISH_POOLS=(351,361,367,373,385)`、`SEASON_HEROES_MAX=2`、`current_season_id()`（env `CFDG_WISH_SEASON_ID` > `server/wish_season.json` > `"10087"`）、`ensure_wish_season(rec)`、`mark_wish_finished(rec,pool_id,reward_id)`；`get_wish_state` 开头调用 ensure；`choose_wish` 赛季池校验（候选/槽位校验后）：`rid ∈ everObtained → WISH_SEASON_HERO_USED`；`len(obtained) >= 2 → WISH_SEASON_LIMIT`；既有 `intoCount >= intoLimit → WISH_CONVERT_MAX` 保持（仅 `isFinishWish=true` 时）。 |
| `server/hero_recruit.py` | `_wish_draw_batch` 保底/提前完成命中后调用 `wish_recruit.mark_wish_finished(rec, pool_id, finishWishReward)` 记录 `wishSeason.obtained/everObtained`（只对 5 个赛季池生效）。 |
| `server/player_data.py` | 552 生成 `_hero_recruit_attr` 中在派生 `extroInfo/recruitLimit` 之前先 `wish_recruit.ensure_wish_season(r)`，保证登录首包 552 即体现新赛季重置。 |
| `server/wish_season.json`（新） | `{"_note": "...", "season_id": "10087"}`；沙箱无官方赛季滚动协议，修改该文件（或 env）并重启即模拟进入下赛季；默认 10087 与 552 `seasonData.seasonId=10087` 一致。 |
| `server/tests/test_protocol.py` | 新增 `Round146WishSeasonTests`（见 §6）。 |

**跨赛季语义（`hero_recruit.wishSeason = {season, obtained[], everObtained[]}`）**：
- 进入新赛季（`season` 不等于当前 `current_season_id()`）：5 个赛季池的 `wishState` 移除（选择/积分/完成/次数/activeRewarded 全清）；`extroByPool/poolDaily/poolTotal` 中 5 池条目清空；若 `extro` 指向赛季池则清；`obtained=[]`；**`everObtained` 保留**；`wishPoolRewardIdSet` 重新计算。非赛季 21 池不动。
- 每赛季 2 英雄：赛季池均为 2 槽 × intoLimit=1，抽满 2 个后 `obtained` 长度=2；另在 2199 显式 `WISH_SEASON_LIMIT` 兜底（单测覆盖）。
- 每英雄 1 次：`everObtained` 跨赛季保留；再选 → `WISH_SEASON_HERO_USED`。
- 官方对照 ⚠️：f39 文本为依据；官方赛季切换协议/抓包未取得，赛季标识与滚动机制为自建（配置/环境变量切换）。

## 2. 539 神策心愿三槽 + 保底强制 + 7003（实机，12:50–12:56）

**面板/选愿（图 598–599）**
- 左侧「神策心愿」= pool 539：3 槽 **0/50、0/200、0/100**；档位 20/40/80；招募 0/80；今日上限 250（图 598/r2182）。
- 选愿页三列候选：左/右槽为 wishPoolId=89 候选（芈月/陆逊/吕布/孙策/张辽/张角/奢香夫人…），中槽为 wishPoolId=90 候选（嬴政/刘邦/观星诸葛亮/霍去病/李世民/刘彻/刘备）。
- 2199（12:50:05）：`body=27 089b041206080110b4897a1206080210cf897a12060803109a8a7a` → 日志 `ChooseRecruitWish pool=539 changed=[{'slotId': 1, 'rewardId': 2000052, 'action': 'select'}, {'slotId': 2, 'rewardId': 2000079, 'action': 'select'}, {'slotId': 3, 'rewardId': 2000154, 'action': 'select'}]` → 2200 21B；2200 后选愿页关闭、三槽显示 芈月/嬴政/陆逊（图 599/r2187）。

**保底强制（注入 `wishState["539"]["slots"]["1"]["beforeGua"]=49` 后重启重登；注入态）**
- 重登后 49/50（图 600/r2189）。
- 第 1 单抽（12:51:02；普通招募 198 宝石，`PopupBox_CommonDiamondConfirm_UGUI` 确定）：`492 body=17 380040011001200018044800089b045000`；`RecruitHero pool=539 x1 spentGold=198 newHeroes=[162] pulls=[[(1162, 1)]] wishGuaranteed=[] wishFinished=[]`；slot1 `beforeGua 49→50/50`、slot2=1、slot3=1；面板 50/50 显示「**下抽必得**」、招募 1/80（图 601/r2192）。
- 第 2 单抽（12:51:39）：`492` 同体；`pulls=[[(19052, 1)]]`（芈月已拥有 → 19052 信物；`newHeroes=[] orange=0 pity=1`）；**`wishGuaranteed=[1] wishFinished=[1]`**；slot1 `beforeGua=50 intoCount=1 isFinishWish=true finishWishReward=2000052`、slot2 beforeGua=2、slot3 beforeGua=2；弹窗右上「芈月 已实现」+ 嬴政「心愿 1/200」（图 602/r2193）；关弹窗后 芈月 1/1、嬴政 2/200、陆逊 2/100、招募 2/80（图 603/r2194）。
- 后续 4 个五连（共 22 抽）：12:52:17 x5 `new=[59,183,94,67]`；12:53:01 x5 `new=[99,83,79] wishFinished=[2]`（嬴政提前完成）；12:53:32 x5 `new=[126,81,89,155]`；12:54:44 x5 `new=[154,70] wishFinished=[3]`（陆逊提前完成）。最终：539 `totalRecruitCnt=22`、`poolDaily=22`；slot1 `beforeGua=50`、slot2 `11`、slot3 `18`；三项均 1/1；面板三心愿全部已实现、招募 22/80、20 档可领（图 604/r2198）。

**档位奖励 + 7003（图 605–607）**
- 2205（12:55:21）：`body=5 089b041014`（pool=539、key=20）→ 日志 `GetWishRecruitActiveReward pool=539 key=20 matched=recruitCnt rewardId=2300326 recruitCnt=20 total=22 granted=[{'id': 7003, 'n': 100}] activeRewarded=[20] wishPoolRewardIdSet=[2000052, 2000079, 2000154]` → 2206 30B `0013089e11106528becd9c81ac34308fce9c81ac340a070a0508db361064` → 弹窗「恭喜获得 帝国币×100」（图 605/r2199）。
- 存档：`items['7003'] 150→250`；`coins['15']` 仍 **1000013746**（顶栏不变）；`coins['1']`（宝石）999995911；`activeRewarded=[20]`。背包选「1帝国币」(7003)：数量 250、顶栏中间槽仍 1000013746（图 606/r2200）。
- 背包「使用」178 消耗 86 个：`178 body=5 105608db36` → `UseItem id=7003 number=86 -> ok (coin)`；`items[7003] 250→164`；`coins[15] 1000013746→1000013832（+86）`；顶栏变 1000013832；`coins['1']` 仍 999995911（图 607/r2202）。
- 结论：7003 是**道具**（入包），需玩家使用（178）才入 `coins[15]`；客户端顶栏货币（coins[15]）=使用后增加，不是领取时自动入账；与 ItemConf/RewardConf 的“奖励发 7003 道具、使用转货币”一致。官方对照：官方抓包未覆盖 7003 领取→使用链路（⚠️ 机制按官方配置推断）。

## 3. 330 技能心愿（intoLimit=2 重开 + 两轮保底）（实机，13:04–13:09）

**面板/选愿**
- 左侧列表「技能心愿」= pool 330（图 616/r2223）：单槽「心愿值 0/60」、卡片为「+」、**心愿实现次数 0/2**；档位 40/80/120；招募 0/120；普通 198 / 高级 928；今日上限 250。
- 点卡片中心（960,645）打开选愿页（图 617/r2226）：「可选技能 心愿实现前可随时更换，更换后心愿值不清零」；候选 9 技能：波澜攻势(2020079)、沉默誓言(2020012)、伏虎定邦(2020201)、孤注一掷(2020022)、狂怒血脉(2020023)、敏锐洞察(2020046)、侵蚀之焰(2020073)…（与 `wish_data.json[330]` 9 候选一致）。
- 选「沉默誓言」（图 618/r2228）：2199（13:05:13）`body=11 08ca021206080110aca57b` → `ChooseRecruitWish pool=330 changed=[{'slotId': 1, 'rewardId': 2020012, 'action': 'select'}] slots=[{slotId:1,rewardId:2020012,beforeGua:0,guaranteed:60,intoCount:0,isFinishWish:False,...}]` → 2200 21B。

**第 1 轮保底（注入 `wishState["330"]["slots"]["1"]["beforeGua"]=59`，重启重登）**
- 重登显示 沉默誓言 59/60（图 619/r2229）。
- 第 1 单抽（13:06:00）：`492 body=17 38004001100120001804480008ca025000`；`RecruitHero pool=330 x1 spentGold=198 newHeroes=[] orange=0 pity=1 pulls=[[(20022, 1)]]`（孤注一掷 技能卡，普通命中）；`wishGuaranteed=[] wishFinished=[]`；slot `beforeGua 59→60/60`；面板 60/60「**下抽必得**」、招募 1/120（图 620/r2230）。
- 第 2 单抽（13:06:34）：`pulls=[[(20012, 1)]]`（**沉默誓言** 技能卡）；**`wishGuaranteed=[1] wishFinished=[1]`**；slot `beforeGua=60 intoCount=1 isFinishWish=true finishWishReward=2020012`；`items['20012']=1`、`items['20022']=1`；结果页「新 沉默誓言 / 心愿技能 / 60/60」+ 右上「心愿 60/60」（图 621/r2231a）；关后 面板「心愿已实现次数 1/2」、招募 2/120（图 622/r2231）。

**重开（intoLimit=2）**
- 再点卡片 → 选「波澜攻势」→ 2199（13:07:15）`body=11 08ca021206080110efa57b` → `ChooseRecruitWish pool=330 changed=[{'slotId': 1, 'rewardId': 2020079, 'action': 'reopen'}]`；存档 `rewardId=2020079, beforeGua=0, intoCount=1（保留）, isFinishWish=false, finishWishReward=0`；面板 波澜攻势 0/60、已实现 1/2、招募 2/120（图 623/r2232）。

**第 2 轮保底（再次注入 beforeGua=59，重启重登 13:07:39）**
- 第 3 单抽（13:07:57）：`pulls=[[(20012, 1)]]`（普通再次命中沉默誓言；`items['20012']` → 2）；`wishGuaranteed=[] wishFinished=[]`；slot `beforeGua=60`、`intoCount=1` 不变。
- 第 4 单抽（13:08:25）：`pulls=[[(20079, 1)]]`（**波澜攻势**）；**`wishGuaranteed=[1] wishFinished=[1]`**；slot `intoCount=2, isFinishWish=true, finishWishReward=2020079`；`items['20079']=1`；结果页 波澜攻势「心愿技能 / 已实现」（图 624/r2234a）；面板 波澜攻势 2/2、招募 4/120、无「下抽必得」（图 625/r2234）。

**2/2 之后的第 3 次许愿尝试（如实）**
- 在 2/2 状态（rewardId=2020079）点已实现卡片：客户端打开 `Menu_ChooseWishHero` 但 LUA 报错 `Menu_ChooseWishHero.lua.bytes:1151: attempt to index a nil value (field 'selectWishPoolCfg')`，页面显示「可选英雄 心愿实现次数 0/3」空列表（图 626/r2235a），点确定未发 2199（服务端无请求）；关 X 后回到 2/2 面板。
- 注入 `rewardId=0, beforeGua=60, intoCount=2, isFinishWish=true` 后重启重登：面板显示「**心愿已实现**」（无进度值、无「许下心愿」按钮、无「下抽必得」），招募 4/120 仍可用（图 627/r2236）→ 客户端在 `intoLimit` 用尽后本身不再提供许愿入口。
- 因此服务端 `WISH_CONVERT_MAX`（`isFinishWish && intoCount>=intoLimit` 时 2199 拒绝，`choose_wish`）**本轮仍仅单测**；客户端不会在该状态发出 2199。已在图 604/610/620 等实机中验证面板在达标后隐藏「下抽必得」且不再增加心愿积分（539 完成后继续抽，已完成槽 beforeGua 保持 50）。
- 客户端 Lua 报错属客户端自身对 330 第二次数用尽后的卡片点击分支未处理（`selectWishPoolCfg` 为空）；本服无法修改客户端脚本，记录为边界，不改服务端状态机。

## 4. 赛季心愿 373 跨赛季（实机，12:57–13:01）

**当前赛季（10087）**
- 左侧「赛季心愿」= **pool 373**（非 367）：2 槽 0/25、0/50；档位 10/20/40；招募 0/40；上限 250（图 608/r2204）。
- 选愿：slot1 曹操 2000018、slot2 吕布 2000037（图 609/r2205）；2199（12:57:22）`body=19 08f502120608011092897a1206080210a5897a` → `ChooseRecruitWish pool=373 changed=[{'slotId': 1, 'rewardId': 2000018, 'action': 'select'}, {'slotId': 2, 'rewardId': 2000037, 'action': 'select'}]` → 2200 22B。
- 注入 `wishState["373"]["slots"]["1"]["beforeGua"]=24` 重启重登 → 第 1 单抽（12:58:07）：`newHeroes=[114]`（甄姬）、`pulls=[[(1114,1)]]`、`wishGuaranteed=[]`；slot1 25/25；面板 25/25「下抽必得」、招募 1/40（图 610/r2209）。
- 第 2 单抽（12:58:39）：`pulls=[[(19018,1)]]`（曹操已拥有→信物）；**`wishGuaranteed=[1] wishFinished=[1]`**；slot1 `beforeGua=25 intoCount=1 isFinishWish=true finishWishReward=2000018`、slot2 beforeGua=2；`total373=2`；结果页右上 曹操「已实现」+ 吕布「心愿 1/50」（图 611/r2210a）；关后 552 面板为 曹操已实现 + 吕布 2/50（存档 slot2 beforeGua=2）。
- 存档：`wishSeason={'season': '10087', 'obtained': [2000018], 'everObtained': [2000018]}`；`wishPoolRewardIdSet=[2000018, 2000052, 2000079, 2000154]`。

**切赛季（`server/wish_season.json` season_id 10087→10088，重启重登 12:59:22；552 16297B）**
- 面板 373 重置为 **0/25、0/50、两槽为空、招募 0/40**（图 612/r2211）；`wishState["373"]` 被清后仅剩新选择；`extroByPool/poolDaily/poolTotal` 中 373 条目清除（见 10088 快照）。
- 再选曹操 2000018（12:59:49；`2199 body=11 08f502120608011092897a`）→ 服务端 `ChooseRecruitWish rejected pool=373 req=None: WISH_SEASON_HERO_USED`；2200 46B `002c089811101b18012215574953485f534541534f4e5f4845524f5f5553454428b7ffac81ac34308d80ad81ac34` → 客户端弹窗 `protoId: 2199 errorCode: 1`（图 613/r2212）。
- 改选屋大维 2000034（13:00:09；`2199 body=11 08f5021206080110a2897a`）→ accepted；`wishSeason={'season': '10088', 'obtained': [], 'everObtained': [2000018]}`；373 slots `{1: (2000034, beforeGua=0, isFinishWish=False), 2: (0, 0, False)}`（图 614/r2213）。
- 非赛季池保留（`_save_after_r146_season_10088.json`，切赛季后快照）：`wishState` 仅 `['539','373']`；539 `activeRewarded=[20]`、三槽 `1:(2000052,50,True) 2:(2000079,11,True) 3:(2000154,18,True)`、`extroByPool['539'].totalRecruitCnt=22`、`poolDaily['539']=22`、`items['7003']=164`、`coins['15']=1000013832`；`extroByPool` 无 373、`poolDaily/poolTotal` 无 373 残留。
- 恢复：`wish_season.json` 回 10087、恢复 `_save_before_r146_wish.json`、重启重登；关闭残留选愿页（X →「是否保存当前选择的心愿?」→「不保存」），面板 373 回到 0/25、0/50、0/40（图 615/r2216）。

## 5. 概率曲线/未用字段复核（负结果，保持 ⚠️）

- story-1004 `HeroRecruitGeneralPool` 26 个心愿池行：`guaCntFluctuation` 字段全缺省/0（26 池无波动值）。
- story-65535 `WishRecruitControlConfig` 81 行：`guaCntFluctuation` 非 0 仅 14 行（IDs 10004/10006/10008/10010/10011/10012/10013/10014/10015/10016…），**不含** 319..549 我方 26 池。
- story-65535 `WishSelectPoolConfig` 72 行：`rareId` 分布 `{3: 38, 2: 1474, 1: 318}`，`needRedDot` 全=1；我方 26 池只引用 wishPoolId `{10, 11, 86, 89, 90, 91, 92}`。
- `mem23/arena.bin` 字符串扫描：`guaCntFluctuation` 1 处、`rareId` 1 处、`needRedDot` 0 处 —— 均为元数据/描述，未发现已加载 Lua 读取。
- 结论：官方“招募到许愿道具的概率逐步提升”曲线**仍无法还原**；候选仍等概率（自建 ⚠️）；`rareId/needRedDot/guaCntFluctuation` 继续不参与逻辑。已达成的“积分越高概率越大”只通过官方阈值（25/50、60、100、200 等）前按等概率、到阈值下一抽强制的分段模型近似（官方对照 ⚠️）。

**resWishVersion(39)**：仍未发送（R144 报告 U6：已加载 Lua 不读），官方对照 ⚠️。

## 6. 单测（176 → 177 OK）

`Round146WishSeasonTests.test_season_wish_cross_season_rules_round146`（`server/tests/test_protocol.py`）：
- 默认 `current_season_id()=="10087"`；367 两槽选 2000018/2000053 → 打桩 `wishFinished` 触发保底 → `obtained/everObtained` 记录；再选 2000018 → `WISH_SEASON_HERO_USED`；选 2000040 → `WISH_SEASON_LIMIT`；非赛季 376 不受影响（beforeGua 照常累计）。
- 切 env `CFDG_WISH_SEASON_ID=10088` → `build_user_attr` 后 367 `wishState`/`extroByPool`/`poolDaily`/`poolTotal` 清空、552 槽回到 `rewardId=0/guaranteed 25,50/beforeGua 0/intoCount 0/isFinish 0/activeRewarded []`、`wishPoolRewardIdSet` 重算；376 保留；新赛季 2000018 拒 `WISH_SEASON_HERO_USED`；2000040 与 2000083 完成 → `obtained=[2000040,2000083]`、`everObtained=[2000018,2000040,2000053,2000083]`；再选 2000013 → `WISH_SEASON_LIMIT`；重登保持；非赛季 376 `beforeGua=5` 保留。
- 全量：`python -m unittest discover -s server\tests` → **Ran 177 tests … OK**；`run-tests.cmd` → `All tests passed.`。

## 7. 边界（如实）

1. **官方对照 ⚠️**：赛季切换协议/滚动未取得 → `wish_season.json`/env 模拟；`intoCount/isFinishWish/addTimeSec/finishWishReward` 语义自建（R144 起）；概率提升曲线自建；`resWishVersion` 未发；`rareId/needRedDot/guaCntFluctuation` 未用。
2. **仅单测**：`WISH_CONVERT_MAX`（330 第 3 次许愿拒绝；客户端 2/2 后无入口/未发 2199）；`WISH_SEASON_LIMIT`（每赛季 2 英雄兜底；实机验证了 2 槽完成 + 重置 + everObtained 拒绝 + 新赛季再选，但未在新赛季再抽满 2 个真实心愿）；`WISH_SLOT_DUPLICATE/INVALID/REWARD_INVALID/SLOTS_EMPTY` 等旧校验；2500285 的 228 档；高级招募（928）在心愿池的抽卡（本轮单抽均为普通 198）。
3. **实机覆盖**：心愿实机本次覆盖 376（R144）、539、373、330；其余 22 池未逐一实机。539 三槽均经普通单抽/五连；373 两槽仅 slot1 完成；330 两轮完成 4 抽；`beforeGua` 达阈值为**注入态**（59/49/24），已恢复干净档。
4. 330 实机中 `rewardId=2020079/intoCount=2` 时点卡片触发客户端 Lua 错误（`selectWishPoolCfg` nil），为客户端边界；服务端 552 数据正常、`WISH_CONVERT_MAX` 单测通过。
5. 金币余额在重启时会被沙盒 `NEAR_INFINITE_COIN=999999999` 自动补足（旧规则），故重启后顶栏金币回 999999999；与心愿逻辑无关，最终干净档 1000000019 恢复。

## 8. 证据清单

- 截图（`docs/screenshots/`）：**598–615**（539 三槽/保底/7003/373 跨赛季，18 张）；**616–628**（330 技能心愿 13 张 + 干净恢复）；R144 的 560–583 见 R144 文档。
- 日志：`analysis/r146_wish_remaining_live_log.txt`（78 行：12:48–13:02 + 13:04–13:11；含 2199/2200、492、RecruitHero 全字段、2205/2206、178 UseItem、Login）。
- 存档：`analysis/_save_before_r146_wish.json`（干净档：15 英雄/22 道具/7003=150/coins1=1000000019/coins15=1000013746/无 wishState、wishSeason=None）；`_save_after_r146_wish_live.json`（539+373 完成、7003=164、coins15=1000013832、wishSeason 10087）；`_save_after_r146_season_10088.json`（切赛季后：373 重置+屋大维、539 保留）。
- 代码：`server/wish_recruit.py`、`server/wish_season.json`、`server/hero_recruit.py`、`server/player_data.py`、`server/tests/test_protocol.py`。
- 文档：清单 D10/§CS Round 146、README §117、update-record §142。

## 9. 下一批

D15/D16 天赋/装备（先勘查 HeroTalentConfData/HeroTalentTraitConfData 可读性与入口，AOEPBIN 部分保持 ⚠️）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如版本确无入口则保持单测+⚠️）→ D17 剩余；心愿后续：其余 22 池抽查、高级招募路径、官方概率提升曲线（若后续能定位）、330 客户端 2/2 卡片点击边界。
