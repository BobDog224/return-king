# -*- coding: utf-8 -*-
"""Round 98（D18）沙箱配置补丁：向 story-1004 的 HeroRecruitGeneralPool_replace 追加
自建「英杰招募」池行（id=700, poolType=8=HRPT_YingJieRecruit）。

【R141 已被取代】官方 type=8 池在 data_story_65535 的 HeroRecruitGeneralPool_replace.pbin
row 500「传奇英杰」（id=500, f16=26 赵云）；R141 用 `analysis/r141_patch_pool500_yingjie.py`
把官方 500 行并入 server/hotfix 表并删除 700 行。本脚本仅保留为 R98 历史记录，勿再运行。

背景：
- 客户端「传奇殿堂 → 前往招募」调用 OpenHeroMainLotter(HRPT_YingJieRecruit=8)；
- Menu_HeroLotteryMain_UGUI.SelectType(8) 在 allCfg 中查找 poolType==8 的卡池；
- 原 story-1004 表（118 行）与主表都没有 type=8 行 → 回退到默认普通池（实机 r1132）。
- 本补丁追加自建行 700：type=8、cost={3:1,4:5,5:2055}（传奇英杰招募券 单抽/五连）、
  name=英杰招募；group 沿用 1052（保证客户端按 group 查配置不 nil），field16=15（女帝）。
- Server 端 hero_recruit.YINGJIE_POOL_ID=700 会特殊处理预览/抽取/扣券/激活 isCollectorHero。
- 这是沙箱自建规则，不是官方配置；实际官方 英杰池 id/概率/奖励未知（未抓包）。
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402

TARGET = os.path.join(os.path.dirname(HERE), "server", "hotfix", "HeroRecruitGeneralPool_replace.pbin")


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


def parse_fields(raw: bytes) -> list[tuple[int, int, bytes]]:
    """Return [(field_no, wire_type, raw_bytes_including_tag)] top-level."""
    out = []
    pos = 0
    while pos < len(raw):
        start = pos
        tag, pos = read_varint(raw, pos)
        fno, wt = tag >> 3, tag & 7
        if wt == 0:
            _v, pos = read_varint(raw, pos)
        elif wt == 2:
            ln, pos = read_varint(raw, pos)
            pos += ln
        elif wt == 1:
            pos += 8
        elif wt == 5:
            pos += 4
        else:
            raise SystemExit(f"unsupported wire {wt} at {pos}")
        out.append((fno, wt, raw[start:pos]))
    return out


def ld(field: int, payload: bytes) -> bytes:
    return varint((field << 3) | 2) + varint(len(payload)) + payload


def vi(field: int, value: int) -> bytes:
    return varint((field << 3) | 0) + varint(value)


def main() -> int:
    raw_all = open(TARGET, "rb").read()
    plain = R._maybe_decrypt(raw_all)
    nl = plain.find(b"\n")
    header = plain[:nl]
    body = bytearray(plain[nl + 1:])
    # locate row 600 raw bytes from body
    pos = 0
    row600 = None
    rows_kept = bytearray()
    needle = header[:0]  # unused
    # body is sequence of 0x0a len row
    while pos < len(body):
        start = pos
        if body[pos] != 0x0A:
            raise SystemExit(f"unexpected body byte at {pos}: {body[pos]:02x}")
        pos += 1
        ln, pos = read_varint(body, pos)
        row = bytes(body[pos:pos + ln])
        pos += ln
        fields = {f: r for f, w, r in parse_fields(row)}
        # id = field1 varint
        fid, _p = read_varint(fields[1][1:], 0)
        if fid == 600:
            row600 = row
        if fid == 700:
            continue  # drop old custom row if re-run
        rows_kept += body[start:pos]
    if row600 is None:
        raise SystemExit("row 600 not found in hotfix table")
    # 以 row 600 为模板逐字段替换，保留 poster/规则文案等附加字段，避免客户端缺字段 nil。
    replace = {
        1: vi(1, 700),
        2: vi(2, 8),  # HRPT_YingJieRecruit
        8: ld(8, vi(3, 1) + vi(4, 5) + vi(5, 2055)),  # 单抽 1 券 / 五连 5 券 (2055)
        12: ld(12, "英杰招募".encode("utf-8")),
        13: ld(13, "使用传奇英杰招募券招募传奇英杰；获得英雄并激活英杰状态（自建规则）".encode("utf-8")),
        15: vi(15, 501),
        16: vi(16, 52),  # 沿用 600 的 field16（英雄/场景关联）；服务端 featured 仍为 15
    }
    row700 = bytearray()
    seen = set()
    for fno, _w, raw in parse_fields(row600):
        if fno in replace:
            row700 += replace[fno]
            seen.add(fno)
        else:
            row700 += raw
    for fno, raw in replace.items():
        if fno not in seen:
            row700 += raw
    out_plain = bytes(header) + b"\n" + bytes(rows_kept) + b"\x0a" + varint(len(row700)) + bytes(row700)
    key = R.XOR_KEY
    out_enc = b"encrypt" + bytes(b ^ key[i % len(key)] for i, b in enumerate(out_plain))
    open(TARGET, "wb").write(out_enc)
    _h, rows = R.load(TARGET)
    print("rows", len(rows), "row700", [r for r in rows if r.get(1) == 700][:1])
    print("row600", [r for r in rows if r.get(1) == 600][:1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
