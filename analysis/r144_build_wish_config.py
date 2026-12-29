"""Round 144（D10）：从官方 story-1004 配置生成 server/wish_recruit.json。

数据源（全部官方，非自建）：
- analysis/apk_story/s1004_HeroRecruitGeneralPool_replace.pbin：26 个心愿池行（319..549，poolType=4）
- analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin：26 行心愿控制配置
  （WishRecruitControlConfig{1:id, 2:repeated WishPoolGeneralConfig{wishId,slotCount,slotInfo,activeRewardInfo,zoneInfo}}）
- analysis/story1004/WishSelectPoolConfig_replace.pbin：27 行可选心愿池（WishSelectPoolConfig{wishPoolId, rewardInfo[]}）
- chongfan1218.apk assets/.../pbin_story/data_story_1004/HeroRecruitGeneralConfig_replace.pbin：
  rewardId(2000xxx/2020xxx) -> itemId / 名称
- analysis/decrypted_pbin/RewardConfData_15.pbin / RewardConfData_17.pbin：档位奖励包 rewardId -> RewardItem 列表

输出 server/wish_recruit.json 供 server/wish_recruit.py 加载。
"""
from __future__ import annotations

import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pbin_rows as R  # noqa: E402

WISH_POOL_IDS = [
    319, 322, 326, 330, 334, 345, 351, 361, 367, 368, 373, 376, 377,
    385, 428, 433, 439, 451, 456, 463, 478, 481, 494, 534, 539, 549,
]
WISH_POOL_IDS_SET = set(WISH_POOL_IDS)


def _list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def _load_apk_table(entry: str) -> list[dict]:
    z = zipfile.ZipFile(os.path.join(ROOT, "chongfan1218.apk"))
    tmpdir = os.path.join(HERE, "_tmp_r144_apk")
    os.makedirs(tmpdir, exist_ok=True)
    tmp = os.path.join(tmpdir, os.path.basename(entry))
    with open(tmp, "wb") as f:
        f.write(z.read(entry))
    return R.load(tmp)[1]


