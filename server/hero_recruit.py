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

Round 62 (D8c): pools without a HeroRecruitTotalPool group (600/201/202/203 and
other limited pools) draw from **the same per-pool reward list that the 1337
preview returns** — featured hero (f16) + `AdvancedHeroRecruitPool.pbin`
heroes/skills by config weight (season packs use tiered skill subsets).  Pools
with a real TotalPool group (1/2/3/5/6/7/17/18) keep the generic sandbox below.
"""
from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path
from typing import Any

import hero_collect_data
import hero_data
import player_data
import proto
import wish_recruit

# ---- Round 140：逐池 f39 规则表（服务端权威配置）----------------------------
# 官方 HeroRecruitGeneralPool_replace.pbin f39 规则文本 + 客户端招募页展示逐池抽取，存于
# server/hero_recruit_rules.json；下列保底/上限/时长常量均由该表派生（表缺失时回退旧默认）。
_RULES_FILE = Path(__file__).resolve().parent / "hero_recruit_rules.json"
try:
    _RULES_DATA: dict[str, Any] = json.loads(_RULES_FILE.read_text(encoding="utf-8"))
    POOL_RULES: dict[str, dict[str, Any]] = dict(_RULES_DATA.get("pools", {}))
except Exception:  # 规则表缺失/损坏时保持旧行为
    _RULES_DATA = {}
    POOL_RULES = {}
# Round 142：每日招募上限（官方英杰池 row 500 f36=200“今日招募次数上限：200”）。
DAILY_LIMITS: dict[int, int] = {}
for _dk, _dv in (_RULES_DATA.get("daily_limits") or {}).items():
    try:
        if int(_dv.get("daily_limit", 0) or 0) > 0:
            DAILY_LIMITS[int(_dk)] = int(_dv["daily_limit"])
    except Exception:
        pass
DAILY_LIMITS = DAILY_LIMITS or {500: 200}

# ---- readable pool config (HeroRecruitGeneralPool) -------------------------
BASE_POOLS: tuple[tuple[int, int], ...] = ((1, 1), (2, 2))  # (poolId, poolType)
ROOKIE_POOL_ID = 3  # 启程之光 (HRPT_RookieRecruit)
NEWBIE_POOL_ID = 4  # 英雄祈愿 (HRPT_NewbieActivity)

# Round 133（官方保底计数对照）：官方 552 抓包 analysis/official_rootattr_big/552_004.json
# heroRecruit.extroInfo(26) 共 320 条（每池一条），观测语义：
#   beforeOrange/beforePurple = 当前已累计未出橙/紫的抽数（fresh=0）；
#   nextOrange/nextPurple   = 距离下一次必得还差的抽数（fresh 橙=25、紫=5；before+next=保底阈值）；
#   池 2（已抽 1 次未出橙）：beforeOrange=1, nextOrange=24, beforePurple=0, nextPurple=5；
#   池 4 英雄祈愿（idx 50）：beforeOrange=0, nextOrange=50, beforePurple=2, nextPurple=3；
#   池 600/15/16/19/202 等默认：before 0 / next 25 / 紫 5（抽到英雄后 before=0, next=25，如池 202）。
# 官方客户端 Menu_HeroLotteryMain_UGUI L2369 区块：showTips == ShowNext / ZY 时把 nextPurple →
# m_LabHintNum1、nextOrange → m_LabHintNum2（“再抽 N 次必得”提示）；当前可见池 600/500 用规则文本模式
# （f39“每5次招募必得传奇英雄”），故这些计数字段对齐官方默认值，抽卡保底/概率仍为本服自建规则（如实标注）。
ORANGE_PITY_DEFAULT = 25
ORANGE_PITY_BY_POOL: dict[int, int] = {4: 50}
PURPLE_PITY_DEFAULT = 5


def _pity_cycle(pool_id: int) -> tuple[int, int]:
    """(橙保底阈值, 紫保底阈值)：官方 552 抓包 extroInfo 观测值（默认 25/5；池 4 橙=50）。"""
    return int(ORANGE_PITY_BY_POOL.get(int(pool_id), ORANGE_PITY_DEFAULT)), PURPLE_PITY_DEFAULT


# ---- Round 142：按池每日招募上限（官方英杰池 500 f36=200）-------------------------------
# 状态：hero_recruit["dailyLimitCounts"][str(poolId)] = {"date": "YYYY-MM-DD", "count": N}；
# 本地日期变化自动归零。独立于 poolDaily（历史累计）；对设了每日上限的池，poolDaily 会同步为
# 当日计数（使 552 recruitLimit.dailyRecruitTimes 与每日上限一致）。
def _today_key() -> str:
    return time.strftime("%Y-%m-%d", time.localtime())


def daily_limit_state(rec: dict[str, Any], pool_id: int, today: str | None = None) -> dict[str, Any]:
    """读某池当日已招募数（跨日视为 0）。"""
    today = today or _today_key()
    box = rec.get("dailyLimitCounts") if isinstance(rec.get("dailyLimitCounts"), dict) else {}
    st = box.get(str(int(pool_id))) if isinstance(box.get(str(int(pool_id))), dict) else {}
    if st.get("date") != today:
        return {"date": today, "count": 0}
    return {"date": today, "count": int(st.get("count", 0) or 0)}


def _set_daily_limit_count(rec: dict[str, Any], pool_id: int, date: str, count: int) -> None:
    box = rec.get("dailyLimitCounts") if isinstance(rec.get("dailyLimitCounts"), dict) else {}
    box[str(int(pool_id))] = {"date": date, "count": int(count)}
    rec["dailyLimitCounts"] = box


def _fresh_pool_state() -> dict[str, Any]:
    """Round 137：单池保底/累计状态（每池独立 sinceOrange/sincePurple/pityOrange/totalRecruitCnt/gainedOrange）。
    Round 138：specialGranted —— 池 19 的“50 抽内必赠特选英雄”是否已发放。"""
    return {"gainedOrange": 0, "totalRecruitCnt": 0, "sinceOrange": 0, "sincePurple": 0, "pityOrange": 0, "specialGranted": False}


def _grant_hero_card_item(p: Any, hero_id: int) -> tuple[int, int]:
    """Round 138：发放指定英雄卡（未拥有→对应英雄卡道具 id 并解锁英雄；已拥有→信物 19000+heroId）。"""
    hero_id = int(hero_id)
    if any(int(h.get("id", 0)) == hero_id for h in p.heroes):
        return (19000 + hero_id, 1)
    ensure_hero(p, hero_id)
    cards = player_data.HERO_CARD_ITEMS.get(hero_id) or []
    cid = int(cards[0]) if cards else (1000 + hero_id)
    return (cid, 1)


def get_extro_states(rec: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Round 137：按 poolId 分池的 extro/pity 状态（rec['extroByPool']）。

    旧档迁移：无 extroByPool 时把旧的单一 rec['extro'] 归到其 poolId 指向的池（since* 缺失时
    由旧 10 进制 before/next 反推，见 player_data.extro_since；pityOrange 取旧 rec['pityOrange']；
    池累计取旧 rec['totalRecruitCnt']），其它池 fresh 默认。
    """
    states = rec.get("extroByPool") if isinstance(rec.get("extroByPool"), dict) else None
    if states is None:
        states = {}
    if not states:
        old = rec.get("extro") if isinstance(rec.get("extro"), dict) else None
        if old:
            pid = int(old.get("poolId", 0) or 0)
            if pid > 0:
                st = _fresh_pool_state()
                st["gainedOrange"] = int(old.get("gainedOrange", 0) or 0)
                st["totalRecruitCnt"] = int(rec.get("totalRecruitCnt", old.get("recruitIndex", 0)) or 0)
                st["sinceOrange"] = player_data.extro_since(old, "Orange")
                st["sincePurple"] = player_data.extro_since(old, "Purple")
                st["pityOrange"] = int(rec.get("pityOrange", 0) or 0)
                states[str(pid)] = st
    rec["extroByPool"] = states
    return states
TIME_LIMIT_POOLS: tuple[int, ...] = (
    # Round 168（D10）：补入官方复刻池 411/412/413/511/513（65535 HeroRecruitGeneralPool
    # 行 411 争锋集结1、412 四海月明、413 机算无遗、511 争锋集结2、513 照夜明玉；type=4），
    # 与既有 512 决胜千里 一样作为限时/复刻池列在招募页左侧列表可直接抽卡。
    5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19,
    411, 412, 413, 414, 511, 512, 513, 600,
)
SEASON_POOLS: dict[int, int] = {201: 10201, 202: 10202, 203: 10203}
#: Round 141（D18b）：官方「传奇英杰」招募池 = **500**（type=8 HRPT_YingJieRecruit）。
#: 官方行来自 `pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin`（330 行）：
#:   {1:500, 2:8, 8:{3:1,4:5,5:2055}, 11:1000, 12:'传奇英杰',
#:    13:'每次普通招募获得10点技能点，并赠送随机英雄或技能', 15:4997, 16:26, 18:10,
#:    19:'ui_n_menuhero', 20:'legend', 28:3, 36:200, 38:1, 40:99999, 50:1026}
#: story-1004 的 replace 表（115 行）没有该行 → Round 98/99 曾自建 700 行（name=英杰招募、
#: field16=52）；R141 起 `analysis/r141_patch_pool500_yingjie.py` 把官方 500 行原样并入
#: `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（删除 700 行），随 1379 热更下发。
#: 官方 500 行本身无 f39 保底文本；抽取概率/保底/优先顺序仍为本服自建：
#: 单抽 1 券/五连 5 券；优先招募未拥有的传奇英杰（前 20 为实机殿堂枚举顺序，其余按官方
#: 表序补齐），获得英雄并激活 isCollectorHero（英杰状态）+10 自由属性点；已全拥有时转信物。
YINGJIE_POOL_ID = 500
YINGJIE_TICKET_ITEM = 2055
YINGJIE_HERO_IDS: tuple[int, ...] = (
    15, 154, 22, 23, 27, 13, 14, 40, 12, 10, 30, 3, 28, 26, 6, 1, 31, 9, 4, 2,
    # 官方 57 名传奇英杰 = HeroRecruitGeneralConfig_replace(65535) 中「传奇英杰」57 行
    # （heroId 1-56 + 154 陆逊）；下表前 20 为传奇殿堂实机枚举顺序（r1131/r1137-r1141），
    # 其余 37 名按官方表序追加（自建优先顺序）。
    5, 7, 8, 11, 16, 17, 18, 19, 20, 21, 24, 25, 29, 32, 33, 34, 35, 36, 37, 38,
    39, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56,
)  # 57 名官方传奇英杰；前 20 为实机枚举优先顺序
#: 赛季卡包（问鼎/割据/群雄）配置：RecruitPoolPackageConfig 10201-10203 ↔ 卡池
#: 201-203；rewardType 对应 GameSeasonPlayerRewardType：1=问鼎(Gold_Master)、
#: 2=割据(Gold_Officer)、4=群雄(Silver_1_Master)。freeTimes/totalCount 取自
#: SeasonCardPoolControl（问鼎 5/20，割据 4/20，群雄 3/10）。
SEASON_POOL_CFG: dict[int, dict[str, Any]] = {
    201: {"packageId": 10201, "rewardType": 1, "name": "问鼎卡包", "rewardLevel": 1, "freeTimes": 5, "totalCount": 20},
    202: {"packageId": 10202, "rewardType": 2, "name": "割据卡包", "rewardLevel": 4, "freeTimes": 4, "totalCount": 20},
    203: {"packageId": 10203, "rewardType": 4, "name": "群雄卡包", "rewardLevel": 10, "freeTimes": 3, "totalCount": 10},
}
#: 荣耀之路阶段（官方抓包 recruitSeason.seasonProcess = 8）
SEASON_PROCESS_STAGE = 8
#: recruitPackageInfo.onShelfTime / expireTime 与 recruitSeason.seasonPoolEndTime
#: 均按毫秒（官方 552_004：seasonPoolEndTime=1798381013428）。
SEASON_PACKAGE_TTL_SECONDS = 86400 * 30
#: 招募界面展示的卡池：限时/活动卡池 + 赛季卡包（问鼎/割据/群雄）。
#: 按用户要求隐藏普通卡池（1 精锐招募、2 传奇现世、3 启程之光、4 英雄祈愿）。
DISPLAY_POOL_IDS: tuple[int, ...] = (
    TIME_LIMIT_POOLS + tuple(SEASON_POOLS.keys()) + (YINGJIE_POOL_ID,)
)
DEFAULT_DISPLAY_POOL = 600  # 万里江山（活动）

