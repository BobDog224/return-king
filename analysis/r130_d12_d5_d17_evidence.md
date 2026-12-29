# Round 130（2026-12-29）：D12 技能强化 1024 真实入口打通 + D5 第三槽显示修复 + D17「一键拆卸」100% 技能点返还

> 本轮三项突破均实机闭环（截图 491–504，服务端日志 `analysis/r130_skill_evidence_server_log.txt`）。
> 关键反转：**1024 技能升级（界面名「强化」）的真实入口不是主将技/固有技，而是第三槽装配技能**——必须先通过 1018 把可装配技能装入第三槽，选中后技能页才出现「强化」按钮（`m_BtnR`）。

## 1. D12：真实入口与根因修正

### 1.1 实机路径（✅）

主城 → 英雄 → 曹操/孙武 → 技能页（`PopupBox_HeroSkillLevelUp`）→ 点第三槽 `+` → `Menu_HeroSkillListN`（带英雄上下文，`可装配 1/1`）→ 选可装配技能（持久战 200034 / 巨石冲击 200002）→ 点「装配」→ 客户端发 **1018 `HeroEquipSkill`**（真实请求，服务端 `HeroEquipSkill` 入存档）→ 返回技能页，第三槽显示该技能 → **点选第三槽技能** → 出现「强化」按钮（金色，费用为宝石图标+技能点数字）与「技能详情」；点「强化」→ 客户端发 **1024 `HeroLvUpSkill`**（`{1:skillId, 2:heroId, 3:oneKeyLv=0}`）→ 服务端回 `1025` + `552 RootAttrNtf` → 技能等级 +1、描述数值与下一档费用刷新。

- 实机 1024 抓包：`type=1024 body=8 08e29a0c10121800`（skillId=200034 曹操）、`08c29a0c100e1800`（skillId=200002 孙武）。
- 对照：修复前曹操技能页（第三槽空）对酒当歌/天下归心均无「强化」按钮（图 491/r1908）；部队编辑上下文同样无（图 493/r1917），但这不是“按钮条件未满足”，而是**这两个基础技能不是可升级对象**（等级 1 即满/锁定），第三槽装配技能出现后按钮即显示（图 497/r1930、498/r1944）。
- 之前 R85–R102 的多轮定位方向修正：`m_BtnR` 的显示依赖技能槽类型；基础槽不显示升级，装配槽显示升级。`GetSkillLevelInMax`/天赋只影响上限与提示，不是本轮阻断点。

### 1.2 之前“按钮隐藏”的静态误判纠正

- `PopupBox_HeroSkillLevelUp` 刷新的 `R14`/`R21` 分支：`R14 = GetHeroSkillNetDataByTeamType(skillId, self.teamType, R5, heroData)`；`ConvertHeroListNViewTypeToTeamType(nowType)` 在默认/部队英雄列表（`nowType=Default/Troop`）返回 nil，随后代码用 `RaidPresetTeamType.RPTT_None=0` 兜底。
- 实机反证：技能页圆形箭头按钮（`m_BtnChange`/`OnClickSwitchBtn`）发 **5999 `ExchangeHeroEquipSkillLocation`**（`Req {1:heroId=18, 2:teamType}`），抓包 `body=08121000` → teamType=0；证明默认/部队视图没有真实预设队伍类型（不是函数缺失）。
- 另：`GetHeroSkillNetDataByTeamType` / `ConvertHeroListNViewTypeToTeamType` / `GetSkillStatus` 等定义在模块 main chunk（执行后主 Proto 被 GC），mem16/mem22 反汇编只看得到内部函数体；R102 “未定义”判断作废，不再作为依据。
- `GetHeroSkillStatus`/`GetSkillStatus`：基础技返回满级/不可升级语义；装配技返回可升级（与实测一致）。

### 1.3 费用规则校正（客户端显示值）

- 客户端技能页费用块（mem16 `PopupBox_HeroSkillLevelUp` L257 instr 726-741）：
  `cost = GetHeroSkillQualityCfg(skillId).lvNeedSkillPoints[level+1] - lvNeedSkillPoints[level]`，仅显示「技能点」一种费用（宝石图标 + 数字），无铜钱图标。
- 实机读数（4★ 紫色技能：持久战 200034、巨石冲击 200002）：
  | 当前等级 | 升级到 | 界面显示费用（技能点） |
  |---|---|---|
  | 1 | 2 | 60 |
  | 2 | 3 | 120 |
  | 3 | 4 | 360 |
  | 4 | 5 | 600 |
  | 5 | 6 | 840 |
  | 6 | 7 | 1080 |
  | 7 | 8 | 1320 |
  - 图 497/r1930（L1→2=60）、图 498/r1944（L1→2=60）、499/r1946（L2→3=120）、r1932（L3→4=360）、r1933（L4→5=600）、r1934（L5→6=840）、r1935（L6→7=1080）、r1936（L7→8=1320）。
  - 8→9=1560、9→10=1800 按 3 级起每级 +240 规律外推（未实测，标注 ⚠️）。
