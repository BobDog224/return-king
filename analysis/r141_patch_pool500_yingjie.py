# -*- coding: utf-8 -*-
"""Round 141（D18b）：把官方「传奇英杰」招募池行并入 story-1004 热更表。

发现：
- `analysis/apk_story/s65535_HeroRecruitGeneralPool_replace.pbin`（330 行，APK 内
  `pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin`）包含官方 type=8
  （HRPT_YingJieRecruit）池行：**id=500、name=传奇英杰、cost={3:1,4:5,5:2055}、
  field16=26（赵云）、field50=1026、field18=10、field36=200、field40=99999**。
- story-1004 的 replace 表（115 行）没有该行；之前 Round 98/99 因此在 story-1004 下
  自建了 700 行（type=8、name=英杰招募、field16=52）。这是「官方无 type=8 池」误判的
  来源——官方行在 story-65535 表中。

本脚本：
- 读取当前热更表 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（encrypt-XOR json 格式，
  已含 story-1004 原始行 + 201-203 赛季池 + 文案补丁）；
- 删除旧的 500/700 行（可重复运行），把 65535 表的 **500 行原始字节** 追加进去；
- 其余行原样保留；输出仍是 `encrypt`+XOR 格式（客户端 1379 热更按此读取）。

用法：python analysis/r141_patch_pool500_yingjie.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402

TARGET = os.path.join(os.path.dirname(HERE), "server", "hotfix", "HeroRecruitGeneralPool_replace.pbin")
SOURCE = os.path.join(HERE, "apk_story", "s65535_HeroRecruitGeneralPool_replace.pbin")


def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | 0x80 if n else b)
        if not n:
            return bytes(out)


def read_varint(buf: bytes, pos: int) -> tuple[int, int]:
    shift = 0
    val = 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, pos
        shift += 7


def iter_rows(plain: bytes, header_end: int):
    """Yield (row_id, raw_row_bytes) for a table payload (0x0a len row ...)."""
    pos = header_end
    while pos < len(plain):
        if plain[pos] != 0x0A:
            raise SystemExit(f"unexpected body byte at {pos}: {plain[pos]:02x}")
        start = pos
        pos += 1
        ln, pos = read_varint(plain, pos)
        row = plain[pos:pos + ln]
        pos += ln
        # field 1 = id varint: tag 0x08
        if row[:1] != b"\x08":
            raise SystemExit("row without field1 id")
        rid, _ = read_varint(row, 1)
        yield rid, plain[start:pos], row


def main() -> int:
    # ---- source: official 500 row from story-65535 table ----
    src_plain = R._maybe_decrypt(open(SOURCE, "rb").read())
    src_nl = src_plain.find(b"\n")
    src_row500 = None
    for rid, _raw, row in iter_rows(src_plain, src_nl + 1):
        if rid == 500:
            src_row500 = row
            break
    if src_row500 is None:
        raise SystemExit("official pool 500 row not found in story-65535 table")
    fields = {}
    # quick sanity: decode known int fields
    p = 0
    while p < len(src_row500):
        tag, p = read_varint(src_row500, p)
        fno, wt = tag >> 3, tag & 7
        if wt == 0:
            v, p = read_varint(src_row500, p)
            fields.setdefault(fno, []).append(v)
        elif wt == 2:
            ln, p = read_varint(src_row500, p)
            fields.setdefault(fno, []).append(src_row500[p:p + ln])
            p += ln
        else:
            raise SystemExit(f"unexpected wire {wt}")
    assert fields.get(1) == [500] and fields.get(2) == [8], fields
    assert fields.get(16) == [26] and fields.get(50) == [1026], fields
    print("source row 500: len", len(src_row500), "type", fields[2], "f16", fields[16], "f50", fields[50])

    # ---- target: rebuild hotfix table with official 500 row, drop 500/700 ----
    raw = open(TARGET, "rb").read()
    plain = R._maybe_decrypt(raw)
    nl = plain.find(b"\n")
    header = plain[:nl]
    kept = bytearray()
    dropped = []
    for rid, rawrow, _row in iter_rows(plain, nl + 1):
        if rid in (500, 700):
            dropped.append(rid)
            continue
        kept += rawrow
    out_plain = bytes(header) + b"\n" + bytes(kept) + b"\x0a" + varint(len(src_row500)) + src_row500
    key = R.XOR_KEY
    out_enc = b"encrypt" + bytes(b ^ key[i % len(key)] for i, b in enumerate(out_plain))
    open(TARGET, "wb").write(out_enc)

    _h, rows = R.load(TARGET)
    ids = [r.get(1) for r in rows]
    print("dropped", dropped, "rows now", len(rows), "has500", 500 in ids, "has700", 700 in ids)
    r500 = next(r for r in rows if r.get(1) == 500)
    print("row500:", {k: (str(v)[:60]) for k, v in r500.items()})
    print("row600 kept:", any(r.get(1) == 600 for r in rows), "row201 kept:", any(r.get(1) == 201 for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