POOL_GROUP: dict[int, int] = {
    1: 1001, 2: 1002, 3: 1003, 4: 1017,
    5: 1005, 6: 1006, 7: 1007, 8: 1008, 9: 1009, 10: 1010, 11: 1014,
    12: 1011, 13: 1012, 15: 1027, 16: 1027, 17: 1007, 18: 1006, 19: 1012,
    # Round 168：复刻池分组=官方行 f50（=1000+f16 featured 英雄）；411/412/413/511/513
    # 与 512 同口径。412 的 1037 与心愿池 549 同组（同一 featured 英雄 37），仅共享奖励组，不冲突。
    411: 1036, 412: 1037, 413: 1038, 414: 1039, 511: 1041, 512: 1044, 513: 1042, 600: 1052,
    201: 1019, 202: 1020, 203: 1021,
    500: 1026,  # 官方传奇英杰池（f16=26 → 赵云；group 仅服务端预览/抽卡用）
}
POOL_NAMES: dict[int, str] = {
    1: "精锐招募", 2: "传奇现世", 3: "启程之光", 4: "英雄祈愿",
    5: "霸王降世", 6: "乱世枭雄", 7: "千机绝妙", 8: "军神英姿", 9: "兵扫六合",
    10: "不屈雄心", 11: "东洲龙影", 12: "神机妙策", 13: "征云武书",
    15: "潜龙出渊", 16: "潜龙出渊", 17: "玲珑红颜", 18: "九州元功",
    19: "新人特选", 411: "争锋集结1", 412: "四海月明", 413: "机算无遗",
    414: "雄绝千军", 511: "争锋集结2", 512: "决胜千里", 513: "照夜明玉", 600: "万里江山",
    201: "问鼎卡包", 202: "割据卡包", 203: "群雄卡包",
    500: "传奇英杰",  # 官方行 name（65535 replace 表 row 500）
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
    411: {"coin": 15, "single": 198, "five": 928},
    412: {"coin": 15, "single": 198, "five": 928},
    413: {"coin": 15, "single": 198, "five": 928},
    414: {"coin": 15, "single": 198, "five": 928},
    511: {"coin": 15, "single": 198, "five": 928},
    512: {"coin": 15, "single": 198, "five": 928},
    513: {"coin": 15, "single": 198, "five": 928},
    600: {"item": 39002, "single": 1, "five": 5},
    201: {"coin": 15, "single": 398, "five": 2000},
    202: {"coin": 15, "single": 398, "five": 2000},
    203: {"coin": 15, "single": 398, "five": 2000},
    500: {"item": 2055, "single": 1, "five": 5},  # 官方 f8 {3:1,4:5,5:2055}
}
DEFAULT_COST_RULE: dict[str, int] = {"coin": 15, "single": 198, "five": 928}

# ---- Round 144（D10）：26 个官方心愿池（story-1004 HeroRecruitGeneralPool 行 319..549）----
# 官方行/WishRecruitControlConfig/WishSelectPoolConfig/奖励包来自 server/wish_recruit.json
# （analysis/r144_build_wish_config.py 由 story-1004 原表生成，非自建池行）。
# 池角色/名称/价格/排序/wishConfigIdx/wishBgId 取官方；featured/抽取概率/保底推进为自建 ⚠️。
WISH_POOL_IDS: tuple[int, ...] = tuple(wish_recruit.WISH_POOL_IDS)
for _wpid in WISH_POOL_IDS:
    _wp = wish_recruit.pool_cfg(_wpid)
    POOL_NAMES.setdefault(_wpid, str(_wp.get("name", "") or f"心愿池{_wpid}"))
    POOL_COST_CFG.setdefault(_wpid, dict(_wp.get("cost") or {}))
    POOL_GROUP.setdefault(_wpid, 1000 + int(wish_recruit.default_featured_hero(_wpid)))
    POOL_SKILL_POINTS.setdefault(_wpid, int(_wp.get("gainSkillPoints", 10) or 10))
# 心愿池加入招募页展示列表（与限时/活动池、赛季卡包、传奇英杰并列；客户端按 f15 sort 排序）
# Round 169（D10 连续招募实机）：连续招募按钮/弹窗仅在 HRPT_Base 池（pool 1 精锐招募）出现
# （Menu_HeroLotteryMain_UGUI.InitBtnUI：m_BtnContinuous:SetVisible(lotterType ~= HRPT_Base)
# 经实机反证：精锐招募看板显示「连续招募」，复刻/限时池(type=4)不显示）。1/2 属普通卡池，
# 按用户此前要求默认隐藏；实机验收时用环境变量 CFDG_RECRUIT_SHOW_BASE_POOLS=1 临时把 1/2
# 加入 1288 展示（诊断直通），默认展示列表与 R168 完全一致。
BASE_POOL_DIAGNOSTIC: bool = os.environ.get("CFDG_RECRUIT_SHOW_BASE_POOLS", "").strip() == "1"
BASE_POOLS_DIAG: tuple[int, ...] = (1, 2) if BASE_POOL_DIAGNOSTIC else ()
DISPLAY_POOL_IDS: tuple[int, ...] = (
    BASE_POOLS_DIAG + TIME_LIMIT_POOLS + tuple(SEASON_POOLS.keys()) + (YINGJIE_POOL_ID,) + WISH_POOL_IDS
)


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


def _affordable_count(p: Any, pool_id: int, want: int) -> int:
    """Round 134（D10 连续招募）：按当前余额计算最多可抽次数（0..want）。

    官方招募页「连续招募」说明：“铜币不足自动停止招募”（D10 行）；客户端
    `Menu_HeroLotteryMain_UGUI` L2646 `CheckLotteryCnt(HRT_Continue)` →
    `PopupBox_HeroLotteryContinuous`。服务端按同一计费 `pool_cost(pool_id, n)`
    （5 连价 + 单抽价）从 want 递减找到可全额支付的次数。
    """
    want = max(0, min(MAX_RECRUIT_COUNT, int(want)))
    rule = pool_cost_rule(pool_id)
    if "coin" in rule:
        bal = int((getattr(p, "coins", None) or {}).get(str(int(rule["coin"])), 0) or 0)
    elif "resource" in rule:
        res = (getattr(p, "resources", None) or {}).get(str(int(rule["resource"]))) or {}
        bal = int(float(res.get("stock", 0.0) or 0.0))
    elif "item" in rule:
        bal = int(player_data.item_count(p, int(rule["item"])))
    else:
        return want
    n = want
    while n > 0 and pool_cost(pool_id, n) > bal:
        n -= 1
    return n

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
#: Round 169（D10 连续招募实机）：官方连续招募弹窗 PopupBox_HeroLotteryContinuous 的
#: maxNum = min(上限, GetCostMaxCount(铜币/单价))；pool 1 铜币 374,354 时弹窗默认拉满
#: **748 次 / 374,000 铜币**（r2619）。旧值 30 会把官方滑块请求截断 → 提高上限以覆盖
#: 正常余额范围（官方上限常量疑似 33267/9999 级；此处取 9999，仍远小于异常请求）。
MAX_RECRUIT_COUNT = 9999
# Round 138（池 19「新人特选」官方 f39 规则）：奖池“在50抽内，必赠以下特选英雄中的一个：孙尚香、李广、
# 廉颇、项楚、汉尼拔”“总计可抽取50次，抽取50次后卡池将自动隐藏”。服务端以池独立累计 totalRecruitCnt 计：
# 第 50 抽必赠 5 选 1 特选英雄卡（未拥有优先→新英雄；已有→信物），达到 50 抽后拒绝再抽（RECRUIT_LIMIT）。
# Round 139（官方 f39“每5次招募必得传奇英雄”）：池 600 万里江山、15/16 潜龙出渊。服务端按池 pityOrange 逐抽计数，
# 每满 5 抽必得 5★（传奇）英雄卡（未拥有优先；全部已拥有→信物）；不受本批是否已出其它英雄影响，抽到后计数重置。
# Round 140：以上保底改为由规则表派生；并新增池 19「10次必赠史诗或传奇」的每 10 抽保底池集合。
NEWBIE_SPECIAL_POOL_ID = next(
    (int(_pk) for _pk, _pv in POOL_RULES.items() if _pv.get("fifty_pity_special")), 19
)
NEWBIE_SPECIAL_MAX_PULLS = int(
    POOL_RULES.get(str(NEWBIE_SPECIAL_POOL_ID), {}).get("max_pulls", 50) or 50
)
NEWBIE_SPECIAL_HERO_IDS: tuple[int, ...] = tuple(
    int(x) for x in POOL_RULES.get(str(NEWBIE_SPECIAL_POOL_ID), {}).get("special_hero_ids", ())
) or (40, 48, 58, 7, 23)  # 孙尚香/李广/廉颇/项楚/汉尼拔
FIVE_PITY_LEGEND_POOLS: tuple[int, ...] = tuple(
    sorted(int(_pk) for _pk, _pv in POOL_RULES.items() if _pv.get("five_pity_legend"))
) or (600, 15, 16)
TEN_PITY_EPIC_POOLS: tuple[int, ...] = tuple(
    sorted(int(_pk) for _pk, _pv in POOL_RULES.items() if _pv.get("ten_pity_epic_or_legend"))
)
# 规则表已列出的池（600/15/16/19）：只按其官方 f39 规则执行，不再叠加通用 5 抽/10 连自建保底。
RULE_POOL_IDS: tuple[int, ...] = tuple(sorted(int(_pk) for _pk in POOL_RULES))


def _featured_hero(pool_id: int) -> int:
    """Featured hero of a pool = group - 1000 (group->reward->item 1000+heroId)."""
    if wish_recruit.is_wish_pool(pool_id):
        # 自建：心愿池未选心愿时取首个官方候选英雄；实际心愿保底走 _wish_draw_batch 的所选目标。
        return wish_recruit.default_featured_hero(pool_id)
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


def compose_hero(p: Any, hero_id: int) -> tuple[bool, str, dict[str, Any]]:
    """ComposeHero 244: 使用英雄卡道具解锁英雄（或已拥有时转信物）。

    Round 127（D13）：英雄卡 type=72（基础 1000+heroId / 传奇英杰 80000+heroId /
    活动 9xxxx，见 ``server/hero_items.json``）。道具说明（ItemConfData）：
    「获得后，将解锁英雄X。如果已经解锁，将获得X信物。」
    服务端按实际持有的卡道具扣 1 张：未拥有 → ensure_hero 加英雄；
    已拥有 → 加对应信物(19000+heroId)×1。无卡道具 → HERO_CARD_NOT_ENOUGH。
    """
    hero_id = int(hero_id)
    cards = list(player_data.HERO_CARD_ITEMS.get(hero_id) or [])
    owned = [
        (player_data.item_count(p, cid), cid)
        for cid in cards
        if player_data.item_count(p, cid) > 0
    ]
    if not owned:
        return False, "HERO_CARD_NOT_ENOUGH", {"heroId": hero_id}
    owned.sort(key=lambda x: (-x[0], x[1]))
    card_id = owned[0][1]
    player_data.add_item(p, card_id, -1)
    if any(int(h.get("id", 0)) == hero_id for h in p.heroes):
        sacred_id = player_data.HERO_SACRED_ITEM.get(hero_id)
        if sacred_id is not None:
            player_data.add_item(p, sacred_id, 1)
            return True, "", {
                "heroId": hero_id,
                "card": card_id,
                "result": "sacred",
                "item": int(sacred_id),
            }
        return True, "", {"heroId": hero_id, "card": card_id, "result": "duplicate"}
    ensure_hero(p, hero_id)
    return True, "", {"heroId": hero_id, "card": card_id, "result": "hero"}


def _owned_hero_ids(p: Any) -> list[int]:
    ids = [int(h.get("id", 0)) for h in p.heroes if int(h.get("id", 0)) > 0]
    return ids or [14]


def _owned_skill_ids(p: Any) -> list[int]:
    ids = [int(sk.get("id", 0)) for sk in p.skills if int(sk.get("id", 0)) > 0]
    return ids or [200016]


