# 传奇殿堂「招募券兑换」实机证据 — Round 89（2026-12-28）

## 1. 数据/协议定位（mem14，base 0x402ae000000；传奇殿堂 + 兑换弹窗打开时 dump）

- 脚本：`Module/Hero/UI/Skill/Menu_AdvancedSkillHallofLegends.lua`（47 protos）、`Module/Hero/UI/Advance/PopupBox_AdvancedHeroExchange.lua`（30 protos）、`ListItem_AdvancedSkillHallofLegends1.lua`。
- 传奇战技/神策战技页签为空的原因：**客户端配置表本身为空**——`SacredExchangeSkillData.pbin` 仅 56 字节（表名 + 极少字节）、`SacredExchangeSkillOpenData.pbin` 56 字节、`SacredExchangeMiscData.pbin` 74 字节（`analysis/decrypted_pbin/`）；`GetSacredExchangeSkillData` 遍历该配置，无条目 → 传奇战技/神策战技列表为空（非服务端缺口；`1744` 的 `skillInfo` 为空即由此）。
- 传奇战将卡牌（女帝/陆逊/亚历山大…）来自客户端配置（CollectorHero 相关，属未解密表）；「英杰状态未激活」= 未拥有对应 `isCollectorHero` 英雄（`HeroUtil.GetHeroIsLegendaryByHeroId` → `heroData.isCollectorHero`，`proto_Hero` field 34）。
- 兑换弹窗：
  - 「+」→ `PopupBox_AdvancedExchangeConsume`（兑换消耗）：页签 信物 / 已进阶信物，类型 英雄 / 技能；只列出**已满阶（5★）英雄的信物**（满阶标记，如 孙武信物 19014、曹操信物 19018）；顶部「传说信物 0/8」= 已选数量/需求数量（8 个兑 1 次）。
  - 点「兑换」→ 二次确认框：“是否消耗孙武信物7个、曹操信物1个以兑换传奇英杰招募券和英雄重置券各1个？”→ 确定 → `mgr.hero.Net.RequestSacredExchangeCollectorHero(consumedInfo)`。
  - 协议（`cs_player.pb` / `common.pb`）：
    - **1804 `SacredExchangeCollectorHero_C2S_Msg`** `{1: repeated SacredExchangeConsumeItemInfo consumedInfo}`；`SacredExchangeConsumeItemInfo{2: repeated ConsumeItemElem consumeItemElemes}`；`ConsumeItemElem{1: itemId, 2: itemNum, 3: itemType(ConsumeType: 1=SECT_HeroItem,2=SECT_SkillItem,3=SECT_Hero,4=SECT_Skill,5=SECT_CommonItem,6=SECT_ExchangeItem), 4: lockAfterExchange}`。实机请求体为**真实道具 id**（`0a14 1208 1007 08c69401 1801 1208 1001 08ca9401 1801` → elems `{19014, 7, 1}`、`{19018, 1, 1}`）。
    - **1805 `SacredExchangeCollectorHero_S2C_Msg`** `{1: ItemArray itemList}`（`ItemArray{1: repeated ItemInfo{1: itemId, 2: itemNum}, 2: time}`）。
  - 道具配置（`analysis/decrypted_pbin/ItemConfData.pbin`）：**2055 = 传奇英杰招募券**（TE_11191275）、**2056 = 英雄重置券**（TE_11191277）、2057 = 英杰无损重置券；英雄信物道具 field 5 = 英雄 id（如 19014→14 孙武、19018→18 曹操、19016→16 腓力四世、19004→4 艳后）。

## 2. 服务端实现（Round 89）

- `game_logic` 新增 **1804 → 1805** 处理（`SacredExchangeCollectorHero_C2S`）：
  - 解析 `consumedInfo` 的 `ConsumeItemElem`：`itemId` 优先按真实信物道具 id（19014/19018/19016/19004…）识别；亦兼容 `itemType∈{1,3}` 时传英雄 id（按 `HERO_SACRED_ITEM` 反查）。
  - 校验：必须是**满阶英雄（`HERO_STAR_MAX=5`）的信物**（否则 `NOT_LEGENDARY_SHARD`）；总数必须为 **8 的倍数**（`EXCHANGE_COUNT_INVALID`）；背包数量足够（`ITEM_NOT_ENOUGH`）；空请求 `EXCHANGE_EMPTY`；未知道具 `EXCHANGE_ITEM_UNSUPPORTED`。
  - 扣 8×times 个传说信物；发 **传奇英杰招募券(2055)×times + 英雄重置券(2056)×times**；回 **`[552 RootAttrNtf, 1805 itemList]`**（先 552 再 1805，沿用 Round 88 的“数据先落地再回调”原则）；保存存档。
  - **自建口径标注**：8 个传说信物/次、兑换 1 张传奇英杰招募券 + 1 张英雄重置券，来自客户端兑换弹窗显示（传说信物 8、兑换获得 1/1）与实机确认框；服务端按此实现，非官方配置反推。