def main() -> None:
    # 1) 26 个心愿池行
    _, pool_rows = R.load(os.path.join(HERE, "apk_story", "s1004_HeroRecruitGeneralPool_replace.pbin"))
    pools_by_id = {int(r[1]): r for r in pool_rows if r.get(1) is not None}
    missing = [pid for pid in WISH_POOL_IDS if pid not in pools_by_id]
    assert not missing, f"missing wish pool rows {missing}"

    # 2) WishRecruitControlConfig（26 行）
    _, wc_rows = R.load(os.path.join(HERE, "apk_story", "s1004_WishRecruitControlConfig_replace.pbin"))
    wc_by_id = {int(r[1]): r for r in wc_rows}
    assert set(wc_by_id) == WISH_POOL_IDS_SET, (
        sorted(set(wc_by_id) - WISH_POOL_IDS_SET), sorted(WISH_POOL_IDS_SET - set(wc_by_id))
    )

    # 3) WishSelectPoolConfig（27 行）
    _, sel_rows = R.load(os.path.join(HERE, "story1004", "WishSelectPoolConfig_replace.pbin"))
    select: dict[str, list[dict]] = {}
    for r in sel_rows:
        wid = int(r[1])
        lst = []
        for x in _list(r.get(2)):
            lst.append({
                "rewardId": int(x[2]),
                "typeId": int(x[3]),
                "rareId": int(x[4]),
                "needRedDot": int(x[5]) if x.get(5) is not None else 0,
            })
        select[str(wid)] = lst

    # 4) HeroRecruitGeneralConfig：rewardId -> itemId / 名称 / 品质
    gen_rows = _load_apk_table(
        "assets/res/main/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralConfig_replace.pbin"
    )
    gen_by_id = {int(r[1]): r for r in gen_rows}

    def cand_meta(entry: dict) -> dict:
        rid = int(entry["rewardId"])
        g = gen_by_id.get(rid)
        if g is None:
            raise SystemExit(f"HeroRecruitGeneralConfig missing rewardId {rid}")
        item_id = int(g[2])
        kind = "hero" if int(entry["typeId"]) == 1 else "skill"
        target = item_id - 1000 if kind == "hero" else item_id
        return {
            "rewardId": rid,
            "typeId": int(entry["typeId"]),
            "rareId": int(entry["rareId"]),
            "needRedDot": int(entry.get("needRedDot", 0)),
            "kind": kind,
            "targetId": int(target),  # hero -> heroId；skill -> 技能道具 id（20000+skillId）
            "itemId": int(item_id),
            "name": str(g.get(6) or ""),
            "quality": int(g.get(3) or 0),
        }

    def _raw_reward_item(buf: bytes) -> list[int] | None:
        """兼容 pbin_rows 未展开的 RewardItem 原始字节（如 2500285）：取 field1 id / field2 num。"""
        pos, out = 0, {}
        while pos < len(buf):
            tag = 0
            sh = 0
            while True:
                x = buf[pos]
                pos += 1
                tag |= (x & 0x7F) << sh
                if not x & 0x80:
                    break
                sh += 7
            fn, wt = tag >> 3, tag & 7
            if wt == 0:
                v = 0
                sh = 0
                while True:
                    x = buf[pos]
                    pos += 1
                    v |= (x & 0x7F) << sh
                    if not x & 0x80:
                        break
                    sh += 7
            elif wt == 2:
                ln = 0
                sh = 0
                while True:
                    x = buf[pos]
                    pos += 1
                    ln |= (x & 0x7F) << sh
                    if not x & 0x80:
                        break
                    sh += 7
                v = buf[pos : pos + ln]
                pos += ln
            elif wt == 1:
                v = buf[pos : pos + 8]
                pos += 8
            elif wt == 5:
                v = buf[pos : pos + 4]
                pos += 4
            else:
                break
            out[fn] = v
        if "id" not in out and 1 in out and 2 in out:
            return [int(out[1]), int(out[2])]
        return None

    # 5) 奖励包：rewardId -> items（仅保留心愿档位实际引用的 rewardId，避免 JSON 过大）
    used_reward_ids: set[int] = set()
    for r in wc_rows:
        for wp in _list(r.get(2)):
            for ai in _list(wp.get(4)):
                if ai.get(2) is not None:
                    used_reward_ids.add(int(ai[2]))
    reward_pkgs: dict[str, dict] = {}
    for fn in ("RewardConfData_15.pbin", "RewardConfData_17.pbin"):
        _, rows = R.load(os.path.join(HERE, "decrypted_pbin", fn))
        for r in rows:
            rid = int(r[1])
            if rid not in used_reward_ids:
                continue
            items = []
            for it in _list(r.get(5)):
                if isinstance(it, dict):
                    items.append([int(it.get(1, 0)), int(it.get(2, 0))])
                elif isinstance(it, (bytes, bytearray)):
                    parsed = _raw_reward_item(bytes(it))
                    if parsed:
                        items.append(parsed)
            if items:
                reward_pkgs[str(rid)] = {"items": items, "rewardType": int(r.get(2, 0) or 0), "source": fn}

    # 6) 组装
    out_pools: dict[str, dict] = {}
    out_wc: dict[str, dict] = {}
    used_select: set[int] = set()
    for pid in WISH_POOL_IDS:
        row = pools_by_id[pid]
        cost_raw = row.get(8) or {}
        cost: dict[str, int] = {}
        if "5" in cost_raw or 5 in cost_raw:
            cost["item"] = int(cost_raw.get(5, cost_raw.get("5")))
        elif "1" in cost_raw or 1 in cost_raw:
            cost["coin"] = int(cost_raw.get(1, cost_raw.get("1")))
        elif "2" in cost_raw or 2 in cost_raw:
            cost["resource"] = int(cost_raw.get(2, cost_raw.get("2")))
        cost["single"] = int(cost_raw.get(3, cost_raw.get("3", 0)) or 0)
        cost["five"] = int(cost_raw.get(4, cost_raw.get("4", 0)) or 0)

        wc = wc_by_id[pid]
        wps = _list(wc.get(2))
        wc_out = []
        for wp in wps:
            slots_raw = _list(wp.get(3))
            slots_out = []
            for si in slots_raw:
                wpool = int(si.get(3, 0) or 0)
                if wpool not in used_select:
                    used_select.add(wpool)
                slots_out.append({
                    "slotId": int(si.get(1, 0) or 0),
                    "guaranteedCount": int(si.get(2, 0) or 0),
                    "wishPoolId": wpool,
                    "intoLimit": int(si.get(4, 0) or 0),
                    "guaCntFluctuation": int(si.get(5, 0) or 0),
                })
            active = []
            for ai in _list(wp.get(4)):
                ar_id = int(ai.get(2, 0) or 0)
                pkg = reward_pkgs.get(str(ar_id))
                if pkg is None:
                    raise SystemExit(f"reward package {ar_id} not found")
                active.append({
                    "recruitCnt": int(ai.get(1, 0) or 0),
                    "rewardId": ar_id,
                    "items": pkg["items"],
                })
            wc_out.append({
                "wishId": int(wp.get(1, 0) or 0),
                "slotCount": int(wp.get(2, 0) or 0),
                "slots": slots_out,
                "activeRewardInfo": active,
                "zoneInfo": str(wp.get(5, "") or ""),
            })
        out_wc[str(pid)] = {"id": pid, "wishPool": wc_out}
        rule_text = row.get(39)
        if isinstance(rule_text, bytes):
            rule_text = rule_text.decode("utf-8", "replace")
        out_pools[str(pid)] = {
            "id": pid,
            "name": str(row.get(12, "") or ""),
            "poolType": int(row.get(2, 0) or 0),
            "cost": cost,
            "dailyRecruitPoolNum": int(row.get(11, 0) or 0),
            "sort": int(row.get(15, 0) or 0),
            "sceneId": int(row.get(16)) if row.get(16) is not None else 0,
            "gainSkillPoints": int(row.get(18, 0) or 0),
            "tagAtlas": str(row.get(19, "") or ""),
            "tagSprite": str(row.get(20, "") or ""),
            "showTips": int(row.get(28, 0) or 0),
            "dailyRecruitPoolCliNum": int(row.get(36, 0) or 0),
            "ruleText": rule_text or "",
            "wishConfigIdx": int(row.get(44, 0) or 0),
            "wishBgId": int(row.get(45, 0) or 0),
            "wishBgId2": int(row.get(46, 0) or 0),
            "wishBgIdV": int(row.get(47, 0) or 0),
            "wishBgId2V": int(row.get(48, 0) or 0),
            "scenePathId": int(row.get(50, 0) or 0),
            "wishPoolIdList": [s["wishPoolId"] for w in wc_out for s in w["slots"]],
            "slotCount": sum(w["slotCount"] for w in wc_out),
            "ruleNote": "规则文本 f39 来自官方 story-1004；心愿积分/保底/切换/完成语义部分自建（见 docs）",
        }

    # 候选元数据（所有被使用的 wishPoolId）
    candidates: dict[str, dict] = {}
    out_select: dict[str, list[dict]] = {}
    for wid in sorted(used_select):
        lst = select.get(str(wid))
        if not lst:
            raise SystemExit(f"WishSelectPoolConfig missing wishPoolId {wid}")
        out_select[str(wid)] = [cand_meta(e) for e in lst]
        for e in out_select[str(wid)]:
            candidates[str(e["rewardId"])] = e

    # 名称/图标（用于文档/log）
    out = {
        "_meta": {
            "round": "R144",
            "source": [
                "analysis/apk_story/s1004_HeroRecruitGeneralPool_replace.pbin",
                "analysis/apk_story/s1004_WishRecruitControlConfig_replace.pbin",
                "analysis/story1004/WishSelectPoolConfig_replace.pbin",
                "chongfan1218.apk:assets/res/main/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralConfig_replace.pbin",
                "analysis/decrypted_pbin/RewardConfData_15.pbin + RewardConfData_17.pbin",
            ],
            "officialFields": "pool rows/wishControl/select/reward packages 均为官方配置原值；积分与保底推进、intoCount/isFinishWish/finishWishReward 语义为自建（官方对照⚠️）",
            "poolIds": WISH_POOL_IDS,
            "unusedWishSelectPoolIds": sorted(set(int(k) for k in select) - used_select),
        },
        "pools": out_pools,
        "wishControl": out_wc,
        "wishSelect": out_select,
        "candidates": candidates,
        "rewardPackages": reward_pkgs,
    }
    out_path = os.path.join(ROOT, "server", "wish_recruit.json")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", out_path, os.path.getsize(out_path), "bytes")
    print("pools", len(out_pools), "wishControl", len(out_wc), "select", len(out_select), "candidates", len(candidates))
    for pid in (319, 330, 368, 376, 539):
        p = out_pools[str(pid)]
        print(pid, p["name"], "cost", p["cost"], "sort", p["sort"], "slots", [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for w in out_wc[str(pid)]["wishPool"] for s in w["slots"]], "active", [(a["recruitCnt"], a["rewardId"], a["items"]) for w in out_wc[str(pid)]["wishPool"] for a in w["activeRewardInfo"]])


if __name__ == "__main__":
    main()
