# -*- coding: utf-8 -*-
"""Round 176/177（D16 雕纹 Curve）：装备雕纹 StartCurve(3649→3650) / CurvePoint(3653→3654) 服务端实现。

实机（R175/R176 勘查 + 客户端 r176mem 脚本核对）：
- 装备详情「雕纹」→ PopupBox_EquipageCarveExchange（当前雕纹次数/消耗 熔火石100+乌金陨铁20/
  「进入雕纹」）→ **3649 StartCurve_C2S {1: armId}**（实抓 `0801`）→ **3650 StartCurve_S2C {2: mapId}**
  → 客户端打开 Menu_EquipageCarve（读 arm.curveInfo.currentCurve.mapId 取
  ArmCurveMapPointConfData 地图；缺 currentCurve 报 `Menu_EquipageCarve.lua:306 currentCurve nil`）。
- 地图节点点击 → **3653 CurvePoint_C2S {1: armId, 2: pointId}** → **3654 CurvePoint_S2C
  {1: success bool, 2: curveEnd bool}**（+552 更新 curveInfo/currentCurve）。
- 552 `proto_HeroArms.curveInfo(4)` = proto_CurveInfo：{1: effects, 2: curveTimes, 3: totalEffect
  {1: curveIdx, 2: attrs[{1: attId, 2: attVal double}]}, 4: totalCurveCosts[{1:itemId,2:num}],
  5: currentCurve {1: mapId, 2: pointState[{1:pointId, 2:state, 3:succAddition, 4:effect attrs}],
  4: effect, 5: penNum, 7: maxPenNum}, 6: pefectCurveInfo, 7: unlockedTimes}。
- 配置 `server/arms_curve.json`（analysis/r176_build_curve_config.py 由 ArmCurve*.pbin 生成）：
  20 张地图（1..12,31..34,51,52,98,99）各 16–19 个节点（列 col 1..9、kind 0=Start/1=Common/2=End、
  pre 前置节点、attrBits 属性槽位、slot）；20 个属性（5 类 × 4 组，attId 如 10101=武力攻击…）；
  4 行雕纹消耗（品质 1→row1、2→row2、3→row3、4/5→row4；第 0 次 熔火石100+乌金陨铁20，逐次 200+40…600+120，
  索引 8 封顶）；里程碑解锁表 4 行。

Round 177 实机修复（r176mem 反汇编 `Menu_EquipageCarve`/`Pan_EquipageCarveItem`；22:39–22:56 全链路实机）：
- StartCurve 写入地图**全部节点**到 pointState（state=0 + 预计算 effect）：`RefreshCarveMap` 第三轮
  遍历 pointState 调 `Pan_EquipageCarveItem:SetNetData/SetEndAttrData` 初始化各节点 `self.attr`（取
  effect 首项），缺失节点激活时 `SetStates(true)` 报 `Pan_EquipageCarveItem.lua:78 attr nil`；
- StartCurve 同时写 `arm.attrGroup(6)` 4 行 `{attGroupId:1..4, attId:q*10000+101/102/201/301}`：
  `InitUIWithParam` 调 `InitCarveArrts(equipData.attrGroup)` 建 `carveItemCtrl[attId]` 属性行与
  `carveResultData.curattrs[attId]`；缺 attrGroup → 激活后 `RefreshTotalEffect` 报
  `Menu_EquipageCarve.lua:442 itemCtrlData nil`、点击回调 `AddAttrs` 报 `:453`；
- `prePoint` 为“任一前置”语义：客户端 `lastActivePointId` = 已激活节点中最大 pointId，
  `OnClickCarveNode` 校验 `lastActivePointId ∈ point.prePoint`（文本“只能选择与当前节点相连的下一列
  节点进行激活”）；多前置是不同路径汇入同一节点。旧 `all(pre)` 规则会让 109061 等节点误报
  POINT_LOCKED（通用错误弹窗 protoId: 3653 errorCode: 1）；
- 激活写 state=1（客户端激活态；state=2 无激活表现）；`currentCurve.effect`/`totalEffect` 仅汇总
  state==1 节点；`curveEnd` = 终点(kind=2) / 无“前置含最后激活节点”的未激活后继 / 无刀；实机到达
  终点后 `3654` 带 curveEnd=true，客户端弹 `PopupBox_EquipageCarveResult`（消耗刀数/激活节点数/属性
  提升均与服务端 totalEffect 一致）。

自建规则 ⚠️（官方服务端随机/概率/属性公式未完全还原，以下为本轮自建并实机核对）：
- 雕纹图随机取 1..12；每次 StartCurve 消耗对应品质行/当前 curveTimes 档材料并 curveTimes+=1；
- 本次进入赠送 `penNum = random(13,20)` 刀（`maxPenNum = 20` 上限；文本“消耗材料兑换13~20个青石刻刀”）；
  每激活 1 个节点消耗 1 刀；penNum 归 0 或到达终点（kind=2 或无可用后继）→ curveEnd=true；
- 节点属性按 pointAttr 档位/attrBits 由配置推导简化（见 `_point_effect`）：attrBits 1..4 →
  武力攻击/谋略攻击/武力防御/谋略防御（attId = 品质组 q*10000 + 101/102/201/301），档位取列 col；
- 节点激活必成功（官方失败/概率提升 f7 未用）；赠刀为虚拟 penNum（不扣道具 25036）；
- `ChooseCurveProperty(3651/3652)` 属性组切换未实现；`UnlockMilestoneCurveTimes(3698)` 实抓
  `body=2 0801` 但服务端仅通用空回 3699（`unlockedTimes` 不变，免费继承未闭环 ⚠️）；雕纹结束不清
  `currentCurve`（官方二次开雕/继承流程未验证）；
- `totalEffect` 汇总已激活节点属性，`attrGroup` 同步供 552/雕纹属性行/重置使用。
"""
from __future__ import annotations

