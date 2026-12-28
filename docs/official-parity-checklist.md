# 正式服级玩法验收清单（Official Parity Checklist）

> 权威验收清单 · 目标 `goal-aebfb24c-a975-4b9d-9d57-ec80bd1955fd`（active，自动续行）
> 规格来源：官方正版 1.28.0.66 客户端、真实抓包（`analysis/official_*`）、可读官方配置表（`analysis/decrypted_pbin`）、
> 更新记录与客户端 UI 实测。最后核对：**Round 93（2026-12-28）**：**H3/H4 入口勘查（无代码改动，121 项测试保持全绿）**——① 主城顶部「活动」→ `Menu_EventNew`（活动中心，图 305/r1060）：**打开但内容空白**（仅标题/货币栏/竖线，无活动条目，无 Lua 报错，服务端无请求）；② 顶部「新君专属」→ `PopupBox_EventList_UGUI`（图 306/r1062）：**同样空白**；→ H4 活动中心/新君专属入口可开但**无活动数据**（活动系统为数据驱动，服务端仅热更过 HeroRecruitGeneralPool 1379），不伪造活动/假按钮，H4 记 ⚠️/❌；③ 顶部「势力」→ `Menu_PowerValueDetail`（势力详情，正常）；左下卷轴 (84,933) → `PopupBox_Video`，客户端报 `PlayerAndAllianceShortInfoMgr.lua:126 attempt to index a nil value`（`requestNetCallback`），同时服务端对 `1445` 回 generic-empty `1446`（seq 79/80）→ **新缺口 H10：ShortInfo 短信息回调数据缺失（1445/1446）**；④ H3 里程碑入口：主城顶部（势力/活动/新君专属/尊享/商城）未找到里程碑入口，仍待定位；⑤ 无代码改动，121 项测试保持全绿；证据 `analysis/event_center_recon.md`；图 305–307。以下为 Round 92 内容：**Round 92（2026-12-28）**：**D12 最后一轮聚焦定位 + 边界结论（无代码改动，121 项测试保持全绿）**——① 实验：把候选技能 200067（TE_10780067=天下归心）加入 曹操(18) `heroes[].skills` 与 `p.skills` 后重启实机，技能弹窗仍无升级按钮/费用（图 304/r1050），无 Lua 报错；实验已回退（hero18 skills 恢复 [200065, 200008]、p.skills 14 条）；② 已核对：`GetHeroSkillSlot` 按配置取主将/固有槽位、其余遍历 `heroData.heroSkillSlot(21)`；`GetSkillNetInfo` 读 `skill.equipHero`（R90 已补发仍不足）；`HeroSkillCategory` 枚举（ResKeywords：HSC_InherentSkill=1 固有、HSC_GeneralSkill=2 主将、HSC_EquipSkill=3 装配）与 `heroSkillSlot(21)` 未见决定性影响；`GetSkillStatus` 为弹窗自身方法；③ **边界结论（D12 保持 ⚠️）**：服务端 1024/1025 `HeroLvUpSkill`（及 250/251 `HeroSkillLevelUp`）已实现并有单测；客户端脚本存在升级按钮 `m_BtnR`→`OnClickLevelUpBtn`→`HeroUtil.CheckStrengThen`→`Pan_HeroSkill:OnLevelUpClick`→`HeroUtil.RequestHeroSkillLevelUp`→`Req_HeroSkillLevelUp_A2S`；当前数据下 `m_BtnR` 始终隐藏（`RefreshUI` 的 `A21:=GetSkillLevelInMax(...)` 条件未满足或 `R14` 技能网数据为 nil），**根因未明；1024/1025 未实机；不宣称技能升级已完成**；不再在本项空转，后续转 H3/H4 等可实机功能；④ 无代码改动，121 项测试保持全绿；证据追加 `analysis/d12_skill_upgrade_evidence.md` §8；图 304。以下为 Round 91 内容：**Round 91（2026-12-28）**：**D12/D13/D18 入口排查（负结果+新线索，无代码改动，121 项测试保持全绿）**——① D12：`HeroDataCtrl.GetHeroSkillSlot`（0x402b0e4a080 L3166-3191）按配置取 主将/固有 槽位，其余槽位遍历 `proto_Hero.heroSkillSlot(21)`；服务端未下发 `heroSkillSlot(21)`（现有英雄仅 2 技能=主将+固有，与配置一致暂未改）；`equipHero(6)` 已补发仍不显示升级按钮，`m_BtnR` 隐藏原因仍待定位（R14/`GetSkillLevelInMax`）；1024/1025 未实机，D12 ⚠️；② D13：曹操英雄面板右上两图标——(1753,161) 显示「兵种专精 - 剑士、弓兵」tooltip（图 302/r1041，非升红入口）；(1837,161) 无新 UI；升红 1031/一键升星 490/合成 244 入口仍未找到，D13 ⚠️；③ D18：传奇殿堂「前往招募」→ `Menu_HeroLotteryMain_UGUI`（常规点将台英雄招募：万里江山/问鼎/割据/群雄/新人特选/潜龙出渊/普通招募，图 303/r1044），未见解锁专属“传奇英杰”池；英杰激活仍需 `isCollectorHero=true` 收藏英雄（未解密配置，未伪造）；D18 ⚠️（招募券兑换 1804/1805 已实机 ✅）；④ 技能管理界面（图 301/r1040）：带英雄上下文显示 可装配 0/1 / 已装配（避芒击惰·曹操）/推荐阵容/详情，数据刷新正常；⑤ 无代码改动，121 项测试保持全绿；证据追加至 `analysis/d12_skill_upgrade_evidence.md` §7 与 `analysis/legend_hall_exchange_evidence.md` §5；图 301–303。以下为 Round 90 内容：**Round 90（2026-12-28）**：**D12 收尾继续（负结果）——补发 `proto_HeroSkill.equipHero(6)`（heroInfo.skill(13) 与 hero.skill(7) 两处，如 200065→[18] 曹操、200016→[14] 孙武）；实机曹操技能弹窗仍无升级按钮（图 300/r1030）→ `m_BtnR` 仍隐藏，`GetSkillLevelInMax`/`GetSkillStatus` 条件未满足或依赖其它数据，1024/1025 仍未实机；D12 保持 ⚠️；全量数据/脚本证据见 `analysis/d12_skill_upgrade_evidence.md`；121 项测试全绿**——① 客户端 `HeroDataCtrl.GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`；服务端 `_skill_equip_heroes` 由 `p.heroes[].skills` 反查并写入 `equipHero(6)`（兼容旧档 `HERO_SKILLS`）；② 实机 15:46：重启默认配置，曹操 `PopupBox_HeroSkillLevelUp` 仍只显示 对酒当歌/天下归心/+/锁 与 怒气消耗/描述，无升级按钮/费用，无 Lua 报错 → `equipHero` 不是唯一条件；③ 已排除：技能点 `heroInfo.skillPoints(8)=290` 正常、弹窗右上角显示“获得技能点 290”；切换固有技能 天下归心 显示 技能等级 1 与下一级 16.10%▶17.20%（R87 图 282）；曹操/艳后均无按钮；④ 未满足条件候选：`A21:=HeroDataCtrl:GetSkillLevelInMax(...)`（返回 equipSkillIndex/tuPoIndex 或 nil；与 `HTET_SkillUnlock` 天赋/槽位等级/`skillQuality` 配置相关）、`GetSkillStatus`、`proto_Hero.heroSkillSlot(21)`/`proto_HeroSkill.category(5)`；⑤ 单测新增 `test_hero_skill_equip_hero_field_sent` → **121 项全绿**；D18 招募券兑换（R89 已实机）不变；图 300、`analysis/d12_skill_upgrade_evidence.md`。以下为 Round 89 内容：**Round 89（2026-12-28）**：**D18 推进——传奇殿堂「招募券兑换」1804→1805 实现并实机通过（8 个满阶英雄信物=传说信物 → 传奇英杰招募券(2055)×1 + 英雄重置券(2056)×1；扣信物、发券、552+1805、存档/重登保持）；传奇战技/神策战技空因客户端配置表为空（56B）而非服务端缺口；英杰状态激活/前往招募未做（D18 仍 ⚠️）；120 项测试全绿**——① mem14（base 0x402ae000000）定位 `Menu_AdvancedSkillHallofLegends`/`PopupBox_AdvancedHeroExchange`/`PopupBox_AdvancedExchangeConsume`/`ListItem_AdvancedSkillHallofLegends1`；`SacredExchangeSkillData.pbin`/`SacredExchangeSkillOpenData.pbin` 仅 56B（空表）→ 传奇战技/神策战技为空，1744 `skillInfo` 空即一致；② 协议：1804 `SacredExchangeCollectorHero_C2S {1: repeated SacredExchangeConsumeItemInfo{2: repeated ConsumeItemElem{1:itemId,2:itemNum,3:itemType,4:lockAfterExchange}}}`（实机传真实道具 id：19014 孙武信物 7、19018 曹操信物 1）；1805 `{1: ItemArray itemList}`；道具配置：**2055 传奇英杰招募券、2056 英雄重置券**；仅满阶（5★）英雄信物可作传说信物（8 个/次）；③ 实现 `game_logic` 1804→1805：校验满阶信物/总数 8 的倍数/数量/非空，扣信物，发 2055×times + 2056×times，回 `[552, 1805]`，存档；④ 实机 15:41:35（沙箱测试注入 `items['19014'] +5` 使 7+1=8）：`1804 body=22 0a141208100708c6940118011208100108ca94011801` → `SacredExchangeCollectorHero consumed={19014:7, 19018:1} times=1 granted=[{2055:1},{2056:1}]` → 552(6771B) → 1805(37B) → 客户端 `PopupBox_GetItem2`「恭喜获得」传奇英杰招募券×1+英雄重置券×1（图 297/r1024）；回传奇殿堂招募券 0→1（图 298/r1025）；存档 19014/19018 归 0、2055=1、2056=1；重登保持（图 299/r1026）；⑤ 新增 `test_sacred_exchange_collector_hero_1804_consumes_legendary_shards` → **120 项测试全绿**；图 294–299、`analysis/legend_hall_exchange_evidence.md`；⑥ 残留：英杰状态激活需下发 `isCollectorHero=true` 收藏英雄（未解密 CollectorHero/HeroConfig 表，未做）；「前往招募/传奇英杰招募」未做；传奇战技/神策战技客户端配置为空；D18 仍 ⚠️。以下为 Round 88 内容：**Round 88（2026-12-28）**：**修复 246 进阶后进阶面板刷新与信物数量（监督优先项）——246 成功回复顺序改为 `[552 RootAttrNtf, 247]`；`_item_info` 增加 `item_is_cleared(4001)=true` 清客户端道具缓存；实机艳后 2★→3★：`246 body 08041003` → `HeroStarUp hero=4 star=2->3 item=19004 cost=1 left=0` → `552(6773B)` → `247(21B)` → 进阶成功弹窗（图 290/r1002）→ 回面板：一~三阶金星、四阶选中并显示 +20、需求“艳后信物 0/2”（红色刷新），不再提示“请先进阶到四阶”；0/2 点进阶→客户端 `PopupBox_ItemGetWay`“进阶需要的信物不足”（无 246/无错误框，图 292/r1004）；重登保持 3★/0/2（图 293/r1005）；**119 项测试全绿**；成功弹窗“+0” vs 预览“+20”仍按未解决差异保留（客户端旧/新阶 `giveAttrPoint` 取值，官方口径待配置/抓包确认）**——① 根因：客户端 246 回调里立刻 `OnClickSelect→RefreshUI`，552 排在 247 之后时星级仍是旧值；`itemInfo.item` 被 `UserAttrMerger` 按 id 合并保留旧条目（已删的 19016/19004 仍显示旧数量）；② 修复：`game_logic` 246 回复 `[552, 247]`；`player_data._item_info` 前加 `proto.boolean(4001, True)`（`item_is_cleared`，同 `_city_queue_info` 既有做法）；③ 客户端核实：`Menu_HeroUpStarN.OnClickUpgrade` 在 `owned < need` 时 `getPath:ShowView(83)` 引导（不发 246）；`OnClickSelect` 用 `Math.Clamp(…, GetHeroMaxStar(heroId))`；④ 测试：新增 `test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache`，更新 `test_hero_items_starup_stageup` 断言 → **119 项全绿**；图 289–293、`analysis/star_up_refresh_evidence.md`；⑤ 未解决差异（保留）：成功弹窗“属性点 +0” vs 预览“+20”（服务端 246 不改 attr_point；官方是否发属性点待未解密 HeroStar 配置/抓包确认，本轮未改数值）；D13 490/1031/244 UI 未通；D12 1024/1025 未实机。以下为 Round 87 内容：**Round 87（2026-12-28）**：**D12 继续收尾（负结果+脚本级证据：技能弹窗切到固有技能“天下归心”显示技能等级 1 / 16.10%▶17.20%，但升级按钮 `m_BtnR` 仍隐藏；艳后同样无按钮；反汇编确认 `m_BtnR` 可见性=not `A21`，`A21:=GetSkillLevelInMax(...)`、技能网数据取自 `HeroTeamUtil.GetHeroSkillNetDataByTeamType`→`HeroDataCtrl:GetHeroSkillNetData`，条件细节未打通；1024/1025 仍未实机；D12 仍 ⚠️）+ D13 满星曹操进阶面板“已进阶”无升红/突破入口（490/1031/244 UI 仍未通；D13 仍 ⚠️）+ 新发现：英雄面板“传奇殿堂”→ `Menu_AdvancedSkillHallofLegends`（传奇战技/传奇战将/神策战技；女帝/陆逊/亚历山大卡、英杰状态未激活、招募券 0）→ 招募券兑换 `PopupBox_AdvancedHeroExchange`（传说信物 0/8、传奇英杰招募券×1、英雄重置券×1），全程无 Lua 报错、无对应服务端请求（数据为客户端默认，玩法未通）；118 项测试全绿**——① 技能弹窗 r981（天下归心）：技能等级 1、类型 被动、触发概率 100%、描述 16.10%▶17.20%，无升级按钮/费用；r982 艳后同样无按钮；② 脚本（mem11 `PopupBox_HeroSkillLevelUp` 0x30b18706f00 RefreshUI）：`m_BtnR:SetVisible(not A21)`、`m_LabNumAfter/m_PanHint` 与 A21 互斥；`A21 := HeroDataCtrl:GetSkillLevelInMax(...)`；技能网数据 `R14 = HeroTeamUtil.GetHeroSkillNetDataByTeamType(skillId, teamType, R5, heroData)`（默认 `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；`GetSkillLevelInMax` 返回 `equipSkillIndex`/`tuPoIndex` 或 nil（与 `HTET_SkillUnlock` 天赋/槽位相关），当前为真 → 按钮隐藏；③ D13：满星曹操星标区→ `Menu_HeroUpStarN` 五阶全金、底部“已进阶”（图 284/r983，无升红/突破/一键升星按钮）；490 仅 net 绑定、1031/244 UI 未通；④ 新发现：`Menu_AdvancedSkillHallofLegends`（图 285–287/r984–987）三页签：传奇战技（空）、传奇战将（女帝/陆逊/亚历山大 5★“英杰”、英杰状态未激活、招募券 0、提示“获取招募券，招募英雄并激活传奇英杰状态”）、神策战技（空）；招募券兑换→ `PopupBox_AdvancedHeroExchange`（图 288/r989：兑换数量 1、传说信物 0/8、兑换获得 传奇英杰招募券×1+英雄重置券×1、奖池预览）；服务端未实现该模块数据/兑换（无对应请求）→ 新增 D18 ⚠️；⑤ 无代码改动，118 项测试全绿；`analysis/legend_hall_evidence.md`。以下为 Round 86 内容：**Round 86（2026-12-28）**：**D13 进展——升星/进阶面板 `Menu_HeroUpStarN` + 单步进阶 246 实机（腓力四世 3★→4★：247+552、`PopupBox_HeroStageUpSuccess_UGUI` 进阶成功、存档 star=4、信物 19016 2→0）；「属性点 +0/+20」差异已定位为客户端成功弹窗按旧阶配置 `giveAttrPoint` 取值（mem13 反汇编）；一键升星 490/升红 1031/合成 244 的 UI 入口仍未定位（D13 仍 ⚠️）；118 项测试全绿**——① 实机 15:16:53 英雄面板（`Menu_HeroListN`）选腓力四世（星 3）→ 点星级“+”→ `Menu_HeroUpStarN`：一~三阶金星、四阶选中、五阶白星、进阶效果“腓力四世属性点 +20”、需求“腓力四世信物 2/2”（图 279/r972）；② 15:17:04 点“进阶”→ `CSHeader type=246 body=4 08101004`（heroId=16, aimStar=4）→ 服务端 `HeroStarUp hero=16 star=3->4 item=19016 cost=2 left=0` → `247(21B)` + `552(6777B)` → 客户端 `PopupBox_HeroStageUpSuccess_UGUI`“进阶成功”（图 280/r973：属性点 +0、战力 7070）；存档 `heroes[id=16].star_level=4`、`items['19016'] 2→0`；③ “属性点 +0/+20”来源（mem13 base 0x20f16000000，弹窗打开时 dump）：成功弹窗 `InitUIWithParam{_starClassLvOld=oldLv,_starClassLvNew=newLv}`，`RefreshUI` 显示 `GetStarCfgDataByKey(_starClassLvOld).giveAttrPoint`（旧阶=3→0）；预览显示 `GetStarCfgDataByKey(selectIndex).giveAttrPoint`（目标阶=4→+20）；服务端 246 不改 `attr_point`；官方是否升星发属性点待核对（暂不臆造）；④ 一键升星 490：客户端有 `HeroOneKeyStarUp`/`Req_HeroOneKeyStarUp_A2S`，已加载 UI 脚本未见调用；`m_BtnStar`→`OnClickStarBtn` 打开的是进阶面板（按钮 进阶/详情/前往/信物来源，无一键升星/升红）→ 490 入口未定位（仅单测）；升红 1031（`Req_HeroSurmount_A2S`）UI 未实机；合成 244 未实机；⑤ 无代码改动（118 项测试保持全绿）；图 279–281；`analysis/d13_star_up_evidence.md`。以下为 Round 85 内容：**Round 85（2026-12-28）**：**D12 进展——技能管理界面 `Menu_HeroSkillListN` 修复 refreshTime nil 报错（1743→1744）并实机打开；技能等级升级按钮仍隐藏（D12 仍 ⚠️）；G4 回城/撤回实机入口定为“Android 模拟器入口不可达”边界（不再空转）；118 项测试全绿**——① 主城底栏“技能”打开 `Menu_HeroSkillListN` 时 `HeroSkillData.lua:73` 报 `attempt to perform arithmetic on a nil value (local 'refreshTime')`：根因是登录时 1743 `SacredExchangeSkillOpenSkillId` 被 generic-empty 回复 → 1744 无 resetTimestamp/skillInfo；实现 1743→1744 `{2: skillInfo(空，圣物兑换技能活动未开放，自建边界), 3: resetTimestamp(now+7d，自建)}`；实机 15:12:08 `1744 (27 bytes) resetTimestamp=1799046728` → 15:12:57 打开技能管理界面**无 Lua 报错**（图 276/r965）；② 该界面：已获得 14 技能/列表/筛选/查看 → `Menu_HeroSkillDetail`（图 277/r966）；“+” → `Popubox_HeroSkillStage` 升阶弹窗（进阶，D4 已 ✅；图 278/r967）；③ mem11（base 0x30b0c000000）反汇编 `PopupBox_HeroSkillLevelUp`：`m_BtnR`→`OnClickLevelUpBtn`→`HeroUtil.CheckStrengThen`→`Pan_HeroSkill:OnLevelUpClick`；`HeroUtil.RequestHeroSkillLevelUp` 校验新手 buff/技能等级/技能点后发 `Req_HeroSkillLevelUp_A2S`（250/251；另有 1024/1025 HeroLvUpSkill，服务端已实现）；RefreshUI 按 `not GetSkillLevelInMax(...)` 控制 `m_BtnR` 显示，当前隐藏（r962）→ 等级升级入口仍未通（D12 仍 ⚠️）；④ **G4 边界**：R76–R85 多轮实机+静态核查（多选/操控 HUD `Hud_Common_Army` `m_TogSelect`/`m_BtnRecall`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig 16 召回行、F/F2 快捷键在模拟器未启用、`NFUE_TroopsRecall=140` 不充分）→ **回城/撤回操作入口在 Android 模拟器不可达**；撤回/回城服务端仅单测；G4 仍 ⚠️（回城动画/行军文案/982 其它 action/多路径点未做）；⑤ 新增 `test_sacred_exchange_skill_open_1743_replies_reset_timestamp` → **118 项测试全绿**。以下为 Round 84 内容：**Round 84（2026-12-28）**：**204/205 任务领奖修复实机通过（旧档 rewardStatus=0 误拒 → 旧档迁移为可领；204 → 205 rewarded + 552；奖励入账/存档一致/重登保持；防重复单测；117 项测试全绿）**——① 根因并更正 Round 82 表述：204/205 handler 原本已存在（`game_logic.py`），但要求 `task_status==3 and task_reward_status==1`；旧档 `110010` 为 status=3、reward=0 → 客户端显示可领而服务端回 `TASK_NOT_CLAIMABLE` errorCode=1 → `protoId: 204 errorCode: 1`（图 268）；② 修复：`Player.__post_init__` 旧档迁移（status=3 且 reward∉{1,2} → 1）、`_task_info` 归一 reward_status；204 受理 status=3 且 reward∈{0,1}，拒未完成/已领（reward=2）；发奖入账（资源 1..4 到上限、银币15+1000、钻石1+20）；`reward_status=2`；主线领奖推进下一章（保留旧章记录合并）；205 body = taskId + ItemArray（资源 101..104 ×5000）；回 `[205(rewarded), 552 RootAttrNtf]`；③ 实机 15:01:28：`204 seq=57 body=4 08badb06` → `GetTaskReward task=110010 granted` → `task chain advanced to chapter 2 (main task 210010)` → `205 (55B) note=rewarded` + `552 (6785B)` → 客户端 `PopupBox_GetItem2`“恭喜获得”木材/肉/石料/金矿各 5000（图 272/r952）；**无 204 错误弹窗、无 Lua 报错**；存档 `chapter_id=2, main_task_id=210010, task_reward_status['110010']=2, ['210010']=1`，资源 1..4 1387006→1392137 等（+5000 领奖 + 产出），钻石 999999999→1000000019（+20）、银币 999999999→1000000999（+1000）；确认后任务面板推进“第1章 重整旗鼓”（图 273/r953）；④ 重登（15:01:59 force-stop → 15:02:55 r954）：登录成功，面板/余额/存档保持（图 274）；⑤ 新增 `test_get_task_reward_204_claim_duplicate_and_persist`（旧档迁移、205 itemArray、入账、章节推进、重复拒绝 errorCode=1 且余额不变、重登保持）→ **117 项测试全绿**；H1 仍 ⚠️（真实条件链未做；第2章面板显示章节奖励预览、领取入口待复核）。以下为 Round 83 内容：**Round 83（2026-12-28）**：**F3 “部队加成”页签实机显示兵种名+五项加成（buffers(6)：SoldierType 剑士101/枪兵102 + BRBT 1-5；数值为自建百分比并逐项标注；F3 仍 ⚠️）**——① `player_data._battle_side_performance` 新增 `buffers` → `BattleReportTeamPerformance.buffers(6)`（`BattleReportSoldierTypeBuffer{type, buffers:[{BRBT type, double value}]}`）；我方剑士(101)：0.05/0.02/0.03/0.02/0.05；敌方枪兵(102)：0.02/0.01/0.02/0.01/0.03；② 实机 14:55:26 `846` → 先 `1471(604B)` 后 `847` → `PopupBox_MailBattleAssemblyDetail`；**图 269/r942 部队加成**：兵种 **剑士 vs 枪兵**；**武力攻击 +5.0%/+2.0%、谋略攻击 +2.0%/+1.0%、武力防御 +3.0%/+2.0%、谋略防御 +2.0%/+1.0%、生命 +5.0%/+3.0%**；无 Lua 报错；③ 百分比格式实测：value×100（首轮 5.0→+500.0%，r940 图 270；改小数后正确）；**自建标注**：兵种名来自真实 SoldierType(101 剑士/102 枪兵)，五项数值为自建百分比（非官方战斗回放/非英雄真实属性），仅“队伍加成”组有数据；④ 数据统计/技能详情无回归；116 项测试全绿（断言更新）。以下为 Round 82 内容：**Round 82（2026-12-28）**：**F3 “部队加成”数据源定位（mem10：HeroForBattleReport.property(4)/buffInfo(5)/armsBuffInfo(6) + BattleReportTeamPerformance.buffers(6)，尚未下发）+ G4 `Hud_Common_Army` 多选/召回 HUD 静态核查（召回按钮属多选/操控 HUD，入口待查）+ 新发现 204 任务领奖未处理弹窗**——① 战报详情弹窗/部队加成页打开时抓 mem10（base 0x5613e000000，源 1482 含 Pan_MailBattleAssemblyDetail_P1/P4、PopupBox）；P4 `_ParseHeroProperty`(0x56146868800) 读各英雄 `hero.property`（HeroPropertyForBattle{type,value}）、`_ParseDataTemplate` 读 `buffInfo(5)`/`armsBuffInfo(6)`（HeroBufferCollectInfo{type,value,modules}）、`_ParseDataTemplate('buffers')` 对应 `BattleReportTeamPerformance.buffers(6)`（BattleReportSoldierTypeBuffer，疑“兵种”行）；BattleReportBuffType：物理攻击1/谋略攻击2/物理防御3/谋略防御4/HP5；服务端目前均未下发 → 部队加成仍空（图 263）；② `Hud_Common_Army`：`m_BtnRecall` 属多选/操控 HUD（`m_TogSelect`/TogMulSelect、`m_TogDeFensive`、`m_TogBlockEnemy`），可见性函数 0x48868ca2480 在 Outside 且非奇迹/阵营战时 SetVisible(true)；`OnClickBtnRecall` 函数体不在 mem8/mem10；右侧 `HudCommon_RightPanelArmyList`（188 protos）与 `HudCommon_OutsideRightPanel`('armyList') 为部队列表面板；实机选中单队仍无多选/召回 HUD，入口未定位；撤回/回城仍仅单测；③ 新缺口：误触任务星标发 `204 GetTaskReward` → 服务端 generic-empty → 客户端弹 `protoId: 204 errorCode: 1`（r930，图 268），204/205 任务领奖未实现；④ 116 项测试全绿。以下为 Round 81 内容：**Round 81（2026-12-28）**：**G4 键盘快捷键接收诊断（KEYCODE_M 不开邮件 → 模拟器快捷键未启用，F/F2 回城路线不可用；回城/撤回入口仍未通，仍 ⚠️）**——① 14:46 关闭奖励弹窗后发 `input keyevent 41`(M=邮件快捷键) → r922（图 267）仍世界地图（二次确认点击误选金矿显示金矿面板）、logcat 无 Menu_MailList、服务端无邮件请求 → adb 按键未送达快捷键处理；② 源码：`GameKeyBoardMgr.InputKeyboardHanlder`（0x4885dc8ed00）首行 `if not IsOpenKeyBoardInput() then return end`，`OnInit` 仅 IsOpenKeyBoardInput() 为真才调度 OnUpdate；`GameKeyBoardUtil` 含 `SysUtil.IsEmulatorDevice`/`isCastrateRightArmyFun` 模拟器门控、`GM_DebugOpenKeyBoard`；→ R80 的 F 键负结果一致，F/F2 快捷键路线在模拟器不可用；③ 回城/撤回入口候选仅剩：多选 HUD `Hud_Common_Army.m_BtnRecall`/`TogMulSelect`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城”(id275,funType3)/“快速召回”(id206,funType831) 前端绑定、PC 模式/`GM_DebugOpenKeyBoard` 开启快捷键；撤回/回城仍**仅单测**；实机未发 1182 EA_Return/EA_Retreat；④ 116 项测试全绿。以下为 Round 80 内容：**Round 80（2026-12-28）**：**G4 回城/撤回入口静态核查（WorldBtnConfig 召回行/自队 funType 集/头盔图标实机无效）+ EA_Retreat(5) 单测补齐（G4 仍 ⚠️；撤回仍仅单测）**——① WorldBtnConfig 含 16 行 `icon_zhaohui`/`icon_recall` 配置（id 8 TE_12220002 funType 775、id 10/130/280 TE_12220032 731、id 62/82 400、id 100 725、id 112-115 721-724、id 131 999、id 275 “全部回城” funType 3、id 206 “快速召回” icon_recall funType 831 等）；`ArmyReturn` 仅 KeyBoardConfig/快捷键（InitBtnList keyBoardItem），非按钮文案；② 自队按钮构建函数（Float_ArmyOptionBtn 0x48867108680）funType 集**不含 funcTypeWithdrawFloatOption**（仅 relation/敌方分支），`IsUnlock(NFUE_TroopsRecall)` 门控的是 funcTypeCallbackFloatOption/All（前置布尔参数 A=4/A=8）；`NFUE_MarchPathPlanning=800` 未解锁也显示 → IsUnlock 对未下发 ID 疑默认放行，140 不充分；③ 实机 60s 行军 `march=9700773964521` +12.5s 点右上头盔图标 (1772,264) → r900（图 265）无选中/无面板/无请求，+12.5s 部队在右边缘头部被裁；头盔图标非召回入口；④ `test_change_entity_action_1182_recall_cancels_march` 增 `EA_Retreat(5)` 分支断言（再次出征→actionType=5→[1183,994,1415,552]、pending 清空、怪物未死）；116 项全绿；实机仍未发出 1182 EA_Return；⑤ **KeyBoardConfig** 行19 “选中部队返回主城”=**F**（`KB_SelectArmyGoHome`→**ArmyReturn**）、行20 多选所有部队=**F2**（ArmyMultiSelect）；实机 14:44 60s 行军 `march=9700773938301` 选中后 `input keyevent 34`(F) → r910（图 266）选中保持、无请求（Android/当前设置快捷键未生效）。以下为 Round 79 内容：**Round 79（2026-12-28）**：**F3 技能详情真实技能明细实机（6 个真实技能：名称/发动次数/增益效果/伤害数）+ G4 回城/撤回入口探索（“i”=取消选中；按钮仍未出现，撤回仍仅单测）**——① F3：`HeroForBattle.skillInfos(5)` 写真实已学技能 + `HeroStatistic4Report.skills(1)` 写每技能 `HeroSkillStatistic4Report{skillId,triggerCnt,damage}`；实机 14:36:08 `846` → 先 `1471(465B)` 后 `847(84B)` → 技能详情页（图 262/r891）显示 **孙武 军神赠礼(发动2/技能概率↑/谋略伤害↑)、灵光乍现(发动1/跳过准备)；曹操 避芒击惰(发动2/武力免伤/伤害提升)、毁灭的预示(发动1/伤害数18000)；腓力四世 胜利的代价(发动2/主动概率↑)、炼天之火(发动1/伤害数18000)**，无 Lua 报错；**自建标注**：技能名/发动次数/增益文本来自真实技能配置，每技能伤害为自建分配（总伤 30000：首技能 40%=12000、其余 60%=18000）；数据统计 30000/22000/8000/2000 仍自建；**部队加成仍空**（图 263/r892，“队伍加成/兵种”+蓝红条，无兵种名/数值）；② G4：60s 行军 `march=9700773929161` +35.1s 选中（图 264/r880，倒计时 00:00:23）；选中后点顶部“i”(1282,191) 结果为**取消选中**（无面板/无请求）；`NFUE_TroopsRecall=140` 已解锁但回城/撤回按钮仍未出现（800 未解锁也显示 → 缺省放行疑）；撤回/回城仍**仅单测**；③ 116 项测试全绿。以下为 Round 78 内容：**Round 78（2026-12-28）**：**G4 行军中点选部队实机成功（绿色选中环+主将头像+行军倒计时 00:00:04→00:00:03/00:00:23）+ `Cant find army` 语义明确 + NFUE_TroopsRecall(140) 解锁实验（回城按钮仍未出现，撤回仍仅单测；G4 仍 ⚠️）**——① 12s 行军 march=9700773915561（start 14:22:44.558）：设备时钟等到 +6.0s 点 (1485,390) → r860（图 259）+8.0s 选中态：**绿色选中环、主将头像、倒计时 00:00:04、兵力 1500/本地领主、“行军规划”按钮、顶部 i/聊天/头盔**；r861（图 260）+9.0s 倒计时 00:00:03；60s 行军 march=9700773885531 +36.9s → r873（图 261）倒计时 00:00:23；logcat 无 Cant find army/Lua 报错；② `Cant find army, entityId` 出现于点击**已到达删除后的残留部队位置**（14:23:26.628 对 14:22:56.988 已到达的 march）→ 语义=点击位置找不到部队实体；按当前位置点击可正常选中；③ `NFUE_TroopsRecall=140` 加入 `userAttr.featureUnlock(37)`（`WORLD_FEATURE_UNLOCK_IDS`；断言 (140,1)）；但选中态仍只有“行军规划”（`NFUE_MarchPathPlanning=800` 未解锁也显示 → IsUnlock 对缺省 ID 可能放行），回城/撤回按钮未出现；实机未发出 1182 EA_Return；撤回/回城仍**仅单测**；④ 测试 116 项全绿。以下为 Round 77 内容：**Round 77（2026-12-28）**：**G4 tick 域修正（ms//20）+ 207 默认 → 部队沿路线真实移动/路线随动/BattleHead 随行（实机）；撤回 1182 EA_Return 服务端处理（仅单测；G4 仍 ⚠️）**——① 根因：客户端 `gameTick=serverUTCTsInMs/defalutMsPerTick(20)`（官方 552_013：`statusStartTick=89867686836`、`defalutMsPerTick=20`），服务端此前把 epoch ms(~1.79e12) 写进 `moveAttr.startTick/endTick` → 永远“移动中”、插值进度为负、位置固定（R76 的 207 隐藏 BattleHead/不移动正因此）；② 修正：`startTick/endTick = epoch_ms//20`、`moveTickOffset=[0,end-start]`（tick）、207 默认启用、994 位置推送改为可选默认关；③ 实机 Run A 14:09：`march=9700773876351 cost=12s` r820(+4.7s)/r823(+8.5s)/r825(+10.6s)/r827(到达) 部队+BattleHead 从右到目标逐步移动、**绿色虚线路线随部队缩短/消失**、到达结算 exp=600/copper=3000；Run B 默认 14:11：`march=9700773949531` r830(+4.5s)→r834(+9.0s)→r838(到达) 复现；无移动/Lua 报错；④ 撤回/回城：`hero_hunt.cancel_marches` + 1182 `EA_Return(7)/EA_Retreat(5)` → 1183+994 delete+1415+552 清空、不结算（`test_change_entity_action_1182_recall_cancels_march`；116 项全绿）；**实机点选移动部队两次未命中，UI 触发/回城动画未验证（仅单测）**；982 其它 action、行军倒计时未做 → G4 仍 ⚠️。以下为 Round 76 内容：**Round 76（2026-12-28）**：**G4 207 ECT_Common_Move 推进实验（默认回退 R74）+ 行军注册 marchInfo(48)/armies(4)（点选仍 Cant find army，G4 仍 ⚠️）**——① 207 实验（`CFDG_MARCH_MOVE_COMPONENT=1`，默认 0）：追加 `207 ECT_Common_Move` 与完整 `pathPoint{coordPath{xArray/yArray}, moveTickOffset}`、targetInfo；实机 13:23（12s）与 13:26（endTick 外扩 1h 对照）出现 **3D 兵模型+白色选中环+橙色目标标记**，但 **BattleHead 隐藏、无白色路线、位置固定不移动** → 207 不产生插值，保留可选；默认 R74 模式 13:33（图 252）BattleHead+白色路线仍正常；② 点选行军中部队客户端报 `Cant find army, entityId`（13:44/13:48/13:55；字符串不在 Lua 堆，疑 native StaticGetArmyPos）；按 `ArmyDataUtil.GetArmiesData` 补 `sceneUserAttr.armies(4)` + `userAttr.marchInfo(48)`（1182 回复 [1183,552,994,1415]，552 6740/6788B），**点选仍报错** → 撤回/回城 UI 仍不可达；③ 撤回 RecallMarch 272/279、回城 ReturnMarch 533/534 未实现（schema 缺失）；取证：mem9 1GB Lua 堆 + 客户端 Lua tba 全量 175 文件（本地）；114 项测试全绿。以下为 Round 75 内容：**Round 75（2026-12-28）**：**F3/G5 战报详情修复（英雄重复/缺失 + reply error 清除 + 四页签验收）**——① 英雄修复：`player_data._battle_side_performance` 的 `heroInfo.heros` 改为 `entries[1:]`（不含 mainHero），客户端按 mainHero+heros 前两项渲染 3 格；实机 13:16 英雄配置/数据统计均显示 **孙武/曹操/腓力四世**（与 `player.heroes` 14/18/16 一致，无重复/缺失）；② reply error 清除：`game_logic` 改为先推 `BattleReportDetailNtf(1471)` 再回 `847/2783`（客户端 `_OnBattleReportDetailNtf` 先把 `m_CurIndexPackage` 0→1，`RequestGetBattleReport` 校验 `m_CurIndexPackage == totalPartNum`；先 847 会报 `reply ‘RequestGetBattleReport’ error! curIndex 0/total 1`）；实机 logcat 13:16:54 仅 `GetBattleDetailReport index>>>0` → `_OnBattleReportDetailNtf>>>false` → 打开 UI，**无 reply error**；③ 页签验收：技能详情（孙武/曹操/腓力四世列 vs 无英雄，技能行为空）、部队加成（队伍加成/兵种行蓝红条，兵种名/数值空）可切换；④ 残留：技能明细/兵种加成数据缺失、每英雄伤害仍为相同自建分配（非真实回合回放）、MVP/兵力曲线/多子报告/观战未做；F3 仍 ⚠️、G5 仍 ⚠️。测试 114 项全绿。以下为 Round 74 内容：**Round 74（2026-12-28）**：**G4 行军中 BattleHead 持续可见 + 白色行军路线（仍 ⚠️）**——① 精确时序复核：R72 无战斗态（combatState=0）时 r710（1182+3.1s）可见 → r712（+8.1s，仍在行军中）已消失（ArmyUIState.Name 名牌约显示数秒）；② 修正：`world.build_march_world_entity` 的 `4 army.combatAttr(5)` 与 `201 baseCombat` 设 `CombatState.CS_Fighting(1)+enemyEntityId/firstEnemyEntityId=目标怪`（`ResKeywords`: CS_Fighting=1）；③ 实机两次（13:09/13:12）：`HeroMarch START march=9700773893741 cost=12s` → **r720/r721/r731（1182 后 +9.1s/+10.1s/+11.2s，图 241–243）BattleHead 持续可见：头像+血条 1500+“本地领主”+白色行军路线（从城方向连到部队）**；到达 tick（13:09:44.653/13:12:20.938）后 r723（图 244）头像/路线消失、部队到达目标点、奖励弹窗正常；无 combatAttr/BattleHead Lua 报错；④ 残留：头部固定目标点无位置插值移动、路线为白色直线未用 marchPathPoint、撤回 533/回城/982 其它 action 未做、早期 +1~+8s 未逐秒取证 → G4 保持 ⚠️。测试 114 项全绿。以下为 Round 73 内容：**Round 73（2026-12-28）**：**F3/G5 战报详情“详情对比”真实 UI 打通（F3 ❌→⚠️；G5 仍 ⚠️）**——① 定位客户端 `MailDataCenter.GetBattleDetailReport/RequestGetBattleReport`：点“详情对比”发 `846 {key:zoneId=1,subReportId=1}`（另 727 点击上报），旧实现回 `847 generic-empty` 导致 `reply error` 无 UI；② 服务端实现 `846→847 + BattleReportDetailNtf(1471)`（并兼容 `2782→2783`）：847/2783 带 key+totalPartNum=1+双方 PlayerBattleReportStatistic；1471 subReport{leftSide/rightSide} 含 soldierResults/heroInfo/profiles/uid/battleTimeMs，**两端显式 heroInfo**（否则 `Pan_MailBattleAssemblyDetail_P1.lua:163 heroInfo nil`）；数据取战报邮件 1002 模拟战斗（1500 vs 1600、阵亡 61/560 等；每英雄伤害为沙盒自建分配）；③ 实机 13:02:18 `846` → `847 (84B)` + `1471 (357B)` → 客户端打开 `PopupBox_MailBattleAssemblyDetail`（图 239/r703：英雄配置 孙武30/孙武30/曹操30，敌方“无英雄”；图 240/r704 数据统计：总伤 30000/普攻 22000/武力 8000/谋略 2000），无 heroInfo Lua 报错；④ 新增 `test_battle_report_detail.py` 2 项 → **114 项测试全绿**。残留：`reply error` 日志仍出现（UI 已打开，疑 totalPartNum/errorCode 口径待查）、技能详情/部队加成页签未验收、伤害为自建分配非真实回放、MVP/兵力曲线/多子报告/观战未做、G5 仍 ⚠️。以下为 Round 72 内容：**Round 72（2026-12-28）**：**G4 Round 72（仍 ⚠️）**：对照实验——compat 保留 `201 baseCombat + 205 troop`、**去掉 `207 move`**：实机 12:50:26.341 `HeroMarch START march=9700773933391 cost=12s` → 行军中 r681（约 +3s，图 236）出现 **BattleHead 部队头像 + 真实玩家名“本地领主”**，且 `combatAttr nil`/BattleHead Lua 报错全部消失；r682（约 +8s，图 237）头像不再显示（可见性短暂）；`12:50:39.339 tick arrived won=True exp=600 copper=3000` → `12:50:42.612` 奖励弹窗 → 确认后 r684（图 238）怪物+部队消失、存档 heroes 30/30/30、coins['2']=237805。G4 仍 ⚠️：可见性不持久、无路线/移动插值/行军文案、撤回 533/回城/982 未做。以下为 Round 71 及更早内容：最后核对：**Round 71（2026-12-28）**：**D11 口径纠正（拆分）**——按监督意见拆分：**D11a 经验自动升级 ✅**（打野经验→英雄面板 25→27/20→22、领兵/四维变化，图 226/227）；**D11b 材料/经验道具手动升级（`HeroLevelUp 248/6007`、`AddHeroExp 2897`）⚠️**，仅后台实现+单测、本地无经验道具、面板无手动入口/无实机证据，不以单测冒充实机。**G4 Round 71（仍 ⚠️）**：新内存 dump（mem8，base 0x4885c000000，行军部队实体加载时）反汇编 `OutsideNormalArmyEntity.OnRefresh_combatState` + `OutsideArmyDataBase.RefreshByEntityAttr` → `combatAttr` 来自组件 `ECT_Common_BaseCombat=201`（proto_CombatAttr），非 army(4) 内字段；服务端 WET_Army 实体补 `201 baseCombat`、`205 troop`（真实主将 14/等级/士兵）、`207 move` 后实机复测（12:46:16.912 1182 → HeroMarch march=9700773939121 cost=12s → 12:46:29.027 tick arrived → 12:46:32 奖励弹窗）：**`OutsideNormalArmyEntity.lua:1419 combatAttr nil` 与 BattleHead 相关 Lua 报错全部消除**；但行军中截图 r670 不再出现部队头像（R70 可见但有报错；图 234），可见性/位置条件待下一轮定位；G4 保持 ⚠️。以下为 Round 70 内容：**Round 70（2026-12-28）**：**G4 客户端可见行军部队实体·第一版（仍 ⚠️）+ G3b-kill 行纠正**——① G3b-kill 行已补注：Round 63 为旧即时结算（划除保留历史），Round 68 起 1182 先登记 12s 行军、到达后结算，复验图 219–225（Round 69 再次复验图 226/227）；② 1182 受理时随 1183 追加 `994 WorldEntityNtf(full=54 + march <id>)` + `1415 (54 + march)`：`world.build_march_world_entity` 推 `WET_Army(4)` 部队实体（army 组件含 moveAttr 起止点/路径/startTick/endTick、combatAttr、armyState=MS_Moving、presetTeamId、posAttr + position 206）；到达 tick 追加 `994 deleteInfo[marchId]`；③ 实机两次（12:35:32 / 12:38:18）：行军中世界地图出现**部队 BattleHead**（头像+“备军”+“前往驾乘中”，图 229–231）；到达 12:38:30 tick 结算→12:38:33 奖励弹窗（图 232）→确认后部队标记与怪物都消失、铜币 +3000（图 233）。残留：`OutsideNormalArmyEntity.lua:1419 combatAttr nil` Lua 报错（补 army.combatAttr 后仍报，待新 dump 定位）、铭牌占位（简玩家名称七个字/100K/x2）、停在目标点无路线/移动插值、撤回 533/回城未做 → G4 保持 ⚠️；④ 测试 112 项全绿（1182 测试更新为 `[1183,994,1415]`+WET_Army 断言）。G5 ⚠️、D7 ⚠️、D8c ⚠️ 未变。以下为 Round 69 内容：**Round 69（2026-12-28）**：**D11 英雄升级实机闭环（✅）+ D12 技能升级弹窗定位（仍 ⚠️）**——① 连续计时打野 +600 exp/次；英雄面板 before/after：**曹操/孙武 25→27 级、腓力四世 20→22 级**，曹操领兵 10000→10800、武力 185→195、守备 203.5→214.5、谋略 166.5→175.5、摧城 92.5→97.5（图 226/227）；存档 `heroes 14:(27,0) 18:(27,0) 16:(22,0)`、items 2020/2021=2700、7003=135、coins['2']=225805；② D11 → **✅**（经验满自动升级，面板无手动升级按钮；`248/6007` 材料升级仅单测/本地无经验道具）；③ 英雄面板点技能“对酒当歌”打开 `PopupBox_HeroSkillLevelUp`（图 228：技能详情 怒气消耗 400.0/谋略加成 630.00%，未见升级按钮）→ D12 仍 ⚠️（升级入口未定位）；G4 ⚠️（Round 68 计时行军；客户端实体/路线未做）、G5 ⚠️、D7 ⚠️、D8c ⚠️ 未变；**测试 112 项全绿**。以下为 Round 68 内容：**Round 68（2026-12-28）**：**G4 真实行军第一步——服务端计时行军→到达结算实机通过（G4 仍 ⚠️）**——① 1182 不再即时结算：`12:23:17.609 1182` → `HeroMarch START(1182) march=9700773946101 target=9100000001 conf=211 cost=12s arriveAt=...610` → `12:23:17.612 S2C 1183 (35 bytes) march-started(in 12s)`；② 行军中 r618(+2s)/r619(+5s) 怪物仍在、世界画面无变化（客户端无可见行军实体/路线）；③ `12:23:30.432 tick: march 9700773946101 arrived ... won=True exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000` → 客户端 `12:23:33.713 Open PopupBox_GetItem2` 奖励弹窗（图 224）→ 确认后怪物消失、铜币 21.9万→22.2万（图 225）；存档 heroes 14:25/18:25/16:20（+600 exp 各升 2 级）、items 2020=2000/2021=2000/7003=95、coins['2']=222805、hunt_state kills{211:1}/dead 9100000001/marches[]；④ `_tick_loop` 1s 唤醒（`pending_march_count`）、`_tick_once` 到达结算推 1028/994/1415+552；**测试 112 项全绿**（新增 `TimedMarchTests` 2 项 + 1182 两阶段重写）。G4 仍 ⚠️（客户端行军实体/路线/动画、撤回 533/回城未做）；G5 ⚠️ 未变；D7 ⚠️（Round 67 结论）；D8c ⚠️ 未变。以下为 Round 67 内容：**Round 67（2026-12-28）**：**D7 监督纠正 + 收尾证据**——① 修正旧结论残留：`analysis/d7_evidence.md` §5/§6 与 D7 行 Round 64 句均标注“Round 64 旧状态，已被 Round 65/66 取代”，§AI/§AH 历史记录加注；当前结论不再含“未出现选池弹窗/无 2644”；② **重登保持实机**：`12:15:08 Login_C2S` → `12:16:04 1287` → `1288 (300 bytes)`（selected 保持），图 218/r609 仍为 3 条赛季卡包（割据选中页）；③ **10 连按钮脚本级结论**：`Menu_HeroLotteryMain_UGUI.InitBtnUI`（mem7 0x3836eeb0d80）开头无条件 `m_BtnLottery3:SetVisible(false)`，全脚本 3 处引用、无任何 `SetVisible(true)` → 客户端无 10 连入口；可见右侧按钮 `m_BtnLotteryRight`（千机绝妙页=高级招募 928，5 连实机通过）；服务端 492 仍支持 10 连（单测）；④ 选池弹窗可选项以「必选」标签 + 1/1 呈现、确定可点；卡片底图/文字美术字段本地 `poolInfo` 缺失，未伪造，记 ⚠️ 残留。以下为 Round 66 内容：**Round 66（2026-12-28）**：**D7 选池实机打通（仍 ⚠️ 收尾）**——① 新内存 dump 反汇编 `Menu_HeroesRallyRemake`：确定按钮 `SetEnable(已选数 >= cfg.totalSelectCnt)`；本地 `RecruitPoolPackageConfig` 10201-10203 为 `poolInfo=[201]`/`defaultSelectPools=[201]`/`totalSelectCnt=3` → 原弹窗 1/3、确定灰显；② 1379 热更追加 `RecruitPoolPackageConfig_replace.pbin`（仅 10201-10203 `totalSelectCnt` 3→1，自建规则；1379 43272→49715B，客户端写 2 个 overlay）→ 弹窗 1/1、确定高亮（图 217）；③ **2644→2645 实机通**（默认配置、无 flag；未选池 1288 390B → 6 条 = 3 赛季卡 + 3 SelectPackage，图 214 → 点「赛季割据」→ `Menu_HeroesRallyRemake` 图 215 → 确定 → `CSHeader type=2644 body=7 08da4f1202ca01`（packageId=10202,pools=[202]）→ `S2C 2645 (25 bytes)` → 1288 300B → 弹窗关闭、列表刷新 3 条赛季卡包，图 216；存档 `season={selected:true,packageId:10202,poolId:202}`）；选池流程默认开启（`CFDG_SEASON_PACKAGE_SELECT=0` 可关）。以下为 Round 65 内容：**Round 65（2026-12-28）**：**D7 继续收尾（仍 ⚠️）**——① **高级招募 5 连实机通过**：千机绝妙（pool 7）页底部「普通招募 198」/「高级招募 928」→ 点 928 弹 `PopupBox_CommonDiamondConfirm_UGUI`（“是否消耗 928帝国币 开始招募？”）→ 确定 → 服务端 `11:57:18 492` → `RecruitHero pool=7 x5 spentSilver=928 newHeroes=[7,9]` → 493 → 「招募结果」新英雄**项楚、花木兰**、获得技能点 50、顶栏 9999071（存档 `coins['15']` 999999999→999999071，-928；图 211–213）。② **2644 选池弹窗已能实机打开**：根因是存档 `hero_recruit.season.selected=True,poolId=203`（R53 遗留）导致 1288 field7/8 为空；重置为未选池后 1288 391B（field7=3、field8=3）→ 列表出现 3 条 SelectPackage 条目（图 207/208）→ 点击打开 `Menu_HeroesRallyRemake`（图 209）；但「卡池选择 1/3」无选项、「确定」灰显无响应、未发 2644/2645（图 210），仍待定位弹窗数据源。③ 1288 field7/8 由 `_season_package_select_enabled()`（env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag`）控制，默认关。以下为 Round 64 内容：**Round 64（2026-12-28）**：**D7 主要阻塞解除（仍 ⚠️ 收尾）**——① **纯服务端热更**：登录自动下发 `ActivityConfigureUpdateNtf(1379)`（内联 `configures[{filename:'HeroRecruitGeneralPool_replace.pbin', checksum:md5, content:LZ4 block(no size prefix)}]`），客户端 `UpdateConfigMgr` 写 overlay `res/cfg/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（55546B/118 行）；**主配置 `main/.../HeroRecruitGeneralPool_replace.pbin` 保持原始 115 行（md5 a0971fab…）未手工改设备表**；清空 overlay 后重启登录即恢复正常招募页与 3 条赛季卡包（图 203 无热更回落错误池 → 图 204/205 热更后正常）。② **选中态重复修复**：1288 field5 `SeasonCardInfo` 是 singular，旧实现发 3 次被合并（poolIdList=[201,202,203]）+ field1 又含 201-203 → 4 条；改为 field5 单条 on_shelf（默认问鼎 201 / 选中池优先）+ field1 其余赛季池 → 实机恰好 3 条：问鼎/群雄/割据（图 199），各页 398 帝国币/20 技能点/次数与保底文案（图 200–202）。③ **确认赛季页无 5 连/10 连**：客户端脚本对 `HRPT_SeasonCardPackage` 隐藏 `m_BtnLotteryRight`（五连）、`m_BtnLottery3`（十连）默认隐藏 → 仅单抽 398 + “每 10 次普通招募必赠传奇”累计保底（图 200/201/206）；服务端 492 仍支持 5/10 连并单测覆盖。④ 2644 选池实机仍未触发：`CFDG_SEASON_PACKAGE_SELECT=1` 下点赛季条目仍直接进 398 页面，无弹窗/无 2644（图 206）；2644→2645 单测通过。**D8c ⚠️**（概率详情/官方对照）；D8a/D8b ✅；D14 ✅；G3b/G3b-kill ✅；**110 项测试全绿**。
>
> 状态图例：✅ 实机验收通过（有截图/日志证据） · 🧪 自动化测试通过/后台已实现但缺实机 · ⚠️ 部分完成/有已知缺口 ·
> ❌ 未实现或实机不可用 · 🧱 外部硬阻塞。**只有全部 ✅ 才可把目标标记 complete。**
>
> 证据位置：截图 `docs/screenshots/`；实机日志 `server/logs/server.log` 与 `analysis/`（本地，不入库）；
> 单测 `server/tests/`（当前 **114 项通过**，`run-tests.cmd` 全绿）；详细记录 `docs/update-record-plan.md`；缺口 `docs/blockers-report.md`。

