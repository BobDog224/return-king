#!/usr/bin/env python3
"""Extract server/building_levelup.json from the decrypted APK config.

Source: analysis/decrypted_pbin/CityBuildingLevelUpConfData.pbin (base table),
overlaid with the story-1004 patch table bundled in the APK:
    assets/res/main/protobuf/cfg/pbin_story/data_story_1004/
        CityBuildingLevelUpConfData_merge.pbin
    (and specialLoad/CityBuildingLevelUpConfData0313_merge.pbin, identical values)

The client loads the base table and then applies the story-1004 ``_merge`` table
row-by-row.  The merge file only contains 368 of the 427 base rows, so base-only
types (castle/wall 238-240 and 331-334) are preserved.  Rows present in the
merge override the base values: e.g. TC(201) Lv16 costs 900,000x3 in 166,815s
with needBuildingPower 220,000 (base table said 2,500,000x3 / 252,908s /
160,000), and 磨坊(203)/伐木场(204) Lv11 take 1,573s instead of 2,820s.  The
in-game TC panel displays the merged values (90万 / 220,000).

Field names come from ResCity.pb:
  1 id | 2 buildingType | 3 level | 5 costSec | 6 costFood | 7 costWood |
  8 costStone | 9 costGold | 14 needAge | 15 lordExp | 16 fightPower |
  20 needBuildingPower | 23 array

Row (buildingType, level) is the cost/time to REACH that level; the server looks
up the row of target = current_level + 1.  Types without rows (e.g. the sandbox
buildings 207/208/231/400 and levels >1) keep the legacy fallback formula.
"""
from __future__ import annotations

import json
import struct
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import proto_dump as P  # noqa: E402
import decrypt_pbin  # noqa: E402

APK = ROOT / "chongfan1218.apk"
MERGE_MEMBER = (
    "assets/res/main/protobuf/cfg/pbin_story/data_story_1004/"
    "CityBuildingLevelUpConfData_merge.pbin"
)
SPECIAL_MEMBER = (
    "assets/res/main/protobuf/cfg/pbin_story/data_story_1004/specialLoad/"
    "CityBuildingLevelUpConfData0313_merge.pbin"
)


def parse_rows(raw: bytes) -> dict[tuple[int, int], dict]:
    """Parse a decrypted CityBuildingLevelUpConfData table into raw field dicts."""
    st = raw.find(b"\n") + 1
    rows: dict[tuple[int, int], dict] = {}
    for r in P._parse(raw, st):
        if r[1] != 2:
            continue
        d: dict = {}
        for ff, ww, vv in P._parse(r[2]):
            if ww == 2:
                try:
                    vv = vv.decode("utf-8")
                except Exception:
                    pass
            d.setdefault(ff, []).append(vv)
        first = lambda f: (d.get(f) or [0])[0]
        bt, lv = int(first(2)), int(first(3))
        if bt <= 0 or lv <= 0:
            continue
        rows[(bt, lv)] = d
    return rows


def read_merge_table() -> tuple[dict[tuple[int, int], dict], int]:
    """Read + decrypt the story-1004 merge patch from the APK (optional).

    Returns ``(rows, special_load_diff_rows)``.  The specialLoad 0313 variant
    only differs for castle facility types 212/227 (buff values); main merge
    rows are used, which is what the TC/民居/磨坊/伐木场/兵营 tables agree on.
    """
    if not APK.is_file():
        return {}, 0
    with zipfile.ZipFile(APK) as z:
        names = set(z.namelist())
        member = MERGE_MEMBER if MERGE_MEMBER in names else (
            SPECIAL_MEMBER if SPECIAL_MEMBER in names else None
        )
        if member is None:
            return {}, 0
        raw = decrypt_pbin.decrypt(z.read(member))
        rows = parse_rows(raw)
        diff_count = 0
        # Cross-check the specialLoad variant: it only differs on some rows.
        if member == MERGE_MEMBER and SPECIAL_MEMBER in names:
            alt = parse_rows(decrypt_pbin.decrypt(z.read(SPECIAL_MEMBER)))
            diff = sorted(k for k in set(alt) | set(rows) if alt.get(k) != rows.get(k))
            diff_count = len(diff)
            if diff:
                print(f"note: specialLoad 0313_merge differs on {diff_count} rows: {diff[:14]}")
        return rows, diff_count