def _activate_collector(p: Any, hero_id: int) -> bool:
    """激活英雄的传奇英杰状态（isCollectorHero）并发放英杰秘宝的自由属性点 +10。

    首次激活返回 True。客户端传奇殿堂卡片读 proto_Hero.isCollectorHero(34) 决定
    “英杰状态未激活/已激活”；attribute +10 对应英杰秘宝宝石“自由分配属性点 +10”。
    其余秘宝加成（伤害/治疗 +3%、受伤 -1%）未接入战斗公式（见文档残留）。
    """
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None or hero.get("is_collector_hero"):
        return False
    hero["is_collector_hero"] = True
    hero["attr_point"] = int(hero.get("attr_point", 0) or 0) + 10
    return True


def _draw_yingjie(p: Any) -> list[tuple[int, int]]:
    """英杰招募池（自建规则）：优先招募尚未拥有的传奇英杰（按 YINGJIE_HERO_IDS 顺序），
    获得英雄并激活其英杰状态；若已全部拥有则选首位并转为对应信物（19000+heroId）同时激活。"""
    owned = {int(h.get("id", 0)) for h in p.heroes}
    target = next((hid for hid in YINGJIE_HERO_IDS if hid not in owned), YINGJIE_HERO_IDS[0])
    was_owned = target in owned
    card = _apply_hero_card(p, target)  # 未拥有→新英雄卡(1000+heroId)；已拥有→信物
    if not was_owned:
        hero = next((h for h in p.heroes if int(h.get("id", 0)) == target), None)
        if hero is not None:
            hero["star_level"] = max(5, int(hero.get("star_level", 1) or 1))
    _activate_collector(p, target)
    return [card]


def _draw_one(p: Any, pool_id: int, rng: random.Random) -> list[tuple[int, int]]:
    pool_id = int(pool_id)
    if pool_id == YINGJIE_POOL_ID:
        return _draw_yingjie(p)
    if wish_recruit.is_wish_pool(pool_id):
        return _draw_wish_one(p, pool_id, rng)
    if pool_id in MISSING_GROUP_POOL_IDS:
        return _draw_pool_specific(p, pool_id, rng)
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


def _wish_candidate_pull(p: Any, cand: dict[str, Any]) -> list[tuple[int, int]]:
    """把官方候选元数据（WishSelect rewardId 2000xxx/2020xxx）映射为实际发放项。"""
    if str(cand.get("kind", "")) == "hero":
        return [_apply_hero_card(p, int(cand.get("targetId", 0) or 0))]
    return [(int(cand.get("itemId", 0) or 0), 1)]


def _draw_wish_one(p: Any, pool_id: int, rng: random.Random) -> list[tuple[int, int]]:
    """心愿池普通抽取（自建 ⚠️）：从该池官方 WishSelect 候选并集等概率抽取。

    英雄候选 → 英雄卡（已拥有转 19000+heroId 信物）；技能候选 → 技能道具（20000+skillId）。
    官方逐抽概率/权重未读取（AOEPBIN/未定位概率表），此处为自建，官方对照 ⚠️。
    """
    cands = wish_recruit.candidates_for_pool(pool_id)
    if not cands:
        return [_apply_hero_card(p, 1)]
    return _wish_candidate_pull(p, rng.choice(cands))


def _pull_has_candidate(items: list[int], cand: dict[str, Any]) -> bool:
    """判断本次抽取结果是否命中许愿目标（新英雄卡/已拥有转信物/技能道具）。"""
    if not cand:
        return False
    if str(cand.get("kind", "")) == "hero":
        hid = int(cand.get("targetId", 0) or 0)
        return (1000 + hid) in items or (19000 + hid) in items
    return int(cand.get("itemId", 0) or 0) in items


def _wish_draw_batch(
    p: Any, rec: dict[str, Any], pool_id: int, count: int, rng: random.Random
) -> dict[str, Any]:
    """心愿池抽卡（Round 144，D10）：逐抽推进心愿积分/保底/完成状态并生成 pulls。

    官方 f39 规则（319 示例）：“每招募一次积攒 1 点心愿积分，一次高级招募视作 5 点积分；
    当积分达到 <guaranteedCount> 后，下抽必得许愿英雄；未招募到许愿英雄前可随时切换；
    提前招募到同样视为许愿完成；完成后仍可继续招募，但不会再增加心愿积分。”
    - beforeGua：当前心愿积分（每抽 +1，封顶 guaranteed）；guaranteed：官方 guaranteedCount 阈值；
    - 抽前若某未完成心愿位 beforeGua >= guaranteed → 本抽强制给该位许愿目标（按 slotId 升序，
      一抽最多触发一个保底位）；否则正常从候选并集抽取；
    - 本抽结果命中任一未完成心愿位的许愿目标（保底或提前抽到）→ isFinishWish=True、
      intoCount+1、finishWishReward=该位 rewardId（自建语义 ⚠️）；
    - 本抽结束后所有仍未完成且已选心愿的槽位 beforeGua+1（封顶 guaranteed）；
    - 未选心愿（rewardId=0）的槽位不累计积分、不触发保底；完成后不再增加积分。
    自建规则（概率/候选权重/保底推进/intoCount 语义）如实标注，官方对照 ⚠️。
    """
    ws = wish_recruit.get_wish_state(rec, pool_id, create=True)
    cfg = wish_recruit.wish_cfg(pool_id) or {}
    slot_ids = sorted(int(s.get("slotId", 0) or 0) for s in (cfg.get("slots") or []))
    pulls: list[list[tuple[int, int]]] = []
    guaranteed_hits: list[int] = []
    finished: list[int] = []
    for _i in range(int(count)):
        force_sid: int | None = None
        for sid in slot_ids:
            ss = ws["slots"].get(str(sid)) or {}
            cap = int(ss.get("guaranteed", 0) or 0)
            if (
                int(ss.get("rewardId", 0) or 0) > 0
                and not bool(ss.get("isFinishWish"))
                and cap > 0
                and int(ss.get("beforeGua", 0) or 0) >= cap
            ):
                force_sid = sid
                break
        if force_sid is not None:
            ss = ws["slots"][str(force_sid)]
            cand = wish_recruit.candidate(int(ss.get("rewardId", 0) or 0))
            pull = _wish_candidate_pull(p, cand) if cand else _draw_wish_one(p, pool_id, rng)
            guaranteed_hits.append(force_sid)
        else:
            pull = _draw_wish_one(p, pool_id, rng)
        pulls.append(pull)
        items = [int(iid) for iid, _n in pull]
        hit: list[int] = []
        for sid in slot_ids:
            ss = ws["slots"].get(str(sid)) or {}
            if int(ss.get("rewardId", 0) or 0) <= 0 or bool(ss.get("isFinishWish")):
                continue
            cand = wish_recruit.candidate(int(ss.get("rewardId", 0) or 0))
            if cand and _pull_has_candidate(items, cand):
                hit.append(sid)
        for sid in hit:
            ss = ws["slots"][str(sid)]
            ss["isFinishWish"] = True
            ss["finishWishReward"] = int(ss.get("rewardId", 0) or 0)
            ss["intoCount"] = int(ss.get("intoCount", 0) or 0) + 1
            finished.append(sid)
            # Round 146：赛季心愿池（351/361/367/373/385）完成记录（每赛季 2 英雄/每英雄所有赛季 1 次）
            wish_recruit.mark_wish_finished(rec, pool_id, int(ss.get("finishWishReward", 0) or 0))
        for sid in slot_ids:
            ss = ws["slots"].get(str(sid)) or {}
            if int(ss.get("rewardId", 0) or 0) <= 0 or bool(ss.get("isFinishWish")):
                continue
            cap = int(ss.get("guaranteed", 0) or 0)
            cur = int(ss.get("beforeGua", 0) or 0) + 1
            if cap > 0:
                cur = min(cur, cap)
            ss["beforeGua"] = cur
    rec["wishState"] = rec.get("wishState") if isinstance(rec.get("wishState"), dict) else {}
    rec["wishState"][str(int(pool_id))] = ws
    # 552 field43 wishPoolRewardIdSet = finishWishReward 汇总（官方 552 样本语义）
    rec["wishPoolRewardIdSet"] = wish_recruit.wish_reward_id_set(rec)
    return {
        "pulls": pulls,
        "guaranteed": guaranteed_hits,
        "finished": finished,
        "slots": wish_recruit.describe_state(rec, pool_id),
    }


def _draw_pool_specific(p: Any, pool_id: int, rng: random.Random) -> list[tuple[int, int]]:
    """Draw for pools without a HeroRecruitTotalPool group (D8c).

    抽取集合与 ``pool_preview_reward_ids(pool_id)`` **完全一致**：
    - 10%：该池 featured 英雄（与其它池一致；10 连保底也必得 featured）；
    - 其余：从池内奖励包（AdvancedHeroRecruitPool 的 10 英雄 + 技能，按配置权重）中
      加权抽取：英雄奖励包 → 英雄卡（已拥有转信物 19000+heroId）；技能奖励包
      2020nnn → 技能道具 2000n（即该奖励包本身发放的道具）。
    """
    featured = _featured_hero(pool_id)
    if rng.random() < 0.10:
        return [_apply_hero_card(p, featured)]
    featured_reward = 2000000 + featured
    reward_ids = [
        rid for rid in pool_preview_reward_ids(pool_id) if rid != featured_reward
    ]
    if not reward_ids:
        return [_apply_hero_card(p, featured)]
    weights = [max(1, int(ADVANCED_POOL_REWARD_WEIGHTS.get(rid, 1))) for rid in reward_ids]
    rid = int(rng.choices(reward_ids, weights=weights, k=1)[0])
    if rid >= 2020000:  # 技能奖励包 2020nnn -> 道具 2000n（reward 2020005 -> item 20005）
        return [(20000 + (rid - 2020000), 1)]
    return [_apply_hero_card(p, rid - 2000000)]


def _pool_hero_ids(pool_id: int) -> tuple[int, ...]:
    """该池预览中出现的英雄 ID（用于 5 连保底优先从池内英雄中选未拥有者）。"""
    out: list[int] = []
    for rid in pool_preview_reward_ids(pool_id):
        rid = int(rid)
        if 2000000 <= rid < 2020000:
            hero_id = rid - 2000000
            if hero_id not in out:
                out.append(hero_id)
    return tuple(out)


def _ensure_card(p: Any, preferred: int, allowed: tuple[int, ...] = ()) -> list[tuple[int, int]]:
    """Guarantee a hero card: prefer the featured hero, else any unowned one."""
    order: list[int] = []
    for hero_id in (int(preferred),) + tuple(int(x) for x in allowed) + RECRUIT_HERO_IDS:
        if hero_id not in order:
            order.append(hero_id)
    for hero_id in order:
        if not any(int(h.get("id", 0)) == int(hero_id) for h in p.heroes):
            return [_apply_hero_card(p, int(hero_id))]
    return [_apply_hero_card(p, int(preferred))]


def _is_card(item_id: int) -> bool:
    return 1000 <= int(item_id) <= 1999


# ---- Round 107（E4b）招募自动分解（492 field4/5 → 493 autoCost/decomposeNum）----
#: 每张技能卡自动分解的货币消耗（官方 MiscConf.heroConf：
#: field10 heroRecruitAutoCopperCost=50、field11 heroRecruitAutoSilverCost=5）。
AUTO_DECOMPOSE_COPPER_COST = player_data.SACRED_RESOLVE_COST_COPPER  # 50 铜币
AUTO_DECOMPOSE_SILVER_COST = player_data.SACRED_RESOLVE_COST_SILVER  # 5 帝国币
# 自动分解技能点：5*2^(q-1)（q2=10/q3=20；帝国币分解 ×2）——与 E4a 信物兑换同表
# （player_data.sacred_skill_point_value）；官方 SacredObjectTransferSkillPointConfData 为
# AOEPBIN，此为本服已还原的自建值。


