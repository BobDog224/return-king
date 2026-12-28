# 任务领奖（204/205）证据 — Round 84

## 1. 问题与根因

- Round 82 实机误触任务星标：`CSHeader type=204 body=4 08badb06`（`{1: taskId=110010}`）。
- 服务端日志：`GetTaskReward rejected task=110010 status=3 reward=0` → 回 205 `TASK_NOT_CLAIMABLE` errorCode=1（44 bytes）→ 客户端弹 `protoId: 204 errorCode: 1`（r930，图 268）。
- **根因**：204/205 handler 早已存在（`server/game_logic.py`），但条件为 `task_status==3 and task_reward_status==1`；旧档/迁移缺口为 `task_status={'110010':3,...}` 而 `task_reward_status={'110010':0,...}` → 客户端显示可领、服务端误拒。
- **更正 Round 82 表述**：不是“204/205 任务领奖未实现”，而是“handler 已有、旧档 rewardStatus=0 误拒”。
- 协议：204 C2S `{1: taskId}`；205 S2C `{1: taskId, 2: ItemArray{1: repeated ItemInfo{1: itemId, 2: itemNum}, 2: time}}`；`GetTaskReward` schema 见 `cs_task.pb`。

## 2. 修复（Round 84）

- `server/player_data.py`
  - `Player.__post_init__`：章节任务迁移后新增——若 `task_status==3` 且 `task_reward_status not in (1,2)` → 置 `1`（旧档迁移为可领）。
  - `_task_info`：status==3 且 reward_status 不在 (1,2) 时输出 `1`（与迁移一致，客户端不再显示可领而服务端拒绝）。
- `server/game_logic.py` 204 handler
  - 受理条件：`status==3 and reward in (0,1)`（reward=0 视为 1）；仅 `status!=3 or reward not in (0,1)` 拒绝（205 errorCode=1 `TASK_NOT_CLAIMABLE`）。→ 未完成 / 已领（reward=2）被拒，防重复。
  - 发奖入账：资源 1..4 加上限（`resource_cap`）、银币（15）+1000、钻石（1）+20（`TASK_REWARDS[110010]`）。
  - `task_reward_status[key]=2`；主线领奖后章节推进：`chapter_id+1`、`chapter_tasks` 新章、`main_task_id=tasks[0]`、新章首任务 status=3/reward=1；**旧章记录保留合并**（不再整表覆盖）。
  - 205 body：`{1: taskId, 2: ItemArray{1: ItemInfo(itemId=101..104, itemNum=5000) ×4}}`；回复 `[205(rewarded), 552 RootAttrNtf]`；`state.store.save(player)`。
- `server/tests/test_protocol.py`：新增 `test_get_task_reward_204_claim_duplicate_and_persist`（旧档迁移、205 itemArray、入账、章节推进、重复拒绝 errorCode=1 且资源/货币不变、重登保持）。

## 3. 实机（2026-12-28 15:01）

- 服务端默认配置重启；客户端重启登录 15:01:21（r950：左侧“序章 增援皇城 (1/1) 恭喜您已完成本章任务！点击领取奖励”，顶栏银币 999999999、钻石 999999999）。
- **15:01:28 点击宝箱 (261,469)**：
  - `15:01:28,233 CSHeader type=204(cmd204) seq=57 err=0 body=4 08badb06`
  - `15:01:28,234 GetTaskReward task=110010 granted {'resources': {'1': 5000, '2': 5000, '3': 5000, '4': 5000}, 'coins': {'15': 1000, '1': 20}}`
  - `15:01:28,234 task chain advanced to chapter 2 (main task 210010)`
  - `15:01:28,239 S2C type=205 (55 bytes) note=rewarded hex=001308cd01103928b483d1dbab3430ae84d1dbab3408badb06121c0a0508651088270a0508661088270a0508671088270a050`
  - `15:01:28,239 S2C type=552 (6785 bytes) note=RootAttrNtf`
- 客户端 logcat：`15:01:27.745 Open stack UI, UIName: PopupBox_GetItem2` → “恭喜获得”弹窗（图 272/r952：木材/肉/石料/金矿各 **5000**）；**无 `protoId: 204 errorCode: 1`、无 Lua 报错**。
- 15:01:37 点确认（961,813）→ `Close stack UI, PopupBox_GetItem2`；15:01:40 r953：左侧任务面板推进为“第1章 重整旗鼓 (1/1)”（章节奖励预览），顶栏钻石 1000000019、银币 1000000999。
- 存档 `server/data/players/player-7116277387.json`（实机后）：
  - `chapter_id=2, main_task_id=210010, last_complete_main_task_id=110010`
  - `chapter_tasks=[210010,211000,212000,213000]`
  - `task_status={'110010':3,'111000':1,'112000':1,'210010':3,'211000':1,'212000':1,'213000':1}`
  - `task_reward_status={'110010':2,'111000':0,'112000':0,'210010':1,'211000':0,'212000':0,'213000':0}`
  - 资源 1..4：1387006→1392137、1532906→1538037、1384006→1389137、1384006→1389137（+5000 领奖 + 产出 131）
  - 钻石 `1`：999999999→1000000019（+20）；银币 `15`：999999999→1000000999（+1000）
- **防重复**：`reward_status['110010']=2`、旧章宝箱消失；单测再次 204 → 仅 205 errorCode=1 `TASK_NOT_CLAIMABLE`，资源/货币不变。
- **重登保持**：15:01:59 `am force-stop` → `am start`，64s 后 r954（15:02:55）：登录 `Login_C2S uid=7116277387`；左侧仍“第1章 重整旗鼓 (1/1)”、顶栏 1000000019/1000000999；存档仍 `chapter_id=2, main_task_id=210010, task_reward_status['110010']=2`；15:02 之后服务端无 204/205 请求。

## 4. 截图

- 271 `r950`：领奖前“序章 增援皇城”面板（点击领取奖励）。
- 272 `r952`：领奖成功“恭喜获得”弹窗（木材/肉/石料/金矿各 5000）。
- 273 `r953`：确认后推进“第1章 重整旗鼓”，顶栏余额更新。
- 274 `r954`：重登后任务状态与余额保持。

## 5. 残留 / 边界（如实）

- H1 仍 ⚠️：**真实任务条件链未做**，仍为“每章首项默认可领”的沙盒推进；请求未完成/已领任务返回 205 errorCode=1。
- 章节推进后第 2 章（客户端“第1章 重整旗鼓”）面板显示章节奖励预览而非“点击领取奖励”宝箱，其领取入口/显示条件与 `last_complete_main_task_id` 等字段的关系待后续轮次核对。
- 205 `itemArray` 仅含 4 项资源道具（101–104）；银币/钻石通过 552 余额更新，奖励弹窗只展示资源（数值已在顶栏与存档变化）。
- 支线/日常/周常/悬赏/成就（H2/H3）未做。
