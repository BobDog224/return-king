# E3 通用道具使用（UseItem 178→179）证据 — Round 97（2026-12-28）

## 1. 背景
- E3 原状态 ❌：仅招募券/信物/技能点专用逻辑，通用 UseItem 协议未做。
- 背包入口（README §31 / Round 60）：主城右下展开箭头（约 1675,1024）→ 菜单「背包」(约 1063,860) → `Menu_Package`。
- 实机背包中有：技能点 10、英雄招募券 9999、英雄祈愿券 9999、训练加速(1分钟) 12、1帝国币 1095、技术点数 1.95万、文化点数 1.95万、江山画令/传奇现世券 9999、信物、英雄重置券 1、传奇英杰招募券 1 等。

## 2. 配置与协议
- `UseItem_C2S_Msg`(178) `{1:int32 id, 2:int64 number, 3:int64 expire}`；`UseItem_S2C_Msg`(179) `{1:int32 id, 2:int64 number, 3: ItemArray itemArray}`。
- `analysis/decrypted_pbin/ItemConfData.pbin`：行字段 4=itemType、5=奖励参数、6=每份数量、7=每份数值(double)、22=useType。type=19 且 useType=2 的货币类道具：7000/7001 宝石→CoinType 1；7002/7003「1帝国币」、7004=10、7005=50、7006=100→CoinType 15；7025→37；7103→22；7104→23；7105→25；7127→28（后 5 个为活动/玩法货币）。
- 服务端 `player_data.COIN_SILVER = 15`（客户端顶部货币栏“帝国币”；`coins['15']` 实机 1000000999）；`_money()` 把 `p.coins` 按 `{1:coinType,2:amount}` 写入 RootAttr `money(3)`；`_item_info()` 用 `item_is_cleared(4001)=true` 全量同步 `items`（userAttr field 67）。
- 客户端 `ItemNet.lua` L5-94（mem15 `0x56e14df4b00`）：`Req_UseItem_A2S({id, number})` → 检查 `errorCode`；`ItemUIUtil.IsItemRes(type)` 为真时用本地配置 `GetItemRewardValue(id) * number` 显示 `Item_GetSuccess` 文案，不读取 `itemArray`；背包/货币刷新来自服务端 552 `RootAttrNtf`。

## 3. 实现（Round 97）
- `server/player_data.py`：`COIN_ITEM_REWARDS`（12 种货币类道具 → `(coinType, per)`）；`use_item(p, item_id, number)` 校验数量/存在/支持，扣 `p.items[item]`，加 `p.coins[coinType] += per*number`。
- `server/game_logic.py`：`t == 178` → 解析 `{1:itemId, 2:number}`，调用 `use_item`；成功：`state.store.save(player)`，回 `[552 RootAttrNtf, 179 {1:id, 2:number}]`（note=`use-item-coin`）；失败：回 `179` `error_code=1`（note/err=`ITEM_NUMBER_INVALID`/`ITEM_NOT_ENOUGH`/`ITEM_USE_UNSUPPORTED`）。

## 4. 实机验证（默认配置，重启服务端/客户端）
- **基线（16:26:54，未实现时）**：背包选「1帝国币」1095/1095 → 点「使用」(1500,995) → `178 body=6 08db3610c708`（{1:7003,2:1095}）→ 服务端 `S2C 179 (21 bytes) generic-empty` → 画面无变化（背包仍 1095、顶部仍 1000000999；图 r1116），无报错但无效果。
- **修复后（16:28:47 登录；16:29:08 使用）**：`178 body=6 10c70808db36`（字段序不同、同样 {1:7003,2:1095}）→ 服务端 `UseItem id=7003 number=1095 -> ok (coin item)` → `S2C 179 (27 bytes) note=use-item-coin hex=...08db3610c708` + 552；logcat 无 UseItem/异常报错（仅既有 TowerOfBabel/CityFlagCtrl）。
- **画面（图 318→319）**：r1118 使用前：背包「1帝国币」1095、顶部帝国币 1000000999、使用数量 1095/1095；r1119 使用后：「1帝国币」从背包消失（选中自动跳到技术点数），顶部帝国币 **1000000999→1000002094**（+1095），无弹窗/无错误；4 秒后的 r1120 同样。
- **存档**：`server/data/players/player-7116277387.json` → `items['7003']=0`、`coins['15']=1000002094`。
- **重登保持（16:29:32 重新登录 → 打开背包，图 320/r1122）**：顶部帝国币仍 1000002094，背包无「1帝国币」条目。
- 截图：318（使用前 r1118）、319（使用后 r1119）、320（重登后 r1122）；基线 r1116。