## A. 账号 / 存档 / 基础框架

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| A1 | 盒子目录服、TGCP 握手/加解密、登录 108/109、选服、出生州、RootAttrNtf 552 | ✅ | 实机登录进城（多轮截图 1–140）；README §9 | — |
| A2 | 角色存档 `server/data/players/player-<uid>.json`、重载恢复、旧档迁移 | ✅ | 单测 `test_*`；实机多次重开恢复 | 长时间/多档压力未验 |
| A3 | 心跳/网络质量/客户端性能上报/聊天回显 | ✅ | 实机日志；`_PAIRS` 通用回复 | — |
| A4 | 断线重连/切后台恢复/客户端重开不丢档 | ⚠️ | 多次 `force-stop` 重开实测 | 自动重连未做（服务端重启需重开客户端） |
| A5 | 协议版本一致性（本地客户端 vs 官方 1.28.0.66 pb） | ✅ | APK 与热更 `res/main/protobuf/net/pb` MD5 全同（`analysis/net_pb_hot`） | — |
| A6 | 反作弊/封包校验/白名单/防重放 | ⚠️ | 私服本地无校验 | 私服可接受，标注 |

## B. 主城内城 / 经济 / 建筑 / 队列 / 时代

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| B1 | 内城 HUD（资源/货币/势力/战力/繁荣度/任务栏/仓库上限/税收） | ✅ | 实机 r140_0 等；README §9 | 部分数值为沙盒 |
| B2 | 资源产出/结算/仓库上限（7200/h、上限 clamp） | ✅ | 单测 `test_resource_settlement_and_cap` 等 | 固定跨天 flaky 已修 |
| B3 | 建筑升级 141/142（资源校验、18 帝国币立即升级、排队/完成 145） | ✅ | 实机截图 1–119；单测 `test_city_upgrade_dispatch` | — |
| B4 | 新建建筑 143/144、拆除 | ⚠️ | 新建已实现；拆除未做 | 拆除协议/退料未做 |
| B5 | 预约升级/取消 73/27（5 槽、自动晋升） | ✅ | 实机+单测 | — |
| B6 | 加速 454 / 取消 929 退款 | ✅ | 实机+单测（建筑侧） | 训练加速弹窗未通（见 C5） |
| B7 | 时代/文明升级、全盛时代 | ✅ | 实机（TC Lv15/全盛时代，图 133 等） | 时代任务链未接 |
| B8 | 城堡设施研究 202/203、预约、效果接入英雄/编队/战斗 | ✅ | 实机+单测 `test_castle_tech_effects*` | 2000xx 效果表仍沙盒 |
| B9 | 征税 1223、资源兑换 1229、贸易/市集 | ⚠️ | 征税/兑换已实现+单测；市集交易未做 | 交易/拍卖未做 |
| B10 | 训练村民 448、村民安排 | ✅ | 已实现+单测 | — |
| B11 | 城墙/城防/守军 | ❌ | — | 未做 |

## C. 部队 / 士兵 / 伤兵

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| C1 | 兵种编队/调兵/部队编辑（预设队伍 1423 保存、英雄槽解锁、带兵上限） | ✅ | 实机 r153_a 部队编辑；单测 | — |
| C2 | 剑士营训练 155 入队/追加/取消 929/完成 145/收集 619 | ✅ | 实机截图 1–119；单测 | — |
| C3 | 训练面板进行中 UI（occupiedQueueIds） | ✅ | 实机 r140_0“训练中 02:00:04”；单测 | 取消后同会话残留（P3，重登恢复） |
| C4 | 训练加速按钮/454 弹窗 | ❌ | 见 blockers C4：toast 今日可用加速不足 | 需定位每日训练加速额度/配置 |
| C5 | 治疗房舍/伤兵/治疗 | ❌ | 建筑 222 配置有，建造菜单无卡片，无伤兵来源 | 接真实战斗伤亡后做 |
| C6 | 士兵解散/裁军/回城补兵 | ❌ | 编队有“不补兵”下拉 | 未做协议 |

