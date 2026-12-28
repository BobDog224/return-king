# -*- coding: utf-8 -*-
"""Script-level evidence: where m_BtnLotteryRight / m_BtnLottery3 / m_BtnLottery are shown/hidden."""
import sys
sys.path.insert(0, 'analysis')
import dump_proto7 as D

src = './Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes'
ps = D.chunk_protos(src)
print('protos', len(ps))
for pa, ints, ptrs in sorted(ps, key=lambda x: x[1][7]):
    cs = D.consts(ints, ptrs)
    hits = [k for k, c in enumerate(cs) if isinstance(c, str) and ('BtnLottery' in c or c in ('SetVisible', 'HRPT_SeasonCardPackage', 'HRPT_Activity'))]
    if not any(isinstance(c, str) and 'BtnLottery' in c for c in cs):
        continue
    print('=== proto', hex(pa), 'L%d-%d' % (ints[7], ints[8]), 'code', ints[2])
    print('   K:', [(i, c) for i, c in enumerate(cs) if isinstance(c, str)])
    rows = D.disasm(ints, ptrs)
    show = set()
    for idx, line, name, A, B, C, k, Bx, sBx, sJ in rows:
        extra = ''
        if name in ('GETFIELD', 'GETTABUP', 'SELF') and C < len(cs):
            extra = ' K[%d]=%r' % (C, cs[C])
        if name in ('SETFIELD', 'SETTABUP') and B < len(cs):
            extra = ' K[%d]=%r' % (B, cs[B])
        if name == 'LOADK' and Bx < len(cs):
            extra = ' K[%d]=%r' % (Bx, cs[Bx])
        if 'BtnLottery' in extra or 'SetVisible' in extra or 'HRPT_' in extra:
            for j in range(max(0, idx - 3), min(len(rows), idx + 4)):
                show.add(j)
    for j in sorted(show):
        r = rows[j]
        idx, line, name, A, B, C, k, Bx, sBx, sJ = r
        extra = ''
        if name in ('GETFIELD', 'GETTABUP', 'SELF') and C < len(cs):
            extra = ' K[%d]=%r' % (C, cs[C])
        if name in ('SETFIELD', 'SETTABUP') and B < len(cs):
            extra = ' K[%d]=%r' % (B, cs[B])
        if name in ('LOADK',) and Bx < len(cs):
            extra = ' K[%d]=%r' % (Bx, cs[Bx])
        if name == 'JMP':
            extra = ' -> %d' % (idx + 1 + sJ)
        if name in ('LOADI', 'LOADF'):
            extra = ' sBx=%d' % sBx
        print('  %3d L%-4d %-10s A=%d B=%d C=%d k=%d%s' % (idx, line, name, A, B, C, k, extra))
