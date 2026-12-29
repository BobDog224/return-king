# Round 160（2026-12-29）：D16 装备卸下实机闭环 + 装备重置/详情页勘查

## 0. 结论（卸下实机闭环 ✅）

- **卸下协议实抓（R159 边界补齐）**：已装备（曹操 18 穿百里剑 uid2）时，英雄页装备槽 → `Menu_Equipage`（英雄上下文）：右下「装配」按钮变为**红色「卸下」**；百里剑卡片左下显示**曹操头像 + “上次装备”**标签（图 726/r2514）。
  点「卸下」(有效命中 (1700,785)) → 客户端发 **`CSHeader type=3620 seq=35 body=4 10000812`** = `{1: heroId=18, 2: uniqueId=0}` → **`uniqueId=0` 表示卸下**（与 R159 装配 `10020812`={heroId=18, uniqueId=2} 同一协议）。
- **修复前**：服务端按 ARM_NOT_FOUND 拒绝（`EquipArms rejected hero=18 uid=0: ARM_NOT_FOUND`）→ 客户端弹 `protoId: 3620 errorCode: 1`（图 728/r2516）。
- **服务端实现（R160）**：`server/equip_arms.py::equip` 在 `uid == 0` 分支：把该英雄所有 `equippedHeroId==heroId` 的装备清 0、`h.pop("last_equip_arm_id")`，返回 ok + `removed`/`unequip=True`；`game_logic` 3620 成功回 `[3621 空 ack, RootAttrNtf(552)]`，日志 `EquipArms ok hero=18 uid=0 confId=0 teamType=0 heroIndex=0 prevArm=0 prevHero=0 removed=1 unequip=True`。
- **实机验证（图 726–730）**：
  - 18:15:26 `EquipArms ok ... uid=0 ... removed=1 unequip=True` → `S2C 3621`（21B）+ 552；存档 `hero_arms` 全部 `equippedHeroId=0`、`last_equip_arm_id` 清空。
  - 列表重开（18:15:46）：按钮回金色**「装配」**，百里剑卡片**曹操头像消失**（仅保留“上次装备”标签）（图 729/r2519）。
  - **552 显式 0 修复**：卸下后旧代码不再发 proto_Hero 48/68/74（552 对 optional 字段为合并语义，缺省不清旧值）→ 英雄页装备槽仍显示百里剑（r2518）；改为 `_hero_entry` **始终显式下发 48/68/74**（无装备=0）→ 重启重连（18:16:37 Login）后英雄页装备槽恢复空槽「剑+」（图 730/r2520）。
- **单测**：`Round159EquipArmsTests` 新增 `test_equip_arms_unequip_round160`（卸下清 equippedHeroId/last_equip、552 的 48/68/74=0；卸下后可再穿戴；未穿戴英雄卸下成功无副作用）→ 196→**197 OK**；原 R159 断言改为 0 值检查。
- **附带勘查（装备详情页）**：
  - 装备详情左下重置图标 (78,950) → **`PopupBox_EquipageResetRight` =「装备重置」界面**：文案“可以重置已培养的装备，重置后会将精炼和雕纹状态归零，卸下已镶嵌的符文石，并返还所有消耗材料和符文石。”；当前装备无培养时仅显示“尚未进行任何培养”（图 727/r2512），无重置按钮 → 未触发 3659 `ResetArms` C2S（需先有精炼/雕纹进度）。
  - 详情页其余按钮：`PopupBox_EquipageChange`=拓印（r2482）、`PopupBox_EquipageStory`/`PopupBox_EquipageMess`=图鉴/说明（r2483/r2484）；左侧「精炼」→ `Menu_EquipageRefine`（R159 误触已见）；「符文石」「雕纹」未逐个点开。
- **边界 ⚠️**：同会话内卸下后英雄页**即时**刷新未单独验证（r2518 见旧值 → 显式 0 修复后经重连 r2520 验证）；重连后从英雄页首次点装备槽偶发未响应（同会话二次实测未成功，未深究，如实）；改绑/换装仍仅单测；3618 分解、3659 重置、3655 拓印、3607 ForgeArms、3649–3654 Curve、精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒、礼盒/等级、限时池未实现；3D 模型/视频资源缺（R159 已知）。