## D. 英雄（养成 / 属性 / 技能 / 天赋 / 装备）

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| D1 | 英雄列表/详情（heroInfo/sceneUserAttr.heroData、3D 模型、属性 1478/1479） | ✅ | 实机 r140_a；单测 `test_hero_info_and_preset_team` | 模型缺资源已补（puffer0 173 文件） |
| D2 | 属性加点/洗点 1006/1040 | ✅ | 实机截图 96–99；单测 `test_hero_attr_points` | — |
| D3 | 英雄进阶/升星 246/247（信物；4★→5★ 满阶） | ✅ | 实机 r87_a（曹操 4→5★ 进阶成功 +20 属性点）；单测；**Round 86 复验**：腓力四世 3★→4★（`Menu_HeroUpStarN` → 246 body 08101004 → 247+552 → 进阶成功弹窗，图 279–281/r972–974；+0/+20 差异为客户端旧/新阶配置取值，见 `analysis/d13_star_up_evidence.md`） | 将印(270xx) 优先消耗未验；**Round 88**：246 成功回复顺序改 `[552, 247]` + `item_is_cleared` 清缓存；艳后 2★→3★ 实机（图 289–293/r1001–1005）：进阶后面板一~三阶金星、四阶选中 +20、需求 0/2 红色；0/2 点进阶→`PopupBox_ItemGetWay` 信物不足引导（无 246）；重登保持；+0/+20 差异保留为未解决 |
| D4 | 技能升阶 1026/1027（技能信物；1→2 阶） | ✅ | 实机 r115_a（避芒击惰 1→2 阶进阶成功）；单测 | — |
| D5 | 技能装配/卸下 1018/1020/1842（第三槽显示未生效） | ⚠️ | 实机 r106_a/r116_b 技能列表/装配；单测 | 第三槽仍显示“+”，需 2000xx 槽位配置 |
| D6 | 英雄招募（活动/限定池） | ⚠️ | 活动池完成：17 活动池（普通池隐藏，图 136/137）、万里江山实机抽卡扣江山画令/技能点+10（图 138）；单测 24 池 | **与 D7 关系**：D6 仅指 17 个活动/限定池；问鼎/割据/群雄赛季卡包另见 D7（⚠️ 依赖客户端表补丁、选池/高级招募 10 连/条目去重未闭环），故 D6 不能标全绿；D8/D9 未做 |
| D7 | 问鼎/割据/群雄赛季卡包入口与抽卡 | ⚠️（热更/去重/高级招募5连/选池2644→2645/重登保持 实机 ✅；选项卡片美术缺失、自建规则待官方对照 ⚠️） | **Round 66（2644→2645 选池实机打通）**：① **根因（新内存 dump 反汇编 `Menu_HeroesRallyRemake`，base 0x3836c000000，`analysis/dump_proto7.py`）**：`InitUIWithParam`（0x38372953e00）取 `cfg=GetRecruitPoolPackageConfigByPoolPackageId(self.data.data)`（data.data=HeroLotteryMgr 0x3836ededc00 L742-765 写入的 `v.packageId`）；`selectIndex` 由 `cfg.defaultSelectPools` 初始化；`RefreshUI`（0x38372953f80）：候选列表=`cfg.poolInfo` 过滤 `data.netInfo.forbidPoolId`，`m_LabNowNum=tostring(GetTableLength(selectIndex))`、`m_LabNextNum=cfg.totalSelectCnt`、`m_Btn:SetEnable(已选数 >= totalSelectCnt)`（L24：LE A=2 B=1 k=1 → total<=count）。本地 `RecruitPoolPackageConfig` 10201/10202/10203：`poolInfo=[201]/[202]/[203]`、`defaultSelectPools=[201]/[202]/[203]`、`totalSelectCnt=3` → 已选 1<3，确定永远灰显（“必选”标签=defaultSelectPools 中池的样式）。② **配置热更（自建规则）**：同一 1379 `configures` 追加 `RecruitPoolPackageConfig_replace.pbin`（`analysis/build_rppc_hotfix.py`：仅 3 行 `totalSelectCnt` 3→1，其余 11 行逐字节不变）；`server/hotfix/RecruitPoolPackageConfig_replace.pbin`（10722B，XOR encrypt 格式）入库；登录 1379 43272→**49715B**，客户端写入 2 个 overlay 文件（logcat `update finish, file length>>>2`）；热更后弹窗 **“卡池选择 1/1” + “确定”高亮可用**（图 217/r604）。③ **实机 2644→2645（默认配置，无 flag 文件）**：服务器默认启动 → 客户端重启登录 → 未选池状态 `1288` 390B（field1=19、field5=1、field7=3、field8=3）→ 列表 6 条（3 赛季卡 + 3 SelectPackage 带红点，图 214/r606）→ 点「赛季割据」SelectPackage actual≈(225,273) → logcat `Open stack UI, UIName: Menu_HeroesRallyRemake`（图 215/r607：定策王姬、1/1、确定高亮）→ 点确定 actual≈(960,908) → `12:13:31.005 CSHeader type=2644 body=7 08da4f1202ca01`（field1=10202、field2 packed [202]）→ `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `S2C 2645 (25 bytes) note=select-package-pool 202` → 客户端重新拉 `1288` 300B（field7/8 空）→ 弹窗关闭、列表刷新为 3 条赛季卡包「问鼎/割据/群雄卡包」（图 216/r608，割据页底部“普通招募 1 / 每 5 次普通招募必赠传奇”）；存档 `hero_recruit.season={selected:true,packageId:10202,poolId:202,selectPools:[202]}`。④ **默认开启**：`_season_package_select_enabled()` 改为默认 True（env `CFDG_SEASON_PACKAGE_SELECT=0` 可关闭；`server/data/season_package_select.flag` 保留作调试、已删除）。**Round 65（高级招募 5 连实机通过 + 2644 选池弹窗实机打开）**：① **高级招募 5 连实机**：千机绝妙（pool 7）页底部「普通招募 198」/「高级招募 928」（图 211）；点 928 → `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 928帝国币 开始招募？”（图 212）→ 确定 → 服务端 `11:57:18.689 CSHeader type=492 body=28 200110021804500038000807400148002a04100208022a0410020803` → `11:57:18.692 RecruitHero pool=7 x5 free=False spentSilver=928 newHeroes=[7, 9]` → `S2C 493 (108 bytes)`；客户端 `PopupBox_NewHeroN` → `Menu_HeroLotteryVideo` → 跳过全部 → `PopupBox_HeroLotteryShowReward`「招募结果」：新英雄**项楚、花木兰**（5 星、带“新”角标）、获得技能点 50、顶栏 9999071（图 213）。存档核对：`coins['15']` 999999999→999999071（**-928**）、`poolTotal['7']=5`、`poolDaily['7']=5`（newHeroes=[7,9]）。② **2644 选池弹窗实机打开**：此前 env 下看不到 SelectPackage 的真因——存档 `hero_recruit.season={selected:true,packageId:10203,poolId:203}`（Round 53 抽取遗留），`build_package_wait_select/info` 在已选池时返回空 → 1288 仅 301B 无 field7/8。重置 `season={selected:false,packageId:10201,poolId:0,selectPools:[201,202,203]}` 后 `1288` 391B（field1=19、field5=1、field7=3、field8=3）→ 左侧顶部 3 条 SelectPackage（赛季群雄/割据/问鼎，带红点，图 207/208）→ 点「赛季问鼎」→ logcat `Open stack UI, UIName: Menu_HeroesRallyRemake`（图 209：“定策王姬”、必选标签、奖池预览/奖池推荐 tab、“卡池选择 1/3”、“剩余复刻时间 29天23:58:00”、确定灰显）；点确定 actual≈(955,910) 无反应、无 2644 C2S/2645；back 关闭（图 210）。③ 1288 field7/8 开关为 `_season_package_select_enabled()`：env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag` 存在即启用，**Round 65 时默认关**（Round 66 起默认开启；未选池时 3 条赛季卡 + 3 条 SelectPackage 共 6 条）；flag 每次 1287 实时读取、免重启。**Round 64（纯服务端热更，解除“必须手工改设备表”）**：`ActivityConfigureUpdateConfData` 含 `HeroRecruitGeneralPool.pbin→HeroRecruitGeneralPool_replace.pbin`；客户端 `UpdateConfigMgr` 处理 1379 `ActivityConfigureUpdateNtf{configures[{filename,checksum,content,compress}]}` → `FileUncompressAndSave(content, _GetFileFullPath(filename), checksum)` 写 story overlay 目录 `files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004/`。服务端 `player_data`/`game_logic.build_recruit_hotfix_ntf()` 在**登录回复**附带 1379：filename=`HeroRecruitGeneralPool_replace.pbin`、content=`lz4.block(store_size=False)`、checksum=md5(raw)。实测：主配置保持原始 115 行（md5 `a0971fababd3955ab2b8727e3aef0691`，未改）；清空 overlay 后登录 → 服务端 `11:36:41 S2C type=1379 (43272 bytes)` → 客户端写入 overlay 55546B/118 行 → `11:36:5x` 打开招募页正常显示 **万里江山/问鼎卡包/群雄卡包/割据卡包/新人特选/潜龙出渊**（图 205、204）。无热更时页面回落错误池“周年限定·周瑜”（图 203）。**选中态重复修复**：`1288 field5 SeasonCardInfo` 为 singular；旧实现连发 3 次被合并成 1 条（poolIdList=[201,202,203]）+ field1 20 条（含 201-203）→ 4 条赛季条目（群雄重复）。改为 `_on_shelf_season_pool()`：field5 单条承载 on_shelf（默认 201 问鼎；选中其他池则为其已选池），field1 排除 on_shelf 只带其余 2 个赛季池 → 实机左侧恰好 **问鼎/群雄/割据 3 条**（图 199），点选分别显示 398 帝国币、20 技能点/抽、剩余次数/保底（图 200/201/202）。**赛季页 5 连/10 连核对**：反汇编 `Menu_HeroLotteryMain_UGUI`（0x4c9e2eb0d80）：`if showCfg.poolType == HRPT_SeasonCardPackage then m_BtnLotteryRight:SetVisible(false)`，`m_BtnLottery3` 开头即 SetVisible(false) → 赛季卡包页**只有单抽按钮 398**（图 200/201/206），底部“每 10 次普通招募必赠传奇”为累计单抽保底；`快速招募` 勾选只在活动池页出现（图 199/205）。服务端 492 仍支持 recruitType=2/3/5/10（5 连 2000×2=4000 等，单测 `test_season_card_package_entry_and_selection` 覆盖 10 连 featured 保底）。**2644 选池（Round 64 旧状态，已被 Round 65/66 取代）**：Round 64 时 env 下点群雄卡包仍直接进入 398 页面、未出现选池弹窗、无 2644 C2S（图 206）；Round 65 已打开选池弹窗（图 209），Round 66 已实机打通 2644→2645（图 214–217）；2644→2645 由单测覆盖。 | ① 选池成功依赖 `RecruitPoolPackageConfig` 热更 `totalSelectCnt=1`（自建规则：本地配置 10201-10203 poolInfo 仅 1 池却 totalSelectCnt=3）与选池流程默认开启（env=0 可关）；未选池时列表 6 条（3 赛季卡 + 3 SelectPackage）为自建规则；② 高级招募 10 连：客户端脚本级结论=无 10 连入口（`InitBtnUI` 0x3836eeb0d80 开头无条件 `m_BtnLottery3:SetVisible(false)`，全脚本仅 3 处引用且无 `SetVisible(true)`）；可见右侧按钮 `m_BtnLotteryRight`（HRT_Five，千机绝妙页=高级招募 928）5 连实机通过；服务端 492 仍支持 10 连（仅单测）；③ 选池弹窗候选卡片底图/文字美术字段在本地 `RecruitPoolPackageConfig.poolInfo` 缺失（仅「必选」标签+1/1 可见），未伪造，待官方资源对照；③ 删除 overlay 即回到原 115 行（热更仅内存/overlay，不写主配置）；复现命令见 §AH/`analysis/d7_evidence.md` |
| D8 | 奖池预览：D8a 弹窗打开+无报错 ✅ / D8b 列表渲染 ✅ / **D8c 各池预览内容/概率/已有数量与官方同池一致 ⚠️** | **⚠️（功能✅ / 内容准确性：自建映射✅ 官方对照⚠️）** | **D8a（Round 57 `32d3230`）**：`MilestoneNtf(682)` → `mgr.playerBaseInfo.milestoneInfo` 修复，实机弹窗无报错（图 168/169）。**D8b（Round 59 `7950265`）**：1337 `packageId` 改为 RewardConfData 奖励包 ID，列表真实渲染（图 173–176）。**D8c（Round 62 进展，仍 ⚠️）**：缺组池改用 `_missing_group_reward_ids` 专属映射：featured 英雄 + `AdvancedHeroRecruitPool` 10 英雄 + 分档技能（600/201 全档 57、202 51、203 45）；`_draw_pool_specific` 从同一列表按配置权重抽取（10% featured；英雄→卡/信物；技能→2000n 道具），5/10 连保底亦落在预览内；实机 600=芈月首位、203=亚瑟王、201=大流士一世、202=李舜臣（图 185–192），1337 分别 565/565/517/469B；`显示已有数量` 生效（图 186、r515）；单测 `RecruitPreviewTests`、`RecruitPoolPreviewContentTests`。**仍缺**：官方同池分组/1337 抓包逐项对照不可得（自建映射已在代码/文档明确标注）；「概率详情」点击无弹窗——客户端 handler 读 `GetHeroRecruitGeneralPoolById(lotteryId).probabilityDesc`，story-1004/65535 的 201-203/600 行无该字段（仅 600 f39 有保底规则文本，仍未显示） | **D8c 剩余**：补概率详情数据源（确认 `probabilityDesc` 映射/行字段或官方概率表）并实机弹出内容；若能取得官方 1337 则替换自建映射逐项对照。未达前 D8 仍不得写完整闭环 |
| D9 | 招募豪礼 / 英雄图鉴（Menu_HeroCollect） | ❌ | 点“招募豪礼”报 `Menu_HeroCollect.lua:260 nil (local 'netInfo')`，面板未打开（r175_a） | 需定位 HeroCollect 所需 netInfo（可能为图鉴/收藏数据或活动数据） |
| D10 | 招聘扩展：连续招募滑块/自动分解/心愿/奖池推荐/复刻日历/招募豪礼 | ⚠️ | 复刻日历弹窗可开（r173_a，3 个复刻池+日期+奖池预览/推荐按钮）；自动分解下拉可点 | 连续招募/自动分解/心愿/奖池推荐/招募豪礼未做 |
| D11a | 英雄经验自动升级（打野/战斗经验→等级/属性/领兵刷新） | ✅ | **Round 69 实机**：连续两次计时打野（+600 exp/次；`tick: march arrived ... exp=600`）→ 英雄面板对照：**曹操/孙武 25→27 级、腓力四世 20→22 级**；曹操 领兵 10000→10800、武力 185→195、守备 203.5→214.5、谋略 166.5→175.5、摧城 92.5→97.5（图 226/227，r624→r635）；存档 `heroes 14:(27,0) 18:(27,0) 16:(22,0)`；经验满自动升级（面板无手动升级按钮）；`AddHeroExp 2897` 仅作为服务端经验入口在单测覆盖 | 自动升级无升级弹窗/特效（等级直接刷新）；`D11b` 材料升级未实机 |
| D11b | 材料/经验道具手动升级：`HeroLevelUp 248/6007`（→249/6008）、`AddHeroExp 2897` | ⚠️ | **仅单测/后台实现**：`game_logic` 248/6007→249/6008、2897→2898 已实现并有单测；`player_data.hero_level_up`/`add_hero_exp` 已实现；本地 `ItemConfData` 无经验道具；英雄面板（图 226/227）未见手动“升级”按钮/材料升级入口 → **无客户端入口实机证据** | 需找到官方材料/经验道具来源与手动升级入口（或确认此版本无手动入口仅自动升级）后实机验收；不得以单测冒充实机 |
| D12 | 技能等级升级 1024/1025（技能点+铜钱） | ⚠️ | 后台已实现+单测（1→2 级扣 10 技能点+5000 铜钱） | **Round 85 进展**：主城底栏“技能”→ `Menu_HeroSkillListN`（技能管理界面：已获得 14 技能/列表/筛选/查看；修复 1743→1744 refreshTime nil 后正常打开，无 Lua 报错，图 276/r965）；“查看”→ `Menu_HeroSkillDetail`（图 277/r966）；“+” → `Popubox_HeroSkillStage` 升阶弹窗（进阶；D4 已实机，图 278/r967）。**mem11 反汇编 `PopupBox_HeroSkillLevelUp`**：`m_BtnR`→`OnClickLevelUpBtn`→`HeroUtil.CheckStrengThen`→`Pan_HeroSkill:OnLevelUpClick`；`HeroUtil.RequestHeroSkillLevelUp` 校验新手 buff/技能等级/技能点后发 `Req_HeroSkillLevelUp_A2S`（250/251；另有 1024/1025 HeroLvUpSkill，服务端已实现）；RefreshUI 按 `not GetSkillLevelInMax(...)` 控制 `m_BtnR` 显示，当前隐藏（r962）→ 等级升级入口仍未通。**Round 69**：英雄面板点技能“对酒当歌” → `PopupBox_HeroSkillLevelUp`（图 228）。；**Round 87**：技能弹窗切 1 号技能“天下归心”显示 技能等级 1、描述 16.10%▶17.20%（图 282/r981），仍无升级按钮/费用；艳后同样无按钮（图 283/r982）→ 非个别英雄；反汇编（mem11 `PopupBox_HeroSkillLevelUp` RefreshUI 0x30b18706f00）：`m_BtnR:SetVisible(not A21)`，`A21:=HeroDataCtrl:GetSkillLevelInMax(...)`，技能网数据 `R14=HeroTeamUtil.GetHeroSkillNetDataByTeamType(...)`（默认 `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；`GetSkillLevelInMax` 返回 `equipSkillIndex`/`tuPoIndex` 或 nil（与 `HTET_SkillUnlock` 天赋/槽位相关），当前为真→按钮隐藏；条件细节未打通，1024/1025 未实机；**Round 90**：补发 `proto_HeroSkill.equipHero(6)`（heroInfo.skill(13) 与 hero.skill(7)，200065→[18] 曹操、200016→[14] 孙武）；实机曹操技能弹窗仍无升级按钮（图 300/r1030）→ 按钮仍隐藏，`GetSkillLevelInMax`/`GetSkillStatus` 条件未满足或依赖其它数据；1024/1025 仍未实机；详见 `analysis/d12_skill_upgrade_evidence.md`；**Round 91**：`GetHeroSkillSlot`（0x402b0e4a080）按配置取主将/固有槽位、其余遍历 `proto_Hero.heroSkillSlot(21)`（服务端未下发，暂未改）；`equipHero(6)` 仍不显示升级按钮，`m_BtnR` 隐藏原因待定位（R14/`GetSkillLevelInMax`）；1024/1025 未实机；**Round 92 边界结论**：加候选技能 200067（天下归心）到曹操技能并重启后弹窗仍无升级按钮/费用（图 304/r1050，实验已回退）；`GetHeroSkillSlot`/`heroSkillSlot(21)`/`GetSkillNetInfo`/`equipHero`/`HeroSkillCategory`/`GetSkillStatus` 均已核对未见决定性；**服务端 1024/1025 已实现+单测，但客户端升级入口条件不满足、根因未明；1024/1025 未实机，不宣称技能升级完成**；D12 保持 ⚠️，后续不再空转 |
| D13 | 一键升星 490、升红/指定道具进阶 1031、合成 244 | ⚠️ | 后台已实现+单测 | **Round 86**：升星/进阶面板 `Menu_HeroUpStarN` 实机（腓力四世 3★→4★：`246 body 08101004` → 247+552 → `PopupBox_HeroStageUpSuccess_UGUI`“进阶成功”，存档 star=4、信物 19016 2→0；图 279–281/r972–974）；“属性点 +0/+20”差异定位为客户端成功弹窗按旧阶配置 `giveAttrPoint` 取值（mem13）；**一键升星 490**：客户端 net 有 `HeroOneKeyStarUp`/`Req_HeroOneKeyStarUp_A2S`，已加载 UI 脚本未见调用，`m_BtnStar`→`OnClickStarBtn` 打开进阶面板，面板无一键升星按钮 → 入口未定位（仅单测）；**升红 1031**（`Req_HeroSurmount_A2S`）UI 未实机；**合成 244** 未实机；**Round 87**：满星曹操星标区→ `Menu_HeroUpStarN` 五阶全金、底部“已进阶”（图 284/r983；无升红/突破/一键升星按钮）；490 仅 net 绑定、1031/244 UI 仍未通；**Round 88**：246 后面板刷新/信物数量修复（艳后 2→3 实机图 289–293）；490/1031/244 UI 仍未通；**Round 91**：曹操面板右上两图标：(1753,161)=兵种专精 tooltip「剑士、弓兵」（图 302/r1041）、(1837,161) 无新 UI；升红/一键升星/合成入口仍未找到 |
| D14 | 打野给经验/道具/铜币 + 英雄升级（982/990/1326） | ✅ | 实机全链路（Round 53）：1182→结算英雄 14/18 20→21、16 15→16（各 +300 exp），道具 2020×500/2021×500/7003×10 + 首胜 100/100/5，铜币 +1500；奖励弹窗图 165、怪消失/铜币+1500 图 166。**证据补齐（Round 57–60）**：英雄面板 170 曹操 21 级 / 171 孙武 21 级 / 172 腓力四世 16 级（均 0/300）；**客户端背包 UI**（主城右下展开箭头→背包，`Menu_Package`）：图 177 背包总览，点选 2020=**技术点数 600/600**（图 178）、2021=**文化点数 600/600**（图 179）、7003=**1帝国币 15/15**（图 180），与存档 600/600/15 完全一致。`hero_hunt.py` 31 项单测 + 1182 结算测试 | G3b（默认世界搜索/定位、“当前最高可挑战”）仍 ⚠️；`CFDG_HUNT_NEAR_CITY=1` 仅近城测试场景；真实行军动画/战报属 G4/G5 |
| D15 | 英雄天赋 837/1213/841-844、天赋核心、觉醒 | ❌ | 界面可见“尚天赋/30级解锁/25级解锁” | 未实现（AOEPBIN 天赋表未解密，条件 185/187/191 里程碑有关） |
| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ❌ | 将印 item 270xx(IT_HeroGoldenSeal) 已识别 | 未实现 |
| D17 | 英雄重置/技能重置/无损重置 | ❌ | 文本有重置说明 | 未实现（1333/1900/1219 等） |
| D18 | 传奇殿堂 / 传奇英杰 / 传说信物兑换（`Menu_AdvancedSkillHallofLegends`、`PopupBox_AdvancedHeroExchange`） | ⚠️（**招募券兑换 1804/1805 实机 ✅**；英杰激活/前往招募/传奇战技未通） | **Round 89（招募券兑换实机）**：1804 `SacredExchangeCollectorHero_C2S` → 1805 `{1: ItemArray}` 实现；实机 15:41:35 `1804 body=22`（孙武信物 19014×7、曹操信物 19018×1 = 8 个传说信物）→ 服务端扣 8 信物发 **传奇英杰招募券(2055)×1 + 英雄重置券(2056)×1** → 552(6771B)+1805(37B) → 客户端「恭喜获得」两券（图 297/r1024）；回传奇殿堂招募券 0→1（图 298/r1025）；存档 19014/19018 归 0、2055=1、2056=1；重登保持（图 299/r1026）；单测覆盖满阶校验/8 倍数/不足/空（120 项全绿）；测试资源为沙箱注入 `items['19014']+5`（已标注）。**Round 87**：入口 `Menu_AdvancedSkillHallofLegends`（图 285–288/r984–989）三页签：传奇战技（空）/传奇战将（女帝/陆逊/亚历山大 5★“英杰”、英杰状态未激活、招募券 0）/神策战技（空）；兑换弹窗 传说信物 0/8。 | **未通**：英杰状态激活（需下发 `isCollectorHero=true` 收藏英雄，CollectorHero/HeroConfig 表未解密）；「前往招募」/传奇英杰招募；传奇战技/神策战技（`SacredExchangeSkillData.pbin`/`SacredExchangeSkillOpenData.pbin` 仅 56B 空表，客户端无内容，1744 skillInfo 空即一致）；**Round 91**：「前往招募」→ `Menu_HeroLotteryMain_UGUI`（常规点将台英雄招募，图 303/r1044），无专属传奇英杰池；英杰激活仍需未解密 CollectHero 配置，未伪造 |

## E. 背包 / 道具 / 货币

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| E1 | 背包展示 userAttr.itemInfo(67)、道具数量同步 | ✅ | 实机 r140_a 等；单测 `test_hero_items_starup_stageup` | 背包容量/整理未做 |
| E2 | 帝国币/金币/铜币/专用招募券（接近无限） | ✅ | 实机 r140_0/r170_a：帝国币 999999999、金币 999999999、券 9999；`Player.__post_init__`；单测 | 沙盒设定 |
| E3 | 通用道具使用（经验书/礼包/自选箱/加速道具） | ❌ | 仅招募券/信物/技能点专用逻辑 | 通用 UseItem 协议未做 |
| E4 | 招募自动分解（分解信物换技能点 1014/1022 等） | ❌ | 招募界面有自动分解下拉/兑换技能点弹窗 r109_a | 未实现分解/兑换协议 |
| E5 | 装备分解/锻造/熔火石 | ❌ | — | 未做 |

## F. 邮件 / 战报 / 通知

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| F1 | 邮件列表/已读/领奖/一键读取/删除/收藏/页签 | ✅ | 实机截图 1–119；单测 | 复杂附件/过期/重要分组/其它页签未做 |
| F2 | 战报邮件（type=3）continueBattle 概览 | ✅ | 实机截图 1–119；单测 | 非真实战斗结果 |
| F3 | 战报详情/“详情对比”/MVP/兵力曲线/子报告 | ⚠️ | **Round 83（部队加成实机）**：`BattleReportTeamPerformance.buffers(6)` 下发 `BattleReportSoldierTypeBuffer`：我方剑士(101) 五项 BRBT（0.05/0.02/0.03/0.02/0.05）、敌方枪兵(102)（0.02/0.01/0.02/0.01/0.03）；实机 14:55:26 `846` → 先 `1471(604B)` 后 `847` → **图 269/r942：队伍加成·兵种 剑士 vs 枪兵；武力攻击 +5.0%/+2.0%、谋略攻击 +2.0%/+1.0%、武力防御 +3.0%/+2.0%、谋略防御 +2.0%/+1.0%、生命 +5.0%/+3.0%**；无 Lua 报错；百分比格式=value×100（r940 图 270 首轮 5.0→+500.0% 后改小数）。**自建标注**：兵种名来自真实 SoldierType(101/102)，五项数值为自建百分比（非官方战斗回放/非真实英雄属性加成），仅“队伍加成”组有数据。**Round 79** 技能详情真实技能（6 个真实技能+每技能统计；图 262；每技能伤害 12000/18000 自建并标注）；数据统计 30000/22000/8000/2000 仍自建；**Round 75** 英雄 孙武/曹操/腓力四世+reply error 清除（图 245/246） | 部队加成数值为自建百分比、仅队伍加成组；英雄/技能/装备加成组（heroInfo property/buffInfo/armsBuffInfo、weapon）未下发；展开箭头未验；技能/英雄伤害非真实回合回放；MVP/兵力曲线/多子报告/观战未做；G5 ⚠️ |
| F4 | 红点/通知推送（内置 RedDot/RedPointPush） | ⚠️ | 部分空回复/通用 | 系统红点未做 |
| F5 | 跑马灯/公告/系统消息 | ❌ | — | 未做 |

## G. 世界地图 / 行军 / 战斗 / 资源地 / 名城

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| G1 | 世界地图场景/相机/实体（1 城+4 怪+48 资源地）、s1004 坐标/格子 | ✅ | 实机截图 123–125；`world.py`；单测 | 资源地等级数字/图标、部分 WET 实体未做 |
| G2 | 怪物实体（conf 12 Lv15 / 211 Lv30，move/behavior 组件） | ✅ | 实机截图 123–125；单测 | 当前镜头下怪物未明确辨认 |
| G3a | 近城打野闭环（`CFDG_HUNT_NEAR_CITY=1` 场景）：1342/1042→1043 搜索、点怪面板、出征面板、1326→1327、1182→1183→1028/994/1415/552 | ✅ | 实机 Round 51–53：出征面板正常（图 161）→1326→1327→1182 ChangeEntityAction→1183(march id 9700773874931)→1028 MonsterRewardNtf→994 delete→1415→552→奖励弹窗（图 165）→怪消失/铜币 +1500（图 166），无 Lua 报错；`hero_hunt.py` 31 项单测 + `test_change_entity_action_1182_hunt_settlement` | 仅近城测试场景；默认世界见 G3b；真实行军动画/战报属 G4/G5 |
| G3b | 默认世界（不设 `CFDG_HUNT_NEAR_CITY`）搜索/定位/找到怪物 + “当前最高可挑战”等级显示 + 完整击杀 + 重复测试可复现 | ✅ | **Round 61**：`1056 BatchGetGridPointInfo → 1057` 修复网格/等级数据，面板「当前最高可挑战：3级/30级」+滑条（图 181/183），`1042→1043(775B)` 定位 (1304,1337) 并弹怪详情/攻击（图 182/184）。**Round 63（完整击杀闭环）**：默认世界搜索后点「攻击」→ `1326→1327(81B forecast-monster)` → `Menu_MarchFloat` 出征面板（图 194：1 孙武队、行军 00:00:12、体力 15、优势明显）→ `PopupBox_MarchConfirm` 风险提示（图 195：我军 1,749 vs 敌军 1,500）→ `PopupBox_Common2_h` 舰船装配提醒（图 196）→「坚持出征」→ **11:19:22.379 1182 ChangeEntityAction**（actionType=2 target=9100000001 presetTeam=1）→ `HeroHunt WIN(1182) entity=9100000001 conf=211 Lv30 teamPower=17919/12000 heroes=[14,18,16] exp=600`（14/18 21→23、16 16→18）→ `1183(36B)` + `1028 MonsterRewardNtf`（2020×500/2021×500/7003×30 + 首胜 200/200/10）+ `994 delete 9100000001` + `1415(52,killed)` + `552` → `PopupBox_GetItem2` 奖励弹窗（图 197：首胜 10/30 帝国币、200/500 技术/文化点）→ 确认后 `PopupBox_GetItem2` 关闭、**怪物消失、铜币 21.6万→21.9万（+3000）**（图 198）。存档核验：2020/2021=1300、7003=55；`hunt_state` kills `{211:1}` / dead `9100000001`。全链路无 Lua 报错 | 真实行军动画/计时/路线/撤回与战报属 G4/G5（本链路为服务端即时结算）；`server/data/hunt_state.json` 清空 `{}` 后可重复首胜/击杀测试 |
| G3b-kill | 默认世界完整击杀（点怪→攻击→出征→1182→结算/奖励/怪消失，不设 `CFDG_HUNT_NEAR_CITY`） | ✅ | ~~**Round 63（旧即时结算流程，已被 Round 68 取代）**：11:18:27 默认世界搜索定位到 9100000001(Lv30/conf211)；11:18:45 `1326→1327`；11:19:22 `1182` → `HeroHunt WIN conf=211 Lv30 exp=600`；`1183/1028/994(delete)/1415/552` → `PopupBox_GetItem2` 奖励弹窗 → 确认后怪消失、铜币 +3000；存档 2020/2021=1300、7003=55、14/18=23 级、16=18 级（图 194–198，`analysis/g3b_evidence.md` Round 63）~~。**Round 68 起（现行行为）**：1182 先登记 12s 计时行军（`HeroMarch START(1182) march=9700773946101 cost=12s`）→ 仅回 `1183 march-started`；到达时刻 tick 才结算并推 `1028/994/1415/552` → 奖励弹窗 → 确认后怪消失、铜币 +3000；复验见图 219–225（`analysis/g4_evidence.md`）；Round 69 第二次计时打野再次复验（图 226/227，`analysis/d11_evidence.md`）。旧流程仅作历史，勿当现行 | 已闭环（现行=计时行军后结算）；真实行军实体/路线与战报见 G4/G5 |
| G4 | 真实行军（行军实体/计时/路线/撤回 533/回城） | ⚠️ | **Round 85（G4 回城/撤回实机入口边界：Android 模拟器入口不可达，不再空转）**：综合 R76–R85 实机+静态——多选/操控 HUD（`Hud_Common_Army` `m_TogSelect`/`m_BtnRecall`；`OnClickBtnRecall` 不在 mem8–mem12 已加载脚本）、右侧部队列表 `HudCommon_RightPanelArmyList`/`OutsideRightPanel('armyList')` 未出现、WorldBtnConfig 16 召回行（id 275 全部回城 funType 3 / id 206 快速召回 funType 831）不在自队按钮 funType 集、F/F2 快捷键在模拟器未启用（R80/R81）、`NFUE_TroopsRecall=140` 不充分（R78）→ **回城/撤回操作入口不可达（外部客户端/模拟器限制）**；撤回/回城服务端仅单测（1182 `EA_Return(7)`/`EA_Retreat(5)`+`cancel_marches`）；**Round 82（多选/召回 HUD 静态核查，仍 ⚠️）**：`Hud_Common_Army`（`m_TogSelect`/TogMulSelect、`m_BtnRecall`/OnClickBtnRecall、`m_BtnDeFensive`、`m_TogBlockEnemy`；监听 `ArmyMultiSelect` 与 EnterControlMode）；`m_BtnRecall` 可见性(0x48868ca2480) 在 Outside 且非奇迹/阵营战时 SetVisible(true)；`OnClickBtnRecall` 不在 mem8/mem10；右侧 `HudCommon_RightPanelArmyList`/`HudCommon_OutsideRightPanel`('armyList') 为部队列表；实机选中单队仍无多选/召回 HUD，入口未定位；撤回/回城仍仅单测（EA_Return(7)/EA_Retreat(5)+cancel_marches）。**Round 81**：KEYCODE_M 不开邮件 → 模拟器快捷键未启用（图 267）；**Round 80**：WorldBtnConfig 16 行召回配置（“全部回城” funType3/“快速召回” funType831）、ArmyReturn 仅快捷键、头盔点击无效、F 键无效；**Round 79**：60s 选中 r880 倒计时 00:00:23；**Round 78**：选中态/倒计时（图 259–261）；**Round 77**：tick 域修正+207 → 移动/路线/到达（图 253–258） | **已实机**：移动/路线/到达（253–258）、选中态/倒计时（259–261、264、266）。残留（G4 ⚠️）：~~回城/撤回实机入口~~（**Round 85 边界：Android 模拟器入口不可达**）、实机撤回/回城、回城动画、行军文案、982 其它 action、多路径点/弯道；116 项测试全绿 |
| G5 | 真实战斗/战报/CSBattleResult/观战/多队 | ⚠️ | `server/battle.py` 沙盒 + 战报概览（F2 ✅）；**Round 73：战报详情“详情对比”UI 实机打开（F3：846/847+1471，英雄配置/数据统计真实渲染，图 239/240）；Round 75：数据修复——英雄 孙武/曹操/腓力四世 不重复、1471 先于 847 清除 reply error、四页签可切换（图 245–248）**；打野计时行军后到达即时判胜（G4） | 真实战斗协议/CSBattleResult/回放/多队/观战未接；战报详情数据来自战斗模拟器（每英雄伤害为自建分配）；技能明细/部队加成数值未下发；MVP/兵力曲线/多子报告未做 |
| G6 | 资源地占领/采集/驻扎/放弃/资源点战斗 | ❌ | 48 资源地仅渲染 | 未实现协议 |
| G7 | 名城/关卡/中立城/联盟城/攻防 | ❌ | — | 未做 |
| G8 | 蛮族/营地/活动野怪/体力/次数限制 | ⚠️ | 4 只怪（conf 12 Lv15/211 Lv30）；`LordInfo.lordEnergyInfo(4)` 已下发体力 100（Round 40 修复，552 含该字段） | 实机未观察到体力消耗/次数限制；刷新策略（默认 300s）未实机验证 |
| G9 | 世界聊天/标记/坐标跳转/搜索 | ❌ | 内城聊天回显已通 | 世界地图交互未做 |

## H. 任务 / 成就 / 活动 / 社交 / 商业化

| # | 系统/功能 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| H1 | 主线/章节任务（26 章） | ⚠️ | **Round 84（204/205 任务领奖修复实机）**：旧档 `status=3, reward=0` 误拒 → 修复后实机 15:01:28 点序章宝箱 `204 → 205(rewarded)+552`，弹“恭喜获得”4×5000（图 272/r952），任务面板推进“第1章 重整旗鼓”（图 273/r953），存档 reward=2/chapter=2/210010、钻石+20/银币+1000；重登保持（图 274/r954）；防重复单测；26 章“每章首项默认领奖”；任务栏/奖励/章节推进实机 | 真实条件链未做（自定义压缩条件）；第2章面板显示章节奖励预览、其领取入口/显示待复核 |
| H2 | 支线/日常/周常/委托/悬赏（BountyTask） | ❌ | — | 未做 |
| H3 | 成就/里程碑（成长里程碑 19 项） | ⚠️ | userAttr.milestoneInfo(62) 已下发 19 条（Round 32.2）；MilestoneChallengeConfData 已读 | 里程碑 UI/领奖/进度未做未验 |
| H4 | 活动中心/限时活动/签到/七日/战令/回归/节日 | ❌ | 顶部“活动/新君专属/尊享/商城”入口可见；**Round 93（实机勘查）**：「活动」→ `Menu_EventNew`（活动中心，图 305/r1060）与「新君专属」→ `PopupBox_EventList_UGUI`（图 306/r1062）均可打开但**内容空白**（无活动条目、无 Lua 报错、服务端无请求）；服务端仅热更过 HeroRecruitGeneralPool(1379)，未提供活动配置/列表 | 活动系统为数据驱动：需活动配置表与协议；当前无活动数据，不伪造活动/假按钮；H4 ❌ |
| H5 | 联盟（创建/加入/捐献/科技/帮助/集结/领地） | ❌ | 聊天 JoinChatGroup 有 | 未做 |
| H6 | 好友/社交/邮件社交/个人主页/访客 | ❌ | 君主信息可开（r130_a） | 未做 |
| H7 | 排行榜 | ❌ | — | 未做 |
| H8 | 商城/礼包/交易/拍卖/市集/充值入口 | ❌ | 顶部“商城”可见 | 未做（私服不接真实支付） |
| H9 | 新手引导/教学/红点/活动日历 | ⚠️ | 序章任务可领奖；复刻日历可开 | 教学/红点体系未做 |
| H10 | 短视频 / ShortInfo 短信息（`PopupBox_Video`、1445/1446） | ❌ | **Round 93**：主城左下卷轴 (84,933) → `PopupBox_Video`（15:55:53）；同时客户端报 `./Data/ShortInfo/PlayerAndAllianceShortInfoMgr.lua.bytes:126: attempt to index a nil value`（`requestNetCallback`），服务端对 `1445` 两次回 generic-empty `1446`（seq 79/80，body 6）；图 307/r1063 | ShortInfo（1445/1446）未实现；`apk_net_pb` 未见 ShortInfo 消息定义，需在弹窗打开时新 dump 反汇编 `PlayerAndAllianceShortInfoMgr` 后补字段 |

## I. 技术质量 / 长期可玩

