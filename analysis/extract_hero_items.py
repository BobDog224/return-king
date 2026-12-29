#!/usr/bin/env python3
"""Round 127 (D13): extract hero item maps + CombineItemConf from decrypted APK config.

Outputs:
  server/hero_items.json   hero id -> sacred item (信物, type 77, 19000+heroId),
                           surmount item (将印, type 206, 27000+heroId),
                           hero card item (type 72, 1000+heroId; 集合类英雄如孙武 14 -> 1014)
  server/combine_items.json  src item id -> {need, target, targetNum} from CombineItemConf

Sources: analysis/decrypted_pbin/ItemConfData.pbin, CombineItemConf.pbin.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import pbin_rows as R  # noqa: E402


def main() -> None:
    _, items = R.load(str(HERE / "decrypted_pbin" / "ItemConfData.pbin"))
    sacred: dict[str, int] = {}
    surmount: dict[str, int] = {}
    card: dict[str, list[int]] = {}
    for r in items:
        t = str(r.get(4) or "")
        iid = int(r.get(1) or 0)
        f5 = r.get(5)
        if f5 is None or not iid:
            continue
        try:
            hid = int(f5)
        except Exception:
            continue
        if t == "77":
            sacred[str(hid)] = iid
        elif t == "206":
            surmount[str(hid)] = iid
        elif t == "72":
            card.setdefault(str(hid), []).append(iid)
    out = {
        "_meta": {
            "source": "ItemConfData.pbin (decrypted base): type 77=信物, 206=将印, 72=英雄卡",
            "note": "信物 id=19000+heroId; 将印 id=27000+heroId; 英雄卡: 每个英雄可有多个卡道具"
                    "（基础 1000+heroId、传奇英杰 80000+heroId、活动 9xxxx），见 card 列表",
        },
        "sacred": dict(sorted(sacred.items(), key=lambda kv: int(kv[0]))),
        "surmount": dict(sorted(surmount.items(), key=lambda kv: int(kv[0]))),
        "card": {k: sorted(v) for k, v in sorted(card.items(), key=lambda kv: int(kv[0]))},
    }
    (ROOT / "server" / "hero_items.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("hero_items.json sacred=%d surmount=%d card=%d" % (len(sacred), len(surmount), len(card)))

    _, comb = R.load(str(HERE / "decrypted_pbin" / "CombineItemConf.pbin"))
    comb_out: dict[str, dict[str, int]] = {}
    items_by_id = {str(r.get(1)): r for r in items}
    missing = []
    for r in comb:
        src = r.get(1)
        if src is None:
            continue
        tgt = r.get(3)
        if str(tgt) not in items_by_id:
            missing.append((src, tgt))
        comb_out[str(int(src))] = {
            "need": int(r.get(2) or 1),
            "target": int(tgt or 0),
            "targetNum": int(r.get(4) or 1),
        }
    meta = {
        "source": "CombineItemConf.pbin: 1=srcItemId, 2=need count, 3=targetItemId, 4=target count",
        "note": "1008 rows; 35 rows target a hero card (type 72), e.g. 32000 花木兰碎片 x40 -> 1009 花木兰卡",
    }
    (ROOT / "server" / "combine_items.json").write_text(
        json.dumps({"_meta": meta, "rows": comb_out}, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("combine_items.json rows=%d missingTargetInItemConf=%s" % (len(comb_out), missing))


if __name__ == "__main__":
    main()
