# -*- coding: utf-8 -*-
"""Round 153（D17 剩余）：英雄重置扩展协议——1948 / 2936 / 1219 / 1905。

四个协议在 R148–R152 均未实现（D17 剩余项）；客户端 UI 入口本轮未定位（保持单测 + ⚠️，如实），
服务端按可读 proto/文案还原状态与回包：

- **1948 ResetHeroSoldierType {1:heroId, 2:soldierType} → 1949（空）+ 552**：
  重置英雄兵种选择（proto_Hero.selectSoldierAndStyleInfo(51) 的 selectSoldierCnt /
  nextSelectSoldierTagSec）。自建规则 ⚠️：把 hero.select_soldier.soldierType 设为给定
  soldierType（0..5 合法）；selectSoldierCnt += 1；nextSelectSoldierTagSec = now + 3600（1h 冷却，
  对应文案“重置后{1}内不可重新重置”）；不扣费。
- **2936 ResetHeroInbornAbility {1:heroId} → 2937（空）+ 552**：
  重置英雄先天能力（proto_Hero.inbornAbilibyInfo(52) proto_InbornAbilibyInfo{1:total,
  2:used, 3:inbornAbiliby[], 4:resetTimes, 5:nextCanResetTimeSec, 6:version}）。自建规则 ⚠️：
  used→0、inbornAbiliby 清空（返还 used 点）、resetTimes += 1、nextCanResetTimeSec = now + 86400
  （1 天冷却；冷却中拒绝 INBORN_RESET_CD）；total 保留。
- **1219 ResetInherentHeroSkill {1:skillId, 2:heroId, 3:coinType} → 1220（空）+ 552**：
  重置固有技能等级（proto_Hero.skill(7).level）。依据客户端文案：
  `Hero_Inherent_Reset_Fail`/`Hero_Skill_Unload_Fail`“3技能是1级默认技能或处于未装配时，才能重置
  固有技能/装配了3技能时无法重置固有技能” → 要求该英雄额外装配槽（第三技能）为空或其技能等级均 ≤1；
  返还该固有技能升级累计投入技能点（`hero_skill_spent_points`，品质口径同 1024/R132），等级→1。
  `coinType` 语义未还原：仅记录不扣费 ⚠️（自建）。
- **1905 ResetEquipSkill {1:skillId, 2:heroId, 3:coinType} → 1906（空）+ 552**：
  重置装配（额外槽）技能等级：要求 skillId 在该英雄额外装配槽中；返还该技能升级累计技能点、等级→1，
  **保持装配**（是否应卸下未从文案确认，自建 ⚠️）；`coinType` 仅记录不扣费 ⚠️。
"""
from __future__ import annotations

import time
from typing import Any

import player_data as pd

#: 自建冷却：兵种重置 1h（文案“重置后{1}内不可重新重置”），先天能力重置 1 天
SOLDIER_RESET_CD_SECS = 3600
INBORN_RESET_CD_SECS = 86400


def _hero(p: Any, hero_id: int) -> dict[str, Any] | None:
    return next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)


