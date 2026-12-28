# H11 领主「发展方略」（技术改良 / 文化发展）证据 — Round 115–116（2026-12-28）

## 1. 背景与入口

- Round 115 由背包使用 2020 技术点数 / 2021 文化点数（UseItem 178，type=80）打通 `lordInfo.lordSkillInfo` 点数池；
  主城展开菜单（1686,1034）→ **发展方略**(1568,874) → `Menu_NationalStgyMain`（图 403/r1592、图 406/r1599）；
  左侧两个页签：**技术改良**、**文化发展**；右上「200 帝国币 重置」。
- Round 115 末探测节点/阈值点击无反应，实为点击坐标未落在节点图标中心（图标约在 (798,369) 等位置）；Round 116 精确点击后打开：
  - 节点点击 → `PopupBox_NationalStgyLearn`（节点名称/描述/效果：如野外集训 全兵种训练速度 +10%、战斗力 +1000）；
  - 「发展文化」/「发展技术」→ `PopupBox_Common2_h` 确认框：“是否确认发展【野外集训】，发展该文化后将无法发展同级其他文化”；
  - 「确定」→ **260 `SetSkillGroup_C2S_Msg`**；「重置」→ `PopupBox_CommonDiamondConfirm_UGUI`：“是否消耗 200帝国币 重置文化？”→「确定」→ **256 `ResetSkillGroup_C2S_Msg`**。
- 取证说明：本轮尝试在 `Menu_NationalStgyMain` 打开时再抓 1GB Lua 堆（`/proc/59234/mem`），本机 MuMu 上 `dd` 读任意进程 `/proc/<pid>/mem` 均 `I/O error`（连 `/proc/1/mem` 也失败），改用“实机交互抓包 + 配置表/协议描述符”定位；未新增内存 dump。

## 2. 协议（实机 + proto 描述符）

| 协议 | 名称 | 请求体（实机） | 解析 | 应答 |
|---|---|---|---|---|
| 260 | `SetSkillGroup_C2S_Msg {1:int32 skillId, 2:bool isFull}` | `08c5d5031000` | {1: 60101 野外集训, 2: 0} | 261 `SetSkillGroup_S2C_Msg`（空）+ 552 |
| 260 | 同上 | `08a9d6031000` | {1: 60201 战时急救, 2: 0} | 同上 |
| 260 | 同上 | `08c6d5031000` | {1: 60102 空间管理, 2: 0} | 同上 |
| 260 | 同上 | `08b587031000` | {1: 50101 攻城掠地, 2: 0} | 同上 |
| 256 | `ResetSkillGroup_C2S_Msg {1:LordSkillTreeType type}` | `0802` | {1: 2 = LSGT_Culture 文化} | 257 `ResetSkillGroup_S2C_Msg`（空）+ 552 |

- 服务端原对 260 走 generic-empty（只回 261 空 ack、无 552），对 256 无处理（0x10 未配）；客户端点「确定」后无任何变化（r1613/r1633）。
- 客户端读取 `userAttr.lordInfo(18).lordSkillInfo(3)`：
  - 点数：`techSkillPoints(6)` / `cultureSkillPoints(7)` / `focusSkillPoints(8)`（`LordDataCtrl 0x3b51cfb1900 L823-837`）；
  - 已发展节点：`skillTreeGroup(5)` repeated `proto_SkillTreeGroup {1:id enum LordSkillTreeType(1=Tech,2=Culture), 2:skill repeated proto_TechSkill}`；`proto_TechSkill {1:id, 2:level, 3:occupiedQueueID, 4:isEffet, 5:effectLv}`；
  - 另有 `techLevel(9)` / `cultureLevel(10)`；以及 cleared/deleted 伴随字段 `skillTreeGroup_deleted(2005)`、`skillTreeGroup_is_cleared(4005)`。
- **关键坑**：552 对 repeated 字段是“按 id 合并追加”，空列表不会清客户端缓存。首次实现 256 重置后只回 552（无 skillTreeGroup），结果顶栏帝国币已扣（1000002044→1000001844）但树上旧 ✓ 仍在（图 414/r1636）。修复：`_lord_skill_info` 先发 `skillTreeGroup_is_cleared(4005)=true` 再写当前已发展节点；重连（图 415/r1637）与二次重置（图 417/r1640）均确认 ✓ 正确清除。

## 3. 配置（`analysis/decrypted_pbin/LordSkillBaseConfigData.pbin` 59 行 → 方略节点 40 行）

- 技术改良（`LSGT_Tech=1`）：50101–51002，10 层 × 2 选 1；文化发展（`LSGT_Culture=2`）：60101–61002，10 层 × 2 选 1。
- 每层门槛 field16（点数累计、不消耗）：1000 / 3000 / 6000 / 10000 / 15000 / 20000 / 25000 / 30000 / 40000 / 50000。
- 节点行：`1=id, 7=名称文本, 8=描述文本, 15=树类型, 16=门槛, 13=1(等级), 10/17=图标, 2=效果{1:等级, 6:上限文案, 8:战斗力, 15:属性/增益 id(varint), 16:数值(double)}`。
  - 60101 野外集训：attr=3000、value=0.1（全兵种训练速度 +10%）、power=1000；
  - 60102 空间管理：attr=3012、value=1000（全兵种训练数量 +1000）、power=1000；
  - 60201 战时急救：attr=3100、value=0.2（伤兵治疗速度 +20%）、power=1000；
  - 50101 攻城掠地：attr=20600、value=0.2（攻打资源点时攻击 +20%）、power=1000。
