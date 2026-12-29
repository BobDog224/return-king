# Round 144（D10）官方「心愿招募」客户端/协议只读调研（B）

> 范围：只读调研（不改 server/、不重启、不操作模拟器/存档）。本报告基于
> `analysis/mem23/arena.bin`（base `0x4F14C000000`）Lua 5.4 字节码反汇编、
> `analysis/apk_net_pb/{cs_hero,attr_combine}.pb`、`analysis/ResHero.pb`（配置表 schema）、
> `server/hotfix/HeroRecruitGeneralPool_replace.pbin`、`analysis/apk_story/s1004_*`、
> 官方 552 抓包 `analysis/official_rootattr_big/552_004.json`，以及本轮同步产出的
> 实机证据 `analysis/r144_wish_integration_evidence.md` / `r144_wish_live_log.txt`。
>
> 反汇编工具：`analysis/r144_lua_dis.py`（修正了 `mem_lua.py` 的 Bx/sBx/sJ/B-127/C-127
> 字段解码；JMP 目标 = idx+1+((w>>7&0x1FFFFFF)-0xFFFFFF)，LOADI 值 = Bx-65535，
> EQI 立即数 = B-127）。下文的「Lxxx」为函数 `linedefined`（`Proto.ints[7]`），
> 「#n」为指令下标。

## 0. 结论摘要（TL;DR）

1. **左页签 = 1288 field1 `poolInfo`（`timeLimitLotteryInfo`）驱动**。`Menu_HeroLotteryMain_UGUI:RefreshLeftList`
   （L958-1033）调用 `mgr.herolottery:GetShowCfg()`；`HeroLotteryMgr` L874-914 聚合
   `GetTimeLotteryInfo()`（L546-562，遍历 `timeLimitLotteryInfo`）+ resident/season/other/package 五路。
   心愿池只能走 **field1**（不进 residentList/seasonCardInfo/otherCardInfo/packageInfo）。
   每池须过 4 道关：`GetTimeLiimitLotteryOpen(entry)`（L929-946）→ `recruitPoolId~=nil` →
   `GetHeroRecruitGeneralPoolById` 有行 → `Data:CfgCheck(cfg)` 与 `CfgMutexCheck(cfg)`。
2. **26 个心愿池行本身已满足本地 CfgCheck**：`server/hotfix/HeroRecruitGeneralPool_replace.pbin`
   中 26 行均含 f2=4、f8 价格、f12 name、f15 sort、f19 `ui_n_menuhero`、f20 tagSprite、
   f28 showTips、f44 `wishConfigIdx`=池 id、f45-48 `wishBgId*` 全部非空；f16/f50 仅 330/478=30/1030；
   **f96 `isSkipWishPoolId` 26 行全部缺省（=false）**；f74 `isSpecialWishPool` 仅 330/351/361/367/373/385=1；
   f71 `wishBtnPos` 除 319/500/600/19 外均有。
3. **`WhetherToDisplayWishPool(poolId)`（HeroLotteryUtil L197-208）= `poolId~=nil and cfg~=nil and cfg.wishConfigIdx~=nil`**
   （即只看本地热更表 f44，不看 552）。`isSkipWishPoolId`（f96）只影响 `showWishGuide` 引导动画
   （L1712 #113-125：`showWishGuide[id] = not isSkipWishPoolId`），**不影响页签/心愿面板显示**。
4. **选心愿**：`OnClickWishBtn2`（L607-628）依次校验 `showCfg`→`extro(552).wishControl`→
   `HeroLotteryUtil.GetWishCfgByPoolId(poolId)`，再调
   `JumpUtil.JumpToChooseWishHero(wishControl, showCfg.id, wishCfg, 1, false)`（JumpUtil L1319-1325），
   打开 `Menu_ChooseWishHero`，参数 `{wishInfo=wishControl, poolId, wishCfg, selectIndex=1, hideEvt=false}`。
   `GetWishCfgByPoolId`（L236-253）要求 552 `wishControl.wishId` 命中本地
   `WishRecruitControlConfig[id=wishConfigIdx].wishPool[].wishId`（26 行均为 **1**）；否则 LogWarning 不跳转。
   2199 `ChooseRecruitWish_C2S{1:poolId, 2:repeated WishSlotInfo{1:slotId,2:rewardId}}`（`rewardId` 取自
   `WishSelectPoolConfig[slotInfo.wishPoolId].rewardInfo[].rewardId`，如 2000088/2000059）。
   实机样本：`08f802 1206 0801 10d8897a 1206 0802 10bb897a`（pool 376；slot1=2000088 荆轲，slot2=2000059 张良）。
5. **领奖**：`OnClickWishReawrd(rewardIndex)` 的 `rewardIndex` 是 `activeRewardInfo` 的 **1-based 下标**
   （列表项用 `GetIndex()+1`，横屏倒序 `#activeRewardInfo-(GetIndex()+1)+1`；L3623-3633、L3639-3701）。
   已领判定 `GetWishRewardState(poolId,index)`（L319-331）= `extro.wishControl.activeRewarded[ activeRewardInfo[index].recruitCnt ] == true`
   ——**`activeRewarded` 存的是已领取档位的 `recruitCnt` 阈值**（官方样本 `[10,20]`、`[10,20,40]`、`[5,10,20]`）。
   未领取且 `recruitCnt <= extro.recruitIndex` 时，**2205 第二字段传 `activeRewardInfo[index].recruitCnt`**
   （L2711 #31：`RequestGetWishRecruitActiveReward(showCfg.id, R2.recruitCnt)`）。实机 `08f8021032`=pool 376、50 档。
   2206 回包 `{1: repeated ItemArray}`，`HeroLotteryNet` L176-193 成功后
   `UIUtil.ShowGetItem2List(items[1])` 弹「恭喜获得」。
6. **官方 552 样本 `wishPoolRewardIdSet(43)` = 各池各槽 `finishWishReward` 的汇总**
   （`[2000038, 2000040, 2000163]`），**不是**已领档位（那是 `activeRewarded`），**不是** 2300xxx 档位奖励包；
   且已加载 Lua 无任何函数读取 field43（全 1246 个脚本函数常量扫描仅 `activeRewarded`/`activeRewardStates` 命中）。
7. **256 池首次刷新时序（实机观察）**：登录 552 后 1379 热更（73,583B，含 26 心愿池行）才到达；
   首次进招募页仍显示旧 6 池，退出重进（再发 1287→1288）后才渲染 26 心愿池。
   实机 12:17:42 登录→552/1379，12:18:30 再次 1287→1288(679B, field1 46 条) 后才出现 26 页签。
8. 实机已全流程验证 376「起航特选」：选荆轲+张良→160 抽两心愿提前完成→领 50/100/160 档→重登保持→恢复干净档
   （见 `analysis/r144_wish_integration_evidence.md` 与图 568–583）。

---

