# -*- coding: utf-8 -*-
"""Generate server/data/combat_hero_skill_merge.json from the official merged table.

Source: analysis/story1004/CombatHeroSkillConf_24_merge.pbin
        (com.tencent.nk.xlsRes.table_CombatHeroSkillConf, 12 rows)
Base  : analysis/decrypted_pbin/CombatHeroSkillConf_24.pbin (1749 rows, read-only diff)

Round 132（技能效果按 CombatHeroSkillConf_24_merge 接入）:
- 12 个技能行：id / f13 名称 / f2.f6 短描述 / f2.f8 描述模板（UTF-8，含 {N:i} 占位符）/
  f7 效果条目（每条含 effectId、触发/条件字段、f17 参数块）；
- f17 参数块解析为 {field: value}（field 2/3/4/5/6/8 为 float；field 1 为 varint）；
- 与 base 对比：记录 merge 补全了哪些条目的参数、删了哪些条目、描述是否变化。
运行： python analysis/gen_combat_hero_skill_merge.py
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import pbin_rows as R  # noqa: E402

MERGE = HERE / "story1004" / "CombatHeroSkillConf_24_merge.pbin"
BASE = HERE / "decrypted_pbin" / "CombatHeroSkillConf_24.pbin"
OUT = ROOT / "server" / "data" / "combat_hero_skill_merge.json"

# SKILL_ITEM_QUALITY / SKILL_QUALITY from ItemConfData (field17). Imported lazily from server to stay in sync.
sys.path.insert(0, str(ROOT / "server"))
import hero_collect_data as HCD  # noqa: E402


def parse_param_block(b: bytes) -> dict:
    """Decode one f17 protobuf block: float fields -> float, varint fields -> int."""
    out: dict = {}
    i = 0
    n = len(b)
    while i < n:
        tag = b[i]
        i += 1
        f = tag >> 3
        w = tag & 7
        if w == 0:
            v = 0
            s = 0
            while i < n:
                x = b[i]
                i += 1
                v |= (x & 0x7F) << s
                s += 7
                if not (x & 0x80):
                    break
            out[str(f)] = v
        elif w == 5 and i + 4 <= n:
            v = struct.unpack("<f", b[i : i + 4])[0]
            i += 4
            out[str(f)] = round(float(v), 9)
        elif w == 1 and i + 8 <= n:
            v = struct.unpack("<d", b[i : i + 8])[0]
            i += 8
            out[str(f)] = round(float(v), 9)
        elif w == 2:
            ln = 0
            s = 0
            while i < n:
                x = b[i]
                i += 1
                ln |= (x & 0x7F) << s
                s += 7
                if not (x & 0x80):
                    break
            out[str(f)] = b[i : i + ln].hex()
            i += ln
        else:
            break
    return out


def parse_blocks(raw) -> list[dict]:
    """f17 may decode as bytes (single block), list (repeated blocks) or 0/"" (none)."""
    if isinstance(raw, (bytes, bytearray)):
        return [parse_param_block(bytes(raw))] if raw else []
    if isinstance(raw, list):
        return [parse_param_block(bytes(x)) for x in raw if isinstance(x, (bytes, bytearray))]
    return []


def _bytes_text(v) -> str:
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).decode("utf-8", "replace")
    if isinstance(v, str):
        return v
    return ""


def _simple(v):
    """JSON-safe conversion for non-param row fields."""
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).hex()
    if isinstance(v, dict):
        return {str(k): _simple(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_simple(x) for x in v]
    return v


def build() -> dict:
    _, merge_rows = R.load(str(MERGE))
    _, base_rows = R.load(str(BASE))
    base_by_id = {int(r.get(1, 0)): r for r in base_rows}

    skills: dict = {}
    for r in merge_rows:
        sid = int(r.get(1))
        b = base_by_id.get(sid, {})
        f2 = r.get(2) or {}
        desc = _bytes_text(f2.get(8))
        entries = []
        for idx, e in enumerate(r.get(7, []) or []):
            entries.append(
                {
                    "index": idx,
                    "effect_id": int(e.get(1, 0)),
                    "trigger": e.get(2),
                    "skill_id": int(e.get(6, 0)),
                    "f18": e.get(18),
                    "f20": e.get(20),
                    "f21": e.get(21),
                    "f26": e.get(26),
                    "f39": e.get(39),
                    "f28": _simple(e.get(28)),
                    "params": parse_blocks(e.get(17)),
                }
            )
        b_entries = {int(e.get(1, 0)): e for e in (b.get(7, []) or [])}
        m_by_id = {int(e.get(1, 0)): e for e in (r.get(7, []) or [])}
        added_params = []
        removed_entries = []
        for eid, e in m_by_id.items():
            be = b_entries.get(eid)
            if parse_blocks(e.get(17)) and (be is None or not parse_blocks(be.get(17))):
                added_params.append(eid)
        for eid in b_entries:
            if eid not in m_by_id:
                removed_entries.append(eid)
        b_f2 = b.get(2) or {}
        skills[str(sid)] = {
            "id": sid,
            "name": str(r.get(13, "")),
            "short_desc": str(f2.get(6, "") or ""),
            "desc_template": desc,
            "desc_tags": _simple(f2.get(11)),
            "quality": int(HCD.SKILL_QUALITY.get(sid, 0) or 0),
            "f8": r.get(8),
            "f14": r.get(14),
            "f17": r.get(17),
            "target": r.get(36),
            "entries": entries,
            "merged_vs_base": {
                "desc_changed": _bytes_text(b_f2.get(8)) != desc,
                "added_param_effect_ids": added_params,
                "removed_effect_ids": removed_entries,
                "base_entries": len(b.get(7, []) or []),
                "merge_entries": len(r.get(7, []) or []),
            },
        }

    return {
        "source": "analysis/story1004/CombatHeroSkillConf_24_merge.pbin",
        "base": "analysis/decrypted_pbin/CombatHeroSkillConf_24.pbin",
        "table": "CombatHeroSkillConf",
        "row_count": len(merge_rows),
        "skill_ids": sorted(int(k) for k in skills),
        "placeholder_semantics": (
            "desc template {N:i} -> entries[N].params[i].field2 display value; "
            "display = field2 + field8 + field3 * skill_level; x100 when followed by '%'"
        ),
        "skills": skills,
    }


def main() -> None:
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT} rows={data['row_count']} ids={data['skill_ids']}")
    for sid in data["skill_ids"]:
        sk = data["skills"][str(sid)]
        mv = sk["merged_vs_base"]
        print(
            f"  {sid} {sk['name']} q{sk['quality']} entries={len(sk['entries'])} "
            f"base={mv['base_entries']} addedParams={len(mv['added_param_effect_ids'])} "
            f"removed={len(mv['removed_effect_ids'])} descChanged={mv['desc_changed']}"
        )


if __name__ == "__main__":
    main()
