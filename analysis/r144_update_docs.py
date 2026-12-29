# -*- coding: utf-8 -*-
"""Round 144 文档更新：清单/README/update-record 的 D10 心愿接入、R142 历史标记、§CS/§115/§140 追加。"""
from __future__ import annotations

import io

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 144（2026-12-29）**：**D10 心愿招募接入（26 个官方心愿池 319–549 + "
    "WishRecruitControlConfig/WishSelectPoolConfig + 2199 选心愿 + 2205 领档位奖励 + 552 wishControl/wishPoolRewardIdSet(43) + "
    "1288 26 池 + 493 field14 wishSlotInfo；实机 376 起航特选：选荆轲+张良 → 160 抽提前完成两心愿 → 领 50/100/160 档"
    "（帝国币 7003×100/×100/×200，背包 150→550）→ 重登保持；单测 171→175 项 OK）**——26 池进入服务端池体系"
    "（POOL_GROUP 25→51、DISPLAY_POOL_IDS 20→46 条 field1）；`server/wish_recruit.json`（160,430B，由官方 story-1004 表生成）"
    "+ `server/wish_recruit.py`；2205 `rewardIndex` 实为 recruitCnt 阈值（抓包 50/100/160）；`activeRewarded` 存已领阈值"
    "（[50,100,160]）；`wishPoolRewardIdSet`=finishWishReward 汇总（[2000088,2000059]，官方 552 样本语义）。"
    "**自建/未实现（官方对照 ⚠️）**：概率提升曲线（候选等概率）、`intoCount`/`isFinishWish`/`addTimeSec`/`finishWishReward` 语义、"
    "赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次、`resWishVersion` 未发、`rareId/needRedDot/guaCntFluctuation` 未用、"
    "`wishPoolRewardIdSet` 客户端不读；保底强制/330 重开/539 三槽/2500285 仅单测或配置；实机仅 376 池。R143 的 D18/D18b 状态列与 "
    "D9 奖励对齐（23002×1/23001×2）保持。**D9 官方阈值仍 ⚠️（AOEPBIN）；下一批 D13 悬项 → D15/D16 → 奖池推荐/复刻日历。**"
)

D10_OLD = (
    "复刻日历可开；**心愿：官方 WishRecruitControlConfig（26 行）+ 26 个心愿池（319–549）存在于 story-1004，本服尚未接入 → ❌/未实现**（R142 复核纠错）；"
)
D10_NEW = (
    "复刻日历可开；**心愿（R144 实机 ✅ / 官方对照 ⚠️）：26 个官方心愿池（319–549）+ WishRecruitControlConfig + WishSelectPoolConfig 已接入；"
    "2199 选心愿 / 2205 领档位奖励（rewardIndex=recruitCnt 阈值）/ 552 wishControl+wishPoolRewardIdSet / 1288 26 池 / 493 wishSlotInfo；"
    "376 起航特选实机：选荆轲+张良、160 抽提前完成两心愿、领 50/100/160 档（7003×100/×100/×200，150→550）、重登保持；"
    "概率提升曲线/赛季跨赛季清空/intoCount 等自建（见 §CS Round 144）**；"
)