- 行数据已固化到 `server/lord_skill_data.py`（`LORD_SKILL_NODES` 40 项、`LORD_SKILL_TIERS`、`LORD_SKILL_TREES`）。

## 4. 服务端实现（Round 116）

- 新增 `server/lord_skill_data.py`：40 节点表（tree/tier/threshold/attr/value/power/name/desc）+ `lord_skill_node()`、`lord_skill_tier_nodes()`。
- `server/player_data.py`：
  - `Player.lord_skill_learned: dict[str,int]`（skillId(str)→1）；
  - `learn_lord_skill(p, skill_id, is_full=False)`：未知节点 `SKILL_NOT_FOUND`；已发展 `ALREADY_LEARNED`；对应点数池 < 门槛 `POINTS_NOT_ENOUGH`；同树同层已有其他节点 `TIER_ALREADY_CHOSEN`；层>1 且同树上一层未发展 `PRE_SKILL_NOT_LEARNED`；成功记入 `lord_skill_learned`（点数不扣）；
  - `reset_lord_skill_group(p, tree)`：树非 1/2 → `SKILL_TREE_INVALID`；该树无已发展节点 → `NOTHING_TO_RESET`；帝国币(COIN_SILVER=15) < 200 → `COIN_NOT_ENOUGH`；成功扣 200 帝国币并移除该树节点（点数不变）；`LORD_SKILL_RESET_COST=200`；
  - `_lord_skill_info(p)`：`4005 is_cleared=true` → 6/7/8 点数 → `5 skillTreeGroup`（按树下发 `proto_TechSkill{1:id,2:level=1,4:isEffet=1}`）→ `9 techLevel` / `10 cultureLevel`（自建规则：按点数 ≥ 门槛推导的层数 0..10）。
- `server/game_logic.py`：`t==256` → `[552, 257]`（note `reset-skill-group:<tree>`；失败回 257 `error_code=1`）；`t==260` → `[552, 261]`（note `set-skill-group:<id>`；失败回 261 `error_code=1`）。
- 单测（+2 → **143 项全绿**）：
  - `test_lord_skill_260_learn_tree_exclusivity_and_lord_skill_info`：门槛不足/未知/跨层拒绝；60101→502…（552 skillTreeGroup={2:[60101]}、cultureLevel=5、techLevel=0、点数不扣）；60102 同级互斥；60201/60301 逐层成功；60202 互斥、60101 重复；重载保持；
  - `test_lord_skill_reset_256_clears_tree_and_costs_silver`：256{2}→清文化留技术、coins[15] 1000→800、`4005 is_cleared=true`、点数不变；空树 NOTHING_TO_RESET；256{1} 清技术；非法树；余额不足 COIN_NOT_ENOUGH 不扣不清；补足后成功并重载保持。

## 5. 实机时间线（20:41–20:51；客户端冷启动 pid 59234；服务端 20:46/20:49/20:50 重启载入新代码）

- 20:42:56 文化发展第 1 层节点 (798,369) → `PopupBox_NationalStgyLearn`（图 407/r1611：野外集训、+10% 训练速度/+1000 战斗力）→ 20:43:05「发展文化」→ `PopupBox_Common2_h`（图 408/r1612：“是否确认发展【野外集训】，发展该文化后将无法发展同级其他文化”）→ 20:43:17「确定」→ **260 `08c5d5031000`**（此时服务端 generic-empty，无 552 → 画面无变化，r1613）。
- 20:46:50（服务端 20:46 重启含 260 实现后）点 60101 → 发展文化 → 确定 → **260 `08c5d5031000`** → `SetSkillGroup skill=60101 isFull=False -> learned (total=1)` → 552+261；画面：60101 出现绿色 ✓、右侧「已发展该文化」、同级 60102 变灰（图 409/r1624）；点空白关闭面板：树上 ✓、60101 高亮、重置按钮变黄（图 410/r1627）；存档 `lord_skill_learned={'60101':1}`、点数仍各 19500。
- 20:47:30 点第 2 层节点 (1146,348) → `PopupBox_NationalStgyLearn`（战时急救，图 411/r1628）→ 发展文化 → 确定（20:47:44）→ **260 `08a9d6031000`** → `SetSkillGroup skill=60201 isFull=False -> learned (total=2)`；画面 60101/60201 双 ✓、两处同级备选变灰（图 412/r1630）；存档 `{'60101':1,'60201':1}`。
- 20:48:19 点「重置」(1560,150) → `PopupBox_CommonDiamondConfirm_UGUI`（图 413/r1632：“是否消耗 200帝国币 重置文化？”）→ 20:48:31 确定 → **256 `0802`**（此时服务端未实现，generic → 无变化）。
- 20:49:45（服务端 20:49 重启含 256 实现后）重置 → 确定 → **256 `0802`** → `ResetSkillGroup tree=2 -> reset (cost silver=200, silverLeft=1000001844, learnedLeft=0)`；顶栏帝国币 1000002044→1000001844、但树上旧 ✓ 仍在（图 414/r1636，缺 is_cleared 的实机证据）。
- 20:50:56（服务端 20:50 重启含 `4005 is_cleared` 修复后，重连即清 ✓，图 415/r1637）点同级另一项 60102「空间管理」(787,672) → 发展文化 → 确定 → **260 `08c6d5031000`** → `SetSkillGroup skill=60102 isFull=False -> learned (total=1)`；画面 60102 ✓、60101 变灰、右侧“全兵种训练数量 +1000 / 战斗力 +1000”+「已发展该文化」（图 416/r1639）；存档 `{'60102':1}`。
- 20:51:15 再次「重置」→ 200 帝国币确认 → **256 `0802`** → `ResetSkillGroup tree=2 -> reset (cost silver=200, silverLeft=1000001644, learnedLeft=0)`；画面 ✓ **原地消失**、重置按钮回灰、顶栏帝国币 1000001644（图 417/r1640）。
- 20:51:41 切到「技术改良」页签 → 50101「攻城掠地」→ 发展技术 → 确定 → **260 `08b587031000`** → `SetSkillGroup skill=50101 isFull=False -> learned (total=1)`；画面 50101 ✓、右侧“攻打资源点时攻击 +20% / 战斗力 +1000”+「已改良该技艺」（图 418/r1642）；存档 `lord_skill_learned={'50101':1}`。

