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
            # 与 player_data 口径一致：p.items 键为 str（R173 修正此前写入 int 键导致同会话内
            # 按 str 读取归还道具为 0 的问题；重载后 JSON 会统一成 str）。
            items[str(iid)] = int(items.get(str(iid), 0) or 0) + num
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


# ---------------------------------------------------------------------------
# Round 173（D16）：装备精炼 Refining（3674 → 3675 + 552）
# ---------------------------------------------------------------------------
#: 精炼节点配置（analysis/r173_build_refining_config.py 由官方 ArmsRefiningConfig.pbin
#: 生成，59 把武器；节点字段：nodeId/kind/tier/index/name/desc/prev/attrId/costType/costNum/stage）。
#: 每把武器一条线性节点链（prev=0 起，如百里剑 200050：101 寻常一 → 102 寻常二 → 201 初锻 →
#: 301 初锻一 → 302 初锻二 → 401 定型 → 501 定型一 → 502 定型二 → 601 砺锋 → 701/702 →
#: 801 赋灵 → 901/902 → 1001 神兵，共 15 个节点）。
_REFINING_CONFIG: dict[str, Any] | None = None
_FRAGMENT_ARM_QUALITY: dict[int, int] | None = None
#: costType=2（同品阶）可用碎片池：武器品质（HeroArmsConf f2：1 稀有/2 史诗/3 传说/4 专属传说/
#: 5 命定）→ 可接受的碎片所属武器品质集合。依据客户端 `WeaponDataCtrl.GetRefineMaterialByQuality`
#: 反汇编（R173 调研）：q1→{1}、q2→{2}、q3→{3}、q4 专属传说（未解锁特性 NFUE_HeroArmsQualityChange）
#: →{3,4}（已解锁→{3,4,5}）、q5 命定（未解锁→无可选材料；已解锁→{3,5}）。特性解锁状态自建为“未解锁”⚠️。
REFINING_SAME_LEVEL_POOL: dict[int, frozenset[int]] = {
    1: frozenset({1}),
    2: frozenset({2}),
    3: frozenset({3}),
    4: frozenset({3, 4}),
    5: frozenset(),
}


def _fragment_arm_quality() -> dict[int, int]:
    """装备碎片 itemId → 所属武器品质（HeroArmsConf f2），用于 costType=2 同品阶池校验。"""
    global _FRAGMENT_ARM_QUALITY
    if _FRAGMENT_ARM_QUALITY is None:
        _FRAGMENT_ARM_QUALITY = {
            int(v.get("refineGroup", 0) or 0): int(v.get("quality", 0) or 0)
            for v in load_refining_config().values()
            if isinstance(v, dict) and int(v.get("refineGroup", 0) or 0) > 0
        }
    return _FRAGMENT_ARM_QUALITY


def load_refining_config() -> dict[str, Any]:
    global _REFINING_CONFIG
    if _REFINING_CONFIG is None:
        import json
        import os

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arms_refining.json")
        with open(path, encoding="utf-8") as f:
            _REFINING_CONFIG = json.load(f)
    return _REFINING_CONFIG


