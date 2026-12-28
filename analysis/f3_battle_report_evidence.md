# F3 / G5 证据（Round 73，2026-12-28）：战报详情“详情对比”真实 UI 打通（846→847 + BattleReportDetailNtf 1471）

## 1. 研究过程（客户端脚本 + 实机请求）
- 客户端 `MailDataCenter.lua`（mem8，base=0x4885c000000）：`GetBattleDetailReport`（0x4885f9fd480 L986-1011）用 `m_CurSubReportId`/`m_CurSubReportSimpleKey` → `RequestGetBattleReport`（0x4885f9fd500）→ 发 `Req_GetBattleReportDetail_A2S`（846）；`m_UseNewDetailMsg` 控制新消息 `Req_GetBattleReportDetailNew_A2S`（2782）；`_OnBattleReportDetailNtf`（0x4885f9fbb00 L85-122）处理 `BattleReportDetailNtf(1471)`：校验 `key.subReportId == m_CurSubReportId`、`m_BattleDetailInfo.leftSide/rightSide` 来自 `subReport.leftSide/rightSide`（repeated BattleReportTeamPerformance），`hasMore` 时请求下一包；`partId` 客户端忽略。
- 协议 ID（`analysis/hunt_msg_ids.py` 对齐 1.28）：`GetBattleReportDetail=846/847`、`GetBattleReportDetailNew=2782/2783`、`BattleReportDetailNtf=1471`、`GetBattleReport=428/429`、`GetBattleReportV2=1225/1226`。
- 旧实现：846 走 generic-empty 回 `847 (21B, generic-empty)` → 客户端 `MailDataCenter reply 'RequestGetBattleReport' error! ---curIndex>>>0---total>>>1`，无 UI（Round 28 “按钮无响应”的原因）。

## 2. 实机点击“详情对比”的请求（修复前取证）
- 12:55:13：`CSHeader type=846 body=8 0a06180108012000` → `BattleSubReportSimpleKey{1:zoneId=1, 3:subReportId=1, 4:gmCopyOnline=false}`；同时 `727`（含 `m_BtnDetail` 的客户端点击上报，body 43B）。
- 修复前：`846` → `847 generic-empty` → 客户端报错、无 UI；`BattleReportDetailNtf` 未推。

## 3. 服务端实现（`player_data.py` + `game_logic.py`）
- `player_data.build_battle_report_detail(p, sub_report_id, zone_id)`：
  - `s2c_old`（847）：`{1:key(zoneId,subReportId,gmCopyOnline=false), 3:totalPartNum=1, 4:PlayerBattleReportStatistic(我方), 5:PlayerBattleReportStatistic(敌方)}`；
  - `s2c_new`（2783）：`{1:key, 2:totalPartNum=1, 3:nowPullPartNum=1, 4:stat, 5:stat}`；
  - `ntf`（1471）：`{1:key, 2:subReport{1:leftSide[], 2:rightSide[]}, 3:partId=0, 4:hasMore=false}`；`BattleReportTeamPerformance{1:soldierResults{id,join,kill,die,serious,minor,left}, 3:heroInfo{3:mainHero, 4:heros[], 5:normalDamage[], 6:realDamage[]}, 4:profiles, 9:uid, 11:battleTimeMs}`；**两端都显式带 heroInfo**（敌方空 message，否则 `Pan_MailBattleAssemblyDetail_P1.lua:163` 读 heroInfo nil 报错、整页停留占位）。
  - 数据来源=战报邮件 1002 的模拟战斗（self_total/enemy_total）：我方 1500 精锐剑士 join1500/kill560(敌阵亡)/die61/serious56/minor57/left1326；敌方 1600 join1600/kill61/die560/serious520/minor520/left0；我方 3 英雄取 `player.heroes` 前 3（14/18/16，均 30 级，star=5）；每英雄伤害为沙盒自建分配：总伤 30000 / 普攻 22000 / 武力技能 8000 / 谋略技能 2000 / 真实 0 / 治疗 0（非真实回合回放，待战斗模拟器输出逐英雄统计后替换）。
