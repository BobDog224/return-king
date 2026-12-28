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


## 6. Round 75（2026-12-28）：英雄重复/缺失修复 + reply error 清除 + 四页签验收

### 6.1 监督验收指出的数据错误
- 图 239/240 三格显示“孙武/孙武/曹操”，而存档前三英雄是 14 孙武、18 曹操、16 腓力四世 → 腓力四世被挤掉、孙武重复。
- 根因：`player_data._battle_side_performance` 里 `heroInfo = mainHero(entries[0]) + heros(全部 entries)`；客户端按“mainHero + heros 前两项”渲染 3 格 → entries[0] 重复。
- 修复：`heros = entries[1:]`（不含 mainHero）；`normalDamage/realDamage` 仍按展示 3 人给 3 项（沙盒自建分配，非真实回合回放）。

### 6.2 reply error 根因与修复
- 反汇编 `MailDataCenter.lua`（mem8，base=0x4885c000000）：
  - `GetBattleDetailReport`（0x4885f9fd480）记录 `m_CurSubReportId`，发 846（`Req_GetBattleReportDetail_A2S`）。
  - `_OnBattleReportDetailNtf`（0x4885f9fbb00 L89-92）：每收到一包 1471，`m_CurIndexPackage = m_CurIndexPackage + 1`。
  - `RequestGetBattleReport`（0x4885f9fd500）：回包后 `if m_CurIndexPackage ~= totalPartNum then verbaLog.Error("reply 'RequestGetBattleReport' error! ---curIndex>>>%s---total>>>%s")`；`errorCode==127` 时直接返回 255。
- 此前服务端先回 847、后推 1471：847 回调执行时 `m_CurIndexPackage=0`、`totalPartNum=1` → 打印 error（UI 之后仍由 1471 打开）。
- 修复：`game_logic` 的 `t in (846,2782)` 回复顺序改为 **先 1471（ntf），再 847/2783**。1471 使 `m_CurIndexPackage` 0→1，随后 847 回调校验 `1 == totalPartNum` 通过，不再打印 error。

### 6.3 实机（13:15 重启服务端+客户端；默认配置）
- 服务端：`13:16:53,199 CSHeader type=846 body=8 0a06200008011801` → `13:16:53,200 S2C type=1471 (323 bytes)` → `13:16:53,200 S2C type=847 (84 bytes)`（先 1471 后 847）。
- 客户端 logcat：`13:16:54.428 [MailDataCenter] 'GetBattleDetailReport' index>>>0---zoneId>>>1---subId>>>1` → `13:16:54.461 '_OnBattleReportDetailNtf'>>>false` → `13:16:54.462 Open stack UI, UIName: PopupBox_MailBattleAssemblyDetail`；**无 `reply 'RequestGetBattleReport' error!`**。
- **图 245/r740 英雄配置**：孙武 30 级 / 曹操 30 级 / 腓力四世 30 级（三张不同真实英雄卡，与 `player.heroes` 14/18/16 顺序一致）；敌方“无英雄”×3。
- **图 246/r743 数据统计**：出手顺位 孙武 / 曹操 / 腓力四世 vs 无英雄×3；总伤害 30000×3、普攻总伤害 22000、真实伤害 0、武力技能 8000、谋略技能 2000、总治疗 0、沉默 0；战斗时长 00:00:42。
- **图 247/r741 技能详情**：列头 孙武 / 曹操 / 腓力四世 vs 无英雄×3；技能行为空（未下发 `HeroForBattleReport.skillInfos` / 技能统计）。
- **图 248/r742 部队加成**：显示“队伍加成 / 兵种”行与蓝/红条；兵种名与加成数值空（未下发 `buffers`/兵种名）。
- 单测：`test_battle_report_detail.py` 更新为 [1471,847]/[1471,2783]；heroInfo 断言 mainHero=14、heros=[18,16]（三英雄互不重复）、伤害数组 3 项、敌方 heroInfo 为空 message；**114 项全绿**。

### 6.4 结论与残留
- 已实机：英雄配置/数据统计均为 3 个不同真实英雄（孙武、曹操、腓力四世）；reply error 消失；技能详情/部队加成页签可切换。
- 残留（F3/G5 仍 ⚠️）：技能详情无技能明细、部队加成无兵种名/数值；每英雄伤害仍为相同自建分配（30000/22000/8000/2000，非真实回合回放）；概览 `BattleReportMvp`/“城池英雄未驻防”仍占位；兵力曲线/多子报告/`GetBattleReportV2(1225)`/观战未做。
- 证据图：245–248。

