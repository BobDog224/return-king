# Round 162（2026-12-29）：D16 重置成功弹窗 `config nil` 根因定位（雕纹 attId 合法性）+ 552 字段健壮性 + 重置实机复验（199 测试）

## 0. 结论

- **目标**：收尾 R161 遗留——`PopupBox_EquipageResetSucc.lua:161 attempt to index a nil value (local 'config')` 是否因 3660 返还项结构不对。
- **根因（已定位，非 3660 问题）**：`PopupBox_EquipageResetSucc.lua`（R162 用 Frida 重新导出 Lua 堆 `analysis/r162mem/arena.bin`，base `0x2875e000000`；脚本已加载进内存）在 `line 36–210` 主 proto 中处理 `current.attrGroup`：
  - `config = mgr.cfg.GetArmCurveAttributeConfDataById(attId)`；随后用 `config.slotId`（disasm 295–331）。
  - R161 注入的合成 `attrGroup = [{attGroupId:1, attId:1}, {attGroupId:2, attId:2}]`：`attId=1/2` **不在 `ArmCurveAttributeConfData`**（合法行 id = 10101/10102/10201/10301/10401/20101…，见 `analysis/decrypted_pbin/ArmCurveAttributeConfData.pbin`，20 行）→ 返回 nil → 在 `line 161` 取 `config` 字段报错。
  - 换成合法 **attId 10101（武力攻击）/10102（谋略攻击）** 复验：报错变为 `ResetSucc.lua:160: attempt to index a nil value (field '?')`（另一处合成 `curveArrts` 字段仍不完整所致，如 `attVal`/`curValue`/`totalValue`/`attrUpLimit`），**`config nil` 不再出现** → 证明 3660 返还项与 `config nil` 无关。
- **重置主流程再次实机成功（18:35:10）**：`CSHeader type=3659 seq=36 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)` → 客户端 **「重置成功」**（图 739/r2552，百里剑/寻常一/属性槽/“点击屏幕继续”）；存档 arm2 仅剩 `uniqueId/confId/equippedHeroId/createdAt`、`items[25034]=1`。
- **健壮性修复**：`_hero_arms_info` 对 `refiningInfo.unlockedNodeId` 容错——若存档误写为 int 视作单元素列表（本轮一次注入误写 int 导致 552 构建 `TypeError: 'int' object is not iterable`、客户端报“连接服务器失败(1000011)”，修复后重连正常；如实记录）。
- **单测**：新增 `test_hero_arms_refining_attrgroup_emitted_round162`（552 arm field6 attrGroup `(1,10101)/(1,10102)`、field7 refiningInfo curNodeId=101、unlockedNodeId=[101]（int 容错）、usingCoreInfo{nodeId:101, coreItemInfo{25034:1}}）→ 198→**199 OK**。
- **遗留 ⚠️**：`ResetSucc` 在合成 attrGroup 数据下仍有 `line 160` 字段缺失报错（合成数据字段不全，非服务端主流程；真实雕纹 JSON 未还原，未继续）；同会话刷新延迟、符文石返还/冷却/次数、itemRet（雕纹材料）路径仅单测等 R161 边界保持。

## 1. 代码 / 测试

- `server/player_data.py::_hero_arms_info`：`unlockedNodeId` int/列表容错。
- `server/tests/test_protocol.py`：`Round159EquipArmsTests.test_hero_arms_refining_attrgroup_emitted_round162`（199 OK）。

## 2. 日志摘录（`analysis/r162_reset_succ_probe_live_log.txt` 6 行）

| 时间 | 事件 |
|---|---|
| 18:33:22 | Login_C2S（注入 unlockedNodeId=int 错误态 → 552 构建 TypeError，客户端“连接服务器失败(1000011)” r2550a） |
| 18:34:03 | 修复为 `[101]` 后重启重连成功（Login_C2S） |
| 18:35:10 | `CSHeader type=3659 seq=36 body=2 0802` → `ResetArms ok armsId=2 confId=200050 itemRet={} itemRetRefining={25034: 1}` → `S2C 3660 (31 bytes)` → 「重置成功」（r2552）+ `ResetSucc.lua:160` 合成字段报错 |
| 18:35:54 | 恢复干净存档重启后 Login_C2S → 主城（r2553） |

- logcat：`analysis/r162_reset_succ_probe_live_logcat.txt`（5 行：18:35:54 reconn succ；18:36:10–19 Close ResetSucc/Details/Equipage/IronShop）；关键行（18:34:29–18:35:05 打开 IronShop/Equipage/Details/ResetRight、18:35:10 `Open PopupBox_EquipageResetSucc` + `ResetSucc.lua:160`、18:33:22 连接失败等）见当时工具输出，已写入本证据 §0–§2。

## 3. 存档 / 干净态

- 本轮注入（基于 `_save_before_r161.json` 干净档）：arms 1–3；uid2 `equippedHeroId=18`、`hero18.last_equip_arm_id=2`、`refiningInfo{curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:25034,num:1}]}]}`、`attrGroup:[{attGroupId:1,attId:10101},{attGroupId:1,attId:10102}]`。
- 重置后：arm2 只剩 `uniqueId/confId/equippedHeroId/createdAt`；`items[25034]=1`。
- 收尾恢复 `_save_before_r161.json`（另存 `_save_before_r162.json`）核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / hero_arms=[] / 无 last_equip_arm_id / 无 25034**；退出重置成功→详情→列表→铁匠铺 5 层回主城（r2553）；服务端运行中。

## 4. 截图 739–740

- 739 合法 attId 下重置成功界面（r2552）
- 740 干净主城（r2553）

## 5. 下一批

D16 续：ResetSucc 合成 attrGroup 字段（`attVal/curValue/totalValue/attrUpLimit` 来源）与真实雕纹数据；符文石返还/冷却/次数；3655 拓印（InheritArm）、3618 分解（DecomposeArms）、3607 ForgeArms；精炼升级/雕纹/符文石镶嵌 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
