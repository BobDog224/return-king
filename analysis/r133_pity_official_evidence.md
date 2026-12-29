# Round 133（2026-12-29）：抽卡线——官方 `extroInfo` 保底计数对照与对齐（D8/D6）

> 结论：**保底计数字段（beforeOrange/nextOrange/beforePurple/nextPurple）已按官方 552 抓包语义与默认值对齐（数据/协议层，单测 + 实机 552 读数）；可见池 600/500（R141 前 700） 的 UI 不显示 next 提示（客户端为规则文本模式），故本轮无 UI 文案变化；抽卡保底/概率规则仍为自建（如实标注），D8/D6 仍 ⚠️。**
> 证据：`analysis/official_rootattr_big/552_004.json`（官方 552，extroInfo 320 条）、`analysis/r133_official_extroinfo.json`、`analysis/r133_official_pool_rules.txt`、`analysis/r133_pity_live_log.txt`（5 行）、图 545/r2061。

## 1. 官方 552 `heroRecruit.extroInfo` 观测（共 320 条，每池一条）
`proto_RecruitExtroInfo` 字段：`poolId(1) gainedOrange(2) recruitIndex(3) beforeOrange(4) beforePurple(5) rareGroup(6) nextOrange(7) nextPurple(8) timeLimitPoolCloseTime(9) associationId(10) confirmatSet(11) wishControl(12) newOrangeIdSet(13) isInheritSet(14)`。

| 池 | gainedOrange | recruitIndex | beforeOrange | nextOrange | beforePurple | nextPurple | 备注 |
|---|---|---|---|---|---|---|---|
| 600 万里江山 | 0 | 0 | 0 | **25** | 0 | **5** | 默认值（未抽） |
| 15 / 16 潜龙出渊 | 0 | 0 | 0 | 25 | 0 | 5 | 默认值 |
| 19 新人特选 | 0 | 0 | 0 | 25 | 0 | 5 | 默认值（f39：50 抽内必赠 5 选 1 特选英雄，共 50 次） |
| 202 割据卡包 | 2 | 20 | 0 | 25 | 0 | 5 | 抽到英雄后重置（rareGroup rareId 14 intoCount=2, lastReward 20000411） |
| 2 传奇现世（隐藏） | 28 | 418 | **1** | **24** | 0 | 5 | 1+24=25；rareGroup rareId 11/12 beforeSuper 22（sycleCount 2415/815）、rareId 13 beforeSuper 196, intoCount 1, sycleCount 218, triggerCnt 1, lastReward 20000121 |
| 4 英雄祈愿（隐藏） | 1 | 50 | 0 | **50** | **2** | **3** | 橙阈值 50（0+50）、紫阈值 5（2+3）；rareGroup rareId 15 beforeSuper 30, intoCount 1, lastReward 20000061；newOrangeIdSet [2000006] |
| 1 精锐招募（隐藏） | 0 | 139907 | 0 | 0 | 0 | 0 | 无保底/未使用字段 |

**语义**：`before*` = 当前已累计未出橙/紫的抽数（fresh = 0，保持不变时抽到英雄后归 0）；`next*` = 距下一次必得还差的抽数；**before + next = 保底阈值** → 橙阈值默认 **25**（池 4 为 **50**）、紫阈值 **5**。`rareGroup` 为分档稀有保底组（rareId/beforeSuper/intoCount/sycleCount/triggerCnt/lastReward/smallSeqGet…），与 `heroRecruit.extroInfo` 分池存放。

## 2. 客户端使用（mem16 反汇编，`Menu_HeroLotteryMain_UGUI.lua.bytes` L2369 区块）
- `GetHeroLotteryExtroInfoByPoolId(showCfg.id)` 取该池 extro；`showTips == ShowNext`（或 `ZY` 变体）时：
  `nextPurple` → `m_LabHintNum1`、`nextOrange` → `m_LabHintNum2`（配合 `m_PanHint1/2` 的“再抽 N 次必得”提示）；`showTips` 为其它模式时用池配置规则文本 f39。
- 实机当前可见池 600「万里江山」/500「传奇英杰」（R141 前为 700「英杰招募」）底部为规则文本（“每次普通招募必赠史诗或传奇 每5次普通招募必赠传奇”，图 r2058/r2059），未走 ShowNext → 计数字段在可见池 UI 上不显示；使用 ShowNext 的池（2/4/5…）在当前配置中被隐藏，未获得 UI 实机画面（如实标注：本轮计数对齐为**数据/协议层**，非 UI 实机验证）。

## 3. 官方卡池规则文本（`HeroRecruitGeneralPool_replace.pbin` f39，节选；全文 `analysis/r133_official_pool_rules.txt`）
- 池 600：`1. 每5次招募必得传奇英雄。`（f18=10, f28=2）
- 池 15/16：`1. 潜龙出渊奖池开服持续5日；2. 每5次招募必得传奇英雄。`（f10=20, f18=10, f28=5）
- 池 19：`在50抽内，必赠以下特选英雄中的一个：孙尚香、李广、廉颇、项楚、汉尼拔。…新人特选奖池总计可抽取50次，抽取50次后卡池将自动隐藏。`（f10=10, f28=4）
- 池 2/3/5/6/7/9/17 等：f18=10、f28=4/5（文本为空）。
- **现状**：服务端抽卡保底仍是自建（5 抽必得英雄卡 / 10 抽 featured 英雄；池 600 实际每抽可出技能卡/信物），未按“每5次必得传奇英雄”“每抽必赠史诗或传奇”“池 19 50 抽特选”等官方规则重做；本轮只对齐保底计数字段。