def refining(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3674 Refining_C2S → 3675（空 ack）+ 552。

    实抓（R173，21:03:08 精炼页→寻常一→选择百里剑碎片×1→「精炼」）：
      `body=10 08011206100108eaf00c`
      = `{1: armsId=1, 2: coreItem repeated ItemInfo [{1: itemId=211050, 2: num=1}]}`。
    客户端：装备详情「精炼」→ Menu_EquipageRefine（节点图）→ 点节点 → 「精炼」→
    PopupBox_EquipageRefineWeapon（装备碎片背包/精炼消耗 0/N/一键放入）→ 选择碎片 →「精炼」→
    3674 → 3675 ack → 「精炼成功」界面 → 552 刷新 refiningInfo（详情页精炼阶段名/节点点亮）。

    规则（官方 ArmsRefiningConfig + 实机 UI 文案；无法还原处标 ⚠️）：
      - 每次精炼解锁当前 `curNodeId` 的后继节点（`prev == curNodeId`，线性链，不可跳级）→
        `curNodeId` 前移，`unlockedNodeId` 追加，`usingCoreInfo` 追加本节点消耗的碎片明细
        （3659 重置返还依据，见 reset_arm）；最后节点「神兵」后 `isFullRefining=True`。
      - `costType=1`（Self）：TextClient `EquipRefine_NeedSelfCoreItem`“消耗同名装备碎片”，
        只接受本武器对应碎片（HeroArmsConf f22 refineGroup，如百里剑 200050 → 211050），共 costNum 个。
      - `costType=2`（Rank）：TextClient `EquipRefine_NeedSameLevelCoreItem_Rank_0X`“消耗同品阶装备碎片”。
        依据 `WeaponDataCtrl.GetRefineMaterialByQuality`：按武器品质（HeroArmsConf f2：1 稀有/2 史诗/
        3 传说/4 专属传说/5 命定）决定可用碎片池（`REFINING_SAME_LEVEL_POOL`）：q1→{1}、q2→{2}、
        q3→{3}、q4（未解锁特性）→{3,4}，如百里剑 q4（专属传说）可用武器品质 3/4 的碎片（实机弹窗
        列出 6 件 q4 武器碎片）；q5 命定（未解锁特性）→ 无可选材料（自建为未解锁 ⚠️）。共 costNum 个，
        可混搭多种碎片。
      - 节点属性数值（attrId 2999015 / 2000501…）所在战斗属性表为 AOEPBIN 未还原：服务端仅记录
        refiningInfo（客户端据配置显示“英雄全属性 +N”/专属效果文案），未自建英雄属性加成 ⚠️。
      - 校验顺序：装备存在 → 配置存在 → 节点未满 → 材料列表非空/合法 → 数量与类型/品质 →
        背包库存；全部通过后才扣减，失败不修改存档。
    """
    arms_id = int(proto.first_varint(fields, 1, 0) or 0)
    arm = _arm_by_uid(p, arms_id)
    if arm is None:
        return _fail("ARM_NOT_FOUND", arms_id=arms_id)
    cid = int(arm.get("confId", 0) or 0)
    conf = load_refining_config().get(str(cid))
    if not isinstance(conf, dict) or not conf.get("nodes"):
        return _fail("NO_REFINING_CONFIG", arms_id=arms_id, confId=cid)
    nodes = conf["nodes"]
    ri = arm.get("refiningInfo") if isinstance(arm.get("refiningInfo"), dict) else {}
    cur = int(ri.get("curNodeId", 0) or 0)
    unlocked: list[int] = []
    for x in ri.get("unlockedNodeId") or []:
        try:
            n = int(x)
        except Exception:
            continue
        if n > 0:
            unlocked.append(n)
    using: list[dict[str, Any]] = [
        u for u in (ri.get("usingCoreInfo") or []) if isinstance(u, dict)
    ]
    next_node = None
    for n in nodes:
        if int(n.get("prev", 0) or 0) == cur and int(n.get("nodeId", 0) or 0) not in unlocked:
            next_node = n
            break
    if next_node is None:
        return _fail("REFINING_FULL", arms_id=arms_id, confId=cid, curNodeId=cur)
    node_id = int(next_node.get("nodeId", 0) or 0)
    node_name = str(next_node.get("name", "") or "")
    cost_type = int(next_node.get("costType", 0) or 0)
    cost_num = int(next_node.get("costNum", 0) or 0)
    if node_id <= 0 or cost_num <= 0 or cost_type not in (1, 2):
        return _fail("BAD_REFINING_CONFIG", arms_id=arms_id, confId=cid, nodeId=node_id)
    # 解析 coreItem repeated ItemInfo{1:itemId, 2:num}
    requested: dict[int, int] = {}
    for raw in fields.get(2) or []:
        if not isinstance(raw, (bytes, bytearray)):
            continue
        try:
            d = proto.as_dict(bytes(raw))
        except Exception:
            return _fail("BAD_CORE_ITEM")
        iid = int(proto.first_varint(d, 1, 0) or 0)
        num = int(proto.first_varint(d, 2, 0) or 0)
        if iid <= 0 or num <= 0:
            return _fail("BAD_CORE_ITEM")
        requested[iid] = requested.get(iid, 0) + num
    if not requested:
        return _fail("EMPTY_CORE_ITEM", arms_id=arms_id, nodeId=node_id)
    items = getattr(p, "items", None)
    if not isinstance(items, dict):
        return _fail("NO_ITEM_BAG")
    arm_q = int(conf.get("quality", 0) or 0)
    pool = REFINING_SAME_LEVEL_POOL.get(arm_q, frozenset())
    frag_arm_q = _fragment_arm_quality()
    self_frag = int(conf.get("refineGroup", 0) or 0)
    for iid, num in requested.items():
        if iid not in FRAGMENT_QUALITY:
            return _fail("NOT_FRAGMENT", item_id=iid)
        if cost_type == 1 and iid != self_frag:
            return _fail("CORE_ITEM_NOT_SELF", item_id=iid, need=self_frag)
        if cost_type == 2 and frag_arm_q.get(iid) not in pool:
            return _fail(
                "CORE_ITEM_QUALITY", item_id=iid,
                arm_quality=arm_q, frag_arm_quality=frag_arm_q.get(iid),
                allowed_arm_qualities=sorted(pool),
            )
        have = int(items.get(str(iid), 0) or 0)
        if have < num:
            return _fail("ITEM_NOT_ENOUGH", item_id=iid, need=num, have=have)
    total = sum(requested.values())
    if total != cost_num:
        return _fail(
            "CORE_ITEM_COUNT_MISMATCH", arms_id=arms_id, nodeId=node_id, need=cost_num, got=total
        )
    # 扣减碎片（先校验后修改，失败不留痕）
    left: dict[int, int] = {}
    for iid, num in requested.items():
        remain = int(items.get(str(iid), 0) or 0) - num
        if remain > 0:
            items[str(iid)] = remain
        else:
            items.pop(str(iid), None)
        left[iid] = max(remain, 0)
    new_unlocked = list(unlocked) + [node_id]
    new_using = list(using) + [{
        "nodeId": node_id,
        "coreItemInfo": [
            {"itemId": int(iid), "num": int(num)} for iid, num in requested.items()
        ],
    }]
    last_node = int(nodes[-1].get("nodeId", 0) or 0)
    is_full = node_id == last_node
    arm["refiningInfo"] = {
        "curNodeId": node_id,
        "unlockedNodeId": new_unlocked,
        "usingCoreInfo": new_using,
        "isFullRefining": bool(is_full),
    }
    return {
        "ok": True,
        "error": "",
        "body": b"",
        "arms_id": arms_id,
        "confId": cid,
        "arm_name": str(conf.get("name", "") or ""),
        "node_id": node_id,
        "node_name": node_name,
        "cost_type": cost_type,
        "cost_num": cost_num,
        "consume": requested,
        "left": left,
        "cur_node": node_id,
        "is_full": bool(is_full),
    }


# ---------------------------------------------------------------------------
# Round 174（D16）：装备拓印 InheritArm（3655 → 3656 + 552）
# ---------------------------------------------------------------------------
#: 拓印配置（server/arms_inherit.json，由 analysis/r174_build_inherit_config.py 从
#: HeroArmsConf.pbin 生成）：{confId: {name, quality(f2), refineGroup(f22), inheritCost(f7)}}。
#: 实机 PopupBox_EquipageChange：当前装备=源、目标装备=被选中的同品质装备；消耗材料显示
#: “熔火石 1200 / 乌金陨铁 240”（目标 200056 丈八蛇矛辟岳 f7）；确认弹窗文案：
#: “装备拓印后会将选中装备所有养成进度100%拓印至目标装备上。若目标装备已进行过培养，将在拓印前
#: 自动进行重置并使重置功能进入冷却。已进行的雕纹将等比的转化为目标装备的属性类型。本次拓印
#: 无冷却时间。（每赛季前2次拓印无冷却时间）”。
_INHERIT_CONFIG: dict[str, Any] | None = None
INHERIT_BUSY_HERO_ERROR = "SRC_HERO_BUSY"


def load_inherit_config() -> dict[str, Any]:
    global _INHERIT_CONFIG
    if _INHERIT_CONFIG is None:
        import json
        import os

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arms_inherit.json")
        with open(path, encoding="utf-8") as f:
            _INHERIT_CONFIG = json.load(f)
    return _INHERIT_CONFIG


def _arm_growth_keys(a: dict[str, Any]) -> list[str]:
    """返回 arm 上实际带有“培养”数据的字段（refiningInfo/curveInfo/attrGroup/stoneInfo）。"""
    out: list[str] = []
    ri = a.get("refiningInfo")
    if isinstance(ri, dict) and (
        int(ri.get("curNodeId", 0) or 0) > 0 or ri.get("unlockedNodeId") or ri.get("usingCoreInfo")
    ):
        out.append("refiningInfo")
    ci = a.get("curveInfo")
    if isinstance(ci, dict) and (ci.get("totalEffect") or ci.get("totalCurveCosts")):
        out.append("curveInfo")
    ag = a.get("attrGroup")
    if isinstance(ag, list) and any(isinstance(x, dict) for x in ag):
        out.append("attrGroup")
    si = a.get("stoneInfo")
    if isinstance(si, dict) and (si.get("mountStones") or si.get("stones")):
        out.append("stoneInfo")
    return out


def inherit_arm(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3655 InheritArm_C2S（拓印）→ 3656（空 ack）+ 552。

    实抓（R174，21:39:27 装备详情「拓印」→ 当前百里剑(已精炼寻常一) → 选择丈八蛇矛辟岳 →
    确认「拓印」）：`body=4 08011006` = `{1: srcId=1(源装备 uniqueId), 2: targetId=6(目标装备 uniqueId)}`。
    服务端规则（官方文本 HeroArmsMiscConf f62–f65 + 实机弹窗；自建处标 ⚠️）：
      - 源/目标均须存在且不同；**同品质**（HeroArmsConf f2 相等；命定 q5 只能与 q5、专属 q4 与 q4）；
      - 源必须已培养（`EquipShift_NotGrow`“该装备没有进行任何培养，无法进行拓印”）；
      - 源穿戴中的英雄若正在行军/驻防则不可拓印（`EquipShift_NotShiftByArmy`）——本服无驻防战斗
        状态模型，自建为“穿戴英雄存在且不在 pending 打野行军中即放行”⚠️；
      - 消耗 = **目标装备** conf 的 `inheritCost`（HeroArmsConf f7；客户端 PopupBox 按目标 conf
        读取；q1→熔火石300、q2→600、q3–q5→熔火石1200+乌金陨铁240），库存不足 ITEM_NOT_ENOUGH；
      - 目标若已培养：先自动重置（同 `reset_arm`：清空培养字段并把已消耗碎片/雕纹材料返还入包）；
      - 养成 100% 迁移：源 `refiningInfo/curveInfo/attrGroup/stoneInfo` 深拷贝到目标，源清空——
        精炼 `usingCoreInfo` 随目标带走（之后重置目标返还源当初消耗的碎片）；雕纹“等比转化”未实现，
        若源有雕纹数据则原样迁移 ⚠️；符文石“卸下并镶嵌到目标”按 stoneInfo 原样迁移 ⚠️；
      - 冷却 12h / 每赛季前 2 次无冷却（HeroArmsMiscConf f5=43200、f66/f67=2）与 `seasonInheritCount`
        未持久化：自建为不校验冷却（视为免费次数内）⚠️；
      - `itemCore(3)` 客户端实抓未传；若传则仅记录，不再额外扣费。
    """
    src_id = int(proto.first_varint(fields, 1, 0) or 0)
    tgt_id = int(proto.first_varint(fields, 2, 0) or 0)
    src = _arm_by_uid(p, src_id)
    tgt = _arm_by_uid(p, tgt_id)
    if src is None:
        return _fail("ARM_NOT_FOUND", arms_id=src_id)
    if tgt is None:
        return _fail("TARGET_NOT_FOUND", target_id=tgt_id)
    if src is tgt or src_id == tgt_id:
        return _fail("SAME_ARM", arms_id=src_id)
    cfg = load_inherit_config()
    cs = cfg.get(str(int(src.get("confId", 0) or 0)))
    ct = cfg.get(str(int(tgt.get("confId", 0) or 0)))
    if not isinstance(cs, dict) or not isinstance(ct, dict):
        return _fail(
            "NO_INHERIT_CONFIG",
            arms_id=src_id, target_id=tgt_id,
            src_conf=int(src.get("confId", 0) or 0), tgt_conf=int(tgt.get("confId", 0) or 0),
        )
    sq = int(cs.get("quality", 0) or 0)
    tq = int(ct.get("quality", 0) or 0)
    if sq != tq:
        return _fail(
            "QUALITY_MISMATCH", arms_id=src_id, target_id=tgt_id,
            src_quality=sq, target_quality=tq,
        )
    src_growth = _arm_growth_keys(src)
    if not src_growth:
        return _fail("SRC_NOT_CULTIVATED", arms_id=src_id, target_id=tgt_id)
    # 源穿戴中的英雄若在行军中则拒绝（自建近似 ⚠️）
    eq_hero = int(src.get("equippedHeroId", 0) or 0)
    if eq_hero > 0:
        hero = _hero_by_id(p, eq_hero)
        if hero is None:
            return _fail(INHERIT_BUSY_HERO_ERROR, arms_id=src_id, target_id=tgt_id, hero_id=eq_hero)
        try:
            import hero_hunt

            st = hero_hunt.default_store().get(int(getattr(p, "uid", 0) or 0))
            for m in hero_hunt.pending_marches(st):
                if eq_hero in [int(h) for h in (m.get("heroIds") or [])]:
                    return _fail(
                        INHERIT_BUSY_HERO_ERROR, arms_id=src_id, target_id=tgt_id,
                        hero_id=eq_hero, marchId=m.get("marchId"),
                    )
        except Exception:
            pass
    cost: dict[int, int] = {}
    for it in ct.get("inheritCost") or []:
        if isinstance(it, dict):
            iid = int(it.get("itemId", 0) or 0)
            num = int(it.get("num", 0) or 0)
            if iid > 0 and num > 0:
                cost[iid] = cost.get(iid, 0) + num
    items = getattr(p, "items", None)
    if cost and not isinstance(items, dict):
        return _fail("NO_ITEM_BAG")
    for iid, num in cost.items():
        have = int((items or {}).get(str(iid), 0) or 0)
        if have < num:
            return _fail("ITEM_NOT_ENOUGH", item_id=iid, need=num, have=have, cost=cost)
    # 目标已培养 → 先自动重置并返还（复用 reset_arm；返回明细供日志/证据）
    tgt_before = _arm_growth_keys(tgt)
    auto_reset: dict[str, Any] = {}
    if tgt_before:
        r = reset_arm(p, {1: [tgt_id]})
        if not r.get("ok"):
            return _fail("TARGET_AUTO_RESET_FAILED", target_id=tgt_id, reset=r.get("error"))
        auto_reset = {
            "itemRet": r.get("itemRet") or {},
            "itemRetRefining": r.get("itemRetRefining") or {},
            "cleared": tgt_before,
        }
    # 扣拓印材料
    for iid, num in cost.items():
        if isinstance(items, dict):
            left = int(items.get(str(iid), 0) or 0) - num
            if left > 0:
                items[str(iid)] = left
            else:
                items.pop(str(iid), None)
    # 迁移养成：源 → 目标，并清空源
    import copy

    copied: list[str] = []
    for key in ("refiningInfo", "curveInfo", "attrGroup", "stoneInfo"):
        if key in src:
            tgt[key] = copy.deepcopy(src[key])
            del src[key]
            copied.append(key)
        else:
            tgt.pop(key, None)
    item_core: dict[str, int] | None = None
    raw_core = proto.first_bytes(fields, 3)
    if raw_core:
        try:
            d = proto.as_dict(raw_core)
            item_core = {
                "itemId": int(proto.first_varint(d, 1, 0) or 0),
                "num": int(proto.first_varint(d, 2, 0) or 0),
            }
        except Exception:
            item_core = None
    return {
        "ok": True,
        "error": "",
        "body": b"",
        "arms_id": src_id,
        "target_id": tgt_id,
        "src_confId": int(src.get("confId", 0) or 0),
        "tgt_confId": int(tgt.get("confId", 0) or 0),
        "src_name": str(cs.get("name", "") or ""),
        "tgt_name": str(ct.get("name", "") or ""),
        "cost": cost,
        "copied": copied,
        "auto_reset": auto_reset,
        "item_core": item_core,
    }
