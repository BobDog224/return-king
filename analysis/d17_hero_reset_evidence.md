# D17 英雄重置/技能重置：1333 ResetHero 实机 + 1346 HeroSkillStageReset/1563 GetResetCdTime 实现（Round 110）

> 结论：**D17 部分功能实机 ✅ / 未完成项 ⚠️**
> - **1333 ResetHero 实机 ✅**：英雄简介→重置英雄→`PopupBox_Hero_Reset`→真实 1333 请求（`body=08121001` = heroId=18,useItem=1）；
>   服务端返还养成信物 19018×2、扣 2056 英雄重置券×1、曹操星级 5★→4★、等级 30 保留；写 `heroInfo.resetInfo(23)`；
>   552 清列表标志修复后英雄简介“培养消耗”清空；重登后 4★ 保持（图 379–383）。
> - **1346 HeroSkillStageReset / 1563 GetResetCdTime**：服务端实现 + 单测；1346 实机入口未定位（技能页 ↻ 仅对特定英雄/卸下生效），未取得真实 1346 请求；
> - 未做：无损重置券(2057)实机路径、冷却中的免费/倒计时完整 UI、技能点 100%/80% 返还、装配技能卸载、兵种韬略/金印重置。

## 1. 协议与文本规则

- `1333 ResetHero_C2S {1:heroId, 2:useItem, 3:useNoLoseItem, 4:useSilver}` → `1334 ResetHero_S2C`（空）+ 552。
- `1346 HeroSkillStageReset_C2S {1:skillId}` → `1347`（空）+ 552（客户端 `Req_HeroSkillStageReset_A2S`）；注意不是 `1900 ResetHeroSkill`（该消息在已加载脚本中未见调用）。
- `1563 GetResetCdTime_C2S {1:type, 3:resetCnt}` → `1564 {1:cdTime}`；`HeroResetType`：1=Hero、2=HeroSkill，实机英雄重置传 **type=0**（文本 `08001801` = type=0, resetCnt=1），服务端按非 2 处理为英雄冷却。
- `1040 ResetHeroAttr → 1041`（洗点）已实现（R91 前后）；`1948/1949`（兵种重置）、`2936/2937`（固有技能重置）、`1219/1220`、`1905/1906` 本轮未做。
- 道具：2056 英雄重置券、2057 英雄无损重置券（ItemConfData type110/133）。
- 文本（TextClient 解码）：
  - `Reset_Hero_Des_1`：英雄等级保留；返还所有英雄养成消耗的信物；重置所有装配技能；新手阶段返还 100% 技能点，其他时间 80%；冷却 2h→2h→2h→12h→1天→2天→5天（全英雄共用）；
  - `Reset_Skill_Des_1`：返还技能进阶消耗的信物；不影响装配状态；恢复到 0 阶；冷却 2h→2h→1天（全技能共用）。

## 2. 客户端入口（mem22，base 0x3b51a000000，英雄页/技能页已加载）

- 英雄页底部 ↺ → `PopupBox_HeroHistoryN_UGUI`（英雄简介）：`m_BtnReset→OnClickResetBtn`，打开 `PopupBox_Hero_Reset`；
  `RefreshUI` 读 `heroData` 的 `costHeroSacredObject(26)/costSkillSacredObject(27)/costCommonSacredObject(28)` 生成「培养消耗」；**数量>0 才显示重置按钮**。
  实机 R109 时曹操无消耗记录 → “尚未消耗任何信物”无按钮；本轮补消耗记录后按钮出现（图 379/r1510）。
- 技能页 `PopupBox_HeroSkillLevelUp`：`m_BtnReset` 仅在 `heroId==GetHuoQuBingHeroId()` 时显示（霍去病专属）；`Pan_HeroSkill.m_BtnReset→OnClickUnloadBtn`（卸下）；`Menu_HeroSkillDetail.m_BtnRefresh→OnClickResetBtn`（未定位打开路径）。→ 1346 技能重置实机入口未找到。
- `PopupBox_Hero_Reset`（图 380/r1511）：标题“重置英雄”、正文 Reset_Hero_Des_1、底部左“重置”（带 2056 券图标×1，可点）、右倒计时按钮；点左侧“重置”发 1333。

