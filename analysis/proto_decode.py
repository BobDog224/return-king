"""Schema-aware protobuf decoder for the game's extracted descriptors.

Loads the FileDescriptorSet `.pb` files in analysis/apk_net_pb and decodes a
message buffer into a named tree (field names, nested messages, enums).

Usage:
  python analysis/proto_decode.py --dump <MessageName>
  python analysis/proto_decode.py --search <regex>
  python analysis/proto_decode.py --type RootAttrNtf --hex 0a843e...
  python analysis/proto_decode.py --type RootAttrNtf --file body.bin --json out.json
  python analysis/proto_decode.py --from-capture <capture.json> --id 552 --index 0

As a module:
  import proto_decode as D
  reg = D.Registry(); reg.load()
  tree = reg.decode("RootAttrNtf", body)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PB_DIR = os.path.join(HERE, "apk_net_pb")

SCALAR_TYPES = {
    1: "double", 2: "float", 3: "int64", 4: "uint64", 5: "int32", 6: "fixed64",
    7: "fixed32", 8: "bool", 9: "string", 12: "bytes", 13: "uint32", 14: "enum",
    17: "sint32", 18: "sint64",
}
SIGNED = {"int32", "int64", "sint32", "sint64", "enum"}


def _varint(buf, i, end=None):
    if end is None:
        end = len(buf)
    shift = 0
    val = 0
    while True:
        if i >= end:
            raise ValueError("truncated varint")
        b = buf[i]
        i += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, i
        shift += 7
        if shift > 70:
            raise ValueError("varint too long")


def _parse(buf, start=0, end=None):
    if end is None:
        end = len(buf)
    i = start
    out = []
    while i < end:
        key, i = _varint(buf, i, end)
        field, wt = key >> 3, key & 7
        if wt == 0:
            val, i = _varint(buf, i, end)
        elif wt == 1:
            if i + 8 > end:
                raise ValueError("truncated fixed64")
            val = buf[i:i + 8]; i += 8
        elif wt == 2:
            ln, i = _varint(buf, i, end)
            if i + ln > end:
                raise ValueError("truncated bytes")
            val = buf[i:i + ln]; i += ln
        elif wt == 5:
            if i + 4 > end:
                raise ValueError("truncated fixed32")
            val = buf[i:i + 4]; i += 4
        else:
            raise ValueError(f"bad wire type {wt}")
        out.append((field, wt, val))
    return out


def _parse_msg(buf):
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
            m["fields"].append(fd)
        elif f == 3 and w == 2:
            m["nested"].append(_parse_msg(v))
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


def _parse_enum(buf):
    e = {"name": "", "values": []}
    for f2, w2, v2 in _parse(buf):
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
    return e


class Msg:
    __slots__ = ("full", "name", "file", "fields", "by_num", "enums")

    def __init__(self, full, name, file):
        self.full = full
        self.name = name
        self.file = file
        self.fields = []
        self.by_num = {}
        self.enums = {}


class Registry:
    def __init__(self, pb_dir=PB_DIR):
        self.pb_dir = pb_dir
        self.msgs = {}       # full name -> Msg
        self.by_short = {}   # short name -> [Msg, ...]
        self.enums = {}      # full name -> {int: name}
        self.enum_short = {}  # short name -> {int: name}
        self.dup_short = set()

    def load(self):
        for fn in os.listdir(self.pb_dir):
            if not fn.endswith(".pb"):
                continue
            try:
                d = open(os.path.join(self.pb_dir, fn), "rb").read()
                st = d.find(b"\n")
                if st < 0:
                    continue
                top = _parse(d, st + 1)
                fdp = [v for f, w, v in top if f == 1 and w == 2][0]
                pkg = ""
                file_name = fn
                for f, w, v in _parse(fdp):
                    if f == 1 and w == 2:
                        file_name = v.decode("utf-8", "replace")
                    elif f == 2 and w == 2:
                        pkg = v.decode("utf-8", "replace")
                    elif f == 4 and w == 2:
                        self._add_msg(_parse_msg(v), pkg, "", fn)
                    elif f == 5 and w == 2:
                        self._add_enum(_parse_enum(v), pkg, "", fn)
            except Exception:
                continue
        return self

    def _add_msg(self, m, pkg, parent, fn):
        full = ".".join(x for x in (pkg, parent, m["name"]) if x)
        msg = Msg(full, m["name"], fn)
        for fd in m["fields"]:
            tn = fd["type_name"].lstrip(".")
            if fd["type"] == 14:
                en = tn.rsplit(".", 1)[-1]
                msg.fields.append({"num": fd["number"], "name": fd["name"], "type": "enum",
                                   "type_name": tn, "enum": en, "label": fd["label"]})
            elif fd["type"] == 11:
                msg.fields.append({"num": fd["number"], "name": fd["name"], "type": "message",
                                   "type_name": tn, "label": fd["label"]})
            else:
                msg.fields.append({"num": fd["number"], "name": fd["name"],
                                   "type": SCALAR_TYPES.get(fd["type"], f"type{fd['type']}"),
                                   "type_name": "", "label": fd["label"]})
        for fd in msg.fields:
            msg.by_num[fd["num"]] = fd
        for e in m["enums"]:
            msg.enums[e["name"]] = {v: n for n, v in e["values"]}
        self.msgs[full] = msg
        if m["name"] in self.by_short and self.by_short[m["name"]] != [msg]:
            self.dup_short.add(m["name"])
            if msg not in self.by_short[m["name"]]:
                self.by_short[m["name"]].append(msg)
        else:
            self.by_short[m["name"]] = [msg]
        for n in m["nested"]:
            self._add_msg(n, pkg, (parent + "." if parent else "") + m["name"], fn)

    def _add_enum(self, e, pkg, parent, fn):
        full = ".".join(x for x in (pkg, parent, e["name"]) if x)
        mp = {v: n for n, v in e["values"]}
        self.enums[full] = mp
        self.enum_short[e["name"]] = mp

    def find(self, name):
        name = name.lstrip(".")
        if name in self.msgs:
            return self.msgs[name]
        cands = self.by_short.get(name) or []
        if not cands:
            raises = [m for full, m in self.msgs.items() if full.endswith("." + name)]
            cands = raises
        if not cands:
            raise KeyError(f"message {name} not found")
        if len(cands) > 1:
            # prefer attr_combine / cs_player for attr names, else first
            for m in cands:
                if m.file == "attr_combine.pb":
                    return m
        return cands[0]

    def decode(self, type_name, buf, *, max_bytes=4096, depth=0, _seen=None):
        msg = self.find(type_name) if isinstance(type_name, str) else type_name
        return self._decode_msg(msg, bytes(buf), max_bytes=max_bytes, depth=depth)

    def _decode_msg(self, msg, buf, *, max_bytes, depth):
        out = {"_type": msg.name}
        if depth > 40:
            out["_raw"] = buf[:64].hex()
            return out
        try:
            entries = _parse(buf)
        except Exception as e:
            out["_error"] = f"parse: {e}"
            out["_raw"] = buf[:96].hex()
            return out
        # packed repeated scalars: if field is repeated numeric but wire type 2, decode packed
        for fnum, wt, val in entries:
            fd = msg.by_num.get(fnum)
            if fd is None:
                key = f"_{fnum}"
                v = _scalar_repr(wt, val, max_bytes)
                _put(out, key, v)
                continue
            name = fd["name"]
            ftype = fd["type"]
            if ftype == "message":
                if wt != 2:
                    _put(out, name, {"_wire_error": wt, "_raw": _scalar_repr(wt, val, max_bytes)})
                    continue
                sub = self.find(fd["type_name"]) if fd["type_name"] else None
                if sub is None:
                    _put(out, name, {"_unknown_type": fd["type_name"], "_hex": bytes(val)[:max_bytes].hex()})
                else:
                    _put(out, name, self._decode_msg(sub, bytes(val), max_bytes=max_bytes, depth=depth + 1))
            elif ftype == "enum":
                if wt == 2 and fd["label"] == 3:
                    arr = []
                    i = 0
                    while i < len(val):
                        n, i = _varint(val, i)
                        arr.append(self._enum_repr(fd, n))
                    _put(out, name, arr)
                else:
                    n = val if isinstance(val, int) else int.from_bytes(val, "little")
                    _put(out, name, self._enum_repr(fd, n))
            else:
                if wt == 2 and fd["label"] == 3 and ftype in SCALAR_TYPES.values():
                    # packed repeated scalar
                    arr = []
                    i = 0
                    while i < len(val):
                        if ftype in ("fixed64", "double"):
                            arr.append(_scalar_repr(1, val[i:i + 8], max_bytes)); i += 8
                        elif ftype in ("fixed32", "float"):
                            arr.append(_scalar_repr(5, val[i:i + 4], max_bytes)); i += 4
                        else:
                            n, i = _varint(val, i)
                            arr.append(_int_repr(n, ftype))
                    _put(out, name, arr)
                else:
                    _put(out, name, _scalar_repr(wt, val, max_bytes, ftype=ftype))
        return out

    def _enum_repr(self, fd, n):
        name = self.enum_name(fd.get("type_name", ""), n)
        return f"{n} ({name})" if name else n

    def enum_name(self, enum_type, n):
        full = enum_type.lstrip(".")
        mp = self.enums.get(full) or self.enum_short.get(full.rsplit(".", 1)[-1])
        if mp and n in mp:
            return mp[n]
        return None


def _put(out, key, val):
    if key in out:
        if isinstance(out[key], list):
            out[key].append(val)
        else:
            out[key] = [out[key], val]
    else:
        out[key] = val


def _int_repr(n, ftype):
    if ftype in ("sint32", "sint64"):
        return (n >> 1) ^ -(n & 1)
    if ftype in ("int32", "int64", "enum") and n >= (1 << 63):
        return n - (1 << 64)
    return n


def _scalar_repr(wt, val, max_bytes, ftype=None):
    if wt == 0:
        return _int_repr(val, ftype or "")
    if wt == 1:
        if ftype == "double":
            return struct.unpack("<d", val)[0]
        return val.hex()
    if wt == 5:
        if ftype == "float":
            return struct.unpack("<f", val)[0]
        return val.hex()
    if wt == 2:
        raw = bytes(val)
        s = None
        try:
            s = raw.decode("utf-8")
            if not all(31 < ord(c) < 0x110000 for c in s):
                s = None
        except Exception:
            s = None
        if ftype == "string" and s is not None:
            return s
        if s is not None and ftype is None and len(raw) <= 200:
            return s
        hx = raw[:max_bytes].hex()
        return {"_hex": hx, "_len": len(raw)} if len(raw) > max_bytes or s is None else s
    return repr(val)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type")
    ap.add_argument("--hex")
    ap.add_argument("--file")
    ap.add_argument("--json")
    ap.add_argument("--dump")
    ap.add_argument("--search")
    ap.add_argument("--from-capture")
    ap.add_argument("--id", type=int)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--max-bytes", type=int, default=4096)
    ap.add_argument("--depth", type=int, default=2)
    args = ap.parse_args()
    reg = Registry().load()
    if args.dump:
        m = reg.find(args.dump)
        print(f"### {m.full} [{m.file}]")
        for fd in m.fields:
            tn = fd["type_name"].replace("com.tencent.nk.protocol.", "")
            print(f"  {fd['num']:>4} {fd['label']:<8} {fd['type']:<7} {tn:<44} {fd['name']}")
        for en, mp in m.enums.items():
            print(f"  enum {en}: " + ", ".join(f"{n}={v}" for v, n in mp.items()))
        return
    if args.search:
        rx = re.compile(args.search, re.I)
        seen = set()
        for full in sorted(reg.msgs):
            m = reg.msgs[full]
            if rx.search(full) and m.full not in seen:
                seen.add(m.full)
                print(m.full, m.file)
        return
    buf = None
    if args.hex:
        buf = bytes.fromhex(re.sub(r"\s+", "", args.hex))
    elif args.file:
        buf = open(args.file, "rb").read()
    elif args.from_capture:
        msgs = json.load(open(args.from_capture, encoding="utf-8"))
        cands = [m for m in msgs if m.get("type") == args.id]
        m = cands[args.index]
        buf = bytes.fromhex(m["gbody"])
        print(f"# capture {args.from_capture} type={args.id} index={args.index} len={len(buf)} tgcpseq={m.get('seq')} gseq={m.get('gseq')}", file=sys.stderr)
    if buf is None:
        raise SystemExit("need --hex/--file/--from-capture")
    tree = reg.decode(args.type, buf, max_bytes=args.max_bytes)
    if args.json:
        json.dump(tree, open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("saved", args.json)
    print(json.dumps(tree, ensure_ascii=False, indent=1)[:200000])


if __name__ == "__main__":
    main()
