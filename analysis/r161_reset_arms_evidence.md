# Round 161（2026-12-29）：D16 装备重置实机闭环——补 552 精炼/雕纹字段 + 3659 `ResetArms` 实抓 + 服务端返还/清零（198 测试）

## 0. 结论（重置实机闭环 ✅，3659 → 3660）

- **目标**：续 R160 勘查——`PopupBox_EquipageResetRight`（装备重置）需先有“培养”（精炼/雕纹/符文石）才出「重置」按钮；打通“注入精炼进度 → 重置 → 返还”链路并实现 3659。
- **发现 1（552 缺失培养字段）**：`_hero_arms_info` 原来只发 arms 的 1/2/3 字段；补发 `proto_HeroArms.refiningInfo(7)`（`proto_RefiningInfo{1:curNodeId, 2:unlockedNodeId, 3:usingCoreInfo, 4:isFullRefining}`）后，装备详情页左侧精炼显示 **“寻常一”**（r2530；对应 `ArmsRefiningConfig` 百里剑 200050 节点 101 “寻常一”）。
- **发现 2（重置页“培养消耗”来源）**：`PopupBox_EquipageResetRight` 的清单依赖 `refiningInfo.usingCoreInfo[].coreItemInfo[]`（`{itemId, num}`）：
  - 注入 `usingCoreInfo=[{nodeId:101, coreItemInfo:[{itemId:2999015, num:1}]}]` → 2999015 非 `ItemConfData` 合法道具 → `itemCfg nil` Lua 报错（r2532）；
  - 改为合法道具 **25034 熔火石 ×1** → 重置页显示“**培养消耗** 熔火石 ×1” + 宝石镶嵌槽 + 底部金色**「重置」**按钮（r2533）；HUD 顶栏熔火石 `0+`。
  - 另需 `proto_HeroArms.attrGroup(6)`（`{attGroupId, attId}`）：缺失时点「重置」在 `OnClickSure` 报 `attrGroup` nil（`PopupBox_EquipageResetRight.lua:188`）→ 补发后进入确认弹窗。
- **确认弹窗**（r2535）：文本“装备重置后，返还所有材料和装备碎片，卸下镶嵌的符文石。本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置？”（`HD_Equipage_ResetSureWindowInfo_NoCD`；`seasonResetCount` 缺省 0）。
- **实抓 3659**：点「确认重置」→ **`CSHeader type=3659(cmd3659) seq=27 err=0 body=2 0802`** = `{1: armsId=2}`（18:25:45，旧服务端 generic-empty 3660 → 客户端 `PopupBox_EquipageResetSucc` 打开报 `ResetSucc.lua:161 config nil`，但主画面已显示“重置成功”）。
- **服务端实现（R161）**：`server/equip_arms.py::reset_arm` + `game_logic` `t == 3659` 分支：
  - 解析 `armsId`（=装备 uniqueId）；不存在 → 3660 errorCode=1（不改档）。
  - 返还（自建 ⚠️，官方公式 AOEPBIN 未还原）：`itemRetRefining` ← `refiningInfo.usingCoreInfo[].coreItemInfo[]`；`itemRet` ← `curveInfo.totalCurveCosts[]`（雕纹材料）；符文石仅卸下（不返还 stones）。
  - 清空 `refiningInfo` / `curveInfo` / `attrGroup` / `stoneInfo`；返还道具加回 `p.items`；`3660 = {1: itemRet(ItemArray), 2: itemRetRefining(ItemArray)}`（非空才发）+ 552。
  - 不校验冷却/次数（`seasonResetCount` 未维护；自建放宽 ⚠️）。
