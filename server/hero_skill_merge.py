# -*- coding: utf-8 -*-
"""Round 132：技能效果按官方合并表 ``CombatHeroSkillConf_24_merge`` 接入（数据 + 描述 + 参数）。

数据文件：``server/data/combat_hero_skill_merge.json``（由
``analysis/gen_combat_hero_skill_merge.py`` 从
``analysis/story1004/CombatHeroSkillConf_24_merge.pbin`` 生成；base 为
``analysis/decrypted_pbin/CombatHeroSkillConf_24.pbin``，仅用于记录“合并补全了哪些效果参数”）。

合并表 12 个技能：200256 碎旌饮沙 / 200258 封经断络 / 200259 焰锁江流 / 200263 顺德明辉 /
200264 漠北扬威 / 200265 明空凰姿 / 200269 狂戟碎穹 / 200275 破釜反戈 / 200276 雄姿英发 /
200279 龙行沛泽 / 200289 栖凤悲歌 / 200300 云龙风虎（均为 5★，传奇殿堂兑换类技能）。

结构（反解自 pbin + 实机 UI 读数）：
- 描述模板 f2.f8 使用 ``{N:i}`` 占位符：取 ``entries[N].params[i]``（f7 第 N 条效果的第 i 个 f17 参数块）；
- 参数块字段：1=模式(整数)、2=基础值、3=每级成长、4/5/6/8=其他修正（float）；
- 显示值公式（由实机 UI 读数拟合，见下）：``value(L) = field2 + field8 + field3 * L``；
  占位符后紧跟 ``%`` 时显示为 ``value * 100``（保留两位小数），否则按原值显示。

实机读数验证（图 r2033/r2043/r2044/r2046 Lv1、r2035/r2037 10级效果；孙武临时装配 200256）：
- {2:0}  Lv1=27.75%  Lv2=30.00%  Lv10=48.00%  （0.225 + 0.03 + 0.0225*L）✔
- {10:0} Lv1=5.00%   Lv2=5.40%                （0.04 + 0.006 + 0.004*L）✔
- {12:0} Lv1=12.50%  Lv2=13.50%  Lv10=21.50%  （0.1 + 0.015 + 0.01*L）✔
- {15:0} Lv1=70.00%  10级=70.00%（field3=0，恒定）✔
- {6:0} 与 {10:0} 参数相同（field2=0.04/field3=0.004/field8=0.006）→ 预测 Lv1=5.00%；
  该行位于描述中段，未单独截到数值（如实标注）。

其它技能描述（Lv1 / Lv10）由同一公式渲染，供单测与战报/日志对照；未逐技能实机读数。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "data" / "combat_hero_skill_merge.json"
_PH = re.compile(r"\{(\d+):(\d+)\}(%?)")

_cache: dict[str, Any] | None = None


def load_merge() -> dict[str, Any]:
    """Load + cache the generated merged-skill data (12 skills)."""
    global _cache
    if _cache is None:
        _cache = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return _cache


def merge_skill_ids() -> list[int]:
    return [int(x) for x in load_merge().get("skill_ids", [])]


def get_skill(skill_id: int) -> dict[str, Any] | None:
    return load_merge().get("skills", {}).get(str(int(skill_id)))


def entry_blocks(skill_id: int, entry_index: int) -> list[dict[str, Any]]:
    sk = get_skill(skill_id)
    if not sk:
        return []
    ents = sk.get("entries") or []
    if 0 <= int(entry_index) < len(ents):
        return list(ents[int(entry_index)].get("params") or [])
    return []


def param_raw(skill_id: int, entry_index: int, block_index: int, level: int = 1) -> float | None:
    """Raw config-space value of ``entries[N].params[i]`` at skill level (1..10).

    value(L) = field2 + field8 + field3 * L （与实机 UI 读数一致；百分比占位符需 ×100 显示）。
    """
    bl = entry_blocks(skill_id, entry_index)
    if not (0 <= int(block_index) < len(bl)):
        return None
    p = bl[int(block_index)]
    f2 = float(p.get("2", 0.0) or 0.0)
    f3 = float(p.get("3", 0.0) or 0.0)
    f8 = float(p.get("8", 0.0) or 0.0)
    lv = max(1, min(10, int(level or 1)))
    return f2 + f8 + f3 * lv


def _fmt(v: float, pct: bool) -> str:
    if pct:
        return f"{v * 100.0:.2f}%"
    # 客户端 HeroSkillDescHelper 统一用 %.2f 格式化（百分比格式为 %.2f 后加 %）
    return f"{v:.2f}"


def render_description(skill_id: int, level: int = 1) -> str:
    """Render the merged skill description for a skill level (fills {N:i} from f17 params)."""
    sk = get_skill(skill_id)
    if not sk:
        return ""
    lv = max(1, min(10, int(level or 1)))

    def repl(mo: re.Match) -> str:
        n = int(mo.group(1))
        blk = int(mo.group(2))
        pct = mo.group(3) == "%"
        v = param_raw(skill_id, n, blk, lv)
        if v is None:
            return mo.group(0)
        return _fmt(v, pct)

    return _PH.sub(repl, sk.get("desc_template", ""))


def description_values(skill_id: int, level: int = 1) -> dict[str, float]:
    """Placeholder -> display value (percent values already ×100) for a skill level."""
    sk = get_skill(skill_id)
    out: dict[str, float] = {}
    if not sk:
        return out
    lv = max(1, min(10, int(level or 1)))
    for mo in _PH.finditer(sk.get("desc_template", "")):
        key = f"{mo.group(1)}:{mo.group(2)}"
        v = param_raw(skill_id, int(mo.group(1)), int(mo.group(2)), lv)
        if v is None:
            continue
        out[key] = round(v * 100.0 if mo.group(3) == "%" else v, 6)
    return out


def skill_names() -> dict[int, str]:
    return {sid: str(get_skill(sid).get("name", "")) for sid in merge_skill_ids()}


if __name__ == "__main__":  # 人工对照用：python server/hero_skill_merge.py [skill_id]
    ids = merge_skill_ids()
    want = [int(sys_argv) for sys_argv in __import__("sys").argv[1:] if sys_argv.isdigit()] or ids
    for sid in want:
        sk = get_skill(sid) or {}
        print(f"=== {sid} {sk.get('name', '')} q{sk.get('quality')} 短描述：{sk.get('short_desc', '')}")
        for lv in (1, 2, 10):
            print(f"--- Lv{lv}: {render_description(sid, lv)}")
        print()