D10_DETAIL_APPEND = (
    " **R144 心愿接入（实机，图 568–583；`analysis/r144_wish_integration_evidence.md`）**："
    "① 26 个官方心愿池 319..549（story-1004 HeroRecruitGeneralPool；非自建行）加入 POOL_GROUP(25→51)/POOL_NAMES/POOL_COST_CFG/"
    "DISPLAY_POOL_IDS(20→46 条 field1)；WishRecruitControlConfig 26 行 + WishSelectPoolConfig 27 行（26 个被引用/80 候选）+ "
    "RewardConfData_15/17 奖励包由 `analysis/r144_build_wish_config.py` 生成 `server/wish_recruit.json`（160,430B）。"
    "② `server/wish_recruit.py`：2199 ChooseRecruitWish（池/槽/候选校验；未完成可切换并保留积分；完成/达 intoLimit 拒绝；330 intoLimit=2 可重开）、"
    "2205 GetWishRecruitActiveReward（**rewardIndex=档位 recruitCnt 阈值**，兼容 1-based；未达/重复/非法拒绝；官方奖励包入包；activeRewarded 追加）；"
    "552 extroInfo.wishControl(12)（wishId=1、slots 按 slotId 全量升序、guaranteed=官方 guaranteedCount、beforeGua=积分、intoCount、isFinishWish、"
    "finishWishReward、activeRewarded=已领阈值集合）+ wishPoolRewardIdSet(43)=finishWishReward 汇总；1288 26 池；493 field14 wishSlotInfo"
    "（本批命中/完成位；PopupBox 显示「心愿英雄/已实现」）。③ 抽卡：官方候选并集（等概率自建）；每抽+1 积分/五连 5 分；达 guaranteed 后下一抽必得；"
    "提前抽到同样完成；完成后停分；心愿池跳过通用 5 抽/10 连保底。④ 实机（`r144_wish_live_log.txt` 127 行；图 568–583）：26 池页签（退出重进刷新后）→ "
    "376 起航特选 2 槽（0/90、0/180；档位 50/100/160；今日上限 250）→ 选愿页官方 6 候选（荆轲/SP关羽/吕布/黄忠/张飞/张良）→ "
    "`2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a` → 选荆轲+张良 → 抽 160 次（第 1 个五连 pull1 荆轲提前完成 `wishFinished=[1]`、"
    "第 2 个五连 pull4 张良提前完成 `wishFinished=[2]`；新英雄 88/37/81/70/53/59，技能点 1350→2950）→ 弹窗「心愿英雄/已实现/张良心愿 5/180」→ "
    "`2205 08f8021032`(50)→2300311 7003×100、`08f8021064`(100)→2300312 7003×100、`08f80210a001`(160)→2300313 7003×200；"
    "`items[7003]` 150→550；档位 50/100/160 依次绿勾 → 重登（552 12,916B）160/160/三档绿勾/两心愿 1/1 保持 → 恢复干净档（552 11,078B；"
    "15 英雄/sp 1350/7003=150/无 99103/无 wishState；面板 0/90、0/180、0/160）。⑤ 单测 171→175：`WishRecruitRound144Tests` 4 项"
    "（配置/2199/抽卡+保底+提前完成+493 field14/2205+重登+7003 包）。⑥ 边界（官方对照 ⚠️）：概率提升曲线未找到（候选等概率自建）；"
    "intoCount/isFinishWish/addTimeSec/finishWishReward 语义/时机自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；"
    "保底强制路径、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376（其余 25 池配置+单测）；resWishVersion 未发、"
    "rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读（按官方 552 样本语义）；7003 是道具入包（未自动转货币）；"
    "客户端 Popup 仅处理槽 1/2。"
)

