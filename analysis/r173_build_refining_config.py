# -*- coding: utf-8 -*-
"""Round 173（D16 精炼）：由官方 ArmsRefiningConfig.pbin + HeroArmsConf.pbin 生成
server/arms_refining.json（59 把武器的线性精炼节点链与品质元数据）。

字段映射（R173 实机 + 客户端 WeaponDataCtrl 反汇编核对）：
- ArmsRefiningConfig 行 {1: weapon confId, 2: [node...]}；
  节点：1 nodeId、2 nodeType(1=大节点/技能、2=小节点/属性)、3 阶(nodeNum)、4 子序号(nodeLevel)、
  5 icon、6 名称、7 描述、8 prevNodeId、9 双义(type=1 为 nodeSkill=CombatHeroSkillConf id；
  type=2 为 attrId)、11 costType(1=同名/2=同品阶)、12 costNum、13 阶索引(stage)、16 atlas 图标。
- HeroArmsConf：f2 = 武器品质（1 稀有/2 史诗/3 传说/4 专属传说/5 命定；costType=2 材料池依据），
  f22 = 对应装备碎片 itemId（refineGroup，如 200050→211050），f23 名称。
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
    _, rows = R.load(os.path.join(HERE, "decrypted_pbin", "ArmsRefiningConfig.pbin"))
    _, arms = R.load(os.path.join(HERE, "decrypted_pbin", "HeroArmsConf.pbin"))
    amap = {int(a[1]): a for a in arms}
    out: dict[str, dict] = {}
    for r in rows:
        cid = int(r[1])
        a = amap.get(cid, {})
        nodes = []
        for n in r.get(2) or []:
            nodes.append(
                {
                    "nodeId": int(n.get(1, 0) or 0),
                    "kind": int(n.get(2, 0) or 0),
                    "tier": int(n.get(3, 0) or 0),
                    "index": int(n.get(4, 0) or 0),
                    "name": str(n.get(6, "") or ""),
                    "desc": str(n.get(7, "") or ""),
                    "prev": int(n.get(8, 0) or 0),
                    "attrId": int(n.get(9, 0) or 0),
                    "costType": int(n.get(11, 0) or 0),
                    "costNum": int(n.get(12, 0) or 0),
                    "stage": int(n.get(13, 0) or 0),
                }
            )
        out[str(cid)] = {
            "confId": cid,
            "name": str(a.get(23, "") or ""),
            "quality": int(a.get(2, 0) or 0),  # HeroArmsConf f2：1 稀有/2 史诗/3 传说/4 专属传说/5 命定
            "refineGroup": int(a.get(22, 0) or 0),  # 对应装备碎片 itemId
            "nodes": nodes,
        }
    path = os.path.join(ROOT, "server", "arms_refining.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    dist: dict[int, int] = {}
    for v in out.values():
        dist[v["quality"]] = dist.get(v["quality"], 0) + 1
    print("arms", len(out), "quality(f2) dist", dist, "->", path)


if __name__ == "__main__":
    main()