| # | 项目 | 状态 | 证据 | 缺口/下一步 |
|---|---|---|---|---|
| I1 | 自动化回归测试 | ✅ | 停止编辑后 `run-tests.cmd`（干净环境，不设 `CFDG_HUNT_NEAR_CITY`/`CFDG_MONSTER_MAX_LEVEL`/`CFDG_SEASON_PACKAGE_SELECT`）→ **Ran 121 tests … OK / All tests passed.**；`python -m unittest discover -s server\tests` 同样 **121 项 OK**（Round 90 新增 test_hero_skill_equip_hero_field_sent；Round 89 新增 test_sacred_exchange_collector_hero_1804_consumes_legendary_shards；Round 88 新增 test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache；Round 85 新增 test_sacred_exchange_skill_open_1743_replies_reset_timestamp；Round 84 新增 test_get_task_reward_204_claim_duplicate_and_persist；Round 73 新增 test_battle_report_detail 2 项；Round 68 新增 TimedMarchTests 2 项、1182 两阶段重写；Round 64 更新登录回复断言含 1379 + e2e 接收 1379） | 每轮保持全绿 |

| I2 | 实机可复现证据（截图/日志/抓包） | ✅ | `docs/screenshots/` 1–146；`server/logs/`；官方抓包 `analysis/official_*` | 每轮补；局部缺口见对应行 |
| I3 | 文档/对照表/缺口报告同步 | ✅ | README §1–§64；update-record-plan §1–§89；blockers-report；本清单 A–BL；`analysis/d7_evidence.md`、`analysis/g4_evidence.md`（§16 Round 82、§17 Round 85 边界）、`analysis/d11_evidence.md`（Round 85）、`analysis/d12_skill_upgrade_evidence.md`（Round 90–92 边界）、`analysis/d13_star_up_evidence.md`（Round 86）、`analysis/legend_hall_evidence.md`（Round 87）、`analysis/star_up_refresh_evidence.md`（Round 88）、`analysis/legend_hall_exchange_evidence.md`（Round 89、§5 Round 91）、`analysis/event_center_recon.md`（Round 93）、`analysis/f3_battle_report_evidence.md`（§9 Round 83）、`analysis/task_reward_evidence.md`（Round 84）；页眉/I1/I3/当前行测试数统一为 **121 项**（Round 93 核对） | 每轮补；本轮统一为 121 项（历史轮次保留当时数字） |

| I4 | 客户端资源完整性（头像/模型/图标/场景） | ⚠️ | 头像/技能/天赋图标+英雄模型+16 场景已补（225 文件/820MB，图 132）；玩家头像恢复 | 招募演出视频 heroCompose_*.mp4、`icon_n_heroskill` bundle 未推 |
| I5 | 稳定性/长时间运行/内存/存档损坏恢复 | ⚠️ | 单测/多轮重启稳定；player-42 旧档损坏自动备份 | 长稳验收未做 |
| I6 | 数据驱动/可配置/无硬编码假数据 | ⚠️ | 多数表来自官方 pbin；概率/消耗/奖励/经验为沙盒值并标注 | 逐步替换为官方可读值 |

## J. 下一批优先队列（按影响排序）

1. **G3a 近城打野闭环**（已完成；G3b 默认世界与 D14 背包 UI 截图待补）：先静态反查 `SearchMapEntity 1042/1043`、`ForecastAutoFightMonster 2039/2051`、`CreateMarch 159/161` 与 990/1326/982 的真实使用；在世界地图/搜索面板捕获真实 C2S；再完成点怪→990 详情→1326 预览→982 出征→奖励/经验→怪物消失→回城，并验证英雄升级。
2. **D7 赛季卡包收尾**：选池弹窗确定（2644/2645 实机）、高级招募 2000/5 连与 10 连 featured 实机、剩余次数计数语义对齐。
3. **D8 奖池预览**：继续定位 `milestoneInfo` 真实来源（走官方只读抓包对照/解 `.tba` 字符串，不再盲塞字段）；同时查 **D9 招募豪礼 netInfo**。
4. **D11/D12 英雄升级/技能等级升级入口**：打野经验→英雄面板等级/经验条变化→升级；技能等级“升级”按钮实机。
5. **G4/G5 真实行军与战斗/战报**：打野若卡行军/战报，补 `BattleFinishNtf`/`BattleReport`/行军实体；再接资源地战斗。
6. **G6 资源地占领/采集** + 内城资源产出链路；**H1 任务真实条件链**；**C5 伤兵/治疗**；**F3 战报详情**。
7. **D12/D13/D15/D16 英雄成长扩展**（技能等级 UI/一键升星/升红/天赋/装备）。
8. 按 §O 完整玩法模式清单推进：新手战役/帝国军演/失落遗迹/海岛探索/巴别塔/全境远征/锋线护送/塔防、云游/市集/拍卖、帝国报纸、飞艇、观战、集结/攻城/迁城/驻防；联盟/社交/排行/商城（H4–H8）。
9. 每轮收尾：停止编辑后重跑 `run-tests.cmd` 给最终全绿结果 + 更新文档 + commit/push；不提前 complete。

## N. 客户端可见入口盘点表（HUD / 面板）

> 口径：入口名以实机截图/日志看到为准；“预期协议/状态”为进入后应走的协议与应有服务端效果；
> 状态只用 ✅ 实机闭环、🧪 仅单测/协议、⚠️ 部分、❌ 未实现或入口不可用。最终以“所有入口都能真实进入并产生服务端效果”为准。

| 入口 | 位置/预期协议·状态 | 当前状态 | 实机证据/备注 |
|---|---|---|---|
| 世界地图 | 内城左下大按钮；场景/实体同步 → 打野 990/1326/982（或 159/1042/2039） | ⚠️ | 可进世界地图；**主城旁可见普通蛮族并可点击**（图 150，临时 `CFDG_HUNT_NEAR_CITY=1` 场景）；点怪弹怪物面板（图 151）；点攻击开出征面板（图 152）但队伍 cfg nil/出征无 C2S |
| 招募（英雄招募） | 内城右下；1287/1288/492/493/2644/2645 | ⚠️ | 17 活动池+抽卡（图 136–138）✅；赛季卡包入口/免费抽/398 实扣（图 142–145）已通；选池确定、高级招募 2000/10 连、计数语义未闭环（D7） |
| 英雄 | 底部“英雄”；heroInfo/1478/1479/246/1026/1006 | ✅/⚠️ | 列表/详情、升星、技能升阶、属性加点实机（图 128/129/132）；**Round 85**：底栏“技能”技能管理界面修复（1743→1744，图 276）、技能详情/升阶弹窗可开（图 277–278）；升级/技能等级升级按钮入口未定位（D11/D12） |
| 编队 | 底部“编队”；1423 预设队伍 | ✅ | 编队/出征面板选队（图 141/153）；自动补兵等扩展未做 |
| 技能 | 底部“技能”；1018/1020/1842 | ⚠️ | 装配可、第三槽显示“+”未生效（D5） |
| 联盟 | 底部“联盟”；联盟全协议 | ❌ | 仅入口可见；聊天 JoinChatGroup 有，联盟系统未实现（H5） |
| 议政厅 | 底部“议政厅”；建筑 141/142/143/144 等 | ✅ | 建筑升级/新建/预约/加速实机（图 1–119）；拆除未做（B4） |
| 邮件 | 左侧信封；邮件列表/战报 | ✅/⚠️ | 列表/领奖/战报概览实机；详情对比/MVP 未做（F3） |
| 序章/章节任务 | 左侧任务面板；主线/领奖 | ⚠️ | 可领奖/推进（图 213 序章）；真实条件链未接（H1） |
| 特权 / 社区 / 尊享 / 攻略 | 顶部左侧四个入口 | ❌ | 截图可见，未进入验证、无对应实现（H4/H8/其它） |
| 活动 / 新君专属 / 商城 | 顶部右侧三个入口 | ❌ | 截图可见；活动中心/商城/新君活动未实现（H4/H8） |
| 复刻日历 | 招募页左下；复刻池/自选池 | ⚠️ | 弹窗可开（r173_a：3 个复刻池+日期+奖池预览/推荐）；点赛季条目会开 `Menu_HeroesRallyRemake`（定策王姬/卡池选择 1/3，图 143），确定无 C2S，未完成选池/复刻抽卡 |
| 招募豪礼 | 招募页左下宝箱；Menu_HeroCollect | ❌ | 报 `Menu_HeroCollect.lua:260 nil (local 'netInfo')`（D9） |
| 奖池预览 | 招募页右上；1337/1480/1802 | ❌ | 报 `Menu_HeroLotteryMain_UGUI.lua:2679 nil field 'milestoneInfo'`（D8，未解） |
| 赛季卡包（问鼎/割据/群雄） | 招募页左侧列表；recruitSeason(31)+1288 field5+2644/2645 | ⚠️ | 见 D7：3 条赛季卡包（图 153）、398 实扣、计数修正（图 154）；选中态重复（已修）、高级招募 5 连实机已通（图 211–213）、10 连/选池确定未通；1379 热更替代手工表补丁 |
| 打野搜索/托管 | 世界地图左下放大镜；SearchMapEntity 1042/1043、ForecastAutoFightMonster 2039/2051 | ⚠️ | 搜索发 1042 回 1043（610B，推荐怪/reqLevel=30，镜头移动）；“当前最高可挑战”仍空白；怪物可见可点（图 150）；**实测点“打野托管”→ 打开 Menu_MarchFloat（未发 2039）**，与攻击同一面板 |
| 出征面板 | 世界地图右上“+” / 点怪→攻击；ForecastMarch 1326/CreateMarch2 982 | ⚠️ | 面板可开（图 141/152：孙武队、1,749/24,000 兵、体力 50+50、出征按钮）；**报 `ListItem_MarchFloatTeam.lua:74/Menu_MarchFloat.lua:604 cfg nil`、`:950 teamData nil`**，队伍栏显示“空闲编队/复活中”，点出征无 C2S；未发 1326/982 |

## O. 完整玩法模式覆盖（客户端可见/官方模式逐项）

> 依据：`docs/update-record-plan.md` §1 模式总表、官方客户端配置/文本、本轮清单 A–N。**未实现/未实机的模式一律不标通过**；
> 目标为“所有入口都能真实进入并产生服务端效果”。

| 玩法模式 | 客户端入口/依据 | 状态 | 说明/证据 |
|---|---|---|---|
| 内城建设与经营 | 内城 HUD/议政厅/建筑面板 | ✅/⚠️ | B1–B10 已实机（升级/新建/预约/加速/征税/兑换）；拆除、市集交易未做 |
| 英雄招募与养成 | 招募/英雄/技能 | ⚠️ | D1–D14 部分实机；赛季卡包未闭环、奖池预览/招募豪礼未修、升级/技能升级入口未定、天赋/装备未做 |
| 世界地图/打野/行军 | 世界地图/打野面板/出征 | ⚠️ | G1–G3 入口与面板可开，打野实机闭环未达；G4 真实行军未做 |
| 邮件/战报 | 邮件/战报页签 | ⚠️ | F1/F2 概览已实机；F3 详情/MVP/曲线未做 |
| 主线/章节任务 | 左侧任务面板/序章 | ⚠️ | H1 领奖/推进沙盒；真实条件链未接；支线/日常/周常/悬赏未做 |
| 成就/里程碑 | 荣耀之路/成就入口 | ⚠️/❌ | H3 milestoneInfo(62) 已下发 19 条但 UI/领奖未验；里程碑挑战条件未实现 |
| 新手战役 | 副本/玩法（update-record-plan 副本/玩法行） | ❌ | 未实现（无服务端协议/无实机） |
| 帝国军演 | 同上 | ❌ | 未实现 |
| 失落遗迹 | 同上 | ❌ | 未实现 |
| 海岛探索 | 同上（userAttr 有 islandExploreInfo 但未实现） | ❌ | 未实现 |
| 巴别塔 | 同上（客户端 `TowerOfBabelMgr.lua:25 nil data`） | ❌ | 未实现 |
| 全境远征 | 同上 | ❌ | 未实现 |
| 锋线护送 | 同上 | ❌ | 未实现 |
| 塔防 | 同上 | ❌ | 未实现 |
| 云游/市集/拍卖/交易 | 顶部商城/市集/拍卖入口 | ❌ | B9 仅征税/资源兑换；市集/拍卖/交易未做 |
| 帝国报纸 | 内城报纸入口 | ❌ | 未实现（update-record-plan §45 明确未做） |
| 飞艇 | 活动/玩法入口 | ❌ | 未实现 |
| 观战 | 战斗观战 WatchBattle 766/768 | ❌ | 未实现（G5） |
| 集结/攻城/迁城/驻防 | 世界地图/联盟/编队 | ❌ | G4–G7/H5 未实现（联盟集结/攻城/迁城/驻防） |
| 联盟/社交/排行/商城/充值 | 顶部/底部入口 | ❌ | H5–H8 未实现（私服不接真实支付） |
| 签到/七日/战令/回归/节日活动 | 活动中心 | ❌ | H4 未实现（当前主要活动=招募卡池） |
| 兵种训练/伤兵/治疗/解散 | 兵营/治疗房舍/编队 | ⚠️/❌ | C1–C3 训练已实机；C4 训练加速弹窗、C5 伤兵/治疗、C6 解散/补兵未做 |
| 时代/文明升级 | 内城时代 | ✅/⚠️ | B7 已实机；时代任务链未接、过场视频缺失 |

> 注：每轮实现后在 README/update-record-plan/blockers-report 与本清单同步状态与证据；本清单为唯一权威验收口径。

## K. Round 40 实机记录（2026-12-27 深夜）
- 世界地图可进（图 139）；打野搜索面板可开（图 140）；出征面板可开（图 141）。
- RootAttr 修复：`lordInfo.lordEnergyInfo(4)`、`userAttr.monsterInfo(81)`（field1 必须为 message，误写 bool 会导致 552 解析失败登录断开）；移除 milestoneInfo 候选字段后 RootAttrNtf 322KB→5.3KB。
- 当前卡点：搜索面板“当前最高可挑战”为空 → 搜索无 C2S；出征无目标无 C2S；未捕捉 990/1326/982。下一轮优先：定位怪物点击/搜索触发，打通 G3/D14 实机。
- 测试 100 项通过（新增 `test_user_attr_world_fields`）。

## L. Round 41 实机记录（2026-12-27 深夜）
- 监督验收（基于 2e7e73f）优先项：活动卡池（已 4a0c735 完成，图 136–138）、奖池预览（未解）、打野实机（未通）、英雄升级/技能升级入口（未定位）。
- 奖池预览调查：点击预览/招募豪礼均无 C2S；热更 Lua `mgr__ui.tba`/`modbundle_hero__ui.tba` 字符串混淆；配置 pb 1646 个无 milestoneInfo；Frida attach 后客户端退出、0 chunk dump。`milestoneInfo` 来源仍未定位（D8 保持 ❌）。
- 更正：登录 501 根因=monsterInfo(81) field1 误写 bool；已修复（D14/世界地图仍待实机）。
- 回归：`run-tests.cmd`（null 跳过 pause）→ 100 项全绿。

## M. Round 42 实机记录（2026-12-28 凌晨）
- **真实调用链定位**：官方 RootAttr 552_004 含 `heroRecruit.recruitSeason(31)`（poolId=0, selectPools=[2503,2603], packageId=10003 群雄, seasonProcess=8, seasonPoolEndTime ms）→ 客户端招募页据此渲染赛季卡包/选池；候选池来自 1288 `field5 seasonCardInfo`、`field7 packageWaitSelect`、`field8 packageInfo`；选择走 `SelectRecruitPackagePool 2644/2645`；客户端实际加载 `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（无 201-203 行）。
- **实机**：招募页左侧出现赛季群雄/赛季割据/赛季问鼎（图 142），下滑仍有 17 活动池；点赛季条目打开 `Menu_HeroesRallyRemake`（定策王姬/卡池选择 1/3/确定，图 143）——确定无响应未闭环；免费抽 `492 pool=203` 结果页出兰陵王新 5★、技能点+20（图 144）；免费耗尽后 398 帝国币单抽两次实扣（999999999→999999601→999999203，图 145）；全程无 Lua 报错（修复 extroInfo 后）。
- **已修**：`recruitSeason(31)`、1288 field5/7/8、2644/2645、extroInfo(26) 覆盖 24 池（修 `PopupBox_HeroLotteryShowReward.lua:615 nil extroInfo`）、赛季池 freeTimes/totalCount/used 跟踪。
- **未闭环**：高级招募/10 连实机入口（仅协议/单测验证 10 连 featured）、选池弹窗确定、剩余次数 UI 计数语义；活动卡池/复刻日历入口核对、奖池预览 milestoneInfo、打野实机、英雄升级/技能升级入口仍待办。
- **测试**：101 项全绿（新增赛季卡包测试）。

## P. Round 43 实机记录（2026-12-28，监督验收 Round 42 后）

- **清单口径修正**：页眉/页脚/I1 测试数统一为当前真实值（**102 项**）；D6 由 ✅ 改 ⚠️（活动池完成，赛季卡包/奖池预览/招募豪礼未闭环）；D14/G3/I2/I3 同步；新增 §N 客户端可见入口盘点表、§O 完整玩法模式覆盖（新手战役/帝国军演/失落遗迹/海岛探索/巴别塔/全境远征/锋线护送/塔防/云游/市集/拍卖/帝国报纸/飞艇/观战/集结/攻城/迁城/驻防等逐项列出，未实现一律 ❌）。
- **打野协议实证（静态+动态）**：
  - 客户端源码/协议表确认：`990=GetWorldEntityDetail`、`1326=ForecastMarch`、`982=CreateMarch2`、`159=CreateMarch`、`1042=SearchMapEntity`、`2039=ForecastAutoFightMonster`。
  - 实机点搜索面板“搜索”：`CSHeader type=1042 body=16 10681a0a0a0808011800100020010801`（含 `{1:type,2:level,3:condition.monster{rarity,isIdle}}`）；此前服务端无 1042 处理 → 空 1043 → 面板“当前最高可挑战”为空。**本轮已实现 1042→1043**（`server/hero_hunt.py::handle_search_map_entity` + `game_logic.py`）：返回 position、entityId、monsterSearchRecommendInfo(4 只存活怪)、reqLevel(30)；实机回包 610B，镜头移动到推荐怪附近、无 Lua 报错。
  - **怪物不显示/rarity nil 根因**：`server/world.py::_monster_attr` 把 `proto_MonsterAttr.confId/belongCityId` 写成 field 1/3，官方 994 抓包（`official_capture_world2/994_full_22.json`）+proto registry 为 **field 8/10**；已修复。修复前 1043 触发 `MapFloatUI_Monster.lua:213 IsFirstKillMonster arithmetic on nil rarity`，修复后该报错消失。
  - 仍未闭环：①“当前最高可挑战:”文本仍空白（1043.reqLevel=30 未被绑定，需继续找真正读取字段/消息，可能来自 2039 ForecastAutoFightMonster 或 RootAttr 其它字段）；②未点击到怪物（可能被左侧任务面板遮挡/需缩放），未捕捉 990/1326/982，未完成奖励/经验/怪物消失；③打野托管 2039 未触发；④出征面板无目标仍无 1326/982。
- **测试**：`run-tests.cmd` → **102 项全绿**（新增 `test_search_map_entity_recommends_monsters_and_req_level`；`test_hero_hunt.py` 30 项）。

## Q. Round 44 实机记录（2026-12-28，打野“怪物可见可点”落地）

- **修复 1：怪物实体组件**：官方 994 抓包怪物带 `troopComponent(205)`（heroes{7}/mainHeroId=7/soldiers{102002001:300}/monsterConfId=12）。`world.build_monster_world_entity` 新增 `_monster_troop_attr` 并加 `proto.message(205, ...)`；配合 Round 43 的 `proto_MonsterAttr` field8/10 修复。
- **修复 2：测试场景坐标**：`world.DEFAULT_MONSTERS` 支持 `CFDG_HUNT_NEAR_CITY=1` 时把第 1 只普通蛮族（conf 12, Lv15）临时刷新到主城附近 (261500,266650)（仅本地验收场景；默认世界/单测不变）。
- **实机结果**：重启（带 env）→ 进世界地图（图 150 `150-world-map-near-city-monster.png`）：主城左侧渲染出蛮族小队 + 绿色等级标记；**点击怪物**成功 → 弹出 `MapFloatUI_Monster`（普通蛮族、枪兵、描述、奖励预览、顶部“攻击 8（体力）”，图 151 `151-monster-info-panel.png`）；点“攻击”→ 打开 `Menu_MarchFloat` 出征面板（孙武队、1,749/24,000 兵、体力 50+50、出征按钮，图 152 `152-march-panel-from-monster.png`）。
- **新卡点（明确可复现）**：点“攻击”后日志报 `ListItem_MarchFloatTeam.lua:74 attempt to index nil (local 'cfg')`、`Menu_MarchFloat.lua:604 nil cfg`、`Menu_MarchFloat.lua:950 nil (local 'teamData')`；队伍栏显示“1 空闲编队 / 复活中 / 00:00”，点“出征”无任何 C2S（未发 990/1326/982）。推测 `proto_PresetTeam`/队伍数据缺字段或队伍配置（cfg=队伍配置/编队配置）不匹配，需下一轮对照 `Menu_MarchFloat` 所需字段补齐后重试。
- **测试**：`test_hero_hunt.py` 新增 `test_monster_entity_uses_official_monster_and_troop_fields`（31 项）；全量 **103 项**。

## R. Round 45 实机记录（2026-12-28，D7 收尾推进）

- **清单**：D7 由 🧪 改为 **⚠️** 并明确“依赖本地客户端 story-1004 表补丁，不算最终完成”；D6 写明与 D7 关系（活动池完成、赛季卡包未完成，D6 不标全绿）；页眉/I1 统一 **103 项**；G8、J、I3 同步；§N 赛季卡包行更新。
- **修复 1（重复条目）**：1288 的 `field7 packageWaitSelect`/`field8 packageInfo` 与 `heroRecruit.recruitPackageInfo(42)` 属于「自选卡包」流程，默认不再下发（env `CFDG_SEASON_PACKAGE_SELECT=1` 才开启，测试用同一开关）。实机：新状态左侧赛季条目由 6 条降为 **3 条**：问鼎卡包/群雄卡包/割据卡包（活动标签，图 153 `153-season-pools-3-entries.png`）。
- **修复 2（计数字义）**：实机反推客户端公式：`剩余招募次数 a/b`：`b = recruitSeason.totalCount`，`a = b - recruitList.poolTotal[pool]`；`剩余免费普通招募次数 = recruitSeason.freeTimes`。此前把 `totalCount` 当“剩余次数”递减下发，导致 b 越来越小、a 出现 -1（-1/5）。已改为 `totalCount = 总次数上限常量`（问鼎/割据 20、群雄 10）、`freeTimes = freeTimes - usedFree`。实机复测：选中群雄池显示 **“剩余普通招募次数：4 次 / 剩余招募次数 4/10”**（cap 10 - poolTotal 6 = 4），不再出现负数（图 154 `154-season-counters-fixed.png`）。单测同步更新（抽后 totalCount 仍为 20 上限）。
- **仍存在/未闭环（如实）**：
  1. 选中态（recruitSeason.poolId=203 已选）时左侧仍出现 **4 条赛季条目**（群雄/问鼎/群雄/割据）——可能是选中池额外插入一条 + field5 仍含 203；下一轮改为选中后不再下发/对齐对应赛季条目。
  2. 点击“快速招募”（右下 diamond）无反应、无 C2S → **高级招募 2000/5 连与 10 连实机入口仍未通**；10 连 featured 仅协议/单测。
  3. 选池/复刻弹窗“确定”仍无 C2S → 2644/2645 实机未达。
  4. **客户端表补丁口径**：入口依赖本地 story-1004 `HeroRecruitGeneralPool_replace.pbin` 追加 201–203；尚未验证 CDN/hotfix replace 表或切官方 story 使未修改客户端显示入口（Round 42 试过 story 65535，客户端进修复弹窗已回滚）。因此 D7 保持 ⚠️，不作为纯服务端已解决。
- **测试**：`run-tests.cmd` → **103 项全绿**。

## S. Round 46 实机记录（2026-12-28，打野：截图纠偏 + 数据源排除 + 打野托管实证）

- **截图纠偏**：`147-world-map-monster-entities.png` → 改名 `147-world-map-resource-lands-no-monsters-yet.png`，并在正文注明该图是 Round 43 历史图（当时怪物未渲染）；真正含怪物的实机截图为 Round 44 的 150/151/152。
- **“当前最高可挑战:”数据源排查（实测排除，不再盲猜）**：
  - 候选 A `1043.monsterSearchRecommendInfo / reqLevel`：已发 reqLevel=30（610B 回包），面板仍空白 → 排除（至少非直接绑定）。
  - 候选 B `sceneUserAttr.monsterInfo(27 proto_PlayerMonsterInfo).commonMonster.curMaxLevel(2)`：已发送 30（单测断言），重开客户端后仍空白 → 排除。
  - 候选 C `userAttr.worldInfo(6 proto_UserWorldInfo).monsterLevel(2)`：官方 552_004 的 worldInfo 含 monsterLevel(=0) 字段；已发送 30，仍空白 → 排除。
  - 结论：真正绑定字段仍未找到；下一步需官方只读抓包 1043/552 或静态反查 PopupBox_Search 使用的字段/消息。
- **“打野托管”实测**：点“打野托管”（225,652）后打开 `Menu_MarchFloat`（与点怪→攻击同一出征面板），日志同样报 `ListItem_MarchFloatTeam.lua:74 nil cfg`、`Menu_MarchFloat.lua:604 nil cfg`、`:950 nil teamData`；**并未直接发送 2039 ForecastAutoFightMonster**。故 2039/2051 链路需先修队伍面板后才会触发。
- **PresetTeamUnit 编码实验（失败已回退）**：尝试按 proto registry 重排 `_preset_team`（name→field3、soldierId→field6、auto→field8/9/10、去掉 field13/加 field16）后，实机队伍栏从“1 孙武/曹操/腓力四世 + 1,749/24,000”变成“1 空闲编队/复活中/00:00”。已回退到 Round 44 可正常显示队伍的兼容编码（保留新 1423 解析与单测）；`Menu_MarchFloat` cfg/teamData nil 根因仍未定位（需对照官方 `sceneUserAttr.presetTeam` 原始字节/客户端实际字段）。
- **测试**：`run-tests.cmd` → **103 项全绿**（新增 worldInfo.monsterLevel 与 sceneUserAttr.monsterInfo 断言；PresetTeam 测试同步兼容编码）。

> 注：单测须在未设置 `CFDG_HUNT_NEAR_CITY` 的干净环境运行（该 env 仅用于实机近城刷怪场景）；`run-tests.cmd` 干净环境 **103 项全绿**。

## T. Round 47 实机记录（2026-12-28，官方 sceneUserAttr 对齐 + 挑战等级候选继续排除）

- **官方 552_003 对照**：`official_rootattr_big/552_003.json` 的 `rootAttr.sceneUserAttr`（官方登录后下发）含：
  - `monsterInfo(27 proto_PlayerMonsterInfo).commonMonster{ dailyLimit[{rarity:1,cnt:3,rewardCount:3}], curMaxLevel:3, ... }`
  - `userSearchMonsterInfo(37 repeated proto_SceneUserSearchMonsterInfo){ rarityWithType:10102, level:3, armyType:102, rarity:1 }`
  - `presetTeam{teamCnt:1, presetTeamData{id:1, hero:[108], soldierNum:4000, soldierId:101001001, autoUseHeroSkill:1, autoReturnHome:1, ...}}`
- **已对齐下发并实测**：`player_data.build_scene_user_attr` 新增 `monsterInfo(27)`（commonMonster.curMaxLevel=30）与 `userSearchMonsterInfo(37)`（rarityWithType=10102, level=30, armyType=102, rarity=1），并把 `monsterLevel=30` 写入 `userAttr.worldInfo(6)`。重启后打开打野面板、点搜索（1042→1043 775B）、重开面板：**“当前最高可挑战:”仍为空白**。
- **结论（可复现新事实）**：已实测排除 4 类候选：①`1043.reqLevel=30`；②`sceneUserAttr.monsterInfo(27).commonMonster.curMaxLevel=30`；③`userAttr.worldInfo(6).monsterLevel=30`；④`sceneUserAttr.userSearchMonsterInfo(37).level=30`。真正绑定字段仍未找到，下一步只能对照官方点搜索的完整 1043/552/994/1415 抓包逐字段 diff。
- **其它**：搜索后地图镜头移动到推荐怪附近，实机可见另一只普通蛮族+资源点（图 156 `156-hunt-search-result-monsters-visible.png`）。`Menu_MarchFloat` 队伍 cfg/teamData nil 仍未解（Round 46 试排 PresetTeamUnit 字段失败已回退）；出征无 C2S；G3/D14 保持 ⚠️。
- **测试**：103 项全绿（新增 sceneUserAttr.monsterInfo(27)/userSearchMonsterInfo(37)/worldInfo.monsterLevel 断言）。

## U. Round 48 实机记录（2026-12-28，D7 选中态重复条目排查——未修复）

- **目标**：选中任意赛季卡包后左侧只出现一次问鼎/割据/群雄（Round 45 图 154 中重复“群雄”共 4 条）。
- **实验**：改 `build_recruit_season` 使下发客户端的 `recruitSeason` 不再暴露选中态：
  - 变体 A（r310_a）：`poolId=0, packageId=10201, selectPools=[201,202,203], rewardLevel=10, freeTimes=0, totalCount=10` → 仍有 4 条（群雄/问鼎/群雄/割据）。
  - 变体 B（r311_a）：`poolId=0, packageId=10203, selectPools=[203], rewardLevel=10, freeTimes=0, totalCount=10` → 仍有 4 条。
  - 对照 Round 45 r270_a（3 条）：当时为 `poolId=203, packageId=10203, selectPools=[203], freeTimes=2, totalCount=5`。
- **结论（新事实）**：重复条目**不是**由 `recruitSeason.poolId/packageId/selectPools` 触发；与选中态的剩余差异是 `freeTimes=0`、`totalCount=10`、`recruitLimit.poolTotal[203]=6`、`extroInfo.poolId=203`。下一步需官方客户端“已抽过/选中池”状态只读抓包对照（或逐项改 freeTimes/totalCount/extro 排查）。
- **未完成（如实）**：选中态重复条目未修；官方高级招募(2000/5 连/10 连)能力未核对；选池弹窗 2644→2645 实机未通；CDN/hotfix 补丁方案未验证；D8 奖池预览本轮零进展。
- **测试**：`run-tests.cmd` → 103 项全绿（测试更新为：服务端 state 记录 poolId/usedTotal，下发 `recruitSeason.poolId` 恒 0；selected 时 packageId/selectPools 取所选池）。

## V. Round 49 实机记录（2026-12-28，presetTeam 对齐官方 552_003——teamCnt 生效但 cfg 仍未解）

- 官方 552_003 `sceneUserAttr.presetTeam`：`teamCnt=1`、单个 `PresetTeamUnit{id:1,name:"",hero:[108],soldierNum:4000,soldierId:101001001,autoUseHeroSkill:1,autoAddSoldierWhenReturn:0,autoReturnHome:1,unAssemble:0,armyId:0,svrArmyId:0,autoGather:0,teamType:0}`；无 heroOwnerUids/maxSoliderNum。
- 按此最小变更：`_preset_team` 只下发 heroes 非空的队伍（过滤空队），`teamCnt=len(active)=1`，字段号改为 1/3/5/6/7/8/9/10/11/12/15/16/17（含 autoReturnHome=1、armyId/svrArmyId/autoGather=0）。单测同步（`test_hero_info_and_preset_team`/`test_batch_set_preset_team` 期望 teamCnt=1、字段 3/6/7/8/9/10/12）。
- 实机（图 158 `158-march-panel-teamcnt1-still-reviving.png`）：`Menu_MarchFloat` 队伍槽从 4 格变为 **2 格**（1 空闲编队 + 空闲编队/校场升级至 Lv.4）→ 说明 teamCnt=1 已生效；但第 1 队仍显示“**1 空闲编队 / 复活中 / 00:00**”，日志仍 `ListItem_MarchFloatTeam.lua:74 nil cfg`、`Menu_MarchFloat.lua:604 nil cfg`、`:950 nil teamData`；“攻击/打野托管”仍无法出征、无 990/1326/982。
- 结论/下一步：teamCnt 不一致不是唯一根因（已排除）；`cfg` 仍 nil 说明队伍数据/配置仍缺关键字段或客户端实际 schema 与 registry 不一致（官方 hero 无 status 字段，故“复活中”非 hero.status 直接导致）。需官方客户端点怪→攻击时下发/变更的 `sceneUserAttr` 原始字节（含 presetTeam 与队伍状态字段）做逐字节 diff；或反查 `ListItem_MarchFloatTeam.lua:74` 的 cfg 来源。
- 未推进（如实）：高级招募官方能力、选池 2644 实机、CDN/hotfix 补丁、D7 选中态重复、D8 奖池预览；G3/D14 保持 ⚠️。
- 测试：`run-tests.cmd` → 103 项全绿。

## W. Round 50 实机记录（2026-12-28，D7 选中态重复：两个单变量实验均回退）

- **实验 A（隐藏 field5 中当前选中池）**：state 选中 poolId=203 时，1288 field5 只发 201/202（问鼎/割据），其它字段不变。实机（图 159）左侧赛季条目：**群雄/问鼎/割据/割据**（仍 4 条，重复从“群雄”变成“割据”）。→ 隐藏 field5 当前池不能去重；多出的条目并非来自“当前池在 field5 中渲染一次”。
- **实验 B（field1 移除 201-203，仅保留 field5）**：1288 field1 只发 17 活动池，field5 发 2 条（A 的 skip 仍开）。实机（图 160）左侧仅出现 **1 条“割据卡包”**（且无“活动”标签、显示“29天23小时 后结束”），活动池正常；提示赛季条目的正常渲染需要 field1 含 201-203 + field5 共同参与。
- **结论**：未选中 3 条 = field1(201-203)+field5(3) 经客户端去重后的结果；选中后多出 1 条（白边选中项）来源仍未知，已排除“field5 里当前池重复渲染”的假设。下一步候选：`recruitLimit` 中 poolTotal>0 的池、`extroInfo.poolId`、`recruitSeason.packageId/selectPools`（选中态与未选中态的剩余差异），或官方选中态抓包对照。
- 两实验均已回退（代码恢复 Round 49 下发：field1 含 201-203、field5 3 条）；未改变未选中态 3 条/选中态 4 条的现状。
- **未完成（如实）**：选中态重复未修；官方高级招募(5 连/10 连)能力未核对；选池 2644 实机未通；CDN/hotfix 补丁未验；官方同值（level=3）复测“当前最高可挑战”未做；D8 奖池预览连续零进展。
- **附带真实修复（10 连 featured 保底）**：写测试时暴露 `_ensure_card(p, featured)` 在 featured 已拥有时会改送“其它未拥有英雄” → 10 连 featured 保底失效。已改为 `pulls[0]=[_apply_hero_card(p, featured)]`（未拥有→英雄卡 1000+id；已拥有→信物 19000+id）；测试改从 493 回包 pulls 判断 featured（1000+id 或 19000+id），连续 8 次全量运行 103 项稳定通过（此前偶发失败已修）。
- 测试：103 项全绿（连续 8 次稳定）。

## X. Round 51 实机记录（2026-12-28，presetTeam S2C schema 修复成功 + 1182 真实出征 C2S 捕获）

- **根因/纠错（监督指出）**：`sceneUserAttr.presetTeam` 的单元是 **S2C `proto_PresetTeamUnit`**（attr_combine.pb），字段 1 id、**2 name**、5 hero、6 heroOwnerUid(repeated)、7 soldierNum、**8 soldierId**、9 autoUseHeroSkill、10 autoAddSoldierWhenReturn、11 armyId、12 autoReturnHome、13 maxSoliderNum、14 unAssemble、15 svrArmyId、16 lastMoveFollowLeaderId、17 autoGather、22 teamType。此前把 C2S `PresetTeamUnit` 字段号（3 name/6 soldierId/8 auto…）套上去，导致队伍一直解析失败。
- **修复**：`_preset_team` 按 S2C 字段重写（teamCnt=非空队伍数=1）；旧档 team1 `soldier_id:0, hero_owner_uids:[101001003]` 迁移→`soldierId=101001003`、清空 heroOwnerUid；保留 C2S 1423 解析按 C2S 字段（1/3/5/6/7/8/9/10）。
- **实机（图 161 `161-march-panel-fixed.png`）**：出征面板完全正常——`1 孙武`（孙武/曹操/腓力四世）、枪兵图标、1,749/24,000、克制（绿色）、战斗后自动回城✓、行军时间 00:00:05、消耗体力 8、优势明显稳操胜券、出征按钮；**无 cfg/teamData nil 报错、无“复活中/00:00”、无 `_t` 错位占位**。
- **真实 C2S 顺序（实机日志 09:20/09:24）**：
  1. 点攻击打开面板：`CSHeader type=1326`（body `3a01000a010110041a0a12060880f69bf3210802`）→ 服务端 `1327 forecast-monster` 80B；
  2. 点“出征”→ `PopupBox_MarchConfirm`（风险提示：我军 1,749 vs 敌军 1,500，确定出征/再考虑下，图 162）；
  3. 确定出征 → `PopupBox_Common2_h`（“士兵数量差距悬殊…确定强行出征吗？”强行出征/返回）；
  4. 强行出征 → `PopupBox_Common2_h`（“舰船装配提醒…是否前往装配舰船？”坚持出征/装配舰船）；
  5. 坚持出征 → **`CSHeader type=1182 ChangeEntityAction_C2S`**（body `32021001420c76313a303b303b303b303b301a0a080212060880f69bf3213800` → `{6:[{2:presetTeamId=1}], 3:{1:actionType=2 EA_FightEntity, 2:{1:targetEntityId=9100000000}}, 8:"v1:0;0;0;0;0;0"}`）。**客户端实际发的不是 159/982，而是 1182**；此前无 1182 处理只回空 1183。
- **本轮已实现 1182→1183**（`game_logic.py`）：解析 entityAction/target entityId/presetTeamId，回 `ChangeEntityAction_S2C.resultList[{1:entityId=9100000000, 2:presetTeamId=1, 3:ret=0}]`。实机：客户端关闭所有弹窗并回到世界地图（图 163），但**未再发送 982**，怪物仍在、无 994 删除/1028 奖励/英雄经验变化。
- **仍未闭环/下一步**：1183 回包后客户端不再发 982 → 1182 很可能就是本版本“出征/攻怪”的最终 C2S（应在 1182 上执行打野结算并推送 983/1028/994/1415/552），或 1183.resultList 需要其它字段（如玩家 army entityId）才触发 982。下一步按 1182 接 `hero_hunt.resolve_hunt` + 通知推送并实机验证奖励/经验/怪物消失；若仍缺触发再核对官方 1182/1183 语义。
- 未推进（如实）：D8 奖池预览、D7 选中态重复/选池/高级招募/CDN 补丁；官方同值 level=3 复测未做。103 项测试全绿（presetTeam S2C 断言、1182 handler）。

## Y. Round 52 D8 专项记录（2026-12-28）

- 本轮按监督指令只做 D8 奖池预览。证据清单见 `analysis/d8_evidence.md`（含命令、logcat、server.log 时间窗、proto 搜索、Frida 崩溃）。
- 已确认可复现事实：
  1. 本地客户端点“奖池预览”→ logcat `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn nil (field 'milestoneInfo')`；
  2. 点击前后 server.log 无任何新 C2S（开页 1287→1288 之后只有心跳/ClientPerformance）→ 非缺请求回包；
  3. 全部 8268 条 proto 中 `milestoneInfo` 只存在于 `proto_UserAttr` field62；服务端已下发 19 条 challengeInfo 且 552 正常解析；
  4. Frida attach 后数秒 SIGSEGV（fault addr `0xdead1007`，人为反调试哨兵），且 347 模块中无 lua/xlua 模块；
  5. 目标脚本所在 bundle chunk 名/字符串被混淆（12 字节重复块模式，非单字节 XOR/单表替换），`milestoneInfo` 明文不可 grep。
- **未达 A/B**：尚未拿到 OnClickRewardBtn 中 `milestoneInfo` 的真实对象/字段与 nil 原因（需绕过反调试或解混淆 tba，或官方只读对照）。
- D7/G3/D8 其余项本轮未动；103 项测试全绿。

## Z. Round 53 实机记录（2026-12-28，打野全链路闭环）

- **1182 是真实最终攻击提交**：实机日志 09:32:40 `CSHeader type=1182 body=32 1a0a080212060880f69bf32132021001420c76313a303b3b3b3b303800`（actionType=2 target=9100000000 presetTeam=1）。1183.resultList.entityId 已改为 **march id 9700773874931**（hero_hunt 生成的真实部队/行军 id，不是怪物 id），presetTeamId=1、ret=0。
- **1182 复用打野结算**：`game_logic` 1182 handler 将 target/presetTeam 转为等价 CreateMarch2 请求调用 `hero_hunt.handle_create_march2`（resolve_hunt，不重复发奖）；实机服务端日志：
  `HeroHunt WIN(1182) entity=9100000000 conf=12 Lv15 teamPower=17394/6000 heroes=[14,18,16] exp=300 heroResults=[{'heroId':14,'levelFrom':20,'levelTo':21,'exp':0,'gainedExp':300},{'heroId':18,'levelFrom':20,'levelTo':21,'exp':0,'gainedExp':300},{'heroId':16,'levelFrom':15,'levelTo':16,'exp':0,'gainedExp':300}] items={2020:500,2021:500,7003:10} firstKill=True copper=1500 march=9700773874931`。
- **推送顺序（实机 server.log 09:32:40）**：`1183(35B) → 1028 MonsterRewardNtf(80B, conf12 items 2020×500/2021×500/7003×10 first 100/100/5) → 994 WorldEntityNtf(delete=[9100000000] reason=MOCR_MonsterKilled) → 1415 InViewEntityListNtf(52, killed=[9100000000]) → 552 RootAttrNtf(6281B, hero exp/level/items/copper)`。
- **客户端表现（实机）**：弹窗链自动关闭 → `PopupBox_GetItem2` 奖励弹窗“恭喜获得”（首胜 5/10/100/100/500/500，图 165 `165-hunt-reward-popup.png`）→ 点确认后回到世界地图：**主城旁怪物消失**、铜币 21.5万→21.6万（+1500，图 166 `166-monster-gone-after-hunt.png`）、领地资源上涨；logcat 无 Lua 报错。
- **英雄等级/经验**：孙武 20→21、曹操 20→21、腓力四世 15→16（各 +300 exp），由 552 下发；待下轮可截英雄面板等级条（已有日志/552 证据）。
- **验收口径**：G3/D14 标记 ✅（实机点怪→详情面板→出征预览 1326→出征确认→1182→奖励/经验/等级/怪物消失，截图+日志+包齐全）。`CFDG_HUNT_NEAR_CITY=1` 仅测试场景（默认世界怪物在 263300 等原位，最终需默认世界也能搜索/找到，待办）；战斗即时结算，无真实行军动画/战报（G4/G5 仍未做）。
- **测试**：新增 `test_change_entity_action_1182_hunt_settlement`（1183/1028/994/1415/552、march id≠怪物 id、怪物 dead、英雄等级/经验变化、奖励）；全量 **104 项**全绿。

## AA. Round 54 D8 专项记录（2026-12-28，官方 milestoneInfo 形状逐字段对齐后仍 nil）

- **官方 552_004 milestoneInfo 精确复刻**：
  - challengeInfo 18 条：IDs [1..14,40,41,50,51]（无 15）；milestoneId [1..14,7,7,13,13]；conditionType per official（1:185,2:187,3:185,4:185,5:191,6:185,7:191,8:187,9:191,10:191,11:185,12:185,13:185,14:187(confValue=3),40:185,41:187,50:185,51:187）；nested ConditionGroup{1 relation,2 conditions,5 status,6 completeNum=0,7 confNum=1}，Condition{1 id=0,2 conditionType,4 status=0,5 finish=0,6 canFinish=0,10 value=0,11 preFinish=0,12 confValue}，rewardStatus=0。
  - allianceChallengeInfo 16 条：[101..113,129,135,139] → milestone [1..13,13,7,13]，仅 {1,2,4:0}。
  - readMilestoneId=0、zoneChallengeCanClaimRewardCount=14。
  - 用 `proto_decode.Registry.decode('proto_MilestoneInfo', raw)` 与官方 JSON 对比：keys、challengeInfo[0]、allianceChallengeInfo[0]、计数/常量**完全一致**。
- **实机复测**：重启 server/client，09:36:16 打开招募页 → 09:36:24 点“奖池预览”→ 仍 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn: attempt to index a nil value (field 'milestoneInfo')`；server.log 点击前后仍无新 C2S。
  → **已排除“milestoneInfo 数据形状/条数不一致”**；该 UI 读取的 milestoneInfo 很可能不是 userAttr.milestoneInfo（或该字段在客户端某层被丢弃/来自另一数据源）。
