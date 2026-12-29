# Round 169（2026-12-29）：D10 连续招募——诊断展示精锐池下实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（入口=精锐招募 pool 1, HRPT_Base；492→493（field6）→PopupBox_HeroLotteryNew 汇总；207 测试；不称闭环）

## 0. 结论（口径：诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️；**不称闭环**；边界见 §6）

- **入口定位（修正 R134 结论）**：连续招募按钮只在 **精锐招募（pool 1，HRPT_Base）** 看板出现——底栏三按钮：普通招募 500 铜币 / 高级招募 2500 铜币 / **连续招募**（r2618）。复刻/限时池（type=4）与传奇现世（pool 2）看板均无该按钮（r2574/r2604）。R134 曾记为“仅 HRPT_Advanced 显示、可见池无入口”；实机反证：入口是 HRPT_Base 精锐招募，该池按 R32 用户要求默认隐藏。
- **诊断展示下实机**（非默认入口；不称闭环）：诊断模式临时展示 pool 1/2（env `CFDG_RECRUIT_SHOW_BASE_POOLS=1`，默认展示不变）→ 精锐招募 → 连续招募弹窗（滑块默认拉满，次数=铜币÷500）→ 确定 → 实抓 492 连续请求 → 服务端按 `pool_cost` 扣铜币并发奖 → 493（field6 `realRecruitNumInContinue`）→ `PopupBox_HeroLotteryNew` 汇总页正确显示“完成招募 N 次 / 招募消耗 / 分解消耗 / 奖励总览”。
- **实测三档**：10 次（滑块拖动）、51 次（滑块拖动，>旧上限 30）、687 次（重连后默认拉满 = 343,919 铜币 ÷ 500）；687 抽后铜币 343,919→~453、`poolTotal['1']`→748、total→790、英雄 21→34（+13 新英雄）、items 48→70；汇总页显示 **完成招募 687 次 / 招募消耗 343500 / 分解消耗 0·0 / 获得4星结果：李道玄 x1**（r2636）。
- **修复**：① 493 增加 field6 `realRecruitNumInContinue`（缺省导致 `PopupBox_HeroLotteryNew.RefreshUI` 在 `HeroLotteryUtil.lua:758 GetCostCoinByType` 对 nil 做算术报错，汇总页停在预制默认 完成0次/360,000,000；补后 r2628/r2636 正常）；② `MAX_RECRUIT_COUNT` 30→**9999**（官方滑块可到 748/687，旧上限会截断）；③ 展示列表加环境变量诊断开关（默认与 R168 完全一致）。
- 单测：**203→207 OK**（新增 `Round169ContinuousRecruitTests` 4 项）。

## 1. 客户端入口/字段证据（r169mem Lua 堆，Frida 新导出）

- 新导出 `analysis/r169mem/arena.bin`（1GB，pid 11596，`analysis/r169_dump_mem.py`；保留旧 r162mem），此时 `PopupBox_HeroLotteryContinuous` / `PopupBox_HeroLotteryNew` 已加载。
- `Menu_HeroLotteryMain_UGUI` InitBtnUI（proto 2369–2561）：`m_BtnContinuous:SetVisible(lotterType == HRPT_Base)`（`lotterType=self.lotterType=showCfg.poolType`，proto 1387–1456 赋值）。实机与之一致：仅 pool 1（f2=1 精锐招募）显示连续招募。
- `PopupBox_HeroLotteryContinuous`（proto 47–72、74–81、99–117）：
  - `maxNum = min(上限, HeroLotteryUtil.GetCostMaxCount(lotteryId))`，`minNum=0`，滑块 `m_SliderModify`；
  - `RefreshUI`：`m_LabNum`=curNum；`m_LabResNum`=`floor(GetCostCoinByType(curNum, lotteryId, PayMode.One))`；
  - `OnClickSureBtn`：`CheckLotteryCnt(HRT_Continue, lotteryId)`；curNum==0 → Tips2；`mgr.herolottery.Net:RequestHeroLottery(HRT_Continue, lotteryId, curNum)` → 关闭弹窗 → `ShowStackUI("PopupBox_HeroLotteryNew", {netInfo=493, items=netInfo.items, num=curNum, lotteryId})`。