## 7. Round 79（2026-12-28）：技能详情真实技能明细（skillInfos + 每技能统计；伤害自建分配）—— 已实机；部队加成仍空

### 7.1 协议结构（apk_net_pb 核对）
- `HeroForBattleReport{1: HeroForBattle hero, 3: HeroStatistic4Report statistic}`；我们原先的 entry 已按此构造（1=hero、3=stat）。
- `HeroForBattle.skillInfos(5)` = repeated `proto_HeroSkill{1:id, 2:level, 3:stage, ...}` —— 真实已学技能。
- `HeroStatistic4Report.skills(1)` = repeated `HeroSkillStatistic4Report{1:skillId, 2:triggerCnt, 3:controlCnt, 4:damage, 5:cureAmount, ...}`。
- 数据来源：`player.heroes[].skills`（`hero_equipped_skills`，真实：孙武14 [200016,200063]、曹操18 [200065,200008]、腓力四世16 [200064,200060]）；技能等级/阶来自 `player.skills`（proto_HeroSkill 列表，默认 1/1）。

### 7.2 实现（`player_data._battle_side_performance`）
- `heroes` 元组扩展为 `(heroId, level, star, power, skills)`；`build_battle_report_detail` 逐个 hero 取 `hero_equipped_skills(h)` 并传 `skill_meta`（skillId→(level,stage)）。
- 每个英雄：`HeroForBattle` 追加 `proto_HeroSkill{1:id, 2:level, 3:stage}` 到 field 5；`HeroStatistic4Report` 追加 `HeroSkillStatistic4Report{1:skillId, 2:triggerCnt(首技能2/其余1), 3:controlCnt=0, 4:damage}` 到 field 1。
- **自建标注**：技能 ID/等级/发动次数/增益文本来自真实技能与配置；**每技能伤害为自建分配**（总伤 30000：首技能 40%=12000，其余均分 60%=18000；2 技能→12000/18000），非真实回合回放。数据统计页的 30000/22000/8000/2000 仍为沙盒自建分配（与 R73 一致）。
- 单测 `test_battle_report_detail.py` 追加断言：mainHero(HeroForBattle).skillInfos(5) ids == [200016,200063]、level>=1；statistic.skills(1) ids 同、damage == [12000,18000] 且和 30000、triggerCnt == [2,1]。

### 7.3 实机（14:35 重启服务端+客户端；默认配置）
- `14:36:08.931 CSHeader type=846 body=8 0a06200008011801` → 1471（**465 bytes**，R75 为 323）→ 847（84 bytes）；客户端 `_OnBattleReportDetailNtf>>>false` → `PopupBox_MailBattleAssemblyDetail`；无 heroInfo/技能相关 Lua 报错。
- **图 262/r891「技能详情」**：页签列头 孙武/曹操/腓力四世 vs 无英雄×3；**6 个真实技能**：
  - 孙武：**军神赠礼**（发动次数 2；增益效果 技能概率↑、谋略伤害↑）；**灵光乍现**（发动次数 1；跳过准备）
  - 曹操：**避芒击惰**（发动次数 2；武力免伤、伤害提升）；**毁灭的预示**（发动次数 1；**伤害数 18000**）
  - 腓力四世：**胜利的代价**（发动次数 2；主动概率↑）；**炼天之火**（发动次数 1；**伤害数 18000**）
  - 其余 3 格“未学习”。→ 技能名/发动次数/效果文本来自真实技能配置；显示出的 18000 为自建分配值（已标注）。
- **数据统计**（r893，未新归档）：仍为 孙武/曹操/腓力四世 各 30000/22000/0/8000/2000 等（与 R75 图 246 一致，无回归）。
- **部队加成**（图 263/r892）：仍只有“队伍加成 / 兵种”行 + 蓝红条，无兵种名/数值（`buffers`/兵种名未下发）→ 本页仍未闭环。

### 7.4 结论与残留
- 已实机：技能详情页显示 3 个真实英雄的 6 个真实技能（名称/发动次数/增益效果/伤害数），无 Lua 报错。
- 仅单测/自建：每技能伤害分配（12000/18000）为自建；数据统计的每英雄 30000/22000/8000/2000 为沙盒自建；技能等级/阶默认 1。
- 残留（F3/G5 仍 ⚠️）：部队加成数值/兵种名未下发；MVP/兵力曲线/多子报告/`GetBattleReportV2(1225)`/观战未做；伤害非真实回合回放。

