# Round 152（2026-12-29）：D10 复刻日历/奖池推荐——热更表补齐复刻时间线 4 个缺失池（411/413/511/513）→ 奖池推荐 `lotteryCfg nil` 修复、`PopupBox_LotteryPoster` 打开

## 0. 结论

- **复刻日历配置链查明**：`PopupBox_ReplicaCalendar`（招募页左下「复刻日历」）由官方 `RecruitTimeLinePreview.pbin` 驱动：
  - row1 绝对档期（2023-5-6 11:00~5-18 23:59，界面显示 05月06日~05月18日）f3 = packed `ff0380048104` → **[511, 512, 513]**；
  - row2 相对档期（f6=12h、f7=48h，界面 12月30日 02:14~01月01日 02:14）f3 = packed `9b039c039d03` → **[411, 412, 413]**。
  - 对应官方 `HeroRecruitGeneralPool`（65535）行：**411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、512 决胜千里、513 照夜明玉**（均 type 4 复刻/自选类）。
- **根因**：1379 热更表（R148 后 138 行）只含 412/512，缺 **411/413/511/513** → 点这些卡的「奖池推荐」（`Menu_HeroLotteryReward`）按 poolId 查 `HeroRecruitGeneralPool` 配置为空 → `Menu_HeroLotteryReward.lua:229: attempt to index a nil value (local 'lotteryCfg')`（r2417/r2418 时界面直接回落，15:17:40）。
- **修复（R152）**：`analysis/r152_build_hotfix_pool.py` 把官方 65535 的原始 4 行（411/413/511/513）并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（138→**142 行**；原行不动；备份 `analysis/r152_HeroRecruitGeneralPool_replace.r151.bak`）。冷启动登录 1379 推 **79,914B**；设备覆盖文件 md5 `99a5b0dcad0a355ff99f5505d3d7756d` = 本地表。
- **实机（图 698–701）**：
  - 复刻日历 `PopupBox_ReplicaCalendar` 打开：两档日期、每档 3 张复刻卡（每卡「奖池预览」「奖池推荐」按钮，r2416）。
  - 修复前（138 行）：点「奖池预览」→ 客户端发 **1338 GetHeroRecruitPoolPreview {1:511}** → 服务端 1337 `pool-preview 511`（461B）→ `奖池预览` 界面正常打开（r2419：英雄/技能页签、概率详情、显示传奇秘宝激活状态、筛选、凯撒/项楚/贞德/花木兰/康斯坦丁/弗里德里希…）；点「奖池推荐」→ `Menu_HeroLotteryReward` 报 `lotteryCfg nil`（15:17:40）。
  - 修复后（142 行，冷启动 15:20:35 → 15:45:39 重开招募）：点「奖池推荐」（卡1，≈(490,800)）→ **`PopupBox_LotteryPoster` 打开**（15:45:55；r2424/r2425/r2426），无 `lotteryCfg nil` 报错；界面为海报轮播（左右箭头、底部 3 个页码点、「分享/全屏」图标、右上 X），当前画面整体偏暗/模糊（疑似海报图资源缺失或未加载；logcat 未捕获资源缺失日志，**待核实** ⚠️）。
  - 关闭顺序实测：`PopupBox_LotteryPoster` → `PopupBox_ReplicaCalendar` → `Menu_HeroLotteryMain_UGUI`（15:58:43/45/48），回主城（r2427）。
- **边界/未完成 ⚠️**：
  - `PopupBox_LotteryPoster` 海报内容偏暗/模糊（图像资源或加载待核实）；未做海报内容/推荐英雄的文案核对。
  - 复刻池卡片的「复刻池抽卡/选池」流程未做（本轮仅验证 奖池预览 + 奖池推荐 入口打开）；`RecruitTimeLineControl` 只含 24 条（含 512/414，不含 511/413/411——官方如此）；复刻池 511/513 等是否可实际招募需进一步确认（官方 `HeroRecruitGeneralPool` 行已补齐，但 1288 当前只下发 46 条英雄池；复刻卡点击本身未触发 C2S）。
  - 官方 `RecruitTimeLinePreview` 为静态本地表（APK 内，未经热更）；复刻日历日期随本地表 + 服务端时间偏移显示。
  - 无存档改动：本轮未注入玩家存档（保持干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms）。
- **单测（187→188 OK）**：`Round152ReplicaCalendarPoolTests`（热更表 142 行；6 个复刻池 id 均在表内且 type=4、名称=争锋集结1/四海月明/机算无遗/争锋集结2/决胜千里/照夜明玉；R148 的 10001–10019/500/26 心愿池代表行仍保留）。`Round148WeaponEquipPoolTests` 行数断言 138→142。

## 1. 证据

- 截图 `docs/screenshots/` **698–701**：698 复刻日历弹窗（两档 3 卡，r2416）、699 奖池预览（1338→1337 pool 511，r2419）、700 `PopupBox_LotteryPoster`（修复后，r2426）、701 干净主城（r2427）。
- 日志：`analysis/r152_replica_calendar_live_log.txt`（10 行：1338→1337 pool-preview 511、1379 79,914B、1287/1288 等）、`analysis/r152_replica_calendar_live_logcat.txt`（10 行：15:58 关闭 LotteryPoster/ReplicaCalendar/招募页；15:45 打开行被 logcat 环形缓冲冲刷，以当时 logcat 输出+截图+服务端日志为准）。
- 数据/脚本：`analysis/r152_build_hotfix_pool.py`、`analysis/r152_HeroRecruitGeneralPool_replace.r151.bak`、`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（142 行）；文档 `analysis/r152_update_docs.py`。

## 2. 下一批

D10 续：核实 `PopupBox_LotteryPoster` 内容（海报图资源/推荐数据）、复刻卡选池/复刻抽卡流程；→ D17 剩余（1948/2936/1219/1905/1346、5999 teamType）→ D13 1031/244/490 入口 → D15 后续（天赋核心 841/843、重置 839、觉醒 5294+、第二装配槽）→ D16 仅在入口线索明确时续做（3620 EquipArms 等）。
