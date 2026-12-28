# 传奇殿堂 / 英杰 / 传说信物兑换 实机证据 — Round 87（2026-12-28）

## 1. 入口与界面（已实机，无 Lua 报错）

- 英雄面板（`Menu_HeroListN`）左上“传奇殿堂”按钮（410,45）→ 15:23:50 `Open stack UI, UIName: Menu_AdvancedSkillHallofLegends`（图 284/r984）。
- **传奇殿堂** 左侧三页签：
  - **传奇战技**（74,112）：切换后列表为空（仅占位盾牌图，无卡牌、无 Lua 报错，图 285/r985）。
  - **传奇战将**（146,257，默认）：卡牌列表 女帝 / 陆逊 / 亚历山大 …（横向滚动，至少 4 张）；每张显示 5 星、“英杰”标签、灰条“**英杰状态未激活**”（带锁图标）；右上角“招募券”图标数量 **0**；底部提示“获取招募券，招募英雄并激活传奇英杰状态”；右下“**招募券兑换**”按钮（图 284/r984、图 286/r986）。
  - **神策战技**（146,382）：切换后列表为空（占位盾牌图，无 Lua 报错，图 287/r987）。
- **招募券兑换**：在“传奇战将”页点“招募券兑换”(1360,978) → 15:24:37 `Open stack UI, UIName: PopupBox_AdvancedHeroExchange`（图 288/r989）：
  - 标题“招募券兑换”，顶部横幅插画 + “奖池预览 >”；
  - 背景故事文本：“所谓传奇，是注定在夜空中永明不堕的闪耀星辰。…”；
  - “兑换”数量 `1`（−/＋ 步进）、进度条、“**传说信物 0/8**”、兑换材料槽（+，空=未拥有传说信物）；
  - “兑换获得”：**传奇英杰招募券 ×1**、**英雄重置券 ×1**；底部“兑换”按钮。
- 网络：切页签/开兑换弹窗时服务端**无对应请求**（仅 15:23:51 客户端又发了一次 `1743 SacredExchangeSkillOpenSkillId` 与 727 点击上报）；数据（招募券 0、传说信物 0/8、英杰状态未激活）为客户端本地默认/配置，**服务端尚未提供传奇殿堂/英杰/传说信物数据**，因此当前为“入口与静态展示可开、玩法未通”的 ⚠️ 状态。

## 2. 与 D13 升红 / 一键升星核查（仍 ⚠️）

- 满星曹操（5★）：英雄面板点星级区“满阶”/星标（1814,265）→ `Menu_HeroUpStarN`：五阶全部金星、五阶选中、进阶效果“曹操属性点 +0”、描述“天下归心效果触发时…”、底部为“**已进阶**”（无进阶/升红/突破按钮；图 283/r983）。→ 升红 1031 不在进阶面板内；本次已加载界面未见 `Req_HeroSurmount_A2S` 入口。
- 升星面板按钮：`m_BtnReturn` / `m_BtnUpgrade`(进阶) / `m_BtnDetails` / `m_BtnGoto` / `m_BtnChipFrom`；**无一键升星（490）按钮**；`HeroOneKeyStarUp` 仅见 net 绑定（`Req_HeroOneKeyStarUp_A2S`），已加载 UI 脚本无调用。
- 结论：D13 仍 ⚠️（升星面板/单步 246 已实机；490/1031/244 UI 未通）。

## 3. D12 技能等级升级按钮（仍隐藏，脚本级证据）

- 曹操弹窗切到 1 号技能 **天下归心**（固有技能）：详情显示“**技能等级 1**”“类型 被动”“触发概率 100%”，描述数值带升级预览 `16.10% ▶ 17.20%`（图 282/r981）；仍无升级按钮/消耗文本。
- 换艳后（hero 4，10 级 2★）打开 `PopupBox_HeroSkillLevelUp`（图 283/r982）：同样无升级按钮 → 非个别英雄问题。
- **脚本级证据（mem11 base 0x30b0c000000 的 `PopupBox_HeroSkillLevelUp.lua`）**：
  - `m_BtnR` 绑定 `OnClickLevelUpBtn`；`OnClickLevelUpBtn`（0x30b18707780）：`enough` 不足 → `JumpUtil.JumpHeroSkillResolve`；足够 → 播 `Play_ui_hero_skill_upgrade` + `GetHeroSkillSlot` → `HeroUtil.CheckStrengThen` → `allSkillItem[selctIndex]:OnLevelUpClick()`。
  - `HeroUtil.RequestHeroSkillLevelUp`（0x30b0ca51380）：校验新手 buff `NBT_OnekeyLvUpSkill`、`GetSkillNetInfo.level`、`GetHeroPrelvBySkillId`、`skillPoints` → `OpenStrengThen` → `Net.RequestHeroSkillLevelUp`（`Req_HeroSkillLevelUp_A2S {heroId, skillId, consume}`，250/251）；服务端 1024/1025 `HeroLvUpSkill` 另行实现。
  - `RefreshUI`（0x30b18706f00）：所选技能 `R14` = `HeroTeamUtil.GetHeroSkillNetDataByTeamType(skillId, teamType, R5, heroData)`（默认分支 → `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；`A21 := HeroDataCtrl:GetSkillLevelInMax(...)`；`m_BtnR:SetVisible(not A21)`、`m_LabNumAfter:SetVisible(not A21)`、`m_PanHint:SetVisible(A21)`；`A21` 为真时跳过费用块（`m_LabCost` 不赋值）。当前 `A21` 为真 → 按钮/费用被隐藏。
  - `GetSkillLevelInMax`（`HeroSkillData.lua` 0x20f18e4f300 L1187-1267 等）返回 `equipSkillIndex` / `tuPoIndex` 或 nil（与天赋 `HTET_SkillUnlock`/`GetTalantActive`/`equipSkillIndex`/`tuPoIndex` 相关）；`HeroDataCtrl` 中为薄包装（0x30b0ee3b480）。条件细节仍未完全打通。
- 结论：**入口存在于客户端脚本（升级按钮/请求都有），但 `m_BtnR` 当前对所有测试英雄均隐藏**；1024/1025 仍未实机 → D12 保持 ⚠️。

## 4. 截图

- 282 `r981`：技能弹窗切到 天下归心（技能等级 1、16.10%→17.20%、无升级按钮）。
- 283 `r982`：艳后 `PopupBox_HeroSkillLevelUp`（同样无升级按钮）。
- 284 `r983`：满星曹操进阶面板（“已进阶”，无升红/突破）。
- 285 `r984`：传奇殿堂-传奇战将（女帝/陆逊/亚历山大、英杰状态未激活、招募券 0、招募券兑换）。
- 286 `r985`：传奇殿堂-传奇战技（空列表占位）。
- 287 `r987`：传奇殿堂-神策战技（空列表占位）。
- 288 `r989`：招募券兑换 `PopupBox_AdvancedHeroExchange`（传说信物 0/8、传奇英杰招募券 ×1、英雄重置券 ×1）。
