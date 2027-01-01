"""Persistent player state and RootAttrNtf serialisation.

The stock 1.28 client rebuilds its whole HUD / city / army view from the
``proto_RootAttr`` pushed by ``RootAttrNtf`` (cmd 552).  Attributes live in two
sections:

* ``rootAttr.userAttr``    - account-wide data (money, profile, lord, tasks,
                             power, heroes, items, cities ...)
* ``rootAttr.sceneUserAttr`` - current scene data (soldiers, resources,
                             scene armies, scene hero data ...)

This module keeps a small, extensible JSON-backed player model.  Buildings,
heroes and armies will be added incrementally; every action mutates the model
and the server re-pushes a complete RootAttrNtf so the client UI stays in sync.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import lord_skill_data
import proto
import world

log = logging.getLogger("cfdg.data")


# ResourceType: 1 wood, 2 food, 3 stone, 4 gold
RESOURCE_IDS = (1, 2, 3, 4)
# ResourceType.RT_Copper: copper is delivered as a normal resource in
# sceneUserAttr.resourceAttr.resources (the HUD coin slot and tax panel read it).
COPPER_RESOURCE_ID = 7
ALL_RESOURCE_IDS = (1, 2, 3, 4, COPPER_RESOURCE_ID)
COPPER_PRODUCTION_PER_HOUR = 1.0
TAX_COPPER_BASE_HOURS = 4.0
TAX_COPPER_BASE_BONUS = 1.0  # 1.0 == +100% tax bonus

# Peasant training (PopupBox_PeasantTraining)
PEASANT_BASE_COUNT = 20
PEASANT_CAPACITY = 40          # matches BUFFER_ID_PEASANT_CAPACITY below
PEASANT_TRAIN_SECONDS_PER = 2.85  # client showed 00:00:57 for 20 peasants
PEASANT_TRAIN_FOOD_PER_UNIT = 10  # client showed 200 food for 20 peasants

# Civil age upgrade requirements shown by Menu_CivilLevelUp:
#   age 2 (启蒙时代) -> 3: 60万 wood + 60万 stone
#   age 3 (全盛时代 IV) -> 4: 260万 wood/stone/gold + town center Lv15
AGE_UPGRADE_RULES: dict[int, dict[str, Any]] = {
    2: {"cost": {1: 600_000, 3: 600_000}, "center_level": 0},
    3: {"cost": {1: 2_600_000, 3: 2_600_000, 4: 2_600_000}, "center_level": 15},
    4: {"cost": {1: 6_000_000, 3: 6_000_000, 4: 6_000_000}, "center_level": 20},
}

# Daily action limits (client shows the same numbers via buffers/taxInfo).
DAILY_FREE_TAX_LIMIT = 3
DAILY_PAID_TAX_LIMIT = 3
DAILY_TRADE_LIMIT = 10_000
DAILY_SPECIAL_TRADE_LIMIT = 5_000
RESOURCE_NAMES = {1: "木材", 2: "食物", 3: "石料", 4: "黄金", 7: "铜矿"}

# CoinType
COIN_DIAMOND = 1
COIN_COPPER = 2
COIN_CURRENCY = 12
COIN_SILVER = 15

# 沙盒「接近无限」货币：帝国币(15)、金币(1，潜龙出渊/新人特选卡池使用)。
# 用户要求帝国币接近无限，保证所有卡池可反复抽取；同时把各卡池专用招募券补足。
NEAR_INFINITE_COIN = 999_999_999
# 卡池专用道具：2005 英雄招募券(启程之光)、2025 英雄祈愿券、39002 江山画令(万里江山)、
# 39003 传奇现世招募券。
NEAR_INFINITE_ITEMS: dict[int, int] = {2005: 9999, 2025: 9999, 39002: 9999, 39003: 9999}
COIN_ACTION_ORDER = 26

# GameBufferId extracted from ResKeywords.pb: BUFFER_ID_CITYEXTRABUILDINGQUEUE
BUFFER_ID_CITY_EXTRA_BUILDING_QUEUE = 10_003_700
BUFFER_ID_PEASANT_CAPACITY = 1200    # max peasants the city can hold
# 屯兵上限 (GetTrainLimitNum sums BUFFER_ID_ARMY_TRAININGCAPACITY and the
# per-barracks training-number increments).  Missing => 0 and Menu_SoldierTraining
# shows "士兵总数已达当前屯兵上限: 0" instead of the train slider/button.
# Sandbox value: 6000 covers the starter 3,900 troops (1500/800/800/800) with
# room to train more sword infantry in the initial 剑士营.
BUFFER_ID_ARMY_TRAININGCAPACITY = 3012
ARMY_TRAININGCAPACITY = 6000.0
# Related cantonment/training caps read by SoldierUtil.GetMaxSoldierLimit /
# GetTrainLimitNum: accumulated-soldier limit (1253) and per-barracks training
# number increments (3013 sword, 3014 stable, 3015 archery).  Sandbox values.
BUFFER_ID_ACCUMULATESOLDIERS_LIMIT = 1253
BUFFER_ID_SWORDBARRACKS_TRAININGNUMBER_INC = 3013
BUFFER_ID_STABLES_TRAININGNUMBER_INC = 3014
BUFFER_ID_RANGE_TRAININGNUMBER_INC = 3015
ARMY_TRAINING_LIMIT_BONUS = 6000.0
BUFFER_ID_WOODSTORAGELIMIT = 1276
BUFFER_ID_GRAINSTORAGELIMIT = 1277
BUFFER_ID_STONESTORAGELIMIT = 1278
BUFFER_ID_GOLDSTORAGELIMIT = 1279
BUFFER_ID_WAREHOUSE_LIMIT = 1252
# GameBufferId values decoded from ResKeywords.pb (name -> number):
BUFFER_ID_FARMYIELD_COPPER = 1320   # copper yield bonus
BUFFER_ID_TRADEPROPORTION_PER = 1328   # market exchange ratio bonus
BUFFER_ID_DAILYTRADELIMIT = 1329       # daily resource exchange volume
BUFFER_ID_SPECIALTRADEPROPORTION_PER = 1333
BUFFER_ID_SPECIALDAILYTRADELIMIT = 1334
BUFFER_ID_ADDTAX_PER = 1330         # tax bonus (+100% => 1.0)
BUFFER_ID_DAILYFREETAXNUM = 1331    # free tax attempts per day
BUFFER_ID_ADDITIONALPAIDTAXATTEMPTS = 8048
BUFFER_ID_UNLOCKHEROSLOTLIMIT = 8025   # hero slots per preset team (GetPresetTeamHeroLimit)
BUFFER_ID_MARCHINGHERO_NUM = 1251      # heroes allowed to march together

DEFAULT_MAIN_TASK = 110010  # MainTaskConf / MainChapterConf chapter 1, first task

# chapterId -> main task ids, exported from MainChapterConf.pbin (26 chapters).
_CHAPTERS_PATH = Path(__file__).with_name("chapter_tasks.json")
CHAPTER_TASKS: dict[int, list[int]] = {}
if _CHAPTERS_PATH.is_file():
    try:
        CHAPTER_TASKS = {int(k): [int(x) for x in v] for k, v in json.loads(_CHAPTERS_PATH.read_text("utf-8")).items()}
    except Exception:
        CHAPTER_TASKS = {}

# Real building upgrade costs/times extracted from the decrypted APK config
# CityBuildingLevelUpConfData (see analysis/decrypt_pbin.py).  Key = "type:level"
# for the TARGET level; row values: cost{res:amount}, cost_sec, need_age,
# need_building_power, fight_power, lord_exp.  Types without a row (e.g. the
# sandbox-only 207/208/231 buildings, level >1) keep the legacy fallback.
_BUILDING_LEVELUP_PATH = Path(__file__).with_name("building_levelup.json")
BUILDING_LEVELUP: dict[str, dict[str, Any]] = {}
if _BUILDING_LEVELUP_PATH.is_file():
    try:
        BUILDING_LEVELUP = dict(json.loads(_BUILDING_LEVELUP_PATH.read_text("utf-8")).get("rows", {}))
    except Exception:
        BUILDING_LEVELUP = {}


def building_levelup_row(building_type: int, target_level: int) -> dict[str, Any] | None:
    return BUILDING_LEVELUP.get(f"{int(building_type)}:{int(target_level)}")


# Soldier training rows exported from SoldierConf*.pbin (ResBattleCore.pb):
# key = soldierID; fields: cost{1 wood,2 food,3 stone,4 gold}, cost_sec per
# soldier, need_building_type/level, queue_type (CQT_*Training 5/8/7/6).
_SOLDIER_TRAIN_PATH = Path(__file__).with_name("soldier_train.json")
SOLDIER_TRAIN: dict[str, dict[str, Any]] = {}
if _SOLDIER_TRAIN_PATH.is_file():
    try:
        SOLDIER_TRAIN = dict(json.loads(_SOLDIER_TRAIN_PATH.read_text("utf-8")).get("rows", {}))
    except Exception:
        SOLDIER_TRAIN = {}


def soldier_train_row(soldier_id: int) -> dict[str, Any] | None:
    return SOLDIER_TRAIN.get(str(int(soldier_id)))


# Castle facilities ("城堡设施") research rows exported from the story-1004
# _replace table CastleTechConfData_replace.pbin (228 rows, 18 techs).
# key = "techID:level"; fields: cost{1 wood,3 stone,4 gold}, cost_sec,
# need_building_type/level (201 = 城镇中心), effect_attr/effect_value,
# instant_coin (立刻升级 帝国币, fixed 18 in story 1004), name/page/display_*.
_CASTLE_TECH_PATH = Path(__file__).with_name("castle_tech.json")
CASTLE_TECH: dict[str, dict[str, Any]] = {}
CASTLE_TECH_META: dict[str, dict[str, Any]] = {}
if _CASTLE_TECH_PATH.is_file():
    try:
        _castle_cfg = json.loads(_CASTLE_TECH_PATH.read_text("utf-8"))
        CASTLE_TECH = dict(_castle_cfg.get("rows", {}))
        CASTLE_TECH_META = dict(_castle_cfg.get("techs", {}))
    except Exception:
        CASTLE_TECH = {}
        CASTLE_TECH_META = {}


def castle_tech_row(tech_id: int, level: int) -> dict[str, Any] | None:
    return CASTLE_TECH.get(f"{int(tech_id)}:{int(level)}")


# Owned hero -> skill ids from the readable HeroFactionRecommend table
# (RecommendHero: {1:heroId, 2:skillId[]}).  Verified against readable
# CombatHeroSkillConf_14 and TextClientzh_CN keys (TE_10200016 etc.):
#   孙武(14): 200016 上兵伐谋? + 200063 ; 曹操(18): 200065 + 200008
#   腓力四世(16): 200064 + 200060        ; 英雄4: 200020 + 200074
HERO_SKILLS: dict[int, list[int]] = {
    14: [200016, 200063],
    18: [200065, 200008],
    16: [200064, 200060],
    4: [200020, 200074],
}

# 英雄可装配技能槽：英雄面板底部为「主将技 + 固有技能 + 可装配槽(+) + 锁定槽」。
# 实机 Lv20 5★ 孙武与 Lv20 4★ 曹操均显示 1 个“+”可装配槽与 1 个锁定槽，
# 故沙盒开放 1 个额外装配槽（HeroEquipSkill 1018 的 skillSlot 取 0）。
HERO_EQUIP_SKILL_SLOTS = 1

# 沙盒初始道具（userAttr.itemInfo(67) = proto_ItemInfoDb.item(1) repeated proto_Item{id,number}）。
# 道具名来自 ItemConfData + TextClientzh_CN（已解密）：
#   19018 曹操信物 / 19016 腓力四世信物 / 19004 艳后信物 / 19014 孙武信物
#   22065 避芒击惰信物 / 22008 毁灭的预示信物 / 6003 训练加速 / 20000 技能点
# 初始给进阶/技能升阶所需的信物与少量加速道具，便于实机验证英雄养成线。
DEFAULT_ITEMS: dict[int, int] = {
    19018: 3,  # 曹操信物（4★→5★ 需 2）
    19016: 2,  # 腓力四世信物（3★→4★ 需 2）
    19004: 1,  # 艳后信物（2★→3★ 需 1）
    19014: 2,  # 孙武信物（已满阶，仅展示）
    22065: 2,  # 避芒击惰信物（技能升阶 1→2 需 1）
    22008: 1,  # 毁灭的预示信物
    6003: 10,  # 训练加速
    20000: 10,  # 技能点
}

# 通用道具使用（E3 / UseItem 178→179）：ItemConfData 中 type=19（货币类）、useType=2 的道具。
# 配置来源 analysis/decrypted_pbin/ItemConfData.pbin：
#   行字段 4=itemType(19)、5=coinType、7=每份奖励数量(double，如 7003=1、7004=10、7005=50、7006=100)、
#   22=useType(2=背包直接使用)；7002/7003=「1帝国币」→ CoinType 15(CT_Silver，客户端顶部货币栏)；
#   7000/7001=宝石→CoinType 1；其余为活动/玩法货币（37/22/23/25/28）。
COIN_ITEM_REWARDS: dict[int, tuple[int, int]] = {
    7000: (1, 1),
    7001: (1, 1),
    7002: (15, 1),
    7003: (15, 1),
    7004: (15, 10),
    7005: (15, 50),
    7006: (15, 100),
    7025: (37, 1),
    7103: (22, 1),
    7104: (23, 1),
    7105: (25, 1),
    7127: (28, 1),
}

# 通用道具使用（E3 / UseItem 178）：ItemConfData type=79（IT_Resource_Copper，铜币道具）、
# useType=2 的背包直接使用道具。配置来源 analysis/decrypted_pbin/ItemConfData.pbin：
#   field4=itemType(79)、field7=每份铜币数量(double)、field22=useType(2)。
#   6681/6682=1 铜币、7007=100、7008=1000、7009=10000、7213=50000、7215=100000。
# 自建规则（与货币类道具同一机制）：扣道具、p.coins[str(COIN_COPPER)] += 每份数量×数量，
# 并同步提高 RT_Copper 资源 #7 的 stock（settle_resources/重载会以 stock 回写 coins[2]）；
# 客户端 ItemNet.UseItem 对 type=79 走 IsItemRes 分支，用本地配置 GetItemRewardValue(id)*number
# 显示“获得 铜币×N”；背包/顶部铜币栏由 552 RootAttrNtf 驱动刷新。
COPPER_ITEM_REWARDS: dict[int, int] = {
    6681: 1,
    6682: 1,
    7007: 100,
    7008: 1000,
    7009: 10000,
    7213: 50000,
    7215: 100000,
}

# 通用道具使用（E3 / UseItem 178）：ItemConfData type=80（IT_LordSkillPoint）、useType=3 的
# 「技术点数/文化点数/传承点数」道具（2020/2021/2022；field5=1/2/3，field7=每份点数=1）。
# 实机背包详情文案：“增加技术点数，可用于发展方略”，有「使用数量」滑块与「使用」按钮；
# 客户端 ItemNet.UseItem 对 type=80 走普通成功分支（Item_UseSuccess xN），数值由
# 552 RootAttrNtf.lordInfo(18).lordSkillInfo(3) 的 techSkillPoints(6) /
# cultureSkillPoints(7) / focusSkillPoints(8) 驱动（LordDataCtrl 0x3b51cfb1900 读取）。
LORD_SKILL_POINT_ITEMS: dict[int, str] = {
    2020: "techSkillPoints",
    2021: "cultureSkillPoints",
    2022: "focusSkillPoints",
}

# 通用道具使用（E3 / UseItem 178）：ItemConfData type=11、useType=2 的「训练加速」道具。
# 行字段 5=加速类型（4=训练）、7=时长秒(double)。配置来源同 ItemConfData.pbin：
#   6003=1 分钟、6040=5 分钟、6041=1 小时、6042=2 小时、6043=8 小时、6044=12 小时、6045=24 小时。
# 自建规则：应用到最后结束的训练队列（多队时取 end_ms 最小者），把每人训练时钟提前
# 秒数×数量并立即结算已到期的士兵（与 CityEventSpeedUp 训练分支同一机制）。
# 治疗加速（6050-6055，f5=5）依赖治疗房舍（C5 未做）→ 仍 ITEM_USE_UNSUPPORTED ⚠️。
TRAIN_SPEEDUP_ITEMS: dict[int, int] = {
    6003: 60,
    6040: 300,
    6041: 3600,
    6042: 7200,
    6043: 28800,
    6044: 43200,
    6045: 86400,
}

# 通用道具使用（E3 / UseItem 178，Round 182）：ItemConfData type=11、field5=2「建造加速」道具
# （6020-6025；field7 时长秒：300/3600/7200/28800/43200/86400）。自建规则：作用于
# p.build_queue 中当前剩余时间最早的活动升级事件（ready_at=end_ms-speed_up_ms > now），
# 累加 speed_up_ms += 秒数×数量×1000，随后 finish_due_queues 立即结算已到期升级
# （与 CityEventSpeedUp 454 建筑分支同一机制）；无活动建造队列 → NO_BUILD_QUEUE 不扣道具。
BUILD_SPEEDUP_ITEMS: dict[int, int] = {
    6020: 300,
    6021: 3600,
    6022: 7200,
    6023: 28800,
    6024: 43200,
    6025: 86400,
}

# 通用道具使用（E3 / UseItem 178，Round 182）：ItemConfData type=11、field5=3「科技加速」道具
# （6002=60s；6030-6035=300/3600/7200/28800/43200/86400）。自建规则：作用于
# p.castle_tech_queue 中最早到期的活动研究事件，累加 speed_up_ms，随后 advance_castle_tech
# 立即结算已到期研究（与 CityEventSpeedUp 454 科技分支同一机制）；无活动研究队列 → NO_TECH_QUEUE。
TECH_SPEEDUP_ITEMS: dict[int, int] = {
    6002: 60,
    6030: 300,
    6031: 3600,
    6032: 7200,
    6033: 28800,
    6034: 43200,
    6035: 86400,
}

# 通用道具使用（E3 / UseItem 178，Round 182）：ItemConfData type=1/2/3/4（木材/食物/石头/黄金）
# 的 useType=1 资源道具（101-154；field7 每份资源量 1/1000/10000/50000/100000/200000）。
# 资源 id 与存档 p.resources 对应：1=木材(101 系)、2=食物(102 系)、3=石头(103 系)、4=黄金(104 系)。
# 自建规则：扣道具并把每份×数量累加到 p.resources[id].stock（受 resource_cap 上限 clamp，
# 与 settle_resources 一致）；552 RootAttrNtf.resourceInfo 驱动顶部资源栏刷新。
RESOURCE_ITEM_REWARDS: dict[int, tuple[str, int]] = {
    101: ("1", 1), 111: ("1", 1000), 121: ("1", 10000), 131: ("1", 50000), 141: ("1", 100000), 151: ("1", 200000),
    102: ("2", 1), 112: ("2", 1000), 122: ("2", 10000), 132: ("2", 50000), 142: ("2", 100000), 152: ("2", 200000),
    103: ("3", 1), 113: ("3", 1000), 123: ("3", 10000), 133: ("3", 50000), 143: ("3", 100000), 153: ("3", 200000),
    104: ("4", 1), 114: ("4", 1000), 124: ("4", 10000), 134: ("4", 50000), 144: ("4", 100000), 154: ("4", 200000),
}

# 通用道具使用（E3 / UseItem 178，Round 184）：ItemConfData type=18 且 field22(useType)=1 的
# 「宝箱/补给」类道具（1/2/3 级资源宝箱 201–203、高级战功补给 205–207、战斗补给 208–210、
# 30001/30002、10/20/30/50 万资源宝箱 100506–100509 等 15 种）。field5 = 奖励组 id；
# 奖励组来自 `RewardConfData_*.pbin`（field1=组 id，field5=repeated {1:itemId, 2:num}），
# 由 `analysis/r184_build_box_config.py` 固化到 `server/item_boxes.json`。
# 自建规则：扣宝箱；对每份奖励×数量：itemId 属于资源类道具（101–154，见 RESOURCE_ITEM_REWARDS）
# → 直接累加到 p.resources[资源 key].stock（resource_cap clamp）；其它 itemId → 入背包 p.items。
# 奖励组缺失的宝箱（25005–25008、25038–25043、25046 共 11 种）未收录 → ITEM_USE_UNSUPPORTED ⚠️。
_BOX_CONFIG: dict[str, Any] | None = None


def load_box_config() -> dict[str, Any]:
    global _BOX_CONFIG
    if _BOX_CONFIG is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "item_boxes.json")
        try:
            with open(path, encoding="utf-8") as fh:
                _BOX_CONFIG = json.load(fh)
        except Exception:
            _BOX_CONFIG = {"boxes": {}}
    return _BOX_CONFIG

# 英雄进阶（HeroStarUp 246）信物：进阶面板实机读数 —— 艳后 2★→3★ 需 1 个艳后信物、
# 腓力四世 3★→4★ 需 2 个、曹操 4★→5★ 需 2 个；五阶为满阶（孙武面板“满阶”）。
HERO_STAR_MAX = 5
HERO_STAR_SACRED_COST: dict[int, int] = {2: 1, 3: 1, 4: 2, 5: 2}
#: Round 145（D13 属性点悬项）：升星发放的属性点（官方 HeroStarConfig.giveAttrPoint）。
#: 官方 `HeroStarConfigData.pbin` 为 AOEPBIN 不可读；由客户端运行时读数还原：
#:   - 进阶面板预览（Menu_HeroUpStarN，取目标阶 giveAttrPoint）：3★→4★ 显示“属性点 +20”、
#:     4★→5★/满星曹操显示“+0” → 目标阶 4=20，目标阶 5=0；
#:   - 成功弹窗（PopupBox_HeroStageUpSuccess_UGUI）取**旧阶** giveAttrPoint：3★→4★ 显示 +0
#:     （旧阶 3=0）、4★→5★ 显示 +20（旧阶 4=20）→ 旧阶 2/3/4 = 0/0/20，与上互证。
#: 故 StarConfig.giveAttrPoint 仅 4★ 为 20，其余阶 0；R145 起升星到 4★ 时向英雄
#: attr_point（未分配自由属性点）发放 +20（246/490/4739/1031 全部经 star_up_hero/
#: surmount_hero 生效）。旧档/默认初始 4★+ 英雄不追溯（无官方存档可对照 → 官方对照 ⚠️）。
HERO_STAR_ATTR_POINTS: dict[int, int] = {4: 20}


def _grant_star_attr_points(hero: dict[str, Any], aim_star: int) -> int:
    """升星到 aim_star 时发放 HeroStarConfig.giveAttrPoint（R145：仅 4★ +20）。"""
    gain = int(HERO_STAR_ATTR_POINTS.get(int(aim_star), 0) or 0)
    if gain > 0:
        hero["attr_point"] = int(hero.get("attr_point", 0) or 0) + gain
        hero["attr_point_from_star"] = int(hero.get("attr_point_from_star", 0) or 0) + gain
    return gain


def _load_data_json(name: str) -> dict[str, Any]:
    """Read a tiny data table committed next to the server code."""
    try:
        with open(Path(__file__).with_name(name), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


# Round 127（D13）：英雄道具表来自 ItemConfData.pbin（analysis/extract_hero_items.py 生成）：
#   信物 type=77  -> itemId 19000+heroId（158 名英雄）
#   将印 type=206 -> itemId 27000+heroId（46 名英雄；仅可用于该英雄进阶，可 1:1 替代信物）
#   英雄卡 type=72 -> 基础 1000+heroId / 传奇英杰 80000+heroId / 活动 9xxxx（每英雄可能有多个）
_HERO_ITEMS = _load_data_json("hero_items.json")
HERO_SACRED_ITEM: dict[int, int] = (
    {int(k): int(v) for k, v in (_HERO_ITEMS.get("sacred") or {}).items()}
    or {14: 19014, 18: 19018, 16: 19016, 4: 19004}
)
HERO_SURMOUNT_ITEM: dict[int, int] = {
    int(k): int(v) for k, v in (_HERO_ITEMS.get("surmount") or {}).items()
}
HERO_CARD_ITEMS: dict[int, list[int]] = {
    int(k): [int(x) for x in v] for k, v in (_HERO_ITEMS.get("card") or {}).items()
}

# Round 127（D13）：道具合成（CombineItem 1004/1005）规则来自 CombineItemConf.pbin：
#   srcItemId -> (need count, targetItemId, target count)；1008 行，其中 35 行产英雄卡
#   （如 32000 花木兰碎片×40 -> 1009 花木兰、32006 贞德碎片×40 -> 1001 贞德）。
_COMBINE_JSON = _load_data_json("combine_items.json")
COMBINE_ITEMS: dict[int, tuple[int, int, int]] = {
    int(k): (int(v.get("need", 1)), int(v.get("target", 0)), int(v.get("targetNum", 1)))
    for k, v in (_COMBINE_JSON.get("rows") or {}).items()
    if isinstance(v, dict)
}

# 英雄技能升阶（HeroSkillStageUp 1026）：实机读数 —— 避芒击惰 1 阶→2 阶 需 1 个信物（面板 2/1）、
# 3 阶→4 阶 需 2 个（面板 1/2），故按目标阶取 1/1/2/2；技能信物 itemId = 22000 + (skillId % 100000)
# （200065 → 22065）。共 5 阶（面板 1 红 4 黄）。
SKILL_STAGE_MAX = 5
SKILL_STAGE_SACRED_COST: dict[int, int] = {2: 1, 3: 1, 4: 2, 5: 2}

# Round 110（D17）英雄重置/技能重置（1333 ResetHero、1346 HeroSkillStageReset、1563 GetResetCdTime）。
# 文本（TextClient `Reset_Hero_Des_1` / `Reset_Skill_Des_1`）：
#   英雄重置：英雄等级保留；返还所有英雄养成消耗的信物（costHeroSacredObject 等）；重置装配技能；
#     新手 100%/其他 80% 技能点返还（本实现暂不返还技能点，见文档残留）；冷却 2h→2h→2h→12h→1天→2天→5天（全英雄共用）；
#   技能重置：返还技能进阶消耗的信物（costSkillSacredObject / skill_cost_sacred）；不影响装配，恢复到初始阶；
#     冷却 2h→2h→1天（全技能共用）。
# 道具：2056 英雄重置券（消耗 1 张可立即重置）、2057 英雄无损重置券；useSilver 为自建兜底（1000 帝国币）。
HERO_RESET_ITEM = 2056
HERO_NOLOSE_RESET_ITEM = 2057
HERO_RESET_SILVER_COST = 1000
HERO_RESET_CD_SECS: tuple[int, ...] = (7200, 7200, 7200, 43200, 86400, 172800, 432000)
SKILL_RESET_CD_SECS: tuple[int, ...] = (7200, 7200, 86400)

# 邮件系统（client net.tba 名称→ID 表：SyncMailListNtf=182、SyncMailStatusNtf=1428、
# DeletedMailListNtf=689；C2S/S2C：GetHistoryMailList 170/171、ReadMail 137/138、
# GetMailReward 510/511、DeleteMail 172/173、ReadAllMail 508/509、DeleteAllMail 512/513、
# GetImportantMailList 1554/1555、MailExist 1357/1358）。
# MailType: 1 Sys / 3 Battle / 4 Scout / 39 Decree；MailTab: 1 Sys / 2 War / 3 Wild /
# 4 Alliance / 5 Collect / 6 Decree。资源道具：101 木材 / 102 食物 / 103 石头 / 104 黄金。
MAIL_TYPE_SYS = 1
MAIL_TYPE_BATTLE = 3
MAIL_TYPE_DECREE = 39
MAIL_TAB_SYS = 1
MAIL_TAB_WAR = 2
MAIL_TAB_WILD = 3
MAIL_TAB_ALLIANCE = 4
MAIL_TAB_COLLECT = 5
MAIL_TAB_DECREE = 6
MAIL_RESOURCE_ITEMS: dict[int, str] = {101: "1", 102: "2", 103: "3", 104: "4"}


def mail_tab_of(m: dict[str, Any]) -> int:
    """MailTab a mail belongs to (drives which tab list it is pushed to)."""
    t = int(m.get("type", MAIL_TYPE_SYS))
    if t == MAIL_TYPE_BATTLE or t in (17, 18, 19, 42, 43):
        return MAIL_TAB_WAR
    if t in (4, 16, 32):
        return MAIL_TAB_WILD
    if t in (20, 21, 22, 23, 25, 26, 33, 34, 35, 36, 37, 40, 41, 46):
        return MAIL_TAB_ALLIANCE
    if t in (39, 45):
        return MAIL_TAB_DECREE
    return MAIL_TAB_SYS


def _make_mail(
    mail_id: int,
    mail_type: int,
    title: str,
    content: str,
    rewards: list[dict[str, int]] | None = None,
    send_time: int = 0,
    read: bool = False,
    rewarded: bool = False,
    important: bool = False,
    battle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": int(mail_id),
        "type": int(mail_type),
        "config_id": 0,
        "send_time": int(send_time),
        "read": bool(read),
        "rewarded": bool(rewarded),
        "deleted": False,
        "collected": False,
        "important": bool(important),
        "title": str(title),
        "content": str(content),
        "rewards": list(rewards or []),
        "battle": dict(battle) if battle else None,
    }


def default_mails(now_ms: int | None = None) -> list[dict[str, Any]]:
    """Standard save starter mails: 2 system mails + 1 battle-report-style mail.

    Titles/bodies use CustomBriefContent (MDBT_Custom=1) with plain strings, so
    no config text keys are required; the Battle mail is a sandbox battle-sim
    summary (real continueBattle battle-report payload is not built yet).
    """
    now = int(now_ms if now_ms is not None else time.time() * 1000)
    return [
        _make_mail(
            1001,
            MAIL_TYPE_SYS,
            "欢迎来到重返帝国（本地私服）",
            "领主大人：\n本地自建服务端已就绪。内城建设、任务、英雄养成、士兵训练与城堡设施研究均可体验。\n随信附上物资补给，请查收。",
            rewards=[{"id": 101, "n": 3000}, {"id": 102, "n": 3000}, {"id": 6003, "n": 2}],
            send_time=now,
            important=True,
        ),
        _make_mail(
            1002,
            MAIL_TYPE_BATTLE,
            "战报速递：沙盒演武胜利",
            "沙盒演武结果：我方 1,500 精锐剑士（孙武/曹操/腓力四世）对阵资源地守军，判定 attacker_win。\n说明：真实行军战斗尚未接入大地图，本邮件为战斗模拟器（server/battle.py + sim_battle.py）的摘要。",
            send_time=now - 60_000,
            battle={
                "result": 1,  # BattleResult.BR_Win
                "enemy_name": "资源地守军·一队",
                "enemy_alliance_short": "守军",
                "enemy_alliance_name": "资源地守军",
                "enemy_uid": 900001,
                "x": 612,
                "y": 384,
                "analysis": 3,  # BattleReportAnalysis id 3 = 大获全胜（守军全灭，战损比 1:9.2）
                # 战斗模拟器（analysis/sample_battle_report.json）的真实统计：
                # 我方 1500 精锐剑士 → 剩余 1326（阵亡 61 / 重伤 56 / 轻伤 57）
                # 守军 1600 → 剩余 0（阵亡 560 / 重伤 520 / 轻伤 520），7 回合 attacker_win
                "self_total": {
                    "join": 1500,
                    "die": 61,
                    "serious": 56,
                    "minor": 57,
                    "retreat": 0,
                    "left": 1326,
                    "lose": 174,
                    "soldier": 101001003,
                    "military": 1500,
                },
                "enemy_total": {
                    "join": 1600,
                    "die": 560,
                    "serious": 520,
                    "minor": 520,
                    "retreat": 0,
                    "left": 0,
                    "lose": 1600,
                    "soldier": 0,
                    "military": 1600,
                },
            },
        ),
        _make_mail(
            1003,
            MAIL_TYPE_SYS,
            "维护公告",
            "本地私服已更新至第二十九轮：道具背包、英雄进阶与技能升阶现已开放。\n祝您游戏愉快。",
            send_time=now - 120_000,
        ),
    ]

# 英雄类型 (1 勇武 / 2 统率 / 3 智谋) — observed from the live hero panel tag
# "智谋超群" for all four starter heroes (孙武14 / 曹操18 / 腓力四世16 / 艳后4).
# Used only to map the type-specific castle-facility effects (30221 英勇之剑 /
# 30222 统御皇冠 / 30223 谋略之杖).  Unknown heroes receive no type bonus.
HERO_TYPE_BY_ID: dict[int, int] = {14: 3, 18: 3, 16: 3, 4: 3}
HERO_TYPE_BRAVERY = 1
HERO_TYPE_BALANCE = 2
HERO_TYPE_STRATEGY = 3

# 英雄属性点（HeroAddAttr 1006 / ResetHeroAttr 1040）沙盒规则：
#   每 10 级获得 10 点可分配属性点；每点 +1 对应属性（武力/守备/谋略/摧城）；
#   洗点消耗 20 帝国币并返还全部已分配点数（客户端面板显示 洗点 20）。
HERO_ATTR_POOL_PER_10_LEVELS = 10
HERO_ATTR_RESET_COIN = 20
HERO_ATTR_TYPES = (1, 2, 3, 4)  # HAT_Force / Defence / Strategy / DeCity


def building_buff_values(building_type: int, level: int) -> dict[int, float]:
    """Building-level buffer values from the config row's `buffs` list.

    Example: 城镇中心(Lv15) -> {1252(WAREHOUSE_LIMIT): 6,000,000, 8026(资源地上限): 37, ...}.
    """
    row = building_levelup_row(building_type, level)
    out: dict[int, float] = {}
    if row:
        for pair in row.get("buffs", []):
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                out[int(pair[0])] = float(pair[1])
    return out


def default_buildings() -> list[dict[str, float]]:
    """Starter inner-city layout.  Coordinates are local Unity world units;
    the offsets can be tuned visually because the client renders from these."""
    return [
        {"id": 1, "type": 201, "level": 10, "x": 0.0, "y": 0.0, "z": 0.0},  # 议事厅
        {"id": 2, "type": 208, "level": 10, "x": 0.0, "y": 0.0, "z": -22.0},  # 城堡
        {"id": 3, "type": 202, "level": 10, "x": 20.0, "y": 0.0, "z": 2.0},  # 民居
        {"id": 4, "type": 203, "level": 10, "x": -20.0, "y": 0.0, "z": 2.0},  # 磨坊
        {"id": 5, "type": 204, "level": 10, "x": 16.0, "y": 0.0, "z": 18.0},  # 伐木场
        {"id": 6, "type": 205, "level": 10, "x": -16.0, "y": 0.0, "z": 18.0},  # 采石场
        {"id": 7, "type": 206, "level": 10, "x": 22.0, "y": 0.0, "z": -16.0},  # 兵营
        {"id": 8, "type": 207, "level": 10, "x": -22.0, "y": 0.0, "z": -16.0},  # 农田
        {"id": 9, "type": 400, "level": 10, "x": 0.0, "y": 0.0, "z": 24.0},  # 仓库
        {"id": 10, "type": 231, "level": 10, "x": 0.0, "y": 0.0, "z": -42.0},  # 市场
    ]


@dataclass
class Player:
    uid: int
    openid: str
    name: str = "本地领主"
    created_at_ms: int = 0
    last_login_ms: int = 0
    state_id: int = 1
    castle_level: int = 10
    lord_level: int = 20
    lord_exp: int = 0
    # Round 123（G8）：领主体力（userAttr.lordInfo(18).lordEnergyInfo(4)）：
    # lord_energy=当前体力（消耗/恢复后的整数快照）；lord_energy_inc_ms=恢复计时锚点
    # （0=尚未开始计时/满体；客户端 GetEnergyNowFloat 在 lastEnergyIncTime==0 时不自行恢复）。
    lord_energy: int = 100
    lord_energy_inc_ms: int = 0
    power: int = 123456
    territory_power: int = 2500
    # 繁荣度 / 建筑繁荣值 (userAttr.powerInfo.buildingPower.level)
    building_power: int = 0
    # owned heroes (userAttr.heroInfo.heroData) — IDs from readable HeroFactionConf
    heroes: list[dict[str, Any]] = field(default_factory=list)
    skill_points: int = 0
    # learned hero skills (userAttr.heroInfo.skill(13)): [{id, level, stage}]
    skills: list[dict[str, Any]] = field(default_factory=list)
    # Round 129（D11）：英雄经验曲线版本（0=旧自建 flat 300 级内经验；1=HeroLvConfigData 累计总经验）
    hero_exp_version: int = 0
    # Round 110（D17）：heroInfo.resetInfo(23) —— heroResetCnt/heroCoolingEnd/skillResetCnt/skillCoolingEnd 等
    hero_reset_info: dict[str, int] = field(default_factory=dict)
    # Round 110（D17）：skillId(str) -> {信物 itemId(str): 已消耗数}（1026 升阶时记录，1346 技能重置返还）
    skill_cost_sacred: dict[str, dict[str, int]] = field(default_factory=dict)
    # preset teams (sceneUserAttr.presetTeam)
    teams: list[dict[str, Any]] = field(default_factory=list)
    # 招募状态（heroInfo.heroRecruit）：totalRecruitCnt/dailyRecruitCnt/... 与免费次数
    hero_recruit: dict[str, Any] = field(default_factory=dict)
    # Round 149（D16）：装备背包（userAttr.heroArmsInfo(190).arms 的 proto_HeroArms 列表）。
    # 每条 {uniqueId, confId, equippedHeroId, createdAt, ...}；由铁匠铺「装备锻造」写入
    # （server/equip_forge.py），552 下发。
    hero_arms: list[dict[str, Any]] = field(default_factory=list)
    # 装备实例自增 uniqueId 游标（写入时同步 max(已有 uniqueId) 防冲突）
    arms_next_uid: int = 0
    # Round 179（D16 符文石/Cameo）：userAttr.stoneInfo(191) 的符文石实例列表（proto_Stone）
    # 每条 {id, armsId, tid, showId, rank, properties[{propId,propVal}], locked, weared, productScore, ...}；
    # 由 server/equip_stone.py 管理（镶嵌写 armsId/weared，卸下清 0）。测试/获取途径未做 → 注入。
    stones: list[dict[str, Any]] = field(default_factory=list)
    stones_next_uid: int = 0
    stone_auto_decompose: bool = False
    # Round 154（D15 后续）：天赋核心背包（userAttr.heroInfo(25).talentCoreItem(4) 的
    # proto_HeroTalentCoreItem 列表）：{id, confId, level, exp, subAttrId, bindHeroId, talentId}。
    # 由 841 镶嵌/843 吞噬写入，552 下发（见 server/hero_talent_core.py）。
    talent_cores: list[dict[str, Any]] = field(default_factory=list)
    # 领主设置（userAttr.settingInfo(45)）：key(str LordSettingType) -> value(int)。
    # Round 107：招募自动分解设置 78=LST_LotteryDecomposition1（1 铜币/2 帝国币/0 无）、
    # 79=LST_LotteryDecomposition2；128/129=LST_LotteryAutoLvStage3/4（0/1）。
    lord_settings: dict[str, int] = field(default_factory=dict)
    # Round 115（E3）：领主「发展方略」点数池（userAttr.lordInfo(18).lordSkillInfo(3)）：
    # {techSkillPoints(6), cultureSkillPoints(7), focusSkillPoints(8)}；
    # 由背包使用 2020 技术点数 / 2021 文化点数 / 2022 传承点数累加（ItemConfData type=80）。
    lord_skill_points: dict[str, int] = field(default_factory=dict)
    # Round 116（H11）：发展方略已发展节点（lordSkillInfo(3).skillTreeGroup(5) 的 proto_TechSkill.id）：
    # {skillId(str): 1}；技术改良 50101–51002 / 文化发展 60101–61002（LordSkillBaseConfigData）。
    lord_skill_learned: dict[str, int] = field(default_factory=dict)
    # Round 103（D9）：英雄图鉴/招募豪礼任务状态（heroInfo.atlasTask 21）：[{id,cur,num,hasReward}]
    hero_atlas_tasks: list[dict[str, Any]] = field(default_factory=list)
    soldier_counts: list[dict[str, Any]] = field(default_factory=list)
    last_settle_ms: int = 0
    # resource id -> {stock, rate}
    resources: dict[str, dict[str, float]] = field(default_factory=dict)
    # coin type -> amount
    coins: dict[str, int] = field(default_factory=dict)
    # 背包道具 itemId(str) -> 数量（userAttr.itemInfo(67)）；None = 旧档，按 DEFAULT_ITEMS 初始化
    items: dict[str, int] | None = None
    # 邮件列表（SyncMailListNtf 182 推送）：None = 旧档/新角色，按 default_mails() 初始化
    mails: list[dict[str, Any]] | None = None
    main_task_id: int = DEFAULT_MAIN_TASK
    chapter_id: int = 1
    last_complete_main_task_id: int = 0
    # chapter tasks derived from MainChapterConf: chapter 1 -> 110010/111000/112000
    chapter_tasks: list[int] = field(default_factory=lambda: [110010, 111000, 112000])
    # task id -> status (TaskStatus enum), reward status
    task_status: dict[str, int] = field(default_factory=dict)
    # task id -> TaskRewardStatus (0 init, 1 CanReward, 2 Rewarded)
    task_reward_status: dict[str, int] = field(default_factory=dict)
    # additional runtime tasks, e.g. subtasks: {id, type, status, rewardStatus, doing, finish}
    extra_tasks: list[dict[str, int]] = field(default_factory=list)
    # buildings: list of {id, type, level, x, y, z}
    buildings: list[dict[str, float]] = field(default_factory=list)
    # build queue: list of {queue_id, building_id, start_ms, end_ms, speed_up_ms, target_level}
    build_queue: list[dict[str, Any]] = field(default_factory=list)
    queue_slots: int = 2
    next_queue_id: int = 1
    # appointment ("预约升级") queue: list of {id, building_id, target_level, cost, update_time_ms}
    ready_queue: list[dict[str, Any]] = field(default_factory=list)
    next_ready_id: int = 101
    # CityQueueState enum values used by the client (tunable for protocol tests)
    queue_state_idle: int = 0
    queue_state_busy: int = 1
    # civilization / age
    civil_age: int = 2  # CivilAgesEnum: 1 DARK, 2 FEUDAL, 3 CASTLE, 4 EMPEROR, 5 POSTEMPEROR
    civil_type: int = 1  # CivilTypeEnum: 1 Frank
    # tax state
    free_tax_today: int = 0
    paid_tax_today: int = 0
    next_free_tax_ms: int = 0
    total_tax_cnt: int = 0
    total_tax_free_cnt: int = 0
    # daily market exchange usage (sent as cityInfo.failDailyTradeMargin)
    trade_used_today: int = 0
    special_trade_used_today: int = 0
    daily_reset_date: str = ""
    # extra peasants trained beyond the base 20
    peasant_bonus: int = 0
    # active peasant training events: {id, start_ms, total, finish, single_ms}
    peasant_train_queue: list[dict[str, Any]] = field(default_factory=list)
    # active soldier training queues: {id (queue type 5..8), queue_type,
    # building_id, soldier_id, soldier_num, gather_num, start_ms,
    # last_gather_ms, end_ms, single_ms, speed_up_ms, cost}
    soldier_train_queue: list[dict[str, Any]] = field(default_factory=list)
    # castle facilities ("城堡设施"): techID(str) -> researched level.  Only one
    # research runs at a time: castle_tech_queue entries {id=18, queue_type=18
    # (CQT_CastleTechResearch), tech_id, building_id (castle id), level (target),
    # start_ms, end_ms, speed_up_ms, cost}.
    castle_tech: dict[str, int] = field(default_factory=dict)
    castle_tech_queue: list[dict[str, Any]] = field(default_factory=list)
    # castle facility reservations ("预约升级"): up to 5 entries
    # {id (slot 201..205), tech_id, building_id, level (target), cost, start_ms,
    #  update_time_ms, end_ms (far future, like building ready queue)}
    castle_tech_ready: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        now = int(time.time() * 1000)
        if not self.created_at_ms:
            self.created_at_ms = now
        if not self.last_login_ms:
            self.last_login_ms = now
        if not self.resources:
            self.resources = {
                str(rid): {"stock": 1_500_000.0, "rate": 360.0} for rid in RESOURCE_IDS
            }
        else:
            self.resources = {str(k): v for k, v in self.resources.items()}
        if not self.coins:
            self.coins = {
                str(COIN_DIAMOND): 5000,
                str(COIN_COPPER): 200000,
                str(COIN_SILVER): 100000,
                str(COIN_CURRENCY): 1000,
                str(COIN_ACTION_ORDER): 100,
            }
        else:
            self.coins = {str(k): int(v) for k, v in self.coins.items()}
        # 沙盒：帝国币/金币补到接近无限（用户要求；旧档读入时也会被补足）。
        for coin_id in (COIN_SILVER, COIN_DIAMOND):
            key = str(coin_id)
            if int(self.coins.get(key, 0) or 0) < NEAR_INFINITE_COIN:
                self.coins[key] = NEAR_INFINITE_COIN
        # Migrate legacy copper coin balance to RT_Copper resource #7.
        if str(COPPER_RESOURCE_ID) not in self.resources:
            self.resources[str(COPPER_RESOURCE_ID)] = {
                "stock": float(self.coins.get(str(COIN_COPPER), 0)),
                "rate": COPPER_PRODUCTION_PER_HOUR / 20.0,
            }
        # Server accrual must match the client's displayed "铜币产量 1/小时".
        self.resources[str(COPPER_RESOURCE_ID)]["rate"] = COPPER_PRODUCTION_PER_HOUR / 20.0
        # Keep the legacy CT_Copper money entry mirrored to resource #7 so any
        # UI that still reads CoinType 2 sees the same balance as the HUD.
        self.coins[str(COIN_COPPER)] = int(float(self.resources[str(COPPER_RESOURCE_ID)].get("stock", 0.0)))
        # 背包道具：None（旧档/新角色）按 DEFAULT_ITEMS 初始化；已有字典则保留（即使为空，
        # 表示玩家已用完，不再补发）。
        if self.items is None:
            self.items = {str(k): int(v) for k, v in DEFAULT_ITEMS.items()}
        else:
            self.items = {
                str(int(k)): int(v) for k, v in self.items.items() if int(v) > 0
            }
        # 沙盒：各卡池专用招募券补足（启程之光/英雄祈愿/万里江山/传奇现世）。
        for iid, cnt in NEAR_INFINITE_ITEMS.items():
            key = str(int(iid))
            if int(self.items.get(key, 0) or 0) < int(cnt):
                self.items[key] = int(cnt)
        # 邮件：None（旧档/新角色）按标准初始邮件初始化；已有列表则保留（即使为空）。
        if self.mails is None:
            self.mails = default_mails()
        else:
            self.mails = [m for m in self.mails if isinstance(m, dict) and not m.get("deleted")]
        if not self.buildings:
            self.buildings = default_buildings()
        if not self.last_settle_ms:
            self.last_settle_ms = now
        if not self.daily_reset_date:
            self.daily_reset_date = time.strftime("%Y-%m-%d", time.localtime(now / 1000))
        if not self.heroes or all(int(h.get("id", 0)) >= 1000 for h in self.heroes):
            # Sandbox starter heroes: heroIds from readable HeroFactionRecommend
            # (recommended lineup for faction 1001: 14, 18, 16, 4).
            self.heroes = [
                {"id": 14, "level": 20, "star_level": 5, "exp": 0},
                {"id": 18, "level": 20, "star_level": 4, "exp": 0},
                {"id": 16, "level": 15, "star_level": 3, "exp": 0},
                {"id": 4, "level": 10, "star_level": 2, "exp": 0},
            ]
        # proto_Hero.marchSoliderLimitUp(10): the client sums the team heroes'
        # values (plus HeroLvConfig) to compute the formation soldier cap,
        # e.g. 8000 x 3 = 24,000.  Without it the slider max is 0.
        for h in self.heroes:
            h.setdefault("march_solider_limit_up", 8000)
        # 英雄属性点：attr_add = {属性类型: 已分配点数}, attr_point = 未分配点数。
        # 旧档没有这些字段时按“每 10 级 10 点”补满未分配点数。
        for h in self.heroes:
            adds = h.get("attr_add")
            if not isinstance(adds, dict):
                adds = {}
            adds = {
                str(int(k)): int(v)
                for k, v in adds.items()
                if str(int(k)) in {str(t) for t in HERO_ATTR_TYPES} and int(v) > 0
            }
            pool = (int(h.get("level", 1)) // 10) * HERO_ATTR_POOL_PER_10_LEVELS
            total = sum(adds.values())
            if total > pool:
                pool = total  # keep already-allocated points on legacy saves
            if h.get("attr_point") is None:
                h["attr_point"] = max(0, pool - total)
            else:
                h["attr_point"] = max(0, int(h["attr_point"]))
            h["attr_add"] = adds
        # 英雄技能装配：hero["skills"] = [主将技, 固有技能, 额外装配槽...]（按槽位顺序）。
        # 前两个为 HeroFactionRecommend 的固定技能；额外槽由 HeroEquipSkill 1018 追加。
        for h in self.heroes:
            base = [int(s) for s in HERO_SKILLS.get(int(h.get("id", 0)), [])]
            cur = h.get("skills")
            if not isinstance(cur, list) or not cur:
                cur = list(base)
            cur = [int(s) for s in cur if int(s) > 0]
            extras: list[int] = []
            for s in cur:
                if s not in base and s not in extras:
                    extras.append(s)
            # Round 147（D15）：天赋 II「技能修行」激活后第二个装配槽解锁（equip_skill_slots）。
            h["skills"] = base + extras[:equip_skill_slots(h, self)]
        if not self.skills:
            # Learned skills derived from HeroFactionRecommend (hero -> skill ids).
            self.skills = [
                {"id": int(sid), "level": 1, "stage": 1}
                for h in self.heroes
                for sid in HERO_SKILLS.get(int(h.get("id", 0)), [])
            ]
        # Starter roster with real SoldierConfData ids (decrypted SoldierConf_1
        # shard): 101001003 精锐剑士, 102001001 见习枪兵, 103001001 见习骑士,
        # 104001001 见习弓兵.  The client auto-assigns the selected type on login.
        if not self.soldier_counts:
            self.soldier_counts = [
                {"id": 101001003, "in_city": 1500},  # 精锐剑士
                {"id": 102001001, "in_city": 800},   # 见习枪兵
                {"id": 103001001, "in_city": 800},   # 见习骑士
                {"id": 104001001, "in_city": 800},   # 见习弓兵
            ]
        if not self.teams:
            self.teams = [
                {
                    "id": 1,
                    "name": "主力部队",
                    "heroes": [14, 18, 16],
                    "soldier_id": 1,
                    "soldier_num": 1500,
                    "max_soldier_num": 0,
                    "hero_owner_uids": [101001003],
                    "auto_use_hero_skill": True,
                    "auto_add_soldier_when_return": False,
                }
            ]
        if not self.task_status:
            tasks = CHAPTER_TASKS.get(int(self.chapter_id), list(self.chapter_tasks))
            if tasks:
                self.chapter_tasks = list(tasks)
                if int(self.main_task_id) not in tasks:
                    self.main_task_id = int(tasks[0])
            # Sandbox default: the first task of the current chapter is ready to claim.
            self.task_status = {
                str(t): (3 if int(t) == int(self.main_task_id) else 1) for t in self.chapter_tasks
            }
            self.task_reward_status = {
                str(t): (1 if int(t) == int(self.main_task_id) else 0) for t in self.chapter_tasks
            }
        # Upgrade saves created before task conditions existed: the current
        # main task must be Accepted (2), following chapter tasks at least Show (1).
        for t in self.chapter_tasks:
            key = str(t)
            status = int(self.task_status.get(key, 0))
            if t == self.main_task_id and status < 2:
                status = 2
            elif t != self.main_task_id and status < 1:
                status = 1
            self.task_status[key] = status
            self.task_reward_status.setdefault(key, 0)
        # Round 84：旧档迁移——已完成(status=3)且 rewardStatus 缺失/为 0 的任务
        # 视为“可领(1)”。此前存档出现 task_status=3、task_reward_status=0，
        # 客户端显示可领但 204 被服务端拒绝（TASK_NOT_CLAIMABLE → 错误弹窗）。
        for t in self.chapter_tasks:
            key = str(t)
            if int(self.task_status.get(key, 0)) == 3 and int(
                self.task_reward_status.get(key, 0)
            ) not in (1, 2):
                self.task_reward_status[key] = 1

        # Round 129（D11）：英雄经验曲线迁移（旧 flat 300“级内经验” → HeroLvConfigData 累计总经验）。
        # 放在默认英雄播种之后，保证新角色模板（Lv20/15/10 exp=0）也得到累计阈值。
        migrate_hero_exp(self)


class PlayerStore:
    """JSON file per account under data/players (simple, inspectable saves).

    Round 183（I5 稳定性/存档损坏恢复）：
    - 原子写：先写 ``player-<uid>.json.tmp`` 并 fsync，再 ``os.replace`` 覆盖主档；
    - 备份轮转：每次 save 时若现有主档仍是合法 JSON，则把它作为上一份好档写入
      ``player-<uid>.bak.json``（损坏的主档不会覆盖 .bak）；
    - 损坏恢复：load 失败时先把损坏主档隔离为 ``player-<uid>.corrupt-<ts>.json``，再尝试
      用 ``.bak`` 回滚（回滚后立即重写主档）；仅当 .bak 也不可用时才创建新角色（保留旧行为）。
    """

    def __init__(self, data_dir: str | Path) -> None:
        self.dir = Path(data_dir) / "players"
        self.dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[int, Player] = {}

    def _path(self, uid: int) -> Path:
        return self.dir / f"player-{uid}.json"

    def _bak_path(self, uid: int) -> Path:
        return self.dir / f"player-{uid}.bak.json"

    @staticmethod
    def _read_player_file(path: Path) -> "Player":
        """读取并校验一份存档；根节点必须是对象且字段可被 Player 接受。"""
        # utf-8-sig：容忍手工编辑/外部工具写入的 UTF-8 BOM（不把 BOM 误判为损坏）。
        data = json.loads(path.read_text("utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("save root is not a JSON object")
        return Player(**data)

    @staticmethod
    def _quarantine(path: Path, exc: Exception, action: str) -> None:
        """把无法读取的主档复制为时间戳备份；不到万不得已不丢弃任何字节。"""
        ts = int(time.time() * 1000)
        backup = path.with_name(f"{path.stem}.corrupt-{ts}.json")
        n = 1
        while backup.exists():
            backup = path.with_name(f"{path.stem}.corrupt-{ts}-{n}.json")
            n += 1
        try:
            backup.write_bytes(path.read_bytes())
            print(
                f"[player_store] failed to load {path.name} ({exc}); "
                f"corrupt copy saved to {backup.name}; {action}",
                flush=True,
            )
        except OSError:
            print(f"[player_store] failed to load {path.name} ({exc}); backup failed; {action}", flush=True)

    def get_or_create(self, uid: int, openid: str, name: str = "本地领主") -> Player:
        player = self._cache.get(uid)
        if player is not None:
            return player
        path = self._path(uid)
        bak = self._bak_path(uid)
        player: Player | None = None
        if path.is_file():
            try:
                player = self._read_player_file(path)
            except Exception as exc:
                # Never silently discard an unreadable save: quarantine it, then try to roll
                # back to the last known-good .bak before falling back to a fresh player.
                self._quarantine(path, exc, "trying backup")
                if bak.is_file():
                    try:
                        player = self._read_player_file(bak)
                        print(
                            f"[player_store] recovered {path.name} from {bak.name} "
                            f"(uid={uid}, heroes={len(player.heroes)})",
                            flush=True,
                        )
                    except Exception as exc2:
                        print(
                            f"[player_store] backup {bak.name} also unreadable ({exc2}); creating a fresh player",
                            flush=True,
                        )
                else:
                    print(
                        f"[player_store] no backup for {path.name}; creating a fresh player",
                        flush=True,
                    )
        elif bak.is_file():
            # Main file missing but a known-good backup exists (e.g. manual delete / interrupted copy).
            try:
                player = self._read_player_file(bak)
                print(
                    f"[player_store] {path.name} missing; recovered from {bak.name} (uid={uid})",
                    flush=True,
                )
            except Exception as exc:
                print(f"[player_store] {path.name} missing and backup unreadable ({exc})", flush=True)
        if player is None:
            player = Player(uid=uid, openid=openid, name=name)
        player.uid = uid
        player.openid = openid
        player.last_login_ms = int(time.time() * 1000)
        migrate_hero_exp(player)  # Round 129（D11）：旧档/新角色模板 → 累计经验曲线
        self._cache[uid] = player
        self.save(player)
        return player

    def save(self, player: Player) -> None:
        path = self._path(player.uid)
        bak = self._bak_path(player.uid)
        # Rotate the previous main save into .bak only when it is still valid JSON, so a
        # corrupt main file can never overwrite the last known-good backup.
        if path.is_file():
            try:
                old = path.read_text("utf-8-sig")
                json.loads(old)
                bak.write_text(old, "utf-8")
            except Exception:
                pass
        tmp = path.with_suffix(".json.tmp")
        payload = json.dumps(asdict(player), ensure_ascii=False, indent=1)
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)

    def reload(self, uid: int) -> Player | None:
        """Drop the cached object and re-read the save file from disk."""
        self._cache.pop(uid, None)
        path = self._path(uid)
        if not path.is_file():
            return None
        try:
            player = self._read_player_file(path)
        except Exception:
            return None
        if migrate_hero_exp(player):
            self.save(player)
        self._cache[uid] = player
        return player


# ---------------------------------------------------------------------------
# Economy / building rules (server-side; client config is encrypted so these
# starter values are intentionally simple and tuned for a single-player game).
# ---------------------------------------------------------------------------
def _center_building(p: Player) -> dict[str, Any] | None:
    for b in p.buildings:
        if int(b.get("type", 0)) == 201:
            return b
    return None


def resource_cap(p: Player) -> int:
    center = _center_building(p)
    level = int(center.get("level", 1)) if center else int(p.castle_level or 1)
    # Real warehouse cap = 城镇中心 buff 1252 (BUFFER_ID_WAREHOUSE_LIMIT) from
    # CityBuildingLevelUpConfData: Lv10=180万, Lv11=200万, Lv12=250万, Lv13=300万,
    # Lv14=400万, Lv15=600万, Lv16=700万 ... Lv20=1100万.
    cap = building_buff_values(201, level).get(BUFFER_ID_WAREHOUSE_LIMIT)
    if cap and cap > 0:
        return int(round(cap))
    # Fallback for saves without config rows.
    if level <= 12:
        return max(1_500_000, 2_500_000 - 500_000 * (12 - level))
    if level == 13:
        return 3_000_000
    return 4_000_000 + 1_000_000 * (level - 14)


def copper_per_hour(p: Player) -> float:
    info = p.resources.get(str(COPPER_RESOURCE_ID), {})
    return float(info.get("rate", 0.0)) * 20.0


def tax_copper_amount(p: Player) -> int:
    """Single paid tax collection: 4h of copper output x (1 + tax bonus)."""
    return int(round(TAX_COPPER_BASE_HOURS * copper_per_hour(p) * (1.0 + TAX_COPPER_BASE_BONUS)))


def recalc_derived(p: Player) -> None:
    center = _center_building(p)
    if center is not None:
        p.castle_level = int(center.get("level", 1))
    p.territory_power = sum(int(b.get("level", 0)) * 25 for b in p.buildings)
    # 注意：p.power 只存建筑基础战力；发展方略每节点 +1000 的加成在 _power_info 发射时叠加
    # （lord_skill_power_bonus），避免 recalc 覆盖或重复计入。
    p.power = 50_000 + sum(int(b.get("level", 0)) * 7345 for b in p.buildings)
    p.building_power = building_prosperity_total(p)


# 繁荣度: client reads powerInfo.modulePower[GMI_CityBuildingManager=1003].power.
# Per-level values are sandbox approximations anchored to observed client deltas
# (城镇中心 Lv12->13 +5900, 伐木场 Lv10->11 +130, 大使馆/金矿场 +180/+20).
PROSPERITY_PER_LEVEL: dict[int, int] = {
    201: 5900,  # 城镇中心
    208: 1300,  # 城堡
    203: 320,   # 磨坊
    204: 130,   # 伐木场
    205: 320,   # 采石场
    207: 130,   # 农田
    202: 130,   # 民居
    206: 320,   # 兵营
    400: 130,   # 仓库
    231: 130,   # 市集
}


def building_prosperity_total(p: Player) -> int:
    return sum(
        int(b.get("level", 1)) * PROSPERITY_PER_LEVEL.get(int(b.get("type", 0)), 100)
        for b in p.buildings
    )


def upgrade_duration_sec(building: dict[str, Any]) -> int:
    """Real build time from CityBuildingLevelUpConfData (row of the target level)."""
    level = max(1, int(building.get("level", 1)))
    btype = int(building.get("type", 0))
    row = building_levelup_row(btype, level + 1)
    if row and int(row.get("cost_sec", 0) or 0) > 0:
        return int(row["cost_sec"])
    # Fallback for sandbox building types without config rows (207/208/231/400).
    if btype == 201:
        return {10: 14_400, 11: 56_402}.get(level, 56_402 + max(0, level - 11) * 24_000)
    return 1573 + max(0, level - 10) * 763


def upgrade_block_reason(p: Player, building: dict[str, Any]) -> str:
    """Requirement gate from config: 繁荣度 (needBuildingPower) before upgrading."""
    row = building_levelup_row(int(building.get("type", 0)), int(building.get("level", 1)) + 1)
    if not row:
        return ""
    need_power = int(row.get("need_building_power", 0) or 0)
    if need_power > 0 and building_prosperity_total(p) < need_power:
        return "BUILDING_POWER_NOT_ENOUGH"
    return ""


def _queue_event(p: Player, building_id: int) -> dict[str, Any] | None:
    for e in p.build_queue:
        if int(e.get("building_id", 0)) == int(building_id):
            return e
    return None


def start_building_upgrade(p: Player, building_id: int, now_ms: int | None = None) -> tuple[bool, str, dict[int, int], dict[str, Any] | None]:
    """Schedule a normal (timed) upgrade on a free build queue slot."""
    if _queue_event(p, building_id) is not None:
        return False, "BUILDING_IN_QUEUE", {}, None
    if len(p.build_queue) >= int(p.queue_slots):
        return False, "BUILD_QUEUE_FULL", {}, None
    building = next((b for b in p.buildings if int(b.get("id", 0)) == building_id), None)
    if building is None:
        return False, "BUILDING_NOT_FOUND", {}, None
    reason = upgrade_block_reason(p, building)
    if reason:
        return False, reason, {}, None
    cost = upgrade_cost(building)
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", cost, None
    _consume_resources(p, cost)
    now = int(time.time() * 1000) if now_ms is None else now_ms
    used_slots = {int(e.get("queue_id", 0)) for e in p.build_queue}
    slot = next((i for i in range(1, int(p.queue_slots) + 1) if i not in used_slots), None)
    if slot is None:
        return False, "BUILD_QUEUE_FULL", {}, None
    event = {
        "queue_id": int(slot),
        "building_id": int(building_id),
        "start_ms": now,
        "end_ms": now + upgrade_duration_sec(building) * 1000,
        "speed_up_ms": 0,
        "target_level": int(building.get("level", 1)) + 1,
        "cost": {str(k): int(v) for k, v in cost.items()},
    }
    p.next_queue_id = max(int(p.next_queue_id), int(slot) + 1)
    p.build_queue.append(event)
    return True, "", cost, event


def finish_due_queues(p: Player, now_ms: int | None = None) -> list[dict[str, Any]]:
    """Complete all queue events whose end time has been reached."""
    now = int(time.time() * 1000) if now_ms is None else now_ms
    done: list[dict[str, Any]] = []
    remaining: list[dict[str, Any]] = []
    for e in p.build_queue:
        ready_at = int(e.get("end_ms", 0)) - int(e.get("speed_up_ms", 0))
        if ready_at <= now:
            building = next(
                (b for b in p.buildings if int(b.get("id", 0)) == int(e.get("building_id", 0))), None
            )
            if building is not None:
                building["level"] = int(e.get("target_level", int(building.get("level", 1)) + 1))
                done.append(e)
            else:
                done.append(e)
        else:
            remaining.append(e)
    if done:
        p.build_queue = remaining
        promote_ready_queue(p, now)
        recalc_derived(p)
    return done


READY_QUEUE_LIMIT = 5  # 更新记录：建筑与城堡设施各可预约 5 个（沙盒取 5）
READY_QUEUE_BASE_ID = 101  # ready queue slot/event ids: 101..105 (no clash with build slots 1..N)
READY_QUEUE_TYPE = 72  # CityQueueType.CQT_BuildingReady
# The client treats a Busy CQT_BuildingReady slot as a finishable queue and sends
# CityEventFinish(145) once its event end time is due.  An appointment waits for
# a free build slot (hours to days), so keep start/end well in the future; the
# server promotes it on its own tick when a build queue completes.  The ready
# card in Menu_EntityBuild does not display this countdown.
READY_QUEUE_HOLD_MS = 30 * 24 * 3600 * 1000


def _refund_resources(p: Player, cost: dict[int, int]) -> None:
    for rid, amount in cost.items():
        info = p.resources.get(str(rid))
        if info is not None:
            info["stock"] = min(float(resource_cap(p)), float(info.get("stock", 0.0)) + int(amount))


def _spend_copper(p: Player, amount: int) -> bool:
    """Spend 帝国币 (CT_Copper=2), keeping RT_Copper resource #7 in sync.

    settle_resources() mirrors resource #7 stock back into coins[2] on every
    tick, so deducting only the coin entry would be refunded on the next tick.
    """
    amount = int(amount)
    if amount <= 0:
        return True
    coin_key = str(COIN_COPPER)
    res = p.resources.get(str(COPPER_RESOURCE_ID))
    if int(p.coins.get(coin_key, 0)) < amount:
        return False
    if res is not None and float(res.get("stock", 0.0)) < amount:
        return False
    p.coins[coin_key] = int(p.coins.get(coin_key, 0)) - amount
    if res is not None:
        res["stock"] = float(res.get("stock", 0.0)) - amount
    return True


def enqueue_ready_upgrade(
    p: Player, building_id: int, now_ms: int | None = None
) -> tuple[bool, str, dict[int, int], dict[str, Any] | None]:
    """预约升级：队列已满时把建筑放入 ready queue（cityEventBuildingReady）。

    资源在预约时扣除；取消预约（CityEventCancel 929）退款，资源不足时拒绝。
    """
    if _queue_event(p, building_id) is not None:
        return False, "BUILDING_IN_QUEUE", {}, None
    if any(int(e.get("building_id", 0)) == int(building_id) for e in p.ready_queue):
        return False, "BUILDING_IN_QUEUE", {}, None
    if len(p.ready_queue) >= READY_QUEUE_LIMIT:
        return False, "READY_QUEUE_FULL", {}, None
    building = next((b for b in p.buildings if int(b.get("id", 0)) == int(building_id)), None)
    if building is None:
        return False, "BUILDING_NOT_FOUND", {}, None
    reason = upgrade_block_reason(p, building)
    if reason:
        return False, reason, {}, None
    cost = upgrade_cost(building)
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", cost, None
    _consume_resources(p, cost)
    now = int(time.time() * 1000) if now_ms is None else now_ms
    used_ids = {int(e.get("id", 0)) for e in p.ready_queue}
    slot_id = next(
        (i for i in range(READY_QUEUE_BASE_ID, READY_QUEUE_BASE_ID + READY_QUEUE_LIMIT) if i not in used_ids),
        None,
    )
    if slot_id is None:
        return False, "READY_QUEUE_FULL", {}, None
    entry = {
        "id": int(slot_id),
        "building_id": int(building_id),
        "target_level": int(building.get("level", 1)) + 1,
        "cost": {str(k): int(v) for k, v in cost.items()},
        "update_time_ms": now,
        "start_ms": now,
        "end_ms": now + READY_QUEUE_HOLD_MS,
    }
    p.next_ready_id = max(int(p.next_ready_id), int(slot_id) + 1)
    p.ready_queue.append(entry)
    return True, "", cost, entry


def promote_ready_queue(p: Player, now_ms: int | None = None) -> list[dict[str, Any]]:
    """Move earliest ready-queue entries into free busy slots and start them."""
    now = int(time.time() * 1000) if now_ms is None else now_ms
    promoted: list[dict[str, Any]] = []
    while p.ready_queue:
        used_slots = {int(e.get("queue_id", 0)) for e in p.build_queue}
        slot = next((i for i in range(1, int(p.queue_slots) + 1) if i not in used_slots), None)
        if slot is None:
            break
        entry = p.ready_queue.pop(0)
        building = next(
            (b for b in p.buildings if int(b.get("id", 0)) == int(entry.get("building_id", 0))), None
        )
        if building is None:
            continue
        event = {
            "queue_id": int(slot),
            "building_id": int(entry["building_id"]),
            "start_ms": now,
            "end_ms": now + upgrade_duration_sec(building) * 1000,
            "speed_up_ms": 0,
            "target_level": int(building.get("level", 1)) + 1,
            "cost": {str(k): int(v) for k, v in (entry.get("cost") or {}).items()},
            "from_ready_id": int(entry.get("id", 0)),
        }
        p.build_queue.append(event)
        p.next_queue_id = max(int(p.next_queue_id), int(slot) + 1)
        promoted.append(event)
    return promoted


def settle_resources(p: Player, now_ms: int | None = None) -> bool:
    """Accrue resource stock from each resource's rate (per hour, x20 to match
    the client's displayed +N/h).  Returns True when any stock changed."""
    now = int(time.time() * 1000) if now_ms is None else now_ms
    if ensure_daily_reset(p, now):
        return True
    if not p.last_settle_ms:
        p.last_settle_ms = now
        return False
    dt_hours = max(0, now - p.last_settle_ms) / 3_600_000.0
    if dt_hours <= 0:
        return False
    p.last_settle_ms = now
    cap = resource_cap(p)
    changed = False
    for rid in ALL_RESOURCE_IDS:
        info = p.resources.get(str(rid))
        if not info:
            continue
        # 发展方略产量加成（50201 食物/50202 木材/50501 石头/50502 黄金 +N/小时）计入结算
        rate = float(info.get("rate", 0.0)) + lord_skill_production_rate_bonus(p, rid)
        old = float(info.get("stock", 0.0))
        new = old + rate * 20.0 * dt_hours
        if rid != COPPER_RESOURCE_ID:
            new = min(float(cap), new)
        if new > old + 1e-9:
            info["stock"] = new
            if rid == COPPER_RESOURCE_ID:
                p.coins[str(COIN_COPPER)] = int(new)
            changed = True
    return changed