CS144 = """

## CS. Round 144（2026-12-29）D10 心愿招募接入：26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡（实机，175 项测试）

- **目标**：把 D10 心愿真正接入——① 26 个官方心愿池（319–549，story-1004 行，非自建 700 式替代）加入服务端池体系；② 解析 WishRecruitControlConfig/WishSelectPoolConfig 并接入 2199 选心愿、2205 领档位奖励、552/1288（wishControl/extroInfo/wishPoolRewardIdSet）；③ 实机看到/打开心愿池页签、选心愿、抽卡、领档位奖励并重登保持；④ 单测覆盖配置/选择/领取/重复/不足；字段语义不确定处标自建并保持官方对照 ⚠️。
- **官方配置（`analysis/r144_build_wish_config.py` → `server/wish_recruit.json` 160,430B）**：26 个心愿池行（`analysis/apk_story/s1004_HeroRecruitGeneralPool_replace.pbin`：319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549；f2=4、f8 价格、f12 名称、f15 sort、f18=10、f19=ui_n_menuhero、f20=wishstone（376 lottery02_qhtx1）、f28=4、f36 今日上限 200/250、f39 规则文本、f44=wishConfigIdx、f45-48=wishBgId*）；`s1004_WishRecruitControlConfig_replace.pbin` 26 行（wishId=1；slotInfo{slotId,guaranteedCount,wishPoolId,intoLimit}；activeRewardInfo{recruitCnt,rewardId}）；`analysis/story1004/WishSelectPoolConfig_replace.pbin` 27 行（26 个被引用，80 个去重候选：71 英雄 2000xxx + 9 技能 2020xxx；typeId 1=英雄/2=技能；候选元数据取 HeroRecruitGeneralConfig_replace 1004：2000058→1058 廉颇 hero58、2020072→20072 弱点进攻）；`RewardConfData_15/17` 奖励包：2300222/223/224→30092 限时卡池招募券×1/×3/×5；2300311/312→7003 帝国币×100、2300313→×200、2300326/327/328→×100；2500285→42123 30 天祥云祈愿头像框×1。26 池 f16/f50 成对缺省、f45-48 非空（CfgCheck 通过）；hotfix `HeroRecruitGeneralPool_replace.pbin`（119 行）已含 26 行的 f44-48/价格/名称等。
- **服务端**：`server/wish_recruit.py`（加载 JSON；wishState 持久化 `hero_recruit.wishState[poolId]`；`build_wish_control`：wishId=1、slots 按 slotId 升序全量、guaranteed=guaranteedCount、beforeGua、intoCount、isFinishWish、finishWishReward、activeRewarded packed；`choose_wish`（2199）；`claim_active_reward`（2205）；`wish_reward_id_set`=finishWishReward 汇总）；`hero_recruit.py`：WISH_POOL_IDS 并入 POOL_GROUP(25→51)/POOL_NAMES/POOL_COST_CFG/POOL_SKILL_POINTS/DISPLAY_POOL_IDS(20→46 条 field1)、`_draw_wish_one`（官方候选并集等概率）、`_wish_draw_batch`（逐抽积分/保底/提前完成/完成停分/多槽；跳过通用 5 抽/10 连保底）、493 field14 `wishSlotInfo`、`pool_preview_reward_ids` 心愿池=候选并集、返回 `wish`（日志 `wishGuaranteed/wishFinished/wishSlots`）；`player_data.py`：extroInfo field12 wishControl（51 池，未选也发 slots 全奖励 0）、heroRecruit field43 wishPoolRewardIdSet（packed；官方 552 样本语义）；`game_logic.py`：2199→2200+552、2205→552+2206{1:ItemArray}（错误 error_code=1）；492 日志追加 wish 字段。
- **字段语义（官方证据）**：`WhetherToDisplayWishPool` 仅判池行 f44；`GetWishCfgByPoolId` 用 extro.wishControl.wishId(1) 匹配 wishPool[].wishId；`GetWishConvertNum`/`GetWishGuaValue` 以 slotId 作数组下标（→ slots 稠密升序）；`guaranteed`=官方 guaranteedCount（48/48 槽与 f39 一致）；`beforeGua`=心愿积分（f39：每抽+1、高级招募 5 点；达阈值后下一抽必得；提前抽到同样完成；完成后不再加分）；`GetWishRewardState(poolId,index)` = `activeRewarded[activeRewardInfo[index].recruitCnt]==true`（activeRewarded 存已领阈值；官方 552 样本 [10,20]/[10,20,40]/[5,10,20]）；`2205 rewardIndex` 实为 recruitCnt 阈值（Menu L3623→L2711→L2711 调用；抓包 50/100/160 证实），1-based 序号仅作兼容；领奖条件 `extro.recruitIndex >= recruitCnt`（=该池累计招募，非顶层 totalRecruitCnt）；493 field14 用于 Popup 显示「心愿英雄/已实现/必得」（493 先于 552 到达，读上一份 extro + 本字段）；`wishPoolRewardIdSet` 官方样本=[2000038,2000040,2000163]=finishWishReward 汇总（已加载 Lua 不读）。
- **单测（171→175 OK）**：旧断言更新（1288 field1 20→46、552 extro/recruitLimit 25→51、POOL_GROUP/COST 25→51）；`WishRecruitRound144Tests`：`test_wish_pool_config_round144`（26 池/价格/配置/48 槽/80 候选/奖励包/1337 预览/1288 46 条/552 51 池/wishControl 默认槽）；`test_choose_recruit_wish_2199`（选/切换保留积分/清空/多槽 376/重登/非法 6 类/intoLimit=1 拒绝/330 intoLimit=2 重开）；`test_wish_draw_progress_and_guarantee_round144`（五连=5 分；**保底** beforeGua=158 → 5 连第 3 抽强制目标 + 493 field14；完成后停分；**提前完成**；未选不积分）；`test_wish_active_reward_2205`（首抽提前完成→wishPoolRewardIdSet=[2000083]；未达/非法/非心愿池拒绝；25/50/80 领 30092×1/×3/×5；重复拒绝；1-based 兼容；552 activeRewarded=[25,50,80]/field43 重登；539 20 档 7003×100、未选心愿→field43 空）。
- **实机（图 568–583；`analysis/r144_wish_live_log.txt` 127 行；logcat 摘录 `r144_wish_live_logcat.txt`）**：① 登录 12:17:42（1379 73,583B）；首次进招募页仍旧 6 池，退出重进（12:18:30 1287→1288 679B，46 条 field1）后出现 26 心愿池：起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…（图 568）→ 点 376（图 569）→ 心愿面板两槽 0/90、0/180、档位 50/100/160、上限 250（图 570）→「许下心愿」→ `Menu_ChooseWishHero`（官方 6 候选：荆轲/SP关羽/吕布/黄忠/张飞/张良；文案“更换后心愿值不清零”，图 571）→ 选荆轲+张良（图 572）→ 确定 `2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a` → 日志 `ChooseRecruitWish pool=376 changed=[{slot1,2000088,select},{slot2,2000059,select}]` → 2200（21B）+552；面板显示两英雄/概率提升/0/90、0/180（图 573）。② 注入 99103=200（注入态）重启重登保持选择（552 12,916B）。③ 12:20:58 首个五连：`RecruitHero pool=376 x5 spentItem={'99103',5} newHeroes=[88,37,81,70] pulls=[[1088 荆轲],[1037 吕布],[1081 黄忠],[19088 荆轲信物],[1070 SP关羽]] wishFinished=[1]`；槽1 isFinishWish=true intoCount=1 beforeGua=0 finishWishReward=2000088；槽2 beforeGua=5；493 114B（含 field14 `{1,2000088}`）+552 → 新英雄视频 → `PopupBox_HeroLotteryShowReward`：荆轲卡「心愿英雄」、右上 荆轲「已实现」+ 张良「心愿 5/180」（图 574）。④ 12:21:45 第 2 个五连：newHeroes=[53 张飞,59 张良]、pull4=1059 张良 → `wishFinished=[2]`；槽2 beforeGua=8 intoCount=1 finishWishReward=2000059；弹窗两者「已实现」、张良卡「心愿英雄」（图 575）。⑤ 12:22:12–12:23:08 再 8 个五连（共 10 个五连=50 抽；newHeroes=[]、wishFinished=[]；券 200→150；累计 50）→ 面板 50/160、50 档发光（图 576）→ `2205 body=5 08f8021032`（rewardIndex=50）→ 日志 `matched=recruitCnt rewardId=2300311 recruitCnt=50 total=50 granted=[{'id':7003,'n':100}] activeRewarded=[50]` → 2206 30B `…0a070a0508db361064` →「恭喜获得」帝国币×100（图 577）→ 确认后 50 档绿勾（图 578）。⑥ 抽到 100（券 100；7003=250）：`2205 08f8021064` → `rewardId=2300312 recruitCnt=100 total=100 granted=[7003×100] activeRewarded=[50,100]` → 2206 31B → 弹窗×100。⑦ 抽到 160（券 40；7003=350）：`2205 08f80210a001` → `rewardId=2300313 recruitCnt=160 total=160 granted=[7003×200] activeRewarded=[50,100,160]` → 2206 32B `…08db3610c801` → 弹窗×200（图 580）→ 三档全绿勾（图 581；7003=550）。⑧ 按官方 552 样本修正 wishPoolRewardIdSet 语义后重启重登（12:28:15；552 12,916B）：客户端 160/160、三档绿勾、两心愿 1/1 保持（图 582）；离线解码 552：wishControl wishId=1 activeRewarded=[50,100,160]；slot1 {2000088, g90, beforeGua0, intoCount1, isFinish1, finishWishReward2000088}；slot2 {2000059, g180, beforeGua8, intoCount1, isFinish1, finishWishReward2000059}；field43=[2000088,2000059]。⑨ 恢复干净档（`analysis/_save_before_r144_wish.json`）重登（12:29:03；552 11,078B）：15 英雄/sp 1350/7003=150/无 99103/无 wishState；面板 0/90、0/180、0/160、许下心愿（图 583）。存档对账：干净→实机后：英雄 15→21（+88/37/81/70/53/59）；sp 1350→2950（+160×10）；7003 150→550（+100+100+200）；99103 无→40（注入 200−160）；376 累计 0→160。
- **边界（官方对照 ⚠️）**：① 官方“概率逐步提升”曲线未找到→候选等概率（自建）；② intoCount/isFinishWish/addTimeSec/finishWishReward 写入时机自建；③ 赛季池（351/361/367/373/385）跨赛季清空积分/每赛季 2 英雄/每英雄 1 次未实现；④ 保底强制路径（单测 beforeGua=158 第 3 抽强制）、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；⑤ 实机仅 376（其余 25 池配置+单测）；⑥ resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用（rareId 实测非固有稀有度）；⑦ wishPoolRewardIdSet 客户端不读（按官方 552 样本语义）；⑧ 7003 为道具入包（未自动转货币）；⑨ 客户端 Popup 仅处理槽 1/2；⑩ 1379 热更在登录后到达：首次进招募页可能仍旧池列表，退出重进（再次 1287）后显示 26 心愿池（实机观察）。
- **证据**：`analysis/r144_wish_integration_evidence.md`、`r144_wish_research_a.md`（89KB）、`r144_wish_research_b.md`、`r144_wish_data.json`、`r144_build_wish_config.py`、`r144_wish_live_log.txt`（127 行）、`r144_wish_live_logcat.txt`、`_save_before_r144_wish.json`、`_save_after_r144_wish_live.json`；图 568–583；`server/wish_recruit.py`、`server/wish_recruit.json`、`server/hero_recruit.py`、`server/player_data.py`、`server/game_logic.py`、`server/tests/test_protocol.py`、`analysis/mem_lua.py`。
- **下一批**：D9 官方阈值（AOEPBIN 保持 ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20）→ D15/D16 天赋装备 → 奖池推荐/复刻日历；心愿后续：概率提升曲线/赛季跨赛季规则/330 技能心愿与 539 三槽实机、其余 25 池抽卡抽查。
"""