- `game_logic`：`t in (846, 2782)` → 解析 key（`zoneId=1`, `subReportId=1`）→ 回 `847`（或 `2783`）+ 推送 `BattleReportDetailNtf(1471)`；日志 `GetBattleReportDetail c2s=846 key{...} -> S2C 847 + BattleReportDetailNtf(1471)`。
- 单测：新增 `server/tests/test_battle_report_detail.py` 2 项：846→[847,1471]（key 回显、totalPartNum=1、我方/敌方统计 7 字段、1471 leftSide/rightSide 各 1、soldierResults/英雄 uid、hasMore=false、subReportId=3 回显）；2782→[2783,1471]（totalPartNum/nowPullPartNum/统计）。**共 114 项全绿**。

## 4. 实机结果（默认配置；12:57/13:01 重启服务端+客户端）
- 邮件（战争页签）→ 点战报卡 → 点“详情对比”(actual≈(1759,453))：
  - 12:58:18.939 `CSHeader 846 body=8 0a06200008011801` → `GetBattleReportDetail c2s=846 key{zoneId=1,subReportId=1} -> S2C 847 + BattleReportDetailNtf(1471)`；回 `847 (84 bytes)`、`1471 (197 bytes)`；
  - 客户端：`Open stack UI, UIName: PopupBox_MailBattleAssemblyDetail`（首次 UI 打开，但 heroInfo 缺失 → `Pan_MailBattleAssemblyDetail_P1.lua:163 attempt to index a nil value (field 'heroInfo')`，页面为模板占位 r701）。
  - 补 heroInfo（仅我方）后 13:00:30：`847 (84B)`、`1471 (355B)`；仍报错（敌方 heroInfo 缺失）。
  - 两端均带 heroInfo 后 13:02:18：`847 (84B)`、`1471 (357B)`；客户端 `Open stack UI, UIName: PopupBox_MailBattleAssemblyDetail`，**无 heroInfo Lua 报错**。
- **界面（r703/图 239）**：标题“详情对比”；双方条：领主（1500 精锐剑士）vs 资源地守军·一队（1600）、战斗时长 00:00:42；页签 英雄配置/技能详情/数据统计/部队加成；“英雄配置”显示 **3 张真实英雄卡：孙武 30 级 / 孙武 30 级 / 曹操 30 级**（我方 14/18/16），敌方 3 格“无英雄”。
- **数据统计页签（r704/图 240）**：出手顺位 孙武/孙武/曹操 vs 无英雄×3；总伤害 30000/30000/30000；普攻总伤害 22000；真实伤害 0；武力技能总伤害 8000；谋略技能总伤害 2000；总治疗 0；控制效果（沉默）0。→ 我们的 `HeroStatistic4Report` 真实渲染。
- 技能详情/部队加成页签：未逐项截图验收（无 Lua 报错）。

## 5. 结论与残留
- **已实机**：战报详情“详情对比”按钮 → 846 请求 → 847+1471 应答 → 客户端打开 `PopupBox_MailBattleAssemblyDetail`；英雄配置显示 3 张真实英雄卡（孙武/孙武/曹操 30 级）；数据统计页显示我方英雄统计、敌方无英雄；无 `heroInfo` Lua 报错。F3 由 ❌→⚠️（详情 UI 打开+英雄配置/数据统计已通）。
- **残留**：① 客户端日志仍打印 `MailDataCenter reply 'RequestGetBattleReport' error! ---curIndex>>>0---total>>>1`（虽然后续 1471 正常处理并打开 UI；疑似 847 的 `errorCode`/`totalPartNum` 判定口径：`m_CurIndexPackage(0) vs totalPartNum(1)`；可尝试 totalPartNum=2 或 pageSize 调整验证，待查）；② 技能详情/部队加成页签未验收；③ 伤害数值为沙盒自建分配（总伤 30000/普攻 22000/武力 8000/谋略 2000），非真实回合回放统计，待接入战斗模拟器逐英雄/技能输出；④ `BattleReportMvp`/`BattleReportHeroInfo` 用于概览的“城池英雄未驻防”仍占位；兵力曲线/多子报告/`GetBattleReportV2(1225)`/观战未做；⑤ G5 仍 ⚠️（真实战斗/CSBattleResult/回放/多队未接，本页基于模拟战斗数据）。
- 证据图：239 `docs/screenshots/239-f3-battle-detail-hero-config-real-heroes.png`（r703）、240 `docs/screenshots/240-f3-battle-detail-data-stats.png`（r704）。