## 1. 页签显示条件

### 1.1 列表数据源与过滤链（证据）

- `Menu_HeroLotteryMain_UGUI` **L958-1033** `RefreshLeftList`：
  - #6-12：`self.allCfg = mgr.herolottery:GetShowCfg(self.nowType, self.packgeToggleVal)`（横屏分支 #6-12；竖屏 #14-21）。
  - #22-58：按 `entry.listItemType == HeroConstDef.LotteryMainListItemDataType.Toggle` 构造 `self.toggleCfg`；
    `SelectPackage` 条目（packageId）展开为其 `packageInfo[].poolId` 对应 pool。
  - #59-66：`if self.isGm then self.allCfg = mgr.cfg:GetHeroRecruitGeneralPool() end`（GM 才显示全部池）。
  - #117-121：`table.sort(self.allCfg, 比较器)`。比较器 **L1003-1013**：
    `sa = toggleSort[a.id] or a.sort or 0; sb = toggleSort[b.id] or b.sort or 0; return sb < sa`
    → **按 sort 降序**（同 sort 顺序由 table.sort 不稳定决定）。
  - 结论：**页签 = 1288 渲染出的池配置列表（`allCfg`）排序后的结果**；没有独立的「心愿页签」硬编码入口，
    26 个心愿池是作为 26 个独立 Toggle 页签出现（实机图 568 已证）。
- `HeroLotteryMgr` **L874-914**（聚合器，即 `GetShowCfg` 的实现体；其自身名字未出现在函数 K 中，
  由 `Menu` L958 的 `GetShowCfg` 调用 + 行为对应；参数 `nowType/packgeToggleVal` 在函数体内未被引用）：
  ```
  FuncUtil.PCall(self.GetTimeLotteryInfo, self)      -> TblUtil.Append
  FuncUtil.PCall(self.GetResidentInfo, self)         -> Append
  FuncUtil.PCall(self.GetSeasonCard, self, season...) -> Append
  FuncUtil.PCall(self.GetOtherCard, self)            -> Append
  FuncUtil.PCall(self.GetPackageWaitSelect, self)    -> Append
  FuncUtil.PCall(self.GetPackageInfo, self, season...) -> Append
  ```
- `HeroLotteryMgr` **L1207-1231**（1288 回包赋值）：`timeLimitLotteryInfo = R1`（`rsp.poolInfo`）、
  `ifRookieRecruitOpen=R2`、`residentInfo=R3`、`lotteryNetInfo=R4` → 1288 的 field1 即 `timeLimitLotteryInfo`。
- `HeroLotteryMgr` **GetTimeLotteryInfo L546-562**：遍历 `timeLimitLotteryInfo`，逐个：
  1. `HeroLotteryUtil.GetTimeLiimitLotteryOpen(entry)` 为真；
  2. `entry.recruitPoolId ~= nil`；
  3. `cfg = mgr.cfg:GetHeroRecruitGeneralPoolById(entry.recruitPoolId)` 非 nil；
  4. `self.Data:CfgCheck(cfg)` 为真；
  5. `self:CfgMutexCheck(cfg)` 为真；
  6. `table.insert(result, cfg)`（插入的是**配置行**，不是 1288 entry）。
- `HeroLotteryUtil` **GetTimeLiimitLotteryOpen L929-946**（反汇编还原）：
  ```
  if not info or info.openTimeSpePoint == nil or info.durationTime == nil then return false, 10000 end
  if info.durationTime == -1 then return true, -1 end
  local now = mgr.time.serverUTCTs
  local endTime = info.openTimeSpePoint + info.durationTime * 3600
  return now < endTime, endTime - now
  ```
  即：`openTimeSpePoint` 为秒级开服时间点，`durationTime` 按**小时**；只判上界（不判未到开始时间）；
  `durationTime=-1` 永久开。服务端现有 `_time_limit_info` 发 `openTimeSpePoint=now-3600`、
  `durationTime=POOL_DURATION_HOURS.get(pid, 720)`（30 天）→ 必过。
- `CfgMutexCheck`：`Mgr` 内仅 **L942-944** 一个 3 指令函数（`LOADTRUE; RETURN1`，无 K），
  与 `self:CfgMutexCheck(cfg)` 的调用形态吻合，**高置信推断为恒 `true` 的空实现**
  （该文件主 chunk 未被 arena 保留，无法从 TString 定义处直接确认；若实机池被 `CfgMutexCheck` 过滤，
  现象会是 1288 已含该池但页签不出现）。
  同类：`Menu_HeroSkillDetail` L241-595 的 `GetShowCfg` 与本功能无关（技能详情）。

### 1.2 `CfgCheck` 逐字段（`HeroLotteryDataCtrl.lua` L410-477，195 指令）

参数：`lotteryCfg`（配置行）。错误前缀 `lotteryCfg <id>`，用 `mgr.zongheLog:Error(...)` 记日志并 `return false`。
按指令顺序还原：

| # | 条件（失败→Error 文本→false） | 证据指令 |
|---|---|---|
| 0-3 | `lotteryCfg == nil` → 直接 `false`（无日志） | #0 EQK K[0]=nil |
| 4-18 | `cfg.poolType == nil` → `" poolType == nil"` | #4-6，#7-16 |
| 19-21 | `cfg.coinCost == nil` → `" coinCost == nil"` | #19-21 → 34-45 |
| 22-33,46 | `coinCost.costType`、`coinCost.resourceType`、`coinCost.recruitTicketsItemId` **全为 nil** → `" coinCost == nil"`（同文本） | #22-33 → 34-45 |
| 46-53 | `coinCost.singleCostNum == nil` → `" coinCost == nil"` | #46-49（k=1 语义）→ 54-65 |
| 50-53 | `coinCost.fiveCostNum == nil` → `" coinCost == nil"` | #50-53 → 54-65 |
| 66-80 | `cfg.name == nil` → `" name == nil"` | #66-68 → 69-80 |
| 81-95 | `cfg.tagAtlas == nil` → `" tagAtlas == nil"` | #81-83 → 84-95 |
| 96-107 | `sceneId`、`scenePathId` **都非 nil 时**须 `scenePathId % 1000 == sceneId`，否则 `" sceneId Error"`；任一为 nil 则整段跳过（跳到 120） | #96-107（#98→120、#101→120、#107→120） |
| 120-134 | `wishConfigIdx` **非 nil 时**：`wishBgId`、`wishBgId2`、`wishBgIdV`、`wishBgId2V` **四个全部非 nil**，任一缺 → `" wishBgId == nil"`；`wishConfigIdx == nil` 直接跳到 147 | #120-134（#122→147，#125/#128/#131/#134→135 error） |
| 147-176 | `posterId`（repeated）存在则遍历，每个 `self:PosterCfgCheck(posterId[i])` 须真，否则 `" posterId not find :<id>"`；`posterId` 空/无则跳过 | #147-176 |
| 177-194 | `cfg.sort == nil` → `" sort == nil"`；否则 `return true` | #177-191 |

