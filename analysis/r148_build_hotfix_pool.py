# -*- coding: utf-8 -*-
"""Round 148（D16）：把官方 65535 的武器/装备锻造池 10001–10019（HeroRecruitGeneralPool type20/21）
并入 1379 热更表 server/hotfix/HeroRecruitGeneralPool_replace.pbin。

背景：登录时 1379 用 hotfix 表整表替换客户端的 HeroRecruitGeneralPool（R141/R144 已确认实机生效），
但原 hotfix（119 行）没有武器锻造池行 → 铁匠铺「装备锻造」Menu_EquipageMakeLottery 查不到奖池配置，
打印“拉取奖池 服务器下发数据为空”并自行关闭。本脚本在明文层追加 field1 行（原行字节不动），
重新用官方 XOR 流加密写回（先备份 .r147.bak）。
"""
from __future__ import annotations

import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402

HOTFIX = os.path.join(ROOT, "server", "hotfix", "HeroRecruitGeneralPool_replace.pbin")
BACKUP = os.path.join(HERE, "r148_HeroRecruitGeneralPool_replace.r147.bak")


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _tops(rest: bytes):
    i = 0
    out = []
    while i < len(rest):
        key = 0
        sh = 0
        while True:
            b = rest[i]
            i += 1
            key |= (b & 0x7F) << sh
            sh += 7
            if not (b & 0x80):
                break
        f, wt = key >> 3, key & 7
        if wt == 2:
            ln = 0
            sh = 0
            while True:
                b = rest[i]
                i += 1
                ln |= (b & 0x7F) << sh
                sh += 7
                if not (b & 0x80):
                    break
            out.append((f, wt, rest[i : i + ln]))
            i += ln
        elif wt == 0:
            j = i
            while rest[j] & 0x80:
                j += 1
            out.append((f, wt, rest[i : j + 1]))
            i = j + 1
        else:
            raise SystemExit(f"unexpected wire type {wt} at {i}")
    return out


def main() -> None:
    apk = os.path.join(ROOT, "chongfan1218.apk")
    z = zipfile.ZipFile(apk)
    raw65535 = z.read("assets/res/main/protobuf/cfg/pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin")
    d2 = R._maybe_decrypt(raw65535)
    nl2 = d2.find(b"\n")
    rest2 = d2[nl2 + 1 :]
    rows2 = _tops(rest2)
    want = {}
    for f, wt, payload in rows2:
        if f != 1 or wt != 2:
            continue
        r = R.proto_decode._parse(payload, 0, len(payload)) if False else None
    # 用 pbin_rows 解析 65535 行 id，再按原始 payload 取 10001..10019
    import tempfile

    tmp = os.path.join(HERE, "_tmp_r148", "_pool65535_replace.pbin")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    open(tmp, "wb").write(raw65535)
    _, parsed2 = R.load(tmp)
    want_ids = {int(r[1]) for r in parsed2 if int(r.get(2, 0) or 0) in (20, 21)}
    # 建立 id -> raw payload（顺序与明文行一致）
    idx = 0
    payloads = []
    for f, wt, payload in rows2:
        if f != 1 or wt != 2:
            continue
        r = parsed2[idx] if idx < len(parsed2) else None
        idx += 1
        if r is not None and int(r.get(1, 0) or 0) in want_ids:
            payloads.append(payload)
    print("65535 weapon rows:", len(payloads), "ids:", sorted(want_ids)[:8], "...")

    raw_hot = open(HOTFIX, "rb").read()
    if not os.path.exists(BACKUP):
        shutil.copy(HOTFIX, BACKUP)
        print("backup ->", BACKUP)
    d1 = R._maybe_decrypt(raw_hot)
    nl1 = d1.find(b"\n")
    header1, rest1 = d1[:nl1], d1[nl1 + 1 :]
    # 防重复：若已含 10001 行则不再追加
    _, parsed1 = R.load(HOTFIX)
    have = {int(r.get(1, 0) or 0) for r in parsed1}
    add = [p for p in payloads]
    if want_ids & have:
        print("hotfix already contains weapon rows:", sorted(want_ids & have)[:6], "-> no append")
        add = []
    out_plain = header1 + b"\n" + rest1 + b"".join(b"\x0a" + _varint(len(p)) + p for p in add)
    # 重新 XOR 加密（官方 encrypt 流：前缀 'encrypt' + 7 字节参数 + XOR 体）
    body = out_plain
    key = R.XOR_KEY
    enc = bytes(body[i] ^ key[i % len(key)] for i in range(len(body)))
    # 原文件 encrypt 前缀 & 参数在 _maybe_decrypt 中被整体 XOR；这里重新构造 encrypt 头：
    # pbin_rows._maybe_decrypt: if d.startswith(b"encrypt"): body=d[7:]; xor。
    # 故密文 = XOR(明文)，明文前 7 字节为 b"encrypt" + 参数? 见原文件：明文 = "com.tencent..."?
    # 实际原文件以 b'encrypt' 开头；_maybe_decrypt 去掉 7 字节后 XOR 得到 'com.tencent...' 头部。
    # 因此：密文 = b"encrypt" + XOR(明文)。验证：_maybe_decrypt(密文) == 明文。
    enc_full = b"encrypt" + enc
    open(HOTFIX, "wb").write(enc_full)
    _, parsed = R.load(HOTFIX)
    ids = sorted(int(r.get(1, 0) or 0) for r in parsed)
    print("hotfix rows now:", len(parsed), "types:", sorted({int(r.get(2, 0) or 0) for r in parsed}))
    print("weapon ids present:", [i for i in ids if 10001 <= i <= 10019])


if __name__ == "__main__":
    main()