## 6. 最终存档状态

- `lord_skill_learned={'50101':1}`（技术改良 1 层「攻城掠地」已发展；文化树为空）；
- `lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`；
- `coins['15']=1000001644`（两次重置各 -200：1000002044→1000001844→1000001644）；`coins['2']≈349513`（铜币）；
- 其余（英雄/道具/建筑）不变。

## 7. 残留 / 边界（H11 保持 ⚠️）

- **节点数值效果未接入公式**：配置里的 attr/value/power（训练速度、训练数量、治疗速度、资源点攻击/防御、产量、战斗力等）已固化在 `lord_skill_data.LORD_SKILL_NODES` 并随 552 记录，但尚未接入训练时长、战斗结算、资源产量、势力/战斗力等计算；当前效果仅为“已发展状态 + UI 效果文案”。后续逐项接入并实机对照。
- `isFull` 语义未知（实机请求恒为 0）；未观察到其它取值路径。
- `techLevel/cultureLevel` 为自建规则（按点数门槛推导层数），待官方对照；`focusSkillPoints`（传承点数/2022）无对应节点表（`LordSkillBaseConfigData` 仅有 tech/culture 40 节点），未做。
- 技术树重置（256 `{1}`）仅单测覆盖，未实机点（流程同文化树）；重置花费固定 200 帝国币（未发现次数/折扣规则）；「今日不再提醒」为客户端行为。
- 节点前置是否严格要求“逐层”由实机+单测按“层 N 需同树层 N-1”实现；官方若允许跳层需再对照。

## 8. Round 117：节点数值效果接入（训练速度 / 屯兵上限 / 城市产量 / 战斗力 + buffer 下发）

### 8.1 效果字段解码（LordSkillBaseConfigData field2 = {attr(buffer id), value, power}）
- 3000 训练速度：60101 野外集训 value 0.10（全兵种训练速度 +10%）；
- 3012 屯兵上限（= 服务端 BUFFER_ID_ARMY_TRAININGCAPACITY）：60102 空间管理 value 1000（全兵种训练数量 +1000）→ 屯兵上限 6000→7000；
- 1089 食物 +8000/小时（50201 农耕）、1090 木材 +8000/小时（50202 伐木斧）、1091 石头 +8000/小时（50501 采石术）、1092 黄金 +8000/小时（50502 淘金术）；
- 战力：每节点 power=1000（面板“战斗力 +1000”）；其余 attr（20600/20630 资源点攻防、20800/20830 蛮族攻防、3100 治疗速度、1324/1325 理财、1321/1322 采集、1072 全产量%、…）暂未接入对应系统（G6 资源点战斗/治疗/理财/采集等未做）。

### 8.2 服务端改动（Round 117）
- `player_data.py` 新增：`LORD_SKILL_TRAINING_SPEED_ATTR=3000`、`LORD_SKILL_PRODUCTION_ATTRS={1089:2,1090:1,1091:3,1092:4}`、`lord_skill_learned_nodes()`、`lord_skill_attr_sum()`、`lord_skill_power_bonus()`、`lord_skill_production_rate_bonus()`。
- `start_soldier_training`：屯兵上限检查 `ARMY_TRAININGCAPACITY + attr3012 之和`；单兵时长 `round(cost_sec*1000/(1+attr3000 之和))`（精锐剑士 5000ms → 4545ms）。
- `settle_resources` 与 `build_resource_attr`：资源 rate 加 `每小时产量加成/20`（50201 食物 360→760 → HUD 语义 +15200/h；结算 1h 食物 +15200、其余 +7200）；`build_resource_attr` 增发 `resources_is_cleared(4003)=true` 清 repeated 缓存。
- `_power_info`：`totalPower(1) = p.power + lord_skill_power_bonus(p)`（每节点 +1000，不写入 p.power，避免 recalc 覆盖）。
- `_client_buffer_cache`：把已发展节点的 `(attr, value)` 叠加进 buffer 列表（同 id 累加：3012 6000+1000=7000；新增 3000=0.10、1089=8000.0 等）。
- `game_logic` 260/256 不变；单测 +1 → **144 项全绿**（`test_lord_skill_effects_training_production_power_and_buffers`：buffer 3012 7000/6000、6995+5 可/不可训练、60101 single_ms 4545 vs 5000、efficiencyPerSec 食物/石头 760 与木材/黄金 360、结算 1h 食物/石头 +15200 木材/黄金 +7200 铜币 +1、totalPower +2000、重置后加成归零）。