- **官方登录 S2C 差集（启动）**：`official_capture_big/summary.json` 官方登录 S2C 含 552、2594、1890、634、182、1535、770、682、1336、1914、432、2893、1446、1325、1379、1691、328、292、304、1898、507、1732、560、937、184、1417。本地未实现/未下发：2594(8B gbody)、1890(2B)、634(27B)、1535(79B, strings quitAllianceCount/specialJoinAllianceStartMs)、770(288B)、682(629B)、1379(56KB, 活动配置清单 data_story_65535/CommonMall...)、1336/1914/2893/1446/1325/1691/328/1898/507/1732/560/937 中部分仅 generic-empty。下一步逐条解码 682/770/634/2594/1890（最可能为英雄/招募/UI 初始化数据）并补齐实机验证。
- 测试：104 项全绿（新增 milestoneInfo 18+16 条断言）。


## AB. Round 57（2026-12-28）D8 根因修复 + D14 英雄面板证据 + G3 拆分

- **D8 根因（A 已达成）**：客户端内存 dump + Lua 5.4 Proto 反汇编证明 `Menu_HeroLotteryMain_UGUI.lua:2679 OnClickRewardBtn` 实为 `mgr.milestone:GetMilestoneHeroLevel(mgr.playerBaseInfo.milestoneInfo.milestoneId)`；`mgr.playerBaseInfo.milestoneInfo` 是 `PlayerBaseInfoMgr.OnMilestoneNtf` 收到 **MilestoneNtf(682)** 后建立的客户端表（milestoneId=14 + 16 条 timeLine + milestoneState=1 + 44 条 heroInitLevel），与 `userAttr.milestoneInfo`(552) 无关。本地从未下发 682 → 该字段 nil。
- **修复**：`server/player_data.py::build_milestone_ntf()` 复刻官方抓包 682 gbody 首条 556 字节（sha256 `3971ac8c0283af0bf27355d2f1449b45b133b5d2f31024d82251bc2c91d826d6`，与官方字节完全一致）；`game_logic` 在登录 552 后下发 682，并在 1287（开招募页）先补发 682 再回 1288（实测仅登录下发会被清掉/丢失：10:04:50 登录有 682 → 10:05:57 点预览仍 nil；10:07:31 开页补发 682 → 10:07:41 正常打开）。
- **实机证据**：10:07:32 `Open stack UI, UIName: Menu_HeroLotteryMain_UGUI` → 点“奖池预览” → 10:07:41 `Open stack UI, UIName: Menu_HeroLotteryReward`，logcat 无 `milestoneInfo`/`OnClickRewardBtn` 报错；截图 `168-d8-preview-opened-fixed.png`（全黑标题/概率详情/显示已有数量/筛选）、`169-d8-preview-pool2-fixed.png`（切群雄池后含“赛季标识”）。**如实说明**：预览列表条目在截图中为空，作为后续外观/数据项，不影响本次“弹窗可正常打开且无 milestoneInfo 报错”的 A 验收。
- **D14 证据补齐**：英雄面板实机截图 `170-hero-cao-cao-21.png`（曹操 21 级 0/300）、`171-hero-sun-wu-21.png`（孙武 21 级 0/300）、`172-hero-philip-16.png`（腓力四世 16 级 0/300），与 Round 53 heroResults 一致；背包存档 `player-7116277387.json` 2020=600、2021=600、7003=15（默认无，首胜+普通=600/600/15）。因尚未截客户端背包 UI，D14 保持 ⚠️ 不标 ✅。
- **G3 拆分**：G3a（近城场景整链）✅；G3b（默认世界搜索/定位/“当前最高可挑战”/重复测试清理）⚠️。D7 保持 ⚠️。
- **测试**：`run-tests.cmd` 干净环境 **105 项全绿**（新增 `MilestoneNtfTests.test_milestone_ntf_official_bytes_and_login_push`；更新登录/1287 顺序断言与 e2e）。

## AC. Round 59（2026-12-28）D8b：奖池预览列表真实渲染（D8a+D8b 合并为 D8 ✅）

- **根因（D8b）**：`OnClickRewardBtn` → `HeroLotteryUtil.ShowLotterRewardView(showCfg.id, nil, nil, lv)` → `HeroLotteryMgr:GetAllRewardIdByType(poolId)` → `RequestGetHeroRecruitPoolPreview(poolId)`（发 1338 收 1337）。`allRewardId` 来自 **1337 `package` 列表的 packageId**；客户端 `Menu_HeroLotteryReward` 默认视图用 `GetRewardConfigByID(packageId)` 取奖励包 items，再按 `IT_Hero/IT_HeroSkillItem/IT_Common` 分到英雄/技能并 `Pan_HeroLotteryRewardCell:InitData`。旧服务端 1337 只回 packageId/sequence 存根（21B/28B；600 甚至为空）→ `allRewardId` 空 → 空列表。
- **数据映射**：`HeroRecruitGeneralPool.f50` = 总池 id（pool1→1001、2→1002、3→1003、5→1005、6/18→1006、7/17→1007…）；`HeroRecruitTotalPool_1_replace.pbin` 按 f2 分组、f3.field1 即奖励 ID（如 2000003=凯撒）。story-1004 配置分组 1001:55、1002:2、1003:6、1004:42、1005:4、1006:48、1007:8；600/201/202/203 的 f50(1052/1019/1020/1021) 无对应分组 → 回退 group 1001（55 个）。
- **改动**：`server/hero_recruit.py` 新增 `RECRUIT_TOTAL_POOL_REWARD_IDS`（内嵌 story-1004 TotalPool_1 的 7 组奖励 ID）、`POOL_TOTAL_POOL_ID`、`pool_preview_reward_ids()`；`build_pool_preview_s2c()` 返回 `repeated PackageInfo{1:rewardId,2:sequence}`（字段 2=`package`）。
- **实机**：10:28:46 1338(pool 600)→1337(461B) → 10:28:47 `Menu_HeroLotteryReward`；英雄 tab 凯撒/项楚/贞德/花木兰/康斯坦丁/弗德里希…20 级（图 173），技能 tab 泰山压顶/燎天之火/以战养战/百战之体/饥渴之刃/正义裁决…（图 174）；10:29:27 1338(203)→1337(461B) → 群雄卡包列表+赛季标识（图 175）；10:29:47 1338(201)→1337(461B) → 问鼎卡包列表（图 176）；全程无 milestoneInfo/OnClickRewardBtn 报错。
- **已知近似（如实）**：没有官方 1337 抓包，无法做同池逐项对照；600/201/202/203 当前显示 group 1001 的 55 个奖励包（真实英雄/技能内容但非各池专属），有 TotalPool 配置的奖池（1/2/3/5/6/7/17/18）为配置精确。后续若取得官方 1337 或补到 1052/1019-1021 分组配置，只需替换常量映射。
- **测试**：`RecruitPreviewTests.test_pool_preview_1337_returns_reward_packages`（600→55 个且首个 2000003；2→[2000006,2000002]；201/202/203→55 个）；`run-tests.cmd` 干净环境 **106 项全绿**。
- **D14/G3b**：D14 仍 ⚠️（英雄面板图 170–172、存档道具 600/600/15，缺背包 UI 截图）；G3a ✅ / G3b ⚠️；D7 ⚠️。

## AD. Round 60（2026-12-28）D14 收口：背包 UI 实机确认 2020/2021/7003

- **入口定位**：反汇编 `Hud_Common_Bottom.lua`（内存）确认 `OnClickPackage` → `mgr.ui:ShowStackUI(UIName.Menu_Package)`；主城界面右下展开箭头（`m_TogArrow`）→ 下拉菜单出现「背包」按钮（r446 截图）→ 点开 `Menu_Package`。
- **实机**：10:31:40 logcat `Open stack UI, UIName: Menu_Package`；背包总览（图 177）可见 技术点数/文化点数 各 600、1帝国币 15；点选详情：2020 技术点数 使用数量 **600/600**（图 178）、2021 文化点数 **600/600**（图 179）、7003 1帝国币 **15/15**（图 180）；与 `player-7116277387.json` 道具 600/600/15、Round 53 奖励（500+100/500+100/10+5）完全一致。
- **D14 标 ✅**；英雄面板 170–172、奖励弹窗 165、怪消失/铜币图 166 一并作为链路证据。G3b 仍 ⚠️（默认世界/“当前最高可挑战”）；D7 ⚠️。测试 106 项全绿。

## AE. Round 61（2026-12-28）G3b：1056→1057 网格信息修复「当前最高可挑战」+ 默认世界搜索定位

- **根因（客户端数据流）**：搜索面板「当前最高可挑战：」的数值标签 `m_PanNormalLabHint` 只在 `PopupBox_Search:RefreshSlider`（mem6 反汇编 0x4c9e72aa900）里写入，格式 `Text_Monster_Atk_Level_Max`="{0}级"；`RefreshMaxSearchLevel`（0x4c9e72ab480）先 `curMax=self:GetCurMaxMonsterLevel()`，为 0 时直接清空标签/滑条并 return。`GetCurMaxMonsterLevel` 依赖 `mgr.outsideMap.maxMonsterLevelInMap`，`RefreshMaxSearchLevel` 还读取 `gridInfoArray`/`cityInfo.belongProvinceConfId` 与 `sceneUserAttr.userSearchMonsterInfo`。客户端打开世界与搜索面板前发 **1056 `BatchGetGridPointInfo_C2S_Msg`**（实测 body `0a0b 189e0a 20b40a 08f508 1001`：gridArray[{zoneId:1141, sceneId:1, gridx:1310, gridy:1332}]）；旧服务端落入通用空回包 `1057`（21B），outsideMap 无网格/等级数据 → 标签空白且等级滑条锁死。
- **修复**：`server/world.py` 新增 `build_grid_point_info_response(body, max_monster_level, max_resource_level=15)`：按请求逐格回 `CSWorldGridInfo{1:proto_WorldGrid(zoneId,sceneId,gridx,gridy), 2:belongCityId=200380, 3:belongProvinceConfId=10}`；省归属用 `BigWorldProvinceConfData` 10 省中心（f10/f11）最近匹配（s1004 `MapGridInformation.bin`(1310,1332)=10 与实测一致）；下发 `2:maxMonsterLevel=player_data._monster_max_level(p)`、`3:maxResourceLevel=15`（BigWorldProvinceConfData f4..f8 均为 15）。`server/game_logic.py` 在通用回包前新增 `t==1056` 分支回 `1057 note=batch-get-grid-point-info`；`player_data._monster_max_level` 与 `hero_hunt.build_search_response` 支持 `CFDG_MONSTER_MAX_LEVEL` 覆盖（官方同值复测用）。
- **实机 A（官方同值 3）**：`hunt_state.json` 置 `{}`；服务端以 `CFDG_MONSTER_MAX_LEVEL=3` 启动；客户端重启后默认世界（未设 `CFDG_HUNT_NEAR_CITY`）→ 世界地图 → 放大镜。10:54:00.009 `1056 → 1057 (25B body / 46B frame): maxMonsterLevel=3, maxResourceLevel=15`；10:54:01 logcat `PopupBox_Search`；图 181 显示 **「当前最高可挑战：3级」「搜索等级 3/3级」**（滑条满格）。10:54:16.069 点「搜索」`1042 body=18B` → `1043(775B)`；10:54:17 面板关闭，镜头定位 **(1304,1337)**，弹出「稀有蛮族 0/5」+「攻击 15」+首胜奖励（图 182）。
- **实机 B（默认值）**：不设环境变量重启服务端（默认 `_monster_max_level` 按最强队伍战力 17919 vs 怪物战力算出 30）→ 10:56:13 `1056 → 1057: maxMonsterLevel=30`；图 183「当前最高可挑战：**30级**」「搜索等级 **30/30级**」；10:56:30 `1042→1043(775B)` 后定位 (1304,1337) 弹怪详情（图 184）。
- **可复现**：先 `Set-Content server/data/hunt_state.json '{}'`（或删除后让服务端重建），默认世界直接走 主城→世界→放大镜→搜索；`1056` 不再回空包。
- **测试**：`test_batch_get_grid_point_info_1056_returns_1057`（回显 4 字段、belongCityId=200380、province 10/7、maxMonster 3/30、maxResource 15）、`test_monster_max_level_env_override_official_value`（curMaxLevel=3 且 1043.reqLevel=3）；干净环境 `run-tests.cmd` **108 项全绿**。
- **残留/如实**：①默认世界「点攻击→出征确认→1182→结算/奖励/怪消失」整链本轮未复跑（两次点「攻击」仅关闭面板，未进入 1326/1182；记入 G3b-kill，下一轮随 G4/G5 做）；②`PlayerAndAllianceShortInfoMgr.lua.bytes:126 requestNetCallback` 在进世界时仍报一条 `data nil` Lua 异常（ShortInfo 响应字段待补，非“当前最高可挑战”根因）；③D8c ⚠️（600/201/202/203 仍回退 group 1001，各池专属/概率详情/已有数量未做）；④D7 ⚠️。证据截图 181–184。


## AF. Round 62（2026-12-28）D8c：缺组奖池专属预览 + 抽取一致（自建映射；官方对照仍 ⚠️）

- **背景/监督要求**：D8 拆 D8a ✅ / D8b ✅ / D8c ⚠️；D8c 需使 600/201/202/203 等缺组池预览内容不同且与该池抽取一致，并验证「概率详情」「显示已有数量」。
- **配置事实**：`HeroRecruitTotalPool_1_replace`（story-1004/65535）仅有 group 1001..1007；600(f50=1052)/201(1019)/202(1020)/203(1021) 无分组；`HeroRecruitPosterData`/`HeroRecruitGeneralConfig`/`GameSeasonRewardConfData` 无对应奖励包列表。真实存在 `AdvancedHeroRecruitPool.pbin`（67 个奖励包 = 10 英雄 + 57 技能，f2 权重：英雄 30/37/12/7、技能 5/75/333/467；技能 f7 档位 5/4/3/2）。featured 英雄取 `HeroRecruitGeneralPool.f16`（600=52 芈月、201=19 大流士一世、202=20 李舜臣、203=21 亚瑟王）。
- **实现（`server/hero_recruit.py`）**：
  - `MISSING_GROUP_POOL_IDS=(4,8,9,10,11,12,13,15,16,19,414,512,600,201,202,203)`；`_missing_group_reward_ids(pool)` = `[2000000+featured]` + `ADVANCED_HERO_REWARD_IDS`(10) + 技能按 `SEASON_SKILL_TIERS`（201 全档 57 / 202 五·四·三 51 / 203 五·四 45；600 及其它缺组池全档 57）。600=68、201=68、202=62、203=56 个奖励包；有分组池（1/2/3/5/6/7/17/18）仍用配置分组精确映射。
  - `_draw_pool_specific(p,pool,rng)`：10% featured 卡；其余从同一预览列表按 Advanced 权重抽取——英雄包 → `_apply_hero_card`（已拥有转 19000+heroId 信物）；技能包 2020nnn → 道具 2000n（即奖励包本身发放的道具）。`_ensure_card(..., allowed=_pool_hero_ids(pool))` 使 5 连保底优先给池内未拥有英雄；10 连保底仍必得 featured。
- **单测（110 项全绿）**：`RecruitPreviewTests.test_pool_preview_1337_returns_reward_packages`（600=68 首位 2000052、2→[2000006,2000002]、201/202/203→68/62/56 首位 2000019/2000020/2000021、600≠203、202≠203）；`RecruitPoolPreviewContentTests`：①预览首项/英雄集合含各池 featured，技能数 57/57/51/45 且 202≠203；②每池 300 次 `_draw_one` + 5 连/10 连整包结果全部可映射回预览奖励包（英雄卡 1000+id / 信物 19000+id / 技能道具 20000+n）。
- **实机（默认世界，客户端重启后）**：
  - 600 万里江山：11:09:10 `1338 body=08d804 → 1337(565B)`；图 185 英雄列表首位 **芈月** + 贞德/影武者/凯撒/关羽/亨利/项楚/康斯坦丁/花木兰/女帝/弗德里希；打开「显示已有数量」→ 图 186（贞德/影武者/凯撒/亨利 拥有1，芈月等未拥有）；技能 tab 图 187（怒火猛攻/风卷残云/天地无双斩/毁灭的预示/正义裁决/光明护佑…，部分带拥有数）。
  - 203 群雄卡包：11:09:41 `1338 08cb01 → 1337(469B)`；图 188 首位 **亚瑟王** + 赛季标识；技能 tab 图 192。
  - 201 问鼎卡包：11:10:22 `1338 08c901 → 1337(565B)`；图 189 首位 **大流士一世** + 赛季标识。
  - 202 割据卡包：11:10:54 `1338 08ca01 → 1337(517B)`；图 190 首位 **李舜臣** + 赛季标识；技能 tab 图 191（首屏与 203 相同，尾部少 6 个三档技能，总数 51 vs 45 由 1337 长度与单测验证）。
  - 全过程无 Lua 报错；四池 1337 长度 565/565/517/469B，不再相同。
- **未达/如实**：①官方 1337 抓包与 1019-1021/1052 分组不可得，以上为**自建映射**（配置真实存在的高级池奖励包+权重），不能宣称与官方同池逐项一致；②「概率详情」：客户端 `Menu_HeroLotteryReward` 脚本 handler（0x4c9ec231080/0x4c9ec231100）为 `UIUtil.ShowYes(cfg.probabilityDesc, true)`；本地 story-1004/65535 池行只有 600 f39 有规则文本（“1. 每5次招募必得传奇英雄。”），201-203 无规则/概率文本；实机点击 600 的「概率详情」无弹窗、无 C2S、无 Lua 报错 → `probabilityDesc` 字段映射/数据源待确认。③「显示已有数量」已实机生效（图 186/r515）。④D8 仍不得写“完整闭环”；D7 ⚠️；G3b-kill ⚠️。


## AG. Round 63（2026-12-28）G3b-kill：默认世界完整击杀实机闭环

- **前置**：Round 61 已修 `1056→1057` 网格信息（“当前最高可挑战”3级/30级、滑条）+ 默认世界 `1042→1043` 搜索镜头定位；Round 62 客户端重启后返回主城 → 世界地图 → 放大镜 → 搜索。
- **实机时间线（默认配置，未设 `CFDG_HUNT_NEAR_CITY`/`CFDG_MONSTER_MAX_LEVEL`；hunt_state 在 Round 61 已清空 `{}`）**：
  - 11:18:27 `1042→1043(775B)` 定位到 `(1304,1337)`；`PopupBox_Search` 关闭；镜头聚焦怪并弹出「稀有蛮族 0/5」详情与「攻击 15」按钮（图 193）。
  - 点击「攻击」→ `11:18:45.055 CSHeader type=1326 body=20` → `11:18:45.056 S2C 1327 (81B) forecast-monster` → `11:18:46.113 Open stack UI Menu_MarchFloat`（图 194：1 孙武队 3 英雄、克制、优势明显，行军时间 00:00:12、消耗体力 15、战斗后自动回城、出征按钮）。
  - 点击「出征」→ `11:19:01.897 PopupBox_MarchConfirm` 风险提示（图 195：我军总兵力 1,749 / 敌军总兵数 1,500，确定出征/再考虑下）。
  - 点击「确定出征」→ `11:19:12.879 Close PopupBox_MarchConfirm` → `11:19:12.894 PopupBox_Common2_h` 舰船装配提醒（图 196：孙武队伍未装配舰船…坚持出征/装配舰船）。
  - 点击「坚持出征」→ **`11:19:22.379 CSHeader type=1182`**（actionType=2, target=9100000001, presetTeam=1）→ `ChangeEntityAction actionType=2 target=9100000001 presetTeam=1` → **`HeroHunt WIN(1182) entity=9100000001 conf=211 Lv30 teamPower=17919/12000 heroes=[14,18,16] exp=600 heroResults=[14:21→23, 18:21→23, 16:16→18] items={2020:500,2021:500,7003:30} firstKill=True copper=3000 march=9700773893801`**。
  - 服务端推送：`1183 (36B) change-entity-action+resolved`、`1028 (82B) MonsterRewardNtf(conf=211 items={2020:500,2021:500,7003:30} first={2020:200,2021:200,7003:10})`、`994 (24B) delete=[9100000001] reason=MOCR_MonsterKilled`、`1415 (277B) InViewEntityListNtf(52, killed=[9100000001])`、`552 (6375B) RootAttrNtf(hero exp/level, items, copper)`。
  - 客户端 `11:19:23.577 Close Menu_MarchFloat`；`11:19:25.664 Open PopupBox_GetItem2` 奖励弹窗（图 197：首胜 1帝国币×10、帝国币×30、技术点数×200、文化点数×200、技术点数×500、文化点数×500）；确认后 `11:19:55.096 Close PopupBox_GetItem2`，镜头处怪物消失、铜币 21.6万→21.9万（+3000）（图 198）。
  - 存档核验：英雄 `(14,23),(18,23),(16,18)`；道具 `2020=1300, 2021=1300, 7003=55`；`server/data/hunt_state.json`：`kills {211:1}`、`dead 9100000001`。
