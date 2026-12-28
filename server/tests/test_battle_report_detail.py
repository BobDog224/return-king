# -*- coding: utf-8 -*-
"""Round 73（F3/G5）：战报详情“详情对比”协议 —— 846→847 + BattleReportDetailNtf(1471)；
新消息 2782→2783 同步。数据取自战报邮件（type=3）模拟战斗统计。"""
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
        self.assertEqual([r.msg_type for r in replies], [847, 1471])
        s2c = proto.as_dict(replies[0].body)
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
        ntf = proto.as_dict(replies[1].body)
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
        # 复用 key 的 subReportId=3 也按请求回显
        r2 = game_logic.handle_message(
            state,
            make_frame(846, 3, proto.message(1, proto.vint(1, 1) + proto.vint(3, 3))),
        )
        ntf2 = proto.as_dict(r2[1].body)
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
        self.assertEqual([r.msg_type for r in replies], [2783, 1471])
        s2c = proto.as_dict(replies[0].body)
        self.assertEqual(proto.first_varint(s2c, 2), 1)  # totalPartNum
        self.assertEqual(proto.first_varint(s2c, 3), 1)  # nowPullPartNum
        left = proto.as_dict(proto.first_bytes(s2c, 4) or b"")
        self.assertEqual(
            (proto.first_varint(left, 2), proto.first_varint(left, 4), proto.first_varint(left, 8)),
            (1500, 61, 1326),
        )


if __name__ == "__main__":
    unittest.main()
