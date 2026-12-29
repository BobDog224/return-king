# Round 134（2026-12-29）：D10 连续招募协议——`continueRecruitNum` 货币/道具不足自动停止（协议+单测；UI 入口未在可见池显示）

> 结论：**连续招募（recruitType 4/6 或 continueRecruitNum>1）服务端按余额自动停止已实现 + 单测 164 项 OK**；但该入口在当前可见池（600 万里江山 / 500 传奇英杰（R141 前为 700 英杰招募））不显示，`PopupBox_HeroLotteryContinuous` 脚本未在内存 dump 中加载 → **仅协议+单测，未实机触发**（如实标注，不冒充实机）。

## 1. 客户端入口线索（反汇编 mem16）
- `Menu_HeroLotteryMain_UGUI` L2646-2653：`m_BtnContinuous` 回调条件 `CheckLotteryCnt(...)` + `HeroRecruitType.HRT_Continue` → `ShowStackUI("PopupBox_HeroLotteryContinuous", lotteryId)`。
- `InitBtnUI`（L2369 区块）创建/绑定 `m_BtnContinuous`；`m_TogFast` = 「快速招募」开关（右下角，见 r2058/r2059）。
- `HeroLotteryUtil` L825 起函数用 `HRT_Continue / HRPT_Advanced / HeroConstDef / HeroLotteryPayMode.One|Three / coinCost3 / GetCostCoinByType / GetLotterCoin` 计算连续招募价格/币种 → 连续招募属于「高级招募池（HRPT_Advanced）」体系，费用字段 `coinCost3`（三档价格）。
- 实机当前可见页：万里江山（600）只显示「普通招募」+「快速招募」开关（图 546/r2059）；传奇英杰（500；R141 前为 700）只显示单抽按钮+快速招募（r2058）→ 无连续招募按钮；`HRPT_Advanced` 池（1/2/3/5/6/7/9/17…）在当前配置中被隐藏，无法从 UI 触发。内存 dump（mem11/mem16）中 `PopupBox_HeroLotteryContinuous` 未加载，弹窗文案/字段语义未知。

## 2. 服务端实现（`server/hero_recruit.py` / `game_logic.py`）
- 既有（R131 前）：`recruit_hero` 读 `492 field6 continueRecruitNum`；`recruit_type in (4,6)` 时 `count=min(MAX_RECRUIT_COUNT=30, continueNum)`；`is_continue_recruit = recruitType in (4,6) or continueNum>1`（自动进阶跳过，R131 rule 3）。**缺陷**：余额不足时 `paid=min(cost,bal)` 少扣费但仍发全部抽卡结果，未实现“铜币不足自动停止招募”。
- 本轮：
  - 新增 `_affordable_count(p, pool_id, want)`：按 `pool_cost(pool_id, n)`（`five*(n//5)+single*(n%5)`，共用 5 连价/单抽价）从 `want` 递减找可全额支付的最大 n；币种取 `pool_cost_rule`（coin / resource(铜币 7) / item 券）。
  - `count` 规则扩展：`recruit_type in (4,6) or continueNum>1` → `min(30, continueNum)`。
  - 连续招募且非免费：`afford=_affordable_count(...)`；`afford<count` 时 `continue_stopped=True`；`afford<=0` → 直接回 493 error（`ITEM_NOT_ENOUGH` / `RESOURCE_NOT_ENOUGH` / `COIN_NOT_ENOUGH`），不抽不扣；否则 `count=afford` 只抽可支付次数（后续正常扣费=全额、发奖、保底计数、自动进阶跳过、自动分解等按实际次数）。
  - 返回 info 增 `continue_requested` / `continue_stopped`；`game_logic` 日志：`RecruitHero … continueReq=%d continueAct=%d continueStop=%s …`。
- 行为表（单测实测，`test_continue_recruit_auto_stop_round134`）：

| 场景 | 余额/请求 | 结果 |
|---|---|---|
| 池 1 精锐招募（铜币 500/单抽、2500/5连） | 铜币 1200，recruitType 4，continueNum 10 | 只抽 **2** 次（493 pulls=2；扣 1000 → 200）；技能点 0（池1=0/抽）；总次数 +2 |
| 池 1 铜币 300 | 请求 10 | 493 error `RESOURCE_NOT_ENOUGH`，不抽不扣、计数不变 |
| 池 2 传奇现世（帝国币 198/单抽、928/5连） | 帝国币 1000，recruitType 6，continueNum 6 | 5 连价 928 ≤1000、6 抽 1126>1000 → 只抽 **5** 次（扣 928 → 72）；技能点 +50；总次数 +5 |
| 池 2 帝国币 0 | 请求 6 | 493 error `COIN_NOT_ENOUGH`，计数不变 |
| 池 600 万里江山（江山画令 1/张） | 券 2，recruitType 4，continueNum 10 | 只抽 **2** 次，券 2→0，总次数 +2 |
| 池 600 券 0 | 请求 5 | 493 error `ITEM_NOT_ENOUGH`，计数不变 |

## 3. 单测与实机/日志
- 单测：新增 `test_continue_recruit_auto_stop_round134`（上表 6 场景 + 存档保持）；**163→164 项 OK**（`run-tests.cmd` 同）。
- 实机：仅验证重启+重连正常（10:55:39 `Login_C2S`，干净存档：14 技能/sp 1350/39002=9999/15 英雄）；**未实机触发连续招募**（入口不可见，见 §1），日志 `continueReq/continueAct/continueStop` 仅由单测路径覆盖，未在实机 server.log 出现。
- 画面：图 546/r2059（万里江山招募页：仅普通招募 + 快速招募，无连续招募）；r2058（英杰招募页同理）。

## 4. 边界与下一批
- **仅协议+单测，未实机**：连续招募按钮仅 `HRPT_Advanced` 池显示，可见池 600/500（R141 前 700） 无入口；`PopupBox_HeroLotteryContinuous` 脚本未加载 → 弹窗请求字段（是否 `recruitType=4/6`、`continueNum` 上限/档位）、停止提示与剩余次数展示、是否要求 493 额外字段均未抓包对照；本服以 `493.pulls` 条数=实际次数返回、无专门停止字段（自建）。
- `MAX_RECRUIT_COUNT=30` 沿用自建；官方 `coinCost3`/三档价格（`HeroLotteryPayMode.Three`）未对照，本服仍按 5 连价+单抽价；`CheckLotteryCnt` 的具体显示条件（池类型/货币/次数）未完全反解。
- 其它：普通单抽/五连余额不足时仍为 `min(cost,bal)` 少扣（历史宽松行为；池 700 有券预校验），未在本轮改动，列后续与官方价格/不足提示对照项。
- 下一批：D6/D7 限定/赛季池官方内容与价格核对 → 连续招募入口可见条件（若可经热更/隐藏池验证）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。
