> **当前状态（R141/R142 更新）**：官方英杰池=story-65535 `HeroRecruitGeneralPool_replace` row 500「传奇英杰」（type=8、2055 券 1/5、featured 26 赵云、57 英杰 1–56+154）；R141 已并入 1379 热更、服务端 `YINGJIE_POOL_ID=500`、删除自建 700；R142 已服务端强制每日上限 200。以下 R98–R101 段落为历史记录（“自建 700”方案已废弃），保留以便溯源。

# D18 传奇殿堂 / 传奇英杰激活 / 英杰招募 调研证据 — Round 98（2026-12-28）

## 1. 本轮目标
D18 剩余项：英杰状态激活、传奇英杰招募（使用 2055 传奇英杰招募券）。要求真实协议+数据+实机画面，不用假按钮/占位。

## 2. 关键定位（mem14 base 0x402ae000000，传奇殿堂/点将台打开时 dump）
- **英杰状态字段**：`Module/Hero/HeroDataCtrl.lua` L2438 `GetHeroIsCollector` → `self.collectorData:GetHeroIsCollector(heroId)`；`HeroCollectorData.lua` L33-40 读 `mgr.hero.Data:GetHeroDataById(heroId).isCollectorHero`。协议 `proto_Hero.isCollectorHero` = **field 34 (bool)**（`analysis/apk_net_pb/attr_combine.pb`）。
- `HeroLotteryDataCtrl.lua` L266-289：`cacheAdvanceState[heroId].isCollect = hero.isCollectorHero`（`HeroRecruitPoolType.HRPT_YingJieRecruit` 分支）。
- `Menu_AdvancedSkillHallofLegends.lua` L778-803/L806-932：卡片列表由 `mgr.cfg:GetCollectorHeroConfData` + `GetHeroConfigDataById` 构建；激活态读 `hero.Data:GetAdvanceHeroActiveState`、`HeroUtil.GetHeroIsLegendaryByHeroId`、`GetHeroActiveLegendary`。
- 「前往招募」`OnClickLotteryBtn`（0x402b5724c80 L364-367）→ `mgr.hero:OpenHeroMainLotter(HeroRecruitPoolType.HRPT_YingJieRecruit=8)`（ResKeywords：HRPT_None0/Base1/Advanced2/SeasonCardPackage3/TimeLimitRecruit4/RookieRecruit5/SkillRecruit6/NewbieActivity7/**YingJieRecruit8**）。
- 点将台 `Menu_HeroLotteryMain_UGUI.SelectType(poolType)`（0x402b0e7eb00 L825-835）：遍历 `allCfg`，找 `cfg.poolType == poolType` → OnSelectType；无匹配则回退 `OnSelectType(1)`（普通池）。
- 点将台开页 `HeroLotteryMgr.GetTimeLotteryInfo`（0x402b0dfd880 L546-562）对 1288 field1 每个 pool：`GetHeroRecruitGeneralPoolById(id)` 后 `Data:CfgCheck(cfg)` + `CfgMutexCheck`；`CfgCheck`（HeroLotteryDataCtrl 0x402b0e40300 L410-477）校验 poolType/coinCost/name/tagAtlas/**sceneId、scenePathId（scenePathId % 10 == sceneId）**/wish*/posterId/sort，失败调用 `zongheLog.Error('lotteryCfg <id> ...')` 并返回 false。
- 传奇殿堂卡片点击 → `PopupBox_AdvancedHeroPalace`（英杰详情：陆逊 焚猷刀、自由分配属性点 +10、自身造成伤害和治疗 +3.0%、我军受到伤害降低 +1.0%；底部“未激活”，提示“点将台使用英杰招募券，概率获得英雄并激活英杰秘宝”）。
- 传奇战将卡池实机枚举（横向滚动 r1131/r1137–r1141）：女帝(15)、陆逊(154)、亚历山大(22)、汉尼拔(23)、兰陵王(27)、列奥尼达(13)、孙武(14)、孙尚香(40)、萨拉丁(12)、查士丁尼(10)、秦叔宝(30)、凯撒(3)、虞姬(28)、赵云(26)、亨利(6)、贞德(1)、尉迟恭(31)、花木兰(9)、艳后(4)、影武者(2)（至少 20 位，均显示“英杰状态未激活”；右上招募券 1=2055 存量）。

