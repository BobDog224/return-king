# D13 英雄进阶（将印优先）/ 一键升星 490 / 指定道具进阶 1031 / 英雄卡合成 244 / 碎片合成 1004 — Round 127（2026-12-29）

## 0. 本轮结论速览

| 项 | 结果 | 证据 |
|---|---|---|
| 246 进阶（将印优先、信物补足） | **实机 ✅**（芈月 1★→5★ 全程；将印 8→2、信物 2 未动；cost_sacred={"27052":6}） | 图 472/473/477/478（r1828/r1830/r1852/r1857）、`r127_d13_server_log.txt`、存档 |
| 1004 碎片合成（CombineItemConf） | **实机 ✅**（花木兰碎片 32000×40→花木兰卡 1009；布狄卡碎片 32001×40→布狄卡卡 1011；1004→1005+552，客户端「恭喜获得」弹窗） | 图 474/475/476（r1832/r1833/r1838）、日志、存档 |
| 244 ComposeHero | 后台实现+单测（**改为消耗英雄卡**，无卡拒绝；已拥有转信物）；**实机入口未定位** | 单测 `test_d13_hero_star_up_surmount_compose_combine`；入口证据 §5、图 479–481 |
| 490 HeroOneKeyStarUp | 后台实现+单测（每步将印优先、信物补足，信物不足/满阶即停）；**实机入口未定位** | 单测；入口证据 §5 |
| 1031 HeroSurmount | 后台实现+单测（只允许本英雄将印/信物，数量合计=下一星级需求；非法/数量错/不足均拒绝不扣）；**实机入口未定位**；规则为自建（依据道具说明/面板文本） | 单测；入口证据 §5 |

- 测试：`python -m unittest discover -s server\tests` **Ran 152 tests OK**（+1，新增 D13 用例）。
- 客户端：08:37 冷启动 pid 21128；服务端 `cfdg_server.py` 127.0.0.1:12101。
- 实机 staged 数据（Round 127 开始前写入存档）：`items['27052']=8`（芈月将印）、`19052=2`（芈月信物）、`32000=40`（花木兰碎片）、`32001=40`（布狄卡碎片）、`32003=40`（英雄 31 碎片）、`32006=40`（贞德碎片）、`1041=1`（查理曼英雄卡）。

## 1. 协议定义（analysis/apk_net_pb/cs_hero.pb，`analysis/proto_dump.py` 解析）

- `244 ComposeHero_C2S_Msg {1: heroId}` → `245 ComposeHero_S2C_Msg`（空）
- `246 HeroStarUp_C2S_Msg {1: heroId, 2: aimStar}` → `247 HeroStarUp_S2C_Msg`（空）
- `490 HeroOneKeyStarUp_C2S_Msg {1: heroId}` → `491 HeroOneKeyStarUp_S2C_Msg`（空）
- `1031 HeroSurmount_C2S_Msg {1: heroId, 2: repeated ItemInfo{1:id,2:num}}` → `1032 HeroSurmount_S2C_Msg`（空）
- `1004 CombineItem_C2S_Msg {1: srcItemId, 2: combineNum}` → `1005 CombineItem_S2C_Msg {1: srcItemId, 2: combineNum, 3: targetItem(ItemInfo)}`

`analysis/pc_proto_ids.json`：244/245 ComposeHero，490/491 HeroOneKeyStarUp，1031/1032 HeroSurmount，1004/1005 CombineItem。

## 2. 官方配置/文本依据（analysis/decrypted_pbin）

### 2.1 英雄相关道具（ItemConfData.pbin，type 见字段 4、子类型字段 5）

- **信物** type=77：`id = 19000 + heroId`，共 **158** 名英雄；如 `19052 芈月信物`、`19016 腓力四世信物`。
- **将印** type=206：`id = 27000 + heroId`，共 **46** 名英雄（37/39/43/45/51/52/53/57/59/60/61/66/67/70/71/80/81/83/84/85/88/89/95/98/99/109/110/112/113/118/119/127/128/135/136/154/155/160/162/163/166/167/183/186/188/301）；`27052 芈月将印` 描述 =「**芈月的将印，仅能用于英雄进阶。**」；`27037 吕布将印` 等同类。
- **英雄卡** type=72：共 276 个道具、159 名英雄；每个英雄可有多个卡道具：基础 `1000+heroId`（1001 贞德/1009 花木兰/1011 布狄卡/1041 查理曼/1052 芈月/1014 孙武）、传奇英杰 `80000+heroId`（80041/80052/80009）、活动/礼盒 `9xxxx`。描述：「获得后，将解锁英雄X。如果已经解锁，将获得X信物。」
- 另：`19001 贞德信物` 等与 `19000+heroId` 公式一致；`27000+heroId` 公式一致（脚本验证 100%）。