def ensure_daily_reset(p: Player, now_ms: int | None = None) -> bool:
    """Reset daily tax/trade counters when the local calendar day changes."""
    now = int(time.time() * 1000) if now_ms is None else now_ms
    key = time.strftime("%Y-%m-%d", time.localtime(now / 1000))
    if p.daily_reset_date == key:
        return False
    p.daily_reset_date = key
    p.free_tax_today = 0
    p.paid_tax_today = 0
    p.trade_used_today = 0
    p.special_trade_used_today = 0
    return True


def peasant_count(p: Player) -> int:
    return PEASANT_BASE_COUNT + int(p.peasant_bonus)


def start_peasant_training(p: Player, cnt: int, now_ms: int | None = None) -> tuple[bool, str, dict[str, Any] | None]:
    """Start a timed peasant-training event (client shows countdown + remaining)."""
    now = int(time.time() * 1000) if now_ms is None else now_ms
    if cnt <= 0:
        return False, "BAD_COUNT", None
    if p.peasant_train_queue:
        return False, "PEASANT_TRAINING_BUSY", None
    current = peasant_count(p)
    if current + cnt > PEASANT_CAPACITY:
        return False, "PEASANT_FULL", None
    cost = cnt * PEASANT_TRAIN_FOOD_PER_UNIT
    food = p.resources.get("2")
    if food is None or float(food.get("stock", 0.0)) < cost:
        return False, "FOOD_NOT_ENOUGH", None
    food["stock"] = float(food["stock"]) - cost
    event = {
        "id": 1,
        "start_ms": now,
        "total": int(cnt),
        "finish": 0,
        "single_ms": int(round(PEASANT_TRAIN_SECONDS_PER * 1000)),
    }
    p.peasant_train_queue = [event]
    return True, "", event