## 3. 实机验证（16:41–16:54）
- 16:41:52 传奇殿堂（r1131/图 321）：女帝/陆逊/亚历山大… 全部“英杰状态未激活”，右上招募券 **1**（R89 兑换所得）；点击陆逊 → `PopupBox_AdvancedHeroPalace`（r1135/图 322）。
- 16:42:04 点「前往招募」→ `Menu_HeroLotteryMain_UGUI`；仅发 1287→1288（301B）+ 682；页面回退普通点将台（万里江山/问鼎/割据/群雄/新人特选/潜龙出渊…，r1132；R98 再次复验 r1150/图 324），**没有英杰池**。
- **isCollectorHero 字段验证（沙箱注入）**：停服在存档为孙武(14)、兰陵王(27) 写入 `is_collector_hero=true`，`_hero_entry` 下发 field34；16:45 重登打开传奇殿堂并滑到第二屏（r1142/图 323）：**兰陵王卡片的“英杰状态未激活”锁定条消失**，同屏汉尼拔/列奥尼达仍显示未激活；证明 field34 → 卡片激活态映射成立。验证后已清除注入标志并恢复存档（r1153/图 325 回到全部未激活；招募券仍 1）。
- **自建英杰池尝试（已回退，不保留；历史 R98；R141 已改官方 500）**：
  - 用 `analysis/patch_s1004_pool_yingjie.py` 向 story-1004 `HeroRecruitGeneralPool_replace.pbin` 追加自建行 700（type=8、cost {3:1,4:5,5:2055}、name 英杰招募、field16=15、group 1052，模板取自 600）；
  - 服务端加 `YINGJIE_POOL_ID=700`、1288/1481 含 700（1288 301→314B）、单抽 1 券/五连 5 券、优先招募未拥有传奇英杰并置 isCollectorHero+10 属性点；单测曾 129 项全绿；
  - 实机需第三次启动才加载热更表（前两次 1379 写入 overlay 在启动之后）；第三次启动打开点将台后客户端报 **`[zonghe] - lotteryCfg 700 sceneId Error`**（r1151 流程）→ CfgCheck 因 700 缺少 sceneId/scenePathId 等辅助配置返回 false，池仍回退普通池。未找到 700 对应 scene/poster 辅助表映射（`HeroRecruitSceneNameData`/`HeroRecruitPosterData`/`HeroRecruitGeneralConfig` 未能按池 id 对应）。
  - 按验收口径**回退**：恢复 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（118 行，无 700）、恢复 `server/hero_recruit.py`；重登两次后 r1153 正常、logcat 无 `lotteryCfg 700 sceneId` 报错。
- 附带实机（普通抽，不触发 1812）：16:52:33 万里江山单抽：`492` → 消耗 39002×1（9999→9998）、获得技能点 +10、技能卡“攻城战术”（`PopupBox_HeroLotteryShowReward`，r1152）；全程**未**出现 `1812 ActiveCollectorHero` 请求 → 普通招募不触发英杰激活。

## 4. 本轮保留的代码（D18 部分进展）
- `server/player_data.py`：`_hero_entry` 在 `is_collector_hero=True` 时写 `proto_Hero.isCollectorHero(34)`；新增 `activate_collector_hero(p, hero_id)`（仅已拥有英雄；置 flag；首次 +10 `attr_point`；幂等；`HERO_NOT_FOUND`）。
- `server/game_logic.py`：`t == 1812`（`ActiveCollectorHero_C2S {1:heroId}`）→ 成功回 `[552 RootAttrNtf, 1813]`（note=`active-collector-hero:activated|already-active`），失败回 `1813 error_code=1`；存档保存。
- 自动化：`test_active_collector_hero_1812_sets_flag_attr_and_persists`、`test_hero_entry_serializes_collector_flag_only_when_true` → **129 项全绿**。

