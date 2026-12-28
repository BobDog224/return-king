# D11a/D11b/D12 证据（Round 69，2026-12-28；Round 71 拆分 D11a/D11b）：英雄经验自动升级 UI 对照 + 技能升级弹窗定位

## 1. D11a 英雄经验自动升级——实机 before/after（✅）

> Round 71 口径纠正：本轮实机证据仅覆盖“打野经验→自动升级→英雄面板刷新”。`HeroLevelUp 248/6007` 材料升级与 `AddHeroExp 2897` 手动入口**未实机**（仅后台+单测，本地无经验道具、面板无手动入口），单列为 **D11b ⚠️**，不以单测冒充实机。
- 环境：默认配置；服务端为 Round 68 之后默认进程；12:26 客户端在英雄面板（`Menu_HeroListN`）。
- **before（图 226/r624）**：英雄面板显示 **曹操 25 级（0/300）、孙武 25 级、腓力四世 20 级**；曹操 领兵 10000、武力 185.00(+1.46)、守备 203.50(+1.61)、谋略 166.50(+1.83)、摧城 92.50(+1.55)。（对应 Round 68 hunt#1 后存档 25/25/20。）
- 第二次打野（先 `Set-Content server\data\hunt_state.json '{}'` 复活怪物；因客户端已收到 1415 删除，需触发 `UpdatePlayerView`：拖动地图 (1400,500→1250,430) → 服务端 `12:26:49 S2C 994 (3544B) WorldEntityNtf(full=53)` + `1415 (282B)` 重新渲染怪物；点怪 (900,400) 打开详情 → 点攻击 (1150,170) → `12:27:21 1326→1327`、`Menu_MarchFloat` → 出征 (1620,1000) → 确定出征 (719,809)（`PopupBox_MarchConfirm`）→ 强行出征 (718,794)（`PopupBox_Common2_h` 需等待出现后再点，本轮 12:27:40 才弹出）→ 舰船提醒（r632）→ 坚持出征 (718,794)）。
  - `12:28:03.911 CSHeader type=1182` → `12:28:03.913 HeroMarch START(1182) march=9700773909111 target=9100000001 conf=211 cost=12s arriveAt=1798432095911 heroes=[14, 18, 16] power=20019` → `S2C 1183 (36 bytes) march-started(in 12s)`；
  - `12:28:15.928 tick: march 9700773909111 arrived target=9100000001 won=True heroes=[14, 18, 16] exp=600 items={2020: 500, 2021: 500, 7003: 30} first=True copper=3000`；
  - 客户端 `12:28:05.095 Close PopupBox_Common2_h`、`12:28:05.110 Close Menu_MarchFloat`；`12:28:19.180 Open PopupBox_GetItem2`（奖励弹窗，到达后 ~3s）→ 确认 (955,820) → `12:28:27.029 Close PopupBox_GetItem2`。
- **after（图 227/r635）**：重新打开英雄面板（点世界底栏「英雄」(1211,1008)，`12:28:31 Open stack UI Menu_HeroListN`）：**曹操 27 级（0/300）、孙武 27 级、腓力四世 22 级**；曹操 领兵 **10800**（10000→10800）、武力 **195.00**、守备 **214.50**、谋略 **175.50**、摧城 **97.50**；技能“对酒当歌”谋略加成显示 630.00%。
- 存档：`heroes 14:(27,0) 18:(27,0) 16:(22,0)`；`items 2020=2700, 2021=2700, 7003=135`；`coins['2']=225805`（+3000）。
- 结论：打野经验（+600/次）→ 英雄自动升级 → 英雄面板等级/经验条/领兵/四维同步变化，**D11a 实机闭环 ✅**（D11b 材料/手动入口见清单，⚠️ 仅单测）；英雄面板没有手动“升级”按钮（经验满自动升级）。`HeroLevelUp 248/6007`（材料升级）后台+单测保留；本地 `ItemConfData` 无经验道具，未在面板发现手动入口 → 记为仅单测/未实机。

## 2. D12 技能等级升级——弹窗定位（⚠️ 未通）
- 英雄面板（曹操 27 级）点技能图标“对酒当歌”（actual≈(1228,961)）→ `12:28:48.995 Open stack UI, UIName: PopupBox_HeroSkillLevelUp`（图 228/r636）。
- 页面内容：标题“技能/曹操”；技能位：对酒当歌（主将技，已选金环）、天下归心（1）、`+`（带红点）、锁；所选技能“对酒当歌”：怒气消耗 400.0、描述“（主将技）回复我军兵力（回复率：630.00%，谋略加成），提升我军全体20.00%（谋略加成）武力与谋略，持续15秒。进入战斗时，立即获得200初始怒气。”；右下角圆形箭头图标。
- 尝试：滑动右侧说明区（1500,750→1500,300）无变化；点圆形箭头图标 (1695,416) 无变化、无 1024/1025 C2S、无新弹窗。页面内未见“升级”按钮 → 升级入口仍待定位。`PopupBox_HeroSkillLevelUp` 脚本未在现有 mem7 dump（弹窗当时未加载），后续需在打开该弹窗时抓新内存 dump 反汇编。
- 结论：D12 仍 ⚠️（仅单测 1→2 级扣 10 技能点+5000 铜钱；实机升级未通）。

## 3. 证据图
- 226 `docs/screenshots/226-d11-hero-panel-before-hunt2-cao25-sun25-philip20.png`
- 227 `docs/screenshots/227-d11-hero-panel-after-hunt2-cao27-sun27-philip22.png`
- 228 `docs/screenshots/228-d12-hero-skill-levelup-popup-cao-cao.png`

