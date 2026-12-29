# -*- coding: utf-8 -*-
"""Round 174 文档更新：D16 装备拓印 InheritArm 实机（3655→3656+552：同品质迁移、自动重置、目标继续精炼、重置返还；218→220 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 174（2026-12-29）**：**D16 装备拓印 InheritArm 实机——3655 `{srcId, targetId}` → 3656 + 552：百里剑（已精炼寻常一）拓印至同品质丈八蛇矛辟岳（消耗 熔火石1200+乌金陨铁240）→ 目标继续用自己碎片精炼寻常二 → 重置返还 {211050:1,211056:1}；已培养目标凌天凤冠先自动重置返还 211052 再迁移（218→220 测试）**——"
    "协议 `InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore?}`，实抓 `body=4 08011006`=src1 百里剑→target6 丈八蛇矛辟岳、`08011003`=src1→target3 凌天凤冠，客户端不传 itemCore；`InheritArm_S2C` 空 ack；官方 `HeroArmsConf` f7 `inheritCost`（按目标 conf：q1 熔火石300/q2 600/q3–q5 熔火石1200+乌金陨铁240）、f2 同品质、HeroArmsMiscConf f62–f65 规则；"
    "服务端 `equip_arms.py` 新增 `load_inherit_config()/_arm_growth_keys()/inherit_arm()`（同品质/源已培养/材料/源穿戴近似校验；目标已培养先 `reset_arm()` 自动重置返还；扣目标 conf `inheritCost`；源 refiningInfo/curveInfo/attrGroup/stoneInfo 深拷贝到目标并清空源），`server/arms_inherit.json`（`analysis/r174_build_inherit_config.py` 生成），`game_logic.py` +3655 分支（日志 `InheritArm ok …`/3656/552）；"
    "实机（测试前置注入 6 装备+6 类碎片各 10、装甲/材料 25034=1300/25035=300、重置前 attrGroup 注入）：21:39 修复前 generic-empty 仍本地“拓印成功”无效果（r2770 对照）；21:42:30 `3655 seq=37 body=4 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={}` → 3656(21B)+552；存档源清空、目标得 cur101/unlocked[101]/usingCoreInfo 211050×1，材料 1300→100/300→60；源详情“寻常”（r2778）、目标详情“寻常一”（r2782）；21:45 目标继续精炼 `3674 seq=68 body=10 08061206100108f0f00c`（211056×1）→ 寻常二 +2（r2786）、usingCoreInfo 同时含 211050×1 与 211056×1；目标重置页列 丈八蛇矛×1+百里剑×1（r2787）→ `3659 seq=28 body=0806` → `ResetArms ok itemRetRefining={211050:1,211056:1}`（r2789 重置成功）；21:48:42 `3655 seq=37 body=4 08011003`（→凌天凤冠，已培养）→ `autoReset={'itemRetRefining':{211052:1},'cleared':['refiningInfo']}`、目标得源进度、211052 10→11（r2794 拓印成功 凌天凤冠 寻常一）；未培养太阿剑作源时客户端按钮灰+提示“该装备没有进行任何培养，无法进行拓印”（r2790）。"
    "边界 ⚠️：装备/碎片/既有精炼进度/拓印材料与重置前 attrGroup 为测试前置注入；拓印 12h 冷却与每赛季前 2 次无冷却/`seasonInheritCount` 未持久化（自建不校验冷却；实机走“本次拓印无冷却时间”）；雕纹等比转化/符文石卸下镶嵌未实现（有数据则原样迁移）；源穿戴英雄驻防/战斗状态为自建近似（实机源均未穿戴）；实机仅 q4 目标 200056/200052（1200+240）；q1/q2 成本与 q5→q5 成功未实机；3607 ForgeArms、Curve/符文石未做；ResetSucc config nil 返还明细 ⚠️ 遗留。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”（穿戴/卸下/碎片分解/碎片来源/精炼/拓印实机 ✅）。"
    "**下一批：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余。**"
)

README_SEC = """
## 145. Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机——3655 → 3656+552，同品质 100% 迁移、自动重置、目标继续精炼、重置返还源+目标碎片（218→220 项测试）

