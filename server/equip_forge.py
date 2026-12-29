# -*- coding: utf-8 -*-
"""Round 149（D16）：铁匠铺「装备锻造」服务端实现（492 武器/装备锻造池 → 493 + 552）。

背景与数据来源
--------------
- 客户端：铁匠铺（主城展开菜单「铁匠铺」→ Menu_EquipageIronShop）→「装备锻造」
  （Menu_EquipageMakeLottery）→ 快速填充材料（10/10）→ 点「锻造」→ 客户端发
  **492 RecruitHero_C2S**（poolId=10001..10019，poolType=20/21，field12 weaponCostInfo
  形如 ItemArray{items:[{25032:5},{25031:5}]}）→ 播放 ~12s 打铁动画 → 打开
  Menu_EquipageMakeSucc（锻造台，可再次锻造）。
- 官方配置（可读，见 server/equip_forge_pools.json，由 analysis/r149_build_equip_pools.py 生成）：
  - HeroRecruitGeneralPool 10001–10019：type20 常驻（10001 善工利器 / 10002 大匠用材）、
    type21 限时（10003–10019）；f76 材料要求 {mats=[25031 秘银, 25032 白云母], total=10,
    maxPerMat=50}；f78 装备集（10001/10002 = 200050 百里剑,200051 太阿剑,200052 凌天凤冠,
    200053 六韬讲义,200055 徐氏残虹,200056 丈八蛇矛辟岳，均 q4）。
  - HeroArmsMiscConf f43：“使用秘银和白云母两种装备材料，调配配比使总材料数达到 10 个时
    开启一次锻造”；f45 “消耗同品阶以及同名的装备碎片…提升精炼进度”。
  - HeroArmsConf：装备 200000+（uniqueId/confId 实例写入 userAttr.heroArmsInfo(190).arms）。
- 官方规则缺口（如实标注 ⚠️）：逐件概率/保底/命定在 GeneralLotteryPoolConf/Control、
  LotteryMiscConf、OnlineLotteryConfData（AOEPBIN 不可读）与限时池装备集；R149 自建：
  1) 常驻池 10001/10002 每次从 f78 官方 6 件中等概率随机 1 件（各 1/6）；
  2) 限时池 10003–10019 官方装备集未还原 → 返回错误、不扣材料；
  3) 打铁学徒进度/礼盒（WeaponRecruitRewardData/WeaponRecruitGiftData）：记录每池锻造次数
     → 552 field44.recruitCnt、45 totalWeaponRecruitCnt、48 weaponRecruitGiftCount（0..19，每 20
     次循环；礼盒奖励 3000116 不在 ItemConfData，暂不发奖 ⚠️）。
"""
from __future__ import annotations

import json
import os
import random
import time
from typing import Any

import proto

HERE = os.path.dirname(os.path.abspath(__file__))
POOLS_PATH = os.path.join(HERE, "equip_forge_pools.json")
_CACHE: dict[str, Any] | None = None

#: 武器/装备锻造池 ID（HeroRecruitGeneralPool type20/21）
WEAPON_POOL_IDS: tuple[int, ...] = tuple(range(10001, 10020))
#: 打铁学徒礼盒计数周期（WeaponRecruitGiftData 行 1：{1:1, 2:20, 3:3000116}）
GIFT_CYCLE = 20


def load_pools() -> dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        with open(POOLS_PATH, encoding="utf-8") as f:
            _CACHE = json.load(f)
    return _CACHE


def is_weapon_pool(pool_id: int) -> bool:
    return int(pool_id) in WEAPON_POOL_IDS


def _parse_cost(fields: dict[int, list[Any]]) -> dict[int, int]:
    """492 field12 weaponCostInfo（ItemArray）→ {itemId: count}。"""
    out: dict[int, int] = {}
    for raw in fields.get(12) or []:
        try:
            sub = proto.as_dict(bytes(raw))
        except Exception:
            continue
        for item_raw in sub.get(1) or []:
            try:
                it = proto.as_dict(bytes(item_raw))
            except Exception:
                continue
            iid = proto.first_varint(it, 1, 0)
            num = proto.first_varint(it, 2, 0)
            if iid > 0 and num > 0:
                out[int(iid)] = out.get(int(iid), 0) + int(num)
    return out


def _err(code: str, pool_id: int, cost: dict[int, int]) -> dict[str, Any]:
    return {
        "error": code,
        "pool_id": int(pool_id),
        "cost": cost,
        "body": b"",
        "arms": [],
        "new_arm": None,
        "spent": {},
        "count": 0,
    }