- **实机（图 732–737）**：
  - 18:27:44 `CSHeader type=3659 seq=31 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes) hex=…12080a0608cac3011001`；存档：arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`（精炼/attrGroup 清零），`items[25034]=1`。
  - 客户端：显示 **「重置成功」**（r2538：百里剑/寻常一/属性槽/“点击屏幕继续”）；点继续回详情页（r2539，仍见旧“精炼 寻常一”→ 客户端缓存未即时刷新）；**关闭重开详情页 → 精炼显示“寻常”**（归零，r2540b）；**重开重置页 → “尚未进行任何培养” + HUD 熔火石 `1+`**（返还到账，r2540c）。
- **单测**：`Round159EquipArmsTests.test_reset_arms_round161`（新增）→ 197→**198 OK**：3659(2) → `[3660, 552]`；3660 field1 `{25035:2}`、field2 `{25034:1}`；arm 清 4 字段；items 25034 +1 / 25035 +2；552 无 field7/6；存盘重读无 refiningInfo；未知 armsId → 仅 3660 errorCode=1。
- **遗留 ⚠️**：`PopupBox_EquipageResetSucc.lua:161 config nil` 仍在打开成功弹窗时出现（返还明细项渲染——主界面“重置成功”已显示、重开界面数据已生效；疑 3660 返还项在弹窗中的字段/结构未完全对上，未继续定位）；重置后同会话内详情/重置页即时刷新未生效（关闭重开正常，客户端缓存）；符文石返还、冷却/次数（赛季前 2 次免费等）未实现；`itemRet`(雕纹材料) 路径仅单测（本轮注入只有精炼 usingCoreInfo）；3655 拓印 / 3618 分解 / 3607 ForgeArms / 3649–3654 未实现。

## 1. 代码 / 测试

- `server/player_data.py::_hero_arms_info`：补发 `attrGroup(6)` 与 `refiningInfo(7)`（含 usingCoreInfo(3)）。详情页精炼显示与重置页清单/确认回调依赖。
- `server/equip_arms.py`：新增 `_item_array`、`reset_arm()`。
- `server/game_logic.py`：`t == 3659` 分支（成功 `[3660, RootAttrNtf]`，日志 `ResetArms ok armsId=… confId=… itemRet=… itemRetRefining=…`）。
- `server/tests/test_protocol.py`：`Round159EquipArmsTests` +1（198 OK）。

## 2. 日志摘录（`analysis/r161_reset_arms_live_log.txt` 11 行）

| 时间 | 事件 |
|---|---|
| 18:25:45 | 首次实抓 `CSHeader type=3659 seq=27 body=2 0802` →（旧服务端）`S2C 3660 (21 bytes) note=generic-empty` → 客户端 `PopupBox_EquipageResetSucc` 打开 + `ResetSucc.lua:161 config nil` |
| 18:27:44 | 新服务端：`CSHeader type=3659 seq=31 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes) note=reset-arms uid=2 hex=…12080a0608cac3011001` |
| 18:27:45 | 客户端 `Open stack UI PopupBox_EquipageResetSucc` → 画面“重置成功”（r2538）+ 仍报 `config nil` |
| 18:28:04 | 点继续 → `Close PopupBox_EquipageResetSucc` → 回详情页（r2539 旧精炼显示） |
| 18:28:20–33 | 关闭重开：`Close/Open Menu_EquipageDetails` → `Open PopupBox_EquipageResetRight` → 精炼“寻常”（r2540b）、“尚未进行任何培养”+熔火石 1（r2540c） |
| 18:29:07 | 恢复干净存档重启后 `Login_C2S` → 主城（r2541） |

- logcat：`analysis/r161_reset_arms_live_logcat.txt`（5 行：18:29:08 reconn succ；18:29:23–32 Close ResetRight/Details/Equipage/IronShop）；其余关键行（18:23:05 ResetRight `itemCfg nil`、18:24:21 `attrGroup` nil、18:25:45 `Open PopupBox_EquipageResetSucc` + `config nil`、18:27:45 同、18:28:04 Close ResetSucc 等）见当时工具输出，已写入本证据 §0。

## 3. 存档 / 干净态

- 备份：`analysis/_save_before_r161.json`（干净档）。
- 测试注入：`hero_arms` 1–3；uid2（200050 百里剑）`equippedHeroId=18`、`hero18.last_equip_arm_id=2`、`refiningInfo{curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:25034, num:1}]}]}`、`attrGroup[{attGroupId:1,attId:1},{attGroupId:2,attId:2}]`。
- 重置实测后：arm2 只剩 `uniqueId/confId/equippedHeroId/createdAt`；`items[25034]=1`。
- 收尾恢复 `_save_before_r161.json` 并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / hero_arms=[] / 无 last_equip_arm_id / 无 25034**；主城（r2541）；服务端运行中（新代码）。

## 4. 截图 732–738

- 732 详情页：注入 refiningInfo 后精炼显示“寻常一”（r2530）
- 733 重置页：培养消耗 熔火石 ×1 + 「重置」按钮（r2533）
- 734 重置确认弹窗（r2535）
- 735 「重置成功」界面（r2538）
- 736 重置后重开详情页：精炼“寻常”（r2540b）
- 737 重置后重开重置页：“尚未进行任何培养” + HUD 熔火石 1（r2540c）
- 738 干净主城（r2541）

## 5. 下一批

D16 续：ResetSucc `config nil`（3660 返还项结构）/符文石返还/重置冷却与次数（seasonResetCount、resetExpireSec）；3655 拓印（InheritArm）、3618 分解（DecomposeArms）、3607 ForgeArms；3649–3654 Curve；精炼升级/雕纹/符文石镶嵌；礼盒/等级；限时池 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
