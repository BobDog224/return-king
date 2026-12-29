# -*- coding: utf-8 -*-
"""Round 179（D16 符文石/Cameo）：由 APK 解密出的 ArmsStone*/Stone* pbin 生成 server/arms_stone.json。

配置来源（chongfan1218.apk → assets/res/main/protobuf/cfg/pbin，XOR 解密后存 analysis/decrypted_pbin）：
- ArmsStoneConfData：{1: tid(112001…112031), 2: type(ArmsStoneType 0方/1六角/2圆/3特殊), 3: rank(StoneRank 0蓝/1紫/2橙/3多彩)}
  （实机 r2884：方形槽列表出现 3 枚 f2=0 的石头 112001/112011/112001，辉石·旭=112011（f3=1 紫）→ 证实
   f2=type、f3=rank；首版脚本误置反已修）
- ArmsStoneSlotConfData：{1: slotIdx 1..3, 2: f2(1/3/5), 3: 允许的石头类型列表(方0/六角1/圆2 各 + 特殊3), 4: f4(6/7/8)}
- ArmsStoneShowConfData：{1: showId 1..40, 2: type/family, 3: name, 4: desc, 5: icon, 6/7: icon2/3, 9: res, 10: f10}
- ArmsStoneAttributeConfData / ArmsStoneComposeConfData / ArmsStoneEntriesComposeConfData / StoneDecomposeConfData /
  StoneMiscConfData / StonePropConfData / StoneScoreRankConfData：服务端暂未消费（compose/decompose/上限后续轮次），
  仍一并落盘便于对齐。
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import proto_decode as D  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PB = os.path.join(HERE, "decrypted_pbin")


def rows(name: str):
    raw = open(os.path.join(PB, name + ".pbin"), "rb").read()
    nl = raw.find(b"\n")
    es = D._parse(raw[nl + 1 :])
    out = []
    for f, w, v in es:
        if w == 2:
            try:
                out.append(D._parse(v))
            except Exception:
                pass
    return out


def sval(v):
    """bytes → str if printable utf8 else hex; int/double passthrough."""
    if isinstance(v, bytes):
        try:
            s = v.decode("utf-8")
            if s and all(ord(c) >= 32 for c in s):
                return s
        except Exception:
            pass
        return v.hex()
    return v


def main() -> None:
    conf = {}
    for r in rows("ArmsStoneConfData"):
        d = {f: sval(v) for f, w, v in r}
        conf[str(d[1])] = {"tid": d[1], "rank": d.get(3, 0), "type": d.get(2, 0)}
    show = {}
    for r in rows("ArmsStoneShowConfData"):
        d = {f: sval(v) for f, w, v in r}
        show[str(d[1])] = {
            "id": d[1],
            "f2": d.get(2, 0),
            "name": d.get(3, ""),
            "desc": d.get(4, ""),
            "icon": d.get(5, ""),
            "icon2": d.get(6, ""),
            "icon3": d.get(7, ""),
            "res": d.get(9, ""),
            "f10": d.get(10, 0),
        }
    slots = {}
    for r in rows("ArmsStoneSlotConfData"):
        d = {f: sval(v) for f, w, v in r}
        raw = bytes.fromhex(d[3]) if isinstance(d.get(3), str) else b""
        slots[str(d[1])] = {
            "slotIdx": d[1],
            "f2": d.get(2, 0),
            "typeList": list(raw),
            "f4": d.get(4, 0),
        }
    decompose = {}
    for r in rows("StoneDecomposeConfData"):
        d = {f: sval(v) for f, w, v in r}
        decompose[str(d[1])] = d.get(2, 0)
    compose = []
    for r in rows("ArmsStoneComposeConfData"):
        d = {}
        subs = []
        for f, w, v in r:
            if f == 5:
                sd = D._parse(v)
                subs.append({ff: sval(vv) for ff, ww, vv in sd})
            else:
                d[f] = sval(v)
        compose.append({"id": d.get(2), "f3": d.get(3), "f4": d.get(4), "subs": subs})
    entries = []
    for r in rows("ArmsStoneEntriesComposeConfData"):
        d = {f: sval(v) for f, w, v in r}
        entries.append({str(k): v for k, v in d.items()})
    misc = []
    for r in rows("StoneMiscConfData"):
        d = {f: sval(v) for f, w, v in r}
        misc.append({str(k): v for k, v in d.items()})
    attrs = []
    for r in rows("ArmsStoneAttributeConfData"):
        d = {}
        for f, w, v in r:
            if w == 1 and isinstance(v, bytes) and len(v) == 8:
                import struct

                d[str(f)] = round(struct.unpack("<d", v)[0], 6)
            else:
                d[str(f)] = sval(v)
        attrs.append(d)
    props = []
    for r in rows("StonePropConfData"):
        d = {}
        for f, w, v in r:
            if w == 1 and isinstance(v, bytes) and len(v) == 8:
                import struct

                d[str(f)] = round(struct.unpack("<d", v)[0], 6)
            elif f in (6, 7):
                # double stored as bytes from proto_decode? (wire 1 already caught above)
                d[str(f)] = sval(v)
            else:
                d[str(f)] = sval(v)
        props.append(d)
    score_rank = []
    for r in rows("StoneScoreRankConfData"):
        d = {f: sval(v) for f, w, v in r}
        score_rank.append({str(k): v for k, v in d.items()})

    out = {
        "conf": conf,
        "show": show,
        "slots": slots,
        "decompose": decompose,
        "compose": compose,
        "entriesCompose": entries,
        "misc": misc,
        "attributes": attrs,
        "props": {str(p.get("1")): p for p in props if p.get("1") is not None},
        "scoreRank": score_rank,
    }
    path = os.path.join(ROOT, "server", "arms_stone.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(
        "written",
        path,
        "conf", len(conf),
        "show", len(show),
        "slots", len(slots),
        "compose", len(compose),
        "entries", len(entries),
        "props", len(out["props"]),
    )
    print("slot typeLists:", {k: v["typeList"] for k, v in slots.items()})
    print("conf:", conf)
    print("show[1..2]:", {k: show[k]["name"] for k in ("1", "2", "5", "9") if k in show})


if __name__ == "__main__":
    main()