- 服务端改动：`HERO_SKILL_LEVEL_POINTS` + `hero_skill_level_cost()` 由旧自建“10×level 技能点 + 5000×level 铜钱”改为上表（**只扣技能点，不扣铜钱**；`copper=0`）。
- 首次发现轮（09:43:45–09:44:39）用旧费用对曹操持久战升到 7 级（日志留档：10/20/30…技能点 + 5000/10000…铜钱）确证旧费用与界面不一致；随后把存档测试种子回滚（200034→Lv1、技能点→1350、铜钱→370043），用新费用做干净复验。

### 1.4 干净实机复验（孙武 巨石冲击 200002，09:48:23–09:48:43）

| 步骤 | 界面显示费用 | 1024 请求 | 服务端日志 | 技能点 | 下一档费用/界面 |
|---|---|---|---|---|---|
| L1→2 | 60 | `08c29a0c100e1800` | `points=60 copper=0` | 1350→1290 | 120（图 499/r1946） |
| L2→3 | 120 | 同上 | `points=120 copper=0` | 1290→1170 | 360 |
| L3→4 | 360 | 同上 | `points=360 copper=0` | 1170→810 | 600 |
| L4→5 | 600 | 同上 | `points=600 copper=0` | 810→210 | 840（图 500/r1951） |
| 点数不足 210<840 | 840 | **无 1024** | — | 210 | 客户端打开 `PopupBox_HeroSkillResolve` 兑换技能点（图 503/r1950） |

- 重登保持：09:49:16 重启服务端 → 客户端重连 `Login_C2S` + `552 RootAttrNtf` → 技能页仍 **巨石冲击 5▶6、技能点 210、下一档 840**（图 500/r1951）。
- 铜钱：`resources['7'].stock` 仅随资源产出微调（370048.08；无强化扣款），新费用下 `copper=0`。
- 存档：`p.skills 200002 level=5`、`skill_points=210`（复验后）；铜钱不变。

## 2. D5：第三槽显示修复（`proto_Hero.heroSkillSlot(21)`）

- 根因（mem16 反汇编）：
  - `HeroDataCtrl` 初始化（L121-224）：`generaIndex=HeroSkillSlotType.Genera`、`inherentIndex=Inherent`、`equipSkillIndex=EquipSkill`、`tuPoIndex=TuPo`、`slotIdOffset=2`。
  - 槽位技能解析（L2887-2993）：主将/固有槽返回配置技能；其它槽读取 **`heroData.heroSkillSlot[index - slotIdOffset]`**（如 equipSkillIndex=3 → heroSkillSlot[1]、tuPoIndex=4 → heroSkillSlot[2]）。
  - `HeroDataCtrl.GetHeroSkillSlot`（L3166-3191）与 `Pan_HeroSkill` 渲染都依赖该数组。
  - 服务端 R130 之前只写 `proto_Hero.skill(7)`（技能列表）与 `proto_HeroSkill.equipHero(6)`，**从未写 `proto_Hero.heroSkillSlot(21)`** → 1018 已入存档，但客户端第三槽一直显示 `+`。
- 修复（`server/player_data.py::_hero_entry`）：
  - 取 `extras = hero.skills - HERO_SKILLS[hero]`，按槽序写 `proto.vint(21, sid)`（repeated，`HERO_EQUIP_SKILL_SLOTS=1` 时即 heroSkillSlot[1]）。
  - `extras` 为空时写 `proto.boolean(2021, True)`（`heroSkillSlot_is_cleared`，552 合并语义清缓存）。
- 实机验证：
  - 1018 实装曹操持久战：`type=1018 body=10 20e29a0c280008121000`（skillId=200034, teamType=0, heroId=18, skillSlot=0）→ 日志 `HeroEquipSkill hero=18 slot=0 skill=200034 equipped=[200065, 200008, 200034]`；重开技能页第三槽显示「持久战」4★（图 496/r1929）。
  - 1018 实装孙武巨石冲击：`20c29a0c2800080e1000` → `HeroEquipSkill hero=14 slot=0 skill=200002 equipped=[200016, 200063, 200002]`；第三槽显示「巨石冲击」（图 r1943/r1956）。
  - 装配入口：英雄页第三槽 `+` → 带英雄上下文的 `Menu_HeroSkillListN`（图 494/r1920）；`可装配 1/1` 的技能（持久战/巨石冲击）选中后「装配」高亮（图 495/r1926），点击发 1018；已被其他英雄装配的技能（如恩泽庇护·孙武、避芒击惰·曹操）显示「已装配」且装配按钮禁用，点击无请求（图 r1922）。
  - 1020 一键拆卸后：`heroSkillSlot_is_cleared` 生效 → 第三槽回到 `+`（图 502/r1958）；重启重连（09:51:05）后仍为 `+`（图 r1954）。
