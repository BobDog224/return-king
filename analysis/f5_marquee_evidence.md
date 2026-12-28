# F5 跑马灯/系统公告 MarqueeNtf(551) 尝试 — Round 95（2026-12-28）

## 1. 调研
- 协议：`MarqueeNtf(551) {1: repeated MarqueeMsg marqueeMsg, 2: repeated int64 cancelledMarqueeId}`；`MarqueeMsg{1: confId(MarqueeType), 2: DisplayInfo displayInfo, 3: marqueeId, 4: expireMillSec, 5: simpleText, 6: repeatCnt, 7: timeInterval, 8: startMillSec, 9: sendSec}`（`common_marquee.pb`/`cs_marquee.pb`）。
- `MarqueeType`（ResKeywords）：MT_Unknown=0、**MT_GM=1**、MT_MuseumCollection1=2、MT_AllianceCreate=3、MT_MingChengCaptured=4…。
- 客户端 `Module/Marquee/MarqueeDataCenter.lua`（mem15 0x56e13c88d00 L97-134）：`OnMarqueeNtf` 在 `OnLoggedIn` 注册 `MarqueeNtf`；`confId==MT_GM` 时用 `simpleText` 构造 `text`，并取 `repeatCnt→times`、`timeInterval`、`startMillSec/1000→startTime`、`marqueeId`、`type=MarqueeMsgType.GM`；处理前检查 `unlockData:IsUnlock(NFUE_NoticeMarquee)`（**197**，ResKeywords `NFUE_NoticeMarquee=197`）。
- 服务端新增：`_feature_unlock` 的 `WORLD_FEATURE_UNLOCK_IDS` 加 197；`player_data.build_marquee_ntf()` 构造 GM 跑马灯（simpleText“欢迎来到重返帝国测试服！祝各位领主武运昌隆！”，repeatCnt=3、timeInterval=6、startMillSec=now、expire=now+120s）；登录回复在 682 之后追加 `551`（117 bytes）。单测 `test_login_includes_marquee_ntf_and_notice_marquee_unlock`；并更新登录顺序相关测试（含 e2e）→ **123 项全绿**。

## 2. 实机
- 16:10:30 登录：服务端 `S2C type=551 (117 bytes) note=MarqueeNtf(GM marquee...)`；客户端登录正常、无 Lua 报错、无协议不一致弹窗。
- 截屏 a3（+6s）/a4（+10s）与 r1093：城市场景正常，但**顶部/全屏均未见跑马灯横幅或滚动文字**（图 310/a4）。
- 当前结论：**服务端已下发 551 且客户端接受无报错，但 GM 跑马灯在城市场景未显示**（可能仅在 Outside/世界场景显示、或 GM 类型不入普通展示队列、或 UI 条件未满足）；F5 仍未实机闭环。后续：在 Outside 场景验证显示；或改用配置型 MarqueeType（非 GM，走配置表 textKey/displayInfo）；或反汇编 `MarqueeDataCenter` 的展示入队/`AddMarqueeMsg` 条件与 Marquee UI 脚本。

## Round 96（2026-12-28）：跑马灯在 Outside/世界场景显示成功 → F5 ✅

### 1. 关键结论（修正 R95 判断）
- R95 在**城市场景**（City 内景）抓图未见跑马灯；R96 打开 `PopupBox_Video` 并跳过片头后进入 **Outside/世界地图场景**（`[CFDG_HOME] ORIGINAL_SCENE_POST_ENTERED OutsideScene`），跑马灯 HUD 顶部横幅正常显示并滚动文字。
- 因此 **551 并未失效**：`MarqueeNtf(551)` 的公告只在 Outside/世界场景 HUD 展示，城市场景不显示（City 内景无跑马灯横幅层）。F5 由 ❌ 改为 ✅（限 Outside/世界场景）。

### 2. 实现（Round 96 增量）
- `player_data.MARQUEE_RESEND_SEC = 45`：登录后每 45 秒经心跳重发一次 `MarqueeNtf(551)`（GM simpleText 自建欢迎公告；`repeatCnt=3`、`timeInterval=6`、`expireMillSec=now+120s`）。
- 登录时 `state.extras["last_marquee_sec"]=now`；心跳 `183` 的 handler 在已登录且 `now-last>=45` 时追加 `Reply(551, build_marquee_ntf(now), ntf=True, note="MarqueeNtf(periodic GM marquee)")`（紧接 184 之后，seq 帧由服务器按 NTF 规则发送）。
- `NFUE_NoticeMarquee=197` 已在 featureUnlock 中（R95 加入）。

### 3. 实机验证（16:20–16:22，默认配置，重启服务端/客户端）
- 16:20:45 登录；16:20:48 点 (84,933) → `PopupBox_Video`；16:20:53 点右上「点击此处跳过」→ 关闭视频，进入 Outside 场景（“我的城堡”，图 313/r1102）。
- 16:20:54.926 心跳 `183` → 服务端 `S2C type=551 (117 bytes) note=MarqueeNtf(periodic GM marquee)`。
- 16:21:17（z1，图 314）：顶部横幅出现，滚动文字「欢迎来到重返帝国测试服！祝各位领主…」可见；16:21:22（z3，图 315）文字滚动到「重返帝国测试服！祝各位领主武运昌隆！」；16:22:01（r1107，图 316）下一轮 551（16:21:55.008 心跳触发）文字「欢迎来…」从右进入。
- 16:22:02 点击横幅右侧关闭 X（约 1293,147）→ 16:22:04 截图（r1108，图 317）横幅已消失 → **关闭按钮可用**。
- 阶段期间 logcat 无跑马灯相关 Lua 报错。
- 对照：R95 在城市场景 16:10:30 收到 551 后城市场景多张截图（图 310/a4）无横幅；R96 城市场景（r1104）同样无横幅 → 结论为“仅 Outside HUD 显示”。

### 4. 残留/边界
- 仅 Outside/世界场景 HUD 显示；City 内景不显示（按客户端现有 UI 行为，未改客户端）。
- 公告文本为自建 GM simpleText（`MarqueeType.MT_GM=1`）；配置型 `MarqueeType`（`GetMarqueeConfById`/`displayInfo`/`textKey`）未使用、未验证。
- 周期 45s 为重发节奏（自建规则）；关闭按钮只关闭当前展示，下一周期仍会再发。
- 图：314（z1 滚动）、315（z3 文本）、316（r1107 关闭前）、317（r1108 关闭后）；证据 r1106 为文字尚未进入的横幅空框（滚动起始帧）。
