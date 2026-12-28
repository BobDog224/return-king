# E4 信物兑换技能点（TransSacredObject2SkillPoint 1211/1212）证据（Round 104 实机闭环；自动分解 1022 未做）

## 1. 入口与客户端 UI（mem18，base 0x48e9e000000）

- 入口（实机）：主城底栏「英雄」→ `Menu_HeroListN`（英雄页，顶部右侧「获得技能点 310 +」）→ 点技能点 **「+」** →
  `PopupBox_HeroSkillResolve`（「兑换技能点」，`./Module/Hero/UI/Skill/PopupBox_HeroSkillResolve.lua.bytes`，46 个 proto）。
- 弹窗结构（图 344）：
  - 左：`信物背包 (n/800)` + 品质筛选下拉（全部信物 / 传说信物以下 / 史诗信物以下 / 稀有信物以下 / 优良信物以下）；
    默认「稀有信物以下」（仅列稀有及以下信物；q2/q3 技能信物会出现，q4/q5 不出现）。
  - 右下：`可获得 技能点`（选中信物的折算合计）；底部两按钮：`帝国币分解`（cost 帝国币，标「双倍获取」）与
    `铜币分解`（cost 铜币）；单选项「按帝国币 / 按铜币」「全部放入 / 全部取消」。
  - 选中高品信物（`hero.Data:GetItemQuaility(quality) >= Quality.Q_Purple`）时先弹 `Hero_Skillpoint_HighTip`
    （“传说信物和史诗信物十分珍贵，可用于激活英雄天赋。是否确认分解?”，图 346）；点分解按钮后再弹
    `UseCopperConfirm`/SecondConfirm（“是否消耗 N 帝国币 分解信物?”，图 349）。
- 关键脚本逻辑：
  - 选择/取消/全部放入（0x48e9ede4a80 L415-519 等）：`tabelSelect` 记录选中信物数量；`GetSacredObjectTransferSkillPointConfDataByQuality(quality)`
    取品质配置（`costSilver`/`costCopper`）；`costSilver=5/枚`、`costCopper=50/枚`。
  - 点击分解（0x48e9ede4c80 L376-400）：构造 `sacredObjects = [{sacredObjectId=item.id, num=count}]` 调
    `mgr.hero.Net:RequestSacredObject2SkillPoint(list, coinType)`；成功提示 `Hero_Skill_Resolve_Success_Tip`：
    `coinType == CfgNs.CoinType.CT_Silver` 时 `cacheGetNum * 2`，否则 `cacheGetNum`（双倍获取）。
  - `CT_Copper=2`（铜币，资源 #7 / coins[2]）；`CT_Silver=15`（帝国币，coins[15]）。

## 2. 协议与抓包

- `TransSacredObject2SkillPoint_C2S_Msg=1211` `{1: repeated SacredObject{1:sacredObjectId, 2:num}, 2: CoinType}`
  → `TransSacredObject2SkillPoint_S2C_Msg=1212`（空消息）。
- 实机抓包（18:11，旧服务端 generic-empty）：
  - 铜币分解：`body=10 0a 06 10 01 08 b1 ac 01 10 02` → field2 coinType=2；`08 b1 ac 01`=22065（避芒击惰信物）×1。
  - 帝国币分解：`body=10 0f 0a 06 10 01 08 b1 ac 01` → field2 coinType=15。
- 相关但未做：`DecomposeHeroSkill_C2S_Msg=1022` `{1: SkillItemInfo skillItem, 2: CoinType}` → 1023；招募页「自动分解
  2星&3星」下拉来自 `Menu_HeroLotteryMain_UGUI`（`GetHeroLotterDecompositionSetting`/`SaveSort` 本地设置，
  `L1239-1241`）；本轮未观察到自动分解 C2S，也未实现 1022/1023。

## 3. 官方配置表值（实机 UI 读数还原）

官方 `SacredObjectTransferSkillPointConfData.pbin` 为 AOEPBIN(AES-GCM) 容器（187B，不可读）；
`mgr.cfg.GetSacredObjectTransferSkillPointConfDataByQuality(quality)` 的表值由实机弹窗读数还原：

- 每枚信物消耗固定：**铜币 50**（铜币分解）/ **帝国币 5**（帝国币分解，双倍获取）——与品质无关
  （r1322：2 枚 q4 + 1 枚 q3 → 帝国币 15 / 铜币 150；r1323：5 枚 → 25 / 250；r1321/r1331 单枚 → 5 / 50）。
- 基础技能点（铜币分解）按信物品质：**q5=80、q4=40、q3=20、q2=10**（= 5*2^(q-1)；数据中无 q1 信物，q1 外推 5）。
  - q5 避芒击惰×1 → 可获得 80（r1331）；q4 火球轰击×1 → 40（r1321）；q4×2 + q3×1 → 100（r1322）；
    q4×2 + q3×2 + q2×1 → 130（r1323）；q2 激怒×1 → 10（r1334）。
- 帝国币分解（CT_Silver）获得 = 基础 × 2（客户端成功提示乘 2，标签「双倍获取」）。

## 4. 服务端实现

- `server/hero_collect_data.py`：追加 `SACRED_ITEM_QUALITY`（ItemConfData type 76 技能信物 / 77 英雄信物 → field17 品质；
  446 条：q5=375、q4=59、q3=6、q2=6）。
