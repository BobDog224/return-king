# Round 158（2026-12-29）：D10 奖池推荐海报第 2/3 页视频补齐并实机验证（三页均可播）

## 0. 结论（实机闭环 ✅，仅设备 IFS 修复，无代码/存档改动）

- **目标**：续 R157——`PopupBox_LotteryPoster` 第 1 页视频（`heroCompose_57.mp4`）已可播，补齐第 2/3 页并验证全部可播。
- **第 2 页**（右箭头 (1798,545) 切页；底部 3 个页码点第 2 个高亮；标题“运昌隆!”）：**播放键位于 ≈(1245,594)**（与第 1 页 ≈(1157,758) 不同）；点击 → `Menu_HeroLotteryVideo` 请求 **`story_05/heroCompose_59.mp4`**（logcat：`video GetFullUrl can't find , story_05/heroCompose_59.mp4`、`story_05/heroCompose_59_low.mp4` 等；17:41:38）。本地 `analysis/puffer/dynamic/puffer0/video/story_05/heroCompose_59.mp4`（3,493,578B）存在。
- **第 3 页**（右箭头再切；第 3 个页码点高亮；标题“欢迎来到重返帝国测试服！祝各位领主武运昌隆”）：**播放键位于 ≈(1108,562)**；点击 → 请求 **`story_05/heroCompose_60.mp4`**（logcat：`video GetFullUrl can't find , story_05/heroCompose_60.mp4`；17:42:12）。本地 `story_05/heroCompose_60.mp4`（2,419,329B）存在。
- **修复（设备 IFS，同 R148/R157 补推模式）**：
  1. 本地 `puffer0/video/story_05/` 共 3 个视频：`heroCompose_58.mp4`（3,363,794B）、`heroCompose_59.mp4`（3,493,578B）、`heroCompose_60.mp4`（2,419,329B），合计 9,276,701B → `adb push` 到设备 `/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/video/story_05/`；`chown -R u0_a51:u0_a51`、`chmod -R a+rX`。
  2. 删除设备 `res/MainResIndexCache.txt` → **冷启动客户端**（17:42:37 Dir/Login 序列，17:43:52 检查）：索引重建为 **2,453,471B**，`grep -c 'story_05/heroCompose' = 3`（含 58/59/60）。
- **实机验证（图 715–719）**：
  - **第 2 页**：冷启动后 17:44:29 点播放（r2463）→ `Open stack UI, UIName: Menu_HeroLotteryVideo`；缺失日志**仅 `story_05/heroCompose_59_low.mp4`**（正常：本地无 low 版）→ **视频播放成功**（r2463：男角色 CG 过场 + 底部“点击屏幕继续”）。点继续 (960,540) 后 17:44:44 `Open stack UI, UIName: Menu_HeroListN`（英雄详情；后见廉颇详情 r2466a）。
  - **第 3 页**：17:47:27 切到第 3 页（r2469，第 3 点高亮、标题可见）；17:47:32 点播放 → `Open stack UI, UIName: Menu_HeroLotteryVideo`；缺失日志**仅 `story_05/heroCompose_60_low.mp4`（×3）**，**无 `story_05/heroCompose_60.mp4` 缺失** → **视频播放成功**（r2470：角色举剑 CG + “点击屏幕继续”）。17:47:44 点继续 → `Open stack UI, UIName: Menu_HeroListN`，显示 **秦良玉**英雄详情（r2471a）——第 3 页视频的继续跳转是秦良玉英雄页。
  - 关闭：`Menu_HeroListN`（17:47:55）→ `PopupBox_LotteryPoster`（17:47:58）→ `PopupBox_ReplicaCalendar`（17:48:01）→ `Menu_HeroLotteryMain_UGUI`（17:48:05）→ 干净主城（r2471，17:48:08）。
- **边界 ⚠️**：`_low.mp4`（低码率版）本地 puffer 无对应文件 → 仍缺（高码率正常播放，不影响功能）；`story_05/heroCompose_58.mp4` 已随目录推送但本轮未触发请求；设备侧修复**不在仓库镜像**（换设备/重置模拟器需重做：push `res/main/video/story_05/`（及 R157 的 `heroCompose_57.mp4`）→ 删 `MainResIndexCache.txt` → 冷启动）；`heroLottery_new_low.mp4`（招募页背景 low）仍缺；复刻日历卡片本体不可点（R155 结论）。