- 新增单测 `test_sacred_exchange_collector_hero_1804_consumes_legendary_shards`：正例（孙武信物 8 → 招募券/重置券各 1）、非满阶拒绝（曹操 4★ 信物）、总数非 8 倍数拒绝、数量不足拒绝、空请求拒绝、重载存档保持 → **120 项测试全绿**。

## 3. 实机（2026-12-28 15:40–15:43；默认配置，重启服务端/客户端）

- 测试资源注入（自建沙箱）：停服后向存档 `items['19014']`（孙武信物，孙武 5★ 满阶）**+5**（2→7），与背包 `19018=1`（曹操信物，曹操 5★ 满阶）合计 **8 个传说信物**，用于触发一次兑换（已如实标注）。
- 15:40:51 英雄面板 → 15:40:55 传奇殿堂 `Menu_AdvancedSkillHallofLegends` → 15:40:59 `PopupBox_AdvancedHeroExchange` → 15:41:03 `PopupBox_AdvancedExchangeConsume`（图 294/r1021：满阶 孙武信物 7、曹操信物 1；传说信物 0/8）。
- 点「一键放入」→ 图 295/r1022：**传说信物 8/8**，已选孙武信物 7 + 曹操信物 1，「兑换」按钮高亮。
- 点「兑换」→ 确认框（图 296/r1023）：“是否消耗孙武信物7个、曹操信物1个以兑换传奇英杰招募券和英雄重置券各1个？”→ 点「确定」。
- 15:41:35 客户端 `CSHeader type=1804(cmd1804) seq=65 body=22 0a141208100708c6940118011208100108ca94011801` → 服务端 `SacredExchangeCollectorHero consumed={19014: 7, 19018: 1} times=1 granted=[{'id': 2055, 'n': 1}, {'id': 2056, 'n': 1}]` → `S2C 552 (6771 bytes) note=RootAttrNtf` → `S2C 1805 (37 bytes) note=sacred-exchange-collector-hero hex=...0a0e0a0508871010010a050888101001`（itemList: 2055×1、2056×1）→ 客户端 `PopupBox_GetItem2`「恭喜获得」：**传奇英杰招募券 ×1 + 英雄重置券 ×1**（图 297/r1024，含“确定/前往招募”）。
- 关闭弹窗回传奇殿堂（图 298/r1025）：右上角**招募券数量 0→1**；底部出现「前往招募」按钮；英杰状态仍“未激活”（需拥有 `isCollectorHero` 英雄）。
- 存档：`items` 中 `19014`、`19018` 已消耗（0），`2055=1`、`2056=1`。
- 重登（15:42:09 force-stop → 15:43:12 图 299/r1026）：传奇殿堂右上角招募券仍 **1**，数据保持。

## 4. 残留（D18 仍 ⚠️）

- **英杰状态激活**：需在服务端下发 `isCollectorHero=true` 的收藏英雄（女帝/陆逊/亚历山大等，属未解密 CollectorHero/HeroConfigData 表），尚未实现；当前所有英杰卡“未激活”。
- **前往招募 / 传奇英杰招募（招募券抽卡）**：未实现（`HeroLottery` 普池/赛季池之外的传奇英杰池）。
- **传奇战技 / 神策战技**：客户端对应配置表为空（56B），当前版本无内容；服务端 1744 `skillInfo` 为空即与之一致。
- 本轮新增：**「招募券兑换」1804/1805 已实现并实机通过（含存档/重登保持）**；D18 由“仅入口/静态展示 ⚠️”推进为“兑换玩法实机 ✅、其余 ⚠️”。

## 5. Round 91（2026-12-28）补充排查：「前往招募」与英杰激活

- 传奇殿堂-传奇战将页面点「前往招募」(1646,974) → `Open stack UI, UIName: Menu_HeroLotteryMain_UGUI`（图 303/r1044）：进入常规点将台「英雄招募」界面（万里江山/问鼎卡包/割据卡包/群雄卡包/新人特选/潜龙出渊/普通招募/快速招募/复刻日历），**未见专属“传奇英杰”卡池页**；招募券(2055) 在背包中计数 1。
- 英杰激活仍未做：`HeroUtil.GetHeroIsLegendaryByHeroId` 依赖 `heroData.isCollectorHero`（`proto_Hero` field 34）；收藏英雄（女帝/陆逊/亚历山大等）来自未解密配置（CollectorHero/HeroConfig 表），未能确定英雄 id/默认技能列表；未在服务端伪造 `isCollectorHero=true` 的英雄。
- 结论：D18 仍 ⚠️——招募券兑换 1804/1805 已实机 ✅；英杰激活、传奇英杰招募池未通。