def parse_auto_decompose(fields: dict[int, list[Any]]) -> dict[int, int]:
    """解析 492 的自动分解设置（field4 ifAutomaticDecomposition + field5 列表）。

    field5 = repeated RecruitHeroAutomaticDecomposition{1: quality, 2: coinType}。
    返回 {quality: coinType}；field4 为假或列表为空时返回 {}（不自动分解）。
    """
    if not proto.first_varint(fields, 4, 0):
        return {}
    out: dict[int, int] = {}
    for raw in fields.get(5, []) or []:
        if not isinstance(raw, (bytes, bytearray)):
            continue
        msg = proto.as_dict(bytes(raw))
        quality = int(proto.first_varint(msg, 1, 0) or 0)
        coin_type = int(proto.first_varint(msg, 2, 0) or 0)
        if quality > 0 and coin_type in (player_data.COIN_COPPER, player_data.COIN_SILVER):
            out[quality] = coin_type
    return out


def apply_auto_decompose(
    p: Any, pulls: list[list[tuple[int, int]]], auto_map: dict[int, int]
) -> dict[str, Any]:
    """把一次招募所得入包，并按 auto_map 处理技能卡自动分解（E4b）。

    规则（自建，见模块文档/证据）：
    - 英雄卡（1000+heroId）已由 `_apply_hero_card` 入英雄/转信物，不重复入包；
    - 其它道具（英雄信物 19000+、技能信物 22000+、技能卡 2000n 等）入包；
    - 技能卡（ItemConfData type=70）品质在 auto_map 中且货币足够 → 自动分解：
      每张扣 50 铜币 或 5 帝国币，得 5*2^(q-1) 技能点（帝国币 ×2），卡片不入包；
    - 货币不足则本张不分解、按普通技能卡入包（不扣费、不给技能点）。
    返回 {"cost": {coinType: total}, "decompose_num": n, "gain": 技能点, "decomposed": [itemId...]}。
    """
    stats: dict[str, Any] = {"cost": {}, "decompose_num": 0, "gain": 0, "decomposed": []}
    for pull in pulls:
        for raw_iid, raw_num in pull:
            iid = int(raw_iid)
            num = int(raw_num)
            quality = hero_collect_data.SKILL_ITEM_QUALITY.get(iid)
            coin_type = auto_map.get(quality) if quality is not None else None
            if coin_type is None:
                if not _is_card(iid):
                    player_data.add_item(p, iid, num)
                continue
            for _ in range(max(0, num)):
                if coin_type == player_data.COIN_COPPER:
                    per_cost = AUTO_DECOMPOSE_COPPER_COST
                    paid = player_data._spend_copper(p, per_cost)
                else:
                    per_cost = AUTO_DECOMPOSE_SILVER_COST
                    key = str(player_data.COIN_SILVER)
                    bal = int(p.coins.get(key, 0) or 0)
                    paid = bal >= per_cost
                    if paid:
                        p.coins[key] = bal - per_cost
                if not paid:
                    player_data.add_item(p, iid, 1)
                    continue
                per_gain = player_data.sacred_skill_point_value(int(quality), int(coin_type))
                stats["cost"][int(coin_type)] = stats["cost"].get(int(coin_type), 0) + per_cost
                stats["decompose_num"] += 1
                stats["gain"] += per_gain
                stats["decomposed"].append(iid)
    if stats["gain"]:
        p.skill_points = int(p.skill_points) + int(stats["gain"])
    return stats


# ---- Round 131（D10）：招募自动进阶（492 field9/10 → 493 field12 levelUpStageInfo）----
# 客户端「自动分解」下拉的「自动进阶 ⓘ」原文（实机 r1964）：
#   1. 同时勾选自动进阶与自动分解时，招募结果优先判断自动进阶，后判断自动分解。
#   2. 若招募结果在进阶时遇到需要两个信物的升阶要求，会消耗背包中可用的一个信物进行进阶。
#   3. 自动进阶对连续招募不生效。
# 道具说明（ItemConfData/TextClient）：技能卡 20000+(skillId%100000)「获得后，将解锁技能X。如果已经解锁，
# 将获得X信物。」；信物 22000+(skillId%100000)「可以用于进阶技能X提升技能的效果。也可以用于转换技能点。」
# 升阶需求沿用 1026：SKILL_STAGE_SACRED_COST{2:1,3:1,4:2,5:2}。自动进阶把抽到的技能卡/信物按 1 个信物等价
# 计入本次升阶需求，不足部分（仅需求=2 时 1 个）从背包信物补足；成功则技能 stage+1 并记录 skill_cost_sacred。
AUTO_STAGE_QUALITY_BLUE = 3   # isBlueAutoStageUp → 三星技能（Q3）
AUTO_STAGE_QUALITY_PURPLE = 4  # isPurpleAutoStageUp → 四星技能（Q4）


def _item_skill_id(iid: int) -> int | None:
    """技能卡/信物 → 技能 id。20034→200034（持久战卡）、22034→200034（持久战信物）。"""
    iid = int(iid)
    if 20000 < iid < 20100 and iid in hero_collect_data.SKILL_ITEM_QUALITY:
        return 200000 + (iid - 20000)
    if 22000 < iid < 22100:
        card = 20000 + (iid - 22000)
        if card in hero_collect_data.SKILL_ITEM_QUALITY:
            return 200000 + (iid - 22000)
    return None


def apply_auto_stage_up(
    p: Any,
    pulls: list[list[tuple[int, int]]],
    blue: bool,
    purple: bool,
    is_continue: bool,
) -> dict[str, Any]:
    """招募自动进阶：返回 remaining（未被进阶消耗的抽卡结果，供自动分解/入包）与 stage_up/info。"""
    stats: dict[str, Any] = {
        "stage_up": [],
        "info": [],
        "remaining": [[(int(i), int(n)) for i, n in pull] for pull in pulls],
    }
    if is_continue or not (blue or purple):
        return stats
    consumed: dict[tuple[int, int], int] = {}
    for idx, pull in enumerate(pulls):
        counts: dict[int, int] = {}
        for iid, num in pull:
            counts[int(iid)] = counts.get(int(iid), 0) + int(num)
        groups: dict[int, dict[str, Any]] = {}
        for iid, num in counts.items():
            sid = _item_skill_id(iid)
            if sid is None:
                continue
            sk = next((s for s in p.skills if int(s.get("id", 0)) == int(sid)), None)
            if sk is None or int(sk.get("stage", 1) or 1) >= player_data.SKILL_STAGE_MAX:
                continue
            q = hero_collect_data.SKILL_ITEM_QUALITY.get(20000 + (sid % 100000))
            if q == AUTO_STAGE_QUALITY_BLUE and not blue:
                continue
            if q == AUTO_STAGE_QUALITY_PURPLE and not purple:
                continue
            if q not in (AUTO_STAGE_QUALITY_BLUE, AUTO_STAGE_QUALITY_PURPLE):
                continue
            g = groups.setdefault(int(sid), {"sk": sk, "items": {}})
            g["items"][iid] = g["items"].get(iid, 0) + int(num)
        for sid in sorted(groups):
            g = groups[sid]
            sk = g["sk"]
            cur = int(sk.get("stage", 1) or 1)
            if cur >= player_data.SKILL_STAGE_MAX:
                continue
            need = int(player_data.SKILL_STAGE_SACRED_COST.get(cur + 1, 1))
            sacred = player_data.skill_sacred_item(int(sid))
            pulled = sum(int(n) for n in g["items"].values())
            bag = int(player_data.item_count(p, sacred))
            if pulled + bag < need:
                continue
            use_pulled = min(pulled, need)
            use_bag = need - use_pulled
            left = use_pulled
            for iid in sorted(g["items"]):
                if left <= 0:
                    break
                take = min(int(g["items"][iid]), left)
                if take > 0:
                    consumed[(idx, iid)] = consumed.get((idx, iid), 0) + take
                    left -= take
            if use_bag > 0:
                player_data.add_item(p, sacred, -use_bag)
            # 与 1026 同口径记录升阶消耗信物（1346 技能重置返还用）
            book = p.skill_cost_sacred.get(str(int(sid)))
            if not isinstance(book, dict):
                book = {}
                p.skill_cost_sacred[str(int(sid))] = book
            book[str(int(sacred))] = int(book.get(str(int(sacred)), 0) or 0) + int(need)
            sk["stage"] = cur + 1
            hero_id = next(
                (
                    int(h.get("id", 0))
                    for h in p.heroes
                    if int(sid) in [int(x) for x in (h.get("skills") or [])]
                ),
                0,
            )
            stats["stage_up"].append(
                {
                    "skillId": int(sid),
                    "from": cur,
                    "to": cur + 1,
                    "need": need,
                    "usedFromPull": use_pulled,
                    "usedFromBag": use_bag,
                    "item": int(sacred),
                }
            )
            stats["info"].append(
                {
                    "skillId": int(sid),
                    "heroId": int(hero_id),
                    "stageLevel": cur + 1,
                    "rewardId": 0,
                    "stageCurLevel": cur,
                    "index": idx,
                }
            )
    if consumed:
        remaining: list[list[tuple[int, int]]] = []
        for idx, pull in enumerate(pulls):
            row: list[tuple[int, int]] = []
            for iid, num in pull:
                n = int(num) - consumed.get((idx, int(iid)), 0)
                if n > 0:
                    row.append((int(iid), n))
            remaining.append(row)
        stats["remaining"] = remaining
    return stats