## 3. 服务端实现

- `server/player_data.py`：
  - `Player.hero_reset_info`（userAttr.heroInfo.resetInfo 23：heroResetCnt/heroCoolingEnd/skillResetCnt/skillCoolingEnd/cleanCdFlag/skillLevelResetCnt）
    与 `Player.skill_cost_sacred`（skillId→{信物:已消耗数}）。
  - 消耗记录：`star_up_hero(246)` / `surmount_hero(1031)` → `hero["cost_sacred"]` 累加、首次记录前保存 `base_star`；
    `stage_up_skill(1026)` → `skill_cost_sacred[skillId]` 累加。
  - `_hero_entry`：`cost_sacred→field26`、`cost_skill_sacred→27`、`cost_common→28`（proto_SacredObject{1:id,2:num}）；
    **为空时发 `cost*_is_cleared(4026/4027/4028)=true`** —— 552 对 repeated 合并追加，不发清标志会残留旧“培养消耗”（实机先遇到：图 381/r1512，修复后图 383/r1517）。
  - `_hero_info`：field23 `resetInfo`；`hero_reset()`（1333）：校验英雄/支付（2056 或 2057 重置券 / 帝国币自建 1000 / 冷却中无支付→`RESET_CD` / 券不足→`RESET_ITEM_NOT_ENOUGH`）；
    返还 cost 信物；星级回到 `base_star`；等级保留；累计 heroResetCnt 与冷却（2h→2h→2h→12h→1天→2天→5天，按次数取段）。
  - `hero_skill_stage_reset()`（1346）：返还 `skill_cost_sacred[skillId]`、stage→1、不影响装配；冷却 2h→2h→1天；重复→`RESET_CD`；初始阶→`SKILL_STAGE_MIN`。
  - `reset_cd_time()`（1563）：返回 hero/skill 剩余冷却秒数。
- `server/game_logic.py`：新增 `t==1563`（1564`{1:cdTime}`）、`t==1333`（保存→[552,1334]）、`t==1346`（保存→[552,1347]）；日志 `GetResetCdTime/ResetHero/HeroSkillStageReset`。
- 自建简化（已在代码注释/清单标注）：技能点 100%/80% 返还、装配技能卸载、兵种韬略/金印重置、2057 无损券实机、冷却中免费倒计时表现本轮未做；
  `useSilver` 1000 帝国币为自建兜底；冷却表按文本规则；`base_star` 为首次记录消耗前星级（旧档无历史时为当前星级）。

## 4. 单测（139 项）

新增 `test_d17_hero_reset_and_skill_stage_reset`：
- 246 升星记录 `cost_sacred={"19004":1}` + `base_star=1`，552 中 proto_Hero field26 含 (19004,1)；1026 升阶记录 `skill_cost_sacred["200065"]={"22065":1}`；552 含 heroInfo.resetInfo(23)；
- 1563 未重置→cdTime=0；1333 未冷却免费：艳后 2★→1★、返还 19004×1、等级保留、cost 清空（552 无 field26 且带 4026 清标志）、heroResetCnt=1/冷却>now；
- 冷却中用 2056 重置券：曹操 5★→4★、返还 19018×2、2056 1→0、等级保留、heroResetCnt=2；冷却中无支付→`RESET_CD` 不改档；有 useItem 无券→`RESET_ITEM_NOT_ENOUGH`；
- 冷却中用帝国币（自建 1000）：孙武 5★→4★、返还 19014×1、帝国币 -1000、heroResetCnt=3；
- 1346：200065 返还 22065×1、stage 2→1、skillResetCnt=1；重复→`RESET_CD`；1563 type=2 与 type=1 均 >0；
- 存档重载：hero_reset_info/技能阶/星级/信物/2056/skill_cost_sacred 保持。
`python -m unittest discover -s server\tests` → **Ran 139 tests … OK**。

## 5. 实机（2026-12-28 20:01–20:05；服务端 20:01:45 重启；客户端 20:02:3x 冷启动 pid 54077；20:04:07 重启含 is_cleared 修复、20:05:06 冷启动 pid 54672）

