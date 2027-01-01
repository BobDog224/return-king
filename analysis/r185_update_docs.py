# -*- coding: utf-8 -*-
"""Round 185 文档更新：D16 精炼满链实机验收（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还；239→240 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 185（2027-01-01）**：**D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）**——① 服务端：`server/equip_arms.py::refining()`（R173 既有实现，本轮**无服务端代码改动**）；`server/tests/test_protocol.py` +`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（固化实机序列）→ **239→240 OK**。"
    "② 实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982；测试档 `_save_r185_refine_test.json` = R179 测试档 + arm1 `refiningInfo` cur=301 + 碎片 211050/51/52/53/55/56 各 60）：百里剑 200050 余下 11 节点（302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵）全部用 211050：`3674` seq=47,62,71,80,90,99,104,113,123,132,141 → `Refining ok`+`3675`+`552`，211050 60→20，达成 `curNodeId=1001/isFullRefining=True/unlocked 15 节点/usingCoreInfo 15 项`；满精炼后再 `3674 seq=151 body=10 08011206100508eaf00c` → `Refining rejected … REFINING_FULL` → `3675 errorCode=1`+客户端「protoId: 3674 errorCode: 1」（r3049）、存档不变（211050=20/full=True）；`3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660`+`552`，碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520，arm1 `refiningInfo/curveInfo/attrGroup/stoneInfo` 清空；重置页 r3056 汇总培养消耗（熔火石 100/乌金陨铁 20/碎片 42+1+1+1）、确认弹窗 r3057、重置成功 r3058。"
    "③ 客户端刷新：重建详情 r3055 显示精炼「神兵」+「满」+神兵专属效果（连击 30% 概率普攻 3 次、装配追击技能触发概率 +1.5%、孙权专属等）；重置后 r3060 回「寻常」（连击 20%）+雕纹四格「未解锁」；图谱缓存需返回重进才刷新（r3053 同会话旧显示）。"
    "边界 ⚠️：前 4 节点（101/102/201/301）为 R173 实机、`refiningInfo`/`attrGroup`/`curveInfo`/碎片为测试前置注入（未同会话从锻造跑到神兵+重置）；精炼属性 attrId 对应战斗数值表 AOEPBIN 未还原→未计入英雄/部队战斗数值（仅客户端文案展示）；重置返还公式（usingCoreInfo/totalCurveCosts 原样返还）为自建、重置冷却/赛季前 2 次免费未实现；重置成功弹窗仅显示 神兵→神兵（无逐项返还明细）。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 剩余（3651/3652 入口仍不可达=外部阻塞，随机符文石箱奖励组缺失 → 转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。**"
)

README_SEC = """
## 156. Round 185（2027-01-01）：D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）——`Round173RefiningTests` 回归固化（239→240 项测试）

