#!/usr/bin/env python3
"""Extract server/castle_tech.json from the story-1004 CastleTechConfData table.

The client for story 1004 loads ``pbin_story/data_story_1004/
CastleTechConfData_replace.pbin`` (the ``_replace`` variant fully replaces the
base table: 228 rows, 18 tech groups).  Verified against the live ``城堡设施``
panel (Menu_CastleTech_UGUI):

    101 Lv1 后勤营      -> 木 4.1万 / 石 4.1万 / 金 5.5万, 00:16:20 (=980s),
                           effect 部队出征上限 0 -> 2000
    201 Lv1 英雄训练场  -> 木 1.6万 / 石 2.5万 / 金 4.1万, 00:21:50 (=1310s),
                           effect 英雄武力值 0 -> 3
    301 Lv1 兵工坊      -> 木/石/金 各 10万, 1天16:00:00 (=144000s)
    All four inspected facilities show 立刻升级 = 18 帝国币 (fixed in story 1004).

Field mapping inferred from the wire values:
  1 id | 2 techID | 3 level | 7 needBuilding{1:type,2:level} (201=城镇中心) |
  9 cost_sec | 11 wood | 12 stone | 13 gold | 15 unknown (not a cost) |
  19 name | 21 page | 22 desc | 23 displayValue | 34 effect{1:attrId,2:value} |
  40 displayName | 56 effectTitle | 8 flags (=1)
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import proto_dump as P  # noqa: E402
import decrypt_pbin as D  # noqa: E402

PC_STORY = Path(
    r"D:\AOECloud\hybrid\2\4649\win64\AoE_Data\StreamingAssets\res\main\protobuf\cfg"
    r"\pbin_story\data_story_1004\CastleTechConfData_replace.pbin"
)
INSTANT_COIN = 18  # 立刻升级: 帝国币(CT_Copper=2); observed 18 for 101/201/202/301 Lv1


def load_plain(src: Path) -> bytes:
    raw = src.read_bytes()
    if raw.startswith(b"encrypt"):
        return D.decrypt(raw)
    if raw.startswith(b"AOEPBIN"):
        raise SystemExit(f"{src} is AOEPBIN and cannot be decoded here")
    return raw


def nested_value(buf: bytes, field: int, wire: int):
    for ff, ww, vv in P._parse(buf):
        if ff == field and ww == wire:
            return vv
    return None


def nested_packed_varint(buf: bytes, field: int) -> int:
    """Field 7 stores its values as length-delimited payloads that are
    themselves varints: 0a 02 c9 01 12 01 0b -> field1 bytes(c9 01)=201,
    field2 bytes(0b)=11."""
    payload = nested_value(buf, field, 2)
    if not payload:
        return 0
    return int(P._varint(payload, 0)[0])


def main() -> None:
    plain = load_plain(PC_STORY)
    st = plain.find(b"\n") + 1
    rows: dict[str, dict] = {}
    techs: dict[str, dict] = {}
    for r in P._parse(plain, st):
        if r[1] != 2:
            continue
        d: dict[int, list] = {}
        for ff, ww, vv in P._parse(r[2]):
            if ww == 2:
                try:
                    vv = vv.decode("utf-8")
                except Exception:
                    pass
            d.setdefault(ff, []).append(vv)
        first = lambda f, default=None: (d.get(f) or [default])[0]
        tech_id = int(first(2, 0) or 0)
        level = int(first(3, 0) or 0)
        if tech_id <= 0 or level <= 0:
            continue
        # costs: 11 wood(1), 12 stone(3), 13 gold(4)
        cost = {}
        for rid, f in ((1, 11), (3, 12), (4, 13)):
            v = int(first(f, 0) or 0)
            if v > 0:
                cost[str(rid)] = v
        need_type = need_level = 0
        need_raw = first(7)
        if isinstance(need_raw, (bytes, bytearray)) and need_raw:
            need_type = nested_packed_varint(need_raw, 1)
            need_level = nested_packed_varint(need_raw, 2)
        effect_attr = None
        effect_value = None
        eff_raw = first(34)
        if isinstance(eff_raw, (bytes, bytearray)) and eff_raw:
            effect_attr = int(nested_value(eff_raw, 1, 0) or 0)
            eff_val = nested_value(eff_raw, 2, 1)
            if eff_val is not None and len(eff_val) == 8:
                effect_value = round(struct.unpack("<d", eff_val)[0], 6)
        row = {
            "id": int(first(1, 0) or 0),
            "tech_id": tech_id,
            "level": level,
            "page": int(first(21, 0) or 0),
            "name": str(first(19, "") or ""),
            "desc": str(first(22, "") or ""),
            "display_name": str(first(40, "") or ""),
            "display_value": str(first(23, "") or ""),
            "effect_title": str(first(56, "") or ""),
            "cost": cost,
            "cost_sec": int(first(9, 0) or 0),
            "need_building_type": need_type,
            "need_building_level": need_level,
            "effect_attr": effect_attr,
            "effect_value": effect_value,
            "instant_coin": INSTANT_COIN,
        }
        rows[f"{tech_id}:{level}"] = row
        t = techs.setdefault(str(tech_id), {"tech_id": tech_id, "name": row["name"], "page": row["page"], "max_level": 0})
        t["max_level"] = max(t["max_level"], level)
    out = {
        "_meta": {
            "source": "data_story_1004/CastleTechConfData_replace.pbin (story-1004 replaces the base table)",
            "rows": len(rows),
            "techs": len(techs),
            "fields": "tech_id; level; page; name; cost{1 wood,3 stone,4 gold}; cost_sec; "
            "need_building_type/level (7); effect_attr/effect_value (34); "
            "instant_coin (立刻升级, 帝国币 CT_Copper=2, 固定 18)",
            "note": "Verified against live 城堡设施 panel: 101 Lv1 = 980s/4.1万木/4.1万石/5.5万金/出征上限+2000; "
            "201 Lv1 = 1310s/1.6万/2.5万/4.1万/武力+3; 301 Lv1 = 144000s/10万×3. "
            "story-1004 uses the _replace table (228 rows) so no base+merge overlay is applied.",
        },
        "techs": techs,
        "rows": rows,
    }
    dst = ROOT / "server" / "castle_tech.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {dst} ({len(rows)} rows, {len(techs)} techs)")


if __name__ == "__main__":
    main()