### 8.3 实机（20:56–21:00；客户端 pid 59234；服务端 20:56/20:58 重启载入效果代码）
- 20:56:26 技术改良页点第 2 层节点 → `PopupBox_NationalStgyLearn`（图 419/r1651：农耕，“每小时食物产量 +8000、战斗力 +1000”，按钮「改良技术」）→ 20:56:34 `260 body=6 089988031000`（{1:50201,2:0}）→ `SetSkillGroup skill=50201 isFull=False -> learned (total=2)`；存档 `lord_skill_learned={'50101':1,'50201':1}`（图 420/r1652）。
- **产量效果实测（存档 tick 对账，21:00）**：读 `server/data/players/player-7116277387.json` 两次（间隔 45s；`last_settle_ms` 差 60096ms）：木材/石料/黄金各 +120.1 → **≈7200/小时**（= 360×20）；**食物 +253.8 → ≈15200/小时**（= 7200+8000）→ 50201 农耕 +8000/小时 在真实 tick/结算中生效。
- **HUD 文案边界**：主城顶栏仍显示 各资源 “+7200”（图 421/r1655；学 50201 后重启重连、含 `resources_is_cleared(4003)` 与 buffer 1089=8000 下发后仍为 +7200）→ “+N/h” 文案由客户端本地计算，不读服务端 `resourceAttr.efficiencyPerSec`，也不随 buffer 1089/4003 变化；服务端侧 `efficiencyPerSec` 已按 760 下发、结算已 +15200/h（存档对账为证）。HUD 文案与官方的对应关系留待后续（可能由建筑/科技等客户端配置驱动）。
- **未实机项**：60101 训练速度（single_ms 5000→4545）与 60102 屯兵上限（buffer 3012 7000、上限检查 7000）仅单测——本轮尝试点主城建筑开 `Menu_SoldierTraining` 未命中兵营（多次点击候选位置无 UIName/无 C2S），未取得训练面板实机对照；战斗力 +1000 已计入 `powerInfo.totalPower`（单测），UI 展示位置未定位。上述在清单 H11 中如实标注。

### 8.4 存档状态
- `lord_skill_learned={'50101':1,'50201':1}`；`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`；`coins['15']=1000001644`；食物库存约 152.5 万（增长中）。

## 9. Round 118：训练面板实机对照（60102 屯兵上限 → buffer 1253 修复）+ HUD 产量文案根因定位

### 9.1 剑士营训练面板入口（实机确认）
- 冷启动后主城点击 **剑士营 (1000,625)** → 建筑面板（`剑士营` Lv10：升级/训练/改造/移动，图 422/r1660）→ 点「训练」(1307,554) → `Menu_SoldierTraining`（图 423/r1661）。
- 注意：从发展方略等界面返回后镜头会偏移/单击不响应，坐标 (1000,625) 仅在冷启动默认镜头下稳定；本轮多次尝试后确定「冷启动→(1000,625)→(1307,554)」为可靠路径。
- 基线（已有 3600 精锐剑士 + 800×3 其他兵种 = 6000）：训练面板显示 **“士兵总数已达当前屯兵上限：6000”** + 黄色按钮「提升屯兵上限」，无数量滑块/训练按钮（图 423/r1661、图 425/r1674）。

### 9.2 60102 空间管理（attr 3012 +1000）实机失效与修复
- 21:04:53 实机学 60102 空间管理（`PopupBox_NationalStgyLearn` 图 424/r1663：全兵种训练数量 +1000、战斗力 +1000）→ `260 08c6d5031000` → `SetSkillGroup skill=60102 isFull=False -> learned (total=3)`、存档 `{'50101':1,'50201':1,'60102':1}`。
- 但 21:07/21:09 冷启动后训练面板仍显示 **6000**（图 425/r1674）——服务端 `_client_buffer_cache` 已发 `3012=7000` 且加了 `buffer_is_cleared(4001)=true`（服务端解码 `_client_buffer_cache` 确认 3012=7000、4001 清缓存），客户端仍 6000。
- **根因**：训练面板“士兵总数已达当前屯兵上限”文案绑定的是 **累积士兵上限 buffer 1253**（`BUFFER_ID_ACCUMULATESOLDIERS_LIMIT`，服务端基础值 6000），不是 3012；3012 只影响 `GetTrainLimitNum` 另一路。
- **修复**：`_client_buffer_cache` 把 `attr3012` 的加成同额加到 **1253**（3012 仍 7000、1253 6000→7000）；同时保留 `4001 is_cleared` 清缓存。单测补断言 `buffers().get(1253)==7000`（60102）/`6000`（无）→ **144 项全绿**。
- **修复后实机（21:12 冷启动 pid 64741）**：训练面板不再显示“已达上限”，出现完整训练区：**数量 1000、消耗 10万食物、按钮「01:23:20 训练」**（图 426/r1675；1000×5000ms=5000s=01:23:20，基础速度无 60101）。点「训练」→ **`155 body=14 10e80718072000280008abce9430`** → `SoldierTraining queued queue=5 building=7 soldier=101001003 number=1000 cost={2: 100000} single_ms=5000 oneclick=0 barrack=0`（21:12:23）；存档 `soldier_train_queue=[{queue_type:5, soldier_id:101001003, soldier_num:1000, single_ms:5000}]`、食物 1528814→1428814（-10万）；主城剑士营气泡「训练中 01:23:02」（图 427/r1677）。