## 8. Round 82（2026-12-28）：mem10 抓取 + “部队加成”页签数据源定位（property/buffInfo/armsBuffInfo/buffers；尚未下发）

### 8.1 取证
- 以 `详情对比` 弹窗打开、切到“部队加成”页签时抓 1GB Lua 堆：`analysis/mem10/arena.bin`（base `0x5613e000000`，本地、不提交；`analysis/dump_proto10.py`）。源数 1482（比 mem9 多 16 个）：新增 `UI/Mail/Pan_MailBattleAssemblyDetail_P1/P4.lua.bytes`、`PopupBox_MailBattleAssemblyDetail.lua.bytes`、`Pan_MailBattleResultStatistics`、`Pan_MailBattlePlayerTroopHeroSkillList` 等。
- 注：抓取前的导航曾因误触任务星标发出 `204 GetTaskReward`（服务端未处理 → generic-empty → 客户端弹窗 `protoId: 204 errorCode: 1`，r930）；关弹窗后重新打开邮件→战争→战报→详情对比→部队加成成功（14:49:01.879 `PopupBox_MailBattleAssemblyDetail`）。→ 新缺口：204/205 任务领奖弹窗。（**Round 84 更正**：handler 原本已存在，根因是旧档 `task_status=3, task_reward_status=0` 被误拒 `TASK_NOT_CLAIMABLE`；Round 84 已修并实机通过，见 `analysis/task_reward_evidence.md`。）

### 8.2 “部队加成”数据源（`Pan_MailBattleAssemblyDetail_P4.lua`）
- `_ParseBufferData`（0x5614686a280 L173-210）：对左右两侧取 `heroInfo`（mainHero+heros）→ 解析 `property`（hero.property）、`buffInfo`（`_ParseDataTemplate(heroes,'buffInfo',...,true)` 0x56146868900）、`armsBuffInfo`（0x56146868b00）→ 得 `m_BuffTypeLeft/Right`、`m_BuffSourceLeft/Right`、`m_BuffDataLeft/Right`。
- `_ParseHeroProperty`（0x56146868800 L381-411）：把 `heroInfo.mainHero` + `heros` 合并；对每个英雄取 `hero.id`→`GetDualModeHeroCfg` 得到 `_label`（名字文本），迭代 **`hero.property`（HeroForBattleReport field 4，repeated HeroPropertyForBattle{1:type(HeroAttrType),2:value(float)}）** → `_buffers[prop.type] = {value=prop.value}`。→ 英雄加成数值来自 property。
- `_ParseDataTemplate(heroes,'buffInfo'|'armsBuffInfo',...)`：读 **HeroForBattleReport field 5 buffInfo / field 6 armsBuffInfo（repeated HeroBufferCollectInfo{1:type(GameBufferId),2:value(double),3:modules[]}）**。
- `_buffers`（0x56146868d80 L496-547）：遍历 `type`/`modules`/`srcType`/`value`，按 `BattleReportBuffType`（ResKeywords：`BRBT_PhysicalAttack=1, BRBT_MagicalAttack=2, BRBT_PhysicalDefend=3, BRBT_MagicalDefend=4, BRBT_Hp=5`）归类；`_ParseDataTemplate` 另支持 `buffers`（0x56146868c80）→ 对应 `BattleReportTeamPerformance.buffers(6)`（`BattleReportSoldierTypeBuffer{1:SoldierType type, 2:BattleReportBufferInfo{1:type,2:double value,3:modules}[]}`），疑为“兵种”行。
- 列表行类型（0x56146868700 L213-302）：`GROUP_TYPE_BUFF`（队伍加成/兵种）、`GROUP_TYPE_HERO`、`GROUP_TYPE_SKILL`、`GROUP_TYPE_WEAPON`（装备）等；`m_BuffDataLeft/Right` 即“队伍加成”列表的数据。
- **现状**：服务端目前只下发 soldierResults/heroInfo{mainHero,heros(hero {id,level,star,power,skillInfos}) / statistic}；**未下发** HeroForBattleReport.property(4)、buffInfo(5)、armsBuffInfo(6) 与 BattleReportTeamPerformance.buffers(6) → “部队加成”页只有“队伍加成/兵种”标题与蓝红条、无名称/数值（图 263/r892）。

