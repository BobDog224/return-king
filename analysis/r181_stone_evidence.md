# Round 181（2026-12-30）：D16 符文石收尾 2——批量合成 `PopupBox_EquipageCameoBatch`（一次 4 对→4 石）/ 快速合成 / 合成界面上锁 实机 ✅（234 测试）

## 0. 结论

R180 已实机单对合成（3680/3681）与分解/锁定；本轮继续实机验证合成界面的其余功能（00:33–00:42，r2968–r2985；图 923–936）：

1. **批量合成实机 ✅**：合成界面顶部「批量合成」→ `PopupBox_EquipageCameoBatch`（筛选 / 排序「属性优先」「词条数量优先」/ 自动配对列表 / 每对预览 / 底部「(4/10)」「合成」）。4 对 8 枚石 → 确认「将使用8枚符文石合成4枚符文石，是否确认?」（r2976）→ 实抓 **`3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`** = 一次 4 对 `[(10,1),(4,5),(2,3),(7,8)]` → `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=[(11,112021,showId=11,rank=2,[propId4]),(12,112011,showId=5,rank=1,[propId4]),(13,112011,showId=6,rank=1,[propId2]),(14,112012,showId=8,rank=1,[])] stones_left=6` → 552（11917B 先）+ 3681（165B，resItems 4 项 new=[11,12,13,14]）→ **「合成成功」弹窗 4 张结果卡**（r2977：弈石·山/辉石·旭/辉石·曦/辉石·炽 + 状态「蒙尘」+ 属性行）→ 确定后列表刷新为 5 枚剩余/新石（r2979）。
2. **快速合成实机 ✅**：勾选「快速合成」（m_TogFast，r2981 ✔）→ 选 辉石·旭(12)+辉石·曦(13) → 合成 `3680 seq=59 body=6 1204100d080c`（{1:12,2:13}）→ `ComposeStone ok consumed=[12,13] results=[(15,112011,showId=7,rank=1,[{'propId':2,'propVal':0.25}])] stones_left=5` → 结果页直接呈现（r2982：辉石·晖/蒙尘/基础属性 英雄谋略 0.25，无逐帧动画等待）。
3. **合成界面「上锁」实机 ✅**：合成列表选中弈石·山（id11，r2984 底部出现「上锁/一键添加/添加」）→ 点「上锁」→ 实抓 **`3686 seq=73 body=4 080b1001`** = `{1:stoneId=11, 2:state=true}`（字段序与背包页 `10010803` 不同，proto 语义一致）→ `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552；存档 `stones[].locked=True`。
4. **结果页「去镶嵌」⚠️**：点击后仅 `Close Menu_EquipageCameoSynthesis` 回到铁匠铺（r2983），未跳转装备列表、未自动镶嵌；需手动 装备列表→装备详情→符文石槽 镶嵌（R179 已实机）。
5. **客户端批量弹窗的硬限制（本轮关键发现）⚠️**：`PopupBox_EquipageCameoBatch` 的排序比较器 `SortMatchTypeFirst`（函数 452–495，r181mem 反汇编）按每枚石构建 `heroA/heroB/troopA/troopB` 并直接索引：
   - 仅有英雄词条、无兵种词条 → `troopA` nil → `:483 attempt to index a nil value (local 'troopA')`（r2971）；
   - 仅有兵种词条、无英雄词条 → `heroB` nil → `:481 attempt to index a nil value (local 'heroB')`（r2973/r2978）；
   - 列表停在「无可合成的符文石」（计数仍 (8/10) 或 (4/10)）。
   实验：给每枚可合成石补同一兵种词条（propId 4 剑士武力攻击）后仍报 `heroB`（第 4 枚原只有兵种词条）；再给全部石统一配置「英雄谋略 propId2 + 剑士武力攻击 propId4」后列表正常渲染（r2974/r2975：4 对）并成功批量合成。**因此批量合成实机要求每枚可合成符石同时具备英雄词条与兵种词条**。
6. **合成产物词条与本限制的冲突 ⚠️**：我方 `compose_stone`（R180 自建规则，按官方 `ArmsStoneEntriesComposeConfData` 权重取 0/1/2 词条并继承输入并集）本轮批量产物为仅兵种词条（id11/12）、仅英雄词条（id13）、0 词条（id14）；确定后批量弹窗重渲染即因 `heroB` nil 再次空列表（r2978），但普通合成列表/结果页/保存均正常（r2979）。官方「词条类型/数量」语义未完全还原：批量预览显示每对结果「2词条 0% / 1词条 40% / 0词条 60%」（r2974/r2975）与配置 (1,1)=1000/8000/1000 不一致；单合成预览仍显示 10%/10%/10% + 「属性名字 9.99~99.99」。后续需对照官方合成语义，使结果词条更贴近（例如保证至少 1 英雄 + 1 兵种）并复核批量弹窗兼容性。

## 1. 实机时间线（r2968–r2985）

| 时间 | 截图 | 事件 |
|---|---|---|
| 00:33 | r2970 | 注入 10 枚测试石（6 方 r1 + 2 六角 r1 + 1 方 r0 + 1 方 r2），合成列表展示多枚辉石/弈石（每枚 1 词条） |
| 00:34:19 | r2971 | 点「批量合成」→ `PopupBox_EquipageCameoBatch`；`SortMatchTypeFirst:483 troopA nil` → 空列表 (8/10) |
| 00:36–00:37 | r2972/r2973 | 给全部可合成石加兵种词条（id4 原仅兵种 → 仍缺英雄）→ 重开批量弹窗 `:481 heroB nil` |
| 00:37–00:38 | r2974 | 全部石统一「英雄谋略+剑士武力攻击」→ 重开批量弹窗：列表 4 对（r2974 前 3 对；r2975 滚动见第 2–4 对）；每对预览 英雄谋略 0.50~2.00 / 剑士武力攻击 0.50%~2.00% / 词条 2词条 0%、1词条 40%、0词条 60% |
| 00:38:18 | r2976 | 点「合成」→ 确认框「将使用8枚符文石合成4枚符文石，是否确认?」 |
| 00:38:36 | r2977 | 点确定 → `3680 seq=33 body=24`（4 对）→ `ComposeStone ok consumed=[1,2,3,4,5,7,8,10] results=4` → 552+3681(165B) → `PopupBox_EquipageCameoSucc`「合成成功」4 卡（伴随 `:132 bad argument #1 to 'for iterator'` 客户端报错，展示正常） |
| 00:39:33 | r2978 | 点结果弹窗「确定」→ 批量弹窗重渲染剩余石 → `:481 heroB nil` → 空列表 |
| 00:39:56 | r2979 | 关闭批量弹窗 → 合成列表刷新：5 枚（弈石·山 r2 / 辉石·曦 / 六角无词条新石 / 辉石·晖 等） |
| 00:40:14–00:40:33 | r2980/r2981/r2982 | 勾选「快速合成」→ 选 12+13 → 添加 → 预览品质 3%/97% → `3680 seq=59 body=6 1204100d080c` → 新石 15（辉石·晖/英雄谋略 0.25）→ 结果页 r2982 |
| 00:40:47 | r2983 | 结果页「去镶嵌」→ 仅关闭合成界面回到铁匠铺（未跳装备列表） |
| 00:41:25–00:41:39 | r2984/r2985 | 重进合成 → 选 弈石·山 → 底部「上锁」→ `3686 seq=73 body=4 080b1001` → `ChangeStoneLockState ok stoneId=11 locked=True` → 3687+552；存档 locked=true |

