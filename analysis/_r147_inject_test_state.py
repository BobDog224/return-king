# -*- coding: utf-8 -*-
"""Round 147 实机注入态（测试用）：腓力四世(16)/曹操(18) 等级 45 + 紫/橙信物；结束恢复干净档。"""
import json
import sys

P = "server/data/players/player-7116277387.json"
d = json.load(open(P, encoding="utf-8"))
if sys.argv[1:] and sys.argv[1] == "clean":
    # 恢复：由调用方先复制 _save_before_r147_talent.json；此处仅清理注入字段
    for hid in (16, 18):
        h = next(x for x in d["heroes"] if int(x["id"]) == hid)
        h.pop("talents", None)
        h.pop("talent_cost", None)
    for k in ("23001", "19201", "23002"):
        d["items"].pop(k, None)
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("clean cleanup done")
else:
    for hid in (16, 18):
        h = next(x for x in d["heroes"] if int(x["id"]) == hid)
        h["level"] = 45
    d["items"]["23001"] = 60
    d["items"]["19201"] = 30
    d["items"]["23002"] = 12
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(
        "injected: lv16/18=45; items 23001=60 19201=30 23002=12; hero16 talents",
        next(x for x in d["heroes"] if int(x["id"]) == 16).get("talents"),
    )