- **测试前置（种子数据，非 UI 产生）**：为验证重置链路，在存档中给曹操(18)补记历史养成消耗：`base_star=4`、`cost_sacred={"19018":2}`；另预置 `skill_cost_sacred={"200065":{"22065":1}}` 供 1346 后续使用。
  （说明：246/490/1031/1026 的真实消耗记录逻辑由单测覆盖；R109 批量分解已把背包信物清空，本轮无法再通过 UI 升星生成历史。）
- 20:02:44 英雄页（图 382/r1515 为重置后）：曹操显示 5★ 满阶；点 ↺ 打开英雄简介（图 379/r1510）：
  「培养消耗：兵种韬略 / 剑士韬略；培养消耗：曹操信物 ×2（满阶）」；底部 **无损重置**（灰，无 2057）/ **重置英雄**（黄，可用）。
- 20:03:04 点“重置英雄”→ 客户端发 `1563 body=08001801`（type=0,resetCnt=1）→ 服务端 `GetResetCdTime type=0 resetCnt=1 -> cdTime=0`；打开 `PopupBox_Hero_Reset`（图 380/r1511）。
- 20:03:19 点弹窗左“重置”（2056 券×1）→ **1333 body=08121001**（heroId=18、useItem=1）→ 服务端日志：
  `ResetHero hero=18 star=5->4 refund={19018: 2} paid={'item': 2056} resetCnt=1 coolingSec=7200 skillPoints=1230`；关闭弹窗。
- 存档：`2056` 清空（1→0）、`19018` 2（返还）、英雄 18 `star_level=4`、`level=30` 保留、`base_star`/`cost_sacred` 清空、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599315}`、`skill_points=1230`、`coins['2']=297513`、`coins['15']=1000002044`。
- 发现问题：重置后立即重开英雄简介（图 381/r1512）仍显示“曹操信物×2”——552 对 repeated 合并、空列表未清缓存；补 `*_is_cleared(4026/4027/4028)` 后重启/重登：
  - 20:05 英雄页（图 382/r1515）曹操头像下变 **4★**（孙武仍 5★）；重开曹操英雄简介（图 383/r1517）“培养消耗：兵种韬略/剑士韬略 + **尚未消耗任何信物**”，重置按钮消失 → 清缓存与重登保持均验证。
- 1346 技能重置：实机入口未定位（见 §2），未取得真实 1346 请求；`skill_cost_sacred` 种子仍保留在存档，供后续找到入口后验证。

## 6. 剩余缺口 / 下轮

- 1346 技能重置实机（入口：`Menu_HeroSkillDetail` 打开路径/技能详情重置按钮）；`ResetEquipSkill 1905`、`ResetInherentHeroSkill 1219`、兵种重置 1948、天赋重置 2936 未做；
- 1333：技能点 100%/80% 返还、装配技能卸载与技能点记录、无损重置券 2057 实机、冷却中免费/倒计时完整表现、兵种韬略/金印(costHeroGoldenSeal 76) 返还；
- 旧档无消耗历史时重置按钮不会出现（依赖记录）；`base_star` 规则为自建（首次记录前星级）。

## 7. Round 111 补强：2057 无损重置券 + 冷却查询（1563）实机 + 1346 入口调查

- 前置：R110 后英雄冷却生效（heroResetCnt=1, heroCoolingEnd 约 22:03）；为测试 2057 路径，在存档补记孙武(14) `base_star=4, cost_sacred={"19014":1}` 并放入 `2057=1`（测试种子；2057 可从 1804 兑换之外来源获得，未伪造 UI）。
- 服务端修正（文本：“消耗无损英雄重置券进行无损重置…本次重置将 100% 返还技能点（普通重置返还 80%）。**重置后不会触发冷却时间**”）：
  `hero_reset` 在 `pay['item']==2057` 时 **不增加 heroResetCnt、不改变 heroCoolingEnd**（`coolingSec=0`）；2056/帝国币路径仍按冷却表推进。
  单测 `test_d17_hero_reset_and_skill_stage_reset` 增加 2057 用例（腓力四世 4★→3★、返还 19016×2、2057→0、heroResetCnt/coolingEnd 不变）。
- 实机（20:08–20:11；服务端重启含 2057 修正；客户端冷启动 pid 55330/55838）：
  - 20:08:52 英雄页→孙武→↺：简介「培养消耗 孙武信物×1」+ **无损重置（白，可用，因背包有 2057×1）/ 重置英雄（黄）**（图 384/r1520）。
  - 20:09:10 点「无损重置」→ 客户端 `1563 body=1802 0800`（type=0, resetCnt=2）→ 服务端 `GetResetCdTime type=0 resetCnt=2 -> cdTime=6848`（>0，冷却查询实机生效）→ `PopupBox_Hero_Reset` 无损模式（图 385/r1521）：
    标题“无损重置英雄”；正文“消耗无损英雄重置券进行无损重置，本次重置将 100% 返还技能点（普通重置返还 80%）。重置后不会触发冷却时间。”；按钮“无损重置英雄”（带 2057 券图标×1）；顶栏 2057×1。
  - 20:11:06 点“无损重置英雄”→ **1333 body=1801080e**（field3=1 useNoLoseItem、heroId=14）→ 服务端
    `ResetHero hero=14 star=5->4 refund={19014: 1} paid={'item': 2057} resetCnt=1 coolingSec=0 skillPoints=1230`；
    存档：`2057` 清空、`19014`=1（返还）、孙武 5★→4★、等级 30 保留、`base_star`/`cost_sacred` 清空；`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599315}` **未变**（未触发新冷却）。
  - 20:11:09 弹窗关闭后英雄简介立即刷新为“尚未消耗任何信物”、重置按钮消失（图 387/r1523）→ `*_is_cleared` 在 552 后即时清缓存（无需重登）。
- 1346 技能重置入口调查（mem22）：`PopupBox_HeroSkillLevelUp.OnClickHeroSkillDetail`（0x3b52582c300 L630-663）在 `m_BtnDetail`/`m_BtnL` 点击后打开 `Menu_HeroSkillDetail`（data={...}）；但技能页画面未定位到 `m_BtnDetail` 的可点区域/显隐条件，`Menu_HeroSkillDetail.m_BtnRefresh→OnClickResetBtn` 的具体弹窗流程未取得；`skill_cost_sacred={'200065':{'22065':1}}` 仍保留在存档供下轮继续；**1346 实机仍未完成**（仅单测）。
- 实机最终存档：`skill_points=1230`、`coins['2']≈297513`、`coins['15']=1000002044`、`2056/2057` 均无、`19018=2`、`19014=1`、曹操 4★/孙武 4★/腓力四世 4★、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599315}`、`skill_cost_sacred={'200065':{'22065':1}}`。

