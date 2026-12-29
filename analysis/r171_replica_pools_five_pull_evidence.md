# Round 171（2026-12-29）：D10 复刻池 5 连实机抽查（6 池）——高级招募 928 帝国币 → 492 recruitType=2 → 5 抽（210→212 测试）+ R169 连续招募口径修正

## 0. 结论

- **R169 口径修正（监督验收）**：连续招募统一口径为“**诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️**”，**不称闭环**；D10 行、README §140、update-record §165、CS Round 169、E4、HEADER、证据文件题头均已改（`analysis/r171_fix_r169_wording.py`，提交 `1fb8677`）。
- **D10 复刻池 5 连实机 ✅（6 池全部）**：6 个复刻池（411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉）在默认 51 池展示下，选中→「**高级招募 928 帝国币**」→ 确认弹窗「是否消耗 928 帝国币 开始招募?」→ **492 `recruitType=2 (HRT_Five)`** → 服务端 x5 发奖 → 493 + 552 → 结果页/新英雄视频 → 存档与重登保持。
- **10 连**：该版本招募页**无 10 连按钮/入口**（`Menu_HeroLotteryMain_UGUI` 仅 `HRT_Single / HRT_Five / HRT_Continue` 三种 RecruitType；`HeroMainRecruit_TenMore` 文案=「高级招募」；复刻池看板仅 普通招募 198 / 高级招募 928 / 快速招募 开关）。→ **10 连抽查不可达 ⚠️（未实机；客户端无入口）**。服务端 `recruitType=3`（10 连）路径仅既有单测覆盖（非本轮）。
- 单测：**210→212 OK**（新增 `Round171ReplicaPoolsFivePullTests` 2 项）。

## 1. 实机（20:13–20:24，默认 51 池、无 env；图 798–805）

| 池 | 时间 | 实抓 492（CSHeader） | 服务端（RecruitHero） | 结果/存档增量 |
| --- | --- | --- | --- | --- |
| **513 照夜明玉** | 20:13:32 | `seq=198 body=17 4800180438005000400110020881042000` | `pool=513 x5 spentSilver=928 newHeroes=[42] skillPoint+50` | 新英雄 42；技能卡 4 张（20043/20057/20055/20052） |
| **413 机算无遗** | 20:14:29 | `seq=214 body=17 480018043800500040011002089d032000` | `pool=413 x5 spentSilver=928 newHeroes=[38] skillPoint+50` | 新英雄 38 |
| **411 争锋集结1** | 20:16:27 | `seq=240 body=17 480018043800500040011002089b032000` | `pool=411 x5 spentSilver=928 newHeroes=[36] skillPoint+50` | 新英雄 36 |
| **511 争锋集结2** | 20:17:24 | `seq=254 body=17 48001804380050004001100208ff032000` | `pool=511 x5 spentSilver=928 newHeroes=[41] skillPoint+50` | 新英雄 41 |
| **412 四海月明** | 20:19:31 | `seq=282 body=17 480018043800500040011002089c032000` | `pool=412 x5 spentSilver=928 newHeroes=[37] skillPoint+50` | 新英雄 37；结果页 5 卡：战争祝福(4★技能)/正义裁决/铁壁/吕布(5★新英雄)/攻城训练（r2683） |
| **512 决胜千里** | 20:21:28 | `seq=311 body=17 4800180438005000400110020880042000` | `pool=512 x5 spentSilver=928 newHeroes=[44] skillPoint+50` | 新英雄 44 左慈（r2686 展示） |

