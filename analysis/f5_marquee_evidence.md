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