## 8. Round 112 补强：冷却单位修正（毫秒→秒）+ 冷却中无券 UI 实机 + 1346 入口再调查

- **发现**：R111 后 `heroCoolingEnd` 存的是毫秒（1798466599315），客户端打开重置弹窗时把 `resetInfo.heroCoolingEnd` 与 `serverUTCTs`（秒）比较 → 显示“20794770天 03:06:44后免费重置”（图 389/r1543），明显异常。
- **修正**：`hero_reset`/`hero_skill_stage_reset`/`reset_cd_time` 统一改为 **秒级时间戳**：`cool_end = now_s + secs`；`cooling = heroCoolingEnd > now_s`；`reset_cd_time = max(0, end - now_s)`；`heroCoolingEnd/skillCoolingEnd` 语义=冷却结束的 epoch 秒。
  单测相应断言改为 `heroCoolingEnd > int(time.time())`（139 项 OK）；存档里旧毫秒值已按 ÷1000 迁移（1798466599）。
- **实机（20:14–20:17；20:16 重启含秒修正；客户端冷启动 pid 56528 / 57132）**：
  - 种子：腓力四世(16) `base_star=3, cost_sacred={'19016':2}`，无 2056/2057（测试冷却中无券）。
  - 20:14:54 英雄页→腓力四世→↺：简介“培养消耗 腓力四世信物×2”+ 无损重置(灰)/重置英雄(黄)（图 388/r1542）。
  - 20:15:07 点重置英雄 → `1563 body=08001801`?（type=0,resetCnt=2）→ `cdTime=6491` → 弹窗（图 389/r1543，修正前显示“20794770天 03:06:44后免费重置”；左「重置」券图标 0、右「免费重置」均灰）。
  - 20:17:01 秒修正后重登再开：`GetResetCdTime type=0 resetCnt=2 -> cdTime=6378` → 弹窗显示 **“01:46:14后免费重置”**；左「重置」券图标 **0**（不可用）、右「免费重置」灰（冷却中）；顶栏 2056=0（图 390/r1550）。→ 冷却倒计时 UI 与无券禁用状态实机验证。