补充：`hidden` 类字段（`isSkipWishPoolId` f96、`isSpecialWishPool` f74、`wishBtnPos` f71、`showTips` f28、
`tagSprite` f20、`wishConfigIdx` f44 本身）**均不在 CfgCheck 校验范围**；CfgCheck 只决定「该 cfg 能否进入列表」。

### 1.3 hotfix 26 行字段核对（`server/hotfix/HeroRecruitGeneralPool_replace.pbin`，119 行）

- 26 心愿池 id：319,322,326,330,334,345,351,361,367,368,373,376,377,385,428,433,439,451,456,463,478,481,494,534,539,549。
- 共同字段（全部已存在，无需补）：`f2=4`、`f12` 名称、`f13` 描述、`f18=10`、`f19='ui_n_menuhero'`、
  `f20='wishstone'`（376 为 `'lottery02_qhtx1'`）、`f28=4`、`f44=池id`、`f45/f46/f47/f48` 均非空、`f39` 规则文案、`f36` 每日上限（200/250）、`f15` sort。
- 价格 `f8`：319/322/326/334/368/377/428/433/439/451/456/463/481/494/534/539/549 = `{1:15,3:198,4:928}`（帝国币）；
  330/345/351/361/367/373/385/478 = `{1:1,3:198,4:928}`（金币）；376 = `{3:1,4:5,5:99103}`（特选券 1/5）。
- `f15 sort`：319=96；322/326/334/345/351/361/428/433/439/451/456/463/481=96；330/478/494=97；376=4501；
  368/377=4051；367/373/385=4052；534/539/549=4053。对照：500=4997、600=500、19=97。
  **按降序排序后** 376「起航特选」位于 500 之后（约第 2 个页签），随后 549/534/539、367/373/385、368/377，
  再 600；sort 96/97 的池落在列表靠后（需要滚动）。这与实机「点起航特选(376)」成功一致。
- `f16/f50`：仅 330、478 有 `f16=30, f50=1030`（1030%1000=30 ✓）；其余 26 池均缺省（成对 nil，CfgCheck 跳过）。
- `f74 isSpecialWishPool=1`：330、351、361、367、373、385；`f94 togShowState=1`：373、385；其余无。
- `f71 wishBtnPos`（8 个坐标的 repeated int）：319 无、其余 26 池（除 376? 376 有）多数有；用于 `RefreshWishBg` L1208-1237 摆放
  `m_PanTitleFullMidBtn/m_PanTitleFullMidBtn1`（仅在 `WhetherToDisplayWishPool` 且 `#wishBtnPos==8` 时）。
- `f96 isSkipWishPoolId`：**26 行均缺省** → `not nil = true` → `showWishGuide[poolId]=true`（首次进入播放引导动画）。
  若希望跳过引导可给行加 f96=1（可选，不影响显示）。

### 1.4 心愿面板/按钮显示条件（`WhetherToDisplayWishPool`、`isSkipWishPoolId`、`wishBtnPos`）

- `HeroLotteryUtil` **L197-208**：
  ```
  function HeroLotteryUtil.WhetherToDisplayWishPool(poolId)
    if poolId == nil then return false end
    local cfg = mgr.cfg:GetHeroRecruitGeneralPoolById(poolId)
    return (cfg and cfg.wishConfigIdx) and true or false
  end
  ```
  注意：它只依赖**本地热更表 f44**；即使 552 没带 `wishControl`，`m_PanWish/m_PanWish3D` 也会显示（但内部数据缺失）。
- `Menu_HeroLotteryMain_UGUI` **L1712-1989** `RefreshWishPanel`（726 指令）关键分支：
  - #0-24：`local w = WhetherToDisplayWishPool(showCfg.id)`；`m_PanWish`、`m_PanWish3D` 按 `w` 显隐；
    `m_Pan_Bottom` 恒显示；`m_NamePan` 按 `not w` 显隐（非心愿池显示普通名称栏）。
  - #25-26：`if not w then return end`。
  - #27-30：`InitTeamplateBox()`、`RefreshWishBg()`。
  - #31-36：`self.wishCfg = GetWishCfgByPoolId(showCfg.id)`；#37 `self.wishInfo = nil`。
  - #38-46：`extro = GetHeroLotteryExtroInfoByPoolId(showCfg.id)`；`extro == nil` → `self.wishDataMissing=true; return`。
  - #47-48：`self.wishInfo = extro.wishControl`。
  - #49-110：遍历 `wishInfo.slots` 做「是否已选心愿/可转换」判定（`GetWishConvertNum`、`rewardId`、`CheckWishConvertIsMax`），
    结果 R4/R5 控制 `m_Pan_Bottom` 显隐与按钮态。
  - #106-125：`showWishGuide[showCfg.id]` 初始化：`if showWishGuide[id]==nil then showWishGuide[id] = not showCfg.isSkipWishPoolId end`。
  - #126-183：`guide = showWishGuide[id]==true`；`m_PicWishBg_New.SetAlpha(guide and 1 or 0)`、
    `m_PicWishBg1_New.SetAlpha(guide and 0 or 1)`、`m_PanTitleFullMidBtn/…1`、`m_PanBtn1Yellow/…1`、`m_PanStart_P2` 联动。
  - #184-196：`wishDataMissing = (showCfg.isSkipWishPoolId==true or wishDataMissing)`（**注意 #196 把该字段重置为 false**；
    这里读的是 `showCfg.isSkipWishPoolId` 是**旧值**参与判断，随后清零）。
  - #356-403：**`nextWishRewardIndex` 计算**（见 §3.3）。
  - #475-519：`m_PicReceive:SetVisible(GetWishRewardState(poolId, nextWishRewardIndex))`；奖励列表 `m_ListWishBox` 按 `showWishList` 显隐。
  - 结论：**`wishConfigIdx`（f44）是心愿面板/按钮的唯一显示总开关**；`wishBgId*` 只是背景图 CDN id（缺失会被 CfgCheck 拦掉，不会走到壳）；
    `showTips`（f28）走 HeroLotteryMgr L184-223 / Menu L2369 区块的“再抽 N 次必得”提示分支；`tagAtlas/tagSprite` 仅页签图标；
    `sceneId/scenePathId` 用于 3D 场景/场景名；`showDesc`（f39）是规则文案。以上任一可选字段缺失，**不会把已通过 CfgCheck 的心愿池隐藏**。
- `RefreshWishBg` L1208-1237：`LoadCdnByPathID(m_PicWishBg_New, wishBgId / wishBgIdV)`、`LoadCdnByPathID(m_PicWishBg1_New, wishBgId2 / wishBgId2V)`
  （横屏用 `wishBgId/wishBgId2`，竖屏用 `wishBgIdV/wishBgId2V`）；`showWishGuide` 控制两张图的 alpha；
  `WhetherToDisplayWishPool` 且 `#wishBtnPos==8` 时用 `wishBtnPos[1..8]` 设置按钮 `anchoredPosition`。