- **目标**：装备详情左下「拓印」→ `PopupBox_EquipageChange`，把源装备全部养成进度 100% 拓印给同品质目标装备（`EquipShift`/`InheritArm`）；本轮实现并实机验收真实服务端效果（修复前 generic-empty 3656 下客户端仍播“拓印成功”但无任何变化 r2770）。
- **协议/配置**：`InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore ItemInfo 可选}` → `InheritArm_S2C` 空 ack（3656）+ 552；实抓 `body=4 08011006`（src=1 百里剑→target=6 丈八蛇矛辟岳）、`body=4 08011003`（src=1→target=3 凌天凤冠），**客户端不传 itemCore**。`HeroArmsConf` f7=`inheritCost`（客户端按**目标** conf 读取；实机弹窗“消耗材料 熔火石 1200 乌金陨铁 240”）：q1→熔火石300、q2→600、q3–q5→熔火石1200+乌金陨铁240；同品质=HeroArmsConf f2 相等（1 稀有/2 史诗/3 传说/4 专属传说/5 命定）；HeroArmsMiscConf f62–f65：源需已培养、未穿戴或穿戴英雄在城非驻防、目标已培养则拓印前自动重置并进入冷却、拓印后进入 12h 冷却（每赛季前 2 次无冷却，f5=43200、f66/f67=2）。
- **服务端改动**：
  - `server/arms_inherit.json`：`analysis/r174_build_inherit_config.py` 由 HeroArmsConf.pbin 生成（61 武器：confId/name/quality(f2)/refineGroup(f22)/inheritCost(f7)）。
  - `server/equip_arms.py`：新增 `load_inherit_config()`、`_arm_growth_keys()`、`inherit_arm(p, fields)`：校验 ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH；先全量校验后扣减；目标已培养先 `reset_arm()` 自动重置并返还；扣目标 conf `inheritCost`；源 `refiningInfo/curveInfo/attrGroup/stoneInfo` 深拷贝到目标并清空源；容忍 `itemCore(3)`。
  - `server/game_logic.py`：`if t == 3655:` → 失败仅 3656 errorCode=1 不改档；成功 `store.save` → 日志 `InheritArm ok src=…(名称) target=…(名称) cost=… copied=… autoReset=… itemCore=…` → `[3656 空, 552 RootAttrNtf]`。
- **实机（21:37–21:49，图 836–852；测试前置注入 6 装备+6 类碎片各 10、材料 25034=1300/25035=300、重置前 attrGroup）**：
  - 弹窗（r2767/2774）：当前装备=百里剑（预览后寻常）、目标装备=同品质列表（默认丈八蛇矛辟岳，预览寻常一）；消耗材料 0/0 时红 1200/240（r2767）；材料注入后 HUD 1300/300、消耗变绿（r2774）；点「拓印」→ 确认弹窗（r2768，“100% 拓印…目标已培养将自动重置…本次拓印无冷却时间”）。
  - **修复前**：21:39:27 `3655 seq=39 body=4 08011006` → generic-empty 3656 → 客户端“拓印成功”（r2770）但无效果。
  - **真实拓印**：21:42:30 `3655 seq=37 body=4 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034: 1200, 25035: 240} copied=['refiningInfo'] autoReset={} itemCore=None` → 3656(21B) note=inherit-arms s1-t6 + 552；存档 arm1 refiningInfo 清空、arm6 `{curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:211050,num:1}]}], isFullRefining:false}`；25034 1300→100、25035 300→60；碎片未变。源详情“寻常”（r2778）；目标详情“寻常一”（r2782；成功面板 r2776 阶段文案缓存滞后显示“寻常”，重开正确）。
  - **目标继续用自己的碎片精炼**：目标详情→精炼→弹窗“寻常二 英雄全属性增加2 / 消耗传说、专属或命定装备碎片 0/1”（r2784）→ 选丈八蛇矛碎片 211056×1（1/1，r2785）→ 21:45:00 `3674 seq=68 body=10 08061206100108f0f00c` → `Refining ok armsId=6(丈八蛇矛辟岳) confId=200056 node=102(寻常二) costType=2 costNum=1 consume={211056:1} left={211056:9} curNode=102` → 3675+552 → 成功“寻常二 +2”（r2786）；usingCoreInfo=[{101:211050×1},{102:211056×1}]。
  - **目标重置返还**：重置页培养消耗自动列出 **丈八蛇矛辟岳×1 + 百里剑×1**（r2787，HUD 100/60）→ 确认（r2788）→ 21:46:24 `3659 seq=28 body=2 0806` → `ResetArms ok armsId=6 confId=200056 itemRet={} itemRetRefining={211050:1, 211056:1}` → 3660(39B)+552；碎片 211050→11、211056→10、材料保持 100/60；重置成功 r2789（底部“寻常二”）。
  - **目标已培养→自动重置**：注入 arm3 凌天凤冠（200052）已精炼寻常一（211052×1）+材料 1300/300 → 21:48:42 `3655 seq=37 body=4 08011003` → `InheritArm ok src=1(百里剑) target=3(凌天凤冠) cost=… copied=['refiningInfo'] autoReset={'itemRet':{}, 'itemRetRefining':{211052:1}, 'cleared':['refiningInfo']} itemCore=None` → 3656 note=inherit-arms s1-t3 + 552；arm1 清空、arm3 得 cur101/usingCoreInfo 211050×1、211052 10→11、材料 1300→100/300→60；成功界面“拓印成功 凌天凤冠 寻常一”（r2794）。
  - **源未培养**：以未培养太阿剑为源打开弹窗 → 提示“该装备没有进行任何培养，无法进行拓印”、拓印按钮置灰（r2790，未发请求）。