## 1. 代码 / 测试

- `server/equip_arms.py`：`equip()` 增加 `uid == 0` 卸下分支（`removed`/`unequip`）；模块头补 R160 实抓说明；`unequip()` 辅助保留。
- `server/game_logic.py`：3620 成功日志追加 `removed=%s unequip=%s`。
- `server/player_data.py::_hero_entry`：48/68/74 始终显式下发（无装备 0），修复卸下后英雄页旧值残留。
- `server/tests/test_protocol.py`：`Round159EquipArmsTests` +1 测试（197 OK）；R159 的 `assertNotIn(74/68/48)` 改为 `== [0]`。

## 2. 日志摘录（`analysis/r160_equip_unequip_live_log.txt` 11 行）

| 时间 | 事件 |
|---|---|
| 18:11:30 / 18:13:12 | 注入 arms 1–3 → 重启服务端重连（Login_C2S） |
| 18:14:11 | `CSHeader type=3620 seq=35 body=4 10000812` → `EquipArms rejected hero=18 uid=0: ARM_NOT_FOUND` → `S2C 3621 (38 bytes) note=ARM_NOT_FOUND` → 客户端 `protoId: 3620 errorCode: 1` 弹窗（r2516） |
| 18:14:58 | 修复 uid=0 后重启服务端重连（Login_C2S） |
| 18:15:26 | `CSHeader type=3620 seq=25 body=4 10000812` → `EquipArms ok hero=18 uid=0 confId=0 teamType=0 heroIndex=0 prevArm=0 prevHero=0 removed=1 unequip=True` → `S2C 3621 (21 bytes) note=equip-arms hero=18 uid=0` |
| 18:16:37 | 显式 0 修复后重启服务端重连（Login_C2S）→ 英雄页空槽（r2520） |
| 18:18:20 | 恢复干净存档后重启重连（Login_C2S）→ 主城（r2522） |

- logcat：`analysis/r160_equip_unequip_live_logcat.txt`（1 行：18:18:20 reconn rsp succ）；其余关键行（18:13:13/18:14:59/18:16:37 reconn succ、18:13:29–18:13:38 关闭 ResetRight/Details/Equipage/IronShop、18:13:41 `Open Menu_HeroListN`、18:13:54 `Open Menu_Equipage`、18:15:40 `Close Menu_Equipage`、18:15:46 `Open Menu_Equipage`、18:16:53 `Close Menu_Equipage`）见当时工具输出，已写入本证据 §0。

## 3. 存档 / 干净态

- 备份：`analysis/_save_before_r160.json`（干净档）。
- 测试注入：`hero_arms` 1–3（200052/200050/200051）；随后注入 `equippedHeroId=18`、`hero18.last_equip_arm_id=2`（模拟已穿戴态，等价 R159 实机结果）。
- 卸下实测后：`hero_arms=[(1,200052,0),(2,200050,0),(3,200051,0)]`、`last_equip=[]`。
- 收尾恢复 `_save_before_r160.json` 并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / hero_arms=[] / 无 last_equip_arm_id / 无 talents / 无 talent_cores**；重连后主城（r2522）；服务端运行中（新代码）。

## 4. 截图 726–731

- 726 已装备列表：红色「卸下」+ 曹操头像/“上次装备”（r2514）
- 727 装备重置界面 `PopupBox_EquipageResetRight`：“尚未进行任何培养”（r2512）
- 728 修复前 3620 卸下被拒：`protoId: 3620 errorCode: 1` 弹窗（r2516）
- 729 卸下成功后列表：按钮回「装配」、卡片头像消失（r2519）
- 730 重连后英雄页装备槽恢复空槽「剑+」（r2520）
- 731 干净主城（r2522）

## 5. 下一批

D16 续：3618 分解入口/实现、3659 重置（需精炼/雕纹进度）、3655 拓印、3607 ForgeArms、Curve 3649–3654、精炼/符文石/雕纹、礼盒/等级、限时池 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