## 5. 如实状态 / 残留
- **D18 仍未闭环（⚠️）**：本次为调研 + 数据/协议就绪；`ActiveCollectorHero 1812/1813` **仅单测**，客户端触发点未定位（未在普通抽/传奇殿堂/前往招募观察到 1812；推测在英杰池抽中英雄后的英杰视频/弹窗流程）。
- 传奇英杰招募未通：前往招募仍回退普通点将台；自建 type=8 池被客户端 CfgCheck `sceneId` 拦截，需要补齐该池在场景/海报等辅助表的配置（或解密官方 CollectorHeroConfData / 找到官方英杰池 id 与配置）后才能继续；不保留报错配置。**（R141 更正：官方 type=8 池在 story-65535 replace 表 row 500「传奇英杰」；story-1004 表无该行；R141 已把官方 500 行并入 1379 热更并单抽实机，见 `analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md`）**
- 英杰秘宝仅实现“自由分配属性点 +10”；伤害/治疗 +3%、受伤 -1% 未接入战斗公式。
- 本轮曾做沙箱注入验证（14/27 写 is_collector_hero），已清除；最终存档 heroes 无 is_collector_hero 字段。普通单抽消耗 39002×1、技能点 +10、技能卡“攻城战术”为真实操作结果。
- 截图：321（r1131 传奇殿堂/券1/未激活）、322（r1135 英杰详情）、323（r1142 沙箱激活后兰陵王去锁）、324（r1150 前往招募回退普通池）、325（r1153 回退后干净状态）。

## 6. Round 99（2026-12-28）：英杰招募池打通 + 女帝实机招募/激活（D18 核心闭环）