- **单测**：新增 `Round174InheritArmTests` 2 项：① 实抓 body `08011006` 原样→3656+552、源清空/目标获得 refiningInfo/材料扣 1200+240/552 refiningInfo(7) 解码/落盘、目标用 211056 继续精炼 102、3659 重置返还 {211050:1,211056:1}；② 目标已培养自动重置返还 211052、品质不匹配（q4→q1/q3/q5）、源未培养、同 arm、未知装备/目标、材料不足（1199）均拒绝且不改档 → **218→220 OK**。
- **边界 ⚠️**：① 装备/碎片/既有精炼进度/拓印材料 25034/25035 与重置前 attrGroup 为测试前置注入（R173 精炼、R170/R172 分解已实机可达，但未同会话串联）；② 拓印 12h 冷却、每赛季前 2 次无冷却、`seasonInheritCount` 未持久化/未校验（自建不校验冷却，实机走“本次拓印无冷却时间”分支）；③ 雕纹“等比转化”与符文石“卸下并镶嵌到目标”未实现（`curveInfo/attrGroup/stoneInfo` 原样深拷贝；实机仅精炼）；④ 目标自动重置未使“重置功能进入冷却”（重置冷却/次数未实现）；⑤ 源穿戴英雄驻军/战斗限制为自建近似（穿戴英雄存在且不在 pending 打野行军中放行；实机源均未穿戴）；⑥ 实机仅 q4 目标（1200+240）；q1/q2 成本与 q5→q5 成功未实机；⑦ 3607 ForgeArms、3649–3654 Curve、符文石、图鉴/说明未做；ResetSucc.lua:161 config nil 返还明细 ⚠️ 与 ResetRight 无 attrGroup nil 为 R161 遗留。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:49:12 重连）→ 主城 r2795；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035。
- **证据/文档**：`analysis/r174_inherit_arm_evidence.md`、`r174_inherit_arm_live_log.txt`（19 行）、`r174_build_inherit_config.py`、图 836–852；清单 D16/§CS Round 174、README §145、update-record §170。
- **下一批**：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。
"""

PLAN_SEC = """
## 170. Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机——3655→3656+552、同品质迁移、自动重置、目标继续精炼、重置返还（220 项测试）