### 2.2 客户端文本（TextClientzh_CN.pbin）

- `Menu_HeroUpStarN_Detail`：「**有将印时，将优先使用将印完成英雄进阶。**」（另一行「英雄进阶优先消耗将印」）→ 进阶面板（`Menu_HeroUpStarN`）在有将印时优先扣将印。
- `TE_11191663`：「收集碎片，可合成对应英雄」（英雄碎片详情/合成说明）。
- `HuaChaoNvDI_Tog2_Desc2`：「花朝·女帝的可提升的红度更多，每次进阶可获得属性点与丰饶度…」→ 社区“升红”= 提升红度/进阶。

### 2.3 碎片合成表（CombineItemConf.pbin）

- **1008 行**，字段 `1=srcItemId, 2=need count, 3=targetItemId, 4=target count`；无重复 src。
- 35 行产出英雄卡（type 72）：`32000 花木兰碎片×40→1009 花木兰`、`32001 布狄卡碎片×40→1011 布狄卡`、`32006 贞德碎片×40→1001 贞德`、`32013 孙武碎片×100→1014 孙武`、`32003 英雄 31 碎片×40→1031` 等。
- 其他产出：type 93（340 行）、125（227 行）、128/127/129/126（各 96 行）等。
- 生成物：`server/combine_items.json`（1008 行）+ `server/hero_items.json`（sacred 158 / surmount 46 / card 159）。

## 3. 服务端改动（Round 127）

- 新增 `analysis/extract_hero_items.py` → `server/hero_items.json`、`server/combine_items.json`（数据驱动，I6）。
- `server/player_data.py`：
  - `HERO_SACRED_ITEM` 由 4 名英雄扩展为 ItemConf 全量 **158** 名（原仅 14/18/16/4，导致芈月等进阶报 `SACRED_ITEM_NOT_FOUND`——本轮实机先复现：R127 首测 246 芈月 → `HeroStarUp rejected hero=52 aim=2: SACRED_ITEM_NOT_FOUND`，随后修复）；
  - 新增 `HERO_SURMOUNT_ITEM`（46）、`HERO_CARD_ITEMS`（159）、`COMBINE_ITEMS`（1008）；
  - `star_up_hero(246)`：**先扣 27000+heroId 将印（1:1 替代），不足部分再扣 19000+heroId 信物**；消耗写入 `hero['cost_sacred'][实际道具id]`、`base_star`（重置返还可还原）；返回 `item/itemSurmount/need/used/left/leftSurmount`；
  - `one_key_star_up(490)`：复用 `star_up_hero` 循环（将印优先），steps 保留完整信息；信物/将印不足即停、满阶即停；无可用道具且未升阶 → 原错误码（`SACRED_NOT_ENOUGH` 等）；
  - `surmount_hero(1031)`：**严格校验**——`item` 仅允许该英雄的将印/信物；数量合计必须等于 `HERO_STAR_SACRED_COST[下一星级]`；否则 `INVALID_ITEM` / `ITEM_COUNT_MISMATCH` / `ITEM_NOT_ENOUGH`，均不扣不加星；通过后扣道具、记 `cost_sacred`、星级+1；
  - 新增 `combine_item(1004)`：按 `COMBINE_ITEMS` 扣 `need*combineNum` 个源道具、产出 `target*combineNum`；`COMBINE_NOT_FOUND` / `ITEM_NOT_ENOUGH`。
- `server/hero_recruit.py` 新增 `compose_hero(244)`：消耗该英雄任一实际持有的英雄卡 1 张：未拥有 → `ensure_hero` 加英雄并学技能；已拥有 → 加对应信物 ×1；无卡 → `HERO_CARD_NOT_ENOUGH`（**不再免费加英雄**）。
- `server/game_logic.py`：246 日志补充 surmount/used/leftSurmount；244 改调 `compose_hero`（失败回 245 error_code=1）；新增 1004 → 1005（`targetItem{1:id,2:num}`）+ 552。
- 单测：新增 `test_d13_hero_star_up_surmount_compose_combine`（246 将印优先/混合/信物补足/不足/满阶/跳级；490 多步与停止条件；1031 合法/非法道具/数量不匹配/混合/不足/满阶；244 无卡拒绝/基础卡解锁/已拥有转信物/传奇英杰卡；1004 不足/成功/响应字段/链式 244/多次 combineNum=2/未知项/combineNum 缺省）→ **152 项全绿**。