- 单测：`test_hero_equip_skill_protocol` 增补 `_hero_entry` 的 `21/2021` 断言（装配→`[skillId]`、卸下→清空+2021）。

## 3. D17：一键拆卸（1020 oneKey）+ 100% 技能点返还

- 真实入口：技能页（有装配技能时底部）「一键拆卸」（全屏坐标约 1054,971）→ `PopupBox_Hero_Reset` 弹窗，标题「一键拆卸」，文案：
  > 新手期间可一键拆卸所有装备技能并重置固有技能，且返还100%技能点，其他时间将不可使用一键拆卸功能。
  > 拆卸完成后可返还技能点数：**1140**
  （图 501/r1957）
- 请求：点「继续拆卸」→ **1020 `HeroUnloadSkill`** `body=1801100e2800`（field3=1 oneKeyUnload、field2=14 heroId、field5=0）→ 服务端 `HeroUnloadSkill hero=14 skill=0 oneKey=True removed=[200002] left=[200016, 200063] refund=1140 skillPoints=1350`（图 502/r1958）。
- 修复前：09:49:51 首次一键拆卸日志 `removed=[200002]`，**无返还**（技能点仍 210、200002 仍 Lv5）。
- 服务端实现（`player_data.hero_skill_spent_points` / `unequip_hero_skill(one_key=True)`）：
  - 返还 = 该英雄所有技能（主将/固有/装配）按 `HERO_SKILL_LEVEL_POINTS` 累计已投入技能点 = `sum(cost(1..level-1))`。Lv5 巨石冲击 = 60+120+360+600 = **1140**，与弹窗数字一致。
  - 返还后这些技能等级重置为 1；阶/信物（升阶 1026）不变。技能点 +refund；`hero.skills` 回到基础技能（装配技能卸下）。
  - 单技能卸下（oneKey=0）保持：只卸下、不返还、不改等级。
  - 日志新增 `refund=%d skillPoints=%d`。
- 单测：`test_hero_equip_skill_protocol` 增补 `hero_skill_spent_points(1/5)=0/1140`；先把 200008 设为 Lv3（已投入 180）、技能点置 0 → 1020 oneKey → 技能点 180、等级回 1。
- 备注：D17 行原先写的“1333 技能点返还”实际入口是 **1020 一键拆卸**（英雄重置 1333 不涉及技能点）。

## 4. 新发现协议（未实现，留档）

- **5999 `ExchangeHeroEquipSkillLocation`**（技能页圆形箭头，`m_BtnChange`/`OnClickSwitchBtn`）→ `Req {1:heroId, 2:teamType}`，实机 `body=08121000`（heroId=18, teamType=0）；服务端当前 generic-empty 6000。客户端收到成功后仅 `RefreshUI`。语义推测为预设队伍/双形态技能位置切换，需后续验证后实现（D5/D17 关联）。

## 5. 测试与回归

- `python -m unittest discover -s server\tests` → **154 项 OK**；`run-tests.cmd` → All tests passed。
- 修改测试：`test_hero_equip_skill_protocol`（21/2021、oneKey 返还/重置）、1024 用例（60 技能点、铜钱不变、费用表断言）。

## 6. 残留（如实）

- **官方对照 ⚠️**：`HeroSkillQualityConf`（`lvNeedSkillPoints`）为 AOEPBIN(AES-GCM) 不可读；4★ 费用由实机 UI 读数还原；8→9/9→10 为 +240 外推；其它品质技能（3★/5★）费用未实测。`HERO_SKILL_LEVEL_POINTS` 可配置，后续可校正。
- 一键拆卸的“新手期间 100%”由客户端文案/开关体现；服务端未建模“新手期”，当前 1020 oneKey 均按 100% 返还；“其他时间不可用/80%”规则未观测、未实现。
- “重置固有技能”仅实现技能等级重置（配合技能点返还）；技能升阶（阶/信物）不重置（由 1346 另行处理）。
- `1024 oneKeyLv>0`（一次升多级）路径未获 UI 实机入口；保留实现与单测覆盖边界。
- 5999 `ExchangeHeroEquipSkillLocation` 未实现（当前 generic-empty）。
- 主将技/固有技是否可升级取决于后续版本/天赋；本版本常态下不显示「强化」。
