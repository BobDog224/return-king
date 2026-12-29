# Round 131（2026-12-29）：D10 招募「自动进阶」（三星/四星）实机打通 + 服务端实现

> 结论：**自动进阶功能实机 ✅**（492 field9/10 → 493 field12 `levelUpStageInfo`；结果页直接显示「已进阶 X阶 ▶ Y阶」）。
> 规则来自客户端 HoverInfo 原文与道具说明，不是臆造；升阶需求/消耗记录复用 1026 口径。
> 证据：图 505–510、`analysis/r131_auto_stage_up_server_log.txt`（42 行）。

## 1. 客户端规则与协议（实机 + 反汇编）

### 1.1 入口与原文
- 招募页右上「自动分解」下拉 → 底部「**自动进阶 ⓘ**」：`三星` / `四星` 两个独立勾选（图 505/r1964 为 `ⓘ` 弹窗原文；图 507/r1971 为两项已勾选）。
- HoverInfo 原文（图 505/r1964）：
  1. 同时勾选自动进阶与自动分解时，招募结果**优先判断自动进阶**，后判断自动分解。
  2. 若招募结果在进阶时遇到**需要两个信物**的升阶要求，会**消耗背包中可用的一个信物**进行进阶。
  3. 自动进阶对**连续招募不生效**。
- 道具说明（`ItemConfData` + `TextClientzh_CN.pbin`）：
  - 技能卡 `20034`「持久战」：TE_11190164 = “获得后，将解锁技能持久战。如果已经解锁，将获得持久战信物。”
  - 信物 `22034`「持久战信物」：TE_11190301 = “可以用于进阶技能持久战提升技能的效果。也可以用于转换技能点。”
  - 映射：技能卡 `20000 + (skillId % 100000)`、信物 `22000 + (skillId % 100000)`（20034/22034 ↔ 技能 200034）。

### 1.2 协议字段
- `RecruitHero_C2S_Msg (492)`：`field9 isBlueAutoStageUp`、`field10 isPurpleAutoStageUp`（`analysis/pc_proto_ids.json` + `proto_decode --dump RecruitHero_C2S_Msg`）。
- 实机 492（自动进阶三项开 + 自动分解3星）：`body=23 38 00 40 01 10 01 20 01 18 04 48 01 2a 04 10 02 08 03 08 d8 04 50 01`
  → field9=1（三星自动进阶）、field10=1（四星自动进阶）、field4=1（自动分解开）、field5=[{quality:3, coin:2} 三星铜币]、poolId=600、recruitType=1。
- 实机 492（仅自动进阶）：`body=17 38 00 40 01 10 01 20 00 18 04 48 01 08 d8 04 50 01` → field9=1、field10=1、field4=0。
- `RecruitHero_S2C_Msg (493)`：`field12 levelUpStageInfo` repeated `LevelUpStageInfo{1:skillId, 2:heroId, 3:stageLevel, 4:rewardId, 5:stageCurLevel, 6:index}`。
- 实机 493 抓包尾部（10:06:06）：`… 62 0e 08 f5 9a 0c 10 00 18 02 20 00 28 01 30 00`
  → field12 `{skillId=200053, heroId=0, stageLevel=2, rewardId=0, stageCurLevel=1, index=0}`。
- **客户端确实消费 field12**：结果页卡片上出现「已进阶 1阶 ▶ 2阶」「已进阶 3阶 ▶ 4阶」横幅（图 508/r1973、509/r1978）。

## 2. 服务端实现（`server/hero_recruit.py` / `game_logic.py`）

- `apply_auto_stage_up(p, pulls, blue, purple, is_continue)`（在 `apply_auto_decompose` 之前调用）：
  - `is_continue = recruitType in (4,6) or continueRecruitNum > 1` → 直接跳过（规则 3）。
  - 每个抽卡结果内，把 `20000+(sid%100000)`（技能卡）与 `22000+(sid%100000)`（信物）映射到已学习技能；仅当技能 `stage < SKILL_STAGE_MAX(5)` 且品质匹配（`isBlueAutoStageUp`→Q3、`isPurpleAutoStageUp`→Q4；`SKILL_ITEM_QUALITY`）时参与。
  - 升阶需求 `need = SKILL_STAGE_SACRED_COST[stage+1]`（{2:1,3:1,4:2,5:2}）。抽到的卡/信物按 1 个信物等价计入 `pulled`，背包信物 `item_count(p, 22000+(sid%100000))` 计入 `bag`；`pulled + bag >= need` 才进阶。
  - 消耗：先扣抽到的卡/信物（`usedFromPull`），不足部分（仅 need=2 时为 1）扣背包信物（`usedFromBag`，规则 2）。
  - 成功：`sk["stage"] = cur+1`；`p.skill_cost_sacred[str(sid)][str(sacred)] += need`（与 1026 同口径，供 1346 技能重置返还）；被进阶消耗的卡/信物不再入包、不参与自动分解（规则 1）。
  - 返回 `stage_up`（日志/测试用）与 `info`（493 field12：skillId、heroId=首位装配该技能的英雄、stageLevel=新阶、rewardId=0、stageCurLevel=旧阶、index=抽卡序号）。
- `recruit_hero`：解析 field9/10；`stage_res = apply_auto_stage_up(...)`；`apply_auto_decompose(p, stage_res["remaining"], auto_map)`；493 追加 field12；结果 info 增加 `auto_stage_up/auto_stage_info`。
- `game_logic` 日志新增 `autoStageUp=%s`。
- 自动进阶失败（`pulled+bag<need`）→ 该卡/信物按原逻辑继续：自动分解或入包。

## 3. 实机验证（万里江山 pool 600，单抽「普通招募」；图 505–510）

