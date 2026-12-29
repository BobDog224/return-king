# -*- coding: utf-8 -*-
"""Round 170: scan all loaded r169mem scripts for protos referencing equipment-fragment
(core item) / decompose / transform TextClient keys, to locate the UI script(s) and
their protocol calls (offline Lua proto scan)."""
import sys
sys.path.insert(0, 'analysis')
import mem_lua as M

d = open('analysis/r169mem/arena.bin', 'rb').read()
base = 0x2875E000000
M.CACHE['r169'] = (d, base)
KW = (
    'Equip_CoreItemBag_DecomposeTitle', 'Equip_CoreItemBag_DecomposeTips', 'Equip_CoreItem_DecomposeTitle',
    'EquipTransformDone', 'EquipDecomposeDone', 'EquipRefine_CoreItemBag', 'EquipCantTipsContent',
    'EquipCantTipsJump', 'EquipRefine_CoreItem', 'Equip_DecomposeAllTips', 'DecomposeTips',
    'DecomposeRank_', 'EquipDecomposeRewards', 'EquipRefine_UnLockCoreItem', 'EquipShift_Ttitle',
    'EquipShift_ShiftEquipDesc', 'EquipShift_Shift',
)
out = []
for src in M.scripts('r169'):
    try:
        ps = M.chunk_protos('r169', src)
    except Exception:
        continue
    for pa, ints, ptrs in sorted(ps, key=lambda x: x[1][7]):
        try:
            cs = M.consts('r169', ints, ptrs)
        except Exception:
            continue
        hit = [c for c in cs if isinstance(c, str) and any(k in c for k in KW)]
        if hit:
            out.append((src, ints[7], ints[8], hit))
            print(src.split('/')[-1], ints[7], ints[8], hit, flush=True)
print('TOTAL', len(out), flush=True)