### 1.5 1288 / 552 需要下发什么

**1288（GetTimeLimitRecruitPool_S2C，`cs_hero.pb`）字段**：
`1 poolInfo(repeated TimeLimitRecruitInfo{1:recruitPoolId,2:openTimeSpePoint,4:durationTime})`、
`2 ifRookieRecruitOpen`、`3 explicitInfo(RecruitGuaranteedExplicit)`、`4 residentList`、`5 seasonCardInfo`、
`6 otherCardInfo`、`7 packageWaitSelect`、`8 packageInfo`、`9/10 weapon*`。
- 让 26 心愿池出现：**把 26 个池 id 加进 `DISPLAY_POOL_IDS`（服务端 `build_time_limit_pool_s2c` 的 field1 循环）**，
  每条 `_time_limit_info` 给 `recruitPoolId=池id, openTimeSpePoint≈now-3600, durationTime=720`（或 -1）。
  本服现网已实现：`server/hero_recruit.py` `WISH_POOL_IDS` 并入 `DISPLAY_POOL_IDS/POOL_GROUP/…`，
  1288 field1 从 20 条变 46 条（实机 679B）。
- 只加 1288 不够：客户端还会用**本地热更表** `GetHeroRecruitGeneralPoolById` 取行并 `CfgCheck`；
  热更表必须由 1379 覆盖到设备（本服 `server/hotfix/HeroRecruitGeneralPool_replace.pbin` 已含 26 行）。
- **1379 时序（实机观察）**：登录流程先 552、随后 1379（73,583B，含 26 心愿池行）；客户端首次进招募页时
  本地 26 行尚未生效/首次列表已缓存 → 仍只显示旧 6 池；**退出重进（再发一次 1287→1288）后**才渲染 26 心愿池
  （12:17:42 登录→552/1379；12:18:30 再次 1287→1288(679B) 后 26 页签，见 `r144_wish_integration_evidence.md` L31-32）。
  所以验证/交付说明要写：**登录后重进一次招募页**；或让 1379 在 1287 首刷前落地。

**552（`heroInfo.heroRecruit`，`attr_combine.pb proto_HeroRecruit`）为心愿 UI 需补**：
- `extroInfo(26)` 每个可见池一条 `proto_RecruitExtroInfo`；心愿池的条目要带：
  - `12 wishControl(proto_WishRecruitInfo)`：
    - `1 wishId` = **1**（必须命中 WishRecruitControlConfig.wishPool[].wishId；26 行均 1）；
    - `2 slots(repeated proto_WishSlotInfo)`：按 `slotInfo` 全量下发（含未选 `rewardId=0` 的槽）；
      每槽 `1 slotId`、`2 rewardId`（0 或候选 2000xxx/2020xxx）、`3 guaranteed`（=config `slotInfo[].guaranteedCount`，如 160/100/60/90/180/25/50/…）、
      `4 addTimeSec`、`5 beforeGua`、`6 intoCount`、`7 isFinishWish`、`8 finishWishReward`；
    - `3 activeRewarded(repeated int32)`：**已领取档位的 `recruitCnt` 阈值**（如 `[50,100,160]`；官方样本 `[10,20]`、`[10,20,40]`、`[5,10,20]`）。
  - 也可顺带 `15 activeRewardStates`（=普通招募活跃奖励用，心愿不用）；`13 newOrangeIdSet` 等可缺省。
- `recruitLimit(25)`：心愿池也要有一条 `{poolId,dailyRecruitTimes,totalRecruitTimes,durationToFresh}`（`HeroLotteryMgr:GetRecruitCntByLottertType` 索引；缺会报 nil netInfo）。
- `43 wishPoolRewardIdSet(repeated int32)`：**所有已完成心愿位 `finishWishReward` 的汇总**（官方样本 `[2000038,2000040,2000163]`）。
- `31 recruitSeason/42 recruitPackageInfo` 等与心愿无关。
- 重要：`GetHeroLotteryExtroInfoByPoolId`（L184-194）是按 `extroInfo[i].poolId` 查找的；**若某心愿池没有 extroInfo 条目，
  OnClickWishBtn2 会报 "wish data is nil" 且 `RefreshWishPanel` 直接 `wishDataMissing` 返回**；`recruitLimit` 缺条目另有 `netInfo` nil 报错。

---

## 2. 选心愿流程

### 2.1 点击与跳转（`Menu_HeroLotteryMain_UGUI` L607-628 `OnClickWishBtn2`）

反汇编还原：
```
function Menu_HeroLotteryMain_UGUI:OnClickWishBtn2()
  local showCfg = self.showCfg
  if not showCfg then U3D.Debug.LogWarning("[Menu_HeroLotteryMain_UGUI] OnClickWishBtn2 fail: showCfg is nil"); return end
  local extro = HeroLotteryUtil.GetHeroLotteryExtroInfoByPoolId(showCfg.id)
  if not extro or not extro.wishControl then
    self.wishDataMissing = true
    U3D.Debug.LogWarning(string.format("[Menu_HeroLotteryMain_UGUI] OnClickWishBtn2 fail: wish data is nil, poolId=%s", tostring(showCfg.id)))
    return
  end
  local wishCfg = HeroLotteryUtil.GetWishCfgByPoolId(showCfg.id)
  if not wishCfg then
    U3D.Debug.LogWarning(string.format("[Menu_HeroLotteryMain_UGUI] OnClickWishBtn2 fail: wishCfg is nil, poolId=%s", tostring(showCfg.id)))
    return
  end
  JumpUtil.JumpToChooseWishHero(extro.wishControl, showCfg.id, wishCfg, 1, false)
end
```
- 日志锚点（logcat）：`[Menu_HeroLotteryMain_UGUI] OnClickWishBtn2 fail: ...`。
- 与 `OnClickWishBtn1` 对称的还有事件绑定（L132 init：`m_Btn1→OnClickWishBtn1`、`m_Btn2→OnClickWishBtn2`、`m_BtnSelect` 等）；
  `OnClickWishBtn1` 的函数体未在已加载函数中单独定位（可能同为 `JumpToChooseWishHero` 的另一路径/闭包），**未确定**。

### 2.2 `JumpUtil.JumpToChooseWishHero`（`JumpUtil.lua` L1319-1325）

