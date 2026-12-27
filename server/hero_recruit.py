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

import hero_data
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
#: 招募界面展示的卡池：限时/活动卡池 + 赛季卡包（问鼎/割据/群雄）。
#: 按用户要求隐藏普通卡池（1 精锐招募、2 传奇现世、3 启程之光、4 英雄祈愿）。
DISPLAY_POOL_IDS: tuple[int, ...] = TIME_LIMIT_POOLS + tuple(SEASON_POOLS.keys())
DEFAULT_DISPLAY_POOL = 600  # 万里江山（活动）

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

#: 卡池价格（HeroRecruitGeneralPool field 8）：
#:   {1: coinId(1=金币, 15=帝国币)} 或 {2: resourceId(7=铜币)} 或 {5: 道具 id}；
#:   3=普通招募单抽价，4=高级招募/五连价。
#: 传奇现世(2)/5-13/17/18/414/512：帝国币 198/928；潜龙出渊(15/16)：金币 198/928；
#: 新人特选(19)：金币 198/800(-20%)；万里江山(600)：江山画令 1/5；
#: 精锐招募(1)：铜币 500/2500；启程之光(3)：英雄招募券 1/5；英雄祈愿(4)：英雄祈愿券 1/5；
#: 赛季卡包(201-203)：帝国币 398/2000。
POOL_COST_CFG: dict[int, dict[str, int]] = {
    1: {"resource": 7, "single": 500, "five": 2500},
    2: {"coin": 15, "single": 198, "five": 928},
    3: {"item": 2005, "single": 1, "five": 5},
    4: {"item": 2025, "single": 1, "five": 5},
    5: {"coin": 15, "single": 198, "five": 928},
    6: {"coin": 15, "single": 198, "five": 928},
    7: {"coin": 15, "single": 198, "five": 928},
    8: {"coin": 15, "single": 198, "five": 928},
    9: {"coin": 15, "single": 198, "five": 928},
    10: {"coin": 15, "single": 198, "five": 928},
    11: {"coin": 15, "single": 198, "five": 928},
    12: {"coin": 15, "single": 198, "five": 928},
    13: {"coin": 15, "single": 198, "five": 928},
    15: {"coin": 1, "single": 198, "five": 928},
    16: {"coin": 1, "single": 198, "five": 928},
    17: {"coin": 15, "single": 198, "five": 928},
    18: {"coin": 15, "single": 198, "five": 928},
    19: {"coin": 1, "single": 198, "five": 800},
    414: {"coin": 15, "single": 198, "five": 928},
    512: {"coin": 15, "single": 198, "five": 928},
    600: {"item": 39002, "single": 1, "five": 5},
    201: {"coin": 15, "single": 398, "five": 2000},
    202: {"coin": 15, "single": 398, "five": 2000},
    203: {"coin": 15, "single": 398, "five": 2000},
}
DEFAULT_COST_RULE: dict[str, int] = {"coin": 15, "single": 198, "five": 928}


def pool_cost_rule(pool_id: int) -> dict[str, int]:
    """卡池支付方式：coin(金币/帝国币) 或 resource(铜币) 或 item(专用招募券)."""
    return POOL_COST_CFG.get(int(pool_id), DEFAULT_COST_RULE)


def pool_cost(pool_id: int, count: int) -> int:
    """单次招募总价（按卡池币种/道具；5 连=高级招募价）。"""
    try:
        count = max(0, int(count))
    except Exception:
        count = 0
    rule = pool_cost_rule(pool_id)
    single, five = int(rule.get("single", 198)), int(rule.get("five", 928))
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
#: 各池 featured 英雄（pool -> heroId = group-1000），用于保底与随机英雄池。
FEATURED_HEROES: tuple[int, ...] = tuple(
    dict.fromkeys(int(POOL_GROUP[pid]) - 1000 for pid in sorted(POOL_GROUP))
)
RECRUIT_HERO_IDS: tuple[int, ...] = tuple(
    dict.fromkeys(FEATURED_HEROES + (41, 201, 4, 14, 16, 18))
)
MAX_RECRUIT_COUNT = 30


def _featured_hero(pool_id: int) -> int:
    """Featured hero of a pool = group - 1000 (group->reward->item 1000+heroId)."""
    group = POOL_GROUP.get(int(pool_id), 1001)
    hero_id = int(group) - 1000
    if 1000 + hero_id <= 0:
        hero_id = 1
    return hero_id


