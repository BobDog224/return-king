# Round 185（2027-01-01）：D16 精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还，239→240 测试）

## 0. 结论

本轮回到最高优先级（英雄/装备养成），对 **D16 装备精炼 Refining** 做完整的实机验收（服务端实现与 15 节点配置 R173 已有，本轮**无服务端代码改动**；新增 1 个回归单测固化实机全链序列）：

1. **余下 11 个节点全部实机通过**（百里剑 200050，arm1 从 `refiningInfo.curNodeId=301` 起）：
   `302 初锻二 → 401 定型 → 501 定型一 → 502 定型二 → 601 砺锋 → 701 砺锋一 → 702 砺锋二 → 801 赋灵 → 901 赋灵一 → 902 赋灵二 → 1001 神兵`。
   每次客户端点「精炼」→ 弹窗「一键放入」→「精炼」→ 实抓 `3674` → 服务端 `equip_arms.refining()` 扣 **百里剑碎片 211050 × costNum**、推进 `curNodeId`、写 `refiningInfo` → `3675`（note=`refining-u1-nXXX`）+ `552 RootAttrNtf(refining arms)`；全部落盘。
2. **满精炼/神兵达成**：末节点 `1001(神兵) costType=1 costNum=5` → `curNodeId=1001`、`isFullRefining=True`、`unlockedNodeId` 15 个全亮、`usingCoreInfo` 15 项；211050 由 60 → 20（本轮 11 节点消耗 2+2+3+3+3+4+4+4+5+5+5=**40** 枚，与实机存档 211050=20 一致；15 节点合计 42 枚 = 前 4 节点 101/201 各 1 枚 + 本轮 40 枚）。
3. **满精炼后再精炼被拒（REFINING_FULL）**：客户端图谱缓存仍可点「精炼」，实抓 `3674 seq=151 body=10 08011206100508eaf00c`（211050×5）→ `Refining rejected armsId=1 node=None: REFINING_FULL` → `3675 (39B) note=REFINING_FULL` → 客户端弹「protoId: 3674 errorCode: 1」（r3049）；**存档未变**（211050=20、cur=1001、full=True）。
4. **3659 满精炼重置实机 ✅**：详情左下重置图标（≈(90,997)）→ `PopupBox_EquipageResetRight`（r3056，按 `refiningInfo/curveInfo` 汇总「培养消耗」：熔火石 100、乌金陨铁 20、百里剑碎片 42、太阿剑 1、凌太凤冠 1、六韬讲义 1）→「重置」→ 确认弹窗 r3057（「本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置？」）→「确认重置」→ 实抓 **`3659 seq=179 body=2 0801`**（{1: armsId=1}）→ `ResetArms ok armsId=1 confId=200050 itemRet={25034: 100, 25035: 20} itemRetRefining={211050: 42, 211051: 1, 211052: 1, 211053: 1}` → `3660 (74B) note=reset-arms` + `552 RootAttrNtf(reset arms)` → 客户端「重置成功」（r3058）。
   存档：碎片 211050 20→**62**（+42）、211051/211052/211053 60→**61**（各 +1）；材料 25034 2000→**2100**（+100）、25035 500→**520**（+20）；arm1 的 `refiningInfo/curveInfo/attrGroup/stoneInfo` **全部清空**（仅余 confId/createdAt/equippedHeroId/uniqueId）。
5. **刷新后客户端展示**：重建详情 r3055 显示精炼**「神兵」+「满」标记** + 神兵专属效果（「装备英雄处于连击状态时有30%概率普通攻击3次。装备英雄的装配追击技能触发概率提升1.5%。」+ 孙权专属冲锋/连击/暴击伤害 +2% 最多 5 层 6 秒）；重置后重建详情 r3060 显示精炼**「寻常」**（连击状态 20% 概率普通攻击 3 次初始效果）、雕纹四格全部「未解锁」。
6. **单测**：`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185` 固化实机序列（301 起 11 节点全用 211050 → 1001/full/15 节点；`08011206100508eaf00c` → REFINING_FULL 不改档；`0801` → 3660+552，itemRetRefining={211050:42,211051:1,211052:1,211053:1}、itemRet={25034:100,25035:20}，碎片/材料加回、arm1 培养字段清空并落盘）→ **239→240 OK**。

## 1. 实机节点表（2027-01-01，百里剑 200050，arm1）

实抓 `3674 body=10 08011206 10<costNum hex> 08eaf00c`（`{1: armsId=1, 2:[{1:211050, 2:costNum}]}`）；`08eaf00c` = 211050 的 varint。

