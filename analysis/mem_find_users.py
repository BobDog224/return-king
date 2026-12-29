# -*- coding: utf-8 -*-
"""Round 127 (D13): find every loaded Lua Proto whose constant table references a
given string (e.g. protocol name / Request wrapper / UI name).

Uses numpy from the bundled runtime to scan the 1GB arena once for all source
TString pointers, then checks each Proto's k-array span against target TStrings.

Usage:
  <bundled python> analysis/mem_find_users.py mem22 Name1 Name2 ...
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
print("loaded", len(d), "bytes base", hex(base))

# 1) source TStrings: @./...lua.bytes
srcs = {}
for m in re.finditer(rb"@\./[A-Za-z0-9_./\-]{3,160}?\.lua\.bytes", d):
    i = m.start()
    obj = base + i - 24
    srcs.setdefault(obj, m.group(0).decode("latin1"))
print("source TStrings:", len(srcs))

# 2) target TString objects (must be interned strings; search exact content)
targets = {}
for nm in NAMES:
    b = nm.encode()
    # try as NUL-terminated? content is raw bytes; find first occurrence
    i = d.find(b)
    if i < 0:
        print("target not found:", nm)
        continue
    targets[nm] = base + i - 24
print("targets:", {k: hex(v) for k, v in targets.items()})
target_by_obj = {v: k for k, v in targets.items()}

# 3) scan u64 values for pointers to any source TString object
src_keys = np.array(sorted(srcs.keys()), dtype=np.uint64)
arr = np.frombuffer(d, dtype="<u8")
pos = np.searchsorted(src_keys, arr)
pos_clipped = np.clip(pos, 0, len(src_keys) - 1)
mask = src_keys[pos_clipped] == arr
hits = np.nonzero(mask)[0]
print("source-pointer hits:", len(hits))

# 4) each hit at byte offset bpos -> proto ps = bpos - 112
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
    kaddr = ptrs[0]
    n = ints[1]
    if not (base <= kaddr < base + len(d)) or n <= 0 or n > 5000:
        continue
    # the value stored at ps+112 is the source TString object address
    src_obj = int(arr[idx])
    src = srcs.get(src_obj)
    if src is None:
        continue
    kbase = kaddr - base
    for k in range(n):
        if kbase + k * 16 + 8 > len(d):
            break
        val = struct.unpack_from("<Q", d, kbase + k * 16)[0]
        nm = target_by_obj.get(val)
        if nm is not None:
            found.append((src, ints[7], ints[8], nm, hex(base + ps)))

seen = set()
for src, l1, l2, nm, pa in sorted(set(found)):
    key = (src, nm)
    if key in seen:
        continue
    seen.add(key)
    print("HIT", nm, "in", src, "line", l1, "-", l2, pa)
if not found:
    print("no constant references found for targets")