- **结论**：G3b（默认世界搜索/定位/等级显示/完整击杀/可复现）与 G3b-kill 均 ✅；G4/G5（真实行军动画/路线/撤回、真实战斗回放/战报）仍未做，打野为服务端即时结算（与 Round 53 一致）。
- **复现**：`Set-Content server\data\hunt_state.json '{}'` → 默认启动服务端 → 重启客户端 → 主城→世界→放大镜→搜索→点「攻击」→出征→确定出征→坚持出征→1182→奖励弹窗→确认。注意「攻击」按钮的实际坐标约 `(1343,284)`（预览图 1708 宽 ×1.124）。


## AH. Round 64（2026-12-28）D7：1379 热更解除客户端表补丁依赖 + 选中态去重 + 赛季页 5/10 连确认

- **热更机制（真实客户端脚本 + 官方抓包）**：
  - `ActivityConfigureUpdateConfData.pbin`（227 行）列出可热更文件：`HeroRecruitGeneralPool.pbin → HeroRecruitGeneralPool_replace.pbin`、`HeroRecruitGeneralConfig.pbin → _replace` 等。
  - 官方 1379 抓包（official_capture_big）走 `notify`(field10) `SyncSessionNotify{channel, updates[{file, revision, url, sha1sum, compress:'lz4'}]}`（CDN 清单，421 项）；客户端 `UpdateConfigMgr._OnActivityConfigureUpdateNtfHandler` 同时支持**内联 `configures`(field1)** 路径：逐项 `FileUncompressAndSave(cfg.content, self:_GetFileFullPath(cfg.filename), cfg.checksum)`，成功写文件并 `NotifyCfgPbinUpdateEnd`。
  - 实测内联格式（多次试错）：filename 必须是**短名** `HeroRecruitGeneralPool_replace.pbin`（客户端自动拼 story overlay 路径）；content 必须为 **LZ4 block 无长度前缀**（`lz4.block.compress(raw, store_size=False)`）；checksum 为 **md5(raw) 小写 hex**。raw 必须是客户端磁盘格式（XOR "encrypt" pbin，即 `s1004_pool_plus3.pbin` 55546B / 118 行，md5 `a0c88bef59ed24bd4dd97c3f5f3c672`）。测试中 raw 与 lz4 block(store_size=True)/frame/big-endian len 均报 `fail_decompress`；`lz4ns` 成功：`update finish, file length>>>1`。
  - 落盘路径：`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`（overlay；启动日志 `cfg base path>>>.../res/cfg/protobuf/cfg/pbin/`、`cfg story path>>>.../res/cfg/protobuf/cfg/pbin_story/data_story_1004/`，`_CheckAllFilesMd5 length>>>1` 表示命中 1 个热更文件）。
  - 服务端实现：`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（跟踪入库）；`game_logic.build_recruit_hotfix_ntf()` 构造 1379 body（`ActivityConfigureUpdateNtf{1: ActivityConfigureUpdate{1:filename,2:checksum,3:lz4 content,4:false}}`）；`handle_message` 的 `108 Login` 回复末尾追加 `Reply(1379, ntf)`（在 552/682/109/182 之后）。`game.py` 保留 dev push（`data/push_hotfix.flag`，spec=`mode|checksum_kind|filename`）供调试。
- **纯服务端实机验证（无手工改设备表）**：
  - 主配置确认：`main/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin` = 55075B / 115 行 / md5 `a0971fababd3955ab2b8727e3aef0691`（原始 APK 版本）。
  - 清空 overlay（`rm -rf .../res/cfg/protobuf/cfg/pbin_story/data_story_1004`）→ 重启服务端/客户端；11:36:41 服务端 `S2C type=1379 (43272 bytes) note=ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)`；客户端写 overlay 55546B（11:36）；11:36:5x 打开招募页 → 图 205：左侧 **万里江山/问鼎卡包/群雄卡包/割据卡包/新人特选/潜龙出渊**，与正常热更前一致；点选问鼎/群雄/割据均显示 398 帝国币、20 技能点/抽、剩余次数与保底（图 200–202）。无热更时（原始 115 行 + 空 overlay）页面回落“周年限定·周瑜”心愿池（图 203），证明该热更确为必要且生效。
- **选中态去重（1288 field5 singular）**：`GetTimeLimitRecruitPool_S2C_Msg` 定义 field5=`SeasonCardInfo`（singular，`{id,type,endTime,packageId,poolIdList}`），旧实现循环发 3 次 → 客户端合并成 1 条（packageId=10203，poolIdList=[201,202,203]）再叠加 field1 的 201-203 → 4 条（群雄重复，r526）。修复：`_on_shelf_season_pool()`（已选池优先，否则问鼎 201）；`build_time_limit_pool_s2c` field1 排除 on_shelf 的 17+2 条，field5 只发 on_shelf 单条 → 实机恰好 3 条（图 199：群雄/问鼎/割据各 1）。单测更新 `test_hero_recruit_and_growth`、`test_all_recruit_pools_and_milestone`、`test_season_card_package_entry_and_selection`（含切 203 后 field5=203、field1 含 201/202）。
- **赛季页 5 连/10 连确认（反汇编 0x4c9e2eb0d80）**：`showCfg.poolType == HRPT_SeasonCardPackage` → `m_BtnLotteryRight:SetVisible(false)`（五连按钮隐藏）；`m_BtnLottery3`（十连）开头即隐藏 → 赛季卡包页只有单抽“普通招募 398”（图 200/201/206），保底文案“每 10 次普通招募必赠传奇”按累计单抽计数；`快速招募` 勾选项仅在活动池页出现（图 199/205）。服务端 492 对 season 池仍支持 5/10 连（4000 帝国币、200 技能点、featured 保底，单测通过）。
- **2644 选池实机（Round 64 旧状态；已由 Round 65 打开弹窗、Round 66 实机打通 2644→2645 取代，见 §AI/§AJ）**：`CFDG_SEASON_PACKAGE_SELECT=1` 重启后 1288 带 field7/8；打开招募页（图 206）→ 点群雄卡包仍直接进入 398 抽卡页，无选池弹窗、无 2644 C2S/2645；`2644→2645` 仅单测覆盖。
- **残留**：① 2644/2645 实机未通；② 官方高级招募（隐藏普通池）5/10 连按钮实机未核对；③ 热更仅在 overlay 生效（删除 overlay 回到原始 115 行）、需要客户端已加载 `UpdateConfigMgr` 且登录时接收 1379；客户端首次打开配置可能已缓存，实测登录流程中 ntf 先于招募页懒加载，自动生效成立；④ D8c ⚠️、D8a/D8b ✅、D14 ✅、G3b/G3b-kill ✅；**110 项测试全绿**。

## AI. Round 65（2026-12-28）D7：高级招募 5 连实机通过 + 2644 选池弹窗已能打开（确定灰显待解）

> 注：本节为 Round 65 时点记录；“确定灰显/2644 未通”已由 Round 66 解决（见 §AJ）；“默认关”自 Round 66 起改为默认开启；当前结论以 §AJ/§AK 为准。

- **高级招募 5 连（千机绝妙 pool 7）实机链路**：
  - 页面底部两个按钮：「普通招募 198」、**「高级招募 928」**（图 211）；顶部“2 次普通招募内必得传奇（仅限1次）”“今日招募次数上限 200”。
  - 点「高级招募 928」→ `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 928帝国币 开始招募？”（取消/确定，图 212）。
  - 点确定 → 客户端日志 `Close PopupBox_CommonDiamondConfirm_UGUI` → `Open PopupBox_NewHeroN` → `Open Menu_HeroLotteryVideo`；服务端：
    - `11:57:18.689 CSHeader type=492 body=28 200110021804500038000807400148002a04100208022a0410020803`（recruitType=5 等）；
    - `11:57:18.692 RecruitHero pool=7 x5 free=False spentSilver=928 spentGold=0 ... newHeroes=[7, 9]`；
    - `11:57:18.694 S2C 493 (108 bytes) note=recruit pool=7 x5`。
  - 视频演出（项楚/花木兰 等）→ 点「跳过全部」→ `PopupBox_HeroLotteryShowReward`「招募结果」（图 213）：新英雄 **项楚、花木兰**（均 5 星、带“新”角标）、**获得技能点 50**、顶栏资源 9999071（= 9999999 − 928）。
  - 存档核对：`coins['15']` 999999999→**999999071**（-928）、`hero_recruit.poolTotal['7']=5`、`poolDaily['7']=5`、`newHeroes=[7,9]`。
- **2644 选池弹窗（Menu_HeroesRallyRemake）实机打开**：
  - 根因：存档 `hero_recruit.season={selected:true,packageId:10203,poolId:203}`（Round 53 抽取遗留）→ `build_package_wait_select/info` 在已选池时返回空 → 1288 只有 301B、无 field7/8 → 列表无 SelectPackage 条目。此前的 env 开关其实一直生效，只是被存档状态遮蔽。
  - 重置存档 `season={selected:false,packageId:10201,poolId:0,selectPools:[201,202,203]}`（写 `server/data/push_root_attr.flag` 让服务端重载）→ `1288` **391B**（field1=19、field3、field5=1、field7=3、field8=3）→ 招募页左侧 6 条：3 条赛季卡包（有倒计时）+ 3 条 SelectPackage（无倒计时、带红点，图 207/208）。
  - 点「赛季问鼎」SelectPackage（actual≈(225,273)）→ logcat `11:56:01.262 Open stack UI, UIName: Menu_HeroesRallyRemake`（图 209）：标题“定策王姬”、必选标签、奖池预览/奖池推荐 tab、“卡池选择 1/3”、“剩余复刻时间 29天23:58:00”、确定按钮灰显。
  - 点确定 actual≈(955,910) 无反应、服务端无 2644 C2S/2645；back 键关闭（11:56:42 `Close stack UI, UIName: Menu_HeroesRallyRemake`，图 210）。
  - 待查：`Menu_HeroesRallyRemake` 脚本未在现有 mem6 dump 中（`find ... -iname '*rallyremake*'` 无结果），弹窗“卡池选择”无选项可能因缺少脚本/配置数据源或 `RecruitPoolPackageConfig` 行；需在弹窗打开时做新内存 dump 定位确定按钮启用条件与选项渲染来源。