| # | 时间 | 节点 | 3674 seq / body | 服务端 Refining ok | 211050 余量 | 截图 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 21:17:45 | 302 初锻二 | seq=47 `08011206100208eaf00c` | costType=2 costNum=2 consume={211050:2} left=58 cur=302 full=False | 58 | r3033/r3034/r3036 |
| 2 | 21:18:42 | 401 定型 | seq=62 `08011206100208eaf00c` | costType=1 ×2 left=56 cur=401 | 56 | r3037/r3038 |
| 3 | 21:19:06 | 501 定型一 | seq=71 `08011206100308eaf00c` | costType=2 ×3 left=53 cur=501 | 53 | r3039 |
| 4 | 21:19:31 | 502 定型二 | seq=80 `08011206100308eaf00c` | costType=2 ×3 left=50 cur=502 | 50 | r3040 |
| 5 | 21:19:56 | 601 砺锋 | seq=90 `08011206100308eaf00c` | costType=1 ×3 left=47 cur=601 | 47 | r3041 |
| 6 | 21:20:20 | 701 砺锋一 | seq=99 `08011206100408eaf00c` | costType=2 ×4 left=43 cur=701 | 43 | r3042 |
| 7 | 21:20:45 | 702 砺锋二 | seq=104 `08011206100408eaf00c` | costType=2 ×4 left=39 cur=702 | 39 | r3043 |
| 8 | 21:21:09 | 801 赋灵 | seq=113 `08011206100408eaf00c` | costType=1 ×4 left=35 cur=801 | 35 | r3044 |
| 9 | 21:21:34 | 901 赋灵一 | seq=123 `08011206100508eaf00c` | costType=2 ×5 left=30 cur=901 | 30 | r3045 |
| 10 | 21:21:59 | 902 赋灵二 | seq=132 `08011206100508eaf00c` | costType=2 ×5 left=25 cur=902 | 25 | r3046 |
| 11 | 21:22:24 | 1001 神兵 | seq=141 `08011206100508eaf00c` | costType=1 ×5 left=20 cur=1001 **full=True** | 20 | r3047/r3048 |

- 每个成功节点服务端均回 `3675`（21~22B，note=refining-u1-nXXX）+ `552`（~11925–12088B，note=`RootAttrNtf(refining arms)`）。
- r3033 = 图谱打开自动选中「初锻二」（需求碎片 2、360 可用）；r3034 = `PopupBox_EquipageRefineWeapon`（6 种碎片各 60、消耗 0/2、一键放入/精炼/X）；r3048 = 神兵图谱（15 节点全亮，右侧神兵效果 + 专属效果）。
- 每节点成功后**必须**：点成功界面空白 (225,674) → 返回 (78,44) 到详情 → 再点精炼区 (245,400) 重进图谱，图谱才会刷新到下一节点（r3037 正确显示「定型」401，58/2）。这是客户端缓存行为，不是服务端状态问题。
- 存档核对（r3047 后）：`refiningInfo={curNodeId:1001, isFullRefining:true, unlockedNodeId:[101,102,201,301,302,401,501,502,601,701,702,801,901,902,1001], usingCoreInfo:[15 项]}`；`items` 211050=20，211051/211052/211053/211055/211056=60。

## 2. 协议与规则

- `3674 Refining_C2S`：`{1: armsId, 2: repeated ItemInfo{1:itemId, 2:num}}`；服务端 `equip_arms.refining()` 按 `refiningInfo.curNodeId` 找下一节点（`prev` 匹配且未解锁），校验数量/品质/同名/库存，扣碎片、写 `usingCoreInfo`、推进 `curNodeId`，末节点 `1001` 置 `isFullRefining=True`。
- `3674` 只带 `armsId + coreItem`（**不带节点 id**）→ 节点完全由服务端 `curNodeId` 决定；实机每节点请求体即 `{1:1, 2:[{1:211050, 2:costNum}]}`。
- `costType=1` 同名（211050 即百里剑碎片）；`costType=2` 同品阶（q4 专属传说 → 池 {3,4}，211050 属于该池）。本轮 11 节点全部用 211050 恰好同时满足两种 costType。
- `3675` 成功 `errorCode=0`、`body` 空、`note=refining-u1-n<node>`；拒绝 `errorCode=1`、`body` 空、`note=<错误码>`（`REFINING_FULL` 等）。
- `3659 ResetArms_C2S`：`{1: armsId}`；`3660` 含 `{1: itemRet(general 培养材料), 2: itemRetRefining(精炼碎片)}`；实抓 `3660` hex 解码：field 2 含 `{25034:100, 25035:20}`（general，field1）与 `{211050:42, 211051:1, 211052:1, 211053:1}`（refining，field2）。
- 自建规则 ⚠️（R173 既有）：返还公式为 `itemRetRefining = usingCoreInfo` 原样汇总、`itemRet = curveInfo.totalCurveCosts` 原样返还（官方返还公式在 AOEPBIN/配置未完全还原）；重置清空 `refiningInfo/curveInfo/attrGroup/stoneInfo`；重置冷却/赛季前 2 次免费等**未实现**（r3057 弹窗文案仅展示）。