## 2. 抓包与报文

- 批量合成：`3680 ComposeStone_C2S{2: repeated ComposeStoneItem{1:stoneId1, 2:stoneId2}}`，body 24B：
  `12 04 1001 080a | 12 04 1005 0804 | 12 04 1003 0802 | 12 04 1008 0807`
  = 4 个 field2 消息：`{stoneId2:1, stoneId1:10}`、`{stoneId2:5, stoneId1:4}`、`{stoneId2:3, stoneId1:2}`、`{stoneId2:8, stoneId1:7}`
  → `[(10,1),(4,5),(2,3),(7,8)]`（protobuf 字段顺序不固定，服务端按 field 号解析）。
- 快速合成单对：`3680 seq=59 body=6 1204100d080c` = `{stoneId2:13, stoneId1:12}` → `[(12,13)]`。
- 合成界面 3686：`080b1001` = `{1:stoneId=11, 2:state=true}`；背包页为 `10010803`（field2 在前）——两者语义一致，`equip_stone.change_lock_state` 按 field 号解析。
- 响应：批量 `[552(11917B), 3681(165B)]`，3681 体 4 个 `1a22` 项（`08 <id> 121e "Equipment_Stone_ComposeResult0"`）→ new=[11,12,13,14]；快速合成 `[552(11889B), 3681(57B)]` → new=[15]；上锁 `[3687(空), 552(11891B)]`。

## 3. 客户端脚本（r181mem 反汇编）

