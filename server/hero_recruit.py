"""Hero recruit (英雄招募 / 抽卡) sandbox implementation.

Protocols (cs_hero.pb, pc_proto_ids.json):
  1287 GetTimeLimitRecruitPool_C2S (empty) -> 1288 GetTimeLimitRecruitPool_S2C
  1480 GetAllRecruitPoolInfo_C2S (empty)   -> 1481 GetAllRecruitPoolInfo_S2C
  1338 GetHeroRecruitPoolPreview_C2S {poolId} -> 1337 ..._S2C
  492  RecruitHero_C2S -> 493 RecruitHero_S2C

Pool data comes from the readable config tables (analysis/decrypted_pbin):
  * HeroRecruitGeneralPool.pbin: id -> name, type (HeroRecruitPoolType), group(50)
  * HeroRecruitGeneralConfig.pbin: group -> rewardId (2000000+group-1000)
  * RewardConfData_12.pbin: rewardId -> item 1000+heroId (hero card, 贞德 etc.)
  * ItemConfData.pbin: item 1000+heroId = hero card ("获得后解锁英雄X；已解锁则
    获得信物 19000+heroId"), 22000+skill = skill sacred item.
  * HeroStrategyDetail.pbin: heroId -> skill ids (used for newly recruited heroes
    whose base skills are not in the starter HERO_SKILLS map).

The gacha distribution below is a self-built sandbox (not the official
probability table): every pool can be recruited; pulls give hero cards /
hero sacred items / skill sacred items; 5-pull guarantees a hero card and
10-pull guarantees the pool's featured hero card (already-owned heroes convert
to their sacred item, matching the item description).  Skill points per pull
use the pool's readable config value (10, or 20 for season packs).
"""
from __future__ import annotations

import random
import time
from typing import Any

import player_data
import proto

# ---- readable pool config (HeroRecruitGeneralPool) -------------------------
BASE_POOLS: tuple[tuple[int, int], ...] = ((1, 1), (2, 2))  # (poolId, poolType)
ROOKIE_POOL_ID = 3  # 启程之光 (HRPT_RookieRecruit)
NEWBIE_POOL_ID = 4  # 英雄祈愿 (HRPT_NewbieActivity)
TIME_LIMIT_POOLS: tuple[int, ...] = (
    5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 414, 512, 600,
)
SEASON_POOLS: dict[int, int] = {201: 10201, 202: 10202, 203: 10203}

POOL_GROUP: dict[int, int] = {
    1: 1001, 2: 1002, 3: 1003, 4: 1017,
    5: 1005, 6: 1006, 7: 1007, 8: 1008, 9: 1009, 10: 1010, 11: 1014,
    12: 1011, 13: 1012, 15: 1027, 16: 1027, 17: 1007, 18: 1006, 19: 1012,
    414: 1039, 512: 1044, 600: 1052,
    201: 1019, 202: 1020, 203: 1021,
}
POOL_NAMES: dict[int, str] = {
    1: "精锐招募", 2: "传奇现世", 3: "启程之光", 4: "英雄祈愿",
    5: "霸王降世", 6: "乱世枭雄", 7: "千机绝妙", 8: "军神英姿", 9: "兵扫六合",
    10: "不屈雄心", 11: "东洲龙影", 12: "神机妙策", 13: "征云武书",
    15: "潜龙出渊", 16: "潜龙出渊", 17: "玲珑红颜", 18: "九州元功",
    19: "新人特选", 414: "雄绝千军", 512: "决胜千里", 600: "万里江山",
    201: "问鼎卡包", 202: "割据卡包", 203: "群雄卡包",
}
#: skill points gained per pull (HeroRecruitGeneralPool field 18)
POOL_SKILL_POINTS: dict[int, int] = {1: 0, 201: 20, 202: 20, 203: 20}