def recruit_hero(p: Any, fields: dict[int, list[Any]]) -> dict[str, Any]:
    """Handle RecruitHero_C2S (492).  Returns info dict for logging/response."""
    pool_id = proto.first_varint(fields, 1, 0) or 1
    recruit_type = proto.first_varint(fields, 2, 0)
    continue_num = proto.first_varint(fields, 6, 0)
    pay_mode = proto.first_varint(fields, 8, 0)
    is_free = bool(proto.first_varint(fields, 7, 0))
    auto_map = parse_auto_decompose(fields)
    auto_stage_blue = bool(proto.first_varint(fields, 9, 0))
    auto_stage_purple = bool(proto.first_varint(fields, 10, 0))
    # 自动进阶对连续招募不生效（rule 3）：连续招募 = recruitType 4/6 或 continueRecruitNum>1
    is_continue_recruit = int(recruit_type) in (4, 6) or int(continue_num or 0) > 1
    if recruit_type == 2:
        count = 5
    elif recruit_type == 3:
        count = 10
    elif recruit_type in (4, 6) or int(continue_num or 0) > 1:
        count = max(1, min(MAX_RECRUIT_COUNT, int(continue_num or 1)))
    else:
        count = 1
    # Round 134（D10 连续招募）：货币/道具不足时自动停止（按可全额支付的最大次数执行）；
    # 一次都抽不起时回 493 error（ITEM_NOT_ENOUGH / RESOURCE_NOT_ENOUGH / COIN_NOT_ENOUGH），不抽不扣。
    continue_requested = int(continue_num or 0) if is_continue_recruit else 0
    continue_stopped = False
    if is_continue_recruit and not is_free:
        _afford = _affordable_count(p, pool_id, count)
        if _afford < count:
            continue_stopped = True
            if _afford <= 0:
                _rule = pool_cost_rule(pool_id)
                _err = (
                    "ITEM_NOT_ENOUGH"
                    if "item" in _rule
                    else ("RESOURCE_NOT_ENOUGH" if "resource" in _rule else "COIN_NOT_ENOUGH")
                )
                return {
                    "error": _err,
                    "pool_id": int(pool_id),
                    "count": 0,
                    "body": b"",
                    "pulls": [],
                    "new_heroes": [],
                    "gained_skill_point": 0,
                    "pay_mode": int(pay_mode or 0),
                    "is_free": is_free,
                    "spent_coin": {"coin_id": 0, "amount": 0},
                    "spent_resource": {"resource_id": 0, "amount": 0},
                    "spent_item": {"item_id": 0, "amount": 0},
                    "spent_silver": 0,
                    "spent_gold": 0,
                    "gain_orange": 0,
                    "pity": 0,
                    "continue_requested": continue_requested,
                    "continue_stopped": True,
                }
            count = _afford
    # Round 138（池 19 官方 f39）：总计可抽 50 次；达到上限拒绝（RECRUIT_LIMIT 不抽不扣），超出余量按余量执行。
    _newbie_cap_stopped = False
    if int(pool_id) == NEWBIE_SPECIAL_POOL_ID:
        _cap_rec = p.hero_recruit if isinstance(p.hero_recruit, dict) else {}
        _cap_state = get_extro_states(_cap_rec).setdefault(str(int(pool_id)), _fresh_pool_state())
        _nb_before = int(_cap_state.get("totalRecruitCnt", 0) or 0)
        _nb_remain = max(0, NEWBIE_SPECIAL_MAX_PULLS - _nb_before)
        if _nb_remain <= 0:
            return {
                "error": "RECRUIT_LIMIT",
                "pool_id": int(pool_id),
                "count": 0,
                "body": b"",
                "pulls": [],
                "new_heroes": [],
                "gained_skill_point": 0,
                "pay_mode": int(pay_mode or 0),
                "is_free": is_free,
                "spent_coin": {"coin_id": 0, "amount": 0},
                "spent_resource": {"resource_id": 0, "amount": 0},
                "spent_item": {"item_id": 0, "amount": 0},
                "spent_silver": 0,
                "spent_gold": 0,
                "gain_orange": 0,
                "pity": 0,
                "continue_requested": continue_requested,
                "continue_stopped": True,
            }
        if count > _nb_remain:
            count = _nb_remain
            _newbie_cap_stopped = True
    # Round 142（官方英杰池 row 500 f36=200“今日招募次数上限：200”）：按池每日上限。
    # 达到上限：493 error RECRUIT_LIMIT，不抽不扣；本批超出余量只抽余量（daily_limit_stopped）。
    # 跨日（本地日期变化）自动归零；状态存 hero_recruit.dailyLimitCounts。
    _daily_job_stopped = False
    _daily_date = ""
    _daily_used = 0
    _daily_limit = int(DAILY_LIMITS.get(int(pool_id), 0) or 0)
    if _daily_limit > 0:
        _daily_rec = p.hero_recruit if isinstance(p.hero_recruit, dict) else {}
        _daily_date = _today_key()
        _daily_used = int(daily_limit_state(_daily_rec, pool_id, _daily_date).get("count", 0) or 0)
        _daily_remain = max(0, _daily_limit - _daily_used)
        if _daily_remain <= 0:
            return {
                "error": "RECRUIT_LIMIT",
                "pool_id": int(pool_id),
                "count": 0,
                "body": b"",
                "pulls": [],
                "new_heroes": [],
                "gained_skill_point": 0,
                "pay_mode": int(pay_mode or 0),
                "is_free": is_free,
                "spent_coin": {"coin_id": 0, "amount": 0},
                "spent_resource": {"resource_id": 0, "amount": 0},
                "spent_item": {"item_id": 0, "amount": 0},
                "spent_silver": 0,
                "spent_gold": 0,
                "gain_orange": 0,
                "pity": 0,
                "continue_requested": continue_requested,
                "continue_stopped": True,
                "daily_limit": _daily_limit,
                "daily_used": _daily_used,
                "daily_limit_stopped": True,
            }
        if count > _daily_remain:
            count = _daily_remain
            _daily_job_stopped = True
    if int(pool_id) == YINGJIE_POOL_ID:
        # 英杰招募：必须先有足够传奇英杰招募券（2055），不足则拒绝且不抽卡/不扣券。
        need = pool_cost(pool_id, count)
        have = player_data.item_count(p, YINGJIE_TICKET_ITEM)
        if have < need:
            return {
                "error": "ITEM_NOT_ENOUGH",
                "pool_id": int(pool_id),
                "count": count,
                "body": b"",
                "pulls": [],
                "new_heroes": [],
                "gained_skill_point": 0,
                "pay_mode": int(pay_mode or 0),
                "is_free": is_free,
                "spent_coin": {"coin_id": 0, "amount": 0},
                "spent_resource": {"resource_id": 0, "amount": 0},
                "spent_item": {"item_id": 0, "amount": 0},
                "spent_silver": 0,
                "spent_gold": 0,
                "gain_orange": 0,
                "pity": 0,
            }
    rng = random.Random()
    pulls: list[list[tuple[int, int]]] = []
    new_heroes: list[int] = []
    before = {int(h.get("id", 0)) for h in p.heroes}
    rec = p.hero_recruit if isinstance(p.hero_recruit, dict) else {}
    # Round 137：pityOrange 按池独立（旧档无 extroByPool 时自动迁移）
    _pity_states = get_extro_states(rec)
    _pity_state = _pity_states.setdefault(str(int(pool_id)), _fresh_pool_state())
    pity_before = int(_pity_state.get("pityOrange", 0) or 0)
    # Round 144（D10）：心愿池走心愿逐抽逻辑（积分/保底/完成），不走通用 5 抽/10 连自建保底。
    _wish_draw_info: dict[str, Any] = {}
    if wish_recruit.is_wish_pool(pool_id):
        _wish_draw_info = _wish_draw_batch(p, rec, int(pool_id), count, rng)
        pulls = _wish_draw_info["pulls"]
    else:
        for _ in range(count):
            pulls.append(_draw_one(p, pool_id, rng))

    def has_new_hero() -> bool:
        # 已拥有英雄卡会转信物，不算“出英雄”；新英雄会直接加入 p.heroes
        return any(int(h.get("id", 0)) not in before for h in p.heroes)

    # 5 抽保底（单抽累计也生效）：
    # - 池 600/15/16（官方 f39“每5次招募必得传奇英雄”，Round 139）：按池 pity 逐抽计数，每满 5 抽必得 5★ 英雄卡，
    #   不受本批是否已出其它英雄影响（抽到后计数重置）；
    # - 其余池沿用旧规则：整批未出新英雄且累计≥5 → 必得英雄卡。
    _five_legend: list[int] = []
    if int(pool_id) in FIVE_PITY_LEGEND_POOLS:
        _pity_run = int(pity_before)
        for _gi in range(count):
            _pity_run += 1
            if _pity_run >= 5:
                pulls[_gi] = _ensure_card(
                    p, _featured_hero(pool_id), allowed=_pool_hero_ids(pool_id)
                )
                _five_legend.append(_gi)
                _pity_run = 0
    elif int(pool_id) in RULE_POOL_IDS:
        # Round 140：规则表已列出的池（如池 19）只按其 f39 规则执行（10 抽史诗/传奇 + 第 50 抽特选），
        # 不再叠加通用 5 抽保底，避免“5 抽必得英雄”把官方 10 抽保底提前消耗掉。
        pass
    elif (
        not wish_recruit.is_wish_pool(pool_id)
        and not has_new_hero()
        and (pity_before + count) >= 5
    ):
        pulls[-1] = _ensure_card(
            p, _featured_hero(pool_id), allowed=_pool_hero_ids(pool_id)
        )
    # Round 140：逐池规则表——池 19（官方 UI“10次必赠史诗或传奇”）：按池累计每满 10 抽必得史诗/传奇英雄卡
    # （池内英雄均为 5★ 传奇；未拥有优先，全部已拥有→featured 信物）；替代旧“10 连必得 featured”通用保底，
    # 修复池 19 十连必给 featured 英雄 12 的自建缺陷。第 50 抽特选强制在其后覆盖末抽（不重复发放）。
    _ten_epic: list[int] = []
    if int(pool_id) in TEN_PITY_EPIC_POOLS:
        _ten_run = int(_pity_state.get("totalRecruitCnt", 0) or 0)
        for _ti in range(count):
            _ten_run += 1
            if _ten_run % 10 == 0:
                pulls[_ti] = _ensure_card(
                    p, _featured_hero(pool_id), allowed=_pool_hero_ids(pool_id)
                )
                _ten_epic.append(_ti)
    elif count >= 10 and not wish_recruit.is_wish_pool(pool_id):
        featured = _featured_hero(pool_id)
        featured_card = 1000 + featured
        if not any(featured_card in [iid for iid, _n in pull] for pull in pulls):
            # 10 连保底必须给 featured 本体：未拥有→新英雄卡；已拥有→信物 19000+heroId。
            # 之前用 _ensure_card(p, featured) 在 featured 已拥有时会改送“其它未拥有英雄”，
            # 等于 10 连 featured 保底失效（测试偶发失败暴露）。
            pulls[0] = [_apply_hero_card(p, featured)]
    # Round 138（池 19 官方 f39）：第 50 抽必赠特选英雄之一（未拥有优先；已有→信物；每池仅一次）。
    _newbie_special_hero = 0
    if int(pool_id) == NEWBIE_SPECIAL_POOL_ID:
        _nb_total_after = int(_pity_state.get("totalRecruitCnt", 0) or 0) + int(count)
        if _nb_total_after >= NEWBIE_SPECIAL_MAX_PULLS and not bool(_pity_state.get("specialGranted", False)):
            _cands = [
                h for h in NEWBIE_SPECIAL_HERO_IDS
                if not any(int(x.get("id", 0)) == h for x in p.heroes)
            ]
            _pick = _cands[0] if _cands else NEWBIE_SPECIAL_HERO_IDS[0]
            pulls[-1] = [_grant_hero_card_item(p, _pick)]
            _newbie_special_hero = int(_pick)
            _pity_state["specialGranted"] = True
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

    # E4b：招募所得入包 + 技能卡自动分解（在招募扣费之后结算，使用扣费后的余额）。
    # 注意：gained_skill 已含“卡池固定技能点”，自动分解所得在其后累加（493 field3 为总量）。
    # Round 131：自动进阶优先于自动分解（rule 1）
    stage_res = apply_auto_stage_up(
        p, pulls, auto_stage_blue, auto_stage_purple, is_continue_recruit
    )
    rewards = apply_auto_decompose(p, stage_res["remaining"], auto_map)
    auto_gain = int(rewards["gain"])
    gained_skill = int(gained_skill) + auto_gain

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
    if _daily_limit > 0:
        # Round 142：每日上限计数（跨日已由 daily_limit_state 归零）+ 对上限池同步 poolDaily 为当日计数
        _daily_used_after = int(_daily_used) + int(count)
        _set_daily_limit_count(rec, pool_id, _daily_date, _daily_used_after)
        daily_map[str(int(pool_id))] = int(_daily_used_after)
    # 赛季卡包（201-203）：记录当前卡池、已用免费次数与总次数（驱动 recruitSeason）
    season_cfg = SEASON_POOL_CFG.get(int(pool_id))
    if season_cfg is not None:
        st = _season_state(p)
        st["selected"] = True
        st["poolId"] = int(pool_id)
        st["packageId"] = int(season_cfg["packageId"])
        st["selectPools"] = [int(pool_id)]
        st["usedTotal"] = int(st.get("usedTotal", 0) or 0) + count
        if is_free:
            st["usedFree"] = int(st.get("usedFree", 0) or 0) + count
    # 免费次数仅用于 UI 展示：仅普通免费招募消耗 heroRecruit.freeRecruitCnt；
    # 赛季卡包的免费次数单独记在 recruitSeason.usedFree。
    if is_free and season_cfg is None and int(rec.get("freeRecruitCnt", 1) or 0) > 0:
        rec["freeRecruitCnt"] = int(rec.get("freeRecruitCnt", 1)) - 1

    # 保底/心愿计数（heroInfo.heroRecruit.extroInfo(26) + 1288 explicitInfo）：
    # Round 133：before*=当前累计未出橙/紫抽数，next*=距下次必得还差抽数（官方 552 抓包语义）；
    # 橙保底阈值默认 25（池 4=50）、紫保底 5；抽到英雄卡（orange_gained）重置计数。
    # 注：实际抽卡保底（5 抽必得英雄 / 10 抽 featured）仍为自建规则，未与官方逐抽概率对照。
    # Round 137：按 poolId 分池持久化（每池独立 sinceOrange/sincePurple/pityOrange/totalRecruitCnt/gainedOrange）。
    # 552 每条 extroInfo 由对应池状态派生；1288 explicit 取同池；本函数只更新本次抽卡池；旧档自动迁移。
    states = get_extro_states(rec)
    prev = states.setdefault(str(int(pool_id)), _fresh_pool_state())
    since_orange = player_data.extro_since(prev, "Orange")
    since_purple = player_data.extro_since(prev, "Purple")
    after_orange = 0 if orange_gained else since_orange + count
    after_purple = 0 if orange_gained else since_purple + count
    _orange_pity, _purple_pity = _pity_cycle(pool_id)
    _before_orange = after_orange % _orange_pity
    _before_purple = after_purple % _purple_pity
    _next_orange = _orange_pity - _before_orange if _before_orange else _orange_pity
    _next_purple = _purple_pity - _before_purple if _before_purple else _purple_pity
    _pool_total = int(prev.get("totalRecruitCnt", 0) or 0) + int(count)
    extro = {
        "poolId": int(pool_id),
        "gainedOrange": orange_gained,
        "recruitIndex": int(_pool_total),
        "beforeOrange": _before_orange,
        "beforePurple": _before_purple,
        "nextOrange": _next_orange,
        "nextPurple": _next_purple,
        "sinceOrange": after_orange,
        "sincePurple": after_purple,
        "pityOrange": int(pity_after),
        "totalRecruitCnt": int(_pool_total),
        "closeTime": int(time.time()) + 86400 * 60,
        "confirmatSet": True,
        "isInheritSet": False,
    }
    states[str(int(pool_id))] = {
        "gainedOrange": int(orange_gained),
        "totalRecruitCnt": int(_pool_total),
        "sinceOrange": int(after_orange),
        "sincePurple": int(after_purple),
        "pityOrange": int(pity_after),
        "specialGranted": bool(_pity_state.get("specialGranted", False)),
    }
    rec["extroByPool"] = states
    rec["extro"] = extro  # 兼容镜像：最近一次抽卡池记录（权威状态为 extroByPool）
    rec["pityOrange"] = int(pity_after)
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
        out += proto.vint(3, gained_skill)  # gainedSkillPoint（卡池固定技能点 + 自动分解技能点）
    for _ct in sorted(rewards["cost"]):
        _cost = int(rewards["cost"][_ct])
        if _cost > 0:
            # field4 autoCost: repeated RecruitHeroAutoDisCost{1:coinType, 2:costNumber}
            out += proto.message(4, proto.vint(1, int(_ct)) + proto.vint(2, _cost))
    if int(rewards["decompose_num"]) > 0:
        out += proto.vint(5, int(rewards["decompose_num"]))  # decomposeNum
    if is_continue_recruit:
        # Round 169（D10 连续招募实机）：493 field6 realRecruitNumInContinue = 本次实际完成次数。
        # 客户端 PopupBox_HeroLotteryNew.RefreshUI 读取 netInfo.realRecruitNumInContinue 计算
        # “完成招募 N 次”、招募消耗（HeroLotteryUtil.GetCostCoinByType）；缺省 nil 时
        # HeroLotteryUtil.lua:758 对 nil 做算术报错、汇总页停在预制默认值（R169 实机定位）。
        # 自动停止时此处为实际抽数（< 请求 continueRecruitNum）。
        out += proto.vint(6, int(count))  # realRecruitNumInContinue
    out += proto.vint(10, int(pay_mode or 0))  # payMode
    for _st in stage_res["info"]:
        # field12 levelUpStageInfo: repeated LevelUpStageInfo
        # {1:skillId, 2:heroId, 3:stageLevel, 4:rewardId, 5:stageCurLevel, 6:index}
        out += proto.message(
            12,
            proto.vint(1, int(_st["skillId"]))
            + proto.vint(2, int(_st["heroId"]))
            + proto.vint(3, int(_st["stageLevel"]))
            + proto.vint(4, int(_st["rewardId"]))
            + proto.vint(5, int(_st["stageCurLevel"]))
            + proto.vint(6, int(_st["index"])),
        )
    for _idx, _iid in enumerate(rewards["decomposed"]):
        # field13 newDecomposeItems: repeated DecomposeItemInfo{1:index, 2:itemId}
        out += proto.message(13, proto.vint(1, int(_idx)) + proto.vint(2, int(_iid)))
    # Round 144（D10）：493 field14 wishSlotInfo repeated WishSlotInfo{1:slotId, 2:rewardId}——
    # 本批完成/命中许愿的心愿位（含保底必得与提前抽到）。PopupBox_HeroLotteryShowReward 读取
    # 493 的 wishSlotInfo 与 extroInfo.wishControl.slots 匹配，显示“许愿完成/必得”标记与进度动画；
    # 493 先于 552 到达，弹窗此时拿到的是上一份 552 的 wishControl，因此必须靠本字段告知命中位。
    for _wsid in _wish_draw_info.get("finished") or []:
        _ws = next(
            (
                x
                for x in (_wish_draw_info.get("slots") or [])
                if int(x.get("slotId", 0) or 0) == int(_wsid)
            ),
            None,
        )
        _wrid = int((_ws or {}).get("finishWishReward") or (_ws or {}).get("rewardId") or 0)
        out += proto.message(14, proto.vint(1, int(_wsid)) + proto.vint(2, _wrid))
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
        "auto_cost": rewards["cost"],
        "decompose_num": int(rewards["decompose_num"]),
        "auto_gain": auto_gain,
        "decomposed": rewards["decomposed"],
        "auto_stage_up": stage_res["stage_up"],
        "auto_stage_info": stage_res["info"],
        "continue_requested": continue_requested,
        "continue_stopped": continue_stopped,
        "special_hero": int(_newbie_special_hero),
        "limit_stopped": bool(_newbie_cap_stopped),
        "five_legend": _five_legend,
        "ten_epic": _ten_epic,
        "daily_limit_stopped": bool(_daily_job_stopped),
        "daily_limit": int(_daily_limit),
        "daily_used": int(_daily_used + (int(count) if _daily_limit > 0 else 0)),
        "wish": _wish_draw_info,
    }