def to_effective(raw_rows: dict[tuple[int, int], dict]) -> dict[str, dict]:
    """Convert raw rows into the server JSON representation."""
    rows: dict[str, dict] = {}
    for (bt, lv), d in raw_rows.items():
        first = lambda f: (d.get(f) or [0])[0]
        cost = {}
        for rid, f in ((1, 7), (2, 6), (3, 8), (4, 9)):  # wood, food, stone, gold
            v = int(first(f) or 0)
            if v > 0:
                cost[str(rid)] = v
        # field 23 array: repeated {1: buffId, 2: double value}; e.g. buff 1252 is
        # BUFFER_ID_WAREHOUSE_LIMIT (TC Lv15=6M, Lv16=7M with the merge table).
        buffs = []
        for raw in d.get(23, []):
            bid = None
            val = None
            for ff, ww, vv in P._parse(raw):
                if ff == 1 and ww == 0:
                    bid = int(vv)
                elif ff == 2 and ww == 1 and isinstance(vv, (bytes, bytearray)) and len(vv) == 8:
                    val = struct.unpack("<d", vv)[0]
            if bid is not None and val is not None:
                buffs.append([bid, round(val, 4)])
        rows[f"{bt}:{lv}"] = {
            "cost": cost,
            "cost_sec": int(first(5) or 0),
            "need_age": int(first(14) or 0),
            "need_building_power": int(first(20) or 0),
            "fight_power": int(first(16) or 0),
            "lord_exp": int(first(15) or 0),
            "buffs": buffs,
        }
    return rows


def main() -> None:
    base_raw = (HERE / "decrypted_pbin" / "CityBuildingLevelUpConfData.pbin").read_bytes()
    base_rows = parse_rows(base_raw)
    merge_rows, special_diff = read_merge_table()
    effective = dict(base_rows)
    overridden = 0
    for key, row in merge_rows.items():
        if key in effective and effective[key] != row:
            overridden += 1
        effective[key] = row
    rows = to_effective(effective)
    out = {
        "_meta": {
            "source": "analysis/decrypted_pbin/CityBuildingLevelUpConfData.pbin",
            "merge_source": MERGE_MEMBER,
            "merge_special_load": SPECIAL_MEMBER,
            "base_rows": len(base_rows),
            "merge_rows": len(merge_rows),
            "merge_overridden_rows": overridden,
            "special_load_diff_rows": special_diff,
            "effective_rows": len(effective),
            "fields": "cost{1 wood,2 food,3 stone,4 gold}; cost_sec; need_age; need_building_power; fight_power; lord_exp; buffs[[buffId,value]]",
            "note": "Base table overlaid with the story-1004 _merge table (the client applies the merge rows; base-only types 238-240/331-334 are kept). specialLoad 0313_merge only differs for castle facility types 212/227 (buffs). Row (buildingType, level) is the cost/time to reach that level; missing rows use the legacy fallback.",
        },
        "rows": rows,
    }
    dst = ROOT / "server" / "building_levelup.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"wrote {dst}: base={len(base_rows)} merge={len(merge_rows)} overridden={overridden} effective={len(rows)}")
    for key in ("201:13", "201:15", "201:16", "203:11", "204:11", "202:11"):
        r = rows[key]
        print(f"  {key}: cost={r['cost']} sec={r['cost_sec']} need_power={r['need_building_power']}")
    for key in ("201:15", "201:16"):
        cap = [b for b in rows[key]["buffs"] if b[0] == 1252]
        print(f"  {key} warehouse buff 1252 = {cap}")


if __name__ == "__main__":
    main()