### 9.3 HUD “+N/h” 产量文案根因（mem22 反汇编，仍未变）
- `./UI/Pan_TopNCommonL.lua.bytes` `0x3b5207b5480` L28-51：遍历 `sceneUserAttr.resourceAttr.resources`，按资源 id 汇总 `efficiencyPerSec(+shadowArmyPerSec / resourceLandEfficiency)` 构成输出缓存（`_previousResourceOutput`）。
- `./Module/PlayerBaseInfo/PlayerResCtrl.lua.bytes` `0x3b51cd82780` L283-309（城内 `GetResOutputPerHour` 类函数）：`commonEfficiency + efficiencyPerSec * GetPeasantWorkCnt(resType) + buildingEfficiency + raidResourceLandEfficiency`；铜币走 `GetCopperEfficiencyPerSec_City`；城外走 `0x3b51cd82800`（resourceLandEfficiency/allianceAddEfficiency/innerResourceLandEfficiency）。
- 服务端对 50201 已下发食物 `efficiencyPerSec=760`（360+400）且结算 15200/时（R117 存档对账），但冷启动后 HUD 仍 “+7200”（图 427/r1677 等）→ 客户端该文案可能另有取数/缓存（如 peasant 工作量或 resources 合并缓存未刷新）；本轮的 `resources_is_cleared(4003)` 也未改变。留待后续继续定位（下一步可验证 GetPeasantWorkCnt 与资源缓存刷新时机）。

### 9.4 本轮未实机项
- 60101 野外集训（训练速度 +10% → single_ms 4545）：与 60102 同级互斥，而当前兵力已满 6000——只有学 60102 才能解锁训练面板，故无法在“60101 已学”状态下从 UI 发起训练做时长对照；60101 仍为服务端+单测验证（`test_lord_skill_effects_training_production_power_and_buffers` 覆盖 single_ms 4545 vs 5000）。
- 战斗力 +1000 UI 展示位仍未定位（`_power_info.totalPower` 已含）。

### 9.5 存档状态（Round 118 结束）
- `lord_skill_learned={'50101':1,'50201':1,'60102':1}`；`lord_skill_points={'techSkillPoints':19500,'cultureSkillPoints':19500}`；`coins['15']=1000001644`；`soldier_train_queue=[{queue_type:5, soldier_id:101001003, soldier_num:1000, single_ms:5000, ...}]`（训练中，21:12:23 开始）；食物 ≈142.9 万（-10 万训练消耗），铜币 349513。

## 10. Round 119：60301 英雄理财（每英雄 +30 铜币/时）接入 + 存档 tick 对账 421/时

### 10.1 服务端改动
- `player_data.py`：新增 `LORD_SKILL_FINANCE_HERO_ATTR = 1324`（60301 英雄理财：每个已招募英雄 +N 铜币/小时，N=attr1324 之和=30）与 `lord_skill_copper_hour_bonus(p)`（= per_hero × len(p.heroes)）；`lord_skill_production_rate_bonus(p, rid)` 扩展到铜币资源 #7（返回 铜币每小时加成/20），`settle_resources` 与 `build_resource_attr` 已统一走该函数（rid=7 也在 ALL_RESOURCE_IDS 循环里）。
- 60302 内政理财（attr 1325）按“内政官数量”计，服务端未实现内政官体系 → 暂不加成（文档注明）。
- 单测 +1 → **145 项全绿**：`test_lord_skill_finance_60301_copper_production`（无理财 1/小时；学 60301 → 铜币/小时 = 1+30×英雄数；resourceAttr 铜币 efficiencyPerSec = 0.05+30×英雄数/20；settle 1h 铜币 +（1+30×英雄数）；60302 不加成）。

### 10.2 实机（21:16；客户端 pid 64741；服务端 21:15:5x 重启载入理财效果）
- 文化发展树：21:16:34 学 **60201 战时急救**（`PopupBox_NationalStgyLearn` 图 428/r1682；层 2 前置需 60102 已学）→ `260 08a9d6031000` → `SetSkillGroup skill=60201 -> learned (total=4)`（治疗速度 +20% 的 attr 3100 因 C5 治疗未实现未接线，仅作前置）。
- 21:16:52 学 **60301 英雄理财**（图 429/r1684：每个英雄增加铜币产量 +30、战斗力 +1000）→ `260 088dd7031000` → `SetSkillGroup skill=60301 isFull=False -> learned (total=5)`；存档 `lord_skill_learned={'50101':1,'50201':1,'60102':1,'60201':1,'60301':1}`（图 430/r1685）。
- **存档 tick 对账（21:17，间隔 54.36s，`last_settle_ms` 推进 54360ms）**：铜币资源 #7 stock 349515.517→349521.874，**+6.357 → ≈421/小时**；模型 = 基础 1/小时 + 30×14（存档 `heroes` 共 14 名：ids 14,18,16,4,2,1,3,27,6,7,9,15,52,5）→ 421 ✓（精确吻合）。铜币金币 `coins['2']` 同步 349522。
- 说明：学习前铜币增速约 1/小时（R117 对账 0.017/60s 量级），学后 421/小时 → 60301 理财效果在真实 tick 结算中生效。

