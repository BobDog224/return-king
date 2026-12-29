# -*- coding: utf-8 -*-
"""Round 173 文档更新：D16 装备精炼 Refining 实机（3674→3675+552：同名/同品阶碎片、节点链、重置返还；214→218 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 173（2026-12-29）**：**D16 装备精炼 Refining 实机——3674 `{armsId, coreItem}` → 3675 + 552：百里剑 4 节点（寻常一/寻常二/初锻/初锻一）消耗 5 个装备碎片（同名/同品阶/混搭 2/2）→ 重置页列培养消耗 → 3659 原样返还（214→218 测试）**——"
    "官方 `ArmsRefiningConfig` 59 把武器线性节点链（百里剑 200050 15 节点：101 寻常一→102 寻常二→201 初锻→301 初锻一→…→1001 神兵）；`costType` 1=同名（本武器碎片 HeroArmsConf f22）、2=同品阶（按武器品质 f2：q1→{1}/q2→{2}/q3→{3}/q4→{3,4}/q5 命定未解锁→空）；`costNum` 数量；服务端 `equip_arms.refining()` 推进 `refiningInfo.curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining` 并扣碎片；"
    "实机（测试前置注入 6 件装备 + 6 类碎片各 10）：实抓 `3674 seq=32 body=10 08011206100108eaf00c`（百里剑碎片 211050×1）→ `Refining ok node=101(寻常一) costType=2 consume={211050:1} left=9`；`seq=61`（太阿剑碎片 211051×1）→ `node=102(寻常二) consume={211051:1}`（同品阶任意）；`seq=37`（百里剑碎片×1）→ `node=201(初锻) costType=1`（同名）；`seq=52 body=18 08011206100108ecf00c1206100108edf00c`（凌天凤冠×1+六韬讲义×1）→ `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1}`；"
    "每次 `3675(21B)`+`552(11460/11474/11491/11515B)`；重开详情精炼显示“寻常二”、图谱点亮已精炼节点并解锁“初锻”（消耗同名装备碎片 9/1）、初锻一“消耗传说、专属或命定装备碎片 57/2”；重置页培养消耗自动列出 六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2 → 确认重置 `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → 3660(55B)+552、碎片恢复 10/10、精炼/雕纹字段清空；重连后列表“寻常”。"
    "边界 ⚠️：装备/碎片为测试前置注入（R172/R170 已实机可达但本轮未同会话串联）；重置确认前按 R161 注入 attrGroup（无雕纹时客户端 ResetRight.lua:188 nil；4006 attrGroup_is_cleared 实机无效已回退）；精炼属性 attrId 战斗数值表 AOEPBIN 未还原 → 未计入英雄/部队属性（仅记录 refiningInfo/客户端展示文案）；实机 4/15 节点，神兵满精炼与 q1/q2/q3/命定 q5 品质池仅单测；ResetSucc.lua:161 config nil 返还明细 ⚠️ 遗留；3655 拓印/3607/Curve/符文石/雕纹未做。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”（穿戴/卸下/碎片分解/碎片来源/精炼实机 ✅）。"
    "**下一批：D16 3655 拓印 或 3607 ForgeArms（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余。**"
)

README_SEC = """
## 144. Round 173（2026-12-29）：D16 装备精炼 Refining 实机——3674 → 3675+552，同名/同品阶碎片消耗、节点链推进、重置返还（214→218 项测试）

