"""Round 144（D10）：心愿招募（WishRecruit）接入。

官方配置来源（server/wish_recruit.json，由 analysis/r144_build_wish_config.py 从 story-1004 生成）：
- 26 个心愿池行 319..549（HeroRecruitGeneralPool，poolType=4；f44=wishConfigIdx）
- WishRecruitControlConfig 26 行：wishPool{wishId, slotCount, slotInfo[{slotId, guaranteedCount,
  wishPoolId, intoLimit}], activeRewardInfo[{recruitCnt, rewardId}], zoneInfo}
- WishSelectPoolConfig 27 行：每个 wishPoolId 的可选心愿（rewardId 2000xxx=英雄 / 2020xxx=技能）
- 档位奖励包（RewardConfData_15/17）：2300222/223/224→限时卡池招募券 30092×1/3/5；
  2300311-313/326-328→帝国币 7003×100/200；2500285→30 天祥云祈愿头像框 42123×1。

协议（cs_hero.pb / attr_combine.pb，R119 已解析，R144 复核）：
- 2199 ChooseRecruitWish_C2S{1:poolId, 2:repeated WishSlotInfo{1:slotId,2:rewardId}} → 2200 空
- 2205 GetWishRecruitActiveReward_C2S{1:poolId, 2:rewardIndex} → 2206{1:ItemArray items}
- 552 heroRecruit.extroInfo[].wishControl(12) = proto_WishRecruitInfo{1:wishId,2:slots,3:activeRewarded}
  proto_WishSlotInfo{1:slotId,2:rewardId,3:guaranteed,4:addTimeSec,5:beforeGua,6:intoCount,
  7:isFinishWish,8:finishWishReward}
- 552 heroRecruit.wishPoolRewardIdSet(43) = repeated int32（官方 552 抓包样本
  analysis/official_rootattr_big/552_004.json：extroInfo[68/70/133].wishControl 的
  activeRewarded 为已领档位 recruitCnt 门槛 [10,20]/[10,20,40]/[5,10,20]；wishPoolRewardIdSet
  = [2000038,2000040,2000163] = 各池 finishWishReward（心愿目标 rewardId）汇总。已加载 Lua
  不读该字段，本模块按官方样本语义由 finishWishReward 汇总。）

客户端反汇编证据（analysis/mem23/arena.bin，Round 144 复核）：
- HeroLotteryUtil.WhetherToDisplayWishPool：仅判断卡池行存在且 wishConfigIdx ~= nil（决定
  m_PanWish/m_PanWish3D/m_Pan_Bottom/m_NamePan 显隐）；GetWishCfgByPoolId 才用
  extroInfo.wishControl.wishId 去匹配 WishRecruitControlConfig.wishPool[].wishId（官方 26 行
  均为 1；不匹配时 OnClickWishBtn2 报 “wishCfg is nil”）。→ 552 必须对心愿池下发 wishControl
  且 wishId=1，未选心愿时也要非空（slots 全量下发、rewardId=0）。
- HeroLotteryUtil.GetWishGuaValue：返回 math.min(slot.beforeGua, slot.guaranteed), slot.guaranteed
  → guaranteed=官方 guaranteedCount 阈值，beforeGua=累计心愿积分（我方语义）。
- HeroLotteryUtil.GetWishRewardState(poolId, index)：activeRewarded[activeRewardInfo[index].recruitCnt]
  == true → activeRewarded 存已领档位的 recruitCnt 值（官方字段）。
- Menu_HeroLotteryMain_UGUI.lua L2711 OnClickWishReawrd：RequestGetWishRecruitActiveReward(poolId,
  activeRewardInfo[index].recruitCnt) → 2205 的 rewardIndex 实为档位 recruitCnt 阈值（48/88/148…）；
  本模块同时兼容 1-based 索引。
- 领奖累计抽数：客户端用 extro.recruitIndex（per-pool 累计招募数，=extroByPool.totalRecruitCnt）
  >= 档位 recruitCnt（Menu L2711/L3639），非顶层 proto_HeroRecruit.totalRecruitCnt。
- GetWishConvertNum(poolId, slotId) → (intoCount, intoLimit)；CheckWishConvertIsMax = intoCount >= intoLimit。
  intoCount/intoLimit 的官方语义未能直接读取 → 本服自建：intoCount=该心愿位完成次数，intoLimit 取官方
  config intoLimit；完成后达到上限不可再许愿（330 技能心愿 intoLimit=2 可再许愿一轮）。
- proto_WishSlotInfo.finishWishReward：本服自建记录“完成时获得的 rewardId”（>0）；官方语义未确定 ⚠️。

自建规则（官方对照 ⚠️，UI/协议走官方字段）：
- 抽卡候选 = 该池各 slot 的 WishSelectPoolConfig 官方候选并集；等概率抽取；英雄→英雄卡（已拥有转
  信物），技能→技能道具。官方逐抽概率/权重未读取。
- 每抽 +1 心愿积分（5 连=5 点）；积分达到 guaranteedCount 后的“下一抽”必得许愿目标；提前抽到同样
  完成（isFinishWish=true）；完成后不再增加积分，可继续抽卡。
- 多心愿位：每抽推进所有未完成心愿位；同一抽最多触发一个保底位（按 slotId 升序），其余位照常 +1。
- 2205 档位条件 = 该池累计招募次数（extroByPool.totalRecruitCnt / poolTotal）>= recruitCnt。
- 重复领取拒绝、未达标拒绝、未知档位拒绝；成功后物品入包、activeRewarded/wishPoolRewardIdSet 持久化。
- wishPoolRewardIdSet = finishWishReward（心愿目标 rewardId）汇总（官方 552 样本语义）；已在
  已加载 Lua 中确认不读（仅 IL2CPP 元数据），但仍按官方样本下发以对齐。
- 493 field14 wishSlotInfo{slotId,rewardId}：本批命中/完成的心愿位（PopupBox 显示“心愿英雄/
  许愿完成”标记与进度动画；493 先于 552 到达，弹窗需靠该字段获知命中位）。
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import player_data
import proto

_CFG_PATH = Path(__file__).resolve().parent / "wish_recruit.json"
try:
    WISH_DATA: dict[str, Any] = json.loads(_CFG_PATH.read_text(encoding="utf-8"))
except Exception:  # pragma: no cover - 配置缺失时保持模块可导入
    WISH_DATA = {}

POOLS: dict[int, dict[str, Any]] = {
    int(k): v for k, v in (WISH_DATA.get("pools") or {}).items()
}
WISH_POOL_IDS: tuple[int, ...] = tuple(sorted(POOLS))
WISH_POOL_ID_SET = frozenset(WISH_POOL_IDS)
WISH_CONTROL: dict[int, list[dict[str, Any]]] = {
    int(k): list(v.get("wishPool") or []) for k, v in (WISH_DATA.get("wishControl") or {}).items()
}
WISH_SELECT: dict[int, list[dict[str, Any]]] = {
    int(k): list(v) for k, v in (WISH_DATA.get("wishSelect") or {}).items()
}
CANDIDATES: dict[int, dict[str, Any]] = {
    int(k): v for k, v in (WISH_DATA.get("candidates") or {}).items()
}
REWARD_PACKAGES: dict[int, list[list[int]]] = {
    int(k): [[int(x[0]), int(x[1])] for x in (v.get("items") or [])]
    for k, v in (WISH_DATA.get("rewardPackages") or {}).items()
}

_SLOT_STATE_KEYS = (
    "rewardId", "addTimeSec", "beforeGua", "intoCount", "isFinishWish", "finishWishReward",
)

# ---- Round 146（D10 心愿剩余）：赛季心愿跨赛季规则 --------------------------
# 官方 f39（351/361/367/373/385 赛季心愿，5 池同一文案）：
#   “5. 如果没有招募到许愿英雄，当前心愿积分会在进入下赛季后清空；… 9. 赛季心愿每赛季仅可获得
#    2 个英雄，每个心愿英雄所有赛季仅可获得 1 次。”
# 本服实现（官方对照 ⚠️，f39 文本为依据；官方赛季切换协议/抓包未取得）：
# - 赛季标识 `current_season_id()`：优先环境变量 `CFDG_WISH_SEASON_ID`，其次
#   `server/wish_season.json` 的 `season_id`（默认 "10087"，与 552 seasonData.seasonId=10087 一致）；
#   沙箱无赛季滚动协议，切赛季通过修改该配置/环境变量（重启后生效）模拟。
# - 状态 `hero_recruit.wishSeason = {season, obtained[], everObtained[]}`：
#   * 进入新赛季（season 不等）：5 个赛季心愿池的许愿状态（选择/积分/完成/许愿次数）、档位领取
#     activeRewarded、该池累计招募（extroByPool/poolDaily/poolTotal）全部清空；保留 everObtained；
#     非赛季池（319..等其它 21 池）不受影响。
#   * 每赛季最多获得 2 个英雄：赛季池 2 个槽 × intoLimit=1，另在 2199 选择时显式校验
#     obtained>=2 → WISH_SEASON_LIMIT。
#   * 每个心愿英雄所有赛季仅可获得 1 次：everObtained 跨赛季保留；2199 选择已获得过的
#     rewardId → WISH_SEASON_HERO_USED。
SEASON_WISH_POOLS: tuple[int, ...] = (351, 361, 367, 373, 385)
SEASON_HEROES_MAX = 2
_SEASON_FILE = Path(__file__).resolve().parent / "wish_season.json"
_DEFAULT_SEASON_ID = "10087"


def current_season_id() -> str:
    """当前赛季标识（env CFDG_WISH_SEASON_ID > server/wish_season.json > "10087"）。"""
    try:
        env = str(os.environ.get("CFDG_WISH_SEASON_ID", "") or "").strip()
    except Exception:
        env = ""
    if env:
        return env
    try:
        data = json.loads(_SEASON_FILE.read_text(encoding="utf-8"))
        v = str(data.get("season_id", "") or "").strip()
        if v:
            return v
    except Exception:
        pass
    return _DEFAULT_SEASON_ID


def ensure_wish_season(rec: Any) -> dict[str, Any]:
    """读取/推进赛季心愿状态；进入新赛季时清空 5 个赛季池的进度（保留 everObtained）。"""
    cur = current_season_id()
    if not isinstance(rec, dict):
        return {"season": cur, "obtained": [], "everObtained": []}
    ws = rec.get("wishSeason") if isinstance(rec.get("wishSeason"), dict) else None
    if ws is None:
        ws = {"season": cur, "obtained": [], "everObtained": []}
        rec["wishSeason"] = ws
        return ws
    old = str(ws.get("season", "") or "")
    if old != cur:
        ws_all = rec.get("wishState") if isinstance(rec.get("wishState"), dict) else {}
        for pid in SEASON_WISH_POOLS:
            ws_all.pop(str(pid), None)
        rec["wishState"] = ws_all
        for key in ("extroByPool", "poolDaily", "poolTotal"):
            mp = rec.get(key)
            if isinstance(mp, dict):
                for pid in SEASON_WISH_POOLS:
                    mp.pop(str(pid), None)
        ext = rec.get("extro")
        if isinstance(ext, dict) and int(ext.get("poolId", 0) or 0) in SEASON_WISH_POOLS:
            rec.pop("extro", None)
        ws["season"] = cur
        ws["obtained"] = []
        rec["wishSeason"] = ws
        # 重新汇总 wishPoolRewardIdSet（被清空赛季池的 finishWishReward 移除）
        rec["wishPoolRewardIdSet"] = []
        rec["wishPoolRewardIdSet"] = wish_reward_id_set(rec)
    ws["season"] = str(ws.get("season") or cur)
    for k in ("obtained", "everObtained"):
        vals: list[int] = []
        for x in ws.get(k) or []:
            try:
                v = int(x)
            except Exception:
                continue
            if v > 0 and v not in vals:
                vals.append(v)
        ws[k] = sorted(vals)
    rec["wishSeason"] = ws
    return ws


def mark_wish_finished(rec: Any, pool_id: Any, reward_id: Any) -> None:
    """赛季心愿池完成一次许愿：记录到 wishSeason.obtained（本赛季）/everObtained（所有赛季）。"""
    try:
        pid = int(pool_id)
    except Exception:
        return
    if pid not in SEASON_WISH_POOLS or not isinstance(rec, dict):
        return
    try:
        rid = int(reward_id or 0)
    except Exception:
        rid = 0
    if rid <= 0:
        return
    ws = ensure_wish_season(rec)
    if rid not in ws["obtained"]:
        ws["obtained"].append(rid)
        ws["obtained"] = sorted(ws["obtained"])
    if rid not in ws["everObtained"]:
        ws["everObtained"].append(rid)
        ws["everObtained"] = sorted(ws["everObtained"])
    rec["wishSeason"] = ws


def is_wish_pool(pool_id: Any) -> bool:
    try:
        return int(pool_id) in WISH_POOL_ID_SET
    except Exception:
        return False


def pool_cfg(pool_id: Any) -> dict[str, Any]:
    try:
        return POOLS.get(int(pool_id)) or {}
    except Exception:
        return {}


def wish_cfg(pool_id: Any) -> dict[str, Any]:
    """WishRecruitControlConfig.wishPool（官方 26 行均只有 1 条）。"""
    try:
        wps = WISH_CONTROL.get(int(pool_id)) or []
    except Exception:
        wps = []
    return wps[0] if wps else {}


def candidate(reward_id: Any) -> dict[str, Any] | None:
    try:
        return CANDIDATES.get(int(reward_id))
    except Exception:
        return None


def candidates_for_pool(pool_id: Any) -> list[dict[str, Any]]:
    """该池所有心愿位的官方候选并集（去重，保持配置顺序）。"""
    out: list[dict[str, Any]] = []
    seen: set[int] = set()
    for slot in wish_cfg(pool_id).get("slots") or []:
        for c in WISH_SELECT.get(int(slot.get("wishPoolId", 0) or 0)) or []:
            rid = int(c["rewardId"])
            if rid in seen:
                continue
            seen.add(rid)
            out.append(c)
    return out


def candidates_for_slot(pool_id: Any, slot_id: Any) -> list[dict[str, Any]]:
    for s in wish_cfg(pool_id).get("slots") or []:
        if int(s.get("slotId", 0) or 0) == int(slot_id):
            return list(WISH_SELECT.get(int(s.get("wishPoolId", 0) or 0)) or [])
    return []


def default_featured_hero(pool_id: Any) -> int:
    """自建：未选心愿时心愿池的 featured 英雄 = 候选并集首个英雄（无英雄候选→1）。"""
    hs = [c for c in candidates_for_pool(pool_id) if c.get("kind") == "hero"]
    return int(hs[0]["targetId"]) if hs else 1


# ---- 状态 -------------------------------------------------------------------

def _slot_state(slot_cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "slotId": int(slot_cfg.get("slotId", 0) or 0),
        "rewardId": 0,
        "guaranteed": int(slot_cfg.get("guaranteedCount", 0) or 0),
        "addTimeSec": 0,
        "beforeGua": 0,
        "intoCount": 0,
        "isFinishWish": False,
        "finishWishReward": 0,
        "intoLimit": int(slot_cfg.get("intoLimit", 0) or 0),
        "wishPoolId": int(slot_cfg.get("wishPoolId", 0) or 0),
        "guaranteedCount": int(slot_cfg.get("guaranteedCount", 0) or 0),
    }


def default_wish_state(pool_id: Any) -> dict[str, Any]:
    cfg = wish_cfg(pool_id) or {}
    slots = {
        str(int(s.get("slotId", 0) or 0)): _slot_state(s)
        for s in (cfg.get("slots") or [])
    }
    return {
        "wishId": int(cfg.get("wishId", 1) or 1),
        "slots": slots,
        "activeRewarded": [],
    }


def get_wish_state(rec: Any, pool_id: Any, create: bool = True) -> dict[str, Any]:
    """读取/规整某心愿池的持久化状态（hero_recruit.wishState[poolId]）。"""
    if isinstance(rec, dict):
        ensure_wish_season(rec)
    fresh = default_wish_state(pool_id)
    if not isinstance(rec, dict):
        return fresh
    ws_all = rec.get("wishState")
    if not isinstance(ws_all, dict):
        if not create:
            return fresh
        ws_all = {}
        rec["wishState"] = ws_all
    st = ws_all.get(str(int(pool_id)))
    if not isinstance(st, dict):
        if not create:
            return fresh
        st = fresh
        ws_all[str(int(pool_id))] = st
        return st
    st["wishId"] = int(st.get("wishId", fresh["wishId"]) or fresh["wishId"])
    old_slots = st.get("slots") if isinstance(st.get("slots"), dict) else {}
    norm: dict[str, Any] = {}
    for sid_s, base in fresh["slots"].items():
        cur = old_slots.get(sid_s) if isinstance(old_slots.get(sid_s), dict) else {}
        merged = dict(base)
        for k in _SLOT_STATE_KEYS:
            if k in cur:
                merged[k] = cur[k]
        # 配置字段（阈值/上限/候选池）以官方配置为准
        for k in ("slotId", "guaranteed", "guaranteedCount", "intoLimit", "wishPoolId"):
            merged[k] = base[k]
        merged["isFinishWish"] = bool(merged.get("isFinishWish", False))
        for k in ("rewardId", "addTimeSec", "beforeGua", "intoCount", "finishWishReward"):
            try:
                merged[k] = int(merged.get(k, 0) or 0)
            except Exception:
                merged[k] = 0
        norm[sid_s] = merged
    st["slots"] = norm
    ar = st.get("activeRewarded")
    out_ar: list[int] = []
    if isinstance(ar, list):
        for x in ar:
            try:
                v = int(x)
            except Exception:
                continue
            if v not in out_ar:
                out_ar.append(v)
    st["activeRewarded"] = sorted(out_ar)
    ws_all[str(int(pool_id))] = st
    return st


def wish_reward_id_set(rec: Any) -> list[int]:
    """552 heroRecruit.wishPoolRewardIdSet(43)：各心愿位 finishWishReward（心愿目标 rewardId）汇总。

    官方 552 抓包样本（official_rootattr_big/552_004.json）wishPoolRewardIdSet =
    [2000038, 2000040, 2000163] = 各池 finishWishReward 汇总（不是档位奖励包 2300xxx，也不是
    已领档位列表——已领档位在 wishControl.activeRewarded）。已加载 Lua 不读该字段；按官方样本
    语义生成。旧档若仅存过档位 rewardId（2300xxx）则被忽略（不作为 finishWishReward）。
    """
    out: list[int] = []
    if not isinstance(rec, dict):
        return out
    ws_all = rec.get("wishState") if isinstance(rec.get("wishState"), dict) else {}
    for pid_s in sorted(ws_all, key=lambda x: int(x) if str(x).isdigit() else 0):
        st = ws_all.get(pid_s)
        if not isinstance(st, dict):
            continue
        slots = st.get("slots") if isinstance(st.get("slots"), dict) else {}
        for sid in sorted(slots, key=lambda x: int(x) if str(x).isdigit() else 0):
            ss = slots.get(sid)
            if not isinstance(ss, dict):
                continue
            try:
                v = int(ss.get("finishWishReward", 0) or 0)
            except Exception:
                v = 0
            if v > 0 and v not in out:
                out.append(v)
    if not out:
        # 兼容旧档：仅接受心愿目标 rewardId（2000xxx/2020xxx），忽略档位包 2300xxx 旧值。
        raw = rec.get("wishPoolRewardIdSet")
        if isinstance(raw, list):
            for x in raw:
                try:
                    v = int(x)
                except Exception:
                    continue
                if 2000000 <= v < 2030000 and v not in out:
                    out.append(v)
    return out


def total_recruit_count(rec: Any, pool_id: Any) -> int:
    """该池累计招募次数（extroByPool.totalRecruitCnt 优先，回退 poolTotal）。"""
    if not isinstance(rec, dict):
        return 0
    pid_s = str(int(pool_id))
    ebp = rec.get("extroByPool") if isinstance(rec.get("extroByPool"), dict) else {}
    st = ebp.get(pid_s)
    if isinstance(st, dict):
        try:
            return int(st.get("totalRecruitCnt", 0) or 0)
        except Exception:
            return 0
    pt = rec.get("poolTotal") if isinstance(rec.get("poolTotal"), dict) else {}
    try:
        return int(pt.get(pid_s, 0) or 0)
    except Exception:
        return 0


# ---- 552 下发 ---------------------------------------------------------------

def build_wish_control(rec: Any, pool_id: Any) -> bytes:
    """proto_WishRecruitInfo（extroInfo field12 wishControl）。

    slots 必须按 slotId 升序完整下发（客户端 GetWishConvertNum 以数组键=slotId 同时索引
    config.slotInfo 与 wishControl.slots）；未选心愿的槽位也发送（rewardId=0）。
    """
    cfg = wish_cfg(pool_id)
    if not cfg:
        return b""
    st = get_wish_state(rec, pool_id, create=False)
    out = proto.vint(1, int(st.get("wishId", cfg.get("wishId", 1)) or 1))
    for s in cfg.get("slots") or []:
        sid = str(int(s.get("slotId", 0) or 0))
        ss = (st.get("slots") or {}).get(sid) or _slot_state(s)
        out += proto.message(
            2,
            proto.vint(1, int(ss.get("slotId", 0) or 0))
            + proto.vint(2, int(ss.get("rewardId", 0) or 0))
            + proto.vint(3, int(ss.get("guaranteed", 0) or 0))
            + proto.vint(4, int(ss.get("addTimeSec", 0) or 0))
            + proto.vint(5, int(ss.get("beforeGua", 0) or 0))
            + proto.vint(6, int(ss.get("intoCount", 0) or 0))
            + proto.boolean(7, bool(ss.get("isFinishWish", False)))
            + proto.vint(8, int(ss.get("finishWishReward", 0) or 0)),
        )
    ar = [int(x) for x in (st.get("activeRewarded") or [])]
    if ar:
        out += proto.packed_varints(3, ar)
    return out


def describe_state(rec: Any, pool_id: Any) -> list[dict[str, Any]]:
    """用于日志：当前各心愿位状态摘要。"""
    try:
        st = get_wish_state(rec, pool_id, create=False)
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for sid in sorted(st.get("slots") or {}, key=lambda x: int(x)):
        ss = st["slots"][sid]
        out.append(
            {
                "slotId": int(ss.get("slotId", 0) or 0),
                "rewardId": int(ss.get("rewardId", 0) or 0),
                "beforeGua": int(ss.get("beforeGua", 0) or 0),
                "guaranteed": int(ss.get("guaranteed", 0) or 0),
                "intoCount": int(ss.get("intoCount", 0) or 0),
                "isFinishWish": bool(ss.get("isFinishWish", False)),
                "finishWishReward": int(ss.get("finishWishReward", 0) or 0),
            }
        )
    return out


# ---- 2199 选心愿 ------------------------------------------------------------

def _parse_wish_slots(fields: dict[int, list[Any]]) -> list[tuple[int, int]]:
    raw = fields.get(2)
    if raw is None:
        return []
    if isinstance(raw, (bytes, bytearray, dict)):
        raw = [raw]
    out: list[tuple[int, int]] = []
    for item in raw:
        if isinstance(item, (bytes, bytearray)):
            m = proto.as_dict(bytes(item))
        elif isinstance(item, dict):
            m = item
        else:
            continue
        out.append((int(proto.first_varint(m, 1, 0) or 0), int(proto.first_varint(m, 2, 0) or 0)))
    return out


def choose_wish(player: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """2199 ChooseRecruitWish_C2S：选择/切换心愿（未获得前可随时切换；完成后不可再选）。"""
    pool_id = int(proto.first_varint(fields, 1, 0) or 0)
    if not is_wish_pool(pool_id):
        return {"error": "WISH_POOL_INVALID", "pool_id": pool_id}
    cfg = wish_cfg(pool_id)
    slot_cfgs = {int(s["slotId"]): s for s in (cfg.get("slots") or [])}
    pairs = _parse_wish_slots(fields)
    if not pairs:
        return {"error": "WISH_SLOTS_EMPTY", "pool_id": pool_id}
    rec = player.hero_recruit if isinstance(player.hero_recruit, dict) else {}
    _ws = ensure_wish_season(rec) if isinstance(rec, dict) else {"season": "", "obtained": [], "everObtained": []}
    _is_season = int(pool_id) in SEASON_WISH_POOLS
    # 先整体校验，再落状态（避免部分写入）
    seen: set[int] = set()
    for sid, rid in pairs:
        if sid in seen:
            return {"error": "WISH_SLOT_DUPLICATE", "pool_id": pool_id, "slot_id": sid}
        seen.add(sid)
        if sid not in slot_cfgs:
            return {"error": "WISH_SLOT_INVALID", "pool_id": pool_id, "slot_id": sid}
        if rid != 0 and not any(int(c["rewardId"]) == rid for c in candidates_for_slot(pool_id, sid)):
            return {"error": "WISH_REWARD_INVALID", "pool_id": pool_id, "slot_id": sid, "reward_id": rid}
        if _is_season and rid != 0:
            if rid in (ws_ever := set(int(x) for x in (_ws.get("everObtained") or []))):
                return {
                    "error": "WISH_SEASON_HERO_USED",
                    "pool_id": pool_id,
                    "slot_id": sid,
                    "reward_id": rid,
                    "everObtained": sorted(ws_ever),
                }
            if len(_ws.get("obtained") or []) >= SEASON_HEROES_MAX:
                return {
                    "error": "WISH_SEASON_LIMIT",
                    "pool_id": pool_id,
                    "slot_id": sid,
                    "reward_id": rid,
                    "obtained": list(_ws.get("obtained") or []),
                    "limit": SEASON_HEROES_MAX,
                }
    st = get_wish_state(rec, pool_id, create=True)
    for sid, rid in pairs:
        ss = st["slots"][str(sid)]
        cap = int(slot_cfgs[sid].get("intoLimit", 0) or 0)
        if bool(ss.get("isFinishWish")) and cap > 0 and int(ss.get("intoCount", 0) or 0) >= cap:
            return {
                "error": "WISH_CONVERT_MAX",
                "pool_id": pool_id,
                "slot_id": sid,
                "intoCount": int(ss.get("intoCount", 0) or 0),
                "intoLimit": cap,
            }
    now = int(time.time())
    changed: list[dict[str, Any]] = []
    for sid, rid in pairs:
        ss = st["slots"][str(sid)]
        cap = int(slot_cfgs[sid].get("intoLimit", 0) or 0)
        old = int(ss.get("rewardId", 0) or 0)
        if bool(ss.get("isFinishWish")):
            # 已完成但未达 intoLimit（如 330 技能心愿 intoLimit=2）：重新开启一轮心愿（自建）
            if rid == 0:
                return {"error": "WISH_SLOT_FINISHED", "pool_id": pool_id, "slot_id": sid}
            ss["isFinishWish"] = False
            ss["beforeGua"] = 0
            ss["finishWishReward"] = 0
            ss["rewardId"] = int(rid)
            ss["addTimeSec"] = now
            changed.append({"slotId": sid, "rewardId": int(rid), "action": "reopen"})
            continue
        if rid == 0:
            if old != 0:
                ss["rewardId"] = 0
                ss["addTimeSec"] = 0
                # 清空心愿：保留已累计积分（官方“心愿积分”属于卡池/许愿进度，切换不重置为自建语义）
                changed.append({"slotId": sid, "rewardId": 0, "action": "clear"})
            continue
        if old != int(rid):
            ss["rewardId"] = int(rid)
            ss["addTimeSec"] = now
            changed.append({"slotId": sid, "rewardId": int(rid), "action": "change" if old else "select"})
        elif int(ss.get("addTimeSec", 0) or 0) == 0:
            ss["addTimeSec"] = now
    rec["wishState"] = rec.get("wishState") if isinstance(rec.get("wishState"), dict) else {}
    rec["wishState"][str(pool_id)] = st
    rec["wishPoolRewardIdSet"] = wish_reward_id_set(rec)
    player.hero_recruit = rec
    return {
        "pool_id": pool_id,
        "slots": describe_state(rec, pool_id),
        "changed": changed,
        "requested": [{"slotId": s, "rewardId": r} for s, r in pairs],
        "activeRewarded": list(st.get("activeRewarded") or []),
    }


# ---- 2205 领档位奖励 --------------------------------------------------------

def claim_active_reward(player: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """2205 GetWishRecruitActiveReward_C2S：领取心愿档位奖励（进度/档位奖励）。

    客户端把 activeRewardInfo[index].recruitCnt 作为 rewardIndex 发送（L2711），本函数按
    recruitCnt 阈值匹配；同时兼容直接发 1-based 索引。校验：池/档位存在、未重复领取、该池
    累计招募次数 >= recruitCnt。成功后按官方 RewardConfData 奖励包入包并持久化。
    """
    pool_id = int(proto.first_varint(fields, 1, 0) or 0)
    key = int(proto.first_varint(fields, 2, 0) or 0)
    if not is_wish_pool(pool_id):
        return {"error": "WISH_POOL_INVALID", "pool_id": pool_id, "key": key}
    cfg = wish_cfg(pool_id)
    tiers = list(cfg.get("activeRewardInfo") or [])
    if not tiers:
        return {"error": "WISH_REWARD_INVALID", "pool_id": pool_id, "key": key}
    by_thr = {int(t["recruitCnt"]): t for t in tiers}
    tier: dict[str, Any] | None = None
    matched = ""
    if key in by_thr:
        tier = by_thr[key]
        matched = "recruitCnt"
    elif 1 <= key <= len(tiers):
        tier = tiers[key - 1]
        matched = "index1"
    else:
        return {"error": "WISH_REWARD_INVALID", "pool_id": pool_id, "key": key}
    thr = int(tier["recruitCnt"])
    reward_id = int(tier["rewardId"])
    rec = player.hero_recruit if isinstance(player.hero_recruit, dict) else {}
    st = get_wish_state(rec, pool_id, create=True)
    if thr in [int(x) for x in (st.get("activeRewarded") or [])]:
        return {
            "error": "WISH_REWARD_CLAIMED",
            "pool_id": pool_id,
            "key": key,
            "recruitCnt": thr,
            "rewardId": reward_id,
        }
    total = total_recruit_count(rec, pool_id)
    if total < thr:
        return {
            "error": "WISH_REWARD_NOT_REACHED",
            "pool_id": pool_id,
            "key": key,
            "recruitCnt": thr,
            "total": total,
            "rewardId": reward_id,
        }
    items = [[int(a), int(b)] for a, b in (tier.get("items") or [])]
    granted: list[dict[str, int]] = []
    for iid, num in items:
        if iid <= 0 or num <= 0:
            continue
        player_data.add_item(player, iid, num)
        granted.append({"id": iid, "n": num})
    if not granted:
        return {"error": "WISH_REWARD_EMPTY", "pool_id": pool_id, "key": key, "recruitCnt": thr}
    st.setdefault("activeRewarded", [])
    if thr not in st["activeRewarded"]:
        st["activeRewarded"].append(thr)
    st["activeRewarded"] = sorted(int(x) for x in st["activeRewarded"])
    rec["wishState"] = rec.get("wishState") if isinstance(rec.get("wishState"), dict) else {}
    rec["wishState"][str(pool_id)] = st
    # wishPoolRewardIdSet = finishWishReward 汇总（官方 552 样本语义；领档位不改变该集合）
    rec["wishPoolRewardIdSet"] = wish_reward_id_set(rec)
    wset = list(rec["wishPoolRewardIdSet"])
    player.hero_recruit = rec
    return {
        "pool_id": pool_id,
        "key": key,
        "matched": matched,
        "tier_index": tiers.index(tier) + 1,
        "recruitCnt": thr,
        "rewardId": reward_id,
        "total": total,
        "granted": granted,
        "activeRewarded": list(st["activeRewarded"]),
        "reward_id_set": list(wset),
    }
