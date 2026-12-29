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
import random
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


def _varints_from_field(values: list[Any]) -> list[int]:
    """解析 repeated int64（packed 或逐个 varint）字段。实抓 3682 body=0a020201 → field1=[b'\\x02\\x01']。"""
    out: list[int] = []
    for v in values or []:
        if isinstance(v, (bytes, bytearray)):
            i = 0
            buf = bytes(v)
            while i < len(buf):
                shift = 0
                val = 0
                while i < len(buf):
                    b = buf[i]
                    i += 1
                    val |= (b & 0x7F) << shift
                    if not (b & 0x80):
                        break
                    shift += 7
                out.append(int(val))
        else:
            try:
                out.append(int(v))
            except Exception:
                continue
    return out


def decompose_stone(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3682 DecomposeStone_C2S {1: repeated stoneId（packed）} → 3683 {1: num} + 552。

    实机（r2923/r2922）：背包→符文石→「批量分解」→ PopupBox_EquipageCameoResolve（筛选“稀有符文石以下”/
    「全部放入」/「获得材料 铜币 N」）→「分解」实抓 `3682 seq=65 body=4 0a020201`（stoneIds=[2,1]）。
    规则（配置 `StoneDecomposeConfData` rank→num：0→1000、1→2000、2→5000、3→10000；铜币=coins["2"]）：
    仅可分解未锁定且未镶嵌的符石；返回 3683 {1: num=合计铜币}，并从 stones 移除（552 全量快照）。
    """
    cfg = load_stone_config()
    coin_key = "2"  # player_data.COIN_COPPER
    dec = cfg.get("decompose") or {}
    ids = _varints_from_field(fields.get(1) or [])
    if not ids:
        return _fail("BAD_STONE", stoneIds=ids)
    seen: set[int] = set()
    targets: list[dict[str, Any]] = []
    for sid in ids:
        if sid in seen:
            continue
        seen.add(sid)
        st = stone_by_id(p, sid)
        if st is None:
            return _fail("STONE_NOT_FOUND", stoneId=sid, stoneIds=ids)
        if bool(st.get("locked")):
            return _fail("STONE_LOCKED", stoneId=sid, stoneIds=ids)
        if int(st.get("armsId", 0) or 0) > 0 or bool(st.get("weared")):
            return _fail("STONE_MOUNTED", stoneId=sid, stoneIds=ids)
        targets.append(st)
    total = 0
    for st in targets:
        rank = int(st.get("rank", 0) or 0)
        conf = stone_conf(cfg, int(st.get("tid", 0) or 0))
        if conf and "rank" in conf:
            rank = int(conf.get("rank", rank) or 0)
        try:
            total += int(dec.get(str(rank), 0) or 0)
        except Exception:
            continue
    lst = stones_of(p)
    remove_ids = {int(st.get("id", 0) or 0) for st in targets}
    p.stones = [s for s in lst if not (isinstance(s, dict) and int(s.get("id", 0) or 0) in remove_ids)]
    coins = getattr(p, "coins", None)
    if not isinstance(coins, dict):
        coins = {}
        try:
            p.coins = coins
        except Exception:
            pass
    if total > 0:
        coins[coin_key] = int(coins.get(coin_key, 0) or 0) + total
    return {
        "ok": True,
        "error": "",
        "num": total,
        "stone_ids": sorted(remove_ids),
        "coin_key": coin_key,
        "coin_added": total,
    }


def change_lock_state(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3686 ChangeStoneLockState_C2S {1: stoneId, 2: state bool} → 3687（空）+ 552。

    实机（r2921）：背包符文石页选中 砂金石·辰(id2) 点右下锁按钮 → 实抓 `3686 seq=57 body=4 10010802`
    = {1: stoneId=2, 2: state=true}；锁定后不可镶嵌（mount_stone → STONE_LOCKED）且不可分解。
    """
    stone_id = int(proto.first_varint(fields, 1, 0) or 0)
    st = stone_by_id(p, stone_id)
    if st is None:
        return _fail("STONE_NOT_FOUND", stoneId=stone_id)
    vals = fields.get(2) or []
    state = bool(int(vals[0]) if vals and not isinstance(vals[0], (bytes, bytearray)) else bool(vals))
    st["locked"] = state
    return {"ok": True, "error": "", "stone_id": stone_id, "locked": state}


def set_auto_decompose(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """处理 3684 SetAutoDecomposeStone_C2S {1: autoDecompose bool} → 3685（空）+ 552。

    自建 ⚠️：仅记录 `p.stone_auto_decompose` 并经 552 `userAttr.stoneInfo.autoDecompose(2)` 下发；
    自动分解的实际触发（新获得低品质符石自动分解）未实现——符文石获取途径（清剿秘宝盗贼/活动）未做。
    """
    vals = fields.get(1) or []
    on = bool(int(vals[0]) if vals and not isinstance(vals[0], (bytes, bytearray)) else bool(vals))
    try:
        p.stone_auto_decompose = on
    except Exception:
        pass
    return {"ok": True, "error": "", "auto_decompose": on}


def _show_ids_of_rank(cfg: dict[str, Any], rank: int) -> list[int]:
    """某 rank 的 showId 池（ArmsStoneShowConfData 行 f2=rank；方/六角/圆共用同一组名字，取首组 4 个）。"""
    ids: list[int] = []
    for k, v in (cfg.get("show") or {}).items():
        try:
            if int(v.get("f2", -1)) == int(rank):
                ids.append(int(k))
        except Exception:
            continue
    ids.sort()
    return ids[:4] if len(ids) >= 4 else ids


def _parse_compose_items(fields: dict[int, list[Any]]) -> list[tuple[int, int]]:
    """解析 3680 field2 repeated ComposeStoneItem{1:stoneId1, 2:stoneId2}。"""
    out: list[tuple[int, int]] = []
    for raw in fields.get(2) or []:
        if not isinstance(raw, (bytes, bytearray)):
            continue
        sub = proto.as_dict(bytes(raw))
        a = int(proto.first_varint(sub, 1, 0) or 0)
        b = int(proto.first_varint(sub, 2, 0) or 0)
        out.append((a, b))
    return out


def _weighted(rng: Any, choices: list[int], weights: list[int]) -> int:
    total = sum(max(0, int(w)) for w in weights)
    if total <= 0:
        return choices[0]
    try:
        return int(rng.choices(choices, weights=[max(0, int(w)) for w in weights], k=1)[0])
    except Exception:
        r = rng.random() * total
        acc = 0
        for c, w in zip(choices, weights):
            acc += max(0, int(w))
            if r < acc:
                return int(c)
        return int(choices[-1])


def compose_stone(p: Any, fields: dict[int, list[Any]], rng: Any = None) -> dict[str, Any]:
    """处理 3680 ComposeStone_C2S {2: repeated ComposeStoneItem{1:stoneId1,2:stoneId2}} → 3681 {3: resItems} + 552。

    实机（r2940–r2948）：铁匠铺「符文石合成」→ `Menu_EquipageCameoSynthesis`（左侧仅列 rank>=1 的辉石/弈石/
    补天石；右侧 2 槽+结果「?」；底部 一键添加/添加/合成、快速合成）；选 2 石→添加→合成，实抓
    `3680 seq=34 body=6 120408031006` = pairs [{1:3, 2:6}]。客户端 3681 回调（chunk 928–946）：
    `resItems[1].newStoneId` → `mgr.weapon.Data:GetUserStoneDataById(newStoneId)` 取新石渲染结果页
    （showId→名称/图标/品质，`properties`→基础属性/宝石属性，`m_LabState`← desc 文本 key）；
    `resItems[1].desc` 可选（缺省用 `Equipment_Stone_ComposeResult0`）。

    自建规则 ⚠️（官方服务端处理未抓到；按官方配置 `ArmsStoneComposeConfData`/`ArmsStoneEntriesComposeConfData` 还原）：
    - 每次消耗两枚同类型（方/六角/圆）、均 rank>=1、未锁定、未镶嵌的符石；一次可传多对（批量合成）。
    - 结果 rank：按两石 rank 排序对 (lo,hi) 查 `compose` 行 subs 权重（0..3 → 结果 rank）：
      (0,0) 9500/500、(0,1) 7000/3000、(0,2) 4000/4000/2000、(1,1) 0/9700/300、(1,2) 0/5000/5000、
      (2,2) 0/0/9700/300、(3,3) → 3。实机预览 (1,1) 显示“97% / 3%”与配置吻合。
    - 结果 tid：112000 + rank*10 + (type+1)（rank3 → 112031 特殊）；showId 取该 rank 首组 4 个 show 随机。
    - 结果词条：`entriesCompose` 按 (lo,hi) 查 f5/f6/f7 = P(0/1/2 词条)；实机 (1,1) 预览显示“2词条/1词条/0词条”
      （客户端预览百分比显示为 10%/10%/10%，与配置 1000/8000/1000 不一致——记录为客户端预览显示问题 ⚠️）。
      词条从两枚输入石的 properties 并集里随机取 k 个（k<=并集大小），propVal 取输入中较大者。
    - 结果 3681 `{3:[{1:newStoneId, 2:desc}]}`，desc 传文本 key `Equipment_Stone_ComposeResult0`；
      新石入 `p.stones`（id 自增）；成功回 `[552, 3681]`（先下发新快照，保证客户端按 newStoneId 能取到新石）。
    - 失败（不存在/被锁/已镶嵌/类型不同/rank<1/同一枚）回 3681 errorCode=1 不改档。
    """
    cfg = load_stone_config()
    rng = rng if rng is not None else random
    items = _parse_compose_items(fields)
    if not items:
        return _fail("BAD_STONE", pairs=items)
    pairs: list[tuple[dict[str, Any], dict[str, Any], int, int, int]] = []
    seen: set[int] = set()
    for a, b in items:
        if a <= 0 or b <= 0 or a == b:
            return _fail("BAD_STONE", stoneId1=a, stoneId2=b)
        if a in seen or b in seen:
            return _fail("BAD_STONE", stoneId1=a, stoneId2=b)
        seen.add(a)
        seen.add(b)
        sa = stone_by_id(p, a)
        sb = stone_by_id(p, b)
        if sa is None:
            return _fail("STONE_NOT_FOUND", stoneId=a)
        if sb is None:
            return _fail("STONE_NOT_FOUND", stoneId=b)
        for st in (sa, sb):
            sid = int(st.get("id", 0) or 0)
            if bool(st.get("locked")):
                return _fail("STONE_LOCKED", stoneId=sid)
            if int(st.get("armsId", 0) or 0) > 0 or bool(st.get("weared")):
                return _fail("STONE_MOUNTED", stoneId=sid)
        ca = stone_conf(cfg, int(sa.get("tid", 0) or 0))
        cb = stone_conf(cfg, int(sb.get("tid", 0) or 0))
        if not ca or not cb:
            return _fail("STONE_CONF_MISSING", stoneId1=a, stoneId2=b)
        ra = int(ca.get("rank", 0) or 0)
        rb = int(cb.get("rank", 0) or 0)
        ta = int(ca.get("type", 0) or 0)
        tb = int(cb.get("type", 0) or 0)
        if ra < 1 or rb < 1:
            return _fail("STONE_RANK_TOO_LOW", stoneId1=a, stoneId2=b, ranks=[ra, rb])
        if ta != tb:
            return _fail("STONE_TYPE_MISMATCH", stoneId1=a, stoneId2=b, types=[ta, tb])
        pairs.append((sa, sb, ra, rb, ta))
    # 一次性移除输入石，再逐对产出新石
    lst = stones_of(p)
    remove_ids = set()
    for sa, sb, *_ in pairs:
        remove_ids.add(int(sa.get("id", 0) or 0))
        remove_ids.add(int(sb.get("id", 0) or 0))
    p.stones = [s for s in lst if not (isinstance(s, dict) and int(s.get("id", 0) or 0) in remove_ids)]
    results: list[dict[str, Any]] = []
    created: list[dict[str, Any]] = []
    for sa, sb, ra, rb, ta in pairs:
        lo, hi = sorted((ra, rb))
        row = None
        for r in cfg.get("compose") or []:
            if int(r.get("f3", -1)) == lo and int(r.get("f4", -1)) == hi:
                row = r
                break
        weights = [0, 0, 0, 0]
        if row is not None:
            for sub in row.get("subs") or []:
                try:
                    idx = int(sub.get("1", 0) or 0)
                    w = int(sub.get("2", 0) or 0)
                except Exception:
                    continue
                if 0 <= idx < 4:
                    weights[idx] = w
        if sum(weights) <= 0:
            weights[lo] = 10000
        new_rank = _weighted(rng, [0, 1, 2, 3], weights)
        erow = None
        for r in cfg.get("entriesCompose") or []:
            if int(r.get("3", -1)) == lo and int(r.get("4", -1)) == hi:
                erow = r
                break
        ew = [1000, 8000, 1000]
        if erow is not None:
            ew = [int(erow.get("5", 0) or 0), int(erow.get("6", 0) or 0), int(erow.get("7", 0) or 0)]
        k = _weighted(rng, [0, 1, 2], ew)  # f5/f6/f7 → 0/1/2 词条
        # 词条池 = 两枚输入石 properties 并集（按 propId 去重，propVal 取较大）
        pool: dict[int, float] = {}
        order: list[int] = []
        for st in (sa, sb):
            for pr in st.get("properties") or []:
                if not isinstance(pr, dict):
                    continue
                try:
                    pid = int(pr.get("propId", 0) or 0)
                    pv = float(pr.get("propVal", 0) or 0)
                except Exception:
                    continue
                if pid <= 0:
                    continue
                if pid not in pool:
                    pool[pid] = pv
                    order.append(pid)
                elif pv > pool[pid]:
                    pool[pid] = pv
        if k > len(order):
            k = len(order)
        chosen: list[int] = []
        if k > 0 and order:
            try:
                chosen = list(rng.sample(order, k))
            except Exception:
                chosen = order[:k]
        props = [{"propId": pid, "propVal": pool[pid]} for pid in chosen]
        if new_rank >= 3:
            tid = 112031
        else:
            tid = 112000 + new_rank * 10 + (ta + 1)
        shows = _show_ids_of_rank(cfg, new_rank)
        show_id = int(rng.choice(shows)) if shows else 0
        new_id = next_stone_uid(p) + 1
        st = {
            "id": new_id,
            "armsId": 0,
            "tid": int(tid),
            "showId": show_id,
            "rank": int(new_rank),
            "properties": props,
            "locked": False,
            "weared": False,
            "productScore": int(100 + new_rank * 100),
            "coolDownExpireSec": 0,
        }
        stones_of(p).append(st)
        try:
            p.stones_next_uid = new_id
        except Exception:
            pass
        created.append(st)
        results.append(
            {
                "newStoneId": new_id,
                "tid": int(tid),
                "showId": show_id,
                "rank": int(new_rank),
                "properties": props,
                "desc": "Equipment_Stone_ComposeResult0",
                "from": [int(sa.get("id", 0) or 0), int(sb.get("id", 0) or 0)],
            }
        )
    return {"ok": True, "error": "", "results": results, "new_stones": created, "consumed": sorted(remove_ids)}
