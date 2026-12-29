# Round 182（2026-12-30）：E3 资源道具实机 ✅ / 建造·科技加速道具协议+单测 ⚠️；D16 雕纹 3651/3652 入口核查（仍不可达 ⚠️）（235 测试）

## 0. 结论

本轮两块工作：

1. **E3 通用道具使用扩展（ItemConfData 解密配置驱动）**
   - **资源道具（type=1/2/3/4，24 种：木材/食物/石头/黄金 × 6 档）实机 ✅**：背包选中 → 右侧「使用后获得木材/食物/石头/黄金」+「使用数量」滑块 +「使用」→ 确认框「确认使用道具 …」→ 确定 → 实抓 `178 UseItem_C2S{1:id,2:number}` → 服务端 `UseItem id=121 number=2 -> ok (resource)` → `552` 刷新 HUD/背包 → `179`。实机 5 次：121×2（木材 +20000→173万）、122×1（食物 +10000→186万）、123×1（石头 +10000→193万）、124×1（黄金 +10000→171万）、114×1（黄金 +1000→172万）；背包条目消失、HUD 与存档一致（r3003–r3011）。
   - **建造加速（type=11 f5=2：6020–6025）/ 科技加速（f5=3：6002,6030–6035）协议+单测；实机背包无「使用」按钮 ⚠️**：选中 6020（5分钟建造加速×2）右侧仅显示「使用后减少计时器中5分钟剩余时间」，无「使用数量/使用」按钮（r3005/r3006）——与 R100 训练加速同一客户端限制（加速道具由队列面板的 454 路径使用）；技能点道具 type=69（20000）同样无使用按钮（r3007）。服务端 `use_item` 已按自建规则实现：建造→`build_queue` 最早到期事件 `speed_up_ms += 秒×数量×1000` → `finish_due_queues`；科技→`castle_tech_queue` + `advance_castle_tech`；无活动队列回 `NO_BUILD_QUEUE`/`NO_TECH_QUEUE` 不扣道具；治疗加速 6050–6055（需治疗房舍 C5 未做）仍 `ITEM_USE_UNSUPPORTED`。
   - **注入活动队列的自然到期实机**：主城显示注入的建造升级倒计时「升级中 00:01:31」（r3001）；服务端 `CityEventFinish(castle-tech) queue=18 completed=[(101, 2)]`（01:00:12）、`CityEventFinish queue=1 completed=[7]`（01:02:42）→ 存档 building7 10→11、`castle_tech{'101':2}`。说明队列结算机制正常（自然到期，非道具加速）。
2. **D16 雕纹 `ChooseCurveProperty 3651/3652` 入口核查（仍不可达 ⚠️，未实现）**
   - 装备详情雕纹区：`m_BtnChange` 由模板 `pan_equipagecarveIcon_ugui` 创建并绑定 `OnClickBtnChange`（Menu_EquipageDetails chunk 575，按 `totalEffect` 命中置 Visible），但详情 prefab 的 `m_BtnCarve`（→`PopupBox_EquipageCarveExchange`）覆盖整个雕纹区。自动扫描 ~70 个候选点（4 槽图标/名字/数值/红点/标题/面板边缘）：几乎全部命中 Exchange（r2992），其余无响应；仅数值区个别点不触发任何弹窗 → `m_BtnChange` 不可点。
   - 转储 r182mem（客户端 pid 55255，arena 基址由 `/proc/55255/maps` 定位 `0x469ca000000`，1024MB，22.0s）：`PopupBox_EquipageCarveReplace` 仍未加载（仅注册表名）；`PopupBox_EquipageCarveResult` 仅 4 chunks（0/13/19–102/104–116），其中 `m_BtnChange` 只做 `SetVisible`，**无 `OnClickBtnChange` 绑定、无 `CarveReplace` 引用**；结果弹窗（r2996）4 张属性卡点击=「点击屏幕继续」关闭，红点/标题/数值均未触发 Replace。
   - 结论：**3651/3652 实机入口在本版本客户端不可达**（详情页被 Exchange 覆盖、结果弹窗无绑定、注册表有 `PopupBox_EquipageCarveReplace_UGUI` 但无法打开）；本轮未实现该协议处理器（保持 ⚠️），如实记录。