- 协议/配置：`3655 InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore?}` → `3656` 空 + 552；实抓 `08011006`（1→6）、`08011003`（1→3），itemCore 未传；HeroArmsConf f7 inheritCost（目标 conf：q1 300/q2 600/q3–5 1200+240）、f2 同品质；HeroArmsMiscConf f62–65 规则（源已培养、同品质、目标已培养先自动重置、12h CD/赛季前 2 次无冷却）。
- 服务端：`equip_arms.py` +`load_inherit_config()/_arm_growth_keys()/inherit_arm()`（错误码 8 种；目标已培养先 reset_arm 返还；扣目标 inheritCost；养成字段深拷贝到目标并清空源）；`server/arms_inherit.json`（`analysis/r174_build_inherit_config.py`）；`game_logic.py` +3655 分支（日志/3656/552）。
- 单测：`Round174InheritArmTests` +2（实抓 body 原样→迁移/材料/552 解码/落盘/目标继续精炼/重置返还；自动重置+品质/未培养/同 arm/未知/料不足拒绝）→ **218→220 OK**。
- 实机（21:39–21:48，注入 6 装备+6×10 碎片、材料 1300/300、重置前 attrGroup）：21:39 修复前 generic-empty 仍本地“拓印成功”（r2770）；21:42:30 `3655 seq=37 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={}` → 3656(21B)+552；源清空、目标 cur101/usingCoreInfo 211050×1；材料 1300→100/300→60；源详情“寻常”（r2778）、目标“寻常一”（r2782）；目标继续精炼 `3674 seq=68 08061206100108f0f00c` → 寻常二 +2、usingCoreInfo [211050×1, 211056×1]（r2786）；目标重置页 丈八蛇矛×1+百里剑×1（r2787）→ `3659 seq=28 0806` → `ResetArms ok itemRetRefining={211050:1,211056:1}`（r2789）；21:48:42 `3655 seq=37 08011003`（→凌天凤冠 已培养）→ `autoReset={'itemRetRefining':{211052:1},'cleared':['refiningInfo']}`、目标得源进度、211052 10→11（r2794）；未培养太阿剑源按钮灰+提示（r2790）。
- 边界：注入前置；冷却/赛季次数未实现（自建不校验）；雕纹等比转化/符文石卸下镶嵌未实现（原样拷贝）；自动重置未置重置冷却；源穿戴驻防/战斗为自建近似；实机仅 q4 目标；3607 ForgeArms/Curve/符文石未做；ResetSucc config nil 遗留。
- 干净存档恢复（15 英雄/22 道具/无材料碎片熔火石），默认重启主城 r2795；证据 `analysis/r174_inherit_arm_evidence.md`、`r174_inherit_arm_live_log.txt`（19 行）、图 836–852；文档 清单 D16/§CS Round 174、README §145、本 §170。
- 下一批：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石 → D15 判定源 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机——3655→3656+552、同品质 100% 迁移、自动重置、目标继续精炼、重置返还（220 项测试）