## 4. 实机时间线（2026-12-29，服务端日志摘录见 `analysis/r127_d13_server_log.txt`）

1. **08:37:16** 服务端重启（新代码）；存档 staged：`27052=8, 19052=2, 32000=40, 32001=40, 32003=40, 32006=40, 1041=1`。
2. **08:37:49** 客户端冷启动（pid 21128，CityScene）。
3. **08:38:54** 英雄列表选中芈月（1478 `heroId=52`）；**08:38:59/08:39:03** 点星级「+」→ `Menu_HeroUpStarN`：
   - 面板：一阶金/二阶选中/三~五阶白；进阶效果 芈月属性点 **+15**；当前拥有 **将印 8 / 信物 2**；进阶需求「**芈月信物或将印 10/1**」；底部「进阶」（**图 472/r1828**）。
   - 选五阶 → 提示「请先进阶到四阶。」（非下一阶仅提示，无额外入口）。
4. **08:39:21** 选二阶点「进阶」→ 客户端 **`CSHeader type=246 body=4 10020834`**（aimStar=2, heroId=52；**不是 1031**）→ 服务端：
   `HeroStarUp hero=52 star=1->2 item=19052 surmount=27052 cost=1 used=[(27052, 1)] left=2 leftSurmount=7` → 552 + 247 → `PopupBox_HeroStageUpSuccess_UGUI`「**进阶成功**」属性点 **+15**、战力 **1855**（**图 473/r1830**）。
   - 存档：`heroes[52].star_level=2`、`items 27052=7`、`19052=2`、`cost_sacred={"27052":1}`、`base_star=1`、`attr_point=0`。
5. **08:40:19** 背包 → 花木兰碎片（32000×40）详情：「收集碎片，可合成对应英雄」→ 目标花木兰；使用数量 40/40；「合成」按钮（**图 474/r1832**）→ 点击 → 客户端 **`1004 body 0880fa011001`**（src=32000, num=1）→ 服务端 `CombineItem src=32000 x1 -> target=1009 x1 (consumed 40)` → 1005 + 552 → `PopupBox_GetItem2`「**恭喜获得 花木兰**（1009）」（**图 475/r1833**）。
   - 存档：`items 32000` 删除、`1009=1`（花木兰英雄卡入包）。
6. **08:43:50** 背包 → 布狄卡碎片（32001×40）详情 40/40（**图 476/r1838**）→ 合成 → **`1004 body 0881fa011001`** → `CombineItem src=32001 x1 -> target=1011 x1 (consumed 40)` → 恭喜获得 布狄卡卡；存档 `items 32001` 删除、`1011=1`；**客户端未自动发送 244 ComposeHero**（布狄卡未被加入英雄列表，英雄 11 仍未拥有）。
7. **08:48:15** 再次进入芈月 `Menu_HeroUpStarN`：当前 2★，将印 **7** / 信物 **2**，需求 9/1，三阶选中（**图 477/r1852**）。
   - **08:48:37** **长按「进阶」1.5s** → 仍只发 **246**（aim=3）→ `HeroStarUp hero=52 star=2->3 cost=1 used=[(27052,1)] left=2 leftSurmount=6`（**长按不触发 490**）。
   - **08:48:49** 246 aim=4 → `star=3->4 cost=2 used=[(27052,2)] left=2 leftSurmount=4`。
   - **08:48:55** 246 aim=5 → `star=4->5 cost=2 used=[(27052,2)] left=2 leftSurmount=2`。
   - 5★「满阶」面板：五阶全金、底部 **「已进阶」**、当前拥有 **将印 2 / 信物 2**；**无升红/突破/一键升星/合成按钮**（**图 478/r1857**）。
   - 存档：`heroes[52].star_level=5`、`cost_sacred={"27052":6}`、`27052=2`、`19052=2`（信物完全未用）、`base_star=1`、`attr_point=0`。
8. 最终存档（08:50 左右）：`heroes` 15 名（含 52 5★；11 布狄卡仍未加入）；`items 1009=1, 1011=1, 1041=1, 27052=2, 19052=2, 32006=40`；`32000/32001` 已消耗。