```
function JumpUtil.JumpToChooseWishHero(wishInfo, poolId, wishCfg, selectIndex, hideEvt)
  if not ??? then return false end        -- #0-2 对某个 upvalue 判空（R4，非入参）
  mgr.ui:ShowStackUI(UIName.Menu_ChooseWishHero, {
      wishInfo = wishInfo,        -- 552 wishControl
      poolId = poolId,            -- showCfg.id
      wishCfg = wishCfg,          -- GetWishCfgByPoolId 返回的 WishPoolGeneralConfig
      selectIndex = selectIndex,  -- OnClickWishBtn2 传 1；其它入口传 nil
      hideEvt = hideEvt,          -- OnClickWishBtn2 传 false
  })
end
```
- 参数实参：`JumpToChooseWishHero(extro.wishControl, showCfg.id, wishCfg, 1, false)`。
- L1277-1279 / L1279-1281 另有闭包同样调用（传 `wishInfo`、`showCfg.id`、`wishCfg`、`selectIndex=upvalue`、`hideEvt=false`），
  推测为面板内「更换心愿」按钮的回调。
- L1328-1333 是 `JumpToChooseWishHeroByPoolId(poolId, selectIndex, hideEvt)` 形式封装：
  内部 `GetHeroLotteryExtroInfoByPoolId(poolId).wishControl` + `GetWishCfgByPoolId(poolId)` → 调 `JumpToChooseWishHero(...)`。

### 2.3 `Menu_ChooseWishHero` 脚本状态与可推断契约

- `Menu_ChooseWishHero` / `Menu_ChooseWishHero_UGUI` / `Pan_WishHeroItemS` / `ListItem_ChooseWishHero_UGUI_CtrlData`
  **均不在 arena 已加载脚本中**（`mem_lua.py mem23 list 'Wish|ChooseWish'` 无）；仅类型名/`UIName.Menu_ChooseWishHero` 常量。
  因此提交代码不能直读，只能由 `HeroLotteryNet` 封装 + 官方抓包/实机反推。
- 请求封装 `HeroLotteryNet` **L162-173**：
  ```
  function HeroLotteryNet.RequestChooseRecruitWish(poolId, slots)
    local rsp = net.game:Req_ChooseRecruitWish_A2S({ poolId = poolId, slots = slots })
    if rsp.errorCode == 0 then return true end
    return false
  end
  ```
  （EQI sB 0、k=1；返回 false/true）。
- 协议（`cs_hero.pb`）：
  - `2199 ChooseRecruitWish_C2S_Msg { 1 int32 poolId; 2 repeated WishSlotInfo slots }`；
  - `WishSlotInfo { 1 int32 slotId; 2 int32 rewardId }`；
  - `2200 ChooseRecruitWish_S2C_Msg {}`（空；错误走通用 errorCode）。
  - `pc_proto_ids.json`：2199→`ChooseRecruitWish_C2S_Msg`，2200→`ChooseRecruitWish_S2C_Msg`。
- `slots` 结构：Lua 侧为数组，元素 `{slotId=<int>, rewardId=<int>}`；`rewardId` 取自
  `WishSelectPoolConfig[slotInfo.wishPoolId].rewardInfo[].rewardId`（`typeId=1 英雄/2 技能`；`rareId` 1004 均为 2/3）。
  服务端校验：`slotId ∈ wishCfg.slotInfo[].slotId`；`rewardId=0` 表示清空；非 0 必须 ∈ 该槽 `wishPoolId` 的候选表。
- 候选映射示例（`analysis/story1004/WishSelectPoolConfig_replace.pbin`，27 行）：
  - wishPoolId=10（319 池 slot1）：`2000058, 2000040, 2000048`；
  - wishPoolId=12（322/326 slot2）：`2000053, 2000052`；
  - wishPoolId=13（322/326 slot1）：`2000018,2000048,2000054,2000058,2000068,2000082,2000040,2000086,2000090,2000096,2000097,2000007,…`（21 个）；
  - wishPoolId=26（345/351/… slot2）：`2000052,2000053,2000059,2000081,2000083,2000088`（荆轲=2000088、张良=2000059、SP关羽=2000081、吕布=2000083 等）；
  - 376 两槽 `wishPoolId=88`：`2000088,2000053,2000081,2000070,2000037,2000059`（实机选 2000088 荆轲、2000059 张良）。
- 实机 2199 原始包（`r144_wish_integration_evidence.md` L34）：
  `body=19 08f802 1206 0801 10d8897a 1206 0802 10bb897a` → poolId=376；
  `slots[1]={slotId=1,rewardId=2000088}`、`slots[2]={slotId=2,rewardId=2000059}`。
  回包 2200（21B）+ 552；面板显示两英雄/概率提升/心愿值 0/90、0/180。
- 需要 552 数据：`extro.wishControl`（wishId、slots 的 `rewardId/guaranteed/beforeGua/intoCount`）与
  `wishCfg`（L236 查表结果）一起决定选愿页可选项/当前选择/进度；`wishCfg.slotInfo[].wishPoolId` 指到候选表。
- **未确定**：`Menu_ChooseWishHero` 提交时是否要求一次传全槽 / 是否只传改动槽 / 是否用 `slotId` 还是数组序号；
  本服实现按「传全槽或至少被选槽、按 slotId 校验、可重复覆盖」兼容，实机 376 两槽全传成功。

---

## 3. 领奖流程

### 3.1 点击 → `OnClickWishReawrd(rewardIndex)`

- **L3623-3633**（奖励列表项点击闭包；由 L3619-3636 `NewCtrlData`/`m_BtnSelect` 的 `AddBtnListener` 绑定）：
  ```
  local idx = self:GetIndex() + 1
  local n = #wishCfg.activeRewardInfo
  local rewardIndex = 0
  if mgr.ui:IsLandscape() then rewardIndex = (n - idx) + 1
  else rewardIndex = idx end
  menu:OnClickWishReawrd(rewardIndex)
  ```
  即**竖屏 = 下标（1-based）；横屏 = 倒序映射**（UI 从左到右对应高档→低档）。
- **L395-397** 闭包（主奖励按钮/`m_PicReceive` 等）：
  ```
  self:OnClickWishReawrd(self.nextWishRewardIndex)
  ```
- **L2711-2731** `OnClickWishReawrd(rewardIndex)`：
  ```
  local rewardInfo = self.wishCfg.activeRewardInfo[rewardIndex]
  local state = HeroLotteryUtil.GetWishRewardState(self.showCfg.id, rewardIndex)
  if state then
    UIUtil.ShowCommonListByRewardID(rewardInfo.rewardId)      -- 已领：只展示
  else
    local extro = HeroLotteryUtil.GetHeroLotteryExtroInfoByPoolId(self.showCfg.id)
    if rewardInfo.recruitCnt <= extro.recruitIndex then
      if mgr.herolottery.Net:RequestGetWishRecruitActiveReward(self.showCfg.id, rewardInfo.recruitCnt) then
        self:RefreshUI()
      end
    else
      UIUtil.ShowCommonListByRewardID(rewardInfo.rewardId)    -- 未达：只展示
    end
  end
  ```
  （#21-24 LE：`if R6 > R5` 跳 38 展示；`R5=extro.recruitIndex`、`R6=rewardInfo.recruitCnt`；#31 `GETFIELD R2.recruitCnt` 为第 2 实参。）

