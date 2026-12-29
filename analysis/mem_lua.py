# -*- coding: utf-8 -*-
"""Round 127 helper: enumerate loaded Lua 5.4 chunks and disassemble from a
1GB Lua-heap memory dump (analysis/memNN/arena.bin).

Reuses the heap layout reverse-engineered in R112-R126 (dump_proto22.py):
  TString: short string tt=0x04 shrlen at +11 bytes at +24;
           long string tt=0x14... len at +16 bytes at +24.
  Proto:   ps = pointer_to_source_TString - 112
           9 ints at ps+16, 9 ptrs at ps+56 (k array = ptrs[0],
           source TString pointer = ps+112).

Usage (CLI):
  python analysis/mem_lua.py mem22 list [regex]
  python analysis/mem_lua.py mem13 consts <script-path-with-@> [regex]
  python analysis/mem_lua.py mem13 disasm <script-path-with-@> <lo> <hi> [regex]
"""
import re
import struct
import sys

CACHE = {}

BASES = {
    "mem8": 0x3836C000000,
    "mem9": 0x3DE86000000,
    "mem11": 0x30B0C000000,
    "mem12": 0x20F16000000,
    "mem13": 0x20F16000000,
    "mem14": 0x402AE000000,
    "mem16": 0x5A3A0000000,
    "mem22": 0x3B51A000000,
    "mem23": 0x4F14C000000,
}


def load(mem):
    if mem not in CACHE:
        d = open("analysis/%s/arena.bin" % mem, "rb").read()
        CACHE[mem] = (d, BASES.get(mem, 0x3B51A000000))
    return CACHE[mem]


def tstr(d, base, obj):
    o = obj - base
    if o < 0 or o + 24 > len(d):
        return None
    raw = d[o:o + 24]
    tt = raw[8]
    if tt == 0x04:
        ln = raw[11]
        return d[o + 24:o + 24 + ln].decode("latin1", "replace")
    if tt in (0x14, 0x54, 0x94, 0xd4, 0x10):
        ln = struct.unpack_from("<Q", raw, 16)[0]
        if ln < 400:
            return d[o + 24:o + 24 + ln].decode("latin1", "replace").rstrip("\x00")
    return None


def scripts(mem):
    d, base = load(mem)
    paths = set()
    for mm in re.finditer(rb"@[A-Za-z0-9_./\-]{4,160}?\.lua\.bytes", d):
        paths.add(mm.group(0).decode("latin1"))
    return sorted(paths)


def chunk_protos(mem, srcname):
    """srcname includes the leading '@' and './' (e.g. '@./Module/Hero/HeroNet.lua.bytes')."""
    d, base = load(mem)
    i = d.find(srcname.encode())
    if i < 0:
        return []
    obj = base + i - 24
    pat = struct.pack("<Q", obj)
    out = []
    for m in re.finditer(re.escape(pat), d):
        ps = m.start() - 112
        if ps < 0:
            continue
        ints = struct.unpack_from("<9i", d, ps + 16)
        ptrs = struct.unpack_from("<9Q", d, ps + 56)
        if all(0 <= x < 500000 for x in ints) and sum(1 for x in ptrs if base <= x < base + len(d)) >= 5:
            out.append((base + ps, ints, ptrs))
    return out


def consts(mem, ints, ptrs):
    d, base = load(mem)
    kaddr = ptrs[0]
    n = ints[1]
    res = []
    for i in range(n):
        off = kaddr - base + i * 16
        if off < 0 or off + 16 > len(d):
            break
        raw = d[off:off + 16]
        ptr = struct.unpack_from("<Q", raw, 0)[0]
        tag = raw[8]
        if (tag & 0x0F) == 4:  # string (tag 0x04/0x44/0x84/c4)
            s = tstr(d, base, ptr)
            res.append(s if s is not None else repr(raw))
        elif tag in (0x03, 0x83):  # integer (per dump_proto22)
            res.append(struct.unpack_from("<q", raw, 0)[0])
        elif tag in (0x13, 0x93):  # float (per dump_proto22)
            res.append(struct.unpack_from("<d", raw, 0)[0])
        elif tag in (0x01, 0x11):
            res.append(bool(tag & 0x10))
        elif tag == 0:
            res.append(None)
        else:
            res.append("<t%02x>" % tag)
    return res


