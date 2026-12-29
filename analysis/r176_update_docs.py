# -*- coding: utf-8 -*-
"""Round 176 文档更新：D16 雕纹 Curve 起步部分实机（3649→552+3650 地图渲染；3653→3654 节点激活/青石刻刀；激活节点属性渲染 Pan:78 ⚠️未闭环；222→224 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 176（2026-12-29）**：**D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649 StartCurve → [552, 3650 mapId] 使 Menu_EquipageCarve 正常打开并渲染雕纹地图（map 3/4/7/10/11/12 实机、13~20/20 青石刻刀）；3653 CurvePoint → 3654 + 552（实抓 `108ec4060801`/`10efa4060801`，扣青石刻刀、pointState 激活、连线概率 100%/后继 60% 点亮）；但激活节点后客户端 `Pan_EquipageCarveItem.lua:78 attr nil`（SetStates），节点属性展示/终点奖励/属性组/3698 未完成（222→224 测试）**——"
    "协议：`StartCurve_C2S(3649) {1:armId}` → `StartCurve_S2C(3650) {2:mapId}` + 552；`CurvePoint_C2S(3653) {1:armId,2:pointId}` → `CurvePoint_S2C(3654) {1:success,2:curveEnd}` + 552；552 `heroArmsInfo(190)` 恒发 `curveInfo(4)`（proto_CurveInfo：curveTimes/totalEffect/totalCurveCosts/currentCurve{mapId,pointState,effect,penNum,maxPenNum}/unlockedTimes）。"
    "配置 `server/arms_curve.json`（`analysis/r176_build_curve_config.py` 由 ArmCurve*.pbin 生成：20 地图/374 节点/20 属性/20 档位/4 行消耗/4 里程碑）；`analysis/r176_dump_mem.py` Frida 转储 r176mem 得 `Menu_EquipageCarve`/`Pan_EquipageCarveItem`/`PopupBox_EquipageCarveExchange` 等脚本。"
    "服务端 `server/equip_curve.py` 新增 `start_curve()`/`curve_point()`/`_point_effect()`；`player_data.py` 新增 `_curve_effect_bytes()`/`_curve_info_bytes()` 恒发 curveInfo；`game_logic.py` 新增 3649（响应顺序 **[552, 3650]**，反了 pointCfg nil）与 3653 分支、日志 `StartCurve ok …`/`CurvePoint ok …`。"
    "实机：22:13 修复前 3649→generic-empty→`Menu_EquipageCarve currentCurve nil`；实现后 StartCurve mapId=11/4/12/10/7/3，cost={25034:100,25035:20}，pen=13/16/14/16/15；r2826 map12 干净渲染 16/20；22:27:27 `3653 seq=30 body=6 108ec4060801`（point 107022）→ `CurvePoint ok mapId=7 pointId=107022 pen=15/20 active=[107011,107022] totalAttrs=[{attId:40101,attVal:0.0014}]` → 3654(23B)+552、r2830 节点点亮/100%/60%；22:29:36 `10efa4060801`（point 103023）同；22:31 state=2 试验不点亮已回退（state=1 为激活态）。"
    "边界 ⚠️：**未闭环**——激活节点触发 `Pan_EquipageCarveItem.lua:78 attr nil`（自建 effect 结构与客户端 SetStates/self.attr/pointCfg.rank 期望未对齐），节点属性标签/英雄属性加成未验证；地图随机 1..12、赠 13~20 刀/上限20、必成功、属性 attId/档位、品质→cost 行均为自建；无 3651/3652 属性组、3698/3699 里程碑、curveEnd/结束奖励、次数上限/冷却；装备/材料为测试前置注入；符文石/3607 未做。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”（穿戴/卸下/碎片分解/碎片来源/精炼/拓印实机 ✅；雕纹仅起步部分实机⚠️）。"
    "**下一批：D16 雕纹收尾（对齐 SetStates 属性结构 → 节点属性/totalEffect/终点奖励/属性组/3698）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 147. Round 176（2026-12-29）：D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649→552+3650 地图实机渲染；3653→3654 节点激活/青石刻刀（222→224 项测试）

- **目标**：D16 剩余大项「雕纹」——装备详情「雕纹」→ `PopupBox_EquipageCarveExchange` → `Menu_EquipageCarve` 地图/节点/青石刻刀。R175 已实抓 3649 并见 `currentCurve nil`；本轮转储 r176mem 取 carve 脚本，实现 3649/3653 与 552 `curveInfo(4)`，**结果：地图与节点激活协议/效果实机打通，但激活节点属性渲染触发客户端 Lua 异常 → 明确标注部分实机 ⚠️ 未闭环**。
- **协议/配置**：`StartCurve_C2S(3649) {1:armId}` → `StartCurve_S2C(3650) {2:mapId}` + 552；`CurvePoint_C2S(3653) {1:armId, 2:pointId}` → `CurvePoint_S2C(3654) {1:success, 2:curveEnd}` + 552；`ChooseCurveProperty(3651/3652)`、`UnlockMilestoneCurveTimes(3698/3699)` 未实现。552 `curveInfo(4)` proto_CurveInfo：`{1:effects, 2:curveTimes, 3:totalEffect{1:curveIdx,2:attrs[{1:attId,2:attVal}]}, 4:totalCurveCosts, 5:currentCurve{1:mapId,2:pointState[{1:pointId,2:state,3:succAddition,4:effect}],4:effect,5:penNum,7:maxPenNum}, 6:pefectCurveInfo, 7:unlockedTimes}`；**所有 arm 恒发 curveInfo**（无数据给 mapId=0 默认结构；`Menu_EquipageCarve.OnUserAttrNtf:706` 直接读 `carveInfo.currentCurve`）。`server/arms_curve.json` 由 `analysis/r176_build_curve_config.py` 生成：20 地图（1..12,31..34,51,52,98,99）、374 节点（pointId/col/kind 0Start 1Common 2End/pre/attrBits/f6/f7/slot）、20 属性（4 组×5 类 attId 10101…40401 + f7/f8 系数）、20 档位（ArmCurvePointAttrConfData 0.0005/0.0008/0.001/0.001 等）、4 行消耗（q1/g1 熔火石100…；q3/4 熔火石100+乌金陨铁20 起，逐档 200+40…600+120）、4 里程碑。
- **服务端改动**：`server/equip_curve.py` 新增 `start_curve`（校验 arm/进行中 CURVE_IN_PROGRESS/材料不足 ITEM_NOT_ENOUGH 不扣；随机 mapId 1..12；`penNum=random(13,20)`、`maxPenNum=20`；`curveTimes+1`；`totalCurveCosts` 累计；`currentCurve.pointState=[{起点,state:0}]`）与 `curve_point`（校验 map/point/未激活/pre 全激活 POINT_LOCKED/penNum>0 NO_PEN；扣 1 刀；写激活节点 `{pointId,state:1,succAddition:0,effect:[{attId,attVal}]}`；汇总 `currentCurve.effect`/`totalEffect`；curveEnd 判定终点/无后继/无刀）与 `_point_effect`；`player_data.py` 新增 `_curve_effect_bytes`/`_curve_info_bytes` 并在 `_hero_arms_info` 恒发 `curveInfo(4)`；`game_logic.py` 新增 3649（**响应顺序 [552, 3650]**；失败 3650 errorCode=1 不改档）与 3653（失败 3654 `{1:false}` errorCode=1 不改档；成功 3654 `{1:true[,2:true]}`+552）分支与日志。
- **实机（22:12–22:33，图 863–865；装备/材料为测试前置注入）**：
  - 修复前 22:13:53 `3649 seq=33 0801` → generic-empty 3650 → `Menu_EquipageCarve currentCurve nil`。
  - 顺序/结构调试：`[3650,552]` → `Menu_EquipageCarve.lua:261 pointCfg nil`；改 `[552,3650]` 后 `pointState` 缺失 → `Menu_EquipageCarve.lua:652 pointStates nil`；起点入 pointState（state=0）后地图打开。
  - **地图渲染**：StartCurve 实机 map 11（13/20）/4（13/20）/**12（16/20，r2826 无报错完整节点图）**/10（14/20）/7（16/20）/3（15/20）；每次 `cost={25034:100,25035:20}`、`3650 hex …100b/1004/100c/100a/1007/1003`；界面标题“雕纹”、节点图、连线概率（60%/100%）、终点水晶、左下“N/20 青石刻刀”、右下属性预览/说明。
  - **节点激活**：22:27:27 `3653 seq=30 body=6 108ec4060801`（map7, point 107022, pre 107011）→ `CurvePoint ok armsId=1 confId=200050 mapId=7 pointId=107022 pen=15/20 curveEnd=False active=[107011,107022] totalAttrs=[{'attId':40101,'attVal':0.0014}]` → `3654 (23B …0801)`+552；r2830：15/20、已点节点点亮且连线 100%/后继 60%；22:29:36 `3653 seq=36 body=6 10efa4060801`（map3 point 103023）→ `CurvePoint ok pen=13/20`（空 effect 试验）；22:31:04 state=2 试验无报错但不点亮（r2835）→ 回退 state=1。
  - **未闭环 ⚠️**：激活节点后 `Pan_EquipageCarveItem.lua.bytes:78: attempt to index a nil value (field 'attr')`（`SetStates` ← `Menu_EquipageCarve.lua:355 RefreshCarveMap` ← `:417 RefreshUI` ← `:218 InitUIWithParam`）；r176mem 反汇编示 `SetStates` 读 `self.attr.attId`、`GetAttrCfg` 用 `pointCfg.rank` 推 attId；服务端 `pointState.effect`（proto_CurveAttr `{attId,attVal}`）与客户端期望结构未对齐 → 激活节点属性标签不渲染、英雄属性加成未验证。
- **单测**：新增 `Round176CurveTests` 2 项：① 实抓 `3649 0801` → `[552, 3650]`、mapId=11、curveTimes=1、penNum=15/maxPenNum=20、pointState 起点 state=0、totalCurveCosts {25034:100,25035:20}、材料 1300→1200/300→280、552 curveInfo(4) 解码/落盘、进行中 CURVE_IN_PROGRESS、材料不足 ITEM_NOT_ENOUGH；② 3653 point 111021（pre 111011）→ `[3654, 552]`、success、pen 15→14、pointState 两条、激活 effect attId=40201/attVal>0、totalEffect 汇总、552 解码；POINT_LOCKED/POINT_ALREADY_ACTIVE/POINT_NOT_FOUND/NO_PEN/NO_CURVE 拒绝且不改档 → **222→224 OK**。
- **边界 ⚠️**：① **未闭环**：Pan:78、节点属性展示/英雄属性、3651/3652 属性组、3698/3699 里程碑、curveEnd/结束奖励 `PopupBox_EquipageCarveResult`、雕纹次数上限/赛季继承/冷却均未完成；② 自建：地图随机 1..12、赠 13~20 刀/上限 20（虚拟 penNum，未发/扣道具 25036）、必成功（f7 权重/失败概率提升未用）、属性 attId/档位与品质→cost 行映射；③ 装备/材料为注入（R170/R172/R173 可达）；④ 符文石 3678–3687、3607 ForgeArms 未做；⑤ 收尾恢复 `_save_before_r173.json` 干净存档 → 默认重启（22:32:31 重连）→ 主城 r2836；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。
- **证据/文档**：`analysis/r176_curve_evidence.md`、`r176_curve_live_log.txt`（42 行）、`r176_build_curve_config.py`、`r176_dump_mem.py`、`r176mem/`（本地1GB不入库）、图 863–865；清单 D16/§CS Round 176、README §147、update-record §172。
- **下一批**：D16 雕纹收尾（对齐 SetStates 属性结构 → 节点属性/totalEffect/终点奖励/属性组/3698）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 172. Round 176（2026-12-29）：D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649→552+3650 地图渲染；3653→3654 节点激活/青石刻刀（224 项测试）

- 协议/配置：`3649 StartCurve {1:armId}` → `3650 {2:mapId}` + 552；`3653 CurvePoint {1:armId,2:pointId}` → `3654 {1:success,2:curveEnd}` + 552；552 恒发 `curveInfo(4)`（curveTimes/totalEffect/totalCurveCosts/currentCurve{mapId,pointState,effect,penNum,maxPenNum}/unlockedTimes）；`server/arms_curve.json`（r176_build_curve_config.py：20 地图/374 节点/20 属性/20 档位/4 消耗行/4 里程碑）；r176mem 转储（Frida 1GB 23s）得 Menu_EquipageCarve/Pan_EquipageCarveItem/PopupBox_EquipageCarveExchange 脚本。
- 服务端：`equip_curve.py` +start_curve/curve_point/_point_effect；`player_data.py` +curveInfo 编码恒发；`game_logic.py` +3649（[552,3650] 顺序）/3653 分支与日志。
- 单测：`Round176CurveTests` +2（StartCurve 字段/扣材料/552 解码/落盘/CURVE_IN_PROGRESS/ITEM_NOT_ENOUGH；CurvePoint 激活/pen/效果/totalEffect/552 解码/POINT_LOCKED/ALREADY_ACTIVE/NOT_FOUND/NO_PEN/NO_CURVE）→ **222→224 OK**。
- 实机（22:12–22:33，注入装备/材料）：修复前 3649→generic-empty→currentCurve nil；实现后 StartCurve map 11/4/12/10/7/3（cost 25034:100+25035:20，pen 13/16/14/16/15）；r2826 map12 干净渲染 16/20；22:27:27 `3653 seq=30 body=6 108ec4060801`→`CurvePoint ok mapId=7 pointId=107022 pen=15/20 totalAttrs=[{40101:0.0014}]`→3654(23B)+552、r2830 点亮 100%/60%；22:29:36 `10efa4060801`同；state=2 不点亮已回退。
- 未闭环 ⚠️：激活节点 `Pan_EquipageCarveItem.lua:78 attr nil`（SetStates/self.attr/pointCfg.rank 与 effect 结构未对齐）；节点属性展示/英雄属性/3651-3652 属性组/3698-3699 里程碑/curveEnd 奖励/次数冷却未做；自建：随机图1..12、13~20刀/上限20、必成功、attId/档位/品质→cost行；符文石/3607 未做。
- 干净存档恢复，默认重启主城 r2836；证据 `analysis/r176_curve_evidence.md`、`r176_curve_live_log.txt`（42 行）、图 863–865；文档 清单 D16/§CS Round 176、README §147、本 §172。
- 下一批：D16 雕纹收尾（SetStates 属性结构→节点属性/终点奖励/属性组/3698）→ 符文石 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 176（2026-12-29）：D16 雕纹 Curve 起步【部分实机 ⚠️ 未闭环】——3649→552+3650 地图实机渲染；3653→3654 节点激活/青石刻刀（224 项测试）

- **结论（部分实机，不称闭环）**：装备详情「雕纹」→ `PopupBox_EquipageCarveExchange`（当前雕纹次数 0/消耗 熔火石100+乌金陨铁20/进入雕纹）→ 实抓 `3649 body=2 0801` → 服务端扣材料/选图/赠刀/写 curveInfo → **[552, 3650]** → `Menu_EquipageCarve` **正常打开并渲染雕纹地图**（map 11/4/12/10/7/3 实机；r2826 map12 16/20 青石刻刀无报错）；点节点 → 实抓 `3653 body=6 108ec4060801`（map7 point 107022）/`10efa4060801`（map3 point 103023）→ `CurvePoint ok pen 15→14/20、pointState 激活、totalAttrs 汇总` → `3654(23B)`+552 → r2830 节点点亮、连线 100%/后继 60%。**但激活节点后客户端 `Pan_EquipageCarveItem.lua:78 attr nil`（SetStates）→ 节点属性展示/英雄属性/终点奖励/属性组/3698 未完成 ⚠️**。
- **协议/配置**：3649 `{1:armId}`→3650 `{2:mapId}`+552；3653 `{1:armId,2:pointId}`→3654 `{1:success,2:curveEnd}`+552；552 恒发 `curveInfo(4)`（无数据 mapId=0）；`server/arms_curve.json`（`analysis/r176_build_curve_config.py`：20 地图/374 节点/20 属性/20 档位/4 消耗行/4 里程碑）；`analysis/r176_dump_mem.py` 转储 r176mem 得 carve 脚本。
- **服务端**：`server/equip_curve.py` +`start_curve/curve_point/_point_effect`；`player_data.py` +`_curve_info_bytes` 恒发 curveInfo；`game_logic.py` +3649（失败 3650 errorCode=1；成功 `[552, 3650]`）/3653（失败 3654 `{1:false}`；成功 3654 `{1:true}`+552）与日志。
- **实机（22:12–22:33，图 863–865；装备/材料注入）**：修复前 22:13:53 3649→generic-empty→`currentCurve nil`；顺序 `[3650,552]`→pointCfg nil、pointState 缺失→pointStates nil；修正后 StartCurve map 11/4/12/10/7/3（cost={25034:100,25035:20}，pen 13/16/14/16/15）；22:27:27 `3653 seq=30 108ec4060801`→`CurvePoint ok mapId=7 pointId=107022 pen=15/20 active=[107011,107022] totalAttrs=[{attId:40101,attVal:0.0014}]`→3654(23B)+552、r2830 点亮/100%/60%；22:29:36 `10efa4060801`→map3 point 103023；state=2 无报错但不点亮已回退。
- **单测**：`Round176CurveTests` +2（StartCurve→[552,3650]/字段/材料 1300→1200/300→280/552 解码/落盘/CURVE_IN_PROGRESS/ITEM_NOT_ENOUGH；CurvePoint→[3654,552]/success/pen/pointState/effect 40201/totalEffect/552 解码/POINT_LOCKED/ALREADY_ACTIVE/NOT_FOUND/NO_PEN/NO_CURVE）→ **222→224 OK**。
- **边界 ⚠️**：**未闭环**——激活节点 `Pan:78`、节点属性/英雄属性未验证；自建：随机图 1..12、赠 13~20 刀/上限 20（虚拟 penNum，不发扣 25036）、必成功（f7/失败概率提升未用）、attId/档位/品质→cost 行；无 3651/3652 属性组、3698/3699 里程碑、curveEnd/结束奖励、次数上限/冷却；装备/材料注入；符文石 3678–3687、3607 未做；收尾恢复 `_save_before_r173.json` → 默认重启（22:32:31 重连）→ 主城 r2836；核对 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035、25036。**224 OK**。
- **证据/文档**：`analysis/r176_curve_evidence.md`、`r176_curve_live_log.txt`（42 行）、`r176_build_curve_config.py`、`r176_dump_mem.py`、图 863–865；清单 D16/本 §CS Round 176、README §147、update-record §172。
- **下一批**：D16 雕纹收尾（对齐 SetStates 属性结构→节点属性/totalEffect/终点奖励/属性组/3698）→ 符文石 3678–3687 → D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 147. Round 176" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 172. Round 176" not in s:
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
    add16 = "；**R176 雕纹起步部分实机 ⚠️（未闭环）**：3649→[552,3650] 地图实机渲染（map 3/4/7/10/11/12、13~20/20 青石刻刀）；3653→3654 节点激活/扣刀/pointState/概率点亮实机；但激活节点 `Pan_EquipageCarveItem:78 attr nil`⚠️、属性/终点奖励/属性组/3698 未完成（224 测试）"
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + add16 + "）"
    else:
        cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 176（D16 雕纹 Curve 起步·部分实机 ⚠️ 未闭环）**：`StartCurve_C2S(3649) {1:armId}` → `StartCurve_S2C(3650) {2:mapId}` + 552；`CurvePoint_C2S(3653) {1:armId,2:pointId}` → `CurvePoint_S2C(3654) {1:success,2:curveEnd}` + 552；552 恒发 `curveInfo(4)`（proto_CurveInfo：curveTimes/totalEffect/totalCurveCosts/currentCurve{mapId,pointState,effect,penNum,maxPenNum}/unlockedTimes；无数据 mapId=0 默认结构，缺失会触发 `Menu_EquipageCarve.OnUserAttrNtf:706`/`currentCurve nil`）；"
        "`server/arms_curve.json`（`analysis/r176_build_curve_config.py` 由 ArmCurve*.pbin 生成：20 地图/374 节点（kind 0 Start/1 Common/2 End、pre、attrBits）/20 属性/20 档位/4 行消耗/4 里程碑）；`analysis/r176_dump_mem.py` Frida 转储 r176mem（1GB，23s）得 `Menu_EquipageCarve`/`Pan_EquipageCarveItem`/`PopupBox_EquipageCarveExchange` 等脚本；"
        "`server/equip_curve.py` 新增 `start_curve()`/`curve_point()`/`_point_effect()`；`player_data.py` 新增 `_curve_effect_bytes()/_curve_info_bytes()` 并在 `_hero_arms_info` 恒发 curveInfo(4)；`game_logic.py` 新增 3649（成功顺序 **[552, 3650]**；失败 3650 errorCode=1 不改档）与 3653（失败 3654 `{1:false}`；成功 3654 `{1:true[,2:true]}`+552）分支与日志；"
        "实机（22:12–22:33，图 863–865；装备/材料为注入）：修复前 22:13:53 3649→generic-empty 3650→`Menu_EquipageCarve currentCurve nil`；`[3650,552]`→`pointCfg nil`、pointState 缺失→`pointStates nil`；修正后 StartCurve mapId=11/4/12/10/7/3（cost={25034:100,25035:20}、pen=13/16/14/16/15）、r2826 map12 干净渲染 16/20；22:27:27 `3653 seq=30 body=6 108ec4060801`（map7 point 107022）→ `CurvePoint ok armsId=1 confId=200050 mapId=7 pointId=107022 pen=15/20 curveEnd=False active=[107011,107022] totalAttrs=[{'attId':40101,'attVal':0.0014}]` → 3654(23B)+552、r2830 节点点亮/连线 100%/后继 60%/15/20；22:29:36 `10efa4060801`（map3 point 103023）；state=2 无报错但不点亮已回退；"
        "单测 `Round176CurveTests` +2 → 222→224 OK。"
        "未闭环 ⚠️：激活节点后 `Pan_EquipageCarveItem.lua:78 attempt to index a nil value (field 'attr')`（SetStates/self.attr/pointCfg.rank 与 effect 结构未对齐），节点属性标签/英雄属性加成未验证；自建：地图随机 1..12、赠 13~20 刀/上限 20（虚拟 penNum，不发扣 25036）、必成功（f7 权重/失败概率提升未用）、attId/档位/品质→cost 行；无 3651/3652 属性组、3698/3699 里程碑、curveEnd/`PopupBox_EquipageCarveResult` 奖励、次数上限/冷却；符文石 3678–3687、3607 ForgeArms 未做；详见 §CS Round 176"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 176（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