## 1. 本轮改动 / 测试

- **无代码改动**（仅设备资源与存档外操作）；测试保持 **194 OK**（工作区与镜像）。
- 证据文件：`analysis/r158_poster_pages_evidence.md`（本文件）、`analysis/r158_poster_pages_live_log.txt`（51 行：17:40–17:49 server.log 关键业务行，含 17:42:37–17:43 冷启动登录、1288/1379/682 下发）、`analysis/r158_poster_pages_live_logcat.txt`（4 行：17:47:55–17:48:05 关闭栈；关键缺失/播放/打开行以当时工具输出+截图为准，已写入本文件 §0/§2）。
- 历史背景：R157 已推第 1 页视频 `heroCompose_57.mp4`；R152 修复复刻日历 6 卡/奖池预览/奖池推荐入口；R155 确认卡片本体不可点；R156 补 `proto_HeroSkill.category(5)`。

## 2. 实机日志摘录（当时 logcat/server.log 输出）

| 时间 | 事件 |
|---|---|
| 17:41:38 | `PopupBox_LotteryPoster` 第 2 页点播放 → `Open stack UI, UIName: Menu_HeroLotteryVideo`；`video GetFullUrl can't find , story_05/heroCompose_59.mp4`、`…_low.mp4`（本地无该目录/文件） |
| 17:42:12 | 第 3 页点播放 → `Open stack UI, UIName: Menu_HeroLotteryVideo`；`video GetFullUrl can't find , story_05/heroCompose_60.mp4`、`…_low.mp4` |
| 17:42:37–17:43:52 | 推 `story_05` + 删 `MainResIndexCache.txt` + **冷启动**；索引重建 2,453,471B，`grep -c story_05/heroCompose = 3` |
| 17:44:29 | 冷启动后第 2 页点播放 → `Open stack UI, UIName: Menu_HeroLotteryVideo`；仅 `story_05/heroCompose_59_low.mp4` 缺失 → **视频播放**（r2463） |
| 17:44:44 | 第 2 页视频点继续 → `Open stack UI, UIName: Menu_HeroListN`（之后截图 r2466a 为廉颇详情） |
| 17:46:12 / 17:46:32 | 误触：`Close stack UI Menu_HeroListN` → 主城点 (1816,1000) 再次 `Open stack UI Menu_HeroListN`（非招募页）|
| 17:47:09 | keyevent 4 → `Close stack UI, UIName: Menu_HeroListN`，露出下层 `PopupBox_LotteryPoster` 第 2 页（r2468，“运昌隆!”、第 2 点高亮） |
| 17:47:27 | 点右箭头 → 第 3 页（r2469：“欢迎来到重返帝国测试服！祝各位领主武运昌隆”，第 3 点高亮） |
| 17:47:32 | 点 (1108,562) 播放 → `Open stack UI, UIName: Menu_HeroLotteryVideo`；仅 `story_05/heroCompose_60_low.mp4` 缺失（×3）→ **视频播放**（r2470） |
| 17:47:44 | 点 (960,540) 继续 → `Open stack UI, UIName: Menu_HeroListN`，秦良玉英雄详情（r2471a） |
| 17:47:55–17:48:05 | keyevent 4 ×4 依次关闭 HeroListN → LotteryPoster → ReplicaCalendar → HeroLotteryMain → 主城（r2471） |

## 3. 存档 / 干净态

- 存档未改，核对干净：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / 无 talents / 无 hero_arms / 无 talent_cores / 无 weaponRecruit**；200063/200060 均 Lv1 阶1；`wish_season.json=10087`。
- 期间 server.log 仅登录/下发与常规心跳，无 1018/1213/841/843 等业务写请求（本轮为设备资源验证，未触达服务端业务）。

## 4. 下一批

D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 复刻选池线索/第 2 页英雄详情归属确认 → D13 入口若出现线索（1031/244/490 保持单测+⚠️）→ D17 实机入口 → D16 仅入口线索明确时（`Menu_SelectHeroEquip` → 3620 `EquipArms`）。
