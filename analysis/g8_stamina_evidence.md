# G8 体力（lordEnergyInfo）消耗/恢复 证据（Round 123，2026-12-28）

## 1. 客户端模型与配置（mem22 反汇编 + 配置解析）
- `Module/Lord/LordDataCtrl.lua.bytes`：
  - `GetEnergyNowFloat`（0x3b51cf4fa00 L351-372）：`energy = lordInfo.lordEnergyInfo.energy`；若 `lastEnergyIncTime == 0` 直接返回 `energy`；否则按 `(mgr.time.serverUTCTsInMs - lastEnergyIncTime) / 1000` 换算恢复量，封顶 `GetEnergyMax()`。
  - `GetEnergyMax`（0x3b51cf4fb00 L378-386）：`GetLvUpdateConfig(lordInfo.level).maxEnergy`。
  - `CalcEnergyFullTimeLeft`（0x3b51cf4fc00 L388-398）：`(maxEnergy - nowEnergy) * GetEnergyOnePointCostSecond()`。
  - `GetEnergyOnePointCostSecond` / `GetLvUpdateConfig` 的定义脚本不在现有内存 dump（mem6–mem22）中可反汇编 → 恢复秒数取**自建规则 360 秒/点（1 点/6 分钟）**。
- 配置：`LordLvUpdateConfigData.pbin` 共 50 行（领主等级 1–50），**列 4（maxEnergy）= 100（全等级）**；当前存档 `lord_level=20` → 体力上限 100。
- 消耗：实机打野面板显示「攻击/体力」消耗数值：Lv15 普通蛮族（conf 12）= **8**（Round 51 图 151）、Lv30 稀有蛮族（conf 211）= **15**（Round 122 图 441/r1744、本回合图 453/r1767）→ 自建规则 `cost = ceil(level / 2)`。
  - 配置 `PlayerMarchConf.consumeEnergyNumber = 5`（ResMisc.pb 解析）与本公式不一致，用途未明，如实记录为自建规则。

## 2. 服务端实现
- `server/player_data.py`：
  - `Player` 新增字段 `lord_energy: int = 100`、`lord_energy_inc_ms: int = 0`（`asdict` 自动持久化；旧存档缺字段用默认值）。
  - 常量 `LORD_ENERGY_MAX = 100`、`LORD_ENERGY_RECOVER_SEC = 360`、`LORD_ENERGY_RECOVER_MS`。
  - `lord_energy_now(p, now_ms=None)`：按恢复锚点 `lord_energy_inc_ms` 恢复（每满 360000ms +1 点）、封顶 100、满体清锚点为 0；会就地推进存档字段。
  - `spend_lord_energy(p, cost, now_ms=None)`：先同步当前体力；不足返回 `(False, 当前)` 不扣；成功扣减；从满体首次消耗（或尚未计时）时以 `now` 作为恢复锚点。
  - `add_lord_energy(p, amount, now_ms=None)`：返还/增加（封顶 100）。
  - `_lord_info`：`lordEnergyInfo(4)` 下发 `energy = lord_energy_now(p)`、`lastEnergyIncTime = p.lord_energy_inc_ms`（buyTimes/lastBuyTime/action/lastActionIncTimeMs 仍 0）。
- `server/hero_hunt.py`：`monster_energy_cost(conf_id) = max(1, (level + 1) // 2)`（Lv15→8、Lv30→15、fallback Lv15→8）。
- `server/game_logic.py`：
  - `1182` 攻击蛮族：活怪 → `spend_lord_energy(cost)`；体力不足 → 仅回 `1183 resultList{entityId=target, presetTeam, ret=1}`（不发兵、无 994/1415/552 新增），日志 `HeroHunt INSUFFICIENT_ENERGY(1182)`；成功记 `HeroHunt ENERGY spend=? left=? target=? conf=?`；若 `start_attack_march` 未成立（目标已死/无英雄）→ 退款 `add_lord_energy` 并记 `HeroHunt ENERGY refund=`。
  - `982` CreateMarch2 同样：攻击请求先扣体力；不足回 `983 error_code=1, error_msg=INSUFFICIENT_ENERGY`；`handle_create_march2` 未成立/被拒 → 退款（`HeroHunt ENERGY(982)`）。
  - 扣体后随 1183 的 `552 RootAttrNtf` 已含新 `lordEnergyInfo`（energy=85、lastEnergyIncTime>0）。

