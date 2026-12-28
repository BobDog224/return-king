# C4 训练加速按钮 / E3 加速道具（训练加速 6003）证据 — Round 100（2026-12-28）

## 1. 目的
- 推进 E3 通用道具使用到「加速道具」（ItemConfData type=11；6003 训练加速 1 分钟 ×12 在背包）；
- 同时定位清单 C4「训练加速按钮/454 弹窗」长期缺口：为何点训练面板/建筑面板的「加速」没有弹窗/454 请求。

## 2. 服务端实现（本轮新增，已单测 / 未实机触发）
- `player_data.TRAIN_SPEEDUP_ITEMS`：ItemConfData type=11、useType=2 的训练类道具（field5=4 训练；field7=秒）：
  6003=60s、6040=300s、6041=3600s、6042=7200s、6043=28800s、6044=43200s、6045=86400s。
- `player_data.use_item`（178）扩展：
  - 货币类（type=19）保持原逻辑，返回 detail=`coin`；
  - 训练加速：要求存在进行中的训练队列（`soldier_num > gather_num`），否则 `NO_TRAINING_QUEUE`（不扣道具）；
    取结束最早的队列，把 `speed_up_ms += 秒数×数量×1000`、`last_gather_ms -= 同值`，随后 `advance_soldier_training(now)` 立即结算到期士兵（与 `CityEventSpeedUp` 训练分支同机制）；返回 detail=`train-speedup`；
  - 道具不足 `ITEM_NOT_ENOUGH`；建造/科技/治疗加速未实现 `ITEM_USE_UNSUPPORTED`。
- `game_logic` 178：成功回 `[552 RootAttrNtf, 179 {1:id,2:number}]`，note=`use-item-<detail>`（`use-item-coin` / `use-item-train-speedup`）；失败 179 error_code=1。
- 测试 `test_use_item_178_training_speedup_reduces_queue_and_gathers`：6003×2 + 训练队列（10 人/5s）→ 扣 2 个、`speed_up_ms=120000`、`gather_num=2`、`已有士兵+2`、存档重载保持；无队列 `NO_TRAINING_QUEUE` 不扣；不足 `ITEM_NOT_ENOUGH`。合计 **132 项全绿**。

## 3. 实机（17:03–17:08，默认配置）
- 17:03:36 城→剑士营→训练（`Menu_SoldierTraining`）；默认数量 559、消耗 5.59 万食物、预计 00:46:35（r1182）。
- 17:03:56 点「训练」：`155 body=14 08abce943010af04180728002000` → 服务端 `SoldierTraining queued queue=5 building=7 soldier=101001003 number=559 cost={2:55900} single_ms=5000` → `S2C 156`；存档 `soldier_train_queue` 出现 `{id:5, soldier_num:559, gather_num:0, single_ms:5000, end_ms:...+2795000}`；城市气泡“训练中 00:45:50”（r1186/r1191），训练面板显示“训练中 534 / 剩余时间 00:44:25”（r1193，图 334）。
- 17:04:15 打开背包→选中「训练加速 1分钟 ×12」（r1184/r1185，图 332）：右侧只有图标+说明“使用后减少计时器中1分钟剩余时间”，**没有“使用数量”滑块与“使用”按钮**（对比 7003 帝国有→可点使用），即背包无法直接使用加速道具。
- 17:05:48 建筑面板（训练中）点「加速」（r1191，图 333）：面板关闭，无 UI、无 454/145 请求。
- 17:06:16 / 17:08:17 训练面板点底部「加速」（r1193→r1194/r1195）：无 UI/无请求；**17:08:17 即时截图（r1195，图 335）捕到红色提示“今日可用加速不足，无法加速”**。
- 存档（17:08）：`soldier_train_queue` 仍在（已逐步 gather 士兵）；`items['6003']=12` 未消耗；另 R98/R99 后 `skill_points=310`、`hero15` 英杰激活等状态保持。