### 6.1 关键修复：CfgCheck 的 sceneId 由 field16（英雄 id）关联
- R98 自建行 700 的 `field16=15`（女帝）→ 客户端 `CfgCheck` 报 `[zonghe] - lotteryCfg 700 sceneId Error`；
- 改为沿用 600 的 `field16=52`（对应的 scene/poster 辅助配置存在）后，客户端 **CfgCheck 通过**，点将台不再报错；
- 实机 16:56–16:58：`前往招募` 打开 `Menu_HeroLotteryMain_UGUI` 并**自动选中「英杰招募」池**（r1160/r1161，图 326）：左侧列表首项「英杰招募 活动 可招募 1」，底部按钮「英杰招募」（2055 券 ×1），顶部招募券 1；1288 为 315B；logcat 无 `lotteryCfg 700`/`sceneId` 错误。
- 自建池配置（`analysis/patch_s1004_pool_yingjie.py`，写入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`，随登录 1379 热更下发；新表需**第二次启动**加载）：
  - id=700、type=8(`HRPT_YingJieRecruit`)、cost `{3:1, 4:5, 5:2055}`、name=英杰招募、desc 自建说明、field15=501、field16=52（沿用 600，解决 sceneId 校验）、group=1052、其余 poster/规则字段沿用 600；
  - 服务端 `hero_recruit.YINGJIE_POOL_ID=700`、`YINGJIE_TICKET_ITEM=2055`、`YINGJIE_HERO_IDS`（20 位实机枚举）；`DISPLAY_POOL_IDS` 含 700；`POOL_GROUP[700]=1015`（featured=女帝 15，服务端预览/抽卡用）、`POOL_COST_CFG[700]={item:2055,single:1,five:5}`；
  - 抽取 `_draw_yingjie`：**优先招募未拥有的传奇英杰（按 YINGJIE_HERO_IDS 顺序；实际首位即女帝 15）**；新英雄置 `star_level=5`、`is_collector_hero=True`、`attr_point += 10`（`_activate_collector`）；已全拥有则转信物并激活；
  - 券不足校验：单抽需 1 券、五连需 5 券，不足回 `493 error_code=1 ITEM_NOT_ENOUGH`，不抽卡/不扣券；`game_logic` 对 `info["error"]` 直接回错误 493。

### 6.2 实机全流程（16:58:22，默认配置）
- 点 `英杰招募` 单抽（底部按钮 ~950,930）：
  - `492 body=29 08bc0538001808200148004001500010012a04080210022a0408031002`（pool=700、recruitType=1、券支付）；
  - 服务端：`RecruitHero pool=700 x1 free=False spentItem={'item_id': 2055, 'amount': 1}`；
  - `S2C 493 (41 bytes)`（`0a0e...08f707...`，英雄卡 1015=女帝）+ `S2C 552 (7181 bytes)` RootAttrNtf（含新英雄与 field34）；
  - 客户端：`PopupBox_NewHeroN` + `Menu_HeroLotteryVideo`（英杰视频，r1162）→ 16:58:46 关闭 `PopupBox_NewHeroN`；
  - **r1163（图 327）**：英杰立绘界面显示「**获得英雄女帝**」「**女帝已激活传奇英杰状态**」，右下“英杰 ★★★★★”；顶部“跳过全部”。
  - 16:58:49 返回 `Menu_HeroLotteryMain_UGUI`（r1164，图 328）：左侧「英杰招募 可招募 0」、顶部招募券 **0**、底部按钮仍在（券 1 为单价）。
- **传奇殿堂（16:59:14，r1166，图 329）**：女帝卡片**无“英杰状态未激活”锁定条、星级为红色 ★★★★★**；陆逊/亚历山大仍显示锁定条 + 金色 ★★★★★；右上招募券 0；底部仅“招募券兑换”（无前往招募入口，因券 0）。
- **重登保持（16:59:32 重新登录 → 16:59:48，r1167，图 330）**：女帝仍激活（无锁、红星），陆逊/亚历山大仍锁定，招募券 0。
- 存档：`heroes` 含 `{id:15, level:1, star_level:5, attr_point:10, is_collector_hero:true}`；`items` 无 2055（已消耗）；`skill_points=310`（R98/R99 各 +10）；logcat 无新增错误（仅既有 TowerOfBabel / CityFlagCtrl）。
- 备注：全程**未出现 1812 ActiveCollectorHero 请求**；激活由服务端在 492 发奖时写入 `is_collector_hero` 并经 552 下发 field34 完成；`1812/1813` 协议保留（仅单测，客户端触发点仍未定位）。`492` 后客户端也未再发 1287/1288，说明 1288 已在选池时加载。

### 6.3 测试（131 项全绿）
- 新增/恢复 `test_yingjie_pool_700_recruit_uses_ticket_and_activates_collector`（492 单抽 → 493+552、1015 女帝卡、2055 0、hero15 flag/5★/attr 10、552 field34=1、1288/1481 含 700、1337 预览含 2000015）、`test_yingjie_pool_rejects_without_enough_tickets`（0 券/1 券五连拒绝且不抽不扣不激活）；
- 既有抽卡测试数量断言更新：1288 field1 19→20、extroInfo 24→25、recruitLimit 24→25、POOL_COST_CFG 24→25；通用 25 池循环跳过 700（由上述专门测试覆盖）。

### 6.4 边界 / 残留（如实）
- **英杰池为自建（R141 已改官方 500）**：原 id=700、type=8 行、单抽 1 券/五连 5 券、优先未拥有顺序、四类“英杰秘宝”仅实现 +10 自由属性点；官方英杰池 id、概率、保底、奖励与美术当时未知——**R141 已从 story-65535 表取到官方池 500（id/type=8/名称传奇英杰/cost 2055 1·5/featured 26 赵云/上限 200/57 英杰名单）并实机单抽（陆逊 154 激活英杰）；概率/保底/优先顺序仍自建 ⚠️**。
- 池背景/海报沿用 600（万里江山）的 field16=52 资源（画面为 600 的立绘/场景）；文案为自建说明（图 326 顶部）。
- 只实机验证了**单抽**（1 券）；**五连（5 券）未实机**（当前存档已无 2055；可由 1804 兑换或后续注入再验）。
- 传奇战技/神策战技页签仍为空（客户端配置为空）；英杰秘宝伤害/治疗 +3%、受伤 -1% 未接入战斗公式。
- 1812/1813 无 UI 触发点（仅单测）；本次激活不依赖 1812。
- 测试消耗 2055×1（真实持有，R89 兑换所得）；当前存档女帝已激活。

## 7. Round 101（2026-12-28）：状态口径纠正 + 五连/1812 边界核实

### 7.1 状态口径（按 D8 拆分）
- **D18a 传说信物兑换（1804/1805）**：✅ — R89 实机（8 传说信物→2055×1+2056×1，图 297–299），规则来自客户端 SacredExchange 配置；测试资源为沙箱注入（已标注）。
- **D18b 传奇英杰招募/激活**：**功能实机 ✅ / 官方等价 ⚠️** — **（历史 R99–R101；R141 已改官方 500）** 自建英杰池 700：id/type=8 行、`field16=52` 复用 600 的 scene/poster 辅助配置与美术（万里江山立绘/背景）、优先未拥有顺序、单抽 1 券/五连 5 券、激活 +10 属性点等均为**自建规则**；官方 story-1004 表无 type=8 池（**R141 更正**：官方池在 story-65535 表 row 500「传奇英杰」，R141 已并入热更并实机；概率/保底/优先顺序仍自建 ⚠️；CollectorHeroConfData AOEPBIN 字段为殿堂/激活配置、不含英杰池规则）。
- **D18 总状态**：**功能 ✅ / 官方对照 ⚠️**（拆分 D18a/D18b；不再整行只写 ✅）。

### 7.2 英杰五连：客户端无入口（仅单测）
- `Menu_HeroLotteryMain_UGUI.lua`（mem14 0x402b0ec0e80 L2369-2561，L103-114）：`if showCfg.poolType == HRPT_YingJieRecruit(8) then m_BtnLotteryRight:SetVisible(false) end` —— 客户端对英杰池**强制隐藏五连按钮**；实机 r1161 底部仅见单抽按钮（“英杰招募”，券 1 单价），无五连按钮。
- 协议级仍支持五连：新增单测 `test_yingjie_pool_five_pull_with_five_tickets_unit`（沙箱 2055=5，recruitType=2）：5 抽、消耗 5 券、首抽 1015 女帝、依次招募 5 位未拥有英杰全部 5★/is_collector_hero/attr_point=10、技能点 +50、存档保持 → **仅单测**（实机无入口）。

### 7.3 ActiveCollectorHero 1812/1813：客户端无 Lua 调用点
- mem14（传奇殿堂）与 mem16（训练面板/英杰视频已加载的同一进程）中 `ActiveCollectorHero` 仅出现在协议表、生成 API 名表（`Req_ActiveCollectorHero_A2S/Async`）、引导与日志键（`GET_ActiveCollectorHero`/`ICR_ActiveCollectorHero`）；**无任何脚本常量/调用点**；实机 R99 招募流程也未发 1812。
- 结论：本版客户端英杰激活由服务端在 492 发奖时写入 `is_collector_hero` 并经 552 的 `proto_Hero.isCollectorHero(34)` 下发完成；`1812/1813` 协议保留（仅单测），官方触发路径未发现/不依赖。

### 7.4 英杰秘宝 / 战技页签边界
- 英杰秘宝仅实现“自由分配属性点 +10”（r1163/r1166 可见）；卡片所示“自身造成伤害和治疗效果 +3.0% / 我军受到伤害降低 +1.0%”未接入战斗公式——需官方配置/抓包还原具体作用规则后才可实现，列边界。
- 传奇战技/神策战技页签仍为空（客户端配置为空）。

## R141 补记（2026-12-29）：官方英杰池 500 对齐实机 + AOEPBIN 复核

- 官方 `data_story_65535/HeroRecruitGeneralPool_replace.pbin` row 500：`{1:500,2:8,8:{3:1,4:5,5:2055},11:1000,12:'传奇英杰',13:'每次普通招募获得10点技能点，并赠送随机英雄或技能',15:4997,16:26,18:10,19:'ui_n_menuhero',20:'legend',28:3,36:200,38:1,40:99999,50:1026}`；`HeroRecruitGeneralConfig_replace`（65535）57 行传奇英杰（1–56+154）。
- R141：`r141_patch_pool500_yingjie.py` 把官方 500 行并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（删 700）；`hero_recruit` `YINGJIE_POOL_ID=500`、featured 26、57 名单、cost 2055 1/5、`POOL_NAMES='传奇英杰'`。实机：页签「传奇英杰 可招募 5」、官方文案、今日上限 200；单抽日志 `RecruitHero pool=500 x1 … 2055×1 newHeroes=[154] pulls=[[(1154,1)]]`；视频页「获得英雄陆逊 / 陆逊已激活传奇英杰状态 / 英杰 5★」；存档 `extroByPool.500={total1,gained1}`、陆逊 `is_collector_hero=true/attr_point=10`；重登保持。详见 `analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md`、图 558–559。
- AOEPBIN 复核：`AtlasRewardData`/`CollectorHeroConfData` 密文在 APK 与设备缓存一致、需官方登录服务器凭证派生密钥，运行内存扫描 12.9GB 无解密明文；`CollectorHeroConfData` 字段为殿堂/激活配置（id/portraitFrame/numProps/itemId/itemNum/cardId/skillPoints/videoPath/isCollect 等）不含英杰池规则；D18b 官方池对齐不依赖 AOEPBIN。
