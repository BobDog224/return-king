# -*- coding: utf-8 -*-
"""Round 159（D16）：英雄装备穿戴 EquipArms（3620 → 3621）服务端实现 + 552 联动。

背景与实机抓包（R159）
-----------------------
- 入口（R159 更正 R150 的“英雄页无装备槽”误判）：英雄页 `Menu_HeroListN` 的「尚无天赋」横幅
  右侧两格 = **装备槽（剑形 +，30 级解锁）** 与 **坐骑槽（马形 +，25 级解锁）**；
  选中 30 级英雄（曹操 18）点装备槽 → `Menu_Equipage`（英雄上下文）→ 右下出现 **「详情」+「装配」**。
- 实抓（18:04:01）：点「装配」→ `CSHeader type=3620 EquipArms_C2S body=10020812`
  = `{1: heroId=18(曹操), 2: uniqueId=2(百里剑)}`（`teamType`/`heroIndex` 未传）。
- 实抓（R160，18:14:11）：已装备时按钮变「卸下」→ 同样发 3620 `body=10000812`
  = `{1: heroId=18, 2: uniqueId=0}` → **uniqueId=0 表示卸下**；服务端清 `equippedHeroId`/`lastEquipArmId`。
- 协议（`analysis/apk_net_pb/cs_hero_arms.pb`）：
  - `EquipArms_C2S_Msg {1: int32 heroId, 2: int64 uniqueId, 3: enum RaidPresetTeamType teamType, 4: int32 heroIndex}`
  - `EquipArms_S2C_Msg` 无字段（空 ack + errorCode）→ 3621。
- 客户端读取链路（R159 从运行内存导出 Lua 常量/反汇编核实）：
  - `Weapon.Data.GetHeroEquipWeapon(heroId)` → `hero.Data.GetHeroDataById(heroId)` →
    `GetEquipDataByUId(lastEquipArmId)` → `.confId`（WeaponDataCtrl.lua L225-229）→
    `proto_Hero.lastEquipArmId(74)` 决定英雄页装备槽展示。
  - `Menu_HeroListN` 读 `armsUniqueId`（proto_Hero 68）刷新模型/装备显示。
  - `WeaponDataCtrl` 默认路径 `GetUserAllWeaponsData()` 遍历 `userAttr.heroArmsInfo.arms[]`，
    按 `equippedHeroId` 归属 → `proto_HeroArms.equippedHeroId(3)`。
  - 因此穿戴成功后三处同步：`hero_arms[uid].equippedHeroId = heroId`、`hero.lastEquipArmId`，
    552 重新下发 `heroArmsInfo(190)` + `heroInfo`（hero 48/68/74）。

规则（自建 ⚠️，官方配置 AOEPBIN 未还原）
-----------------------------------------
- 解锁等级：官方文本 `Menu_EquipageIronShop_TipsContent`：“当英雄达到 30 级时，即可装配一件装备”；
  `Hero_Weapon_Lock_Tip`：“英雄{0}级时解锁装备系统” → 自建 `EQUIP_UNLOCK_LEVEL = 30`。
- 每名英雄同时只能装配一件装备（同上文本）：给已装配装备的英雄再装新装备 → 旧装备自动卸下
  （equippedHeroId 清 0）；装备若在别的英雄身上 → 直接改绑（客户端 `EquipmentPut_Replace`
  “该装备由{0}装配中，是否卸下并装配给{1}？”已做二次确认）。
- `teamType`/`heroIndex`：仅记录在日志/返回值（RPTT_None=0 为英雄页直接装配）；不参与归属。
- 失败返回 errorCode=1 + 具体原因（不修改存档）。
"""
from __future__ import annotations

from typing import Any

import proto

#: 装备系统解锁等级（自建 ⚠️，官方文本 30 级）
EQUIP_UNLOCK_LEVEL = 30


def _hero_by_id(p: Any, hero_id: int) -> dict[str, Any] | None:
    for h in getattr(p, "heroes", None) or []:
        if isinstance(h, dict) and int(h.get("id", 0) or 0) == int(hero_id):
            return h
    return None


def _arm_by_uid(p: Any, uid: int) -> dict[str, Any] | None:
    for a in getattr(p, "hero_arms", None) or []:
        if isinstance(a, dict) and int(a.get("uniqueId", 0) or 0) == int(uid):
            return a
    return None