## 5. 自动化测试（127 项全绿）
- `test_use_item_178_coin_item_consumes_and_adds_currency`：实机样本 {1:7003,2:1095} → `[552,179]`、note=use-item-coin、179 回显 7003/1095、道具 0、coins[15]=1000002094、552 money/itemInfo 同步、重新加载存档保持。
- `test_use_item_178_partial_and_rejections`：7004×2 → +20 帝国币（每份 10）；number=0 → ITEM_NUMBER_INVALID；超量 → ITEM_NOT_ENOUGH；2005 → ITEM_USE_UNSUPPORTED，均不改存档。

## 6. 残留 / 边界（如实）
- 本轮仅实现 **ItemConfData type=19 货币类道具**（7000/7001 宝石、7002-7006 帝国币及 7025/7103/7104/7105/7127 玩法货币）；E3 由 ❌ 调整为 ⚠️，未标全绿。
- 未实现：type=11 加速道具（6003/6040-6045 训练、6020-6025 建造、6002/6030-6035 科技、6050-6055 治疗）、type=80 技术/文化/传承点数（2020/2021/2022，服务端无点数池）、type=69 技能点、type=76 信物、type=39/94/108/110 招募/重置券、type=153/154 活动券、IT_RewardPackage 礼包/自选箱；对未支持类型点“使用”会返回 ITEM_USE_UNSUPPORTED（error_code=1）而非静默成功。
- 未截到点击瞬间的“获得帝国币”浮动提示（截图在 +3s），可见效果以背包条目消失 + 顶部货币变化 + 重登保持为准。
- 测试消耗了存档中 7003×1095（此前累积的真实道具，非本轮注入）；现已为 0，帝国币余额 1000002094。

## 7. Round 115：铜币道具（type=79）+ 领主发展方略点数道具（type=80，2020/2021/2022）实机

### 7.1 配置与协议依据（ItemConfData.pbin / mem22）
- type=79（IT_Resource_Copper，useType=2，背包可「使用」）：6681/6682=1、7007=100、7008=1000、7009=10000、7213=50000、7215=100000 铜币（field7 每份数量）。客户端 `ItemNet.UseItem`（mem22 0x3b51cdf4b00）对 type=79 走 `IsItemRes` 分支，按本地配置 `GetItemRewardValue(id)*number` 显示“获得 铜币×N”，不读 itemArray。
- type=80（IT_LordSkillPoint，useType=3，背包仍显示「使用」）：2020 技术点数（field5=1）、2021 文化点数（field5=2）、2022 传承点数（field5=3），field7=1/份。背包详情文案：“增加技术点数/文化点数，可用于发展方略”。
- 客户端 `LordDataCtrl`（mem22 0x3b51cfb1900 L823-837）读取 `userAttr.lordInfo(18).lordSkillInfo(3)` 的 `techSkillPoints(6)` / `cultureSkillPoints(7)` / `focusSkillPoints(8)`；`proto_LordSkillInfo` 另有 techLevel(9)/cultureLevel(10)/skillTreeGroup(5)。
- 铜币镜像：`p.coins['2']` 与 RT_Copper 资源 #7 `resources['7'].stock` 互为镜像（`settle_resources`/重载以 stock 回写 coins[2]），故铜币道具必须同时加资源 #7 stock。

### 7.2 服务端改动（Round 115）
- `player_data.py`：
  - `COPPER_ITEM_REWARDS`（7 项 type=79）：`use_item` 扣道具、coins[2] += 每份×数量、`resources['7'].stock += 同值`，返回 `copper-coin`；
  - `LORD_SKILL_POINT_ITEMS`（2020/2021/2022 → tech/culture/focusSkillPoints）：`use_item` 扣道具、`p.lord_skill_points[key] += number`，返回 `lord-skill-point`；
  - 新增 `Player.lord_skill_points`；`_lord_skill_info(p)` 输出 6/7/8 并作为 `_lord_info(p)` 的 `lordSkillInfo(3)` 随 552 RootAttrNtf 下发。