## 3. 单测（148 项全绿）
`test_lord_energy_spend_recover_and_march_deduction`（`server/tests/test_protocol.py`）：
- 初始 `energy=100`、`lastEnergyIncTime=0`；`monster_energy_cost(12)=8`、`(211)=15`、fallback=8；
- 消耗 15 → 85、锚点 t0；`_lord_info` 下发 energy=85 / lastEnergyIncTime=t0；
- 恢复：`+359,999ms` 仍 85；`+360,000ms` → 86；`+3 周期` → 88；锚点随之前移；
- 不足拒绝（88 < 89 不变）；恢复封顶 100 且锚点清零；`add_lord_energy` 封顶 100；
- 1182 实扣：打 9100000001（conf 211）→ 1183 ret=0、`p.lord_energy=85`、随 1183 的 552 中 `lordEnergyInfo.energy=85` 且 `lastEnergyIncTime>0`；
- 体力=5 再发 1182 → 仅 1 条 1183（ret=1）、体力仍 5、pending march 数不变。

## 4. 实机（23:11–23:15；客户端冷启动 pid 12427；服务端 23:10 重启载入 R123 代码）
- 23:11:56 `1042 body=18 → 1043 (775B)`：4 只怪全活（9100000001 在 22:46:30 被杀，22:51:30 重生 → **5 分钟刷新策略实机旁证**）。
- 23:12:02 `1326 → 1327 (80B)` field2=**30393.0**（=23379×1.3，50401+60401 仍生效）；`Menu_MarchFloat`（图 452/r1761：行军 00:00:12、消耗体力 15、1,749/24,000、1 孙武队）。
- 23:12:16 `PopupBox_MarchConfirm` → 确定出征 → 强行出征 → 舰船装配提醒（23:12:29）→ 坚持出征。
- 23:12:40.766 `CSHeader type=1182 body=32 1a0a080212060881f69bf321320210013800420c…` →
  - `ChangeEntityAction actionType=2 target=9100000001 presetTeam=1`
  - **`HeroHunt ENERGY spend=15 left=85 target=9100000001 conf=211`**
  - `HeroMarch START(1182) march=9700773877667 target=9100000001 conf=211 cost=12s arriveAt=1798470772766 heroes=[14, 18, 16] power=30393`
  - 存档即时核对：`lord_energy=85`、`lord_energy_inc_ms=1798470760766`。
- 23:12:53.358 `tick: march 9700773877667 arrived target=9100000001 won=True heroes=[14, 18, 16] exp=600 items={2020: 500, 2021: 500, 7003: 30} first=False copper=3000`；图 455/r1765：怪消失、铜币 35.9万。
  - 存档：`items 2020/2021/7003=1500/1500/90`、`coins['2']=359328`、`coins['15']=1000001644`、`kills {211:4}`、`dead ["9100000001"]`、`marches []`；体力保持 85（未到 1 个恢复周期）。
- **体力不足实机**：停服改存档 `lord_energy=5`（inc=0）→ 重启 → 冷启动 → 搜索（23:14:58 `1042→1043 (592B)`，3 怪：9100000001 冷却中，primary=9100000003 Lv30）→ 自动弹「稀有蛮族 0/5」面板：**「攻击 15」置灰**（图 453/r1767）→ 点「攻击」**未发 1326、未弹 `Menu_MarchFloat`**（面板关闭，图 454/r1768）→ **客户端按服务端下发的 `lordEnergyInfo.energy=5` 自行拦截出征**（反证 552 体力字段生效）。
- 恢复：实机未等待 6 分钟；数据层以 `inc=1798470760766` 核对：`+359999ms → 85`、`+360000ms → 86`、`+720000ms → 87`（与单测一致）。
- 实验后恢复存档 `lord_energy=85`、`lord_energy_inc_ms=1798470760766` 并重启服务端；日志摘录 `analysis/r123_stamina_server_log.txt`（10 行）。

## 5. 结论与未完成（如实）
- G8 体力：服务端消耗/恢复/封顶/不足拒绝已实现；**实机 1182 扣 100→85、存档与 552 同步、到点结算正常、体力不足时客户端置灰拦截**；恢复速率与消耗公式为自建规则（官方恢复秒数不可考；`consumeEnergyNumber=5` 未采信）。
- 未完成：体力购买（`LordEnergyPurConfigData` 10/20/30 档 + 552 buyTimes/action 语义）未接；次数限制（每日打野次数等）未做；营地/活动野怪/世界 Boss 未做；恢复速率实机长时间等待未验证（仅数据层+单测）。C4 训练加速仍 ❌（本轮复查 `MiscConf` 字段/`tmerge`（仅 patch `outsideConf.48=700`）/`ShowSpeedUpPopupBox` 守卫/`maxHour` getter 兜底常量均未解释 `maxHour=0`；发展方略 UI 脚本不在 mem6–mem22，门槛显示差异仍待查）。