OPS = {
    0: "MOVE", 1: "LOADI", 2: "LOADF", 3: "LOADK", 4: "LOADKX", 5: "LOADFALSE", 6: "LFALSESKIP",
    7: "LOADTRUE", 8: "LOADNIL", 9: "GETUPVAL", 10: "SETUPVAL", 11: "GETTABUP", 12: "GETTABLE",
    13: "GETI", 14: "GETFIELD", 15: "SETTABUP", 16: "SETTABLE", 17: "SETI", 18: "SETFIELD",
    19: "NEWTABLE", 20: "SELF", 21: "ADDI", 22: "ADDK", 23: "SUBK", 24: "MULK", 25: "MODK",
    26: "POWK", 27: "DIVK", 28: "IDIVK", 29: "BANDK", 30: "BORK", 31: "BXORK", 32: "SHRI",
    33: "SHLI", 34: "ADD", 35: "SUB", 36: "MUL", 37: "MOD", 38: "POW", 39: "DIV", 40: "IDIV",
    41: "BAND", 42: "BOR", 43: "BXOR", 44: "SHL", 45: "SHR", 46: "MMBIN", 47: "MMBINI",
    48: "MMBINK", 49: "UNM", 50: "BNOT", 51: "NOT", 52: "LEN", 53: "CONCAT", 54: "CLOSE",
    55: "TBC", 56: "JMP", 57: "EQ", 58: "LT", 59: "LE", 60: "EQK", 61: "EQI", 62: "LTI",
    63: "LEI", 64: "GTI", 65: "GEI", 66: "TEST", 67: "TESTSET", 68: "CALL", 69: "TAILCALL",
    70: "RETURN", 71: "RETURN0", 72: "RETURN1", 73: "FORLOOP", 74: "FORPREP", 75: "TFORPREP",
    76: "TFORCALL", 77: "TFORLOOP", 78: "SETLIST", 79: "CLOSURE", 80: "VARARG", 81: "VARARGPREP",
    82: "EXTRAARG",
}
FIELDS = [
    ("op", 7), ("A", 8), ("k", 1), ("B", 8), ("C", 8), ("Bx", 17), ("sBx", 17),
    ("Ax", 25), ("sJ", 25), ("sAx", 24),
]


def disasm(mem, ints, ptrs):
    d, base = load(mem)
    code = ptrs[1]
    n = ints[2]
    res = []
    for idx in range(n):
        off = code - base + idx * 4
        if off < 0 or off + 4 > len(d):
            break
        ins = struct.unpack_from("<I", d, off)[0]
        vals = {}
        for nm, w in FIELDS:
            if nm == "op":
                vals[nm] = ins & 0x7F
                ins >>= 7
            elif nm == "k":
                vals[nm] = ins & 1
                ins >>= 1
            elif nm == "sBx":
                vals[nm] = (ins & ((1 << w) - 1)) - (1 << (w - 1)) + 1
                ins >>= w
            elif nm == "sJ":
                vals[nm] = (ins & ((1 << w) - 1)) - (1 << (w - 1)) + 1
                ins >>= w
            elif nm == "sAx":
                vals[nm] = (ins & ((1 << w) - 1)) - (1 << (w - 1)) + 1
                ins >>= w
            else:
                vals[nm] = ins & ((1 << w) - 1)
                ins >>= w
        res.append((idx, vals))
    return res


def dump_script(mem, src, lo=0, hi=10 ** 9, const_re=None, dis=None):
    """Print protos of one script; const_re filters protos by matching constant."""
    ps = chunk_protos(mem, src)
    for pa, ints, ptrs in sorted(ps, key=lambda x: x[1][7]):
        cs = consts(mem, ints, ptrs)
        if src and not (lo <= ints[7] <= hi):
            continue
        if const_re is not None and not any(isinstance(c, str) and re.search(const_re, c) for c in cs):
            continue
        print("=== proto", hex(pa), "line", ints[7], ints[8], "k", ints[1], "code", ints[2])
        print("   K:", [(i, c) for i, c in enumerate(cs) if c is not None][:40])
        if dis:
            for idx, v in disasm(mem, ints, ptrs):
                name = OPS.get(v["op"], str(v["op"]))
                extra = ""
                if name in ("GETFIELD", "GETTABUP") and v["C"] < len(cs):
                    extra = " ; K[%d]=%r" % (v["C"], cs[v["C"]])
                elif name in ("SETFIELD", "SETTABUP") and v["B"] < len(cs):
                    extra = " ; K[%d]=%r (val R%d)" % (v["B"], cs[v["B"]], v["C"])
                elif name == "SELF" and v["C"] < len(cs):
                    extra = " ; K[%d]=%r" % (v["C"], cs[v["C"]])
                elif name in ("LOADK", "LOADKX") and v["Bx"] < len(cs):
                    extra = " ; K[%d]=%r" % (v["Bx"], cs[v["Bx"]])
                elif name in ("GETUPVAL", "SETUPVAL"):
                    extra = " ; UV[%d]" % v["B"]
                elif name == "JMP":
                    extra = " ; -> instr %d" % (idx + 1 + v["sJ"])
                print("  %3d L%-4d %-10s A=%d B=%d C=%d k=%d Bx=%d sBx=%d%s" % (
                    idx, 0, name, v["A"], v["B"], v["C"], v["k"], v["Bx"], v["sBx"],
                    extra))


if __name__ == "__main__":
    mem = sys.argv[1]
    mode = sys.argv[2]
    if mode == "list":
        pat = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None
        for p in scripts(mem):
            if pat is None or pat.search(p):
                print(p)
    elif mode == "consts":
        src = sys.argv[3]
        pat = sys.argv[4] if len(sys.argv) > 4 else None
        for pa, ints, ptrs in sorted(chunk_protos(mem, src), key=lambda x: x[1][7]):
            cs = consts(mem, ints, ptrs)
            if pat and not any(isinstance(c, str) and re.search(pat, c) for c in cs):
                continue
            print("=== line", ints[7], hex(pa), "K:", [(i, c) for i, c in enumerate(cs) if c is not None][:40])
    elif mode == "disasm":
        src = sys.argv[3]
        lo, hi = int(sys.argv[4]), int(sys.argv[5])
        pat = sys.argv[6] if len(sys.argv) > 6 else None
        dump_script(mem, src, lo, hi, pat, dis=True)