def reset_hero_soldier_type(
    p: Any, hero_id: int, soldier_type: int, now_s: int | None = None
) -> tuple[bool, str, dict[str, Any]]:
    """1948 ResetHeroSoldierType：重置英雄兵种选择（自建规则见模块说明）。"""
    hero = _hero(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    st = int(soldier_type or 0)
    if st < 0 or st > 5:
        return False, "SOLDIER_TYPE_INVALID", {}
    now = int(time.time()) if now_s is None else int(now_s)
    sel = hero.get("select_soldier") if isinstance(hero.get("select_soldier"), dict) else {}
    sel["soldierType"] = st
    sel["selectSoldierCnt"] = int(sel.get("selectSoldierCnt", 0) or 0) + 1
    sel["nextSelectSoldierTagSec"] = now + SOLDIER_RESET_CD_SECS
    hero["select_soldier"] = sel
    return True, "", {
        "heroId": int(hero_id),
        "soldierType": st,
        "selectSoldierCnt": int(sel["selectSoldierCnt"]),
        "nextSelectSoldierTagSec": int(sel["nextSelectSoldierTagSec"]),
    }


def reset_hero_inborn_ability(
    p: Any, hero_id: int, now_s: int | None = None
) -> tuple[bool, str, dict[str, Any]]:
    """2936 ResetHeroInbornAbility：重置英雄先天能力（自建规则见模块说明）。"""
    hero = _hero(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    now = int(time.time()) if now_s is None else int(now_s)
    ib = hero.get("inborn_ability") if isinstance(hero.get("inborn_ability"), dict) else {}
    if int(ib.get("nextCanResetTimeSec", 0) or 0) > now:
        return False, "INBORN_RESET_CD", {"nextCanResetTimeSec": int(ib.get("nextCanResetTimeSec", 0) or 0)}
    total = int(ib.get("totalInbornAbilibyPoint", 0) or 0)
    used = int(ib.get("usedInbornAbilibyPoint", 0) or 0)
    talents = list(ib.get("inbornAbiliby") or [])
    ib["totalInbornAbilibyPoint"] = total
    ib["usedInbornAbilibyPoint"] = 0
    ib["inbornAbiliby"] = []
    rt = int(ib.get("resetTimes", 0) or 0) + 1
    ib["resetTimes"] = rt
    ib["nextCanResetTimeSec"] = now + INBORN_RESET_CD_SECS
    ib.setdefault("version", 1)
    hero["inborn_ability"] = ib
    return True, "", {
        "heroId": int(hero_id),
        "total": total,
        "refundPoints": used,
        "clearedTalents": len(talents),
        "resetTimes": rt,
        "nextCanResetTimeSec": int(ib["nextCanResetTimeSec"]),
    }


def _skill_level(p: Any, skill_id: int) -> tuple[dict[str, Any] | None, int]:
    sk = next((s for s in (getattr(p, "skills", None) or []) if int(s.get("id", 0)) == int(skill_id)), None)
    if sk is None:
        return None, 0
    return sk, max(1, int(sk.get("level", 1) or 1))


def reset_inherent_hero_skill(
    p: Any, skill_id: int, hero_id: int, coin_type: int = 0
) -> tuple[bool, str, dict[str, Any]]:
    """1219 ResetInherentHeroSkill：重置英雄固有技能（等级→1，返还技能点；自建规则见模块说明）。"""
    hero = _hero(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    base = [int(s) for s in pd.HERO_SKILLS.get(int(hero_id), [])]
    inh = int(base[1]) if len(base) > 1 else 0
    if inh <= 0:
        return False, "SKILL_NOT_INHERENT", {}
    sid = int(skill_id or 0) or inh
    if sid != inh:
        return False, "SKILL_NOT_INHERENT", {}
    # 文案：3 技能是 1 级默认技能或处于未装配时，才能重置固有技能
    extras = [int(s) for s in pd.hero_equipped_skills(hero) if int(s) not in base]
    for es in extras:
        _esk, elv = _skill_level(p, es)
        if elv > 1:
            return False, "INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL", {"equipSkill": es, "level": elv}
    sk, cur = _skill_level(p, sid)
    if sk is None or cur <= 1:
        return False, "SKILL_AT_MIN_LEVEL", {"skillId": sid, "level": cur}
    refund = int(pd.hero_skill_spent_points(cur, pd.hero_skill_quality(sid)))
    sk["level"] = 1
    p.skill_points = int(p.skill_points) + refund
    return True, "", {
        "skillId": sid,
        "heroId": int(hero_id),
        "fromLevel": cur,
        "toLevel": 1,
        "refundPoints": refund,
        "coinType": int(coin_type or 0),
        "coinSpent": 0,
        "skillPoints": int(p.skill_points),
    }


def reset_equip_skill(
    p: Any, skill_id: int, hero_id: int, coin_type: int = 0
) -> tuple[bool, str, dict[str, Any]]:
    """1905 ResetEquipSkill：重置英雄额外装配槽技能（等级→1，返还技能点；自建规则见模块说明）。"""
    hero = _hero(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    base = [int(s) for s in pd.HERO_SKILLS.get(int(hero_id), [])]
    extras = [int(s) for s in pd.hero_equipped_skills(hero) if int(s) not in base]
    sid = int(skill_id or 0)
    if sid <= 0 or sid not in extras:
        return False, "SKILL_NOT_EQUIPPED", {}
    sk, cur = _skill_level(p, sid)
    if sk is None or cur <= 1:
        return False, "SKILL_AT_MIN_LEVEL", {"skillId": sid, "level": cur}
    refund = int(pd.hero_skill_spent_points(cur, pd.hero_skill_quality(sid)))
    sk["level"] = 1
    p.skill_points = int(p.skill_points) + refund
    return True, "", {
        "skillId": sid,
        "heroId": int(hero_id),
        "fromLevel": cur,
        "toLevel": 1,
        "refundPoints": refund,
        "coinType": int(coin_type or 0),
        "coinSpent": 0,
        "skillPoints": int(p.skill_points),
        "stillEquipped": True,
    }
