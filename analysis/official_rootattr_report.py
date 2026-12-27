"""Decode official RootAttrNtf(552) messages from decoded TGCP captures.

Usage:
  python analysis/official_rootattr_report.py \
      --capture analysis/official_capture_small/<flow>.json \
      --out analysis/official_rootattr

Writes per-message decoded JSON and prints a compact report of key fields:
userAttr.worldInfo / cityQueueInfo / sceneUserAttr.castleEntity / worldEntityAttr.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import proto_decode as D  # noqa: E402


def walk_keys(obj, prefix="", depth=0, out=None):
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.startswith("_"):
                continue
            out.append((prefix + k, type(v).__name__))
            if depth < 2 and isinstance(v, (dict, list)):
                walk_keys(v, prefix + k + ".", depth + 1, out)
    elif isinstance(obj, list) and obj:
        walk_keys(obj[0], prefix, depth, out)
    return out


def brief(v, maxlen=160):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= maxlen else s[:maxlen] + "…"


def summarize(reg, tree, label):
    ra = tree.get("rootAttr") or {}
    print(f"\n===== {label} =====")
    print("rootAttr sections:", [k for k in ra if not k.startswith("_")])
    ua = ra.get("userAttr")
    if isinstance(ua, dict):
        print("userAttr fields:", [k for k in ua if not k.startswith("_")])
        wi = ua.get("worldInfo")
        if isinstance(wi, dict):
            print("  worldInfo:", brief(wi, 600))
        cq = ua.get("cityQueueInfo")
        if isinstance(cq, dict):
            print("  cityQueueInfo keys:", [k for k in cq if not k.startswith("_")])
            q = cq.get("cityQueue")
            if q is not None:
                print("  cityQueue:", brief(q, 700))
            for k in ("isDailyFillTrainPoolUsed", "usedTrainSoldierSpeedTimeDayLimit",
                      "isDailyFillTechPoolUsed", "isDailyFillPoolUsed",
                      "dailyExtraGatherTrainingSoldier"):
                if k in cq:
                    print(f"    {k} = {cq[k]}")
        for k in ("lordInfo", "basicInfo", "powerInfo", "taskInfo", "money", "cityInfo"):
            if k in ua:
                v = ua[k]
                if isinstance(v, dict):
                    print(f"  userAttr.{k} keys:", [x for x in v if not x.startswith("_")][:12])
                else:
                    print(f"  userAttr.{k}:", brief(v, 120))
    sa = ra.get("sceneUserAttr")
    if isinstance(sa, dict):
        print("sceneUserAttr fields:", [k for k in sa if not k.startswith("_")])
        ce = sa.get("castleEntity")
        if isinstance(ce, dict):
            print("  castleEntity:", brief(ce, 1600))
        print("  sceneUserAttr id/sceneId:", sa.get("id"), sa.get("sceneId"))
    we = ra.get("worldEntityAttr")
    if we is not None:
        print("worldEntityAttr:", brief(we, 1600))
    for k in ra:
        if k in ("userAttr", "sceneUserAttr", "worldEntityAttr") or k.startswith("_"):
            continue
        v = ra[k]
        if isinstance(v, dict):
            print(f"  {k} keys:", [x for x in v if not x.startswith("_")][:12])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", required=True)
    ap.add_argument("--out", default="analysis/official_rootattr")
    ap.add_argument("--only", default="552", help="comma separated message types (default 552)")
    ap.add_argument("--max-report", type=int, default=3)
    args = ap.parse_args()
    reg = D.Registry().load()
    msgs = json.load(open(args.capture, encoding="utf-8"))
    types = {int(x) for x in args.only.split(",")}
    os.makedirs(args.out, exist_ok=True)
    tag = os.path.splitext(os.path.basename(args.capture))[0]
    idx = 0
    s2c = [m for m in msgs if m.get("role") == "S2C" and m.get("type") in types]
    print(f"{len(s2c)} messages of types {sorted(types)} in {args.capture}")
    for m in s2c:
        typ = m["type"]
        body = bytes.fromhex(m["gbody"])
        tname = {552: "RootAttrNtf", 994: "WorldEntityNtf", 937: "SubscribeEntity_S2C_Msg",
                 1560: "proto_WorldEntityAttr", 116: "UpdatePlayerView_S2C_Msg",
                 1415: "InViewEntityListNtf", 696: "FogMapGet_S2C_Msg"}.get(typ)
        if tname is None:
            continue
        tree = reg.decode(tname, body, max_bytes=8192)
        fn = os.path.join(args.out, f"{tag}_{typ}_{idx:03d}.json")
        json.dump(tree, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if idx < args.max_report:
            summarize(reg, tree, f"{typ} #{idx} len={len(body)} seq={m.get('seq')} -> {fn}")
        elif typ != 552 and idx < 12:
            summarize(reg, tree, f"{typ} #{idx} len={len(body)} seq={m.get('seq')} -> {fn}")
        idx += 1


if __name__ == "__main__":
    main()