- `HeroLotteryUtil.GetCostCoinByType`（proto 569–586）：按池 cost 读取 `mgr.playerBaseInfo:GetCoinCountByType(costType)` / `GetResNumberByType(resourceType)` / 道具数量 → pool 1 为铜币（resource 7），与服务器 `resources['7']` 同源；故弹窗上限 = 铜币÷500。
- `PopupBox_HeroLotteryNew`（proto 21–40、50–70、75–110、112–197）：
  - `RefreshUI`：`m_LabDoneNum`=`Hero_Lotter_Reward_Title` + **`netInfo.realRecruitNumInContinue`**(493 field6)；`m_LabNumRecruit`=`GetCostCoinByType(realRecruitNumInContinue, lotteryId, payMode)`；`autoCost`(493 field4) 按 `CT_Silver`/`CT_Copper` 填 `m_LabNumchange`/`m_LabNumchange2`；
  - 奖励总览 `showData`：技能点行（`gainedSkillPoint` field3）+ 按 `showQuilityType={Q_Green,Q_Blue,Q_Purple}` 分组的英雄/技能卡（`ParseData(netInfo.items)`：`IT_Hero`→`hero.quality/name`，`IT_HeroSkillItem`→`skill.quality/skillName`，按名字累计 itemNum）；**5★（橙色）与信物不在此总览内**。
- 493 schema（`analysis/apk_net_pb/cs_hero.pb`）：`RecruitHero_S2C_Msg{1 items,2 errorType,3 gainedSkillPoint,4 autoCost,5 decomposeNum,6 realRecruitNumInContinue,10 payMode,...}`；`RecruitHeroAutoDisCost{1 coinType,2 costNumber}`；`ItemInfo{1 itemId,2 itemNum}`。

## 2. 服务端改动

| 文件 | 改动 |
| --- | --- |
| `server/hero_recruit.py` | ① 493 构建：`if is_continue_recruit: out += proto.vint(6, count)`（实际完成次数；自动停止时为实际抽数） |
| 同上 | ② `MAX_RECRUIT_COUNT` 30→**9999**（官方滑块允许 748/687；旧上限截断连续请求） |
| 同上 | ③ `import os`；`BASE_POOL_DIAGNOSTIC = env CFDG_RECRUIT_SHOW_BASE_POOLS=="1"`；`BASE_POOLS_DIAG=(1,2) if 诊断 else ()`；`DISPLAY_POOL_IDS = BASE_POOLS_DIAG + TIME_LIMIT_POOLS + 赛季 + 英杰 + 心愿`（**默认与 R168 完全一致，仍隐藏 1/2**） |
| `server/tests/test_protocol.py` | 新增 `Round169ContinuousRecruitTests` 4 项：实抓 492 字段语义 + 10 抽实机体→493 field6=10/池累计/铜币；60 抽（旧上限 30 之上）+普通单抽不写 field6；自动停止（铜币 1200 请求 10 → 2 抽、field6=2）；默认隐藏 1/2 + 诊断开关 51→53 池 |

- 池 1 配置本已存在（POOL_GROUP=1001、POOL_COST_CFG `{resource:7,single:500,five:2500}`、POOL_NAMES 精锐招募）。
- 诊断启动：`set CFDG_RECRUIT_SHOW_BASE_POOLS=1&& start-server-background.cmd`（实机证据在诊断期采集）；收尾已用默认方式重启。

## 3. 实机时序与抓包（19:19–19:33，客户端 pid 11596；图 768–781）

### 3.1 定位入口（诊断展示 1/2）
- 19:19:30 重启（诊断 env）→ 重连 → 19:19:46 `1287` → `1288 (1079 bytes)`（默认 1053B，多 1/2 两条）；列表出现 **传奇现世**（顶部）与 **精锐招募**（底部 r2617）。
- 传奇现世（pool 2）看板：普通招募 1 / 高级招募 5 / 快速招募，**无连续招募**（r2604）。
- 精锐招募（pool 1）看板：普通招募 500 / 高级招募 2500 / **连续招募**（r2618）。点 (1300,990) 或 (1400,990) 打开 `PopupBox_HeroLotteryContinuous`（19:21:42）。

### 3.2 连续招募弹窗（r2619/r2622/r2627/r2635）
- 文案 = `Text_ContinuousRecruit_Intro`：“拖动滑动条设置招募次数，连续招募时，铜币不足自动停止招募；自动分解勾选后，过程中消耗额外铜币分解技能点；建议拉满，铜币只用于招募分解技能点。”
- 默认 748 次 / 消耗铜币 374,000（= 374,354÷500；r2619）；「−」每次 −1 次（748→747）；拖动滑块可设 10 次/5,000（r2622）、51 次/25,500（r2627）；重连后默认 687 次/343,500（r2635）。

