# -*- coding: utf-8 -*-
"""Round 144 read-only helper: Lua 5.4 bytecode disassembler for analysis/mem23/arena.bin.

Fixes the field decoding of analysis/mem_lua.py (which mis-decodes Bx/sBx/sJ and
does not annotate RK operands).  Usage:

  python analysis/r144_lua_dis.py consts '<@./Module/...lua.bytes>' [line-lo] [line-hi]
  python analysis/r144_lua_dis.py dis    '<@./Module/...lua.bytes>' <line-lo> <line-hi> [const-regex]
  python analysis/r144_lua_dis.py funcs  '<@./Module/...lua.bytes>'

Only reads arena.bin; writes nothing.
"""
import re
import struct
import sys

sys.path.insert(0, "analysis")
import mem_lua  # noqa: E402

D, BASE = mem_lua.load("mem23")

# opcode -> format: iABC / iABx / iAsBx / iAx / isJ
FMT = {}
for _name in (
    "MOVE LOADKX LOADFALSE LFALSESKIP LOADTRUE LOADNIL GETUPVAL SETUPVAL GETTABUP "
    "GETTABLE GETI GETFIELD SETTABUP SETTABLE SETI SETFIELD NEWTABLE SELF ADDK SUBK "
    "MULK MODK POWK DIVK IDIVK BANDK BORK BXORK ADD SUB MUL MOD POW DIV IDIV BAND BOR "
    "BXOR SHL SHR MMBIN UNM BNOT NOT LEN CONCAT CLOSE TBC EQ LT LE EQK TEST TESTSET "
    "CALL TAILCALL RETURN RETURN0 RETURN1 TFORCALL SETLIST VARARG"
).split():
    FMT[_name] = "iABC"
for _name in "LOADI LOADF ADDI SHRI SHLI MMBINI MMBINK EQI LTI LEI GTI GEI".split():
    FMT[_name] = "iAsBx"  # pseudo: A + signed 8-bit B or C
for _name in "LOADK CLOSURE FORLOOP FORPREP TFORPREP TFORLOOP".split():
    FMT[_name] = "iABx"
FMT["JMP"] = "isJ"
FMT["EXTRAARG"] = "iAx"


def s17(v):
    return v - 0x20000 if v >= 0x10000 else v


def decode(w):
    op = w & 0x7F
    name = mem_lua.OPS.get(op, "OP%d" % op)
    fmt = FMT.get(name, "iABC")
    d = {"op": op, "name": name, "fmt": fmt, "w": w}
    if fmt == "iABC":
        d.update(A=(w >> 7) & 0xFF, k=(w >> 15) & 1, B=(w >> 16) & 0xFF, C=(w >> 24) & 0xFF)
    elif fmt == "iABx":
        d.update(A=(w >> 7) & 0xFF, Bx=(w >> 15) & 0x1FFFF)
    elif fmt == "iAsBx":
        d.update(A=(w >> 7) & 0xFF, B=(w >> 16) & 0xFF, C=(w >> 24) & 0xFF, k=(w >> 15) & 1)
        if name in ("EQI", "LTI", "LEI", "GTI", "GEI"):
            d["sB"] = d["B"] - 127
        if name in ("LOADI", "LOADF"):
            d["sBx"] = ((w >> 15) & 0x1FFFF) - 65535
        if name in ("ADDI", "SHRI", "SHLI"):
            d["sC"] = d["C"] - 127
    elif fmt == "isJ":
        d.update(sJ=((w >> 7) & 0x1FFFFFF) - 0xFFFFFF)
    elif fmt == "iAx":
        d.update(Ax=(w >> 7) & 0x1FFFFFF)
    return d


def kstr(cs, i):
    if 0 <= i < len(cs):
        c = cs[i]
        return repr(c)
    return "K[%d]?" % i


def rk(cs, k, c):
    return (kstr(cs, c) if k else "R%d" % c)


def raw_protos(src):
    out = []
    for pa, ints, ptrs in sorted(mem_lua.chunk_protos("mem23", src), key=lambda x: (x[1][7], x[1][8], x[0])):
        cs = mem_lua.consts("mem23", ints, ptrs)
        code = ptrs[1]
        n = ints[2]
        ws = [struct.unpack_from("<I", D, code - BASE + idx * 4)[0] for idx in range(n)]
        out.append({"pa": pa, "ints": ints, "ptrs": ptrs, "cs": cs, "ws": ws})
    return out


