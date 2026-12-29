# -*- coding: utf-8 -*-
"""Round 154（D15 后续）：英雄天赋核心协议 841 / 843（服务端实现+单测；UI 入口未定位 ⚠️）。

数据模型（`server/player_data.py` 新增 `Player.talent_cores`；552 `userAttr.heroInfo(25)` 下发）：
- 552 `proto_HeroInfo.talentCoreItem(4) repeated proto_HeroTalentCoreItem{1:id, 2:confId, 3:level,
  4:exp, 5:subAttrId, 6:bindHeroId}`；空时发 `talentCoreItem_is_cleared(4004)=true`。
- 协议（`cs_hero.pb`）：
  - **841 `HeroTalentCorePositionSet {1:heroId, 2:talentId, 3:coreItemId} → 842（空）+ 552**：
    把天赋核心 `coreItemId` 镶嵌/绑定到英雄 `heroId` 的 `talentId` 节点。自建 ⚠️：每个 (hero,talent)
    节点只保留一个核心（旧核心解绑 bindHeroId→0）；一个核心只能绑一个位置（重新镶嵌时改绑）。
    `talentId` 合法范围 1..8（与 R147 天赋 8 节点一致）。注意：`proto_HeroTalentCoreItem` 官方字段
    无 talentId/节点位（仅 bindHeroId），节点映射仅服务端内部保存，客户端如何展示节点位未确认 ⚠️。
  - **843 `HeroTalentCoreEat {1:coreItemId, 2:repeated foodCoreItemId} → 844（空）+ 552**：
    核心吞噬升级。自建规则 ⚠️（官方数值 AOEPBIN 不可读）：每个狗粮提供 `100 × 狗粮等级` 经验；
    升到下一级需 `100 × 当前等级` 经验；等级上限 10；狗粮必须未绑定（bindHeroId=0）、不可重复、
    不可吃自己；吞噬后狗粮从背包移除。
- 839 `HeroTalentReset` / 5294+ `HeroAwaken*`：协议 schema 在已抽取 `apk_net_pb` 中不存在
  （仅 ResKeywords/pc_proto_ids 有名字）→ 无法按官方字段实现，保持未实现 ⚠️。
"""
from __future__ import annotations

from typing import Any

CORE_MAX_LEVEL = 10
CORE_GAIN_PER_LEVEL = 100  # 狗粮经验 = 100 × 狗粮等级（自建 ⚠️）
CORE_LEVEL_UP_EXP = 100  # 当前等级 L 升 L+1 需 100 × L 经验（自建 ⚠️）
TALENT_NODE_IDS = (1, 2, 3, 4, 5, 6, 7, 8)


def _cores(p: Any) -> list[dict[str, Any]]:
    c = getattr(p, "talent_cores", None)
    return c if isinstance(c, list) else []


def _exp_to_next(level: int) -> int:
    return CORE_LEVEL_UP_EXP * max(1, int(level))


def set_core_position(
    p: Any, hero_id: int, talent_id: int, core_item_id: int
) -> tuple[bool, str, dict[str, Any]]:
    """841 HeroTalentCorePositionSet：天赋核心镶嵌到英雄天赋节点（自建规则见模块说明）。"""
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    tid = int(talent_id or 0)
    if tid not in TALENT_NODE_IDS:
        return False, "TALENT_NOT_FOUND", {}
    cores = _cores(p)
    cid = int(core_item_id or 0)
    core = next((c for c in cores if int(c.get("id", 0)) == cid), None)
    if cid <= 0 or core is None:
        return False, "CORE_NOT_FOUND", {}
    replaced = 0
    for c in cores:
        if c is core:
            continue
        if int(c.get("bindHeroId", 0) or 0) == int(hero_id) and int(c.get("talentId", 0) or 0) == tid:
            replaced = int(c.get("id", 0) or 0)
            c["bindHeroId"] = 0
            c["talentId"] = 0
    old_hero = int(core.get("bindHeroId", 0) or 0)
    old_tid = int(core.get("talentId", 0) or 0)
    core["bindHeroId"] = int(hero_id)
    core["talentId"] = tid
    p.talent_cores = cores
    return True, "", {
        "heroId": int(hero_id),
        "talentId": tid,
        "coreItemId": cid,
        "replacedCore": replaced,
        "previousBind": {"heroId": old_hero, "talentId": old_tid},
    }


def eat_core(
    p: Any, core_item_id: int, food_ids: list[int]
) -> tuple[bool, str, dict[str, Any]]:
    """843 HeroTalentCoreEat：天赋核心吞噬狗粮升级（自建数值见模块说明）。"""
    cores = _cores(p)
    cid = int(core_item_id or 0)
    core = next((c for c in cores if int(c.get("id", 0)) == cid), None)
    if cid <= 0 or core is None:
        return False, "CORE_NOT_FOUND", {}
    ids = [int(x) for x in (food_ids or []) if int(x or 0) > 0]
    if not ids:
        return False, "NO_FOOD_CORE", {}
    if cid in ids:
        return False, "FOOD_IS_SELF", {}
    seen: set[int] = set()
    foods: list[dict[str, Any]] = []
    for fid in ids:
        if fid in seen:
            return False, "FOOD_DUPLICATE", {"foodId": fid}
        seen.add(fid)
        f = next((c for c in cores if int(c.get("id", 0)) == fid), None)
        if f is None:
            return False, "FOOD_NOT_FOUND", {"foodId": fid}
        if int(f.get("bindHeroId", 0) or 0) > 0:
            return False, "FOOD_BOUND", {"foodId": fid}
        foods.append(f)
    gain = 0
    for f in foods:
        gain += max(1, int(f.get("level", 1) or 1)) * CORE_GAIN_PER_LEVEL
        cores.remove(f)
    exp = int(core.get("exp", 0) or 0) + gain
    lv = max(1, int(core.get("level", 1) or 1))
    ups = 0
    while lv < CORE_MAX_LEVEL and exp >= _exp_to_next(lv):
        exp -= _exp_to_next(lv)
        lv += 1
        ups += 1
    if lv >= CORE_MAX_LEVEL:
        exp = 0
    core["level"] = lv
    core["exp"] = exp
    p.talent_cores = cores
    return True, "", {
        "coreItemId": cid,
        "gainExp": gain,
        "level": lv,
        "exp": exp,
        "levelUps": ups,
        "consumed": [int(f.get("id", 0) or 0) for f in foods],
        "remaining": len(cores),
    }
