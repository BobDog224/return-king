# -*- coding: utf-8 -*-
"""Round 179（D16 符文石 / Cameo）：装备符文石镶嵌/卸下（3678 MountStone → 3679 + 552）服务端实现。

实机/配置依据（r179mem 反汇编 `PopupBox_EqiupageCameoChange`/`Menu_EquipageCameoMess`/`CameoUtil` + APK 解密配置）：
- 装备详情左侧「符文石」3 槽（slotIdx 1..3）：`ArmsStoneSlotConfData` {1:slotIdx, 3:typeList}
  → slot1 方(ArmsStoneType 0)+特殊(3)、slot2 六角(1)+特殊(3)、slot3 圆(2)+特殊(3)。
- 点空槽 → `PopupBox_EqiupageCameoChange`（按槽的 stoneType 过滤 `userAttr.stoneInfo.stones`）；
  选石后「镶嵌」→ `ReqMountStoneA2S{armsId, slotIdx, stoneId, opType}`；有石槽点「卸下」→
  `UIUtil.ShowYesNo(Unload_Stone_Tip)` → `ReqMountStoneA2S{armsId, slotIdx, stoneId, opType=1}`（实机反汇编：
  卸下时 opType=1）。`MountStone_C2S_Msg{1:armsId, 2:slotIdx, 3:stoneId, 4:opType}` → `MountStone_S2C_Msg`（空）。
- proto：`userAttr.stoneInfo(191)` = proto_StoneInfo{1: stones[proto_Stone{1:id,2:armsId,3:tid,4:properties
  [{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,
  13:coolDown}], 2:autoDecompose, 4001:stones_is_cleared}；`proto_HeroArms.stoneInfo(8)` = proto_MountStoneInfo
  {1: mountStones[{1:slotIdx,2:stoneId}], 4001: mountStones_is_cleared}。
- 配置 `server/arms_stone.json`（analysis/r179_build_stone_config.py 由 ArmsStone*/Stone* pbin 生成）：
  conf{tid, rank, type}、show{showId → name/icon}、slots{slotIdx → typeList}、decompose/compounds/props 等。

自建规则 ⚠️（官方服务端处理未抓到，本轮按客户端行为+配置实现并在实机核对）：
- 镶嵌（opType=0）：校验 arm/石存在/未锁定/未镶在别的装备/槽类型允许；同槽已有旧石→旧石自动卸下
  （armsId=0, weared=false）后替换；新石 armsId=arm.uniqueId、weared=true；写 arm.stoneInfo.mountStones。
- 卸下（opType=1）：按 slotIdx（或 stoneId）移除挂载；对应石 armsId=0、weared=false。
- 冷却：卸下时 `coolDownExpireSec = now + 43200`（StoneMiscConfData{2:43200}，客户端文案“进入12小时
  冷却时间，期间无法镶嵌至其他装备”）；冷却中再镶嵌 → STONE_COOLDOWN。
- 失败回 3679 errorCode=1 不改档；成功 `[3679(空), 552]`；错误码 ARM_NOT_FOUND / STONE_NOT_FOUND /
  NO_MOUNT / STONE_LOCKED / STONE_MOUNTED / STONE_TYPE_MISMATCH / SLOT_INVALID / BAD_STONE / STONE_COOLDOWN。
- 尚未实现（⚠️）：合成 ComposeStone 3680/3681、分解 DecomposeStone 3682/3683、自动分解 3684/3685、
  锁定 3686/3687、符文石词条数值/战力/冷却；符文石物品获取途径（清剿秘宝盗贼/活动）未做 → 测试为注入。
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

import equip_arms
import proto

_STONE_CONFIG: dict[str, Any] | None = None


def load_stone_config() -> dict[str, Any]:
    global _STONE_CONFIG
    if _STONE_CONFIG is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arms_stone.json")
        with open(path, encoding="utf-8") as f:
            _STONE_CONFIG = json.load(f)
    return _STONE_CONFIG


def _fail(reason: str, **extra: Any) -> dict[str, Any]:
    out = {"ok": False, "error": reason}
    out.update(extra)
    return out


def stone_conf(cfg: dict[str, Any], tid: int) -> dict[str, Any]:
    return (cfg.get("conf") or {}).get(str(int(tid))) or {}


def slot_types(cfg: dict[str, Any], slot_idx: int) -> list[int]:
    sl = (cfg.get("slots") or {}).get(str(int(slot_idx))) or {}
    tl = sl.get("typeList")
    return [int(x) for x in tl] if isinstance(tl, list) else []


def cooldown_seconds(cfg: dict[str, Any]) -> int:
    """卸下后的冷却秒数：StoneMiscConfData 行 {2:43200}（12 小时；客户端文案“进入12小时冷却时间”）。"""
    for row in cfg.get("misc") or []:
        if not isinstance(row, dict):
            continue
        try:
            v = int(row.get("2", 0) or 0)
        except Exception:
            continue
        if v > 0:
            return v
    return 43200


def stones_of(p: Any) -> list[dict[str, Any]]:
    lst = getattr(p, "stones", None)
    if not isinstance(lst, list):
        lst = []
        try:
            p.stones = lst
        except Exception:
            pass
    return lst


def stone_by_id(p: Any, stone_id: int) -> dict[str, Any] | None:
    for s in stones_of(p):
        try:
            if int(s.get("id", 0) or 0) == int(stone_id):
                return s
        except Exception:
            continue
    return None


def arm_mounts(arm: dict[str, Any]) -> list[dict[str, int]]:
    si = arm.get("stoneInfo") if isinstance(arm.get("stoneInfo"), dict) else {}
    out: list[dict[str, int]] = []
    for m in si.get("mountStones") or []:
        if not isinstance(m, dict):
            continue
        try:
            si_idx = int(m.get("slotIdx", 0) or 0)
            sid = int(m.get("stoneId", 0) or 0)
        except Exception:
            continue
        if si_idx > 0 and sid > 0:
            out.append({"slotIdx": si_idx, "stoneId": sid})
    out.sort(key=lambda x: x["slotIdx"])
    return out


def _set_mounts(arm: dict[str, Any], mounts: list[dict[str, int]]) -> None:
    mounts = sorted(mounts, key=lambda x: x["slotIdx"])
    arm["stoneInfo"] = {"mountStones": mounts}


def next_stone_uid(p: Any) -> int:
    """返回当前已用最大符石 id（含 stones_next_uid 游标）；新 id = 本值 + 1。"""
    mx = 0
    try:
        mx = int(getattr(p, "stones_next_uid", 0) or 0)
    except Exception:
        mx = 0
    for s in stones_of(p):
        if not isinstance(s, dict):
            continue
        try:
            mx = max(mx, int(s.get("id", 0) or 0))
        except Exception:
            continue
    return mx


def add_stone(
    p: Any,
    tid: int,
    show_id: int | None = None,
    properties: list[dict[str, Any]] | None = None,
    locked: bool = False,
) -> dict[str, Any]:
    """自建/测试辅助：给玩家添加一枚符文石实例（正式获取途径未做 ⚠️）。"""
    cfg = load_stone_config()
    conf = stone_conf(cfg, tid)
    rank = int(conf.get("rank", 0) or 0)
    sid = next_stone_uid(p) + 1
    show = show_id if show_id is not None else 0
    st = {
        "id": sid,
        "armsId": 0,
        "tid": int(tid),
        "showId": int(show),
        "rank": rank,
        "properties": list(properties or []),
        "locked": bool(locked),
        "weared": False,
        "productScore": 100,
        "coolDownExpireSec": 0,
    }
    stones_of(p).append(st)
    try:
        p.stones_next_uid = sid
    except Exception:
        pass
    return st


def mount_stone(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3678 MountStone_C2S {1:armsId,2:slotIdx,3:stoneId,4:opType} → 3679（空）+ 552。"""
    cfg = load_stone_config()
    arms_id = int(proto.first_varint(fields, 1, 0) or 0)
    slot_idx = int(proto.first_varint(fields, 2, 0) or 0)
    stone_id = int(proto.first_varint(fields, 3, 0) or 0)
    op_type = int(proto.first_varint(fields, 4, 0) or 0)
    arm = equip_arms._arm_by_uid(p, arms_id)
    if arm is None:
        return _fail("ARM_NOT_FOUND", arms_id=arms_id)
    mount_uid = int(arm.get("uniqueId", arms_id) or arms_id)
    mounts = arm_mounts(arm)
    if op_type == 1:
        # 卸下：按 slotIdx（或 stoneId）移除
        keep: list[dict[str, int]] = []
        removed: list[int] = []
        for m in mounts:
            if m["slotIdx"] == slot_idx or (stone_id > 0 and m["stoneId"] == stone_id):
                removed.append(m["stoneId"])
            else:
                keep.append(m)
        if not removed:
            return _fail("NO_MOUNT", arms_id=arms_id, slotIdx=slot_idx, stoneId=stone_id)
        for sid in removed:
            st = stone_by_id(p, sid)
            if st is not None:
                st["armsId"] = 0
                st["weared"] = False
                # 客户端卸下确认文案：“符文石卸下后将进入12小时冷却时间，期间无法镶嵌至其他装备”。
                # 冷却写 coolDownExpireSec（epoch 秒），客户端据此显示倒计时并在期间禁止再镶嵌。
                st["coolDownExpireSec"] = int(time.time()) + cooldown_seconds(cfg)
        _set_mounts(arm, keep)
        return {
            "ok": True,
            "error": "",
            "arms_id": arms_id,
            "slot_idx": slot_idx,
            "op_type": 1,
            "removed": removed,
            "mounts": keep,
            "stone_id": stone_id,
        }
    # 镶嵌（opType=0）
    if slot_idx <= 0:
        return _fail("SLOT_INVALID", arms_id=arms_id, slotIdx=slot_idx)
    allowed = slot_types(cfg, slot_idx)
    if not allowed:
        return _fail("SLOT_INVALID", arms_id=arms_id, slotIdx=slot_idx)
    if stone_id <= 0:
        return _fail("BAD_STONE", arms_id=arms_id, stoneId=stone_id)
    st = stone_by_id(p, stone_id)
    if st is None:
        return _fail("STONE_NOT_FOUND", arms_id=arms_id, stoneId=stone_id)
    if bool(st.get("locked")):
        return _fail("STONE_LOCKED", arms_id=arms_id, stoneId=stone_id)
    owner = int(st.get("armsId", 0) or 0)
    if owner > 0 and owner != mount_uid:
        return _fail("STONE_MOUNTED", arms_id=arms_id, stoneId=stone_id, owner=owner)
    exp = int(st.get("coolDownExpireSec", 0) or 0)
    if exp > int(time.time()):
        return _fail("STONE_COOLDOWN", arms_id=arms_id, stoneId=stone_id, expire=exp)
    conf = stone_conf(cfg, int(st.get("tid", 0) or 0))
    if not conf:
        return _fail("STONE_CONF_MISSING", arms_id=arms_id, stoneId=stone_id, tid=st.get("tid"))
    stype = int(conf.get("type", 0) or 0)
    if stype not in allowed:
        return _fail(
            "STONE_TYPE_MISMATCH",
            arms_id=arms_id,
            slotIdx=slot_idx,
            stoneId=stone_id,
            stoneType=stype,
            allowed=allowed,
        )
    # 同槽旧石自动卸下；其它槽保持不变
    replaced: list[int] = []
    keep: list[dict[str, int]] = []
    for m in mounts:
        if m["slotIdx"] == slot_idx and m["stoneId"] != stone_id:
            replaced.append(m["stoneId"])
        elif m["slotIdx"] != slot_idx:
            keep.append(m)
    for old in replaced:
        ost = stone_by_id(p, old)
        if ost is not None:
            ost["armsId"] = 0
            ost["weared"] = False
    keep.append({"slotIdx": slot_idx, "stoneId": stone_id})
    st["armsId"] = mount_uid
    st["weared"] = True
    st["coolDownExpireSec"] = 0
    # 同步 rank（以配置为准，防注入档字段缺失）
    st["rank"] = int(conf.get("rank", st.get("rank", 0)) or 0)
    _set_mounts(arm, keep)
    return {
        "ok": True,
        "error": "",
        "arms_id": arms_id,
        "slot_idx": slot_idx,
        "op_type": 0,
        "stone_id": stone_id,
        "replaced": replaced,
        "mounts": sorted(keep, key=lambda x: x["slotIdx"]),
    }
