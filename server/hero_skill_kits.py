# -*- coding: utf-8 -*-
"""Round 132：把合并技能（CombatHeroSkillConf_24_merge）的参数接入战斗模拟器（battle.Skill）。

范围（如实）：
- 12 个合并技能中，**5 个**（均为“直接伤害/额外普攻”类，类型与触发概率已实机读数）
  建成真实 ``battle.Skill``，系数/无视防御来自合并表 f17 参数（随技能等级 1..10 变化）：

  | 技能 | 名称 | 实机类型/触发概率 | 参数映射（占位符 -> Skill 字段） |
  |---|---|---|---|
  | 200256 | 碎旌饮沙 | 追击 26%（r2033） | ignore_defense={2:0}（Lv1 27.75%→Lv10 48.00%）；额外普通攻击倍率 1.0 |
  | 200263 | 顺德明辉 | 主动 41%（r2049） | multiplier={0:0}%（Lv1 92.50%→Lv10 160.00%），谋略 |
  | 200264 | 漠北扬威 | 追击 36%（r2050） | multiplier={0:0}%（Lv1 92.50%→Lv10 160.00%），武力 |
  | 200269 | 狂戟碎穹 | 追击 36%（r2051） | multiplier={1:0}%（Lv1 86.00%→Lv10 149.00%），武力 |
  | 200300 | 云龙风虎 | 追击 30%（r2052） | multiplier={0:0}%（Lv1 61.00%→Lv10 106.00%），武力 |

- 其余 **7 个**（200258 封经断络 / 200259 焰锁江流 / 200265 明空凰姿 / 200275 破釜反戈 /
  200276 雄姿英发 / 200279 龙行沛泽 / 200289 栖凤悲歌）为被动/条件/反击/异常状态/连击/驱散类，
  当前 battle.py 引擎无对应机制 → **仅数据与描述接入（data-only）**，不伪造战斗效果（见
  ``MERGE_DATA_ONLY_IDS``）。

- 说明：各技能描述中的附加效果（暴击率提升、减伤、连击、概率再次释放等）本轮未在引擎中建模；
  触发概率取自实机 UI（非本表字段）；这些均在清单/证据中如实标注为自建映射。
"""
from __future__ import annotations

from typing import Any

import battle
import hero_skill_merge as HSM


# 实机读数的技能类型 / 触发概率 + 主伤害参数占位符（占位符 -> 合并表 entries[N].params[i]）
MERGE_KIT_META: dict[int, dict[str, Any]] = {
    200256: {
        "kind": battle.SkillKind.PURSUIT,
        "proc_chance": 0.26,
        "attack_type": "adaptive",
        "multiplier_placeholder": None,   # 额外普通攻击：倍率 1.0
        "ignore_defense_placeholder": (2, 0),
        "ui": "追击 26%（r2033）",
    },
    200263: {
        "kind": battle.SkillKind.ACTIVE,
        "proc_chance": 0.41,
        "attack_type": "strategy",
        "multiplier_placeholder": (0, 0),
        "ui": "主动 41%（r2049）",
    },
    200264: {
        "kind": battle.SkillKind.PURSUIT,
        "proc_chance": 0.36,
        "attack_type": "force",
        "multiplier_placeholder": (0, 0),
        "ui": "追击 36%（r2050）",
    },
    200269: {
        "kind": battle.SkillKind.PURSUIT,
        "proc_chance": 0.36,
        "attack_type": "force",
        "multiplier_placeholder": (1, 0),
        "ui": "追击 36%（r2051）",
    },
    200300: {
        "kind": battle.SkillKind.PURSUIT,
        "proc_chance": 0.30,
        "attack_type": "force",
        "multiplier_placeholder": (0, 0),
        "ui": "追击 30%（r2052）",
    },
}

MERGE_MODELED_IDS: tuple[int, ...] = tuple(MERGE_KIT_META)
MERGE_DATA_ONLY_IDS: tuple[int, ...] = tuple(
    sid for sid in HSM.merge_skill_ids() if sid not in MERGE_KIT_META
)


def merge_skill_coeffs(skill_id: int, level: int = 1) -> dict[str, Any]:
    """Merged-config coefficients of one modeled skill at a skill level (for logs/tests)."""
    meta = MERGE_KIT_META.get(int(skill_id))
    if not meta:
        return {}
    sid = int(skill_id)
    out: dict[str, Any] = {
        "skillId": sid,
        "name": str((HSM.get_skill(sid) or {}).get("name", "")),
        "level": max(1, min(10, int(level or 1))),
        "kind": meta["kind"].value,
        "procChance": meta["proc_chance"],
        "attackType": meta["attack_type"],
    }
    mph = meta.get("multiplier_placeholder")
    if mph:
        v = HSM.param_raw(sid, mph[0], mph[1], level)
        out["multiplier"] = round(float(v or 0.0), 6)
        out["multiplierPlaceholder"] = f"{{{mph[0]}:{mph[1]}}}%"
    else:
        out["multiplier"] = 1.0
        out["multiplierPlaceholder"] = "extra-normal-attack"
    iph = meta.get("ignore_defense_placeholder")
    if iph:
        v = HSM.param_raw(sid, iph[0], iph[1], level)
        out["ignoreDefense"] = round(float(v or 0.0), 6)
        out["ignoreDefensePlaceholder"] = f"{{{iph[0]}:{iph[1]}}}%"
    return out


def merge_skill_object(skill_id: int, level: int = 1) -> battle.Skill | None:
    """Build a real ``battle.Skill`` from merged config for a modeled skill."""
    meta = MERGE_KIT_META.get(int(skill_id))
    if not meta:
        return None
    sid = int(skill_id)
    c = merge_skill_coeffs(sid, level)
    return battle.Skill(
        id=sid,
        name=c["name"],
        kind=meta["kind"],
        effect=battle.EffectKind.DAMAGE,
        target=battle.TargetKind.SINGLE,
        multiplier=float(c["multiplier"]),
        proc_chance=float(meta["proc_chance"]),
        attack_type=str(meta["attack_type"]),
        can_crit=True,
        ignore_defense=float(c.get("ignoreDefense", 0.0)),
    )


def merge_kits_for(equipped_skill_ids: list[int], skill_levels: dict[int, int] | None = None) -> list[battle.Skill]:
    """Merge-derived battle skills for the hero's equipped merge skills (modeled ones only)."""
    levels = {int(k): int(v) for k, v in (skill_levels or {}).items()}
    out: list[battle.Skill] = []
    for raw in equipped_skill_ids or []:
        sid = int(raw)
        if sid not in MERGE_KIT_META:
            continue
        sk = merge_skill_object(sid, levels.get(sid, 1))
        if sk is not None:
            out.append(sk)
    return out


def merge_kit_summary(equipped_skill_ids: list[int], skill_levels: dict[int, int] | None = None) -> list[dict[str, Any]]:
    """Log/test friendly list: one row per modeled merge skill equipped by a hero."""
    levels = {int(k): int(v) for k, v in (skill_levels or {}).items()}
    rows: list[dict[str, Any]] = []
    for raw in equipped_skill_ids or []:
        sid = int(raw)
        if sid in MERGE_KIT_META:
            rows.append(merge_skill_coeffs(sid, levels.get(sid, 1)))
    return rows


if __name__ == "__main__":
    for sid in MERGE_MODELED_IDS:
        for lv in (1, 2, 10):
            print(merge_skill_coeffs(sid, lv))
    print("data_only:", list(MERGE_DATA_ONLY_IDS))