### 3.2 `nextWishRewardIndex` 计算（L1712 #356-403，1-based）

反汇编还原：
```
local active = self.wishCfg.activeRewardInfo
self.nextWishRewardIndex = 0
local maxR = extro.recruitIndex or 0
local lastCnt, ceilR = 0, 0
local nextCfg = nil
if active then
  local n = #active
  lastCnt = active[n].recruitCnt
  ceilR = math.min(lastCnt, maxR)       -- #368-376
  nextCfg = active[n]
  self.nextWishRewardIndex = n          -- 初值 = 最后一档
end
for idx, r in pairs_safe(active) do
  if ceilR < r.recruitCnt then          -- 尚未到达的最近一档
     nextCfg = r; self.nextWishRewardIndex = idx; break
  elseif not HeroLotteryUtil.GetWishRewardState(poolId, idx) then   -- 已到达但未领
     nextCfg = r; self.nextWishRewardIndex = idx; break
  end
end
-- #404-415: m_LabNumber1:SetTextContent(tostring(nextCfg.recruitCnt))
```
即：**第一个「未到达」或「已到达但未领取」的档位下标（1-based）**；全部到达且已领时停在最后一档 `n`。
（`GetWishRewardState` 为真=已领取，故已领的到达档会被跳过。）
- 面板按钮 `m_PicReceive.SetVisible(state)`、`m_eff_getreward_remind_1`（L469-479、L699-724）均用该索引；
  全部领取后 `nextWishRewardIndex` 仍为 n，`GetWishRewardState(n)` 为真 → 显示已领/可回看。

### 3.3 `GetWishRewardState`（HeroLotteryUtil L319-331）与 `activeRewarded` 语义

```
function HeroLotteryUtil.GetWishRewardState(poolId, index)
  local extro = GetHeroLotteryExtroInfoByPoolId(poolId)
  if extro and extro.wishControl and extro.wishControl.activeRewarded then
    local rewardInfo = GetWishCfgByPoolId(poolId).activeRewardInfo[index]
    local claimed = extro.wishControl.activeRewarded[rewardInfo.recruitCnt]   -- 关键：#19-22
    return claimed == true
  end
  return false
end
```
- 注意：`activeRewarded[rewardInfo.recruitCnt]`（用**门槛值**索引，不是下标）。
- **官方 552 抓包实锤**（`analysis/official_rootattr_big/552_004.json`）：
  - `extroInfo[68].wishControl.activeRewarded = [10, 20]`（该池档位 10/20/40，已领 10、20）；
  - `extroInfo[70].wishControl.activeRewarded = [10, 20, 40]`；
  - `extroInfo[133].wishControl.activeRewarded = [5, 10, 20]`（档位 5/10/20）。
  → 线上 wire 值就是 `recruitCnt` 阈值列表；客户端能正确判定已领（实机 376：`activeRewarded=[50,100]` 时 50/100 档绿勾、160 档可领）。
  **实现必须下发阈值列表，不能发 `[1,2,3]` 下标**。

### 3.4 2205 → 2206

- `HeroLotteryNet` **L176-193**：
  ```
  function HeroLotteryNet.RequestGetWishRecruitActiveReward(poolId, rewardIndex)
    local rsp = net.game:Req_GetWishRecruitActiveReward_A2S({ poolId = poolId, rewardIndex = rewardIndex })
    if rsp.errorCode == 0 then
      local items = rsp.items
      if items ~= nil then UIUtil.ShowGetItem2List(items[1]) end
      return true
    end
    return false
  end
  ```
- 协议：`2205 GetWishRecruitActiveReward_C2S_Msg {1 int32 poolId; 2 int32 rewardIndex}`；
  `2206 GetWishRecruitActiveReward_S2C_Msg {1 repeated ItemArray items}`；
  `ItemArray {1 repeated ItemInfo items; 2 int64 time}`；`ItemInfo {1 int32 itemId; 2 int32 itemNum; 3 repeated Info info}`。
- **wire 上 `rewardIndex` 字段实际是 `recruitCnt` 阈值**（L2711 #31）；服务端应按阈值匹配档位
  （可兼容 1-based 下标作兜底，但官方客户端只发阈值）。
- 实机样本（`r144_wish_integration_evidence.md` L41-43）：
  - `2205 body=5 08f8021032` → pool=376，50（`0x32`）→ `rewardId=2300311`、`granted=[7003×100]` →
    `2206 30B …0a070a0508db361064`（`0a07` ItemArray、`0a05 08db36 1064` = item 7003=0x1B5B? `db36`=7003，`1064`=100）→ `PopupBox_GetItem2`「恭喜获得」帝国币×100 → 面板 50 档绿勾；
  - 之后 `1064`=100 档 → `2300312`（7003×100）；`10a0 01`=160 档 → `2300313`（7003×200）；背包 `items['7003']` 150→550。
- `wishPoolRewardIdSet` 与领奖：**领档位不改变 field43**（官方语义 field43=finishWishReward 汇总；实机修正后 376 下发改 `[2000088,2000059]`，与 2300311/312/313 无关）。
- 奖励包来源：`WishActiveRewardInfo{1 recruitCnt, 2 rewardId}`（rewardId ∈ 2300222-2300224 / 2300311-2300313 / 2300326-2300328 / 2500285），
  由 `RewardConfData` 解析为物品（376 的 2300311/312/313 = 7003 帝国币道具 100/100/200；539 的 2300326 = 7003×100）。
  本服 `server/wish_recruit.json` 已带 `items` 映射；`claim_active_reward` 通过 `player_data.add_item` 入包。

### 3.5 名单/按钮刷新用哪个字段

- 已领状态/绿勾/`nextWishRewardIndex` 用 **`activeRewarded`（阈值集合）**；
- `wishPoolRewardIdSet(43)` 已加载 Lua **不读取**（1246 个脚本函数常量扫描仅 `activeRewarded`/`activeRewardStates` 命中；
  `activeRewardStates(15)` 属 `RecruitActiveRewardCommonConf` 普通招募活跃奖励，非心愿）；仍建议按官方语义下发（兼容 C++/未来 UI）。
- `m_PicReceive`（主按钮）显示 `GetWishRewardState(nextWishRewardIndex)`；`m_ListWishBox` 各项各自 `GetWishRewardState(idx)`（L3639-3701）。

---

## 4. 实机准备建议（最短路径）

> 说明：本轮实机已由 lead 侧完成并验证（376），以下为「若重做一次」的最短路径与证据位点。

### 4.1 服务端改动面（已落地，供核对）