- **目标**：R172 已闭环“装备碎片来源（重复锻造→碎片）”；本轮做碎片的主要用途——**装备精炼**（装备详情「精炼」→节点→`PopupBox_EquipageRefineWeapon` 选碎片→3674）。修复前服务端未处理 3674（回 generic-empty 3675），客户端仍本地播“精炼成功”但无任何扣减/进度（r2714 对照）；R173 实现真实服务端效果并实机验收。
- **协议/配置**：`Refining_C2S_Msg(3674) {1: armsId, 2: repeated ItemInfo coreItem{1:itemId,2:num}}` → `Refining_S2C_Msg(3675)` 空 ack + 552；实抓 `08011206100108eaf00c` = `{1:armsId=1(百里剑), 2:[{211050:1}]}`、`08011206100108ecf00c1206100108edf00c` = `{1:1, 2:[{211052:1},{211053:1}]}`。`ArmsRefiningConfig.pbin` 59 把武器、每把线性链（百里剑 15 节点：101 寻常一→102 寻常二→201 初锻→301 初锻一→302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵）；`costType` 1=同名（`EquipRefine_NeedSelfCoreItem`；材料=本武器碎片 HeroArmsConf f22）、2=同品阶（`EquipRefine_NeedSameLevelCoreItem_Rank_0X`；按武器品质 **f2**：1 稀有/2 史诗/3 传说/4 专属传说/5 命定 → 池 `REFINING_SAME_LEVEL_POOL` {1}/{2}/{3}/{3,4}/空（`NFUE_HeroArmsQualityChange` 未解锁自建 ⚠️））；`costNum` 数量；`prev` 前置。
- **服务端改动**：
  - `server/equip_arms.py`：新增 `load_refining_config()`、`REFINING_SAME_LEVEL_POOL`、`_fragment_arm_quality()`、`refining(p, fields)`：校验 arm/配置/未满链（`prev==curNodeId` 且未解锁）/材料非空/碎片合法/costType1 仅本武器碎片/costType2 在品质池/库存/总数==costNum；先全量校验后扣减；写 `refiningInfo{curNodeId, unlockedNodeId 追加, usingCoreInfo 追加{nodeId, coreItemInfo}, isFullRefining=最后节点}`；返回 body 空。错误码：ARM_NOT_FOUND / NO_REFINING_CONFIG / REFINING_FULL / EMPTY_CORE_ITEM / BAD_CORE_ITEM / NOT_FRAGMENT / CORE_ITEM_NOT_SELF / CORE_ITEM_QUALITY / ITEM_NOT_ENOUGH / CORE_ITEM_COUNT_MISMATCH。`reset_arm` 返还 `p.items` 键改 `str(iid)`（原 int 键与 player_data/decompose 不一致）。
  - `server/arms_refining.json`：`analysis/r173_build_refining_config.py` 由官方 `ArmsRefiningConfig.pbin`+`HeroArmsConf.pbin` 生成（59 武器、quality=f2、refineGroup=f22、节点 11 字段）。
  - `server/game_logic.py`：`if t == 3674:` → 失败仅 3675 errorCode=1 不改档；成功 `store.save` → 日志 `Refining ok armsId=…(名称) confId=… node=…(名称) costType=… costNum=… consume=… left=… curNode=… full=…` → `[3675 空, 552 RootAttrNtf]`。