# ---- pool state pushes ------------------------------------------------------
#: 限时池剩余时间：客户端把 durationTime(4) 当“小时”换算（实测发 5184000 显示
#: “215999天”，即 5184000h）；改传小时数才显示正常天数。潜龙出渊按配置
#: “潜龙出渊奖池开服持续5日”→ 5天=120h；万里江山/新人特选 7天；其余 30 天。
POOL_DURATION_HOURS: dict[int, int] = {
    # Round 136：官方 HeroRecruitGeneralPool f39 文本 —— 池 15/16“开服持续5日”→120h；
    # 池 19 新人特选“奖池持续时间为服务器开启后30天内”→720h（旧值 168h=7天与官方文本不符，已改）。
    # 池 600 万里江山：f39 无时长文本（“每5次招募必得传奇英雄”），168h 为自建（官方对照 ⚠️）。
    15: 120, 16: 120, 600: 168, 19: 720,
    201: 720, 202: 720, 203: 720,  # 赛季卡包（问鼎/割据/群雄）
}
# Round 140：逐池时长以规则表为准（pool id -> duration_hours；19=720、15/16=120、600=168 与上表一致）。
for _pid, _rule in POOL_RULES.items():
    try:
        if int(_rule.get("duration_hours") or 0) > 0:
            POOL_DURATION_HOURS[int(_pid)] = int(_rule["duration_hours"])
    except Exception:
        pass
DEFAULT_DURATION_HOURS = 720  # 30 天


def _time_limit_info(pool_id: int, now: int) -> bytes:
    hours = int(POOL_DURATION_HOURS.get(int(pool_id), DEFAULT_DURATION_HOURS))
    return (
        proto.vint(1, int(pool_id))  # recruitPoolId
        + proto.vint(2, now - 3600)  # openTimeSpePoint (seconds)
        + proto.vint(4, hours)  # durationTime（客户端按小时换算）
    )


def build_explicit_info(player: Any) -> bytes:
    """RecruitGuaranteedExplicit (1288 field 3): 当前卡池保底剩余次数（Round 137：按池取值）.

    HeroLotteryMgr.lua:240 读取每个池子的保底信息（netInfo）来显示“下抽必得 / 已实现心愿”等状态；
    这里取最近招募的卡池（隐藏池归一 600），count 由该池独立状态 since* 与官方阈值派生（非跨池共享）。
    """
    rec = getattr(player, "hero_recruit", None) or {}
    states = get_extro_states(rec) if isinstance(rec, dict) else {}
    extro = rec.get("extro") if isinstance(rec.get("extro"), dict) else {}
    pool_id = int(extro.get("poolId", DEFAULT_DISPLAY_POOL) or DEFAULT_DISPLAY_POOL)
    if pool_id not in DISPLAY_POOL_IDS:
        pool_id = DEFAULT_DISPLAY_POOL
    st = states.get(str(pool_id)) if isinstance(states, dict) else None
    if not isinstance(st, dict):
        st = _fresh_pool_state()
    _op, _pp = _pity_cycle(pool_id)
    _so = player_data.extro_since(st, "Orange")
    _sp = player_data.extro_since(st, "Purple")
    _bo, _bp = _so % _op, _sp % _pp
    count_orange = (_op - _bo) if _bo else _op
    count_purple = (_pp - _bp) if _bp else _pp
    return proto.vint(1, pool_id) + proto.vint(2, count_orange) + proto.vint(3, count_purple)


def _season_state(player: Any) -> dict[str, Any]:
    """读取/初始化玩家赛季卡包状态（存于 player.hero_recruit["season"]）。

    默认：三个赛季卡包（问鼎 10201/割据 10202/群雄 10203）均等待选池，
    poolId=0（未选定）。玩家通过 SelectRecruitPackagePool(2644) 选定卡池后
    poolId 变为所选卡池，之后 492 才能在该赛季卡池抽卡。
    """
    rec = getattr(player, "hero_recruit", None)
    if not isinstance(rec, dict):
        rec = {}
        try:
            player.hero_recruit = rec
        except Exception:
            pass
    st = rec.get("season") if isinstance(rec.get("season"), dict) else None
    if st is None:
        st = {
            "selected": False,
            "packageId": 10201,
            "poolId": 0,
            "selectPools": [201, 202, 203],
            "usedFree": 0,
            "usedTotal": 0,
        }
        rec["season"] = st
    st.setdefault("usedFree", 0)
    st.setdefault("usedTotal", 0)
    return st


def season_card_infos(now: int | None = None) -> list[tuple[int, int, int, int, list[int]]]:
    """SeasonCardInfo 列表：(id, type, endTimeMs, packageId, poolIdList)。

    type = GameSeasonPlayerRewardType（1=问鼎/2=割据/4=群雄），驱动 1288 field5；
    客户端据此展示问鼎/割据/群雄赛季卡包。
    """
    now = int(now if now is not None else time.time())
    end_ms = (now + SEASON_PACKAGE_TTL_SECONDS) * 1000
    out: list[tuple[int, int, int, int, list[int]]] = []
    for pid, cfg in SEASON_POOL_CFG.items():
        out.append((int(pid), int(cfg["rewardType"]), end_ms, int(cfg["packageId"]), [int(pid)]))
    return out


def _on_shelf_season_pool(player: Any) -> int:
    """当前由 1288 field5 SeasonCardInfo（单条 message）承载的赛季卡池。

    协议里 field5 是 singular `SeasonCardInfo{id,type,endTime,packageId,poolIdList}`，
    不是 repeated；旧实现连发 3 次会被 protobuf 合并成 1 条（packageId 取最后一次，
    poolIdList 拼接为 [201,202,203]），再叠加 field1 的 201-203 → 客户端多出 1 条
    “已选卡包”重复条目。修复：field5 只承载 1 个卡池（优先已选池，否则问鼎 201），
    field1 只下发其余赛季池，合计 3 条且互不重复。
    """
    try:
        st = _season_state(player)
    except Exception:
        return 201
    if st.get("selected"):
        sel = int(st.get("poolId", 0) or 0)
        if sel in SEASON_POOL_CFG:
            return sel
    return 201