import random
from typing import Any

import equip_arms
import proto

_CURVE_CONFIG: dict[str, Any] | None = None


def load_curve_config() -> dict[str, Any]:
    global _CURVE_CONFIG
    if _CURVE_CONFIG is None:
        import json
        import os

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arms_curve.json")
        with open(path, encoding="utf-8") as f:
            _CURVE_CONFIG = json.load(f)
    return _CURVE_CONFIG


def _fail(reason: str, **extra: Any) -> dict[str, Any]:
    out = {"ok": False, "error": reason, "body": b""}
    out.update(extra)
    return out


def arm_quality(conf_id: int) -> int:
    conf = equip_arms.load_inherit_config().get(str(int(conf_id)))
    if isinstance(conf, dict):
        return int(conf.get("quality", 0) or 0)
    return 0


def _cost_items_for(cfg: dict[str, Any], quality: int, curve_times: int) -> list[dict[str, int]]:
    row = str(cfg.get("costRowByQuality", {}).get(str(quality), "4"))
    steps = cfg.get("costs", {}).get(row) or []
    idx = max(0, min(int(curve_times), 8))
    entry = None
    for st in steps:
        if int(st.get("step", -1)) == idx:
            entry = st
            break
    if entry is None and steps:
        entry = steps[min(idx, len(steps) - 1)]
    return list((entry or {}).get("items") or [])


def _map_points(cfg: dict[str, Any], map_id: int) -> list[dict[str, Any]]:
    return list((cfg.get("points", {}).get(str(int(map_id))) or []))


def _last_active(active: set[int], points: list[dict[str, Any]]) -> int:
    """客户端 `lastActivePointId` = 已激活节点中最大 pointId；无激活节点时为起点（col=1）。

    实机反汇编 `Menu_EquipageCarve.RefreshCarveMap`（r176mem）：遍历 state==1 的 pointState，
    `if self.lastActivePointId < point.pointId then self.lastActivePointId = point.pointId`。
    `OnClickCarveNode` 本地校验 `lastActivePointId ∈ point.prePoint` → prePoint 是“任一前置”
    （多条路径汇入同一节点），不是“全部前置”；服务端按同规则校验。
    """
    if active:
        return max(active)
    starts = [int(pt.get("pointId", 0) or 0) for pt in points if int(pt.get("kind", 0) or 0) == 0]
    return max(starts) if starts else 0