- **结论**：装备详情左下「拓印」→`PopupBox_EquipageChange`（当前装备/目标装备/同品质列表/消耗材料 熔火石1200 乌金陨铁240）→ 确认弹窗 → **3655** → 服务端真实扣材料/迁移养成/清空源/目标已培养先自动重置返还 → **3656 空 ack+552** → “拓印成功”；修复前 generic-empty 仅客户端本地成功（r2770 对照）已消除。
- **协议/配置**：`InheritArm_C2S {1:srcId, 2:targetId, 3:itemCore?}` → `InheritArm_S2C` 空；实抓 `body=4 08011006`（1 百里剑→6 丈八蛇矛辟岳）、`08011003`（1→3 凌天凤冠），itemCore 未传。HeroArmsConf f7 inheritCost（按目标 conf：q1 熔火石300/q2 600/q3–q5 熔火石1200+乌金陨铁240）；f2 同品质；HeroArmsMiscConf f62–65（源需已培养、目标已培养先自动重置、12h CD/每赛季前 2 次无冷却）。
- **服务端**：`equip_arms.py` +`load_inherit_config()/_arm_growth_keys()/inherit_arm()`（ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH；目标已培养先 reset_arm 返还；扣目标 inheritCost；源 refiningInfo/curveInfo/attrGroup/stoneInfo 深拷贝到目标并清空源）；`server/arms_inherit.json`（`analysis/r174_build_inherit_config.py` 生成）；`game_logic.py` +3655 分支。
- **实机（21:37–21:49，图 836–852；测试前置注入 6 装备+6 类碎片各 10、材料 25034=1300/25035=300、重置前 attrGroup）**：
  - 弹窗：消耗 0/0 红 1200/240（r2767）；材料注入后 HUD 1300/300 变绿 + 预览（r2774）；确认弹窗 r2768；材料不足客户端仍发 3655 → 服务端校验。
  - 21:39:27 `3655 seq=39 08011006` → generic-empty（修复前，r2770 本地“拓印成功”无效果）。
  - 21:42:30 `3655 seq=37 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={} itemCore=None` → 3656(21B)+552；源清空、目标 cur101/usingCoreInfo 211050×1；材料 1300→100/300→60；源详情“寻常”（r2778）、目标“寻常一”（r2782）。
  - 目标继续精炼：21:45:00 `3674 seq=68 body=10 08061206100108f0f00c`（211056×1）→ `Refining ok armsId=6(丈八蛇矛辟岳) node=102(寻常二) consume={211056:1}` → 成功“寻常二 +2”（r2786）；usingCoreInfo=[{101:211050×1},{102:211056×1}]。
  - 目标重置：重置页培养消耗 丈八蛇矛辟岳×1 + 百里剑×1（r2787，HUD 100/60）→ 确认（r2788）→ 21:46:24 `3659 seq=28 body=2 0806` → `ResetArms ok armsId=6 confId=200056 itemRetRefining={211050:1,211056:1}` → 3660(39B)+552；碎片 211050→11、211056→10；重置成功 r2789。
  - 自动重置：21:48:42 `3655 seq=37 08011003`（→凌天凤冠 已培养 211052×1）→ `autoReset={'itemRetRefining':{211052:1},'cleared':['refiningInfo']}`、目标得源进度、211052 10→11、材料 1300→100/300→60（r2794 拓印成功 凌天凤冠 寻常一）。
  - 未培养太阿剑作源：按钮灰+提示“该装备没有进行任何培养，无法进行拓印”（r2790，未发请求）。
