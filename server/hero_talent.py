# -*- coding: utf-8 -*-
"""Round 147（D15）：英雄天赋（统兵之才 8 节点）激活。

官方依据与边界：
- `HeroTalentConfData.pbin`（98KB）为 AOEPBIN 不可解密；本表的节点名/描述/需求等级/前置/
  “消耗任意紫色/橙色信物”数量由实机 `Menu_HeroTalentMain` 逐节点读取（`server/hero_talent.json`），
  talentId 由 1213 抓包确认（曹操 18 / 腓力四世 16 的节点 I 均为 talentId=1 → 树全局共享）。
- 1213 `ActivateHeroTalent_C2S{1:heroId, 2:talentId, 3:repeated ItemInfo{1:id,2:num}, 4:traitId}`
  由 `Menu_HeroTalentActive` 的「一键放入/选择信物」+「激活」发出（实机抓包：
  `10 01 08 12 1a 06 08 d9b301 10 02` = talentId=1, heroId=18, items=[{23001,2}]）。
- 本服规则（官方对照 ⚠️）：等级/前置/信物颜色与数量按 UI 原文校验；实际扣客户端所选 items；
  状态存 hero["talents"]=[{id, activate, specialTalentTrait, level}]，552 以 proto_Hero.talent(18)
  下发（空则发 talent_is_cleared(4018)=true 清缓存）；`talent_cost` 记录已消耗信物备查（重置待后续）。
- 天赋效果数值（谋略+20、全属性加成等）由客户端按本地配置显示/战斗计算，本服不改属性公式；
  实机以属性面板是否自动变化观察（见证据文档）。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import proto

_HERE = Path(__file__).resolve().parent
_TREE = json.loads((_HERE / "hero_talent.json").read_text(encoding="utf-8"))
_TOKENS_DOC = json.loads((_HERE / "talent_tokens.json").read_text(encoding="utf-8"))
_TRAITS_DOC = json.loads((_HERE / "talent_traits.json").read_text(encoding="utf-8"))

TOKENS: dict[int, int] = {int(k): int(v) for k, v in (_TOKENS_DOC.get("tokens") or {}).items()}
TALENTS: dict[int, dict[str, Any]] = {int(t["talentId"]): t for t in (_TREE.get("talents") or [])}
OVERRIDES: dict[str, dict[str, dict[str, Any]]] = _TREE.get("overrides") or {}
TRAIT_IDS: frozenset[int] = frozenset(int(x) for x in (_TRAITS_DOC.get("traits") or []))
TREE_NAME = str(_TREE.get("treeName") or "")
COLOR_QUALITY: dict[str, int] = {str(k): int(v) for k, v in (_TREE.get("colors") or {}).items()}
COLOR_LABEL = {4: "任意紫色信物", 5: "任意橙色信物"}


def token_quality(item_id: Any) -> int:
    """官方 ItemConfData type 77/78 信物品质：4=紫、5=橙；非信物返回 0。"""
    try:
        return int(TOKENS.get(int(item_id), 0) or 0)
    except Exception:
        return 0


def is_token(item_id: Any) -> bool:
    return token_quality(item_id) in (4, 5)


def hero_talents(h: Any) -> list[dict[str, Any]]:
    """规整英雄已激活天赋：list[{id, activate, specialTalentTrait, level}]（按 id 升序、去重）。"""
    out: list[dict[str, Any]] = []
    raw = h.get("talents") if isinstance(h, dict) else None
    if not isinstance(raw, list):
        return out
    seen: set[int] = set()
    for t in raw:
        if isinstance(t, dict):
            try:
                tid = int(t.get("id", 0) or 0)
            except Exception:
                tid = 0
            if tid <= 0 or tid in seen:
                continue
            seen.add(tid)
            try:
                lv = max(1, int(t.get("level", 1) or 1))
            except Exception:
                lv = 1
            try:
                sp = int(t.get("specialTalentTrait", 0) or 0)
            except Exception:
                sp = 0
            out.append(
                {
                    "id": tid,
                    "activate": bool(t.get("activate", True)),
                    "specialTalentTrait": sp,
                    "level": lv,
                }
            )
        else:
            try:
                tid = int(t)
            except Exception:
                continue
            if tid <= 0 or tid in seen:
                continue
            seen.add(tid)
            out.append({"id": tid, "activate": True, "specialTalentTrait": 0, "level": 1})
    out.sort(key=lambda x: x["id"])
    return out


def active_ids(h: Any) -> set[int]:
    return {int(t["id"]) for t in hero_talents(h) if t["activate"]}


def talent_config(talent_id: Any, hero_id: Any = None) -> dict[str, Any]:
    """节点配置（含按英雄覆盖的描述；实机：腓力四世(16) 节点 V 与曹操(18) 描述不同）。"""
    cfg = dict(TALENTS.get(int(talent_id or 0)) or {})
    if cfg and hero_id is not None:
        ov = (OVERRIDES.get(str(int(hero_id))) or {}).get(str(int(talent_id))) or {}
        if isinstance(ov, dict):
            cfg.update(ov)
    return cfg


def target_hero(p: Any, hero_id: Any) -> dict[str, Any] | None:
    try:
        hid = int(hero_id)
    except Exception:
        return None
    for h in getattr(p, "heroes", None) or []:
        if int(h.get("id", 0)) == hid:
            return h
    return None


def activate_talent(
    p: Any, hero_id: Any, talent_id: Any, items: list[tuple[int, int]], trait_id: Any = 0
) -> tuple[bool, str, dict[str, Any]]:
    """1213 ActivateHeroTalent：校验（英雄/天赋/等级/前置/信物颜色与数量）→ 扣信物 → 记录天赋。

    ``items``：客户端发来的 [(itemId, num)]（ItemInfo）；成功返回 (True, "", info)。
    """
    hero = target_hero(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {"heroId": int(hero_id or 0)}
    try:
        tid = int(talent_id or 0)
    except Exception:
        tid = 0
    cfg = TALENTS.get(tid)
    if cfg is None:
        return False, "TALENT_INVALID", {"talentId": tid}
    active = active_ids(hero)
    if tid in active:
        return False, "TALENT_ALREADY_ACTIVE", {"heroId": int(hero_id), "talentId": tid}
    lv = int(hero.get("level", 1) or 1)
    req_level = int(cfg.get("reqLevel", 0) or 0)
    if lv < req_level:
        return False, "TALENT_LEVEL_NOT_ENOUGH", {
            "heroId": int(hero_id), "talentId": tid, "level": lv, "reqLevel": req_level,
        }
    prereq = int(cfg.get("prereq", 0) or 0)
    if prereq > 0 and prereq not in active:
        return False, "TALENT_PREREQ_NOT_MET", {
            "heroId": int(hero_id), "talentId": tid, "prereq": prereq,
        }
    cost_count = int(cfg.get("costCount", 0) or 0)
    need_quality = COLOR_QUALITY.get(str(cfg.get("costColor", "")), 0)
    try:
        trait = int(trait_id or 0)
    except Exception:
        trait = -1
    if trait < 0 or (trait != 0 and trait not in TRAIT_IDS):
        return False, "TALENT_TRAIT_INVALID", {"talentId": tid, "traitId": trait_id}
    if not items:
        return False, "TALENT_ITEM_EMPTY", {"heroId": int(hero_id), "talentId": tid}
    need: dict[int, int] = {}
    for raw_id, raw_n in items:
        try:
            iid, n = int(raw_id or 0), int(raw_n or 0)
        except Exception:
            return False, "ITEM_INVALID", {"itemId": raw_id, "num": raw_n}
        if iid <= 0 or n <= 0:
            return False, "ITEM_INVALID", {"itemId": iid, "num": n}
        q = token_quality(iid)
        if q not in (4, 5):
            return False, "TALENT_ITEM_INVALID", {"itemId": iid, "needQuality": need_quality}
        if q != need_quality:
            return False, "TALENT_ITEM_COLOR_MISMATCH", {
                "itemId": iid, "quality": q, "needQuality": need_quality,
            }
        need[iid] = need.get(iid, 0) + n
    got = sum(need.values())
    if got != cost_count:
        return False, "TALENT_ITEM_COUNT_MISMATCH", {
            "talentId": tid, "got": got, "need": cost_count,
        }
    for iid, n in need.items():
        have = int((p.items or {}).get(str(iid), 0) or 0)
        if have < n:
            return False, "ITEM_NOT_ENOUGH", {"itemId": iid, "need": n, "have": have}
    # 全部校验通过 → 扣信物并记录天赋（不部分写入）
    for iid, n in need.items():
        cur = int((p.items or {}).get(str(iid), 0) or 0)
        new = cur - n
        if new <= 0:
            p.items.pop(str(iid), None)
        else:
            p.items[str(iid)] = new
    talents = hero_talents(hero)
    talents.append({"id": tid, "activate": True, "specialTalentTrait": trait, "level": 1})
    hero["talents"] = talents
    cost_book = hero.get("talent_cost") if isinstance(hero.get("talent_cost"), dict) else {}
    cost_book[str(tid)] = [[iid, n] for iid, n in sorted(need.items())]
    hero["talent_cost"] = cost_book
    return True, "", {
        "heroId": int(hero_id),
        "talentId": tid,
        "name": cfg.get("name", ""),
        "index": cfg.get("index"),
        "color": cfg.get("costColor"),
        "quality": need_quality,
        "traitId": trait,
        "consumed": [[iid, n] for iid, n in sorted(need.items())],
        "active": sorted(active | {tid}),
        "count": len(talents),
    }


def proto_fields(h: Any) -> bytes:
    """proto_Hero.talent(18) repeated proto_HeroTalent{1:id,2:activate,3:specialTalentTrait,4:level}。

    空列表时发 talent_is_cleared(4018)=true（552 对 repeated 为合并语义，需显式清客户端缓存）。
    """
    out = bytearray()
    talents = hero_talents(h)
    for t in talents:
        out += proto.message(
            18,
            proto.vint(1, int(t["id"]))
            + proto.vint(2, 1 if t["activate"] else 0)
            + proto.vint(3, int(t["specialTalentTrait"]))
            + proto.vint(4, int(t["level"])),
        )
    if not talents:
        out += proto.boolean(4018, True)
    return bytes(out)