## 4. 服务端改动（`server/hero_recruit.py` / `server/player_data.py`）
- `hero_recruit.py`：`ORANGE_PITY_DEFAULT=25`、`ORANGE_PITY_BY_POOL={4:50}`、`PURPLE_PITY_DEFAULT=5`、`_pity_cycle(pool_id)`；
  `recruit_hero` 的 extro：`beforeOrange = sinceOrange % P`、`nextOrange = P - before`（before=0 → P）；紫同理 5；`since*` 继续记录累计值；抽到英雄卡（`orange_gained`）→ since 归 0 → before 0 / next P。
  1288 `build_explicit_info` 默认 next 改为 25 / 5。
- `player_data.py`：`_recruit_extro_info` 默认值改为 before 0、nextOrange 25、nextPurple 5；`_hero_recruit_attr` 为每池生成一条 extroInfo 时：当前池由 `sinceOrange/sincePurple` 与阈值重算 before/next（旧档 10 进制遗留值在读取 552 时即归一），其它池给官方默认 `before 0 / nextOrange P / nextPurple 5`（池 4 为 50）。
- 单测：新增 `test_recruit_pity_counters_official_alignment_round133`（fresh 552 每池 25 条：池 600/15→25、池 4→50、紫 5；1288 explicit (600,25,5)；mock 单抽池 600 技能卡 20053：before/next 1/24→2/23、紫 1/4→2/3；抽到英雄卡 1001 → before 0/next 25、紫 0/5、gainedOrange=1；552 同值）；更新 `test_hero_recruit_and_growth` explicit 断言 (600,10,10)→(600,25,5)。**162→163 项 OK**。

## 5. 实机（10:51:33 重启重连；10:51:47 池 600 单抽；测试后恢复干净存档）
- 重启重连：`Login_C2S`（10:51:33）。
- 抽前 552 extroInfo（25 条）：池 600 `beforeO 0 / nextO 25 / beforeP 0 / nextP 5`（**R135 更正：池 600 为非当前池，显示的是官方默认值；存档 extro.poolId=201、sinceOrange=2/sincePurple=2 挂在该共享记录上**）；池 15/16/2/202/203/700 同默认；**池 4 `beforeO 0 / nextO 50 / beforeP 0 / nextP 5`**；当前池 201 仍发旧字段 `beforeO 9/nextO 8`（旧 10 进制储存值，系当时“未按 since 派生”的缺陷，R133 补丁后已归一为 2/23）。
- 实机单抽：`type=492 body=17 38004001100120001804480008d8045000`（pool 600, recruitType 1）→ 日志 `RecruitHero pool=600 x1 … newHeroes=[] orange=0 pity=3 … pulls=[[(20056, 1)]]`（谋略训练技能卡，未出英雄）→ `type=493` 42B（图 545/r2061）。
- 抽后 552 extroInfo：**池 600 `beforeOrange=3, nextOrange=22`（3+22=25）、`beforePurple=3, nextPurple=2`（3+2=5）**，`gainedOrange=0, recruitIndex=43`；池 4 仍 `nextOrange=50`；池 201 已归一为 `0/25、0/5`（新代码按 since 重算）。**R135 核查结论**：`pity=3` 是 `pityOrange` 2+1=3（5 抽保底计数），与 `sinceOrange` 2+1=3 数值相同含义不同；抽前 `sinceOrange=2` 属当前池 201，池 600 显示默认 0/25 不是“600 的累计”；三数据点相容。旧档无 `since*` 的反推归一与验收式实机见 `analysis/r135_extro_derivation_evidence.md`（注入 since=2 → 登录 552 池 600 2/23 → 单抽后 3/22，日志一致）。
- 恢复：`analysis/_save_before_r133_pity.json` → 存档（14 技能/sp 1350/39002 9999），重启（10:52:27 `Login_C2S`）重连。

## 6. 边界与下一批
- 保底计数字段对齐官方 552 语义/默认值；**抽卡保底/概率规则未改**（5 抽必得英雄 / 10 抽 featured / 池 600 可出技能卡/信物 仍为自建，与官方“每5次必得传奇英雄”“每次必赠史诗或传奇”“池 19 50 抽特选”不一致 → 官方对照 ⚠️）。
- 官方 `rareGroup`（rareId/beforeSuper/intoCount/sycleCount/triggerCnt/lastReward/smallSeqGet）、`newOrangeIdSet`、`wishControl` 结构未下发（客户端保底分档 UI 未验证）；`D8c` 概率详情仍为外链环境边界（R105 结论不变）。
- 连续招募：已定位 `Menu_HeroLotteryMain_UGUI` L2646 `CheckLotteryCnt(HRT_Continue)` → `PopupBox_HeroLotteryContinuous(lotteryId)`；`HeroLotteryUtil` L825 用 `HRT_Continue/HRPT_Advanced/coinCost3/HeroLotteryPayMode.Three` 计算费用；可见池 600/500（R141 前 700） 仅显示普通招募 + 快速招募开关 → 连续招募按钮推测仅 `HRPT_Advanced` 池（1/2/3/5/6/7/9/17 等，当前隐藏）显示；下一轮继续验证入口可见条件并实现 `continueRecruitNum`/`HRT_Continue` 协议与单测。
- 下一批：连续招募入口验证与实现 → D6/D7 限定/赛季池官方内容核对 → D9 招募豪礼/图鉴（AtlasRewardData AOEPBIN 阻塞）、D18b 英杰池（CollectorHeroConfData AOEPBIN 阻塞）复核 → D13 悬项 → D15/D16。
