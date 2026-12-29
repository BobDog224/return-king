# Round 164（2026-12-29）：D15 第二装配槽判定源——Title2 `finish = GetSkillLevelInMax(slotId, heroId)` 语义与调用链定位

## 0. 结论（仅勘查；无代码/单测改动）

- **判定语义确定**（`HeroMgr.lua` proto line 590–820，`r162mem` 反汇编）：
  - `PopupBox_ItemGetWay` 工具提示三行的构建：Title1=`{0}达到{1}级`（英雄等级，`GetHeroSkillSlotUnlockLv`）、Title2=`{0}技能达到{1}级`、Title3=`激活天赋{0}阶`。
  - **Title2 条目**（disasm 224–268）：`slotId = Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`（R26）→ **`R27 = mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（233–236）→ `skillId = Data:GetHeroSkillSlot(heroId, Data.inherentIndex, ...)` → `cfg:GetCombatHeroSkillConfById(skillId).skillName` 组标题；**`268 SETFIELD item.finish = R27`** —— `finish` 直接取 `GetSkillLevelInMax(...)` 的返回值（Lua 真值即“已达成”；nil/false 即“前往”）。
  - 对照 Title1：`208 LE / 210–212` 比较 `unlockLv <= hero.level` 得 finish（布尔）；Title3 由 `GetHeroTalentFirstOnType(HTET_SkillUnlock)` + `GetTalantActive` 决定（R156 注入天赋 I–IV 后 Title3 已达成，与 R156 实机一致）。
  - 因此 **R156 实机“兵者诡道技能达到10级”仍“前往” ⇔ `GetSkillLevelInMax(slotId, heroId)` 返回 nil/false**（不是阈值 10 比较，也不是 category）。
- **`slotId` 含义**：`HeroDataCtrl:3166–3191`（把 slotId 反查槽位索引：`GetHeroSKillSlotId(heroId, generaIndex/inherentIndex) == arg` → 返回索引；否则遍历 `heroData.heroSkillSlot`）与 `HeroSkillData:1187`（`GetSkillLevelInMax(slotData.id, heroId)`，`slotData = GetHeroSkillNetDataBySlotId(heroId, inherentIndex)`）互证：**`GetHeroSKillSlotId(heroId, index)` 返回该槽技能 id**（如孙武固有=200063），`GetSkillLevelInMax` 第一参为技能 id、第二参为 heroId。
- **`GetSkillLevelInMax` 实现仍未拿到**：
  - 1GB 堆指针分析（`r162mem`）仅 6 个 proto 引用该常量：`HeroMgr:590`（本处调用）、`HeroDataCtrl:3534`（k=1/code=8：`GETTABUP upval0.GetSkillLevelInMax(a,b,c,d)` 转发；`maxStack 5`）、`HeroDataCtrl:3535`（`...NewData` 转发）、`HeroDataCtrl:3061–3092`（槽位解锁态：`GetSkillLevelInMax(slotId, heroData, inhData, true)`）、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241` → **无全局定义 proto**。
  - 发现 `GetSkillLevelInMax` 的**表项**（Lua 表节点：key=TString "GetSkillLevelInMax"，value=closure `0x28760e93680`，其 proto 即 `HeroDataCtrl:3534` 转发包装）→ 真正实现是 `upval0.GetSkillLevelInMax`（转发包装的 upvalue 0 表；附近常量区见 `HeroSkillUtil`/`GetSkillLevelInMaxNewData`）。
  - 曾尝试：解析闭包/upvalue 表对象（Lua GC 结构，未果）；`HeroSkillUtil.lua` 27 个 proto 中未见 `GetSkillLevelInMax` 定义（有 `GetSkillNetInfo/GetSkillNetInfoByHeroData/maxLevel` 等可复用函数）；`HeroDataCtrl` 有 `GetHeroSKillSlotId` 相关 2836–2864/2870–2878/3005–3054/3061–3092/3166–3191。
  - **下一步（R165）**：定位 `upval0` 表（`HeroDataCtrl:3534` 的 upvalue）或运行时打点/内存表扫描找到实现体 → 看它读的是 `heroInfo.skill(13)` / `hero.skill(7)`，还是 `heroSkillSlot`/`GetHeroSkillNetDataBySlotId` 的槽位数据/`heroSkillData` 缓存 → 补 552 对应字段并实机验证“兵者诡道技能达到10级 已达成” + 1018 slot=1 第二装配槽装配。若 2 轮内仍不可解，则转 D15 觉醒 5294+（schema 可补时）或 D10 复刻/抽卡剩余项（按监督优先级）。
- 本轮无代码改动，测试保持 **199 OK**；存档未改（干净）。

## 1. 关键证据（内存/反汇编）

- `analysis/r162mem/arena.bin`（base 0x2875e000000；脚本 `r162_dump_mem.py`）。
- `HeroMgr.lua:590–820` disasm 224–268（见 §0）；`HeroDataCtrl:3166–3191`（slotId→索引映射）；`HeroDataCtrl:3534/3535` 转发包装；`HeroSkillData:1187–1267`（slotData.id → GetSkillLevelInMax）。
- 表项：closure `0x28760e93680` → proto `HeroDataCtrl.lua:3534–3534`；key TString `0x28760e32ff0`="GetSkillLevelInMax"；常量区相邻 TString `0x28760e394a0`="HeroSkillUtil"、`0x28760e50a80`="GetSkillLevelInMaxNewData"。
- `TextClient`：`Text_Hero_Skill_GetPath_Title1/2/3`；`Hero_Skill_Learn_Tip3`“英雄20级，激活2级天赋后解锁。固有技10级可装配。”；`Text_DreamTeam_TalentTwo`“技能槽2未解锁，请激活天赋2并升级固有技能到10级后尝试”。

## 2. 文档

- 清单 D15 行追加 R164 进展；README §135、update-record §160、CS Round 164。