> 为让随机抽卡在少量抽数内命中，本轮在**测试种子**中临时把 pool 600 的 Q3/Q4 技能加入已学习并设 3 阶、背包各 +1 信物（备份 `analysis/_save_before_r131_autostage.json`）；验证后已**完整恢复干净存档**（14 技能、200034 Lv1/阶1、技能点 1350、15 英雄）并重启重连。

| 时间 | 抽到 | 服务端 `autoStageUp` / `autoDecompose` | 界面/存档 |
|---|---|---|---|
| 10:06:06 | 20053 锐锋（3★，已学习 stage1） | `[{skillId:200053, from:1, to:2, need:1, usedFromPull:1, usedFromBag:0}]`；`autoDecompose=[]` | 结果页「已进阶 1阶 ▶ 2阶」（图 508/r1973）；200053 stage=2；卡片 20053 未入包；`cost_sacred{'22053':1}` |
| 10:07:36 | 20053（预置 stage3、背包 22053×1） | `[{skillId:200053, from:3, to:4, need:2, usedFromPull:1, usedFromBag:1}]` | 结果页「已进阶 3阶 ▶ 4阶」（图 509/r1978）；200053 stage=4；背包 22053 0；`cost_sacred{'22053':3}`（1+2） |
| 10:08:43 | 20049（3★，stage3、背包 22049×1；同时开「自动分解3星」） | `autoStageUp=[{skillId:200049, from:3, to:4, need:2, usedFromPull:1, usedFromBag:1}]`；`autoDecompose=[] autoCost={} decomposeNum=0` | **规则 1 优先**：卡片被进阶消耗、未分解（图 510/r1979 为界面设置）；200049 stage=4；背包 22049 0；`cost_sacred{'22049':2}` |
| 10:08:48 | 20049（此时 4 阶、背包信物已耗尽） | `autoStageUp=[]`；`autoDecompose=[20049] autoCost={2:50} decomposeNum=1 autoSkillPoint+20`；`skillPoint+30`（卡池 10 + 分解 20） | **进阶不满足 → 回落自动分解**：20049 入分解、未入包；铜币 -50；技能点 +30 |
| 10:08:53 | 1017（英雄卡，新英雄 17） | `autoStageUp=[] autoDecompose=[]` | 英雄 17 加入 |

- 存档核对（测试种子态）：200053 stage=4、200049 stage=4；背包 22053/22049/20049/20053 均无；`skill_cost_sacred` 200053={'22053':3}、200049={'22049':2}；skill_points 1450（10 抽 ×10 + 分解 20 + …）。
- 规则 3（连续招募不生效）与服务端所有边界由单测覆盖（`test_recruit_auto_stage_up_492_493`，见 §4）。
- 测试后恢复：`copy analysis/_save_before_r131_autostage.json → server/data/players/player-7116277387.json`，重启服务端，10:09:34 客户端重连 `Login_C2S` + 552（8839B）；存档 14 技能 / 200034 stage1 / sp 1350 / 22034 无。

## 4. 单测（154→155 项 OK）

新增 `server/tests/test_protocol.py::EconomyTests.test_recruit_auto_stage_up_492_493`（mock `_draw_one` 固定抽卡结果）：
1. 四星自动进阶抽到 4★ 技能卡 20020（技能 200020，初始由英雄 4 拥有，stage1）→ stage 2；卡片被消耗不入包；493 field12 = `{1:200020,2:4,3:2,4:0,5:1,6:0}`；`skill_cost_sacred['200020']['22020']=1`；493 items 仍展示卡片。
2. 仅勾三星（blue）→ 4★ 卡不进阶，入包。
3. 再次四星命中 2→3（需 1 信物），stage 3。
4. 3→4（需 2 信物）：抽到 1 张卡 + 背包 22020×1 → stage 4；背包信物清零；`cost_sacred=4`（1+1+2）。
5. 4→5 需 2 信物但背包无信物、仅抽到 1 张 → 不进阶，卡片入包。
6. 连续招募（recruitType=6, continueNum=2）→ 2 抽均不进阶、卡片入包。
7. 自动进阶优先于自动分解：4→5 需 2 信物，抽到 1 张 + 背包 1 信物，同时勾四星自动分解（铜币）→ 进阶成功 stage 5、`decomposeNum=0`、无 autoCost、技能点仅卡池 +10。
8. 存档保持：stage=5、`skill_cost_sacred['200020']['22020']=6`。

## 5. 残留（如实）

- **自建/待官方对照 ⚠️**：抽到 200xx 技能卡在本服按“1 个信物等价”直接参与进阶；官方是否先将卡转为 220xx 信物再进阶、以及未学习技能时卡是否自动解锁，未抓包对照。本服仍保留卡/信物入包与 1211 手动转换逻辑。
- 自动进阶只对 Q3（三星）/Q4（四星）生效（与 UI 两勾选项一致）；Q5 不可勾选、Q2 只能自动分解。
- `levelUpStageInfo.rewardId`/`heroId` 的官方语义未抓包；本服 heroId 取首位装配该技能的英雄、rewardId=0；实机结果页「已进阶 X阶▶Y阶」渲染正确（仅用到 skillId/stageLevel/stageCurLevel/index 的组合）。
- 连续招募 UI 入口本轮未定位（D10 滑块/自动停止仍未做）；规则 3 以 `recruitType 4/6 或 continueRecruitNum>1` 判定并单测覆盖，未见实机连续招募请求。
- 心愿/奖池推荐仍未做（配置缺失/未实现，见 D10 行）；自动分解/进阶互斥顺序已按原文实现。
- 实机随机抽卡验证使用了测试种子（28 个 Q3/Q4 技能 + 3 阶 + 背包信物）；验证后已恢复干净存档。