> 说明：成功弹窗显示「属性点 +15」是客户端按星级配置 `giveAttrPoint` 的展示（R86 §2 已定位：预览读目标阶、成功弹窗读旧阶/新阶配置的差值显示，服务端 246 不改 `attr_point`；R86 腓力四世 3★→4★ 为 +0/+20）。本服务端 246 仍不自行修改 `attr_point`（保持 R86 结论；官方 `HeroStarConfigData` 为 AOEPBIN 不可读，未臆造）。

## 5. 490 / 1031 / 244 入口调查（本轮）

### 5.1 已加载 Lua 脚本常量引用扫描（`analysis/mem_find_users.py`，mem13/mem22）

方法：numpy 一次扫描 1GB Lua 堆中全部 `@./...lua.bytes` 源 TString 指针 → 枚举全部 Proto（mem22 38596 个源指针命中/1365 脚本；mem13 37952/1387 脚本）→ 检查每个 Proto 的 K 常量数组是否含目标 TString。

| 目标常量 | mem13 命中 | mem22 命中 |
|---|---|---|
| `Req_HeroSurmount_A2S` | 仅 `Module/Hero/HeroNet.lua` L221-228（定义） | 同 |
| `Req_ComposeHero_A2S` | 仅 `HeroNet.lua` L6-17（定义） | 同 |
| `Req_HeroOneKeyStarUp_A2S` | **无任何已加载脚本引用** | **无** |
| `RequestHeroUpStar` | 仅 `Module/Hero/UI/Menu_HeroUpStarN.lua` L635-657（246 调用） | 未加载该面板，无引用 |
| `RequestHeroSurmount` / `RequestComposeHero` | 无已加载脚本引用（仅动态名/网络层） | 同 |
| `Menu_HeroSurmountSuccess_UGUI` | 无已加载脚本引用 | 同 |

- `Menu_HeroUpStarN`（mem13，35 Protos）全部常量：按钮 `m_BtnReturn/m_BtnUpgrade/m_BtnDetails/m_BtnGoto/m_BtnChipFrom`；`OnClickUpgrade` 唯一网络调用 `mgr.hero.Net:RequestHeroUpStar(heroId, selectIndex)`（L635）；**无** `RequestHeroOneKeyStarUp/RequestHeroSurmount/ComposeHero` 常量。`OnClickSelect` 仅 `Math.Clamp` 选阶 + 刷新；选非下一阶提示「请先进阶到四阶。」。
- 长按「进阶」1.5s 仍触发普通 246（§4.7），不触发 490。
- 5★ 满阶且持有将印 2 的面板仍只有「已进阶」，无升红/突破/一键升星（图 478/r1857；与 R87 无将印时结论一致）。
- 背包：英雄卡（如 `1011 布狄卡`）详情仅展示说明，**无「使用」按钮**（**图 479/480** r1840/r1841）；合成得到的英雄卡留在背包；对未拥有英雄布狄卡合成后客户端**未自动发 244**（服务器 08:43:50–08:50 无 `CSHeader type=244` 记录；布狄卡未加入英雄列表）。
- 英雄列表：未拥有英雄（如杜加瓦蒂）详情仅展示属性/技能与星级「+」，**无合成/解锁按钮**（**图 481/r1846**）；已拥有英雄的星级「+」唯一打开 `Menu_HeroUpStarN`（`OnClickStarBtn`，L2856：`mgr.ui:ShowStackUI(UIName.Menu_HeroUpStarN, {...})`）。
- UIName 注册表存在 `Menu_HeroSurmountSuccess_UGUI`（`Module.Hero.UI.Menu_HeroSurmountSuccess_UGUI`），但脚本未加载且无任何已加载脚本引用；`Menu_HeroDetails`/`Menu_HeroFullScr` 同样无已加载引用。

### 5.2 结论与自建规则边界