README_SEC = """

## 115. Round 144（2026-12-29）：D10 心愿招募接入（26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡；实机，175 项测试）

- **目标与完成度**：D10 心愿从“配置存在/本服未接入 → ❌”转为**功能实机 ✅ / 官方对照 ⚠️**：26 个官方心愿池（319–549，story-1004，非自建行）接入服务端池体系；WishRecruitControlConfig（26 行）/WishSelectPoolConfig（27 行，26 个被引用，80 候选）解析；2199 选心愿、2205 领档位奖励、552 wishControl(12)/wishPoolRewardIdSet(43)、1288 26 池、493 field14 wishSlotInfo 全部接入并实机。
- **官方配置**：`analysis/r144_build_wish_config.py` → `server/wish_recruit.json`（160,430B）：26 池行（f8 价格：319/368 帝国币 198/928、330/345 等金币 198/928、376 特选招募券 99103×1/×5；f12 名称；f15 sort；f18=10；f44=wishConfigIdx；f45-48 wishBgId；330/478 f16=30 f50=1030）；Wish 控制行（wishId=1；slotInfo guaranteedCount/wishPoolId/intoLimit；activeRewardInfo recruitCnt/rewardId）；WishSelect 候选（2000xxx 英雄/2020xxx 技能，HeroRecruitGeneralConfig 1004 映射名称/物品）；奖励包 RewardConfData_15/17：2300222/223/224→30092 限时卡池招募券×1/×3/×5；2300311/312→7003 帝国币×100、2300313→×200、2300326/327/328→×100；2500285→42123 30天祥云祈愿头像框×1。
- **服务端**：新增 `server/wish_recruit.py`（wishState/choose_wish/claim_active_reward/build_wish_control/wish_reward_id_set）；`hero_recruit.py`：WISH_POOL_IDS 并入 POOL_GROUP(25→51)/POOL_NAMES/POOL_COST_CFG/POOL_SKILL_POINTS/DISPLAY_POOL_IDS(20→46 条 field1)、`_draw_wish_one`（官方候选并集等概率）、`_wish_draw_batch`（逐抽积分/保底/提前完成/完成停分/多槽；跳过通用 5 抽/10 连保底）、493 field14、预览=候选并集；`player_data.py`：552 extroInfo field12 wishControl（51 池，未选也发 slots 全 rewardId=0）、heroRecruit field43 wishPoolRewardIdSet（packed）；`game_logic.py`：2199→2200+552、2205→552+2206{1:ItemArray}；492 日志 `wishGuaranteed/wishFinished/wishSlots`。
- **协议/字段（实机+反汇编）**：`2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a`（376；槽1 荆轲 2000088、槽2 张良 2000059）→ 2200 + 552；`2205` 第二字段实为 **recruitCnt 阈值**（`08f8021032`=50、`08f8021064`=100、`08f80210a001`=160），不是序号；领奖条件 `extro.recruitIndex>=recruitCnt`；`activeRewarded`=[50,100,160]（已领阈值集合）；`wishPoolRewardIdSet`=[2000088,2000059]=finishWishReward 汇总（官方 552 样本 [2000038,2000040,2000163] 语义；已加载 Lua 不读）；`guaranteed`=官方 guaranteedCount；`beforeGua`=积分；`intoCount/intoLimit`=`GetWishConvertNum/CheckWishConvertIsMax`；493 field14 供奖励弹窗显示「心愿英雄/已实现/必得」。
- **单测（171→175 OK）**：旧断言 1288 20→46、552 extro/recruitLimit 25→51、POOL_GROUP/COST 25→51；新增 `WishRecruitRound144Tests` 4 项（配置/2199/抽卡+保底+提前完成+493 field14/2205+重登+7003 包）。
- **实机（图 568–583；`analysis/r144_wish_live_log.txt` 127 行）**：招募页出现 26 心愿池（起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…；需退出重进刷新 1379 后）→ 376 起航特选：2 槽（0/90、0/180；档位 50/100/160；今日上限 250）→ 选愿页官方 6 候选（荆轲/SP关羽/吕布/黄忠/张飞/张良；文案“更换后心愿值不清零”）→ 选荆轲+张良 → 2199 → 抽 160 次：第 1 个五连 pull1 荆轲提前完成（`wishFinished=[1]`、beforeGua=0、intoCount=1、finishWishReward=2000088），第 2 个五连 pull4 张良提前完成（`wishFinished=[2]`、beforeGua=8、finishWishReward=2000059），新英雄 88/37/81/70/53/59，技能点 1350→2950；弹窗荆轲「心愿英雄/已实现」、张良「心愿 5/180」，随后两者「已实现」；领 50/100/160 档：2206 弹窗帝国币×100/×100/×200，`items[7003]` 150→550，档位依次绿勾；重登（12:28:15，552 12,916B）160/160、三档绿勾、两心愿 1/1 保持；恢复干净档（12:29:03，552 11,078B）15 英雄/sp 1350/7003=150/无 99103/无 wishState，面板 0/90、0/180、0/160（图 583）。
- **边界（官方对照 ⚠️）**：概率提升曲线未找到（候选等概率自建）；intoCount/isFinishWish/addTimeSec/finishWishReward 语义自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制路径、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读；7003 是道具入包（未自动转货币）；Popup 仅处理槽 1/2；1379 到达时序导致首次进页仍旧池（重进刷新）。
- **证据/文档**：`analysis/r144_wish_integration_evidence.md`、`r144_wish_research_a.md`、`r144_wish_research_b.md`、`r144_wish_data.json`、`r144_build_wish_config.py`、`r144_wish_live_log.txt`、`r144_wish_live_logcat.txt`、`_save_before_r144_wish.json`、`_save_after_r144_wish_live.json`；图 568–583；清单 D10/§CS Round 144。
- **下一批**：D9 官方阈值（AOEPBIN 保持 ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20）→ D15/D16 天赋装备 → 奖池推荐/复刻日历。
"""