def hero_base_skills(hero_id: int) -> tuple[int, ...]:
    hid = int(hero_id)
    # 优先使用由 HeroStrategyDetail.pbin 生成的全量英雄技能表（176 名英雄）
    base = hero_data.HERO_BASE_SKILLS.get(hid)
    if base:
        return tuple(int(s) for s in base[:2])
    base = player_data.HERO_SKILLS.get(hid)
    if base:
        return tuple(int(s) for s in base[:2])
    extra = RECRUIT_HERO_SKILLS.get(hid)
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
    rec = p.hero_recruit if isinstance(p.hero_recruit, dict) else {}
    pity_before = int(rec.get("pityOrange", 0) or 0)
    for _ in range(count):
        pulls.append(_draw_one(p, pool_id, rng))

    def has_new_hero() -> bool:
        # 已拥有英雄卡会转信物，不算“出英雄”；新英雄会直接加入 p.heroes
        return any(int(h.get("id", 0)) not in before for h in p.heroes)

    # 5 抽保底（单抽累计也生效）：连续 5 抽未出英雄 → 必得未拥有英雄。
    # 对应 5 连“必得传奇英雄”、万里江山/潜龙出渊“每 5 次必得传奇英雄”。
    if not has_new_hero() and (pity_before + count) >= 5:
        pulls[-1] = _ensure_card(p, _featured_hero(pool_id))
    if count >= 10:
        featured = _featured_hero(pool_id)
        featured_card = 1000 + featured
        if not any(featured_card in [iid for iid, _n in pull] for pull in pulls):
            pulls[0] = _ensure_card(p, featured)
    # recompute new heroes after guarantees (cards may have added heroes)
    new_heroes = [int(h.get("id", 0)) for h in p.heroes if int(h.get("id", 0)) not in before]
    orange_gained = sum(1 for pull in pulls for iid, _n in pull if _is_card(iid))
    pity_after = 0 if new_heroes else pity_before + count

    skill_points_each = int(POOL_SKILL_POINTS.get(int(pool_id), 10))
    gained_skill = skill_points_each * count
    if gained_skill:
        p.skill_points = int(p.skill_points) + gained_skill

    # 支付：按卡池配置扣 金币/帝国币(coins) 或 铜币(resource 7) 或 专用招募券(items)；
    # 免费招募不扣。
    spent_coin = {"coin_id": 0, "amount": 0}
    spent_resource = {"resource_id": 0, "amount": 0}
    spent_item = {"item_id": 0, "amount": 0}
    if not is_free:
        rule = pool_cost_rule(pool_id)
        cost = pool_cost(pool_id, count)
        coins = getattr(p, "coins", None)
        if cost > 0 and "coin" in rule and isinstance(coins, dict):
            cid = int(rule["coin"])
            key = str(cid)
            bal = int(coins.get(key, 0) or 0)
            paid = min(cost, bal)
            coins[key] = bal - paid
            spent_coin = {"coin_id": cid, "amount": paid}
        elif cost > 0 and "resource" in rule:
            rid = str(int(rule["resource"]))
            res = (getattr(p, "resources", None) or {}).get(rid)
            if isinstance(res, dict):
                stock = float(res.get("stock", 0.0) or 0.0)
                paid = int(min(float(cost), stock))
                res["stock"] = stock - paid
                if int(rule["resource"]) == int(player_data.COPPER_RESOURCE_ID):
                    p.coins[str(player_data.COIN_COPPER)] = int(res["stock"])
                spent_resource = {"resource_id": int(rule["resource"]), "amount": paid}
        elif cost > 0 and "item" in rule:
            iid = int(rule["item"])
            have = player_data.item_count(p, iid)
            paid = int(min(cost, have))
            if paid > 0:
                player_data.add_item(p, iid, -paid)
            spent_item = {"item_id": iid, "amount": paid}

    total_before = int(rec.get("totalRecruitCnt", 0) or 0)
    rec["totalRecruitCnt"] = total_before + count
    rec["dailyRecruitCnt"] = int(rec.get("dailyRecruitCnt", 0) or 0) + count
    rec["totalGetHeroCnt"] = int(rec.get("totalGetHeroCnt", 0) or 0) + len(new_heroes)
    rec["pityOrange"] = int(pity_after)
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
        "spent_coin": spent_coin,
        "spent_resource": spent_resource,
        "spent_item": spent_item,
        "spent_silver": spent_coin["amount"] if spent_coin["coin_id"] == player_data.COIN_SILVER else 0,
        "spent_gold": spent_coin["amount"] if spent_coin["coin_id"] == player_data.COIN_DIAMOND else 0,
        "gain_orange": orange_gained,
        "pity": pity_after,
    }