## 4. C4 根因定位（mem16，base 0x5a3a0000000，训练面板打开时 dump）
- 训练面板 `Menu_SoldierTraining.lua`（`./Module/Soldier/UI/Menu_SoldierTraining.lua.bytes`）L1431-1436：
  `if self.menuType ~= 'Speed' then return end; PopupBoxUIUtil.ShowSpeedUpPopupBox(UIName.PopupBox_SpeedupSoldier, self.building)` — 点「加速」确实调用了弹窗工具。
- `PopupBoxUIUtil.ShowSpeedUpPopupBox`（`./Util/PopupBoxUIUtil.lua.bytes` 0x5a3a08ee800 L280-381）：
  1. `maxHour = mgr.systemCfgData:GetSoldierMaxAllowedSpeedHourPerTime()`
  2. `usedHour = math.ceil((userAttr.query.userAttr.cityQueueInfo.usedTrainSoldierSpeedTimeToday or 0) / 3600000)`
  3. `remain = math.max(maxHour - usedHour, 0)`；**`remain == 0` → `UIUtil.ShowWarnMsg('Text_SpeedUpRunOutToday')` 并 return**（实机提示“今日可用加速不足，无法加速”即此分支）；
  4. 否则检查 `mgr.item:GetItemSpeedUp(IST_Speedup_Train)` 数量；若为 0 → `mgr.getPath:ShowView(37)` 并 return；
  5. 都满足才 `mgr.ui:ShowStackUI(UIName.PopupBox_SpeedupSoldier, building, ...)`，弹窗内才发 `454 CityEventSpeedUp`。
- 服务端 `_city_queue_info` 目前未下发 `usedTrainSoldierSpeedTimeToday`/`usedTrainSoldierSpeedTimeDayLimit` 等字段（proto_CityQueueInfo 字段 11/12/13/21；实机存档/Builder 未写），所以 usedHour=0；实机仍命中 remain==0 → 说明 `GetSoldierMaxAllowedSpeedHourPerTime()` 当前返回 0（或其配置/数据源为 0）。该 getter 的定义文件/数据源本轮未定位（mem16 源码扫描仅见调用处与函数名表；非 Cfg/Config/System/Util 命名脚本，需继续全量扫描或反查配置）。
- 结论：**C4 未修**；「训练加速按钮/454 弹窗」被客户端每日额度守卫拦截，且背包对训练加速不提供“使用”按钮。E3 训练加速服务端已就绪但**当前无可达 UI 入口**（仅单测），不标实机。

## 5. 残留 / 下一步
- C4：定位 `GetSoldierMaxAllowedSpeedHourPerTime` 实现与配置来源（systemCfgData）、或确认是否由服务端下发字段控制每日额度；若能令 remain>0，弹窗出现后校验 `454 CityEventSpeedUp` 的 speedUpType/speedUpSec/道具扣减路径（当前服务端 `CITY_EVENT_SPEED_UP_C2S` 训练分支只平移计时，不扣加速道具，届时需补扣 6003）。
- E3：加速道具（6003/6040-6045）服务端已支持 UseItem 178；待 C4 或背包使用入口打通后实机验证；建造/科技/治疗加速未实现。
- 训练队列：559 精锐剑士真实训练进行中（约 46 分钟，会自动逐人完成）；6003×12 未消耗；不影响存档一致性。
- 截图：331（r1183 训练开始 559）、332（r1185 背包训练加速无使用按钮）、333（r1191 建筑面板加速）、334（r1193 训练面板加速/进行中）、335（r1195 即时捕获“今日可用加速不足，无法加速”）。


## 6. Round 102（2026-12-28）：`GetSoldierMaxAllowedSpeedHourPerTime` 定位结果（未在 Lua 中定义）