PLAN_SEC = """

## 140. Round 144（2026-12-29）：D10 心愿招募接入（26 个官方心愿池 + 2199/2205 + 552 wishControl + 492/493 心愿抽卡；实机，175 项测试）

- 目标：D10 心愿真正接入——26 个官方心愿池（319–549，story-1004，非自建行）加入服务端池体系；WishRecruitControlConfig/WishSelectPoolConfig 解析；2199 选心愿、2205 领档位奖励、552/1288（wishControl/extroInfo/wishPoolRewardIdSet）、493 field14；实机看到/打开心愿池页签、选愿、抽卡、领档位奖励并重登保持；单测覆盖；不确定处标自建、官方对照 ⚠️。
- 官方配置（analysis/r144_build_wish_config.py → server/wish_recruit.json 160,430B）：26 池行（f2=4/f8 价格/f12 名称/f15 sort/f18=10/f19/f20/f28/f36=200|250/f39 规则文本/f44=wishConfigIdx/f45-48 wishBgId；330/478 f16=30 f50=1030）；WishRecruitControlConfig 26 行（wishId=1；slotInfo{slotId,guaranteedCount,wishPoolId,intoLimit}；activeRewardInfo{recruitCnt,rewardId}）；WishSelectPoolConfig 27 行（26 个被引用/80 候选；typeId 1=英雄/2=技能）；奖励包：2300222/223/224→30092 限时卡池招募券×1/3/5；2300311/312→7003×100、2300313→×200、2300326/327/328→×100；2500285→42123 30天祥云祈愿头像框×1。
- 服务端：新增 server/wish_recruit.py（wishState/choose_wish/claim_active_reward/build_wish_control/wish_reward_id_set）；hero_recruit.py（WISH_POOL_IDS 并入 POOL_GROUP 25→51/NAMES/COST_CFG/SKILL_POINTS/DISPLAY_POOL_IDS 20→46 条 field1；_draw_wish_one 官方候选等概率；_wish_draw_batch 逐抽积分/保底/提前完成/完成停分/多槽；跳过通用 5 抽/10 连保底；493 field14 wishSlotInfo；预览=候选并集；wish 日志字段）；player_data.py（extroInfo field12 wishControl 51 池、未选也发 slots 全 0；heroRecruit field43 wishPoolRewardIdSet packed）；game_logic.py（2199→2200+552；2205→552+2206{1:ItemArray}；错误 error_code=1）。
- 语义：WhetherToDisplayWishPool 仅判池行 f44；GetWishCfgByPoolId 用 wishControl.wishId(1) 匹配 wishPool[].wishId；slots 以 slotId 作数组下标→稠密升序全量；guaranteed=官方 guaranteedCount；beforeGua=心愿积分（每抽+1/五连 5 分；达阈值下一抽必得；提前抽到同样完成；完成后停分）；GetWishRewardState=activeRewarded[recruitCnt]==true；2205 rewardIndex=recruitCnt 阈值（实机 50/100/160 证实；兼容 1-based）；领奖条件 extro.recruitIndex>=recruitCnt；wishPoolRewardIdSet=finishWishReward 汇总（官方 552 样本语义；客户端不读）；493 field14 供 Popup 显示「心愿英雄/已实现/必得」。
- 单测（171→175 OK）：旧断言 1288 20→46、552 25→51、POOL 25→51；WishRecruitRound144Tests 4 项（配置/2199/抽卡+保底+提前完成+493 field14/2205+重登+7003 包）。
- 实机（图 568–583；r144_wish_live_log.txt 127 行）：26 心愿池页签（起航特选/周年心愿/新服心愿/神策心愿/赛季心愿…；需重进刷新 1379）→ 376 起航特选两槽（0/90、0/180；档位 50/100/160；上限 250）→ 选愿页官方 6 候选（荆轲/SP关羽/吕布/黄忠/张飞/张良）→ 2199 body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a → 选荆轲+张良 → 抽 160 次（第1个五连 pull1 荆轲提前完成 wishFinished=[1] beforeGua=0 intoCount=1；第2个五连 pull4 张良提前完成 wishFinished=[2] beforeGua=8；新英雄 88/37/81/70/53/59；sp 1350→2950）→ 弹窗「心愿英雄/已实现/张良 5/180」→ 2205 50/100/160（08f8021032/08f8021064/08f80210a001）→ 2300311/312/313 → 7003×100/×100/×200（2206 30/31/32B）→ 弹窗×100/×100/×200；items[7003] 150→550；档位依次绿勾；重登（552 12,916B）160/160/三档绿勾/两心愿 1/1 保持；恢复干净档（552 11,078B）15 英雄/sp 1350/7003=150/无 99103/无 wishState，面板 0/90、0/180、0/160。
- 边界（官方对照 ⚠️）：概率提升曲线未找到→候选等概率自建；intoCount/isFinishWish/addTimeSec/finishWishReward 语义/时机自建；赛季池跨赛季清空/每赛季 2 英雄/每英雄 1 次未实现；保底强制、330 intoLimit=2 重开、539 三槽、2500285 228 档仅单测/配置；实机仅 376；resWishVersion 未发；rareId/needRedDot/guaCntFluctuation 未用；wishPoolRewardIdSet 客户端不读；7003 是道具入包；Popup 仅槽 1/2。
- 证据：analysis/r144_wish_integration_evidence.md、r144_wish_research_a.md、r144_wish_research_b.md、r144_wish_data.json、r144_build_wish_config.py、r144_wish_live_log.txt（127 行）、r144_wish_live_logcat.txt、_save_before_r144_wish.json、_save_after_r144_wish_live.json；图 568–583；清单 D10/§CS Round 144；README §115。
- 下一批：D9 官方阈值（AOEPBIN ⚠️；奖励 23002/23001 已对齐）→ D13 悬项（1031/244、属性点 +0/+20）→ D15/D16 天赋装备 → 奖池推荐/复刻日历。
"""