- 492 结构统一：`{1: poolId, 2: recruitType=2 (HRT_Five), 3: poolType=4, 4:0, 7:0, 8:payMode=1, 9:0, 10:0}`（17B；与 5 连确认弹窗 928 对应）。
- 确认弹窗实测（r2666，513）：`是否消耗 928帝国币 开始招募?`（确定≈1150,800）。
- 5 连结果页实测（r2683，412）：5 张卡同屏、获得技能点 50、顶部 HUD 帝国币刷新；出现新英雄时先 `PopupBox_NewHeroN` + `Menu_HeroLotteryVideo`（左慈 5★展示）→ `PopupBox_HeroLotteryShowReward`。
- 看板（r2684，512）：秋奥多拉/张良、10 次普通招募内必得传奇（仅限1次）、普通招募 198、高级招募 928、快速招募开关（已勾选）；**无 10 连按钮**。
- 6 池 5 连后汇总（对比 `_save_before_r171.json` 干净存档）：
  - `coins['15']`（帝国币）1000013746→**1000008178**（**−5568 = 6×928**）；`coins['1']` 不变。
  - `skill_points` 1350→**1650**（**+300 = 6×50**）。
  - `heroes` 15→**21**（新增 36、37、38、41、42、44，每池各 1 名新英雄）。
  - `items` 22→**39**（新增 17 个键：16 张技能卡 20001/20004/20009/20015/20032/20043/20047/20048/20049/20050/20052/20055/20056/20057/20058/20059 + 信物 19007）。
  - `poolTotal`：411/412/413/511/512/513 **各 =5**；`totalRecruitCnt` 42→**72**（+30）；`extroByPool[pid]`={gainedOrange:1,totalRecruitCnt:5,sinceOrange:0,…}。
- **重登保持**：重启服务端→重连（20:23:10 rsp succ）→ 恢复新英雄展示（左慈 r2686）→ 跳过/关闭后列表仍选中「决胜千里」、HUD 帝国币 **1000008178**、底部保底文案随池状态刷新为“再普通招募 5 次必赠史诗或传奇 / 25 次必赠传奇”（r2687）；存档 poolTotal 各 5、total 72、sp 1650、heroes 21、items 39 保持。
- **收尾**：恢复 `_save_before_r171.json` → 默认重启 → 20:24:28 重连 → 关闭招募回主城（r2688）；干净态：15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents。

## 2. 单测（210→212 OK）

- `Round171ReplicaPoolsFivePullTests`：
  1. `test_five_pull_captured_body_round171`：实抓 body `4800180438005000400110020881042000` 字段（pool=513, recruitType=2, poolType=4, payMode=1）；发送后 `[493,552]`、error 0、note 含 `pool=513 x5`、pulls=5、**不含 field6**（非连续招募）、coins15 −928、skill_points +50、poolTotal['513']=5、total+5、落盘 JSON 核对。
  2. `test_six_replica_pools_five_pull_round171`：411/412/413/511/512/513 逐池 body `{1:pid,2:2,3:4,7:0,8:1,9:0,10:0}` → 各 `[493,552]`/error 0/5 抽/poolTotal[pid]=5；合计 coins15 −6×928、skill_points +300、total +30。
- 全量：`python -m unittest discover -s server\tests` → **Ran 212 tests … OK**（工作区与镜像）。

## 3. 10 连入口核查（⚠️ 不可达）
- `r169mem` 扫描 `Menu_HeroLotteryMain_UGUI` / `HeroLotteryUtil`：仅出现 `HRT_Single`、`HRT_Five`、`HRT_Continue` 三种 `HeroRecruitType`；无 `HRT_Ten` 常量。
- `HeroMainRecruit_TenMore` 文本 =「**高级招募**」（即 5 连/高级按钮文案），非“十连”。
- 实机看板（r2684/r2676 等）：底部仅 普通招募 198 / 高级招募 928 / 快速招募开关；无第三招募按钮；快速招募为动画开关（`GetHeroLotteryJumpSetting`），不改变抽数。
- → **10 连在该版本复刻池/限时池 UI 无入口**，无法实机；本轮仅验证 5 连（recruitType=2）。服务端 `recruitType=3` 10 抽路径保留既有单测，不冒充实机。⚠️

## 4. 证据/文档
- `analysis/r171_replica_pools_five_pull_live_log.txt`（20 行：6 池 492/RecruitHero/493 + Login）
- 图 798–805（`docs/screenshots/`，对应 `analysis/r2666/r2676/r2680/r2683/r2684/r2686/r2687/r2688.png`）
- `analysis/r171_fix_r169_wording.py`（口径修正）
- 文档：清单 D10/§CS Round 171、README §142、update-record §167；R169 口径修正见 README §140/plan §165/CS Round 169/D10/E4/HEADER。

## 5. 下一批
- **D16**：仅入口明确且一轮可闭环时做（装备碎片来源：重复装备→碎片转化/锻造重复处理；或 3655 拓印）→ **D15** 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无客户端入口）。