### 3.3 三次实机请求/效果

| 次数 | 时间 | 实抓 492（CSHeader） | 服务端 | 493 | 存档/结果 |
| --- | --- | --- | --- | --- | --- |
| **10** | 19:22:53 | `seq=59 body=18 4800180138005000400110040801300a2000`<br>={1:1, 2:4(HRT_Continue), 3:1(HRPT_Base), 4:0, 6:10, 7:0, 8:1, 9:0, 10:0} | `RecruitHero pool=1 x10 free=False spentRes={'resource_id':7,'amount':5000} newHeroes=[83] orange=1 skillPoint+0 continueReq=10 continueAct=10 continueStop=False` | 192B | 铜币 −5,000；`poolTotal['1']=10`；total 42→52；heroes 15→16（新英雄 83）；items 22→31（19001/19019/22020/22002/19002×2/22008/19016/19009×2/19027×2） |
| **51** | 19:27:38 | `seq=31 body=18 480018013800500040011004080130332000`（6:51） | `RecruitHero pool=1 x51 … spentRes={'resource_id':7,'amount':25500} newHeroes=[21,58,41,8,37] orange=5` | 887B | 铜币 369,373→343,903（−25,500）；poolTotal['1'] 10→61；total 52→103；heroes 16→21；items 31→48 |
| **687** | 19:31:54 | `seq=62 body=19 480018013800500040011004080130af052000`（6:687） | `RecruitHero pool=1 x687 … spentRes={'resource_id':7,'amount':343500} newHeroes=[17,10,20,88,42,44,12,201,11,39,26,38,36] orange=13` | 11,692B | 铜币 343,919→~453（−343,500，+被动恢复）；poolTotal['1'] 61→**748**；total 103→**790**；heroes 21→**34**（+13 新英雄 10/11/12/17/20/26/36/38/39/42/44/88/201）；items 48→70 |

- 10 连抽结果分析：hero cards 5 张（1021/1058/1041/1008/1037 全为 5★ 新英雄）＋信物 9 种；无 2–4★ 英雄/技能卡、无技能卡。
- 687 抽中 4★英雄 **李道玄** 入包（汇总页“获得4星结果：李道玄 x1”）。

### 3.4 汇总页缺陷与修复（r2623→r2628/r2636）
- **修复前**（10 抽，19:22:54）：`PopupBox_HeroLotteryNew` 显示 完成招募 **0** 次、招募消耗 **360,000,000**、分解消耗 帝国币/铜币 **360,000,000**、总览空。logcat：`HeroLotteryUtil.lua:758 attempt to perform arithmetic on a nil value (local 'count')` ← `PopupBox_HeroLotteryNew.lua:135 RefreshUI` ← `InitUIWithParam:68`。根因=493 缺 field6 → `realRecruitNumInContinue` nil。
- **修复后**（51 抽，r2628）：完成招募 **51 次**、招募消耗 **25500**、分解消耗 0/0、技能点 0；无 Lua 报错。
- **修复后**（687 抽，r2636）：完成招募 **687 次**、招募消耗 **343500**、分解消耗 0/0、总览=获得技能点 0 + **获得4星结果：李道玄 x1**（绿/蓝/紫分组渲染验证成功）；HUD 铜币 493、帝国币 1000013746、技能点 1350。

### 3.5 重登保持（19:29:41 / 19:32:57 Login_C2S）
- 51 抽后重启（仍诊断 env）→ 重连：主城 HUD 铜币 **34.3万**（r2629）；重开招募滚到底部仍见 **精锐招募** 且看板三按钮齐全、保底文案“再普通招募 6 次必赠史诗或传奇 / 再普通招募 26 次必赠传奇”（r2630/r2632）；连续招募弹窗默认 **687 次 / 343,500 铜币**（r2635）= 持久化后的余额 343,919÷500。
- 存档 `extroByPool['1']={gainedOrange:5,totalRecruitCnt:61,sinceOrange:0,sincePurple:0,pityOrange:0}`、`poolTotal['1']=61`、total=103、heroes=21、items=48、coins2=343,919（`_save_after_r169_pulls.json` 快照）。
- 687 抽后重启重连：主城 HUD 铜币回到 37.4万（已恢复干净存档后的 r2637）。

## 4. 单测（203→207 OK）