### 10.3 附带：D10 心愿（ChooseRecruitWish）勘查结论（未实现，配置缺失）
- 协议：`2199 ChooseRecruitWish_C2S` / `2200 S2C`、`2205 GetWishRecruitActiveReward_C2S` / `2206 S2C`（`pc_proto_ids.json`）。
- 客户端：`HeroLotteryNet.lua` `0x3b51cdff200`（`Req_ChooseRecruitWish_A2S(poolId, slots)`）、`0x3b51cdff280`（`Req_GetWishRecruitActiveReward_A2S(poolId, rewardIndex)`）；`Menu_HeroLotteryMain_UGUI.lua` `0x3b51ce7e580` `OnClickWishBtn2` 依次检查 `showCfg`→`wishControl`/`wishDataMissing`→`HeroLotteryUtil.GetWishCfgByPoolId(poolId)`，缺失时 `LogWarning` 并不跳转（`JumpToChooseWishHero`）；`0x3b51ce7f880` 展示 wishInfo/slots、`0x3b51ceb1480` 心愿奖励领取用 `GetWishRewardState`。
- 配置：`analysis/decrypted_pbin` 全表 + `analysis/puffer`/`hot_lua`/`dev_cfg`/`device_pbin` 搜索 `wishControl/wishPoolId/WishRecruit/wishCfg` 仅命中的是协议定义 `hot_lua/net__gen__completion.tba`，**无心愿配置表**（`GetWishCfgByPoolId` 数据源缺失，疑在未解密的 AOE 表或服务端下发）→ 心愿 UI 无法打开/不发送 2199，本轮不实现、不伪造；D10 心愿仍 ❌。奖池推荐（PopupBox_RecommendSkill）待后续单独勘查。

## 11. Round 121：50401 野性呼唤接入打野有效战力（×1.2）+ HUD 产量“客户端本地计算”定论实验

### 11.1 服务端接线（hero_hunt.py）
- 新增 `LORD_SKILL_BRUTE_ATTACK_ATTR = 20800` 与 `effective_attack_power(player, hero_ids, soldiers)` = `team_power × (1 + attr20800 之和)`；**50401 野性呼唤**（“攻打大地图蛮族时士兵攻击增加 +20%”）自建规则：本服大地图怪物战斗均视为攻打蛮族，攻击方有效战力 ×1.2。
- 三处改用有效战力：`resolve_hunt` 战斗结算（outcome.team_power / won）、`build_forecast_march_response`（1327 出征预估 power/overbear/isStrongOverbear）、行军登记 `teamPower` 字段；`50402 蛇行走位`（attr 20830，“被蛮族攻击时士兵防御增加”）因本服怪物不主动进攻玩家，暂不接线。
- 单测 +1 → **146 项全绿**：`test_lord_skill_50401_brute_attack_boosts_hunt_power`（未学=team_power；学 50401=round(base×1.2)；`resolve_hunt` outcome.team_power/won 采用有效战力；50402 无加成）。

### 11.2 实机学习（21:34–21:35；客户端 pid 2908；服务端 21:32 重启）
- 技术改良树：学 **50301 安抚**（层 3，`260 100008fd8803` → `learned (total=6)`）；学 **50401 野性呼唤**（层 4，弹窗图 434/r1704：“攻打野外蛮族时攻击 +20%、战斗力 +1000”，`260 100008e18903` → `learned (total=7)`）；存档 `lord_skill_learned={'50101':1,'50201':1,'50301':1,'50401':1,'60102':1,'60201':1,'60301':1}`。

### 11.3 实机打野对照（未完成，如实）
- 21:35:45 从主城进入世界（`ORIGINAL_SCENE_POST_ENTERED OutsideScene`，片头视频已过）；21:36:32 打开搜索面板 `PopupBox_Search`（图 435/r1709：当前最高可挑战 30级，搜索等级 30/30）；21:36:47 点「搜索」→ `1042 body=18` → 镜头聚焦 3 级怪（图 436/r1712）。
- 但点击怪物徽标 (955,562) 与怪物本体 (958,505) 均**未**发出 `990 GetWorldEntityDetail`（服务端无 CS、无 UIName、无 Lua 报错）→ 未进入详情/攻击/1326→1327 预估或 1182 结算，**50401 的 ×1.2 打野战力目前仅单测+服务端验证，实机对照未取得**。下一步：查世界实体点击命中/客户端为何未发 990（或改由 1326 直接触发预估）。

### 11.4 附带定论：HUD 产量 “+N/h” 为客户端本地计算
- 受控实验（21:32）：停服改存档 `resources['2']['rate']` 360→400（叠加 50201 的 400 → 服务端 `efficiencyPerSec=800`、结算 16000/时），冷启动后主城 HUD 食物仍显示 **+7200**（图 437/r1700）→ 证明 HUD “+N/h” 纯客户端本地计算，**不读**服务端 `resourceAttr.efficiencyPerSec`（此前也已验证不受 buffer 1089 / `resources_is_cleared(4003)` 影响）。
- 结论：R117 遗留的“HUD 产量文案”属客户端显示层边界；服务端真实生效的是 `efficiencyPerSec` 字段（760/800）与 `settle_resources` 结算（食物 15200/时=7200+8000，R117 存档对账）。实验后已把 `resources['2'].rate` 恢复 360（服务端重启确认）。

### 11.5 存档（Round 121 结束）
- `lord_skill_learned` 7 节点（tech 50101/50201/50301/50401 + culture 60102/60201/60301）；`lord_skill_points` 各 19500；`coins['15']=1000001644`；`resources['2'].rate=360`；训练队列 1000 精锐剑士进行中（21:12 开始，约 390 已入账）。

## 12. Round 122：60401 背水一战等攻击加成接入打野有效战力 + 实机打野链路打通（1327/1182 A/B 28055→30393）+ 50501 采石术产量对账