- **实机（20:57–21:32，图 816–835；测试前置注入 6 件装备 + 6 类碎片各 10，共 60）**：
  | # | 时间 | 实抓 3674（CSHeader） | 服务端 Refining ok | 结果 |
  | --- | --- | --- | --- | --- |
  | 1 | 21:17:29 | `seq=32 body=10 08011206100108eaf00c`（百里剑碎片 211050×1） | `node=101(寻常一) costType=2 costNum=1 consume={211050:1} left={211050:9} curNode=101` | cur 101；211050 10→9；`3675(21B)+552(11460B)` |
  | 2 | 21:19:54 | `seq=61 body=10 08011206100108ebf00c`（太阿剑碎片 211051×1） | `node=102(寻常二) costType=2 costNum=1 consume={211051:1} left={211051:9} curNode=102` | 同品阶任意；unlocked [101,102]；211051 10→9 |
  | 3 | 21:22:22 | `seq=37 body=10 08011206100108eaf00c`（百里剑碎片×1） | `node=201(初锻) costType=1 costNum=1 consume={211050:1} left={211050:8} curNode=201` | 同名；211050 9→8 |
  | 4 | 21:23:21 | `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（凌天凤冠 211052×1 + 六韬讲义 211053×1） | `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left={211052:9,211053:9} curNode=301` | 同品阶混搭 2/2；unlocked 4 节点；usingCoreInfo 末项两项；211052/211053 10→9 |
  - 存档 `arm1.refiningInfo = {curNodeId, unlockedNodeId:[…], usingCoreInfo:[{nodeId,coreItemInfo:[{itemId,num}]}…], isFullRefining:false}`；碎片合计 60→55；每次 552 均带 `heroArmsInfo(190)` 的 `refiningInfo(7)`。
  - 客户端：首次成功界面“精炼成功 寻常一 英雄全属性 +1”（r2721），图谱 HUD 碎片 59/1（r2722）；重开详情显示 **“寻常二”**（r2745）；图谱刷新后已完成节点点亮、**初锻**解锁（前置“寻常二”、需求“消耗同名装备碎片 9/1”，r2746）；初锻弹窗装备碎片背包**仅显示百里剑碎片**（r2747）→ 初锻成功界面显示专属效果文案（r2749）；初锻一需求“消耗传说、专属或命定装备碎片 57/2”（r2750），弹窗可混搭 凌天凤冠×1+六韬讲义×1（2/2，r2752）→ 成功“初锻一”（r2753）。
  - 注：第 2 次精炼时客户端图谱仍选“寻常一”图标，本地成功界面也沿用其文案（+1），但 3674 不含节点号，服务端按 `curNodeId` 实际推进到 102；重开详情/图谱刷新/后续成功界面均正确（客户端本地成功文案随选中节点 ⚠️ 不影响服务端）。
- **重置联动实机 ✅（返还服务器生效；attrGroup 测试前置 ⚠️）**：详情→重置图标→`PopupBox_EquipageResetRight` 培养消耗自动列出 **六韬讲义×1、凌天凤冠×1、太阿剑×1、百里剑×2**（r2754，来自 `usingCoreInfo`）；点「重置」→ 确认弹窗（r2756）→「确认重置」→ **`3659 seq=28 body=0801`** → `ResetArms ok itemRet={} itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → `3660(55B)+552`；存档 arm1 仅剩基础字段、碎片恢复 10/10/10/10/10/10；重置成功界面 r2757（底部“初锻一”）；重置后装备列表百里剑「寻常」（r2758），重连（21:26:28）后仍「寻常」（r2759）。
  - 既有客户端问题：无 `attrGroup(6)` 时点「重置」在 `PopupBox_EquipageResetRight.lua:188` 报 `attrGroup` nil（R161 已记）；本轮真实精炼 arm 无雕纹同样触发。为验证 3659，测试前置注入 `attrGroup=[{1,1},{2,2}]`（同 R161）；另尝试 552 发 `attrGroup_is_cleared(4006)=true` 实机仍 nil（21:31 复验一次 101 精炼成功），已回退、未伪造雕纹条目。`PopupBox_EquipageResetSucc.lua:161 config nil` 仍存在（重置成功界面可见、返还明细项不显示，R161 遗留）。
- **单测**：新增 `Round173RefiningTests` 4 项：① 实抓 body `08011206100108eaf00c` 原样 → 101 成功/3675+552/`refiningInfo(7)` 解码/落盘；② 连续 101→102→201→301 规则、混搭、拒绝（同名/数量/品质/库存）与落盘；③ 错误路径 + 全 15 节点至神兵 `isFullRefining=True` + `REFINING_FULL` + 3659 返还 {211050:15,211051:10,211052:10,211053:10}；④ 品质池 `test_refine_same_level_pool_by_arm_quality_round173`（q4 收 q3 武碎片 211016、拒 q5 命定 211054；q1 收 211000 拒 211004；q5 命定全拒）。同步修 `Round149EquipForgeTests.test_forge_second_arm_and_ratios` 固定随机（R172 重复→碎片后偶发）、R161 返还断言 str 键 → **214→218 OK**。
- **边界 ⚠️**：① 装备/碎片与重置前 attrGroup 为测试前置注入；本轮未同会话串联“锻造→精炼”全程；② 精炼属性 `attrId`（2999015/2000501…）战斗数值表 AOEPBIN 未还原：服务端只记录 `refiningInfo`（客户端按配置文案显示“英雄全属性 +1”/专属效果），**未计入英雄/部队战斗属性**；③ 品质池按 f2 实现，实机仅 q4 百里剑；q1/q2/q3 与 q5 命定空池、3–5 个多材料组合仅单测；`NFUE_HeroArmsQualityChange` 解锁自建为未解锁；④ 实机 4/15 节点，302–1001 与 `isFullRefining` 仅单测；⑤ 重置成功弹窗返还明细 `config nil` 遗留、冷却/次数/符文石返还未实现；⑥ 3655 拓印、3607 ForgeArms、3649–3654 Curve（雕纹）、符文石、雕纹未做。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:32:15 重连）→ 主城（r2760/r2765）；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035。
- **证据/文档**：`analysis/r173_refining_evidence.md`、`r173_refining_live_log.txt`（31 行）、`r173_build_refining_config.py`、图 816–835；清单 D16/§CS Round 173、README §144、update-record §169。
- **下一批**：D16 3655 拓印 或 3607 ForgeArms（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。
"""

PLAN_SEC = """
## 169. Round 173（2026-12-29）：D16 装备精炼 Refining 实机——3674→3675+552、同名/同品阶碎片、节点链、重置返还（218 项测试）