- `Round169ContinuousRecruitTests`：
  1. `test_continuous_recruit_captured_body_round169`：`MAX_RECRUIT_COUNT>=748`；实抓 492 body 字段语义（pool1/recruitType=4/poolType=1/continueNum=10/payMode=1）；同 body → `[493,552]`、pulls=10、**field6=10**、poolTotal['1']=10、total+10、铜币 coins['2'] 与 resources['7'].stock 同步 −5000、技能点不变。
  2. `test_continuous_recruit_large_count_and_single_no_field6_round169`：60 抽（旧上限 30 之上）→ pulls=60、field6=60、铜币 −30,000、poolTotal=60；普通单抽（recruitType=1）→ 不写 field6。
  3. `test_continuous_recruit_autostop_sets_actual_count_round169`：铜币 1200、请求 10 → 只抽 2、**field6=2**、铜币 200、poolTotal=2。
  4. `test_base_pools_hidden_by_default_and_diag_toggle_round169`：默认 DISPLAY 不含 1/2、1288 field1=51；模拟诊断态 → 53 且含 1/2。
- 全量：`python -m unittest discover -s server\tests` → **Ran 207 tests … OK**（工作区与镜像）。

## 5. 收尾/干净态
- 恢复 `analysis/_save_before_r169.json`；以**默认方式**（无 env）重启，19:32:57 重连；主城（r2637）；开招募 `1288 (1053 bytes)` 默认 51 池、列表无精锐招募（r2638）→ 关闭回主城。
- 核对干净：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6} / totalRecruitCnt=42 / hero_arms=[] / 无 talents**（coins2=374443 含自然恢复）；服务端运行中（默认模式）。

## 6. 边界 ⚠️
1. **常态入口不可达**：连续招募按钮仅 HRPT_Base 精锐招募显示；该池按 R32 用户要求默认隐藏（1288 不发 1/2）。本轮实机通过诊断 env `CFDG_RECRUIT_SHOW_BASE_POOLS=1` 临时展示 1/2 验证；若要让玩家常态使用连续招募，需要重新展示精锐招募（待用户决策，未擅自改变默认展示）。
2. **自动停止仅在入口按余额判定**：正常 UI 滑块上限=客户端可见铜币÷500（与服务器 `resources['7']` 同源），故未自然触发“请求>余额”；`continueStop` 路径由单测覆盖（R134 + R169 field6=实际次数）。官方“过程中因自动分解额外消耗铜币导致提前停止”的语义未抓包对齐——本服为一次性预扣招募费（`pool_cost` 全额）后再结算自动分解；此差异保留为自建 ⚠️。
3. **奖励总览口径**：`PopupBox_HeroLotteryNew` 只汇总绿/蓝/紫（Q_Green/Q_Blue/Q_Purple）英雄/技能卡；10/51 抽样本只有 5★英雄卡与信物 → 总览仅“获得技能点 0”；687 抽样本出现 4★李道玄 → 正确显示“获得4星结果”；绿/蓝行未在样本中出现。
4. `autoCost>0`（自动分解扣费）时的汇总页渲染未实机：池 1 抽取不产出技能卡（自动分解对象），三次实机 autoCost 均为 0/0；自动分解扣费汇总仅代码/单测路径。
5. 仅实机 pool 1（HRPT_Base）；pool 2 传奇现世与 type=4 限时/复刻池无连续招募按钮（r2604/r2574）；连续招募仅对 pool 1 铜币计费验证。
6. 687 抽走的是官方滑块默认拉满（余额上限）路径；748（初始铜币 374,354 时）未实机提交，但 687 已覆盖 `MAX_RECRUIT_COUNT` 上调与大批量 493（11,692B）。

## 7. 证据/文档
- `analysis/r169_continuous_recruit_live_log.txt`（19 行：19:19 诊断 1288=1079B、10/51/687 三次 492/RecruitHero/493、4 次 Login、默认 1288=1053B）
- `analysis/r169_continuous_recruit_live_logcat.txt`（11 行：连续弹窗/汇总页开合 + 修复前 HeroLotteryUtil.lua:758 nil 报错栈）
- `analysis/r169_dump_mem.py`、`analysis/r169mem/arena.bin`（本地 1GB，不入库）
- 图 768–781（`docs/screenshots/`，对应 `analysis/r2617…r2638.png`）
- 文档：清单 D10/E4/§CS Round 169、README §140、update-record §165
