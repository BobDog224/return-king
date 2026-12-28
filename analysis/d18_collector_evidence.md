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
- **自建英杰池尝试（已回退，不保留）**：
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
- 传奇英杰招募未通：前往招募仍回退普通点将台；自建 type=8 池被客户端 CfgCheck `sceneId` 拦截，需要补齐该池在场景/海报等辅助表的配置（或解密官方 CollectorHeroConfData / 找到官方英杰池 id 与配置）后才能继续；不保留报错配置。
- 英杰秘宝仅实现“自由分配属性点 +10”；伤害/治疗 +3%、受伤 -1% 未接入战斗公式。
- 本轮曾做沙箱注入验证（14/27 写 is_collector_hero），已清除；最终存档 heroes 无 is_collector_hero 字段。普通单抽消耗 39002×1、技能点 +10、技能卡“攻城战术”为真实操作结果。
- 截图：321（r1131 传奇殿堂/券1/未激活）、322（r1135 英杰详情）、323（r1142 沙箱激活后兰陵王去锁）、324（r1150 前往招募回退普通池）、325（r1153 回退后干净状态）。
