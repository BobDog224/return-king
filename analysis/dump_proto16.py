# -*- coding: utf-8 -*-
"""mem8 (army-entity-loaded) Lua 5.4 proto dumper; arena base 0x3836c000000."""
import struct, re, sys

d = open('analysis/mem16/arena.bin', 'rb').read()
base = 0x5a3a0000000


def rd(addr, n):
    o = addr - base
    return d[o:o + n] if 0 <= o and o + n <= len(d) else b''


def tstr(obj):
    raw = rd(obj, 24)
    if len(raw) < 24:
        return None
    tt = raw[8]
    if tt == 0x04:  # short string (TString header: tt=0x04, shrlen at +11, bytes at +24)
        ln = raw[11]
        return rd(obj + 24, ln).decode('latin1', 'replace')
    if tt in (0x14, 0x54, 0x94, 0xd4, 0x10):  # long string (len at +16)
        ln = struct.unpack_from('<Q', raw, 16)[0]
        if ln < 400:
            return rd(obj + 24, ln).decode('latin1', 'replace').rstrip('\x00')
    return None


def consts(ints, ptrs):
    kaddr = ptrs[0]
    n = ints[1]
    raw = rd(kaddr, n * 16)
    out = []
    for i in range(n):
        val = struct.unpack_from('<Q', raw, i * 16)[0]
        t = raw[i * 16 + 8]
        if (t & 0x0f) == 4:
            out.append(tstr(val))
        elif t in (0x03, 0x83):
            out.append(struct.unpack_from('<q', raw, i * 16)[0])
        elif t in (0x13, 0x93):
            out.append(struct.unpack_from('<d', raw, i * 16)[0])
        elif t in (0x01, 0x11):
            out.append(bool(t & 0x10))
        elif t == 0:
            out.append(None)
        else:
            out.append('<t%02x>' % t)
    return out


ops = 'MOVE LOADI LOADF LOADK LOADKX LOADFALSE LFALSESKIP LOADTRUE LOADNIL GETUPVAL SETUPVAL GETTABUP GETTABLE GETI GETFIELD SETTABUP SETTABLE SETI SETFIELD NEWTABLE SELF ADDI ADDK SUBK MULK MODK POWK DIVK IDIVK BANDK BORK BXORK SHRI SHLI ADD SUB MUL MOD POW DIV IDIV BAND BOR BXOR SHL SHR MMBIN MMBINI MMBINK UNM BNOT NOT LEN CONCAT CLOSE TBC JMP EQ LT LE EQK EQI LTI LEI GTI GEI TEST TESTSET CALL TAILCALL RETURN RETURN0 RETURN1 FORLOOP FORPREP TFORPREP TFORCALL TFORLOOP SETLIST CLOSURE VARARG VARARGPREP EXTRAARG'.split()


def disasm(ints, ptrs):
    code = rd(ptrs[1], ints[2] * 4)
    lin = rd(ptrs[4], ints[3])
    line = 0
    res = []
    for idx in range(0, len(code), 4):
        i = int.from_bytes(code[idx:idx + 4], 'little')
        op = i & 0x7f
        A = (i >> 7) & 0xff
        k = (i >> 15) & 1
        B = (i >> 16) & 0xff
        C = (i >> 24) & 0xff
        Bx = (i >> 15) & 0x1ffff
        sBx = Bx - 65535
        sJ = ((i >> 7) & 0x1ffffff) - ((1 << 24) - 1)
        name = ops[op] if op < len(ops) else 'OP%d' % op
        if idx // 4 < len(lin):
            line += struct.unpack('b', lin[idx // 4:idx // 4 + 1])[0]
        res.append((idx // 4, line, name, A, B, C, k, Bx, sBx, sJ))
    return res


def chunk_protos(srcname):
    i = d.find(('@' + srcname).encode())
    if i < 0:
        return []
    obj = base + i - 24
    pat = struct.pack('<Q', obj)
    out = []
    for m in re.finditer(re.escape(pat), d):
        ps = m.start() - 112
        if ps < 0:
            continue
        ints = struct.unpack_from('<9i', d, ps + 16)
        ptrs = struct.unpack_from('<9Q', d, ps + 56)
        if all(0 <= x < 500000 for x in ints) and sum(1 for x in ptrs if base <= x < base + len(d)) >= 5:
            out.append((base + ps, ints, ptrs))
    return out


if __name__ == '__main__':
    src = sys.argv[1]
    mode = sys.argv[2]
    ps = chunk_protos(src)
    for pa, ints, ptrs in sorted(ps, key=lambda x: x[1][7]):
        if mode == 'list':
            print(hex(pa), 'line', ints[7], ints[8], 'k', ints[1], 'code', ints[2], 'p', ints[4])
        elif mode == 'consts':
            cs = consts(ints, ptrs)
            print('--- proto', hex(pa), 'line', ints[7], ints[8])
            print('   ', [(i, c) for i, c in enumerate(cs)])
        elif mode == 'disasm' and len(sys.argv) > 4:
            lo, hi = int(sys.argv[3]), int(sys.argv[4])
            if not lo <= ints[7] <= hi:
                continue
            cs = consts(ints, ptrs)
            print('=== proto', hex(pa), 'line', ints[7], ints[8], 'k', ints[1])
            print('   K:', [(i, c) for i, c in enumerate(cs)])
            for row in disasm(ints, ptrs):
                idx, line, name, A, B, C, k, Bx, sBx, sJ = row
                extra = ''
                if name in ('GETFIELD', 'GETTABUP') and C < len(cs):
                    extra = ' ; K[%d]=%r' % (C, cs[C])
                if name in ('SETFIELD', 'SETTABUP') and B < len(cs):
                    extra = ' ; K[%d]=%r (val R%d)' % (B, cs[B], C)
                if name == 'SELF' and C < len(cs):
                    extra = ' ; K[%d]=%r' % (C, cs[C])
                if name in ('GETUPVAL', 'SETUPVAL'):
                    extra = ' ; UV[%d]' % B
                if name in ('LOADK', 'LOADKX'):
                    if Bx < len(cs):
                        extra = ' ; K[%d]=%r' % (Bx, cs[Bx])
                if name in ('JMP',):
                    extra = ' ; -> instr %d' % (idx + 1 + sJ)
                if name in ('LOADI', 'LOADF', 'ADDI'):
                    extra = ' ; sBx/sC=%d' % (sBx if name != 'ADDI' else C - 128)
                print('  %3d L%-4d %-10s A=%d B=%d C=%d k=%d Bx=%d sBx=%d%s' % (idx, line, name, A, B, C, k, Bx, sBx, extra))

