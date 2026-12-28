# -*- coding: utf-8 -*-
"""Build hotfix RecruitPoolPackageConfig_replace.pbin: totalSelectCnt 3->1 for season packages 10201-10203.

本地 story-1004 `RecruitPoolPackageConfig_replace.pbin` 的 10201/10202/10203 行：
  poolInfo=[201]/[202]/[203]（各 1 个池）、defaultSelectPools=[201]/[202]/[203]、
  totalSelectCnt=3。客户端 `Menu_HeroesRallyRemake`：`m_Btn:SetEnable(count >= totalSelectCnt)`，
  count 由 defaultSelectPools 初始化且只能从 poolInfo 增选 → 1 >= 3 永不成立（确定灰显）。
  自建规则：每包仅 1 个池，把 totalSelectCnt 改为 1（1/1），使选池确认可用；其余字节不变。
"""
import sys
sys.path.insert(0, 'analysis')
import pbin_rows as R

src = 'analysis/apk_story/s1004_RecruitPoolPackageConfig_replace.pbin'
enc = open(src, 'rb').read()
plain = bytearray(R._maybe_decrypt(enc))
patched = 0
for rid, pat in [(10201, b'\x08\xd9\x4f'), (10202, b'\x08\xda\x4f'), (10203, b'\x08\xdb\x4f')]:
    idxs = [x for x in range(len(plain)) if plain.startswith(pat, x)]
    assert len(idxs) == 1, (rid, idxs)
    x = idxs[0]
    # row: field1 (3 bytes), field2 tag 0x12 len 0x08 + 8 bytes, then 0x18 0x03
    off = x + 3 + 2 + 8
    assert plain[off] == 0x18 and plain[off + 1] == 0x03, (rid, hex(off), plain[off:off + 8].hex())
    plain[off + 1] = 0x01
    patched += 1

key = R.XOR_KEY
body = bytes(b ^ key[i % len(key)] for i, b in enumerate(plain))
out = b'encrypt' + body
outp = 'server/hotfix/RecruitPoolPackageConfig_replace.pbin'
open(outp, 'wb').write(out)
print('patched rows', patched, 'out bytes', len(out))

# verify
h, rows = R.load(outp)
print(h, 'rows', len(rows))
for i in range(3):
    r = rows[i]
    print('row', r.get(1), 'poolInfo', r.get(2), 'f3', r.get(3), 'f4', r.get(4))
# verify rest identical to source
h0, rows0 = R.load(src)
for i in range(3, len(rows)):
    assert rows[i] == rows0[i], i
print('other rows unchanged:', len(rows) - 3)