- **开关实现**：`server/hero_recruit.py::_season_package_select_enabled()`——env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag` 存在则 1288 增发 field7/8；默认关（保持 3 条赛季卡包）；flag 每次 1287 实时读取、免重启。
- **测试与残留**：`run-tests.cmd` 110 项全绿（本轮无新增测试；`server/hotfix/` 已跟踪，`server/data/*.flag` 不入库）；证据图 207–213。
  - 残留：① 选池弹窗“卡池选择 1/3”空、确定灰显 → 2644/2645 仍未实机通；② 高级招募 10 连实机未核对（千机绝妙页仅 198/928 两按钮）；③ 官方高级招募是否仅部分池/活动期出现 10 连按钮待对照；④ D8c ⚠️；D14/G3b/G3b-kill ✅。

## AJ. Round 66（2026-12-28）D7：2644→2645 选池实机打通（定策王姬 1/1 确定可用 + 配置热更）

- **新内存 dump（弹窗打开时）**：PID 40251（后 41797），弹窗开着时从 `/proc/<pid>/mem` 抓 1GB 匿名区 `0x3836c000000-0x383ac000000`（page=943112192）→ `analysis/mem7/arena.bin`（1GB，不提交）；新基址 0x3836c000000 下找到 `@./Module/HeroLottery/UI/Menu_HeroesRallyRemake.lua.bytes`（mem6 未加载该脚本）。新增 `analysis/dump_proto7.py`（Lua 5.4 反汇编：修正 SETFIELD/SETTABUP 操作数 B=键常量/C=值、长字符串（>40 字符）解码、JMP 目标）。
- **`Menu_HeroesRallyRemake` 逻辑**（mem7 地址）：
  - `InitUIWithParam` 0x38372953e00 L144-159：`self.data=ctrlData.data`；`self.cfg=mgr.herolottery.cfg:GetRecruitPoolPackageConfigByPoolPackageId(self.data.data)`；`isNotShowRecom=cfg.isNotShowRecom`；`selectIndex={}`；`totalSelectCnt, defaultSelectPools = self:GetTableInfo()`；`for _,v in pairs(defaultSelectPools) do selectIndex[v]=true end`；`RefreshUI()`。
  - `GetTableInfo` 0x38372953d80 L119-142：先查 `mgr.userAttr.seasonData.playerHistoryStoryInfo.joinStorys` 与 `cfg.storyInfo` 匹配（storyId + intoCnt 的 beginZone/endZone 区间）→ 返回该条目的 totalSelectCnt/defaultSelectPools；无匹配则回退 `cfg.totalSelectCnt, cfg.defaultSelectPools`。
  - `RefreshUI` 0x38372953f80 L161-188：`cacheAllPool={}`；`for _,v in ipairs_safe(cfg.poolInfo) do if not TblUtil.Contains(data.netInfo.forbidPoolId, v.poolId) then table.insert(cacheAllPool,v) end end`；`m_ListBox:DelAllItems(); m_ListBox:AddItem(255, cacheAllPool)`；`a=GetTableLength(selectIndex)`；`m_LabNowNum:SetTextContent(tostring(a))`、颜色 `(total<=count)`；`m_LabNextNum:SetTextKey('Lottery_Wish_Num_Limit'); SetDataNumber(totalSelectCnt)`；`m_Btn:SetEnable(总选数 <= 已选数)`（L24 LE A=2 B=1 k=1）。
  - 列表项 show 0x38372954300 L252-311：`isDefault` = `defaultSelectPools` 里是否有 `v == item.poolId`；`m_PanBi:SetVisible(isDefault)`（“必选”标签）、`m_PanTogImg:SetVisible(not isDefault)`；`if isDefault then m_Tog.isOn = (selectIndex[item.poolId] == true)`；`cfg=GetHeroRecruitGeneralPoolById(item.poolId)`、`cfg.param`、`isNotShowRecom` 控制推荐按钮。
  - `OnClickSelect` 0x38372633e00 L36-58：`tips` 非空时弹 `PopupBox_Hero_Reset`（逐条消费）；为空直接 `ReqSelectPool()`（0x38372952780 L65-81）→ `mgr.herolottery.Net:SelectRecruitPackagePool(self.data.data, pools)`，pools 来自 `pairs(selectIndex)`。
  - `HeroLotteryMgr` 0x3836ededc00 L742-765：`data={data=v.packageId, netInfo=v, listItemType=SelectPackage, sort=cfg.sort}`。
- **配置根因与热更（自建规则）**：`RecruitPoolPackageConfig` story-1004（设备 `main/.../data_story_1004/RecruitPoolPackageConfig_replace.pbin` = `analysis/apk_story/s1004_...`，md5 `dcd027d6e21541a895657076311e097b`，14 行）——10201/10202/10203 行：`f1=id`、`f2 poolInfo=[{1:201,5:1,6:3998}]`、`f3 totalSelectCnt=3`、`f4 defaultSelectPools=[201]`（packed varint `c9 01`）、`f7=20`、`f8=2`、`f9..=名称/图标/场景`。单池却要求选 3 个 → 确定不可用。`analysis/build_rppc_hotfix.py` 解密后仅把三行 `18 03`→`18 01`（其余 11 行不变），重新加密为 `server/hotfix/RecruitPoolPackageConfig_replace.pbin`（10722B）。`game_logic.build_recruit_hotfix_ntf()` 同一 1379 内按 `HOTFIX_FILES` 发两条 configure；实测 1379 43272→49715B，客户端 overlay 两文件（`HeroRecruitGeneralPool_replace.pbin` 55546B + `RecruitPoolPackageConfig_replace.pbin` 10722B），logcat `update finish, file length>>>2`。
- **实机（默认配置、无 flag）**：12:12 重启 → 12:13:09 `1288 (390 bytes)`（field7=3/field8=3）→ 图 214 列表 6 条 → 点「赛季割据」→ `12:13:27 Open stack UI, UIName: Menu_HeroesRallyRemake` → 图 215 “卡池选择 1/1、确定高亮” → 点确定 → `12:13:31.005 CSHeader type=2644 body=7 08da4f1202ca01` → `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `S2C 2645 (25 bytes)` → `1288 (300 bytes)` → `12:13:32.382 Close stack UI` → 图 216 三张赛季卡（问鼎/割据/群雄卡包）+ 割据页“普通招募 1 / 每 5 次普通招募必赠传奇”；存档 `season={selected:true,packageId:10202,poolId:202,selectPools:[202],selectedAt:1798431211}`。上一次 flag 模式同流程（r604/r605，2644 `12:10:52 body=7 1202ca0108da4f`，字段顺序 field2 先/field1 后）也通过。
- **代码/测试**：`_season_package_select_enabled()` 默认 True（env `CFDG_SEASON_PACKAGE_SELECT=0` 关闭；flag 强制开）；`server/data/season_package_select.flag` 已删；`test_protocol.py` 登录 1379 断言增加第二条 configure（`RecruitPoolPackageConfig_replace.pbin`、md5 32 字符、lz4>1000B）；干净 `run-tests.cmd` **110 项全绿**。
- **残留**：① `totalSelectCnt=1` 为自建规则（本地 10201-10203 配置与单池矛盾），待官方对照；未选池时列表 6 条（3 赛季卡 + 3 SelectPackage）为自建规则（选中后 3 条）；② 高级招募 10 连实机未核对（千机绝妙页仅 198/928，无十连按钮）；③ D8c ⚠️；D14/G3b/G3b-kill ✅。

## AK. Round 67（2026-12-28）D7：监督纠正 + 重登保持 + 10 连按钮脚本级结论 + 选池可选项呈现说明

- **旧结论纠正（保留历史、标注取代）**：`analysis/d7_evidence.md` §5 标题/首行、§6 残留项改为“Round 64 旧状态，已被 Round 65/66 取代”；D7 行 Round 64 句改为“**2644 选池（Round 64 旧状态，已被 Round 65/66 取代）**”；§AI 顶部加注“确定灰显/2644 未通已由 Round 66 解决”；§AH 2644 条目标注 Round 64 时点。当前结论：2644→2645 实机通过（§AJ）。
- **重登保持实机**：`12:15:08.482 Login_C2S uid=7116277387` → `12:16:04.892 1287` → `12:16:04.894 S2C 1288 (300 bytes)`；`hero_recruit.season={selected:true,packageId:10202,poolId:202,selectPools:[202]}` 保持；图 218/r609 仍为 `万里江山/问鼎卡包/割据卡包/群雄卡包/新人特选/潜龙出渊`，割据页“普通招募 1 / 每 5 次普通招募必赠传奇”（与选池后图 216 一致）。
- **高级招募 10 连脚本级结论（无 10 连入口）**：`Menu_HeroLotteryMain_UGUI`（mem7 0x3836eeb0d80 `InitBtnUI` L2369-2561）instr 12-15 无条件 `m_BtnLottery3:SetVisible(false)`（同时隐藏 m_LabDiscount_Lottery3/m_PicDiscount_Lottery3/m_LabLevelup3）；instr 62-65 仅设 GID；全脚本 `m_BtnLottery3` 仅 3 处引用（初始字段配置 0x3836ee6cf80、OnCreate 监听 0x3836ee6d000 instr 302、InitBtnUI 隐藏/GID），**无任何 `SetVisible(true)`**。可见按钮：instr 67-75 `m_BtnLotteryLeft`（单抽 198）与 `m_BtnLotteryRight`（HRT_Five，高级招募 928）默认可见；赛季卡包/ YingJie/ hideFiveBtn 隐藏 Right；unlockBtnNum 规则只对 Right SetVisible(true)。无 `m_BtnLotteryTen`/`BtnTen`/`LotteryTen` 常量。→ 客户端没有十连按钮；最高为五连（实机通过，图 211–213）；服务端 492 仍支持 10 连（单测，无客户端入口）。
- **选池弹窗“可选项”呈现（如实）**：图 215/r607 显示顶部「必选」标签（`m_PanBi`，`defaultSelectPools` 命中 `item.poolId`）+「卡池选择 1/1」+「确定」高亮可点；点击→2644→2645→刷新→重登保持（§AJ + §AK 上条）。本地 `RecruitPoolPackageConfig` 10201–10203 `poolInfo` 项仅有 `poolId/5:1/6:3998`，缺 `bgAtlas/bgSprite_h/bgSprite_v`（item 字段 2/3/4）与 `textAtlas/textSprite_h/v`（7/8/9），故卡片底图/文字不渲染，仅「必选」标签可见；arena 中无问鼎/割据/群雄专用 `artfont_n_txds_*` 文字 sprite，不伪造美术 → 记 ⚠️ 残留（候选卡片美术资源待官方对照）。
- **结论**：D7 保持 ⚠️（功能链路 2644→2645→落盘→重登保持已实机通过；自建规则 `totalSelectCnt=1`、未选池 6 条列表、候选卡片美术缺失待官方对照）；D8c 保持 ⚠️（未变）；测试保持 110 项全绿。

## AL. Round 68（2026-12-28）G4：服务端计时行军 → 到达时刻结算（打野）

- **实现**：`hero_hunt` 新增 `MARCH_KEY/march_cost_time/start_march/start_attack_march/pending_marches/pending_march_count/advance_marches/advance_due_marches`；`HuntStore.get` 恢复 `marches`；`game_logic` 1182 活怪 → `start_attack_march` 回 `1183 resultList{1:marchId,2:teamId,3:0}`（不立即推 1028/994/1415/552）；`game.py` `_tick_loop` 1s 唤醒条件加 `pending_march_count`，`_tick_once` 调 `advance_due_marches` 推通知帧+552 并记 `tick: march ... arrived`。1327 `costTime` 与行军耗时共用 `march_cost_time`（默认 120 world units/s；`CFDG_HUNT_MARCH_SECONDS` 覆盖）。
- **单测 112 项全绿**：`test_change_entity_action_1182_hunt_settlement` 重写为两阶段（1183-only → early 不结算 → arriveAt 结算 1028/994/1415/552 + dead + 经验/经验物品）；新增 `TimedMarchTests` 2 项（持久化/新 Store 实例恢复/到期前不结算/到期清空+杀怪+升级；1327 cost==march cost + env 覆盖）。
- **实机时间线**（默认配置；`hunt_state.json={}`；12:21:5x 重启登录）：`12:22:19 1042→1043` → 点攻击 `12:22:30 1326→1327`、`Menu_MarchFloat` 显示行军时间 **00:00:12**（图 219/r614）→ 出征 → 确定出征（`PopupBox_MarchConfirm` 图 220/r616 为“强行出征”确认：士兵数量差距悬殊，3s 倒计时；原 R63 “确定出征”坐标 719,809 命中）→ 强行出征 → 舰船装配提醒（图 221/r617）→ 坚持出征 (718,794) → **`12:23:17.609 1182 body=32`** → `12:23:17.611 HeroMarch START(1182) march=9700773946101 target=9100000001 conf=211 cost=12s arriveAt=1798431809610 heroes=[14,18,16] power=18969` → `12:23:17.612 S2C 1183 (35 bytes) march-started(in 12s)`。
  - 行军中：`12:23:18.813 Close PopupBox_Common2_h`、`12:23:18.828 Close Menu_MarchFloat`；r618（+2s，图 222）与 r619（+5s，图 223）世界画面停在 (1304,1337)、怪物仍在，**无可见行军部队实体/路线/进度动画**。
  - `12:23:30.432 tick: march 9700773946101 arrived target=9100000001 won=True heroes=[14,18,16] exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000`（到达后 ~0.8s 命中）；`12:23:33.713 Open PopupBox_GetItem2`「恭喜获得」奖励弹窗（图 224/r621：首胜帝国币 10/30、2020×200/500、2021×200/500）→ 确认 (955,820) → `12:23:51.896 Close` → 怪物消失、铜币 21.9万→**22.2万**（图 225/r622）。
  - 存档：`heroes 14:(25,0) 18:(25,0) 16:(20,0)`、`items 2020=2000,2021=2000,7003=95`、`coins['2']=222805`；`hunt_state.json` kills {211:1}、dead 9100000001、marches []、march_seq 2。
- **结论**：G4 由 ❌ → ⚠️（服务端计时/到达结算/奖励延迟出现已实机；G3b/G3b-kill 复验 ✅）；残留：客户端行军实体/路线/动画（需 MarchInfo/实体/路线推送）、撤回 533/回城行军、982 其它 action。G5 仍 ⚠️（真实战斗/战报/多队未做）。D7 ⚠️（Round 67 结论）、D8c ⚠️ 未变。

## AM. Round 69（2026-12-28）D11 英雄升级实机闭环 + D12 技能升级弹窗定位

- **D11 实机 before/after**：先在英雄面板（`Menu_HeroListN`）记录 before（图 226/r624）：曹操 25 级(0/300)、孙武 25 级、腓力四世 20 级；曹操领兵 10000、武力 185.00、守备 203.50、谋略 166.50、摧城 92.50。重置 `hunt_state.json={}` 后触发 `UpdatePlayerView`（拖动地图）→ 服务端 `12:26:49 S2C 994 (3544B) full=53` + `1415 (282B)` 重新渲染怪物 → 点怪/攻击 (1150,170) → `12:27:21 1326→1327` → 出征/确定出征/强行出征/舰船提醒/坚持出征 → `12:28:03.911 1182` → `12:28:03.913 HeroMarch START(1182) march=9700773909111 target=9100000001 conf=211 cost=12s` → `12:28:15.928 tick: march arrived won=True exp=600 items 2020:500/2021:500/7003:30 copper=3000` → `12:28:19.180 PopupBox_GetItem2` 奖励弹窗 → 确认 → 重新打开英雄面板（12:28:31 `Menu_HeroListN`，图 227/r635）：**曹操 27 级(0/300)、孙武 27 级、腓力四世 22 级**；领兵 **10800**、武力 **195.00**、守备 **214.50**、谋略 **175.50**、摧城 **97.50**。存档 `heroes 14:(27,0) 18:(27,0) 16:(22,0)`、items 2020=2700/2021=2700/7003=135、coins['2']=225805。→ D11 ✅（经验满自动升级；248/6007 材料升级仅单测）。
- **D12 弹窗定位（仍 ⚠️）**：英雄面板点技能“对酒当歌”(actual≈(1228,961)) → `12:28:48.995 Open stack UI, UIName: PopupBox_HeroSkillLevelUp`（图 228/r636）：标题“技能/曹操”，技能位 对酒当歌（主将技，已选）/天下归心(1)/+/锁；对酒当歌 怒气消耗 400.0、描述回复率 630.00% 谋略加成、全体 20.00% 武力谋略 15s、初始怒气 200；右下圆形箭头图标。滑动说明区、点圆形箭头图标 (1695,416) 无变化、无 1024/1025 C2S、无新弹窗；页面未见“升级”按钮 → 升级入口未定位；`PopupBox_HeroSkillLevelUp` 脚本未在现有 mem7 dump（弹窗打开后才加载），需弹窗打开时新 dump 反汇编。
- **附注（运维）**：手动重置 `hunt_state.json={}` 后，客户端因已收到 1415 删除不会自动重新渲染怪物；需触发 `UpdatePlayerView`（拖动地图/重进世界）让服务端重推 994 full + 1415（12:26:49 实测）。或重启客户端。
- 本轮无代码/测试改动（仅文档+实机证据）；`run-tests.cmd` 112 项保持全绿。D7 ⚠️、G4 ⚠️、G5 ⚠️、D8c ⚠️ 未变。

## AN. Round 70（2026-12-28）G4 客户端可见行军部队实体·第一版 + G3b-kill 行纠正

- **G3b-kill 行纠正**：按监督意见，G3b-kill 证据列改为：~~Round 63 旧即时结算（划除保留历史）~~ + “**Round 68 起（现行行为）**：1182 先登记 12s 计时行军 → 仅回 1183 → 到达 tick 才结算并推 1028/994/1415/552 → 奖励弹窗 → 怪消失、铜币 +3000；复验图 219–225，Round 69 再次复验图 226/227”。
- **WET_Army 实体推送**：`world.build_march_world_entity`（WET_Army=4、MS_Moving=1、army 组件 4 + position 206；moveAttr 含 srcPoint/dstPoint/pathPoint{xArray=[262100,260900],yArray=[266500,267400]}/startTick/endTick/targetInfo、combatAttr(5){combatState=0}、presetTeamId=1、posAttr）；`game_logic` 1182 行军分支：`1183` 后追加 `994 (full=54 + march)` + `1415 (54 + march)`（`HeroMarch ENTITY push march=9700773890711 WET_Army armyState=MS_Moving path=(262100,266500)->(260900,267400) team=1`）；`game.py` 到达 tick 追加 `994 deleteInfo[marchId]`；env `CFDG_MARCH_ENTITY=0` 关闭。单测 `test_change_entity_action_1182_hunt_settlement` 更新为 `[1183, 994, 1415]` 并断言 994 full 含 WET_Army(4) 实体（compat 含 4、206）与 1415 含 marchId/monsterId；112 项全绿。
- **实机（两次）**：12:35:32 与 12:38:18 两次打野，行军中世界地图 (1304,1337) 出现 **部队 BattleHead**：圆形头像（红环）+ “备军” + “[联盟]简玩家名称七个字” + “100K” + “x2” + **“前往驾乘中”**（图 229–231/r645、r646、r651）；怪物仍在。到达 `12:38:30.646 tick: march arrived won=True exp=600 copper=3000` → `12:38:33.863 PopupBox_GetItem2` 奖励弹窗（图 232/r652）→ 确认 → 部队标记与怪物都消失、铜币 22.8万→23.1万（图 233/r653）。
- **残留（G4 保持 ⚠️）**：① 客户端 Lua 报错 `Outside/Army/Entity/OutsideNormalArmyEntity.lua.bytes:1419: attempt to index a nil value (field 'combatAttr')`，`BattleHeadItemNamePreIcon.lua:25`、`BattleHeadItemBase.lua:86/105` 同类；补 `army.combatAttr(5){combatState=0}` 后仍报 → 需在部队实体加载时新内存 dump `OutsideNormalArmyEntity.lua` 定位 `combatAttr` 来源；② 铭牌为占位数据（“简玩家名称七个字”/100K/x2），未带真实 hero/troop/兵力；③ 部队图标停在目标点，无路径插值移动/路线描边（未用 marchPathPoint/marchInfo 等真实行军表现字段）；④ 撤回 533/回城行军、`CreateMarch2 982` 其它 action 未做；`_tick_once` 删除帧无单测（实机验证）。
- G4 仍 ⚠️；G5 ⚠️、D7 ⚠️、D8c ⚠️ 未变；测试 112 项全绿。

## AO. Round 71（2026-12-28）D11 口径纠正：D11a 经验自动升级 ✅ / D11b 材料升级 ⚠️

- 监督指出：Round 69 把 D11 整行由 ⚠️ 改 ✅，但验收栏自述“HeroLevelUp 248/6007 材料升级仅单测、本地无经验道具、面板无手动入口”，且行标题含 AddHeroExp 2897，均无实机证据；本轮实际只验证了“打野经验→自动升级→英雄面板刷新”。
- 纠正：D11 拆为两行——
  - **D11a 英雄经验自动升级 ✅**：打野 +600 exp ×2 → 曹操/孙武 25→27 级、腓力四世 20→22 级；领兵 10000→10800、武力 185→195、守备 203.5→214.5、谋略 166.5→175.5、摧城 92.5→97.5（图 226/227）；存档 heroes 27/27/22；面板无手动升级按钮（经验满自动升级）。
  - **D11b 材料/经验道具手动升级（HeroLevelUp 248/6007→249/6008、AddHeroExp 2897→2898）⚠️**：仅后台实现+单测；本地 `ItemConfData` 无经验道具；面板未见手动“升级”入口 → 无客户端入口实机证据，不以单测冒充实机；待找到官方道具来源/入口或确认此版本无手动入口后再实机验收。
- 同步：`analysis/d11_evidence.md` 标题/小节改为 D11a/D11b；README §40、更新记录 §65 的 “D11 ✅” 表述补注拆分纠正。

## AP. Round 71（2026-12-28）G4：mem8 定位 combatAttr 来源（ECT_Common_BaseCombat=201）+ 组件修复（报错消除；可见性待查）

- **mem8**：`CFDG_HUNT_MARCH_SECONDS=120` 重启服务端（forecast/march 均 120s），`12:42:38.731 HeroMarch START march=9700773957291 cost=120s`；行军中抓 pid 46354 的 1GB 匿名区 `0x4885c000000-0x4889c000000`（page=1216724992）→ `analysis/mem8/arena.bin`（1GB，不提交）；`analysis/dump_proto8.py`（base=0x4885c000000）。mem8 含 `@./Outside/Army/Entity/OutsideNormalArmyEntity.lua.bytes`（250 protos）。
- **反汇编**：`OutsideNormalArmyEntity.OnRefresh_combatState`（0x48867dff500 L1410-1499）instr 6-19：`wrap=ArmyDataFactory.GetCombatDataWrap(mapEntityData)`；nil 时 `StaticCombatArmy(wrap)`；`combatAttr=R3.combatAttr`。`OutsideArmyDataBase.RefreshByEntityAttr`（0x48867a94c80 L67-168）常量 `WorldUtil.GetAttrComponent(attr, EntityComponentType.ECT_Common_Move/ECT_Common_Position/ECT_Common_BaseCombat/ECT_Common_Troop/ECT_Common_Group/ECT_Common_Plunder/ECT_Self_Army...)`。`ResKeywords.pb`：`ECT_Common_BaseCombat=201`（union.201=proto_CombatAttr）、`ECT_Common_Troop=205`、`ECT_Common_Position=206`、`ECT_Common_Move=207`、`ECT_Self_Army=4`。→ 根因：WET_Army 实体缺 `201 baseCombat` 组件（此前把 combatAttr 放在 army(4) 内无效）。
- **修正 `world.build_march_world_entity`**：compat 增 `201 proto_CombatAttr{6:0}`、`205 proto_TroopAttr{heroes{mainHero:CombatHero{heroId,level}}, mainHeroId, soldiers{id,number,alive}, dressUp{} }`（主将=march.heroIds[0]=14 及 player.heroes 等级；士兵=req soldiers 合计 1500、soldier_id=player.soldier_counts[0].id）、`207 proto_MoveAttr`（同 army.moveAttr）；保留 4 army 与 206 position。
- **实机复测（默认 12s；清 hunt_state；12:45:2x 客户端重启）**：`12:45:50 1326→1327`、`Menu_MarchFloat` → 出征/确定出征（12:46:04 关闭）/强行出征（12:46:11 弹出）→ `12:46:16.912 1182` → `12:46:16.914 HeroMarch START march=9700773939121 target=9100000001 conf=211 cost=12s power=22819` → `12:46:16.915 ENTITY push` → `1183/994(full=54+march)/1415(54+march)`；`12:46:18.112 Close Common2_h`、`12:46:18.128 Close Menu_MarchFloat`。**logcat：`OutsideNormalArmyEntity.lua:1419 combatAttr nil`、`BattleHeadItemNamePreIcon.lua:25`、`BattleHeadItemBase.lua:86` 全部消失**（仅余无关既有 `COCRaidMgr.lua:224 playerRaidScene nil`）。`12:46:29.027 tick arrived won=True exp=600 copper=3000` → `12:46:32.246 PopupBox_GetItem2` 奖励（图 235/r671）。
- **新问题**：行军中截图 r670（约 12:46:26，图 234）未见部队 BattleHead/部队图标（R70 未补 201 时同一时段可见 BattleHead“前往驾乘中”但伴随 Lua 报错）。判断：补 `207 move`/`baseCombat` 后 `OnRefresh_combatState`/`OnRefresh_moveComponent` 正常执行；BattleHead 可见性受 `combatState=CS_None` 或 `CanShowBatttleHead`/`ArmyUIState` 或 moveAttr 时间基数（gameTick vs startTick/endTick）影响，需下一轮做对照实验（仅 201 不补 207 / combatState=CS_Fighting / 补 enemyEntityId 等）定位。
- **结论**：G4 仍 ⚠️（`combatAttr` 根因已解、Lua 报错消除、到达结算正常；行军中部队可见表现/路线/移动插值/撤回 533/回城未完成）。G5/D7/D8c 未变。

## AQ. Round 72（2026-12-28）G4：对照实验（201+205、去 207）→ BattleHead 可见 + 真实玩家名 + Lua 报错消除

- **实验**：compat 保留 `4 army` + `201 baseCombat{combatState=0}` + `205 troop`（主将 14/等级、士兵 101001003×1500）+ `206 position`，去掉 `207 move`；单测 112 项全绿。
- **实机（默认 12s；清 hunt_state；12:49:3x 重启客户端 pid 47833）**：`12:50:00.731 1326→1327`、`Menu_MarchFloat`；出征/确定出征/强行出征/坚持出征 → `12:50:26.339 1182` → `12:50:26.341 HeroMarch START march=9700773933391 target=9100000001 conf=211 cost=12s heroes=[14,18,16] power=23169` → `12:50:26.342 ENTITY push WET_Army MS_Moving` → `1183/994(full=54+march)/1415(54+march)`。
  - **r681（图 236，约 +3s）**：世界地图 (1304,1337) 怪物处出现 **部队 BattleHead**：圆形头像（红环）+ 下方 **真实玩家名“本地领主”**；logcat 无 `combatAttr nil`、无 BattleHeadItemNamePreIcon/BattleHeadItemBase 报错（仅既有无关 `COCRaidMgr.lua:224`）。
  - **r682（图 237，约 +8s）**：BattleHead 不再显示（仅怪物/资源/城）；可见性短暂/间歇。
  - **到达**：`12:50:39.339 tick: march 9700773933391 arrived won=True exp=600 items 2020:500/2021:500/7003:30 copper=3000` → `12:50:42.612 PopupBox_GetItem2` 奖励弹窗 → 确认 → r684（图 238）怪物与部队均消失；存档 heroes 14/18/16=(30,0)/(30,0)/(30,0)、coins['2']=237805（+3000）。
- **结论**：G4 仍 ⚠️——BattleHead 可见（真实玩家名、无 Lua 报错）是相对 R70（可见但有报错）/R71（无报错但不可见）的改善，但可见性不持久、无路线描边/移动插值/“前往驾乘中”行军文案、撤回 533/回城与 982 其它 action 未做。G5/D7/D8c 未变；测试 112 项全绿。

## AR. Round 73（2026-12-28）F3/G5：战报详情“详情对比”真实 UI 打通（846/847 + 1471；F3 ❌→⚠️）

- **客户端研究（mem8）**：`MailDataCenter.GetBattleDetailReport`（0x4885f9fd480）→ `RequestGetBattleReport`（0x4885f9fd500）发 `Req_GetBattleReportDetail_A2S`(846)；新消息 `Req_GetBattleReportDetailNew_A2S`(2782) 由 `m_UseNewDetailMsg` 控制；`_OnBattleReportDetailNtf`（0x4885f9fbb00）处理 1471：`key.subReportId` 须等于 `m_CurSubReportId`，`m_BattleDetailInfo.leftSide/rightSide` 来自 `subReport.leftSide/rightSide`（repeated BattleReportTeamPerformance），`hasMore` 控制续拉。协议 ID：846/847、2782/2783、1471（`hunt_msg_ids.py` 对齐）。
- **请求取证（修复前）**：12:55:13 点“详情对比” → `846 body=8 0a06180108012000`（zoneId=1,subReportId=1,gmCopyOnline=false）+ `727`（含 m_BtnDetail 点击上报）；旧服务回 `847 generic-empty` → 客户端 `reply ‘RequestGetBattleReport’ error!` 无 UI。
- **服务端实现**：`player_data.build_battle_report_detail`（847/2783 + 1471；`PlayerBattleReportStatistic` 我方 join1500/kill560/die61/serious56/minor57/left1326，敌方 join1600/kill61/die560/serious520/minor520/left0；`BattleReportTeamPerformance{soldierResults, heroInfo{3:mainHero,4:heros,5/6 damages}, profiles, uid, battleTimeMs}`；**两端显式 heroInfo**：我方 3 英雄 14/18/16（30 级，star=5），敌方空 message）；`game_logic` `t in (846,2782)` → 回 847/2783 + 推 1471。单测新增 `test_battle_report_detail.py` 2 项（114 项全绿）。
- **实机演进**：12:58:18 首次 `846 → 847(84B)+1471(197B)`，`PopupBox_MailBattleAssemblyDetail` 打开但 `heroInfo nil`（`Pan_MailBattleAssemblyDetail_P1.lua:163`）→ 模板占位（r701）；13:00:30 仅我方 heroInfo → 仍报错（敌方 nil）；13:02:18 两端 heroInfo → `847(84B)+1471(357B)`，UI 打开且**无 heroInfo Lua 报错**。
  - 图 239/r703：标题“详情对比”；领主 1500 精锐剑士 vs 资源地守军·一队 1600；战斗时长 00:00:42；英雄配置：**孙武 30 级 / 孙武 30 级 / 曹操 30 级**，敌方 3 格“无英雄”。
  - 图 240/r704：数据统计：出手顺位 孙武/孙武/曹操 vs 无英雄×3；总伤害 30000/30000/30000；普攻总伤害 22000；真实伤害 0；武力技能总伤害 8000；谋略技能总伤害 2000；总治疗 0；沉默 0。
- **残留**：① `MailDataCenter reply ‘RequestGetBattleReport’ error! ---curIndex>>>0---total>>>1` 日志仍出现（UI 正常打开；疑 847 的 errorCode/totalPartNum 判定口径 {m_CurIndexPackage vs totalPartNum}，待查）；② 技能详情/部队加成页签未逐项验收；③ 每英雄伤害为沙盒自建分配（总 30000/普攻 22000/武力 8000/谋略 2000），非真实回合回放统计；④ 概览 `BattleReportMvp`/“城池英雄未驻防”仍占位；兵力曲线/多子报告/`GetBattleReportV2(1225)`/观战未做；⑤ G5 仍 ⚠️（真实战斗协议/CSBattleResult/回放/多队未接）。

## AS. Round 74（2026-12-28）G4：BattleHead 持续可见 + 白色行军路线（CS_Fighting + enemyEntityId）

- **精确时序复核（修正 R72 口径）**：设备 `date +%H:%M:%S` 打点截图——R72 模式（201+205、无 207、combatState=0）：`13:06:28.198 HeroMarch START march=9700773951981 cost=12s`，arriveAt 13:06:40.198（tick 到达 40.546）；r710（约 31.3，+3.1s）头像+“本地领主”可见；**r712（约 36.3，+8.1s，仍在行军中）已消失**；r715（+15s）奖励弹窗（Open 13:06:43.796）。→ `ArmyUIState.Name` 名牌约数秒后自动隐藏；监督“+8s 消失”判断正确（R72 r682 也是同类现象而非到达后）。
- **修正**：`world.build_march_world_entity` 的 `4 army.combatAttr(5)` 与 `201 baseCombat` 由 `combatState=0` 改为 `proto_CombatAttr{6:CS_Fighting(1), 7:enemyEntityId=march.targetEntity, 10:firstEnemyEntityId=target}`（`ResKeywords`: CS_None=0/CS_Fighting=1/CS_Defeated=2/CS_Finish=3）；`OnRefresh_combatState` 在 Fighting 时 `CanShowBatttleHead`→`SwitchUIState(ArmyUIState.Battle)`，不再按 Name 名牌计时隐藏。无 207 move（保持 R72 的 201+205）。单测 114 项全绿。
- **实机 Run A（13:09；清 hunt_state；13:08 重启客户端）**：`13:09:32.374 1182` → `13:09:32.376 HeroMarch START(1182) march=9700773893741 target=9100000001 conf=211 cost=12s arriveAt=1798434584374 heroes=[14,18,16]` → `13:09:32.377 ENTITY push WET_Army MS_Moving` → `13:09:44.653 tick: march arrived won=True exp=600 items={2020:500,2021:500,7003:30} first=True copper=3000` → `13:09:47.913 Open PopupBox_GetItem2`。
  - r720（约 13:09:41.5，**+9.1s**，图 241）：**BattleHead 持续可见**（红环头像+血条 1500+“本地领主”）+ **白色行军路线**从左侧（城方向）连到部队头部；r721（约 42.5，**+10.1s**，图 242）同见；r723（约 45.3，**+12.9s**，到达后 0.6s，图 244）：头像+路线消失，部队到达怪物点。
- **实机 Run B（13:12；13:11 重启客户端）**：`13:12:08.146 1182` → `HeroMarch START march=9700773951471 cost=12s` → `13:12:20.938 tick arrived won=True exp=600 copper=3000` → `13:12:24.214 Open PopupBox_GetItem2`；r731（约 13:12:19.3，**+11.2s**，到达前 ~1.6s，图 243）：头像+血条 1500+“本地领主”+白色路线仍在；r730（+9.3s）同见；r733 之后消失。
- **残留（G4 仍 ⚠️）**：① 部队头部/图标位置固定在目标点（+9.1/+10.1/+11.2s 位置相同），未见沿路线的位置插值移动动画；② 路线为城方向到部队的白色直线（未用 marchPathPoint、是否随移动更新未验证）；③ 撤回 533/回城行军、`CreateMarch2 982` 其它 action 未做；④ 早期 +1~+8s 未逐秒截图（R72 无战斗态 +3.1s 可见；本模式 +9.1~+11.2 覆盖中后段至到达前）；⑤ 无“前往驾乘中”行军文案（当前为战斗态血条 UI）。
- 证据图 241–244；G5/D7/D8c 未变。

## AT. Round 75（2026-12-28）F3/G5：战报详情修复——英雄重复/缺失（孙武/曹操/腓力四世）+ reply error 清除 + 四页签验收

- **监督验收（Round 73）指出的数据错误**：图 239/240 三格“孙武/孙武/曹操”，腓力四世被挤掉。根因 `heroInfo = mainHero(entries[0]) + heros(全部 entries)`，客户端按“mainHero + heros 前两项”渲染 3 格 → entries[0] 重复。修复 `heros = entries[1:]`；伤害数组仍给 3 项（沙盒自建分配）。
- **reply error 根因**（反汇编 `MailDataCenter`）：`RequestGetBattleReport` 在 847 回调校验 `m_CurIndexPackage == totalPartNum`；`_OnBattleReportDetailNtf` 收到 1471 才把 `m_CurIndexPackage` 0→1。此前先 847 后 1471 → 回调时 curIndex=0/total=1 → 报错。修复：`game_logic` `t in (846,2782)` 回复顺序改为 **[1471, 847/2783]**。
- **单测**：`test_battle_report_detail.py` 更新——顺序 [1471,847]/[1471,2783]；heroInfo 断言 mainHero=14、heros=[18,16]（14/18/16 互不重复）、伤害数组 3 项、敌方 heroInfo 空 message；**114 项全绿**。
- **实机（13:15 重启服务端+客户端；默认配置）**：`13:16:53,199 846 body=8 0a06200008011801` → 服务端先 `S2C type=1471 (323 bytes)` 后 `S2C type=847 (84 bytes)`；logcat `13:16:54.428 GetBattleDetailReport index>>>0---zoneId>>>1---subId>>>1` → `13:16:54.461 _OnBattleReportDetailNtf>>>false` → `13:16:54.462 Open stack UI PopupBox_MailBattleAssemblyDetail`；**无 `reply ‘RequestGetBattleReport’ error!`**。
  - 图 245/r740 英雄配置：**孙武 30 / 曹操 30 / 腓力四世 30**（与 player.heroes 14/18/16 一致），敌方无英雄×3。
  - 图 246/r743 数据统计：出手顺位 **孙武/曹操/腓力四世** vs 无英雄×3；总伤 30000×3、普攻 22000、真实 0、武力 8000、谋略 2000、治疗 0、沉默 0；战斗时长 00:00:42。
  - 图 247/r741 技能详情：列头 孙武/曹操/腓力四世 vs 无英雄×3；技能行为空（未下发 skillInfos/技能统计）。
  - 图 248/r742 部队加成：显示“队伍加成/兵种”行与蓝/红条；兵种名/数值空（未下发 buffers/兵种名）。
- **残留（F3/G5 仍 ⚠️）**：技能详情无技能明细、部队加成无兵种名/数值；每英雄伤害仍为相同自建分配（非真实回合回放）；MVP/兵力曲线/多子报告/观战未做；G4 保持 Round 74 状态 ⚠️。

## AU. Round 76（2026-12-28）G4：207 ECT_Common_Move 插值实验（回退）+ 行军注册 marchInfo/armies（点选仍 Cant find army）

- **207 实验**：`world.build_march_world_entity` 追加 `207 ECT_Common_Move`（完整 `pathPoint.coordPath{zoneId,xArray=[sx,dx],yArray=[sy,dy]}` + `moveTickOffset=[0,dur]`、`targetInfo`），默认 `CFDG_MARCH_MOVE_COMPONENT=0` 回退。实机 13:23（Run A，12s）与 13:26（Run B，`CFDG_MARCH_END_PAD_MS=3600000`）：出现 **3D 兵模型+白色选中环+蓝色“3”徽标+橙色目标标记**，但 **BattleHead 不显示、无白色路线、位置在 +7.4s~到达后完全不变（无插值）**；无新增 Lua 报错。默认 R74 模式 13:33 r770（图 252）仍见 BattleHead+白色路线。
- **点选部队取证**：点选报 `Cant find army, entityId: <marchId>`（13:44:05.796 / 13:48:42.512 / 13:55:13.129）；mem9（1GB，base 0x3de86000000，120s 行军中点选后抓取）与客户端 Lua tba 包（175 文件）→ `ArmyDataUtil.GetArmiesData` 读 `sceneUserAttr.armies:Get()`；`OutsideNormalArmyEntity.OnArmySelect`（0x48868623100）→ `UtilArmyEntity.IsMyselfArmyById`、`StaticGetArmyPos`；`Cant find army` 不在 Lua 堆（疑 native）。
- **行军注册**：`userAttr.marchInfo(48)`（`march_is_cleared` 4001 + `proto_March{id, generals[14,18,16], soldiers[101001003×1500], active=1, category=0, action=22}`）+ `sceneUserAttr.armies(4)`（`armies_is_cleared` 4004 + `SelfArmyAttr{id, armyAttr{armyId, MS_Moving, posAttr}, actionType=2}`）；1182 回复 [1183,552,994,1415]；实机 552 6740/6788B 下发，但点选仍 `Cant find army` → 撤回/回城仍不可达。
- **测试**：`test_protocol` 1182 用例更新（552 顺序 + marchInfo/armies 断言 + 到达后清空），**114 项全绿**。
- **残留（G4 仍 ⚠️）**：点选/`Cant find army`、207 插值、撤回 272/279 & 回城 533/534（schema 缺失）、982 其它 action；默认 R74 行为保持（图 249–252）。

## AV. Round 77（2026-12-28）G4：tick 域修正（ms//20）+ 207 默认 → 部队沿路线移动/路线随动/BattleHead 随行；撤回 1182 EA_Return 处理（单测）

- **根因（tick 域）**：`mgr.time.gameTick = serverUTCTsInMs / defalutMsPerTick(20)`（TimeMgr L95-123/129-175；官方 552_013 `statusStartTick=89867686836`、`defalutMsPerTick=20`；官方怪物 `startTick/endTick≈89918910560/10947`）。R70 起服务端把 epoch ms(~1.79e12) 写入 `startTick/endTick` → `gameTick(≈8.99e10) << endTick`，永远“移动中”、插值进度负 → 位置固定在目标点；207 的 `OnMoveBegin` 永续（BattleHead 被切走）。R76 的 endTick 外扩 1h 试验因此无效。
- **修正**：`world.build_march_world_entity` 用 `startTick=startedAt//20`、`endTick=arriveAt//20`、`moveTickOffset=[0,end-start]`（tick）；`cur` 覆盖窗口 `[now_tick-50, now_tick]`；**207 默认启用**（`CFDG_MARCH_MOVE_COMPONENT=0` 回退）；994 逐秒位置推送默认关闭（`CFDG_MARCH_POSITION_UPDATES=1` 开启）。
- **实机 Run A（14:09；207 开、994 关）**：`14:09:00.637 march=9700773876351 cost=12s` → `14:09:13.098 arrived won=True exp=600 copper=3000`；r820（+4.7s，图 253）部队+BattleHead 在右（x≈1480）+绿色虚线到目标 → r823（+8.5s，图 254）x≈1210 → r825（+10.6s，图 255）x≈1100 → r827（到达，图 256）与目标重合、路线消失。无移动/Lua 报错。
- **实机 Run B（默认；14:11）**：`14:11:47.955 march=9700773949531 cost=12s` → `14:12:00.384 arrived` → `14:12:01.888 PopupBox_GetItem2`；r830（+4.5s，图 257）→ r834（+9.0s，图 258）→ r838（到达）复现移动/路线/到达。行军中右上角出现头盔+“!”图标（新）；点 (1821,259) 未开 UI。
- **撤回/回城（仅单测）**：`hero_hunt.cancel_marches` + `game_logic` 1182 `action_type in (7,5)`（`EA_Return/EA_Retreat`）→ 回 `1183[resultList: entityId=marchId, presetTeamId, ret=0]` + `994 deleteInfo(marchId)` + `1415` + `552`（marchInfo/armies 清空），不结算/不杀怪/不发奖励；无匹配 pending → `1183 ret=0 noop`。`test_change_entity_action_1182_recall_cancels_march`；**116 项全绿**。实机两次点选移动部队未命中 → 无请求/无 UI，撤回 UI 未实机验收；回城动画未做。
- **残留（G4 仍 ⚠️）**：撤回/回城 UI 实机链路（点选命中/按钮）、回城行军动画、行军倒计时/“前往…”文案、`CreateMarch2 982` 其它 action、多路径点/弯道；272/533 在 1.28 业务层零调用（仅 ReqResFunc 表项）。

## AW. Round 78（2026-12-28）G4：行军中点选移动部队实机成功（选中环/主将头像/行军倒计时）+ `Cant find army` 语义 + NFUE_TroopsRecall(140) 解锁实验

- **实机选中移动部队**：12s 行军 `march=9700773915561`（start 14:22:44.558，arrive 14:22:56.556）：设备 `date +%s` 等到 start+6.0s，在测得头部位置 (1485,390) 点击 → **r860（约 14:22:52.5，+8.0s，图 259）**：绿色选中环、BattleHead 换主将头像（绿框）、**倒计时 `00:00:04`**、1500/本地领主、“行军规划”菱形按钮、顶部 “i”/聊天图标、右上头盔面板；**logcat 无 `Cant find army`、无 Lua 报错**；**r861（+9.0s，图 260）** 倒计时 `00:00:03`。60s 行军 `march=9700773885531`（`CFDG_HUNT_MARCH_SECONDS=60`，start 14:27:11.553）：+36.9s 点 (1429,392) → **r873（图 261）** 倒计时 `00:00:23`。
- **`Cant find army` 语义**：14:23:26.628 `Cant find army, entityId: 9700773915561` 出现在该行军 14:22:56.988 到达并删除实体之后点击残留头部/旧位置时 → 该日志=点击位置找不到部队实体（已删除/位置不符），非注册缺失；按当前部队位置点击可正常选中。
- **`NFUE_TroopsRecall=140`**：`Float_ArmyOptionBtn` 自队 WET_Army 的 `funcTypeCallbackFloatOption`（文案 `ArmyReturn`）受 `IsUnlock(NFUE_TroopsRecall)` 门控；已把 140 加入 `WORLD_FEATURE_UNLOCK_IDS`（`player_data._feature_unlock`；`test_protocol` 断言 `(140,1)`）。实机选中态仍只显示“行军规划”，未见回城/撤回按钮；且 `NFUE_MarchPathPlanning=800` 未在解锁表也显示“行军规划”→ IsUnlock 对缺省 ID 可能默认放行，仅补 140 不充分；回城/撤回入口候选：多选模式 HUD `Hud_Common_Army.m_BtnRecall`、`moreBtnList`/“更多”、顶部头盔面板。
- **未闭环**：回城/撤回按钮未出现、实机未发出 1182 `EA_Return(7)`；撤回/回城仍仅单测（R77 `test_change_entity_action_1182_recall_cancels_march`）；回城动画、行军文案、982 其它 action、多路径点未做；**116 项测试全绿**；G4 仍 ⚠️；图 259–261。

## AX. Round 79（2026-12-28）F3：技能详情真实技能明细实机（6 个真实技能 + 自建伤害标注）；G4：回城/撤回入口探索（“i”=取消选中，按钮仍未出现）

- **F3 技能详情（已实机）**：`HeroForBattle.skillInfos(5)` 写英雄真实已学技能（孙武 200016/200063、曹操 200065/200008、腓力四世 200064/200060；等级/阶来自 `player.skills`）；`HeroStatistic4Report.skills(1)` 每技能 `HeroSkillStatistic4Report{1:skillId,2:triggerCnt(首技能2/其余1),3:controlCnt=0,4:damage}`。**伤害自建分配**：总伤 30000 → 首技能 40%=12000、其余 60%=18000（和=30000），非真实回合回放，逐项标注。单测 `test_battle_report_detail.py` 追加断言。
- 实机 14:36:08 `846 body=8 0a06200008011801` → 先 `1471(465B)` 后 `847(84B)` → `PopupBox_MailBattleAssemblyDetail`；**图 262/r891 技能详情**：孙武 军神赠礼（发动2；技能概率↑/谋略伤害↑）、灵光乍现（发动1；跳过准备）；曹操 避芒击惰（发动2；武力免伤/伤害提升）、毁灭的预示（发动1；伤害数 18000）；腓力四世 胜利的代价（发动2；主动概率↑）、炼天之火（发动1；伤害数 18000）；其余 3 格“未学习”；无 Lua 报错。数据统计（r893）无回归；**部队加成仍空**（图 263/r892：仅“队伍加成/兵种”+蓝红条，无兵种名/数值）。
- **G4 回城/撤回入口探索（未通）**：60s 行军 `march=9700773929161` +35.1s 选中（图 264/r880，倒计时 `00:00:23`）→ 约 +3s 点顶部 “i”(1282,191) → **取消选中**（绿环/倒计时/行军规划/i/聊天消失，无面板、无 1182 请求）；`NFUE_TroopsRecall=140` 已解锁仍未见回城/撤回按钮；`funcTypeWithdrawFloatOption` 位于 relation/敌方分支（`0x48867108380`）。撤回/回城仍**仅单测**。
- 测试 **116 项全绿**；F3/G4/G5 仍 ⚠️；图 262–264。

## AY. Round 80（2026-12-28）G4：回城/撤回入口静态核查（WorldBtnConfig 召回行 / 自队 funType 集 / 头盔图标实机无效）+ EA_Retreat(5) 单测补齐

- **WorldBtnConfig（`analysis/decrypted_pbin/WorldBtnConfig.pbin`，284 行）**：`icon_zhaohui`/`icon_zhaohui_l`/`icon_recall` 行 16 条——id 8 `TE_12220002` funType 775、id 10/130/280 `TE_12220032` 731、id 62 `TE_12220075` 400、id 82 `TE_12220032` 400、id 100 `TE_12220002` 725、id 112-115 `TE_12220105/95/96/97` 721-724、id 131 `TE_12220002` 999、id 275 “全部回城” funType 3、id 300 funType 1、id 206 “快速召回” `icon_recall` funType 831；`ArmyReturn` 不在 WorldBtnConfig（仅 KeyBoardConfig + `InitBtnList` keyBoardItem/快捷键）。
- **自队按钮构建（`Float_ArmyOptionBtn` 0x48867108680）**：funType 集含 CallbackFloatOption/CallbackAll/RoutePlanning/CmdSkill/Atk/CarryDragonScale/MarchDetail/BattleDetails/Scout/TeamAtk/WastelandPartrol/GroupDelegateRepatriate，**不含 funcTypeWithdrawFloatOption**（后者在 relation/敌方分支 0x48867108380）；`IsUnlock(NFUE_TroopsRecall)` 门控 Callback 类入 btnList（前置布尔参数 A=4/A=8）；`NFUE_MarchPathPlanning=800` 未解锁也显示 → IsUnlock 对未下发 ID 疑默认放行。
- **实机（60s 行军 `march=9700773964521`，start 14:40:39.454）**：+12.5s 点右上头盔+“!”图标 (1772,264) → **r900（图 265）** 无选中/无面板/无请求；当时部队在屏幕右边缘（头部被裁）。头盔图标非召回入口。
- **单测**：`test_change_entity_action_1182_recall_cancels_march` 增 `EA_Retreat(5)` 分支（再次出征→actionType=5→[1183,994,1415,552]、pending 清空、怪物未死）；**116 项全绿**。
- **残留**：回城/撤回实机入口未通（候选：多选 HUD `Hud_Common_Army.m_BtnRecall`/`TogMulSelect`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城”(id275,funType3)/“快速召回”(id206,funType831) 前端绑定、`ArmyReturn` 快捷键）；实机未发 1182 `EA_Return(7)`；撤回/回城仍仅单测；KeyBoardConfig 行19 F=选中部队返回主城(ArmyReturn)/行20 F2=多选所有部队；实机 keyevent F 未生效（r910，图 266）；图 265–266。

## AZ. Round 81（2026-12-28）G4：键盘快捷键接收诊断（KEYCODE_M 不开邮件 → 模拟器快捷键未启用，F/F2 回城路线不可用）

- 诊断：14:46:20 关闭奖励弹窗后发 `adb shell input keyevent 41`（M=邮件快捷键，KeyBoardConfig 行3 M→OpenMail）→ **r922（图 267）** 仍世界地图（确认键二次点击误选金矿显示金矿/攻占/侦察/开荒攻略/影夺 面板）；logcat 无新的 Open stack UI/Menu_MailList；服务端无 137/170/1554 邮件请求。
- 源码：`GameKeyBoardMgr.InputKeyboardHanlder`（0x4885dc8ed00 L51-101）首行 `if not IsOpenKeyBoardInput() then return end`；`OnInit` 仅 `IsOpenKeyBoardInput()` 为真时 `ScheduleEntity(OnUpdate)`；`GameKeyBoardUtil`（0x4885dcf1900 L30-37）含 `SysUtil.IsEmulatorDevice`/`isCastrateRightArmyFun` 模拟器门控；存在 `GM_DebugOpenKeyBoard`。→ adb 按键事件未送达快捷键处理，R80 F 键负结果一致；**F=选中部队返回主城(ArmyReturn)/F2=多选所有部队** 路线在 Android 模拟器不可用（除非开启快捷键/PC 模式）。
- 回城/撤回实机入口仍未通；候选仅剩：多选/召回 HUD `Hud_Common_Army.m_BtnRecall`/`TogMulSelect`、右侧 `HudCommon_RightPanelArmyList`、WorldBtnConfig “全部回城”(id275,funType3)/“快速召回”(id206,funType831) 前端绑定、PC 模式/`GM_DebugOpenKeyBoard` 开启快捷键。撤回/回城仍**仅单测**；实机未发 1182 EA_Return(7)/EA_Retreat(5)；116 项测试全绿；图 267。

## BA. Round 82（2026-12-28）F3：mem10 定位“部队加成”数据源；G4：`Hud_Common_Army` 多选/召回 HUD 核查；新发现 204 任务领奖弹窗

- **mem10**：`详情对比` 弹窗/部队加成页打开时抓 1GB Lua 堆（base `0x5613e000000`，源 1482，含 `Pan_MailBattleAssemblyDetail_P1/P4`、`PopupBox_MailBattleAssemblyDetail` 等 16 新脚本；本地不提交）。
- **部队加成数据源**（`Pan_MailBattleAssemblyDetail_P4`）：`_ParseHeroProperty`(0x56146868800) 读各英雄 `HeroForBattleReport.property(4)`（HeroPropertyForBattle{type(HeroAttrType),value}）→ `_buffers[type]={value}`；`_ParseDataTemplate` 读 `buffInfo(5)`/`armsBuffInfo(6)`（HeroBufferCollectInfo{type,value,modules}）；`buffers` → `BattleReportTeamPerformance.buffers(6)`（BattleReportSoldierTypeBuffer{SoldierType,buffers}，疑“兵种”行）；`_buffers`(0x56146868d80) 按 BattleReportBuffType 归类（BRBT_PhysicalAttack=1/MagicalAttack=2/PhysicalDefend=3/MagicalDefend=4/Hp=5）；列表类型 GROUP_TYPE_BUFF/HERO/SKILL/WEAPON。服务端目前均未下发 → 页签仍空（图 263）。
- **G4**：`Hud_Common_Army` 为多选/操控 HUD：`m_TogSelect`(TogMulSelect)、`m_BtnRecall`(OnClickBtnRecall)、`m_BtnDeFensive`、`m_TogBlockEnemy`，监听 `ArmyMultiSelect` 快捷键/EnterControlMode；`m_BtnRecall` 可见性 0x48868ca2480：Outside 且非奇迹/阵营战时 SetVisible(true)；`OnClickBtnRecall` 不在 mem8/mem10；右侧 `HudCommon_RightPanelArmyList`（188 protos）与 `HudCommon_OutsideRightPanel`('armyList') 为部队列表；实机选中单队仍无多选/召回 HUD，入口未定位；撤回/回城仍仅单测。
- **新缺口**：误触任务星标 `204 GetTaskReward` → 客户端弹 `protoId: 204 errorCode: 1`（r930，图 268）。（**Round 84 更正**：204/205 handler 原本已存在，根因是旧档 `task_status=3` 且 `task_reward_status=0` 被误拒 `TASK_NOT_CLAIMABLE`；Round 84 已修并实机通过，见 §BC。）
- 116 项测试全绿；F3/G4/G5 ⚠️；图 268（新）、263（旧）。

## BB. Round 83（2026-12-28）F3：“部队加成”页签实机显示兵种名 + 五项加成（buffers(6)；自建百分比）

- 实现：`_battle_side_performance` 增 `buffers` → `BattleReportTeamPerformance.buffers(6)` = `BattleReportSoldierTypeBuffer{1:SoldierType, 2:BattleReportBufferInfo{1:BattleReportBuffType, 2:double value}[]}`；我方剑士(101) [0.05,0.02,0.03,0.02,0.05]、敌方枪兵(102) [0.02,0.01,0.02,0.01,0.03]。
- 实机 14:55:26 `846` → 先 `1471(604B)` 后 `847` → **图 269/r942 部队加成**：兵种 **剑士 vs 枪兵**；**武力攻击加成 +5.0%/+2.0%、谋略攻击 +2.0%/+1.0%、武力防御 +3.0%/+2.0%、谋略防御 +2.0%/+1.0%、生命加成 +5.0%/+3.0%**；无 Lua 报错；数据统计/技能详情无回归。
- 百分比格式：value×100（首轮 5.0→+500.0%，r940 图 270；改小数后正确）。
- **自建标注**：兵种名来自真实 SoldierType（101 剑士/102 枪兵）；五项数值为自建百分比（非官方战斗回放、非英雄真实属性加成），仅“队伍加成”组有数据；英雄/技能/装备加成组（property/buffInfo/armsBuffInfo/weapon）未下发；展开箭头未验。
- 单测 116 项全绿（断言更新）；F3/G5 仍 ⚠️；图 269–270。

## BC. Round 84（2026-12-28）204/205 任务领奖修复实机通过（旧档 rewardStatus=0 误拒）

- **根因**：204/205 handler 原本已存在（`game_logic.py`），但要求 `task_status==3 and task_reward_status==1`；实机误触任务星标 `CSHeader type=204 body=4 08badb06`（`{1:taskId=110010}`）→ `GetTaskReward rejected task=110010 status=3 reward=0` → 205 `TASK_NOT_CLAIMABLE` errorCode=1 → 客户端 `protoId: 204 errorCode: 1`（r930，图 268）。**更正 Round 82 的“204/205 未实现”表述**。
- **修复**：旧档迁移（`Player.__post_init__`：status=3 且 reward∉{1,2} → 1）；`_task_info` 归一 reward_status；204 受理 status=3/reward∈{0,1}，未完成/已领（reward=2）返回 205 errorCode=1 `TASK_NOT_CLAIMABLE`；发奖入账（资源 1..4 封顶、银币15+1000、钻石1+20）；`reward_status=2`；主线领奖推进下一章（旧章记录保留合并）；205 = `{1:taskId, 2:ItemArray{1:ItemInfo{1:101..104, 2:5000}×4, 2:time}}`；回 `[205(rewarded), 552(RootAttrNtf)]`；存档保存。
- **实机 15:01:28**：`204 seq=57` → `GetTaskReward task=110010 granted {...}` → `task chain advanced to chapter 2 (main task 210010)` → `205 (55B) note=rewarded` + `552 (6785B)` → 客户端 `PopupBox_GetItem2`“恭喜获得”木材/肉/石料/金矿各 **5000**（图 272/r952）；**无 `protoId: 204 errorCode: 1` 弹窗、无 Lua 报错**。
- **存档写回**：`chapter_id=2, main_task_id=210010, last_complete_main_task_id=110010`；`chapter_tasks=[210010,211000,212000,213000]`；`task_reward_status={'110010':2,'111000':0,'112000':0,'210010':1,...}`；资源 1..4 1387006→1392137 等（+5000 领奖 + 产出）；钻石 999999999→1000000019（+20）、银币 999999999→1000000999（+1000）。
- **客户端反馈**：确认弹窗（15:01:37 `Close stack UI, PopupBox_GetItem2`）后左侧任务面板推进为“第1章 重整旗鼓 (1/1)”（图 273/r953），顶栏余额更新。
- **防重复**：`reward_status['110010']=2`、旧章宝箱消失；单测第二次 204 → 仅 205 errorCode=1 `TASK_NOT_CLAIMABLE`、资源/货币不变。
- **重登保持**（15:01:59 force-stop → 15:02:55 r954）：`Login_C2S uid=7116277387`，面板“第1章 重整旗鼓”、余额 1000000019/1000000999、存档 chapter=2/210010/reward['110010']=2；15:02 后无 204/205 请求（图 274/r954）。
- **测试**：新增 `test_get_task_reward_204_claim_duplicate_and_persist` → **117 项全绿**；`analysis/task_reward_evidence.md`；图 271–274。
- **残留**：H1 仍 ⚠️（真实条件链未做，仍为每章首项默认可领的沙盒推进）；第 2 章（客户端“第1章 重整旗鼓”）面板显示章节奖励预览而非“点击领取奖励”宝箱，其领取入口/显示条件待后续核对；205 itemArray 只含资源道具 101–104，银币/钻石走 552 余额；H2/H3 未做。

## BD. Round 85（2026-12-28）D12：技能管理界面 refreshTime nil 修复（1743→1744）实机打开；升级弹窗反汇编定位；G4 回城/撤回入口边界声明

- **新发现/修复（1743→1744）**：主城底栏“技能”打开 `Menu_HeroSkillListN` 时 logcat 报 `HeroSkillData.lua.bytes:73: attempt to perform arithmetic on a nil value (local 'refreshTime')`（`Menu_HeroSkillListN.lua:196 OnCreate`，图 275/r964 为修复前）。根因：登录时客户端发 **1743 `SacredExchangeSkillOpenSkillId_C2S`**，服务端此前 generic-empty 回 1744 → 客户端 `heroSkillData.advanceSkillNetInfo` 缺 `resetTimestamp`/`skillInfo`，`CheckAdvanceSkillNetInfo` 里 `resetTimestamp - serverUTCTs` 报错。实现 1743→1744：`{2: repeated SacredExchangeSkillInfo skillInfo(空——圣物兑换技能活动未开放，自建边界), 3: int64 resetTimestamp = now+7d(自建)}`。实机 15:12:08 登录：`1743 seq=5` → `1744 (27 bytes) resetTimestamp=1799046728`；15:12:57 `Open stack UI, UIName: Menu_HeroSkillListN`，**无任何 Lua 报错**（图 276/r965）。
- **技能管理界面（修复后实机）**：已获得 14 技能（避芒击惰/恩泽庇护/毁灭的预示/军神赠礼/炼天之火/灵光乍现…）、类型/概率/可装配/简述列、搜索与筛选、右侧技能卡与描述、“查看”按钮（图 276/r965）。点“查看” → `Menu_HeroSkillDetail`（避芒击惰：类型/触发概率/目标/描述、满阶效果/10级效果、推荐英雄、“通过英雄招募获得”，图 277/r966）；技能详情“+” → `Popubox_HeroSkillStage`（阶段星、升级效果 5.75%→6.15%、升级需求 避芒击惰信物 1/1、进阶按钮；D4 升阶已 ✅，图 278/r967）。
- **D12 等级升级入口（仍 ⚠️）**：在 `PopupBox_HeroSkillLevelUp` 打开时抓 **mem11**（base 0x30b0c000000；脚本 `PopupBox_HeroSkillLevelUp` 57 protos）；技能管理/详情/升阶弹窗打开时抓 **mem12**（base 0x20f16000000，含 `Menu_HeroSkillListN` 80 protos、`Popubox_HeroSkillStage` 22 protos、`Menu_HeroSkillDetail` 38 protos、`Pan_HeroSkillItemL/S`）。静态结论：
  - `PopupBox_HeroSkillLevelUp.InitTeamplateBox`（0x30b18706500）：`m_BtnR` → `OnClickLevelUpBtn`；`OnClickLevelUpBtn`（0x30b18707780）：`enough` 否 → `JumpUtil.JumpHeroSkillResolve`；是 → 播 `Play_ui_hero_skill_upgrade` + `GetHeroSkillSlot` → `HeroUtil.CheckStrengThen(heroId, cb)` → cb 调 `allSkillItem[selctIndex]:OnLevelUpClick()`。
  - `HeroUtil.RequestHeroSkillLevelUp`（0x30b0ca51380 L194-249）：校验 `NewbieBuff NBT_OnekeyLvUpSkill`、`GetSkillNetInfo.level`、`GetHeroPrelvBySkillId`、`skillPoints`；随后 `OpenStrengThen` → `Net.RequestHeroSkillLevelUp`（HeroNet L87-95：`Req_HeroSkillLevelUp_A2S {heroId, skillId, consume}`，消息 250/251）。
  - `HeroSkillUtil.GetHeroSkillLevelUpCost`（L370-398）用 `GetHeroSkillQualityCfg(skillQuality).lvNeedSkillPoints` 差值；另有 `HeroNet.Req_HeroLvUpSkill_A2S {heroId, skillId, oneKeyLv}`（1024/1025 `HeroLvUpSkill`，服务端已实现+单测）。
  - `RefreshUI`（0x30b18706f00）：`m_BtnR:SetVisible(not <GetSkillLevelInMax(...) 返回/默认 true>)`；当前 `PopupBox_HeroSkillLevelUp`（r962）未见升级按钮/费用文本 → 条件未满足，`GetSkillLevelInMax`/`GetSkillStatus` 所需数据或字段仍待定位；`Menu_HeroSkillListN` 按钮仅 `m_BtnView`(查看)/`m_BtnLearning`/`m_BtnReplace`/`m_BtnReset`/`m_BtnRefresh`，无等级升级按钮；`Menu_HeroSkillDetail` 的“+”打开的是升阶（`Popubox_HeroSkillStage`，D4）。→ **D12 仍 ⚠️**（等级升级 UI 入口未通；后台 1024/1025 与单测保留）。
- **G4 回城/撤回入口边界（不再空转）**：R76–R85 多轮实机 + 静态核查结论：① 多选/操控 HUD（`Hud_Common_Army` `m_TogSelect`/`m_BtnRecall`，`m_BtnRecall` 可见性 0x48868ca2480 在 Outside 且非奇迹/阵营战；`OnClickBtnRecall` 不在 mem8–mem12 已加载脚本）；② 右侧部队列表 `HudCommon_RightPanelArmyList`/`HudCommon_OutsideRightPanel('armyList')` 实机未出现；③ WorldBtnConfig 16 个召回行（id 275 “全部回城” funType 3、id 206 “快速召回” funType 831 等）不在自队 `Float_ArmyOptionBtn` funType 集（R80）；④ 快捷键 F/F2 回城/多选在 Android 模拟器不启用（`GameKeyBoardMgr.InputKeyboardHanlder` 首行 `if not IsOpenKeyBoardInput() then return end`；R80 keyevent 34、R81 KEYCODE_M 均无反应）；⑤ `NFUE_TroopsRecall=140` 解锁不充分（R78）。→ **回城/撤回操作入口在 Android 模拟器/当前官方客户端不可达（外部限制）**；撤回/回城服务端（`hero_hunt.cancel_marches` + 1182 `EA_Return(7)/EA_Retreat(5)` → 1183+994 delete+1415+552、不结算/不杀怪）**仅单测**。G4 仍 ⚠️：回城动画、行军倒计时/“前往…”文案、CreateMarch2 982 其它 action、多路径点未做。
- **测试**：新增 `test_sacred_exchange_skill_open_1743_replies_reset_timestamp`（1743→1744、resetTimestamp≈now+7d、skillInfo 空）→ **118 项全绿**；图 275–278；`analysis/d11_evidence.md`（Round 85）、`analysis/g4_evidence.md` §17。

## BE. Round 86（2026-12-28）D13：升星/进阶面板 + 单步进阶 246 实机（腓力四世 3★→4★）；“属性点 +0/+20”来源定位；一键升星/升红 UI 仍未定位

- **实机 15:16–15:20**：英雄面板 `Menu_HeroListN` 选腓力四世（hero 16，星 3）→ 点星级“+”(1821,270) → `Menu_HeroUpStarN`（图 279/r972）：一~三阶金星、四阶选中、五阶白星；进阶效果“腓力四世属性点 **+20**”；进阶需求“腓力四世信物 **2/2**”。点“进阶”(1434,978) → `CSHeader type=246 body=4 08101004`（heroId=16, aimStar=4）→ 服务端 `HeroStarUp hero=16 star=3->4 item=19016 cost=2 left=0` → `247(21B)` + `552(6777B)` → 客户端 `PopupBox_HeroStageUpSuccess_UGUI`“**进阶成功**”（图 280/r973：属性点 **+0**、战力 7070）；存档 `star_level=4`、`items['19016'] 2→0`、`attr_point` 30 不变；点屏继续后回进阶面板（五阶选中，提示“请先进阶到四阶”，图 281/r974，面板未随 552 刷新）。
- **“属性点 +0/+20”差异（mem13，base 0x20f16000000）**：成功弹窗 `InitUIWithParam{_starClassLvOld=oldLv,_starClassLvNew=newLv}`；`RefreshUI` 的 +N 取 `GetStarCfgDataByKey(_starClassLvOld).giveAttrPoint`（旧阶=3→0）；调用方 `Menu_HeroUpStarN` 传 `{newLv=selectIndex, oldLv=starLevel}`；进阶预览取 `GetStarCfgDataByKey(selectIndex).giveAttrPoint`（目标阶=4→+20）。→ 同一进阶显示 +0 与 +20 是客户端旧/新阶配置取值差异，**非服务端字段缺失**；服务端 246 不改 `attr_point`。官方是否在升星时发放属性点（预览称 +20）属未解密 HeroStar 配置，待核对，暂不臆造数值。
- **D13 其余入口**：一键升星 490（`HeroOneKeyStarUp`/`Req_HeroOneKeyStarUp_A2S`）在已加载 UI 脚本中无调用；`Menu_HeroListN.m_BtnStar`→`OnClickStarBtn` 打开的是 `Menu_HeroUpStarN`，按钮仅 进阶/详情/前往/信物来源 等，无一键升星/升红按钮 → 490 入口未定位（仅单测）；升红 1031（`Req_HeroSurmount_A2S`）UI 未实机；合成 244 未实机。
- 无代码改动；118 项测试保持全绿；图 279–281；`analysis/d13_star_up_evidence.md`。

## BF. Round 87（2026-12-28）D12 继续收尾（负结果+脚本级证据）；D13 满星“已进阶”；新发现 传奇殿堂/英杰/传说信物兑换入口实机可开（D18）

- **D12（仍 ⚠️）**：曹操技能弹窗切到 1 号技能“天下归心”（固有技能）：详情显示“技能等级 1 / 类型 被动 / 触发概率 100% / 描述 16.10% ▶ 17.20%”，仍无升级按钮与费用（图 282/r981）；艳后（10 级 2★）打开同一弹窗同样无按钮（图 283/r982）→ 非个别英雄问题。脚本级证据（mem11 `PopupBox_HeroSkillLevelUp` RefreshUI 0x30b18706f00）：`m_BtnR:SetVisible(not A21)`、`m_LabNumAfter:SetVisible(not A21)`、`m_PanHint:SetVisible(A21)`；`A21 := HeroDataCtrl:GetSkillLevelInMax(...)`；技能网数据 `R14 = HeroTeamUtil.GetHeroSkillNetDataByTeamType(skillId, teamType, R5, heroData)`（默认分支 `HeroDataCtrl:GetHeroSkillNetData(heroData, skillId)`）；`GetSkillLevelInMax`（`HeroSkillData.lua` L1187-1267）返回 `equipSkillIndex`/`tuPoIndex` 或 nil（与 `HTET_SkillUnlock` 天赋/槽位等级相关）；当前 `A21` 为真 → 按钮/费用隐藏。`OnClickLevelUpBtn`/`RequestHeroSkillLevelUp`/`Req_HeroSkillLevelUp_A2S`(250/251) 与 1024/1025 服务端实现均在；**1024/1025 仍未实机**，条件细节待打通。
- **D13（仍 ⚠️）**：满星曹操（5★）星标区/“满阶”→ `Menu_HeroUpStarN`：五阶全金、五阶选中、“曹操属性点 +0”、底部“**已进阶**”（图 284/r983）→ 进阶面板内无升红/突破/一键升星按钮；490 仅 net 绑定（`Req_HeroOneKeyStarUp_A2S`），1031/244 UI 仍未通。
- **新发现 D18（⚠️，入口与静态展示可开、玩法未通）**：英雄面板左上“传奇殿堂” → `Menu_AdvancedSkillHallofLegends`（15:23:50，无 Lua 报错，图 285/r984）：传奇战技（空，图 286/r985）/ 传奇战将（女帝、陆逊、亚历山大…5★“英杰”卡，“英杰状态未激活”，右上招募券 0，提示“获取招募券，招募英雄并激活传奇英杰状态”，右下“招募券兑换”）/ 神策战技（空，图 287/r987）；点“招募券兑换”→ `PopupBox_AdvancedHeroExchange`（15:24:37，图 288/r989）：兑换数量 1、传说信物 **0/8**、兑换获得 **传奇英杰招募券×1 + 英雄重置券×1**、奖池预览。切页签/开弹窗服务端无对应请求（仅 1743、727 点击上报）→ 数据为客户端默认/配置，服务端**未实现**传奇殿堂/英杰/招募券/传说信物与兑换协议 → 记 ⚠️，列为下一批候选。
- 无代码改动；118 项测试全绿；`analysis/legend_hall_evidence.md`；图 282–288。

## BG. Round 88（2026-12-28）修复 246 进阶后面板刷新与信物数量（552 先于 247 + item_is_cleared）；属性点 +0/+20 差异保留

- **根因**：① 246 成功此前回复 `[247, 552]`，客户端在 247 回调里立刻 `OnClickSelect→RefreshUI`，此时星级仍是旧值（进阶成功后回面板仍提示“请先进阶到四阶”、五阶选中越界）；② `itemInfo.item` 被客户端 `UserAttrMerger` 按 id 增量合并、保留旧条目，已消耗信物（19016/19004）从 552 列表消失但客户端仍显示旧数量（`_city_queue_info` 早有 `*_is_cleared` 处理，`_item_info` 遗漏）。
- **修复**：`game_logic` 246 成功回复顺序改为 **`[552 RootAttrNtf, 247]`**；`player_data._item_info` 在道具列表前加 **`item_is_cleared(4001)=true`**（全量同步先清缓存再写当前道具）。
- **客户端核实（mem13 `Menu_HeroUpStarN`）**：`OnClickUpgrade`（0x20f17dce100）按 `owned = GetPackDataNumByID(sacredObjectId)+commonSacredObjectNum` 与 `need = GetStarCfgDataByKey(selectIndex,heroId).needHeroSacredObjectCnt` 比较，不足则 `getPath:ShowView(83)` 并 return（不发 246）；`OnClickSelect`（0x20f17dce300）`Math.Clamp(…, GetHeroMaxStar(heroId))` → `RefreshUI`。
- **实机 15:31–15:34（重启服务端/客户端）**：选艳后（2★）→ `Menu_HeroUpStarN`（图 289/r1001：三阶选中、需求 艳后信物 1/1）→ 15:32:05 点进阶 → `246 body 08041003` → `HeroStarUp hero=4 star=2->3 item=19004 cost=1 left=0` → **552 (6773B) → 247 (21B)** → 成功弹窗“进阶成功”（图 290/r1002：属性点 +0、战力 3570）→ 关闭后回面板（图 291/r1003）：**一~三阶金星、四阶选中（+20 预览）、需求“艳后信物 0/2”红色刷新、无“请先进阶到四阶”**；0/2 点进阶 → 客户端 `PopupBox_ItemGetWay`“进阶需要的信物不足…前往点将台【招募】获得”（图 292/r1004；无 246、无错误框）；重登（15:34:06 图 293/r1005）保持 3★、0/2。
- **测试**：新增 `test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache` + 更新 `test_hero_items_starup_stageup` → **119 项全绿**。
- **未解决差异（保留）**：成功弹窗“属性点 +0” vs 预览“+20”仍在（客户端成功弹窗按旧阶配置 `giveAttrPoint`、预览按目标阶；服务端 246 不改 `attr_point`；官方是否升星发属性点待未解密 HeroStar 配置/抓包确认，本轮未改数值）。D13 490/1031/244 未通；D12 1024/1025 未实机；G4 撤回仅单测/模拟器边界。

## BH. Round 89（2026-12-28）D18：传奇殿堂「招募券兑换」1804/1805 实现并实机通过（8 传说信物 → 传奇英杰招募券+英雄重置券）

- **定位（mem14，base 0x402ae000000）**：`Menu_AdvancedSkillHallofLegends`/`PopupBox_AdvancedHeroExchange`/`PopupBox_AdvancedExchangeConsume`/`ListItem_AdvancedSkillHallofLegends1`；「+」→ `PopupBox_AdvancedExchangeConsume` 只列满阶英雄信物；「兑换」→ 确认框 → `RequestSacredExchangeCollectorHero`。`SacredExchangeSkillData.pbin`/`SacredExchangeSkillOpenData.pbin` 仅 56B（空表）→ 传奇战技/神策战技为空（非服务端缺口）。道具配置：2055=传奇英杰招募券、2056=英雄重置券、2057=英杰无损重置券；英雄信物 subType=英雄 id（19014→14 孙武、19018→18 曹操、19016→16 腓力四世、19004→4 艳后）。
- **协议**：1804 `SacredExchangeCollectorHero_C2S {1: repeated SacredExchangeConsumeItemInfo{2: repeated ConsumeItemElem{1:itemId,2:itemNum,3:itemType,4:lockAfterExchange}}}`；1805 `{1: ItemArray itemList}`。实机 1804 体：`0a14 1208 1007 08c69401 1801 1208 1001 08ca9401 1801`（elems 19014×7、19018×1，type=1）。**自建口径**：8 个满阶英雄信物（传说信物）= 1 次兑换 → 传奇英杰招募券×1 + 英雄重置券×1（依据客户端弹窗显示“传说信物 8”与“兑换获得 1/1”及确认框文案）。
- **实现**：`game_logic` 1804→1805：识别真实信物道具 id（兼容 type 1/3 传英雄 id），校验满阶（`HERO_STAR_MAX=5`）/总数 8 倍数/数量/非空，扣信物、发券、回 `[552, 1805]`、存档。
- **实机 15:41:35**（沙箱注入 `items['19014'] +5`，使孙武信物 7 + 曹操信物 1 = 8；已如实标注）：`1804 seq=65 body=22` → `SacredExchangeCollectorHero consumed={19014:7, 19018:1} times=1 granted=[{2055:1},{2056:1}]` → `552 (6771B)` → `1805 (37B)` → 客户端「恭喜获得」传奇英杰招募券×1+英雄重置券×1（图 297/r1024）；回传奇殿堂招募券 0→1（图 298/r1025）；存档 19014/19018 归 0、2055=1、2056=1；重登（15:43:12 图 299/r1026）保持；全程无 Lua 报错。
- **测试**：新增 `test_sacred_exchange_collector_hero_1804_consumes_legendary_shards`（正例/非满阶/非 8 倍数/不足/空/重载）→ **120 项全绿**；图 294–299、`analysis/legend_hall_exchange_evidence.md`。
- **残留（D18 仍 ⚠️）**：英杰状态激活（需 `isCollectorHero=true` 收藏英雄；CollectorHero/HeroConfig 未解密）；「前往招募」/传奇英杰招募；传奇战技/神策战技客户端配置为空。

## BI. Round 90（2026-12-28）D12：补发 `equipHero(6)` 后升级按钮仍隐藏（负结果）；`GetSkillLevelInMax` 条件仍未满足

- **改动**：`player_data._skill_equip_heroes` + `_hero_entry`（`proto_Hero.skill(7)`）与 `_hero_info`（`heroInfo.skill(13)`）补发 **`proto_HeroSkill.equipHero(6)`**（装备该技能的英雄 id 列表）：200065→[18] 曹操、200016→[14] 孙武、200008→[18]、200064/200060→[16] 腓力四世等。客户端 `HeroDataCtrl.GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`。
- **实机 15:46**（重启服务端/客户端，默认配置）：英雄面板→曹操→技能弹窗 `PopupBox_HeroSkillLevelUp`（图 300/r1030）：仍只有 对酒当歌/天下归心/+/锁、怒气消耗 400.0、描述；**无升级按钮/费用**；无 Lua 报错。→ `equipHero` 不是唯一缺失条件。
- **已排除**：技能点 290 正常显示（heroInfo.skillPoints(8)）；固有技能 天下归心 显示 技能等级 1 与下一级 16.10%▶17.20%（R87 图 282）；曹操（5★30 级）与艳后（2★→3★ 10 级）均无按钮。
- **仍待定位**：`RefreshUI` 的 `A21 := HeroDataCtrl:GetSkillLevelInMax(...)`（实现涉及 `GetHeroSkillNetDataBySlotId(inherentIndex)`、`GetHeroTalentFirstOnType(HTET_SkillUnlock)`、`GetTalantActive`、`GetCombatHeroSkillConfById(...).skillQuality`，返回 `equipSkillIndex`/`tuPoIndex` 或 nil）；`GetSkillStatus`；候选数据 `proto_Hero.heroSkillSlot(21)`、`proto_HeroSkill.category(5)`。`OnClickLevelUpBtn`/`HeroUtil.RequestHeroSkillLevelUp`/`Req_HeroSkillLevelUp_A2S`(250/251) 与 1024/1025 服务端实现+单测均在；**1024/1025 仍未实机**。
- **测试**：新增 `test_hero_skill_equip_hero_field_sent` → **121 项全绿**；证据 `analysis/d12_skill_upgrade_evidence.md`；图 300。
- 其余未变：D18 招募券兑换（R89 实机 ✅，英杰激活/前往招募未做，D18 ⚠️）；+0/+20 差异保留；D13 490/1031/244 未通；G4 撤回仅单测/模拟器边界；F3 仅队伍加成自建；D7/D8c/H 未做。

## BJ. Round 91（2026-12-28）D12/D13/D18 入口排查（负结果+新线索，无代码改动）

- **D12（仍 ⚠️）**：`HeroDataCtrl.GetHeroSkillSlot(heroId, index)`（0x402b0e4a080 L3166-3191）：先按配置 `GetHeroSKillSlotId(cfg, generaIndex/inherentIndex)` 匹配 主将/固有 槽位；其余槽位遍历 `heroData.heroSkillSlot(21)`（repeated int32）匹配。服务端未下发 `heroSkillSlot(21)`（现有英雄仅 2 技能=主将+固有，与配置一致，暂未改）。`equipHero(6)` 已补发仍不显示升级按钮；`m_BtnR` 隐藏原因仍待定位（`R14 = GetHeroSkillNetDataByTeamType(...)` 是否为 nil，或 `A21:=GetSkillLevelInMax(...)` 为真）。1024/1025 未实机。证据追加 `analysis/d12_skill_upgrade_evidence.md` §7。
- **D13（仍 ⚠️）**：曹操英雄面板右上两个圆形图标：(1753,161) 点击显示「兵种专精 - 剑士、弓兵」说明 tooltip（图 302/r1041，说明“队伍中英雄的兵种专精与带领兵种相同时按人数获得全属性加成 5%/10%/15%”）；(1837,161) 无新 UI。→ 均非升红/一键升星入口；490/1031/244 入口仍未找到。
- **D18（⚠️）**：传奇殿堂-传奇战将点「前往招募」(1646,974) → `Menu_HeroLotteryMain_UGUI`（图 303/r1044）：常规点将台「英雄招募」（万里江山/问鼎卡包/割据卡包/群雄卡包/新人特选/潜龙出渊/普通招募/快速招募/复刻日历），未见解锁的专属“传奇英杰”池；招募券(2055) 在背包计数 1。英杰激活仍需 `isCollectorHero=true` 收藏英雄（CollectorHero/HeroConfig 未解密，未伪造）。证据追加 `analysis/legend_hall_exchange_evidence.md` §5。
- **观察**：`Menu_HeroSkillListN` 带英雄上下文（图 301/r1040）：可装配 0/1 / 已装配（避芒击惰·曹操）、查看推荐阵容、详情——数据刷新正常。
- 无代码改动；**121 项测试保持全绿**；图 301–303。

## BK. Round 92（2026-12-28）D12 最后一轮聚焦定位 + 边界结论（无代码改动）

- **实验**：停服后在存档把候选技能 200067（TextClient TE_10780067=天下归心）加入 曹操(18) `heroes[].skills` 与 `p.skills`（→[200065, 200008, 200067]）；重启服务端/客户端后打开曹操技能弹窗（图 304/r1050）：仍无升级按钮/费用、无 Lua 报错；实验后已回退（hero18 skills=[200065, 200008]、p.skills 14 条）并重启恢复。
- **已核对输入**：`HeroDataCtrl.GetHeroSkillSlot(heroId, index)`（0x402b0e4a080）按配置 `GetHeroSKillSlotId(cfg, generaIndex/inherentIndex)` 取主将/固有槽位、其余遍历 `heroData.heroSkillSlot(21)`；`GetSkillNetInfo`（0x402b0e4b680）读 `skill.equipHero`（R90 已补发仍不足）；ResKeywords 中 `HeroSkillCategory`：HSC_Unknown=0、HSC_InherentSkill=1（固有）、HSC_GeneralSkill=2（主将）、HSC_EquipSkill=3（装配）、HSC_TalentTraitSkill=4…；`GetSkillStatus` 为弹窗自身方法（RefreshUI 开头调用）。
- **边界结论（D12 保持 ⚠️）**：服务端 1024/1025 `HeroLvUpSkill`（1→2 级扣 10 技能点+5000 铜钱）与 250/251 `HeroSkillLevelUp` 已实现+单测；客户端脚本存在升级按钮 `m_BtnR`→`OnClickLevelUpBtn`→`HeroUtil.CheckStrengThen`→`Pan_HeroSkill:OnLevelUpClick`→`HeroUtil.RequestHeroSkillLevelUp`→`Req_HeroSkillLevelUp_A2S`。在当前存档数据下 `m_BtnR` 始终隐藏（`RefreshUI` 的 `A21:=GetSkillLevelInMax(...)` 条件未满足或 `R14` 技能网数据为 nil），**根因未明；1024/1025 未实机；不宣称技能升级已完成**。后续不在本项空转，转 H3/H4 等可实机功能；若取得官方技能数据/抓包再复核。
- 无代码改动；**121 项测试保持全绿**；证据追加 `analysis/d12_skill_upgrade_evidence.md` §8；图 304。

## BL. Round 93（2026-12-28）H3/H4 入口勘查：活动中心/新君专属打开空白；新缺口 ShortInfo 回调 nil（1445/1446）

- **活动中心**：主城顶部「活动」(1590,124) → `Menu_EventNew`（15:55:00，图 305/r1060）：标题“活动中心”、右上 9999M/腾讯客服、左侧竖线/底部箭头，**无任何活动条目**；无 Lua 报错；服务端无请求 → 活动数据未下发（活动系统数据驱动；私服仅热更过 HeroRecruitGeneralPool 1379）。
- **新君专属**：顶部「新君专属」(1731,124) → `PopupBox_EventList_UGUI`（15:55:35，图 306/r1062）：同样空白，无报错、无请求。
- **势力**：顶部「势力」(180,28) → `Menu_PowerValueDetail`（15:55:14，势力详情，正常打开，非里程碑入口）。
- **新缺口 H10（ShortInfo）**：主城左下卷轴 (84,933) → `PopupBox_Video`（15:55:53）；客户端报 `./Data/ShortInfo/PlayerAndAllianceShortInfoMgr.lua.bytes:126: attempt to index a nil value`（`requestNetCallback`）；同时服务端对 `1445` 两次回 generic-empty `1446`（seq 79/80，body 6，图 307/r1063）。`apk_net_pb` 中未见 ShortInfo 消息定义 → 需在弹窗打开时新 dump 反汇编 `PlayerAndAllianceShortInfoMgr` 补字段。
- **H3 里程碑**：主城顶部（势力/活动/新君专属/尊享/商城）均未找到里程碑入口，仍待定位（任务/活动等面板未含）。
- 结论：H4 记 ❌（入口可开、无活动数据，不伪造）；H10 新增 ❌；H3 仍 ⚠️（入口未知）；无代码改动，**121 项测试保持全绿**；证据 `analysis/event_center_recon.md`；图 305–307。
