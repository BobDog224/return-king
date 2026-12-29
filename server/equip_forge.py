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
  4) Round 150 锻造工艺（r2359 弹窗三项，实抓 492 编码）：
     - 锻造五次：`field2 recruitType=2` → 一次 492 连续锻造 5 件；`weaponCostInfo` 总材料 = 5×10 = 50
       （快速填充自动 25+25）；材料校验/扣除/装备数/进度均按 5 倍；`field2=3` 时按 10 次（预留）！
     - 快速锻造：`field13 isFastWeaponRecruit=1`（客户端跳过/缩短打铁动画；服务端即时返回）。
     - 自动分解稀有碎片：`field11 ifAutomaticDecompositionByWeaponPoolBlueCard=1`。当前常驻池
       f78 六件全为 q4（非稀有蓝），不触发分解；若后续池含蓝色装备再实现碎片返还 ⚠️。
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

#: Round 172（D16 装备碎片来源）：装备 confId（HeroArmsConf 200000–200087）→ 对应装备碎片
#: itemId（ItemConfData type=196 `IT_HeroArmsCore`，211000–211972；f5=装备 confId）。
#: 官方 ItemConfData 描述：“<装备名>碎片，重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”。
#: HeroArmsMiscConf f45 也确认精炼消耗“同品阶同名的装备碎片”。重复获取装备时应转为碎片而非新实例。
ARM_TO_FRAGMENT: dict[int, int] = {
    200000: 211000, 200001: 211001, 200002: 211002, 200003: 211003, 200004: 211004,
    200005: 211005, 200006: 211006, 200007: 211007, 200008: 211008, 200009: 211009,
    200010: 211010, 200011: 211011, 200012: 211012, 200013: 211013, 200014: 211014,
    200015: 211015, 200016: 211016, 200017: 211017, 200018: 211018, 200019: 211019,
    200020: 211020, 200021: 211021, 200022: 211022, 200050: 211050, 200051: 211051,
    200052: 211052, 200053: 211053, 200054: 211054, 200055: 211055, 200056: 211056,
    200057: 211057, 200058: 211058, 200059: 211059, 200060: 211060, 200061: 211061,
    200062: 211062, 200063: 211063, 200064: 211064, 200065: 211065, 200066: 211066,
    200067: 211067, 200068: 211068, 200069: 211969, 200070: 211970, 200071: 211971,
    200072: 211972, 200073: 211073, 200074: 211074, 200075: 211075, 200076: 211076,
    200077: 211077, 200078: 211078, 200079: 211079, 200080: 211080, 200081: 211081,
    200082: 211082, 200083: 211083, 200084: 211084, 200085: 211085, 200086: 211086,
    200087: 211087,
}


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
    # Round 150 锻造工艺：recruitType 2=锻造五次（正如同抽卡 x5），13=快速锻造，11=自动分解稀有碎片
    recruit_type = int(proto.first_varint(fields, 2, 0) or 0)
    is_fast = bool(proto.first_varint(fields, 13, 0))
    auto_decompose = bool(proto.first_varint(fields, 11, 0))
    if recruit_type == 2:
        count = 5
    elif recruit_type == 3:
        count = 10
    else:
        count = 1
    cost = _parse_cost(fields)
    pools = load_pools()["pools"]
    pool = pools.get(str(pool_id))
    if pool is None:
        return _err("UNKNOWN_POOL", pool_id, cost)
    if not pool.get("equips"):
        # 限时池 10003–10019：官方装备集在 GeneralLotteryPoolConf(AOEPBIN) 未还原 → 拒绝且不扣材料
        return _err("LIMITED_POOL_NOT_RESTORED", pool_id, cost)

    allowed = set(int(x) for x in pool.get("mats") or []) | set(int(x) for x in pool.get("extraMats") or [])
    # 官方 f76：每次（单件）总材料 10、单种上限 50；锻造五次时总材料/上限按 5 倍
    total_req = int(pool.get("total") or 10) * count
    max_per = int(pool.get("maxPerMat") or 50) * count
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

    # 随机装备（官方 f78 装备集；逐件等概率，自建 ⚠️）；连续锻造逐件独立随机
    rng = rng or random
    equips = [int(x) for x in pool["equips"]]
    conf_ids = [int(rng.choice(equips)) for _ in range(count)]
    arms: list[dict[str, Any]] = p.hero_arms if isinstance(getattr(p, "hero_arms", None), list) else []
    # Round 172（D16 装备碎片来源）：已拥有的装备 confId（含本批前面新获得）→ 再次获得时转为对应
    # 装备碎片（ARM_TO_FRAGMENT）入包，不再新增重复实例（官方 ItemConfData 描述“重复获取装备<X>时，
    # 将转化为<X>碎片”；EquipTransformDone 已转为装备碎片/已转化）。本批内重复同样转化。
    owned_confs: set[int] = set()
    for a in arms:
        if isinstance(a, dict):
            try:
                owned_confs.add(int(a.get("confId", 0) or 0))
            except Exception:
                pass
    max_uid = 0
    for a in arms:
        try:
            max_uid = max(max_uid, int(a.get("uniqueId", 0) or 0))
        except Exception:
            pass
    uid = max(max_uid, int(getattr(p, "arms_next_uid", 0) or 0))
    new_arms: list[dict[str, Any]] = []
    fragments: dict[int, int] = {}
    fragment_confs: list[int] = []
    fragment_names: list[str] = []
    arms_meta_all = load_pools().get("arms", {})
    now_sec = int(time.time())
    for cid in conf_ids:
        if int(cid) in owned_confs:
            frag_id = int(ARM_TO_FRAGMENT.get(int(cid), 0) or 0)
            if frag_id > 0:
                player_data.add_item(p, frag_id, 1)
                fragments[frag_id] = fragments.get(frag_id, 0) + 1
                fragment_confs.append(int(cid))
                fragment_names.append(
                    str((arms_meta_all.get(str(cid)) or {}).get("name", ""))
                )
            continue
        uid += 1
        arm = {
            "uniqueId": int(uid),
            "confId": int(cid),
            "equippedHeroId": 0,
            "createdAt": now_sec,
        }
        arms.append(arm)
        new_arms.append(arm)
        owned_confs.add(int(cid))
    p.hero_arms = arms
    p.arms_next_uid = int(uid)

    # 打铁学徒/礼盒进度（552 field44/45/48）
    rec = p.hero_recruit if isinstance(getattr(p, "hero_recruit", None), dict) else {}
    p.hero_recruit = rec
    wr = rec.get("weaponRecruit") if isinstance(rec.get("weaponRecruit"), dict) else {}
    ps = wr.get(str(pool_id)) if isinstance(wr.get(str(pool_id)), dict) else {}
    ps["recruitCnt"] = int(ps.get("recruitCnt", 0) or 0) + count
    ps.setdefault("rewardIdSet", [])
    wr[str(pool_id)] = ps
    rec["weaponRecruit"] = wr
    total_w = int(rec.get("totalWeaponRecruitCnt", 0) or 0) + count
    rec["totalWeaponRecruitCnt"] = total_w
    rec["weaponRecruitGiftCount"] = int(total_w % GIFT_CYCLE)

    # 493 RecruitHero_S2C：最小形状（field10 payMode；装备本体走 552 userAttr.heroArmsInfo(190)）。
    # R150 实验记录：曾把装备 confId 放进 493 field1 items 试图驱动「锻造结果」卡片
    # （Menu_EquipageMakeResult），客户端报 `WeaponSceneCtrl.lua:663 PlayWeaponBuildDoneAnimation
    # itemConf nil`（200050+ 不在 ItemConfData）→ 已回退；结果卡片载荷口径仍待还原 ⚠️。
    # 自动分解稀有碎片：常驻池 f78 全为 q4，无稀有蓝装可分解 → 不产生分解返还（见模块说明 ⚠️）。
    out = bytearray()
    out += proto.vint(10, pay_mode)
    arms_meta = arms_meta_all
    arm_names = [str((arms_meta.get(str(int(a["confId"]))) or {}).get("name", "")) for a in new_arms]
    return {
        "error": None,
        "pool_id": pool_id,
        "cost": cost,
        "spent": {int(k): int(v) for k, v in cost.items()},
        "body": bytes(out),
        "arms": new_arms,
        "new_arm": new_arms[0] if new_arms else None,
        "fragments": fragments,
        "fragment_confs": fragment_confs,
        "fragment_names": fragment_names,
        "count": count,
        "recruit_type": recruit_type,
        "is_fast": is_fast,
        "auto_decompose": auto_decompose,
        "pay_mode": pay_mode,
        "is_free": is_free,
        "pool_name": pool.get("name", ""),
        "conf_name": arm_names[0] if arm_names else "",
        "arm_names": arm_names,
        "total_weapon_cnt": total_w,
        "gift_count": int(total_w % GIFT_CYCLE),
    }