- **单测**：`Round174InheritArmTests` +2（实抓 body 原样→迁移/扣材料/552 解码/落盘/目标继续精炼 102/重置返还；自动重置返还 211052、品质不匹配 q4→q1/q3/q5、源未培养、同 arm、未知装备/目标、材料不足 1199）→ **218→220 OK**。
- **边界 ⚠️**：① 装备/碎片/既有精炼进度/材料 25034/25035/重置前 attrGroup 为测试前置注入；② 12h 冷却/每赛季前 2 次无冷却/`seasonInheritCount` 未持久化（自建不校验冷却，实机走无冷却分支）；③ 雕纹等比转化/符文石卸下镶嵌未实现（原样深拷贝，实机仅精炼）；④ 自动重置未使重置功能进入冷却；⑤ 源穿戴英雄驻防/战斗限制为自建近似（实机源均未穿戴）；⑥ 实机仅 q4 目标（1200+240），q1/q2 成本与 q5→q5 成功未实机；⑦ 3607 ForgeArms、3649–3654 Curve、符文石、图鉴/说明未做；ResetSucc.lua:161 config nil 与 ResetRight 无 attrGroup nil 为 R161 遗留；⑧ 成功面板阶段文案可能缓存滞后（r2776 显示“寻常”，重开详情/下一次成功 r2794 为“寻常一”）。
- **干净态**：恢复 `_save_before_r173.json` → 默认重启（21:49:12 重连）→ 主城 r2795；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents；无 25031/25032/25034/25035/211xxx；服务端运行中。**220 OK**。
- **证据/文档**：`analysis/r174_inherit_arm_evidence.md`、`r174_inherit_arm_live_log.txt`（19 行）、`r174_build_inherit_config.py`、图 836–852；清单 D16/本 §CS Round 174、README §145、update-record §170。
- **下一批**：D16 3607 ForgeArms 或 3649–3654 雕纹 Curve / 符文石（入口明确且一轮可闭环时）→ D15 判定源 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 145. Round 174" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 170. Round 174" not in s:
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
    add16 = "；**R174 拓印实机 ✅**：3655 `{srcId,targetId}` → 3656+552；百里剑（寻常一）→同品质丈八蛇矛辟岳（耗 熔火石1200+乌金陨铁240）→ 目标继续精炼寻常二 → 重置返还 {211050:1,211056:1}；已培养目标凌天凤冠先自动重置返还 211052；220 测试"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add16 + "）"
    else:
        cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 174（D16 装备拓印 InheritArm 实机）**：`InheritArm_C2S(3655) {1:srcId, 2:targetId, 3:itemCore?}` → `InheritArm_S2C(3656)` 空 ack + 552；实抓 `body=4 08011006`（1 百里剑→6 丈八蛇矛辟岳）、`08011003`（1→3 凌天凤冠），客户端不传 itemCore；官方 HeroArmsConf f7=`inheritCost`（按目标 conf：q1 熔火石300/q2 600/q3–q5 熔火石1200+乌金陨铁240）、f2 同品质、HeroArmsMiscConf f62–f65（源需已培养、目标已培养先自动重置、12h CD/每赛季前 2 次无冷却）；"
        "`equip_arms.py` 新增 `load_inherit_config()/_arm_growth_keys()/inherit_arm()`（ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH；目标已培养先 reset_arm() 自动重置返还；扣目标 inheritCost；源 refiningInfo/curveInfo/attrGroup/stoneInfo 深拷贝到目标并清空源）；`server/arms_inherit.json` 由 `analysis/r174_build_inherit_config.py` 生成；`game_logic.py` +3655 分支（日志 InheritArm ok/3656/552）；"
        "实机（测试前置注入 6 装备+6 类碎片各 10、材料 25034=1300/25035=300、重置前 attrGroup）：21:39:27 修复前 `3655 seq=39 08011006`→generic-empty 仍本地“拓印成功”（r2770）；21:42:30 `3655 seq=37 08011006` → `InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034:1200,25035:240} copied=['refiningInfo'] autoReset={} itemCore=None` → 3656(21B)+552；存档源清空、目标 `{curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:211050,num:1}]}]}`；材料 1300→100/300→60；源详情“寻常”（r2778）、目标“寻常一”（r2782）；"
        "目标继续精炼：21:45:00 `3674 seq=68 body=10 08061206100108f0f00c`（211056×1）→ `Refining ok armsId=6(丈八蛇矛辟岳) node=102(寻常二) consume={211056:1}` → 成功“寻常二 +2”（r2786），usingCoreInfo 含 211050×1+211056×1；目标重置页列 丈八蛇矛辟岳×1+百里剑×1（r2787）→ 确认（r2788）→ 21:46:24 `3659 seq=28 body=2 0806` → `ResetArms ok armsId=6 confId=200056 itemRetRefining={211050:1,211056:1}` → 3660(39B)+552；碎片 211050→11、211056→10（r2789 重置成功）；"
        "自动重置：21:48:42 `3655 seq=37 08011003`（→凌天凤冠，已培养 211052×1）→ `autoReset={'itemRet':{}, 'itemRetRefining':{211052:1}, 'cleared':['refiningInfo']}`、目标得源进度、211052 10→11、材料 1300→100/300→60（r2794 拓印成功 凌天凤冠 寻常一）；未培养太阿剑作源按钮灰+提示（r2790）；单测 `Round174InheritArmTests` +2 → 218→220 OK。"
        "未完成 ⚠️：装备/碎片/既有精炼进度/材料/重置前 attrGroup 为测试前置注入；拓印 12h 冷却、每赛季前 2 次无冷却、seasonInheritCount 未持久化（自建不校验冷却）；雕纹等比转化/符文石卸下镶嵌未实现（原样深拷贝，实机仅精炼）；目标自动重置未置重置冷却；源穿戴英雄驻防/战斗限制为自建近似（实机源均未穿戴）；实机仅 q4 目标（1200+240），q1/q2 成本与 q5→q5 成功未实机；3607 ForgeArms、3649–3654 Curve、符文石、图鉴/说明未做；ResetSucc.lua:161 config nil 与 ResetRight 无 attrGroup nil 为 R161 遗留；详见 §CS Round 174"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 174（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
