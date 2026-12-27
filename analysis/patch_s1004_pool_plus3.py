"""Local test-client sandbox patch: add season card pools (201/202/203) to story-1004 config.

Why: the client loads `pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`
(115 rows) instead of the main `HeroRecruitGeneralPool.pbin` (24 rows). The story-1004
table has no rows for 201/202/203 (问鼎卡包/割据卡包/群雄卡包), so the season card entries
driven by server `heroRecruit.recruitSeason(31)` + 1288 seasonCardInfo/packageWaitSelect/
packageInfo cannot resolve pool config and are not rendered.

This script appends the raw rows 201/202/203 from the main table (type=3, f28=2, unchanged)
to the story-1004 replace table. The result is a *sandbox-only* client config patch; it is
documented in README §15 and must be reverted with restore_s1004_pool.py (or the on-device
backup /sdcard/s1004_HeroRecruitGeneralPool_replace.pbin.orig).

Inputs (both pulled from the local test client com.chongfn.tmaoe):
  analysis/hot_lua/HeroRecruitGeneralPool.pbin.orig              (main table, encrypted)
  analysis/hot_lua/cfg2/dev1004_HeroRecruitGeneralPool_replace.pbin (story 1004, encrypted)
Output:
  analysis/hot_lua/cfg2/s1004_pool_plus3.pbin
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402
import proto_decode as D  # noqa: E402


def decrypt(path: str) -> bytes:
    return R._maybe_decrypt(open(path, "rb").read())


def encrypt(body: bytes) -> bytes:
    key = R.XOR_KEY
    return b"encrypt" + bytes(b ^ key[i % len(key)] for i, b in enumerate(body))


def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | 0x80 if n else b)
        if not n:
            return bytes(out)


def main() -> int:
    main_path = os.path.join(HERE, "hot_lua", "HeroRecruitGeneralPool.pbin.orig")
    story_path = os.path.join(HERE, "hot_lua", "cfg2", "dev1004_HeroRecruitGeneralPool_replace.pbin")
    out_path = os.path.join(HERE, "hot_lua", "cfg2", "s1004_pool_plus3.pbin")
    main = decrypt(main_path)
    nl = main.find(b"\n")
    raw_rows: dict[int, bytes] = {}
    for f, w, raw in D._parse(main[nl + 1 :]):
        if w == 2:
            row = R._row(raw)
            if row.get(1) in (201, 202, 203):
                raw_rows[int(row[1])] = bytes(raw)
    if sorted(raw_rows) != [201, 202, 203]:
        raise SystemExit(f"main table rows missing: {sorted(raw_rows)}")
    body = bytearray(decrypt(story_path))
    for pid in (201, 202, 203):
        row = raw_rows[pid]
        body += b"\x0a" + varint(len(row)) + row
    open(out_path, "wb").write(encrypt(bytes(body)))
    _header, rows = R.load(out_path)
    print("rows", len(rows), "season", [r.get(1) for r in rows if r.get(1) in (201, 202, 203)])
    for r in rows:
        if r.get(1) in (201, 202, 203):
            print(" ", r.get(1), r.get(2), r.get(12), "f28", r.get(28))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
