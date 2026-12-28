# -*- coding: utf-8 -*-
"""Round 105（D8c）：「概率详情」补数据 —— 给 story-1004 的 HeroRecruitGeneralPool_replace
每一行补上 field 21 `probabilityDesc`（ResHero.pb 实测字段号 21，optional string）。

背景：奖池预览 `Menu_HeroLotteryReward` 的「概率详情」按钮（mem19，base 0x41a38000000，
0x41a3b687700 / 0x41a3b687780）读取 `GetHeroRecruitGeneralPoolById(lotteryId).probabilityDesc`
后调用 `UIUtil.ShowYes(row.probabilityDesc, true)`；pbin 各行缺 field 21 → nil → 静默无弹窗。
官方概率表未解密，文案按服务端 hero_recruit.py 的**自建规则**如实描述，明确标注「本服自建规则」。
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


def get_varint_field(row: bytes, field: int, default: int = 0) -> int:
    for fno, wt, raw in parse_fields(row):
        if fno == field and wt == 0:
            v, _ = read_varint(raw[1:], 0)
            return v
    return default


def get_str_field(row: bytes, field: int) -> str:
    for fno, wt, raw in parse_fields(row):
        if fno == field and wt == 2:
            ln, pos = read_varint(raw[1:], 0)
            return raw[pos:pos + ln].decode("utf-8", "replace")
    return ""


TEXT_YINGJIE = (
    "【本服自建规则】消耗传奇英杰招募券 2055×1（五连×5，客户端未开放五连入口）："
    "每次必得 1 位未拥有的传奇英杰（5★，激活英杰状态并 +10 自由属性点）；"
    "全部拥有后转为对应信物；每次招募 +10 技能点。官方英杰池配置未解密，以上为自建规则。"
)
TEXT_POOL1 = (
    "【本服自建规则】12% 随机英雄；50% 英雄信物；38% 技能信物；每次招募 +0 技能点。"
    "官方概率表未解密，以上为自建规则。"
)
TEXT_SPECIFIC = (
    "【本服自建规则】10% 当期UP英雄；其余从该池「奖池预览」奖励清单（英雄+技能）按配置权重抽取"
    "（英雄重复转信物，技能奖励包发对应技能道具）；连续 5 次未出新英雄必得未拥有英雄（优先当期UP）；"
    "10 连必得当期UP本体；每次招募 +20 技能点。官方概率表未解密，以上为自建规则。"
)
TEXT_SPECIFIC_10 = (
    "【本服自建规则】10% 当期UP英雄；其余从该池「奖池预览」奖励清单（英雄+技能）按配置权重抽取"
    "（英雄重复转信物，技能奖励包发对应技能道具）；连续 5 次未出新英雄必得未拥有英雄（优先当期UP）；"
    "10 连必得当期UP本体；每次招募 +10 技能点。官方概率表未解密，以上为自建规则。"
)
TEXT_GENERIC = (
    "【本服自建规则】10% 当期UP英雄；22% 随机传奇英雄（重复转信物）；36% 英雄信物；32% 技能信物；"
    "连续 5 次未出新英雄必得未拥有英雄；每次招募 +10 技能点。官方概率表未解密，以上为自建规则。"
)

# 与 server/hero_recruit.py 对应：MISSING_GROUP_POOL_IDS 的池走奖池预览加权；201-203 每次 +20 技能点。
MISSING_GROUP = {4, 8, 9, 10, 11, 12, 13, 15, 16, 19, 414, 512, 600, 201, 202, 203, 700}
SKILL_20 = {201, 202, 203}


def text_for(pool_id: int) -> str:
    if pool_id == 700:
        return TEXT_YINGJIE
    if pool_id == 1:
        return TEXT_POOL1
    if pool_id in MISSING_GROUP:
        return TEXT_SPECIFIC if pool_id in SKILL_20 else TEXT_SPECIFIC_10
    return TEXT_GENERIC


def main() -> int:
    raw_all = open(TARGET, "rb").read()
    plain = R._maybe_decrypt(raw_all)
    nl = plain.find(b"\n")
    header = plain[:nl]
    body = plain[nl + 1:]
    pos = 0
    out_rows = bytearray()
    changed = 0
    while pos < len(body):
        if body[pos] != 0x0A:
            raise SystemExit(f"unexpected body byte at {pos}: {body[pos]:02x}")
        pos += 1
        ln, pos = read_varint(body, pos)
        row = body[pos:pos + ln]
        pos += ln
        fields = parse_fields(row)
        pool_id = get_varint_field(row, 1, 0)
        text = text_for(pool_id)
        new_row = bytearray()
        for fno, _wt, raw in fields:
            if fno == 21:
                continue
            new_row += raw
        new_row += ld(21, text.encode("utf-8"))
        out_rows += b"\x0a" + varint(len(new_row)) + bytes(new_row)
        changed += 1
    out_plain = bytes(header) + b"\n" + bytes(out_rows)
    key = R.XOR_KEY
    out_enc = b"encrypt" + bytes(b ^ key[i % len(key)] for i, b in enumerate(out_plain))
    open(TARGET, "wb").write(out_enc)
    _h, rows = R.load(TARGET)
    print("rows", len(rows), "with f21", sum(1 for r in rows if r.get(21)))
    for rid in (700, 600, 201, 19):
        rr = next(r for r in rows if r.get(1) == rid)
        print(rid, rr.get(12), "f21 len", len(str(rr.get(21))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