- 转储：`analysis/r181_dump_mem.py`（客户端 pid 53406，arena 基址由 `/proc/<pid>/maps` 定位为 `0x44b8c000000`，1024MB，22.0s，客户端存活）。
- `Menu_EquipageCameoSynthesis`：74 个 chunk；`OnClickBtnGoEquip`（结果页去镶嵌）等；`OnClickTogFast`（m_TogFast → m_FastFlag，只影响动画等待，请求体相同单对）；`OnClickTogLockCameo` → `RequsetCameoLockA2S`（3686）。
- `PopupBox_EquipageCameoBatch`：44 个 chunk；`_UpdatePanel`（chunk 201–235：筛选/配对/`SortMatchTypeFirst`/`RefreshCount`/`RefreshList`）、比较器 chunk 452–495（`SortMatchTypeFirst`：`conf.type`、`filterType`、`SPST_Hero`/`SPST_Troop`，locals `troopA/heroA/troopB/heroB`，第 481/483 行为 nil 索引点）、`RefreshList` chunk 334–393（`GetFitValueNumFirst`/`GetFitValueTypeFirst` + `table.sort`）、`OnClickBatch` chunk 569–600（`RequsetCameoComposeA2S`）、确认/奖励弹窗（chunk 553–610：`Equipment_Stone_ComposeBatchConfirm`、`0914_StoneComposeBatch`、`PopupBox_EquipageCameoSucc`/`PopupBox_EquipageCameoPlans`）。
- `PopupBox_EquipageCameoSucc`（批量结果弹窗）：转储时尚未加载（00:35 dump，00:38 打开），未反汇编；logcat：`PopupBox_EquipageCameoSucc.lua.bytes:132 in ListBox_OnShow: bad argument #1 to 'for iterator' (table expected, got nil)`（展示正常）。

## 4. 服务端与单测

- 服务端 **无需改动**：R180 的 `compose_stone` 已支持 repeated pairs（原子校验、一次多对、逐对按配置权重产结果、`[552, 3681]`）；本轮实机验证其批量路径与抓包一致。
- `server/tests/test_protocol.py` 新增 `Round179StoneTests.test_batch_compose_round181`：按实抓批量报文 `12041001080a120410050804120410030802120410080807` 验证 4 对解码 `[(10,1),(4,5),(2,3),(7,8)]`、`FakeRng([2,1,1,1,1,1,1,1])` 下结果 `new=[11,12,13,14]`、`desc=Equipment_Stone_ComposeResult0`、剩余 `[6,9,11,12,13,14]`、tid/rank/showId（112021/2/9、112011/1/5、112011/1/5、112012/1/5）与落盘；快速合成报文 `1204100d080c` 解码 `[(12,13)]`；`3686 080b1001` → 3687+552/locked；锁定后批量（替换一处 stoneId 为 11）整体拒绝 `STONE_LOCKED` 不改档。
- **233→234 OK**（`python -m unittest discover -s server\tests`）。

## 5. 边界 ⚠️（如实标注）

- **官方合成语义未完全还原**：结果 rank/词条数权重来自官方 `ArmsStoneComposeConfData`/`ArmsStoneEntriesComposeConfData`，但类型限制、tid/showId 映射、词条继承并集与 propVal 取大、`desc=ComposeResult0` 均自建；仅下发 `ComposeResult0`（「蒙尘」），传承/衍变/粹炼/点石成金 未实现；未做「结果属性值在 rank 区间重随」（批量预览显示 0.50~2.00 / 0.50%~2.00%，服务端仍沿用输入 propVal）。
- **批量合成对符石词条结构的客户端硬限制**：每枚可合成石须同时有英雄词条与兵种词条，否则 `SortMatchTypeFirst` 报 `troopA`/`heroB` nil、列表为空。我方合成产物可能为 0/1 词条（按自建规则），会触发该限制（r2978）→ 待与官方语义对照后决定是否调整合成结果词条规则（例如强制至少 1 英雄 + 1 兵种）。
- **客户端预览显示异常**：单合成 r2981 品质 ◆0%◆3%◆97%◆0% 与配置吻合，但「属性名字 9.99~99.99 100%」、词条 10%/10%/10% 仍异常；批量 r2974/r2975 词条 2/1/0 词条 = 0%/40%/60%（与 (1,1) 配置 1000/8000/1000 不符）；`RefreshRight` L561 / `EquipageCameoSucc` L132 客户端 Lua 报错（不影响合成结果/展示）。
- **结果页「去镶嵌」**：仅关闭合成界面回到铁匠铺，未自动进入装备列表或镶嵌（实测 r2983）。
- **未实机/未做**：`PopupBox_EquipageCameoBatch` 的「筛选」下拉、排序切换「词条数量优先」、「详情>」、`PopupBox_EquipageCameoPlans`；3684 自动分解（无 UI 入口，R180 已标注）；分享 `Menu_Share`；合成产物无词条时列表/卡片的空白属性行显示（r2979/r2977 第 4 卡）。
- 获取途径未做（测试档注入）；词条→英雄/部队属性、战力、评分未验证。

## 6. 证据

- 日志：`analysis/r181_stone_live_log.txt`（15 行，2026-12-30 00:32:49–00:41:39）
- 截图：`docs/screenshots/923-r181-…` … `936-r181-synthesis-after-lock-r2985.png`（14 张）+ `937-r181-clean-maincity-r2986.png`（收尾干净主城，势力 2,675/领地 0/0）
- 内存转储：`analysis/r181mem/arena.bin`（1024MB，本地不入库）；`analysis/r181_dump_mem.py`、`analysis/r181_maps.txt`
- 测试：`server/tests/test_protocol.py::Round179StoneTests.test_batch_compose_round181`
