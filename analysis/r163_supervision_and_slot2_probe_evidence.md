# Round 163（2026-12-29）：监督口径修正（D16 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️）+ D15 第二装配槽判定源定位进展

## 0. 监督口径修正（立即执行）

- 监督意见：R161（`dd27aac`）3659→3660 主流程已实机，但 `PopupBox_EquipageResetSucc.lua:161 config nil`、3660 返还明细字段未对齐 → **D16 该条口径须为“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”**；R162 修好结构并实机无报错后再称“重置闭环”。
- R162 实际结果：仅定位 `config nil` 根因为合成雕纹 `attId` 非法（换合法 10101/10102 后 `config nil` 消失，但合成数据下仍报 `ResetSucc.lua:160` 局部错误）→ **尚未达到“成功弹窗无报错”**，按监督口径不称“重置闭环”。
- 已改文件（提交 `1bc128e`，已推送）：
  - `docs/official-parity-checklist.md`：D16 行 → **“R161 重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”**（R162 段改为“成功弹窗返还明细仍未对齐 ⚠️”）；CS Round 161/162 标题、HEADER 同步。
  - `README.md` §132/§133 标题、`docs/update-record-plan.md` §157/§158 标题；并追加“监督口径（R163 修正）”注记（成功弹窗无报错实机验证前不称“重置闭环”）。
  - 脚本 `analysis/r163_wording_fix.py`；校验：三文件除否定性注记外无“重置闭环/重置实机闭环”表述。
- 下一轮（R164）起按监督要求回到用户最高优先级：**D15 第二装配槽判定源 / 觉醒 5294+（schema 可补时）/ D10 复刻/抽卡剩余项**；D16 仅在入口明确且一轮可闭环时做 3618 分解或 3655 拓印，不无限扩展。

## 1. D15 第二装配槽判定源——本轮定位进展（运行时 Lua 堆 + 反汇编）

- 素材：Frida 导出的运行中 1GB Lua 堆 `analysis/r162mem/arena.bin`（base `0x2875e000000`，脚本 `analysis/r162_dump_mem.py`），`mem_lua.chunk_protos/consts/disasm` 解析。
- **找到条件文案 key**（TextClient）：`Text_Hero_Skill_GetPath_Title1` = `{0}达到{1}级`、`Text_Hero_Skill_GetPath_Title2` = `{0}技能达到{1}级`、`Text_Hero_Skill_GetPath_Title3` = `激活天赋{0}阶`（即 R156 工具提示的三行）。
- **找到构建者**：`@./Module/Hero/HeroMgr.lua.bytes` proto **line 590–820**（k=102, code=552）——get-path 条件列表构建（`CheckUnlockAndShowTips`/`finish`/`jumpCall`），常量为：
  - 英雄等级：`GetHeroSkillSlotUnlockLv` → `level` → `Text_Hero_Skill_GetPath_Title1`（K47/48/52）；
  - **技能等级**：`Data:GetHeroSKillSlotId(...)` → **`mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`**（K62/63/64；disasm 224–236：`slotId=Data:GetHeroSKillSlotId(heroId, Data.inherentIndex)`，`lvl=mgr.hero.Data:GetSkillLevelInMax(slotId, heroId)`）→ `GetHeroSkillSlot(...)` → `cfg:GetCombatHeroSkillConfById(skillId).skillName` → `Text_Hero_Skill_GetPath_Title2`；
  - 天赋：`GetHeroTalentFirstOnType(...HTET_SkillUnlock)` → `GetTalantActive(...)` → `Text_Hero_Skill_GetPath_Title3`。
- **`GetSkillLevelInMax` 的引用（指针分析）**：仅 6 处 proto 引用该字符串——
  - `HeroMgr:590`（构建 get-path 条件，本处）；
  - `HeroDataCtrl:3534`（k=1/code=8：`GETTABUP <table>.GetSkillLevelInMax(a,b,c,d)` 转发）与 `HeroDataCtrl:3535`（`...NewData` 转发）；
  - `HeroDataCtrl:3061`（槽位解锁态：`mgr.hero.Data:GetSkillLevelInMax(slotId, heroData, inhData, true)`）；
  - `HeroSkillData:1187`（`GetSkillLevelInMax(slotData.id, heroId)`）；
  - `Menu_HeroSkillDetail:241`。
  → 说明实现**不是全局函数**（无全局定义 proto），而是通过某个 table 字段/注册表提供（内存 0x28760e50a98 处函数名登记区见 `GetSkillLevelInMax`、`GetSkillLevelInMaxNewData`、`GetHeroSKillStageBySacredNum`… 相邻）。**实现体数据源尚未定位**（下一步：解析转发 proto 的 upvalue/table、或对 `mgr.hero.Data.GetSkillLevelInMax` 运行时打点确认读取字段；再对照 552 的 `heroInfo.skill(13)`/`hero.skill(7)`/`heroSkills` 等，解释 R156 注入 Lv10/阶10 仍“前往”）。
- 本轮无 D15 代码/单测改动；测试保持 **199 OK**。

## 2. 证据 / 文档

- 脚本：`analysis/r163_wording_fix.py`（口径修正）、`analysis/r162_dump_mem.py` + `analysis/r162mem/arena.bin`（仅本地）。
- 文档：清单 D16 行/HEADER/CS Round 161–162 标题；README §132/§133 + 监督口径注记；update-record §157/§158 + 注记；本轮新增 README §134、plan §159、CS Round 163。
- 提交：`1bc128e`（口径修正）已推送；本证据与 R163 文档随本轮第二个提交推送。

## 3. 下一批（R164）

**D15 第二装配槽判定源**：继续定位 `GetSkillLevelInMax(skillId, heroId)` 实现（upvalue/注册表/运行时打点）→ 修正 552 对应字段 → 实机验证 `PopupBox_ItemGetWay` “兵者诡道技能达到10级 已达成” 并完成第二装配槽装配（1018 slot=1）。若 D15 受阻则看 **觉醒 5294+**（schema 可补时）或 **D10 复刻/抽卡剩余项**。D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印；`ResetSucc` 返还明细留待结构对齐后再称闭环。