- **1346 入口再调查（mem22）**：`PopupBox_HeroSkillLevelUp` RefreshUI 中 `m_BtnDetail` 在 `SysUtil.IsGlobal()` 分支/`GetHeroUnlockReplaceSkill` 条件下 SetVisible（多处在 IsGlobal 分支；本服 IsGlobal=false）；实机对孙武技能页点击技能槽/描述面板/标题/“主”徽标/↻ 图标均未打开 `Menu_HeroSkillDetail`（无 UIName/无 C2S）；1346 仍未取得真实请求，保持单测。
- 实机最终存档：`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}`、`skill_cost_sacred={'200065':{'22065':1}}`、曹操/孙武/腓力四世 4★（腓力四世 4★ 为种子历史，未执行重置）、2056/2057 为空；`skill_points=1230`、`coins['15']=1000002044`。

## 9. Round 113：真实 246 进阶写入消耗记录（非种子）+ 1346 入口最终结论 + D13 进阶面板勘查

- **真实 246 进阶实机（20:19:22，图 391–393）**：R113 存档中曹操已由 R110 重置为 4★、背包有返还的 19018×2；英雄页点星级「+」(1832,270) → `Menu_HeroUpStarN` 进阶面板（图 391/r1563：一阶~五阶链、进阶需求 曹操信物 2/2、单个「进阶」按钮）→ 点「进阶」→ **246 `body=10050812`**（field2=5 aimStar、field1=18 heroId）→ 服务端 `HeroStarUp hero=18 star=4->5 item=19018 cost=2 left=0` → `PopupBox_HeroStageUpSuccess_UGUI`“进阶成功”（图 392/r1564）；存档 `19018` 2→0、曹操 5★、**`base_star=4, cost_sacred={'19018':2}` 由真实 UI 246 自动写入**（非种子）。
- 关闭弹窗/面板后 ↺ 英雄简介（图 393/r1565）：显示 **培养消耗 曹操信物×2（满阶）**（真实记录）、无损重置灰（无 2057）/重置英雄黄 → 证明 246→cost_sacred→英雄简介链路真实可用；此时英雄冷却仍生效且无 2056/2057，点重置英雄将进入冷却/无券禁用态（同 R112 图 390 逻辑）。
- **1346 入口最终结论**（mem22 `PopupBox_HeroSkillLevelUp` RefreshUI 0x3b52582bd00）：
  - `SysUtil.IsGlobal()` 为真 → `m_BtnDetail:SetVisible(false)`（instr 662-666）；为假 → 先置 `m_BtnL=false`，再取 `GetHeroUnlockReplaceSkill(heroId, selctIndex)`，`m_BtnDetail` 仅在 `NOT R24`（特定可替换技能分支）为真时显示；
  - 本服 IsGlobal=false 且孙武/曹操技能不满足可替换条件 → 技能页 `m_BtnDetail` 实际不显示/不可点（实机点击技能槽/描述/标题/“主”/↻ 均无响应），`Menu_HeroSkillDetail` 无法打开 → **1346 无真实请求**，保持协议+单测（`skill_cost_sacred={'200065':{'22065':1}}` 留档）。
- **D13 入口勘查（20:19:04）**：英雄页星级「+」(1832,270) → `Menu_HeroUpStarN`（进阶面板）可开（图 391/r1563），但面板仅有一个「进阶」按钮（=246，已实机）；**未见“一键升星(490)”“升红(1031)”“合成(244)”按钮/入口**；D13 仍 ⚠️（490/1031/244 UI 未定位）。
- 存档：`19018` 空、曹操 5★（`base_star=4, cost_sacred={'19018':2}`）、孙武/腓力四世 4★、`hero_reset_info={'heroResetCnt':1,'heroCoolingEnd':1798466599}`、`skill_cost_sacred={'200065':{'22065':1}}`、`skill_points=1230`、`coins['15']=1000002044`。

