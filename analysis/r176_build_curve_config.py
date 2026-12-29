# -*- coding: utf-8 -*-
"""Round 176（D16 雕纹 Curve）：由官方 ArmCurve*.pbin 生成 server/arms_curve.json。

配置：
- ArmCurveMapConfData：20 个地图（1..12,31..34,51,52,98,99）。
- ArmCurveMapPointConfData：{1: mapId, 2: [point...]}；point: 1 pointId、2 列(col)、
  3 类型(kind)、4 前置节点(packed int32)、5 属性槽位(packed bytes)、6 标记(f6)、7 权重?(f7)、9 槽序号(slot)。
- ArmCurveAttributeConfData：{1: attId, 4/5: 名称, 7/8: double 系数, 12: idx, 14: upIdx, 16: sub}。
- ArmCurvePointAttrConfData：{1: attId, 3: [{1: level, 2: double 值, 3: 描述}]}（档位加成）。
- ArmCurveCostConfData：{1: costRow(1..4), 2: [{1: step(0..8), 2: next(1..8/9999), 3: 材料}]}。
- ArmsCurveMilesoneLockConfData：{1: id, 2: stage?, 3: 值}。
- ArmCurveMapConfData 20 行；HeroArmsConf f19/f21 与雕纹无直接列（映射由服务端按品质/随机选择，
  自建 ⚠️：品质 1→cost row1、2→row2、3→row3、4/5→row4；地图随机取 1..12）。
"""
from __future__ import annotations

import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "server"))
import proto  # noqa: E402


def varints(b: bytes) -> list[int]:
    out: list[int] = []
    i = 0
    while i < len(b):
        n = 0
        s = 0
        while True:
            if i >= len(b):
                return out
            x = b[i]
            i += 1
            n |= (x & 0x7F) << s
            if not (x & 0x80):
                break
            s += 7
        out.append(n)
    return out


def dbl(v) -> float:
    if isinstance(v, (bytes, bytearray)) and len(v) == 8:
        return struct.unpack("<d", bytes(v))[0]
    try:
        return float(v)
    except Exception:
        return 0.0


def main() -> None:
    def load(n: str):
        return R.load(os.path.join(HERE, "decrypted_pbin", n + ".pbin"))[1]

    maps = {str(int(r[1])): [int(r[1])] for r in load("ArmCurveMapConfData")}
    points: dict[str, list[dict]] = {}
    for r in load("ArmCurveMapPointConfData"):
        mid = int(r[1])
        plist = []
        for p in r.get(2) or []:
            raw_pre = p.get(4)
            pre = varints(raw_pre) if isinstance(raw_pre, (bytes, bytearray)) else []
            raw_bits = p.get(5)
            attr_bits = list(raw_bits) if isinstance(raw_bits, (bytes, bytearray)) else []
            plist.append(
                {
                    "pointId": int(p.get(1, 0) or 0),
                    "col": int(p.get(2, 0) or 0),
                    "kind": int(p.get(3, 0) or 0),
                    "pre": pre,
                    "attrBits": attr_bits,
                    "f6": int(p.get(6, 0) or 0),
                    "f7": int(p.get(7, 0) or 0),
                    "slot": int(p.get(9, 0) or 0),
                }
            )
        points[str(mid)] = plist
    attrs: dict[str, dict] = {}
    for a in load("ArmCurveAttributeConfData"):
        attrs[str(int(a[1]))] = {
            "attId": int(a[1]),
            "name": str(a.get(4, "") or ""),
            "f7": dbl(a.get(7)),
            "f8": dbl(a.get(8)),
            "idx": int(a.get(12, 0) or 0),
            "upIdx": int(a.get(14, 0) or 0),
        }
    point_attrs: dict[str, list[dict]] = {}
    for a in load("ArmCurvePointAttrConfData"):
        rows = []
        for sub in a.get(3) or []:
            if isinstance(sub, (bytes, bytearray)):
                try:
                    d = proto.as_dict(bytes(sub))
                    lvl = int((d.get(1) or [0])[0] or 0)
                    raw = (d.get(2) or [b""])[0]
                    val = struct.unpack("<d", raw)[0] if isinstance(raw, (bytes, bytearray)) and len(raw) == 8 else 0.0
                    desc = (d.get(3) or [b""])[0]
                    desc = desc.decode("utf-8", "replace") if isinstance(desc, (bytes, bytearray)) else str(desc)
                    rows.append({"level": lvl, "val": val, "desc": desc})
                    continue
                except Exception:
                    pass
            if isinstance(sub, dict):
                rows.append(
                    {
                        "level": int(sub.get(1, 0) or 0),
                        "val": dbl(sub.get(2)),
                        "desc": str(sub.get(3, "") or ""),
                    }
                )
        point_attrs[str(int(a[1]))] = rows
    costs: dict[str, list[dict]] = {}
    for r in load("ArmCurveCostConfData"):
        steps = []
        for st in r.get(2) or []:
            raw = st.get(3)
            items = []
            if isinstance(raw, dict):
                raw = [raw]
            for it in raw or []:
                if isinstance(it, dict):
                    items.append({"itemId": int(it.get(1, 0) or 0), "num": int(it.get(2, 0) or 0)})
            steps.append({"step": int(st.get(1, 0) or 0), "next": int(st.get(2, 0) or 0), "items": items})
        costs[str(int(r[1]))] = steps
    milestones = [
        {"id": int(r.get(1, 0) or 0), "stage": int(r.get(2, 0) or 0), "value": int(r.get(3, 0) or 0)}
        for r in load("ArmsCurveMilesoneLockConfData")
    ]
    out = {
        "maps": maps,
        "points": points,
        "attrs": attrs,
        "pointAttrs": point_attrs,
        "costs": costs,
        "milestones": milestones,
        "costRowByQuality": {"1": "1", "2": "2", "3": "3", "4": "4", "5": "4"},
        "randomMaps": [str(i) for i in range(1, 13)],
    }
    path = os.path.join(ROOT, "server", "arms_curve.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(
        "maps", len(maps), "points", sum(len(v) for v in points.values()),
        "attrs", len(attrs), "pointAttrs", len(point_attrs), "costRows", len(costs),
        "milestones", len(milestones), "->", path,
    )


if __name__ == "__main__":
    main()