- mem16（base 0x5a3a0000000）字符串 `GetSoldierMaxAllowedSpeedHourPerTime` 的 TString 仅 1 处（0xa465d8 附近同区），指向它的引用 7 处；其中作为 K 常量（tt=0x44）的仅 2 处：
  - `./Util/PopupBoxUIUtil.lua.bytes` 0x5a3a08ee800 L280-381（ShowSpeedUpPopupBox，调用方）；
  - `./Module/Item/UI/Menu_Package.lua.bytes` 0x5a3ad4f0600 L1193-1213（调用方）。
- 用 K 表索引反查 proto 归属：两处 K 引用分别属于上述两个调用方 proto，**没有任何 Lua 函数 proto 以常量形式定义该方法** → `mgr.systemCfgData:GetSoldierMaxAllowedSpeedHourPerTime` 不是已加载 Lua 脚本里的函数（可能为 C#/XLua 绑定或配置层方法），无法通过修改 Lua/服务端字段直接改变其返回值。
- 因此 C4 的 `remain = max(maxHour - usedHour, 0)` 中 `maxHour` 在本客户端为 0（实机 remain==0 命中 toast），且 `usedTrainSoldierSpeedTimeToday` 服务端未下发；C4 属**客户端/配置层边界**：需修改客户端配置表或官方修复，服务端侧暂无可达修正点。E3 训练加速 UseItem 178 服务端实现保留（仅单测，UI 入口被该守卫阻断）。
- 备注：`Menu_Package` 中同样调用该 getter，说明背包侧可能也有每日额度展示/判断；后续若找到 `systemCfgData` 配置表来源，可同时影响两处。

## 6. Round 120：C4 再调查——config 原值 48/240（非缺失）、守卫与取数代码重读、MiscConf 热更实验已回滚

### 6.1 实机复现（21:24–21:25；客户端冷启动 pid 1851；训练队列 1000 精锐剑士进行中）
- 主城剑士营 (955,483 命中上沿；(1000,625) 在部分镜头偏移时落空) → 建筑面板出现 **「加速」项**（升级/加速/训练/改造/移动，图 431/r1692）；点建筑面板「加速」→ 面板关闭、无 UIName、无 C2S（与 R100 一致：只有训练面板底部的加速走 `ShowSpeedUpPopupBox`）。
- 剑士营→「训练」(1304,625) → `Menu_SoldierTraining` 进行中状态：已有数量 3760、训练中 840、剩余时间 01:10:00、红色 ✕、底部黄色 **「加速」**(1495,991)（图 432/r1695）。
- 点「加速」→ 1 秒内弹出红色提示 **“今日可用加速不足，无法加速”**（图 433/r1696），无 454、无 `PopupBox_SpeedupSoldier`。

### 6.2 代码重读（mem22）
- `SystemConfigDataCenter.lua`：
  - `0x3b51cd8de00` L297-300：`miscConfList[1].soldierMiscConf.maxAllowedSpeedHourPerDay`（`miscConfList = mgr.cfg:GetMiscConf()`，OnInit/OnLoggedIn 赋值；nil→0）；
  - `0x3b51cd8de80` L303-306：`mgr.userAttr.query.userAttr.cityQueueInfo.usedTrainSoldierSpeedTimeDayLimit:Get() or 0`（另一个 used getter）；
  - `0x3b51cd8df80` L313-316：`miscConfList[1].innerCity.techMaxAllowedSpeedHourPerDay`（nil→0）。
- `PopupBoxUIUtil.ShowSpeedUpPopupBox`（`./Util/PopupBoxUIUtil.lua.bytes 0x3b51a9fe800` L280-381）训练分支：
  `maxHour = mgr.systemCfgData:GetSoldierMaxAllowedSpeedHourPerTime()`；
  `usedHour = math.ceil((mgr.userAttr.query.userAttr.cityQueueInfo.usedTrainSoldierSpeedTimeToday or 0) / 1000)`；
  `remain = math.max(maxHour - usedHour, 0)`；`remain == 0` → `UIUtil.ShowWarnMsg('Text_SpeedUpRunOutToday')`；
  否则 `math.floor(mgr.item:GetItemSpeedUp(IST_Speedup_Train)) == 0` → `getPath:ShowView(37)`；否则 `ShowStackUI(PopupBox_SpeedupSoldier, ...)`。
  （科技分支：`maxHour = GetTechMaxAllowedSpeedHourPerDay() * 3600`；`usedHour = ceil(usedTechSpeedTimeTodayMs/1000)`；`IST_Speedup_Tech`；否则 `PopupBox_SpeedupTech`。）