def build_recruit_season(player: Any, now: int | None = None) -> bytes:
    """heroInfo.heroRecruit.recruitSeason(31) proto_SeasonPoolControl。

    对照官方 RootAttr 抓包（552_004）字段：poolId/rewardLevel/freeTimes/
    seasonProcess/seasonPoolEndTime(ms)/extraAddCount/totalCount/packageId/
    selectPools。官方账号该字段存在（poolId=0 待选池、selectPools=[2503,2603]）。
    """
    now = int(now if now is not None else time.time())
    st = _season_state(player)
    selected = bool(st.get("selected"))
    selected_pool = int(st.get("poolId", 0) or 0) if selected else 0
    cfg = SEASON_POOL_CFG.get(selected_pool) or SEASON_POOL_CFG[201]
    # Round 48：选中态去重。客户端在 recruitSeason.poolId != 0 时会额外插入一条“已选
    # 卡池”条目，叠加 1288 field5 seasonCardInfo 的 3 条 → 左侧出现 4 条（群雄重复）。
    # 实测官方 552_004 的 recruitSeason.poolId=0；因此下发给客户端的 poolId 始终为 0、
    # packageId/selectPools 保持初始三包形态，实际已选卡池/已用次数仅保存在服务端 state
    # （抽卡仍按点击的卡池 id 走 492，计数按所抽池 cfg 计算）。
    pool_id = 0
    # 实测：选中态若把 selectPools 扩成 [201,202,203] 会与 field5 的 3 条叠加出 4 条
    # （群雄重复）；保持 selectPools=[已选池]（与 Round 45 r270_a 的 3 条显示一致）。
    if selected and selected_pool:
        package_id = int(SEASON_POOL_CFG[selected_pool]["packageId"])
        select_pools = [selected_pool]
    else:
        package_id = int(SEASON_POOL_CFG[201]["packageId"])
        select_pools = [int(x) for x in SEASON_POOLS.keys()]
    end_ms = (now + SEASON_PACKAGE_TTL_SECONDS) * 1000
    # 计数字段语义（实机反推，Round 45 修正）：
    #  - freeTimes(field3)  = 剩余免费次数（客户端显示“剩余免费普通招募次数：N 次”）
    #  - totalCount(field7) = 该赛季卡包**总次数上限**（常量：问鼎/割据 20，群雄 10），
    #    不是“剩余次数”。客户端自己用 `totalCount - 该池累计招募次数(recruitLimit.poolTotal)`
    #    得到“剩余招募次数 a/b”的 a；之前把 totalCount 递减下发导致 b 越来越小、a 出现 -1。
    used_free = int(st.get("usedFree", 0) or 0)
    free_remaining = max(0, int(cfg["freeTimes"]) - used_free)
    total_cap = int(cfg["totalCount"])
    out = (
        proto.vint(1, pool_id)  # poolId（0=尚未选池）
        + proto.vint(2, int(cfg["rewardLevel"]))  # rewardLevel
        + proto.vint(3, free_remaining)  # freeTimes
        + proto.vint(4, SEASON_PROCESS_STAGE)  # seasonProcess（荣耀之路阶段）
        + proto.vint(5, end_ms)  # seasonPoolEndTime（毫秒）
        + proto.vint(6, 0)  # extraAddCount
        + proto.vint(7, total_cap)  # totalCount = 总次数上限（常量）
        + proto.vint(8, package_id)  # packageId
        + proto.packed_varints(9, select_pools)  # selectPools（可选卡池）
    )
    return out


def build_package_wait_select(player: Any, now: int | None = None) -> list[bytes]:
    """1288 field7 packageWaitSelect: needToSelectPackageInfo{packageId,endTimeSec,forbidPoolId}."""
    now = int(now if now is not None else time.time())
    st = _season_state(player)
    if st.get("selected"):
        return []
    end_sec = now + SEASON_PACKAGE_TTL_SECONDS
    out: list[bytes] = []
    for pid, cfg in SEASON_POOL_CFG.items():
        out.append(
            proto.vint(1, int(cfg["packageId"]))  # packageId
            + proto.vint(2, end_sec)  # endTimeSec
        )
    return out


def build_package_info(player: Any, now: int | None = None) -> list[bytes]:
    """1288 field8 packageInfo: PackagePoolInfo{packageId, repeated poolInfo}."""
    now = int(now if now is not None else time.time())
    st = _season_state(player)
    if st.get("selected"):
        return []
    out: list[bytes] = []
    for pid, cfg in SEASON_POOL_CFG.items():
        entry = proto.vint(1, int(cfg["packageId"]))
        entry += proto.message(2, _time_limit_info(int(pid), now))
        out.append(entry)
    return out


def select_recruit_package_pool(player: Any, fields: dict[int, Any], now: int | None = None) -> dict[str, Any]:
    """SelectRecruitPackagePool_C2S (2644) {1: packageId, 2: repeated poolId}.

    校验 packageId 与所选卡池；成功后记录 recruitSeason.poolId=所选卡池，
    返回 2645 body {1: repeated poolId}。失败抛 ValueError（由 handler 转错误码）。
    """
    now = int(now if now is not None else time.time())
    package_id = proto.first_varint(fields, 1, 0)
    pools: list[int] = []
    for item in fields.get(2, []):
        if isinstance(item, (bytes, bytearray)):
            buf = bytes(item)
            pos = 0
            while pos < len(buf):
                v, pos = proto.read_varint(buf, pos)
                pools.append(int(v))
        elif isinstance(item, int):
            pools.append(int(item))
    pools = [int(x) for x in pools if int(x)]
    if package_id not in {int(c["packageId"]) for c in SEASON_POOL_CFG.values()}:
        raise ValueError(f"unknown packageId {package_id}")
    allowed = {int(pid) for pid, c in SEASON_POOL_CFG.items() if int(c["packageId"]) == package_id}
    if not pools:
        raise ValueError("empty poolId")
    if any(p not in allowed for p in pools):
        raise ValueError(f"pool {pools} not in package {package_id} allowed {sorted(allowed)}")
    chosen = int(pools[0])
    # 兼容：若客户端按“问鼎/割据/群雄”三选一发送 packageId=10201 但 poolId 为 202/203，
    # allowed 只含 201 时会拒绝；这里保持严格校验（与 RecruitPoolPackageConfig 一致）。
    st = _season_state(player)
    st.update(
        {
            "selected": True,
            "packageId": int(package_id),
            "poolId": chosen,
            "selectPools": [chosen],
            "selectedAt": now,
        }
    )
    return {"pool_id": chosen, "package_id": int(package_id), "pools": pools, "body": proto.packed_varints(1, [chosen])}


def build_time_limit_pool_s2c(now: int | None = None, player: Any = None) -> bytes:
    """GetTimeLimitRecruitPool_S2C (1288): 活动卡池 + 赛季卡包/选池数据.

    按用户要求只展示限定/活动卡池与问鼎/割据/群雄赛季卡包；不再下发普通卡池
    （residentList 精锐招募/传奇现世、ifRookieRecruitOpen 启程之光、otherCardInfo 英雄祈愿）。
    field5 seasonCardInfo：赛季卡包展示；field7 packageWaitSelect / field8 packageInfo：
    选池页数据（待选卡包 + 可选卡池列表），客户端选择后发 2644。
    """
    now = int(now if now is not None else time.time())
    on_shelf = _on_shelf_season_pool(player) if player is not None else 201
    out = bytearray()
    # field 1: 限时/活动池 + 赛季卡包（问鼎/割据/群雄）
    # Round 64 修复选中态重复：field1 承载 17 个活动池 + “除 on_shelf 外的 2 个赛季池”，
    # on_shelf（默认问鼎 201，选中其他池则为其已选池）由 field5 单条 SeasonCardInfo 承载。
    # 两者合计恰好 3 条赛季条目（问鼎/割据/群雄各 1 条），不再出现 4 条重复“群雄卡包”。
    for pid in DISPLAY_POOL_IDS:
        if int(pid) == int(on_shelf):
            continue
        out += proto.message(1, _time_limit_info(pid, now))
    # field 3: explicit guarantee counters (per-pool netInfo read by HeroLotteryMgr)
    if player is not None:
        out += proto.message(3, build_explicit_info(player))
    # field 5: 单条 SeasonCardInfo（singular message！）承载 on_shelf 卡池；
    # 不能连发多条——protobuf 会合并成一条并拼接 poolIdList，导致左侧重复条目。
    for cid, rtype, end_ms, package_id, pool_ids in season_card_infos(now):
        if int(cid) != int(on_shelf):
            continue
        card = (
            proto.vint(1, int(cid))
            + proto.vint(2, int(rtype))
            + proto.vint(3, int(end_ms))  # endTime（毫秒）
            + proto.vint(4, int(package_id))
            + proto.packed_varints(5, [int(x) for x in pool_ids])
        )
        out += proto.message(5, card)
        break
    # 注意：field7 packageWaitSelect / field8 packageInfo 属于「自选卡包」选池流程
    # （对应 heroRecruit.recruitSeason 的 packageId/selectPools 待选池包）；赛季卡包页
    # 只应由 field5 seasonCardInfo 驱动赛季卡包页。Round 64 曾因 field5+7/8 同时下发导致
    # 左侧 6 条重复赛季条目而默认关闭 7/8；Round 66 在选中态去重（field5 singular）与选池
    # 弹窗确定按钮可用的前提下，默认开启选池流程（`_season_package_select_enabled()`，
    # env CFDG_SEASON_PACKAGE_SELECT=0 可关闭）；选池后 field7/8 自动为空。
    if player is not None and _season_package_select_enabled():
        # field 7: 待选池卡包（packageWaitSelect）
        for entry in build_package_wait_select(player, now):
            out += proto.message(7, entry)
        # field 8: 各卡包可选卡池（packageInfo）
        for entry in build_package_info(player, now):
            out += proto.message(8, entry)
    # Round 148（D16）：1288 field9/10 武器/装备锻造奖池（官方 65535 HeroRecruitGeneralPool type20/21：
    # 10001 善工利器、10002 大匠用材、10003–10019 断玉熔金/踏天割云/…/坐钓龙泉）。
    # WeaponRookiePoolInfo{1:recruitPoolId, 3:openTimeSpePoint, 4:durationTime, 5:isNeverEnd}。
    # 铁匠铺「装备锻造」Menu_EquipageMakeLottery 开页前发 1287 拉取奖池；缺 field9/10 时会报
    # “拉取奖池 服务器下发数据为空” 并自动关闭界面（实机 R148 定位）。
    # openTimeSpePoint/durationTime 与 TimeLimitRecruitInfo 同口径（秒/小时）；R148 曾给 field10 填
    # 毫秒/秒且 field9 缺时间 → 客户端可能判定全部池“未开放” → 仍报奖池为空。R149 统一为秒/小时。
    _open_sec = int(now) - 3600
    for pid in (10001, 10002):
        out += proto.message(
            9,
            proto.vint(1, int(pid))
            + proto.vint(3, _open_sec)
            + proto.vint(4, 720)
            + proto.vint(5, 1),
        )  # 常驻（永不结束）
    # field 10：限时锻造池 10003–10019（断玉熔金/踏天割云/焰霄星河/天火临渊/天定无双/坐钓龙泉×12）。
    # 开放时间按“当前起 30 天”自建（官方开放时间来自活动热更，未取得 → ⚠️）。
    for pid in range(10003, 10020):
        out += proto.message(
            10,
            proto.vint(1, int(pid))
            + proto.vint(3, _open_sec)
            + proto.vint(4, 720)
            + proto.vint(5, 0),
        )
    # 注：R149 实机确认 10001–10019 不能放进 field1（英雄招募页会按 field1 渲染页签 → 被武器池
    # 污染成“坐钓龙泉”且副标题错乱）。装备锻造 Menu_EquipageMakeLottery 的奖池来自 field9/10
    # （WeaponRookiePoolInfo，openTimeSpePoint 秒 / durationTime 小时）；field1 保持 46 条英雄池。
    return bytes(out)


def _season_package_select_enabled() -> bool:
    """自选卡包选池流程（1288 field7/8）开关。

    Round 66：默认**开启**——2644→2645 实机打通（`Menu_HeroesRallyRemake` 选池弹窗在
    `RecruitPoolPackageConfig` 热更 totalSelectCnt=1 后确定按钮可用）。未选池时 1288 增发
    field7/8，列表出现 3 条 SelectPackage 条目（点击打开选池弹窗）；选池后 field7/8 自动为空，
    只剩 3 条赛季卡包（r605）。`CFDG_SEASON_PACKAGE_SELECT=0` 可显式关闭；
    `server/data/season_package_select.flag` 保留用于强制开启/调试（每次 1287 实时读取）。
    """
    import os as _os

    val = str(_os.environ.get("CFDG_SEASON_PACKAGE_SELECT", "") or "").strip()
    if val != "":
        return val not in ("0",)
    try:
        (Path(__file__).resolve().with_name("data") / "season_package_select.flag").is_file()
    except Exception:
        pass
    return True