def _fail(reason: str, **extra: Any) -> dict[str, Any]:
    out = {"ok": False, "error": reason, "body": b""}
    out.update(extra)
    return out


def equip(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3620 EquipArms_C2S。返回 info dict（ok/error/body 等），成功时已改 player。"""
    hero_id = int(proto.first_varint(fields, 1, 0) or 0)
    uid = int(proto.first_varint(fields, 2, 0) or 0)
    team_type = int(proto.first_varint(fields, 3, 0) or 0)
    hero_index = int(proto.first_varint(fields, 4, 0) or 0)
    base = {"hero_id": hero_id, "unique_id": uid, "team_type": team_type, "hero_index": hero_index}

    h = _hero_by_id(p, hero_id)
    if h is None:
        return _fail("HERO_NOT_FOUND", **base)
    lv = int(h.get("level", 1) or 1)
    if lv < EQUIP_UNLOCK_LEVEL:
        return _fail("HERO_LEVEL_LOCKED", level=lv, **base)

    arms = getattr(p, "hero_arms", None) or []
    # Round 160：卸下 —— 客户端「卸下」按钮同样发 3620，实抓 `10000812` = {1:heroId=18, 2:uniqueId=0}。
    # uniqueId=0 表示卸下该英雄当前装备（清 equippedHeroId / lastEquipArmId，回 3621 + 552）。
    if uid == 0:
        removed = 0
        for a in arms:
            if isinstance(a, dict) and int(a.get("equippedHeroId", 0) or 0) == hero_id:
                a["equippedHeroId"] = 0
                removed += 1
        h.pop("last_equip_arm_id", None)
        return {
            "ok": True,
            "error": "",
            "body": b"",
            "confId": 0,
            "level": lv,
            "prev_arm_uid": 0,
            "prev_hero_id": 0,
            "removed": removed,
            "unequip": True,
            **base,
        }
    arm = _arm_by_uid(p, uid)
    if arm is None:
        return _fail("ARM_NOT_FOUND", **base)
    # 1) 该英雄原有装备自动卸下（每名英雄仅一件）
    prev_arm_uid = 0
    for a in arms:
        if not isinstance(a, dict):
            continue
        auid = int(a.get("uniqueId", 0) or 0)
        if auid == uid:
            continue
        if int(a.get("equippedHeroId", 0) or 0) == hero_id:
            a["equippedHeroId"] = 0
            prev_arm_uid = auid
    # 2) 目标装备若在别的英雄身上 → 改绑（EquipmentPut_Replace 客户端已确认）
    prev_hero_id = int(arm.get("equippedHeroId", 0) or 0)
    if prev_hero_id and prev_hero_id != hero_id:
        ph = _hero_by_id(p, prev_hero_id)
        if isinstance(ph, dict):
            if int(ph.get("last_equip_arm_id", 0) or 0) == uid:
                ph.pop("last_equip_arm_id", None)
    arm["equippedHeroId"] = hero_id
    h["last_equip_arm_id"] = uid
    return {
        "ok": True,
        "error": "",
        "body": b"",
        "confId": int(arm.get("confId", 0) or 0),
        "level": lv,
        "prev_arm_uid": prev_arm_uid,
        "prev_hero_id": prev_hero_id,
        "removed": 0,
        "unequip": False,
        **base,
    }


def unequip(p: Any, hero_id: int) -> dict[str, Any]:
    """卸下英雄当前装备（服务端辅助；客户端 UI 走 3620/其它入口，R159 未实抓卸下请求）。"""
    hero_id = int(hero_id or 0)
    h = _hero_by_id(p, hero_id)
    if h is None:
        return _fail("HERO_NOT_FOUND", hero_id=hero_id)
    arms = getattr(p, "hero_arms", None) or []
    removed = 0
    for a in arms:
        if not isinstance(a, dict):
            continue
        if int(a.get("equippedHeroId", 0) or 0) == hero_id:
            a["equippedHeroId"] = 0
            removed += 1
    h.pop("last_equip_arm_id", None)
    return {"ok": True, "error": "", "body": b"", "hero_id": hero_id, "removed": removed}


def _item_array(mapping: dict[int, int]) -> bytes:
    """ItemArray {1: repeated ItemInfo{1:itemId, 2:itemNum}}。"""
    out = bytearray()
    for iid, num in mapping.items():
        if int(iid) > 0 and int(num) > 0:
            out += proto.message(1, proto.vint(1, int(iid)) + proto.vint(2, int(num)))
    return bytes(out)


def reset_arm(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3659 ResetArms_C2S（R161 实抓 `0802` = {1: armsId=2}）→ 3660。

    客户端：装备详情左下重置图标 → PopupBox_EquipageResetRight（按 refiningInfo/curveInfo/stoneInfo
    显示“培养消耗”）→「重置」→ 确认弹窗 → 3659；成功弹 PopupBox_EquipageResetSucc（显示返还道具）。
    自建规则 ⚠️（官方返还公式在 AOEPBIN/配置未完全还原）：
      - itemRetRefining = refiningInfo.usingCoreInfo[].coreItemInfo[]（精炼已消耗，原样返还）
      - itemRet = curveInfo.totalCurveCosts[]（雕纹材料返还；符文石仅卸下）
      - 重置后清空 refiningInfo / curveInfo / attrGroup / stoneInfo；返还道具加回背包 p.items
      - 冷却/次数（赛季前 2 次免费等）未实现；不校验冷却。
    """
    arms_id = int(proto.first_varint(fields, 1, 0) or 0)
    arm = _arm_by_uid(p, arms_id)
    if arm is None:
        return _fail("ARM_NOT_FOUND", arms_id=arms_id)
    ret_general: dict[int, int] = {}
    ret_refining: dict[int, int] = {}

    def _add(book: dict[int, int], iid: int, num: int) -> None:
        if iid > 0 and num > 0:
            book[iid] = book.get(iid, 0) + num

    ri = arm.get("refiningInfo") if isinstance(arm.get("refiningInfo"), dict) else {}
    for u in ri.get("usingCoreInfo") or []:
        if not isinstance(u, dict):
            continue
        for c in u.get("coreItemInfo") or []:
            if isinstance(c, dict):
                _add(ret_refining, int(c.get("itemId", 0) or 0), int(c.get("num", 0) or 0))
    ci = arm.get("curveInfo") if isinstance(arm.get("curveInfo"), dict) else {}
    for g in ci.get("totalCurveCosts") or []:
        if isinstance(g, dict):
            _add(ret_general, int(g.get("itemId", 0) or 0), int(g.get("num", 0) or 0))

    for key in ("refiningInfo", "curveInfo", "attrGroup", "stoneInfo"):
        arm.pop(key, None)
    # 返还道具入背包（p.items 为目标 id 计数）
    items = getattr(p, "items", None)
    if isinstance(items, dict):
        for iid, num in list(ret_general.items()) + list(ret_refining.items()):
            items[iid] = int(items.get(iid, 0) or 0) + num
    body = b""
    if ret_general:
        body += proto.message(1, _item_array(ret_general))
    if ret_refining:
        body += proto.message(2, _item_array(ret_refining))
    return {
        "ok": True,
        "error": "",
        "body": body,
        "arms_id": arms_id,
        "confId": int(arm.get("confId", 0) or 0),
        "itemRet": ret_general,
        "itemRetRefining": ret_refining,
    }


# ---------------------------------------------------------------------------
# Round 170（D16）：装备碎片分解 DecomposeArms（3618 → 3619）
# ---------------------------------------------------------------------------
#: 装备碎片 itemId → 品质（ItemConfData type=196 `IT_HeroArmsCore`，61 项 q3/q4/q5；
#: f5=对应装备 confId 200xxx；名称“<装备名>碎片”，描述“重复获取装备<X>时，将转化为<X>碎片，
#: 可用于装备精炼”）。背包「装备碎片」页签 = 这些 itemId 的普通道具（p.items）。
FRAGMENT_QUALITY: dict[int, int] = {
    211000: 3, 211001: 3, 211002: 3, 211003: 3, 211004: 4, 211005: 4,
    211006: 4, 211007: 4, 211008: 4, 211009: 4, 211010: 4, 211011: 4,
    211012: 4, 211013: 4, 211014: 4, 211015: 4, 211016: 5, 211017: 5,
    211018: 5, 211019: 5, 211020: 5, 211021: 5, 211022: 5, 211050: 5,
    211051: 5, 211052: 5, 211053: 5, 211054: 5, 211055: 5, 211056: 5,
    211057: 5, 211058: 5, 211059: 5, 211060: 5, 211061: 5, 211062: 5,
    211063: 5, 211064: 5, 211065: 5, 211066: 5, 211067: 5, 211068: 5,
    211073: 5, 211074: 5, 211075: 5, 211076: 5, 211077: 5, 211078: 5,
    211079: 5, 211080: 5, 211081: 5, 211082: 5, 211083: 5, 211084: 5,
    211085: 5, 211086: 5, 211087: 5, 211969: 5, 211970: 5, 211971: 5,
    211972: 5,
}
#: 分解装备碎片返还（TextClient `Equip_CoreItem_DecomposeRule`：
#: 稀有(蓝/q3)装备碎片→1 熔火石；史诗(紫/q4)→2 熔火石；传说/专属传说(q5)→20 熔火石+20 乌金陨铁）。
#: 熔火石=25034、乌金陨铁=25035（ItemConfData type=83）。
FRAGMENT_DECOMPOSE_REWARD: dict[int, dict[int, int]] = {
    3: {25034: 1},
    4: {25034: 2},
    5: {25034: 20, 25035: 20},
}
FRAGMENT_DECOMPOSE_RULE_KEY = "Equip_CoreItem_DecomposeRule"


def decompose_arms(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3618 DecomposeArms_C2S → 3619 DecomposeArms_S2C。

    实抓（R170，19:46:33 装备碎片分解弹窗→分解）：`body=10 0a080a06100308b8f00c`
      = `{1: coreItem ItemArray{items:[{1:itemId=211000(竹节弓碎片), 2:itemNum=3}]}}`
    客户端：背包→装备碎片页签→「分解」→ `PopupBox_EquipageRefineResolve`（左侧装备碎片背包，
    按品质筛选/全部放入 → 待分解 → 预计获得材料）→「分解」→ 3618；
    服务端按 `Equip_CoreItem_DecomposeRule` 扣除碎片并返还熔火石/乌金陨铁入包 → 3619
    `{1: itemRet ItemArray}`（返还道具）+ 552（道具变化）。

    自建/边界 ⚠️：不校验道具锁定状态（本服无锁定模型）；不处理命定/专属额外规则（按品质同表）；
    `itemRet` 不含 time 字段（与 `_item_array` 同 reset 口径）。
    """
    raw = proto.first_bytes(fields, 1)
    if not raw:
        return _fail("EMPTY_CORE_ITEM")
    inner = proto.as_dict(raw)
    requested: dict[int, int] = {}
    for entry in inner.get(1, []):
        try:
            d = proto.as_dict(entry)
        except Exception:
            return _fail("BAD_CORE_ITEM")
        iid = int(proto.first_varint(d, 1, 0) or 0)
        num = int(proto.first_varint(d, 2, 0) or 0)
        if iid <= 0 or num <= 0:
            return _fail("BAD_CORE_ITEM")
        requested[iid] = requested.get(iid, 0) + num
    if not requested:
        return _fail("EMPTY_CORE_ITEM")
    items = getattr(p, "items", None)
    if not isinstance(items, dict):
        return _fail("NO_ITEM_BAG")
    # 全部校验通过后再扣减（避免部分生效）
    for iid, num in requested.items():
        if iid not in FRAGMENT_QUALITY:
            return _fail("NOT_FRAGMENT", item_id=iid)
        have = int(items.get(str(iid), 0) or 0)
        if have < num:
            return _fail("ITEM_NOT_ENOUGH", item_id=iid, need=num, have=have)
    ret: dict[int, int] = {}
    for iid, num in requested.items():
        reward = FRAGMENT_DECOMPOSE_REWARD.get(FRAGMENT_QUALITY[int(iid)], {})
        for rid, rn in reward.items():
            ret[int(rid)] = ret.get(int(rid), 0) + int(rn) * int(num)
    for iid, num in requested.items():
        left = int(items.get(str(iid), 0) or 0) - num
        if left > 0:
            items[str(iid)] = left
        else:
            items.pop(str(iid), None)
    for rid, rn in ret.items():
        if rn > 0:
            items[str(rid)] = int(items.get(str(rid), 0) or 0) + rn
    body = proto.message(1, _item_array(ret))
    return {
        "ok": True,
        "error": "",
        "body": body,
        "consume": requested,
        "ret": ret,
    }