- **目标**：按优先级纠偏回到英雄/装备养成——完成 R173 未实机的精炼余下 11 节点（302–1001）直至「神兵/满精炼」，并实机验证满精炼后重复精炼拒绝与 `3659` 重置联动返还。**结果：11 节点全成功 + `curNodeId=1001/isFullRefining=True/15 节点` + `REFINING_FULL` 拒绝 + 重置返还 42+1+1+1 碎片与 25034×100/25035×20 材料，全部落盘 ✅**。服务端 **无代码改动**（R173 实现），仅新增 1 个回归单测。
- **测试档**：`analysis/_save_r185_refine_test.json` = R179 符文石测试档（6 件 hero_arms、arm1 `attrGroup` 4 行、`curveInfo`（curveTimes=1、totalCurveCosts 25034:100/25035:20、totalEffect 4 项）、材料 25034=2000/25035=500/25036=50）+ 注入 arm1 `refiningInfo`（`curNodeId=301`、`unlockedNodeId=[101,102,201,301]`、`usingCoreInfo` 4 项）+ 碎片 211050/211051/211052/211053/211055/211056 各 60。
- **实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982 + 终图 983）**：进入主城→铁匠铺→装备列表→百里剑详情→精炼区→`Menu_EquipageRefine`（r3033 自动选中「初锻二」302，需求碎片 2、360 可用）。每节点「精炼」(1500,997)→`PopupBox_EquipageRefineWeapon`（r3034：6 种碎片各 60、消耗 0/2）→「一键放入」(836,888)→「精炼」(1349,906)→成功界面→空白继续 (225,674)→返回 (78,44) 到详情→重进精炼区 (245,400) 刷新下一节点（r3037 正确显示「定型」401、58/2）。**实抓 3674 均为 `body=10 08011206 10<costNum> 08eaf00c`（`{1: armsId=1, 2:[{1:211050, 2:costNum}]}`）**：
  - 302 初锻二 `seq=47` ×2 → left 58 cur=302；401 定型 `seq=62` costType=1 ×2 → left 56 cur=401；501 定型一 `seq=71` ×3 → 53；502 定型二 `seq=80` ×3 → 50；601 砺锋 `seq=90` ×3 → 47；701 砺锋一 `seq=99` ×4 → 43；702 砺锋二 `seq=104` ×4 → 39；801 赋灵 `seq=113` ×4 → 35；901 赋灵一 `seq=123` ×5 → 30；902 赋灵二 `seq=132` ×5 → 25；**1001 神兵 `seq=141` ×5 → left=20 curNode=1001 full=True**（21:22:24）。每次成功服务端回 `3675`（21~22B，note=refining-u1-nXXX）+ `552`（~11925–12088B，note=`RootAttrNtf(refining arms)`）；11 节点共耗 211050 **40** 枚（60→20），r3048 图谱 15 节点全亮 + 神兵效果 + 专属效果。
  - **满精炼后再精炼被拒**：图谱缓存仍可点「精炼」，实抓 **`3674 seq=151 body=10 08011206100508eaf00c`**（211050×5）→ `Refining rejected armsId=1 node=None: REFINING_FULL` → `3675 (39B) note=REFINING_FULL` → 客户端「protoId: 3674 errorCode: 1」（r3049）；**存档未变**（211050=20、cur=1001、full=True）。
  - **3659 满精炼重置**：详情左下重置图标 (90,997) → `PopupBox_EquipageResetRight`（r3056：培养消耗 熔火石 100、乌金陨铁 20、百里剑碎片 42、太阿剑 1、凌太凤冠 1、六韬讲义 1；描述「重置后会将精炼和雕纹状态归零，卸下已镶嵌的符文石，并返还所有消耗材料和符文石」）→「重置」(1495,1000) → 确认弹窗 r3057（「本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置？」）→「确认重置」(1145,791) → **`3659 seq=179 body=2 0801`** → `ResetArms ok armsId=1 confId=200050 itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660 (74B) note=reset-arms` + `552 (11727B) note=RootAttrNtf(reset arms)` →「重置成功」r3058（神兵→神兵）。
  - **存档核对**：arm1 仅余 `[confId, createdAt, equippedHeroId, uniqueId]`（`refiningInfo/curveInfo/attrGroup/stoneInfo` 清空）；`items` 211050 20→62、211051/52/53 60→61、25034 2000→2100、25035 500→520。
  - **刷新展示**：重建详情 r3055 显示精炼「神兵」+「满」+ 神兵专属效果（「装备英雄处于连击状态时有30%概率普通攻击3次。装备英雄的装配追击技能触发概率提升1.5%。」+ 孙权专属冲锋/连击/暴击伤害 +2% 最多 5 层 6 秒）；重置后重进详情 r3060 显示「寻常」（连击 20% 初始效果）+ 雕纹四格「未解锁」。
