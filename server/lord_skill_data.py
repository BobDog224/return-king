# -*- coding: utf-8 -*-
"""领主「发展方略」配置表（LordSkillBaseConfigData.pbin → 技术改良/文化发展 节点）。

数据源：``analysis/decrypted_pbin/LordSkillBaseConfigData.pbin``（59 行；方略节点 40 行）+
**story-1004 合并表** ``pbin_story/data_story_1004/LordSkillBaseConfigData_merge.pbin`` +
``TextClientzh_CN.pbin``（名称/描述）；协议：260 ``SetSkillGroup_C2S_Msg {1:skillId, 2:isFull}``
→ 261 ``SetSkillGroup_S2C_Msg``（实机 20:43:17 ``body=6 08c5d5031000`` = {1:60101, 2:0}）。

- 技术改良（``LSGT_Tech=1``）：50101–51002，10 层 × 2 选 1（a/b）；
- 文化发展（``LSGT_Culture=2``）：60101–61002，10 层 × 2 选 1（a/b）；
- **每层门槛（Round 124 更正）**：客户端运行 story 1004，会把 ``LordSkillBaseConfigData_merge.pbin``
  合并进基础表；合并后节点 field16（``unlockPoints``）= **1000/3000/6000/10000/13000/16000/19000/
  22000/25000/28000**（两棵树 tier5–10 各 24 个节点被覆盖），与客户端树上标签 13000/16000/19000/
  22000/25000/28000 完全一致。基础表 field16 的 15000/20000/25000/30000/40000/50000 是未合并旧值
  （R116–R123 误用，导致 19500 点时 tier6/7 被误拒）。合并表仅改 field16/文本，节点效果 field2 未变。
  点数为累计阈值（不消耗）；同级互斥（客户端确认框：“发展该文化后将无法发展同级其他文化”）；
  高阶需先发展低一层（层 2 需层 1，…）；
- 效果：field2{15: 属性/增益 id（varint），16: 数值(double)，8: 战斗力（实机面板显示 +1000）}；
  当前仅记录并随 ``lordSkillInfo.skillTreeGroup`` 下发，节点数值效果尚未接入训练/战斗/产量公式。
"""
from __future__ import annotations