## 3. 边界 ⚠️（不得夸大）

1. **测试前置注入**：本轮为聚焦精炼满链，存档 `_save_r185_refine_test.json` = R179 符文石测试档（含 6 件 hero_arms、arm1 `attrGroup` 4 行、`curveInfo`（curveTimes=1、totalCurveCosts 25034:100/25035:20、totalEffect 4 项）、stones 4 枚、材料 25034=2000/25035=500/25036=50）+ 注入 arm1 `refiningInfo`（cur=301、已解锁 101/102/201/301 与对应 usingCoreInfo）+ 碎片 211050/51/52/53/55/56 各 60。前 4 节点（101/102/201/301）为 R173 实机成果，本轮**未重跑**；装备/碎片/材料/雕纹数据的游戏内获取链条（锻造/分解/雕纹）已在 R170/R172/R176–R181 分别实机，但**未在同一会话从锻造一路跑到神兵+重置**。
2. **属性数值未计入战斗 ⚠️**：节点 `attrId` 对应战斗属性表 AOEPBIN 未还原；服务端只记录 `refiningInfo`，客户端按配置文案显示「英雄全属性 +1」「连击 30%」「暴击伤害 +2%」等；**未把精炼属性计入英雄/部队战斗数值**，也未实机验证战斗加成。
3. **重置成功弹窗返还明细 ⚠️**：r3058「重置成功」界面仅显示 神兵→神兵 前后图标与「点击屏幕继续」，**未列出逐项返还数量**（D16 既有口径「重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️」保持）；返还明细由服务端 `3660` 报文与存档增量验证。
4. **客户端缓存 ⚠️**：精炼成功界面「点击空白区域继续」后图谱仍显示旧节点/精炼按钮；详情同会话不刷新（r3053 仍显示「初锻一」+ 25% 连击旧效果，实际服务端已神兵）；需返回重进详情/图谱才刷新（r3055 神兵 + 满）。满精炼后图谱缓存仍允许点「精炼」，由服务端 `REFINING_FULL` 拒绝兜底。
5. **无服务端代码改动**：本轮仅新增回归单测（`server/tests/test_protocol.py`），`server/equip_arms.py`/`game_logic.py` 等保持 R173 实现；实机验证沿用既有实现。

## 4. 证据

- 日志：`analysis/r185_refine_live_log.txt`（52 行，2027-01-01 21:15:29 Login、11 次 `3674`+`Refining ok`+`3675`+`552`、`REFINING_FULL` 拒绝、`3659`+`ResetArms ok`+`3660`+`552`）
- 截图：`docs/screenshots/968-r185-…` … `982-r185-…`（15 张）+ `983-r185-clean-maincity-r3061.png`（终图）
- 单测：`server/tests/test_protocol.py::Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（→ 240 OK）
- 测试档：`analysis/_save_r185_refine_test.json`（收尾已恢复 `_save_before_r173.json` 干净档：15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/arms=[]/stones=[]/无 talents/无 211xxx 与 2503x）

## 5. 下一批

- D16 剩余：**3651/3652 属性组切换入口**（R178/R182 两轮实证 `m_BtnCarve` 覆盖、结果弹窗无 OnClick 绑定 → 外部阻塞，R185 未重复勘查，继续如实标注）；**随机符文石箱奖励组**（R184 已证 3000111–3000115 缺失）→ 若无法补齐则转「符文石词条→属性联动（自建 ⚠️）」或 **3607 ForgeArms**（入口明确且一轮可闭环时）。
- **D15 天赋/第二装配槽**（入口可得时；判定源不可定位则当轮记录阻塞并绕行）→ **D10/D18 抽卡缺口** → 绕行 **D17/D13/D12**。
- 低优先兜底：E3/H7/I5。
