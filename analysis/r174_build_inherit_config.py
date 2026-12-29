# -*- coding: utf-8 -*-
"""Round 174（D16 拓印）：由官方 HeroArmsConf.pbin 生成 server/arms_inherit.json。

拓印（EquipShift / InheritArm）客户端依据：
- PopupBox_EquipageChange.OnClickShift：`cfg = GetHeroArmsConfById(targetArm.confId)` 后遍历
  `cfg.inheritCost`（HeroArmsConf f7）显示/校验消耗；实机目标 200056 丈八蛇矛辟岳显示
  “熔火石 1200 乌金陨铁 240”。f7 三档：q1→熔火石 300；q2→熔火石 600；
  q3/q4/q5→熔火石 1200 + 乌金陨铁 240。
- 同品质校验：HeroArmsConf f2（1 稀有/2 史诗/3 传说/4 专属传说/5 命定）；文本“只能使用同品质装备
  进行拓印。命定装备只能使用命定装备进行拓印，专属装备只能使用专属装备进行拓印” → f2 相等。
- f22 = 对应装备碎片 itemId（refineGroup）；f23 名称。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402


def main() -> None:
    _, arms = R.load(os.path.join(HERE, "decrypted_pbin", "HeroArmsConf.pbin"))
    out: dict[str, dict] = {}
    for a in arms:
        cid = int(a[1])
        f7 = a.get(7)
        if isinstance(f7, dict):
            f7 = [f7]
        cost = []
        for it in f7 or []:
            if isinstance(it, dict):
                cost.append({"itemId": int(it.get(1, 0) or 0), "num": int(it.get(2, 0) or 0)})
        out[str(cid)] = {
            "confId": cid,
            "name": str(a.get(23, "") or ""),
            "quality": int(a.get(2, 0) or 0),
            "refineGroup": int(a.get(22, 0) or 0),
            "inheritCost": cost,
        }
    path = os.path.join(ROOT, "server", "arms_inherit.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    seen: dict[tuple, int] = {}
    for v in out.values():
        key = tuple((i["itemId"], i["num"]) for i in v["inheritCost"])
        seen[key] = seen.get(key, 0) + 1
    print("arms", len(out), "cost variants", seen, "->", path)


if __name__ == "__main__":
    main()
