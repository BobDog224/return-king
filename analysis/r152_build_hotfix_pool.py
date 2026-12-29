# -*- coding: utf-8 -*-
"""Round 152（D10 复刻日历/奖池推荐）：把官方 65535 中「复刻日历」时间线引用的缺失池行
并入 1379 热更表 server/hotfix/HeroRecruitGeneralPool_replace.pbin。

背景：
- 复刻日历 `PopupBox_ReplicaCalendar` 由官方 `RecruitTimeLinePreview.pbin` 驱动：
    row1（绝对档期 2023-5-6 11:00~5-18 23:59）f3 packed = [511, 512, 513]
    row2（相对档期 now+12h ~ +48h）     f3 packed = [411, 412, 413]
  对应官方 HeroRecruitGeneralPool 行：411 争锋集结1、412 四海月明、413 机算无遗、
  511 争锋集结2、512 决胜千里、513 照夜明玉（均 type 4 复刻/自选类）。
- 当前热更表（R148 后 138 行）只含 412/512，缺 411/413/511/513 → 点这些卡的「奖池推荐」
  （Menu_HeroLotteryReward）报 `Menu_HeroLotteryReward.lua:229 attempt to index a nil value
  (local 'lotteryCfg')`（按 poolId 查 HeroRecruitGeneralPool 配置为空）。
- 本脚本在明文层追加官方 65535 原始 4 行（原行字节不动），重新 XOR 加密写回（先备份 .r151.bak）。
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
BACKUP = os.path.join(HERE, "r152_HeroRecruitGeneralPool_replace.r151.bak")
#: 复刻日历 6 个池（RecruitTimeLinePreview row1 [511,512,513] + row2 [411,412,413]）
REPLICA_POOL_IDS = (411, 412, 413, 511, 512, 513)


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
    tmp = os.path.join(HERE, "_tmp_r152", "_pool65535_replace.pbin")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    open(tmp, "wb").write(raw65535)
    _, parsed2 = R.load(tmp)
    want_ids = set(REPLICA_POOL_IDS)
    payloads: list[tuple[int, bytes]] = []
    idx = 0
    for f, wt, payload in rows2:
        if f != 1 or wt != 2:
            continue
        r = parsed2[idx] if idx < len(parsed2) else None
        idx += 1
        if r is not None and int(r.get(1, 0) or 0) in want_ids:
            payloads.append((int(r.get(1, 0) or 0), payload))
    print("official 65535 replica rows:", len(payloads), "ids:", sorted(want_ids))

    raw_hot = open(HOTFIX, "rb").read()
    if not os.path.exists(BACKUP):
        shutil.copy(HOTFIX, BACKUP)
        print("backup ->", BACKUP)
    d1 = R._maybe_decrypt(raw_hot)
    nl1 = d1.find(b"\n")
    header1, rest1 = d1[:nl1], d1[nl1 + 1 :]
    _, parsed1 = R.load(HOTFIX)
    have = {int(r.get(1, 0) or 0) for r in parsed1}
    add = [p for (pid, p) in payloads if pid not in have]
    if not add:
        print("hotfix already contains replica rows:", sorted(want_ids & have), "-> no append")
    else:
        print("appending missing replica rows:", [pid for (pid, _p) in payloads if pid not in have])
    out_plain = header1 + b"\n" + rest1 + b"".join(b"\x0a" + _varint(len(p)) + p for p in add)
    key = R.XOR_KEY
    enc = bytes(out_plain[i] ^ key[i % len(key)] for i in range(len(out_plain)))
    open(HOTFIX, "wb").write(b"encrypt" + enc)
    _, parsed = R.load(HOTFIX)
    ids = sorted(int(r.get(1, 0) or 0) for r in parsed)
    print("hotfix rows now:", len(parsed), "types:", sorted({int(r.get(2, 0) or 0) for r in parsed}))
    print("replica ids present:", [i for i in REPLICA_POOL_IDS if i in ids])


if __name__ == "__main__":
    main()