## 1. 配置（ItemConfData.pbin 解密，`analysis/decrypted_pbin`）

- **资源道具 type=1/2/3/4（useType f22=1）**：每类 6 档（field7=每份资源量）：
  - 木材 101=1、111=1000、121=10000、131=50000、141=100000、151=200000（display「木材」）
  - 食物 102=1、112=1000、122=10000、132=50000、142=100000、152=200000
  - 石头 103=1、113=1000、123=10000、133=50000、143=100000、153=200000
  - 黄金 104=1、114=1000、124=10000、134=50000、144=100000、154=200000
  - 资源 id 与存档 `p.resources` 对应：1=木材、2=食物、3=石头、4=黄金、7=铜币（`coins["2"]` 镜像）；客户端描述“使用后获得木材/食物/石头/黄金”。
- **加速道具 type=11（f22=2）**：field5=加速类别、field7=秒：f5=2 建造（6020=300、6021=3600、6022=7200、6023=28800、6024=43200、6025=86400）；f5=3 科技（6002=60、6030=300、6031=3600、6032=7200、6033=28800、6034=43200、6035=86400）；f5=4 训练（6003=60、6040–6045；R100 已实现）；f5=5 治疗（6050–6055；治疗房舍 C5 未做 → 不支持 ⚠️）。
- **技能点 type=69**：20000「技能点」（描述“可用于提升技能等级的技能点”，f22=9999）——背包无「使用」按钮，未实现。
- **自建规则 ⚠️**（官方服务端 178 处理未抓到）：资源道具 → `p.resources[id].stock += 每份×数量`（`resource_cap` 上限 clamp，与 settle_resources 一致）；建造加速 → 作用于 `build_queue` 剩余时间最早的活动升级（`ready_at=end_ms-speed_up_ms>now`），累加 `speed_up_ms` 后 `finish_due_queues` 立即结算（与 454 建筑分支同机制）；科技加速 → `castle_tech_queue` 同理 `advance_castle_tech`；无队列 → NO_BUILD_QUEUE / NO_TECH_QUEUE 不扣道具；数量不足 → ITEM_NOT_ENOUGH。

## 2. 实机记录（00:59–01:04；r2991–r3011；测试档 `_save_r182_item_test.json` = `_save_r179_stone_test.json` + 注入道具 121×2/122/123/124/114/6020×2/6021/6002×2/6030/6050 + 活动 build_queue(building7→11) 与 castle_tech_queue(tech101→2)）

| 时间 | 截图 | 事件 |
|---|---|---|
| 00:59–01:00 | r2991–r2996 | 详情雕纹区（4 槽 r2991）→ 点图标/名字等均开 `PopupBox_EquipageCarveExchange`（r2992 免费继承弹窗）→ 免费继承 3698 → 雕纹结束结果弹窗（r2996，4 卡）；点属性卡仅关闭；属性总览展开无更换入口（r2994） |
| 01:00:12 | r3001 | 登录后主城显示注入的建造升级「升级中 00:01:31」；`CityEventFinish(castle-tech) queue=18 completed=[(101, 2)]` |
| 01:00–01:02 | r2998–r3002 | 重进背包：可见注入道具（r3002：技能点、木材/食物/石头/黄金各 1 万、1 分钟×2/×12、5 分钟×2、1 小时×1、5 分钟×1/×1 等） |
| 01:01:56 | r3003/r3004 | 选「1万木材 ×2」（使用数量 2/2）→ 使用 → 确认 → **`178 seq=106 body=4 08791002`**（{1:121,2:2}）→ `UseItem id=121 number=2 -> ok (resource)` → `[552,179]`；HUD 木材 171万→**173万**、items 121→0（r3004） |
| 01:02:08 | r3005/r3006 | 选 6020「5分钟 建造加速 ×2」：右栏仅描述「使用后减少计时器中5分钟剩余时间」，**无使用数量/使用按钮**（r3005），点击底部无请求（r3006） |
| 01:02:42 | — | `CityEventFinish queue=1 completed=[7]`（注入建造队列自然到期）→ building7 10→11；build_queue 清空 |
| 01:03:01 | r3007 | 选「技能点」（20000）同样无使用按钮（仅描述） |
| 01:03:30 | r3008/r3009 | 选「1万食物」→ 使用 → 确认框 r3008 → 确定 → **`178 seq=131 body=4 087a1001`**（{1:122,2:1}）→ `ok (resource)`；食物 185万→**186万**、items 122→0（r3009） |
| 01:03:51 | — | 石头 123：**`178 seq=140 body=4 087b1001`** → `ok (resource)`；石头 192万→**193万**、items 123→0 |
| 01:04:05 | r3010 | 黄金 124：**`178 seq=144 body=4 087c1001`** → `ok (resource)`；黄金 170万→**171万**、items 124→0；r3010 HUD 173/186/193/171 万 |
| 01:04:29 | r3011 | 黄金 114（1000）：**`178 seq=154 body=4 08721001`**（{1:114,2:1}）→ `ok (resource)`；黄金 →**172万**、items 114→0 |