def annotate(fn, idx, d):
    cs = fn["cs"]
    name = d["name"]
    notes = []
    if name in ("GETFIELD", "GETTABUP", "SELF"):
        notes.append("K[%d]=%s" % (d["C"], kstr(cs, d["C"])))
        if name == "SELF" and d["k"]:
            pass
        elif name == "GETTABUP":
            notes.append("UV[%d]" % d["B"])
    elif name in ("SETFIELD", "SETTABUP"):
        notes.append("K[%d]=%s" % (d["B"], kstr(cs, d["B"])))
        notes.append("val=%s" % rk(cs, d["k"], d["C"]))
    elif name in ("SETTABLE", "SETI"):
        notes.append("val=%s" % rk(cs, d["k"], d["C"]))
    elif name in ("GETTABLE",):
        pass
    elif name in ("GETI",):
        pass
    elif name in ("ADDK", "SUBK", "MULK", "MODK", "POWK", "DIVK", "IDIVK", "BANDK", "BORK", "BXORK"):
        notes.append("K[%d]=%s" % (d["C"], kstr(cs, d["C"])))
    elif name == "EQK":
        notes.append("K[%d]=%s" % (d["B"], kstr(cs, d["B"])))
        notes.append("k=%d (%s)" % (d["k"], "eq" if d["k"] else "ne"))
    elif name in ("EQ", "LT", "LE"):
        notes.append("k=%d" % d["k"])
    elif name in ("EQI", "LTI", "LEI", "GTI", "GEI"):
        notes.append("sB=%d k=%d" % (d["sB"], d["k"]))
    elif name == "TEST":
        notes.append("k=%d" % d["k"])
    elif name == "TESTSET":
        notes.append("k=%d" % d["k"])
    elif name in ("LOADK", "CLOSURE"):
        notes.append("K[%d]=%s" % (d["Bx"], kstr(cs, d["Bx"])))
    elif name in ("LOADI", "LOADF"):
        notes.append("val=%d" % d["sBx"])
    elif name == "ADDI":
        notes.append("sC=%d" % d["sC"])
    elif name in ("SHRI", "SHLI"):
        notes.append("sC=%d" % d["sC"])
    elif name in ("MMBINI", "MMBINK"):
        notes.append("C=%d k=%d" % (d["C"], d["k"]))
        if name == "MMBINK":
            notes.append("K[%d]=%s" % (d["B"], kstr(cs, d["B"])))
    elif name == "JMP":
        notes.append("-> instr %d" % (idx + 1 + d["sJ"]))
    elif name == "FORLOOP":
        notes.append("-> instr %d" % (idx + 1 - d["Bx"]))
    elif name == "FORPREP":
        notes.append("if skip -> instr %d" % (idx + 1 + d["Bx"] + 1))
    elif name == "TFORPREP":
        notes.append("-> instr %d" % (idx + 1 + d["Bx"]))
    elif name == "TFORLOOP":
        notes.append("-> instr %d" % (idx + 1 - d["Bx"]))
    elif name == "SETLIST":
        notes.append("k=%d C=%d (start index %d)" % (d["k"], d["C"], d["C"] * 50 if d["C"] else 0))
    elif name == "EXTRAARG":
        notes.append("Ax=%d" % d["Ax"])
    return " ; ".join(notes)


def dump_fn(fn, regex=None):
    cs = fn["cs"]
    ints = fn["ints"]
    if regex is not None and not any(isinstance(c, str) and re.search(regex, c) for c in cs):
        return
    print("=== proto %s line %d..%d  k=%d code=%d" % (hex(fn["pa"]), ints[7], ints[8], ints[1], ints[2]))
    print("  K: " + "  ".join("[%d]=%r" % (i, c) for i, c in enumerate(cs)))
    for idx, w in enumerate(fn["ws"]):
        d = decode(w)
        name = d["name"]
        fmt = d["fmt"]
        if fmt == "iABC":
            reg = "A=%d B=%d C=%d k=%d" % (d["A"], d["B"], d["C"], d["k"])
            if name in ("LOADK", "LOADKX", "LOADI", "LOADF"):
                reg = "A=%d" % d["A"]
            elif name in ("EQI", "LTI", "LEI", "GTI", "GEI"):
                reg = "A=%d sB=%d k=%d" % (d["A"], d["sB"], d["k"])
            elif name in ("ADDI",):
                reg = "A=%d B=%d sC=%d" % (d["A"], d["B"], d["sC"])
            elif name in ("SHRI", "SHLI"):
                reg = "A=%d B=%d sC=%d" % (d["A"], d["B"], d["sC"])
            elif name == "MMBINI":
                reg = "A=%d sB=%d C=%d k=%d" % (d["A"], d["B"] - 127, d["C"], d["k"])
            elif name == "JMP":
                reg = ""
        elif fmt == "iABx":
            reg = "A=%d Bx=%d" % (d["A"], d["Bx"])
        elif fmt == "iAsBx":
            reg = "A=%d" % d["A"]
        elif fmt == "isJ":
            reg = ""
        else:
            reg = "Ax=%d" % d["Ax"]
        note = annotate(fn, idx, d)
        print("  %3d  %-11s %-25s %s" % (idx, name, reg, ("; " + note) if note else ""))


def main():
    mode = sys.argv[1]
    src = sys.argv[2] if len(sys.argv) > 2 else ""
    protos = raw_protos(src)
    if mode == "funcs":
        for fn in protos:
            ints = fn["ints"]
            cs = fn["cs"]
            strs = [c for c in cs if isinstance(c, str)]
            print("line %d..%d  k=%d code=%d  strs=%s" % (ints[7], ints[8], ints[1], ints[2], strs[:14]))
    elif mode == "consts":
        lo = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        hi = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
        for fn in protos:
            ints = fn["ints"]
            if not (lo <= ints[7] <= hi):
                continue
            print("=== line %d..%d code=%d" % (ints[7], ints[8], ints[2]))
            print("  K: " + "  ".join("[%d]=%r" % (i, c) for i, c in enumerate(fn["cs"])))
    elif mode == "dis":
        lo = int(sys.argv[3])
        hi = int(sys.argv[4])
        regex = re.compile(sys.argv[5]) if len(sys.argv) > 5 else None
        for fn in protos:
            ints = fn["ints"]
            if not (lo <= ints[7] <= hi):
                continue
            dump_fn(fn, regex)


if __name__ == "__main__":
    main()
