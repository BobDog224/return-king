"""Dump 1.28.0.66 network protobuf schemas extracted from the APK.

Usage:
  python analysis/proto_dump.py <MessageName> [<MessageName> ...]
  python analysis/proto_dump.py --search <regex>
  python analysis/proto_dump.py --c2s <id> [--json analysis/pc_proto_ids.json]
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PB_DIR = os.path.join(HERE, "apk_net_pb")
PC_IDS = os.path.join(HERE, "pc_proto_ids.json")


def _parse(buf, start=0, end=None):
    """Decode a protobuf wire buffer into [(field, wire_type, value)]."""
    if end is None:
        end = len(buf)
    i = start
    out = []
    while i < end:
        key, i = _varint(buf, i)
        field, wt = key >> 3, key & 7
        if wt == 0:
            val, i = _varint(buf, i)
        elif wt == 1:
            val = buf[i:i + 8]; i += 8
        elif wt == 2:
            ln, i = _varint(buf, i)
            val = buf[i:i + ln]; i += ln
        elif wt == 5:
            val = buf[i:i + 4]; i += 4
        else:
            raise ValueError(f"bad wire type {wt}")
        out.append((field, wt, val))
    return out


def _varint(buf, i):
    shift = 0
    val = 0
    while True:
        b = buf[i]; i += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, i
        shift += 7


def _msg(buf):
    m = {"name": "", "fields": [], "nested": [], "enums": []}
    for f, w, v in _parse(buf):
        if f == 1 and w == 2:
            m["name"] = v.decode("utf-8", "replace")
        elif f == 2 and w == 2:
            fd = {"name": "", "number": 0, "label": 0, "type": 0, "type_name": ""}
            for f2, w2, v2 in _parse(v):
                if f2 == 1 and w2 == 2:
                    fd["name"] = v2.decode("utf-8", "replace")
                elif f2 == 3 and w2 == 0:
                    fd["number"] = v2
                elif f2 == 4 and w2 == 0:
                    fd["label"] = v2
                elif f2 == 5 and w2 == 0:
                    fd["type"] = v2
                elif f2 == 6 and w2 == 2:
                    fd["type_name"] = v2.decode("utf-8", "replace")
            fd["label"] = {1: "optional", 2: "required", 3: "repeated"}.get(fd["label"], fd["label"])
            fd["type"] = {
                1: "double", 2: "float", 3: "int64", 4: "uint64", 5: "int32", 6: "fixed64",
                7: "fixed32", 8: "bool", 9: "string", 11: "message", 12: "bytes", 13: "uint32",
                14: "enum", 17: "sint32", 18: "sint64",
            }.get(fd["type"], fd["type"])
            m["fields"].append(fd)
        elif f == 3 and w == 2:
            m["nested"].append(_msg(v))
        elif f == 4 and w == 2:
            e = {"name": "", "values": []}
            for f2, w2, v2 in _parse(v):
                if f2 == 1 and w2 == 2:
                    e["name"] = v2.decode("utf-8", "replace")
                elif f2 == 2 and w2 == 2:
                    vn, vv = "", 0
                    for f3, w3, v3 in _parse(v2):
                        if f3 == 1 and w3 == 2:
                            vn = v3.decode("utf-8", "replace")
                        elif f3 == 2 and w3 == 0:
                            vv = v3
                    e["values"].append((vn, vv))
            m["enums"].append(e)
    return m


def load_all():
    msgs = {}
    enums = {}
    if not os.path.isdir(PB_DIR):
        raise SystemExit(f"missing {PB_DIR}")
    for fn in os.listdir(PB_DIR):
        if not fn.endswith(".pb"):
            continue
        try:
            d = open(os.path.join(PB_DIR, fn), "rb").read()
            st = d.find(b"\n")
            if st < 0:
                continue
            desc = [v for f, w, v in _parse(d, st + 1) if f == 1 and w == 2][0]
            for f, w, v in _parse(desc):
                if f == 4 and w == 2:
                    m = _msg(v)
                    if m["name"]:
                        m["file"] = fn
                        msgs[m["name"]] = m
                elif f == 5 and w == 2:
                    e = {"name": "", "values": []}
                    for f2, w2, v2 in _parse(v):
                        if f2 == 1 and w2 == 2:
                            e["name"] = v2.decode("utf-8", "replace")
                        elif f2 == 2 and w2 == 2:
                            vn = vv = 0
                            vn = ""
                            for f3, w3, v3 in _parse(v2):
                                if f3 == 1 and w3 == 2:
                                    vn = v3.decode("utf-8", "replace")
                                elif f3 == 2 and w3 == 0:
                                    vv = v3
                            e["values"].append((vn, vv))
                    if e["name"]:
                        e["file"] = fn
                        enums[e["name"]] = e
        except Exception:
            continue
    return msgs, enums


def show(name, msgs, enums, depth=0):
    m = msgs.get(name) or msgs.get("com.tencent.nk.protocol." + name)
    if not m:
        print(f"!! {name} not found")
        return
    print(f"\n### {m['name']}   [{m['file']}]")
    for fd in m["fields"]:
        tn = fd["type_name"].replace("com.tencent.nk.protocol.", "")
        print(f"  {fd['number']:>4}  {fd['label']:<8} {fd['type']:<7} {tn:<40} {fd['name']}")
    for e in m["enums"]:
        print(f"  enum {e['name']}: " + ", ".join(f"{n}={v}" for n, v in e["values"]))


def main():
    msgs, enums = load_all()
    args = sys.argv[1:]
    if not args:
        print(f"loaded {len(msgs)} messages, {len(enums)} enums")
        return
    if args[0] == "--search":
        rx = re.compile(args[1], re.I)
        for name in sorted(msgs):
            if rx.search(name):
                print(name, msgs[name]["file"])
        return
    names = []
    for a in args:
        if a.isdigit():
            ids = json.load(open(PC_IDS, encoding="utf-8"))
            for n in ids.get(a, []):
                names.append(n)
        else:
            names.append(a)
    for n in names:
        show(n, msgs, enums)


if __name__ == "__main__":
    main()