### 12.1 服务端接线（hero_hunt.py，R122）
- `LORD_SKILL_HUNT_ATTACK_ATTRS = (20800, 21200, 20200, 20000)`；`effective_attack_power(player, hero_ids, soldiers)` = `team_power × (1 + 可适用「士兵攻击增加」加成之和)`（用于 `resolve_hunt` 结算、`build_forecast_march_response` 1327 预估、行军 `teamPower`）。
- 适用节点与自建规则：
  - **50401 野性呼唤**（attr 20800，+20%）：“攻打大地图蛮族时士兵攻击增加”→ 本服大地图怪物战斗（打野）均视为攻打蛮族；
  - **60401 背水一战**（attr 21200，+10%）：“如城池不处于免战状态，则士兵攻击增加”→ 本服无免战系统，城池恒不处于免战状态（界面效果文案：「不处于保护状态时攻击 +10%」）；
  - **60601 独立作战**（attr 20200，+10%）：“当玩家以单人形式参与战斗时，则士兵攻击增加”→ 本服打野为玩家单人出征（无组队玩法）；
  - **61001 力量训练**（attr 20000，+10%）：“使得士兵攻击增加”→ 通用士兵攻击加成。
- 不接入（如实）：60602 合击（20400，组队形式，本服无组队）；50101 攻城掠地（20600，攻打大地图资源点，本服未实现资源点攻打）；防御类 50402 蛇行走位/60402 战时守备/60901 独立防护/60902 联防/50102 伪装（本服怪物不主动进攻玩家，无防守战斗结算）；50801/50802（11000018/11000019 配置描述为空，语义不明）。
- 单测 +1 → **147 项全绿**：`test_lord_skill_more_attack_nodes_boost_hunt_power`（50401+60401 → ×1.3；再叠加 60601+61001 → ×1.5；60602/50101/50402/60402/60901/60902/50102 不参与；`resolve_hunt` 使用叠加后的有效战力且 `won=True`）。

### 12.2 实机学习与技术点数门槛（22:34–22:37；客户端冷启动 pid 7238）
- 发展方略技术改良树左拖（`input swipe 1600 500 500 500 600`）露出 tier5+ 节点；tier7 顶部节点弹窗为 **灌溉术 50701**（大地图食物资源点产量 +10%），点「改良技术」→「确定」→ 服务端 **`SetSkillGroup rejected skill=50701 isFull=False err=POINTS_NOT_ENOUGH`**（`260 088d8c031000`（260，skill=50701）；261 回包带 errorCode），客户端弹出 `protoId: 260 errorCode: 1`（图 438/r1729）→ 校验生效（点数 19500 < 配置门槛 25000）。
- 右拖回 tier5（`input swipe 900 520 1700 520 800`）：顶部节点弹窗 **采石术 50501**（每小时石头产量 +8000、战斗力 +1000，图 439/r1733）→「改良技术」(1649,1000)→「确定」(1144,787)：`260 08c58a031000` → **`SetSkillGroup skill=50501 isFull=False -> learned (total=8)`**（22:36:11）。
- 文化发展页签 (225,265) → tier4 顶部节点弹窗 **背水一战 60401**（“如城池不处于免战状态，则士兵攻击增加”；「不处于保护状态时攻击 +10%」、战斗力 +1000，图 440/r1737）→「发展文化」(1649,1000)→「确定」(1144,787)：`260 08f1d7031000` → **`SetSkillGroup skill=60401 -> learned (total=9)`**（22:36:58）。
- 存档：`lord_skill_learned` 9 节点（tech 50101/50201/50301/50401/50501 + culture 60102/60201/60301/60401）；`lord_skill_points` 各 19500 不变。
- **界面门槛显示差异（如实记录，待查）**：树上的门槛标签在 tier3/4 为 6000/10000（=配置 field16），但 tier5/6 显示 **13000/16000**（配置 field16 为 15000/20000）、tier6/7/8/9 显示 19000/22000/25000（配置 25000/30000/40000）；50701 弹窗可点且客户端发出了 260，但服务端按 field16（25000）拒绝。显示值来源（客户端脚本/其他字段）与官方实际门槛待续；当前服务端仍按 `LordSkillBaseConfigData` field16 校验（R116 口径）。
- 图 451/r1732：技术改良树（6000/10000/13000/16000，tier3/4/5 已学 ✓ 勾、tier6 起未学）——用于对照配置门槛。

### 12.3 50501 采石术产量核对（服务端数据层 + 存档 tick）
- `lord_skill_production_rate_bonus(p, 3)` = 8000/20 = **400**（`LORD_SKILL_PRODUCTION_ATTRS[1091]=3`，50501 attr 1091）。
- `build_resource_attr`：`rid 1 eff 360（7200/时）、rid 2 eff 760（15200/时，50201+400）、rid 3 eff 760（15200/时，50501+400）、rid 4 eff 360（7200/时）、rid 7 eff 21.05（421/时，1+30×14 英雄）`。
- `settle_resources` 模拟 60s：食物 +253.3、石头 +253.3、木/金 +120.0 → 与 +15200/时、+7200/时 精确吻合（tick 实测 22:40:08→22:40:09 食物/石头 +4/秒≈240/分、木/金 +2/秒≈120/分）。