# ---- pool state pushes ------------------------------------------------------
#: 限时池剩余时间：客户端把 durationTime(4) 当“小时”换算（实测发 5184000 显示
#: “215999天”，即 5184000h）；改传小时数才显示正常天数。潜龙出渊按配置
#: “潜龙出渊奖池开服持续5日”→ 5天=120h；万里江山/新人特选 7天；其余 30 天。
POOL_DURATION_HOURS: dict[int, int] = {
    15: 120, 16: 120, 600: 168, 19: 168,
    201: 720, 202: 720, 203: 720,  # 赛季卡包（问鼎/割据/群雄）
}
DEFAULT_DURATION_HOURS = 720  # 30 天


def _time_limit_info(pool_id: int, now: int) -> bytes:
    hours = int(POOL_DURATION_HOURS.get(int(pool_id), DEFAULT_DURATION_HOURS))
    return (
        proto.vint(1, int(pool_id))  # recruitPoolId
        + proto.vint(2, now - 3600)  # openTimeSpePoint (seconds)
        + proto.vint(4, hours)  # durationTime（客户端按小时换算）
    )


def build_explicit_info(player: Any) -> bytes:
    """RecruitGuaranteedExplicit (1288 field 3): 当前卡池保底剩余次数.

    HeroLotteryMgr.lua:240 读取每个池子的保底信息（netInfo）来显示
    “下抽必得 / 已实现心愿”等状态，缺失时会报 nil；这里按最近招募的卡池推送。
    """
    rec = getattr(player, "hero_recruit", None) or {}
    extro = rec.get("extro") if isinstance(rec.get("extro"), dict) else {}
    pool_id = int(extro.get("poolId", DEFAULT_DISPLAY_POOL) or DEFAULT_DISPLAY_POOL)
    if pool_id not in DISPLAY_POOL_IDS:
        pool_id = DEFAULT_DISPLAY_POOL
    count_orange = max(1, int(extro.get("nextOrange", 10) or 1))
    count_purple = max(1, int(extro.get("nextPurple", 10) or 1))
    out = proto.vint(1, pool_id) + proto.vint(2, count_orange) + proto.vint(3, count_purple)
    # 候选：新版 Lua 的显式保底 netInfo 也可能携带 milestoneInfo（字段 4..20）。
    try:
        milestone = player_data._milestone_info(player)
    except Exception:
        milestone = b""
    for fnum in range(4, 21):
        out += proto.message(fnum, milestone)
    return out


def build_time_limit_pool_s2c(now: int | None = None, player: Any = None) -> bytes:
    """GetTimeLimitRecruitPool_S2C (1288): 活动卡池 + 赛季卡包页签.

    按用户要求只展示限定/活动卡池与问鼎/割据/群雄赛季卡包；不再下发普通卡池
    （residentList 精锐招募/传奇现世、ifRookieRecruitOpen 启程之光、otherCardInfo 英雄祈愿）。
    赛季卡包同时放入限时池列表（field1），确保它们作为页签出现并可被选择/抽取。
    """
    now = int(now if now is not None else time.time())
    out = bytearray()
    # field 1: 限时/活动池 + 赛季卡包（问鼎/割据/群雄）
    for pid in DISPLAY_POOL_IDS:
        out += proto.message(1, _time_limit_info(pid, now))
    # field 3: explicit guarantee counters (per-pool netInfo read by HeroLotteryMgr)
    if player is not None:
        out += proto.message(3, build_explicit_info(player))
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
    return bytes(out)


def build_all_pool_info_s2c(now: int | None = None) -> bytes:
    """GetAllRecruitPoolInfo_S2C (1481): all open pools as TimeLimitRecruitInfo."""
    now = int(now if now is not None else time.time())
    out = bytearray()
    # 只返回活动/限时卡池 + 赛季卡包（与 1288 展示一致；普通卡池按用户要求隐藏）
    all_ids = list(DISPLAY_POOL_IDS)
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
