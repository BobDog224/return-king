# -*- coding: utf-8 -*-
"""Round 73/75（F3/G5）：战报详情“详情对比”协议 —— 846→847 + BattleReportDetailNtf(1471)；
新消息 2782→2783 同步。数据取自战报邮件（type=3）模拟战斗统计。

Round 75：1471 必须先于 847/2783 推送（客户端先处理 Ntf 累加 m_CurIndexPackage 再校验
totalPartNum）；英雄 heroInfo 为 mainHero(14 孙武) + heros([18 曹操, 16 腓力四世])，
不含重复的 mainHero。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import game_logic  # noqa: E402
import player_data  # noqa: E402
import proto  # noqa: E402
from test_protocol import make_frame  # noqa: E402


def _as_list(v):
    if v is None:
        return []
    if isinstance(v, (bytes, bytearray)):
        return [bytes(v)]
    return list(v)


def _packed_ints(v):
    v = _as_list(v)
    if not v:
        return []
    raw = v[0]
    out = []
    pos = 0
    while pos < len(raw):
        val, pos = proto.read_varint(raw, pos)
        out.append(val)
    return out


class BattleReportDetailTests(unittest.TestCase):
    def _login(self):
        store = player_data.PlayerStore(tempfile.mkdtemp(prefix="cfdg-brd-"))
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return state

    def test_detail_846_returns_847_and_1471(self):
        state = self._login()
        key = proto.vint(1, 1) + proto.vint(3, 1) + proto.boolean(4, False)
        replies = game_logic.handle_message(state, make_frame(846, 2, proto.message(1, key)))
        # Round 75：先推 1471，再回 847（否则客户端 reply error curIndex 0/total 1）
        self.assertEqual([r.msg_type for r in replies], [1471, 847])
        s2c = proto.as_dict(replies[1].body)
        k = proto.as_dict(proto.first_bytes(s2c, 1) or b"")
        self.assertEqual((proto.first_varint(k, 1), proto.first_varint(k, 3)), (1, 1))
        self.assertEqual(proto.first_varint(s2c, 3), 1)  # totalPartNum
        left = proto.as_dict(proto.first_bytes(s2c, 4) or b"")
        right = proto.as_dict(proto.first_bytes(s2c, 5) or b"")
        # 我方：1500 精锐剑士 → 阵亡 61 / 重伤 56 / 轻伤 57 / 剩余 1326；击杀=敌方阵亡 560
        self.assertEqual(
            (
                proto.first_varint(left, 2),
                proto.first_varint(left, 3),
                proto.first_varint(left, 4),
                proto.first_varint(left, 5),
                proto.first_varint(left, 7),
                proto.first_varint(left, 8),
                proto.first_varint(left, 9),
            ),
            (1500, 560, 61, 56, 57, 1326, 7116277387),
        )
        # 敌方：1600 → 阵亡 560 / 重伤 520 / 轻伤 520 / 剩余 0；击杀=61
        self.assertEqual(
            (
                proto.first_varint(right, 2),
                proto.first_varint(right, 3),
                proto.first_varint(right, 4),
                proto.first_varint(right, 5),
                proto.first_varint(right, 7),
                proto.first_varint(right, 8),
                proto.first_varint(right, 9),
            ),
            (1600, 61, 560, 520, 520, 0, 900001),
        )
        # 1471：key 回显 + subReport{leftSide[], rightSide[]} + hasMore=false
        ntf = proto.as_dict(replies[0].body)
        kn = proto.as_dict(proto.first_bytes(ntf, 1) or b"")
        self.assertEqual((proto.first_varint(kn, 1), proto.first_varint(kn, 3)), (1, 1))
        sub = proto.as_dict(proto.first_bytes(ntf, 2) or b"")
        left_sides = _as_list(sub.get(1))
        right_sides = _as_list(sub.get(2))
        self.assertEqual((len(left_sides), len(right_sides)), (1, 1))
        lside = proto.as_dict(left_sides[0])
        rside = proto.as_dict(right_sides[0])
        self.assertEqual(proto.first_varint(lside, 9), 7116277387)
        self.assertEqual(proto.first_varint(rside, 9), 900001)
        lr = proto.as_dict(proto.first_bytes(lside, 1) or b"")
        self.assertEqual(
            (
                proto.first_varint(lr, 1),
                proto.first_varint(lr, 2),
                proto.first_varint(lr, 3),
                proto.first_varint(lr, 4),
                proto.first_varint(lr, 8),
            ),
            (101001003, 1500, 560, 61, 1326),
        )
        self.assertFalse(bool(proto.first_varint(ntf, 4, 0)))  # hasMore
        # Round 75：heroInfo = mainHero(14) + heros([18, 16])，三英雄互不重复。
        # 每个条目 = {1: HeroForBattleReport(hero), 3: HeroStatistic4Report(stat)}，
        # 客户端按“mainHero + heros 前两项”渲染 3 格。
        hinfo = proto.as_dict(proto.first_bytes(lside, 3) or b"")
        main_entry = proto.as_dict(proto.first_bytes(hinfo, 3) or b"")
        main_hero = proto.as_dict(proto.first_bytes(main_entry, 1) or b"")
        sub_heros = [
            proto.as_dict(proto.first_bytes(proto.as_dict(x) or {}, 1) or b"")
            for x in _as_list(hinfo.get(4))
        ]
        self.assertEqual(
            [proto.first_varint(main_hero, 1)] + [proto.first_varint(h, 1) for h in sub_heros],
            [14, 18, 16],
        )
        # Round 79：技能明细——mainHero(HeroForBattle).skillInfos(5) 为真实已学技能
        # （孙武 14：200016/200063）；HeroStatistic4Report.skills(1) 每技能含
        # skillId/triggerCnt/damage（伤害为自建分配：首技能 40%、其余 60%，和=30000）
        s_infos = [proto.as_dict(x) for x in _as_list(main_hero.get(5))]
        self.assertEqual([proto.first_varint(x, 1) for x in s_infos], [200016, 200063])
        self.assertTrue(all(proto.first_varint(x, 2) >= 1 for x in s_infos))  # level>=1
        main_stat = proto.as_dict(proto.first_bytes(main_entry, 3) or b"")
        sk_stats = [proto.as_dict(x) for x in _as_list(main_stat.get(1))]
        self.assertEqual([proto.first_varint(x, 1) for x in sk_stats], [200016, 200063])
        self.assertEqual(
            [proto.first_varint(x, 4) for x in sk_stats], [12000, 18000]
        )  # 自建分配
        self.assertEqual(sum(proto.first_varint(x, 4) for x in sk_stats), 30000)
        self.assertEqual([proto.first_varint(x, 2) for x in sk_stats], [2, 1])  # triggerCnt
        # Round 83：部队加成 buffers(6)（BattleReportSoldierTypeBuffer；自建数值）
        import struct as _struct

        lbuf = proto.as_dict(proto.first_bytes(lside, 6) or b"")
        self.assertEqual(proto.first_varint(lbuf, 1), 101)  # 兵种：剑士
        b_items = [proto.as_dict(x) for x in _as_list(lbuf.get(2))]
        self.assertEqual([proto.first_varint(x, 1) for x in b_items], [1, 2, 3, 4, 5])
        self.assertEqual(
            [_struct.unpack("<d", proto.first_bytes(x, 2))[0] for x in b_items],
            [0.05, 0.02, 0.03, 0.02, 0.05],
        )
        rbuf = proto.as_dict(proto.first_bytes(rside, 6) or b"")
        self.assertEqual(proto.first_varint(rbuf, 1), 102)  # 兵种：枪兵/守军
        r_items = [proto.as_dict(x) for x in _as_list(rbuf.get(2))]
        self.assertEqual(
            [_struct.unpack("<d", proto.first_bytes(x, 2))[0] for x in r_items],
            [0.02, 0.01, 0.02, 0.01, 0.03],
        )
        # 伤害数组仍按 3 名展示英雄给 3 项（沙盒自建分配）
        self.assertEqual(len(_packed_ints(hinfo.get(5))), 3)
        self.assertEqual(len(_packed_ints(hinfo.get(6))), 3)
        # 敌方无英雄：heroInfo 显式存在但为空 message
        self.assertEqual(proto.first_bytes(rside, 3), b"")
        # 复用 key 的 subReportId=3 也按请求回显
        r2 = game_logic.handle_message(
            state,
            make_frame(846, 3, proto.message(1, proto.vint(1, 1) + proto.vint(3, 3))),
        )
        ntf2 = proto.as_dict(r2[0].body)
        kn2 = proto.as_dict(proto.first_bytes(ntf2, 1) or b"")
        self.assertEqual(proto.first_varint(kn2, 3), 3)

    def test_new_2782_returns_2783_and_1471(self):
        state = self._login()
        key = proto.vint(1, 1) + proto.vint(3, 1) + proto.boolean(4, False)
        body = (
            proto.message(1, key)
            + proto.vint(2, 0)  # nowPullMaxPartCntId
            + proto.vint(3, 10)  # maxPullSPCnt
        )
        replies = game_logic.handle_message(state, make_frame(2782, 2, body))
        self.assertEqual([r.msg_type for r in replies], [1471, 2783])
        s2c = proto.as_dict(replies[1].body)
        self.assertEqual(proto.first_varint(s2c, 2), 1)  # totalPartNum
        self.assertEqual(proto.first_varint(s2c, 3), 1)  # nowPullPartNum
        left = proto.as_dict(proto.first_bytes(s2c, 4) or b"")
        self.assertEqual(
            (proto.first_varint(left, 2), proto.first_varint(left, 4), proto.first_varint(left, 8)),
            (1500, 61, 1326),
        )


if __name__ == "__main__":
    unittest.main()