- 协议/配置：`3674 Refining_C2S {1: armsId, 2: repeated ItemInfo coreItem}` → `3675` 空 + 552；`ArmsRefiningConfig` 59 武器线性链（百里剑 15 节点 101 寻常一→…→1001 神兵）；costType1 同名（HeroArmsConf f22）、2 同品阶（按武器品质 f2 池 {1}/{2}/{3}/{3,4}/空）；costNum 数量；prev 前置。
- 服务端：`equip_arms.py` +`load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`refining()`（校验→扣碎片→写 refiningInfo curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining；错误码 10 种；先校验后扣减）；`reset_arm` 返还键 str；`arms_refining.json` 由 `analysis/r173_build_refining_config.py` 生成；`game_logic.py` +3674 分支（日志/3675/552）。
- 单测：`Round173RefiningTests` +4（实抓 body→101；连续 101/102/201/301+拒绝+落盘；错误路径+全 15 节点神兵 isFullRefining+REFINING_FULL+3659 返还；品质池）→ **214→218 OK**；修 R149 随机偶发、R161 str 键。
- 实机（21:17–21:23，注入 6 装备+6×10 碎片）：`3674 seq=32 08011206100108eaf00c`→`node=101(寻常一) costType=2 consume={211050:1}`；`seq=61`（211051×1 太阿剑碎片）→`node=102(寻常二)`；`seq=37`（211050×1）→`node=201(初锻) costType=1`；`seq=52 08011206100108ecf00c1206100108edf00c`（211052+211053）→`node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1}`；每步 3675(21B)+552；存档 curNodeId 101→102→201→301、unlocked [101,102,201,301]、usingCoreInfo 4 项、碎片 60→55；重开详情“寻常二”（r2745）、图谱初锻解锁（r2746）、初锻弹窗仅同名碎片（r2747）、初锻一 57/2 混搭 2/2（r2750/r2752）、成功界面（r2749/r2753）。
- 重置：ResetRight 培养消耗列出 六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2（r2754）；注入 attrGroup（测试前置）→ 确认（r2756）→ `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → 3660(55B)+552；碎片恢复 10/10、refiningInfo/attrGroup 清空；重置成功 r2757、重置后/重连列表“寻常” r2758/r2759。边界：无 attrGroup 时 ResetRight.lua:188 nil（4006 is_cleared 实机无效已回退）；ResetSucc config nil 遗留；属性 attrId 数值未计入战斗；实机 4/15 节点；品质池仅 q4 实机、q1/q3/命定 q5 单测；3655 拓印/3607/Curve/符文石/雕纹未做。
- 干净存档恢复（15 英雄/22 道具/无材料碎片熔火石），默认重启主城 r2760/r2765；证据 `analysis/r173_refining_evidence.md`、`r173_refining_live_log.txt`（31 行）、图 816–835；文档 清单 D16/§CS Round 173、README §144、本 §169。
- 下一批：D16 3655 拓印 或 3607 ForgeArms → D15 判定源 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 173（2026-12-29）：D16 装备精炼 Refining 实机——3674→3675+552、同名/同品阶碎片、节点链、重置返还（218 项测试）