### 8.3 下一步（Round 83）
- 为“部队加成”补数据（自建规则须逐项标注）：① 由英雄属性/技能生成 `HeroPropertyForBattle`（type=HeroAttrType、value）或 `HeroBufferCollectInfo`（GameBufferId）填充 `buffInfo/armsBuffInfo`；② 由兵种（剑士 101001003 → SoldierType）填充 `buffers{type, [{type:BRBT_*, value}]}` 让“兵种”行显示兵种名与数值；需先确认 HeroAttrType/GameBufferId/SoldierType 枚举值与文本键（`MailBattleBuff*`）。实机复验至“部队加成”出现名称/数值后再标 F3 该页闭环。

## 9. Round 83（2026-12-28）：“部队加成”页签实机显示兵种名 + 五项加成（buffers(6)；自建百分比数值逐项标注）

### 9.1 实现
- `player_data._battle_side_performance` 新增可选 `buffers: [(SoldierType, [(BRBT类型, value)])]`，写入 **`BattleReportTeamPerformance.buffers(6)`**：
  `repeated BattleReportSoldierTypeBuffer{1:SoldierType type, 2:repeated BattleReportBufferInfo{1:BattleReportBuffType type, 2:double value}}`。
- `build_battle_report_detail`：我方 `left_buffers=[(101, [(1,0.05),(2,0.02),(3,0.03),(4,0.02),(5,0.05)])]`；敌方 `right_buffers=[(102, [(1,0.02),(2,0.01),(3,0.02),(4,0.01),(5,0.03)])]`。
  - SoldierType：**101=剑士**（与士兵 id 101001003 前缀一致）、**102=枪兵**（资源地守军·一队）；BRBT：1=武力攻击、2=谋略攻击、3=武力防御、4=谋略防御、5=生命（ResKeywords：BRBT_PhysicalAttack=1/MagicalAttack=2/PhysicalDefend=3/MagicalDefend=4/Hp=5）。
  - **数值为自建规则（非官方战斗回放，逐项标注）**：我方 剑士 武力攻击+5.0%、谋略攻击+2.0%、武力防御+3.0%、谋略防御+2.0%、生命+5.0%；敌方 枪兵 武力攻击+2.0%、谋略攻击+1.0%、武力防御+2.0%、谋略防御+1.0%、生命+3.0%。仅用于渲染“部队加成”页，不代表真实战斗结算加成。
- **百分比格式实机发现**：客户端显示 `value*100` 为百分比——首轮填 5.0/2.0/3.0/2.0/1500.0 显示 +500.0%/+200.0%/+300.0%/+200.0%/+150000.0%（r940，图 270）；改为小数 0.05/0.02/0.03/0.02/0.05 后显示 +5.0%/+2.0%/+3.0%/+2.0%/+5.0%（r942，图 269）。单测 `test_battle_report_detail.py` 断言 left buffers 类型 [1,2,3,4,5]、值 [0.05,0.02,0.03,0.02,0.05]、SoldierType=101；right SoldierType=102、值 [0.02,0.01,0.02,0.01,0.03]。

### 9.2 实机（14:54/14:55 重启服务端+客户端；默认配置）
- `14:55:26.919 846` → 先 `1471 (604 bytes)`（R79 465 → 增加 buffers）后 `847` → `PopupBox_MailBattleAssemblyDetail`；无 Lua 报错（仅既有启动期 TowerOfBabel/CityFlag 与 `_OnBattleReportDetailNtf>>>false`）。
- **图 269/r942「部队加成」**：标题“队伍加成”；**兵种行：剑士（蓝）vs 枪兵（红）**；五行：**武力攻击加成 +5.0% vs +2.0%**、**谋略攻击加成 +2.0% vs +1.0%**、**武力防御加成 +3.0% vs +2.0%**、**谋略防御加成 +2.0% vs +1.0%**、**生命加成 +5.0% vs +3.0%**（每行右侧有展开箭头，未点开）。
- 数据统计/技能详情未回归（同次 1471；r943/r944 本地留档）。
- 单测 **116 项全绿**（断言更新，无新增测试方法）。

### 9.3 残留（F3/G5 仍 ⚠️）
- 部队加成数值为**自建百分比**（非官方战斗回放/非英雄真实属性加成）；仅“队伍加成”组有数据；“英雄加成/技能加成/装备加成”组未下发（`heroInfo` 的 `property/buffInfo/armsBuffInfo`、`weapon` 仍未填）；各行展开箭头未点开验证 buff 来源明细；每技能/英雄伤害与 30000/22000/8000/2000 仍自建；MVP/兵力曲线/多子报告/观战未做。