- `server/player_data.py`：
  - 常量 `SACRED_RESOLVE_COST_COPPER=50`、`SACRED_RESOLVE_COST_SILVER=5`、`SACRED_RESOLVE_SILVER_MULT=2`；
  - `sacred_skill_point_value(quality, coin_type)`：基础 `5*2^(q-1)`，CT_Silver ×2；
  - `trans_sacred_to_skill_point(p, [(itemId,num)], coin_type)`：校验 coinType∈{2,15}、num>0、道具须在
    `SACRED_ITEM_QUALITY`、逐项库存充足、货币充足（铜币 `_spend_copper` 同步资源 #7；帝国币扣 `p.coins['15']`）→
    扣信物/货币 → `p.skill_points += gain`。失败错误：`COIN_TYPE_INVALID/NUM_INVALID/NOT_SACRED_OBJECT/
    ITEM_NOT_ENOUGH/EMPTY/COIN_NOT_ENOUGH`（失败不改档）。
- `server/game_logic.py`：`t == 1211` → 解析重复 SacredObject 与 coinType → 调 `trans_sacred_to_skill_point` →
  保存 → `[552 RootAttrNtf, 1212 空 S2C]`；失败回 `1212` error_code=1 + error msg。

## 5. 实机（18:18–18:20，服务端默认配置、真实存档）

- 18:18:22 打开 `PopupBox_HeroSkillResolve`（图 344：5 个信物：避芒击惰 q5×1、毁灭的预示 q5×1、火球轰击 q4×2、冲击 q3×2、激怒 q2×2）。
- 18:18:40 **铜币分解**：选中 避芒击惰×1（图 345：可获得 80；帝国币 5 / 铜币 50）→ 确认（图 346）→
  `CSHeader type=1211 body=10 0a0608b1ac0110011002`（22065×1, coinType=2）→
  `TransSacredObject2SkillPoint coin=2 count=1 cost=50 gain=80 consumed={22065: 1} skillPoints=390` →
  552（7344B）+ 1212；界面：技能点 **310→390**、信物背包 **8/800→7/800**、避芒击惰消失、弹窗重置（r1333，图 347）。
- 18:18:57 **帝国币分解**：选中 激怒×1（图 348：可获得 10）→ 帝国币分解 → 确认1（图 349 前）→
  `body=10 0a0608a6ac011001100f`（22054×1, coinType=15）→
  `TransSacredObject2SkillPoint coin=15 count=1 cost=5 gain=20 consumed={22054: 1} skillPoints=410` → 552 + 1212；
  界面：技能点 **390→410**、信物背包 **7/800→6/800**、帝国币 **1000002094→1000002089**、铜币 29.7 万不变、
  激怒 2→1（r1336，图 350）。
- 存档：`skill_points=410`；`items`：22065 已无、22054=1、22001=2、22048=2、22008=1；`coins['15']=1000002089`；
  `coins['2']=297761` / `resources['7'].stock≈297761`（tick 自然增长）。
- 18:20 冷启动重登：英雄页顶部「获得技能点 410」保持（r1337，图 351）。
- 为读取 q2/q3/q4 表值，本轮向存档沙箱注入了 22001×2 / 22048×2 / 22054×2（测试资源，非正式产出）。

## 6. 边界与口径（E4 = ⚠️：兑换技能点实机 ✅；自动分解未做）

- **E4a 信物兑换技能点（1211/1212）**：功能实机 ✅（英雄页技能点「+」→ 兑换技能点弹窗 → 铜币/帝国币分解 →
  技能点/背包/货币刷新 → 重登保持）。表值由实机 UI 读数还原（官方 AOEPBIN 表不可读）：成本 50 铜币/5 帝国币每枚，
  基础技能点 q5=80/q4=40/q3=20/q2=10、帝国币分解 ×2；q1 无信物（外推 5）。
- **E4b 招募自动分解（DecomposeHeroSkill 1022/1023）**：未实现；「自动分解 2星&3星」面板为客户端本地设置
  （`SetHeroLotterDecompositionSetting`/`SaveSort`），本轮未观察到自动分解 C2S；后续需在开启自动分解并招募出
  2/3 星技能卡后抓 1022 以还原触发与奖励。
- 官方 `SacredObjectTransferSkillPointConfData`（AOEPBIN）仍不可读；若后续可解，可校对 q1 与公式。

## 7. 测试

- `server/tests/test_protocol.py::test_trans_sacred_to_skill_point_1211`：
  - 铜币分解 22065(q5×1)+22001(q4×2) → `[552, 1212]`、+160 技能点、-150 铜币（coins[2] 与资源 #7 同步）、信物扣减、
    552 `heroInfo.skill_points(8)` 同步；
  - 帝国币分解 19014(q5×1)+22048(q3×1) → +200 技能点（×2）、-10 帝国币；
  - 拒绝：coinType=99 → `COIN_TYPE_INVALID`；6003 → `NOT_SACRED_OBJECT`；缺信物 → `ITEM_NOT_ENOUGH`；
    空 body → `COIN_TYPE_INVALID`；仅 coinType → `EMPTY`；铜币不足 → `COIN_NOT_ENOUGH`（均不改技能点/信物）；
  - 存档保持：技能点 +360、已兑换信物不再有、22054 仍 1；帝国币为沙盒接近无限货币（重载补足至 999_999_999）。
- 全量：`python -m unittest discover -s server\tests` → **Ran 135 tests … OK**。
