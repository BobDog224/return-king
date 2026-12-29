# Round 166（2026-12-29）：D15 判定源终判（`GetSkillLevelInMax` 实现体不在已加载 Lua proto）+ 觉醒 5294+ 可行性判定（本版本无文本/配置 → 不可实机）

## 0. 结论（仅勘查；无代码/单测/存档改动；199 OK）

### A. D15 第二装配槽——`GetSkillLevelInMax` 实现体终判（未定位 ⚠️）

- 承接 R163–R165：`HeroMgr:590–820` Title2 `finish = GetSkillLevelInMax(slotId, heroId)`（R164）；`GetSkillLevelInMax` 仅 6 个引用 proto（`HeroMgr:590`、`HeroDataCtrl:3534/3535` 转发包装、`HeroDataCtrl:3061`、`HeroSkillData:1187`、`Menu_HeroSkillDetail:241`），无定义 proto（R164/R165）。
- **R166 穷尽验证**：
  1. 堆中有**两个** `GetSkillLevelInMax` TString（`0x28760e32ff0` 与 `0x28760e50a80`）；对两者全部引用做常量下标上限 300 的指针扫描：tstr1 9 refs→5 个 K proto（同上）、tstr2 5 refs→仅 `HeroDataCtrl:3535`（NewData 包装）→ **没有任何定义 proto 引用该名**。
  2. `HeroSkillUtil.lua` 全 27 proto 完整常量检查：**无 `GetSkillLevelInMax`/`NewData` 常量**（R165 已确认 299/327 为“是否满级+maxLevel”辅助）。
  3. 表项（key="GetSkillLevelInMax" → closure `0x28760e93680`，proto=`HeroDataCtrl:3534`）是**转发包装**，其 `GETTABUP upval0.GetSkillLevelInMax` 指向的 upvalue 表/实现体未能在 Lua 堆中定位（疑 C#/xLua 侧或非当前堆的提供者）。
- → **判定数据源仍未定位**；R156 现象（552 `hero.skill(7)`/`heroInfo.skill(13)` 200063 Lv10/阶10/category=2 正确下发，但 Title2 finish 仍 falsy）的根因待后续（建议后续用 Frida 运行时对 `HeroDataCtrl:3534` 转发目标/符号打点，或运行时内存表扫描；本轮到此为止，按监督不再无限扩展）。
- 补充：本轮未再对客户端做注入/抓包；D15 口径保持“判定源未明，第二装配槽实机未闭环 ⚠️”。

### B. 觉醒 5294+ 可行性判定（schema 不可补 → 保持未实现 ⚠️）

- `pc_proto_ids`：5294/5295=`HeroAwakenLevelUp`、5296/5297=`HeroAwakenUnlockSkill`、5377/5378=`HeroAwakenExchangeItem`、839=`HeroTalentReset`、837=`HeroTalentUp`。
- `apk_net_pb` 无这些消息的 descriptor（R154 已注）；APK 内与 awaken 相关仅 3 个名人（celebrity）觉醒贴图资源，无 hero awaken 资源。
- 客户端数据核查（本版本 1.28）：
  - `TextClientzh_CN.pbin` 中 key 含 `awaken` 的条目 **0 个**（“觉醒”文本均为名人/内政官 `Celebrity_Awake_*`、`Mingren_Huiji_Juexing_*`）；
  - `decrypted_pbin` 无任何 `HeroAwaken`/`Awaken` 配置表（仅 `TextErrorCode.pbin` 出现 `awaken` 错误码）；
  - 运行内存中 `HeroAwaken*` 仅出现在 **net 协议名注册表**（`net__gen__completion` 一类），另有零散 `awaken`/`isAwake`/`enAwake` 字段名串（非当前 UI 可用证据）。
- → 本版本客户端**没有可进入的英雄觉醒 UI/文本/配置**，协议 schema 亦不可从 APK 补全 → **无法按官方字段实现与实机验收**；按监督口径保持“觉醒 5294+ 未实现 ⚠️（schema 缺失 + 本版本客户端无觉醒文本/配置）”。

### C. 下一批（R167，按监督优先级）

- **D10 复刻/抽卡剩余项**：下一轮优先核实 **复刻池（411/412/413/511/512/513）在招募页限时池中是否可直接抽卡**（R152 已把 6 池并入热更 1288；若招募页出现对应限时池 → 以既有 492 抽卡链路实机验证“复刻抽卡”并补证据；若仍无入口则记录可复核证据）。其次 D10 连续招募滑块（`continueRecruitNum` 入口是否在可见池出现）等。
- D16 仅在入口明确且一轮可闭环时做 3618 分解/3655 拓印；D15 判定源如后续有运行时打点条件再续（不无限扩展）。