- **结论**：装备详情「精炼」→`Menu_EquipageRefine` 节点图→`PopupBox_EquipageRefineWeapon` 选碎片→**3674**→服务端真实扣碎片/推进节点/写 `refiningInfo`→**3675 空 ack+552**；修复前 generic-empty 仅客户端本地成功（r2714 对照）已消除。
- **协议/配置**：`3674 {1: armsId, 2: repeated ItemInfo}`；实抓 `08011206100108eaf00c`、`08011206100108ecf00c1206100108edf00c`。`ArmsRefiningConfig` 59 武器线性链（百里剑 15 节点 101→102→201→301→302→401→…→1001）；costType1 同名（HeroArmsConf f22）、2 同品阶（武器品质 f2：q1→{1}、q2→{2}、q3→{3}、q4→{3,4}、q5 命定未解锁→空；`REFINING_SAME_LEVEL_POOL`）；costNum；prev 前置。
- **服务端**：`equip_arms.py` +`refining()`/`load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`_fragment_arm_quality()`；`server/arms_refining.json`（`analysis/r173_build_refining_config.py` 生成）；`game_logic.py` +3674 分支；`reset_arm` 返还键 str。
- **实机（20:57–21:32，图 816–835；测试前置注入 6 装备+6 类碎片各 10；重置确认前注入 attrGroup）**：
  - 21:17:29 `3674 seq=32`（211050×1）→ `Refining ok node=101(寻常一) costType=2 costNum=1 consume={211050:1} left=9 curNode=101`；3675(21B)+552(11460B)。
  - 21:19:54 `seq=61`（211051×1 太阿剑碎片）→ `node=102(寻常二) consume={211051:1} left=9 curNode=102`；unlocked [101,102]（同品阶任意）。
  - 21:22:22 `seq=37`（211050×1）→ `node=201(初锻) costType=1 consume={211050:1} left=8 curNode=201`（同名）。
  - 21:23:21 `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（211052×1+211053×1）→ `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left=9/9 curNode=301`；unlocked 4 节点、usingCoreInfo 4 项。
  - 存档碎片 60→55；重开详情“寻常二”（r2745）；图谱刷新初锻解锁“消耗同名装备碎片 9/1”（r2746）、初锻弹窗仅百里剑碎片（r2747）、初锻成功专属效果文案（r2749）；初锻一“消耗传说、专属或命定装备碎片 57/2”（r2750）、混搭 2/2（r2752）、成功（r2753）。
  - 重置联动：ResetRight 培养消耗 **六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2**（r2754）→ 确认（r2756）→ `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → 3660(55B)+552；存档 arm1 基础字段、碎片恢复 10×6；重置成功 r2757、列表/重连后“寻常” r2758/r2759。
- **单测**：`Round173RefiningTests` +4（实抓 body 原样；连续/拒绝/混搭/落盘；错误路径+全 15 节点神兵 isFullRefining+REFINING_FULL+3659 返还；品质池）→ **214→218 OK**；修 R149 固定随机、R161 str 键。
- **边界 ⚠️**：① 装备/碎片与重置前 attrGroup 为测试前置注入（未同会话串“锻造→精炼”）；② 属性 attrId 战斗数值表 AOEPBIN 未还原，未计入英雄/部队属性（仅 refiningInfo+客户端文案展示）；③ 实机 4/15 节点（神兵满精炼/3–5 个多材料仅单测）；实机仅 q4 百里剑品质池（q1/q2/q3/命定 q5 单测；NFUE_HeroArmsQualityChange 自建未解锁）；④ 无雕纹时客户端 ResetRight.lua:188 attrGroup nil（R161 遗留；4006 is_cleared 实机无效已回退）；ResetSucc.lua:161 config nil 返还明细 ⚠️ 遗留；⑤ 3655 拓印/3607 ForgeArms/Curve/符文石/雕纹未做；⑥ 客户端本地成功文案沿用图谱选中节点（第 2 次显示“寻常一”，服务端已推进 102；重开/图谱刷新正确）。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:32:15 重连）→ 主城 r2760/r2765；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；无 25031/25032/25034/25035/211xxx；服务端运行中。**218 OK**。
- **证据/文档**：`analysis/r173_refining_evidence.md`、`r173_refining_live_log.txt`（31 行）、`r173_build_refining_config.py`、图 816–835；清单 D16/本 §CS Round 173、README §144、update-record §169。
- **下一批**：D16 3655 拓印 或 3607 ForgeArms（入口明确且一轮可闭环时）→ D15 判定源 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 144. Round 173" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 169. Round 173" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    add16 = "；**R173 精炼实机 ✅**：3674 `{armsId, coreItem}` → 3675+552（`ArmsRefiningConfig` 59 武器/百里剑 15 节点链；4 节点：寻常一/寻常二/初锻/初锻一，同名/同品阶/混搭 2/2；重置页列 5 碎片、3659 返还 {211050:2,211051:1,211052:1,211053:1}；218 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add16 + "）"
    else:
        cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 173（D16 装备精炼 Refining 实机）**：`Refining_C2S(3674) {1:armsId, 2:repeated ItemInfo coreItem}` → `3675` 空 ack + 552；官方 `ArmsRefiningConfig` 59 武器线性链（百里剑 200050 15 节点 101 寻常一→102 寻常二→201 初锻→301 初锻一→302 初锻二→401 定型→…→1001 神兵）；costType=1 同名（本武器碎片 HeroArmsConf f22 refineGroup）、costType=2 同品阶（按武器品质 **f2**：1 稀有/2 史诗/3 传说/4 专属传说/5 命定 → 池 {1}/{2}/{3}/{3,4}/空；`NFUE_HeroArmsQualityChange` 未解锁自建）；`equip_arms.py` 新增 `load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`refining()`（校验→扣碎片→写 refiningInfo curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining；错误码 ARM_NOT_FOUND/NO_REFINING_CONFIG/REFINING_FULL/EMPTY_CORE_ITEM/BAD_CORE_ITEM/NOT_FRAGMENT/CORE_ITEM_NOT_SELF/CORE_ITEM_QUALITY/ITEM_NOT_ENOUGH/CORE_ITEM_COUNT_MISMATCH；先全量校验后扣减）；`server/arms_refining.json` 由 `analysis/r173_build_refining_config.py` 生成；`game_logic.py` +3674 分支（日志/3675/552）；`reset_arm` 返还键改 str；"
        "实机（测试前置注入 6 件装备+6 类碎片各 10；重置确认前注入 attrGroup）：21:17:29 `3674 seq=32 body=10 08011206100108eaf00c`（211050×1）→ `Refining ok node=101(寻常一) costType=2 costNum=1 consume={211050:1} left=9 curNode=101`；21:19:54 `seq=61`（211051×1 太阿剑碎片）→ `node=102(寻常二) consume={211051:1}`（同品阶任意；unlocked [101,102]）；21:22:22 `seq=37`（211050×1）→ `node=201(初锻) costType=1 consume={211050:1} left=8`（同名）；21:23:21 `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（211052×1+211053×1）→ `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left=9/9 curNode=301`；每步 `3675(21B)+552(11460/11474/11491/11515B)`；存档 curNodeId 101→102→201→301、unlocked 4 节点、usingCoreInfo 4 项、碎片 60→55；重开详情“寻常二”（r2745）、图谱刷新初锻解锁（需求“消耗同名装备碎片 9/1”，r2746）、初锻弹窗仅同名百里剑碎片（r2747）、初锻成功专属效果（r2749）、初锻一“消耗传说、专属或命定装备碎片 57/2”（r2750）、混搭 凌天凤冠×1+六韬讲义×1（2/2，r2752）、成功（r2753）；"
        "重置联动：ResetRight 培养消耗自动列出 六韬讲义×1/凌天凤冠×1/太阿剑×1/百里剑×2（r2754）→ 确认（r2756）→ 实抓 `3659 seq=28 body=0801` → `ResetArms ok itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → `3660(55B)`+552；碎片恢复 10/10/10/10/10/10、refiningInfo/attrGroup 清空；重置成功 r2757、重置后与重连后（21:26:28）装备列表“寻常” r2758/r2759；单测 `Round173RefiningTests` +4（实抓 body；连续/拒绝/混搭/落盘；错误路径+全 15 节点神兵 isFullRefining+REFINING_FULL+3659 返还；品质池）并修 R149 随机偶发/R161 str 键 → 214→218 OK。"
        "未完成 ⚠️：装备/碎片与重置前 attrGroup 为测试前置注入（未同会话串联锻造→精炼）；精炼属性 attrId 战斗数值表 AOEPBIN 未还原→未计入英雄/部队属性（仅 refiningInfo+客户端文案展示）；实机 4/15 节点，神兵满精炼与 3–5 个多材料组合仅单测；品质池实机仅 q4 百里剑（q1/q2/q3/命定 q5 单测；NFUE_HeroArmsQualityChange 自建未解锁）；无雕纹时客户端 ResetRight.lua:188 attrGroup nil（R161 遗留；4006 attrGroup_is_cleared 实机无效已回退）；ResetSucc.lua:161 config nil 返还明细 ⚠️ 遗留；3655 拓印/3607 ForgeArms/Curve/符文石/雕纹未做；详见 §CS Round 173"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 173（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
