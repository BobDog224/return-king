# -*- coding: utf-8 -*-
"""Round 149（D16）：从官方配置生成 server/equip_forge_pools.json（装备锻造奖池）。

数据源（全部官方）：
- server/hotfix/HeroRecruitGeneralPool_replace.pbin（= 官方 65535 原表 + 1379 热更表）：
  10001–10019 共 19 行武器/装备锻造池（poolType 20 常驻 / 21 限时）。
    f8  cost {1:15,3:198,4:928}（官方原始“货币成本”字段，R149 未用：实测锻造只扣材料）
    f9  4 字节（含义未在可读表标注，原样保存）
    f12 名称（善工利器/大匠用材/断玉熔金…）、f13 副标题、f19/f20 图集/框
    f11=1000、f15 展示 id、f36=200
    f75 关联下一池 id、f77 标记
    f76 材料要求：{1: packed[25031,25032], 2: 总材料数=10, 3: 单种上限=50,
                  4: 限时池额外材料 25033, 5: 5, 6: 25}
    f78 装备集：packed int32（10001/10002 = 200050,200051,200052,200053,200055,200056）
    f80 说明文本
- analysis/decrypted_pbin/HeroArmsConf.pbin：装备名/品质/兵种/描述（用于日志与 552 校验）。

输出：server/equip_forge_pools.json
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402

HOTFIX = os.path.join(ROOT, "server", "hotfix", "HeroRecruitGeneralPool_replace.pbin")
ARMS = os.path.join(HERE, "decrypted_pbin", "HeroArmsConf.pbin")
OUT = os.path.join(ROOT, "server", "equip_forge_pools.json")


def _dec(v):
    if isinstance(v, bytes):
        try:
            return v.decode("utf-8")
        except Exception:
            return ""
    return v if isinstance(v, str) else ""


def _packed(raw: bytes) -> list[int]:
    i = 0
    out: list[int] = []
    while i < len(raw):
        n = 0
        sh = 0
        while True:
            b = raw[i]
            i += 1
            n |= (b & 0x7F) << sh
            sh += 7
            if not (b & 0x80):
                break
        out.append(n)
    return out


def main() -> None:
    _, rows = R.load(HOTFIX)
    by = {int(r.get(1, 0) or 0): r for r in rows}
    _, arm_rows = R.load(ARMS)
    arms = {int(r.get(1, 0) or 0): r for r in arm_rows}

    pools: dict[str, dict] = {}
    for pid in range(10001, 10020):
        r = by.get(pid)
        assert r is not None, pid
        f76 = r.get(76) or {}
        mats = [int(x) for x in _packed(f76[1])] if isinstance(f76.get(1), bytes) else []
        extra_mats: list[int] = []
        if isinstance(f76.get(4), bytes):
            extra_mats = [int(x) for x in _packed(f76[4])]
        equips = [int(x) for x in _packed(r[78])] if isinstance(r.get(78), bytes) else []
        pools[str(pid)] = {
            "id": pid,
            "type": int(r.get(2, 0) or 0),
            "name": _dec(r.get(12)),
            "subtitle": _dec(r.get(13)),
            "desc": _dec(r.get(80)),
            "mats": mats,
            "extraMats": extra_mats,
            "total": int(f76.get(2, 0) or 0),
            "maxPerMat": int(f76.get(3, 0) or 0),
            "extraMin": int(f76.get(5, 0) or 0),
            "extraMax": int(f76.get(6, 0) or 0),
            "equips": equips,
            "nextPool": int(r.get(75, 0) or 0),
            "flag77": int(r.get(77, 0) or 0),
            "raw9": bytes(r.get(9) or b"").hex(),
            "rawCost": {str(k): v for k, v in (r.get(8) or {}).items()},
            "frame": _dec(r.get(20)),
        }

    arm_info: dict[str, dict] = {}
    for cid in (200050, 200051, 200052, 200053, 200055, 200056):
        a = arms[cid]
        arm_info[str(cid)] = {
            "name": _dec(a.get(23)),
            "desc": (_dec(a.get(24)) or "")[:40],
            "quality": int(a.get(9, 0) or 0),
            "soldierType": int(a.get(2, 0) or 0),
            "refineGroup": int(a.get(22, 0) or 0),
        }

    out = {
        "_meta": {
            "round": "R149",
            "source": [
                "server/hotfix/HeroRecruitGeneralPool_replace.pbin (10001-10019, type20/21)",
                "analysis/decrypted_pbin/HeroArmsConf.pbin",
            ],
            "rules": (
                "消耗=492 weaponCostInfo 的 25031 秘银/25032 白云母（总材料数=10，单种<=50；HeroArmsMiscConf f43/f76）；"
                "奖励=池 f78 官方装备集等概率随机（官方逐件概率在 GeneralLotteryPoolConf AOEPBIN 不可读 → 自建等概率 ⚠️）；"
                "10003-10019 限时池官方装备集在 AOEPBIN 未还原 → 服务端拒绝（不扣材料）⚠️。"
            ),
        },
        "pools": pools,
        "arms": arm_info,
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", OUT)
    for pid in ("10001", "10002", "10003", "10019"):
        p = pools[pid]
        print(" ", pid, p["type"], p["name"], "equips", p["equips"], "mats", p["mats"], p["total"], p["maxPerMat"])


if __name__ == "__main__":
    main()
