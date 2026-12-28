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