## 10. Round 114：冷却结束后“免费重置”实机（D17 最后一项可实机路径）

- 前置：存档把 `hero_reset_info.heroCoolingEnd` 设为过去时刻（模拟冷却结束）；腓力四世(16) 仍保留种子 `base_star=3, cost_sacred={'19016':2}`、当前 4★；无 2056/2057。
- 实机（20:27；服务端 20:27 重启；客户端冷启动 pid 58325）：
  - 英雄页（图 1570/r1570）：曹操 5★ 排第 1、腓力四世 4★ 第 2、孙武 4★ 第 3、艳后第 4；选腓力四世 → ↺ 英雄简介显示培养消耗 腓力四世信物×2、无损重置灰/重置英雄黄。
  - 点重置英雄 → **`1563 type=0 resetCnt=2 -> cdTime=0`**（冷却已结束）→ `PopupBox_Hero_Reset`：显示“重置后冷却00秒”；右按钮先“6秒”倒计时（图 394/r1572），倒计时结束变 **「免费重置」高亮可用**（图 395/r1573）；左「重置」保持灰（2056=0）。
  - 点「免费重置」→ **1333 `body=08101000`**（field1=16 heroId；field2/3/4 全 0，无支付）→ 服务端 `ResetHero hero=16 star=4->3 refund={19016: 2} paid={} resetCnt=2 coolingSec=7200 skillPoints=1230`。
  - 存档：`19016` 0→2（返还）、腓力四世 5?→**3★**（4→3）、等级 30 保留、`base_star`/`cost_sacred` 清空、`hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}`（now+7200，按第 2 次冷却仍 2h）；图 396/r1574 为重置后界面。
- 结论：1333 四条路径全部实机：2056 重置券（R110）、2057 无损券（R111，不触发冷却）、帝国币（R112 单测/冷却逻辑，实机为自建兜底未点）、**免费重置（R114，冷却结束后）**；1563 冷却查询三态实机：未冷却/冷却中/已结束（0 / 6491→6378 / 0）。
- 存档最终：曹操 5★（真实 cost 记录）、孙武 4★、腓力四世 3★、艳后 3★；`19018` 空、`19016=2`、`19014` 空、2056/2057 空；`hero_reset_info={'heroResetCnt':2,'heroCoolingEnd':1798468064}`；`skill_cost_sacred={'200065':{'22065':1}}`；`skill_points=1230`、`coins['15']=1000002044`。

## 11. Round 114：H3 里程碑入口调查（未完成，记录）

- 成长里程碑/天下大势（TXDS）UI：`MilestoneMgr` 的 `OpenMenuView` 打开 `Menu_Event_TXDS`（另有 `PopupBox_Event_TXDS_Start`），入口为 `UI/Hud_Common/HudCommonRTBtn/HudCommonRTBtn_TXDS.lua` 的 `m_BtnTXDS → BtnTXDSOnClick → milestone:OpenMenuView(txdsBtnMilestoneId, ...)`；按钮显隐依赖 `GetNowSeasonState()==GSS_Open`、赛季结算时间与 `milestoneOpenTimeConfData{balanceTime}`/`GetMilestoneNetInfoByMilestoneId` 的 `closeTime` 比较（`HudCommonRTBtn_TXDS` 0x3b522f03800 L13-54）。
- 客户端 `playerBaseInfo.milestoneInfo`（timeline/state/heroInitLevel）由登录 682 `MilestoneNtf` 初始化（服务端已发 556B，milestoneId=14、16 条时间轴、state=1）；`userAttr.milestoneInfo(62)` 的 challengeInfo 18 条/allianceChallengeInfo 16 条已下发（值 0=未完成）。
- 实机主城 HUD（r1442/r1466/r1570）未见 TXDS/天下大势按钮；`HudCommonRTBtn_Milestone` 的 `Menu_EmpireMileStone` 属回归玩家系统（NFUE_ReturningPlayer），不是成长里程碑。→ H3 里程碑 UI/领奖/进度仍未打开未验（需进一步满足按钮状态/赛季状态或找到其它入口）；本轮不伪造进度/领奖。
