# Round 167（2026-12-29）：D10 复刻池抽卡实机——复刻池 512「决胜千里」在招募页限时列表可直接抽取（492→493+552；200 测试）

## 0. 结论（实机闭环 ✅）

- **口径精确化**：R155 结论“复刻日历不提供选池/复刻抽卡入口”仅适用于**复刻日历弹窗**（`PopupBox_ReplicaCalendar` 内仅奖池预览/推荐、点卡片无反应）；**复刻池本身作为限时池列在招募页左侧卡池列表**，可直接选中并抽卡。
- **实机路径（18:53–18:58）**：
  - 主城「招募」(1816,1000) → `Menu_HeroLotteryMain_UGUI`（18:53:44 `1287`→`682`+`1288`）；左侧列表滚动后可见多个限定/复刻池：**决胜千里**（=复刻池 512）、军神英姿、千机绝妙、乱世枭雄、雄绝千军、霸王降世等（图 741/r2564）。
  - 点选「决胜千里」→ 看板：秋奥多拉 / 张良、“10 次普通招募内必得传奇”、普通招募 198 / 高级招募 928、快速招募（图 742/r2565）。
  - 点「普通招募」→ 确认弹窗「是否消耗 198 帝国币 开始招募?」（图 743/r2566）→ 确定 → 实抓 **`CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000`** = `{1:poolId=512, 2:recruitType=1, 3:poolType=4, 7:0, 8:payMode=1, 9:0, 10:0}`（18:55:26）。
  - 服务端：`RecruitHero pool=512 x1 free=False spentSilver=198 spentGold=0 …` → `S2C 493 (43 bytes) note=recruit pool=512 x1`；客户端 `PopupBox_HeroLotteryShowReward`（图 744/r2567）显示 **3★技能「锐锋」**、获得技能点 +10。
- **服务端效果/存档**：`coins15`（帝国币）1000013746→**1000013548**（-198）；`skill_points` 1350→**1360**（+10）；`items` 22→**23**（技能卡 20000 +1）；`hero_recruit.poolTotal['512']=1`、`totalRecruitCnt` 42→**43**、`dailyRecruitCnt`→43；`pity` 保底 10→9。
- **重登保持**：重启服务端重连（18:56:57 Login_C2S）→ 招募页仍显示「决胜千里」、保底提示 **“9 次普通招募内必得传奇”**（抽前为 10 次）、帝国币 1000013548、技能点 1360（图 746/r2569）；关闭招募回主城（图 747/r2570）。
- **单测**：新增 `Round167ReplicaPoolRecruitTests.test_replica_pool_512_captured_body_round167`（实抓 492 body：字段断言 pool=512/recruitType=1/poolType=4/payMode=1；`[493,552]`、errorCode 0、493 非空；coins15−198、技能点+10、poolTotal['512']=1、totalRecruitCnt+1；读落盘 `players/player-<uid>.json` 复核）→ 199→**200 OK**。
- **边界 ⚠️**：本轮仅实机验证 **pool 512（决胜千里）**；其余复刻池 511/513/411/412/413 未逐一在招募页定位/抽卡（列表滚过名称未见“争锋集结1/2/四海月明/机算无遗/照夜明玉”，是否以其它名称或在未滚到位置显示未知）；复刻日历弹窗内仍无选池/抽卡入口（R155 结论保持）；抽卡概率/保底规则仍为既有自建（D8 ⚠️，与官方对照未完成）；本轮无服务端代码改动（仅新增单测）。

## 1. 日志摘录（`analysis/r167_replica_pool_recruit_live_log.txt` 10 行）

| 时间 | 事件 |
|---|---|
| 18:53:44 | `CSHeader type=1287 seq=198` → `S2C 682 (570B) MilestoneNtf(recruit refresh)` + `S2C 1288 (984B) note=time-limit-recruit-pools`（招募页打开） |
| 18:55:26 | `CSHeader type=492 seq=221 body=17 4800180438005000400110010880042000` → `RecruitHero pool=512 x1 free=False spentSilver=198 spentGold=0 …` → `S2C 493 (43B) note=recruit pool=512 x1` |
| 18:56:57 | 重启服务端后 `Login_C2S`（重登）→ 682 下发；招募页保底/货币保持（r2569） |
| 18:58:22 | 恢复干净存档重启后 `Login_C2S` → 主城（r2570） |

- logcat：`analysis/r167_replica_pool_recruit_live_logcat.txt`（2 行：18:58:22 reconn succ；18:58:38 `Close stack UI Menu_HeroLotteryMain_UGUI`）；关键 UI 行（18:53:45 `Open Menu_HeroLotteryMain_UGUI`、18:55:07 `Open PopupBox_CommonDiamondConfirm_UGUI`、18:55:26 Close DiamondConfirm + `Open PopupBox_HeroLotteryShowReward`、18:56:00 Close ShowReward、18:56:57 reconn succ 等）见当时工具输出，已写入本证据 §0。

## 2. 截图 741–747

- 741 招募页左侧列表下部：决胜千里等限定/复刻池（r2564）
- 742 选中「决胜千里」（复刻池 512）：秋奥多拉/张良、普通招募 198/高级招募 928、10 次保底（r2565）
- 743 确认弹窗：消耗 198 帝国币（r2566）
- 744 招募结果：3★技能「锐锋」、技能点+10（r2567）
- 745 抽后返回：保底提示 9 次、帝国币 1000013548（r2568）
- 746 重启重连后仍为 9 次保底/决胜千里（r2569）
- 747 恢复干净存档后主城（r2570）

## 3. 干净态

- 备份：`analysis/_save_before_r167.json`；抽卡后（实测态）：coins15 1000013548、sp 1360、items 23、poolTotal['512']=1、totalRecruitCnt 43。
- 收尾恢复 `_save_before_r167.json` 并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal 无 512 / totalRecruitCnt=42**；服务端运行中；客户端回主城（r2570）。

## 4. 下一批

D10：核实其余复刻池（511/513/411/412/413）在招募页的显示/可抽（如存在则逐一实机或记录可复核证据）；连续招募滑块（`continueRecruitNum` 入口）；D8 抽卡概率/保底官方对照（若可还原）；D16 仅入口明确且一轮可闭环时做 3618 分解/3655 拓印；D15 判定源如需运行时打点再续。
