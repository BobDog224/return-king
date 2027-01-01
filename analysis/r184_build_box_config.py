# -*- coding: utf-8 -*-
"""Round 184（E3 宝箱道具）：从 APK 解密的 ItemConfData / RewardConfData_*.pbin 生成 server/item_boxes.json。

- ItemConfData：type=4 为 itemType；type=18 且 field22(useType)=1 为可从背包「使用」的宝箱/补给类道具，
  field5 = 奖励组 id（RewardConfData 的 field1）。
- RewardConfData_*.pbin：field1=奖励组 id，field5=repeated {1:itemId, 2:num, 4:double}（每份奖励）。
- 仅收录「有奖励组配置」的宝箱；奖励组缺失的（如 25005–25008、25038–25043 等）记入 meta.missing 供对照 ⚠️。
"""
from __future__ import annotations

import glob
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402

PBIN = os.path.join(HERE, "decrypted_pbin")


def _rd(b: bytes, i: int) -> tuple[int, int]:
    s = 0
    v = 0
    while True:
        x = b[i]
        i += 1
        v |= (x & 0x7F) << s
        if not (x & 0x80):
            break
        s += 7
    return v, i


def _decode_item(b: bytes) -> dict:
    """奖励条目 {1:itemId, 2:num, 4:double}。"""
    i = 0
    out: dict = {}
    while i < len(b):
        key, i = _rd(b, i)
        f = key >> 3
        w = key & 7
        if w == 0:
            v, i = _rd(b, i)
            out[f] = v
        elif w == 1:
            out[f] = struct.unpack("<d", b[i:i + 8])[0]
            i += 8
        elif w == 2:
            ln, i = _rd(b, i)
            out[f] = b[i:i + ln]
            i += ln
        else:
            break
    return out


def main() -> None:
    groups: dict[int, list[dict]] = {}
    for f in sorted(glob.glob(os.path.join(PBIN, "RewardConfData_*.pbin"))):
        try:
            _h, rows = R.load(f)
        except Exception as exc:  # pragma: no cover
            print("skip", os.path.basename(f), exc)
            continue
        for r in rows:
            gid = r.get(1)
            f5 = r.get(5)
            if gid is None or f5 is None:
                continue
            f5 = f5 if isinstance(f5, list) else [f5]
            items = []
            for x in f5:
                if isinstance(x, bytes):
                    d = _decode_item(x)
                    if d.get(1):
                        items.append({"id": int(d.get(1)), "num": int(d.get(2, 0) or 0)})
            if items:
                groups[int(gid)] = items

    th, trows = R.load(os.path.join(PBIN, "TextClientzh_CN.pbin"))
    T = {r.get(1): r.get(2) for r in trows}
    _h, rows = R.load(os.path.join(PBIN, "ItemConfData.pbin"))

    boxes: dict[str, dict] = {}
    missing: list[dict] = []
    for r in rows:
        if r.get(4) != 18 or r.get(22) != 1:
            continue
        iid = int(r.get(1))
        gid = int(r.get(5) or 0)
        raw_name = r.get(10)
        name = str(T.get(raw_name, raw_name) or "")
        if gid in groups:
            boxes[str(iid)] = {"name": name, "group": gid, "rewards": groups[gid]}
        else:
            missing.append({"id": iid, "name": name, "group": gid})

    out = {
        "meta": {
            "source": "ItemConfData.pbin(type=18,useType=1)+RewardConfData_*.pbin",
            "round": 184,
            "box_count": len(boxes),
            "missing_groups": missing,
        },
        "boxes": boxes,
    }
    dst = os.path.join(os.path.dirname(HERE), "server", "item_boxes.json")
    with open(dst, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("boxes", len(boxes), "missing", len(missing), "->", dst)
    for k in ("201", "202", "203", "205", "208", "100506", "100509"):
        b = boxes.get(k)
        if b:
            print(k, b["name"], b["group"], [(x["id"], x["num"]) for x in b["rewards"]])
    print("missing:", [(m["id"], m["name"], m["group"]) for m in missing][:16])


if __name__ == "__main__":
    main()
