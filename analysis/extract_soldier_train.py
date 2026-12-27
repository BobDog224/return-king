#!/usr/bin/env python3
"""Extract server/soldier_train.json from the decrypted SoldierConf tables.

Sources: analysis/decrypted_pbin/SoldierConf.pbin, SoldierConf_1.pbin,
SoldierConf_2.pbin (after running analysis/decrypt_pbin.py).  Field names come
from ResBattleCore.pb -> SoldierConf:
  1 id | 2 type | 3 level | 5 attack | 6 defence | 7 hp | 8 movespeedinmap |
  9 collectload | 10 fightvalue | 13 costfood | 14 costwood | 15 coststone |
  16 costgold | 17 costtime | 23 needbuildingtype | 24 needbuildinglevel

Only soldiers trainable in the four normal barracks are exported:
  206 剑士营 -> CQT_ShieldTraining(5)
  232 枪兵营 -> CQT_SpearTraining(8)
  209 骑兵营 -> CQT_StableTraining(7)
  224 弓兵营 -> CQT_ArcheryTraining(6)
`costtime` is seconds per soldier (精锐剑士 = 5s; the client shows 2100 troops
in 02:55:00 and 210k food at 100 food each).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import proto_dump as P  # noqa: E402

QUEUE_BY_BUILDING = {206: 5, 232: 8, 209: 7, 224: 6}


def main() -> None:
    rows: dict[str, dict] = {}
    for fn in ("SoldierConf_1.pbin", "SoldierConf_2.pbin", "SoldierConf.pbin"):
        p = HERE / "decrypted_pbin" / fn
        if not p.is_file():
            continue
        raw = p.read_bytes()
        st = raw.find(b"\n") + 1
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
            sid = int(first(1) or 0)
            btype = int(first(23) or 0)
            if sid <= 0 or btype not in QUEUE_BY_BUILDING:
                continue
            cost = {}
            for rid, f in ((1, 14), (2, 13), (3, 15), (4, 16)):  # wood food stone gold
                v = int(first(f) or 0)
                if v > 0:
                    cost[str(rid)] = v
            rows[str(sid)] = {
                "id": sid,
                "soldier_type": int(first(2) or 0),
                "level": int(first(3) or 0),
                "cost": cost,
                "cost_sec": int(first(17) or 0),
                "need_building_type": btype,
                "need_building_level": int(first(24) or 0),
                "queue_type": QUEUE_BY_BUILDING[btype],
            }
    out = {
        "_meta": {
            "source": "analysis/decrypted_pbin/SoldierConf*.pbin (ResBattleCore.pb SoldierConf)",
            "fields": "id; soldier_type; level; cost{1 wood,2 food,3 stone,4 gold}; cost_sec (per soldier); need_building_type; need_building_level; queue_type (CQT_*Training)",
            "note": "Only soldiers whose needbuildingtype is one of the four normal barracks (206/232/209/224) are exported.",
        },
        "rows": rows,
    }
    dst = ROOT / "server" / "soldier_train.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"wrote {dst} ({len(rows)} rows)")
    for sid in ("101001001", "101001002", "101001003", "101001004", "101001005"):
        if sid in rows:
            r = rows[sid]
            print(f"  {sid}: cost={r['cost']} sec={r['cost_sec']} need={r['need_building_type']}/Lv{r['need_building_level']} queue={r['queue_type']}")


if __name__ == "__main__":
    main()