def main() -> None:
    # ---- checklist ----
    p = "docs/official-parity-checklist.md"
    s = open(p, encoding="utf-8").read()
    L = s.split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。最后核对："), L[4][:40]
    L[4] = HEADER
    s = "\n".join(L)
    assert D10_OLD in s, "D10 status fragment not found"
    s = s.replace(D10_OLD, D10_NEW, 1)
    end_marker = "（证据 `analysis/r142_yingjie_daily_limit_and_wish_recheck_evidence.md` §2）。 |"
    assert end_marker in s, "D10 row end marker not found"
    s = s.replace(
        end_marker,
        "（证据 `analysis/r142_yingjie_daily_limit_and_wish_recheck_evidence.md` §2；R144 已接入见本行 R144 段与 §CS Round 144）。"
        + D10_DETAIL_APPEND
        + " |",
        1,
    )
    # R142 / R119 historical pointers
    s = s.replace(
        "## CS. Round 142（2026-12-29）官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）",
        "## CS. Round 142（2026-12-29）官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）**（R144 已接入心愿，见 §CS Round 144）**",
        1,
    )
    s = s.replace(
        "- **D10 心愿配置复核（纠错，未实现）**：",
        "- **D10 心愿配置复核（纠错，未实现；R144 已接入，见 §CS Round 144）**：",
        1,
    )
    s = s.replace(
        "跨日仅单测；心愿仅复核未实现，不冒充完成。",
        "跨日仅单测；心愿仅复核未实现，不冒充完成（R144 已接入，见 §CS Round 144）。",
        1,
    )
    s = s.replace(
        "### 2. D10 心愿勘查（未实现；历史：当时误判配置缺失，R142 更正为配置存在、本服未接入）",
        "### 2. D10 心愿勘查（历史：当时误判配置缺失，R142 更正为配置存在/本服未接入；R144 已接入，见 §CS Round 144）",
        1,
    )
    s = s.replace(
        "；本服未实现这些池 → 心愿仍 ❌）",
        "；本服未实现这些池 → 当时心愿 ❌；R144 已接入，见 §CS Round 144）",
        1,
    )
    assert "## CS. Round 144" not in s
    s = s.rstrip("\n") + CS144 + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")

    # ---- README ----
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    s = s.replace(
        "## 113. Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）",
        "## 113. Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）；R144 已接入心愿（§115）",
        1,
    )
    s = s.replace(
        "- **D10 心愿配置复核（纠错，未实现）**：",
        "- **D10 心愿配置复核（纠错，未实现；R144 已接入，见 §115）**：",
        1,
    )
    s = s.replace(
        "跨日仅单测；心愿仅复核未实现。",
        "跨日仅单测；心愿仅复核未实现（R144 已接入，见 §115）。",
        1,
    )
    s = s.replace(
        "- **D10 心愿勘查（未实现；历史：当时误判配置缺失，R142 更正为配置存在/本服未接入）**（**R142 更正**：官方配置与 26 个心愿池行 319..549 实际存在于 story-1004，此前只搜 dev_cfg/device_pbin 故误判“无表”；本服未接入这些池 → 仍 ❌；见 §113）",
        "- **D10 心愿勘查（历史：当时误判配置缺失；R142 更正为配置存在/本服未接入；R144 已接入，见 §115）**（**R142 更正**：官方配置与 26 个心愿池行 319..549 实际存在于 story-1004，此前只搜 dev_cfg/device_pbin 故误判“无表”；R144 已接入；见 §113/§115）",
        1,
    )
    assert "## 115. Round 144" not in s
    s = s.rstrip("\n") + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")

    # ---- update-record ----
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    s = s.replace(
        "## 138. Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）",
        "## 138. Round 142（2026-12-29）：官方英杰池每日上限 200 服务端强制（实机）+ D10 心愿配置复核（纠错）；R144 已接入心愿（§140）",
        1,
    )
    s = s.replace(
        "- D10 心愿复核（纠错）：",
        "- D10 心愿复核（纠错；R144 已接入，见 §140）：",
        1,
    )
    s = s.replace(
        "跨日仅单测；心愿仅复核未实现。",
        "跨日仅单测；心愿仅复核未实现（R144 已接入，见 §140）。",
        1,
    )
    s = s.replace(
        "- D10 心愿勘查：2199 ChooseRecruitWish / 2205 GetWishRecruitActiveReward；",
        "- D10 心愿勘查（历史；R144 已接入，见 §140）：2199 ChooseRecruitWish / 2205 GetWishRecruitActiveReward；",
        1,
    )
    assert "## 140. Round 144" not in s
    s = s.rstrip("\n") + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")


if __name__ == "__main__":
    main()