存档核对：`resources` 1=1732302 / 2=1862443 / 3=1931100 / 4=1720302（含自然产出增量）；`items` 121/122/123/124/114 均 0；`buildings[id=7].level=11`；`castle_tech={'101':2}`；build_queue/castle_tech_queue 清空。日志 13 行见 `analysis/r182_item_live_log.txt`。

## 3. 服务端/单测改动

- `server/player_data.py`：新增 `BUILD_SPEEDUP_ITEMS`（6020–6025）、`TECH_SPEEDUP_ITEMS`（6002,6030–6035）、`RESOURCE_ITEM_REWARDS`（24 种资源道具 → (资源key, 每份量)）；`use_item` 增加「资源 → 建造 → 科技」分支（在领主人点数之后、训练加速之前）；docstring 更新。
- `server/tests/test_protocol.py`：`EconomyTests.test_use_item_178_resource_build_tech_speedup_round182`：资源 121×2→+20000、122→+10000、123 触发 cap clamp、124→+10000、114→+1000、不足 ITEM_NOT_ENOUGH；建造 6020×1 完成 10→11 级/队列清空、无队列 NO_BUILD_QUEUE 不扣道具、6021 未完成时 `speed_up_ms=3600000` 且队列保留；科技 6002×1 完成 castle_tech['101']=2、无队列 NO_TECH_QUEUE；6050 → ITEM_USE_UNSUPPORTED 不扣；存档落盘核对。**234→235 OK**。
- 本轮无 game_logic 改动（178 分支通用，直接调用 `use_item`）。

## 4. 边界 ⚠️（如实标注）

- **建造/科技加速道具**：178 路径已实现+单测，但本版本客户端背包对 type=11 道具不显示「使用」按钮（与 R100 训练加速同一限制；队列面板走 454）→ **未实机**；实际队列加速入口仍为 `CityEventSpeedUp 454`（B6 已实机）。
- **技能点道具 type=69（20000）**：无使用按钮，未实现。
- **治疗加速 6050–6055**：需治疗房舍/伤兵（C5 未做）→ 仍 ITEM_USE_UNSUPPORTED。
- **资源道具数值/上限**：每份量来自官方 ItemConfData，但资源加算/上限 clamp 为自建；测试为注入（正常获取途径仍走各玩法奖励）。
- **雕纹 3651/3652**：入口不可达（详见 §0.2），未实现、未实机；协议 `{armId,propId,subsId}` 已确认。
- 实机测试档为注入（`_save_r182_item_test.json`），收尾恢复 `_save_before_r173.json`。

## 5. 证据

- 日志：`analysis/r182_item_live_log.txt`（13 行，00:59:53–01:04:29）
- 截图：`docs/screenshots/938-r182-…` … `951-r182-…`（14 张）+ `952-r182-clean-maincity-r3012.png`（收尾干净主城，势力 2,675/领地 0/0）
- 转储：`analysis/r182mem/arena.bin`（1024MB，本地不入库）；`analysis/r182_dump_mem.py`、`analysis/r182_maps.txt`
- 单测：`server/tests/test_protocol.py::EconomyTests.test_use_item_178_resource_build_tech_speedup_round182`