1. `server/wish_recruit.py`（新，加载 `server/wish_recruit.json`）：26 池配置/候选/档位奖励包；状态 `hero_recruit.wishState[poolId]`；
   `build_wish_control()`（wishId=1、slots 按配置全量、activeRewarded=阈值 packed）、`wish_reward_id_set()`（finishWishReward 汇总）、
   `choose_wish()`（2199）、`claim_active_reward()`（2205，按阈值/兼容 1-based）、`default_featured_hero()`。
2. `server/hero_recruit.py`：`WISH_POOL_IDS` 并入 `DISPLAY_POOL_IDS/POOL_GROUP/POOL_NAMES/POOL_COST_CFG/POOL_SKILL_POINTS`；
   `DISPLAY_POOL_IDS` 最终 = `TIME_LIMIT_POOLS + SEASON_POOLS + (500,) + WISH_POOL_IDS`（46 条 1288 field1，另 201 走 field5）；
   `_draw_wish_one` 等心愿抽卡（选中心愿=按候选池等概率，积分/保底/提前完成）；493 追加 `field14 wishSlotInfo`；预览=候选并集。
3. `server/player_data.py`：`_recruit_extro_info` 追加 `field12 wishControl`；`_hero_recruit_attr` 每池（`POOL_GROUP` 51 池）下发
   `extroInfo`（心愿池带 wishControl）与 `recruitLimit`；`heroRecruit` 追加 `43 wishPoolRewardIdSet`（packed varints）。
4. `server/game_logic.py`：`t==2199` → 2200（+552 刷新）；`t==2205` → 2206 `{1:ItemArray}`（+552 刷新）；错误码 1 + note。
5. 存档注入（实机 376 用）：`items["99103"]`（376 特选券，实机 200 张）；可选 `coins`/`items["7003"]`；无需预置 `wishState`
   （缺省自动初始化）；`hero_recruit.extroByPool["376"].totalRecruitCnt` 可预置以测档位（或直接抽 160 次）。
   实机 376 抽 160 次：五连 ×32，`spentItem={'99103',5}`；`beforeGua` 到 90/180 前提前抽到目标英雄即 `isFinishWish=true`、
   `finishWishReward=rewardId`（2000088/2000059）、`activeRewarded` 依次 `[50]→[50,100]→[50,100,160]`。

### 4.2 从主城到心愿页的点击路径/坐标

- 现有招募页左侧页签坐标（r142 基线，1920x1080）：传奇英杰(214,140)、万里江山(214,248)、割据(214,345)、问鼎(214,440)、
  群雄(214,535)、新人特选(214,740)；底部功能入口：招募豪礼(76,1003)、复刻日历(214,1003)（横屏菜单栏为竖屏坐标，实机按 1920x1080 使用）。
- 新增 26 页签后列表按 sort 降序：**传奇英杰(500) → 起航特选(376, sort 4501) → 549/534/539(4053) → 367/373/385(4052) →
  368/377(4051) → 万里江山(600,500) → … → 330/478/494/19(97) → sort=96 一组**。
  因此**「起航特选」约在左侧第 2 项：预计 (214, 248) 附近**（原万里江山位置；其下各页签整体下移约 96px/项）。
  实机记录：「点『起航特选』(376)」→ 心愿面板，图 568/570；更精确坐标以实机截图 568 为准。
- 进心愿页后：面板显示两槽（0/90、0/180）、档位 50/100/160、今日上限 250、「开启心愿池/许下心愿」按钮；
  点「许下心愿/开启心愿池」→ `Menu_ChooseWishHero`（官方 6 候选：荆轲/SP关羽/吕布/黄忠/张飞/张良；提示“更换后心愿值不清零”），
  选荆轲+张良 → 确定（发 2199）。此步实机图 571-572；`Menu_ChooseWishHero` 坐标未在只读资料中给出，按实机截图点击。
- 抽卡后 `PopupBox_HeroLotteryShowReward` 出现「心愿英雄/已实现」标（依赖 493 field14 + 552 wishControl）；
  领取档位：面板奖励条 / 主奖励按钮（`m_PicReceive` 对应 `OnClickWishReawrd(nextWishRewardIndex)`）→ `2205` → `PopupBox_GetItem2`「恭喜获得」→ 确认后绿勾。
  实机 12:23:49 领 50 档、12:25:23 领 100 档、12:27 领 160 档（图 577-581）。

### 4.3 需要实机抓包/日志确认的观察点

- `server/logs/server.log`：
  - 登录：`S2C 552`（起止 offset/size；心愿池 extroInfo 是否带 wishControl；`43` 是否出现）；
  - `1379` 下发大小（73,583B）与 1288 先后顺序；
  - `1287`→`1288` 大小（26 池生效后 679B / 46 条 field1）；确认池 id 都在 field1；
  - `2199`：`CSHeader` 之后 body hex（`08f802 12...`）；服务器日志 `ChooseRecruitWish pool=376 changed=...`、回包 2200 size；
  - `2205`：body hex（`08f802 1032`）；日志 `GetWishRecruitActiveReward ... key=50 matched=recruitCnt rewardId=... activeRewarded=[50] wishPoolRewardIdSet=[...]`；
    回包 2206 size/hex（`0a070a0508db361064`）。
- `logcat`（Lua Warning 侧）：`OnClickWishBtn2 fail: ...`（`showCfg is nil`/`wish data is nil`/`wishCfg is nil`）→ 说明 552 wishControl/wishId 或本地 config 未到位；
  `attempt to index a nil value (local 'netInfo')` → 552 recruitLimit 缺心愿池条目；
  `PopupBox_HeroLotteryShowReward` / `Menu_ChooseWishHero` 相关 nil 报错 → 552 wishControl.slots 缺字段。
- **1379 时序**：登录后首次进招募页仍 6 池 → 退出重进后 26 池（已实机复现）；验证脚本应先等待/重进一次，或以 `1287` 二次请求作为“热更已生效”的标志。
- 未确定/仅单测：保底强制路径、330 intoLimit=2 重开、多槽并推、539 三槽（Popup 仅处理槽1/2）、非 376 池的实机抽卡与领奖；
  `CfgMutexCheck` 恒真、`resWishVersion(39)` 未下发、`rareId/needRedDot/guaCntFluctuation` 未用（1004 未配置）。

---

## 5. 官方 552 样本逐字段（`analysis/official_rootattr_big/552_004.json`）

- `heroInfo.heroRecruit.extroInfo[]` 中带 `wishControl` 的条目（节选）：
  - `[68]`：`wishControl={wishId:1, slots:[{slotId:1,rewardId:0,guaranteed:25,addTimeSec:1756735615,beforeGua:0,intoCount:1,isFinishWish:1,finishWishReward:2000038},
    {slotId:2,rewardId:2000052,guaranteed:50,addTimeSec:1756735615,beforeGua:25,intoCount:0,isFinishWish:0,finishWishReward:0}], activeRewarded:[10,20]}`；
  - `[70]`：slots 两槽均 `isFinishWish:1`，`finishWishReward:2000040 / 2000163`，`activeRewarded:[10,20,40]`；
  - `[133]`：`guaranteed:12/25`、`isFinishWish:1`、`finishWishReward:2000156 / 2000163`、`activeRewarded:[5,10,20]`；
  - `[34]`：单槽 `slotId:1,rewardId:2000040,guaranteed:160,beforeGua:0,intoCount:0`（池 319 系）；
  - `[44]`：单槽 `guaranteed:60`（池 330）；`[37]/[38]/[40]/[41]`：`guaranteed:100/200`（322/326 系）；
  - 另有大量空槽 `rewardId:0, addTimeSec:0`（未选心愿的池也带 wishControl）。