- **客户端缓存 ⚠️**：成功界面点空白后图谱仍显示旧节点/精炼按钮；详情同会话不刷新（r3053 仍显示「初锻一」+ 25% 连击旧效果，实际服务端已神兵）；需返回重进才刷新（r3055）。满精炼后图谱缓存仍可点「精炼」，由服务端 `REFINING_FULL` 拒绝兜底。
- **单测**：`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（301 起 11 节点全用 211050→1001/full/15 节点/211050=20；`08011206100508eaf00c`→REFINING_FULL 不改档；`0801`→3660+552，itemRetRefining={211050:42,211051:1,211052:1,211053:1}、itemRet={25034:100,25035:20}，碎片 211050=62/211051-53=61、25034=2100/25035=520，arm 培养字段清空并落盘）→ **239→240 OK**（`Round173RefiningTests` 4→5 项）。
- **边界 ⚠️**：前 4 节点（101/102/201/301）为 R173 实机、本轮未重跑；`refiningInfo`/`attrGroup`/`curveInfo`/碎片为测试前置注入，未在同一会话从锻造一路跑到神兵+重置；精炼属性 attrId 战斗数值表 AOEPBIN 未还原→**未计入英雄/部队战斗数值**（仅客户端文案展示）；重置返还公式（usingCoreInfo/totalCurveCosts 原样返还）为自建、重置冷却/赛季前 2 次免费未实现；重置成功弹窗仅显示 神兵→神兵（无逐项返还明细，D16 既有口径保持）。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]/无 talents/无 211xxx）→ r3061 干净主城（图 983）；证据 `analysis/r185_refine_evidence.md`、`r185_refine_live_log.txt`（52 行）。
- **下一批**：D16 剩余（3651/3652 入口仍不可达=外部阻塞；随机符文石箱奖励组缺失；转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。
"""

PLAN_SEC = """
## 181. Round 185（2027-01-01）：D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）——`Round173RefiningTests` 回归固化（240 项测试）

- 服务端无代码改动（`server/equip_arms.py::refining()` R173 实现）；`server/tests/test_protocol.py` +`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185` → **239→240 OK**（`Round173RefiningTests` 4→5 项）。
- 实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982；测试档 `_save_r185_refine_test.json` = R179 测试档 + arm1 `refiningInfo` cur=301 + 碎片 211050/51/52/53/55/56 各 60）：百里剑 200050 余下 11 节点 302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵，全部用 211050：`3674` seq=47,62,71,80,90,99,104,113,123,132,141（`body=10 08011206 10<costNum> 08eaf00c`）→ `Refining ok`+`3675`+`552`，211050 60→20（本轮耗 40 枚）；达成 `curNodeId=1001/isFullRefining=True/unlocked 15 节点/usingCoreInfo 15 项`。
- 满精炼拒绝：`3674 seq=151 body=10 08011206100508eaf00c` → `REFINING_FULL`（3675 errorCode=1，39B）+客户端「protoId: 3674 errorCode: 1」（r3049），存档不变 211050=20/full=True。
- 3659 满精炼重置：重置页 r3056 培养消耗 熔火石 100/乌金陨铁 20/百里剑 42/太阿剑 1/凌太凤冠 1/六韬讲义 1 → 确认弹窗 r3057（每赛季前 2 次重置无冷却）→ `3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660`+`552` →「重置成功」r3058；碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520，arm1 培养字段清空并落盘。
- 刷新展示：重建详情 r3055 精炼「神兵」+「满」+ 神兵专属效果（连击 30% 概率普攻 3 次、装配追击技能触发概率 +1.5%、孙权专属等）；重置后 r3060「寻常」（连击 20%）+ 雕纹四格「未解锁」；客户端图谱需返回重进才刷新（r3053 同会话旧显示）⚠️。
- 边界 ⚠️：前 4 节点为 R173 实机；测试前置注入（未同会话从锻造跑到神兵+重置）；精炼属性未计入战斗数值（AOEPBIN 未还原）；重置返还为自建、冷却未实现；成功弹窗无逐项返还明细。收尾恢复干净档（主档/`.bak` 15222B、15 英雄/22 道具、coins2=375085）→ r3061 干净主城（图 983）。
- 证据 `analysis/r185_refine_evidence.md`、`r185_refine_live_log.txt`（52 行）、图 968–983；文档 清单 D16/§CS Round 185、README §156、本 §181。
- 下一批：D16 剩余（3651/3652 入口仍不可达=外部阻塞；随机符文石箱奖励组缺失；转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。
"""

CHECKLIST_SEC = """
## CS. Round 185（2027-01-01）：D16 装备精炼满链实机验收 ✅（302→1001 神兵/满精炼 + REFINING_FULL 拒绝 + 3659 满精炼重置返还）——`Round173RefiningTests` 回归固化（240 项测试）

- **结论**：R173 已实现精炼（3674→3675+552）并实机前 4 节点（101/102/201/301）；本轮实机推进余下 **11 节点（302→1001 神兵）** 至 `isFullRefining=True`，验证满精炼后重复精炼 `REFINING_FULL` 拒绝与 `3659` 重置返还联动；服务端**无代码改动**，新增 1 个回归单测固化全链序列（239→240 OK）。
- **实机（2027-01-01 21:15–21:28，r3030–r3061；图 968–982 + 终图 983；测试档 `_save_r185_refine_test.json` = R179 测试档 + arm1 `refiningInfo` cur=301 + 碎片 211050/51/52/53/55/56 各 60）**：百里剑 200050 详情→精炼区→`Menu_EquipageRefine`（r3033 自动选中初锻二 302）→每节点「精炼」→`PopupBox_EquipageRefineWeapon`→「一键放入」→「精炼」→成功→空白继续→返回详情→重进刷新（r3037 定型 401）。**实抓 3674 均为 `body=10 08011206 10<costNum> 08eaf00c`（211050×costNum）**：
  - **302 初锻二** `seq=47` ×2 → left=58 cur=302（r3036）；**401 定型** `seq=62` costType=1 ×2 → 56 cur=401（r3038）；**501 定型一** `seq=71` ×3 → 53（r3039）；**502 定型二** `seq=80` ×3 → 50（r3040）；**601 砺锋** `seq=90` ×3 → 47（r3041）；**701 砺锋一** `seq=99` ×4 → 43（r3042）；**702 砺锋二** `seq=104` ×4 → 39（r3043）；**801 赋灵** `seq=113` ×4 → 35（r3044）；**901 赋灵一** `seq=123` ×5 → 30（r3045）；**902 赋灵二** `seq=132` ×5 → 25（r3046）；**1001 神兵** `seq=141` ×5 → left=20 `curNode=1001 full=True`（21:22:24，r3047/r3048）。每次成功服务端回 `3675`（21~22B，note=refining-u1-nXXX）+ `552`（~11925–12088B，note=`RootAttrNtf(refining arms)`）；11 节点耗 211050 40 枚（60→20）。
  - 存档：`refiningInfo={curNodeId:1001, isFullRefining:true, unlockedNodeId:[101,102,201,301,302,401,501,502,601,701,702,801,901,902,1001], usingCoreInfo:[15 项]}`；211050=20、211051/52/53/55/56=60。
  - **满精炼后再精炼被拒**：图谱缓存仍可点精炼，实抓 **`3674 seq=151 body=10 08011206100508eaf00c`**（211050×5）→ `Refining rejected armsId=1 node=None: REFINING_FULL` → `3675 (39B) note=REFINING_FULL` → 客户端「protoId: 3674 errorCode: 1」（r3049）；存档未变（211050=20、cur=1001、full=True）。
  - **3659 满精炼重置**：详情左下重置图标 (90,997) → `PopupBox_EquipageResetRight`（r3056：培养消耗 熔火石 100、乌金陨铁 20、百里剑碎片 42、太阿剑 1、凌太凤冠 1、六韬讲义 1）→「重置」(1495,1000) → 确认弹窗 r3057（「本次重置无冷却时间。（每赛季前2次重置无冷却时间）是否确认重置？」）→「确认重置」(1145,791) → **`3659 seq=179 body=2 0801`** → `ResetArms ok armsId=1 confId=200050 itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660 (74B) note=reset-arms` + `552 (11727B) note=RootAttrNtf(reset arms)` →「重置成功」r3058（神兵→神兵）；碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520；arm1 `refiningInfo/curveInfo/attrGroup/stoneInfo` 清空（仅余 confId/createdAt/equippedHeroId/uniqueId）。
  - **刷新展示**：重建详情 r3055 精炼「神兵」+「满」+ 神兵专属效果（「装备英雄处于连击状态时有30%概率普通攻击3次。装备英雄的装配追击技能触发概率提升1.5%。」+ 孙权专属冲锋/连击/暴击伤害 +2% 最多 5 层 6 秒）；重置后 r3060 精炼「寻常」（连击 20% 初始效果）+ 雕纹四格「未解锁」。
- **客户端缓存 ⚠️**：成功界面点空白后图谱仍显示旧节点/精炼按钮；详情同会话不刷新（r3053 仍显示「初锻一」+ 25% 连击旧效果，实际服务端已神兵）；需返回重进详情/图谱才刷新（r3055）。满精炼后图谱缓存仍可点「精炼」，由服务端 `REFINING_FULL` 拒绝兜底。
- **单测**：`Round173RefiningTests.test_refine_live_full_chain_all_211050_and_reset_round185`（301 起 11 节点全用 211050→1001/full/15 节点/211050=20；`08011206100508eaf00c`→REFINING_FULL 不改档；`0801`→3660+552，itemRetRefining={211050:42,211051:1,211052:1,211053:1}、itemRet={25034:100,25035:20}，碎片 211050=62/211051-53=61、25034=2100/25035=520，arm 培养字段清空并落盘）→ **239→240 OK**（`Round173RefiningTests` 4→5 项）。
- **边界 ⚠️**：前 4 节点（101/102/201/301）为 R173 实机、本轮未重跑；`refiningInfo`/`attrGroup`/`curveInfo`/碎片为测试前置注入（未在同一会话从锻造一路跑到神兵+重置）；精炼属性 attrId 战斗数值表 AOEPBIN 未还原→**未计入英雄/部队战斗数值**（仅客户端文案展示）；重置返还公式（usingCoreInfo/totalCurveCosts 原样返还）为自建、重置冷却/赛季前 2 次免费未实现；重置成功弹窗仅显示 神兵→神兵（无逐项返还明细，D16 既有口径「重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️」保持）。
- **收尾/证据**：恢复 `_save_before_r173.json` → 主档与 `.bak` 均 15222B 干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]/无 talents/无 211xxx）→ r3061 干净主城（图 983）；日志 `analysis/r185_refine_live_log.txt`（52 行，21:15:29–21:25:41）、证据 `analysis/r185_refine_evidence.md`。
- **下一批**：D16 剩余（3651/3652 入口仍不可达=外部阻塞，R178/R182 已实证；随机符文石箱奖励组 3000111–3000115 缺失；转 3607 ForgeArms 或符文石词条联动）→ D15 天赋/第二装配槽 → D10/D18 抽卡缺口 → 绕行 D17/D13/D12。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 156. Round 185" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 181. Round 185" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER

    # D16 row: append R185 full-chain live acceptance
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    cells[2] = cells[2].rstrip() + (
        "；**R185 精炼满链实机验收 ✅**——R173 既有实现无服务端改动；实机 arm1 从 curNode=301 起余下 11 节点（302 初锻二→401→501→502→601→701→702→801→901→902→1001 神兵）全部用百里剑碎片 211050 逐节点 `3674`（seq=47,62,71,80,90,99,104,113,123,132,141）→ `3675`+`552`，211050 60→20（本轮 40 枚），达成 `curNodeId=1001/isFullRefining=True/unlocked 15 节点/usingCoreInfo 15 项`；满精炼后再 `3674 seq=151 body=10 08011206100508eaf00c` → `REFINING_FULL` 拒绝（3675 errorCode=1 + 客户端「protoId: 3674 errorCode: 1」）、存档不变；`3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → 3660+552，碎片 211050 20→62、211051/52/53 60→61、材料 25034 2000→2100、25035 500→520，arm1 `refiningInfo/curveInfo/attrGroup/stoneInfo` 清空；刷新详情 r3055 显示「神兵/满」+神兵专属效果，重置后 r3060 回「寻常」+雕纹未解锁；`Round173RefiningTests` +`test_refine_live_full_chain_all_211050_and_reset_round185` → **239→240 OK**；仍 ⚠️：前 4 节点为 R173 实机/测试档注入（未同会话从锻造到神兵+重置）、精炼属性未计入战斗数值（AOEPBIN 未还原）、重置返还公式自建、重置冷却未实现、成功弹窗无逐项返还明细"
    )
    cells[3] = cells[3].rstrip() + (
        "；**Round 185（D16 精炼满链实机验收 ✅）**：服务端无改动（R173 `equip_arms.refining()`）；`Round173RefiningTests` +`test_refine_live_full_chain_all_211050_and_reset_round185` → **239→240 OK**。实机 2027-01-01 21:15–21:28（r3030–r3061；图 968–982 + 终图 983；测试档 `_save_r185_refine_test.json`）：百里剑 200050 余下 11 节点 302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵全部用 211050（`3674` seq=47,62,71,80,90,99,104,113,123,132,141，`body=10 08011206 10<costNum> 08eaf00c`）→ `Refining ok`+`3675`+`552`，211050 60→20，`curNodeId=1001/isFullRefining=True/15 节点`；满精炼后 `3674 seq=151` → `REFINING_FULL`+客户端「protoId: 3674 errorCode: 1」（r3049）存档不变；`3659 seq=179 body=2 0801` → `ResetArms ok itemRet={25034:100,25035:20} itemRetRefining={211050:42,211051:1,211052:1,211053:1}` → `3660`+`552`（r3056 重置页培养消耗 42+1+1+1 碎片/100+20 材料、r3057 确认弹窗、r3058 重置成功 神兵→神兵），碎片 211050 20→62、211051/52/53 60→61、25034 2000→2100、25035 500→520，arm1 培养字段清空。刷新：r3055 详情「神兵/满」+神兵专属效果；r3060 重置后「寻常」+雕纹未解锁；图谱缓存需返回重进刷新（r3053 旧显示）⚠️。边界 ⚠️：前 4 节点 R173 实机、测试档注入；精炼属性未计入战斗数值（AOEPBIN 未还原）；重置返还公式自建/冷却未实现；成功弹窗无逐项返还明细；详见 §CS Round 185"
    )
    L[j] = " | ".join(cells)

    s = "\n".join(L)
    if "## CS. Round 185（2027-01-01）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