#: 帝国币价格（HeroRecruitGeneralPool field 8: key3=普通招募单抽, key4=高级招募5连）。
#: 实机：传奇现世(2) 普通招募 198 / 高级招募 928（5连）；赛季卡包 398 / 2000；
#: 精锐招募(1) 500 / 2500；启程之光(3)/英雄祈愿(4) 走专用券，不扣帝国币。
POOL_COST_SINGLE: dict[int, int] = {1: 500, 2: 198}
POOL_COST_FIVE: dict[int, int] = {1: 2500, 2: 928}
DEFAULT_SINGLE_COST = 198
DEFAULT_FIVE_COST = 928
SEASON_SINGLE_COST = 398
SEASON_FIVE_COST = 2000


def pool_cost(pool_id: int, count: int) -> int:
    """帝国币消耗：5连按高级招募价格，其余按单抽价；未知/券池返回 0。"""
    pid = int(pool_id)
    try:
        count = max(0, int(count))
    except Exception:
        count = 0
    if pid in SEASON_POOLS:
        single, five = SEASON_SINGLE_COST, SEASON_FIVE_COST
    elif pid in POOL_COST_SINGLE:
        single, five = POOL_COST_SINGLE[pid], POOL_COST_FIVE[pid]
    elif pid in TIME_LIMIT_POOLS:
        single, five = DEFAULT_SINGLE_COST, DEFAULT_FIVE_COST
    else:
        return 0
    return five * (count // 5) + single * (count % 5)

#: base skills for heroes that can be recruited (HeroStrategyDetail.pbin; the
#: four starter heroes use player_data.HERO_SKILLS).  Value = [主将技, 固有技能].
RECRUIT_HERO_SKILLS: dict[int, tuple[int, int]] = {
    1: (200010, 200034),   # 贞德
    2: (200068, 200080),
    3: (200068, 200080),   # 凯撒
    41: (200083, 200005),
    201: (200069, 200002),
}
RECRUIT_HERO_IDS: tuple[int, ...] = (1, 2, 3, 41, 201, 4, 14, 16, 18)
MAX_RECRUIT_COUNT = 30


def _featured_hero(pool_id: int) -> int:
    """Featured hero of a pool = group - 1000 (group->reward->item 1000+heroId)."""
    group = POOL_GROUP.get(int(pool_id), 1001)
    hero_id = int(group) - 1000
    if 1000 + hero_id <= 0:
        hero_id = 1
    return hero_id


def hero_base_skills(hero_id: int) -> tuple[int, ...]:
    base = player_data.HERO_SKILLS.get(int(hero_id))
    if base:
        return tuple(int(s) for s in base[:2])
    extra = RECRUIT_HERO_SKILLS.get(int(hero_id))
    if extra:
        return tuple(extra)
    return (200005, 200002)


def ensure_hero(p: Any, hero_id: int) -> bool:
    """Grant a hero card: add the hero if not owned.  Returns True if newly added."""
    hero_id = int(hero_id)
    if any(int(h.get("id", 0)) == hero_id for h in p.heroes):
        return False
    skills = list(hero_base_skills(hero_id))
    hero = {
        "id": hero_id,
        "level": 1,
        "star_level": 1,
        "exp": 0,
        "march_solider_limit_up": 8000,
        "attr_point": 0,
        "attr_add": {},
        "skills": skills,
    }
    p.heroes.append(hero)
    known = {int(sk.get("id", 0)) for sk in p.skills}
    for sid in skills:
        if int(sid) not in known:
            p.skills.append({"id": int(sid), "level": 1, "stage": 1})
            known.add(int(sid))
    return True


def _apply_hero_card(p: Any, hero_id: int) -> tuple[int, int]:
    """Hero card item (1000+heroId): new hero -> card; owned -> sacred item."""
    hero_id = int(hero_id)
    if any(int(h.get("id", 0)) == hero_id for h in p.heroes):
        return (19000 + hero_id, 1)
    ensure_hero(p, hero_id)
    return (1000 + hero_id, 1)


def _owned_hero_ids(p: Any) -> list[int]:
    ids = [int(h.get("id", 0)) for h in p.heroes if int(h.get("id", 0)) > 0]
    return ids or [14]


def _owned_skill_ids(p: Any) -> list[int]:
    ids = [int(sk.get("id", 0)) for sk in p.skills if int(sk.get("id", 0)) > 0]
    return ids or [200016]


def _draw_one(p: Any, pool_id: int, rng: random.Random) -> list[tuple[int, int]]:
    pool_id = int(pool_id)
    featured = _featured_hero(pool_id)
    roll = rng.random()
    if pool_id == 1:  # 精锐招募（基础池）：偏信物/技能信物，小概率英雄卡
        if roll < 0.12:
            return [_apply_hero_card(p, rng.choice(RECRUIT_HERO_IDS))]
        if roll < 0.62:
            return [(19000 + rng.choice(_owned_hero_ids(p)), rng.choice((1, 1, 2)))]
        sid = rng.choice(_owned_skill_ids(p))
        return [(22000 + (sid % 100000), 1)]
    if roll < 0.10:
        return [_apply_hero_card(p, featured)]
    if roll < 0.32:
        return [_apply_hero_card(p, rng.choice(RECRUIT_HERO_IDS))]
    if roll < 0.68:
        return [(19000 + rng.choice(_owned_hero_ids(p)), rng.choice((1, 2, 2, 3)))]
    sid = rng.choice(_owned_skill_ids(p))
    return [(22000 + (sid % 100000), rng.choice((1, 1, 2)))]


def _ensure_card(p: Any, preferred: int) -> list[tuple[int, int]]:
    """Guarantee a hero card: prefer the featured hero, else any unowned one."""
    for hero_id in (int(preferred),) + RECRUIT_HERO_IDS:
        if not any(int(h.get("id", 0)) == int(hero_id) for h in p.heroes):
            return [_apply_hero_card(p, int(hero_id))]
    return [_apply_hero_card(p, int(preferred))]


def _is_card(item_id: int) -> bool:
    return 1000 <= int(item_id) <= 1999


def recruit_hero(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """Handle RecruitHero_C2S (492).  Returns info dict for logging/response."""
    pool_id = proto.first_varint(fields, 1, 0) or 1
    recruit_type = proto.first_varint(fields, 2, 0)
    continue_num = proto.first_varint(fields, 6, 0)
    pay_mode = proto.first_varint(fields, 8, 0)
    is_free = bool(proto.first_varint(fields, 7, 0))
    if recruit_type == 2:
        count = 5
    elif recruit_type == 3:
        count = 10
    elif recruit_type in (4, 6):
        count = max(1, min(MAX_RECRUIT_COUNT, int(continue_num or 1)))
    else:
        count = 1
    rng = random.Random()
    pulls: list[list[tuple[int, int]]] = []
    new_heroes: list[int] = []
    before = {int(h.get("id", 0)) for h in p.heroes}
    for _ in range(count):
        pulls.append(_draw_one(p, pool_id, rng))

    def has_new_hero() -> bool:
        # 已拥有英雄卡会转信物，不算“出英雄”；新英雄会直接加入 p.heroes
        return any(int(h.get("id", 0)) not in before for h in p.heroes)

    # 5 连保底：至少出一张未拥有英雄的卡（若还有未拥有英雄）
    if count >= 5 and not has_new_hero():
        pulls[-1] = _ensure_card(p, _featured_hero(pool_id))
    if count >= 10:
        featured = _featured_hero(pool_id)
        featured_card = 1000 + featured
        if not any(featured_card in [iid for iid, _n in pull] for pull in pulls):
            pulls[0] = _ensure_card(p, featured)
    # recompute new heroes after guarantees (cards may have added heroes)
    new_heroes = [int(h.get("id", 0)) for h in p.heroes if int(h.get("id", 0)) not in before]

    skill_points_each = int(POOL_SKILL_POINTS.get(int(pool_id), 10))
    gained_skill = skill_points_each * count
    if gained_skill:
        p.skill_points = int(p.skill_points) + gained_skill

    # 帝国币消耗：免费招募不扣；普通招募=单抽价，5连=高级招募价（实机 198/928）。
    spent = 0
    if not is_free:
        cost = pool_cost(pool_id, count)
        coins = getattr(p, "coins", None)
        if cost > 0 and isinstance(coins, dict):
            key = str(player_data.COIN_SILVER)
            bal = int(coins.get(key, 0) or 0)
            spent = min(cost, bal)
            coins[key] = bal - spent

    rec = p.hero_recruit if isinstance(p.hero_recruit, dict) else {}
    total_before = int(rec.get("totalRecruitCnt", 0) or 0)
    rec["totalRecruitCnt"] = total_before + count
    rec["dailyRecruitCnt"] = int(rec.get("dailyRecruitCnt", 0) or 0) + count
    rec["totalGetHeroCnt"] = int(rec.get("totalGetHeroCnt", 0) or 0) + len(new_heroes)
    orange_gained = sum(1 for pull in pulls for iid, _n in pull if _is_card(iid))
    rec["totalGetSkillCnt"] = int(rec.get("totalGetSkillCnt", 0) or 0) + sum(
        1 for pull in pulls for iid, _n in pull if 22000 <= int(iid) < 23000
    )
    # 每个卡池的每日/累计招募次数（HeroRecruitPoolLimit，heroRecruit.recruitLimit）
    daily_map = rec.get("poolDaily") if isinstance(rec.get("poolDaily"), dict) else {}
    total_map = rec.get("poolTotal") if isinstance(rec.get("poolTotal"), dict) else {}
    daily_map[str(int(pool_id))] = int(daily_map.get(str(int(pool_id)), 0) or 0) + count
    total_map[str(int(pool_id))] = int(total_map.get(str(int(pool_id)), 0) or 0) + count
    rec["poolDaily"] = daily_map
    rec["poolTotal"] = total_map
    # 免费次数仅用于 UI 展示：仅免费招募消耗免费额度
    if is_free and int(rec.get("freeRecruitCnt", 1) or 0) > 0:
        rec["freeRecruitCnt"] = int(rec.get("freeRecruitCnt", 1)) - 1

    # 保底/心愿计数（heroInfo.heroRecruit.extroInfo(26) + 1288 explicitInfo）：
    # 每 10 抽保底橙卡；本次出的英雄卡数记入 gainedOrange，并重置保底计数。
    prev = rec.get("extro") if isinstance(rec.get("extro"), dict) else {}
    since_orange = int(prev.get("sinceOrange", 0) or 0)
    since_purple = int(prev.get("sincePurple", 0) or 0)
    after_orange = 0 if orange_gained else since_orange + count
    after_purple = 0 if orange_gained else since_purple + count
    extro = {
        "poolId": int(pool_id),
        "gainedOrange": orange_gained,
        "recruitIndex": int(rec["totalRecruitCnt"]),
        "beforeOrange": max(1, 10 - (since_orange % 10)),
        "beforePurple": max(1, 10 - (since_purple % 10)),
        "nextOrange": max(1, 10 - (after_orange % 10)),
        "nextPurple": max(1, 10 - (after_purple % 10)),
        "sinceOrange": after_orange,
        "sincePurple": after_purple,
        "closeTime": int(time.time()) + 86400 * 60,
        "confirmatSet": True,
        "isInheritSet": False,
    }
    rec["extro"] = extro
    p.hero_recruit = rec

    # ---- RecruitHero_S2C (493) ----
    out = bytearray()
    for pull in pulls:
        item_array = bytearray()
        merged: dict[int, int] = {}
        for iid, num in pull:
            merged[int(iid)] = merged.get(int(iid), 0) + int(num)
        for iid, num in merged.items():
            item_array += proto.message(1, proto.vint(1, iid) + proto.vint(2, num))
        item_array += proto.vint(2, int(time.time() * 1000))
        out += proto.message(1, bytes(item_array))
    if gained_skill:
        out += proto.vint(3, gained_skill)  # gainedSkillPoint
    out += proto.vint(10, int(pay_mode or 0))  # payMode
    return {
        "body": bytes(out),
        "pool_id": int(pool_id),
        "count": count,
        "pulls": pulls,
        "new_heroes": new_heroes,
        "gained_skill_point": gained_skill,
        "pay_mode": int(pay_mode or 0),
        "is_free": is_free,
        "spent_silver": spent,
        "gain_orange": orange_gained,
    }


# ---- pool state pushes ------------------------------------------------------
def _time_limit_info(pool_id: int, now: int) -> bytes:
    return (
        proto.vint(1, int(pool_id))  # recruitPoolId
        + proto.vint(2, now - 3600)  # openTimeSpePoint (seconds)
        + proto.vint(4, 86400 * 60)  # durationTime
    )


def build_explicit_info(player: Any) -> bytes:
    """RecruitGuaranteedExplicit (1288 field 3): 当前卡池保底剩余次数.

    HeroLotteryMgr.lua:240 读取每个池子的保底信息（netInfo）来显示
    “下抽必得 / 已实现心愿”等状态，缺失时会报 nil；这里按最近招募的卡池推送。
    """
    rec = getattr(player, "hero_recruit", None) or {}
    extro = rec.get("extro") if isinstance(rec.get("extro"), dict) else {}
    pool_id = int(extro.get("poolId", 2) or 2)
    count_orange = max(1, int(extro.get("nextOrange", 10) or 1))
    count_purple = max(1, int(extro.get("nextPurple", 10) or 1))
    return proto.vint(1, pool_id) + proto.vint(2, count_orange) + proto.vint(3, count_purple)


def build_time_limit_pool_s2c(now: int | None = None, player: Any = None) -> bytes:
    """GetTimeLimitRecruitPool_S2C (1288): pool tabs for the 英雄招募 screen."""
    now = int(now if now is not None else time.time())
    out = bytearray()
    # field 1: time-limited pools (HPRT_TimeLimitRecruit=4)
    for pid in TIME_LIMIT_POOLS:
        out += proto.message(1, _time_limit_info(pid, now))
    out += proto.boolean(2, True)  # ifRookieRecruitOpen -> 启程之光
    # field 3: explicit guarantee counters (per-pool netInfo read by HeroLotteryMgr)
    if player is not None:
        out += proto.message(3, build_explicit_info(player))
    # field 4: resident pools (Base=1, Advanced=2)
    for pid, ptype in BASE_POOLS:
        out += proto.message(4, proto.vint(1, int(pid)) + proto.vint(2, int(ptype)))
    # field 5: season cards (问鼎/割据/群雄卡包)
    for pid, package_id in SEASON_POOLS.items():
        card = (
            proto.vint(1, int(pid))
            + proto.vint(2, 1)
            + proto.vint(3, now + 86400 * 60)
            + proto.vint(4, int(package_id))
            + proto.packed_varints(5, [int(pid)])
        )
        out += proto.message(5, card)
    # field 6: other card pools (英雄祈愿, HRPT_NewbieActivity=7)
    out += proto.message(
        6, proto.vint(1, NEWBIE_POOL_ID) + proto.vint(2, 7) + proto.vint(3, now + 86400 * 60)
    )
    return bytes(out)


def build_all_pool_info_s2c(now: int | None = None) -> bytes:
    """GetAllRecruitPoolInfo_S2C (1481): all open pools as TimeLimitRecruitInfo."""
    now = int(now if now is not None else time.time())
    out = bytearray()
    all_ids = [pid for pid, _t in BASE_POOLS] + [ROOKIE_POOL_ID, NEWBIE_POOL_ID]
    all_ids += list(TIME_LIMIT_POOLS) + list(SEASON_POOLS.keys())
    for pid in all_ids:
        out += proto.message(1, _time_limit_info(pid, now))
    return bytes(out)


def build_pool_preview_s2c(pool_id: int, now: int | None = None) -> bytes:
    """GetHeroRecruitPoolPreview_S2C (1337): package lists (empty if not a pack)."""
    # PackageInfo {1: packageId, 2: sequence}; only season packs map to 1020x.
    now = int(now if now is not None else time.time())
    out = bytearray()
    try:
        package_id = SEASON_POOLS.get(int(pool_id))
    except Exception:
        package_id = None
    if package_id:
        out += proto.message(2, proto.vint(1, int(package_id)) + proto.vint(2, 1))
    return bytes(out)