- `game_logic.py`：178 处理无需改动（成功回 `[552 RootAttrNtf, 179 {1:id,2:number}]`，note=`use-item-<detail>`）。
- 单测（141 项全绿）：
  - `test_use_item_178_copper_coin_items_consume_and_add_copper`：7008×2→+2000、7007×1→+100、7213×2→+100000（含 552 money/coinType 2 与 itemInfo 校验、超量 ITEM_NOT_ENOUGH、30136 ITEM_USE_UNSUPPORTED、重载保持 103100）；
  - `test_use_item_178_lord_skill_point_items_add_points_and_emit_lord_skill_info`：2020×19500→tech=19500（实机样本 178 body=7 `10ac980108e40f`）、2021×2→culture=2、2022×5→focus=5，552 的 `lordInfo(18).lordSkillInfo(3)` 字段 6/7/8 正确；超量拒绝、2005 不支持、重载保持。

### 7.3 实机（20:34–20:40；服务端 20:37 重启载入新代码；客户端冷启动 pid 59234）
- **铜币道具 7008「1000铜币」×2（20:35:10）**：主城展开菜单(1686,1034)→背包(1068,863)→`Menu_Package`；选中 1000 铜币（图 397/r1582，右侧“使用后获得铜币”、使用数量 2/2、使用按钮）→ 点「使用」(1500,995) → **178 body=5 `100208e036`**（{1:7008,2:2}）→ `UseItem id=7008 number=2 -> ok (copper-coin)`；背包刷新该道具消失、顶部铜币 **29.7万→29.9万**（图 398/r1583）；存档 `items['7008']` 2→0、`coins['2']` 297513→**299513**、`resources['7'].stock` 297513.6→299513.6。
- **铜币道具 7213「50000铜币」×1（20:35:28）**：选中 50000 铜币 → 点「使用」→ 二次确认弹窗“确认使用道具 50000铜币”→ 点「确定」(1144,787) → **178 body=5 `100108ad38`**（{1:7213,2:1}）→ `UseItem id=7213 number=1 -> ok (copper-coin)`；顶部铜币 **29.9万→34.9万**（图 399/r1585，两件铜币道具均已从背包消失，选中跳到技术点数）；存档 7213→0、`coins['2']` **349513**、`resources['7'].stock` 349513.6。
- **type=80 基线（20:36:10，未实现时）**：选中「技术点数」（2020，19500/19500，图 401/r1588）→ 点「使用」→ **178 body=7 `10ac980108e40f`**（{1:2020,2:19500}）→ 服务端 `ITEM_USE_UNSUPPORTED` → 客户端错误弹窗“protoId: 178 errorCode: 1”（图 400/r1586；确定按钮(961,787)）。
- **技术点数 2020×19500（20:37:40，重启后）**：点「使用」→ `UseItem id=2020 number=19500 -> ok (lord-skill-point)`；背包中 2020 消失（图 402/r1589，选中跳到文化点数）；存档 `items['2020']`→0、`lord_skill_points={'techSkillPoints':19500}`；→ 主城展开菜单→**发展方略**(1568,874)→`Menu_NationalStgyMain`：顶栏技术点数显示 **1.95万**（图 403/r1592，技术改良树 1000/3000/6000 节点点亮；未使用前文化页顶栏为 0，图 404/r1593）。
- **文化点数 2021×19500（20:39:18）**：背包选「文化点数」（图 405/r1596，19500/19500）→ 点「使用」→ **178 body=7 `10ac980108e50f`**（{1:2021,2:19500}）→ `UseItem id=2021 number=19500 -> ok (lord-skill-point)`；存档 2021→0、`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`；再开发展方略→文化发展页：顶栏文化点数 **0→1.95万**、树节点点亮（图 406/r1599）。
- **发展方略交互探测（20:39:53 / 20:40:03）**：点击文化发展 1000 阈值节点(888,438) 与“1000”标签(776,519) 均无 UIName 弹窗、服务端无对应 C2S（仅周期 ClientPerformance）；改良选择（二选一）/重置按钮的功能与协议**未通**，留待后续专门轮次。

### 7.4 结论与边界
- E3 已实机：type=19 货币类（R97）、type=79 铜币道具（R115）、type=80 领主发展方略点数（R115，技术/文化）；type=11 训练加速服务端+单测（UI 被 C4 守卫）；建造/科技/治疗加速未实现。
- 发展方略（`Menu_NationalStgyMain`）本轮仅打通“点数池 + 展示”：E3 道具使用→552→UI 顶栏数值真实变化；改良选择/激活/重置与天赋树效果未实现（清单新增 H11 ⚠️）。
- 存档现状：`items` 中 7008/7213/2020/2021 均为 0；`coins['2']=349513`、`resources['7'].stock≈349513.6`；`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`。