# Round 177（D16 雕纹）：雕纹属性行的 4 个槽位 → attId 偏移（与 `_point_effect` 的 attrBits 1..4 对应）：
# 1 武力攻击(101)、2 谋略攻击(102)、3 武力防御(201)、4 谋略防御(301)；attId = 品质组 q*10000 + 偏移。
_ATTR_SLOTS: list[tuple[int, int]] = [(1, 101), (2, 102), (3, 201), (4, 301)]


def attr_group_for(quality: int) -> list[dict[str, int]]:
    """装备雕纹属性组：`proto_HeroArms.attrGroup(6)` 条目 `{attGroupId, attId}`（4 行）。

    实机根因（R177）：Menu_EquipageCarve.InitUIWithParam 调 `InitCarveArrts(equipData.attrGroup)`，
    逐条建属性行 `self.carveItemCtrl[attId]` 与 `carveResultData.curattrs[attId]`；缺 attrGroup 时
    两个表为空 → 激活节点后 `RefreshTotalEffect` 报 `Menu_EquipageCarve.lua:442 itemCtrlData nil`，
    点击回调 `AddAttrs` 报 `:453`。因此 StartCurve 时同步写入 4 个属性槽（attGroupId 1..4）。
    """
    q = max(1, min(int(quality or 1), 4))
    return [{"attGroupId": g, "attId": q * 10000 + off} for g, off in _ATTR_SLOTS]