LORD_SKILL_TREE_TECH = 1
LORD_SKILL_TREE_CULTURE = 2
# 各树点数池字段名（proto_LordSkillInfo 6/7/8）与显示名
LORD_SKILL_TREES: dict[int, tuple[str, str]] = {
    LORD_SKILL_TREE_TECH: ("techSkillPoints", "技术改良"),
    LORD_SKILL_TREE_CULTURE: ("cultureSkillPoints", "文化发展"),
}
# Round 124：门槛取 story-1004 合并表 LordSkillBaseConfigData_merge.pbin（tier5–10：13000/16000/19000/22000/25000/28000），
# 与客户端树上标签一致；基础表 field16（15000/20000/25000/30000/40000/50000）为未合并旧值，不采用。
LORD_SKILL_TIERS: tuple[int, ...] = (1000, 3000, 6000, 10000, 13000, 16000, 19000, 22000, 25000, 28000)
# skillId -> 节点配置；tier 1..10 与 LORD_SKILL_TIERS[tier-1] 对应
LORD_SKILL_NODES: dict[int, dict] = {
    50101: {"tree": 1, "tier": 1, "threshold": 1000, "attr": 20600, "value": 0.2, "power": 1000, "name": '攻城掠地', "desc": '领悟了行兵布阵的技巧，使得士兵们在进攻时能因地制宜，充分发挥不同地形的作战效果。使得攻打大地图资源点时，士兵攻击增加'},
    50102: {"tree": 1, "tier": 1, "threshold": 1000, "attr": 20630, "value": 0.2, "power": 1000, "name": '伪装', "desc": '提炼出特殊的迷彩涂料，可帮助士兵们在不同地形下完美的隐匿自己，极大的提升了防御能力。使得攻打大地图资源点时，士兵防御增加'},
    50201: {"tree": 1, "tier": 2, "threshold": 3000, "attr": 1089, "value": 8000.0, "power": 1000, "name": '农耕', "desc": '新型农具的发明，让农民开荒速度提升，极大地促进了农业生产，使得每小时食物产量增加'},
    50202: {"tree": 1, "tier": 2, "threshold": 3000, "attr": 1090, "value": 8000.0, "power": 1000, "name": '伐木斧', "desc": '伐木斧的发明，极大的提升了砍伐效率，农民即使面对再茂盛难缠的丛林也不发愁了，使得每小时木材产量增加'},
    50301: {"tree": 1, "tier": 3, "threshold": 6000, "attr": 1083, "value": 0.5, "power": 1000, "name": '安抚', "desc": '攻占大地图资源点后安抚人心，使占领时间减少'},
    50302: {"tree": 1, "tier": 3, "threshold": 6000, "attr": 1084, "value": 0.5, "power": 1000, "name": '决断力', "desc": '通过“断舍离”三字要诀，培养宝贵的决断力，放弃大地图资源点所需要的等待时间减少'},
    50401: {"tree": 1, "tier": 4, "threshold": 10000, "attr": 20800, "value": 0.2, "power": 1000, "name": '野性呼唤', "desc": '独创的游击战术，在锁定蛮族后，会发出令人胆寒的战嚎。使得攻打大地图蛮族时士兵攻击增加'},
    50402: {"tree": 1, "tier": 4, "threshold": 10000, "attr": 20830, "value": 0.2, "power": 1000, "name": '蛇行走位', "desc": '独创的游击战术，在被蛮族攻击时，能通过蛇皮走位的方式进行躲避，使得提升防御能力，在攻打大地图蛮族时士兵防御增加'},
    50501: {"tree": 1, "tier": 5, "threshold": 13000, "attr": 1091, "value": 8000.0, "power": 1000, "name": '采石术', "desc": '对采石工人进行统一培训，采用流程化管理以提高采石效率，使得每小时石头产量增加'},
    50502: {"tree": 1, "tier": 5, "threshold": 13000, "attr": 1092, "value": 8000.0, "power": 1000, "name": '淘金术', "desc": '对淘金工人进行统一培训，采用流程化管理以提高淘金效率，使得每小时黄金产量增加'},
    50601: {"tree": 1, "tier": 6, "threshold": 16000, "attr": 1321, "value": 1.0, "power": 1000, "name": '采集术', "desc": '对采集资源的农民进行统一培训，采用流程化管理以提高采集效率，使得采集速度增加'},
    50602: {"tree": 1, "tier": 6, "threshold": 16000, "attr": 1322, "value": 0.2, "power": 1000, "name": '轮采', "desc": '使用轮流采集的方式，提高采集效率，使得资源采集量增加'},
    50701: {"tree": 1, "tier": 7, "threshold": 19000, "attr": 1062, "value": 0.1, "power": 1000, "name": '灌溉术', "desc": '为城市招募更多的粮食专家，他们能将先进的灌溉技术传授给城市周围的农民，使得大地图食物资源点的产量增加'},
    50702: {"tree": 1, "tier": 7, "threshold": 19000, "attr": 1063, "value": 0.1, "power": 1000, "name": '扦插术', "desc": '为城市招募更多的林业专家，他们能将先进的扦插技术传授给城市周围的农民，使得大地图木材资源点的产量增加'},
    50801: {"tree": 1, "tier": 8, "threshold": 22000, "attr": 11000018, "value": 0.2, "power": 1000, "name": '独行精兵', "desc": ''},
    50802: {"tree": 1, "tier": 8, "threshold": 22000, "attr": 11000019, "value": 0.2, "power": 1000, "name": '强军合围', "desc": ''},
    50901: {"tree": 1, "tier": 9, "threshold": 25000, "attr": 1064, "value": 0.1, "power": 1000, "name": '勘探术', "desc": '为城市招募更多的地质专家，他们能将先进的勘探技术传授给城市周围的采石工，使得大地图石头资源点的产量增加'},
    50902: {"tree": 1, "tier": 9, "threshold": 25000, "attr": 1065, "value": 0.1, "power": 1000, "name": '提炼术', "desc": '为城市招募更多的炼金术师，他们能将先进的黄金提炼技术传授给城市周围的淘金工，使得大地图黄金资源点的产量增加'},
    51001: {"tree": 1, "tier": 10, "threshold": 28000, "attr": 3307, "value": 15.0, "power": 1000, "name": '寻访恢复', "desc": '提升寻访技巧，在寻访途中亦能劳逸结合，自我修整。使得每小时恢复的人气值增加'},
    51002: {"tree": 1, "tier": 10, "threshold": 28000, "attr": 1072, "value": 0.05, "power": 1000, "name": '工具研发', "desc": '全力研发新型生产工具，提高资源生产效率，使得所有资源的产量增加'},
    60101: {"tree": 2, "tier": 1, "threshold": 1000, "attr": 3000, "value": 0.1, "power": 1000, "name": '野外集训', "desc": '增设野外集训的项目，让士兵能更快的掌握实战技巧，使得士兵训练速度增加'},
    60102: {"tree": 2, "tier": 1, "threshold": 1000, "attr": 3012, "value": 1000.0, "power": 1000, "name": '空间管理', "desc": '学习空间管理知识，有效利用兵营的每一处空间，使得士兵训练数量增加'},
    60201: {"tree": 2, "tier": 2, "threshold": 3000, "attr": 3100, "value": 0.2, "power": 1000, "name": '战时急救', "desc": '通过战役演练，士兵们不仅磨炼了战斗技巧，同时提升了自我防护意识，习得各种快速救助的技巧。使得伤兵治疗速度增加'},
    60202: {"tree": 2, "tier": 2, "threshold": 3000, "attr": 3102, "value": None, "power": 1000, "name": '军医所', "desc": '通过战役演练意识到医护工作对于战争的必要性，将战略资源更多的倾斜到医馆建设上。使得伤兵上限增加'},
    60301: {"tree": 2, "tier": 3, "threshold": 6000, "attr": 1324, "value": 30.0, "power": 1000, "name": '英雄理财', "desc": '对已招募的英雄进行理财培训，以提升其金钱管理意识，拥有的每一个英雄会使得每小时铜币产量增加'},
    60302: {"tree": 2, "tier": 3, "threshold": 6000, "attr": 1325, "value": 30.0, "power": 1000, "name": '内政理财', "desc": '对已招募的内政官进行理财培训，以提升其金钱管理意识，拥有的每一个内政官会使得每小时铜币产量增加'},
    60401: {"tree": 2, "tier": 4, "threshold": 10000, "attr": 21200, "value": 0.1, "power": 1000, "name": '背水一战', "desc": '让士兵经常处于绝境中，为求出路而决一死战，提升士兵对战意志力。如城池不处于免战状态，则士兵攻击增加'},
    60402: {"tree": 2, "tier": 4, "threshold": 10000, "attr": 21230, "value": 0.1, "power": 1000, "name": '战时守备', "desc": '让士兵经常处于绝境中，为求生而自寻出路，提升了士兵在战场上的自我保护能力。如城池不处于免战状态，则士兵防御增加'},
    60501: {"tree": 2, "tier": 5, "threshold": 13000, "attr": 1327, "value": 0.25, "power": 1000, "name": '深水捕捞', "desc": '钻研深水捕鱼方法，将鱼群按一定方向驱赶集中后，用曳网等渔具捕获，使得海边捕鱼获得的积分增加'},
    60502: {"tree": 2, "tier": 5, "threshold": 13000, "attr": 1326, "value": 5.0, "power": 1000, "name": '渔网编织', "desc": '用装有多把梳齿的梭子将经纱成圈，而后连接成网，运用此法在同等原料下可以编织更多渔网，尤其适用于海洋作业，使得海边捕鱼时的渔网增加'},
    60601: {"tree": 2, "tier": 6, "threshold": 16000, "attr": 20200, "value": 0.1, "power": 1000, "name": '独立作战', "desc": '提升士兵独立作战时的攻击能力，当玩家以单人形式参与战斗时，则士兵攻击增加'},
    60602: {"tree": 2, "tier": 6, "threshold": 16000, "attr": 20400, "value": 0.1, "power": 1000, "name": '合击', "desc": '提升士兵组队作战时的攻击能力，当玩家以组队形式参与战斗时，则士兵攻击增加'},
    60701: {"tree": 2, "tier": 7, "threshold": 19000, "attr": 4009, "value": 0.1, "power": 1000, "name": '城墙修复', "desc": '针对被战火毁坏的城墙，进行抢救性的修复，使得自己城池的耐久恢复速度增加'},
    60702: {"tree": 2, "tier": 7, "threshold": 19000, "attr": 19000, "value": 0.1, "power": 1000, "name": '攻城祷告', "desc": '攻城前进行祷告，激励士兵破城的决心。使得在拆除建筑耐久时，对城防伤害增加'},
    60801: {"tree": 2, "tier": 8, "threshold": 22000, "attr": 3106, "value": 0.003, "power": 1000, "name": '练兵技巧', "desc": '钻研练兵技巧，使得训练的场地越大，士兵操练越能获得更好的效果。拥有的每一块领地会增加士兵训练速度'},
    60802: {"tree": 2, "tier": 8, "threshold": 22000, "attr": 3107, "value": 50.0, "power": 1000, "name": '征兵', "desc": '提升征兵技术，使得训练场地越大，能同时受训成功的士兵越多，拥有的每一块领地会增加士兵训练数量'},
    60901: {"tree": 2, "tier": 9, "threshold": 25000, "attr": 20230, "value": 0.1, "power": 1000, "name": '独立防护', "desc": '提升士兵独立作战时的防御能力，当玩家以单人形式参与战斗时，则士兵防御增加'},
    60902: {"tree": 2, "tier": 9, "threshold": 25000, "attr": 20430, "value": 0.1, "power": 1000, "name": '联防', "desc": '提升士兵组队作战时的防御能力，当玩家以组队形式参与战斗时，则士兵防御增加'},
    61001: {"tree": 2, "tier": 10, "threshold": 28000, "attr": 20000, "value": 0.1, "power": 1000, "name": '力量训练', "desc": '士兵们深知进攻是最好的防守，从而在进行身体锻炼时专注于提升肢体的力量，使得士兵攻击增加'},
    61002: {"tree": 2, "tier": 10, "threshold": 28000, "attr": 1257, "value": 0.1, "power": 1000, "name": '狂欢派对', "desc": '每月增设狂欢派对，提升村民的生活品质，使其能更加快乐的工作，从而提升效率，使得居民房舍的铜币产量增加'},
}


def lord_skill_node(skill_id: int) -> dict | None:
    return LORD_SKILL_NODES.get(int(skill_id))


def lord_skill_tier_nodes(tree: int, tier: int) -> list[int]:
    """某树某层的全部候选节点（通常 2 个：a/b）。"""
    return sorted(
        sid for sid, n in LORD_SKILL_NODES.items() if n["tree"] == int(tree) and n["tier"] == int(tier)
    )
