# D12 技能等级升级入口 — 证据与现状（Round 90 更新）

## 1. 目标与验收

- 验收：技能弹窗 `PopupBox_HeroSkillLevelUp` 显示升级按钮（`m_BtnR`）并能实机发出 **1024/1025 `HeroLvUpSkill`**（或 250/251 `HeroSkillLevelUp`），技能点/铜钱扣除、技能等级刷新、重登保持。
- 现状：**未实机（1024/1025 未发出）**；D12 保持 ⚠️。

## 2. 客户端脚本结构（mem11 base 0x30b0c000000，弹窗打开时 dump）

- `PopupBox_HeroSkillLevelUp`（57 protos）：
  - `InitTeamplateBox`（0x30b18706500）绑定按钮：`m_BtnR` → `OnClickLevelUpBtn`；`m_BtnForget`/`m_BtnL` → `OnClickUnLoadBtn` 等。
  - `OnClickLevelUpBtn`（0x30b18707780）：`enough` 不足 → `JumpUtil.JumpHeroSkillResolve`；足够 → 播 `Play_ui_hero_skill_upgrade` + `GetHeroSkillSlot` → `HeroUtil.CheckStrengThen(heroId, cb)` → `allSkillItem[selctIndex]:OnLevelUpClick()`。
  - `HeroUtil.RequestHeroSkillLevelUp`（0x30b0ca51380 L194-249）：`NewbieBuffUtil.IsSelfInNewbieBuff(NBT_OnekeyLvUpSkill)`、`GetSkillNetInfo`、`level` 上限、`GetHeroPrelvBySkillId`、`skillPoints` 足够 → `OpenStrengThen` → `Net.RequestHeroSkillLevelUp`（`Req_HeroSkillLevelUp_A2S {heroId, skillId, consume}`，250/251；`HeroNet` L87-95）。
  - `RefreshUI`（0x30b18706f00）：
    - `m_BtnR:SetVisible(not A21)`；`m_LabNumAfter:SetVisible(not A21)`；`m_PanHint:SetVisible(A21)`；
    - `R14 = HeroTeamUtil.GetHeroSkillNetDataByTeamType(skillId, teamType, slot, heroData)`（默认分支 → `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；
    - `A21 := HeroDataCtrl:GetSkillLevelInMax(heroId/skillId/…, skillId, heroId, R14, isPracticeTeam)`（`HeroDataCtrl` 薄包装 0x30b0ee3b480 → 全局/`HeroSkillData` 实现：`GetHeroSkillNetDataBySlotId`、`GetHeroTalentFirstOnType(…, HTET_SkillUnlock)`、`GetTalantActive`、`GetCombatHeroSkillConfById(…).skillQuality`、返回 `equipSkillIndex`/`tuPoIndex` 或 nil）；
    - 当前 `A21` 为真 → 按钮/费用 `m_LabCost` 隐藏（费用块仅 `not A21` 时执行）。
- `HeroDataCtrl.GetSkillNetInfo`（0x402b0e4b680 L3578-3615）：读 `skill.equipHero`（`proto_HeroSkill` field 6 repeated int32）→ 统计装备英雄/默认技能标记；`HeroDataCtrl.GetHeroSkillNetData` 等使用。

## 3. 已做的服务端补全与验证（Round 90）

- 补发 **`proto_HeroSkill.equipHero(6)`**（装备该技能的英雄 id 列表）：`_hero_entry` 的 `hero.skill(7)` 与 `_hero_info` 的 `heroInfo.skill(13)` 两处都写入，如 200065→[18] 曹操、200016→[14] 孙武、200008→[18]、200064/200060→[16] 等（`_skill_equip_heroes` 由 `p.heroes[].skills` 反查）。
- 实机（15:46，重启服务端/客户端，默认配置）：英雄面板 → 曹操 → 技能弹窗 `PopupBox_HeroSkillLevelUp`（图 300/r1030）：仍只有 对酒当歌/天下归心/+/锁 与 怒气消耗/描述，**无升级按钮/费用**；无 Lua 报错。
- 结论：**`equipHero` 不是唯一缺失条件**（补发后按钮仍隐藏）；`GetSkillLevelInMax`/`GetSkillStatus` 的返回条件仍未满足或依赖其它数据（可能涉及 `heroSkillSlot(21)`、`HeroSkillCategory(5)`、天赋 `HTET_SkillUnlock` 状态/`GetHeroTalentFirstOnType`、或 `GetHeroSkillQualityCfg` 配置等），待继续定位。
- 单测：新增 `test_hero_skill_equip_hero_field_sent`（heroInfo.skill(13) 与 hero.skill(7) 的 equipHero 断言）→ **121 项全绿**。

## 4. 其它已核对/可排除项

- 技能点：`heroInfo.skillPoints(8)=290`（弹窗右上角显示“获得技能点 290”）；真实背包第 3 槽未解锁（`+` 点击进入学习）；`PopupBox_HeroSkillLevelUp` 对所有已试英雄（曹操 5★30 级、艳后 2★→3★10 级）均无升级按钮 → 非个别英雄。
- 切到 1 号技能「天下归心」（固有）时显示 技能等级 1 与下一级预览 16.10%▶17.20%（图 282/r981），说明客户端能取到技能等级与下一级数值；但 `m_BtnR` 仍隐藏。
- 250/251 `HeroSkillLevelUp` 与 1024/1025 `HeroLvUpSkill`：服务端均已实现并有单测（1024：`{1:skillId, 2:heroId, 3:oneKeyLv}`，1→2 扣 10 技能点+5000 铜钱）；**均未实机**。

## 5. 后续定位建议

1. 读取运行时 `A21` 的实际返回：在弹窗打开时抓 dump，解析 `PopupBox_HeroSkillLevelUp` 的 upvalue/局部变量（或对比“技能点/等级”数据），确认 `GetSkillLevelInMax` 返回的是哪个槽位（`equipSkillIndex`/`tuPoIndex`）或 nil。
2. 试验 `proto_Hero.heroSkillSlot(21)`（repeated int32）与 `proto_HeroSkill.category(5)`（HeroSkillCategory）是否影响 `GetHeroSkillNetData`/`GetSkillStatus`。
3. 若穷尽客户端数据仍不显示按钮，则以本文件 + mem11 脚本级证据结论：入口存在于客户端脚本但按钮显示条件未能满足 → D12 保持 ⚠️（不把单测当实机）。

## 6. 截图

- 300 `r1030`：补发 equipHero 后曹操技能弹窗（仍无升级按钮）。

## 7. Round 91（2026-12-28）补充排查

- `HeroDataCtrl.GetHeroSkillSlot(heroId, index)`（0x402b0e4a080 L3166-3191）：先按配置 `GetHeroSKillSlotId(cfg, generaIndex/inherentIndex)` 匹配 主将/固有 槽位；其余槽位遍历 **`heroData.heroSkillSlot(21)`**（repeated int32，槽位 id 列表）匹配返回。服务端未下发 `heroSkillSlot(21)`；已有英雄每名仅 2 个技能（主将+固有），未下发该字段与“仅主将/固有”一致，暂未改动。
- 结论不变：`equipHero(6)` 已补发（R90）仍不显示升级按钮；`m_BtnR` 隐藏原因仍待定位（`R14 = GetHeroSkillNetDataByTeamType(...)` 是否为 nil、或 `A21:=GetSkillLevelInMax(...)` 返回真）。1024/1025 未实机；D12 ⚠️。
- `Menu_HeroSkillListN`（技能管理界面，图 301/r1040）：带英雄上下文时显示“可装配 0/1 / 已装配”（避芒击惰已装配·曹操）、查看推荐阵容、详情；数据刷新正常。

## 8. Round 92（2026-12-28）最后一轮聚焦定位 + 边界结论

- 实验：停服后在存档把候选技能 **200067**（TextClient TE_10780067=天下归心）加入 曹操(18) `heroes[].skills` 与 `p.skills`（→[200065,200008,200067]），重启服务端/客户端后打开曹操技能弹窗（图 304/r1050）：**仍无升级按钮/费用**，界面无变化（主将技仍显示 对酒当歌+怒气消耗；无 Lua 报错）。实验后已**回退**存档（hero18 skills 恢复 [200065, 200008]，p.skills 14 条）并重启恢复。
- 已核对：`HeroDataCtrl.GetHeroSkillSlot`（0x402b0e4a080）按配置取主将/固有槽位、其余遍历 `heroData.heroSkillSlot(21)`；`GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`（已补发，仍不足）；`HeroSkillCategory` 枚举（ResKeywords：HSC_InherentSkill=1 固有、HSC_GeneralSkill=2 主将、HSC_EquipSkill=3 装配…）与 `heroSkillSlot(21)` 非本轮已证实的决定因素；`GetSkillStatus` 为弹窗自身方法（RefreshUI 开头调用）。
- **边界结论（D12 保持 ⚠️）**：服务端 1024/1025 `HeroLvUpSkill` 已实现并有单测（1→2 级扣 10 技能点+5000 铜钱），250/251 `HeroSkillLevelUp` 同；客户端脚本存在升级按钮 `m_BtnR`→`OnClickLevelUpBtn`→`HeroUtil.CheckStrengThen`→`Pan_HeroSkill:OnLevelUpClick`→`HeroUtil.RequestHeroSkillLevelUp`→`Req_HeroSkillLevelUp_A2S`。**在当前存档数据下 `m_BtnR` 始终隐藏（`RefreshUI` 的 `A21:=GetSkillLevelInMax(...)` 条件未满足或 `R14` 技能网数据为 nil），根因未明；1024/1025 未实机。不宣称技能升级已完成。** 后续不再在本项空转，转 H3/H4 等可实机功能；若以后拿到官方技能数据/抓包可再核。

## Round 102（2026-12-28）：D12 `m_BtnR` 隐藏根因进一步定位——`GetHeroSkillNetDataByTeamType` 返回 nil

- 新抓 mem16（base 0x5a3a0000000；训练面板/英杰视频同进程；`PopupBox_HeroSkillLevelUp` 已于 17:01 打开过，脚本在内存）。
- `PopupBox_HeroSkillLevelUp.lua` 刷新函数（0x5a3a73c9580 L257-606）：
  - 先 `m_BtnForget`/`m_BtnDetail`/`m_BtnReplace`/`m_BtnDismantle` 等 SetVisible；
  - `R21 = true; if R14 ~= nil then R21 = mgr.hero.Data:GetSkillLevelInMax(heroId, R14, ...) ... end`；
  - `m_BtnR:SetVisible(not R21)`（instr 719-723）、`m_PanHint:SetVisible(R21)`（instr 714-718）、`m_LabNumAfter:SetVisible(not R21)`（instr 709-713）；
  - 即：**当 R14 为 nil 时 R21 保持 true → m_BtnR 隐藏**（实机 r1171 技能界面“对酒当歌”无升级按钮）。
- R14 来自局部函数 `0x5a3ae4b5200 L955-994`（`PopupBox_HeroSkillLevelUp` 内部 helper）：
  - 先取 `GetHeroSkillSlot(heroId, inherentIndex/equipSkillIndex)` → `Data:GetSkillNetInfo(slotIdx, heroId)` 得当前等级；
  - 若 `self.selctIndex == mgr.hero.Data.generaIndex` 且某参数有效：`teamType = HeroTeamUtil.ConvertHeroListNViewTypeToTeamType(nowType)`，再 `R14 = HeroTeamUtil:GetHeroSkillNetDataByTeamType(?.selctIndex, teamType, heroData)`；
  - 第二返回值作为 level；第一个返回值即主刷新函数里的 R14。
- 实机数据核对：曹操(18) `hero.skills=[200065,200008]`，`p.skills` 含两者（200065=对酒当歌，文本 TE_10780065）；`p.teams[0].heroes=[14,18,16]` 已含曹操；但实机仍 m_BtnR 隐藏 → `GetHeroSkillNetDataByTeamType(selctIndex, teamType, heroData)` 返回 nil（或其入参 teamType/heroData/索引不匹配）。
- 注：`GetHeroSkillNetDataByTeamType` 的定义未在 Hero*/Team* 已加载源码扫描中找到（仅调用处与函数名表；可能位于其它命名脚本或 C# 绑定）；`HeroTeamUtil.lua` 的 chunk 常量中未见该函数定义。下一步需定位其实现/入参结构，核对服务端 `heroData.skill(7)` / `heroInfo.skill(13)` / presetTeam 是否满足；暂不能确认修复点，D12 仍 ⚠️。