- `heroInfo.heroRecruit.wishPoolRewardIdSet = [2000038, 2000040, 2000163]` = 各槽 `finishWishReward` 去重汇总
  （官方样本中这些槽 isFinishWish=1；**不是** 2300xxx 档位奖励包；**不是**已领档位）。
- 结论：**wishControl 是逐池下发**（每个可见池在 `extroInfo` 里对应一条 `poolId` 的条目带 field12）；
  未选心愿的池也发 `wishId=1 + 全 0 槽`；服务端 `_hero_recruit_attr` 已按 `POOL_GROUP` 每池构造 extroInfo 并追加 wishControl。
- 旧样本 `552_004` 的 `extroInfo` 共 320 条（每池一条），其中 `extroInfo[i].poolId` 是池 id，`wishControl` 只出现在带 f44 的池上。

---

## 6. 未确定项 / 风险

1. `CfgMutexCheck` 恒 `true` 为高置信推断（Mgr 主 chunk 未保留，无直接函数名绑定证据）；若它实际按 poolType 互斥，现象为池进 1288 但页签不显示。
2. `Menu_ChooseWishHero` / `Pan_WishHeroItemS` 未加载：提交时是否要求全槽、是否只传改动槽、是否用 slotId/序号、候选排序/稀有度展示规则无法直读；现实现以「全槽/按 slotId 校验/可切换」兼容，实机 376 通过。
3. `GetShowCfg` 是否即 Mgr L874 聚合器（参数 `nowType` 是否参与过滤）：L874 函数体不引用 `nowType/packgeToggleVal`，推断忽略；若存在按 ShowType 过滤，需另证（`ShowType` 枚举定义未在已加载脚本找到）。
4. `activeRewarded[recruitCnt]` 依赖客户端把 repeated int32 解为“值=键”的集合语义；官方样本值=阈值、实机 376 显示正确，故按官方值下发即可。若某版本按数组下标，则需填充 1..n 布尔位（本服未触发）。
5. `wishPoolRewardIdSet(43)` 无已加载 Lua 读取，真实客户端用途（红点/已实现心愿标/跨池去重）未知；按官方语义（finishWishReward 汇总）下发，实机修正后生效。
6. `resWishVersion(39)` 未下发；`rareId/needRedDot/guaCntFluctuation`（1004 全未配）未使用；`intoCount`/`isFinishWish`/`addTimeSec`/`finishWishReward` 写入时机与 330 `intoLimit=2` 重开属自建语义（未官方对照）。
7. 2205 的 `rewardIndex` 按阈值已实机证实（`08f8021032` + 50 档）；是否所有官方版本一致未知。
8. 仅 376 实机抽卡/领奖；其余 25 池配置/候选/档位为静态+单测覆盖；539 三槽与客户端 Popup（仅槽1/2）边界未实机。
9. 页签排序同 sort 组的先后依赖 `table.sort` 不稳定比较器；坐标会受 26 池加入后的滚动位置影响，实机点击以截图为准。

---

## 7. 证据/文件索引

- 本报告工具：`analysis/r144_lua_dis.py`（`funcs/consts/dis`，正确解码 sJ/sBx/LOADI/B-127）。
- 客户端脚本（arena mem23，base 0x4F14C000000）：
  - `@./Module/HeroLottery/HeroLotteryDataCtrl.lua.bytes` L410-477 CfgCheck；
  - `@./Module/HeroLottery/HeroLotteryMgr.lua.bytes` L509-520(GetTimeLimitInfoByPoolId)、L525-542、L546-562、L566-584、L588-604、L608-717、L721-738、L742-765、L769-870、L874-914、L918-939、L942-944、L1207-1231；
  - `@./Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes` L132-419(init)、L395-397、L596-604、L607-628、L674-751、L958-1033、L1003-1013、L1208-1237、L1249-1304、L1277-1281、L1712-1989、L2325-2328、L2711-2731、L3623-3633、L3639-3701；
  - `@./Module/Hero/Util/HeroLotteryUtil.lua.bytes` L184-194、L197-208、L236-253、L256-282、L285-289、L292-316、L319-331、L350-388、L929-946；
  - `@./Module/HeroLottery/HeroLotteryNet.lua.bytes` L7-76、L77-93、L162-173、L176-193；
  - `@./Util/JumpUtil.lua.bytes` L1319-1325、L1328-1333；
  - `@./Module/HeroLottery/UI/PopupBox_HeroLotteryShowReward.lua.bytes` L612-724（wishControl 展示/GetWishGuaValue）。
- 协议：`analysis/apk_net_pb/cs_hero.pb`（2199/2200/2205/2206/1288/1481/1287/2644）、`attr_combine.pb`（proto_HeroRecruit field12/25/26/31/43、proto_RecruitExtroInfo、proto_WishRecruitInfo、proto_WishSlotInfo）、`common.pb`（ItemArray/ItemInfo/RecruitGuaranteedExplicit）。
- 配置 schema：`analysis/ResHero.pb`（HeroRecruitGeneralPool 1..96、WishRecruitControlConfig、WishPoolGeneralConfig、SingleWishSlotInfo、WishActiveRewardInfo、WishSelectPoolConfig、WishSelectSinglePoolConfig、HeroRecruitCoinCost）。
- 数据：`server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119 行；26 心愿行字段见 §1.3）；`analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin`（26 行）；`analysis/story1004/WishSelectPoolConfig_replace.pbin`（27 行）；`analysis/official_rootattr_big/552_004.json`。
- 实机/联调（同轮产出，供交叉引用）：`analysis/r144_wish_integration_evidence.md`（L31-48 登录/1379/1288/2199/2205/2206 时间线与原始包；图 568–583）、`analysis/r144_wish_live_log.txt`、`analysis/r144_wish_live_logcat.txt`；服务端新实现 `server/wish_recruit.py`、`server/wish_recruit.json`；`server/hero_recruit.py`/`player_data.py`/`game_logic.py` 的 R144 段。
- 旧基线：`analysis/r142_yingjie_daily_limit_and_wish_recheck_evidence.md`（D10 配置纠错；WishRecruitControlConfig/26 池行首次复核）、`analysis/r142_yingjie_daily_live_log.txt` 与页签坐标。

（完）