def start_curve(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3649 StartCurve_C2S {1: armId} → 3650 {2: mapId}（+552）。"""
    cfg = load_curve_config()
    arms_id = int(proto.first_varint(fields, 1, 0) or 0)
    arm = equip_arms._arm_by_uid(p, arms_id)
    if arm is None:
        return _fail("ARM_NOT_FOUND", arms_id=arms_id)
    conf_id = int(arm.get("confId", 0) or 0)
    quality = arm_quality(conf_id)
    ci = arm.get("curveInfo") if isinstance(arm.get("curveInfo"), dict) else {}
    cur = ci.get("currentCurve") if isinstance(ci.get("currentCurve"), dict) else {}
    if int(cur.get("mapId", 0) or 0) > 0:
        return _fail("CURVE_IN_PROGRESS", arms_id=arms_id, map_id=int(cur.get("mapId", 0) or 0))
    curve_times = int(ci.get("curveTimes", 0) or 0)
    cost_list = _cost_items_for(cfg, quality, curve_times)
    items = getattr(p, "items", None)
    cost: dict[int, int] = {}
    for it in cost_list:
        iid = int(it.get("itemId", 0) or 0)
        num = int(it.get("num", 0) or 0)
        if iid > 0 and num > 0:
            cost[iid] = cost.get(iid, 0) + num
    if cost and not isinstance(items, dict):
        return _fail("NO_ITEM_BAG")
    for iid, num in cost.items():
        have = int((items or {}).get(str(iid), 0) or 0)
        if have < num:
            return _fail("ITEM_NOT_ENOUGH", item_id=iid, need=num, have=have, cost=cost)
    # 扣材料
    for iid, num in cost.items():
        left = int(items.get(str(iid), 0) or 0) - num
        if left > 0:
            items[str(iid)] = left
        else:
            items.pop(str(iid), None)
    # 选图 + 初始节点
    maps = list(cfg.get("randomMaps") or [])
    map_id = int(random.choice(maps)) if maps else 1
    points = _map_points(cfg, map_id)
    start_pt = None
    for pt in points:
        if int(pt.get("col", 0) or 0) == 1:
            start_pt = int(pt.get("pointId", 0) or 0)
            break
    if start_pt is None and points:
        start_pt = int(points[0].get("pointId", 0) or 0)
    grant = random.randint(13, 20)
    max_pen = 20
    # 关键（R177 根因）：RefreshCarveMap 第三轮遍历 `currentCurve.pointState`，把每个条目传给
    # Pan_EquipageCarveItem:SetNetData/SetEndAttrData 以初始化 `self.attr`（取条目 effect 首项）；
    # 之后激活节点时 SetStates(true) 才能渲染。若 pointState 只含起点/空，第三轮不覆盖 Common 节点，
    # self.attr 永远 nil → 点节点/552 刷新报 `Pan_EquipageCarveItem.lua:78 attr nil`。
    # 因此 StartCurve 即写入地图**全部节点**：state=0（未激活）+ 预计算 effect；激活时置 state=1。
    point_state: list[dict[str, Any]] = []
    for pt in points:
        pid = int(pt.get("pointId", 0) or 0)
        if pid > 0:
            point_state.append(
                {
                    "pointId": pid,
                    "state": 0,
                    "succAddition": 0,
                    "effect": _point_effect(cfg, pt, quality),
                }
            )
    old_total = ci.get("totalEffect") if isinstance(ci.get("totalEffect"), dict) else {}
    old_attrs = list(old_total.get("attrs") or [])
    old_costs = list(ci.get("totalCurveCosts") or [])
    for iid, num in cost.items():
        found = False
        for g in old_costs:
            if int(g.get("itemId", 0) or 0) == iid:
                g["num"] = int(g.get("num", 0) or 0) + num
                found = True
                break
        if not found:
            old_costs.append({"itemId": iid, "num": num})
    new_ci = {
        "curveTimes": curve_times + 1,
        "unlockedTimes": int(ci.get("unlockedTimes", 0) or 0),
        "currentCurve": {
            "mapId": map_id,
            "penNum": grant,
            "maxPenNum": max_pen,
            "pointState": point_state,
            "effect": {"attrs": []},
        },
        "totalEffect": {"curveIdx": 0, "attrs": old_attrs},
        "effects": list(ci.get("effects") or []),
        "totalCurveCosts": old_costs,
    }
    arm["curveInfo"] = new_ci
    # 属性组（4 行属性槽）与 curveInfo 同步写入，供 552 attrGroup(6) 下发及雕纹/重置 UI 使用。
    arm["attrGroup"] = attr_group_for(quality)
    return {
        "ok": True,
        "error": "",
        "body": proto.vint(2, map_id),
        "arms_id": arms_id,
        "confId": conf_id,
        "quality": quality,
        "map_id": map_id,
        "curve_times": curve_times + 1,
        "cost": cost,
        "pen_num": grant,
        "max_pen_num": max_pen,
        "start_point": start_pt,
    }


def curve_point(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3653 CurvePoint_C2S {1: armId, 2: pointId} → 3654 {1: success, 2: curveEnd}（+552）。"""
    cfg = load_curve_config()
    arms_id = int(proto.first_varint(fields, 1, 0) or 0)
    point_id = int(proto.first_varint(fields, 2, 0) or 0)
    arm = equip_arms._arm_by_uid(p, arms_id)
    if arm is None:
        return _fail("ARM_NOT_FOUND", arms_id=arms_id)
    ci = arm.get("curveInfo") if isinstance(arm.get("curveInfo"), dict) else {}
    cur = ci.get("currentCurve") if isinstance(ci.get("currentCurve"), dict) else {}
    map_id = int(cur.get("mapId", 0) or 0)
    if map_id <= 0:
        return _fail("NO_CURVE", arms_id=arms_id)
    points = _map_points(cfg, map_id)
    by_id = {int(pt.get("pointId", 0) or 0): pt for pt in points}
    if point_id not in by_id:
        return _fail("POINT_NOT_FOUND", arms_id=arms_id, pointId=point_id, mapId=map_id)
    states = cur.get("pointState") if isinstance(cur.get("pointState"), list) else []
    active = {
        int(s.get("pointId", 0) or 0)
        for s in states
        if isinstance(s, dict) and int(s.get("state", 0) or 0) == 1
    }
    last_active = _last_active(active, points)
    if point_id in active:
        return _fail("POINT_ALREADY_ACTIVE", arms_id=arms_id, pointId=point_id)
    pt = by_id[point_id]
    pre = [int(x) for x in (pt.get("pre") or [])]
    # 实机：客户端只允许点击“前置列表包含 lastActivePointId”的节点（任一前置即可）。
    if pre and last_active not in pre:
        return _fail(
            "POINT_LOCKED",
            arms_id=arms_id,
            pointId=point_id,
            pre=pre,
            active=sorted(active),
            last_active=last_active,
        )
    pen = int(cur.get("penNum", 0) or 0)
    if pen <= 0:
        return _fail("NO_PEN", arms_id=arms_id, pointId=point_id)
    # 成功激活：penNum-1；写入 pointState（state=1 已激活）
    cur["penNum"] = pen - 1
    # state=1 为客户端激活态（实测 state=1：节点/后续概率 100%/60% 正确点亮；state=2 无激活表现）。
    states = [s for s in states if isinstance(s, dict)]
    found = False
    for s in states:
        if int(s.get("pointId", 0) or 0) == int(point_id):
            s["state"] = 1
            found = True
            break
    if not found:
        states.append(
            {
                "pointId": int(point_id),
                "state": 1,
                "succAddition": 0,
                "effect": _point_effect(cfg, pt, arm_quality(int(arm.get("confId", 0) or 0))),
            }
        )
    cur["pointState"] = states
    active_now = {int(s.get("pointId", 0) or 0) for s in states if int(s.get("state", 0) or 0) == 1}
    cur_effect = [
        a for s in states if int(s.get("state", 0) or 0) == 1 for a in (s.get("effect") or [])
    ]
    cur["effect"] = {"attrs": cur_effect}
    ci["currentCurve"] = cur
    # 汇总 totalEffect
    totals: dict[int, float] = {}
    for a in cur_effect:
        aid = int(a.get("attId", 0) or 0)
        totals[aid] = float(totals.get(aid, 0.0) or 0.0) + float(a.get("attVal", 0.0) or 0.0)
    ci["totalEffect"] = {
        "curveIdx": 0,
        "attrs": [{"attId": k, "attVal": round(v, 6)} for k, v in sorted(totals.items())],
    }
    arm["curveInfo"] = ci
    if not isinstance(arm.get("attrGroup"), list) or not arm.get("attrGroup"):
        arm["attrGroup"] = attr_group_for(arm_quality(int(arm.get("confId", 0) or 0)))
    # 是否结束：到达终点节点，或无可用后继/无刀
    end = int(pt.get("kind", 0) or 0) == 2
    if not end:
        last_now = _last_active(active_now, points)
        nexts = [
            int(q.get("pointId", 0) or 0)
            for q in points
            if int(q.get("pointId", 0) or 0) not in active_now
            and int(q.get("kind", 0) or 0) != 0
            and last_now in [int(x) for x in (q.get("pre") or [])]
        ]
        if not nexts or cur["penNum"] <= 0:
            end = True
    return {
        "ok": True,
        "error": "",
        "success": True,
        "curve_end": bool(end),
        "arms_id": arms_id,
        "confId": int(arm.get("confId", 0) or 0),
        "map_id": map_id,
        "point_id": point_id,
        "pen_num": cur["penNum"],
        "max_pen_num": int(cur.get("maxPenNum", 0) or 0),
        "active": sorted(active_now),
        "total_attrs": ci["totalEffect"]["attrs"],
    }


def _point_effect(cfg: dict[str, Any], pt: dict[str, Any], quality: int) -> list[dict[str, Any]]:
    """节点激活属性（自建简化 ⚠️）：节点 attrBits 槽位 1..5 → 属性 id（q*10000 + 101/102/201/301/401，
    q=武器品质 1..4 对应属性组 1..4）；数值取 `ArmCurvePointAttrConfData[attId]` 档位（列 col 1..9 →
    档位 min(col-1, len-1)）。attVal 为小数（客户端显示 ×100%）。"""
    out: list[dict[str, Any]] = []
    bits = [int(b) for b in (pt.get("attrBits") or [])]
    offsets = {1: 101, 2: 102, 3: 201, 4: 301, 5: 401}
    q = max(1, min(int(quality or 1), 4))
    for b in bits:
        off = offsets.get(int(b))
        if off is None:
            continue
        att_id = q * 10000 + off
        pa = cfg.get("pointAttrs", {}).get(str(att_id)) or []
        if not pa:
            continue
        level = max(0, min(int(pt.get("col", 1) or 1) - 1, len(pa) - 1))
        val = float(pa[level].get("val", 0.0) or 0.0)
        if val:
            out.append({"attId": att_id, "attVal": round(val, 6)})
    return out