def advance_peasant_training(p: Player, now_ms: int | None = None) -> list[dict[str, Any]]:
    """Update training progress; move finished peasants into peasant_bonus.
    Returns the events that completed this call."""
    now = int(time.time() * 1000) if now_ms is None else now_ms
    if not p.peasant_train_queue:
        return []
    done: list[dict[str, Any]] = []
    remaining: list[dict[str, Any]] = []
    for e in p.peasant_train_queue:
        total = int(e.get("total", 0))
        single = max(1, int(e.get("single_ms", 1)))
        elapsed = max(0, now - int(e.get("start_ms", now)))
        finish = min(total, elapsed // single)
        e["finish"] = int(finish)
        if elapsed >= total * single:
            p.peasant_bonus = int(p.peasant_bonus) + total
            done.append(e)
        else:
            remaining.append(e)
    p.peasant_train_queue = remaining
    return done


def total_soldiers(p: Player) -> int:
    """All soldiers currently in the city (inventory), across all types."""
    return sum(int(s.get("in_city", 0)) for s in p.soldier_counts)


def _training_remaining(p: Player) -> int:
    return sum(max(0, int(e.get("soldier_num", 0)) - int(e.get("gather_num", 0))) for e in p.soldier_train_queue)


def _add_soldiers(p: Player, soldier_id: int, count: int) -> None:
    if count <= 0:
        return
    for s in p.soldier_counts:
        if int(s.get("id", 0)) == int(soldier_id):
            s["in_city"] = int(s.get("in_city", 0)) + int(count)
            return
    p.soldier_counts.append({"id": int(soldier_id), "in_city": int(count)})


def start_soldier_training(
    p: Player, building_id: int, soldier_id: int, number: int, now_ms: int | None = None
) -> tuple[bool, str, dict[int, int], dict[str, Any] | None]:
    """Start training `number` soldiers of `soldier_id` in the matching barracks.

    Costs/time come from SoldierConfData (server/soldier_train.json); training
    consumes resources up front and produces one soldier every `cost_sec`
    seconds.  Only one training queue per barracks type (CQT_ShieldTraining=5,
    CQT_SpearTraining=8, CQT_StableTraining=7, CQT_ArcheryTraining=6) runs at a
    time; its queueID equals the queue type.
    """
    number = int(number)
    row = soldier_train_row(soldier_id)
    if row is None:
        return False, "SOLDIER_NOT_TRAINABLE", {}, None
    if number <= 0:
        return False, "BAD_COUNT", {}, None
    building = next((b for b in p.buildings if int(b.get("id", 0)) == int(building_id)), None)
    if building is None:
        return False, "BUILDING_NOT_FOUND", {}, None
    if int(building.get("type", 0)) != int(row.get("need_building_type", 0)):
        return False, "WRONG_BARRACKS", {}, None
    if int(building.get("level", 0)) < int(row.get("need_building_level", 0)):
        return False, "BARRACK_LEVEL_NOT_ENOUGH", {}, None
    queue_type = int(row.get("queue_type", 0))
    existing = next((e for e in p.soldier_train_queue if int(e.get("queue_type", 0)) == queue_type), None)
    if existing is not None and (
        int(existing.get("building_id", 0)) != int(building_id)
        or int(existing.get("soldier_id", 0)) != int(soldier_id)
    ):
        return False, "TRAINING_IN_PROGRESS", {}, None
    # 屯兵上限: total soldiers in city + already queued (not yet gathered) + new.
    # 发展方略 3012（如 60102 空间管理 +1000）提高屯兵上限（与 client_buffer_cache 同值）。
    training_cap = int(ARMY_TRAININGCAPACITY + lord_skill_attr_sum(p, BUFFER_ID_ARMY_TRAININGCAPACITY))
    if total_soldiers(p) + _training_remaining(p) + number > training_cap:
        return False, "SOLDIER_LIMIT_REACHED", {}, None
    cost = {int(k): int(v) * number for k, v in (row.get("cost") or {}).items() if int(v) > 0}
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", cost, None
    _consume_resources(p, cost)
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    # 发展方略 3000 训练速度（如 60101 野外集训 +10%）：单兵时长 = 基础时长 / (1 + 加成)
    speed_bonus = max(0.0, lord_skill_attr_sum(p, LORD_SKILL_TRAINING_SPEED_ATTR))
    single_ms = max(1, int(round(float(row.get("cost_sec", 1)) * 1000 / (1.0 + speed_bonus))))
    if existing is not None:
        # Another train request while this queue is active extends it (adds
        # soldiers and appends time/cost) instead of failing the click.
        existing["soldier_num"] = int(existing.get("soldier_num", 0)) + number
        existing["end_ms"] = int(existing.get("end_ms", now)) + number * single_ms
        old_cost = existing.get("cost") or {}
        for k, v in cost.items():
            old_cost[str(k)] = int(old_cost.get(str(k), 0)) + int(v)
        existing["cost"] = old_cost
        return True, "", cost, existing
    event = {
        "id": queue_type,
        "queue_type": queue_type,
        "building_id": int(building_id),
        "soldier_id": int(soldier_id),
        "soldier_num": number,
        "gather_num": 0,
        "start_ms": now,
        "last_gather_ms": now,
        "end_ms": now + number * single_ms,
        "single_ms": single_ms,
        "speed_up_ms": 0,
        "cost": {str(k): int(v) for k, v in cost.items()},
    }
    p.soldier_train_queue.append(event)
    return True, "", cost, event


def advance_soldier_training(p: Player, now_ms: int | None = None) -> list[dict[str, Any]]:
    """Gather finished soldiers from active training queues (called by tick and
    GatherTrainingSoldier 619).  Returns the list of queues that progressed."""
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    if not p.soldier_train_queue:
        return []
    progressed: list[dict[str, Any]] = []
    remaining_queues: list[dict[str, Any]] = []
    for e in p.soldier_train_queue:
        total = int(e.get("soldier_num", 0))
        gathered = int(e.get("gather_num", 0))
        single = max(1, int(e.get("single_ms", 1)))
        last = int(e.get("last_gather_ms", e.get("start_ms", now)))
        done = min(max(0, total - gathered), max(0, now - last) // single)
        if done > 0:
            gathered += done
            e["gather_num"] = gathered
            e["last_gather_ms"] = last + done * single
            _add_soldiers(p, int(e.get("soldier_id", 0)), done)
            progressed.append({"id": int(e.get("id", 0)), "soldier_id": int(e.get("soldier_id", 0)), "trained": done, "gather_num": gathered, "soldier_num": total})
        if gathered >= total:
            e["completed"] = True
        else:
            remaining_queues.append(e)
    p.soldier_train_queue = remaining_queues
    return progressed


def cancel_soldier_training(p: Player, queue_id: int) -> tuple[dict[str, Any] | None, dict[int, int]]:
    """Cancel a training queue: refund the untrained share of the cost and keep
    already-gathered soldiers."""
    entry = next((e for e in p.soldier_train_queue if int(e.get("id", 0)) == int(queue_id)), None)
    if entry is None:
        return None, {}
    total = max(1, int(entry.get("soldier_num", 0)))
    untrained = max(0, total - int(entry.get("gather_num", 0)))
    refund: dict[int, int] = {}
    for k, v in (entry.get("cost") or {}).items():
        amount = int(v) * untrained // total
        if amount > 0:
            refund[int(k)] = amount
    _refund_resources(p, refund)
    p.soldier_train_queue = [e for e in p.soldier_train_queue if e is not entry]
    return entry, refund


# ---- castle facilities research (城堡设施, M2) ------------------------------
CASTLE_TECH_QUEUE_TYPE = 18  # CityQueueType.CQT_CastleTechResearch
CASTLE_TECH_READY_TYPE = 73  # CityQueueType.CQT_CastleTechResearchReady
CASTLE_TECH_BUILDING_TYPE = 208  # CityElementType.CET_CASTLE (the 城堡 building)
CASTLE_TECH_INSTANT_COIN = 18  # 立刻升级: 帝国币(CT_Copper=2), fixed in story 1004
CASTLE_TECH_READY_LIMIT = 5  # 更新记录：建筑与城堡设施各可预约 5 个
CASTLE_TECH_READY_BASE_ID = 201  # ready slot / event ids 201..205 (no clash with building 101..105)
CASTLE_TECH_READY_HOLD_MS = 30 * 24 * 3600 * 1000  # far-future end like the building ready queue


def castle_tech_level(p: Player, tech_id: int) -> int:
    return int(p.castle_tech.get(str(int(tech_id)), 0))


def castle_tech_max_level(tech_id: int) -> int:
    return int((CASTLE_TECH_META.get(str(int(tech_id))) or {}).get("max_level", 0))


def castle_tech_researching(p: Player, tech_id: int | None = None) -> dict[str, Any] | None:
    for e in p.castle_tech_queue:
        if tech_id is None or int(e.get("tech_id", 0)) == int(tech_id):
            return e
    return None


def castle_tech_effects(p: Player) -> dict[int, float]:
    """Active facility effects: attr_id -> total value at the researched level.

    CastleTechConfData effect values are CUMULATIVE for the level (101 Lv1
    +2000 出征上限, Lv2 +4000, ... Lv15 +40000 — the panel shows 0→2000 then
    2000→4000), so take the row of the current researched level per tech rather
    than summing all levels.  Different techs contributing to the same attr are
    added together.
    """
    out: dict[int, float] = {}
    for tech_id, level in p.castle_tech.items():
        lv = int(level)
        if lv <= 0:
            continue
        row = castle_tech_row(int(tech_id), lv)
        if not row or row.get("effect_attr") is None:
            continue
        attr = int(row["effect_attr"])
        out[attr] = out.get(attr, 0.0) + float(row.get("effect_value") or 0.0)
    return out


def castle_tech_march_limit(p: Player) -> int:
    """6001 BUFFER_ID_VN_MARCHSOLDIERLIMIT (部队出征上限), sum of researched levels."""
    return int(round(castle_tech_effects(p).get(6001, 0.0)))


def hero_castle_tech_bonus(p: Player, hero_id: int) -> dict[int, float]:
    """Castle-facility bonuses for one hero: {hero attr type -> flat value}.

    Attr types follow proto_HeroProperty: 1 武力, 2 守备, 3 谋略, 4 摧城.
    GameBufferId mapping from CastleTechConfData field 34:
      30220 ALLHERO_FORCE / 30230 ALLHERO_DEFENCE / 30240 ALLHERO_STRATEGY
      30221 BRAVERYHERO_FORCE / 30222 CONTROLHERO_FORCE / 30223 STRATEGYHERO_FORCE
      (the BRAVERY/CONTROL/STRATEGY hero bonuses add to 武力+守备+谋略, per the
       in-game text "勇武型英雄武力、守备和谋略").
    """
    eff = castle_tech_effects(p)
    bonus = {
        1: eff.get(30220, 0.0),
        2: eff.get(30230, 0.0),
        3: eff.get(30240, 0.0),
        4: 0.0,
    }
    htype = HERO_TYPE_BY_ID.get(int(hero_id))
    type_key = {HERO_TYPE_BRAVERY: 30221, HERO_TYPE_BALANCE: 30222, HERO_TYPE_STRATEGY: 30223}.get(htype)
    if type_key:
        tv = eff.get(type_key, 0.0)
        for a in (1, 2, 3):
            bonus[a] += tv
    return bonus


def arm_type_of_soldier(soldier_id: int) -> int:
    """SoldierConfData id -> arm type 1 剑士 / 2 枪兵 / 3 骑士 / 4 弓兵 (0 unknown).

    101001003 精锐剑士, 102001001 见习枪兵, 103001001 见习骑士, 104001001 见习弓兵.
    The starter preset-team stores soldier_id=1; treat that legacy placeholder as
    剑士 (the starter team is 精锐剑士), as do the empty/unknown ids.
    """
    sid = int(soldier_id or 0)
    prefix = sid // 1_000_000 if sid >= 1_000_000 else 0
    mapping = {101: 1, 102: 2, 103: 3, 104: 4}
    if prefix in mapping:
        return mapping[prefix]
    return 1 if sid in (0, 1) else 0


def castle_tech_arm_mods(p: Player, soldier_id: int) -> tuple[float, float]:
    """(attack_percent, defense_percent) for an army of this soldier type.

    401-404 兵种攻击 +1.5%/级 (20001..20004), 701-704 兵种防御 +1.5%/级
    (20031..20034).  Returned as fractions (0.03 == +3%).
    """
    arm = arm_type_of_soldier(soldier_id)
    if arm == 0:
        return 0.0, 0.0
    eff = castle_tech_effects(p)
    attack = eff.get(20000 + arm, 0.0)      # 20001 sword / 20002 spear / 20003 knight / 20004 bow
    defense = eff.get(20030 + arm, 0.0)     # 20031 sword / 20032 spear / 20033 knight / 20034 bow
    return float(attack), float(defense)


def start_castle_tech_research(
    p: Player,
    tech_id: int,
    building_id: int,
    is_one_click: bool = False,
    now_ms: int | None = None,
    allow_while_busy: bool = False,
) -> tuple[bool, str, dict[int, int], dict[str, Any] | None]:
    """Research the next level of a castle facility (ResearchTech 202).

    Cost/time come from the story-1004 CastleTechConfData replace table.  The
    requirement row (field 7) is the town center (201) level.  Only one research
    runs at a time (queue 18, CQT_CastleTechResearch); `is_one_click` finishes
    immediately for a fixed 18 帝国币 (CT_Copper) on top of the resources.
    """
    tech_id = int(tech_id)
    building_id = int(building_id)
    current = castle_tech_level(p, tech_id)
    row = castle_tech_row(tech_id, current + 1)
    if row is None:
        if castle_tech_row(tech_id, 1) is None:
            return False, "TECH_NOT_FOUND", {}, None
        return False, "TECH_MAX_LEVEL", {}, None
    building = next((b for b in p.buildings if int(b.get("id", 0)) == building_id), None)
    if building is None:
        return False, "BUILDING_NOT_FOUND", {}, None
    if int(building.get("type", 0)) != CASTLE_TECH_BUILDING_TYPE:
        return False, "WRONG_BUILDING", {}, None
    need_type = int(row.get("need_building_type") or 0)
    need_level = int(row.get("need_building_level") or 0)
    if need_type and need_level:
        req = next((b for b in p.buildings if int(b.get("type", 0)) == need_type), None)
        if req is None or int(req.get("level", 0)) < need_level:
            return False, "NEED_BUILDING_LEVEL", {}, None
    if castle_tech_researching(p, tech_id) is not None:
        return False, "TECH_RESEARCHING", {}, None
    if p.castle_tech_queue and not (is_one_click and allow_while_busy):
        return False, "TECH_QUEUE_BUSY", {}, None
    cost = {int(k): int(v) for k, v in (row.get("cost") or {}).items() if int(v) > 0}
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", cost, None
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    cost_json = {str(k): int(v) for k, v in cost.items()}
    if is_one_click:
        coin_cost = int(row.get("instant_coin", CASTLE_TECH_INSTANT_COIN) or CASTLE_TECH_INSTANT_COIN)
        if not _spend_copper(p, coin_cost):
            return False, "COIN_NOT_ENOUGH", cost, None
        _consume_resources(p, cost)
        p.castle_tech[str(tech_id)] = current + 1
        event = {
            "id": CASTLE_TECH_QUEUE_TYPE,
            "queue_type": CASTLE_TECH_QUEUE_TYPE,
            "tech_id": tech_id,
            "building_id": building_id,
            "level": current + 1,
            "start_ms": now,
            "end_ms": now,
            "speed_up_ms": 0,
            "cost": cost_json,
            "coin_cost": coin_cost,
            "completed": True,
            "instant": True,
        }
        return True, "", cost, event
    _consume_resources(p, cost)
    duration_ms = max(1, int(row.get("cost_sec", 1))) * 1000
    event = {
        "id": CASTLE_TECH_QUEUE_TYPE,
        "queue_type": CASTLE_TECH_QUEUE_TYPE,
        "tech_id": tech_id,
        "building_id": building_id,
        "level": current + 1,
        "start_ms": now,
        "end_ms": now + duration_ms,
        "speed_up_ms": 0,
        "cost": cost_json,
    }
    p.castle_tech_queue.append(event)
    return True, "", cost, event


def advance_castle_tech(p: Player, now_ms: int | None = None) -> list[dict[str, Any]]:
    """Complete castle facility research whose end time (minus speed-up) passed."""
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    if not p.castle_tech_queue:
        return []
    done: list[dict[str, Any]] = []
    remaining: list[dict[str, Any]] = []
    for e in p.castle_tech_queue:
        ready_at = int(e.get("end_ms", 0)) - int(e.get("speed_up_ms", 0))
        if ready_at <= now:
            tid = str(int(e.get("tech_id", 0)))
            p.castle_tech[tid] = max(int(p.castle_tech.get(tid, 0)), int(e.get("level", 0)))
            done.append(e)
        else:
            remaining.append(e)
    if done:
        p.castle_tech_queue = remaining
        if not p.castle_tech_queue and p.castle_tech_ready:
            promote_castle_tech_ready(p, now)
    return done


def cancel_castle_tech(p: Player, queue_id: int) -> tuple[dict[str, Any] | None, dict[int, int]]:
    """Cancel an active research and refund its resources."""
    entry = next((e for e in p.castle_tech_queue if int(e.get("id", 0)) == int(queue_id)), None)
    if entry is None:
        return None, {}
    refund = {int(k): int(v) for k, v in (entry.get("cost") or {}).items()}
    _refund_resources(p, refund)
    p.castle_tech_queue = [e for e in p.castle_tech_queue if e is not entry]
    return entry, refund


def reserve_castle_tech(
    p: Player, tech_id: int, building_id: int, now_ms: int | None = None
) -> tuple[bool, str, dict[int, int], dict[str, Any] | None]:
    """预约研究：已有一个设施在研究中时，把下一个设施放进 5 个预约槽
    (CQT_CastleTechResearchReady=73, cityEventTechResearchReady 27)。资源在预约时
    扣除；取消预约退款；当前研究结束后由 promote_castle_tech_ready 自动晋升。
    """
    tech_id = int(tech_id)
    building_id = int(building_id)
    active = castle_tech_researching(p)
    if active is None:
        return False, "TECH_QUEUE_FREE", {}, None
    building = next((b for b in p.buildings if int(b.get("id", 0)) == building_id), None)
    if building is None:
        return False, "BUILDING_NOT_FOUND", {}, None
    if int(building.get("type", 0)) != CASTLE_TECH_BUILDING_TYPE:
        return False, "WRONG_BUILDING", {}, None
    if any(int(e.get("tech_id", 0)) == tech_id for e in p.castle_tech_ready):
        return False, "TECH_ALREADY_READY", {}, None
    if len(p.castle_tech_ready) >= CASTLE_TECH_READY_LIMIT:
        return False, "READY_QUEUE_FULL", {}, None
    base = castle_tech_level(p, tech_id)
    if int(active.get("tech_id", 0)) == tech_id and int(active.get("level", 0)) > base:
        base = int(active.get("level", 0))
    row = castle_tech_row(tech_id, base + 1)
    if row is None:
        if castle_tech_row(tech_id, 1) is None:
            return False, "TECH_NOT_FOUND", {}, None
        return False, "TECH_MAX_LEVEL", {}, None
    need_type = int(row.get("need_building_type") or 0)
    need_level = int(row.get("need_building_level") or 0)
    if need_type and need_level:
        req = next((b for b in p.buildings if int(b.get("type", 0)) == need_type), None)
        if req is None or int(req.get("level", 0)) < need_level:
            return False, "NEED_BUILDING_LEVEL", {}, None
    cost = {int(k): int(v) for k, v in (row.get("cost") or {}).items() if int(v) > 0}
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", cost, None
    used_ids = {int(e.get("id", 0)) for e in p.castle_tech_ready}
    slot_id = next(
        (i for i in range(CASTLE_TECH_READY_BASE_ID, CASTLE_TECH_READY_BASE_ID + CASTLE_TECH_READY_LIMIT) if i not in used_ids),
        None,
    )
    if slot_id is None:
        return False, "READY_QUEUE_FULL", {}, None
    _consume_resources(p, cost)
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    entry = {
        "id": int(slot_id),
        "tech_id": tech_id,
        "building_id": building_id,
        "level": base + 1,
        "cost": {str(k): int(v) for k, v in cost.items()},
        "start_ms": now,
        "update_time_ms": now,
        "end_ms": now + CASTLE_TECH_READY_HOLD_MS,
    }
    p.castle_tech_ready.append(entry)
    return True, "", cost, entry


def promote_castle_tech_ready(p: Player, now_ms: int | None = None) -> list[dict[str, Any]]:
    """晋升最早的一条预约研究为进行中（当前研究结束/取消后调用）。"""
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    promoted: list[dict[str, Any]] = []
    while p.castle_tech_ready and not p.castle_tech_queue:
        entry = p.castle_tech_ready.pop(0)
        row = castle_tech_row(int(entry.get("tech_id", 0)), int(entry.get("level", 0)))
        if row is None:
            continue
        duration_ms = max(1, int(row.get("cost_sec", 1))) * 1000
        event = {
            "id": CASTLE_TECH_QUEUE_TYPE,
            "queue_type": CASTLE_TECH_QUEUE_TYPE,
            "tech_id": int(entry["tech_id"]),
            "building_id": int(entry.get("building_id", 0)),
            "level": int(entry.get("level", 0)),
            "start_ms": now,
            "end_ms": now + duration_ms,
            "speed_up_ms": 0,
            "cost": {str(k): int(v) for k, v in (entry.get("cost") or {}).items()},
            "from_ready_id": int(entry.get("id", 0)),
        }
        p.castle_tech_queue.append(event)
        promoted.append(event)
    return promoted


def cancel_castle_tech_ready(p: Player, ready_id: int) -> tuple[dict[str, Any] | None, dict[int, int]]:
    """取消预约研究：全额退还预约时扣除的资源，不改变已研究等级。"""
    entry = next((e for e in p.castle_tech_ready if int(e.get("id", 0)) == int(ready_id)), None)
    if entry is None:
        return None, {}
    refund = {int(k): int(v) for k, v in (entry.get("cost") or {}).items()}
    _refund_resources(p, refund)
    p.castle_tech_ready = [e for e in p.castle_tech_ready if e is not entry]
    return entry, refund


def upgrade_cost(building: dict[str, Any]) -> dict[int, int]:
    """Upgrade cost: real CityBuildingLevelUpConfData row for the target level,
    falling back to the legacy 900×level / 30,000×level heuristics for sandbox
    types without config rows.

    Examples from the effective config (base + story-1004 _merge):
    TC(201) Lv11: 300,000 wood/stone/gold; Lv12: 440,000; Lv13: 670,000;
    Lv14: 750,000; Lv15: 850,000; Lv16: 900,000.
    伐木场(204) Lv11: 5,340 wood + 10,800 stone/gold; 磨坊(203) Lv11: 9,000 each.
    """
    level = max(1, int(building.get("level", 1)))
    btype = int(building.get("type", 0))
    row = building_levelup_row(btype, level + 1)
    if row and row.get("cost"):
        return {int(k): int(v) for k, v in row["cost"].items() if int(v) > 0}
    unit = 30_000 if btype == 201 else 900
    amount = unit * level
    return {1: amount, 3: amount, 4: amount}  # wood, stone, gold


def _has_resources(p: Player, cost: dict[int, int]) -> bool:
    for rid, amount in cost.items():
        if float(p.resources.get(str(rid), {}).get("stock", 0.0)) < amount:
            return False
    return True


def _consume_resources(p: Player, cost: dict[int, int]) -> None:
    for rid, amount in cost.items():
        info = p.resources.get(str(rid))
        if info is not None:
            info["stock"] = max(0.0, float(info.get("stock", 0.0)) - amount)


def upgrade_building(p: Player, building_id: int) -> tuple[bool, str, dict[int, int]]:
    building = next((b for b in p.buildings if int(b.get("id", 0)) == building_id), None)
    if building is None:
        return False, "BUILDING_NOT_FOUND", {}
    reason = upgrade_block_reason(p, building)
    if reason:
        return False, reason, {}
    cost = upgrade_cost(building)
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", cost
    _consume_resources(p, cost)
    building["level"] = int(building.get("level", 1)) + 1
    recalc_derived(p)
    return True, "", cost


def create_building(
    p: Player, building_type: int, pos: dict[str, float], sub_type: int = 0
) -> tuple[bool, str, int, dict[int, int]]:
    if building_type <= 0:
        return False, "BAD_BUILDING_TYPE", 0, {}
    max_id = max((int(b.get("id", 0)) for b in p.buildings), default=0)
    new_id = max_id + 1
    # New building = target level 1 row from CityBuildingLevelUpConfData when available.
    row1 = building_levelup_row(int(building_type), 1)
    if row1 and row1.get("cost"):
        cost = {int(k): int(v) for k, v in row1["cost"].items() if int(v) > 0}
    else:
        cost = {1: 50_000, 3: 50_000, 4: 50_000}
    if not _has_resources(p, cost):
        return False, "RESOURCE_NOT_ENOUGH", 0, cost
    _consume_resources(p, cost)
    entry: dict[str, Any] = {
        "id": new_id,
        "type": int(building_type),
        "level": 1,
        "x": float(pos.get("x", 0.0)),
        "y": float(pos.get("y", 0.0)),
        "z": float(pos.get("z", 0.0)),
    }
    if sub_type:
        entry["subType"] = int(sub_type)
    p.buildings.append(entry)
    recalc_derived(p)
    return True, "", new_id, cost


# ---------------------------------------------------------------------------
# protobuf builders
# ---------------------------------------------------------------------------
def _money(p: Player) -> bytes:
    out = bytearray()
    for coin_type, amount in sorted(p.coins.items(), key=lambda kv: int(kv[0])):
        info = proto.vint(1, int(coin_type)) + proto.vint(2, int(amount))
        out += proto.message(10, info)
    return bytes(out)


def _lord_skill_tree_level(p: Player, tree: int) -> int:
    """发展方略某树当前“层等级”：点数 >= 第 N 层门槛的最大 N（0..10，点数累计不消耗）。"""
    pool_key = lord_skill_data.LORD_SKILL_TREES.get(int(tree), ("", ""))[0]
    lsp = p.lord_skill_points if isinstance(getattr(p, "lord_skill_points", None), dict) else {}
    pts = int(lsp.get(pool_key, 0) or 0)
    lvl = 0
    for t in lord_skill_data.LORD_SKILL_TIERS:
        if pts >= int(t):
            lvl += 1
        else:
            break
    return lvl


def _lord_skill_info(p: Player) -> bytes:
    """proto_LordSkillInfo（userAttr.lordInfo(18).lordSkillInfo(3)）：“发展方略”点数池 + 已发展节点。

    客户端 LordDataCtrl（0x3b51cfb1900 L823-837）读取 techSkillPoints(6) /
    cultureSkillPoints(7) / focusSkillPoints(8)；Round 115 起由背包使用
    2020 技术点数 / 2021 文化点数 / 2022 传承点数（UseItem 178，type=80）累加。
    Round 116：skillTreeGroup(5) 按树下发已发展节点 proto_TechSkill{1:id,2:level,4:isEffet}；
    techLevel(9)/cultureLevel(10) = 依据点数门槛推导的层等级（0..10）。
    """
    lsp = p.lord_skill_points if isinstance(getattr(p, "lord_skill_points", None), dict) else {}
    # 552 对 repeated 字段按“合并追加”处理（空列表不会清客户端缓存）：先发
    # skillTreeGroup_is_cleared(4005)=true 清旧缓存，再写当前已发展节点（R116 实机：
    # 256 重置后不清理会残留旧 ✓；学习时也保证缓存与当前列表一致）。
    out = proto.boolean(4005, True) + (
        proto.vint(6, int(lsp.get("techSkillPoints", 0) or 0))
        + proto.vint(7, int(lsp.get("cultureSkillPoints", 0) or 0))
        + proto.vint(8, int(lsp.get("focusSkillPoints", 0) or 0))
    )
    learned = p.lord_skill_learned if isinstance(getattr(p, "lord_skill_learned", None), dict) else {}
    learned_ids = sorted(int(k) for k in learned if str(k).isdigit())
    for tree in (lord_skill_data.LORD_SKILL_TREE_TECH, lord_skill_data.LORD_SKILL_TREE_CULTURE):
        sids = [
            sid
            for sid in learned_ids
            if (lord_skill_data.lord_skill_node(sid) or {}).get("tree") == tree
        ]
        if not sids:
            continue
        skills = b"".join(
            proto.message(
                2,
                proto.vint(1, sid) + proto.vint(2, 1) + proto.vint(4, 1),  # id / level=1 / isEffet=true
            )
            for sid in sids
        )
        out += proto.message(5, proto.vint(1, int(tree)) + skills)
    out += proto.vint(9, _lord_skill_tree_level(p, lord_skill_data.LORD_SKILL_TREE_TECH))
    out += proto.vint(10, _lord_skill_tree_level(p, lord_skill_data.LORD_SKILL_TREE_CULTURE))
    return out


def learn_lord_skill(p: Player, skill_id: int, is_full: bool = False) -> tuple[bool, str]:
    """260 SetSkillGroup_C2S {1:skillId, 2:isFull} → 发展方略「改良/发展」节点（H11）。

    规则来自 LordSkillBaseConfigData + 客户端确认文案：
    - skillId 必须是方略节点（技术 50101–51002 / 文化 60101–61002）；
    - 点数为累计阈值（不消耗）：对应点数池 >= 节点 field16 threshold，否则 POINTS_NOT_ENOUGH；
    - 同级互斥：“发展该文化后将无法发展同级其他文化” → TIER_ALREADY_CHOSEN；
    - 高阶需前置：层 N>1 需先发展同树层 N-1，否则 PRE_SKILL_NOT_LEARNED；
    - 已发展 → ALREADY_LEARNED；
    - 成功：p.lord_skill_learned[str(skillId)] = 1，返回 "learned"。
    节点数值效果（attr/value/power）暂仅保留配置，未接入训练/战斗/产量公式。
    """
    node = lord_skill_data.lord_skill_node(skill_id)
    if node is None:
        return False, "SKILL_NOT_FOUND"
    learned = p.lord_skill_learned if isinstance(getattr(p, "lord_skill_learned", None), dict) else {}
    if str(int(skill_id)) in learned:
        return False, "ALREADY_LEARNED"
    tree = int(node["tree"])
    tier = int(node["tier"])
    pool_key = lord_skill_data.LORD_SKILL_TREES.get(tree, ("", ""))[0]
    lsp = p.lord_skill_points if isinstance(getattr(p, "lord_skill_points", None), dict) else {}
    if int(lsp.get(pool_key, 0) or 0) < int(node["threshold"]):
        return False, "POINTS_NOT_ENOUGH"
    for other_id in lord_skill_data.lord_skill_tier_nodes(tree, tier):
        if str(int(other_id)) in learned:
            return False, "TIER_ALREADY_CHOSEN"
    if tier > 1:
        has_prev = any(
            str(int(prev_id)) in learned
            for prev_id in lord_skill_data.lord_skill_tier_nodes(tree, tier - 1)
        )
        if not has_prev:
            return False, "PRE_SKILL_NOT_LEARNED"
    learned[str(int(skill_id))] = 1
    p.lord_skill_learned = learned
    return True, "learned"


# 发展方略重置（256 ResetSkillGroup_C2S {1:type} → 257）：实机确认框“是否消耗 200帝国币 重置文化？”
LORD_SKILL_RESET_COST = 200


def reset_lord_skill_group(p: Player, tree: int) -> tuple[bool, str]:
    """256 ResetSkillGroup_C2S {1:type} → 257：消耗 200 帝国币清空某树已发展节点（H11）。

    - tree 必须为 LSGT_Tech=1 或 LSGT_Culture=2；
    - 该树没有已发展节点 → NOTHING_TO_RESET（不扣费）；
    - 帝国币（COIN_SILVER=15）不足 200 → COIN_NOT_ENOUGH（不扣费）；
    - 成功：扣 200 帝国币、移除该树所有已发展节点；点数池不变（点数不返还/不消耗）。
    """
    tree = int(tree)
    if tree not in (lord_skill_data.LORD_SKILL_TREE_TECH, lord_skill_data.LORD_SKILL_TREE_CULTURE):
        return False, "SKILL_TREE_INVALID"
    learned = p.lord_skill_learned if isinstance(getattr(p, "lord_skill_learned", None), dict) else {}
    own = [
        k
        for k in learned
        if (lord_skill_data.lord_skill_node(int(k)) or {}).get("tree") == tree
    ]
    if not own:
        return False, "NOTHING_TO_RESET"
    key = str(COIN_SILVER)
    have = int(p.coins.get(key, 0) or 0)
    if have < LORD_SKILL_RESET_COST:
        return False, "COIN_NOT_ENOUGH"
    for k in own:
        learned.pop(k, None)
    p.lord_skill_learned = learned
    p.coins[key] = have - LORD_SKILL_RESET_COST
    return True, "reset"


# ---------------------------------------------------------------------------
# Round 117（H11 效果接入）：发展方略已发展节点的数值效果
# LordSkillBaseConfigData 每节点的效果 = {attr(buffer id), value, power}：
#   3000 训练速度（60101 野外集训 +0.10=+10%）；训练单兵时长 = cost_sec*1000/(1+bonus)；
#   3012 屯兵上限（60102 空间管理 +1000=+1000，与 BUFFER_ID_ARMY_TRAININGCAPACITY 同 id）；
#   1089 食物 +8000/小时（50201 农耕）、1090 木材 +8000/小时（50202 伐木斧）、
#   1091 石头 +8000/小时（50501 采石术）、1092 黄金 +8000/小时（50502 淘金术）
#       → 结算与 build_resource_attr 都把 每小时加成/20 加到 resource rate（HUD +N/h = rate*20）；
#   power 每节点 +1000 → powerInfo(33).totalPower。
# 其余 attr（攻城/蛮族攻防、采集、治疗、理财、跨服等，如 20600/3100/1324/…）暂未接入对应系统。
# ---------------------------------------------------------------------------
LORD_SKILL_TRAINING_SPEED_ATTR = 3000
LORD_SKILL_PRODUCTION_ATTRS: dict[int, int] = {
    1089: 2,  # 食物
    1090: 1,  # 木材
    1091: 3,  # 石头
    1092: 4,  # 黄金
}


def lord_skill_learned_nodes(p: Player) -> list[dict[str, Any]]:
    """当前已发展（未重置）的方略节点配置列表（跳过未知 id）。"""
    learned = p.lord_skill_learned if isinstance(getattr(p, "lord_skill_learned", None), dict) else {}
    out: list[dict[str, Any]] = []
    for k in learned:
        try:
            node = lord_skill_data.lord_skill_node(int(k))
        except (TypeError, ValueError):
            node = None
        if node:
            out.append(node)
    return out


def lord_skill_attr_sum(p: Player, attr: int) -> float:
    """已发展节点中效果 attr 命中者的数值之和（同 attr 可叠加）。"""
    total = 0.0
    for node in lord_skill_learned_nodes(p):
        if int(node.get("attr") or 0) != int(attr):
            continue
        value = node.get("value")
        if isinstance(value, (int, float)):
            total += float(value)
    return total


def lord_skill_power_bonus(p: Player) -> int:
    """已发展节点战斗力加成（每节点 power，实机面板显示 +1000）。"""
    return sum(int(node.get("power") or 0) for node in lord_skill_learned_nodes(p))


# Round 119（H11 效果接入·续）：60301 英雄理财（attr 1324）：每个已招募英雄 +N 铜币/小时。
# 60302 内政理财（attr 1325）按“内政官数量”计，本服未实现内政官体系 → 暂按 0 人（不生效）。
LORD_SKILL_FINANCE_HERO_ATTR = 1324


def lord_skill_copper_hour_bonus(p: Player) -> float:
    """铜币/小时加成：60301 英雄理财 = 每英雄 +N（N=attr1324 之和）× 已招募英雄数。"""
    per_hero = lord_skill_attr_sum(p, LORD_SKILL_FINANCE_HERO_ATTR)
    if per_hero <= 0:
        return 0.0
    return per_hero * float(len(p.heroes or []))


def lord_skill_production_rate_bonus(p: Player, rid: int) -> float:
    """资源/铜币产量加成：每小时 +N → resources.rate 单位（÷20）。

    - 资源 1..4：1089/1090/1091/1092（50201/50202/50501/50502 各 +8000/小时）；
    - 铜币资源 #7：60301 英雄理财（每英雄 +30/小时 × 英雄数）。
    """
    if int(rid) == COPPER_RESOURCE_ID:
        return lord_skill_copper_hour_bonus(p) / 20.0
    if int(rid) not in RESOURCE_IDS:
        return 0.0
    hour = 0.0
    for attr, res_id in LORD_SKILL_PRODUCTION_ATTRS.items():
        if int(res_id) == int(rid):
            hour += lord_skill_attr_sum(p, attr)
    return hour / 20.0


# Round 123（G8）：领主体力（userAttr.lordInfo(18).lordEnergyInfo(4)）。
# - 上限：官方配置 LordLvUpdateConfigData 列 4（maxEnergy）= 100（全等级，LordDataCtrl.GetEnergyMax 读 level.maxEnergy）；
# - 恢复：客户端 LordDataCtrl.GetEnergyNowFloat 公式 = energy + (serverUTCTsInMs - lastEnergyIncTime)
#   / 1000 / GetEnergyOnePointCostSecond()，封顶 GetEnergyMax()。GetEnergyOnePointCostSecond 的实现脚本
#   不在现有内存 dump（mem6–mem22）中可反汇编，恢复秒数取**自建规则 360 秒/点**（1 点/6 分钟）；
# - 消耗：实机打野面板显示「攻击/体力」消耗：Lv15 普通蛮族 = 8、Lv30 稀有蛮族 = 15 → 自建规则
#   cost = ceil(level / 2)（见 hero_hunt.monster_energy_cost）；配置 PlayerMarchConf.consumeEnergyNumber=5
#   与本服公式不一致（用途未明），此处如实记录为自建规则。
LORD_ENERGY_MAX = 100
LORD_ENERGY_RECOVER_SEC = 360
LORD_ENERGY_RECOVER_MS = LORD_ENERGY_RECOVER_SEC * 1000


def lord_energy_now(p: Player, now_ms: int | None = None) -> int:
    """当前体力（按 lastEnergyIncTime 锚点恢复，封顶 100）；会就地推进存档字段。"""
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    try:
        energy = int(getattr(p, "lord_energy", LORD_ENERGY_MAX) or 0)
    except (TypeError, ValueError):
        energy = LORD_ENERGY_MAX
    energy = max(0, min(LORD_ENERGY_MAX, energy))
    inc = int(getattr(p, "lord_energy_inc_ms", 0) or 0)
    if inc <= 0:
        p.lord_energy = energy
        p.lord_energy_inc_ms = 0
        return energy
    if energy >= LORD_ENERGY_MAX:
        p.lord_energy = LORD_ENERGY_MAX
        p.lord_energy_inc_ms = 0
        return LORD_ENERGY_MAX
    gained = max(0, (now - inc) // LORD_ENERGY_RECOVER_MS)
    if gained > 0:
        energy = min(LORD_ENERGY_MAX, energy + int(gained))
        inc = inc + int(gained) * LORD_ENERGY_RECOVER_MS
        if energy >= LORD_ENERGY_MAX:
            inc = 0
        p.lord_energy = energy
        p.lord_energy_inc_ms = inc
    else:
        p.lord_energy = energy
    return int(energy)


def spend_lord_energy(p: Player, cost: int, now_ms: int | None = None) -> tuple[bool, int]:
    """打野消耗体力：成功扣减并开始/续接恢复计时；不足返回 (False, 当前体力)。"""
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    current = lord_energy_now(p, now)
    cost = max(0, int(cost or 0))
    if cost <= 0:
        return True, current
    if current < cost:
        return False, current
    was_inc = int(getattr(p, "lord_energy_inc_ms", 0) or 0)
    p.lord_energy = current - cost
    # 从满体首次消耗（或尚未计时）时，以当前时刻为恢复锚点
    if was_inc <= 0 or current >= LORD_ENERGY_MAX:
        p.lord_energy_inc_ms = now
    return True, int(p.lord_energy)


def add_lord_energy(p: Player, amount: int, now_ms: int | None = None) -> int:
    """返还/增加体力（封顶 100）；用于出征失败退款或体力道具。"""
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    current = lord_energy_now(p, now)
    amount = max(0, int(amount or 0))
    if amount <= 0:
        return current
    new_energy = min(LORD_ENERGY_MAX, current + amount)
    p.lord_energy = new_energy
    if new_energy >= LORD_ENERGY_MAX:
        p.lord_energy_inc_ms = 0
    elif int(getattr(p, "lord_energy_inc_ms", 0) or 0) <= 0:
        p.lord_energy_inc_ms = now
    return int(new_energy)


def _lord_info(p: Player) -> bytes:
    energy = lord_energy_now(p)
    return (
        proto.vint(1, p.lord_level)
        + proto.vint(2, p.lord_exp)
        # lordSkillInfo(3)：「发展方略」点数池（Round 115，E3 2020/2021/2022 道具使用）
        + proto.message(3, _lord_skill_info(p))
        # lordEnergyInfo(4)：体力（官方抓包 552_004：energy=100；R123 起随消耗/恢复变化）。
        # energy=当前体力，lastEnergyIncTime=恢复计时锚点（客户端据此本地插值显示）。
        + proto.message(
            4,
            proto.vint(1, int(energy))  # energy
            + proto.vint(2, 0)  # buyTimes
            + proto.vint(3, int(getattr(p, "lord_energy_inc_ms", 0) or 0))  # lastEnergyIncTime
            + proto.vint(4, 0)  # lastBuyTime
            + proto.vint(5, 0)  # action
            + proto.vint(6, 0),  # lastActionIncTimeMs
        )
        + proto.vint(14, p.territory_power)
    )


def _profile(p: Player) -> bytes:
    return (
        proto.string(1, p.name)
        + proto.vint(3, 1)  # gender
        + proto.vint(8, 0)  # portraitType
        + proto.vint(9, 0)  # portraitSubType
        + proto.string(10, "")
        + proto.vint(11, 1)  # avatar
        + proto.vint(18, p.lord_level)  # lordLevel
        + proto.vint(19, 0)  # portraitFrame
    )


def _task_info(p: Player) -> bytes:
    out = bytearray()
    # Always-true condition (ConditionType_AlwaysTrue=1) so that TaskMenuData
    # can iterate conditionGroup.conditions without nil errors while the real
    # task progression is still being implemented.
    cond = (
        proto.vint(1, 1)  # condition id
        + proto.vint(2, 1)  # ConditionType_AlwaysTrue
        + proto.vint(4, 1)  # ConditionStatus_Complete
        + proto.vint(5, 1)  # finishCount
        + proto.vint(6, 1)  # canFinishCount
        + proto.vint(10, 1)  # value
        + proto.vint(12, 1)  # confValue
    )
    cond_group = (
        proto.vint(1, 1)  # ConditionRelation_And
        + proto.message(2, cond)
        + proto.vint(5, 1)  # ConditionGroupStatus_Completed
        + proto.vint(6, 1)  # completeNum
        + proto.vint(7, 1)  # confNum
    )
    # In-progress tasks must report an *incomplete* condition group, otherwise
    # the HUD treats the chapter as finished and shows the reward chest again.
    doing_cond = (
        proto.vint(1, 1)  # condition id
        + proto.vint(2, 1)  # AlwaysTrue
        + proto.vint(4, 0)  # Uncomplete
        + proto.vint(5, 0)  # finishCount
        + proto.vint(6, 0)  # canFinishCount
        + proto.vint(10, 0)  # value
        + proto.vint(12, 1)  # confValue
    )
    doing_group = (
        proto.vint(1, 1)
        + proto.message(2, doing_cond)
        + proto.vint(5, 0)  # ConditionGroupStatus_UnCompleted
        + proto.vint(6, 0)
        + proto.vint(7, 1)
    )
    for task_id in p.chapter_tasks:
        status = p.task_status.get(str(task_id), 0)
        doing = status == 2
        reward_status = int(p.task_reward_status.get(str(task_id), 0))
        if status == 3 and reward_status not in (1, 2):
            reward_status = 1  # Round 84：已完成且未领 → 可领（与旧档迁移一致）
        group = cond_group if status == 3 else doing_group
        task = (
            proto.vint(1, task_id)
            + proto.vint(2, 1)  # TaskType_Main
            + proto.vint(3, status)
            + proto.vint(4, reward_status)  # TaskRewardStatus
            + proto.message(11, group)  # conditionGroup
            + proto.message(12, group)  # doingConditionGroup
            + proto.boolean(13, doing)  # doing
            + proto.vint(18, 1 if doing else 0)  # finishCount
        )
        out += proto.message(1, task)
    for extra in p.extra_tasks:
        status = int(extra.get("status", 1))
        doing = bool(extra.get("doing", False))
        task = (
            proto.vint(1, int(extra["id"]))
            + proto.vint(2, int(extra.get("type", 1)))
            + proto.vint(3, status)
            + proto.vint(4, int(extra.get("rewardStatus", 0)))
            + proto.message(11, cond_group)
            + proto.message(12, cond_group)
            + proto.boolean(13, doing)
            + proto.vint(18, int(extra.get("finish", 1 if doing else 0)))
        )
        out += proto.message(1, task)
    out += proto.vint(5, p.main_task_id)  # nowMainTaskId
    if p.last_complete_main_task_id:
        out += proto.vint(7, p.last_complete_main_task_id)
    # taskExtraInfo.mainTaskExtra.nowChatper: server-side current chapter
    main_extra = (
        proto.vint(1, 1)  # level
        + proto.vint(2, 0)  # exp
        + proto.vint(7, p.chapter_id)  # nowChatper (sic)
    )
    out += proto.message(3, proto.message(27, main_extra))
    return bytes(out)


def _basic_info(p: Player) -> bytes:
    now = int(time.time() * 1000)
    return (
        proto.vint(1, now)  # loginTimeMs
        + proto.vint(3, p.created_at_ms)  # registerTimeMs
        + proto.vint(10, p.castle_level)  # castleLevel
        + proto.vint(35, p.last_login_ms)  # lastLoginTimeMs
        + proto.vint(41, p.created_at_ms)  # bornCityTimeMs
    )


def _power_info(p: Player) -> bytes:
    # 繁荣度 = powerInfo.modulePower[GMI_CityBuildingManager(1003)].power;
    # the client's GetBuildingTotalPower() reads exactly this entry.
    prosperity = building_prosperity_total(p)
    module = proto.vint(1, 1003) + proto.vint(2, int(prosperity))
    # 发展方略已发展节点每节点 +power（1000）计入 totalPower（H11 效果接入 Round 117）
    total_power = int(p.power) + lord_skill_power_bonus(p)
    return proto.vint(1, total_power) + proto.message(2, module)


def hero_attr_adds(h: dict[str, Any]) -> dict[int, int]:
    """Allocated attribute points of one hero: {attr type 1..4 -> points}."""
    adds = h.get("attr_add") or {}
    out: dict[int, int] = {}
    for t in HERO_ATTR_TYPES:
        v = int(adds.get(str(t), 0) or 0)
        if v > 0:
            out[t] = v
    return out


def hero_attr_pool(h: dict[str, Any]) -> int:
    """Total attribute points the hero owns (unspent + allocated)."""
    return max(0, int(h.get("attr_point", 0) or 0)) + sum(hero_attr_adds(h).values())


def apply_hero_attr_points(
    p: Player, hero_id: int, adds: dict[int, int]
) -> tuple[bool, str, int]:
    """HeroAddAttr 1006: set the allocated points per attribute (absolute counts).

    The client's 加点 panel sends attrAddCnt for all four attributes (e.g.
    [{1,3},{2,2},{3,0},{4,1}]) on 保存; each point gives +1 to that attribute.
    Points can be moved between attributes as long as the total does not exceed
    the hero's pool (unspent + allocated).  Returns (ok, err, total_allocated).
    """
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND", 0
    clean: dict[int, int] = {}
    for k, v in (adds or {}).items():
        t = int(k)
        cnt = int(v or 0)
        if t not in HERO_ATTR_TYPES:
            continue
        if cnt < 0:
            return False, "BAD_COUNT", 0
        if cnt > 0:
            clean[t] = cnt
    pool = hero_attr_pool(hero)
    total = sum(clean.values())
    if total > pool:
        return False, "ATTR_POINT_NOT_ENOUGH", total
    hero["attr_add"] = {str(t): int(v) for t, v in clean.items()}
    hero["attr_point"] = pool - total
    return True, "", total


def reset_hero_attr(p: Player, hero_id: int) -> tuple[bool, str, int]:
    """ResetHeroAttr 1040: 洗点 — spend 20 帝国币 and refund every allocated point."""
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND", 0
    if not _spend_copper(p, HERO_ATTR_RESET_COIN):
        return False, "COIN_NOT_ENOUGH", 0
    pool = hero_attr_pool(hero)
    hero["attr_add"] = {}
    hero["attr_point"] = pool
    return True, "", HERO_ATTR_RESET_COIN


# Round 104（E4）：信物兑换技能点 TransSacredObject2SkillPoint 1211/1212。
# 入口（实机）：英雄页顶部「获得技能点 +」→ PopupBox_HeroSkillResolve（兑换技能点）：
# 信物背包（全部信物）→ 选中信物 →「帝国币分解」/「铜币分解」→ 二次确认。
# 官方 SacredObjectTransferSkillPointConfData 为 AOEPBIN(AES-GCM) 不可读；以下数值由实机读数还原：
#   - 每枚信物固定消耗：铜币 50（coinType=2，CT_Copper）/ 帝国币 5（coinType=15，CT_Silver）；
#   - 基础技能点按信物品质：q5=80、q4=40、q3=20、q2=10（= 5*2^(q-1)，q1 无信物、外推 5）；
#   - 帝国币分解为双倍（客户端成功提示对 CT_Silver 乘 2，实机显示“双倍获取”）。
SACRED_RESOLVE_COST_COPPER = 50
SACRED_RESOLVE_COST_SILVER = 5
SACRED_RESOLVE_SILVER_MULT = 2


def sacred_skill_point_value(quality: int, coin_type: int) -> int:
    """单枚信物兑换的技能点（基础 5*2^(q-1)；帝国币分解 ×2）。"""
    base = 5 * (1 << (max(1, int(quality)) - 1))
    if int(coin_type) == COIN_SILVER:
        return base * SACRED_RESOLVE_SILVER_MULT
    return base


def trans_sacred_to_skill_point(
    p: Player, sacred_objects: list[tuple[int, int]], coin_type: int
) -> tuple[bool, str, dict[str, Any]]:
    """1211 TransSacredObject2SkillPoint_C2S：信物/技能卡 → 技能点。

    ``sacred_objects``: [(itemId, num)]；``coin_type``: 2 铜币 / 15 帝国币。
    可分解两类道具：
      - 信物（SACRED_ITEM_QUALITY：19000+/22000+，R104 已实机）；
      - **技能卡（2000n，ItemConfData type=70，SKILL_ITEM_QUALITY；R108 实机）**——
        背包点技能卡→右侧「转换技能点」→ PopupBox_HeroSkillResolve 选择「按帝国币/按铜币」，
        客户端发 1211 `{1:{1:20059,2:1},2:2}`（不是 1022）。
    两类同表：基础技能点 5*2^(q-1)（q2=10/q3=20）；每张消耗铜币 50 / 帝国币 5，帝国币分解 ×2。
    校验全部通过后才扣道具/货币并发技能点；失败不改档。返回 (ok, err, info)。
    """
    import hero_collect_data as _hcd

    coin_type = int(coin_type or 0)
    if coin_type not in (COIN_COPPER, COIN_SILVER):
        return False, "COIN_TYPE_INVALID", {"coinType": coin_type}
    need: dict[int, int] = {}
    total = 0
    gain = 0
    for raw_id, raw_num in sacred_objects:
        item_id = int(raw_id or 0)
        num = int(raw_num or 0)
        if num <= 0:
            return False, "NUM_INVALID", {"itemId": item_id, "num": num}
        quality = _hcd.SACRED_ITEM_QUALITY.get(item_id)
        if quality is None:
            # Round 108：技能卡道具（2000n，type=70）同样走 1211 转换技能点
            quality = _hcd.SKILL_ITEM_QUALITY.get(item_id)
        if quality is None:
            return False, "NOT_SACRED_OBJECT", {"itemId": item_id}
        need[item_id] = need.get(item_id, 0) + num
        total += num
        gain += sacred_skill_point_value(int(quality), coin_type) * num
    if total <= 0:
        return False, "EMPTY", {}
    for item_id, num in need.items():
        have = item_count(p, item_id)
        if have < num:
            return False, "ITEM_NOT_ENOUGH", {"itemId": item_id, "need": num, "have": have}
    cost = total * (
        SACRED_RESOLVE_COST_SILVER if coin_type == COIN_SILVER else SACRED_RESOLVE_COST_COPPER
    )
    if coin_type == COIN_COPPER:
        if not _spend_copper(p, cost):
            return False, "COIN_NOT_ENOUGH", {"coinType": coin_type, "need": cost}
    else:
        silver_key = str(COIN_SILVER)
        have_silver = int(p.coins.get(silver_key, 0))
        if have_silver < cost:
            return False, "COIN_NOT_ENOUGH", {"coinType": coin_type, "need": cost, "have": have_silver}
        p.coins[silver_key] = have_silver - cost
    for item_id, num in need.items():
        add_item(p, item_id, -num)
    p.skill_points = int(p.skill_points) + int(gain)
    return True, "", {
        "coinType": coin_type,
        "count": total,
        "cost": cost,
        "gain": int(gain),
        "consumed": need,
        "skillPoints": int(p.skill_points),
    }


def hero_property_map(p: Player, hero_id: int) -> dict[int, float]:
    """GetHeroProperty 1478/1479 propertyMap: attr type -> current value."""
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return {}
    return hero_property_values(hero, p)


def hero_equipped_skills(h: dict[str, Any]) -> list[int]:
    """Equipped skill ids of one hero in slot order: [主将技, 固有技能, 装配槽...]."""
    cur = h.get("skills")
    if not isinstance(cur, list) or not cur:
        cur = HERO_SKILLS.get(int(h.get("id", 0)), [])
    return [int(s) for s in cur if int(s) > 0]


def _inherent_skill_id(hero_id: int) -> int:
    """英雄的固有技能 id：HERO_SKILLS[heroId] = [主将技, 固有技能]。"""
    base = HERO_SKILLS.get(int(hero_id)) or []
    return int(base[1]) if len(base) > 1 else 0


def _owned_skill_level(p: Player | None, skill_id: int) -> int:
    if p is None or int(skill_id or 0) <= 0:
        return 0
    for sk in getattr(p, "skills", None) or []:
        if int(sk.get("id", 0)) == int(skill_id):
            return max(1, int(sk.get("level", 1) or 1))
    return 0


# Round 147（D15）：实机 `PopupBox_ItemGetWay`「解锁技能槽位」原文（图 r2271）：
#   “英雄等级达到5级时解锁技能槽位1。英雄在20级后激活天赋II‘技能修行’可解锁装配技能槽位2。
#    解锁技能槽位2，同时固有技能等级达到10级，即可装配第二个技能技能。”
#   解锁要求：腓力四世达到20级 / 至高王权(固有技能)达到10级 / 激活天赋II阶。
HERO_SKILL_SLOT1_LEVEL = 5
HERO_SKILL_SLOT2_LEVEL = 20
HERO_SKILL_SLOT2_INHERENT_LEVEL = 10


def equip_skill_slots(hero: dict[str, Any], p: Player | None = None) -> int:
    """可装配技能槽位数：槽位1 需英雄等级≥5；槽位2 需等级≥20 + 天赋 II 激活 + 固有技能 Lv≥10。

    实机依据：英雄页第 4 个技能圈点开 `PopupBox_ItemGetWay`「解锁技能槽位」列出上述三项条件；
    天赋 II 激活后“激活天赋II阶”显示“已达成”，仅固有技能等级未满时仍锁（r2271）。
    p 为空（旧档迁移等无 Player 上下文）时保守只给槽位1（若等级≥5）。
    """
    hid = int(hero.get("id", 0) or 0)
    lv = int(hero.get("level", 1) or 1)
    n = 1 if lv >= HERO_SKILL_SLOT1_LEVEL else 0
    if n == 0 or p is None or lv < HERO_SKILL_SLOT2_LEVEL:
        return n
    try:
        import hero_talent as _ht

        if 2 not in _ht.active_ids(hero):
            return n
    except Exception:
        return n
    inh = _inherent_skill_id(hid)
    if inh and _owned_skill_level(p, inh) >= HERO_SKILL_SLOT2_INHERENT_LEVEL:
        n = 2
    return n


def learned_skill_ids(p: Player) -> set[int]:
    """All skill ids the player owns (learned list + every hero's base skills)."""
    out = {int(sk.get("id", 0)) for sk in p.skills if int(sk.get("id", 0)) > 0}
    for h in p.heroes:
        out.update(int(s) for s in HERO_SKILLS.get(int(h.get("id", 0)), []))
    return out


def equip_hero_skill(
    p: Player, hero_id: int, skill_slot: int, skill_id: int
) -> tuple[bool, str]:
    """HeroEquipSkill 1018: put a learned skill into an extra equip slot.

    Client body (observed): {4:skillId, 1:heroId, 2:skillSlot=0}.  The two base
    skills (主将技/固有技能) stay fixed; slot 0 is the first extra “+” circle.
    A skill can be equipped by only one hero at a time (list column 可装配 1/1):
    equipping a skill that another hero owns as an extra moves it; base skills
    of other heroes stay in place and can additionally be equipped (sandbox).
    """
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND"
    skill_id = int(skill_id)
    if skill_id <= 0 or skill_id not in learned_skill_ids(p):
        return False, "SKILL_NOT_FOUND"
    slot = int(skill_slot)
    if slot < 0 or slot >= equip_skill_slots(hero, p):
        return False, "SKILL_SLOT_LOCKED"
    base = [int(s) for s in HERO_SKILLS.get(int(hero_id), [])]
    skills = hero_equipped_skills(hero)
    if skill_id in skills:
        return False, "SKILL_ALREADY_EQUIPPED"
    extras = [s for s in skills if s not in base]
    while len(extras) <= slot:
        extras.append(0)
    extras[slot] = skill_id
    # The same skill cannot sit in two heroes' extra slots; remove it from the
    # other heroes' extras first (base inherent skills are left untouched).
    if skill_id not in base:
        for other in p.heroes:
            if other is hero:
                continue
            obase = [int(s) for s in HERO_SKILLS.get(int(other.get("id", 0)), [])]
            oskills = hero_equipped_skills(other)
            oextras = [s for s in oskills if s not in obase and s != skill_id]
            other["skills"] = obase + oextras[:equip_skill_slots(other, p)]
    hero["skills"] = base + [s for s in extras[:equip_skill_slots(hero, p)] if s > 0]
    return True, ""


def hero_skill_spent_points(level: int, quality: int = 4) -> int:
    """技能从 Lv1 升到 level 累计投入的技能点（用于一键拆卸返还）。

    Round 130（D17）：费用表见 HERO_SKILL_LEVEL_POINTS；Lv5 = 60+120+360+600 = 1140，
    与「一键拆卸」弹窗显示的“可返还技能点数：1140”一致（实机 r1952/r1953）。
    Round 132：按品质分档（quality 默认 4★ 兼容旧调用）；客户端弹窗对 3★ 休整 Lv5
    显示“可返还技能点数：950”= 50+100+300+500（实机 r2017），服务端返还同口径。
    """
    cur = max(1, int(level or 1))
    return sum(hero_skill_level_cost(lv, quality)[0] for lv in range(1, cur))


def unequip_hero_skill(
    p: Player, hero_id: int, skill_id: int = 0, one_key: bool = False
) -> tuple[bool, str, list[int], int]:
    """HeroUnloadSkill 1020: clear one extra slot (or every extra slot).

    Round 130（D17）一键拆卸（oneKeyUnload=1，实机 1020 body=1801100e2800）：
    客户端「PopupBox_Hero_Reset / 一键拆卸」文案：新手期间可一键拆卸所有装备技能并重置固有技能，
    返还 100% 技能点。返还值 = 该英雄当前所有技能（主将技/固有技/装配技能）已投入技能点之和；
    返还后这些技能等级重置为 1（阶/信物升阶不受影响）。返回值第 4 项为返还技能点。
    """
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND", [], 0
    base = [int(s) for s in HERO_SKILLS.get(int(hero_id), [])]
    skills = hero_equipped_skills(hero)
    extras = [s for s in skills if s not in base]
    if one_key:
        removed = list(extras)
        refund = 0
        for sid in skills:
            sk = next((s for s in p.skills if int(s.get("id", 0)) == int(sid)), None)
            if sk is None:
                continue
            refund += hero_skill_spent_points(
                int(sk.get("level", 1) or 1), hero_skill_quality(sid)
            )
            sk["level"] = 1
        if refund > 0:
            p.skill_points = int(p.skill_points) + refund
        hero["skills"] = base
        return True, "", removed, refund
    sid = int(skill_id)
    if sid in base and sid not in extras:
        return False, "SKILL_CANNOT_UNLOAD", [], 0
    if sid not in extras:
        return False, "SKILL_NOT_EQUIPPED", [], 0
    removed = [sid]
    hero["skills"] = base + [s for s in extras if s != sid]
    return True, "", removed, 0


def hero_skill_slot_backup(h: dict[str, Any]) -> list[int]:
    """备用技能槽（proto_Hero.heroSkillSlotBackup(75)，RPTT_Backup/休闲等备用配置）。"""
    return [int(s) for s in (h.get("skill_slot_backup") or []) if int(s) > 0]


def exchange_hero_equip_skill_location(
    p: Player, hero_id: int, team_type: int = 0
) -> tuple[bool, str, dict[str, Any]]:
    """5999 ExchangeHeroEquipSkillLocation_C2S {1:heroId, 2:teamType} -> 6000（空）+ 552。

    Round 132：技能页圆形箭头 m_BtnChange / OnClickSwitchBtn（PopupBox_HeroSkillLevelUp L782-798）
    调 HeroNet:RequestExchangeHeroEquipSkillLocation(heroId, teamType)。客户端读 proto_Hero 的
    heroSkillSlot(21) 与 heroSkillSlotBackup(75)（HeroSkillData.lua L1366 / HeroUtil.lua L1742 等
    pairs(heroSkillSlotBackup) 与 heroSkillSlot 配对）。服务端语义（自建还原，实测见 r132 证据）：
    交换该英雄当前额外装配槽技能（hero.skills 中非固有技能部分）与备用槽（hero.skill_slot_backup）。
    固有技能（主将技/固有技）不参与交换；只保留已学习技能；teamType 仅记录（实机入口 teamType=0）。
    """
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    base = [int(s) for s in HERO_SKILLS.get(int(hero_id), [])]
    learned = learned_skill_ids(p)
    skills = hero_equipped_skills(hero)
    extras = [int(s) for s in skills if int(s) not in base and int(s) > 0]
    backup = [int(s) for s in hero_skill_slot_backup(hero) if int(s) in learned]
    # 交换：当前装配槽 ↔ 备用槽
    hero["skill_slot_backup"] = extras
    hero["skills"] = base + backup
    info = {
        "heroId": int(hero_id),
        "teamType": int(team_type or 0),
        "equipped": list(backup),
        "backup": list(extras),
        "base": list(base),
    }
    return True, "", info


def hero_skill_equip_map(p: Player) -> dict[int, int]:
    """skill id -> equipHero (which hero equips it).

    heroInfo.skill(13).equipHero(6) is what the client uses to place a skill in
    a hero's extra “+” circle (GetHeroSkillNetDataBySlotId) and to show 已装配
    in the skill list, so an extra-slot equip takes precedence over the base
    owner of another hero.
    """
    out: dict[int, int] = {}
    for h in p.heroes:
        hid = int(h.get("id", 0))
        for sid in HERO_SKILLS.get(hid, []):
            out.setdefault(int(sid), hid)
    for h in p.heroes:
        hid = int(h.get("id", 0))
        base = [int(s) for s in HERO_SKILLS.get(hid, [])]
        for sid in hero_equipped_skills(h):
            if sid not in base:
                out[int(sid)] = hid
    return out


def item_count(p: Player, item_id: int) -> int:
    """Bag count of one item (userAttr.itemInfo(67))."""
    return max(0, int((p.items or {}).get(str(int(item_id)), 0) or 0))


def add_item(p: Player, item_id: int, delta: int) -> int:
    """Add (or consume, delta<0) an item; returns the new count (>=0)."""
    cur = item_count(p, item_id)
    new = max(0, cur + int(delta))
    if p.items is None:
        p.items = {}
    if new <= 0:
        p.items.pop(str(int(item_id)), None)
    else:
        p.items[str(int(item_id))] = new
    return new


def _record_hero_cost(hero: dict[str, Any], key: str, item_id: int, num: int) -> None:
    """Round 110（D17）：记录英雄养成已消耗信物（proto_Hero 26/27/28；重置时返还）。"""
    book = hero.get(key)
    if not isinstance(book, dict):
        book = {}
        hero[key] = book
    k = str(int(item_id))
    book[k] = int(book.get(k, 0) or 0) + int(num)


def _mark_base_star(hero: dict[str, Any]) -> None:
    """首次记录养成消耗前保存初始星级（英雄重置后回到该星级）。"""
    if "base_star" not in hero:
        hero["base_star"] = int(hero.get("star_level", hero.get("star", 1)) or 1)


def star_up_hero(
    p: Player, hero_id: int, aim_star: int = 0
) -> tuple[bool, str, dict[str, int]]:
    """HeroStarUp 246: 英雄进阶（升星）— consume hero 将印/信物, star_level +1.

    Panel readings: 艳后 2★→3★ 需 1、腓力四世 3★→4★ 需 2、曹操 4★→5★ 需 2；
    5★ = 满阶。Round 127（D13）实机：芈月 1★ 的进阶面板显示「当前拥有 将印 3 /
    信物 0」「进阶需求 芈月信物或将印 3/1」，点「进阶」客户端发 246
    {heroId:52, aimStar:2}（不是 1031）→ 服务端必须自行按「将印优先」扣道具：
    先扣 27000+heroId 将印（1:1 替代），不足部分再扣 19000+heroId 信物；
    面板说明文本 `Menu_HeroUpStarN_Detail`=「有将印时，将优先使用将印完成英雄进阶。」
    消耗记录进 hero["cost_sacred"]（实际扣的道具 id），英雄重置时返还。
    Round 145（D13）：升到 4★ 时按官方 StarConfig.giveAttrPoint 发放 attr_point +20
    （`HERO_STAR_ATTR_POINTS`；其它星级 0）；info 返回 attrPointGain/attrPoint。
    """
    hero = next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    cur = int(hero.get("star_level", hero.get("star", 1)) or 1)
    if cur >= HERO_STAR_MAX:
        return False, "HERO_MAX_STAR", {}
    aim = int(aim_star or 0) or (cur + 1)
    if aim != cur + 1 or aim > HERO_STAR_MAX:
        return False, "BAD_AIM_STAR", {}
    item_id = HERO_SACRED_ITEM.get(int(hero_id))
    surmount_id = HERO_SURMOUNT_ITEM.get(int(hero_id))
    if item_id is None and surmount_id is None:
        return False, "SACRED_ITEM_NOT_FOUND", {}
    need = HERO_STAR_SACRED_COST.get(aim, 2)
    have_specific = item_count(p, item_id) if item_id is not None else 0
    have_surmount = item_count(p, surmount_id) if surmount_id is not None else 0
    if have_specific + have_surmount < need:
        return False, "SACRED_NOT_ENOUGH", {}
    _mark_base_star(hero)
    used: list[tuple[int, int]] = []
    take_surmount = min(have_surmount, need)
    take_specific = need - take_surmount
    if take_surmount and surmount_id is not None:
        _record_hero_cost(hero, "cost_sacred", surmount_id, take_surmount)
        add_item(p, surmount_id, -take_surmount)
        used.append((surmount_id, take_surmount))
    if take_specific and item_id is not None:
        _record_hero_cost(hero, "cost_sacred", item_id, take_specific)
        add_item(p, item_id, -take_specific)
        used.append((item_id, take_specific))
    hero["star_level"] = aim
    hero.pop("star", None)
    # Round 145（D13）：官方 StarConfig.giveAttrPoint —— 升到 4★ 发放 attr_point +20（自由属性点）。
    attr_gain = _grant_star_attr_points(hero, aim)
    info = {
        "from": cur,
        "to": aim,
        "item": int(item_id or 0),
        "itemSurmount": int(surmount_id or 0),
        "need": need,
        "left": item_count(p, item_id) if item_id is not None else 0,
        "leftSurmount": item_count(p, surmount_id) if surmount_id is not None else 0,
        "used": used,
        "attrPointGain": attr_gain,
        "attrPoint": int(hero.get("attr_point", 0) or 0),
    }
    return True, "", info


def skill_stage(p: Player, skill_id: int) -> int:
    sk = next((s for s in p.skills if int(s.get("id", 0)) == int(skill_id)), None)
    return int((sk or {}).get("stage", 1) or 1)


def skill_sacred_item(skill_id: int) -> int:
    """技能信物 itemId：配置技能 id 200065 ↔ 同名道具 20065(20000+65) ↔ 信物 22065."""
    return 22000 + (int(skill_id) % 100000)


def stage_up_skill(p: Player, skill_id: int) -> tuple[bool, str, dict[str, int]]:
    """HeroSkillStageUp 1026: 技能升阶 — consume 技能信物 (2000+skillId), stage +1.

    实机 避芒击惰（20065）1 阶→2 阶：升级需求 “避芒击惰信物 0/1”，
    信物 itemId = 2000 + skillId（20065 → 22065），共 5 阶（1 红 4 黄）。
    """
    skill_id = int(skill_id)
    sk = next((s for s in p.skills if int(s.get("id", 0)) == skill_id), None)
    if sk is None:
        return False, "SKILL_NOT_FOUND", {}
    cur = int(sk.get("stage", 1) or 1)
    if cur >= SKILL_STAGE_MAX:
        return False, "SKILL_STAGE_MAX", {}
    item_id = skill_sacred_item(skill_id)
    need = SKILL_STAGE_SACRED_COST.get(cur + 1, 1)
    have = item_count(p, item_id)
    if have < need:
        return False, "SACRED_NOT_ENOUGH", {}
    # Round 110（D17）：记录技能升阶消耗的信物（1346 技能重置返还；不影响装配）
    skill_book = p.skill_cost_sacred.get(str(skill_id))
    if not isinstance(skill_book, dict):
        skill_book = {}
        p.skill_cost_sacred[str(skill_id)] = skill_book
    skill_book[str(int(item_id))] = int(skill_book.get(str(int(item_id)), 0) or 0) + int(need)
    add_item(p, item_id, -need)
    sk["stage"] = cur + 1
    info = {"from": cur, "to": cur + 1, "item": item_id, "need": need, "left": item_count(p, item_id)}
    return True, "", info


# ---- hero level / skill level / surmount (英雄升级、技能升级、升红) -----------
# Round 129（D11）：英雄经验曲线改用 story-1004 合并后的 HeroLvConfigData（server/hero_lv.json，
# expId1/2 × Lv1–50；为累计总经验 expNeed：Lv2=300、Lv3=900、Lv15=64,400、Lv20=137,400、
# Lv30=1,047,400、Lv50=28,697,400）。客户端 Menu_HeroListN L1717-1827 调
# HeroDataCtrl.GetHeroLevel(heroId, data.exp)：以 data.exp 为累计总经验，按 expNeed 迭代求出
# 当前等级、级内经验（exp - expNeed[level]）与升级需求（expNeed[level+1] - expNeed[level]）；
# 因此 proto_Hero.exp(20) 必须是累计总经验（旧自建 flat 300 的“级内经验”会让客户端永远显示 0/300，
# 这正是此前 15/20/30 级都是 0/300 的根因）。等级上限 Lv50；每 10 级 propertyPoint=10 →
# 服务端 attr_point +10（与合并表 Lv10/20/30/40/50 propertyPoint=10 一致）。
_HERO_LV = _load_data_json("hero_lv.json")
HERO_LV_EXP: dict[int, int] = {}
for _k, _v in (_HERO_LV.get("rows") or {}).items():
    try:
        _lv = int(_v.get("level", 0))
        _need = int(_v.get("exp_need", 0))
    except Exception:
        continue
    if _lv > 0:
        HERO_LV_EXP[_lv] = _need
HERO_LEVEL_MAX = max(HERO_LV_EXP) if HERO_LV_EXP else 50
HERO_EXP_PER_LEVEL = 300  # 材料/打野每单位经验（自建：无官方经验道具表；Lv1→2 恰为 300）
HERO_EXP_CURVE_VERSION = 1
HERO_SKILL_LEVEL_MAX = 10  # TE_10520104 任意1个英雄固有技能等级提升至10级


def hero_exp_need(level: int) -> int:
    """累计总经验阈值：达到 level 级所需的 expNeed（HeroLvConfigData 合并值）。"""
    lv = max(1, min(int(level or 1), HERO_LEVEL_MAX))
    if HERO_LV_EXP:
        return int(HERO_LV_EXP.get(lv, 0))
    # 无 hero_lv.json 时回退到旧自建 flat 曲线（避免崩溃；正常部署均有该文件）。
    return max(0, lv - 1) * HERO_EXP_PER_LEVEL


def hero_level_from_exp(exp: int) -> int:
    """按累计总经验求当前等级（与客户端 HeroDataCtrl.GetHeroLevel 的 expNeed 迭代一致）。"""
    total = max(0, int(exp or 0))
    lv = 1
    while lv < HERO_LEVEL_MAX and total >= hero_exp_need(lv + 1):
        lv += 1
    return lv


def migrate_hero_exp(p: Player) -> bool:
    """Round 129（D11）存档迁移：旧 hero.exp（自建 flat 300 级内经验）→ 累计总经验。

    幂等（player.hero_exp_version >= 1 直接返回 False）。旧档迁移公式：
        new_exp = min(expNeed[HERO_LEVEL_MAX], expNeed[level] + old_exp)
    对默认新角色模板（level 15/20 等 exp=0）同样适用（PlayerStore 载入/创建时调用）。
    """
    if int(getattr(p, "hero_exp_version", 0) or 0) >= HERO_EXP_CURVE_VERSION:
        return False
    cap = hero_exp_need(HERO_LEVEL_MAX)
    for h in p.heroes or []:
        lv = max(1, min(int(h.get("level", 1) or 1), HERO_LEVEL_MAX))
        old = max(0, int(h.get("exp", 0) or 0))
        h["level"] = lv
        h["exp"] = min(cap, hero_exp_need(lv) + old)
    p.hero_exp_version = HERO_EXP_CURVE_VERSION
    log.info(
        "hero_exp_migration uid=%s heroes=%d -> HeroLvConfigData cumulative exp (v%d, cap Lv%d, Lv30 expNeed=%d)",
        getattr(p, "uid", 0),
        len(p.heroes or []),
        HERO_EXP_CURVE_VERSION,
        HERO_LEVEL_MAX,
        hero_exp_need(30),
    )
    return True


def _hero_by_id(p: Player, hero_id: int) -> dict[str, Any] | None:
    return next((h for h in p.heroes if int(h.get("id", 0)) == int(hero_id)), None)


def _apply_hero_level_ups(hero: dict[str, Any], gained_exp: int) -> dict[str, Any]:
    """Add cumulative exp to a hero and level up per HeroLvConfigData expNeed (cap 50)."""
    lv_before = int(hero.get("level", 1) or 1)
    exp = int(hero.get("exp", 0) or 0) + max(0, int(gained_exp))
    lv = max(1, min(lv_before, HERO_LEVEL_MAX))
    # 旧档若未迁移（exp < expNeed[level]），先对齐到当前等级的累计阈值，避免误降级/回退。
    if exp < hero_exp_need(lv):
        exp = hero_exp_need(lv) + max(0, exp)
    while lv < HERO_LEVEL_MAX and exp >= hero_exp_need(lv + 1):
        lv += 1
        # 每10级获得10点可分配属性点（英雄面板“等级”说明）。
        if lv % 10 == 0:
            hero["attr_point"] = int(hero.get("attr_point", 0) or 0) + 10
    if lv >= HERO_LEVEL_MAX:
        exp = min(exp, hero_exp_need(HERO_LEVEL_MAX))
    hero["level"] = lv
    hero["exp"] = int(exp)
    return {"levelFrom": lv_before, "levelTo": lv, "exp": int(exp), "gainedExp": int(gained_exp)}


def add_hero_exp(p: Player, hero_id: int, gained_exp: int) -> tuple[bool, str, dict[str, Any]]:
    """AddHeroExp 2897 / 战斗经验：为英雄增加经验并自动升级。"""
    hero = _hero_by_id(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    if int(hero.get("level", 1) or 1) >= HERO_LEVEL_MAX:
        return False, "HERO_LEVEL_MAX", {}
    info = _apply_hero_level_ups(hero, max(0, int(gained_exp)))
    return True, "", info


def hero_level_up(
    p: Player, hero_id: int, materials: list[tuple[int, int]]
) -> tuple[bool, str, dict[str, Any]]:
    """HeroLevelUp 248: 消耗升级材料（英雄经验道具）提升英雄等级。"""
    hero = _hero_by_id(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    if int(hero.get("level", 1) or 1) >= HERO_LEVEL_MAX:
        return False, "HERO_LEVEL_MAX", {}
    consumed: list[tuple[int, int]] = []
    total_exp = 0
    for item_id, num in materials:
        item_id, num = int(item_id), int(num)
        if item_id <= 0 or num <= 0:
            continue
        if item_count(p, item_id) < num:
            return False, "MATERIAL_NOT_ENOUGH", {}
        consumed.append((item_id, num))
        total_exp += num * HERO_EXP_PER_LEVEL
    if not consumed:
        return False, "NO_MATERIAL", {}
    for item_id, num in consumed:
        add_item(p, item_id, -num)
    info = _apply_hero_level_ups(hero, total_exp)
    info["consumed"] = consumed
    return True, "", info


# Round 132（D12 费用表按品质）：HeroLvUpSkill 1024 的真实「强化」费用 = 客户端技能页显示的技能点差额：
# PopupBox_HeroSkillLevelUp 费用块（mem16 L257 instr 726-741）：
#   GetHeroSkillQualityCfg(skillId).lvNeedSkillPoints[level+1] - lvNeedSkillPoints[level]
# 官方 HeroSkillQualityConf.pbin 为 AOEPBIN(AES-GCM) 不可读（pbin_rows 读不了，analysis/decrypt_pbin.py
# 明确不处理 AOEPBIN）→ 用真实客户端 UI 读数还原各品质费用：
#   档位系数（L1→2 … L9→10）: 1, 2, 6, 10, 14, 18, 22, 26, 30
#   品质基数: Q2=40、Q3=50、Q4=60、Q5=80（费用 = 基数 × 档位系数）
# 实机读数（技能页「强化」按钮上方技能点）：
#   Q4 持久战 200034（曹操）全 9 档：60/120/360/600/840/1080/1320/1560/1800
#      （r1930/r1944 60、r1946 120、r1932 360、r1933 600、r1934 840、r1935 1080、r1936 1320、r1985 1560、r1989 1800、r1990 已满级）
#   Q3 休整 200049（腓力四世）前 5 档：50/100/300/500/700（r1996/r1997/r1998/r1999/r2000）；余 4 档按 +200 推
#   Q5 蛮勇侵袭 200080（孙武）前 4 档：80/160/480/800（r2005/r2006/r2007/r2016）；余 5 档按 +320 推
#   Q2 激怒 200054（艳后）前 5 档：40/80/240/400/560（r2010/r2011/r2012/r2013/r2014）；余 4 档按 +160 推
# 界面只显示「技能点」一种费用（无铜钱图标），故铜钱=0；旧的“10*level 技能点+5000*level 铜钱”自建规则作废。
# 官方对照 ⚠️：Q2/Q5 后段与 Q3 后段为公式外推（未逐档实测）；Q2/Q3/Q4/Q5 之外的品质（若存在）未对照。
HERO_SKILL_QUALITY_BASE_POINTS: dict[int, int] = {2: 40, 3: 50, 4: 60, 5: 80}
HERO_SKILL_LEVEL_POINT_FACTORS: tuple[int, ...] = (1, 2, 6, 10, 14, 18, 22, 26, 30)
# 向后兼容：Q4（4★）逐级费用表
HERO_SKILL_LEVEL_POINTS: dict[int, int] = {
    i + 1: 60 * f for i, f in enumerate(HERO_SKILL_LEVEL_POINT_FACTORS)
}


def hero_skill_quality(skill_id: int) -> int:
    """技能品质（2/3/4/5）：取 hero_collect_data.SKILL_QUALITY（ItemConfData 信物 field17）。

    未映射技能（当前仅 200033/200038，不在可学技能/卡池）按 4★ 兜底。
    """
    import hero_collect_data as _hcd

    q = _hcd.SKILL_QUALITY.get(int(skill_id))
    return int(q) if q else 4


def hero_skill_level_cost(level: int, quality: int = 4) -> tuple[int, int]:
    """技能等级 level→level+1 的（技能点, 铜钱）费用（Round 132 按品质 + 实机 UI 读数）。"""
    cur = max(1, int(level))
    base = int(HERO_SKILL_QUALITY_BASE_POINTS.get(int(quality), 60))
    idx = min(max(cur, 1), len(HERO_SKILL_LEVEL_POINT_FACTORS)) - 1
    return base * int(HERO_SKILL_LEVEL_POINT_FACTORS[idx]), 0


def level_up_hero_skill(
    p: Player, skill_id: int = 0, hero_id: int = 0, one_key: int = 0
) -> tuple[bool, str, dict[str, Any]]:
    """HeroLvUpSkill 1024: 消耗技能点+铜钱提升英雄技能等级（上限10级）。

    oneKeyLv(3) > 0 且未指定 skillId 时：对 heroId 的全部技能各升 oneKeyLv 级。
    """
    targets: list[dict[str, Any]] = []
    if int(skill_id or 0) > 0:
        sk = next((s for s in p.skills if int(s.get("id", 0)) == int(skill_id)), None)
        if sk is not None:
            targets.append(sk)
    elif int(hero_id or 0) > 0:
        hero = _hero_by_id(p, int(hero_id))
        if hero is not None:
            for sid in hero.get("skills") or []:
                sk = next((s for s in p.skills if int(s.get("id", 0)) == int(sid)), None)
                if sk is not None:
                    targets.append(sk)
    if not targets:
        return False, "SKILL_NOT_FOUND", {}
    times = max(1, int(one_key or 1))
    upgraded: list[dict[str, int]] = []
    copper_key = str(COPPER_RESOURCE_ID)
    for _ in range(times):
        progressed = False
        for sk in targets:
            cur = int(sk.get("level", 1) or 1)
            if cur >= HERO_SKILL_LEVEL_MAX:
                continue
            quality = hero_skill_quality(int(sk.get("id", 0)))
            need_points, need_copper = hero_skill_level_cost(cur, quality)
            copper = float((p.resources.get(copper_key) or {}).get("stock", 0.0))
            if int(p.skill_points) < need_points or copper < need_copper:
                continue
            p.skill_points = int(p.skill_points) - need_points
            (p.resources.get(copper_key) or {})["stock"] = copper - need_copper
            p.coins[str(COIN_COPPER)] = int((p.resources.get(copper_key) or {}).get("stock", 0.0))
            sk["level"] = cur + 1
            upgraded.append(
                {
                    "skill": int(sk.get("id", 0)),
                    "from": cur,
                    "to": cur + 1,
                    "points": need_points,
                    "copper": need_copper,
                    "quality": quality,
                }
            )
            progressed = True
        if not progressed:
            break
    if not upgraded:
        return False, "SKILL_LEVEL_UP_FAILED", {}
    return True, "", {"upgraded": upgraded, "skillPoints": int(p.skill_points)}


def one_key_star_up(p: Player, hero_id: int) -> tuple[bool, str, dict[str, Any]]:
    """HeroOneKeyStarUp 490: 连续进阶直到将印/信物不足或满阶。

    Round 127（D13）：每步复用 ``star_up_hero``（将印优先、信物补足），
    steps 记录每步 from/to/need/used/left/leftSurmount。入口未实机定位（见 D13 残留）。
    """
    steps: list[dict[str, Any]] = []
    while True:
        ok, err, info = star_up_hero(p, hero_id)
        if not ok:
            if steps:
                break
            return False, err, {}
        steps.append(info)
        hero = _hero_by_id(p, hero_id)
        if hero is None or int(hero.get("star_level", 1) or 1) >= HERO_STAR_MAX:
            break
    return True, "", {"steps": steps, "star": int((_hero_by_id(p, hero_id) or {}).get("star_level", 1))}


def surmount_hero(
    p: Player, hero_id: int, items: list[tuple[int, int]]
) -> tuple[bool, str, dict[str, Any]]:
    """HeroSurmount 1031: 使用指定道具（将印/信物）完成一次英雄进阶（星级+1）。

    Round 127（D13）：官方将印说明「XX的将印，仅能用于英雄进阶」；将印可按 1:1
    替代信物。1031 的 item 列表只允许该英雄的将印(27000+heroId) 或信物
    (19000+heroId)，数量合计必须等于下一星级所需数量（HERO_STAR_SACRED_COST），
    否则拒绝且不扣道具。客户端 246 才是当前实机出发的进阶协议（将印优先由服务端
    扣）；1031 入口尚未在实机定位，规则为自建（依据道具说明/面板文本）。
    """
    hero = _hero_by_id(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    cur = int(hero.get("star_level", hero.get("star", 1)) or 1)
    if cur >= HERO_STAR_MAX:
        return False, "HERO_MAX_STAR", {}
    need = HERO_STAR_SACRED_COST.get(cur + 1, 2)
    sacred_id = HERO_SACRED_ITEM.get(int(hero_id))
    surmount_id = HERO_SURMOUNT_ITEM.get(int(hero_id))
    valid_items = {int(x) for x in (sacred_id, surmount_id) if x is not None}
    need_map: dict[int, int] = {}
    for item_id, num in items:
        item_id, num = int(item_id), int(num)
        if item_id > 0 and num > 0:
            need_map[item_id] = need_map.get(item_id, 0) + num
    if not need_map:
        return False, "NO_ITEM", {}
    for item_id in need_map:
        if item_id not in valid_items:
            return False, "INVALID_ITEM", {"itemId": item_id, "heroId": int(hero_id)}
    total = sum(need_map.values())
    if total != need:
        return False, "ITEM_COUNT_MISMATCH", {"need": need, "total": total}
    for item_id, num in need_map.items():
        if item_count(p, item_id) < num:
            return False, "ITEM_NOT_ENOUGH", {}
    _mark_base_star(hero)
    for item_id, num in need_map.items():
        _record_hero_cost(hero, "cost_sacred", item_id, num)
        add_item(p, item_id, -num)
    hero["star_level"] = cur + 1
    hero.pop("star", None)
    attr_gain = _grant_star_attr_points(hero, cur + 1)
    return True, "", {
        "from": cur,
        "to": cur + 1,
        "need": need,
        "consumed": need_map,
        "attrPointGain": attr_gain,
        "attrPoint": int(hero.get("attr_point", 0) or 0),
    }


def combine_item(
    p: Player, src_item_id: int, combine_num: int = 1
) -> tuple[bool, str, dict[str, Any]]:
    """CombineItem 1004/1005: 按 CombineItemConf 把碎片合成目标道具。

    Round 127（D13）：规则表 1008 行来自 CombineItemConf.pbin（``server/combine_items.json``）：
    srcItemId -> (need, targetItemId, targetNum)。每合成 1 次消耗 need 个源道具、
    产出 targetNum 个目标道具；``combineNum`` 为合成次数（默认 1，客户端可一次多项）。
    英雄碎片→英雄卡示例：32006 贞德碎片×40 -> 1001 贞德；随后 ComposeHero(244) 用卡解锁英雄。
    """
    src = int(src_item_id or 0)
    times = int(combine_num or 1)
    rule = COMBINE_ITEMS.get(src)
    if rule is None:
        return False, "COMBINE_NOT_FOUND", {}
    if times <= 0:
        return False, "COMBINE_NUM_INVALID", {}
    need, target, target_num = rule
    need_total = need * times
    if item_count(p, src) < need_total:
        return False, "ITEM_NOT_ENOUGH", {}
    add_item(p, src, -need_total)
    add_item(p, target, target_num * times)
    return True, "", {
        "src": src,
        "combineNum": times,
        "consumed": need_total,
        "target": target,
        "targetNum": target_num * times,
    }


def one_click_level_up(
    p: Player,
    hero_targets: list[tuple[int, int]],
    skill_targets: list[tuple[int, int]],
) -> tuple[bool, str, dict[str, Any]]:
    """OneClickLevelUp 4739/4740: 背包「信物」页「一键进阶」→ PopupBox_RapidAdvancement。

    Round 128（D13 实机入口）：客户端「一键进阶」发送 **4739 OneClickLevelUp_C2S**
    {1: upType, 2: repeated HeroLevelUpgrade{1: heroId, 2: heroStar},
     3: repeated SkillLevelUpgrade{1: skillId, 2: skillLevel}}（不是旧 490）。
    实机 body 例：`0801120410040810120410020813` = upType=1, 英雄 16→4★、19→2★。

    规则（自建，依据面板预览与 246/1026 同一消耗表）：
    - 英雄：从当前星级逐级升到 heroStar（1..HERO_STAR_MAX），每级复用
      ``star_up_hero``（将印优先、信物补足）→ 先整体预校验所有目标材料足够才扣，
      任一不足返回 SACRED_NOT_ENOUGH 且不产生任何变更；
    - 技能：PopupBox_RapidAdvancement 技能页列「进阶预览 / 消耗信物/将印」= **技能升阶**
      （不是技能等级 1024）：从当前阶逐级升到 skillLevel（1..SKILL_STAGE_MAX=5），
      复用 ``stage_up_skill``（技能信物 22000+skillId%100000）→ 预校验信物；
      不足返回 SACRED_NOT_ENOUGH 不扣；
    - 越界/非法目标：BAD_AIM_STAR / BAD_AIM_LEVEL / HERO_NOT_FOUND / SKILL_NOT_FOUND。
    """
    # ---- pre-validate heroes (simulate consumption; no mutation yet)
    sim_s: dict[int, int] = {}
    sim_v: dict[int, int] = {}
    hero_plan: list[tuple[int, int]] = []
    for raw_hid, raw_target in hero_targets:
        hid = int(raw_hid or 0)
        target = int(raw_target or 0)
        hero = _hero_by_id(p, hid)
        if hero is None:
            return False, "HERO_NOT_FOUND", {"heroId": hid}
        cur = int(hero.get("star_level", hero.get("star", 1)) or 1)
        if target <= cur or target > HERO_STAR_MAX:
            return False, "BAD_AIM_STAR", {"heroId": hid, "star": cur, "target": target}
        sur = HERO_SURMOUNT_ITEM.get(hid)
        sac = HERO_SACRED_ITEM.get(hid)
        s = sim_s.get(hid, item_count(p, sur) if sur is not None else 0)
        v = sim_v.get(hid, item_count(p, sac) if sac is not None else 0)
        for aim in range(cur + 1, target + 1):
            need = HERO_STAR_SACRED_COST.get(aim, 2)
            take_s = min(s, need)
            take_v = need - take_s
            if take_v > v:
                return False, "SACRED_NOT_ENOUGH", {"heroId": hid, "star": aim}
            s -= take_s
            v -= take_v
        sim_s[hid] = s
        sim_v[hid] = v
        hero_plan.append((hid, target))
    # ---- pre-validate skills (stage-up via skill sacred items)
    sim_skill_items: dict[int, int] = {}
    skill_plan: list[tuple[int, int]] = []
    for raw_sid, raw_target in skill_targets:
        sid = int(raw_sid or 0)
        target = int(raw_target or 0)
        sk = next((s for s in p.skills if int(s.get("id", 0)) == sid), None)
        if sk is None:
            return False, "SKILL_NOT_FOUND", {"skillId": sid}
        cur = int(sk.get("stage", 1) or 1)
        if target <= cur or target > SKILL_STAGE_MAX:
            return False, "BAD_AIM_LEVEL", {"skillId": sid, "stage": cur, "target": target}
        item_id = skill_sacred_item(sid)
        have = sim_skill_items.get(item_id, item_count(p, item_id))
        for aim in range(cur + 1, target + 1):
            need = SKILL_STAGE_SACRED_COST.get(aim, 1)
            if have < need:
                return False, "SACRED_NOT_ENOUGH", {"skillId": sid, "stage": aim, "item": item_id}
            have -= need
        sim_skill_items[item_id] = have
        skill_plan.append((sid, target))
    # ---- apply heroes
    hero_done: list[dict[str, Any]] = []
    for hid, target in hero_plan:
        steps: list[dict[str, Any]] = []
        while int(_hero_by_id(p, hid).get("star_level", 1) or 1) < target:
            cur = int(_hero_by_id(p, hid).get("star_level", 1) or 1)
            ok, err, info = star_up_hero(p, hid, cur + 1)
            if not ok:
                return False, err, {"heroId": hid, "done": hero_done}
            steps.append(info)
        hero_done.append(
            {"heroId": int(hid), "from": int(steps[0]["from"]), "to": target, "steps": steps}
        )
    # ---- apply skills (stage-up)
    skill_done: list[dict[str, Any]] = []
    for sid, target in skill_plan:
        sk = next((s for s in p.skills if int(s.get("id", 0)) == sid), None)
        cur = int((sk or {}).get("stage", 1) or 1)
        steps: list[dict[str, Any]] = []
        while int((sk or {}).get("stage", 1) or 1) < target:
            ok, err, info = stage_up_skill(p, sid)
            if not ok:
                return False, err, {"skillId": sid, "done": skill_done}
            steps.append(info)
        skill_done.append(
            {
                "skillId": int(sid),
                "from": cur,
                "to": int((sk or {}).get("stage", 1) or 1),
                "steps": steps,
            }
        )
    return True, "", {"heroes": hero_done, "skills": skill_done}


def reset_cd_time(p: Player, reset_type: int, reset_cnt: int = 0, now_ms: int | None = None) -> int:
    """1563 GetResetCdTime_C2S {1:type, 3:resetCnt} → 1564 {1:cdTime}（剩余冷却秒数）。

    HeroResetType：1=Hero（英雄重置）、2=HeroSkill（技能重置）；其余按英雄处理。
    """
    now_s = (int(time.time() * 1000) if now_ms is None else int(now_ms)) // 1000
    ri = p.hero_reset_info if isinstance(getattr(p, "hero_reset_info", None), dict) else {}
    end = int(ri.get("heroCoolingEnd" if int(reset_type or 0) != 2 else "skillCoolingEnd", 0) or 0)
    return max(0, end - now_s)


def hero_reset(
    p: Player,
    hero_id: int,
    use_item: bool = False,
    use_no_lose_item: bool = False,
    use_silver: bool = False,
    now_ms: int | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    """1333 ResetHero_C2S {1:heroId,2:useItem,3:useNoLoseItem,4:useSilver} → 1334（空）+552。

    规则（文本 Reset_Hero_Des_1 + 自建简化，见 HERO_RESET_* 常量注释）：
    - 冷却中必须用 2056 英雄重置券 / 2057 无损重置券 / 帝国币（自建 1000）其一立即重置；未冷却免费；
    - 返还英雄已消耗的养成信物（cost_sacred/cost_skill_sacred/cost_common 记录），星级回到 base_star（首次升星前）；
    - 英雄等级保留；技能点返还（新手 100%/其他 80%）与装配技能卸载本轮未实现（见文档残留）。
    """
    hero = _hero_by_id(p, hero_id)
    if hero is None:
        return False, "HERO_NOT_FOUND", {}
    # 注意：resetInfo.heroCoolingEnd 客户端按“秒级时间戳”（与 serverUTCTs 秒相减）解析，存秒不存毫秒
    now_s = (int(time.time() * 1000) if now_ms is None else int(now_ms)) // 1000
    ri = p.hero_reset_info if isinstance(getattr(p, "hero_reset_info", None), dict) else {}
    cooling = int(ri.get("heroCoolingEnd", 0) or 0) > now_s
    pay: dict[str, int] = {}
    if use_item:
        if item_count(p, HERO_RESET_ITEM) < 1:
            return False, "RESET_ITEM_NOT_ENOUGH", {"itemId": HERO_RESET_ITEM}
        pay["item"] = HERO_RESET_ITEM
    elif use_no_lose_item:
        if item_count(p, HERO_NOLOSE_RESET_ITEM) < 1:
            return False, "RESET_ITEM_NOT_ENOUGH", {"itemId": HERO_NOLOSE_RESET_ITEM}
        pay["item"] = HERO_NOLOSE_RESET_ITEM
    elif use_silver:
        if int(p.coins.get(str(COIN_SILVER), 0) or 0) < HERO_RESET_SILVER_COST:
            return False, "COIN_NOT_ENOUGH", {"need": HERO_RESET_SILVER_COST}
        pay["silver"] = HERO_RESET_SILVER_COST
    elif cooling:
        return False, "RESET_CD", {"coolingEnd": int(ri.get("heroCoolingEnd", 0) or 0)}
    refund: dict[int, int] = {}
    for key in ("cost_sacred", "cost_skill_sacred", "cost_common"):
        book = hero.get(key)
        if isinstance(book, dict):
            for iid_s, num in book.items():
                try:
                    iid_i, n_i = int(iid_s), int(num)
                except Exception:
                    continue
                if iid_i > 0 and n_i > 0:
                    add_item(p, iid_i, n_i)
                    refund[iid_i] = refund.get(iid_i, 0) + n_i
        if key in hero:
            hero[key] = {}
    from_star = int(hero.get("star_level", hero.get("star", 1)) or 1)
    base_star = int(hero.get("base_star", from_star) or from_star)
    if base_star < from_star:
        hero["star_level"] = base_star
    hero.pop("base_star", None)
    hero.pop("star", None)
    if "item" in pay:
        add_item(p, int(pay["item"]), -1)
    if "silver" in pay:
        key = str(COIN_SILVER)
        p.coins[key] = int(p.coins.get(key, 0) or 0) - int(pay["silver"])
    cnt = int(ri.get("heroResetCnt", 0) or 0)
    if pay.get("item") == HERO_NOLOSE_RESET_ITEM:
        # 无损重置券（2057）：文本“重置后不会触发冷却时间” → 不增加次数、不改变现有冷却
        new_cnt = cnt
        secs = 0
        cool_end = int(ri.get("heroCoolingEnd", 0) or 0)
    else:
        new_cnt = cnt + 1
        secs = HERO_RESET_CD_SECS[min(cnt, len(HERO_RESET_CD_SECS) - 1)]
        cool_end = now_s + int(secs)
    ri["heroResetCnt"] = new_cnt
    ri["heroCoolingEnd"] = cool_end
    p.hero_reset_info = ri
    return True, "", {
        "heroId": int(hero_id),
        "fromStar": from_star,
        "toStar": int(hero.get("star_level", base_star)),
        "refund": refund,
        "paid": pay,
        "heroResetCnt": new_cnt,
        "heroCoolingEnd": cool_end,
        "coolingSec": int(secs),
        "skillPoints": int(p.skill_points),
    }


def hero_skill_stage_reset(
    p: Player, skill_id: int, now_ms: int | None = None
) -> tuple[bool, str, dict[str, Any]]:
    """1346 HeroSkillStageReset_C2S {1:skillId} → 1347（空）+552。

    返还该技能升阶消耗的信物（p.skill_cost_sacred[skillId]），技能阶恢复到 1（初始阶），不影响装配；
    冷却 2h→2h→1天（全技能共用）；冷却中拒绝 RESET_CD。
    """
    skill_id = int(skill_id)
    sk = next((s for s in p.skills if int(s.get("id", 0)) == skill_id), None)
    if sk is None:
        return False, "SKILL_NOT_FOUND", {}
    cur = int(sk.get("stage", 1) or 1)
    now_s = (int(time.time() * 1000) if now_ms is None else int(now_ms)) // 1000
    ri = p.hero_reset_info if isinstance(getattr(p, "hero_reset_info", None), dict) else {}
    if int(ri.get("skillCoolingEnd", 0) or 0) > now_s:
        return False, "RESET_CD", {"coolingEnd": int(ri.get("skillCoolingEnd", 0) or 0)}
    if cur <= 1:
        return False, "SKILL_STAGE_MIN", {"stage": cur}
    refund: dict[int, int] = {}
    book = (
        p.skill_cost_sacred.get(str(skill_id))
        if isinstance(getattr(p, "skill_cost_sacred", None), dict)
        else None
    )
    if isinstance(book, dict):
        for iid_s, num in book.items():
            try:
                iid_i, n_i = int(iid_s), int(num)
            except Exception:
                continue
            if iid_i > 0 and n_i > 0:
                add_item(p, iid_i, n_i)
                refund[iid_i] = refund.get(iid_i, 0) + n_i
        p.skill_cost_sacred[str(skill_id)] = {}
    sk["stage"] = 1
    cnt = int(ri.get("skillResetCnt", 0) or 0)
    secs = SKILL_RESET_CD_SECS[min(cnt, len(SKILL_RESET_CD_SECS) - 1)]
    ri["skillResetCnt"] = cnt + 1
    ri["skillCoolingEnd"] = now_s + int(secs)
    p.hero_reset_info = ri
    return True, "", {
        "skillId": skill_id,
        "fromStage": cur,
        "toStage": 1,
        "refund": refund,
        "skillResetCnt": cnt + 1,
        "skillCoolingEnd": ri["skillCoolingEnd"],
        "coolingSec": int(secs),
    }


def hero_property_values(h: dict[str, Any], p: Player | None = None) -> dict[int, float]:
    """Sandbox hero attributes until HeroConfigData (AOEPBIN) is decrypted.

    HeroAttrType: 1 武力(HAT_Force), 2 守备(HAT_Defence), 3 谋略(HAT_Strategy),
    4 摧城(HAT_DeCity).  The client shows the server value plus the config growth
    (e.g. "68.40 (+0.97)"); with no properties it showed "0.00".  These values
    are a transparent self-built formula keyed on level/star, not game data.
    """
    lv = max(1, int(h.get("level", 1)))
    star = max(1, int(h.get("star_level", h.get("star", 1))))
    base = 40 + 5 * lv + 4 * star
    props = {
        1: float(base),                    # 武力
        2: round(base * 1.1, 1),           # 守备
        3: round(base * 0.9, 1),           # 谋略
        4: round(base * 0.5, 1),           # 摧城
    }
    if p is not None:
        # 城堡设施加成：201/202/203 全体英雄武力/守备/谋略 (+3/级)，501-503 按英雄
        # 类型 (智谋型：谋略之杖 503) 追加武力/守备/谋略。
        bonus = hero_castle_tech_bonus(p, int(h.get("id", 0)))
        for attr_type in (1, 2, 3):
            props[attr_type] = round(props[attr_type] + bonus.get(attr_type, 0.0), 2)
    # 英雄属性点：每点 +1（HeroAddAttr 1006 / ResetHeroAttr 1040）
    for attr_type, cnt in hero_attr_adds(h).items():
        props[attr_type] = round(props[attr_type] + float(cnt), 2)
    # Round 147（D15）：天赋固定属性效果（实机 UI 原文：“不享受阵容加成”→ 固定加点，置于最后）：
    #   III 谋略专精：谋略 +20；VII 谋守双绝：谋略 +13、守备 +13。
    #   I/IV/V/VI/VIII 为兵种专精/全属性加成%/战斗效果，本服暂无对应战斗/加成模型（⚠️ 见 R147 证据）。
    try:
        import hero_talent as _ht

        _ta = _ht.active_ids(h)
        if 3 in _ta:
            props[3] = round(props[3] + 20.0, 2)
        if 7 in _ta:
            props[3] = round(props[3] + 13.0, 2)
            props[2] = round(props[2] + 13.0, 2)
    except Exception:
        pass
    return props


def _hero_entry(h: dict[str, Any], p: Player | None = None) -> bytes:
    """proto_Hero (userAttr.heroInfo.heroData / sceneUserAttr.heroData)."""
    lv = int(h.get("level", 1))
    star = int(h.get("star_level", h.get("star", 1)))
    props = hero_property_values(h, p)
    power = int(h.get("power") or round(sum(props.values()) * 10))
    # 领兵/出征上限：编队上限 = 队伍英雄 marchSoliderLimitUp 之和；城堡设施 101
    # 后勤营 (6001 部队出征上限) 按每名英雄 +value 计入。
    limit_up = int(h.get("march_solider_limit_up", 0))
    if p is not None:
        limit_up += castle_tech_march_limit(p)
    out = bytearray()
    out += proto.vint(1, int(h.get("id", 0)))
    out += proto.vint(4, lv)  # level
    out += proto.vint(9, power)  # power
    out += proto.vint(10, limit_up)  # marchSoliderLimitUp (编队士兵上限)
    out += proto.vint(16, star)
    out += proto.vint(20, int(h.get("exp", 0)))
    out += proto.vint(22, int(h.get("attr_point", 0) or 0))  # attrPoint (unspent)
    # Round 98（D18）：proto_Hero.isCollectorHero(34) —— 传奇英杰状态/英杰秘宝激活标志。
    # 客户端 HeroCollectorData.GetHeroIsCollector 读取 proto_Hero.isCollectorHero；
    # 传奇殿堂卡片“英杰状态未激活/已激活”与 HeroLotteryDataCtrl.cacheAdvanceState.isCollect 均源自此字段。
    if h.get("is_collector_hero"):
        out += proto.boolean(34, True)
    # property(19) repeated proto_HeroProperty{1:type, 2:value(float), 3:addPointCnt}
    adds = hero_attr_adds(h)
    for attr_type in (1, 2, 3, 4):
        out += proto.message(
            19,
            proto.vint(1, attr_type)
            + proto.float32(2, props[attr_type])
            + proto.vint(3, int(adds.get(attr_type, 0))),  # addPointCnt
        )
    # hero-owned skills: proto_Hero.skill(7) repeated proto_HeroSkill
    sids = h.get("skills") or HERO_SKILLS.get(int(h.get("id", 0)), [])
    _base_sids = [int(x) for x in HERO_SKILLS.get(int(h.get("id", 0)), [])]
    for sid in sids:
        level, stage = 1, 1
        if p is not None:
            sk = next((s for s in p.skills if int(s.get("id", 0)) == int(sid)), None)
            if sk is not None:
                level, stage = int(sk.get("level", 1)), int(sk.get("stage", 1))
        # Round 156（D15 第二装配槽口径）：proto_HeroSkill.category(5)（HeroSkillCategory：
        # 主将技=1 genera / 固有技能=2 inherent / 装配技能=3 equipSkill）。此前未发 category，
        # 客户端「解锁技能槽位」的条件“固有技能等级达到10级”按 category 找固有技能 → 永远未达成。
        if _base_sids and int(sid) == _base_sids[0]:
            _cat = 1
        elif len(_base_sids) > 1 and int(sid) == _base_sids[1]:
            _cat = 2
        else:
            _cat = 3
        msg = (
            proto.vint(1, int(sid))
            + proto.vint(2, level)
            + proto.vint(3, stage)
            + proto.vint(5, _cat)
        )
        # Round 90：proto_HeroSkill.equipHero(6) repeated int32 —— 装备该技能的英雄 id 列表。
        # 客户端 HeroDataCtrl.GetSkillNetInfo/GetHeroSkillNetData 读 equipHero；缺省会导致
        # PopupBox_HeroSkillLevelUp 里 GetHeroSkillNetData 取不到技能（m_BtnR 升级按钮隐藏）。
        if p is not None:
            for _ehid in _skill_equip_heroes(p, int(sid)):
                msg += proto.vint(6, _ehid)
        out += proto.message(7, msg)
    # Round 130（D5）：proto_Hero.heroSkillSlot(21) repeated int32 —— 额外装配槽技能。
    # 客户端 HeroDataCtrl.GetHeroSkillSlot / 槽位技能解析按 heroSkillSlot[index - slotIdOffset] 取技能
    # （HeroSkillSlotType: genera=1, inherent=2, equipSkill=3, tuPo=4；slotIdOffset=2，见 mem16 L121-224）。
    # 因此 equipSkillIndex(3) 取 heroSkillSlot[1]、tuPoIndex(4) 取 heroSkillSlot[2]；只写 hero.skill(7)
    # 时第三槽即使 1018 已装配成功也一直显示“+”（R130 实机 1018 hero=18 slot=0 skill=200034 已入存档、UI 未变）。
    hbase = [int(s) for s in HERO_SKILLS.get(int(h.get("id", 0)), [])]
    hextras = [int(s) for s in sids if int(s) not in hbase and int(s) > 0]
    _slots = equip_skill_slots(h, p)
    for _sid in hextras[:_slots]:
        out += proto.vint(21, _sid)
    if not hextras:
        # repeated 字段在 552 中是合并追加；空时发 heroSkillSlot_is_cleared(2021)=true 清客户端旧缓存。
        out += proto.boolean(2021, True)
    # Round 132（5999）：proto_Hero.heroSkillSlotBackup(75) repeated int32 + heroSkillSlotBackup_is_cleared(2075)。
    # 备用技能槽（RPTT_Backup/休闲等备用配置）；技能页圆形箭头 ExchangeHeroEquipSkillLocation 交换
    # “当前装配槽 heroSkillSlot” ↔ “备用槽 heroSkillSlotBackup”。
    hbackup = [int(s) for s in (h.get("skill_slot_backup") or []) if int(s) > 0]
    for _sid in hbackup[:_slots]:
        out += proto.vint(75, _sid)
    if not hbackup:
        out += proto.boolean(2075, True)
    # Round 110（D17）：英雄养成/技能升阶已消耗信物 → 英雄简介「培养消耗」与重置按钮可见条件。
    # proto_Hero: 26 costHeroSacredObject / 27 costSkillSacredObject / 28 costCommonSacredObject。
    # 注意：552 对 repeated 字段是合并追加，空列表不会清客户端缓存 → 为空时发 *_is_cleared(4026/4027/4028)=true，
    # 否则英雄重置后英雄简介仍显示旧的“培养消耗”。
    for fnum, clear_f, key in (
        (26, 4026, "cost_sacred"),
        (27, 4027, "cost_skill_sacred"),
        (28, 4028, "cost_common"),
    ):
        book = h.get(key)
        emitted = 0
        if isinstance(book, dict):
            for iid_s, num in book.items():
                try:
                    iid_i, n_i = int(iid_s), int(num)
                except Exception:
                    continue
                if iid_i > 0 and n_i > 0:
                    out += proto.message(fnum, proto.vint(1, iid_i) + proto.vint(2, n_i))
                    emitted += 1
        if emitted == 0:
            out += proto.boolean(clear_f, True)
    # Round 153（D17）：proto_Hero.selectSoldierAndStyleInfo(51) / inbornAbilibyInfo(52)
    # （1948 兵种重置 / 2936 先天能力重置 的状态；自建规则见 hero_reset_ext.py）。
    _sel = h.get("select_soldier") if isinstance(h.get("select_soldier"), dict) else {}
    if _sel:
        _m = proto.vint(1, int(_sel.get("selectSoldierCnt", 0) or 0)) + proto.vint(
            2, int(_sel.get("selectBattleTypeCnt", 0) or 0)
        )
        if int(_sel.get("nextSelectSoldierTagSec", 0) or 0) > 0:
            _m += proto.vint(3, int(_sel["nextSelectSoldierTagSec"]))
        if int(_sel.get("nextSelectBattleTypSec", 0) or 0) > 0:
            _m += proto.vint(4, int(_sel["nextSelectBattleTypSec"]))
        out += proto.message(51, _m)
    _ib = h.get("inborn_ability") if isinstance(h.get("inborn_ability"), dict) else {}
    if _ib:
        _m = proto.vint(1, int(_ib.get("totalInbornAbilibyPoint", 0) or 0)) + proto.vint(
            2, int(_ib.get("usedInbornAbilibyPoint", 0) or 0)
        )
        for _t in _ib.get("inbornAbiliby") or []:
            if isinstance(_t, dict) and int(_t.get("id", 0) or 0) > 0:
                _m += proto.message(
                    3,
                    proto.vint(1, int(_t.get("id", 0)))
                    + proto.vint(2, int(_t.get("activate", 1) or 1))
                    + proto.vint(4, int(_t.get("level", 1) or 1)),
                )
        if int(_ib.get("resetTimes", 0) or 0) > 0:
            _m += proto.vint(4, int(_ib["resetTimes"]))
        if int(_ib.get("nextCanResetTimeSec", 0) or 0) > 0:
            _m += proto.vint(5, int(_ib["nextCanResetTimeSec"]))
        if int(_ib.get("version", 0) or 0) > 0:
            _m += proto.vint(6, int(_ib["version"]))
        out += proto.message(52, _m)
    # Round 147（D15）：proto_Hero.talent(18) repeated proto_HeroTalent{1:id, 2:activate,
    # 3:specialTalentTrait, 4:level}；空则 talent_is_cleared(4018)=true。数据/规则见 hero_talent.py。
    try:
        import hero_talent as _ht

        out += _ht.proto_fields(h)
    except Exception:
        pass
    # Round 159（D16）：穿戴装备 EquipArms(3620) 后的 552 联动 —— proto_Hero 装备展示字段。
    # 客户端 Weapon.Data.GetHeroEquipWeapon(heroId) 读 lastEquipArmId(74) → GetEquipDataByUId → confId
    # （WeaponDataCtrl.lua L225-229）；Menu_HeroListN 读 armsUniqueId(68) 刷新模型；另发
    # equippedWeaponUniqueId(48) 保持一致。归属真源 = hero_arms[].equippedHeroId（552 190）。
    if p is not None:
        _hid = int(h.get("id", 0) or 0)
        _arm_uid = 0
        _arms = getattr(p, "hero_arms", None)
        if isinstance(_arms, list):
            for _a in _arms:
                if not isinstance(_a, dict):
                    continue
                if int(_a.get("equippedHeroId", 0) or 0) == _hid and int(_a.get("uniqueId", 0) or 0) > 0:
                    _arm_uid = int(_a.get("uniqueId"))
                    break
        # Round 160：卸下（3620 uniqueId=0）后必须**显式发 0**——552 对 optional 字段是合并语义
        # （缺省不清旧值）：实机卸下后 552 未带 74 时，英雄页装备槽仍显示百里剑（r2518）；
        # 改发 48/68/74=0 以清客户端旧值（未穿戴英雄同样发 0，等价于无装备）。
        out += proto.vint(48, _arm_uid)  # equippedWeaponUniqueId
        out += proto.vint(68, _arm_uid)  # armsUniqueId
        out += proto.vint(74, _arm_uid)  # lastEquipArmId
    return bytes(out)


def _skill_equip_heroes(p: Player, skill_id: int) -> list[int]:
    """装备(拥有)某技能的英雄 id 列表（proto_HeroSkill.equipHero(6)）。"""
    out: list[int] = []
    for h in p.heroes:
        sids = h.get("skills") or HERO_SKILLS.get(int(h.get("id", 0)), [])
        if int(skill_id) in [int(x) for x in sids]:
            out.append(int(h.get("id", 0)))
    return out


def _hero_info(p: Player) -> bytes:
    """proto_HeroInfo (userAttr field 25): owned heroes in heroData(1)."""
    out = bytearray()
    for h in p.heroes:
        out += proto.message(1, _hero_entry(h, p))
    # learned skills: proto_HeroInfo.skill(13) repeated proto_HeroSkill
    for sk in p.skills:
        sid = int(sk.get("id", 0))
        # Round 156：heroInfo.skill(13) 也补 category(5)（1 主将/2 固有/3 装配）
        _skcat = 3
        for _h in p.heroes:
            _b = [int(x) for x in HERO_SKILLS.get(int(_h.get("id", 0)), [])]
            if _b and sid == _b[0]:
                _skcat = 1
                break
            if len(_b) > 1 and sid == _b[1]:
                _skcat = 2
                break
        msg = (
            proto.vint(1, sid)
            + proto.vint(2, int(sk.get("level", 1)))
            + proto.vint(3, int(sk.get("stage", 1)))
            + proto.vint(5, _skcat)
        )
        # Round 90：equipHero(6) repeated int32 —— 装备该技能的英雄 id 列表（见 _skill_equip_heroes）。
        for _ehid in _skill_equip_heroes(p, sid):
            msg += proto.vint(6, _ehid)
        out += proto.message(13, msg)
    out += proto.vint(8, int(p.skill_points))
    # Round 110（D17）：heroInfo.resetInfo(23) proto_ResetInfo{1:heroResetCnt,2:heroCoolingEnd,
    # 3:skillResetCnt,4:skillCoolingEnd,5:cleanCdFlag,6:skillLevelResetCnt}
    ri = p.hero_reset_info if isinstance(getattr(p, "hero_reset_info", None), dict) else {}
    out += proto.message(
        23,
        proto.vint(1, int(ri.get("heroResetCnt", 0) or 0))
        + proto.vint(2, int(ri.get("heroCoolingEnd", 0) or 0))
        + proto.vint(3, int(ri.get("skillResetCnt", 0) or 0))
        + proto.vint(4, int(ri.get("skillCoolingEnd", 0) or 0))
        + proto.vint(5, int(ri.get("cleanCdFlag", 0) or 0))
        + proto.vint(6, int(ri.get("skillLevelResetCnt", 0) or 0)),
    )
    # Round 154（D15 后续）：heroInfo.talentCoreItem(4) repeated proto_HeroTalentCoreItem
    # {1:id, 2:confId, 3:level, 4:exp, 5:subAttrId, 6:bindHeroId}；空则 talentCoreItem_is_cleared(4004)=true。
    _cores = p.talent_cores if isinstance(getattr(p, "talent_cores", None), list) else []
    _emitted_cores = 0
    for _c in _cores:
        if not isinstance(_c, dict):
            continue
        _cid = int(_c.get("id", 0) or 0)
        _ccf = int(_c.get("confId", 0) or 0)
        if _cid <= 0 or _ccf <= 0:
            continue
        _m = (
            proto.vint(1, _cid)
            + proto.vint(2, _ccf)
            + proto.vint(3, max(1, int(_c.get("level", 1) or 1)))
            + proto.vint(4, int(_c.get("exp", 0) or 0))
        )
        if int(_c.get("subAttrId", 0) or 0) > 0:
            _m += proto.vint(5, int(_c["subAttrId"]))
        if int(_c.get("bindHeroId", 0) or 0) > 0:
            _m += proto.vint(6, int(_c["bindHeroId"]))
        out += proto.message(4, _m)
        _emitted_cores += 1
    if _emitted_cores == 0:
        out += proto.boolean(4004, True)
    out += proto.message(2, _hero_recruit_attr(p))  # proto_HeroRecruit
    # Round 103（D9）：heroInfo.atlasTask(21) repeated proto_HeroAtlasTask{1:id,2:cur,3:num,4:hasReward}。
    # 客户端 HeroCollectData.GetHeroCollectNetInfo(id) 读取
    # mgr.userAttr.query.userAttr.heroInfo.atlasTask:Get()[id]；缺失时 Menu_HeroCollect
    # InitUIWithParam 第 260 行 netInfo.cur 报 nil。任务行由 _hero_atlas_tasks 提供。
    for t in _hero_atlas_tasks(p):
        msg = (
            proto.vint(1, int(t.get("id", 0)))
            + proto.vint(2, int(t.get("cur", 0)))
            + proto.vint(3, int(t.get("num", 0)))
        )
        if t.get("hasReward"):
            msg += proto.boolean(4, True)
        out += proto.message(21, msg)
    return bytes(out)


# Round 103（D9）：招募豪礼 / 英雄图鉴（heroInfo.atlasTask 21）。
# 行 id 由实机探测反推（客户端 showCfg 的 17 个配置行，列表前 5 行可见、其余横向滑动可见）：
# 传说（橙，HeroQuality 5）id 1–10 共 10 行；史诗（紫，HeroQuality 4）id 13–19 共 7 行。
# 官方 AtlasRewardData 为 AOEPBIN(AES-GCM) 容器，服务端无法解出官方档位阈值 num 与
# rewardId → 以下阈值与奖励为**自建规则**；界面上的奖励图标/数量仍由客户端官方配置
# （showCfg.rewardId）绘制。顶部“传说数量/史诗数量 x/max”的 max 为各行 num 的最大值。
# cur = 已拥有英雄数 + 已拥有技能数（按品质分别统计，文案“按照英雄与技能合并计数”）。
ATLAS_TASK_DEFS: tuple[dict[str, Any], ...] = (
    {"id": 1, "quality": 5, "num": 1},
    {"id": 2, "quality": 5, "num": 2},
    {"id": 3, "quality": 5, "num": 3},
    {"id": 4, "quality": 5, "num": 4},
    {"id": 5, "quality": 5, "num": 5},
    {"id": 6, "quality": 5, "num": 6},
    {"id": 7, "quality": 5, "num": 7},
    {"id": 8, "quality": 5, "num": 8},
    {"id": 9, "quality": 5, "num": 9},
    {"id": 10, "quality": 5, "num": 10},
    {"id": 13, "quality": 4, "num": 1},
    {"id": 14, "quality": 4, "num": 2},
    {"id": 15, "quality": 4, "num": 3},
    {"id": 16, "quality": 4, "num": 5},
    {"id": 17, "quality": 4, "num": 8},
    {"id": 18, "quality": 4, "num": 12},
    {"id": 19, "quality": 4, "num": 19},
)

# 奖励映射（Round 143 依据图标旁证对齐）：id -> [(itemId, num)]。官方 AtlasRewardData.rewardId
# 仍不可读（AOEPBIN），但官方图鉴豪礼行图标（金/紫“胡须头像币”，数量 1/2）与 ItemConfData 的
# 23002「通用传说信物」(q5，金) / 23001「通用史诗信物」(q4，紫) 背包图标一致（r2097 官方行 vs
# r2121/r2122 背包详情）；原自建 30137 帝国金币 / 30136 霸主金币 图标（金卷纹/另一紫币）不匹配。
# 故传说档 23002×1、史诗档 23001×2；档位阈值 num 仍为自建（官方 num 不可读）→ D9 官方对照仍 ⚠️。
ATLAS_TASK_REWARDS: dict[int, list[tuple[int, int]]] = {
    **{i: [(23002, 1)] for i in range(1, 11)},
    **{i: [(23001, 2)] for i in range(13, 20)},
}


def hero_atlas_counts(p: Player) -> dict[int, int]:
    """已拥有英雄 + 已拥有技能按品质合并计数（传说 5 / 史诗 4）。"""
    import hero_collect_data as _hcd

    counts: dict[int, int] = {}
    for h in p.heroes:
        q = _hcd.HERO_QUALITY.get(int(h.get("id", 0)))
        if q:
            counts[int(q)] = counts.get(int(q), 0) + 1
    for sk in p.skills:
        q = _hcd.SKILL_QUALITY.get(int(sk.get("id", 0)))
        if q:
            counts[int(q)] = counts.get(int(q), 0) + 1
    return counts


def default_hero_atlas_tasks(p: Player) -> list[dict[str, Any]]:
    counts = hero_atlas_counts(p)
    return [
        {
            "id": int(d["id"]),
            "cur": int(counts.get(int(d["quality"]), 0)),
            "num": int(d["num"]),
            "hasReward": False,
        }
        for d in ATLAS_TASK_DEFS
    ]


def ensure_hero_atlas_tasks(p: Player) -> list[dict[str, Any]]:
    """确保存档中有 10 行图鉴任务，并把 cur 同步为当前英雄+技能合并计数。"""
    if not isinstance(getattr(p, "hero_atlas_tasks", None), list) or not p.hero_atlas_tasks:
        p.hero_atlas_tasks = default_hero_atlas_tasks(p)
    counts = hero_atlas_counts(p)
    by_id = {
        int(t.get("id", 0)): t
        for t in p.hero_atlas_tasks
        if isinstance(t, dict)
    }
    for d in ATLAS_TASK_DEFS:
        tid = int(d["id"])
        row = by_id.get(tid)
        if row is None:
            row = {
                "id": tid,
                "cur": int(counts.get(int(d["quality"]), 0)),
                "num": int(d["num"]),
                "hasReward": False,
            }
            p.hero_atlas_tasks.append(row)
            by_id[tid] = row
        row["id"] = tid
        row["cur"] = int(counts.get(int(d["quality"]), 0))
        row["num"] = int(d["num"])
        row["hasReward"] = bool(row.get("hasReward", False))
    return p.hero_atlas_tasks


def _hero_atlas_tasks(p: Player) -> list[dict[str, Any]]:
    """下发用：heroInfo.atlasTask(21) 行（id/cur/num/hasReward）。"""
    return ensure_hero_atlas_tasks(p)


def claim_hero_atlas_reward(p: Player, task_id: int) -> tuple[bool, str, dict[str, Any]]:
    """领取招募豪礼/图鉴奖励（1466 GrantAtlasReward_C2S）。

    校验行存在、未领取、cur>=num；置 hasReward=true 并按奖励映射发奖（add_item；R143 对齐
    23002 通用传说信物×1 / 23001 通用史诗信物×2）。
    """
    rows = ensure_hero_atlas_tasks(p)
    row = next((t for t in rows if int(t.get("id", 0)) == int(task_id)), None)
    if row is None:
        return False, "ATLAS_TASK_UNKNOWN", {"id": int(task_id)}
    if row.get("hasReward"):
        return False, "ATLAS_TASK_CLAIMED", {"id": int(task_id)}
    if int(row.get("cur", 0)) < int(row.get("num", 0)):
        return False, "ATLAS_TASK_NOT_COMPLETE", {
            "id": int(task_id),
            "cur": int(row.get("cur", 0)),
            "num": int(row.get("num", 0)),
        }
    rewards = list(ATLAS_TASK_REWARDS.get(int(task_id), []))
    for item_id, num in rewards:
        add_item(p, int(item_id), int(num))
    row["hasReward"] = True
    return True, "", {
        "id": int(task_id),
        "rewards": [{"id": int(i), "n": int(n)} for i, n in rewards],
    }


def extro_since(e: dict[str, Any] | None, kind: str = "Orange") -> int:
    """Round 135：取当前累计未出橙/紫抽数（since*），兼容旧档。

    新版 extro 直接有 `sinceOrange/sincePurple`；R133 之前旧档只存 10 进制
    `before*/next*`（旧公式 before=max(1,10-since%10)、next=max(1,10-after%10)），
    此时由 `next*`（抽后累计）反推：since = (10 - next) % 10；无 next 时用 before 反推。
    """
    if not isinstance(e, dict):
        return 0
    key = f"since{kind}"
    if e.get(key) is not None:
        try:
            return int(e.get(key) or 0)
        except Exception:
            return 0
    for src in (f"next{kind}", f"before{kind}"):
        v = e.get(src)
        if v is not None:
            try:
                return (10 - int(v)) % 10
            except Exception:
                pass
    return 0


def _recruit_extro_info(e: dict[str, Any], now: int) -> bytes:
    """proto_RecruitExtroInfo (heroRecruit.extroInfo(26)): 保底/心愿计数.

    招募结果弹窗 PopupBox_HeroLotteryShowReward 读取 heroInfo.heroRecruit.extroInfo
    （此前缺失导致 "attempt to index a nil value (local 'extroInfo')"）；这里把
    最近一次招募的卡池、获得橙卡数、招募序号与保底剩余次数一并推给客户端。
    """
    # Round 133：官方 552 抓包 (official_rootattr_big/552_004.json) 语义 —— before*=已累计未出橙/紫抽数
    # （fresh=0），next*=距下次必得还差抽数（fresh 橙=25、紫=5；池 4 橙=50）。见 hero_recruit._pity_cycle。
    out = (
        proto.vint(1, int(e.get("poolId", 600) or 600))  # poolId
        + proto.vint(2, int(e.get("gainedOrange", 0) or 0))  # gainedOrange
        + proto.vint(3, int(e.get("recruitIndex", 0) or 0))  # recruitIndex
        + proto.vint(4, int(e.get("beforeOrange", 0) or 0))  # beforeOrange
        + proto.vint(5, int(e.get("beforePurple", 0) or 0))  # beforePurple
        + proto.vint(7, int(e.get("nextOrange", 25) or 25))  # nextOrange
        + proto.vint(8, int(e.get("nextPurple", 5) or 5))  # nextPurple
        + proto.vint(9, int(e.get("closeTime", now + 86400 * 60)))  # timeLimitPoolCloseTime
        + proto.vint(10, 0)  # associationId
        + proto.boolean(11, True)  # confirmatSet
        + proto.boolean(14, bool(e.get("isInheritSet", False)))  # isInheritSet
    )
    # Round 144（D10）：extroInfo field 12 = wishControl（proto_WishRecruitInfo）
    # 由 hero_recruit 心愿池逐池状态生成（wishId/slots/activeRewarded）；仅心愿池传入。
    _wc = e.get("wishControl")
    if isinstance(_wc, (bytes, bytearray)) and _wc:
        out += proto.message(12, bytes(_wc))
    return out


def _hero_recruit_attr(p: Player) -> bytes:
    """proto_HeroRecruit (heroInfo field 2): recruit counters shown by 招募 UI."""
    r = p.hero_recruit if isinstance(p.hero_recruit, dict) else {}
    now = int(time.time())
    out = (
        proto.vint(2, int(r.get("freeRecruitCnt", 1) or 0))  # freeRecruitCnt
        + proto.vint(3, int(r.get("halfRecruitCnt", 0) or 0))  # halfRecruitCnt
        + proto.vint(4, int(r.get("nextRecruitTimeSec", 0) or 0))  # nextRecruitTimeSec
        + proto.vint(5, int(r.get("totalRecruitCnt", 0) or 0))  # totalRecruitCnt
        + proto.vint(6, int(r.get("dailyRecruitCnt", 0) or 0))  # dailyRecruitCnt
        + proto.vint(9, 0)  # isYieldLimitOpen
        + proto.vint(18, int(r.get("totalGetHeroCnt", 0) or 0))  # totalGetHeroCnt
        + proto.vint(19, int(r.get("totalGetSkillCnt", 0) or 0))  # totalGetSkillCnt
    )
    # Round 137：按 poolId 分池 extro/pity 状态（rec['extroByPool']；旧档自动迁移）；552 每池一条由对应池派生。
    try:
        import hero_recruit as _hrx

        # Round 146：进入新赛季时先重置赛季心愿池（351/361/367/373/385）的积分/完成/领取/累计，
        # 再派生 extroInfo/recruitLimit（保证 552 首次即显示新赛季状态）。
        try:
            import wish_recruit as _wrs

            _wrs.ensure_wish_season(r)
        except Exception:
            pass
        _states = _hrx.get_extro_states(r) if isinstance(r, dict) else {}
        _extro_pool_ids = [int(x) for x in _hrx.POOL_GROUP.keys()]
    except Exception:
        _states = {}
        _extro_pool_ids = []
    if not _extro_pool_ids:
        _extro_pool_ids = [600]

    def _pity_defaults(_pid: int) -> tuple[int, int]:
        try:
            return _hrx._pity_cycle(_pid)
        except Exception:
            return 25, 5

    _last_extro = r.get("extro") if isinstance(r.get("extro"), dict) else {}
    for _epid in _extro_pool_ids:
        _op, _pp = _pity_defaults(_epid)
        _st = _states.get(str(_epid)) if isinstance(_states, dict) else None
        if not isinstance(_st, dict):
            _st = {"gainedOrange": 0, "totalRecruitCnt": 0, "sinceOrange": 0, "sincePurple": 0, "pityOrange": 0}
        _so = extro_since(_st, "Orange")
        _sp = extro_since(_st, "Purple")
        _bo, _bp = _so % _op, _sp % _pp
        _e = {
            "poolId": _epid,
            "gainedOrange": int(_st.get("gainedOrange", 0) or 0),
            "recruitIndex": int(_st.get("totalRecruitCnt", 0) or 0),
            "beforeOrange": _bo,
            "beforePurple": _bp,
            "nextOrange": (_op - _bo) if _bo else _op,
            "nextPurple": (_pp - _bp) if _bp else _pp,
            "closeTime": int(_last_extro.get("closeTime", now + 86400 * 60) or (now + 86400 * 60)),
            "confirmatSet": True,
            "isInheritSet": False,
        }
        # Round 144（D10）：心愿池 extroInfo 追加 wishControl(12)（wishId/slots/activeRewarded）。
        try:
            import wish_recruit as _wr

            _wc = _wr.build_wish_control(r, _epid)
            if _wc:
                _e["wishControl"] = _wc
        except Exception:  # pragma: no cover - 防御性
            pass
        out += proto.message(26, _recruit_extro_info(_e, now))
    # recruitLimit(25) repeated proto_HeroRecruitPoolLimit{1:poolId, 2:dailyRecruitTimes,
    # 3:totalRecruitTimes, 4:durationToFresh}: 每个卡池的每日/累计招募计数与刷新倒计时。
    # HeroLotteryMgr.lua:240 在渲染卡池页签时索引这个按池子索引的网络数据（netInfo），
    # 缺失时每个页签报一次 "attempt to index a nil value (local 'netInfo')"。
    try:
        import hero_recruit as _hr

        pool_ids = list(_hr.POOL_GROUP.keys())
    except Exception:
        pool_ids = []
    try:
        lt = time.localtime(now)
        next_midnight = int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + 1, 0, 0, 0, 0, 0, -1)))
        remain = max(1, next_midnight - now)
    except Exception:
        remain = 3600
    daily_map = r.get("poolDaily") if isinstance(r.get("poolDaily"), dict) else {}
    total_map = r.get("poolTotal") if isinstance(r.get("poolTotal"), dict) else {}
    for pid in pool_ids:
        limit_entry = (
            proto.vint(1, int(pid))
            + proto.vint(2, int(daily_map.get(str(pid), 0) or 0))
            + proto.vint(3, int(total_map.get(str(pid), 0) or 0))
            + proto.vint(4, remain)
        )
        out += proto.message(25, limit_entry)
    # 赛季卡包（问鼎/割据/群雄）上架信息 heroRecruit.recruitPackageInfo(42)：
    #   {1: onShelfTime, 2: repeated RecruitSinglePackage{packageId, expireTime, selectPools}}
    # 对应 RecruitPoolPackageConfig 10201/10202/10203 ↔ 卡池 201/202/203。
    try:
        season_pools = list(_hr.SEASON_POOLS.items())
    except Exception:
        season_pools = []
    import os as _os_season

    # 自选/待选池卡包上架信息在「自选卡包」流程才需要；默认不下发，避免客户端把
    # seasonCardInfo(3 条)+recruitPackageInfo(3 条) 渲染成 6 条重复赛季条目。
    _season_pkg_enabled = str(_os_season.environ.get("CFDG_SEASON_PACKAGE_SELECT", "") or "").strip() not in ("", "0")
    if season_pools and _season_pkg_enabled:
        # 注意：招募 package/赛季卡包时间戳按**毫秒**（官方 recruitSeason.seasonPoolEndTime 为 ms）
        pkg = proto.vint(1, now * 1000)  # onShelfTime (ms)
        for pid, package_id in season_pools:
            pkg += proto.message(
                2,
                proto.vint(1, int(package_id))
                + proto.vint(2, (now + 86400 * 30) * 1000)  # expireTime (ms)
                + proto.vint(3, int(pid)),  # selectPools（对应卡池 id）
            )
        out += proto.message(42, pkg)
    # 赛季卡包进行状态 heroRecruit.recruitSeason(31 proto_SeasonPoolControl)：
    # 客户端读取该字段渲染“问鼎/割据/群雄卡包”入口与选池页（官方 RootAttr 552_004
    # 存在该字段：poolId/rewardLevel/freeTimes/seasonProcess/seasonPoolEndTime(ms)/
    # extraAddCount/totalCount/packageId/selectPools）。缺失时客户端无赛季卡包入口。
    try:
        import hero_recruit as _hrs

        out += proto.message(31, _hrs.build_recruit_season(p, now))
    except Exception as exc:  # pragma: no cover - 防御性
        import logging as _logging

        _logging.getLogger("cfdg.player").warning("recruitSeason build failed: %s", exc)
    # Round 144（D10）：heroRecruit.wishPoolRewardIdSet(43) repeated int32（已领档位 rewardId 集合）。
    try:
        import wish_recruit as _wr2

        _wset = _wr2.wish_reward_id_set(r)
        if _wset:
            out += proto.packed_varints(43, [int(x) for x in _wset])
    except Exception:  # pragma: no cover - 防御性
        pass
    # Round 148（D16）：武器/装备锻造 552 字段（proto_HeroRecruit）：
    #   rookieWeaponPoolInfo(44) repeated proto_RookieWeaponPoolInfo{1:poolId, 3:recruitCnt,
    #     4:rewardIdSet}；totalWeaponRecruitCnt(45)；weaponRecruitGiftCount(48)。
    # 实机：铁匠铺「装备锻造」Menu_EquipageMakeLottery 在开页瞬间读奖池，缺该数据时打印
    # “[mmmyyliu] 拉取奖池 服务器下发数据为空”并自动关闭；仅补 1288 field1/9/10 仍不足 → 需 552 field44。
    try:
        wr = r.get("weaponRecruit") if isinstance(r.get("weaponRecruit"), dict) else {}
        total_w = 0
        for _wpid in range(10001, 10020):
            _ws = wr.get(str(_wpid)) if isinstance(wr.get(str(_wpid)), dict) else {}
            _cnt = int(_ws.get("recruitCnt", 0) or 0)
            total_w += _cnt
            _wmsg = proto.vint(1, _wpid) + proto.vint(3, _cnt)
            for _rid in (_ws.get("rewardIdSet") or []):
                _wmsg += proto.vint(4, int(_rid))
            out += proto.message(44, _wmsg)
        out += proto.vint(45, int(r.get("totalWeaponRecruitCnt", total_w) or total_w))
        out += proto.vint(48, int(r.get("weaponRecruitGiftCount", 0) or 0))
    except Exception:  # pragma: no cover - 防御性
        pass
    return out


def _preset_team(p: Player) -> bytes:
    """proto_PresetTeam (sceneUserAttr field 15)，S2C 类型 proto_PresetTeamUnit。

    重要（Round 51 监督纠错）：sceneUserAttr.presetTeam 里的单元是 **S2C**
    `proto_PresetTeamUnit`（attr_combine.pb），不是 C2S `PresetTeamUnit`（cs_soldier.pb）。
    `python analysis/proto_dump.py proto_PresetTeamUnit` 字段：
      1 id, 2 name, 5 hero[], 6 heroOwnerUid(int64 repeated), 7 soldierNum,
      8 soldierId, 9 autoUseHeroSkill, 10 autoAddSoldierWhenReturn, 11 armyId,
      12 autoReturnHome, 13 maxSoliderNum, 14 unAssemble, 15 svrArmyId,
      16 lastMoveFollowLeaderId, 17 autoGather, 22 teamType
    之前把 C2S 字段号（3 name/6 soldierId/8 auto…）套到 S2C 上，所以客户端一直把
    team 解析成“空闲编队/复活中”，并报 ListItem_MarchFloatTeam:74 / Menu_MarchFloat:604
    cfg nil、:950 teamData nil。
    另外旧档 team1 是 `soldier_id:0, hero_owner_uids:[101001003]`（旧错位数据）：序列化前
    归一——把像兵种 id 的旧 owner 值落到 soldier_id，并清空 heroOwnerUid。
    """
    known_soldiers: set[int] = set()
    try:
        for s in p.soldier_counts or []:
            sid0 = int((s or {}).get("id", 0) or 0)
            if sid0 >= 1000:
                known_soldiers.add(sid0)
    except Exception:
        pass
    active = [t for t in (p.teams or []) if [int(h) for h in (t.get("heroes") or []) if int(h) > 0]]
    out = bytearray()
    out += proto.vint(1, len(active))  # teamCnt = 实际非空队伍数
    for t in active:
        sid = int(t.get("soldier_id", 0) or 0)
        owners = [int(x) for x in (t.get("hero_owner_uids") or []) if int(x)]
        true_owners: list[int] = []
        for o in owners:
            # 旧档 hero_owner_uids 里混入的多是兵种 id（如 101001003）→ 迁到 soldier_id；
            # 真实 owner uid（玩家 uid，通常 >= 1e8 且不在兵种表）保留到 field6。
            if sid < 1000 and (o in known_soldiers or (100_000_000 <= o < 200_000_000)):
                sid = o
            else:
                true_owners.append(o)
        if sid < 1000:
            sid = next(iter(sorted(known_soldiers)), 101001003)
        unit = proto.vint(1, int(t.get("id", 1)))
        unit += proto.string(2, str(t.get("name", "") or ""))  # S2C name=field2
        heroes = [int(h) for h in (t.get("heroes") or []) if int(h) > 0]
        if heroes:
            unit += proto.packed_varints(5, heroes)
        for owner in true_owners:
            unit += proto.vint(6, int(owner))  # heroOwnerUid（正常为空）
        unit += proto.vint(7, int(t.get("soldier_num", 0) or 0))  # soldierNum
        unit += proto.vint(8, sid)  # soldierId
        unit += proto.boolean(9, bool(t.get("auto_use_hero_skill", True)))  # autoUseHeroSkill
        unit += proto.boolean(10, bool(t.get("auto_add_soldier_when_return", False)))  # autoAddSoldierWhenReturn
        unit += proto.vint(11, 0)  # armyId
        unit += proto.boolean(12, True)  # autoReturnHome（官方 1）
        unit += proto.vint(13, 0)  # maxSoliderNum
        unit += proto.boolean(14, False)  # unAssemble
        unit += proto.vint(15, 0)  # svrArmyId
        unit += proto.vint(16, 0)  # lastMoveFollowLeaderId
        unit += proto.boolean(17, False)  # autoGather
        unit += proto.vint(22, int(t.get("team_type", 0) or 0))  # teamType
        out += proto.message(2, unit)
    return bytes(out)


def _soldier_entry(s: dict[str, Any]) -> bytes:
    """proto_Soldier (userAttr.soldier repeated field 27)."""
    return (
        proto.vint(1, int(s.get("id", 0)))
        + proto.vint(2, int(s.get("in_city", 0)))
        + proto.vint(3, int(s.get("out_city", 0)))
        + proto.vint(4, int(s.get("wounded", 0)))
    )


# 已解锁的英雄/招募/技能相关 FeatureUnlockEnum（NFUE_*）ID，来自
# analysis/decrypted_pbin 的 FeatureUnlockEnum 枚举 + TextClientzh_CN 的章节解锁文案。
HERO_FEATURE_UNLOCK_IDS: tuple[int, ...] = (
    123, 145, 151, 183, 184, 185, 186, 187, 200, 205, 225, 252, 309, 320, 321,
    337, 339, 348, 349, 353, 358, 359, 362, 414, 425, 426, 460, 528, 529, 549,
    558, 571, 572, 573, 577, 578, 591, 608, 609, 621, 634, 637, 662, 678, 679,
    693, 704, 705, 708, 729, 730, 731, 732, 742, 747, 748, 758, 759, 768, 778,
    780, 784, 785, 794, 796, 826, 828, 843,
)

# Round 78（G4）：世界/部队操作相关功能门控。客户端 Float_ArmyOptionBtn 对自队
# WET_Army 的“回城/撤回”按钮（funcTypeWithdrawFloatOption，文案 ArmyReturn）显隐条件为
# IsUnlock(NFUE_TroopsRecall=140)；此前 37 只解锁英雄/招募/技能相关 → 选中约行军中部队
# 只显示“行军规划”，没有回城/撤回按钮。补 140 后按钮出现，点击经 1182 actionType=EA_Return(7)
# 提交，由 game_logic 的撤回分支取消行军并推 994/1415/552。
WORLD_FEATURE_UNLOCK_IDS: tuple[int, ...] = (
    140,  # NFUE_TroopsRecall
    197,  # NFUE_NoticeMarquee（跑马灯/公告；MarqueeDataCenter 处理公告前检查 IsUnlock）
)


def _feature_unlock() -> bytes:
    key = "SplashVideoExpireTime"
    client_feature = proto.string(1, key) + proto.string(2, "0")
    entry = proto.string(1, key) + proto.message(2, client_feature)
    out = bytearray()
    # NFUE_ReservedFeature6(1006): gates the castle-facility "预约" button
    # (Menu_CastleTech_UGUI: m_BtnReservation = ... IsUnlock(NFUE_ReservedFeature6)).
    out += proto.message(1, proto.vint(1, 1006) + proto.boolean(2, True))
    # 英雄/招募/技能相关功能门控：客户端文本表显示这些功能按剧情章节解锁
    # （第1章 英雄/招募、第2章 天赋/升星/加点、第4章 技能学习/升级…）。本地存档停在
    # 序章，导致英雄面板/技能页看不到升级、升星、技能升级按钮；这里直接把
    # FeatureUnlockEnum 里英雄/招募/技能相关的 NFUE 全部置为已解锁。
    for feature_id in HERO_FEATURE_UNLOCK_IDS:
        out += proto.message(1, proto.vint(1, int(feature_id)) + proto.boolean(2, True))
    for feature_id in WORLD_FEATURE_UNLOCK_IDS:
        out += proto.message(1, proto.vint(1, int(feature_id)) + proto.boolean(2, True))
    out += proto.message(5, entry)
    return bytes(out)


def _newbie_instance() -> bytes:
    return proto.boolean(3, True) + proto.boolean(4, True)


def _civil_age_info(p: Player) -> bytes:
    return (
        proto.vint(1, p.civil_age)  # ageLevel
        + proto.vint(2, p.civil_type)  # civilType
        + proto.vint(4, 0)  # changeCivilCnt
        + proto.vint(5, 0)  # nextSwitchCivilTime
    )


def _tax_info(p: Player) -> bytes:
    return (
        proto.vint(1, p.free_tax_today)
        + proto.vint(2, p.paid_tax_today)
        + proto.vint(3, p.next_free_tax_ms)
        + proto.vint(4, p.total_tax_cnt)
        + proto.vint(5, p.total_tax_free_cnt)
    )


def _world_info(p: Player) -> bytes:
    # province / belongCity / bornProvince.  The client only needs bornProvince
    # to know that the birth-state selection screen can be skipped.
    return (
        proto.vint(2, _monster_max_level(p))  # monsterLevel: 打野面板“当前最高可挑战”
        + proto.vint(21, p.state_id)  # province
        + proto.vint(22, p.state_id)  # belongCity
        + proto.vint(23, p.state_id)  # bornProvince
        # Big-world position (proto_WorldPosition) from the official capture:
        # zoneId=1141, sceneId=1, x=75100, y=31500, which the client's map HUD
        # shows as grid coordinate 375,157 (200 units per cell).  Keep it in
        # sync with the synthetic city entity pushed by world.build_world_entities.
        + proto.message(18, world.world_position(world.PLAYER_CITY_X, world.PLAYER_CITY_Y))  # bigScenePos
        + proto.message(19, world.world_position(world.PLAYER_CITY_X, world.PLAYER_CITY_Y))  # currentScenePos
    )


def _city_info(p: Player) -> bytes:
    out = bytearray()
    for entry in p.buildings:
        item = (
            proto.vint(1, int(entry.get("id", 0)))
            + proto.vint(2, int(entry.get("type", 0)))
            + proto.vint(3, int(entry.get("level", 1)))
        )
        queued = _queue_event(p, int(entry.get("id", 0)))
        if queued is not None:
            item += proto.vint(5, int(queued.get("queue_id", 0)))  # occupiedQueueId
            # Client displays tmpLevel as the "+N" pending-level suffix (e.g. 10+1),
            # so send the number of queued levels, not the absolute target level.
            pending_levels = max(1, int(queued.get("target_level", 1)) - int(entry.get("level", 1)))
            item += proto.vint(9, pending_levels)  # tmpLevel
            item += proto.packed_varints(8, [int(queued.get("queue_id", 0))])  # occupiedQueueIds
        else:
            # RootAttrNtf is merged into client state, so stale tmpLevel/queue
            # fields must be cleared explicitly once a queue finishes.
            # An active training queue is exposed on its barracks building via
            # occupiedQueueId too (building:GetTrainingQueueID reads it).
            training = next(
                (t for t in p.soldier_train_queue if int(t.get("building_id", 0)) == int(entry.get("id", 0))),
                None,
            )
            research = next(
                (t for t in p.castle_tech_queue if int(t.get("building_id", 0)) == int(entry.get("id", 0))),
                None,
            )
            if training is not None:
                occupied_queue = int(
                    training.get("occupied_queue_id", training.get("queue_id", training.get("id", 0)))
                )
            elif research is not None:
                occupied_queue = int(research.get("id", CASTLE_TECH_QUEUE_TYPE))
            else:
                occupied_queue = 0
            item += proto.vint(
                5,
                occupied_queue,
            )  # occupiedQueueId
            item += proto.vint(9, 0)  # tmpLevel = no pending levels
            if occupied_queue:
                item += proto.packed_varints(8, [occupied_queue])  # occupiedQueueIds
        if any(k in entry for k in ("x", "y", "z")):
            pos = (
                proto.float32(1, float(entry.get("x", 0.0)))
                + proto.float32(2, float(entry.get("y", 0.0)))
                + proto.float32(3, float(entry.get("z", 0.0)))
            )
            item += proto.message(4, pos)
        if "sub_type" in entry:
            item += proto.vint(6, int(entry.get("sub_type", 0)))  # subType
        if "angle_y" in entry:
            item += proto.vint(18, int(entry.get("angle_y", 0)))  # angleY
        out += proto.message(2, item)
    # proto_PeasantInfo (cityInfo field 3): workers in the city.  The client's
    # CityLogicPeasantCtrl reads peasantInfo.peasantCnt/peasantInMarch during
    # scene init; a missing cityInfo breaks the whole city render.
    work_types = {202, 203, 204, 205, 207, 231, 234}
    workers = [b for b in p.buildings if int(b.get("type", 0)) in work_types]
    peasant_info = proto.vint(1, peasant_count(p))  # peasantCnt
    for b in workers:
        work_info = proto.vint(1, int(b.get("id", 0))) + proto.vint(2, 2)
        peasant_info += proto.message(2, work_info)
    peasant_info += proto.message(3, proto.vint(1, 0) + proto.vint(2, 0))  # peasantInMarch{number,dead}
    peasant_info += proto.vint(4, 1)  # arrangeType = PAT_Average
    peasant_info += proto.vint(7, 2 * len(workers))  # deployedFarmerCnt
    out += proto.message(3, peasant_info)
    # proto_CityInfo.failDailyTradeMargin / specialFailDailyTradeMargin:
    # client shows 今日剩余成交量 = BUFFER_ID_DAILYTRADELIMIT - failDailyTradeMargin.
    out += proto.vint(6, int(p.trade_used_today))
    out += proto.vint(7, int(p.special_trade_used_today))
    # proto_CityBarrackInfo (cityInfo field 18) repeated: the barracks building
    # type and the soldier it trains.  Needed so the soldier-training UI can map
    # a barrack building to its active training queue / soldier.
    barrack_default = {206: 101001003, 232: 102001003, 209: 103001003, 224: 104001003}
    for b in p.buildings:
        btype = int(b.get("type", 0))
        if btype in barrack_default:
            info = (
                proto.vint(1, btype)  # buidingType
                + proto.vint(2, barrack_default[btype])  # soldierId
                + proto.vint(3, 1)  # presetTeamId
            )
            out += proto.message(18, info)
    return bytes(out)


def _city_queue_info(p: Player) -> bytes:
    """proto_CityQueueInfo: idle/busy slots + cityEventBuilding entries."""
    out = bytearray()
    # Full-state sync: the client's UserAttrMerger (DataMerger) merges repeated
    # message arrays by id and keeps stale entries; *_is_cleared=true clears the
    # cached list first, then the current entries below are appended.  Without
    # this a cancelled/completed soldier-training event stayed in the client and
    # Menu_SoldierTraining kept showing "训练中 N / 剩余时间" (a plain repeated
    # _deleted field 2003 had no effect).
    for clear_field in (4001, 4002, 4003, 4006, 4009, 4026, 4027):
        out += proto.boolean(clear_field, True)
    busy = {int(e.get("queue_id", 0)): e for e in p.build_queue}
    for slot in range(1, int(p.queue_slots) + 1):
        e = busy.get(slot)
        if e is not None:
            q = (
                proto.vint(1, slot)  # id
                + proto.vint(2, 1)  # type = CQT_Building
                + proto.vint(3, int(p.queue_state_busy))  # state = Busy
                + proto.vint(4, int(e.get("building_id", 0)))  # occupiedBuildingId
                + proto.vint(5, 0)  # helpID
            )
        else:
            q = (
                proto.vint(1, slot)  # id
                + proto.vint(2, 1)  # type = CQT_Building (slots are always building queues)
                + proto.vint(3, int(p.queue_state_idle))  # state = Idle
                + proto.vint(4, 0)  # occupiedBuildingId
                + proto.vint(5, 0)  # helpID
            )
        out += proto.message(1, q)
    for e in p.build_queue:
        common = (
            proto.vint(1, int(e.get("start_ms", 0)))
            + proto.vint(2, int(e.get("speed_up_ms", 0)))
            + proto.vint(3, int(e.get("end_ms", 0)))
            + proto.vint(4, int(e.get("queue_id", 0)))
            + proto.vint(5, int(e.get("building_id", 0)))
        )
        for rid, amount in (e.get("cost") or {}).items():
            common += proto.message(
                6,
                proto.vint(1, int(rid)) + proto.vint(2, int(amount)) + proto.vint(3, 0),
            )
        common += proto.vint(8, 0)  # overMillSec
        out += proto.message(2, proto.vint(1, int(e.get("queue_id", 0))) + proto.message(2, common))
    # ready queue capacity: 5 CQT_BuildingReady(72) slots in cityQueue so the
    # client computes maxReadyQueueNumber=5 (CheckHasEmptyReadyQueue passes and
    # the panel sends CityUpgradeBuilding 141 instead of the "queue full" popup).
    # A slot occupied by an appointment is Busy with occupiedBuildingId, which
    # is what QueueCtrl.GetReadyBusyBuildQueueInfo() lists/sorts by updateTime.
    ready_by_id = {int(e.get("id", 0)): e for e in p.ready_queue}
    for slot in range(READY_QUEUE_BASE_ID, READY_QUEUE_BASE_ID + READY_QUEUE_LIMIT):
        e = ready_by_id.get(slot)
        if e is not None:
            q = (
                proto.vint(1, slot)  # id == cityEventBuildingReady.id
                + proto.vint(2, READY_QUEUE_TYPE)  # CQT_BuildingReady(72)
                + proto.vint(3, int(p.queue_state_busy))  # Busy
                + proto.vint(4, int(e.get("building_id", 0)))  # occupiedBuildingId
                + proto.vint(5, 0)
            )
        else:
            q = (
                proto.vint(1, slot)
                + proto.vint(2, READY_QUEUE_TYPE)
                + proto.vint(3, int(p.queue_state_idle))
                + proto.vint(4, 0)
                + proto.vint(5, 0)
            )
        out += proto.message(1, q)
    # training queues: CQT_ShieldTraining(5) / ArcheryTraining(6) /
    # StableTraining(7) / SpearTraining(8), id == queue type, Busy, with the
    # barracks building id as occupiedBuildingId.  All four slots are ALWAYS
    # present (Idle when no training runs): RootAttrNtf merges cityQueue entries
    # by id, so omitting the slot after a cancel/completion left the client's
    # Menu_SoldierTraining stuck on "训练中 N / 剩余时间".  With the explicit
    # Idle slot + building.occupiedQueueIds the panel now shows the in-progress
    # view correctly.
    train_by_type = {int(e.get("queue_type", 0)): e for e in p.soldier_train_queue}
    for qtype in (5, 6, 7, 8):
        e = train_by_type.get(qtype)
        if e is not None:
            q = (
                proto.vint(1, int(e.get("queue_id", e.get("id", qtype))))  # cityQueue slot id
                + proto.vint(2, qtype)  # CQT_*Training
                + proto.vint(3, int(p.queue_state_busy))  # Busy
                + proto.vint(4, int(e.get("building_id", 0)))  # occupiedBuildingId
                + proto.vint(5, 0)  # helpID
            )
        else:
            q = (
                proto.vint(1, qtype)  # cityQueue slot id
                + proto.vint(2, qtype)  # CQT_*Training (idle)
                + proto.vint(3, int(p.queue_state_idle))  # Idle
                + proto.vint(4, 0)  # occupiedBuildingId
                + proto.vint(5, 0)  # helpID
            )
        out += proto.message(1, q)
    # castle facility research: CQT_CastleTechResearch(18), id == queue type,
    # occupiedBuildingId = the 城堡 building (id 2 in the starter city).  The
    # slot is ALWAYS present: RootAttrNtf merges repeated cityQueue entries by
    # id, so omitting the slot after completion leaves the client stuck in the
    # "正在升级" state — send Idle(0) to overwrite it.
    research = p.castle_tech_queue[0] if p.castle_tech_queue else None
    q = (
        proto.vint(1, CASTLE_TECH_QUEUE_TYPE)  # cityQueue slot id (== queue type)
        + proto.vint(2, CASTLE_TECH_QUEUE_TYPE)  # CQT_CastleTechResearch(18)
        + proto.vint(3, int(p.queue_state_busy if research is not None else p.queue_state_idle))
        + proto.vint(4, int(research.get("building_id", 0)) if research is not None else 0)  # occupiedBuildingId
        + proto.vint(5, 0)  # helpID
    )
    out += proto.message(1, q)
    # castle facility reservation slots: 5 CQT_CastleTechResearchReady(73) slots
    # so the client computes maxReadyCastleNumber=5 and offers "预约".  Busy
    # slots carry occupiedBuildingId=2 (城堡); idle slots must also be sent so a
    # completed/cancelled reservation clears the merged busy state.
    reserve_by_id = {int(e.get("id", 0)): e for e in p.castle_tech_ready}
    for slot in range(CASTLE_TECH_READY_BASE_ID, CASTLE_TECH_READY_BASE_ID + CASTLE_TECH_READY_LIMIT):
        e = reserve_by_id.get(slot)
        if e is not None:
            rq = (
                proto.vint(1, slot)  # id == cityEventTechResearchReady.id
                + proto.vint(2, CASTLE_TECH_READY_TYPE)  # CQT_CastleTechResearchReady(73)
                + proto.vint(3, int(p.queue_state_busy))  # Busy
                + proto.vint(4, int(e.get("building_id", 0)))  # occupiedBuildingId
                + proto.vint(5, 0)
            )
        else:
            rq = (
                proto.vint(1, slot)
                + proto.vint(2, CASTLE_TECH_READY_TYPE)
                + proto.vint(3, int(p.queue_state_idle))  # Idle
                + proto.vint(4, 0)
                + proto.vint(5, 0)
            )
        out += proto.message(1, rq)
    # field 6: cityEventPeasantTraining (timed peasant training list)
    for e in p.peasant_train_queue:
        total = int(e.get("total", 0))
        single = max(1, int(e.get("single_ms", 1)))
        start = int(e.get("start_ms", 0))
        finish = int(e.get("finish", 0))
        common = (
            proto.vint(1, start)
            + proto.vint(3, start + total * single)
            + proto.vint(4, 0)
            + proto.vint(5, 1)  # town center building id
        )
        ev = (
            proto.vint(1, int(e.get("id", 1)))
            + proto.message(2, common)
            + proto.vint(3, total)
            + proto.vint(4, finish)
            + proto.vint(5, start + finish * single)  # lastFinishMillSec
        )
        out += proto.message(6, ev)
    # field 3: cityEventSoldierTraining (active soldier training queues)
    for e in p.soldier_train_queue:
        total = int(e.get("soldier_num", 0))
        gathered = int(e.get("gather_num", 0))
        remaining = max(0, total - gathered)
        speed_up = int(e.get("speed_up_ms", 0))
        event_id = int(e.get("event_id", e.get("id", 0)))
        common_queue_id = int(e.get("common_queue_id", event_id))
        common = (
            proto.vint(1, int(e.get("start_ms", 0)))  # startMillSec
            + proto.vint(2, speed_up)  # speedUpMillSec
            + proto.vint(3, int(e.get("end_ms", 0)))  # endMillSec
            + proto.vint(4, common_queue_id)  # queueID
            + proto.vint(5, int(e.get("building_id", 0)))  # buildingID
        )
        for rid, amount in (e.get("cost") or {}).items():
            common += proto.message(
                6,
                proto.vint(1, int(rid)) + proto.vint(2, int(amount)) + proto.vint(3, 0),
            )
        common += proto.vint(8, 0)  # overMillSec
        ev = (
            proto.vint(1, event_id)
            + proto.message(2, common)
            + proto.vint(3, int(e.get("soldier_id", 0)))  # soldierID
            + proto.vint(4, total)  # soldierNum (target total)
            + proto.vint(5, gathered)  # gatherNum (trained so far)
            + proto.vint(6, int(e.get("last_gather_ms", 0)))  # lastGatherMillSec
            + proto.vint(7, int(e.get("single_ms", 0)))  # singleCostMillSec
            + proto.vint(8, speed_up)  # speedUpMillSecSinceLastGather
            + proto.vint(9, remaining)  # unTrainedSoldierWhenCancle
            + proto.vint(10, 0)  # cocFlag
        )
        out += proto.message(3, ev)
    # field 9: cityEventCastleTechResearch (active castle facility research)
    for e in p.castle_tech_queue:
        speed_up = int(e.get("speed_up_ms", 0))
        common = (
            proto.vint(1, int(e.get("start_ms", 0)))  # startMillSec
            + proto.vint(2, speed_up)  # speedUpMillSec
            + proto.vint(3, int(e.get("end_ms", 0)))  # endMillSec
            + proto.vint(4, int(e.get("id", CASTLE_TECH_QUEUE_TYPE)))  # queueID
            + proto.vint(5, int(e.get("building_id", 0)))  # buildingID
        )
        for rid, amount in (e.get("cost") or {}).items():
            common += proto.message(
                6,
                proto.vint(1, int(rid)) + proto.vint(2, int(amount)) + proto.vint(3, 0),
            )
        common += proto.vint(8, 0)  # overMillSec
        ev = (
            proto.vint(1, int(e.get("id", CASTLE_TECH_QUEUE_TYPE)))  # id
            + proto.vint(2, int(e.get("tech_id", 0)))  # techID
            + proto.message(3, common)  # cityEventCommonData
        )
        out += proto.message(9, ev)
    # field 27: cityEventTechResearchReady (城堡设施预约研究, CQT_CastleTechResearchReady)
    for e in p.castle_tech_ready:
        common = (
            proto.vint(1, int(e.get("start_ms", 0)))  # startMillSec
            + proto.vint(2, 0)  # speedUpMillSec
            + proto.vint(3, int(e.get("end_ms", 0)))  # endMillSec (far future, waits for promotion)
            + proto.vint(4, int(e.get("id", 0)))  # queueID == ready slot id
            + proto.vint(5, int(e.get("building_id", 0)))  # buildingID
        )
        for rid, amount in (e.get("cost") or {}).items():
            common += proto.message(
                6,
                proto.vint(1, int(rid)) + proto.vint(2, int(amount)) + proto.vint(3, 0),
            )
        common += proto.vint(8, 0)  # overMillSec
        ready_ev = (
            proto.vint(1, int(e.get("id", 0)))  # id
            + proto.message(2, common)  # cityEventCommonData
            + proto.vint(3, int(e.get("update_time_ms", 0)))  # updateTime
            + proto.vint(4, int(e.get("tech_id", 0)))  # techID
        )
        out += proto.message(27, ready_ev)
    # field 26: cityEventBuildingReady (预约升级队列)
    for e in p.ready_queue:
        common = (
            proto.vint(1, int(e.get("start_ms", 0)))  # startMillSec
            + proto.vint(2, 0)  # speedUpMillSec
            + proto.vint(3, int(e.get("end_ms", 0)))  # endMillSec
            + proto.vint(4, int(e.get("id", 0)))  # queueID
            + proto.vint(5, int(e.get("building_id", 0)))  # buildingID
        )
        for rid, amount in (e.get("cost") or {}).items():
            common += proto.message(
                6,
                proto.vint(1, int(rid)) + proto.vint(2, int(amount)) + proto.vint(3, 0),
            )
        common += proto.vint(8, 0)  # overMillSec
        ready_ev = (
            proto.vint(1, int(e.get("id", 0)))
            + proto.message(2, common)
            + proto.vint(3, int(e.get("update_time_ms", 0)))  # updateTime
        )
        out += proto.message(26, ready_ev)
    return bytes(out)


def _client_buffer_cache(p: Player) -> bytes:
    """proto_ClientBufferCacheMap (userAttr field 73).

    The client computes maxQueueNumber from the extra build-queue buffer; with
    no buffer item the build queue appears full ("建造队列已满")."""
    out = bytearray()
    # buffer 为 repeated（按 id 合并会保留旧值）：先发 buffer_is_cleared(4001)=true 清旧缓存，
    # 再写当前全部 buffer（否则发展方略学 60102 后 3012 仍为旧 6000，训练面板屯兵上限不刷新）。
    out += proto.boolean(4001, True)
    storage_cap = float(resource_cap(p))
    entries = [
        (BUFFER_ID_CITY_EXTRA_BUILDING_QUEUE, 2.0),
        (BUFFER_ID_PEASANT_CAPACITY, 40.0),
        (BUFFER_ID_WOODSTORAGELIMIT, storage_cap),
        (BUFFER_ID_GRAINSTORAGELIMIT, storage_cap),
        (BUFFER_ID_STONESTORAGELIMIT, storage_cap),
        (BUFFER_ID_GOLDSTORAGELIMIT, storage_cap),
        (BUFFER_ID_WAREHOUSE_LIMIT, storage_cap),
        (BUFFER_ID_ADDTAX_PER, float(TAX_COPPER_BASE_BONUS)),
        (BUFFER_ID_DAILYFREETAXNUM, 3.0),
        (BUFFER_ID_TRADEPROPORTION_PER, 1.0),
        (BUFFER_ID_DAILYTRADELIMIT, float(DAILY_TRADE_LIMIT)),
        (BUFFER_ID_SPECIALDAILYTRADELIMIT, float(DAILY_SPECIAL_TRADE_LIMIT)),
        # Without this buffer GetPresetTeamHeroLimit() is 0 and every hero card
        # in the formation editor shows a lock (clicking opens the age panel).
        (BUFFER_ID_UNLOCKHEROSLOTLIMIT, 3.0),
        (BUFFER_ID_MARCHINGHERO_NUM, 3.0),
        (BUFFER_ID_ARMY_TRAININGCAPACITY, ARMY_TRAININGCAPACITY),
        (BUFFER_ID_ACCUMULATESOLDIERS_LIMIT, ARMY_TRAINING_LIMIT_BONUS),
        (BUFFER_ID_SWORDBARRACKS_TRAININGNUMBER_INC, ARMY_TRAINING_LIMIT_BONUS),
        (BUFFER_ID_STABLES_TRAININGNUMBER_INC, ARMY_TRAINING_LIMIT_BONUS),
        (BUFFER_ID_RANGE_TRAININGNUMBER_INC, ARMY_TRAINING_LIMIT_BONUS),
    ]
    buf: dict[int, float] = {int(bid): float(val) for bid, val in entries}
    # Round 117（H11 效果接入）：已发展方略节点的效果（attr=buffer id, value）作为额外 buffer 下发。
    # 实机 HUD “+N/h 产量” 由客户端按 buffer 本地计算（服务端 efficiencyPerSec 不驱动该文案）：
    # 50201 农耕 attr 1089 +8000 → 食物 HUD +7200→+15200；60102 空间管理 attr 3012 +1000 →
    # 屯兵上限 6000→7000；60101 野外集训 attr 3000 +0.10 → 训练速度 +10%。
    # 同 id 在基础值上叠加（3012 基础 6000 + 1000 = 7000）。
    for node in lord_skill_learned_nodes(p):
        attr = node.get("attr")
        value = node.get("value")
        if isinstance(attr, int) and isinstance(value, (int, float)):
            buf[int(attr)] = buf.get(int(attr), 0.0) + float(value)
    # 60102 空间管理（attr 3012 屯兵上限 +1000）：实机训练面板文案“士兵总数已达当前屯兵上限：N”
    # 只随累积士兵上限 buffer 1253 变化（3012 的 7000 不改变该文案）→ 同额同步到 1253。
    cap_bonus = lord_skill_attr_sum(p, BUFFER_ID_ARMY_TRAININGCAPACITY)
    if cap_bonus:
        buf[BUFFER_ID_ACCUMULATESOLDIERS_LIMIT] = (
            buf.get(BUFFER_ID_ACCUMULATESOLDIERS_LIMIT, 0.0) + float(cap_bonus)
        )
    for buffer_id, value in buf.items():
        out += proto.message(1, proto.vint(1, buffer_id) + proto.double(2, value))
    return bytes(out)


def _item_info(p: Player) -> bytes:
    """proto_ItemInfoDb (userAttr field 67): item(1) repeated proto_Item{1:id, 2:number(int64)}."""
    out = bytearray()
    # Round 88：全量同步前先清客户端缓存。客户端 UserAttrMerger 对 repeated message
    # 数组按 id 合并、保留旧条目（同 _city_queue_info 的注释）；此前升星消耗信物后
    # 19016 从列表消失，客户端仍显示旧的 "2/2" 数量。item_is_cleared(4001)=true 先清空，
    # 再写入当前全部道具。
    out += proto.boolean(4001, True)  # item_is_cleared
    for k, v in sorted((p.items or {}).items(), key=lambda kv: int(kv[0])):
        if int(v) > 0:
            out += proto.message(1, proto.vint(1, int(k)) + proto.vint(2, int(v)))
    return bytes(out)


def use_item(p: Player, item_id: int, number: int) -> tuple[bool, str]:
    """通用道具使用（E3 / UseItem 178）：支持货币类（type=19）、铜币道具（type=79）、
    领主发展方略点数（type=80）、资源道具（type=1/2/3/4 木材/食物/石头/黄金）与加速道具
    （type=11：建造/科技/训练）。

    - 货币类（``COIN_ITEM_REWARDS``）：扣道具，向 ``p.coins[coinType]`` 加 ``per*number``；
    - 铜币道具（``COPPER_ITEM_REWARDS``）：扣道具，向 ``p.coins[str(COIN_COPPER)]`` 加每份铜币×数量，
      并同步提高 RT_Copper 资源 #7 的 stock（重载/结算以 stock 回写 coins[2]）；
    - 领主点数（``LORD_SKILL_POINT_ITEMS``）：扣道具，向 ``p.lord_skill_points`` 的
      techSkillPoints/cultureSkillPoints/focusSkillPoints 加数量（552 lordInfo.lordSkillInfo 输出）；
    - 训练加速（``TRAIN_SPEEDUP_ITEMS``）：必须有进行中的训练队列（否则 ``NO_TRAINING_QUEUE``，
      不扣道具）；把所选队列的每人训练时钟提前 ``秒数*number`` 并立即结算到期士兵；
    - 资源道具（``RESOURCE_ITEM_REWARDS``，Round 182）：扣道具，向对应 ``p.resources[id].stock``
      加每份×数量（resource_cap 上限 clamp）；
    - 宝箱/补给（``server/item_boxes.json``，Round 184）：扣宝箱，按奖励组逐项发放——资源类
      itemId（101–154）入资源 stock（clamp），其它 itemId 入背包；
    - 建造加速（``BUILD_SPEEDUP_ITEMS``，Round 182）：必须存在活动建造升级（否则 ``NO_BUILD_QUEUE``，
      不扣道具）；对剩余时间最早者累加 ``speed_up_ms`` 并 ``finish_due_queues`` 结算到期升级；
    - 科技加速（``TECH_SPEEDUP_ITEMS``，Round 182）：必须存在活动城堡科技研究（否则
      ``NO_TECH_QUEUE``，不扣道具）；对最早到期者累加 ``speed_up_ms`` 并 ``advance_castle_tech``；
    - 校验数量>0、道具足够；返回 ``(ok, detail)``，detail 为 ``coin`` / ``copper-coin`` /
      ``lord-skill-point`` / ``train-speedup`` / ``resource`` / ``build-speedup`` / ``tech-speedup``
      或错误码。治疗加速（6050-6055，需治疗房舍 C5 未做）仍不支持 ⚠️。
    调用方负责存档并回 179 + RootAttrNtf(552)。
    """
    if number <= 0:
        return False, "ITEM_NUMBER_INVALID"
    have = int((p.items or {}).get(str(item_id), 0) or 0)
    rule = COIN_ITEM_REWARDS.get(int(item_id))
    if rule is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        coin_type, per = rule
        p.items[str(item_id)] = have - number
        key = str(coin_type)
        p.coins[key] = int(p.coins.get(key, 0) or 0) + int(per) * int(number)
        return True, "coin"
    copper_per = COPPER_ITEM_REWARDS.get(int(item_id))
    if copper_per is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        gain = int(copper_per) * int(number)
        p.items[str(item_id)] = have - number
        key = str(COIN_COPPER)
        p.coins[key] = int(p.coins.get(key, 0) or 0) + gain
        # settle_resources() mirrors RT_Copper resource #7 stock back into coins[2] on
        # every tick/save reload, so the copper resource stock must be increased too.
        res = p.resources.get(str(COPPER_RESOURCE_ID))
        if res is not None:
            res["stock"] = float(res.get("stock", 0.0)) + gain
        return True, "copper-coin"
    lord_key = LORD_SKILL_POINT_ITEMS.get(int(item_id))
    if lord_key is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        lsp = p.lord_skill_points if isinstance(getattr(p, "lord_skill_points", None), dict) else {}
        lsp[lord_key] = int(lsp.get(lord_key, 0) or 0) + int(number)
        p.lord_skill_points = lsp
        p.items[str(item_id)] = have - number
        return True, "lord-skill-point"
    box = (load_box_config().get("boxes") or {}).get(str(int(item_id)))
    if box is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        try:
            cap = float(resource_cap(p))
        except Exception:
            cap = 0.0
        for rw in box.get("rewards") or []:
            if not isinstance(rw, dict):
                continue
            try:
                rid = int(rw.get("id", 0) or 0)
                rn = int(rw.get("num", 0) or 0)
            except Exception:
                continue
            if rid <= 0 or rn <= 0:
                continue
            total = rn * int(number)
            rule = RESOURCE_ITEM_REWARDS.get(rid)
            if rule is not None:
                res_key, per = rule
                res = p.resources.get(str(res_key))
                if res is None:
                    res = {"stock": 0.0, "rate": 0.0}
                    p.resources[str(res_key)] = res
                old = float(res.get("stock", 0.0) or 0.0)
                new = old + float(per * total)
                if cap > 0:
                    new = min(cap, new)
                res["stock"] = new
            else:
                p.items[str(rid)] = int(p.items.get(str(rid), 0) or 0) + total
        p.items[str(item_id)] = have - number
        return True, "reward-box"
    res_rule = RESOURCE_ITEM_REWARDS.get(int(item_id))
    if res_rule is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        res_key, per = res_rule
        gain = float(int(per) * int(number))
        res = p.resources.get(str(res_key))
        if res is None:
            res = {"stock": 0.0, "rate": 0.0}
            p.resources[str(res_key)] = res
        try:
            cap = float(resource_cap(p))
        except Exception:
            cap = 0.0
        old = float(res.get("stock", 0.0) or 0.0)
        new = old + gain
        if cap > 0:
            new = min(cap, new)
        res["stock"] = new
        p.items[str(item_id)] = have - number
        return True, "resource"
    build_sec = BUILD_SPEEDUP_ITEMS.get(int(item_id))
    if build_sec is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        now = int(time.time() * 1000)
        active = [
            e
            for e in (p.build_queue or [])
            if int(e.get("end_ms", 0) or 0) - int(e.get("speed_up_ms", 0) or 0) > now
        ]
        if not active:
            return False, "NO_BUILD_QUEUE"
        entry = min(
            active,
            key=lambda e: int(e.get("end_ms", 0) or 0) - int(e.get("speed_up_ms", 0) or 0),
        )
        add_ms = int(build_sec) * 1000 * int(number)
        entry["speed_up_ms"] = int(entry.get("speed_up_ms", 0) or 0) + add_ms
        p.items[str(item_id)] = have - number
        finish_due_queues(p, now)
        return True, "build-speedup"
    tech_sec = TECH_SPEEDUP_ITEMS.get(int(item_id))
    if tech_sec is not None:
        if have < number:
            return False, "ITEM_NOT_ENOUGH"
        now = int(time.time() * 1000)
        active_t = [
            e
            for e in (p.castle_tech_queue or [])
            if int(e.get("end_ms", 0) or 0) - int(e.get("speed_up_ms", 0) or 0) > now
        ]
        if not active_t:
            return False, "NO_TECH_QUEUE"
        entry_t = min(
            active_t,
            key=lambda e: int(e.get("end_ms", 0) or 0) - int(e.get("speed_up_ms", 0) or 0),
        )
        add_ms_t = int(tech_sec) * 1000 * int(number)
        entry_t["speed_up_ms"] = int(entry_t.get("speed_up_ms", 0) or 0) + add_ms_t
        p.items[str(item_id)] = have - number
        advance_castle_tech(p, now)
        return True, "tech-speedup"
    speed_sec = TRAIN_SPEEDUP_ITEMS.get(int(item_id))
    if speed_sec is None:
        return False, "ITEM_USE_UNSUPPORTED"
    if have < number:
        return False, "ITEM_NOT_ENOUGH"
    active = [
        e
        for e in (p.soldier_train_queue or [])
        if int(e.get("soldier_num", 0)) > int(e.get("gather_num", 0))
    ]
    if not active:
        return False, "NO_TRAINING_QUEUE"
    entry = min(active, key=lambda e: int(e.get("end_ms", 0) or 0))
    now = int(time.time() * 1000)
    add_ms = int(speed_sec) * 1000 * int(number)
    entry["speed_up_ms"] = int(entry.get("speed_up_ms", 0) or 0) + add_ms
    entry["last_gather_ms"] = int(entry.get("last_gather_ms", now)) - add_ms
    p.items[str(item_id)] = have - number
    advance_soldier_training(p, now)
    return True, "train-speedup"


def activate_collector_hero(p: Player, hero_id: int) -> tuple[bool, str]:
    """激活英雄的传奇英杰状态（D18 / ActiveCollectorHero 1812）。

    - 仅对已拥有英雄生效；置 ``is_collector_hero=True``（落盘，客户端
      ``proto_Hero.isCollectorHero(34)``，传奇殿堂卡片去锁 / “已激活”）；
    - 首次激活发放英杰秘宝“自由分配属性点 +10”（``attr_point += 10``）；
    - 幂等：已激活英雄再次请求不重复加属性点。
    其余英杰秘宝加成（伤害/治疗 +3%、受伤 -1%）未接入战斗公式（见文档残留）。
    """
    hero = next(
        (h for h in (p.heroes or []) if int(h.get("id", 0)) == int(hero_id)), None
    )
    if hero is None:
        return False, "HERO_NOT_FOUND"
    if hero.get("is_collector_hero"):
        return True, "already-active"
    hero["is_collector_hero"] = True
    hero["attr_point"] = int(hero.get("attr_point", 0) or 0) + 10
    return True, "activated"


# ---- mail system (SyncMailListNtf 182 / SyncMailStatusNtf 1428 / DeletedMailListNtf 689) ----
def _mail_status(m: dict[str, Any]) -> bytes:
    """proto_MailStatus: 1 readStatus(MRS_Unread=0/MRS_Read=1), 2 rewardStatus, 3 collect, 4 delete."""
    return (
        proto.vint(1, 1 if m.get("read") else 0)
        + proto.vint(2, 1 if m.get("rewarded") else 0)
        + proto.vint(3, 1 if m.get("collected") else 0)  # collectStatus (MRS_Collected=1)
        + proto.vint(4, 0)
    )


def _mail_reward_info(rewards: list[dict[str, int]] | None) -> bytes:
    """proto_ItemArray {1:items repeated proto_ItemInfo{1:itemId, 2:itemNum}, 2:time}."""
    out = bytearray()
    for r in rewards or []:
        out += proto.message(
            1, proto.vint(1, int(r.get("id", 0))) + proto.vint(2, int(r.get("n", 0)))
        )
    return bytes(out)


def _battle_profile(
    uid: int, name: str, alliance_short: str, alliance_name: str, entity_type: int
) -> bytes:
    """ContinueBattleProfile{1:entityType, 2:player{DisplayProfileInfo}, 128:CBPT_Player}."""
    profile = (
        proto.string(1, name)
        + proto.vint(3, 0)
        + proto.string(4, alliance_short)
        + proto.string(5, alliance_name)
    )
    player = proto.vint(1, int(uid)) + proto.message(2, profile)
    return proto.vint(1, int(entity_type)) + proto.message(2, player) + proto.vint(128, 1)


def _battle_brief(m: dict[str, Any]) -> bytes:
    """MailBriefData{26: MailBriefContinueBattle} for Mail_Type_Battle.

    The war-tab mail card renders 战斗胜利/失败 + “与<联盟简><玩家名>发生了战斗”
    + sendTime + (x,y) from continueBattle.result/enemyProfile/position; without
    it the client showed the placeholder “战斗胜利_t / 玩家名字七个字 / (999,999)”.
    """
    b = m.get("battle") or {}
    enemy = _battle_profile(
        int(b.get("enemy_uid", 900001)),
        str(b.get("enemy_name", "资源地守军")),
        str(b.get("enemy_alliance_short", "")),
        str(b.get("enemy_alliance_name", "")),
        4,  # WET_Army
    )
    own = _battle_profile(7116277387, "领主", "", "", 1)  # WET_PlayerCity
    pos = (
        proto.vint(1, 1)
        + proto.vint(2, 1)
        + proto.vint(3, int(b.get("x", 0)))
        + proto.vint(4, int(b.get("y", 0)))
    )
    cb = (
        proto.message(1, enemy)
        + proto.vint(2, int(b.get("result", 1)))  # BattleResult: 1=Win, 2=Lose
        + proto.vint(3, 1)  # enemyTeamCount
        + proto.message(4, own)
        + proto.boolean(5, True)  # isOwner
        + proto.message(6, pos)
        + proto.message(7, proto.boolean(1, True))  # classification.isResourceLand
        + proto.vint(8, int(b.get("analysis", 0)))  # analysisId (BattleReportAnalysis)
    )
    return proto.message(26, cb)


def _mail_item(m: dict[str, Any]) -> bytes:
    """proto_MailListItem (custom brief title/content + optional ItemArray rewards)."""
    is_battle = int(m.get("type", MAIL_TYPE_SYS)) == MAIL_TYPE_BATTLE and bool(m.get("battle"))
    if is_battle:
        brief = _battle_brief(m)
    else:
        content = proto.string(1, str(m.get("title", ""))) + proto.string(
            2, str(m.get("content", ""))
        )
        brief = proto.vint(2, 1) + proto.message(19, content)  # mailBriefDataType=MDBT_Custom
    out = bytearray()
    out += proto.vint(1, int(m.get("id", 0)))
    out += proto.vint(2, int(m.get("type", MAIL_TYPE_SYS)))
    out += proto.vint(3, int(m.get("config_id", 0) or 0))
    out += proto.vint(4, int(m.get("send_time", 0)))
    out += proto.message(5, _mail_status(m))
    out += proto.message(6, brief)
    if is_battle:
        out += proto.vint(7, 1)  # hasExtraData: ReadMail 138 returns extraData.continueBattle
    rewards = m.get("rewards") or []
    if rewards:
        out += proto.message(10, _mail_reward_info(rewards))
    if m.get("important"):
        out += proto.boolean(11, True)
    return bytes(out)


def _battle_stats(st: dict[str, Any] | None) -> bytes:
    """BattleReportStatistics: 1 losePower, 2 joinNum, 3 dieNum, 4 seriouslyInjured,
    5 minorInjured, 6 retreatNum, 8 leftNum, 13 soldierId, 14 militaryNum."""
    s = st or {}
    return (
        proto.vint(1, int(s.get("lose", 0)))
        + proto.vint(2, int(s.get("join", 0)))
        + proto.vint(3, int(s.get("die", 0)))
        + proto.vint(4, int(s.get("serious", 0)))
        + proto.vint(5, int(s.get("minor", 0)))
        + proto.vint(6, int(s.get("retreat", 0)))
        + proto.vint(8, int(s.get("left", 0)))
        + proto.vint(13, int(s.get("soldier", 0)))
        + proto.vint(14, int(s.get("military", 0)))
    )


def _battle_extra(m: dict[str, Any]) -> bytes:
    """MailExtraContinueBattle (MailExtraData field 18) — 战报详情页数据.

    战报邮件在战争页签的右侧详情卡读取 `ReadMail_S2C.extraData.continueBattle`
    （`GetMailExtraData(id)` → `.continueBattle`）：result + 双方 BattleReportStatistics
    + subReports（BattleSubReportSummaryInfo，selfSide/oppositeSide 的 BattleSideInfo
    指出 leaderProfile）+ profiles（[我方, 敌方]）+ position。缺它时卡片只显示客户端
    模板占位（“战斗胜利_t / 玩家名字七个字 / (999,999)”）。
    """
    b = m.get("battle") or {}
    enemy = _battle_profile(
        int(b.get("enemy_uid", 900001)),
        str(b.get("enemy_name", "资源地守军")),
        str(b.get("enemy_alliance_short", "")),
        str(b.get("enemy_alliance_name", "")),
        4,  # WET_Army
    )
    own = _battle_profile(7116277387, "领主", "", "", 1)  # WET_PlayerCity
    pos = (
        proto.vint(1, 1)
        + proto.vint(2, 1)
        + proto.vint(3, int(b.get("x", 0)))
        + proto.vint(4, int(b.get("y", 0)))
    )
    send = int(m.get("send_time", 0))
    # BattleSideInfo (common_battle.pb): NOT teamCount/leaderProfile — the client
    # schema is {16:statistics, 18:isAttacker, 104:position, 105:entityType,
    # 106:isLeftSide, 107:profileIndex{1:profileIndex, 2:uid}}.  Sending {1:varint,
    # 2:message} made the client fail to unpack ReadMail_S2C ("网络协议解包失败").
    idx_self = proto.vint(1, 0) + proto.vint(2, 7116277387)
    idx_enemy = proto.vint(1, 1) + proto.vint(2, int(b.get("enemy_uid", 900001)))
    side_self = (
        proto.message(16, _battle_stats(b.get("self_total")))
        + proto.boolean(18, True)  # isAttacker
        + proto.message(104, pos)
        + proto.vint(105, 1)  # WET_PlayerCity
        + proto.boolean(106, True)  # isLeftSide
        + proto.message(107, idx_self)
    )
    side_enemy = (
        proto.message(16, _battle_stats(b.get("enemy_total")))
        + proto.boolean(18, False)
        + proto.message(104, pos)
        + proto.vint(105, 4)  # WET_Army
        + proto.boolean(106, False)
        + proto.message(107, idx_enemy)
    )
    sub = (
        proto.vint(1, 1)  # id
        + proto.vint(2, send - 42_000)  # startTimeMs (7 回合 × ~6s)
        + proto.vint(3, send)  # endTimeMs
        + proto.message(4, side_self)
        + proto.message(5, side_enemy)
        + proto.vint(6, int(b.get("result", 1)))  # result
        + proto.vint(7, 0)  # enemyEntityId
        + proto.message(103, pos)  # position
    )
    out = bytearray()
    out += proto.vint(1, 1)  # zoneId
    out += proto.vint(2, int(b.get("result", 1)))  # result
    out += proto.message(4, _battle_stats(b.get("self_total")))
    out += proto.message(5, _battle_stats(b.get("enemy_total")))
    out += proto.vint(8, int(b.get("analysis", 0)))  # analysisId (BattleReportAnalysis)
    out += proto.message(102, sub)  # subReports
    out += proto.message(105, own)  # profiles[0] = self
    out += proto.message(105, enemy)  # profiles[1] = enemy
    out += proto.message(106, pos)  # position
    out += proto.vint(107, 1)  # countSubRep
    return bytes(out)


def _mail_extra_data(m: dict[str, Any]) -> bytes:
    """proto_MailExtraData for ReadMail_S2C field 3 (battle mails → field 18 continueBattle)."""
    if int(m.get("type", MAIL_TYPE_SYS)) == MAIL_TYPE_BATTLE and m.get("battle"):
        return proto.message(18, _battle_extra(m))
    return b""


BATTLE_REPORT_DETAIL_C2S = 846
BATTLE_REPORT_DETAIL_S2C = 847
BATTLE_REPORT_DETAIL_NEW_C2S = 2782
BATTLE_REPORT_DETAIL_NEW_S2C = 2783
BATTLE_REPORT_DETAIL_NTF = 1471


def _battle_report_mail(p: "Player") -> dict[str, Any] | None:
    cands = [
        m
        for m in (p.mails or [])
        if int(m.get("type", 0)) == MAIL_TYPE_BATTLE and m.get("battle")
    ]
    if not cands:
        return None
    return sorted(cands, key=lambda m: (-int(m.get("send_time", 0)), -int(m.get("id", 0))))[0]


def _battle_report_key(sub_report_id: int = 1, zone_id: int = 1) -> bytes:
    """BattleSubReportSimpleKey{1:zoneId, 3:subReportId, 4:gmCopyOnline}."""
    return (
        proto.vint(1, int(zone_id))
        + proto.vint(3, int(sub_report_id))
        + proto.boolean(4, False)
    )


def _player_battle_statistic(uid: int, st: dict[str, Any] | None, kill: int) -> bytes:
    """PlayerBattleReportStatistic{1:id,2:joinNum,3:killNum,4:dieNum,5:seriouslyInjuredNum,
    7:minorInjuredNum,8:leftNum,9:uid,10:joinTeamNum}."""
    s = st or {}
    return (
        proto.vint(1, 0)
        + proto.vint(2, int(s.get("join", 0)))
        + proto.vint(3, int(kill))
        + proto.vint(4, int(s.get("die", 0)))
        + proto.vint(5, int(s.get("serious", 0)))
        + proto.vint(7, int(s.get("minor", 0)))
        + proto.vint(8, int(s.get("left", 0)))
        + proto.vint(9, int(uid))
        + proto.vint(10, 1)
    )


def _battle_side_performance(
    uid: int,
    st: dict[str, Any] | None,
    kill: int,
    profile: bytes,
    battle_time_ms: int,
    heroes: list[tuple] | None = None,
    skill_meta: dict[int, tuple[int, int]] | None = None,
    buffers: list[tuple[int, list[tuple[int, float]]]] | None = None,
) -> bytes:
    """BattleReportTeamPerformance{1:soldierResults,3:heroInfo,4:profiles,9:uid,11:battleTimeMs}.

    Round 73：详情对比 UI（Pan_MailBattleAssemblyDetail_P1.lua:163）读取 heroInfo；
    heroes = [(heroId, level, star, power, skills?)]，据其构造 BattleReportHeroInfo
    {3:mainHero, 4:heros[], 5:normalDamage[], 6:realDamage[]}（伤害为沙盒自建分配）。
    Round 79：补「技能详情」真实数据——HeroForBattle.skillInfos(5) 写该英雄已学技能
    （proto_HeroSkill{id,level,stage}，来自 player.heroes[].skills，真实）；同时
    HeroStatistic4Report.skills(1) 每技能写 HeroSkillStatistic4Report{skillId,
    triggerCnt, controlCnt, damage}。**每技能伤害仍为自建分配**（总伤 30000：主将技/
    首技能 40%，其余均分 60%），非真实回合回放，逐项标注。
    """
    s = st or {}
    soldier_id = int(s.get("soldier", 0) or 0)
    soldier_result = (
        proto.vint(1, soldier_id)
        + proto.vint(2, int(s.get("join", 0)))
        + proto.vint(3, int(kill))
        + proto.vint(4, int(s.get("die", 0)))
        + proto.vint(5, int(s.get("serious", 0)))
        + proto.vint(7, int(s.get("minor", 0)))
        + proto.vint(8, int(s.get("left", 0)))
    )
    hero_info = b""
    hs = list(heroes or [])
    if hs:
        total_each = 30000
        normal_each = 22000
        entries = []
        for item in hs:
            hid, level, star, power = int(item[0]), int(item[1]), int(item[2]), int(item[3])
            skill_ids = [int(x) for x in (item[4] if len(item) > 4 and item[4] else [])]
            hfb = (
                proto.vint(1, int(hid))
                + proto.vint(2, int(level))
                + proto.vint(3, int(star))
                + proto.vint(7, int(power))
            )
            sm = skill_meta or {}
            # 真实已学技能（技能详情页签“英雄→技能”列）
            for sid in skill_ids:
                lv, stage = sm.get(int(sid), (1, 1))
                hfb += proto.message(
                    5,
                    proto.vint(1, int(sid))
                    + proto.vint(2, int(lv))
                    + proto.vint(3, int(stage)),
                )  # HeroForBattle.skillInfos(5) = proto_HeroSkill
            # 每技能统计（自建伤害分配；主将技/首技能 40%，其余均分 60%）
            sk_stats = b""
            if skill_ids:
                n = len(skill_ids)
                main_dmg = int(total_each * 0.4)
                rest = total_each - main_dmg
                if n == 1:
                    alloc = [total_each]
                else:
                    each = rest // (n - 1)
                    alloc = [main_dmg] + [each] * (n - 1)
                    alloc[1] += rest - each * (n - 1)
                for idx, sid in enumerate(skill_ids):
                    sk_stats += proto.message(
                        1,
                        proto.vint(1, int(sid))
                        + proto.vint(2, 2 if idx == 0 else 1)  # triggerCnt
                        + proto.vint(3, 0)  # controlCnt
                        + proto.vint(4, int(alloc[idx])),  # damage（自建分配）
                    )
            stat = (
                sk_stats
                + proto.vint(10, total_each)
                + proto.vint(11, normal_each)
                + proto.vint(12, 8000)
                + proto.vint(13, 2000)
                + proto.vint(14, 0)
                + proto.vint(20, 0)
            )
            entries.append(proto.message(1, hfb) + proto.message(3, stat))
        # Round 75：客户端把 heroInfo 渲染成“mainHero + heros 前两项”共 3 格；
        # 若 heros 也含 mainHero，会出现“孙武/孙武/曹操”（腓力四世被挤掉）。
        # 故 mainHero=entries[0]，heros=entries[1:]（不含 mainHero）。
        # 伤害数组仍按展示的 3 名英雄给 3 项（沙盒自建分配，非真实回合回放）。
        hero_info = (
            proto.message(3, entries[0])
            + b"".join(proto.message(4, e) for e in entries[1:])
            + proto.packed_varints(5, [normal_each] * len(entries))
            + proto.packed_varints(6, [total_each] * len(entries))
        )
    out = proto.message(1, soldier_result)
    # 两端都显式带 heroInfo（敌方资源地守军无英雄时为空 message），否则
    # Pan_MailBattleAssemblyDetail_P1.lua:163 读 heroInfo 会 nil 报错、整页停留占位。
    out += proto.message(3, hero_info)
    # Round 83「部队加成」：BattleReportTeamPerformance.buffers(6) = repeated
    # BattleReportSoldierTypeBuffer{1:SoldierType type, 2:BattleReportBufferInfo{1:BattleReportBuffType
    # type, 2:double value}[]}。客户端 Pan_MailBattleAssemblyDetail_P4._ParseBufferData 读
    # side.buffers 生成“队伍加成”列表（BRBT：物理攻击1/谋略攻击2/物理防御3/谋略防御4/生命5）。
    # 数值为自建规则（非官方战斗回放），逐项标注；SoldierType 取 101=剑士（与士兵 id
    # 101001003 前缀一致）/102=枪兵（资源地守军）。
    for stype, blist in buffers or []:
        grp = proto.vint(1, int(stype))
        for btype, bval in blist:
            grp += proto.message(
                2, proto.vint(1, int(btype)) + proto.double(2, float(bval))
            )
        out += proto.message(6, grp)
    out += proto.message(4, profile) + proto.vint(9, int(uid)) + proto.vint(11, int(battle_time_ms))
    return out


def build_battle_report_detail(
    p: "Player", sub_report_id: int = 1, zone_id: int = 1, now_ms: int | None = None
) -> dict[str, bytes]:
    """战报详情（“详情对比”）：846→847（旧）/ 2782→2783（新）+ BattleReportDetailNtf(1471)。

    数据来自战报邮件的模拟战斗（self_total/enemy_total，与战报概览 F2 同一份数据）。
    1471.subReport{1:leftSide[],2:rightSide[]}（BattleReportSubDetailInfo）。
    """
    now_ms = int(now_ms if now_ms is not None else time.time() * 1000)
    m = _battle_report_mail(p)
    b = (m or {}).get("battle") or {}
    self_t = dict(b.get("self_total") or {})
    enemy_t = dict(b.get("enemy_total") or {})
    uid_self = int(getattr(p, "uid", 0) or 7116277387)
    enemy_uid = int(b.get("enemy_uid", 900001))
    send = int((m or {}).get("send_time", now_ms))
    kill_self = int(enemy_t.get("die", 0) or 0)  # 我方击杀 = 敌方阵亡
    kill_enemy = int(self_t.get("die", 0) or 0)
    own = _battle_profile(uid_self, "领主", "", "", 1)
    enemy = _battle_profile(
        enemy_uid,
        str(b.get("enemy_name", "资源地守军")),
        str(b.get("enemy_alliance_short", "")),
        str(b.get("enemy_alliance_name", "")),
        4,
    )
    key = _battle_report_key(sub_report_id, zone_id)
    left_stat = _player_battle_statistic(uid_self, self_t, kill_self)
    right_stat = _player_battle_statistic(enemy_uid, enemy_t, kill_enemy)
    s2c_old = (
        proto.message(1, key)
        + proto.vint(3, 1)  # totalPartNum
        + proto.message(4, left_stat)
        + proto.message(5, right_stat)
    )
    s2c_new = (
        proto.message(1, key)
        + proto.vint(2, 1)  # totalPartNum
        + proto.vint(3, 1)  # nowPullPartNum
        + proto.message(4, left_stat)
        + proto.message(5, right_stat)
    )
    skill_meta: dict[int, tuple[int, int]] = {}
    for sk in getattr(p, "skills", None) or []:
        try:
            skill_meta[int(sk.get("id", 0) or 0)] = (
                int(sk.get("level", 1) or 1),
                int(sk.get("stage", 1) or 1),
            )
        except Exception:
            continue
    self_heroes: list[tuple] = []
    for h in list(getattr(p, "heroes", None) or [])[:3]:
        try:
            self_heroes.append(
                (
                    int(h.get("id", 0) or 0),
                    int(h.get("level", 1) or 1),
                    int(h.get("star", 5) or 5),
                    int(h.get("power", 0) or 0),
                    [int(s) for s in (hero_equipped_skills(h) or [])],
                )
            )
        except Exception:
            continue
    # Round 83：队伍加成（自建规则，逐项标注）——客户端按 value*100 显示百分比（实机 5.0→+500.0%），
    # 故填小数：我方剑士(101)：武力攻击+5.0%、谋略攻击+2.0%、武力防御+3.0%、谋略防御+2.0%、生命+5.0%；
    # 敌方枪兵/守军(102)：武力攻击+2.0%、谋略攻击+1.0%、武力防御+2.0%、谋略防御+1.0%、生命+3.0%。
    # 非官方战斗回放数值（自建），仅用于渲染“部队加成”页。
    left_buffers = [(101, [(1, 0.05), (2, 0.02), (3, 0.03), (4, 0.02), (5, 0.05)])]
    right_buffers = [(102, [(1, 0.02), (2, 0.01), (3, 0.02), (4, 0.01), (5, 0.03)])]
    left_perf = _battle_side_performance(
        uid_self,
        self_t,
        kill_self,
        own,
        send,
        heroes=self_heroes,
        skill_meta=skill_meta,
        buffers=left_buffers,
    )
    right_perf = _battle_side_performance(
        enemy_uid, enemy_t, kill_enemy, enemy, send, buffers=right_buffers
    )
    sub = proto.message(1, left_perf) + proto.message(2, right_perf)
    ntf = (
        proto.message(1, key)
        + proto.message(2, sub)  # subReport{leftSide, rightSide}
        + proto.vint(3, 0)  # partId
        + proto.boolean(4, False)  # hasMore
    )
    return {"s2c_old": s2c_old, "s2c_new": s2c_new, "ntf": ntf}


def mail_tab_from_op_level(op_level: bytes) -> int:
    if not op_level:
        return 0
    try:
        return proto.first_varint(proto.as_dict(op_level), 1, 0)
    except Exception:
        return 0


def mails_for_tab(p: Player, tab: int = 0) -> list[dict[str, Any]]:
    out = [m for m in (p.mails or []) if not m.get("deleted")]
    if int(tab) == MAIL_TAB_COLLECT:
        # 收藏页签：按 collectStatus 取邮件（跨 MailType），不是按 MailType 分组
        out = [m for m in out if m.get("collected")]
        return sorted(out, key=lambda m: (-int(m.get("send_time", 0)), -int(m.get("id", 0))))
    if tab:
        out = [m for m in out if mail_tab_of(m) == int(tab)]
    return sorted(out, key=lambda m: (-int(m.get("send_time", 0)), -int(m.get("id", 0))))


def collect_mails(
    p: Player, op_type: int, types: list[int] | None = None, ids: list[int] | None = None
) -> list[tuple[int, int]]:
    """CollectMail 514: MOT_Collect(1) / MOT_Uncollect(2) on the listed (type,id) mails.

    `type` and `id` are parallel repeated arrays (packed int64 on the wire); when
    type is absent the id alone is matched.  Returns the changed [(type,id)].
    """
    collect = int(op_type) == 1
    tlist = [int(t) for t in (types or [])]
    changed: list[tuple[int, int]] = []
    for idx, mid in enumerate(int(i) for i in (ids or [])):
        mtype = tlist[idx] if idx < len(tlist) else 0
        m = find_mail(p, mid, mtype)
        if m is None:
            continue
        m["collected"] = collect
        changed.append((int(m.get("type", 1)), int(m.get("id", 0))))
    return changed


def build_sync_mail_list(p: Player, op_level: bytes = b"", tab: int | None = None) -> bytes:
    """SyncMailListNtf(182) {1:opLevel, 2:unreadCnt, 3:hasMoreId, 4:mailList repeated MailListItem}."""
    if tab is None:
        tab = mail_tab_from_op_level(op_level)
    mails = mails_for_tab(p, tab)
    unread = sum(1 for m in mails if not m.get("read"))
    out = bytearray()
    out += proto.message(1, op_level or proto.vint(1, int(tab or 0)))
    out += proto.vint(2, unread)
    out += proto.vint(3, 0)  # hasMoreId
    for m in mails:
        out += proto.message(4, _mail_item(m))
    return bytes(out)


def build_mail_status_ntf(p: Player, mail_ids: list[int]) -> bytes:
    """SyncMailStatusNtf(1428) {1:mailList repeated MailStatusListItem{1:id, 5:status}}."""
    ids = {int(i) for i in mail_ids}
    out = bytearray()
    for m in p.mails or []:
        if int(m.get("id", 0)) in ids:
            out += proto.message(
                1, proto.vint(1, int(m["id"])) + proto.message(5, _mail_status(m))
            )
    return bytes(out)


def build_deleted_mail_ntf(mail_type: int, mail_id: int) -> bytes:
    """DeletedMailListNtf(689) {1:type, 2:mailId}."""
    return proto.vint(1, int(mail_type)) + proto.vint(2, int(mail_id))


def find_mail(p: Player, mail_id: int, mail_type: int = 0) -> dict[str, Any] | None:
    for m in p.mails or []:
        if int(m.get("id", 0)) != int(mail_id):
            continue
        if int(mail_type) > 0 and int(m.get("type", 0)) != int(mail_type):
            continue
        return m
    return None


def mail_exists(p: Player, mail_id: int) -> bool:
    return find_mail(p, mail_id, 0) is not None


def mark_mail_read(p: Player, mail_id: int, mail_type: int = 0) -> dict[str, Any] | None:
    m = find_mail(p, mail_id, mail_type)
    if m is None:
        return None
    m["read"] = True
    return m


def _grant_mail_rewards(p: Player, rewards: list[dict[str, int]]) -> None:
    """Apply mail ItemArray rewards: 101/102/103/104 → resources 1..4, others → bag items."""
    for r in rewards or []:
        iid = int(r.get("id", 0))
        n = int(r.get("n", 0))
        if iid <= 0 or n <= 0:
            continue
        rid = MAIL_RESOURCE_ITEMS.get(iid)
        if rid is not None:
            res = p.resources.setdefault(rid, {"stock": 0.0, "rate": 0.0})
            res["stock"] = float(res.get("stock", 0.0)) + n
        else:
            add_item(p, iid, n)


def claim_mail_reward(
    p: Player, mail_id: int, mail_type: int = 0
) -> tuple[bool, str, list[dict[str, int]], dict[str, Any] | None]:
    """GetMailReward 510: claim one mail's attachment (once) and add it to the player."""
    m = find_mail(p, mail_id, mail_type)
    if m is None:
        return False, "MAIL_NOT_FOUND", [], None
    if m.get("rewarded"):
        return False, "MAIL_ALREADY_REWARDED", [], m
    rewards = list(m.get("rewards") or [])
    if not rewards:
        return False, "MAIL_NO_REWARD", [], m
    _grant_mail_rewards(p, rewards)
    m["rewarded"] = True
    m["read"] = True
    return True, "", rewards, m


def delete_mail(p: Player, mail_id: int, mail_type: int = 0) -> dict[str, Any] | None:
    m = find_mail(p, mail_id, mail_type)
    if m is None:
        return None
    p.mails = [x for x in (p.mails or []) if x is not m]
    return m


def read_all_mails(p: Player, tab: int = 0) -> list[int]:
    """ReadAllMail 508: mark every mail (in tab) read; returns ids to push status for."""
    ids: list[int] = []
    for m in p.mails or []:
        if tab and mail_tab_of(m) != int(tab):
            continue
        m["read"] = True
        ids.append(int(m.get("id", 0)))
    return ids


def delete_all_mails(p: Player, tab: int = 0) -> list[dict[str, Any]]:
    removed = [
        m for m in (p.mails or []) if not tab or mail_tab_of(m) == int(tab)
    ]
    p.mails = [m for m in (p.mails or []) if m not in removed]
    return removed


# 成长里程碑（MilestoneChallengeConfData.pbin 19 行）：(challengeId, milestoneId, conditionType).
# userAttr.milestoneInfo(62) 此前未下发，导致英雄招募页“奖池预览/奖励”按钮
# （Menu_HeroLotteryMain_UGUI.lua:2679 OnClickRewardBtn）报 "nil (field 'milestoneInfo')"。
#: 官方 552_004 userAttr.milestoneInfo 的 18 条 challengeInfo：
#: (challengeId, milestoneId, conditionType, confValue)；无 15；50/51→13；14 的 confValue=3。
MILESTONE_CHALLENGES: tuple[tuple[int, int, int, int], ...] = (
    (1, 1, 185, 0), (2, 2, 187, 0), (3, 3, 185, 0), (4, 4, 185, 0),
    (5, 5, 191, 0), (6, 6, 185, 0), (7, 7, 191, 0), (8, 8, 187, 0),
    (9, 9, 191, 0), (10, 10, 191, 0), (11, 11, 185, 0), (12, 12, 185, 0),
    (13, 13, 185, 0), (14, 14, 187, 3), (40, 7, 185, 0), (41, 7, 187, 0),
    (50, 13, 185, 0), (51, 13, 187, 0),
)
#: 官方 552_004 allianceChallengeInfo 16 条：(challengeId, milestoneId)
MILESTONE_ALLIANCE_CHALLENGES: tuple[tuple[int, int], ...] = (
    (101, 1), (102, 2), (103, 3), (104, 4), (105, 5), (106, 6), (107, 7),
    (108, 8), (109, 9), (110, 10), (111, 11), (112, 12), (113, 13),
    (129, 13), (135, 7), (139, 13),
)
#: 官方 552_004 zoneChallengeCanClaimRewardCount
MILESTONE_ZONE_CLAIMABLE = 14


def _milestone_info(p: Player) -> bytes:
    """proto_MilestoneInfo (proto_UserAttr field 62): 成长里程碑挑战列表."""
    out = bytearray()
    for challenge_id, milestone_id, cond_type, conf_value in MILESTONE_CHALLENGES:
        cond = (
            proto.vint(1, 0)  # id
            + proto.vint(2, int(cond_type))  # conditionType
            + proto.vint(4, 0)  # conditionStatus
            + proto.vint(5, 0)  # finishCount
            + proto.vint(6, 0)  # canFinishCount
            + proto.vint(10, 0)  # value
            + proto.vint(11, 0)  # preFinishCount
            + proto.vint(12, int(conf_value))  # confValue
        )
        group = (
            proto.vint(1, 0)  # conditionRelation
            + proto.message(2, cond)  # conditions
            + proto.vint(5, 0)  # status CGS_UnCompleted
            + proto.vint(6, 0)  # completeNum
            + proto.vint(7, 1)  # confNum
        )
        entry = (
            proto.vint(1, int(challenge_id))
            + proto.vint(2, int(milestone_id))
            + proto.message(3, group)
            + proto.vint(4, 0)  # rewardStatus Init
        )
        out += proto.message(6, entry)  # challengeInfo
    out += proto.vint(7, 0)  # readMilestoneId
    out += proto.vint(9, MILESTONE_ZONE_CLAIMABLE)  # zoneChallengeCanClaimRewardCount=14
    # allianceChallengeInfo(10)：官方 552_004 共 16 条，每条仅 {1:challengeId,2:milestoneId,4:rewardStatus=0}
    for challenge_id, milestone_id in MILESTONE_ALLIANCE_CHALLENGES:
        out += proto.message(
            10,
            proto.vint(1, int(challenge_id))
            + proto.vint(2, int(milestone_id))
            + proto.vint(4, 0),
        )
    return bytes(out)


# ---------------------------------------------------------------------------
# MilestoneNtf (protocol id 682，官方登录抓包 682 的第 1 条消息，556 字节)
# 客户端 PlayerBaseInfoMgr 只在收到 MilestoneNtf 时初始化
# `mgr.playerBaseInfo.milestoneInfo`（含 milestoneId / timeline /
# milestoneState / heroInitLevel）；该表不是 userAttr.milestoneInfo。
# 本地此前从未下发 MilestoneNtf，导致招募页“奖池预览”的 OnClickRewardBtn
# 读取 mgr.playerBaseInfo.milestoneInfo.milestoneId 时 nil 报错。
# 数值逐项取自官方 682 抓包（milestoneId=14、16 条时间轴、state=1、
# 44 条英雄初始等级），时间轴 12-23~01-02 覆盖当前测试日期。
# ---------------------------------------------------------------------------
MILESTONE_NTF_ID = 682
MILESTONE_NTF_MILESTONE_ID = 14
MILESTONE_NTF_STATE = 1
MILESTONE_NTF_TIMELINE: tuple[tuple[int, int, int], ...] = (
    (1, 1795212000000, 1795316400000),
    (2, 1795316400000, 1795402800000),
    (3, 1795402800000, 1795489200000),
    (4, 1795489200000, 1795575600000),
    (5, 1795575600000, 1795662000000),
    (6, 1795662000000, 1795834800000),
    (7, 1795834800000, 1796007600000),
    (8, 1796007600000, 1796180400000),
    (9, 1796180400000, 1796526000000),
    (10, 1796526000000, 1796871600000),
    (11, 1796871600000, 1797217200000),
    (12, 1797217200000, 1797562800000),
    (13, 1797562800000, 1797994800000),
    (14, 1797994800000, 1798858800000),
    (15, 1798858800000, 1799463600000),
    (16, 1799463600000, 1810814400000),
)
_MILESTONE_NTF_HERO_LEVELS = ((1, 1), (2, 5), (3, 10), (4, 10), (5, 15), (6, 15)) + tuple(
    (i, 20) for i in range(7, 45)
)


def build_milestone_ntf() -> bytes:
    """``MilestoneNtf`` (682)：官方抓包 682 首条消息（MilestoneNtf）逐字段复刻。"""
    out = bytearray(proto.vint(1, MILESTONE_NTF_MILESTONE_ID))
    for mid, open_ms, close_ms in MILESTONE_NTF_TIMELINE:
        out += proto.message(
            2,
            proto.vint(1, mid) + proto.vint(2, open_ms) + proto.vint(3, close_ms),
        )
    out += proto.vint(3, MILESTONE_NTF_STATE)
    for key, value in _MILESTONE_NTF_HERO_LEVELS:
        out += proto.message(4, proto.vint(1, key) + proto.vint(2, value))
    return bytes(out)


# 跑马灯/系统公告（F5）：MarqueeNtf(551) —— Round 95
MARQUEE_NTF_ID = 551
# Round 96：登录后每 45 秒经心跳重发一次跑马灯（自建公告周期）。城市场景实测不显示，
# 用于验证 Outside/世界场景是否能展示 551（F5 排查）；正式公告节奏可调。
MARQUEE_RESEND_SEC = 45


def build_marquee_ntf(now_sec: int | None = None) -> bytes:
    """``MarqueeNtf``(551)：MarqueeMsg{1:confId(MarqueeType), 3:marqueeId, 4:expireMillSec,
    5:simpleText, 6:repeatCnt, 7:timeInterval, 8:startMillSec, 9:sendSec}。

    客户端 `MarqueeDataCenter` 在登录后注册 MarqueeNtf 处理；`confId == MarqueeType.MT_GM(1)`
    时直接使用 `simpleText`（GM 跑马灯，不走配置表文本/displayInfo），因此无需 Marquee 配置。
    自建内容：欢迎公告（GM 跑马灯，3 次、间隔 6 秒、2 分钟内有效）。
    """
    now = int(time.time()) if now_sec is None else int(now_sec)
    now_ms = now * 1000
    msg = (
        proto.vint(1, 1)  # confId = MarqueeType.MT_GM
        + proto.vint(3, 900000000000 + (now % 1000000))  # marqueeId（自建唯一）
        + proto.vint(4, now_ms + 120000)  # expireMillSec（自建：2 分钟）
        + proto.string(5, "欢迎来到重返帝国测试服！祝各位领主武运昌隆！")  # simpleText
        + proto.vint(6, 3)  # repeatCnt
        + proto.vint(7, 6)  # timeInterval（秒）
        + proto.vint(8, now_ms)  # startMillSec
        + proto.vint(9, now)  # sendSec
    )
    return proto.message(1, msg)


# 实体简报（H10 / ShortInfo）：客户端 936 SubscribeEntity 请求其他玩家/联盟简报，
# 服务端以 937 SubscribeEntity_S2C {1: SubscribeEntityArray{1: alliances, 2: players}} 回复。
SUBSCRIBE_ENTITY_S2C_ID = 937


def build_player_brief(p: Player) -> bytes:
    """``PlayerBriefData``：沙盒仅有本地领主，返回自己的公开简报（与 profile 同源）。

    字段：1 uid、3 name、4 portraitType、5 portraitSubType、6 portraitURL、7 vipLevel、
    8 gender、9 ageLevel、10 civilType、14 province、17 portraitFrame、25 bornProvinceId。
    """
    return (
        proto.vint(1, p.uid)
        + proto.string(3, p.name)
        + proto.vint(4, 0)  # portraitType
        + proto.vint(5, 0)  # portraitSubType
        + proto.string(6, "")
        + proto.vint(7, 0)  # vipLevel
        + proto.vint(8, 1)  # gender
        + proto.vint(9, p.civil_age)  # ageLevel
        + proto.vint(10, p.civil_type)  # civilType
        + proto.vint(14, p.state_id)  # province
        + proto.vint(17, 0)  # portraitFrame
        + proto.vint(25, p.state_id)  # bornProvinceId
    )


def build_subscribe_entity_reply(p: Player, uids: list[int]) -> bytes:
    """``SubscribeEntity_S2C_Msg{1: SubscribeEntityArray data}``。

    请求的 uid 是本角色时带一条 ``PlayerBriefData``；其它 uid 在单机沙盒中无数据，
    不返回（客户端 ``GetPlayerShortInfo`` 对缺失 uid 返回 nil 由调用方处理）。
    联盟简报当前无联盟可返回 → alliances 为空。
    """
    players = b""
    for uid in uids:
        if int(uid) == int(p.uid):
            players += proto.message(2, build_player_brief(p))
    return proto.message(1, players)


def _setting_info(p: Player) -> bytes:
    """proto_SettingInfo（userAttr field 45）：{1: repeated proto_Setting{1:id,2:value}}。

    Round 107（E4b/D10）：保存客户端 502 LordSettingInfoSet 下发的领主设置，使招募
    自动分解勾选（78/79 号：1 铜币 / 2 帝国币 / 0 未设置）在 552 回推后生效并跨重登保持。
    """
    out = bytearray()
    settings = getattr(p, "lord_settings", None)
    if isinstance(settings, dict):
        for key in sorted(settings, key=lambda k: int(k)):
            out += proto.message(
                1, proto.vint(1, int(key)) + proto.vint(2, int(settings[key]))
            )
    return bytes(out)


def build_user_attr(p: Player) -> bytes:
    out = bytearray()
    out += proto.vint(1, p.uid)
    out += proto.message(3, _money(p))
    out += proto.message(5, _city_info(p))
    out += proto.message(6, _world_info(p))
    out += proto.message(18, _lord_info(p))
    out += proto.message(19, _profile(p))
    out += proto.message(25, _hero_info(p))
    for s in p.soldier_counts:
        out += proto.message(27, _soldier_entry(s))
    out += proto.message(24, _task_info(p))
    # Empty queue container first: the client's QueueCtrl treats a missing
    # cityQueueInfo as "queue full" (no data).  Real queue entries are added
    # by the queue subsystem once an upgrade is scheduled.
    out += proto.message(28, _city_queue_info(p))
    out += proto.message(29, _civil_age_info(p))
    out += proto.message(30, _basic_info(p))
    out += proto.message(33, _power_info(p))
    out += proto.message(71, _castle_tech_info(p))
    out += proto.message(67, _item_info(p))
    out += proto.message(37, _feature_unlock())
    out += proto.message(38, _newbie_instance())
    out += proto.message(72, _tax_info(p))
    out += proto.message(73, _client_buffer_cache(p))
    out += proto.message(62, _milestone_info(p))  # 成长里程碑（奖池预览/里程碑 UI）
    # Round 107：领主设置（含招募自动分解 78/79 号）——有存档才下发，避免覆盖客户端默认值
    if getattr(p, "lord_settings", None):
        out += proto.message(45, _setting_info(p))
    # Round 76（G4）：userAttr.marchInfo(48 proto_PlayerMarchInfo) —— 把未抵达行军注册到
    # 客户端（此前缺失 → 点选行军中部队报 “Cant find army, entityId”，不弹行军面板）。
    out += proto.message(48, _march_info(p))
    # 世界地图打野信息 userAttr.monsterInfo(81 proto_SimplePlayerMonsterInfo)：
    # 注意 field1 是 message（不是 bool），只能填合法子消息；缺失时打野搜索面板
    # “当前最高可挑战”为空且搜索按钮无 C2S。这里只给 field2 bool（首杀标记）。
    out += proto.message(81, proto.boolean(2, False))  # manzuGroupMonsterFirstKilled
    # 赛季数据（userAttr field 96 proto_PlayerSeasonData）：供赛季卡包/赛季界面判断当前赛季。
    out += proto.message(
        96,
        proto.vint(3, 10087)  # seasonId
        + proto.vint(4, 6003)  # storyId
        + proto.vint(13, 10087),  # showSeasonId
    )
    # Round 149（D16）：userAttr.heroArmsInfo(190 proto_HeroArmsInfo) 与 heroWeaponInfo(152
    # proto_HeroWeaponInfo)。实机：铁匠铺「装备锻造」Menu_EquipageMakeLottery 在开页时同步读取
    # 武器/装备数据，缺失时 30ms 内打印“[mmmyyliu] 拉取奖池 服务器下发数据为空”并自关。
    # 190：装备背包（arms_is_cleared + 实际装备实例，见 _hero_arms_info）；152：神兵空列表。
    out += proto.message(190, _hero_arms_info(p))  # heroArmsInfo
    out += proto.message(152, proto.boolean(4001, True))  # heroWeaponInfo: weapons=[]
    # Round 179（D16 符文石/Cameo）：userAttr.stoneInfo(191 proto_StoneInfo)
    # {1: stones[proto_Stone], 2: autoDecompose, 4001: stones_is_cleared}。
    # 客户端 CameoUtil.GetUserAllStoneData 读 userAttr.stoneInfo.stones；Cameo 界面按 ArmsStoneConf.type
    # 过滤显示；装备详情/符文石界面读 arm.stoneInfo(8).mountStones 显示已镶嵌。
    out += proto.message(191, _stone_info(p))  # stoneInfo
    return bytes(out)


def _curve_effect_bytes(eff: Any) -> bytes:
    """proto_CurveEffect {1: curveIdx, 2: repeated attrs{1: attId, 2: attVal double}}。"""
    if not isinstance(eff, dict):
        return b""
    out = proto.vint(1, int(eff.get("curveIdx", 0) or 0))
    for a in eff.get("attrs") or []:
        if isinstance(a, dict):
            aid = int(a.get("attId", 0) or 0)
            if aid > 0:
                out += proto.message(
                    2, proto.vint(1, aid) + proto.double(2, float(a.get("attVal", 0.0) or 0.0))
                )
    return out


def _curve_info_bytes(ci: Any) -> bytes:
    """Round 176（D16 雕纹）：proto_HeroArms.curveInfo(4) proto_CurveInfo。

    {1: effects CurveEffect, 2: curveTimes, 3: totalEffect CurveEffect,
     4: totalCurveCosts CurveItemGroup{1:itemId,2:num}, 5: currentCurve proto_CurrentCurve
     {1:mapId, 2:pointState CurvePathPoint{1:pointId,2:state,3:succAddition,4:effect CurveAttr{1:attId,2:attVal}},
      4:effect CurveEffect, 5:penNum, 7:maxPenNum}, 6: pefectCurveInfo, 7: unlockedTimes}。
    客户端 Menu_EquipageCarve 读 currentCurve.mapId/pointState/penNum/maxPenNum；PopupBox_EquipageCarveExchange
    读 curveTimes/unlockedTimes；Menu_EquipageDetails 用 totalEffect 显示雕纹属性。
    """
    if not isinstance(ci, dict):
        return b""
    out = bytearray()
    for eff in ci.get("effects") or []:
        out += proto.message(1, _curve_effect_bytes(eff))
    ct = int(ci.get("curveTimes", 0) or 0)
    out += proto.vint(2, ct)
    te = ci.get("totalEffect")
    if not isinstance(te, dict):
        te = {"curveIdx": 0, "attrs": []}
    out += proto.message(3, _curve_effect_bytes(te))
    for g in ci.get("totalCurveCosts") or []:
        if isinstance(g, dict):
            out += proto.message(
                4,
                proto.vint(1, int(g.get("itemId", 0) or 0)) + proto.vint(2, int(g.get("num", 0) or 0)),
            )
    # currentCurve 恒发（mapId=0 表示未在雕纹中）：Menu_EquipageCarve.OnUserAttrNtf:706 直接索引
    # arm.curveInfo.currentCurve.mapId，缺失会 Lua nil 报错。
    cur = ci.get("currentCurve") if isinstance(ci.get("currentCurve"), dict) else {}
    m = proto.vint(1, int(cur.get("mapId", 0) or 0))
    for s in cur.get("pointState") or []:
        if not isinstance(s, dict):
            continue
        sm = proto.vint(1, int(s.get("pointId", 0) or 0)) + proto.vint(2, int(s.get("state", 0) or 0))
        if s.get("succAddition"):
            sm += proto.vint(3, int(s.get("succAddition", 0) or 0))
        for a in s.get("effect") or []:
            if isinstance(a, dict):
                sm += proto.message(
                    4,
                    proto.vint(1, int(a.get("attId", 0) or 0))
                    + proto.double(2, float(a.get("attVal", 0.0) or 0.0)),
                )
        m += proto.message(2, sm)
    ce = cur.get("effect")
    if isinstance(ce, dict) and ce.get("attrs"):
        m += proto.message(4, _curve_effect_bytes(ce))
    m += proto.vint(5, int(cur.get("penNum", 0) or 0))
    m += proto.vint(7, int(cur.get("maxPenNum", 0) or 0))
    out += proto.message(5, m)
    for x in ci.get("pefectCurveInfo") or []:
        try:
            out += proto.vint(6, int(x))
        except Exception:
            pass
    ut = int(ci.get("unlockedTimes", 0) or 0)
    out += proto.vint(7, ut)
    return bytes(out)


def _hero_arms_info(p: Player) -> bytes:
    """proto_HeroArmsInfo（userAttr field 190）：装备背包（proto_HeroArms 列表）。

    与 marchInfo 相同：先 arms_is_cleared(4001)=true 清客户端旧缓存，再逐条写 field1。
    字段：1 uniqueId, 2 confId, 3 equippedHeroId, 9 characterId, 10 bagCharacterId。
    由铁匠铺「装备锻造」（server/equip_forge.py）写入 p.hero_arms。
    """
    out = bytearray()
    out += proto.boolean(4001, True)  # arms_is_cleared
    arms = p.hero_arms if isinstance(getattr(p, "hero_arms", None), list) else []
    for a in arms:
        if not isinstance(a, dict):
            continue
        uid = int(a.get("uniqueId", 0) or 0)
        cid = int(a.get("confId", 0) or 0)
        if uid <= 0 or cid <= 0:
            continue
        entry = proto.vint(1, uid) + proto.vint(2, cid)
        eq = int(a.get("equippedHeroId", 0) or 0)
        if eq > 0:
            entry += proto.vint(3, eq)
        # Round 161（D16 精炼/重置）：proto_HeroArms.refiningInfo(7) proto_RefiningInfo
        # {1:curNodeId, 2:unlockedNodeId, 4:isFullRefining}。实机装备详情「重置」按
        # refiningInfo.curNodeId 判定“已培养”并计算返还（PopupBox_EquipageResetRight）。
        # 6: attrGroup repeated proto_CurveGroupAttr{1:attGroupId, 2:attId}（雕纹属性组；
        # 重置确认回调 PopupBox_EquipageResetRight.OnClickSure 迭代 arm.attrGroup → 缺失会 Lua nil 报错）。
        _ag = a.get("attrGroup")
        if isinstance(_ag, list):
            for _g in _ag:
                if isinstance(_g, dict):
                    entry += proto.message(
                        6,
                        proto.vint(1, int(_g.get("attGroupId", 0) or 0))
                        + proto.vint(2, int(_g.get("attId", 0) or 0)),
                    )
        # Round 176（D16 雕纹）：proto_HeroArms.curveInfo(4)（恒发；无雕纹数据时给 mapId=0 默认结构）
        _ci = a.get("curveInfo")
        entry += proto.message(4, _curve_info_bytes(_ci if isinstance(_ci, dict) else {}))
        _ri = a.get("refiningInfo")
        if isinstance(_ri, dict):
            _m = proto.vint(1, int(_ri.get("curNodeId", 0) or 0))
            _unlocked = _ri.get("unlockedNodeId") or []
            if isinstance(_unlocked, (int, float)):
                _unlocked = [_unlocked]
            for _n in _unlocked:
                try:
                    _ni = int(_n)
                except Exception:
                    continue
                if _ni > 0:
                    _m += proto.vint(2, _ni)
            if _ri.get("isFullRefining"):
                _m += proto.boolean(4, True)
            # 3: usingCoreInfo repeated {1: nodeId, 2: coreItemInfo[{1: itemId, 2: num}]}（精炼已消耗核心，重置返还依据）
            for _u in _ri.get("usingCoreInfo") or []:
                if not isinstance(_u, dict):
                    continue
                _um = proto.vint(1, int(_u.get("nodeId", 0) or 0))
                for _c in _u.get("coreItemInfo") or []:
                    if isinstance(_c, dict):
                        _um += proto.message(
                            2,
                            proto.vint(1, int(_c.get("itemId", 0) or 0))
                            + proto.vint(2, int(_c.get("num", 0) or 0)),
                        )
                _m += proto.message(3, _um)
            entry += proto.message(7, _m)
        # Round 179（D16 符文石/Cameo）：proto_HeroArms.stoneInfo(8) = proto_MountStoneInfo
        # {1: mountStones[{1:slotIdx, 2:stoneId}], 4001: mountStones_is_cleared}。仅当 arm 带 stoneInfo
        # （已镶嵌/曾卸载）时下发；先 cleared=true 再列挂载，卸载后空列表可清客户端旧值。
        if isinstance(a.get("stoneInfo"), dict):
            _ms = proto.boolean(4001, True)
            for _mt in a["stoneInfo"].get("mountStones") or []:
                if not isinstance(_mt, dict):
                    continue
                _si = int(_mt.get("slotIdx", 0) or 0)
                _stid = int(_mt.get("stoneId", 0) or 0)
                if _si > 0 and _stid > 0:
                    _ms += proto.message(1, proto.vint(1, _si) + proto.vint(2, _stid))
            entry += proto.message(8, _ms)
        out += proto.message(1, entry)
    return bytes(out)


def _stone_info(p: Player) -> bytes:
    """Round 179（D16 符文石/Cameo）：proto_StoneInfo（userAttr field 191）。

    {1: stones repeated proto_Stone{1:id, 2:armsId, 3:tid, 4:properties[{1:propId, 2:propVal double}],
     5:coolDownExpireSec, 6:rank, 7:locked, 8:productGrade, 9:showId, 11:weared, 12:productScore,
     13:coolDown}, 2: autoDecompose, 2001: stones_deleted, 4001: stones_is_cleared}。
    客户端 `CameoUtil.GetUserAllStoneData` 读 `userAttr.stoneInfo.stones`；`Menu_EquipageCameoMess` /
    `PopupBox_EqiupageCameoChange` 按 `ArmsStoneConf.type` 过滤到槽位（方/六角/圆），用
    `ArmsStoneShowConf`（showId）显示名称/图标；arm.stoneInfo(8).mountStones 标记已镶嵌槽。
    先 stones_is_cleared(4001)=true 清旧缓存再列全部实例（与 heroArmsInfo 同法）。
    """
    out = bytearray()
    out += proto.boolean(4001, True)
    for st in getattr(p, "stones", None) or []:
        if not isinstance(st, dict):
            continue
        sid = int(st.get("id", 0) or 0)
        tid = int(st.get("tid", 0) or 0)
        if sid <= 0 or tid <= 0:
            continue
        m = proto.vint(1, sid)
        aid = int(st.get("armsId", 0) or 0)
        if aid > 0:
            m += proto.vint(2, aid)
        m += proto.vint(3, tid)
        for pr in st.get("properties") or []:
            if not isinstance(pr, dict):
                continue
            pid = int(pr.get("propId", 0) or 0)
            if pid <= 0:
                continue
            m += proto.message(
                4, proto.vint(1, pid) + proto.double(2, float(pr.get("propVal", 0.0) or 0.0))
            )
        cde = int(st.get("coolDownExpireSec", 0) or 0)
        if cde:
            m += proto.vint(5, cde)
        m += proto.vint(6, int(st.get("rank", 0) or 0))
        if st.get("locked"):
            m += proto.boolean(7, True)
        m += proto.vint(9, int(st.get("showId", 0) or 0))
        if st.get("weared"):
            m += proto.boolean(11, True)
        ps = int(st.get("productScore", 0) or 0)
        if ps:
            m += proto.vint(12, ps)
        out += proto.message(1, m)
    if bool(getattr(p, "stone_auto_decompose", False)):
        out += proto.boolean(2, True)
    return bytes(out)


def _pending_march_list(p: Player) -> list[dict[str, Any]]:
    """该玩家未抵达的行军（hunt_state.json marches）；读取失败返回 []。"""
    try:
        import hero_hunt

        st = hero_hunt.default_store().get(int(getattr(p, "uid", 0) or 0))
        return list(hero_hunt.pending_marches(st))
    except Exception:
        return []


def _march_info(p: Player) -> bytes:
    """proto_PlayerMarchInfo（userAttr field 48）：未抵达行军列表。

    与 cityQueue 相同，先 march_is_cleared(4001)=true 清客户端缓存再写当前条目；
    到达/撤回后列表为空 → 客户端清除。字段：1 id, 2 generals[{id}], 3 soldiers
    [{id, number, alive}], 6 active, 11 category(MC_Normal=0), 13 action(MA_FightMonster=22)。
    """
    out = bytearray()
    out += proto.boolean(4001, True)  # march_is_cleared
    for m in _pending_march_list(p):
        mid = int(m.get("marchId", 0) or 0)
        if mid <= 0:
            continue
        entry = proto.vint(1, mid)  # id
        for hid in m.get("heroIds") or []:
            entry += proto.message(2, proto.vint(1, int(hid)))  # generals{id}
        for s in (m.get("req") or {}).get("soldiers") or []:
            try:
                if isinstance(s, (list, tuple)):
                    sid, num = int(s[0]), int(s[1])
                else:
                    sid, num = int(s.get("id", 0) or 0), int(s.get("number", 0) or 0)
            except Exception:
                continue
            if sid <= 0:
                continue
            entry += proto.message(
                3, proto.vint(1, sid) + proto.vint(2, num) + proto.vint(8, num)
            )
        entry += proto.vint(6, 1)  # active
        entry += proto.vint(11, 0)  # category = MC_Normal
        entry += proto.vint(13, 22)  # action = MA_FightMonster
        out += proto.message(1, entry)
    return bytes(out)


def _self_army_attr(p: Player, m: dict[str, Any]) -> bytes:
    """proto_SelfArmyAttr（sceneUserAttr.armies field 4）：行军中部队的军队记录。

    客户端 ArmyDataUtil.GetArmies() 读 ``mgr.userAttr.query.sceneUserAttr.armies:Get()``；
    点选 WET_Army 时按 entityId(=marchId) 在 armies 里查找——Round 76 实机只下发
    userAttr.marchInfo(48) 仍报 “Cant find army, entityId: ...”，故同时写入 armies。
    最小形状：id + armyAttr{armyId, armyState=MS_Moving, posAttr} + actionType=EA_FightEntity。
    """
    mid = int(m.get("marchId", 0) or 0)
    sx = int(m.get("srcX", 0) or 0)
    sy = int(m.get("srcY", 0) or 0)
    army = (
        proto.vint(1, mid)  # armyId
        + proto.vint(9, 1)  # armyState = MS_Moving
        + proto.message(27, world.position_attr(sx, sy))  # posAttr
    )
    return (
        proto.vint(1, mid)  # id
        + proto.message(2, army)  # armyAttr
        + proto.vint(11, 2)  # actionType = EA_FightEntity
    )


def _castle_tech_info(p: Player) -> bytes:
    """proto_CastleTech (userAttr.castleTech, field 71).

    techInfo(1) repeated proto_TechSkill {id=techID, level, occupiedQueueID,
    isEffet, effectLv}; totalResearchCnt(2) = sum of researched levels.  Only
    researched or currently-researching techs are listed; the client's
    Menu_CastleTech_UGUI shows 0/15 for anything absent.
    """
    out = bytearray()
    active = {int(e.get("tech_id", 0)): e for e in p.castle_tech_queue}
    ready = {int(e.get("tech_id", 0)): e for e in p.castle_tech_ready}
    tech_ids = sorted({int(k) for k in p.castle_tech} | set(active) | set(ready))
    total = 0
    for tid in tech_ids:
        level = int(p.castle_tech.get(str(tid), 0))
        total += level
        ev = active.get(tid)
        if ev is not None:
            occupied = int(ev.get("id", CASTLE_TECH_QUEUE_TYPE))
        elif tid in ready:
            occupied = int(ready[tid].get("id", 0))
        else:
            occupied = 0
        entry = (
            proto.vint(1, tid)  # id = techID
            + proto.vint(2, level)  # level
            + proto.vint(3, occupied)  # occupiedQueueID
            + proto.boolean(4, level > 0)  # isEffet
            + proto.vint(5, level)  # effectLv
        )
        out += proto.message(1, entry)
    out += proto.vint(2, total)  # totalResearchCnt
    return bytes(out)


def build_resource_attr(p: Player) -> bytes:
    out = bytearray()
    # resources 为 repeated（按 id 合并会保留旧条目）：先清缓存再写当前 5 项，
    # 保证 rate/efficiencyPerSec 变化（如发展方略产量加成）能在 552 后刷新到 HUD。
    out += proto.boolean(4003, True)  # resources_is_cleared
    out += proto.vint(2, p.territory_power)  # totalTerritoryPower
    now = int(time.time() * 1000)
    for rid in ALL_RESOURCE_IDS:
        info = p.resources.get(str(rid), {})
        stock = int(info.get("stock", 0))
        # 发展方略产量加成（+N/小时 → rate 单位 ÷20）随 efficiencyPerSec 下发，HUD “+N/h” = rate*20
        rate = float(info.get("rate", 0.0)) + lord_skill_production_rate_bonus(p, rid)
        res = (
            proto.vint(1, rid)
            + proto.double(3, rate)  # efficiencyPerSec
            + proto.vint(4, now)  # lastSettleMillSec
            + proto.double(6, 1.0)  # upRate
            + proto.double(9, 1.0)  # buildingEfficiency
            + proto.double(10, 1.0)  # commonEfficiency
            + proto.vint(11, stock)  # stockAmount
        )
        out += proto.message(3, res)
    return bytes(out)


def build_scene_user_attr(p: Player) -> bytes:
    out = bytearray()
    out += proto.vint(1, p.uid)  # id
    out += proto.vint(2, 1)  # sceneId (inner city)
    # Round 76（G4）：sceneUserAttr.armies(4 proto_SelfArmyAttr) —— 客户端 ArmyDataUtil
    # 读取 armies 查找行军中部队；只写 userAttr.marchInfo 不够（实机仍 “Cant find army”）。
    # 先 armies_is_cleared(4004)=true 清客户端缓存（重复字段按 id 合并会保留陈旧条目），
    # 到达/撤回后列表为空即从客户端清除。
    out += proto.boolean(4004, True)  # armies_is_cleared
    for m in _pending_march_list(p):
        if int(m.get("marchId", 0) or 0) > 0:
            out += proto.message(4, _self_army_attr(p, m))
    out += proto.message(6, build_resource_attr(p))  # resourceAttr
    for h in p.heroes:
        out += proto.message(10, _hero_entry(h, p))  # heroData (scene)
    if p.soldier_counts:
        soldier_data = b"".join(proto.message(1, _soldier_entry(s)) for s in p.soldier_counts)
        out += proto.message(3, soldier_data)  # soldierData
    out += proto.message(15, _preset_team(p))  # presetTeam
    # sceneUserAttr.castleEntity (field 17): the infinite-zoom (far) world map
    # reads this WorldEntityAttr to draw "my castle" (modbundle_infinitezoom.lua
    # -> sceneUserAttr.castleEntity -> ECT_Self_PlayerCity + ECT_Common_Position).
    out += proto.message(17, world.build_player_city_entity(p))  # castleEntity
    # sceneUserAttr.monsterInfo(27 proto_PlayerMonsterInfo)：打野搜索面板
    # “当前最高可挑战:” 读取 commonMonster.curMaxLevel（不是 1043.reqLevel）。
    # 官方结构：proto_PlayerCommonMonsterInfo{1: dailyLimit[], 2: curMaxLevel, ...}；
    # 这里按最强预设队伍战力 vs 怪物战力计算可挑战的最高怪物等级（默认世界 15/30）。
    out += proto.message(27, _scene_monster_attr(p))
    # sceneUserAttr.userSearchMonsterInfo(37 repeated proto_SceneUserSearchMonsterInfo)：
    # 官方 552_003 形状 {rarityWithType:10102, level:3, armyType:102, rarity:1}，
    # 其中 level 与 monsterInfo.commonMonster.curMaxLevel 一致（当前可挑战等级）。
    # 打野搜索面板“当前最高可挑战:”读取此搜索怪物信息（此前未下发 → 一直空白）。
    _lv = int(_monster_max_level(p))
    out += proto.message(
        37,
        proto.vint(1, 10102)  # rarityWithType
        + proto.vint(2, _lv)  # level
        + proto.vint(3, 102)  # armyType（枪兵）
        + proto.vint(4, 1),  # rarity（普通）
    )
    return bytes(out)


def _monster_max_level(p: Player) -> int:
    """当前最高可挑战怪物等级（sceneUserAttr.monsterInfo.commonMonster.curMaxLevel）。

    优先取环境变量 ``CFDG_MONSTER_MAX_LEVEL``（官方同值复测用，例如 3）；
    未设置时按最强预设队伍战力 vs 怪物战力计算（无则可挑战=0）。
    """
    override = str(os.environ.get("CFDG_MONSTER_MAX_LEVEL", "") or "").strip()
    if override:
        try:
            return max(0, int(override))
        except ValueError:
            pass
    try:
        import hero_hunt

        power = hero_hunt._best_team_power(p)
        return max(
            (
                hero_hunt.monster_def(c).level
                for _e, c, _x, _y in hero_hunt.monster_spawns()
                if power >= hero_hunt.monster_def(c).power
            ),
            default=0,
        )
    except Exception:
        return 0


def _scene_monster_attr(p: Player) -> bytes:
    """proto_PlayerMonsterInfo for sceneUserAttr field 27 (curMaxLevel for 打野面板)."""
    common = proto.vint(2, int(_monster_max_level(p)))  # proto_PlayerCommonMonsterInfo.curMaxLevel
    return proto.message(1, common)  # proto_PlayerMonsterInfo.commonMonster


def build_root_attr_ntf(p: Player) -> bytes:
    """Full RootAttrNtf payload (rootAttr.userAttr + rootAttr.sceneUserAttr)."""
    root_attr = proto.message(1, build_user_attr(p)) + proto.message(9, build_scene_user_attr(p))
    return proto.message(1, root_attr)
