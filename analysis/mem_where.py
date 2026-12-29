# -*- coding: utf-8 -*-
"""Round 128 helper: locate which loaded Lua Proto references a given TString
(as k constant, locvar name, upvalue name, nested-proto name etc.).

Usage: <bundled python> analysis/mem_where.py mem22 Name1 Name2 ...
"""
import re
import struct
import sys

import numpy as np

MEM = sys.argv[1] if len(sys.argv) > 1 else "mem22"
NAMES = sys.argv[2:]
BASES = {"mem13": 0x20F16000000, "mem14": 0x402AE000000, "mem16": 0x5A3A0000000, "mem22": 0x3B51A000000}
base = BASES.get(MEM, 0x3B51A000000)

d = open("analysis/%s/arena.bin" % MEM, "rb").read()
print("loaded", len(d), "base", hex(base))

srcs = {}
for m in re.finditer(rb"@\./[A-Za-z0-9_./\-]{3,160}?\.lua\.bytes", d):
    srcs.setdefault(base + m.start() - 24, m.group(0).decode("latin1"))

# targets
tobjs = {}
for nm in NAMES:
    i = d.find(nm.encode())
    if i < 0:
        print("target not found:", nm)
        continue
    tobjs[nm] = base + i - 24
print("targets:", {k: hex(v) for k, v in tobjs.items()})

# enumerate all protos via pointers to source TStrings
src_keys = np.array(sorted(srcs.keys()), dtype=np.uint64)
arr = np.frombuffer(d, dtype="<u8")
pos = np.clip(np.searchsorted(src_keys, arr), 0, len(src_keys) - 1)
hits = np.nonzero(src_keys[pos] == arr)[0]
print("source-pointer hits:", len(hits))

# collect refs for targets (all memory offsets)
refs = {}
for nm, tobj in tobjs.items():
    pat = struct.pack("<Q", tobj)
    refs[nm] = [m.start() for m in re.finditer(re.escape(pat), d)]

found = []
for idx in hits:
    bpos = int(idx) * 8
    ps = bpos - 112
    if ps < 0 or ps + 128 > len(d):
        continue
    ints = struct.unpack_from("<9i", d, ps + 16)
    ptrs = struct.unpack_from("<9Q", d, ps + 56)
    if not all(0 <= x < 500000 for x in ints):
        continue
    if sum(1 for x in ptrs if base <= x < base + len(d)) < 5:
        continue
    src = srcs.get(int(arr[idx]))
    if src is None:
        continue
    for nm, roffs in refs.items():
        for o in roffs:
            region = None
            if base <= ptrs[0] < base + len(d) and ptrs[0] - base <= o < ptrs[0] - base + ints[1] * 16:
                region = "K"
            elif base <= ptrs[5] < base + len(d) and ptrs[5] - base <= o < ptrs[5] - base + max(0, ints[5]) * 16:
                region = "locvar[%d]" % ((o - (ptrs[5] - base)) // 16)
            elif base <= ptrs[6] < base + len(d) and ptrs[6] - base <= o < ptrs[6] - base + max(0, ints[6]) * 16:
                region = "upval[%d]" % ((o - (ptrs[6] - base)) // 16)
            elif base <= ptrs[2] < base + len(d) and ptrs[2] - base <= o < ptrs[2] - base + max(0, ints[4]) * 8:
                region = "p[%d]" % ((o - (ptrs[2] - base)) // 8)
            if region:
                found.append((nm, src, ints[7], ints[8], region, hex(base + ps)))
for row in sorted(set(found)):
    print("HIT", row[0], "|", row[1], "| line", row[2], "-", row[3], "|", row[4], "| proto", row[5])
if not found:
    print("no proto references found")
