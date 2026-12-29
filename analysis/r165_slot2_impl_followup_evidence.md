# Round 165（2026-12-29）：D15 第二装配槽判定源——`GetSkillLevelInMax` 实现体追查（增量；仍未定位；仅勘查）

## 0. 本轮增量发现

- **`GetSkillLevelInMaxNewData`**：指针分析（`r162mem`）全堆仅 1 处 proto 引用 = `HeroDataCtrl.lua:3535`（与 3534 同型转发包装）。
- **`GetHeroSKillSlotId`**（Title2 中 `slotId` 来源）：被 10 个 proto 引用——`HeroMgr:590`、`HeroDataCtrl:2836/2870/3005/3061/3166`、`BattleHeadUtil:55`、`OutsideUtilPresetTeam:1449/1489`、`LostRuinData:591`——**同样没有任何定义 proto**（不是普通全局/局部函数）。与 `GetSkillLevelInMax` 现象一致 → 这些 `mgr.hero.Data.*` 方法应来自**统一表格/混入**（或非当前 Lua 堆的提供者），而非脚本内 `function …` 定义。
- **`HeroSkillUtil.lua` line 299–319 / 327–344**（曾候选实现）经反汇编确认是“**是否满级 + maxLevel**”辅助：
  - 299–319：`GetSkillNetInfo(skillId, heroId)` → `qualityCfg.maxLevel`；若 `mgr.practice.data:GetPracticeHeroSkillLv(skillId)` 有效且 `<= maxLevel` 返回 `true,maxLevel`，否则按 `netInfo.level <= maxLevel` 返回布尔 + `maxLevel`；
  - 327–344：同型但入参用 `GetSkillNetInfoByHeroData(skillId, heroData)`。
  - → 非 `GetSkillLevelInMax` 本体（后者返回的应是“技能等级”数值，供 Title2 `finish` 真值）。
- **`HeroSkillUtil` 其余 27 proto** 亦无 `GetSkillLevelInMax` 定义（行 13–517：品质/升星/升阶消耗/升级消耗/重置冷却/返还比例等）。
- 汇总（D15 判定链）：`HeroMgr:590–820` Title2 `finish = GetSkillLevelInMax(slotId, heroId)`（R164）→ `slotId`=该槽技能 id（`GetHeroSKillSlotId`）；`GetSkillLevelInMax`/`GetHeroSKillSlotId` 实现体均未在已加载 Lua 堆中找到定义 proto（只有调用点与 `HeroDataCtrl:3534/3535` 转发包装 + 表项 key→wrapper closure）→ **判定数据源仍未定位**。
- 本轮**无代码/单测/存档改动**；测试保持 **199 OK**；存档干净（15 英雄/22 道具/7003=150/coins15=1000013746）。

## 1. 下一步（R166，按监督优先级决策）

- D15 判定源再尝试（限时 1 轮）：解析 `HeroDataCtrl:3534` 包装的 **upvalue 名称/表**（Proto upvalue 描述区）或对 `mgr.hero.Data.GetSkillLevelInMax` 运行时打点/内存表扫描，确认实现函数；若仍不可得，**按监督指示转**：
  - **觉醒 5294+**（若 `apk_net_pb` 可补 schema / 可从客户端 Lua 常量还原消息结构）；
  - **D10 复刻/抽卡剩余项**（复刻日历仅预览/推荐、无选池/抽卡入口的既有结论下，找其它可推进项）；
  - D16 仅在入口明确且一轮可闭环时做 **3618 分解**或 **3655 拓印**；重置成功弹窗返还明细留待结构对齐后再称闭环。

## 2. 文档

- 清单 D15 行追加 R165 进展；README §136、update-record §161、CS Round 165；证据本文件。