- `proto_CityQueueInfo` 全字段：**不存在 `usedTrainSoldierSpeedTimeToday`**（有 `usedTechSpeedTimeTodayMs(11)`、`usedBuildingSpeedTimeByPoolTodayMs(12)`、`usedBuildingSpeedTimeBySliverTodayMs(13)`、`usedTrainSoldierSpeedTimeDayLimit(21)`、`isDailyFill*PoolUsed(15-17)` 等）；服务端 `_city_queue_info` 未发 11/12/13/21 → 客户端该属性为 nil → usedHour=0；背包 6003×12 在包（`GetItemSpeedUp(IST_Speedup_Train)` 应 >0）。

### 6.3 关键更正：MiscConf 原值并非 0/缺失
- `analysis/ResMisc.pb`（配置表 FileDescriptorSet）解析：`MiscConf.soldierMiscConf`=field **6**（`SoldierMiscConf`），其 `maxAllowedSpeedHourPerDay`=field **8**(float)；`MiscConf.innerCity`=field **2**（`MiscInnerCityConf`），其 `techMaxAllowedSpeedHourPerDay`=field **4**(float)，另有 `buildingMaxAllowedSpeedPoolPerDay`=22、`buildingMaxAllowedSpeedSliverPerDay`=23(int32)。
- 核对 `analysis/decrypted_pbin/MiscConf.pbin` 与设备原始 `res/main/protobuf/cfg/pbin/MiscConf.pbin`（5893B，mtime 2026-12-26 23:24 安装时间）：`soldierMiscConf.maxAllowedSpeedHourPerDay = 48.0`、`innerCity.techMaxAllowedSpeedHourPerDay = 240.0` —— **配置原本有值**，R100 “maxHour=0/缺失”的推断不成立。
- 但实机仍命中 `remain == 0` 提示（usedHour=0、6003×12 在包）→ 推断客户端 `maxHour` 实际解析为 0（`miscConfList[1].soldierMiscConf` 取数/字段命名或 `GetMiscConf()` 结构问题），**真实根因仍未定位**。

### 6.4 热更实验与回滚
- 曾按上述字段号构造 `MiscConf_replace.pbin`（给 field6 子消息追加 field8=5.0、field2 追加 field4=5.0），加入 `HOTFIX_FILES` 经 1379 登录热更：设备 overlay 落盘成功（`.../res/cfg/protobuf/cfg/pbin_story/data_story_1004/MiscConf_replace.pbin` 5896B；logcat `[UpdateConfigMgr] update finish, file length>>>3`），但冷启动后点「加速」仍弹同提示（图 432/433）；且核对原值 48/240 后确认该补丁方向错误（还可能把 48 覆盖为 5）。
- **已回滚**：删除 `server/hotfix/MiscConf_replace.pbin`；`HOTFIX_FILES` 恢复 2 项（HeroRecruitGeneralPool / RecruitPoolPackageConfig）；`test_login_emits_rootattr_then_login` 断言恢复 2 项；删除生成脚本 `analysis/build_misc_hotfix.py` 与拉取对照文件；删除设备 overlay `MiscConf_replace.pbin`；服务端重启恢复旧热更集。**145 项测试全绿**（本轮净代码变更 = 0）。
- C4 仍 ❌；下一步：查 `mgr.cfg:GetMiscConf()` 生成/命名与 `miscConfList[1].soldierMiscConf` 可达性（或实机取 `miscConfList` 值），再决定修配置/协议路径。