- 246 进阶（含将印优先）与 1004 碎片合成：实机完整链路。**将印优先**依据客户端文本「有将印时，将优先使用将印完成英雄进阶」+ 道具说明「将印仅用于英雄进阶」，服务端在 246 内实现；成功弹窗 +15 为客户端展示，不落属性点。
- 244 ComposeHero：当前客户端在背包/英雄列表/合成结果流中均未发出 244；wrappers `RequestComposeHero` 无已加载 UI 引用；**入口未定位**。服务端按道具描述实现「消耗英雄卡：未拥有→解锁英雄；已拥有→转信物」，规则自建（有道具/合成表依据）。
- 490 HeroOneKeyStarUp：**无已加载 UI 调用**；面板无按钮、长按仍是 246；**入口未定位**。服务端为「连续将印优先进阶直到不足/满阶」自建规则。
- 1031 HeroSurmount：**无已加载 UI 调用**；`Menu_HeroSurmountSuccess_UGUI` 未加载；**入口未定位**。服务端规则（本英雄将印/信物、合计=需求）为自建，依据将印「仅能用于英雄进阶」/1:1 替代说明与 R86 信物消耗表；具体客户端发来的 item 组合未经实机核对。
- 与官方对照⚠️：上述 490/1031/244 的实机行为、`HeroStarConfigData`（AOEPBIN 不可读）中的 `giveAttrPoint`/将印消耗细则未能直接对照；不写“完整”。

## 6. 截图与日志

| 图 | 内容 |
|---|---|
| 472（r1828） | 芈月 1★ 进阶面板：将印 8 / 信物 2；需求「芈月信物或将印 10/1」 |
| 473（r1830） | 246 进阶成功（将印优先）：芈月属性点 +15、战力 1855 |
| 474（r1832） | 背包花木兰碎片 40/40 + 「合成」按钮（对应英雄花木兰） |
| 475（r1833） | 1004 合成结果「恭喜获得 花木兰」（1009 英雄卡） |
| 476（r1838） | 背包布狄卡碎片 40/40 + 「合成」按钮 |
| 477（r1852） | 芈月 2★ 进阶面板：将印 7 / 信物 2；需求 9/1 |
| 478（r1857） | 芈月 5★ 满阶「已进阶」+ 将印 2 / 信物 2；无升红/突破/一键升星按钮 |
| 479（r1840） | 背包：花木兰卡 1009、布狄卡卡 1011、查理曼卡 1041 |
| 480（r1841） | 布狄卡英雄卡详情：仅说明，无「使用」按钮 |
| 481（r1846） | 未拥有英雄（杜加瓦蒂）详情：仅星级「+」，无合成/解锁按钮 |

日志：`analysis/r127_d13_server_log.txt`（29 行，含 1478/246/1004/1005/552/247）。

## 7. 复现

```powershell
# 1) 重新生成英雄道具表/合成表（已提交 server/hero_items.json、server/combine_items.json）
python analysis\extract_hero_items.py
# 2) 测试
python -m unittest discover -s server\tests      # Ran 152 tests OK
# 3) 实机 staged（需停服改存档后重启）
#    items: 27052=8, 19052=2, 32000=40, 32001=40, 32003=40, 32006=40, 1041=1
# 4) 客户端：英雄→芈月→星级「+」→进阶（将印优先）；背包→花木兰/布狄卡碎片→合成
# 5) 入口扫描（需自带 numpy 的 Python）
<bundled python> analysis\mem_find_users.py mem13 Req_HeroOneKeyStarUp_A2S Req_HeroSurmount_A2S Req_ComposeHero_A2S RequestHeroUpStar RequestHeroSurmount RequestComposeHero Menu_HeroSurmountSuccess_UGUI
```

## 8. 残留（如实）

- 490/1031/244 实机入口仍未定位；不写实机通过。
- 1031 的客户端真实 item 组合、490 的客户端期望（是否需先选目标星）未经实机核对，服务端规则为自建。
- 合成 UI 滑块的 `combineNum>1` 仅单测；实机只点了 1 次（40 碎片）；`32003` 未在实机使用（仍 40）。
- 将印/信物混合消耗实机只覆盖了「将印充足时全程将印」；信物补足在单测覆盖（246 3★→4★ 将印 1+信物 1、490 4★→5★ 信物 2）；R86 的腓力四世 3★→4★ 为纯信物实机。
- 英雄碎片合成在背包「全部」页可见；`使用数量` 滑块交互未逐值验证。
- `HeroStarConfigData`（AOEPBIN）未解密；属性点发放（+15 展示 vs 实际 attr_point）保持 R86 结论未改。
- 其余 D13 相关：英雄图鉴/传奇殿堂/招募结果等未发现 244/490/1031 调用；`HeroOneKeyStarUp` 可能为未开放的批量/特殊英雄功能，后续若开放对应 UI 再实机。
