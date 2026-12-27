"""Readable row dumper for the client's decrypted config tables (pbin).

Tables are ``com.tencent.nk.xlsRes.table_<Name>`` header text followed by a
protobuf message whose repeated field(s) hold the rows (normally field 1;
some tables wrap a headSize/dataSize index + data blob).

Usage:
  python analysis/pbin_rows.py <Table.pbin> [--limit 5] [--id 14]
  python analysis/pbin_rows.py --search Hero
  python analysis/pbin_rows.py <Table.pbin> --keys

As a module:
  import pbin_rows as R
  rows = R.load("analysis/decrypted_pbin/CommonSkillConf.pbin")
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import proto_decode as D  # noqa: E402

DIRS = [os.path.join(HERE, "decrypted_pbin"), os.path.join(HERE, "puffer")]
XOR_KEY = b"stE87SXqBEYf2PA4qsvSeKbXuRVuP9qAOXp1SJiCOmGs813LYWz5RHe3uv0AlyZs"


def _maybe_decrypt(d: bytes) -> bytes:
    if d.startswith(b"encrypt"):
        body = d[7:]
        return bytes(body[i] ^ XOR_KEY[i % len(XOR_KEY)] for i in range(len(body)))
    return d


def _parse_rows(d: bytes):
    """Return (table_name, rows[list[dict]])."""
    d = _maybe_decrypt(d)
    nl = d.find(b"\n")
    header = d[:nl].decode("utf-8", "replace")
    rest = d[nl + 1 :]
    m = re.search(r"headSize\.(\d+)\.dataSize\.(\d+)", header)
    rows = []
    if m:
        head = int(m.group(1))
        data = int(m.group(2))
        hb = rest[:head]
        # locate data start: first 0x0a after head end (tolerant +0..+4)
        best = None
        for off in range(head, min(head + 5, len(rest))):
            if rest[off : off + 1] == b"\x0a":
                try:
                    es = D._parse(rest, off, off + data)
                    if len(es) >= 2:
                        best = (off, es)
                        break
                except Exception:
                    pass
        if best:
            for f, w, raw in best[1]:
                if w == 2:
                    rows.append(_row(raw))
    else:
        try:
            es = D._parse(rest)
        except Exception:
            es = []
        for f, w, raw in es:
            if w == 2:
                try:
                    rows.append(_row(raw))
                except Exception:
                    pass
    return header, rows


def _row(raw: bytes) -> dict:
    out = {}
    for f, w, v in D._parse(raw):
        val = v
        if w == 2:
            # keep strings as str; try nested protobuf otherwise keep bytes
            try:
                s = v.decode("utf-8")
                if all(32 <= ord(c) < 0x10000 for c in s) and not s.startswith("\x08"):
                    val = s
                else:
                    raise ValueError
            except Exception:
                try:
                    sub = D._parse(v)
                    if len(sub) <= 40 and all(w2 in (0, 2) for _, w2, _ in sub):
                        val = _row(v)
                    else:
                        val = v
                except Exception:
                    val = v
        if f in out:
            if not isinstance(out[f], list) or (out[f] and not isinstance(out[f][0], (dict, bytes, str))):
                out[f] = out[f] if isinstance(out[f], list) else [out[f]]
            out[f].append(val)
        else:
            out[f] = val
    return out


def load(path: str):
    return _parse_rows(open(path, "rb").read())


def _show_val(v, maxlen=90):
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}:{_show_val(x, 24)}" for k, x in list(v.items())[:10]) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_show_val(x, 24) for x in v[:6]) + "]"
    if isinstance(v, bytes):
        return v[:16].hex()
    s = str(v)
    return s if len(s) <= maxlen else s[:maxlen] + "…"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table", nargs="?")
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--id", type=int, default=None)
    ap.add_argument("--keys", action="store_true")
    ap.add_argument("--search", default=None)
    args = ap.parse_args()
    if args.search:
        rx = re.compile(args.search, re.I)
        for base in [os.path.join(HERE, "decrypted_pbin")]:
            for fn in sorted(os.listdir(base)):
                if fn.endswith(".pbin") and rx.search(fn):
                    print(fn)
        return
    if not args.table:
        raise SystemExit("need table or --search")
    path = args.table
    if not os.path.exists(path):
        path = os.path.join(HERE, "decrypted_pbin", args.table)
    header, rows = load(path)
    print(f"# {header}  rows={len(rows)}")
    if args.keys:
        keys = set()
        for r in rows:
            keys.update(r.keys())
        print("fields:", sorted(keys))
        return
    shown = 0
    for i, r in enumerate(rows):
        if args.id is not None and r.get(1) != args.id:
            continue
        print(f"[{i}] " + "  ".join(f"{k}={_show_val(v)}" for k, v in r.items()))
        shown += 1
        if shown >= args.limit:
            break


if __name__ == "__main__":
    main()