### 12.4 实机打野链路打通（关键：冷启动后从主城正常进世界；22:37–22:46）
- **此前 R121 失败原因定位（如实）**：990 不是客户端打开怪物面板的前置（面板由搜索 1043 结果 + 实体选中自动弹出，`Float_FieldEntityInfo`/地图实体选中）；`GetWorldEntityDetail(990)` 发送处于 `OutsideMapNet.Req_GetWorldEntityDetail_A2S`（多个业务调用方：组队/名城/新手 buff 等），怪物面板 `MapFloatUI_Monster` 不在 mem22 版本脚本常量中。真正卡点是客户端世界地图选中态/时序：R121（21:36）与 R122 首试（22:11–22:12，重连后）点击怪物/城堡实体均无选中反应、搜索也不自动弹面板。**本轮成功路径**：冷启动客户端（`am force-stop` + 启动，约 56s，`CityScene`）→ 主城点左下大按钮 (62,950) 进世界（约 22s 等 `PopupBox_Video` 自动结束；避免在视频结束后误点 (1800,50) 打开充值界面）→ 放大镜 (222,875) 打开 `PopupBox_Search` →「搜索」(663,652) → `1042→1043` 后**镜头聚焦并自动弹出「稀有蛮族 0/5」+「攻击 15」详情面板**（图 441/r1744，目标 9100000001 conf211 Lv30；22:45 第二次同样自动弹出，图 447/r1753）→ 点「攻击」(1343,281) → `1326→1327`，`Menu_MarchFloat`（图 442/r1745、448/r1757：1 孙武队 3 英雄、克制、优势明显稳操胜券、行军 00:00:12、消耗体力 15、兵力 1,749/24,000）→「出征」(1636,980) → `PopupBox_MarchConfirm` 风险提示（图 443/r1746：我军总兵力 1,749 / 敌军总兵数 1,500、确定出征）→「确定出征」(719,808) → **「强行出征」3s 倒计时确认**（图 444/r1747；需在弹出后尽快点 (719,800)）→ `PopupBox_Common2_h` 舰船装配提醒（图 445/r1748/449/r1758）→「坚持出征」(719,787) → **`1182`** → `1183`+行军中 → 到达时刻 tick 结算。
- **注意时序**：`PopupBox_Search` 关闭后 5–8s 才自动弹出怪面板且 `Menu_MarchFloat` 打开有 1–3s 延迟（连点时需在每个弹窗出现后再点，否则落空）；若搜索后未自动弹面板（第二轮 22:43:49 曾出现一次：面板无弹出/点攻击无效），重进/冷启动后重试即可复现。
- 第一次攻怪（r1744→r1750）：`22:38:38 1326→1327（81B）`；`22:40:05 CSHeader type=1182 body=32 1a0a12060881f69bf321080232021001420c76313a303b303b303b303b303800` → `ChangeEntityAction actionType=2 target=9100000001 presetTeam=1` → `HeroMarch START(1182) march=9700773927533 target=9100000001 conf=211 cost=12s heroes=[14, 18, 16] power=28055`；12s 后 `22:40:18 tick: march 9700773927533 arrived target=9100000001 won=True heroes=[14, 18, 16] exp=600 items={2020: 500, 2021: 500, 7003: 30} first=False copper=3000`；图 446/r1750：镜头处怪消失、铜币 34.9万→35.3万。

### 12.5 50401/60401 打野战力实机 A/B（同一存档、同一队 [14,18,16]、1,749 兵、base team_power=23379）
| 时点 | 运行代码 | 已学攻击节点 | 1327 预估 field2 | 1182 `HeroMarch START power` | 结算 |
|---|---|---|---|---|---|
| 22:38:38 / 22:40:05 | R121（仅 20800） | 50401(+20%) | **28055.0** = round(23379×1.2) | **28055** | 22:40:18 won=True；items 2020=500,2021=500,7003=30；铜币 +3000；kills {211:2} |
| 22:45:35 / 22:46:18 | R122（+60401/60601/61001 接线，已学 50401+60401） | 50401(+20%)+60401(+10%) | **30393.0** = round(23379×1.3) | **30393** | 22:46:30 won=True；items 2020=1000,2021=1000,7003=60；铜币 +3000；kills {211:3} |
- 1327 原始 hex（field2 = float32）：R121 `15002edb46` = 28055.0；R122 `150072ed46` = 30393.0（field1 cost 12、field3 8416.5→9117.9、field5 team=1、field8/9 均 1）。
- 第二次 `22:46:18 HeroMarch START(1182) march=9700773952405 power=30393`（同一 `powers` 取有效战力）；`22:46:30` 到点 `won=True`；存档 `hunt_state.json`：`kills {"211": 3}`、`dead ["9100000001"]`、`marches []`（怪 5 分钟后重生，22:45 已复活 9100000001）；图 450/r1760：怪消失、铜币 35.6万。
- 存档对账：`items 2020/2021/7003 = 1000/1000/60`；`coins['2']=356143`；`coins['15']=1000001644`；英雄 14/18/16 均 Lv30（exp 0；两战各 +600 exp，满级不再升）；`lord_skill_learned` 9 节点。
- 日志摘录：`analysis/r122_hunt_power_ab_server_log.txt`（16 行，含 260 学习/拒绝、1326/1327 hex、1182 START、到达结算）。

### 12.6 结论与未完成（如实）
- 50401 野性呼唤 + 60401 背水一战 + 60601 独立作战 + 61001 力量训练 的「士兵攻击增加」已接入打野有效战力；**50401/60401 有实机 A/B（1327 与 1182 双点：28055→30393）**；60601/61001 仅单测（点数 19500 不足以学 tier6 20000 / tier10 50000）。
- 50501 采石术：实机学习 + 服务端产量（eff 760 / +8000/时）与 tick 对账 ✅；客户端 HUD “+N/h” 仍显示 +7200（客户端本地计算，R121 已定论）。
- 未完成：60101 训练速度仍仅单测（与 60102 同级互斥、兵力满 6000）；60601/61001 不可学；60402/60901/60902/50402 等防御类、50101 资源点攻击、60602 合击、50701 等大地图资源点产量类节点未接线（对应系统未实现）；界面门槛数字与配置 field16 差异待查；「战力 +1000」展示位未定位；打野无真实战斗动画（G4/G5 口径不变）。
