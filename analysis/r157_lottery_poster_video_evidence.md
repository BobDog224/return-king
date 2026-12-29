# Round 157（2026-12-29）：D10 奖池推荐海报——定位为视频海报，补推 `heroCompose_57.mp4` + 重建 `MainResIndexCache` → 实机视频播放成功

## 0. 结论（实机闭环 ✅，设备资源修复）

- **根因（R152/R155 遗留“PopupBox_LotteryPoster 深色模糊”）**：`PopupBox_LotteryPoster` 是**视频海报**（每页 `pan_lotterypostercell*` 含 `btn_n__bofang_001` 播放按钮）；点中央播放键 → 客户端打开 `Menu_HeroLotteryVideo` 并请求 **`heroCompose_57.mp4`**（及 `_low.mp4`；同时尝试 `story_16001/…`、`story_15001/…`、`story_10002/…` 等子目录）。设备 `res/main/video/` 没有该视频 → 多行 `video GetFullUrl can't find , heroCompose_57.mp4`，海报页只能显示深色占位背景（无资源报错栈，故此前未捕获）。
- **修复（仅设备 IFS，不改仓库 APK/Puffer 源；同 R148 资源补推模式）**：
  1. 从本地 `analysis/puffer/dynamic/puffer0/video/heroCompose_57.mp4`（2,712,105 bytes；本地 puffer0/video 共 110 个 heroCompose 视频）`adb push` 到设备 `/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/video/heroCompose_57.mp4`，`chown u0_a51:u0_a51`、`chmod 644`。
  2. 设备 `res/MainResIndexCache.txt`（2,453,308B，17:35 重建）不含新文件 → `adb pull` 备份 `analysis/_r157_MainResIndexCache.bak`，删除设备 `MainResIndexCache.txt`，**冷启动客户端**（17:35:59 登录；17:37:13 检查索引已重建 2,453,342B 且 `grep -c heroCompose_57 = 1`）。
- **实机验证（图 711–714）**：
  - 修复前（17:34:31–17:35:24）：招募页背景视频 `heroLottery_new_low.mp4` 仍缺（正常，不影响）；点奖池推荐 → `PopupBox_LotteryPoster` 深色（r2448）；点播放 → `Open stack UI Menu_HeroLotteryVideo` + `video GetFullUrl can't find , heroCompose_57.mp4`（及 `_low`、各 story_* 子目录）。
  - 冷启动后（17:38:05 招募页背景视频 HEVC 正常解码；17:38:27 复刻日历→奖池推荐→点播放）：**视频播放成功**（r2453：白发角色 CG 过场 + 底部“点击屏幕继续”）；点击继续/播放结束后回到海报轮播（r2454）。
  - 关闭顺序：`Menu_HeroSkillDetail`（误触点到的技能详情）→ `PopupBox_LotteryPoster`（17:39:23）→ `PopupBox_ReplicaCalendar`（17:39:25）→ `Menu_HeroLotteryMain_UGUI`（17:39:28）→ 主城（r2456）。
- **备注**：奖池推荐 3 页对应 511/512/513（r2431 为 3 页码点；本轮验证第 1 页视频 `heroCompose_57.mp4`）；其它页/其它视频按需同样从 `puffer0/video` 补推即可（puffer0/video 110 个 heroCompose 视频本地齐全；`heroLottery_new_low.mp4` 本地无 → 招募页背景视频仍缺，记录 ⚠️）。`heroCompose_57.mp4` 具体归属英雄未核对（视频内容为白发角色 CG；文件来自本地 puffer0 官方资源）。
- 存档未改：保持干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 hero_arms/无 talent_cores/无 weaponRecruit；200063/200060 Lv1 阶1；`wish_season.json=10087`）。

## 1. 边界/未完成

- 设备资源修复不在仓库镜像内（视频与缓存设备侧；备份 `analysis/_r157_MainResIndexCache.bak` 仅本地）；换设备/重置模拟器需重做补推+删除索引+冷启动。
- `heroLottery_new_low.mp4`（招募页背景视频 low 版）本地 puffer 未见 → 仍缺（招募页背景正常显示静态/其它视频，不影响功能）⚠️。
- 奖池推荐第 2/3 页播放的视频未逐一验证（本轮误触返回后未再验证；方法同上：点播放抓 `video GetFullUrl can't find , <name>.mp4` 后从 puffer0/video 补推）。
- D10 复刻选池/复刻抽卡：R155 实机确认复刻日历卡片本体不可点、无 C2S（仍无入口）；D10 剩余项维持。

## 2. 证据

- 截图 `docs/screenshots/` **711–714**：711 修复前海报深色（r2448）、712 **海报视频播放中**（r2453）、713 视频结束后回海报（r2454）、714 干净主城（r2456）。
- 日志：`analysis/r157_lottery_poster_live_log.txt`（4 行：17:34 1288、17:35:59 冷启动 Login_C2S+1379 79914B、17:38:04 1288）、`analysis/r157_lottery_poster_live_logcat.txt`（4 行：17:39:21–28 关闭栈）。关键缺失/播放日志为当时工具输出（已写入本证据 §0）：`video GetFullUrl can't find , heroCompose_57.mp4`（17:34:57、17:35:24）→ 修复后 17:38:36 起播放成功（无缺失日志）。
- 设备侧变更：`res/main/video/heroCompose_57.mp4`（新增，2,712,105B，u0_a51:u0_a51 644）；`res/MainResIndexCache.txt` 删除后重建（2,453,342B）；备份 `analysis/_r157_MainResIndexCache.bak`。

## 3. 下一批

D15 第二装配槽判定源（内存定位）/839/觉醒 → D10 第 2/3 页海报视频核对、复刻选池线索 → D13 入口若出现线索 → D17 实机入口 → D16 仅线索明确时。