def forge(p: Any, fields: dict[int, list[Any]], rng: random.Random | None = None) -> dict[str, Any]:
    """处理武器/装备锻造 492。返回 info dict（含 493 body / 新装备 / 扣材料明细）。

    失败（error 非空）时不修改 player，调用方按 493 error 回复。
    """
    import player_data

    pool_id = int(proto.first_varint(fields, 1, 0) or 0)
    pay_mode = int(proto.first_varint(fields, 8, 0) or 0)
    is_free = bool(proto.first_varint(fields, 7, 0))
    cost = _parse_cost(fields)
    pools = load_pools()["pools"]
    pool = pools.get(str(pool_id))
    if pool is None:
        return _err("UNKNOWN_POOL", pool_id, cost)
    if not pool.get("equips"):
        # 限时池 10003–10019：官方装备集在 GeneralLotteryPoolConf(AOEPBIN) 未还原 → 拒绝且不扣材料
        return _err("LIMITED_POOL_NOT_RESTORED", pool_id, cost)

    allowed = set(int(x) for x in pool.get("mats") or []) | set(int(x) for x in pool.get("extraMats") or [])
    total_req = int(pool.get("total") or 10)
    max_per = int(pool.get("maxPerMat") or 50)
    if not cost:
        return _err("NO_MATERIAL", pool_id, cost)
    if any(iid not in allowed for iid in cost):
        return _err("BAD_MATERIAL", pool_id, cost)
    if any(num > max_per for num in cost.values()):
        return _err("MATERIAL_OVER_LIMIT", pool_id, cost)
    total = sum(cost.values())
    if total != total_req:
        return _err("MATERIAL_TOTAL_MISMATCH", pool_id, cost)
    for iid, num in cost.items():
        if player_data.item_count(p, iid) < num:
            return _err("ITEM_NOT_ENOUGH", pool_id, cost)

    # 扣材料
    for iid, num in cost.items():
        player_data.add_item(p, iid, -num)

    # 随机装备（官方 f78 装备集；逐件等概率，自建 ⚠️）
    rng = rng or random
    conf_id = int(rng.choice([int(x) for x in pool["equips"]]))
    arms: list[dict[str, Any]] = p.hero_arms if isinstance(getattr(p, "hero_arms", None), list) else []
    max_uid = 0
    for a in arms:
        try:
            max_uid = max(max_uid, int(a.get("uniqueId", 0) or 0))
        except Exception:
            pass
    uid = max(max_uid, int(getattr(p, "arms_next_uid", 0) or 0)) + 1
    arm = {
        "uniqueId": int(uid),
        "confId": int(conf_id),
        "equippedHeroId": 0,
        "createdAt": int(time.time()),
    }
    arms.append(arm)
    p.hero_arms = arms
    p.arms_next_uid = int(uid)

    # 打铁学徒/礼盒进度（552 field44/45/48）
    rec = p.hero_recruit if isinstance(getattr(p, "hero_recruit", None), dict) else {}
    p.hero_recruit = rec
    wr = rec.get("weaponRecruit") if isinstance(rec.get("weaponRecruit"), dict) else {}
    ps = wr.get(str(pool_id)) if isinstance(wr.get(str(pool_id)), dict) else {}
    ps["recruitCnt"] = int(ps.get("recruitCnt", 0) or 0) + 1
    ps.setdefault("rewardIdSet", [])
    wr[str(pool_id)] = ps
    rec["weaponRecruit"] = wr
    total_w = int(rec.get("totalWeaponRecruitCnt", 0) or 0) + 1
    rec["totalWeaponRecruitCnt"] = total_w
    rec["weaponRecruitGiftCount"] = int(total_w % GIFT_CYCLE)

    # 493 RecruitHero_S2C：R149 最小形状（field10 payMode；装备本体走 552 heroArmsInfo(190)）
    out = bytearray()
    out += proto.vint(10, pay_mode)
    return {
        "error": None,
        "pool_id": pool_id,
        "cost": cost,
        "spent": {int(k): int(v) for k, v in cost.items()},
        "body": bytes(out),
        "arms": [arm],
        "new_arm": arm,
        "count": 1,
        "pay_mode": pay_mode,
        "is_free": is_free,
        "pool_name": pool.get("name", ""),
        "conf_name": (load_pools().get("arms", {}).get(str(conf_id)) or {}).get("name", ""),
        "total_weapon_cnt": total_w,
        "gift_count": int(total_w % GIFT_CYCLE),
    }