## 4. Round 71：D11a / D11b 拆分口径
- **D11a（经验自动升级）✅**：证据=§1（图 226/227、日志 `exp=600`、存档 heroes 27/27/22、面板等级/领兵/四维变化）。
- **D11b（材料/经验道具手动升级：HeroLevelUp 248/6007→249/6008、AddHeroExp 2897→2898）⚠️**：仅后台实现+单测；本地 `ItemConfData` 无经验道具；英雄面板未见手动“升级”按钮/材料升级入口 → 无客户端入口实机证据；需继续定位官方入口/道具来源，或确认此版本仅自动升级。

## Round 85（2026-12-28）：D12 技能管理界面 refreshTime nil 修复（1743→1744）+ 升级弹窗脚本定位（mem11/mem12）

- **技能管理界面报错与修复**：主城底栏“技能”打开 `Menu_HeroSkillListN`（15:09:14）→ logcat `HeroSkillData.lua.bytes:73: attempt to perform arithmetic on a nil value (local 'refreshTime')`（`Menu_HeroSkillListN.lua:196 OnCreate`；图 275/r964）。根因：客户端登录时发 **1743 `SacredExchangeSkillOpenSkillId_C2S`**（15:02:01 seq=5 body=0），服务端 generic-empty 回 1744（21B）→ `heroSkillData.advanceSkillNetInfo` 无 `resetTimestamp`/`skillInfo`，`CheckAdvanceSkillNetInfo` 里 `resetTimestamp - serverUTCTs` 报错。实现 1743→1744（cs_player.pb `SacredExchangeSkillOpenSkillId_S2C_Msg{2: repeated SacredExchangeSkillInfo skillInfo, 3: int64 resetTimestamp}`）：`skillInfo` 空（圣物兑换技能活动未开放，自建边界）、`resetTimestamp = now + 7d`（自建）。
- **实机验证**：15:12:08 登录 `1743 seq=5` → `SacredExchangeSkillOpenSkillId(1743) -> 1744 resetTimestamp=1799046728 (skillInfo empty)`，S2C 1744 **27 bytes**（此前 21B generic-empty）；15:12:57 `Open stack UI, UIName: Menu_HeroSkillListN`，**无 Lua 报错**（图 276/r965）。
- **技能管理界面**：已获得 14 技能（避芒击惰/恩泽庇护/毁灭的预示/军神赠礼/炼天之火/灵光乍现…）、类型/概率/可装配/简述列、搜索/筛选、右侧技能卡与描述、“查看”（图 276/r965）。点“查看” → `Menu_HeroSkillDetail`（图 277/r966）；“+” → `Popubox_HeroSkillStage` 升阶弹窗（进阶；D4 已 ✅；图 278/r967）。
- **升级弹窗脚本（mem11，base 0x30b0c000000；弹窗打开时 dump）**：
  - `PopupBox_HeroSkillLevelUp.InitTeamplateBox`（0x30b18706500）：`m_BtnR` → `OnClickLevelUpBtn`（0x30b18707780）：`enough==false` → `JumpUtil.JumpHeroSkillResolve`；否则播 `Play_ui_hero_skill_upgrade`、`GetHeroSkillSlot` → `HeroUtil.CheckStrengThen(heroId, cb)` → `allSkillItem[selctIndex]:OnLevelUpClick()`。
  - `HeroUtil.RequestHeroSkillLevelUp`（0x30b0ca51380 L194-249）：校验 `NewbieBuff NBT_OnekeyLvUpSkill`、`GetSkillNetInfo.level`、`GetHeroPrelvBySkillId`、`skillPoints`；随后 `OpenStrengThen` → `Net.RequestHeroSkillLevelUp`（HeroNet L87-95：`Req_HeroSkillLevelUp_A2S {heroId, skillId, consume}`，消息 250/251）。
  - `HeroSkillUtil.GetHeroSkillLevelUpCost`（L370-398）：按 `GetHeroSkillQualityCfg(skillQuality).lvNeedSkillPoints` 差值；`HeroNet.Req_HeroLvUpSkill_A2S {heroId, skillId, oneKeyLv}`（1024/1025 `HeroLvUpSkill`，服务端已实现+单测）。
  - `RefreshUI`（0x30b18706f00）：`m_BtnR:SetVisible(not <GetSkillLevelInMax(...) 返回/默认 true>)`；当前 `PopupBox_HeroSkillLevelUp`（图 228/r636、r962）未见升级按钮/费用文本 → 条件未满足，`GetSkillLevelInMax`/`GetSkillStatus` 所需字段或数据仍待定位。
- **mem12**（base 0x20f16000000；技能管理/详情/升阶弹窗打开时 dump）：新增 `Menu_HeroSkillListN`（80 protos，按钮 `m_BtnView`/`m_BtnLearning`/`m_BtnReplace`/`m_BtnReset`/`m_BtnRefresh`，无等级升级按钮）、`Popubox_HeroSkillStage`（22 protos）、`Pan_HeroSkillItemL/S` 等；`Menu_HeroSkillDetail`（38 protos，`m_BtnStar2`/`OnClickOnClickStage`/`m_BtnRefresh`）。
- **结论**：D12 仍 ⚠️——技能管理/详情/升阶界面已通，**技能等级升级按钮仍未显示/未定位**；后台 1024/1025 与单测保留。新增单测 `test_sacred_exchange_skill_open_1743_replies_reset_timestamp`（118 项全绿）。