def build_all_pool_info_s2c(now: int | None = None) -> bytes:
    """GetAllRecruitPoolInfo_S2C (1481): all open pools as TimeLimitRecruitInfo."""
    now = int(now if now is not None else time.time())
    out = bytearray()
    # 只返回活动/限时卡池 + 赛季卡包（与 1288 展示一致；普通卡池按用户要求隐藏）
    all_ids = list(DISPLAY_POOL_IDS)
    for pid in all_ids:
        out += proto.message(1, _time_limit_info(pid, now))
    return bytes(out)


# ---------------------------------------------------------------------------
# Round 59（D8b）：奖池预览真实列表数据来源
# 客户端 1338 GetHeroRecruitPoolPreview -> 1337 S2C 的 package/selfChoosePackage
# 均为 repeated PackageInfo{1:packageId,2:sequence}；客户端
#   HeroLotteryUtil.ShowLotterRewardView -> HeroLotteryMgr:GetAllRewardIdByType
# 取出 package 的 packageId 列表作为 allRewardId，再逐个
#   ItemCfgData:GetRewardConfigByID(rewardId) -> items -> GetItemConfDataById
# 渲染 Pan_HeroLotteryRewardCell。因此 packageId 必须是 RewardConfData 的奖励包
# ID（如 2000001..2000216、2020xxx），不是 1020x 的卡包选择 ID（那是 2644 用的）。
# 奖池 -> 总池 f50 -> HeroRecruitTotalPool_1/2/3/4 的 f2 分组 -> f3.field1 奖励 ID。
# 以下由 story-1004 的 HeroRecruitTotalPool_1_replace.pbin 生成（仅真机可读，
# 故内嵌为常量）：group 1001=55、1002=2、1003=6、1005=4、1006=48、1007=8。
# pool 600/201/202/203 等较新奖池在 TotalPool_1..4 无对应分组；Round 62（D8c）
# 起改由 ``_missing_group_reward_ids`` 提供各池专属映射（见下方 MISSING_GROUP_POOL_IDS），
# 不再全部回退 group 1001（与官方 1337 无法抓包逐项对照，规则已在文档明确标注）。
RECRUIT_TOTAL_POOL_REWARD_IDS: dict[int, tuple[int, ...]] = {
    1001: (2000003, 2000007, 2000001, 2000009, 2000008, 2000017, 2000002, 2000006, 2000011, 2000031, 2000201, 2000202, 2000207, 2000208, 2020061, 2020060, 2020047, 2020042, 2020041, 2020009, 2020019, 2020007, 2020011, 2020138, 2020001, 2020002, 2020003, 2020004, 2020014, 2020015, 2020017, 2020020, 2020021, 2020024, 2020025, 2020026, 2020027, 2020030, 2020032, 2020034, 2020035, 2020039, 2020040, 2020043, 2020044, 2020045, 2020062, 2020069, 2020070, 2020048, 2020049, 2020050, 2020051, 2020052, 2020053),
    1002: (2000006, 2000002),
    1003: (2020060, 2020047, 2020042, 2020009, 2020007, 2020011),
    1004: (2000009, 2000017, 2000002, 2000006, 2000201, 2000202, 2000207, 2000208, 2020061, 2020060, 2020047, 2020042, 2020041, 2020009, 2020019, 2020007, 2020011, 2020001, 2020002, 2020003, 2020004, 2020014, 2020015, 2020017, 2020020, 2020021, 2020024, 2020025, 2020026, 2020027, 2020030, 2020032, 2020034, 2020035, 2020039, 2020040, 2020043, 2020044, 2020045, 2020062, 2020069, 2020070),
    1005: (2000201, 2000202, 2000207, 2000208),
    1006: (2000009, 2000017, 2000006, 2000002, 2000201, 2000202, 2000207, 2000208, 2020061, 2020060, 2020047, 2020042, 2020041, 2020009, 2020019, 2020007, 2020011, 2020001, 2020002, 2020003, 2020004, 2020014, 2020015, 2020017, 2020020, 2020021, 2020024, 2020025, 2020026, 2020027, 2020030, 2020032, 2020034, 2020035, 2020039, 2020040, 2020043, 2020044, 2020045, 2020062, 2020069, 2020070, 2020048, 2020049, 2020050, 2020051, 2020052, 2020053),
    1007: (2000003, 2000007, 2000001, 2000009, 2000008, 2000017, 2000002, 2000006),
}

#: 奖池 id -> 总池 id（HeroRecruitGeneralPool.f50）
POOL_TOTAL_POOL_ID: dict[int, int] = {
    1: 1001, 2: 1002, 3: 1003, 5: 1005, 6: 1006, 7: 1007, 17: 1007, 18: 1006,
}
DEFAULT_PREVIEW_TOTAL_POOL_ID = 1001
#: 没有 TotalPool 分组的奖池（D8c）：使用 pool-specific 自建映射。
#: 官方 1.28.0.66 的 story-1004 / story-65535 `HeroRecruitTotalPool_1_replace`
#: 只有 group 1001..1007（另 base 表有 2001/5001/8001 等）；1017/1019/1020/1021/
#: 1039/1044/1052 等新池分组缺失，官方 1337 亦无抓包可逐项对照。因此这里以配置中
#: 真实存在的 `AdvancedHeroRecruitPool.pbin`（67 个奖励包 = 10 英雄 + 57 技能，
#: 含权重与技能档位）作为该池可抽内容，并叠加该池 featured 英雄（f16 →
#: 2000000+heroId）；抽取 `_draw_pool_specific` 与预览共用同一列表，保证“预览 =
#: 可抽内容”。各池差异：featured 英雄不同（600=芈月、201=大流士、202=李舜臣、
#: 203=亚瑟王…），赛季卡包技能档位不同（见 SEASON_SKILL_TIERS）。
MISSING_GROUP_POOL_IDS: tuple[int, ...] = (
    # Round 168：复刻池 411/412/413/511/513 与 414/512 同走缺组专属映射
    # （featured=官方 f16 英雄 + AdvancedHeroRecruitPool 10 英雄/分档技能；预览=可抽内容）。
    4, 8, 9, 10, 11, 12, 13, 15, 16, 19, 411, 412, 413, 414, 511, 512, 513,
    600, 201, 202, 203, 500,
)
#: AdvancedHeroRecruitPool.pbin hero rows (f9=Text_HeroRecruit_Type_Hero).
ADVANCED_HERO_REWARD_IDS: tuple[int, ...] = (
    2000001, 2000002, 2000003, 2000005, 2000006,
    2000007, 2000008, 2000009, 2000015, 2000017,
)
#: AdvancedHeroRecruitPool.pbin skill rows by f7 tier (5=高 … 2=低).
ADVANCED_SKILL_TIERS: dict[int, tuple[int, ...]] = {
    5: (2020005, 2020006, 2020007, 2020008, 2020009, 2020011, 2020012, 2020013,
        2020014, 2020016, 2020018, 2020019, 2020022, 2020023, 2020027, 2020029,
        2020031, 2020033, 2020034, 2020036, 2020037, 2020038, 2020041, 2020042,
        2020044, 2020045, 2020046, 2020047, 2020028),
    4: (2020001, 2020002, 2020003, 2020004, 2020015, 2020017, 2020020, 2020021,
        2020024, 2020026, 2020030, 2020032, 2020035, 2020039, 2020040, 2020043),
    3: (2020048, 2020049, 2020050, 2020051, 2020052, 2020053),
    2: (2020054, 2020055, 2020056, 2020057, 2020058, 2020059),
}
#: AdvancedHeroRecruitPool.pbin 的 {rewardId: weight}（自建抽取权重）。
ADVANCED_POOL_REWARD_WEIGHTS: dict[int, int] = {
    2000001: 30, 2000002: 37, 2000003: 37, 2000005: 12, 2000006: 37, 2000007: 37,
    2000008: 37, 2000009: 37, 2000015: 7, 2000017: 37,
    2020005: 5, 2020006: 5, 2020007: 5, 2020008: 5, 2020009: 5, 2020011: 5,
    2020012: 5, 2020013: 5, 2020014: 5, 2020016: 5, 2020018: 5, 2020019: 5,
    2020022: 5, 2020023: 5, 2020027: 5, 2020029: 5, 2020031: 5, 2020033: 5,
    2020034: 5, 2020036: 5, 2020037: 5, 2020038: 5, 2020041: 5, 2020042: 5,
    2020044: 5, 2020045: 5, 2020046: 5, 2020047: 5, 2020028: 5,
    2020001: 75, 2020002: 75, 2020003: 75, 2020004: 75, 2020015: 75, 2020017: 75,
    2020020: 75, 2020021: 75, 2020024: 75, 2020026: 75, 2020030: 75, 2020032: 75,
    2020035: 75, 2020039: 75, 2020040: 75, 2020043: 75,
    2020048: 333, 2020049: 333, 2020050: 333, 2020051: 333, 2020052: 333, 2020053: 333,
    2020054: 467, 2020055: 467, 2020056: 467, 2020057: 467, 2020058: 467, 2020059: 467,
}
#: 赛季卡包（201/202/203）技能档位（自建分层：问鼎全档、割据 5/4/3、群雄 5/4，
#: 使三池技能列表互不相同；官方分组缺失，规则在此明确标注）。
SEASON_SKILL_TIERS: dict[int, tuple[int, ...]] = {
    201: (5, 4, 3, 2),
    202: (5, 4, 3),
    203: (5, 4),
}
#: 万里江山(600) 与其它活动池：全档技能。
ACTIVITY_SKILL_TIERS: tuple[int, ...] = (5, 4, 3, 2)


def _missing_group_reward_ids(pool_id: int) -> tuple[int, ...]:
    """缺组奖池的专属预览列表：featured 英雄 + Advanced 英雄 + 分档技能。"""
    featured_reward = 2000000 + _featured_hero(pool_id)
    ids: list[int] = [featured_reward]
    for rid in ADVANCED_HERO_REWARD_IDS:
        if rid not in ids:
            ids.append(rid)
    tiers = SEASON_SKILL_TIERS.get(pool_id, ACTIVITY_SKILL_TIERS)
    for tier in tiers:
        for rid in ADVANCED_SKILL_TIERS.get(tier, ()):
            if rid not in ids:
                ids.append(rid)
    return tuple(ids)


def pool_preview_reward_ids(pool_id: int) -> tuple[int, ...]:
    """奖池预览的奖励包 ID 列表（1337 package[].packageId）。

    - 有 TotalPool 分组的池（1/2/3/5/6/7/17/18）：使用 story-1004 配置分组（精确）；
    - 缺组池（含 600/201/202/203）：使用 ``_missing_group_reward_ids`` 的专属映射
      （featured 英雄不同、赛季包技能档位不同；与 ``_draw_pool_specific`` 抽取一致）。
    """
    try:
        pool = int(pool_id)
    except Exception:
        pool = 0
    if wish_recruit.is_wish_pool(pool):
        # Round 144：心愿池预览 = 该池官方 WishSelect 候选奖励包（英雄 2000xxx / 技能 2020xxx）。
        return tuple(int(c["rewardId"]) for c in wish_recruit.candidates_for_pool(pool))
    if pool in POOL_TOTAL_POOL_ID:
        total = POOL_TOTAL_POOL_ID[pool]
        return RECRUIT_TOTAL_POOL_REWARD_IDS.get(
            total, RECRUIT_TOTAL_POOL_REWARD_IDS[DEFAULT_PREVIEW_TOTAL_POOL_ID]
        )
    if pool in MISSING_GROUP_POOL_IDS:
        return _missing_group_reward_ids(pool)
    return RECRUIT_TOTAL_POOL_REWARD_IDS[DEFAULT_PREVIEW_TOTAL_POOL_ID]


def build_pool_preview_s2c(pool_id: int, now: int | None = None) -> bytes:
    """GetHeroRecruitPoolPreview_S2C (1337): 奖池预览奖励包列表。

    返回 repeated PackageInfo{1: rewardId, 2: sequence}（字段 2 = package）。
    客户端据此拉取 RewardConfData 并渲染英雄/技能/道具预览列表。
    """
    out = bytearray()
    for seq, reward_id in enumerate(pool_preview_reward_ids(pool_id), 1):
        out += proto.message(
            2, proto.vint(1, int(reward_id)) + proto.vint(2, int(seq))
        )
    return bytes(out)
