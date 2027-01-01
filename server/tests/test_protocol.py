"""Unit tests for the wire layer, message builders and game dispatcher."""

from __future__ import annotations

import copy
import json
import os
import logging
import struct
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_DIR = os.path.dirname(HERE)
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

import game_logic  # noqa: E402
import game_protocol  # noqa: E402
import equip_arms  # noqa: E402
import equip_curve  # noqa: E402
import equip_forge  # noqa: E402
import equip_stone  # noqa: E402
import gcloud  # noqa: E402
import hero_recruit  # noqa: E402
import hero_talent  # noqa: E402
import player_data  # noqa: E402
import proto  # noqa: E402
import wish_recruit  # noqa: E402

# The dispatcher logs generic fallbacks at WARNING/INFO; keep test output clean.
logging.getLogger("cfdg.logic").setLevel(logging.CRITICAL + 1)


def make_syn_union(openid: str, *, key_mode: int = 2, enc: int = 3) -> bytes:
    ident = b"\x00\x00\x03" + struct.pack(">I", len(openid) + 1) + openid.encode() + b"\x00" + b"\x00" * 8
    return bytes([key_mode, enc]) + struct.pack(">II", 10000, 101) + ident + b"\x00\x00"


def make_frame(msg_type: int, seq: int, body: bytes = b"") -> game_protocol.GameFrame:
    raw = game_protocol.encode_game_frame(msg_type, seq, body, client_ts=1_700_000_000_000)
    return game_protocol.decode_game_frame(raw)


class ProtoTests(unittest.TestCase):
    def test_varint_roundtrip(self):
        for value in (0, 1, 127, 128, 300, 7116277387, (1 << 63) - 1):
            self.assertEqual(proto.read_varint(proto.varint(value), 0)[0], value)

    def test_message_roundtrip(self):
        raw = proto.vint(1, 7) + proto.string(2, "he") + proto.message(3, proto.vint(4, 9))
        d = proto.as_dict(raw)
        self.assertEqual(proto.first_varint(d, 1), 7)
        self.assertEqual(proto.first_bytes(d, 2), b"he")
        self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(d, 3)), 4), 9)

    def test_game_frame_roundtrip(self):
        raw = game_protocol.encode_game_frame(109, 5, b"\x08\x01", client_ts=123456, server_ts=999)
        frame = game_protocol.decode_game_frame(raw)
        self.assertEqual(frame.header_type, 109)
        self.assertEqual(frame.seq_id, 5)
        self.assertEqual(frame.client_ts, 123456)
        self.assertEqual(frame.body, b"\x08\x01")
        self.assertEqual(proto.first_varint(frame.raw_header, 6), 999)


class Tsf4gTests(unittest.TestCase):
    def test_padding_lengths(self):
        for n in range(1, 80):
            pad = gcloud.pad_len(n)
            total = n + pad
            self.assertEqual(total % 16, 0)
            self.assertGreaterEqual(pad, 6)
            self.assertLessEqual(pad, 21)

    def test_encrypt_decrypt_roundtrip(self):
        key = bytes(range(16))
        for n in list(range(1, 70)) + [96, 100, 186, 595]:
            plain = bytes((i * 7 + 3) & 0xFF for i in range(n))
            cipher = gcloud.encrypt(key, plain, filler=b"\x5a")
            self.assertEqual(len(cipher) % 16, 0)
            self.assertEqual(gcloud.decrypt(key, cipher), plain)

    def test_padding_marker_required(self):
        key = bytes(range(16))
        cipher = gcloud.encrypt(key, b"hello world!!", filler=b"\x00")
        bad = cipher[:-1] + bytes([cipher[-1] ^ 1])
        with self.assertRaises(gcloud.GcpError):
            gcloud.decrypt(key, bad)


class GcloudFrameTests(unittest.TestCase):
    def test_syn_ack_and_data(self):
        openid = "cfdg_unit_test_account"
        union = make_syn_union(openid)
        syn_wire = gcloud.encode(gcloud.Header(11, 12, gcloud.CMD_SYN, 0, 1), union, b"")
        frame = gcloud.decode(syn_wire)
        self.assertIsNotNone(frame)
        syn = gcloud.parse_syn(frame)
        self.assertEqual(syn.key_mode, 2)
        self.assertEqual(syn.enc_method, 3)
        self.assertEqual(syn.service_id, 10000)
        self.assertEqual(syn.client_type, 101)
        self.assertEqual(syn.ident.as_text(), openid)

        session = gcloud.LegacySession(frame, syn, key=bytes(range(16)))
        ack = gcloud.decode(session.ack())
        self.assertEqual(ack.header.cmd, gcloud.CMD_ACK)
        self.assertEqual(ack.head_union[0], 2)
        self.assertEqual(ack.head_union[1], 16)
        self.assertEqual(ack.head_union[2:18], bytes(range(16)))

        payload = b"\x00\x0b\x08\x64\x10\x01"
        data = gcloud.decode(session.data(payload))
        self.assertEqual(data.header.cmd, gcloud.CMD_DATA)
        self.assertEqual(data.body, payload)

        incoming = gcloud.encrypt(bytes(range(16)), struct.pack(">I", 9) + payload)
        self.assertEqual(session.open(incoming), struct.pack(">I", 9) + payload)
        self.assertEqual(gcloud.ready_body(11), bytes(4 + 16 + 8 + 1 + 4 + 32))


class MessageBuilderTests(unittest.TestCase):
    def test_login_response_fields(self):
        body = game_protocol.build_login_response(uid=7116277387)
        d = proto.as_dict(body)
        self.assertEqual(proto.first_varint(d, 3), 1)  # zoneId
        self.assertEqual(proto.first_varint(d, 8), 7116277387)  # uid
        self.assertEqual(len(d[22]), 10)  # stateCityBornInfo
        story = proto.as_dict(proto.first_bytes(d, 23))
        self.assertEqual(proto.first_varint(story, 1), 1004)  # storyId
        self.assertEqual(proto.first_varint(story, 3), 1)  # excelVitualZoneId
        first_state = proto.as_dict(d[22][0])
        self.assertEqual(proto.first_varint(first_state, 1), 1)
        self.assertEqual(proto.first_varint(first_state, 2), 1)  # SCBS_Recommend

    def test_root_attr_fields(self):
        body = game_protocol.build_root_attr_ntf(uid=7116277387)
        root = proto.as_dict(proto.first_bytes(proto.as_dict(body), 1))
        user = proto.as_dict(proto.first_bytes(root, 1))
        self.assertEqual(proto.first_varint(user, 1), 7116277387)
        world = proto.as_dict(proto.first_bytes(user, 6))
        self.assertEqual(proto.first_varint(world, 21), 1)  # province
        self.assertEqual(proto.first_varint(world, 23), 1)  # bornProvince
        newbie = proto.as_dict(proto.first_bytes(user, 38))
        self.assertTrue(proto.first_varint(newbie, 3))  # newbieOver
        self.assertTrue(proto.first_varint(newbie, 4))  # skipNewbie
        unlock = proto.as_dict(proto.first_bytes(user, 37))
        entry = proto.as_dict(unlock[5][0])
        self.assertEqual(proto.first_bytes(entry, 1), b"SplashVideoExpireTime")

    def test_dir_response(self):
        body = game_protocol.build_dir_server_list_response(openid="cfdg_x")
        d = proto.as_dict(body)
        svr = proto.as_dict(proto.first_bytes(d, 1))
        self.assertEqual(proto.first_bytes(svr, 1), b"1")
        self.assertEqual(proto.first_bytes(svr, 4), b"12101")
        acc = proto.as_dict(proto.first_bytes(d, 2))
        self.assertEqual(proto.first_bytes(acc, 1), b"cfdg_x")


class DispatcherTests(unittest.TestCase):
    def setUp(self):
        self.state = game_logic.PeerState()

    def test_heartbeat(self):
        replies = game_logic.handle_message(self.state, make_frame(183, 4))
        self.assertEqual([(r.msg_type, r.body, r.ntf) for r in replies], [(184, b"", False)])

    def test_heartbeat_resends_marquee_periodically_after_login(self):
        """Round 96（F5 排查）：登录后心跳每 45 秒追加 MarqueeNtf(551)；未登录/冷却内不追加。"""
        import tempfile
        import time as _time

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            # 刚登录：冷却内只回 184
            replies = game_logic.handle_message(state, make_frame(183, 2))
            self.assertEqual([r.msg_type for r in replies], [184])
            # 模拟 46 秒后：追加 551（ntf）
            state.extras["last_marquee_sec"] = int(_time.time()) - 46
            replies = game_logic.handle_message(state, make_frame(183, 3))
            self.assertEqual([r.msg_type for r in replies], [184, 551])
            self.assertFalse(replies[0].ntf)
            self.assertTrue(replies[1].ntf)
            self.assertEqual(replies[1].note, "MarqueeNtf(periodic GM marquee)")
            msg = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1) or b"")
            self.assertEqual(proto.first_varint(msg, 1), 1)  # MT_GM
            # 未登录状态的心跳不追加
            anon = game_logic.PeerState(store=store)
            anon.extras["last_marquee_sec"] = int(_time.time()) - 999
            replies = game_logic.handle_message(anon, make_frame(183, 4))
            self.assertEqual([r.msg_type for r in replies], [184])

    def test_login_emits_rootattr_then_login(self):
        body = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
        replies = game_logic.handle_message(self.state, make_frame(108, 1, body))
        # Round 95（F5）：登录在 682 后追加 MarqueeNtf(551，GM 跑马灯 simpleText)
        self.assertEqual([r.msg_type for r in replies], [552, 682, 551, 109, 182, 1379])
        self.assertTrue(replies[0].ntf)
        # Round 64（D7）：登录附带 ActivityConfigureUpdateNtf(1379) 内联热更
        # story-1004 HeroRecruitGeneralPool_replace.pbin（201/202/203 赛季卡池行）。
        self.assertTrue(replies[5].ntf)
        hotfix = proto.as_dict(replies[5].body)
        cfg = proto.as_dict(proto.first_bytes(hotfix, 1) or b"")
        self.assertEqual(proto.first_bytes(cfg, 1), b"HeroRecruitGeneralPool_replace.pbin")
        self.assertEqual(len(proto.first_bytes(cfg, 2) or b""), 32)  # md5 hex
        self.assertGreater(len(proto.first_bytes(cfg, 3) or b""), 1000)  # lz4 content
        # Round 66：同一 1379 内追加 RecruitPoolPackageConfig_replace.pbin
        # （10201-10203 totalSelectCnt 3→1，使选池弹窗确定按钮可用）。
        cfgs = hotfix.get(1, [])
        self.assertEqual(len(cfgs), 2)
        cfg2 = proto.as_dict(cfgs[1])
        self.assertEqual(proto.first_bytes(cfg2, 1), b"RecruitPoolPackageConfig_replace.pbin")
        self.assertEqual(len(proto.first_bytes(cfg2, 2) or b""), 32)
        self.assertGreater(len(proto.first_bytes(cfg2, 3) or b""), 1000)
        # Round 57（D8 根因）：登录在 552 之后、109 之前下发 MilestoneNtf(682)，
        # 客户端 PlayerBaseInfoMgr 用它初始化 mgr.playerBaseInfo.milestoneInfo。
        self.assertEqual(replies[1].msg_type, 682)
        self.assertTrue(replies[1].ntf)
        self.assertEqual(replies[2].msg_type, 551)  # Round 95：MarqueeNtf（GM 跑马灯）
        self.assertTrue(replies[2].ntf)
        self.assertFalse(replies[3].ntf)  # 109 Login
        self.assertTrue(replies[4].ntf)  # SyncMailListNtf
        self.assertTrue(self.state.logged_in)
        self.assertEqual(self.state.uid, 7116277387)

    def test_born_state_flow(self):
        replies = game_logic.handle_message(self.state, make_frame(1279, 7, b"\x08\x00"))
        self.assertEqual(replies[0].msg_type, 1280)
        items = [proto.as_dict(x) for x in proto.as_dict(replies[0].body)[1]]
        self.assertEqual(len(items), 10)
        self.assertEqual(proto.first_varint(items[0], 2), 1)
        replies = game_logic.handle_message(self.state, make_frame(1293, 8, b"\x08\x01\x10\x01\x18\x00"))
        self.assertEqual(replies[0].msg_type, 1294)
        d = proto.as_dict(replies[0].body)
        self.assertEqual(proto.first_varint(d, 1), 1)
        self.assertEqual(self.state.born_state_id, 1)
        self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(d, 2)), 1), 1)

    def test_chat_and_whitelist(self):
        group = proto.message(1, proto.vint(1, 3))
        replies = game_logic.handle_message(self.state, make_frame(303, 2, group))
        self.assertEqual(replies[0].msg_type, 304)
        self.assertEqual(replies[0].body, group)
        replies = game_logic.handle_message(self.state, make_frame(291, 3, group + proto.vint(2, 20)))
        self.assertEqual(replies[0].msg_type, 292)
        self.assertEqual(replies[0].body, group)

        body = proto.string(1, "cfdg_x")
        replies = game_logic.handle_message(self.state, make_frame(1616, 4, body))
        d = proto.as_dict(replies[0].body)
        self.assertEqual(proto.first_bytes(d, 1), b"cfdg_x")
        self.assertTrue(proto.first_varint(d, 2))

    def test_generic_fallback(self):
        replies = game_logic.handle_message(self.state, make_frame(996, 9, b"\x08\x56"))
        self.assertEqual(replies[0].msg_type, 997)
        self.assertEqual(replies[0].note, "generic-empty")
        self.assertEqual(game_logic.handle_message(self.state, make_frame(99999, 1)), [])

    def test_city_upgrade_dispatch(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.state.store = player_data.PlayerStore(tmp)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(self.state, make_frame(108, 1, login))
            before = int(self.state.player.resources["3"]["stock"])
            replies = game_logic.handle_message(
                self.state, make_frame(141, 2, proto.vint(1, 1) + proto.vint(2, 1) + proto.vint(3, 18))
            )
            self.assertEqual([r.msg_type for r in replies], [142, 552])
            self.assertEqual(replies[0].error_code, 0)
            self.assertTrue(replies[1].ntf)
            self.assertEqual(self.state.player.buildings[0]["level"], 11)
            self.assertEqual(int(self.state.player.resources["3"]["stock"]), before - 300000)
            # "立即升级" cost 18 帝国币 (CoinType CT_Silver=15) is deducted from the
            # near-infinite sandbox balance.
            self.assertEqual(
                int(self.state.player.coins["15"]), player_data.NEAR_INFINITE_COIN - 18
            )
            root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1))
            ua = proto.as_dict(proto.first_bytes(root, 1))
            city = proto.as_dict(proto.first_bytes(ua, 5))
            first_building = proto.as_dict(city[2][0])
            self.assertEqual(proto.first_varint(first_building, 3), 11)


class EconomyTests(unittest.TestCase):
    def test_upgrade_and_insufficient_resources(self):
        p = player_data.Player(uid=1, openid="x")
        self.assertEqual(p.buildings[0]["level"], 10)
        ok, err, cost = player_data.upgrade_building(p, 1)
        self.assertTrue(ok, err)
        self.assertEqual(cost, {1: 300000, 3: 300000, 4: 300000})
        self.assertEqual(p.buildings[0]["level"], 11)
        self.assertEqual(p.castle_level, 11)
        self.assertEqual(p.territory_power, 2525)
        self.assertEqual(int(p.resources["1"]["stock"]), 1_200_000)
        # Unknown building id is rejected.
        ok, err, _ = player_data.upgrade_building(p, 999)
        self.assertFalse(ok)
        self.assertEqual(err, "BUILDING_NOT_FOUND")
        # Insufficient resources are rejected without changing level.
        p.resources["3"]["stock"] = 1.0
        ok, err, _ = player_data.upgrade_building(p, 2)
        self.assertFalse(ok)
        self.assertEqual(err, "RESOURCE_NOT_ENOUGH")
        self.assertEqual(p.buildings[1]["level"], 10)

    def test_create_building(self):
        p = player_data.Player(uid=1, openid="x")
        before = len(p.buildings)
        ok, err, new_id, cost = player_data.create_building(
            p, 202, {"x": 5.0, "y": 0.0, "z": -6.0}
        )
        self.assertTrue(ok, err)
        self.assertEqual(new_id, before + 1)
        self.assertEqual(len(p.buildings), before + 1)
        self.assertEqual(p.buildings[-1]["type"], 202)
        self.assertEqual(p.buildings[-1]["level"], 1)
        self.assertEqual(p.buildings[-1]["x"], 5.0)
        self.assertIn(1, cost)

    def test_resource_settlement_and_cap(self):
        p = player_data.Player(uid=1, openid="x")
        # Leave headroom below the Lv10 warehouse cap (180万, config buff 1252).
        p.resources["1"]["stock"] = 1_000_000.0
        self.assertEqual(player_data.resource_cap(p), 1_800_000)
        start = p.last_settle_ms
        # 结算目标时刻固定在“当天”，避免临近午夜运行时因跨天触发 daily reset 而跳过结算
        p.daily_reset_date = time.strftime("%Y-%m-%d", time.localtime((start + 3_600_000) / 1000))
        changed = player_data.settle_resources(p, start + 3_600_000)
        self.assertTrue(changed)
        # 360 * 20 = 7200 per hour.
        self.assertEqual(int(p.resources["1"]["stock"]), 1_007_200)
        # Far in the future the stock is clamped by the warehouse cap.
        player_data.settle_resources(p, p.last_settle_ms + 10_000 * 3_600_000)
        self.assertLessEqual(p.resources["1"]["stock"], player_data.resource_cap(p))

    def test_prosperity_and_town_center_costs(self):
        p = player_data.Player(uid=1, openid="x")
        prosperity = player_data.building_prosperity_total(p)
        self.assertGreater(prosperity, 0)
        # Prosperity is delivered as powerInfo.modulePower[GMI_CityBuildingManager=1003].
        ua = proto.as_dict(player_data.build_user_attr(p))
        power = proto.as_dict(proto.first_bytes(ua, 33))
        modules = [(proto.first_varint(m, 1), proto.first_varint(m, 2)) for m in [proto.as_dict(x) for x in power.get(2, [])]]
        self.assertIn((1003, prosperity), modules)
        # Costs/times come from the decrypted CityBuildingLevelUpConfData with the
        # story-1004 _merge override applied (server/building_levelup.json):
        # TC target Lv13 = 670,000 x3 / 60,743 s (base table said 760,000 / 102,792).
        self.assertGreater(len(player_data.BUILDING_LEVELUP), 400)
        tc = next(b for b in p.buildings if int(b["id"]) == 1)
        tc["level"] = 12
        self.assertEqual(player_data.upgrade_cost(tc), {1: 670000, 3: 670000, 4: 670000})
        self.assertEqual(player_data.upgrade_duration_sec(tc), 60743)
        # 磨坊(203) Lv10->11: 9,000 each, 1,573 s (merge override; base table said 2,820 s).
        mill = next(b for b in p.buildings if int(b["id"]) == 4)
        self.assertEqual(player_data.upgrade_cost(mill), {1: 9000, 3: 9000, 4: 9000})
        self.assertEqual(player_data.upgrade_duration_sec(mill), 1573)
        # 伐木场(204) Lv10->11: 5,340 wood + 10,800 stone/gold, 1,573 s.
        lumber = next(b for b in p.buildings if int(b["id"]) == 5)
        self.assertEqual(player_data.upgrade_cost(lumber), {1: 5340, 3: 10800, 4: 10800})
        self.assertEqual(player_data.upgrade_duration_sec(lumber), 1573)
        # 繁荣度 gate from merged needBuildingPower: TC Lv16 needs 220,000 (the
        # in-game TC panel shows 118,050/220,000; base table said 160,000).
        self.assertEqual(player_data.BUILDING_LEVELUP["201:16"]["need_building_power"], 220000)
        tc["level"] = 15
        p.buildings = [tc]
        ok, err, _ = player_data.upgrade_building(p, 1)
        self.assertFalse(ok)
        self.assertEqual(err, "BUILDING_POWER_NOT_ENOUGH")
        # Warehouse cap milestones from the client panel: 250万 @Lv12, 300万 @Lv13, 400万 @Lv14.
        p.buildings = [tc]
        tc["level"] = 12
        self.assertEqual(player_data.resource_cap(p), 2_500_000)
        tc["level"] = 13
        self.assertEqual(player_data.resource_cap(p), 3_000_000)
        tc["level"] = 14
        self.assertEqual(player_data.resource_cap(p), 4_000_000)
        # Config buff 1252 (WAREHOUSE_LIMIT): Lv15=600万, Lv16=700万.
        tc["level"] = 15
        self.assertEqual(player_data.resource_cap(p), 6_000_000)
        tc["level"] = 16
        self.assertEqual(player_data.resource_cap(p), 7_000_000)
        self.assertEqual(player_data.building_buff_values(201, 15)[1252], 6_000_000.0)

    def test_hero_info_and_preset_team(self):
        p = player_data.Player(uid=1, openid="x")
        ua = proto.as_dict(player_data.build_user_attr(p))
        hero_info = proto.as_dict(proto.first_bytes(ua, 25))
        hero_rows = [proto.as_dict(x) for x in hero_info.get(1, [])]
        # Starter heroes use real HeroConfig ids from HeroFactionRecommend.
        self.assertEqual([proto.first_varint(h, 1) for h in hero_rows], [14, 18, 16, 4])
        self.assertEqual(proto.first_varint(hero_rows[0], 4), 20)  # level
        self.assertEqual(proto.first_varint(hero_rows[0], 16), 5)  # starLevel
        sa = proto.as_dict(player_data.build_scene_user_attr(p))
        self.assertEqual(len(sa.get(10, [])), 4)  # sceneUserAttr.heroData
        team = proto.as_dict(proto.first_bytes(sa, 15))
        # Round 49：teamCnt=实际非空队伍数（空队不下发，官方 552_003 为 teamCnt=1）
        self.assertEqual(proto.first_varint(team, 1), 1)  # teamCnt
        self.assertEqual(len(team.get(2, [])), 1)
        unit = proto.as_dict(team[2][0])
        self.assertEqual(proto.first_varint(unit, 1), 1)
        self.assertEqual(game_logic._int_list(unit, 5), [14, 18, 16])  # packed heroes
        # Hero slot limit buffer (BUFFER_ID_UNLOCKHEROSLOTLIMIT = 8025) must be
        # sent, otherwise GetPresetTeamHeroLimit() is 0 and every hero card is
        # locked with "upgrade to 全盛时代" even at age 4.
        import struct
        buf = proto.as_dict(proto.first_bytes(ua, 73))
        buffers = {}
        for raw_buf in buf.get(1, []):
            entry = proto.as_dict(raw_buf)
            buffers[proto.first_varint(entry, 1)] = struct.unpack(
                "<d", proto.first_bytes(entry, 2) or b"\x00" * 8
            )[0]
        self.assertEqual(buffers.get(8025), 3.0)
        self.assertEqual(buffers.get(1251), 3.0)

    def test_soldier_roster_and_hero_march_limit(self):
        p = player_data.Player(uid=1, openid="x")
        ua = proto.as_dict(player_data.build_user_attr(p))
        hero_info = proto.as_dict(proto.first_bytes(ua, 25))
        hero_rows = [proto.as_dict(x) for x in hero_info.get(1, [])]
        # marchSoliderLimitUp(10) drives the formation soldier cap (8000 x 3 = 24000).
        self.assertEqual([proto.first_varint(h, 10) for h in hero_rows[:3]], [8000, 8000, 8000])
        # property(19): 武力/守备/谋略/摧城 with positive values + non-zero power.
        import struct
        for h in hero_rows:
            props = [proto.as_dict(prop) for prop in h.get(19, [])]
            self.assertEqual([proto.first_varint(prop, 1) for prop in props], [1, 2, 3, 4])
            for prop in props:
                value = struct.unpack("<f", proto.first_bytes(prop, 2))[0]
                self.assertGreater(value, 0.0)
            self.assertGreater(proto.first_varint(h, 9), 0)  # power
        # userAttr.soldier(27) carries the real SoldierConfData ids.
        soldier_rows = [proto.as_dict(x) for x in ua.get(27, [])]
        ids = [proto.first_varint(s, 1) for s in soldier_rows]
        self.assertEqual(ids, [101001003, 102001001, 103001001, 104001001])
        self.assertEqual([proto.first_varint(s, 2) for s in soldier_rows], [1500, 800, 800, 800])
        # sceneUserAttr.soldierData(3).soldier mirrors the same 4 entries.
        sa = proto.as_dict(player_data.build_scene_user_attr(p))
        sd = proto.as_dict(proto.first_bytes(sa, 3))
        self.assertEqual(len(sd.get(1, [])), 4)
        # Round 51：S2C proto_PresetTeamUnit —— soldierId=field8、soldierNum=field7、
        # autoUseHeroSkill=field9；field6 仅 heroOwnerUid（不应放 soldierId）。
        team = proto.as_dict(proto.first_bytes(sa, 15))
        unit = proto.as_dict(team[2][0])
        self.assertEqual(proto.first_varint(unit, 8), 101001003)
        self.assertEqual(proto.first_varint(unit, 7), 1500)
        self.assertEqual(proto.first_varint(unit, 9), 1)
        self.assertNotIn(6, unit)

    def test_hero_skills(self):
        p = player_data.Player(uid=1, openid="x")
        ua = proto.as_dict(player_data.build_user_attr(p))
        hero_info = proto.as_dict(proto.first_bytes(ua, 25))
        learned = [proto.first_varint(proto.as_dict(x), 1) for x in hero_info.get(13, [])]
        # HeroFactionRecommend skillIds for heroes 14,18,16,4 (2 skills each).
        self.assertEqual(learned, [200016, 200063, 200065, 200008, 200064, 200060, 200020, 200074])
        rows = [proto.as_dict(x) for x in hero_info.get(1, [])]
        first_hero_skills = [proto.first_varint(proto.as_dict(s), 1) for s in rows[0].get(7, [])]
        self.assertEqual(first_hero_skills, [200016, 200063])
        sa = proto.as_dict(player_data.build_scene_user_attr(p))
        scene_heroes = [proto.as_dict(x) for x in sa.get(10, [])]
        self.assertEqual([proto.first_varint(proto.as_dict(s), 1) for s in scene_heroes[0].get(7, [])], [200016, 200063])

    def test_batch_set_preset_team(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            player = state.player
            # Client payload: PresetTeamUnit{1:id=1, 5:heroes[14,18], 6:soldierId=101001003,
            # 7:soldierNum=1500, 8:autoUseHeroSkill=true} + teamType=0（官方字段布局）。
            unit = (
                proto.vint(1, 1)
                + proto.packed_varints(5, [14, 18])
                + proto.vint(6, 101001003)
                + proto.vint(7, 1500)
                + proto.boolean(8, True)
            )
            body = proto.message(1, unit) + proto.vint(2, 0)
            replies = game_logic.handle_message(state, make_frame(1423, 60, body))
            self.assertEqual([r.msg_type for r in replies], [1424, 552])
            team = player.teams[0]
            self.assertEqual(team["id"], 1)
            self.assertEqual(team["name"], "主力部队")  # preserved when client sends no name
            self.assertEqual(team["heroes"], [14, 18])
            self.assertEqual(team["soldier_id"], 101001003)
            self.assertEqual(team["soldier_num"], 1500)
            self.assertTrue(team["auto_use_hero_skill"])
            self.assertEqual(team["hero_owner_uids"], [])  # field6 是 soldierId，不是 owner uid
            # Reloaded from disk and serialized back in sceneUserAttr.presetTeam.
            reloaded = store.get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.teams[0]["soldier_id"], 101001003)
            sa = proto.as_dict(player_data.build_scene_user_attr(reloaded))
            out_team = proto.as_dict(proto.first_bytes(sa, 15))
            out_unit = proto.as_dict(out_team[2][0])
            # Round 49：对齐官方 552_003 字段布局；teamCnt=实际非空队伍数（空队不下发）。
            self.assertEqual(proto.first_varint(out_team, 1), 1)  # teamCnt = 1（只保留非空主队）
            self.assertEqual(len(out_team.get(2, [])), 1)
            # Round 51：sceneUserAttr.presetTeam 用 S2C proto_PresetTeamUnit：
            # 1 id,2 name,5 hero,7 soldierNum,8 soldierId,9 autoUse,10 autoAdd,12 autoReturnHome,14 unAssemble,22 teamType
            self.assertEqual(proto.first_varint(out_unit, 1), 1)  # id
            self.assertEqual(proto.first_bytes(out_unit, 2), "主力部队".encode("utf-8"))  # name
            self.assertEqual(out_unit.get(5), [b"\x0e\x12"])  # hero[]
            self.assertEqual(proto.first_varint(out_unit, 7), 1500)  # soldierNum
            self.assertEqual(proto.first_varint(out_unit, 8), 101001003)  # soldierId（旧档已迁移）
            self.assertEqual(proto.first_varint(out_unit, 9), 1)  # autoUseHeroSkill
            self.assertEqual(proto.first_varint(out_unit, 10), 0)  # autoAddSoldierWhenReturn
            self.assertEqual(proto.first_varint(out_unit, 12), 1)  # autoReturnHome
            self.assertEqual(proto.first_varint(out_unit, 14), 0)  # unAssemble
            self.assertNotIn(6, out_unit)  # heroOwnerUid 正常为空，不混入 soldierId

    def test_build_queue_lifecycle(self):
        p = player_data.Player(uid=1, openid="x")
        self.assertEqual(p.queue_slots, 2)
        ok, err, cost, event = player_data.start_building_upgrade(p, 4, now_ms=1_000_000)
        self.assertTrue(ok, err)
        self.assertEqual(event["queue_id"], 1)
        self.assertEqual(event["target_level"], 11)
        self.assertEqual(cost[1], 9000)  # 磨坊 Lv10 -> 11 costs 9000 each
        self.assertEqual(len(p.build_queue), 1)
        # The same building cannot be queued twice.
        ok, err, _, _ = player_data.start_building_upgrade(p, 4)
        self.assertFalse(ok)
        self.assertEqual(err, "BUILDING_IN_QUEUE")
        # Second slot is usable; the third building hits BUILD_QUEUE_FULL.
        ok, _, _, event2 = player_data.start_building_upgrade(p, 5)
        self.assertTrue(ok)
        ok, err, _, _ = player_data.start_building_upgrade(p, 6)
        self.assertFalse(ok)
        self.assertEqual(err, "BUILD_QUEUE_FULL")
        # Not yet due.
        self.assertEqual(player_data.finish_due_queues(p, 1_000_000 + 1000), [])
        # The mill finishes at its end time; the level becomes the target.
        done = player_data.finish_due_queues(p, event["end_ms"])
        self.assertEqual([e["building_id"] for e in done], [4])
        mill = next(b for b in p.buildings if b["id"] == 4)
        self.assertEqual(mill["level"], 11)
        self.assertEqual(len(p.build_queue), 1)
        # RootAttr carries idle+idle slots once the queue is empty (after both finish).
        player_data.finish_due_queues(p, event2["end_ms"] + 10**9)
        queue = proto.as_dict(proto.first_bytes(proto.as_dict(player_data.build_user_attr(p)), 28))
        # cityQueue also carries 5 CQT_BuildingReady(72) appointment slots;
        # the build-queue slots are the CQT_Building(1) entries.
        slots = [
            s for s in (proto.as_dict(q) for q in queue[1])
            if proto.first_varint(s, 2) == 1
        ]
        # CityQueueState.Idle = 0; every (even idle) slot is CQT_Building = 1.
        self.assertEqual([proto.first_varint(s, 3) for s in slots], [0, 0])
        self.assertEqual([proto.first_varint(s, 2) for s in slots], [1, 1])

    def test_queue_speedup_finish_and_cancel_refund(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # 454 CityEventSpeedUp: start 磨坊 Lv10->11 (1,573s), add 2,000s speed-up.
            r = game_logic.handle_message(state, make_frame(141, 2, proto.vint(1, 4)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            qid = p.build_queue[0]["queue_id"]
            r = game_logic.handle_message(state, make_frame(454, 3, proto.vint(1, qid) + proto.vint(3, 2000)))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(next(b for b in p.buildings if b["id"] == 4)["level"], 11)
            self.assertEqual(p.build_queue, [])
            # 145 CityEventFinish: finish 伐木场 Lv10->11 immediately.
            r = game_logic.handle_message(state, make_frame(141, 4, proto.vint(1, 5)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            qid = p.build_queue[0]["queue_id"]
            r = game_logic.handle_message(state, make_frame(145, 5, proto.vint(1, qid)))
            self.assertEqual([x.msg_type for x in r], [146, 552], [x.note for x in r])
            self.assertEqual(next(b for b in p.buildings if b["id"] == 5)["level"], 11)
            self.assertEqual(p.build_queue, [])
            # 929 cancel busy: refund the full cost; the building stays at its level.
            wood_before = float(p.resources["1"]["stock"])
            stone_before = float(p.resources["3"]["stock"])
            r = game_logic.handle_message(state, make_frame(141, 6, proto.vint(1, 3)))  # 民居 110k wood + 36k stone/gold
            self.assertEqual(r[0].error_code, 0, r[0].note)
            qid = p.build_queue[0]["queue_id"]
            r = game_logic.handle_message(state, make_frame(929, 7, proto.vint(1, qid)))
            self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(p.build_queue, [])
            self.assertEqual(int(p.resources["1"]["stock"]), int(wood_before))
            self.assertEqual(int(p.resources["3"]["stock"]), int(stone_before))
            self.assertEqual(next(b for b in p.buildings if b["id"] == 3)["level"], 10)
            self.assertEqual(p.ready_queue, [])

    def test_soldier_training_queue_and_cancel(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            p.resources["2"]["stock"] = 500_000.0
            # 精锐剑士 101001003 in 剑士营 (building id 7, type 206 Lv10): 100 food and 5 s per soldier.
            body = proto.vint(1, 101001003) + proto.vint(2, 10) + proto.vint(3, 7)
            r = game_logic.handle_message(state, make_frame(155, 2, body))
            self.assertEqual([x.msg_type for x in r], [156, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(int(p.resources["2"]["stock"]), 499_000)  # 10 * 100 food
            self.assertEqual(len(p.soldier_train_queue), 1)
            q = p.soldier_train_queue[0]
            self.assertEqual((q["id"], q["queue_type"], q["building_id"], q["soldier_id"]), (5, 5, 7, 101001003))
            self.assertEqual((q["soldier_num"], q["gather_num"], q["single_ms"]), (10, 0, 5000))
            self.assertEqual(sum(int(s.get("in_city", 0)) for s in p.soldier_counts), 3900)
            # RootAttrNtf: cityQueue busy type 5 + cityEventSoldierTraining(3).
            ua = proto.as_dict(player_data.build_user_attr(p))
            qi = proto.as_dict(proto.first_bytes(ua, 28))
            city = proto.as_dict(proto.first_bytes(ua, 5))
            barracks = next(
                proto.as_dict(b) for b in city.get(2, []) if proto.first_varint(proto.as_dict(b), 1) == 7
            )
            self.assertEqual(proto.first_varint(barracks, 5), 5)  # occupiedQueueId -> training queue 5
            slots = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 5]
            self.assertEqual(len(slots), 1)
            self.assertEqual(proto.first_varint(slots[0], 1), 5)
            self.assertEqual(proto.first_varint(slots[0], 3), 1)  # Busy
            self.assertEqual(proto.first_varint(slots[0], 4), 7)  # occupiedBuildingId
            evs = [proto.as_dict(x) for x in qi.get(3, [])]
            self.assertEqual(len(evs), 1)
            ev = evs[0]
            self.assertEqual(proto.first_varint(ev, 1), 5)
            self.assertEqual(proto.first_varint(ev, 3), 101001003)  # soldierID
            self.assertEqual(proto.first_varint(ev, 4), 10)  # soldierNum
            self.assertEqual(proto.first_varint(ev, 5), 0)  # gatherNum
            self.assertEqual(proto.first_varint(ev, 7), 5000)  # singleCostMillSec
            self.assertEqual(proto.first_varint(ev, 9), 10)  # unTrainedSoldierWhenCancle
            common = proto.as_dict(proto.first_bytes(ev, 2))
            self.assertEqual(proto.first_varint(common, 4), 5)  # queueID
            self.assertEqual(proto.first_varint(common, 5), 7)  # buildingID
            # Training gathers one soldier per 5 s.
            now0 = q["start_ms"]
            prog = player_data.advance_soldier_training(p, now0 + 5000)
            self.assertEqual([(x["trained"], x["gather_num"]) for x in prog], [(1, 1)])
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1501)
            prog = player_data.advance_soldier_training(p, now0 + 50_000)
            self.assertEqual([(x["trained"], x["gather_num"]) for x in prog], [(9, 10)])
            self.assertEqual(p.soldier_train_queue, [])
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1510)
            # Train 4 + 2 more (a second 155 extends the active queue), gather 2,
            # cancel via 929: refund the 4 untrained (400 food).
            body = proto.vint(1, 101001003) + proto.vint(2, 4) + proto.vint(3, 7)
            r = game_logic.handle_message(state, make_frame(155, 3, body))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            body = proto.vint(1, 101001003) + proto.vint(2, 2) + proto.vint(3, 7)
            r = game_logic.handle_message(state, make_frame(155, 8, body))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            q = p.soldier_train_queue[0]
            self.assertEqual((q["soldier_num"], q["cost"]["2"]), (6, 600))
            player_data.advance_soldier_training(p, q["start_ms"] + 10_000)
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1512)
            r = game_logic.handle_message(state, make_frame(929, 4, proto.vint(1, 5)))
            self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(p.soldier_train_queue, [])
            # The type-5 cityQueue slot is still present as Idle (0) and event 3
            # is gone, so the client clears its merged "训练中" UI after cancel.
            ua = proto.as_dict(player_data.build_user_attr(p))
            qi = proto.as_dict(proto.first_bytes(ua, 28))
            t5 = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 5]
            self.assertEqual(len(t5), 1)
            self.assertEqual([proto.first_varint(t5[0], k) for k in (1, 3, 4)], [5, 0, 0])
            self.assertEqual(qi.get(3, []), [])
            # Full-state sync: the repeated list is cleared via
            # cityEventSoldierTraining_is_cleared (4003) before current entries
            # are appended, so the client drops the cancelled "训练中" event.
            self.assertEqual(proto.first_varint(qi, 4003), 1)
            self.assertEqual(proto.first_varint(qi, 4001), 1)  # cityQueue_is_cleared
            self.assertEqual(int(p.resources["2"]["stock"]), 499_000 - 600 + 400)
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1512)
            # Wrong barracks type / over the cantonment limit are rejected.
            bad = proto.vint(1, 101001003) + proto.vint(2, 1) + proto.vint(3, 1)
            r = game_logic.handle_message(state, make_frame(155, 5, bad))
            self.assertEqual(r[0].error_code, 1)
            self.assertEqual(r[0].note, "WRONG_BARRACKS")
            # GatherTrainingSoldier 619 acks with 620 + RootAttrNtf and gathers due soldiers.
            big = proto.vint(1, 101001003) + proto.vint(2, 1) + proto.vint(3, 7)
            r = game_logic.handle_message(state, make_frame(155, 6, big))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            q = p.soldier_train_queue[0]
            q["last_gather_ms"] = q["start_ms"] - 5000  # make one soldier due
            r = game_logic.handle_message(state, make_frame(619, 7, b""))
            self.assertEqual([x.msg_type for x in r], [620, 552], [x.note for x in r])
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1513)
            self.assertEqual(p.soldier_train_queue, [])  # 1/1 gathered -> queue complete

    def test_soldier_training_speedup_and_finish(self):
        """454 speed-up on a training queue, 145 finish, and idempotent ack."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            p.resources["2"]["stock"] = 500_000.0
            # 10 精锐剑士 = 50 s (5 s each), 1000 food.
            body = proto.vint(1, 101001003) + proto.vint(2, 10) + proto.vint(3, 7)
            r = game_logic.handle_message(state, make_frame(155, 2, body))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            q = p.soldier_train_queue[0]
            self.assertEqual((q["id"], q["soldier_num"], q["gather_num"], q["single_ms"]), (5, 10, 0, 5000))
            # 454 {queueID:5, speedUpType:ESUT_ITEM=1, speedUpSec:20} -> 4 soldiers due.
            r = game_logic.handle_message(state, make_frame(454, 3, proto.vint(1, 5) + proto.vint(2, 1) + proto.vint(3, 20)))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(r[0].note, "sped_up-training")
            q = p.soldier_train_queue[0]
            self.assertEqual((q["gather_num"], q["speed_up_ms"]), (4, 20_000))
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1504)
            self.assertEqual(int(p.resources["2"]["stock"]), 499_000)
            # A second 454 for 100 s finishes the remaining 6 soldiers.
            r = game_logic.handle_message(state, make_frame(454, 4, proto.vint(1, 5) + proto.vint(2, 1) + proto.vint(3, 100)))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(p.soldier_train_queue, [])
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1510)
            # CityQueueInfo: type-5 slot Idle + array clear flags for full-state sync.
            ua = proto.as_dict(player_data.build_user_attr(p))
            qi = proto.as_dict(proto.first_bytes(ua, 28))
            t5 = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 5]
            self.assertEqual([proto.first_varint(t5[0], k) for k in (1, 3, 4)], [5, 0, 0])
            self.assertEqual(proto.first_varint(qi, 4003), 1)
            # 145 on an active training queue gathers everything immediately.
            body = proto.vint(1, 101001003) + proto.vint(2, 4) + proto.vint(3, 7)
            r = game_logic.handle_message(state, make_frame(155, 5, body))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            r = game_logic.handle_message(state, make_frame(145, 6, proto.vint(1, 5)))
            self.assertEqual([x.msg_type for x in r], [146, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "finished-training"))
            self.assertEqual(p.soldier_train_queue, [])
            self.assertEqual(next(s for s in p.soldier_counts if s["id"] == 101001003)["in_city"], 1514)
            # 145 for an already-finished training queue is acked idempotently.
            r = game_logic.handle_message(state, make_frame(145, 7, proto.vint(1, 5)))
            self.assertEqual([x.msg_type for x in r], [146, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "finished-training-idle"))

    def test_city_move_building(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # Move 剑士营 (id 7) from (22,0,-16) to (30.5, 0, -8.25), angleY=90.
            pos = proto.float32(1, 30.5) + proto.float32(2, 0.0) + proto.float32(3, -8.25)
            body = proto.vint(1, 7) + proto.message(2, pos) + proto.vint(6, 90)
            r = game_logic.handle_message(state, make_frame(149, 2, body))
            self.assertEqual([x.msg_type for x in r], [150, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0, r[0].note)
            reply = proto.as_dict(r[0].body)
            self.assertEqual(proto.first_varint(reply, 3), 7)  # buildingID
            new_pos = proto.as_dict(proto.first_bytes(reply, 2))
            import struct
            self.assertAlmostEqual(struct.unpack("<f", new_pos[1][0])[0], 30.5, places=2)
            self.assertAlmostEqual(struct.unpack("<f", new_pos[3][0])[0], -8.25, places=2)
            b = next(x for x in p.buildings if x["id"] == 7)
            self.assertEqual((round(b["x"], 2), round(b["z"], 2), b["angle_y"]), (30.5, -8.25, 90))
            # RootAttr cityBuilding reflects the new position + angleY(18).
            ua = proto.as_dict(player_data.build_user_attr(p))
            city = proto.as_dict(proto.first_bytes(ua, 5))
            rows = [proto.as_dict(x) for x in city.get(2, [])]
            row7 = next(x for x in rows if proto.first_varint(x, 1) == 7)
            pos7 = proto.as_dict(proto.first_bytes(row7, 4))
            self.assertAlmostEqual(struct.unpack("<f", pos7[1][0])[0], 30.5, places=2)
            self.assertEqual(proto.first_varint(row7, 18), 90)  # angleY
            # Unknown building is rejected.
            bad = proto.vint(1, 999) + proto.message(2, pos)
            r = game_logic.handle_message(state, make_frame(149, 3, bad))
            self.assertEqual((r[0].msg_type, r[0].error_code), (150, 1))
            self.assertEqual(r[0].note, "BUILDING_NOT_FOUND")
            # A building with a running upgrade queue cannot be moved.
            r = game_logic.handle_message(state, make_frame(141, 4, proto.vint(1, 7)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            r = game_logic.handle_message(state, make_frame(149, 5, proto.vint(1, 7) + proto.message(2, pos)))
            self.assertEqual((r[0].msg_type, r[0].error_code), (150, 1))
            self.assertEqual(r[0].note, "BUILDING_IN_QUEUE")

    def test_mail_system(self):
        """邮件系统：SyncMailListNtf 182 / 列表 170/1554 / 已读 137 / 领奖 510 / 删除 172 / 全部已读 508 / 全部删除 512。"""
        import json
        import tempfile

        def synced(replies):
            return [r for r in replies if r.msg_type == 182]

        def mail_ids(ntf):
            f = proto.as_dict(ntf.body)
            return [proto.first_varint(proto.as_dict(raw), 1) for raw in f.get(4, [])]

        def item_field(ntf, mid):
            f = proto.as_dict(ntf.body)
            for raw in f.get(4, []):
                item = proto.as_dict(raw)
                if proto.first_varint(item, 1) == mid:
                    return item
            return {}

        def brief_title(item):
            brief = proto.as_dict(proto.first_bytes(item, 6))
            custom = proto.as_dict(proto.first_bytes(brief, 19))
            return (proto.first_bytes(custom, 1) or b"").decode("utf-8")

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            replies = game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # 登录即推送邮件列表：3 封初始邮件（2 系统 + 1 战报），均未读
            self.assertEqual([r.msg_type for r in replies], [552, 682, 551, 109, 182, 1379])
            self.assertTrue(replies[4].ntf)
            self.assertEqual(mail_ids(replies[4]), [1001, 1002, 1003])
            self.assertEqual(
                proto.first_varint(proto.as_dict(replies[4].body), 2), 3
            )
            self.assertEqual([(m["id"], m["type"]) for m in p.mails], [(1001, 1), (1002, 3), (1003, 1)])
            # 170 列表：opLevel{tab:2 战争} -> 171 应答 + 182（仅战报邮件 1002）
            op_war = proto.message(1, proto.vint(1, 2))
            r = game_logic.handle_message(state, make_frame(170, 2, op_war))
            self.assertEqual([x.msg_type for x in r], [171, 182], [x.note for x in r])
            self.assertEqual(mail_ids(r[1]), [1002])
            self.assertEqual(proto.first_varint(proto.as_dict(r[1].body), 2), 1)
            item = item_field(r[1], 1002)
            self.assertEqual(proto.first_varint(item, 2), 3)  # MailType Battle
            # 战报邮件：briefData.continueBattle（result=1 胜利 / 敌方圆桌 / 坐标）
            brief = proto.as_dict(proto.first_bytes(item, 6))
            cb = proto.as_dict(proto.first_bytes(brief, 26))
            self.assertEqual(proto.first_varint(cb, 2), 1)  # BR_Win
            self.assertEqual(proto.first_varint(cb, 3), 1)  # enemyTeamCount
            enemy = proto.as_dict(proto.first_bytes(cb, 1))
            enemy_player = proto.as_dict(proto.first_bytes(enemy, 2))
            enemy_profile = proto.as_dict(proto.first_bytes(enemy_player, 2))
            self.assertEqual((proto.first_bytes(enemy_profile, 1) or b"").decode("utf-8"), "资源地守军·一队")
            pos = proto.as_dict(proto.first_bytes(cb, 6))
            self.assertEqual((proto.first_varint(pos, 3), proto.first_varint(pos, 4)), (612, 384))
            # 战报邮件 hasExtraData=1；137 已读返回 extraData.continueBattle（战报详情数据）
            self.assertEqual(proto.first_varint(item, 7), 1)
            r = game_logic.handle_message(state, make_frame(137, 20, proto.vint(1, 3) + proto.vint(2, 1002)))
            self.assertEqual([x.msg_type for x in r], [138, 1428, 182], [x.note for x in r])
            extra = proto.as_dict(proto.first_bytes(proto.as_dict(r[0].body), 3))
            cbe = proto.as_dict(proto.first_bytes(extra, 18))
            self.assertEqual(proto.first_varint(cbe, 2), 1)  # result BR_Win
            self_total = proto.as_dict(proto.first_bytes(cbe, 4))
            self.assertEqual(
                (proto.first_varint(self_total, 2), proto.first_varint(self_total, 3), proto.first_varint(self_total, 8)),
                (1500, 61, 1326),
            )
            enemy_total = proto.as_dict(proto.first_bytes(cbe, 5))
            self.assertEqual(
                (proto.first_varint(enemy_total, 2), proto.first_varint(enemy_total, 3), proto.first_varint(enemy_total, 8)),
                (1600, 560, 0),
            )
            self.assertEqual(proto.first_varint(cbe, 107), 1)  # countSubRep
            self.assertEqual(len(cbe.get(105, [])), 2)  # profiles: self + enemy
            self.assertEqual(len(cbe.get(102, [])), 1)  # subReports
            sub = proto.as_dict(cbe[102][0])
            self.assertEqual(proto.first_varint(sub, 6), 1)
            # BattleSideInfo 客户端结构：16 statistics / 18 isAttacker / 105 entityType / 107 profileIndex
            sub_self = proto.as_dict(proto.first_bytes(sub, 4))
            self.assertEqual(proto.first_varint(sub_self, 18), 1)  # isAttacker
            st_self = proto.as_dict(proto.first_bytes(sub_self, 16))
            self.assertEqual(
                (proto.first_varint(st_self, 2), proto.first_varint(st_self, 3), proto.first_varint(st_self, 8)),
                (1500, 61, 1326),
            )
            idx_self = proto.as_dict(proto.first_bytes(sub_self, 107))
            self.assertEqual((proto.first_varint(idx_self, 1), proto.first_varint(idx_self, 2)), (0, 7116277387))
            sub_enemy = proto.as_dict(proto.first_bytes(sub, 5))
            self.assertEqual(proto.first_varint(sub_enemy, 18), 0)
            st_enemy = proto.as_dict(proto.first_bytes(sub_enemy, 16))
            self.assertEqual(
                (proto.first_varint(st_enemy, 2), proto.first_varint(st_enemy, 3), proto.first_varint(st_enemy, 8)),
                (1600, 560, 0),
            )
            idx_enemy = proto.as_dict(proto.first_bytes(sub_enemy, 107))
            self.assertEqual((proto.first_varint(idx_enemy, 1), proto.first_varint(idx_enemy, 2)), (1, 900001))
            # profiles[0]=我方“领主”，profiles[1]=敌方“资源地守军·一队”
            p0 = proto.as_dict(proto.first_bytes(proto.as_dict(cbe[105][0]), 2))
            p0p = proto.as_dict(proto.first_bytes(p0, 2))
            self.assertEqual((proto.first_bytes(p0p, 1) or b"").decode("utf-8"), "领主")
            p1 = proto.as_dict(proto.first_bytes(proto.as_dict(cbe[105][1]), 2))
            p1p = proto.as_dict(proto.first_bytes(p1, 2))
            self.assertEqual((proto.first_bytes(p1p, 1) or b"").decode("utf-8"), "资源地守军·一队")
            # 1554 重要/系统列表：opLevel{tab:1 系统} -> 1555 + 182（1001、1003 两封）
            op_sys = proto.message(1, proto.vint(1, 1))
            r = game_logic.handle_message(state, make_frame(1554, 3, op_sys))
            self.assertEqual([x.msg_type for x in r], [1555, 182], [x.note for x in r])
            self.assertEqual(mail_ids(r[1]), [1001, 1003])
            self.assertEqual(proto.first_varint(proto.as_dict(r[1].body), 2), 2)
            # 137 已读：138 + 1428（readStatus=1）+ 182
            r = game_logic.handle_message(state, make_frame(137, 4, proto.vint(1, 1) + proto.vint(2, 1001)))
            self.assertEqual([x.msg_type for x in r], [138, 1428, 182], [x.note for x in r])
            self.assertEqual((proto.first_varint(proto.as_dict(r[0].body), 1), proto.first_varint(proto.as_dict(r[0].body), 2)), (1, 1001))
            st = proto.as_dict(proto.first_bytes(proto.as_dict(r[1].body), 1))
            self.assertEqual(proto.first_varint(st, 1), 1001)
            self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(st, 5)), 1), 1)
            self.assertTrue(next(m for m in p.mails if m["id"] == 1001)["read"])
            # 510 领奖：511 rewardInfo(101×3000, 102×3000, 6003×2) + RootAttrNtf + 1428 + 182
            res_before = {k: float(v["stock"]) for k, v in p.resources.items()}
            r = game_logic.handle_message(state, make_frame(510, 5, proto.vint(1, 1) + proto.vint(2, 1001)))
            self.assertEqual([x.msg_type for x in r], [511, 552, 1428, 182], [x.note for x in r])
            reward = proto.as_dict(proto.first_bytes(proto.as_dict(r[0].body), 3))
            rewards = [
                (proto.first_varint(proto.as_dict(raw), 1), proto.first_varint(proto.as_dict(raw), 2))
                for raw in reward.get(1, [])
            ]
            self.assertEqual(rewards, [(101, 3000), (102, 3000), (6003, 2)])
            self.assertAlmostEqual(float(p.resources["1"]["stock"]) - res_before["1"], 3000.0, places=1)
            self.assertAlmostEqual(float(p.resources["2"]["stock"]) - res_before["2"], 3000.0, places=1)
            self.assertEqual(p.items["6003"], 12)
            mail = next(m for m in p.mails if m["id"] == 1001)
            self.assertTrue(mail["rewarded"])
            st = proto.as_dict(proto.first_bytes(proto.as_dict(r[2].body), 1))
            self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(st, 5)), 2), 1)
            # 重复领奖拒绝；无附件邮件领奖拒绝
            r = game_logic.handle_message(state, make_frame(510, 6, proto.vint(1, 1) + proto.vint(2, 1001)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "MAIL_ALREADY_REWARDED"))
            r = game_logic.handle_message(state, make_frame(510, 7, proto.vint(1, 3) + proto.vint(2, 1002)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "MAIL_NO_REWARD"))
            # 未知邮件读取/领奖/删除 -> MAIL_NOT_FOUND
            r = game_logic.handle_message(state, make_frame(137, 8, proto.vint(1, 1) + proto.vint(2, 9999)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "MAIL_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(510, 9, proto.vint(1, 1) + proto.vint(2, 9999)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "MAIL_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(172, 10, proto.vint(1, 1) + proto.vint(2, 9999)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "MAIL_NOT_FOUND"))
            # 1357 MailExist
            r = game_logic.handle_message(state, make_frame(1357, 11, proto.vint(1, 1002)))
            self.assertEqual((r[0].msg_type, proto.first_varint(proto.as_dict(r[0].body), 1)), (1358, 1))
            r = game_logic.handle_message(state, make_frame(1357, 12, proto.vint(1, 9999)))
            self.assertEqual(proto.first_varint(proto.as_dict(r[0].body), 1), 0)
            # 514 收藏：opType=1 收藏 1003（type=1）→ 515 echo + 1428(collectStatus=1) + 182；
            # 收藏页签（opLevel.tab=5 收藏）170 → 182 只含已收藏邮件
            r = game_logic.handle_message(
                state,
                make_frame(514, 17, proto.vint(1, 1) + proto.vint(2, 1) + proto.vint(3, 1003)),
            )
            self.assertEqual([x.msg_type for x in r], [515, 1428, 182], [x.note for x in r])
            self.assertEqual(proto.first_varint(proto.as_dict(r[0].body), 1), 1)
            self.assertEqual(proto.first_varint(proto.as_dict(r[0].body), 3), 1003)
            self.assertTrue(next(m for m in p.mails if m["id"] == 1003)["collected"])
            st = proto.as_dict(proto.first_bytes(proto.as_dict(r[1].body), 1))
            self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(st, 5)), 3), 1)
            op_collect = proto.message(1, proto.vint(1, 5))
            r = game_logic.handle_message(state, make_frame(170, 18, op_collect))
            self.assertEqual([x.msg_type for x in r], [171, 182], [x.note for x in r])
            self.assertEqual(mail_ids(r[1]), [1003])
            # 514 取消收藏（opType=2）→ 收藏页签为空
            r = game_logic.handle_message(
                state,
                make_frame(514, 19, proto.vint(1, 2) + proto.vint(2, 1) + proto.vint(3, 1003)),
            )
            self.assertEqual([x.msg_type for x in r], [515, 1428, 182], [x.note for x in r])
            self.assertFalse(next(m for m in p.mails if m["id"] == 1003)["collected"])
            r = game_logic.handle_message(state, make_frame(170, 20, op_collect))
            self.assertEqual(mail_ids(r[1]), [])
            # 508 一键读取：readMailId 为 packed repeated int64（实机 1204 e907 eb07），
            # 会把选中邮件全部已读并自动领取未领附件（新加 1004：石头×500）
            p.mails.append(
                player_data._make_mail(
                    1004, 1, "测试奖励", "自动领取测试", rewards=[{"id": 103, "n": 500}], send_time=1
                )
            )
            r3_before = float(p.resources["3"]["stock"])
            packed_ids = proto.message(2, proto.varint(1001) + proto.varint(1003) + proto.varint(1004))
            r = game_logic.handle_message(state, make_frame(508, 13, op_sys + packed_ids))
            self.assertEqual([x.msg_type for x in r], [509, 552, 1428, 182], [x.note for x in r])
            self.assertEqual(proto.first_varint(proto.as_dict(r[0].body), 5), 1004)  # readSuccessId
            reward = proto.as_dict(proto.first_bytes(proto.as_dict(r[0].body), 3))
            self.assertEqual(
                [
                    (proto.first_varint(proto.as_dict(raw), 1), proto.first_varint(proto.as_dict(raw), 2))
                    for raw in reward.get(1, [])
                ],
                [(103, 500)],
            )
            self.assertAlmostEqual(float(p.resources["3"]["stock"]) - r3_before, 500.0, places=1)
            self.assertEqual(mail_ids(r[3]), [1001, 1003, 1004])
            self.assertEqual(proto.first_varint(proto.as_dict(r[3].body), 2), 0)
            self.assertTrue(all(m["read"] for m in p.mails if m["type"] == 1))
            self.assertTrue(next(m for m in p.mails if m["id"] == 1004)["rewarded"])
            # 172 删除 1003：173 + 689(type=1,id=1003) + 182
            r = game_logic.handle_message(state, make_frame(172, 14, proto.vint(1, 1) + proto.vint(2, 1003)))
            self.assertEqual([x.msg_type for x in r], [173, 689, 182], [x.note for x in r])
            self.assertEqual(proto.first_varint(proto.as_dict(r[1].body), 1), 1)
            self.assertEqual(proto.first_varint(proto.as_dict(r[1].body), 2), 1003)
            self.assertEqual([m["id"] for m in p.mails], [1001, 1002, 1004])
            self.assertEqual(mail_ids(r[2]), [1001, 1004])
            # 512 一键删除（tab 1 系统，deleteMailId 为 packed [1001,1004,1005]）：
            # 只删已读邮件（1001/1004），未读的 1005 保留；513 + 689×2 + 182
            p.mails.append(player_data._make_mail(1005, 1, "未读公告", "未读不应被一键删除", send_time=2))
            packed_del = proto.message(
                2, proto.varint(1001) + proto.varint(1004) + proto.varint(1005)
            )
            r = game_logic.handle_message(state, make_frame(512, 15, op_sys + packed_del))
            self.assertEqual([x.msg_type for x in r], [513, 689, 689, 182], [x.note for x in r])
            self.assertEqual(
                [proto.first_varint(proto.as_dict(x.body), 2) for x in r[1:3]], [1001, 1004]
            )
            self.assertEqual([m["id"] for m in p.mails], [1002, 1005])
            self.assertEqual(mail_ids(r[3]), [1005])
            self.assertEqual(proto.first_varint(proto.as_dict(r[3].body), 2), 1)
            # 未读 1005 单独删除后只剩战报邮件
            r = game_logic.handle_message(state, make_frame(172, 16, proto.vint(1, 1) + proto.vint(2, 1005)))
            self.assertEqual([x.msg_type for x in r], [173, 689, 182], [x.note for x in r])
            self.assertEqual([m["id"] for m in p.mails], [1002])
            # 重载存档：邮件删除结果、已领奖状态与奖励到账保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual([m["id"] for m in p2.mails], [1002])
            self.assertEqual(p2.items.get("6003"), 12)
            self.assertTrue(p2.mails[0]["type"] == 3)

    def test_hero_items_starup_stageup(self):
        """道具背包 itemInfo(67) + 英雄进阶 246/247 + 技能升阶 1026/1027。"""
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # 初始道具：曹操信物×3 / 腓力四世信物×2 / 艳后信物×1 / 避芒击惰信物×2 / 训练加速×10
            self.assertEqual(p.items["19018"], 3)
            self.assertEqual(p.items["19016"], 2)
            self.assertEqual(p.items["22065"], 2)
            self.assertEqual(p.items["6003"], 10)
            ua = player_data.build_user_attr(p)
            ua_fields = proto.as_dict(ua)
            item_info = proto.first_bytes(ua_fields, 67) or b""
            bag = {}
            for raw in proto.as_dict(item_info).get(1, []):
                m = proto.as_dict(raw)
                bag[proto.first_varint(m, 1)] = proto.first_varint(m, 2)
            self.assertEqual(bag[19018], 3)
            self.assertEqual(bag[22065], 2)
            self.assertEqual(bag[6003], 10)
            # 英雄进阶：曹操 4★→5★，消耗 2 个曹操信物（19018: 3→1）
            h18 = next(h for h in p.heroes if h["id"] == 18)
            self.assertEqual(h18["star_level"], 4)
            attrs_before = player_data.hero_property_values(h18, p)
            r = game_logic.handle_message(state, make_frame(246, 2, proto.vint(1, 18) + proto.vint(2, 5)))
            # Round 88：先 552（新星级+道具清缓存全量）再 247（成功回调按新数据刷新面板）
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            star_reply = next(x for x in r if x.msg_type == 247)
            self.assertEqual((star_reply.error_code, star_reply.note), (0, "hero-star-up"))
            # 552.itemInfo(67)：item_is_cleared(4001)=true + 当前道具（19018: 3→1）
            ra = proto.as_dict(r[0].body)  # RootAttrNtf{1: rootAttr}
            root_after = proto.as_dict(proto.first_bytes(ra, 1) or b"")  # rootAttr{1: userAttr}
            ua_after = proto.as_dict(proto.first_bytes(root_after, 1) or b"")
            item_db = proto.as_dict(proto.first_bytes(ua_after, 67) or b"")
            self.assertEqual(proto.first_varint(item_db, 4001, 0), 1)  # item_is_cleared
            bag_after = {
                proto.first_varint(proto.as_dict(m), 1): proto.first_varint(proto.as_dict(m), 2)
                for m in item_db.get(1, [])
            }
            self.assertEqual(bag_after.get(19018), 1)
            self.assertEqual(bag_after.get(19016), 2)  # 此时尚未进阶腓力四世
            self.assertEqual(h18["star_level"], 5)
            self.assertEqual(p.items["19018"], 1)
            attrs_after = player_data.hero_property_values(h18, p)
            self.assertGreater(attrs_after[1], attrs_before[1])
            # 满阶后再进阶拒绝：曹操/孙武均为 HERO_MAX_STAR
            r = game_logic.handle_message(state, make_frame(246, 3, proto.vint(1, 18) + proto.vint(2, 6)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_MAX_STAR"))
            r = game_logic.handle_message(state, make_frame(246, 4, proto.vint(1, 14) + proto.vint(2, 6)))
            self.assertEqual(r[0].note, "HERO_MAX_STAR")
            # 腓力四世 3★→4★ 消耗 2 个（19016: 2→0）；随后 4★→5★ 信物不足
            r = game_logic.handle_message(state, make_frame(246, 5, proto.vint(1, 16) + proto.vint(2, 4)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            self.assertEqual((r[1].error_code, r[1].note), (0, "hero-star-up"))
            # 552.itemInfo：19016 已消耗→全量列表不含它（配合 item_is_cleared 清掉旧数量）
            ra2 = proto.as_dict(r[0].body)
            root2 = proto.as_dict(proto.first_bytes(ra2, 1) or b"")
            ua2 = proto.as_dict(proto.first_bytes(root2, 1) or b"")
            item_db2 = proto.as_dict(proto.first_bytes(ua2, 67) or b"")
            self.assertEqual(proto.first_varint(item_db2, 4001, 0), 1)
            bag2 = [proto.first_varint(proto.as_dict(m), 1) for m in item_db2.get(1, [])]
            self.assertNotIn(19016, bag2)
            self.assertIn(19014, bag2)  # 其它信物仍在
            self.assertNotIn("19016", p.items)
            r = game_logic.handle_message(state, make_frame(246, 6, proto.vint(1, 16) + proto.vint(2, 5)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            # 艳后 2★→3★ 消耗 1 个艳后信物（19004: 1→0）
            r = game_logic.handle_message(state, make_frame(246, 7, proto.vint(1, 4) + proto.vint(2, 3)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            self.assertEqual((r[1].error_code, r[1].note), (0, "hero-star-up"))
            self.assertEqual(next(h for h in p.heroes if h["id"] == 4)["star_level"], 3)
            self.assertNotIn("19004", p.items)
            # 技能升阶：避芒击惰 200065 1 阶→2 阶（信物 22065: 2→1）
            r = game_logic.handle_message(state, make_frame(1026, 8, proto.vint(1, 200065)))
            self.assertEqual([x.msg_type for x in r], [1027, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "skill-stage-up"))
            sk = next(s for s in p.skills if s["id"] == 200065)
            self.assertEqual(sk["stage"], 2)
            self.assertEqual(p.items["22065"], 1)
            # UA 同步：heroInfo.skill(13) 与 曹操 hero.skill(7) 的 stage 均为 2
            ua = player_data.build_user_attr(p)
            ua_fields = proto.as_dict(ua)
            hero_info = proto.first_bytes(ua_fields, 25) or b""
            hi = proto.as_dict(hero_info)
            learned = {}
            for raw in hi.get(13, []):
                m = proto.as_dict(raw)
                learned[proto.first_varint(m, 1)] = (proto.first_varint(m, 2), proto.first_varint(m, 3))
            self.assertEqual(learned[200065], (1, 2))
            h18_raw = next(raw for raw in hi.get(1, []) if proto.first_varint(proto.as_dict(raw), 1) == 18)
            hero_skills = {
                proto.first_varint(proto.as_dict(raw), 1): proto.first_varint(proto.as_dict(raw), 3)
                for raw in proto.as_dict(h18_raw).get(7, [])
            }
            self.assertEqual(hero_skills[200065], 2)
            # 再升两次：2→3 用掉最后 1 个；3→4 信物不足；未知技能拒绝
            r = game_logic.handle_message(state, make_frame(1026, 9, proto.vint(1, 200065)))
            self.assertEqual((r[0].error_code, r[0].note), (0, "skill-stage-up"))
            self.assertEqual(sk["stage"], 3)
            self.assertNotIn("22065", p.items)
            r = game_logic.handle_message(state, make_frame(1026, 10, proto.vint(1, 200065)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            r = game_logic.handle_message(state, make_frame(1026, 11, proto.vint(1, 99999)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(246, 12, proto.vint(1, 99999) + proto.vint(2, 2)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_NOT_FOUND"))
            # 重载存档：星级/技能阶级/道具数量保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(next(h for h in p2.heroes if h["id"] == 18)["star_level"], 5)
            self.assertEqual(next(h for h in p2.heroes if h["id"] == 16)["star_level"], 4)
            self.assertEqual(next(h for h in p2.heroes if h["id"] == 4)["star_level"], 3)
            self.assertEqual(next(s for s in p2.skills if s["id"] == 200065)["stage"], 3)
            self.assertEqual(p2.items.get("19018"), 1)
            self.assertEqual(p2.items.get("6003"), 10)

    def test_hero_recruit_and_growth(self):
        """英雄招募 1287/1288 + 492/493（保底/扣费/extroInfo/recruitLimit）
        与英雄成长：技能升级 1024、一键升星 490、升红 1031、英雄升级 248/2897、合成 244。
        """
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            self.assertEqual([h["id"] for h in p.heroes], [14, 18, 16, 4])
            self.assertEqual(int(p.skill_points), 0)
            silver_before = int(p.coins[str(player_data.COIN_SILVER)])
            self.assertEqual(silver_before, player_data.NEAR_INFINITE_COIN)

            # ---- 1287 GetTimeLimitRecruitPool -> 1288（卡池页签 + 保底 netInfo）----
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            self.assertEqual([x.msg_type for x in r], [682, 1288])
            f = proto.as_dict(next(x for x in r if x.msg_type == 1288).body)
            # 只展示活动/限时池(22，含 R168 的 6 个复刻池) + 赛季卡包 + 传奇英杰(500) + 26 个官方心愿池（R144）：field1 承载
            # 22 活动/复刻池 + 2 个赛季池 + 英杰池 + 26 心愿池（默认 on_shelf=问鼎 201 由 field5 单条承载）→ 共 51 条；
            # field5 + field1 合计恰好 3 条赛季条目，不再重复（Round 64 D7 修复）。
            shown_ids = [proto.first_varint(proto.as_dict(x), 1) for x in f.get(1, [])]
            self.assertEqual(len(shown_ids), len(hero_recruit.DISPLAY_POOL_IDS) - 1)
            self.assertEqual(len(shown_ids), 51)
            self.assertEqual(
                set(shown_ids), set(hero_recruit.DISPLAY_POOL_IDS) - {201}
            )
            for hidden in (1, 2, 3, 4):
                self.assertNotIn(hidden, shown_ids)
            for season_pid in (202, 203):
                self.assertIn(season_pid, shown_ids)
            self.assertNotIn(201, shown_ids)  # 问鼎由 field5 单条承载
            self.assertEqual(int(proto.first_varint(f, 2, 0)), 0)  # 启程之光隐藏
            explicit = proto.as_dict(proto.first_bytes(f, 3) or b"")
            self.assertEqual(
                (
                    proto.first_varint(explicit, 1),
                    proto.first_varint(explicit, 2),
                    proto.first_varint(explicit, 3),
                ),
                (600, 25, 5),  # 默认活动池 600（万里江山）；Round 133：官方 extroInfo 默认 nextOrange=25/nextPurple=5
            )
            self.assertEqual(f.get(4, []), [])  # 精锐招募/传奇现世隐藏
            # field5 是 singular SeasonCardInfo：只发 on_shelf=问鼎 201 一条
            season_card = proto.as_dict(proto.first_bytes(f, 5) or b"")
            self.assertEqual(
                (
                    proto.first_varint(season_card, 1),
                    proto.first_varint(season_card, 2),
                    proto.first_varint(season_card, 4),
                ),
                (201, 1, 10201),
            )
            self.assertEqual(proto.first_bytes(season_card, 5), b"\xc9\x01")  # [201]
            self.assertEqual(f.get(6, []), [])  # 英雄祈愿隐藏

            # ---- 492 免费单抽（pool 2，isFree=1，recruitType=1）----
            body = (
                proto.vint(1, 2)
                + proto.vint(2, 1)
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 1)
                + proto.vint(8, 1)
            )
            r = game_logic.handle_message(state, make_frame(492, 3, body))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "recruit pool=2 x1"))
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 1)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)  # gainedSkillPoint
            self.assertEqual(int(proto.first_varint(s, 10, 0)), 1)  # payMode
            self.assertEqual(int(p.skill_points), 10)
            self.assertEqual(int(p.coins[str(player_data.COIN_SILVER)]), silver_before)  # 免费不扣
            self.assertGreaterEqual(len(p.heroes), 4)  # 单抽不保证出英雄
            self.assertEqual(int(p.hero_recruit.get("freeRecruitCnt", 1)), 0)
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 1)

            # ---- 492 付费五连（pool 2，recruitType=2=HRT_Five）----
            body = (
                proto.vint(1, 2)
                + proto.vint(2, 2)
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )
            r = game_logic.handle_message(state, make_frame(492, 4, body))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 5)  # 5 抽
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 50)
            self.assertEqual(int(p.skill_points), 60)
            # 高级招募 5 连 928 帝国币
            self.assertEqual(int(p.coins[str(player_data.COIN_SILVER)]), silver_before - 928)
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 6)
            self.assertEqual(p.hero_recruit.get("poolDaily", {}).get("2"), 6)  # 1 免费 + 5 付费
            # 五连保底至少 1 张英雄卡；新英雄的主将技/固有技应写入 p.skills
            self.assertGreaterEqual(len(p.heroes), 5)
            for h in p.heroes:
                self.assertGreaterEqual(len(h.get("skills", [])), 2)
                for sid in h["skills"]:
                    self.assertTrue(any(int(sk["id"]) == int(sid) for sk in p.skills))

            # ---- heroInfo.heroRecruit: extroInfo(26) 与 recruitLimit(25) ----
            ua = player_data.build_user_attr(p)
            hi = proto.as_dict(proto.first_bytes(proto.as_dict(ua), 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            self.assertIn(26, hr)
            extros_all = [proto.as_dict(x) for x in hr.get(26, [])]
            extro_by_pool = {proto.first_varint(e, 1): e for e in extros_all}
            # extroInfo 覆盖全部 56 个卡池（原 25 个 + R144 的 26 个官方心愿池 + R168 的 5 个复刻池）
            self.assertEqual(len(extros_all), 56)
            for pid in (1, 2, 201, 202, 203, 600, 500):
                self.assertIn(pid, extro_by_pool)
            # Round 137：分池持久化——最近抽的是普通池 2（隐藏）；每池独立，池 2 有累计、池 600 fresh
            extro = extro_by_pool[2]
            self.assertEqual(proto.first_varint(extro, 1), 2)  # poolId（不再归一改写到 600）
            self.assertGreaterEqual(proto.first_varint(extro, 2), 1)  # gainedOrange（池 2）
            self.assertEqual(proto.first_varint(extro, 3), 6)  # recruitIndex（池 2 累计 6 抽）
            self.assertGreaterEqual(proto.first_varint(extro, 7), 1)  # nextOrange
            self.assertGreaterEqual(proto.first_varint(extro, 8), 1)  # nextPurple
            e600 = extro_by_pool[600]
            self.assertEqual(proto.first_varint(e600, 2, 0), 0)  # 池 600 gainedOrange=0（未抽）
            self.assertEqual(proto.first_varint(e600, 4, 0), 0)  # beforeOrange
            self.assertEqual(proto.first_varint(e600, 7, 0), 25)  # nextOrange
            self.assertEqual(proto.first_varint(e600, 5, 0), 0)  # beforePurple
            self.assertEqual(proto.first_varint(e600, 8, 0), 5)  # nextPurple
            self.assertGreater(proto.first_varint(extro, 9), 0)  # closeTime
            self.assertEqual(proto.first_varint(extro, 11), 1)  # confirmatSet
            limits = [proto.as_dict(x) for x in hr.get(25, [])]
            self.assertEqual(len(limits), 56)  # 含官方 500 传奇英杰池 + R144 的 26 个官方心愿池 + R168 的 5 个复刻池
            self.assertEqual(proto.first_varint(limits[0], 1), 1)
            self.assertGreater(proto.first_varint(limits[0], 4), 0)  # durationToFresh

            # ---- 1024 HeroLvUpSkill：技能 200016（5★ q5）1→2（Round 132 D12 按品质：q5 费用 80，无铜钱）----
            copper_before = float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"])
            p.skill_points = 100  # 2 连抽得 60，补到 100 以验证 q5 1→2 扣 80
            body = proto.vint(1, 200016) + proto.vint(2, 14)
            r = game_logic.handle_message(state, make_frame(1024, 5, body))
            self.assertEqual([x.msg_type for x in r], [1025, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-skill-level-up"))
            sk = next(s for s in p.skills if int(s["id"]) == 200016)
            self.assertEqual(int(sk["level"]), 2)
            self.assertEqual(int(p.skill_points), 20)  # 100 - 80（q5 1→2 费用）
            self.assertEqual(player_data.hero_skill_quality(200016), 5)
            self.assertAlmostEqual(
                float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"]),
                copper_before,  # UI 只显示技能点，不扣铜钱
                places=1,
            )
            # Round 132：按品质逐级费用（档位系数 1,2,6,10,14,18,22,26,30 × 品质基数 Q2=40/Q3=50/Q4=60/Q5=80）
            # Q4 全 9 档来自实机（持久战 200034）；Q3/Q5/Q2 前段实机 + 公式外推（见 player_data 注释与 r132 证据）。
            self.assertEqual(
                [player_data.hero_skill_level_cost(lv, 4)[0] for lv in range(1, 10)],
                [60, 120, 360, 600, 840, 1080, 1320, 1560, 1800],
            )
            self.assertEqual(
                [player_data.hero_skill_level_cost(lv, 3)[0] for lv in range(1, 10)],
                [50, 100, 300, 500, 700, 900, 1100, 1300, 1500],
            )
            self.assertEqual(
                [player_data.hero_skill_level_cost(lv, 5)[0] for lv in range(1, 10)],
                [80, 160, 480, 800, 1120, 1440, 1760, 2080, 2400],
            )
            self.assertEqual(
                [player_data.hero_skill_level_cost(lv, 2)[0] for lv in range(1, 10)],
                [40, 80, 240, 400, 560, 720, 880, 1040, 1200],
            )
            self.assertTrue(all(player_data.hero_skill_level_cost(lv, q)[1] == 0 for q in (2, 3, 4, 5) for lv in range(1, 10)))
            # 品质映射：200034 持久战=4★、200049 休整=3★、200080 蛮勇侵袭=5★、200054 激怒=2★
            self.assertEqual(
                [player_data.hero_skill_quality(x) for x in (200034, 200049, 200080, 200054)],
                [4, 3, 5, 2],
            )
            # 技能点不足：1025 报错且等级不变
            saved_sp = int(p.skill_points)
            p.skill_points = 0
            r = game_logic.handle_message(state, make_frame(1024, 6, proto.vint(1, 200016)))
            self.assertEqual([x.msg_type for x in r], [1025])
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_LEVEL_UP_FAILED"))
            self.assertEqual(int(sk["level"]), 2)
            p.skill_points = saved_sp

            # ---- 490 HeroOneKeyStarUp：腓力四世 3★→4★（消耗 2 个信物 19016）----
            # Round 107：招募所得信物现在会真实入包，5 连随机抽到的 19016/19004 信物会让
            # “一键升星消耗全部可用信物/升到下一星”出现不确定结果；测试前先固定为精确数量。
            p.items["19016"] = 2
            r = game_logic.handle_message(state, make_frame(490, 7, proto.vint(1, 16)))
            self.assertEqual([x.msg_type for x in r], [491, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-one-key-star-up"))
            h16 = next(h for h in p.heroes if h["id"] == 16)
            self.assertEqual(int(h16["star_level"]), 4)
            self.assertEqual(player_data.item_count(p, 19016), 0)

            # ---- 1031 HeroSurmount（升红/进阶，指定道具）：艳后 2★→3★ 用艳后信物×1 ----
            p.items["19004"] = 1
            body = proto.vint(1, 4) + proto.message(2, proto.vint(1, 19004) + proto.vint(2, 1))
            r = game_logic.handle_message(state, make_frame(1031, 8, body))
            self.assertEqual([x.msg_type for x in r], [1032, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-surmount"))
            h4 = next(h for h in p.heroes if h["id"] == 4)
            self.assertEqual(int(h4["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 19004), 0)
            # 满阶英雄再升红拒绝
            body = proto.vint(1, 14) + proto.message(2, proto.vint(1, 19014) + proto.vint(2, 1))
            r = game_logic.handle_message(state, make_frame(1031, 9, body))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_MAX_STAR"))

            # ---- 248 HeroLevelUp：腓力四世 15 级 + 材料(训练加速×2) ----
            # Round 129（D11）：经验改用 story-1004 HeroLvConfigData 累计曲线：Lv15 expNeed=64,400；
            # 材料每单位 300 exp（自建：无官方经验道具表）。+600 → exp=65,000，Lv16 门槛 74,400 → 仍 15 级。
            body = proto.vint(1, 16) + proto.message(2, proto.vint(1, 6003) + proto.vint(2, 2))
            r = game_logic.handle_message(state, make_frame(248, 10, body))
            self.assertEqual([x.msg_type for x in r], [249, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-level-up"))
            self.assertEqual((int(h16["level"]), int(h16["exp"])), (15, 65000))
            self.assertEqual(p.items.get("6003"), 8)
            # 无材料拒绝
            r = game_logic.handle_message(state, make_frame(248, 11, proto.vint(1, 16)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "NO_MATERIAL"))

            # ---- 2897 AddHeroExp：+300 经验 → 15 级 65,300；材料不足报错 ----
            body = proto.vint(1, 16) + proto.vint(2, 6003) + proto.vint(3, 1)
            r = game_logic.handle_message(state, make_frame(2897, 12, body))
            self.assertEqual([x.msg_type for x in r], [2898, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-add-exp"))
            self.assertEqual((int(h16["level"]), int(h16["exp"])), (15, 65300))
            self.assertEqual(p.items.get("6003"), 7)
            body = proto.vint(1, 16) + proto.vint(2, 6003) + proto.vint(3, 999)
            r = game_logic.handle_message(state, make_frame(2897, 13, body))
            self.assertEqual((r[0].error_code, r[0].note), (1, "MATERIAL_NOT_ENOUGH"))
            # 补足到 Lv16 门槛 74,400：65,300 + 31×300 = 74,600 → 16 级 exp=74,600
            p.items["6003"] = 31
            body = proto.vint(1, 16) + proto.vint(2, 6003) + proto.vint(3, 31)
            r = game_logic.handle_message(state, make_frame(2897, 14, body))
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-add-exp"))
            self.assertEqual((int(h16["level"]), int(h16["exp"])), (16, 74600))
            self.assertEqual(player_data.item_count(p, 6003), 0)

            # ---- 244 ComposeHero：消耗英雄卡道具(1100 = hero 100 基础卡) -> 加入英雄列表并学技能 ----
            # Round 127（D13）：244 不再免费加英雄；必须持有对应英雄卡(ItemConf type 72)。
            p.items["1100"] = 1
            owned_before = len(p.heroes)
            r = game_logic.handle_message(state, make_frame(244, 14, proto.vint(1, 100)))
            self.assertEqual([x.msg_type for x in r], [245, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-compose"))
            self.assertEqual(len(p.heroes), owned_before + 1)
            self.assertEqual(player_data.item_count(p, 1100), 0)
            new_h = next(h for h in p.heroes if int(h["id"]) == 100)
            self.assertGreaterEqual(len(new_h["skills"]), 2)
            for sid in new_h["skills"]:
                self.assertTrue(any(int(sk["id"]) == int(sid) for sk in p.skills))

    def test_d13_hero_star_up_surmount_compose_combine(self):
        """Round 127（D13）：246 将印优先、490 一键升星、1031 指定道具进阶、244 英雄卡合成、1004 碎片合成。

        实机读数：芈月(52) 1★ 进阶面板「当前拥有 将印 3 / 信物 0」「进阶需求 芈月信物或将印 3/1」，
        点「进阶」客户端发 246 {heroId:52, aimStar:2}（不是 1031）；面板说明文本
        Menu_HeroUpStarN_Detail=「有将印时，将优先使用将印完成英雄进阶。」→ 服务端在 246 内
        先扣 27000+heroId 将印再扣 19000+heroId 信物。1031 仅接受本英雄将印/信物且合计=需求。
        244 ComposeHero 必须持有英雄卡(type 72)，已拥有英雄则转信物；1004 用 CombineItemConf。
        """
        import tempfile
        import hero_recruit

        def new_state():
            tmp = tempfile.TemporaryDirectory()
            store = player_data.PlayerStore(tmp.name)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            return tmp, state, state.player

        # ---------- 246 HeroStarUp：将印优先、信物补足（芈月 hero 52：27052 将印 / 19052 信物）
        tmp, state, p = new_state()
        try:
            hero_recruit.ensure_hero(p, 52)
            h52 = next(h for h in p.heroes if int(h["id"]) == 52)
            self.assertEqual(int(h52["star_level"]), 1)
            p.items["27052"] = 3
            r = game_logic.handle_message(state, make_frame(246, 2, proto.vint(1, 52) + proto.vint(2, 2)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            self.assertEqual((r[1].error_code, r[1].note), (0, "hero-star-up"))
            self.assertEqual(int(h52["star_level"]), 2)
            self.assertEqual(player_data.item_count(p, 27052), 2)
            self.assertEqual(h52["cost_sacred"], {"27052": 1})
            r = game_logic.handle_message(state, make_frame(246, 3, proto.vint(1, 52) + proto.vint(2, 3)))
            self.assertEqual(r[1].note, "hero-star-up")
            self.assertEqual(int(h52["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 27052), 1)
            # 3★→4★ need 2：将印 1 + 信物 1（将印优先，信物补足）
            p.items["19052"] = 2
            r = game_logic.handle_message(state, make_frame(246, 4, proto.vint(1, 52) + proto.vint(2, 4)))
            self.assertEqual(r[1].note, "hero-star-up")
            self.assertEqual(int(h52["star_level"]), 4)
            self.assertEqual(player_data.item_count(p, 27052), 0)
            self.assertEqual(player_data.item_count(p, 19052), 1)
            self.assertEqual(h52["cost_sacred"], {"27052": 3, "19052": 1})
            r = game_logic.handle_message(state, make_frame(246, 5, proto.vint(1, 52) + proto.vint(2, 5)))
            self.assertEqual([x.msg_type for x in r], [247])
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            self.assertEqual(int(h52["star_level"]), 4)
            self.assertEqual(player_data.item_count(p, 19052), 1)
            p.items["19052"] = 2
            r = game_logic.handle_message(state, make_frame(246, 6, proto.vint(1, 52) + proto.vint(2, 5)))
            self.assertEqual(r[1].note, "hero-star-up")
            self.assertEqual(int(h52["star_level"]), 5)
            self.assertEqual(player_data.item_count(p, 19052), 0)
            r = game_logic.handle_message(state, make_frame(246, 7, proto.vint(1, 52) + proto.vint(2, 6)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_MAX_STAR"))
            # 跳级 aimStar 拒绝：腓力四世 3★ aim 5 → BAD_AIM_STAR
            h16 = next(h for h in p.heroes if int(h["id"]) == 16)
            r = game_logic.handle_message(state, make_frame(246, 8, proto.vint(1, 16) + proto.vint(2, 5)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_AIM_STAR"))
            self.assertEqual(int(h16["star_level"]), 3)
            reloaded = player_data.PlayerStore(tmp.name).get_or_create(7116277387, "x")
            rh = next(h for h in reloaded.heroes if int(h["id"]) == 52)
            self.assertEqual(int(rh["star_level"]), 5)
            self.assertEqual(player_data.item_count(reloaded, 27052), 0)
            self.assertEqual(player_data.item_count(reloaded, 19052), 0)
        finally:
            tmp.cleanup()

        # ---------- 490 HeroOneKeyStarUp：连续进阶（将印优先）+ 信物不足/满阶即停
        tmp, state, p = new_state()
        try:
            hero_recruit.ensure_hero(p, 52)
            h52 = next(h for h in p.heroes if int(h["id"]) == 52)
            p.items["27052"] = 2
            p.items["19052"] = 3
            r = game_logic.handle_message(state, make_frame(490, 2, proto.vint(1, 52)))
            self.assertEqual([x.msg_type for x in r], [491, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-one-key-star-up"))
            # 1→2(将印1), 2→3(将印1), 3→4(信物2)；4→5 需信物2 只剩1 → 停在 4★
            self.assertEqual(int(h52["star_level"]), 4)
            self.assertEqual(player_data.item_count(p, 27052), 0)
            self.assertEqual(player_data.item_count(p, 19052), 1)
            p.items["19052"] = 2
            r = game_logic.handle_message(state, make_frame(490, 3, proto.vint(1, 52)))
            self.assertEqual(r[0].note, "hero-one-key-star-up")
            self.assertEqual(int(h52["star_level"]), 5)
            self.assertEqual(player_data.item_count(p, 19052), 0)
            r = game_logic.handle_message(state, make_frame(490, 4, proto.vint(1, 52)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_MAX_STAR"))
            hero_recruit.ensure_hero(p, 9)
            r = game_logic.handle_message(state, make_frame(490, 5, proto.vint(1, 9)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            h9 = next(h for h in p.heroes if int(h["id"]) == 9)
            self.assertEqual(int(h9["star_level"]), 1)
        finally:
            tmp.cleanup()

        # ---------- 1031 HeroSurmount：指定道具（将印/信物）进阶，仅限本英雄道具且数量=需求
        tmp, state, p = new_state()
        try:
            hero_recruit.ensure_hero(p, 52)
            h52 = next(h for h in p.heroes if int(h["id"]) == 52)
            p.items["27052"] = 1
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 27052) + proto.vint(2, 1))
            r = game_logic.handle_message(state, make_frame(1031, 2, body))
            self.assertEqual([x.msg_type for x in r], [1032, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-surmount"))
            self.assertEqual(int(h52["star_level"]), 2)
            self.assertEqual(player_data.item_count(p, 27052), 0)
            # 非法道具（腓力四世信物 19016 用于芈月）→ INVALID_ITEM，不扣不加星
            p.items["27052"] = 1
            p.items["19016"] = 1
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 19016) + proto.vint(2, 1))
            r = game_logic.handle_message(state, make_frame(1031, 3, body))
            self.assertEqual([x.msg_type for x in r], [1032])
            self.assertEqual((r[0].error_code, r[0].note), (1, "INVALID_ITEM"))
            self.assertEqual(int(h52["star_level"]), 2)
            self.assertEqual(player_data.item_count(p, 19016), 1)
            # 数量不匹配（2★→3★ need 1，却给 2 个将印）→ ITEM_COUNT_MISMATCH
            p.items["27052"] = 2
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 27052) + proto.vint(2, 2))
            r = game_logic.handle_message(state, make_frame(1031, 4, body))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_COUNT_MISMATCH"))
            self.assertEqual(int(h52["star_level"]), 2)
            self.assertEqual(player_data.item_count(p, 27052), 2)
            # 2★→3★：1 个将印
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 27052) + proto.vint(2, 1))
            r = game_logic.handle_message(state, make_frame(1031, 5, body))
            self.assertEqual(r[0].note, "hero-surmount")
            self.assertEqual(int(h52["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 27052), 1)
            # 3★→4★ need 2：将印 1 + 信物 1 混合 → 成功（自建规则：合计=需求）
            p.items["19052"] = 1
            body = (
                proto.vint(1, 52)
                + proto.message(2, proto.vint(1, 27052) + proto.vint(2, 1))
                + proto.message(2, proto.vint(1, 19052) + proto.vint(2, 1))
            )
            r = game_logic.handle_message(state, make_frame(1031, 6, body))
            self.assertEqual(r[0].note, "hero-surmount")
            self.assertEqual(int(h52["star_level"]), 4)
            self.assertEqual(player_data.item_count(p, 27052), 0)
            self.assertEqual(player_data.item_count(p, 19052), 0)
            # 道具不足 → ITEM_NOT_ENOUGH
            p.items["19052"] = 1
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 19052) + proto.vint(2, 2))
            r = game_logic.handle_message(state, make_frame(1031, 7, body))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(int(h52["star_level"]), 4)
            # 4★→5★ need 2 → 成功；满阶后再请求 → HERO_MAX_STAR
            p.items["19052"] = 4
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 19052) + proto.vint(2, 2))
            r = game_logic.handle_message(state, make_frame(1031, 8, body))
            self.assertEqual(r[0].note, "hero-surmount")
            self.assertEqual(int(h52["star_level"]), 5)
            body = proto.vint(1, 52) + proto.message(2, proto.vint(1, 19052) + proto.vint(2, 2))
            r = game_logic.handle_message(state, make_frame(1031, 9, body))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_MAX_STAR"))
        finally:
            tmp.cleanup()

        # ---------- 244 ComposeHero：消耗英雄卡；无卡拒绝；已拥有→转信物
        tmp, state, p = new_state()
        try:
            r = game_logic.handle_message(state, make_frame(244, 2, proto.vint(1, 41)))
            self.assertEqual([x.msg_type for x in r], [245])
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_CARD_NOT_ENOUGH"))
            self.assertFalse(any(int(h["id"]) == 41 for h in p.heroes))
            p.items["1041"] = 1
            r = game_logic.handle_message(state, make_frame(244, 3, proto.vint(1, 41)))
            self.assertEqual([x.msg_type for x in r], [245, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-compose"))
            self.assertTrue(any(int(h["id"]) == 41 for h in p.heroes))
            self.assertEqual(player_data.item_count(p, 1041), 0)
            # 已拥有英雄的卡（曹操 hero 18 基础卡 1018）→ 转为曹操信物 19018×1
            before = player_data.item_count(p, 19018)
            p.items["1018"] = 1
            r = game_logic.handle_message(state, make_frame(244, 4, proto.vint(1, 18)))
            self.assertEqual(r[0].note, "hero-compose")
            self.assertEqual(player_data.item_count(p, 1018), 0)
            self.assertEqual(player_data.item_count(p, 19018), before + 1)
            # 传奇英杰卡 80041（hero 41 已拥有）→ 转信物 19041
            p.items["80041"] = 1
            r = game_logic.handle_message(state, make_frame(244, 5, proto.vint(1, 41)))
            self.assertEqual(r[0].note, "hero-compose")
            self.assertEqual(player_data.item_count(p, 19041), 1)
            self.assertEqual(player_data.item_count(p, 80041), 0)
        finally:
            tmp.cleanup()

        # ---------- 1004 CombineItem：碎片→英雄卡（CombineItemConf），再 244 链式解锁
        tmp, state, p = new_state()
        try:
            r = game_logic.handle_message(state, make_frame(1004, 2, proto.vint(1, 32006) + proto.vint(2, 1)))
            self.assertEqual([x.msg_type for x in r], [1005])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            p.items["32006"] = 40
            r = game_logic.handle_message(state, make_frame(1004, 3, proto.vint(1, 32006) + proto.vint(2, 1)))
            self.assertEqual([x.msg_type for x in r], [1005, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "combine-item"))
            self.assertEqual(player_data.item_count(p, 32006), 0)
            self.assertEqual(player_data.item_count(p, 1001), 1)
            d = proto.as_dict(r[0].body)
            self.assertEqual(proto.first_varint(d, 1, 0), 32006)
            self.assertEqual(proto.first_varint(d, 2, 0), 1)
            tgt = proto.as_dict(d[3][0])
            self.assertEqual((proto.first_varint(tgt, 1, 0), proto.first_varint(tgt, 2, 0)), (1001, 1))
            # 贞德 hero 1 未拥有 → 244 用 1001 卡解锁并学技能
            r = game_logic.handle_message(state, make_frame(244, 4, proto.vint(1, 1)))
            self.assertEqual(r[0].note, "hero-compose")
            self.assertTrue(any(int(h["id"]) == 1 for h in p.heroes))
            self.assertEqual(player_data.item_count(p, 1001), 0)
            # 多次合成：花木兰碎片 32000 ×80 → combineNum=2 → 花木兰卡 1009×2
            p.items["32000"] = 80
            r = game_logic.handle_message(state, make_frame(1004, 5, proto.vint(1, 32000) + proto.vint(2, 2)))
            self.assertEqual(r[0].note, "combine-item")
            self.assertEqual(player_data.item_count(p, 32000), 0)
            self.assertEqual(player_data.item_count(p, 1009), 2)
            r = game_logic.handle_message(state, make_frame(1004, 6, proto.vint(1, 999999) + proto.vint(2, 1)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "COMBINE_NOT_FOUND"))
            # combineNum 缺省(0)按 1 次
            p.items["32000"] = 80
            r = game_logic.handle_message(state, make_frame(1004, 7, proto.vint(1, 32000)))
            self.assertEqual(r[0].note, "combine-item")
            self.assertEqual(player_data.item_count(p, 32000), 40)
            self.assertEqual(player_data.item_count(p, 1009), 3)
        finally:
            tmp.cleanup()

    def test_one_click_level_up_4739(self):
        """Round 128（D13 实机入口）：4739 OneClickLevelUp（背包「信物」页「一键进阶」）。

        实机：PopupBox_RapidAdvancement 英雄页列出 腓力四世 3★→4★（信物×2）、大流士一世
        1★→2★（信物×1）；确认进阶→二次确认→客户端发 4739 `0801120410040810120410020813`
        （upType=1, hero 16→4★, hero 19→2★）→ 我们回 4740 空 + 552。
        规则：英雄逐级（将印优先/信物补足）、技能逐级（技能点+铜钱）；先整体预校验再扣。
        """
        import tempfile
        import hero_recruit

        def new_state():
            tmp = tempfile.TemporaryDirectory()
            store = player_data.PlayerStore(tmp.name)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            return tmp, state, state.player

        def body(heroes=(), skills=()):
            out = proto.vint(1, 1)
            for hid, star in heroes:
                out += proto.message(2, proto.vint(1, hid) + proto.vint(2, star))
            for sid, lvl in skills:
                out += proto.message(3, proto.vint(1, sid) + proto.vint(2, lvl))
            return out

        # ---- 实机同款：腓力四世 3★→4★ + 大流士一世 1★→2★（信物 19016×2 / 19019×1）
        tmp, state, p = new_state()
        try:
            hero_recruit.ensure_hero(p, 19)
            p.items["19019"] = 1
            self.assertEqual(player_data.item_count(p, 19016), 2)
            r = game_logic.handle_message(state, make_frame(4739, 2, body(heroes=[(16, 4), (19, 2)])))
            self.assertEqual([x.msg_type for x in r], [552, 4740], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[1].note), (0, "one-click-level-up"))
            h16 = next(h for h in p.heroes if h["id"] == 16)
            h19 = next(h for h in p.heroes if h["id"] == 19)
            self.assertEqual(int(h16["star_level"]), 4)
            self.assertEqual(int(h19["star_level"]), 2)
            self.assertEqual(player_data.item_count(p, 19016), 0)
            self.assertEqual(player_data.item_count(p, 19019), 0)
            reloaded = player_data.PlayerStore(tmp.name).get_or_create(7116277387, "x")
            self.assertEqual(int(next(h for h in reloaded.heroes if h["id"] == 16)["star_level"]), 4)
            self.assertEqual(int(next(h for h in reloaded.heroes if h["id"] == 19)["star_level"]), 2)
            self.assertEqual(player_data.item_count(reloaded, 19016), 0)
        finally:
            tmp.cleanup()

        # ---- 多星（2★→5★ 逐级 1+2+2）+ 将印优先 + 预校验失败不扣
        tmp, state, p = new_state()
        try:
            hero_recruit.ensure_hero(p, 52)  # 芈月 1★
            p.items["27052"] = 3
            p.items["19052"] = 1
            # 1★→3★ 需 1+1=2：先扣将印 2，信物 19052 保持 1
            r = game_logic.handle_message(state, make_frame(4739, 2, body(heroes=[(52, 3)])))
            self.assertEqual(r[1].note, "one-click-level-up")
            h52 = next(h for h in p.heroes if h["id"] == 52)
            self.assertEqual(int(h52["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 27052), 1)
            self.assertEqual(player_data.item_count(p, 19052), 1)
            # 3★→5★ 需 2+2=4：先用将印 1 + 信物 1（3→4★），再需信物 2 只剩 0 → 预校验失败不扣
            r = game_logic.handle_message(state, make_frame(4739, 3, body(heroes=[(52, 5)])))
            self.assertEqual([x.msg_type for x in r], [4740])
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            self.assertEqual(int(h52["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 27052), 1)
            self.assertEqual(player_data.item_count(p, 19052), 1)
            # 多目标：一个可（16→4★）一个不可（52→5★）→ 整体失败、16 仍 3★ 不扣
            r = game_logic.handle_message(
                state, make_frame(4739, 4, body(heroes=[(16, 4), (52, 5)]))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            self.assertEqual(int(next(h for h in p.heroes if h["id"] == 16)["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 19016), 2)
            # 补足：将印 1 + 信物 4 → 3★→5★（将印 1 + 信物 1）+ 信物 2 = 将印 0/信物 1，星 5
            p.items["19052"] = 4
            r = game_logic.handle_message(state, make_frame(4739, 5, body(heroes=[(52, 5)])))
            self.assertEqual(r[1].note, "one-click-level-up")
            self.assertEqual(int(h52["star_level"]), 5)
            self.assertEqual(player_data.item_count(p, 27052), 0)
            self.assertEqual(player_data.item_count(p, 19052), 1)
            self.assertEqual(h52["cost_sacred"], {"27052": 3, "19052": 3})
        finally:
            tmp.cleanup()

        # ---- 技能一键升阶（信物，PopupBox_RapidAdvancement 技能页）+ 非法/不足 + 英雄+技能混合
        tmp, state, p = new_state()
        try:
            sk = next(s for s in p.skills if int(s["id"]) == 200065)
            self.assertEqual(int(sk["stage"]), 1)
            # 1阶→3阶：需 1+1=2 个 22065（避芒击惰信物）
            p.items["22065"] = 2
            sp_before, cu_before = int(p.skill_points), float(p.resources["7"]["stock"])
            r = game_logic.handle_message(state, make_frame(4739, 2, body(skills=[(200065, 3)])))
            self.assertEqual([x.msg_type for x in r], [552, 4740], [x.note for x in r])
            self.assertEqual(r[1].note, "one-click-level-up")
            self.assertEqual(int(sk["stage"]), 3)
            self.assertEqual(int(sk["level"]), 1)  # 技能等级不变（1024 才是等级）
            self.assertEqual(player_data.item_count(p, 22065), 0)
            self.assertEqual(int(p.skill_points), sp_before)
            self.assertEqual(float(p.resources["7"]["stock"]), cu_before)
            self.assertEqual(p.skill_cost_sacred["200065"], {"22065": 2})
            # 越界/未找到/回退
            r = game_logic.handle_message(state, make_frame(4739, 3, body(skills=[(200065, 6)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_AIM_LEVEL"))
            r = game_logic.handle_message(state, make_frame(4739, 4, body(skills=[(999999, 2)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(4739, 5, body(skills=[(200065, 3)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_AIM_LEVEL"))  # 已 3 阶
            # 3阶→4阶需 2 个信物，只给 1 → 预校验失败不扣
            p.items["22065"] = 1
            r = game_logic.handle_message(state, make_frame(4739, 6, body(skills=[(200065, 4)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            self.assertEqual(int(sk["stage"]), 3)
            self.assertEqual(player_data.item_count(p, 22065), 1)
            # 英雄 + 技能混合请求：16→4★（19016×2）+ 200065 3阶→4阶（22065×2）
            p.items["19016"] = 2
            p.items["22065"] = 2
            r = game_logic.handle_message(
                state,
                make_frame(4739, 7, body(heroes=[(16, 4)], skills=[(200065, 4)])),
            )
            self.assertEqual(r[1].note, "one-click-level-up")
            self.assertEqual(int(next(h for h in p.heroes if h["id"] == 16)["star_level"]), 4)
            self.assertEqual(int(sk["stage"]), 4)
            self.assertEqual(player_data.item_count(p, 19016), 0)
            self.assertEqual(player_data.item_count(p, 22065), 0)
            self.assertEqual(p.skill_cost_sacred["200065"], {"22065": 4})
            # 目标不存在/回退
            r = game_logic.handle_message(state, make_frame(4739, 8, body(heroes=[(100, 2)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(4739, 9, body(heroes=[(16, 4)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_AIM_STAR"))
            r = game_logic.handle_message(state, make_frame(4739, 10, body(heroes=[(16, 6)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_AIM_STAR"))
            r = game_logic.handle_message(state, make_frame(4739, 11, body(skills=[(200065, 4)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_AIM_LEVEL"))
        finally:
            tmp.cleanup()

    def test_hero_exp_curve_migration_and_levelups(self):
        """Round 129（D11）：HeroLvConfigData 累计经验曲线 + 旧档迁移 + 升级/上限/属性点。

        官方客户端 Menu_HeroListN L1717-1827：`GetHeroLevel(heroId, data.exp)` 把 proto_Hero.exp
        当累计总经验，按 expNeed 迭代求 level/级内 exp/下一级需求；旧自建 flat 300 级内经验会让
        15/20/30 级经验条都显示 0/300。迁移后新档：Lv20=137,400、Lv15=64,400、Lv10=27,900。
        """
        import json as _json
        import tempfile
        from dataclasses import asdict

        def new_state():
            tmp = tempfile.TemporaryDirectory()
            store = player_data.PlayerStore(tmp.name)
            st = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(st, make_frame(108, 1, login))
            return tmp, st, st.player

        tmp, state, p = new_state()
        try:
            lv = {int(h["id"]): (int(h["level"]), int(h["exp"])) for h in p.heroes}
            self.assertEqual(lv[14], (20, 137400))
            self.assertEqual(lv[18], (20, 137400))
            self.assertEqual(lv[16], (15, 64400))
            self.assertEqual(lv[4], (10, 27900))
            self.assertEqual(int(p.hero_exp_version), 1)
            h16 = next(h for h in p.heroes if h["id"] == 16)
            # 累计 +300：64,400→64,700 不升级；再 +10,000 → 74,700 ≥ Lv16 门槛 74,400
            ok, err, info = player_data.add_hero_exp(p, 16, 300)
            self.assertTrue(ok)
            self.assertEqual((int(h16["level"]), int(h16["exp"])), (15, 64700))
            self.assertEqual((info["levelFrom"], info["levelTo"], info["exp"]), (15, 15, 64700))
            ok, err, info = player_data.add_hero_exp(p, 16, 10000)
            self.assertTrue(ok)
            self.assertEqual((int(h16["level"]), int(h16["exp"])), (16, 74700))
            self.assertEqual((info["levelFrom"], info["levelTo"]), (15, 16))
            # 连跨多级：hero 14 Lv20 137,400 +30,000 → 167,400 = Lv21；再 +880,000 → 1,047,400 = Lv30
            h14 = next(h for h in p.heroes if h["id"] == 14)
            ok, err, info = player_data.add_hero_exp(p, 14, 30000)
            self.assertTrue(ok)
            self.assertEqual((int(h14["level"]), int(h14["exp"])), (21, 167400))
            ok, err, info = player_data.add_hero_exp(p, 14, 880000)
            self.assertTrue(ok)
            self.assertEqual((int(h14["level"]), int(h14["exp"])), (30, 1047400))
            self.assertEqual(int(h14.get("attr_point", 0)), 30)  # 初始 Lv20=20 → 跨 Lv30 +10
            # 连续跨级 + 每 10 级 attr_point：hero 4 Lv10 27,900 → +109,500 = 137,400 = Lv20
            h4 = next(h for h in p.heroes if h["id"] == 4)
            ok, err, info = player_data.add_hero_exp(p, 4, 109500)
            self.assertTrue(ok)
            self.assertEqual((int(h4["level"]), int(h4["exp"])), (20, 137400))
            self.assertEqual(int(h4.get("attr_point", 0)), 20)  # 初始 Lv10=10 → 跨 Lv20 +10
            # Lv50 上限：hero 18 设 49 级 exp=25,197,400 → +3,500,000 → Lv50 cap 28,697,400
            h18 = next(h for h in p.heroes if h["id"] == 18)
            h18["level"] = 49
            h18["exp"] = 25197400
            ok, err, info = player_data.add_hero_exp(p, 18, 3500000)
            self.assertTrue(ok)
            self.assertEqual((int(h18["level"]), int(h18["exp"])), (50, 28697400))
            self.assertEqual(int(h18.get("attr_point", 0)), 30)  # 初始 Lv20=20 → 跨 Lv50 +10
            ok, err, info = player_data.add_hero_exp(p, 18, 1)
            self.assertFalse(ok)
            self.assertEqual(err, "HERO_LEVEL_MAX")
            self.assertEqual(int(h18["exp"]), 28697400)
            # 存档保持
            state.store.save(p)
            reloaded = player_data.PlayerStore(tmp.name).get_or_create(7116277387, "x")
            r16 = next(h for h in reloaded.heroes if h["id"] == 16)
            self.assertEqual((int(r16["level"]), int(r16["exp"])), (16, 74700))
            # 旧档迁移（模拟旧版本存档：hero_exp_version=0，hero 16 Lv15 exp=250 级内经验）
            data = asdict(p)
            data["hero_exp_version"] = 0
            for h in data["heroes"]:
                if int(h["id"]) == 16:
                    h["level"] = 15
                    h["exp"] = 250
            save_path = player_data.Path(tmp.name) / "players" / "player-7116277387.json"
            save_path.write_text(_json.dumps(data, ensure_ascii=False), encoding="utf-8")
            legacy = player_data.PlayerStore(tmp.name).get_or_create(7116277387, "x")
            l16 = next(h for h in legacy.heroes if h["id"] == 16)
            self.assertEqual(int(legacy.hero_exp_version), 1)
            self.assertEqual((int(l16["level"]), int(l16["exp"])), (15, 64650))  # 64,400 + 250
            self.assertEqual(player_data.hero_level_from_exp(int(l16["exp"])), 15)
            # 幂等
            self.assertFalse(player_data.migrate_hero_exp(legacy))
            self.assertEqual(int(next(h for h in legacy.heroes if h["id"] == 16)["exp"]), 64650)
            # 旧档迁移后仍正常升级
            ok, err, info = player_data.add_hero_exp(legacy, 16, 10000)  # 64,650+10,000=74,650 → Lv16
            self.assertTrue(ok)
            self.assertEqual((int(l16["level"]), int(l16["exp"])), (16, 74650))
        finally:
            tmp.cleanup()

    def test_all_recruit_pools_and_milestone(self):
        """24 个卡池逐一验证（币种/道具扣费、通用池 5 抽保底新英雄 / 10 抽保底 featured；
        Round 140 规则表池按官方 f39：600/15/16 每 5 抽传奇、19 每 10 抽史诗或传奇且不再通用 5 抽/10 连 featured）
        + 帝国币/金币接近无限 + 各池招募券 + userAttr.milestoneInfo(62)（奖池预览）。
        """
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # 帝国币/金币接近无限；卡池专用招募券补足
            self.assertEqual(int(p.coins[str(player_data.COIN_SILVER)]), player_data.NEAR_INFINITE_COIN)
            self.assertEqual(int(p.coins[str(player_data.COIN_DIAMOND)]), player_data.NEAR_INFINITE_COIN)
            for iid in (2005, 2025, 39002, 39003):
                self.assertEqual(player_data.item_count(p, iid), 9999)

            # userAttr.milestoneInfo(62)：按官方 552_004 形状：18 challengeInfo + 16 allianceChallengeInfo
            ua = proto.as_dict(player_data.build_user_attr(p))
            self.assertIn(62, ua)
            mi = proto.as_dict(proto.first_bytes(ua, 62) or b"")
            infos = [proto.as_dict(x) for x in mi.get(6, [])]
            self.assertEqual(len(infos), 18)
            self.assertEqual(
                [proto.first_varint(x, 1) for x in infos],
                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 40, 41, 50, 51],
            )
            self.assertEqual(
                [proto.first_varint(x, 2) for x in infos],
                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 7, 7, 13, 13],
            )
            self.assertEqual(
                (proto.first_varint(infos[0], 1), proto.first_varint(infos[0], 2)), (1, 1)
            )
            group0 = proto.as_dict(proto.first_bytes(infos[0], 3) or b"")
            cond0 = proto.as_dict(proto.first_bytes(group0, 2) or b"")
            self.assertEqual(proto.first_varint(cond0, 2), 185)
            self.assertEqual(proto.first_varint(group0, 7), 1)
            # challenge 14: conditionType 187 / confValue 3（官方 552_004 特例）
            grp14 = proto.as_dict(proto.first_bytes(infos[13], 3) or b"")
            cond14 = proto.as_dict(proto.first_bytes(grp14, 2) or b"")
            self.assertEqual(proto.first_varint(cond14, 2), 187)
            self.assertEqual(proto.first_varint(cond14, 12), 3)
            # readMilestoneId=0；zoneChallengeCanClaimRewardCount=14；allianceChallengeInfo 16 条
            self.assertEqual(proto.first_varint(mi, 7, 0), 0)
            self.assertEqual(proto.first_varint(mi, 9, 0), 14)
            allies = [proto.as_dict(x) for x in mi.get(10, [])]
            self.assertEqual(len(allies), 16)
            self.assertEqual(
                [proto.first_varint(x, 1) for x in allies],
                [101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 129, 135, 139],
            )
            self.assertEqual(
                [proto.first_varint(x, 2) for x in allies],
                [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 13, 7, 13],
            )

            # 1288：17 个活动池 + 3 个赛季卡包；durationTime 以“小时”下发（避免显示 215999 天）
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            f = proto.as_dict(next(x for x in r if x.msg_type == 1288).body)
            pools = {
                proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in f.get(1, [])
            }
            # Round 64：field5 单条 SeasonCardInfo 承载 on_shelf=201；R141 英杰池改为官方 500；
            # R144 新增 26 个官方心愿池（319..549）；R168 新增 5 个复刻池（411/412/413/511/513）→ field1 共 51 条（另 field5 单条 201）
            card5 = proto.as_dict(proto.first_bytes(f, 5) or b"")
            self.assertEqual(len(pools), 51)  # 22 活动/复刻池 + 2 赛季池(202/203) + 传奇英杰池(500) + 26 心愿池
            self.assertEqual(proto.first_varint(pools[5], 4), 720)  # 30 天
            self.assertEqual(proto.first_varint(pools[15], 4), 120)  # 潜龙出渊 5 天
            self.assertEqual(proto.first_varint(pools[600], 4), 168)  # 万里江山 7 天
            # Round 136：池 19 新人特选官方 f39“奖池持续时间为服务器开启后30天内”→ 720h（旧 168h 不符）
            self.assertEqual(proto.first_varint(pools[19], 4), 720)
            self.assertEqual(hero_recruit.POOL_DURATION_HOURS[19], 720)
            # 问鼎卡包(201) 由 field5 单条 SeasonCardInfo 承载（packageId=10201）
            self.assertEqual(
                (
                    proto.first_varint(card5, 1),
                    proto.first_varint(card5, 2),
                    proto.first_varint(card5, 4),
                ),
                (201, 1, 10201),
            )
            self.assertTrue({202, 203}.issubset(set(pools)))

            # 25 个卡池（含官方 500 传奇英杰池；R144 新增 26 个官方心愿池由 WishRecruitRound144Tests 单独覆盖）
            # 逐一：5 连必得新英雄；10 连必得 featured；按配置扣对应币种/道具
            # 英杰池 500 规则不同（2055 券、优先未拥有英杰、激活 isCollectorHero），由
            # test_yingjie_pool_700_recruit_uses_ticket_and_activates_collector 单独覆盖。
            self.assertEqual(len(hero_recruit.POOL_COST_CFG), 56)
            self.assertEqual(set(hero_recruit.POOL_COST_CFG), set(hero_recruit.POOL_GROUP))
            ticket_ids = (2005, 2025, 39002)

            def fresh() -> player_data.Player:
                return player_data.Player(
                    uid=7116277387,
                    openid="cfdg_x",
                    name="本地领主",
                    castle_level=4,
                    power=166998,
                    civil_age=1,
                    civil_type=1,
                )

            def snapshot(q: player_data.Player):
                return (
                    {k: int(q.coins[k]) for k in ("15", "1")},
                    float(q.resources["7"]["stock"]),
                    {iid: player_data.item_count(q, iid) for iid in ticket_ids},
                )

            def check_paid(q, pid, count, snap) -> None:
                rule = hero_recruit.pool_cost_rule(pid)
                price = hero_recruit.pool_cost(pid, count)
                before_coin, before_copper, before_tickets = snap
                if "coin" in rule:
                    key = str(rule["coin"])
                    self.assertEqual(int(q.coins[key]), before_coin[key] - price)
                elif "resource" in rule:
                    self.assertAlmostEqual(
                        float(q.resources[str(rule["resource"])]["stock"]),
                        before_copper - price,
                        places=1,
                    )
                else:
                    iid = rule["item"]
                    self.assertEqual(
                        player_data.item_count(q, iid), before_tickets[iid] - price
                    )

            for pid in sorted(hero_recruit.POOL_GROUP):
                if pid == hero_recruit.YINGJIE_POOL_ID:
                    continue
                if pid in hero_recruit.WISH_POOL_IDS:
                    # Round 144：心愿池走心愿积分/保底逻辑（无通用 5 抽/10 连自建保底），由
                    # WishRecruitRound144Tests 覆盖抽卡/保底/领奖；此处跳过通用池断言。
                    continue
                # 5 连：保底至少 1 名新英雄
                q = fresh()
                snap = snapshot(q)
                info5 = hero_recruit.recruit_hero(q, {1: [pid], 2: [2], 7: [0], 8: [1]})
                self.assertEqual(info5["count"], 5)
                if pid in hero_recruit.RULE_POOL_IDS and pid not in hero_recruit.FIVE_PITY_LEGEND_POOLS:
                    # Round 140：池 19 官方规则为「10次必赠史诗或传奇」（非 5 抽保底）→ 5 连不再强制出英雄。
                    # 其 10 抽保底与阈值−1 由 test_round140_pool_rules_and_thresholds 覆盖。
                    pass
                else:
                    self.assertTrue(info5["new_heroes"], f"pool {pid} 5连未出新英雄")
                check_paid(q, pid, 5, snap)
                for hid in info5["new_heroes"]:
                    h = next(x for x in q.heroes if int(x["id"]) == int(hid))
                    self.assertGreaterEqual(len(h["skills"]), 2)
                    for sid in h["skills"]:
                        self.assertTrue(any(int(sk["id"]) == int(sid) for sk in q.skills))
                # 10 连：必得 featured 英雄
                q2 = fresh()
                snap2 = snapshot(q2)
                owned_before = {int(h["id"]) for h in q2.heroes}
                info10 = hero_recruit.recruit_hero(q2, {1: [pid], 2: [3], 7: [0], 8: [1]})
                self.assertEqual(info10["count"], 10)
                featured = hero_recruit._featured_hero(pid)
                if pid in hero_recruit.TEN_PITY_EPIC_POOLS:
                    # Round 140：池 19 官方 UI「10次必赠史诗或传奇」→ 第 10 抽必得史诗/传奇英雄卡
                    # （不再把第 1 抽强改成 featured 英雄 12；_ensure_card 未拥有优先）。
                    tenth = [int(i) for i, _n in info10["pulls"][9]]
                    self.assertTrue(
                        any(
                            (1000 <= i <= 1999) or (19000 <= i <= 19999) or (80000 <= i <= 80099)
                            for i in tenth
                        ),
                        f"pool {pid} 10连第10抽未出史诗/传奇英雄卡: {tenth}",
                    )
                    self.assertTrue(info10["new_heroes"], f"pool {pid} 10连第10抽未出新英雄")
                else:
                    # featured 已拥有时（如孙武 14）保底卡会转成信物 19000+heroId；
                    # 未拥有时直接出英雄卡（新英雄加入列表）。
                    got_featured = (
                        featured in info10["new_heroes"]
                        or any(1000 + featured in [i for i, _ in pull] for pull in info10["pulls"])
                        or any(19000 + featured in [i for i, _ in pull] for pull in info10["pulls"])
                        or (featured in owned_before and bool(info10["new_heroes"]))
                    )
                    self.assertTrue(got_featured, f"pool {pid} 10连未出 featured {featured}")
                check_paid(q2, pid, 10, snap2)

    def test_user_attr_world_fields(self):
        """世界地图/打野相关 RootAttr 字段：lordEnergyInfo(4)、monsterInfo(81)、seasonData(96)、milestoneInfo(62)
        且 RootAttrNtf 体积保持精简（≤ 50KB，防止候选字段膨胀导致登录 552 解析失败）。"""
        p = player_data.Player(uid=7116277387, openid="cfdg_x", name="本地领主")
        raw = player_data.build_root_attr_ntf(p)
        self.assertLess(len(raw), 50_000)
        root = proto.as_dict(proto.first_bytes(proto.as_dict(raw), 1) or b"")
        ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
        # lordInfo(18).lordEnergyInfo(4)：体力 100
        lord = proto.as_dict(proto.first_bytes(ua, 18) or b"")
        energy = proto.as_dict(proto.first_bytes(lord, 4) or b"")
        self.assertEqual(proto.first_varint(energy, 1), 100)
        # monsterInfo(81)：field1 是 message，不能写 bool；这里只写 field2(bool)
        monster = proto.as_dict(proto.first_bytes(ua, 81) or b"")
        self.assertNotIn(1, monster)  # 防回归：field1 只能嵌套消息
        self.assertEqual(proto.first_varint(monster, 2, 1), 0)
        # seasonData(96)：seasonId/storyId/showSeasonId
        season = proto.as_dict(proto.first_bytes(ua, 96) or b"")
        self.assertEqual(
            (
                proto.first_varint(season, 3, 0),
                proto.first_varint(season, 4, 0),
                proto.first_varint(season, 13, 0),
            ),
            (10087, 6003, 10087),
        )
        # milestoneInfo(62)：18 challengeInfo + 16 allianceChallengeInfo（官方 552_004 形状）
        mi = proto.as_dict(proto.first_bytes(ua, 62) or b"")
        self.assertEqual(len(mi.get(6, [])), 18)
        self.assertEqual(len(mi.get(10, [])), 16)
        # sceneUserAttr.monsterInfo(27).commonMonster.curMaxLevel：打野搜索面板
        # “当前最高可挑战:” 的真实数据源（不是 1043.reqLevel）。按最强队伍战力计算。
        import hero_hunt

        root_all = proto.as_dict(proto.first_bytes(proto.as_dict(raw), 1) or b"")
        scene = proto.as_dict(proto.first_bytes(root_all, 9) or b"")
        mon = proto.as_dict(proto.first_bytes(scene, 27) or b"")
        common = proto.as_dict(proto.first_bytes(mon, 1) or b"")
        power = hero_hunt._best_team_power(p)
        expected = max(
            (
                hero_hunt.monster_def(c).level
                for _e, c, _x, _y in hero_hunt.monster_spawns()
                if power >= hero_hunt.monster_def(c).power
            ),
            default=0,
        )
        self.assertEqual(proto.first_varint(common, 2, 0), expected)
        self.assertIn(expected, (0, 15, 30))
        # userAttr.worldInfo(6).monsterLevel(2)：同一数值也写入 worldInfo（官方 552 含 worldInfo）
        winfo = proto.as_dict(proto.first_bytes(ua, 6) or b"")
        self.assertEqual(proto.first_varint(winfo, 2, 0), expected)
        # sceneUserAttr.userSearchMonsterInfo(37)：打野搜索面板“当前最高可挑战:”候选源
        smi = proto.as_dict(proto.first_bytes(scene, 37) or b"")
        self.assertEqual(proto.first_varint(smi, 2, 0), expected)  # level
        self.assertEqual(proto.first_varint(smi, 4, 0), 1)  # rarity Normal
        self.assertEqual(proto.first_varint(smi, 3, 0), 102)  # armyType

    def test_hunt_respawn_boundary_300s_search_recommend(self):
        """Round 125（G8 刷新边界，自建规则 300s）：respawn_at_ms = 击杀+300s（DEFAULT_RESPAWN_SEC=300，
        CFDG_HUNT_RESPAWN_SEC 可覆盖）；+299999ms 搜索 1043 仍无该怪（3 怪，primary 变为下一只），
        +300000ms 已恢复（4 怪，primary 回到 9100000001）。"""
        import os as _os
        import tempfile
        from unittest import mock
        import hero_hunt

        self.assertEqual(hero_hunt.DEFAULT_RESPAWN_SEC, 300)
        self.assertEqual(hero_hunt.respawn_ms_from_env(), 300000)
        with mock.patch.dict(_os.environ, {"CFDG_HUNT_RESPAWN_SEC": "10"}):
            self.assertEqual(hero_hunt.respawn_ms_from_env(), 10000)

        def recommend_ids(raw: bytes) -> tuple[int, list[int]]:
            primary = 0
            ids: list[int] = []
            for f, w, v in proto.parse(raw):
                if f == 2 and w == 0:
                    primary = v
                elif f == 3 and w == 2:
                    for f2, w2, v2 in proto.parse(v):
                        if f2 == 1 and w2 == 2:
                            for f3, w3, v3 in proto.parse(v2):
                                if f3 == 2 and w3 == 2:
                                    for f4, w4, v4 in proto.parse(v3):
                                        if f4 == 1 and w4 == 0:
                                            ids.append(v4)
            return primary, ids

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            hstore = hero_hunt.HuntStore(_os.path.join(tmp, "hunt_state.json"))
            kill_ms = 1_800_000_000_000
            respawn_ms = kill_ms + hero_hunt.DEFAULT_RESPAWN_SEC * 1000
            hs = hstore.get(state.uid)
            hs["dead"] = {
                "9100000001": {
                    "conf_id": 211,
                    "killed_at_ms": kill_ms,
                    "respawn_at_ms": respawn_ms,
                }
            }
            hstore.save(state.uid, hs)
            with mock.patch.object(hero_hunt, "default_store", return_value=hstore):
                # +4:59.999：仍 dead → 3 怪、无 9100000001、primary=9100000003
                raw_early = hero_hunt.handle_search_map_entity(
                    p, state.uid, b"", now_ms=respawn_ms - 1
                )
                primary, ids = recommend_ids(raw_early)
                self.assertEqual(primary, 9100000003)
                self.assertEqual(sorted(ids), [9100000000, 9100000002, 9100000003])
                self.assertNotIn(9100000001, ids)
                # +5:00.000：恢复 → 4 怪、含 9100000001、primary=9100000001
                raw_due = hero_hunt.handle_search_map_entity(
                    p, state.uid, b"", now_ms=respawn_ms
                )
                primary2, ids2 = recommend_ids(raw_due)
                self.assertEqual(primary2, 9100000001)
                self.assertEqual(
                    sorted(ids2), [9100000000, 9100000001, 9100000002, 9100000003]
                )
                self.assertGreater(len(raw_due), len(raw_early))

    def test_change_entity_action_1182_hunt_settlement(self):
        """1182 ChangeEntityAction 真实行军（Round 68）：1183(march id) 立即回；到达时刻才结算 1028+994+1415+552。"""
        import os as _os
        import tempfile
        from unittest import mock
        import hero_hunt

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            before = {int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0))) for h in p.heroes}
            hstore = hero_hunt.HuntStore(_os.path.join(tmp, "hunt_state.json"))
            monster_id = 9_100_000_000  # world.monster_entity_id(0)（conf 12, Lv15）
            # 实机 1182 body：entityList{2:presetTeamId=1} + entityAction{1:2,2:{1:monsterId}} + extraMsg
            body = (
                proto.message(6, proto.vint(2, 1))
                + proto.message(
                    3,
                    proto.vint(1, hero_hunt.ACTION_FIGHT_ENTITY)
                    + proto.message(2, proto.vint(1, monster_id)),
                )
                + proto.vint(7, 0)
                + proto.string(8, "v1:0;0;0;0;0;0")
            )
            with mock.patch.object(hero_hunt, "default_store", return_value=hstore):
                replies = game_logic.handle_message(state, make_frame(1182, 10, body))
                # 阶段 1：回 1183（行军被接受）+ 552（Round 76：userAttr.marchInfo 注册行军，
                # 客户端点选部队不再 “Cant find army”）+ 994/1415 推送 WET_Army(4) 行军实体（Round 70）；
                # 不立即结算/不给奖励、不杀怪
                self.assertEqual([r.msg_type for r in replies], [1183, 552, 994, 1415])
                res = proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 4) or b"")
                march_entity = proto.first_varint(res, 1, 0)
                self.assertGreater(march_entity, 0)
                self.assertNotEqual(march_entity, monster_id)
                self.assertEqual(proto.first_varint(res, 2, 0), 1)  # presetTeamId
                self.assertEqual(proto.first_varint(res, 3, 0), 0)  # ret=0
                # Round 76：552.rootAttr.userAttr.marchInfo(48) 含本次行军（id=marchId）
                root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1) or b"")
                uattr = proto.as_dict(proto.first_bytes(root, 1) or b"")
                minfo = proto.as_dict(proto.first_bytes(uattr, 48) or b"")
                self.assertTrue(bool(proto.first_varint(minfo, 4001, 0)))  # march_is_cleared
                mentries = [proto.as_dict(x) for x in minfo.get(1, [])]
                self.assertEqual(len(mentries), 1)
                self.assertEqual(proto.first_varint(mentries[0], 1), march_entity)
                self.assertEqual(
                    [proto.first_varint(proto.as_dict(x), 1) for x in mentries[0].get(2, [])],
                    [14, 18, 16],
                )
                msold = proto.as_dict(proto.first_bytes(mentries[0], 3) or b"")
                self.assertEqual(
                    (
                        proto.first_varint(msold, 1),
                        proto.first_varint(msold, 2),
                        proto.first_varint(msold, 8),
                    ),
                    (101001003, 1500, 1500),
                )
                self.assertEqual(proto.first_varint(mentries[0], 6), 1)  # active
                self.assertEqual(proto.first_varint(mentries[0], 13), 22)  # MA_FightMonster
                # Round 76：sceneUserAttr.armies(4 proto_SelfArmyAttr) 含本次行军
                # （客户端 ArmyDataUtil 读 sceneUserAttr.armies 查找行军中部队）
                sattr = proto.as_dict(proto.first_bytes(root, 9) or b"")
                self.assertTrue(bool(proto.first_varint(sattr, 4004, 0)))  # armies_is_cleared
                armies = [proto.as_dict(x) for x in sattr.get(4, [])]
                self.assertEqual([proto.first_varint(a, 1) for a in armies], [march_entity])
                a_attr = proto.as_dict(proto.first_bytes(armies[0], 2) or b"")
                self.assertEqual(proto.first_varint(a_attr, 1), march_entity)  # armyId
                self.assertEqual(proto.first_varint(a_attr, 9), 1)  # armyState=MS_Moving
                # 994 full：包含 WET_Army(4) 实体 entityId=marchId、army 组件(4)/position(206)
                full = proto.as_dict(replies[2].body)
                ents = [proto.as_dict(e) for e in full.get(3, [])]
                march_ent = next(
                    (e for e in ents if proto.first_varint(e, 1, 0) == march_entity), None
                )
                self.assertIsNotNone(march_ent, "march WET_Army entity missing in 994 full")
                self.assertEqual(proto.first_varint(march_ent, 2, 0), 4)  # WET_Army
                compat = proto.as_dict(proto.first_bytes(march_ent, 51) or b"")
                self.assertIn(4, compat)  # army component
                self.assertIn(206, compat)  # position component
                # 1415 field1 may be packed varints
                view_d = proto.as_dict(replies[3].body)
                packed = view_d.get(1)
                if isinstance(packed, list):
                    packed = packed[0] if packed else b""
                ids: list[int] = []
                if packed:
                    pos = 0
                    while pos < len(packed):
                        v, pos = proto.read_varint(packed, pos)
                        ids.append(int(v))
                self.assertIn(march_entity, ids)
                self.assertIn(monster_id, ids)
                saved = hstore.get(state.uid)
                marches = hero_hunt.pending_marches(saved)
                self.assertEqual(len(marches), 1)
                m = marches[0]
                self.assertEqual(int(m["marchId"]), march_entity)
                self.assertEqual(int(m["targetEntity"]), monster_id)
                self.assertGreaterEqual(int(m["costTime"]), 1)
                self.assertEqual(int(m["arriveAt"]) - int(m["startedAt"]), int(m["costTime"]) * 1000)
                self.assertNotIn(monster_id, hero_hunt.dead_entity_ids(saved))
                after_start = {
                    int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0))) for h in p.heroes
                }
                self.assertEqual(before, after_start)
                # 阶段 2：未到 arriveAt 前不结算
                early = hero_hunt.advance_due_marches(p, state.uid, now_ms=int(m["arriveAt"]) - 1)
                self.assertEqual(early, [])
                # 阶段 3：到达时刻结算 → 1028 奖励 / 994 删除 / 1415 列表 / 552
                arrived = hero_hunt.advance_due_marches(p, state.uid, now_ms=int(m["arriveAt"]))
                self.assertEqual(len(arrived), 1)
                _m, outcome, notes = arrived[0]
                self.assertTrue(outcome.ok and outcome.won)
                self.assertEqual(int(outcome.march_id), march_entity)
                types = [n.msg_type for n in notes]
                for need in (1028, 994, 1415, 552):
                    self.assertIn(need, types, types)
                # 到达后：怪物死亡、行军列表清空、英雄经验/等级变化、奖励物品
                saved2 = hstore.get(state.uid)
                self.assertEqual(hero_hunt.pending_marches(saved2), [])
                # Round 76：到达后 552 的 marchInfo 清空（仅 is_cleared，无条目）
                root2 = proto.as_dict(
                    proto.first_bytes(proto.as_dict(player_data.build_root_attr_ntf(p)), 1) or b""
                )
                uattr2 = proto.as_dict(proto.first_bytes(root2, 1) or b"")
                minfo2 = proto.as_dict(proto.first_bytes(uattr2, 48) or b"")
                self.assertTrue(bool(proto.first_varint(minfo2, 4001, 0)))
                self.assertEqual(minfo2.get(1, []), [])
                sattr2 = proto.as_dict(proto.first_bytes(root2, 9) or b"")
                self.assertTrue(bool(proto.first_varint(sattr2, 4004, 0)))
                self.assertEqual(sattr2.get(4, []), [])
                self.assertIn(monster_id, hero_hunt.dead_entity_ids(saved2))
                after = {int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0))) for h in p.heroes}
                self.assertNotEqual(before, after)
                reward = next(n for n in notes if n.msg_type == 1028)
                for iid in (2020, 2021, 7003):
                    self.assertIn(proto.varint(iid), reward.body)
                del_ntf = next(n for n in notes if n.msg_type == 994)
                self.assertIn(proto.varint(monster_id), del_ntf.body)

    def test_change_entity_action_1182_recall_cancels_march(self):
        """Round 77（G4）：撤回/回城 = 1182 actionType=EA_Return(7) → 取消 pending march，
        不结算/不杀怪/不发奖励，推 1183 + 994 deleteInfo + 1415 + 552（清空 marchInfo/armies）。"""
        import os as _os
        import tempfile
        from unittest import mock
        import hero_hunt

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            hstore = hero_hunt.HuntStore(_os.path.join(tmp, "hunt_state.json"))
            monster_id = 9_100_000_000
            body = (
                proto.message(6, proto.vint(1, 0) + proto.vint(2, 1))
                + proto.message(
                    3,
                    proto.vint(1, hero_hunt.ACTION_FIGHT_ENTITY)
                    + proto.message(2, proto.vint(1, monster_id)),
                )
                + proto.vint(7, 0)
                + proto.string(8, "v1:0;0;0;0;0;0")
            )
            with mock.patch.object(hero_hunt, "default_store", return_value=hstore):
                replies = game_logic.handle_message(state, make_frame(1182, 10, body))
                self.assertEqual([r.msg_type for r in replies], [1183, 552, 994, 1415])
                march_id = proto.first_varint(
                    proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 4) or b""),
                    1,
                    0,
                )
                self.assertTrue(hero_hunt.pending_marches(hstore.get(state.uid)))
                before = {
                    int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0)))
                    for h in p.heroes
                }
                # 客户端“回城/撤回”按钮：1182 actionType=EA_Return(7)，entityList entityId=marchId
                recall = (
                    proto.message(6, proto.vint(1, march_id) + proto.vint(2, 1))
                    + proto.message(3, proto.vint(1, 7))
                    + proto.vint(7, 0)
                    + proto.string(8, "v1:0;0;0;0;0;0")
                )
                rr = game_logic.handle_message(state, make_frame(1182, 11, recall))
                self.assertEqual(
                    [r.msg_type for r in rr], [1183, 994, 1415, 552], [r.note for r in rr]
                )
                res = proto.as_dict(proto.first_bytes(proto.as_dict(rr[0].body), 4) or b"")
                self.assertEqual(
                    (proto.first_varint(res, 1, 0), proto.first_varint(res, 3, 0)), (march_id, 0)
                )
                # 取消后：pending 清空、怪物未死、无奖励、无经验、到达时刻不结算
                self.assertEqual(hero_hunt.pending_marches(hstore.get(state.uid)), [])
                self.assertNotIn(monster_id, hero_hunt.dead_entity_ids(hstore.get(state.uid)))
                self.assertEqual(
                    hero_hunt.advance_due_marches(p, state.uid, now_ms=10**13), []
                )
                after = {
                    int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0)))
                    for h in p.heroes
                }
                self.assertEqual(before, after)
                # 552 已清空 marchInfo(48) / sceneUserAttr.armies(4)
                root = proto.as_dict(proto.first_bytes(proto.as_dict(rr[3].body), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                mi = proto.as_dict(proto.first_bytes(ua, 48) or b"")
                self.assertTrue(bool(proto.first_varint(mi, 4001, 0)))
                self.assertEqual(mi.get(1, []), [])
                sa = proto.as_dict(proto.first_bytes(root, 9) or b"")
                self.assertTrue(bool(proto.first_varint(sa, 4004, 0)))
                self.assertEqual(sa.get(4, []), [])
                # 994 是 deleteInfo 且含 marchId
                self.assertIn(proto.varint(march_id), rr[1].body)
                # 再次撤回（无 pending）→ 仅 1183 ret=0 noop
                # Round 80：EA_Retreat(5) 同义——再次出征后用 actionType=5 撤回，同样取消 pending
                rr3 = game_logic.handle_message(state, make_frame(1182, 13, body))
                self.assertEqual([r.msg_type for r in rr3], [1183, 552, 994, 1415])
                march_id2 = proto.first_varint(
                    proto.as_dict(proto.first_bytes(proto.as_dict(rr3[0].body), 4) or b""),
                    1,
                    0,
                )
                self.assertNotEqual(march_id2, march_id)
                retreat = (
                    proto.message(6, proto.vint(1, march_id2) + proto.vint(2, 1))
                    + proto.message(3, proto.vint(1, 5))
                    + proto.vint(7, 0)
                    + proto.string(8, "v1:0;0;0;0;0;0")
                )
                rr4 = game_logic.handle_message(state, make_frame(1182, 14, retreat))
                self.assertEqual(
                    [r.msg_type for r in rr4], [1183, 994, 1415, 552], [r.note for r in rr4]
                )
                self.assertEqual(hero_hunt.pending_marches(hstore.get(state.uid)), [])
                self.assertNotIn(monster_id, hero_hunt.dead_entity_ids(hstore.get(state.uid)))
                rr2 = game_logic.handle_message(state, make_frame(1182, 15, recall))
                self.assertEqual([r.msg_type for r in rr2], [1183])
                self.assertEqual(rr2[0].note, "change-entity-action+recall-noop")

    def test_hero_skill_equip_hero_field_sent(self):
        """Round 90：proto_HeroSkill.equipHero(6)（装备该技能的英雄 id 列表）在
        userAttr.heroInfo.skill(13) 与 proto_Hero.skill(7) 两处下发（客户端 GetSkillNetInfo 读取）。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            learned = {}
            for raw in hi.get(13, []):
                m = proto.as_dict(raw)
                learned[proto.first_varint(m, 1)] = [int(x) for x in m.get(6, [])]
            self.assertEqual(learned.get(200065), [18])  # 曹操(18) 的 对酒当歌/技能 200065
            self.assertEqual(learned.get(200016), [14])  # 孙武(14) 的技能 200016
            raw18 = next(raw for raw in hi.get(1, []) if proto.first_varint(proto.as_dict(raw), 1) == 18)
            hero_skill_equip = {}
            for raw in proto.as_dict(raw18).get(7, []):
                m = proto.as_dict(raw)
                hero_skill_equip[proto.first_varint(m, 1)] = [int(x) for x in m.get(6, [])]
            self.assertEqual(hero_skill_equip.get(200065), [18])
            self.assertEqual(hero_skill_equip.get(200008), [18])

    def test_login_includes_marquee_ntf_and_notice_marquee_unlock(self):
        """Round 95（F5）：登录回复含 MarqueeNtf(551，GM 跑马灯 simpleText)；featureUnlock 含
        NFUE_NoticeMarquee(197)。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            replies = game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            mq = [r for r in replies if r.msg_type == 551]
            self.assertEqual(len(mq), 1)
            body = proto.as_dict(mq[0].body)
            self.assertIn(1, body)
            msg = proto.as_dict(proto.first_bytes(body, 1) or b"")
            self.assertEqual(proto.first_varint(msg, 1), 1)  # confId = MarqueeType.MT_GM
            self.assertIn("重返帝国", (proto.first_bytes(msg, 5) or b"").decode("utf-8"))
            self.assertEqual(proto.first_varint(msg, 6), 3)  # repeatCnt
            self.assertEqual(proto.first_varint(msg, 7), 6)  # timeInterval
            self.assertGreater(proto.first_varint(msg, 3), 0)  # marqueeId
            self.assertGreater(proto.first_varint(msg, 8), 0)  # startMillSec
            self.assertGreater(proto.first_varint(msg, 4), proto.first_varint(msg, 8))  # expire
            # featureUnlock(37): entries {1: featureId, 2: true}
            ua = proto.as_dict(player_data.build_user_attr(state.player))
            fu = proto.as_dict(proto.first_bytes(ua, 37) or b"")
            ids = [proto.first_varint(proto.as_dict(x), 1) for x in fu.get(1, [])]
            self.assertIn(197, ids)  # NFUE_NoticeMarquee
            self.assertIn(140, ids)

    def test_newbie_flow_1445_echoes_id_state_as_newbie_flow_s2c(self):
        """Round 96：1445/1446 是 NewBieFlow（C2S/S2C {1:int32 id, 2:int32 state}），
        不是 ShortInfo 订阅；R94 回 `{1: bytes}` 导致客户端按 int32 解码失败 →
        协议不一致(1446) 弹窗。现按 NewBieFlow_S2C 回显 id/state 作为 ACK。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            # 实机样本：{1: 212005, 2: 2}（R93/R96 打开 PopupBox_Video 时）
            replies = game_logic.handle_message(
                state, make_frame(1445, 2, proto.vint(1, 212005) + proto.vint(2, 2))
            )
            self.assertEqual([r.msg_type for r in replies], [1446])
            self.assertEqual(replies[0].note, "newbie-flow-ack")
            body = proto.as_dict(replies[0].body)
            self.assertEqual(proto.first_varint(body, 1), 212005)
            self.assertEqual(proto.first_varint(body, 2), 2)
            # 实机登录样本：{1: 1, 2: 1}
            replies = game_logic.handle_message(
                state, make_frame(1445, 3, proto.vint(1, 1) + proto.vint(2, 1))
            )
            body = proto.as_dict(replies[0].body)
            self.assertEqual(
                (proto.first_varint(body, 1), proto.first_varint(body, 2)), (1, 1)
            )

    def test_subscribe_entity_936_replies_own_player_brief(self):
        """Round 96（H10）：936 SubscribeEntity{1: uid, 2: allianceId, 3: notSubscribe}
        → 937 SubscribeEntity_S2C{1: SubscribeEntityArray{2: players}}；请求本角色 uid 时
        返回自己的 PlayerBriefData（name/portrait 等），修复空 937 导致
        PlayerAndAllianceShortInfoMgr.requestNetCallback 读 result.data.players 的 nil 报错。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            # 实机样本 180012000a058b8da7c11a：uid=p.uid, no alliance, notSubscribe=0
            req = (
                proto.packed_varints(1, [7116277387])
                + proto.packed_varints(2, [])
                + proto.vint(3, 0)
            )
            replies = game_logic.handle_message(state, make_frame(936, 4, req))
            self.assertEqual([r.msg_type for r in replies], [937])
            self.assertEqual(
                (replies[0].error_code, replies[0].note), (0, "subscribe-entity")
            )
            body = proto.as_dict(replies[0].body)
            self.assertIn(1, body)  # data 子消息必须存在
            data = proto.as_dict(proto.first_bytes(body, 1) or b"")
            players = data.get(2, [])
            self.assertEqual(len(players), 1)
            brief = proto.as_dict(players[0])
            self.assertEqual(proto.first_varint(brief, 1), 7116277387)
            self.assertEqual(
                (proto.first_bytes(brief, 3) or b"").decode("utf-8"), "本地领主"
            )
            self.assertEqual(proto.first_varint(brief, 9), state.player.civil_age)
            # 请求未知 uid → data 仍存在但 players 为空（不报 nil）
            replies = game_logic.handle_message(
                state, make_frame(936, 5, proto.packed_varints(1, [123456]) + proto.vint(3, 0))
            )
            data = proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 1) or b"")
            self.assertEqual(data.get(2, []), [])

    def test_use_item_178_coin_item_consumes_and_adds_currency(self):
        """Round 97（E3）：背包使用 7003「1帝国币」×1095（实机 16:26:54 样本
        178 body=6 08db3610c708）→ 179 + 552；道具 1095→0，CoinType 15（帝国币）
        1000000999→1000002094；存档/重登保持。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["7003"] = 1095
            p.coins["15"] = 1000000999
            # 实机请求：{1: 7003, 2: 1095}
            replies = game_logic.handle_message(
                state, make_frame(178, 2, proto.vint(1, 7003) + proto.vint(2, 1095))
            )
            self.assertEqual([r.msg_type for r in replies], [552, 179])
            self.assertTrue(replies[0].ntf)
            self.assertEqual(
                (replies[1].error_code, replies[1].note), (0, "use-item-coin")
            )
            body = proto.as_dict(replies[1].body)
            self.assertEqual(proto.first_varint(body, 1), 7003)
            self.assertEqual(proto.first_varint(body, 2), 1095)
            self.assertEqual(p.items["7003"], 0)
            self.assertEqual(p.coins["15"], 1000002094)
            # 552 RootAttrNtf：money 含新帝国币余额；itemInfo 不再包含 7003
            root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            money = proto.as_dict(proto.first_bytes(ua, 3) or b"")
            coins = {
                proto.first_varint(proto.as_dict(x), 1): proto.first_varint(proto.as_dict(x), 2)
                for x in money.get(10, [])
            }
            self.assertEqual(coins.get(15), 1000002094)
            items = proto.as_dict(proto.first_bytes(ua, 67) or b"")
            ids = [proto.first_varint(proto.as_dict(x), 1) for x in items.get(1, [])]
            self.assertNotIn(7003, ids)
            # 存档保持：重新加载后仍为道具 0 / 帝国币 1000002094
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.items.get("7003", 0), 0)
            self.assertEqual(reloaded.coins.get("15"), 1000002094)

    def test_use_item_178_partial_and_rejections(self):
        """Round 97（E3）：部分使用（7004 每份 10 帝国币 ×2 → +20）；0 数量 / 超量 /
        不支持道具均回 179 error_code=1 且不改存档。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["7004"] = 5
            p.coins["15"] = 1000
            replies = game_logic.handle_message(
                state, make_frame(178, 2, proto.vint(1, 7004) + proto.vint(2, 2))
            )
            self.assertEqual([r.msg_type for r in replies], [552, 179])
            self.assertEqual(p.items["7004"], 3)
            self.assertEqual(p.coins["15"], 1020)
            # 拒绝：0 数量
            replies = game_logic.handle_message(
                state, make_frame(178, 3, proto.vint(1, 7004) + proto.vint(2, 0))
            )
            self.assertEqual([r.msg_type for r in replies], [179])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NUMBER_INVALID"))
            # 拒绝：数量不足（只剩 3）
            replies = game_logic.handle_message(
                state, make_frame(178, 4, proto.vint(1, 7004) + proto.vint(2, 4))
            )
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(p.items["7004"], 3)
            # 拒绝：非货币类道具（2005 招募券不走通用 UseItem）
            replies = game_logic.handle_message(
                state, make_frame(178, 5, proto.vint(1, 2005) + proto.vint(2, 1))
            )
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_USE_UNSUPPORTED"))
            self.assertEqual(p.coins["15"], 1020)

    def test_use_item_178_copper_coin_items_consume_and_add_copper(self):
        """Round 115（E3）：背包使用铜币道具（ItemConfData type=79 / useType=2）——
        7008「1000铜币」×2 → 179 + 552、道具 3→1、coins['2'] 铜币 +2000；
        7007「100铜币」×1 → +100；7213「50000铜币」×2 → +100000；
        数量不足 → ITEM_NOT_ENOUGH 不改存档；type=80（2020 技术点数）仍 ITEM_USE_UNSUPPORTED；
        存档/重登保持。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["7008"] = 3
            p.items["7007"] = 1
            p.items["7213"] = 2
            p.items["30136"] = 5
            # 铜币与 RT_Copper 资源 #7 stock 互为镜像（settle_resources/重载会回写 coins[2]）
            p.coins["2"] = 1000
            p.resources["7"]["stock"] = 1000.0
            # 7008「1000铜币」×2
            replies = game_logic.handle_message(
                state, make_frame(178, 2, proto.vint(1, 7008) + proto.vint(2, 2))
            )
            self.assertEqual([r.msg_type for r in replies], [552, 179])
            self.assertTrue(replies[0].ntf)
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-copper-coin"))
            body = proto.as_dict(replies[1].body)
            self.assertEqual(proto.first_varint(body, 1), 7008)
            self.assertEqual(proto.first_varint(body, 2), 2)
            self.assertEqual(p.items["7008"], 1)
            self.assertEqual(p.coins["2"], 3000)
            # 552 RootAttrNtf：money 含新铜币余额（CoinType 2）；itemInfo 同步剩余 7008=1
            root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            money = proto.as_dict(proto.first_bytes(ua, 3) or b"")
            coins = {
                proto.first_varint(proto.as_dict(x), 1): proto.first_varint(proto.as_dict(x), 2)
                for x in money.get(10, [])
            }
            self.assertEqual(coins.get(2), 3000)
            items = proto.as_dict(proto.first_bytes(ua, 67) or b"")
            item_map = {
                proto.first_varint(proto.as_dict(x), 1): proto.first_varint(proto.as_dict(x), 2)
                for x in items.get(1, [])
            }
            self.assertEqual(item_map.get(7008), 1)
            # 7007「100铜币」×1；7213「50000铜币」×2 → +100000
            replies = game_logic.handle_message(
                state, make_frame(178, 3, proto.vint(1, 7007) + proto.vint(2, 1))
            )
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-copper-coin"))
            self.assertEqual(p.items["7007"], 0)
            self.assertEqual(p.coins["2"], 3100)
            replies = game_logic.handle_message(
                state, make_frame(178, 4, proto.vint(1, 7213) + proto.vint(2, 2))
            )
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-copper-coin"))
            self.assertEqual(p.items["7213"], 0)
            self.assertEqual(p.coins["2"], 103100)
            # 拒绝：数量不足（7008 只剩 1，请求 2）→ 不改存档
            replies = game_logic.handle_message(
                state, make_frame(178, 5, proto.vint(1, 7008) + proto.vint(2, 2))
            )
            self.assertEqual([r.msg_type for r in replies], [179])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(p.items["7008"], 1)
            self.assertEqual(p.coins["2"], 103100)
            # 拒绝：30136（type=83 活动代币）不走通用 UseItem → ITEM_USE_UNSUPPORTED，不改存档
            replies = game_logic.handle_message(
                state, make_frame(178, 6, proto.vint(1, 30136) + proto.vint(2, 1))
            )
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_USE_UNSUPPORTED"))
            self.assertEqual(p.items["30136"], 5)
            # 存档保持：重新加载后 7008=1 / 铜币 103100
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.items.get("7008", 0), 1)
            self.assertEqual(reloaded.coins.get("2"), 103100)

    def test_use_item_178_lord_skill_point_items_add_points_and_emit_lord_skill_info(self):
        """Round 115（E3）：背包使用 2020 技术点数 / 2021 文化点数 / 2022 传承点数
        （ItemConfData type=80、field5=1/2/3）→ 179 + 552；552 RootAttrNtf 的
        lordInfo(18).lordSkillInfo(3) 发出 techSkillPoints(6) / cultureSkillPoints(7) /
        focusSkillPoints(8)（客户端“发展方略”读取）；道具扣减、存档保持；
        超量 → ITEM_NOT_ENOUGH 不改存档；非 type=80 道具仍 ITEM_USE_UNSUPPORTED。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["2020"] = 19500
            p.items["2021"] = 19500
            p.items["2022"] = 5
            p.items["2005"] = 1

            def lord_skill_points(ntf_body: bytes) -> dict[str, int]:
                root = proto.as_dict(proto.first_bytes(proto.as_dict(ntf_body), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                li = proto.as_dict(proto.first_bytes(ua, 18) or b"")
                lsi = proto.as_dict(proto.first_bytes(li, 3) or b"")
                return {
                    "tech": proto.first_varint(lsi, 6, 0),
                    "culture": proto.first_varint(lsi, 7, 0),
                    "focus": proto.first_varint(lsi, 8, 0),
                }

            # 实机样本：178 body=7 10ac980108e40f = {1:2020, 2:19500}
            replies = game_logic.handle_message(
                state, make_frame(178, 2, proto.vint(1, 2020) + proto.vint(2, 19500))
            )
            self.assertEqual([r.msg_type for r in replies], [552, 179])
            self.assertTrue(replies[0].ntf)
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-lord-skill-point"))
            body = proto.as_dict(replies[1].body)
            self.assertEqual(proto.first_varint(body, 1), 2020)
            self.assertEqual(proto.first_varint(body, 2), 19500)
            self.assertEqual(p.items["2020"], 0)
            self.assertEqual(p.lord_skill_points.get("techSkillPoints"), 19500)
            self.assertEqual(
                lord_skill_points(replies[0].body), {"tech": 19500, "culture": 0, "focus": 0}
            )
            # 2021 文化点数×2 → cultureSkillPoints 2；2022 传承点数×5 → focusSkillPoints 5
            replies = game_logic.handle_message(
                state, make_frame(178, 3, proto.vint(1, 2021) + proto.vint(2, 2))
            )
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-lord-skill-point"))
            self.assertEqual(p.items["2021"], 19498)
            self.assertEqual(
                lord_skill_points(replies[0].body), {"tech": 19500, "culture": 2, "focus": 0}
            )
            replies = game_logic.handle_message(
                state, make_frame(178, 4, proto.vint(1, 2022) + proto.vint(2, 5))
            )
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-lord-skill-point"))
            self.assertEqual(p.items["2022"], 0)
            self.assertEqual(
                lord_skill_points(replies[0].body), {"tech": 19500, "culture": 2, "focus": 5}
            )
            # 拒绝：2020 已为 0，请求 1 → ITEM_NOT_ENOUGH 不改存档/点数
            replies = game_logic.handle_message(
                state, make_frame(178, 5, proto.vint(1, 2020) + proto.vint(2, 1))
            )
            self.assertEqual([r.msg_type for r in replies], [179])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(p.lord_skill_points.get("techSkillPoints"), 19500)
            # 拒绝：2005 招募券仍不走通用 UseItem
            replies = game_logic.handle_message(
                state, make_frame(178, 6, proto.vint(1, 2005) + proto.vint(2, 1))
            )
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_USE_UNSUPPORTED"))
            self.assertEqual(p.items["2005"], 1)
            # 存档保持：重新加载后点数池与道具一致
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.lord_skill_points.get("techSkillPoints"), 19500)
            self.assertEqual(reloaded.lord_skill_points.get("cultureSkillPoints"), 2)
            self.assertEqual(reloaded.lord_skill_points.get("focusSkillPoints"), 5)
            self.assertEqual(reloaded.items.get("2020", 0), 0)

    def test_lord_skill_260_learn_tree_exclusivity_and_lord_skill_info(self):
        """Round 116（H11）：发展方略 260 SetSkillGroup_C2S {1:skillId, 2:isFull} → 261 + 552。

        - 实机样本 178 之后：260 body=6 08c5d5031000 = {1:60101 野外集训, 2:0}；
        - 规则：点数累计不消耗（门槛 = story-1004 合并表 unlockPoints；R124 修正）、同级互斥、高阶需前置层、已发展拒绝；
        - 552 lordInfo(18).lordSkillInfo(3)：skillTreeGroup(5) 按树下发已发展节点
          （proto_TechSkill id/level/isEffet），techLevel(9)/cultureLevel(10) 按门槛推导；
        - 存档/重载保持。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.lord_skill_points = {"techSkillPoints": 500, "cultureSkillPoints": 19500}

            def state_of(ntf_body: bytes) -> dict:
                root = proto.as_dict(proto.first_bytes(proto.as_dict(ntf_body), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                li = proto.as_dict(proto.first_bytes(ua, 18) or b"")
                lsi = proto.as_dict(proto.first_bytes(li, 3) or b"")
                groups: dict[int, list[int]] = {}
                for g in lsi.get(5, []):
                    gd = proto.as_dict(g)
                    groups[proto.first_varint(gd, 1, 0)] = sorted(
                        proto.first_varint(proto.as_dict(s), 1, 0) for s in gd.get(2, [])
                    )
                return {
                    "tech": proto.first_varint(lsi, 6, 0),
                    "culture": proto.first_varint(lsi, 7, 0),
                    "techLevel": proto.first_varint(lsi, 9, 0),
                    "cultureLevel": proto.first_varint(lsi, 10, 0),
                    "groups": groups,
                }

            # 拒绝：技术点数 500 < 门槛 1000
            r = game_logic.handle_message(state, make_frame(260, 2, proto.vint(1, 50101) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [261])
            self.assertEqual((r[0].error_code, r[0].note), (1, "POINTS_NOT_ENOUGH"))
            # 拒绝：未知节点
            r = game_logic.handle_message(state, make_frame(260, 3, proto.vint(1, 99999) + proto.vint(2, 0)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_NOT_FOUND"))
            # 拒绝：跨层（未发展层 1 直接发展层 2 战时急救 60201）
            r = game_logic.handle_message(state, make_frame(260, 4, proto.vint(1, 60201) + proto.vint(2, 0)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "PRE_SKILL_NOT_LEARNED"))
            self.assertEqual(p.lord_skill_learned, {})
            # 成功：60101 野外集训（实机样本同一请求）
            r = game_logic.handle_message(state, make_frame(260, 5, proto.vint(1, 60101) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [552, 261])
            self.assertTrue(r[0].ntf)
            self.assertEqual((r[1].error_code, r[1].note), (0, "set-skill-group:60101"))
            self.assertEqual(p.lord_skill_learned, {"60101": 1})
            st = state_of(r[0].body)
            self.assertEqual(st["groups"], {2: [60101]})
            # 19500 ≥ 19000（story-1004 合并门槛 tier7，R124 修正）→ 层 7；500 < 1000 → 层 0
            self.assertEqual((st["cultureLevel"], st["techLevel"]), (7, 0))
            self.assertEqual((st["tech"], st["culture"]), (500, 19500))  # 点数不消耗
            # 拒绝：同级互斥（已发展 60101 → 60102 空间管理）
            r = game_logic.handle_message(state, make_frame(260, 6, proto.vint(1, 60102) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [261])
            self.assertEqual((r[0].error_code, r[0].note), (1, "TIER_ALREADY_CHOSEN"))
            self.assertEqual(p.lord_skill_learned, {"60101": 1})
            # 成功：层 2 60201 战时急救（有层 1 前置）；层 3 60301 英雄理财
            r = game_logic.handle_message(state, make_frame(260, 7, proto.vint(1, 60201) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [552, 261])
            self.assertEqual(p.lord_skill_learned, {"60101": 1, "60201": 1})
            self.assertEqual(state_of(r[0].body)["groups"], {2: [60101, 60201]})
            r = game_logic.handle_message(state, make_frame(260, 8, proto.vint(1, 60301) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [552, 261])
            self.assertEqual(p.lord_skill_learned, {"60101": 1, "60201": 1, "60301": 1})
            # 拒绝：同级互斥（60202 军医所）与重复发展（60101）
            r = game_logic.handle_message(state, make_frame(260, 9, proto.vint(1, 60202) + proto.vint(2, 0)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "TIER_ALREADY_CHOSEN"))
            r = game_logic.handle_message(state, make_frame(260, 10, proto.vint(1, 60101) + proto.vint(2, 0)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ALREADY_LEARNED"))
            # 存档保持：重载后已发展节点与点数池一致
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(
                reloaded.lord_skill_learned, {"60101": 1, "60201": 1, "60301": 1}
            )
            self.assertEqual(reloaded.lord_skill_points, {"techSkillPoints": 500, "cultureSkillPoints": 19500})

    def test_lord_skill_thresholds_story_merge_tiers_and_boundaries(self):
        """Round 124（H11 门槛缺陷收口）：节点门槛取 story-1004 合并表 LordSkillBaseConfigData_merge.pbin
        （tier5–10 = 13000/16000/19000/22000/25000/28000，与客户端树上标签一致），不再用基础表 field16
        （15000/20000/25000/30000/40000/50000）。验证：节点表/层表数值；19500 点可学 tier7、tier8 被拒；
        各级边界与树层等级；260 帧实学 tier6 60601 / tier7 50701（旧门槛 20000/25000 会误拒），tier8 50801 被拒。"""
        import tempfile
        import lord_skill_data

        self.assertEqual(
            lord_skill_data.LORD_SKILL_TIERS,
            (1000, 3000, 6000, 10000, 13000, 16000, 19000, 22000, 25000, 28000),
        )
        merged = {5: 13000, 6: 16000, 7: 19000, 8: 22000, 9: 25000, 10: 28000}
        base = {1: 1000, 2: 3000, 3: 6000, 4: 10000}
        for sid, node in lord_skill_data.LORD_SKILL_NODES.items():
            tier = int(node["tier"])
            want = merged.get(tier, base.get(tier))
            self.assertEqual(int(node["threshold"]), want, sid)
        # 关键节点显式举例（与客户端标签 13000/16000/19000/22000/25000/28000 对齐）
        for sid, want in (
            (50501, 13000),
            (50601, 16000),
            (50701, 19000),
            (50801, 22000),
            (50901, 25000),
            (51001, 28000),
            (60501, 13000),
            (60601, 16000),
            (60701, 19000),
            (60801, 22000),
            (60901, 25000),
            (61001, 28000),
        ):
            self.assertEqual(int(lord_skill_data.LORD_SKILL_NODES[sid]["threshold"]), want, sid)

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            # 边界：树等级由合并门槛推导
            for pts, lvl in (
                (999, 0),
                (1000, 1),
                (3000, 2),
                (6000, 3),
                (10000, 4),
                (12999, 4),
                (13000, 5),
                (15999, 5),
                (16000, 6),
                (18999, 6),
                (19000, 7),
                (21999, 7),
                (22000, 8),
                (24999, 8),
                (25000, 9),
                (27999, 9),
                (28000, 10),
            ):
                p.lord_skill_points = {"techSkillPoints": pts, "cultureSkillPoints": pts}
                self.assertEqual(
                    (
                        player_data._lord_skill_tree_level(p, 1),
                        player_data._lord_skill_tree_level(p, 2),
                    ),
                    (lvl, lvl),
                    pts,
                )
            # 19500 点：两树 tier1–7 全部可学；tier8（22000）被拒 POINTS_NOT_ENOUGH
            p.lord_skill_learned = {}
            p.lord_skill_points = {"techSkillPoints": 19500, "cultureSkillPoints": 19500}
            for sid in (50101, 50201, 50301, 50401, 50501, 50601, 50701):
                ok, err = player_data.learn_lord_skill(p, sid)
                self.assertTrue(ok, (sid, err))
            self.assertEqual(player_data.learn_lord_skill(p, 50801), (False, "POINTS_NOT_ENOUGH"))
            for sid in (60101, 60201, 60301, 60401, 60501, 60601, 60701):
                ok, err = player_data.learn_lord_skill(p, sid)
                self.assertTrue(ok, (sid, err))
            self.assertEqual(player_data.learn_lord_skill(p, 60801), (False, "POINTS_NOT_ENOUGH"))
            self.assertEqual(player_data._lord_skill_tree_level(p, 1), 7)
            self.assertEqual(player_data._lord_skill_tree_level(p, 2), 7)

            # 260 帧实学 tier6/tier7（新号）：60601 与 50701 在 19500 点下成功
            with tempfile.TemporaryDirectory() as tmp2:
                store2 = player_data.PlayerStore(tmp2)
                state2 = game_logic.PeerState(store=store2)
                game_logic.handle_message(
                    state2, make_frame(108, 2, proto.string(1, "cfdg_y") + proto.vint(3, 7116277388))
                )
                p2 = state2.player
                p2.lord_skill_points = {"techSkillPoints": 19500, "cultureSkillPoints": 19500}
                for sid in (50101, 50201, 50301, 50401, 50501, 50601, 60101, 60201, 60301, 60401, 60501):
                    ok, err = player_data.learn_lord_skill(p2, sid)
                    self.assertTrue(ok, (sid, err))
                # 60601 独立作战（culture tier6，门槛 16000）成功
                r = game_logic.handle_message(
                    state2, make_frame(260, 2, proto.vint(1, 60601) + proto.vint(2, 0))
                )
                self.assertEqual([x.msg_type for x in r], [552, 261])
                self.assertEqual((r[1].error_code, r[1].note), (0, "set-skill-group:60601"))
                self.assertEqual(p2.lord_skill_learned.get("60601"), 1)
                # 50701 灌溉术（tech tier7，门槛 19000）成功（R122 同点数曾被旧门槛 25000 误拒）
                r = game_logic.handle_message(
                    state2, make_frame(260, 3, proto.vint(1, 50701) + proto.vint(2, 0))
                )
                self.assertEqual([x.msg_type for x in r], [552, 261])
                self.assertEqual((r[1].error_code, r[1].note), (0, "set-skill-group:50701"))
                self.assertEqual(p2.lord_skill_learned.get("50701"), 1)
                # 50801 独行精兵（tech tier8，门槛 22000 > 19500）→ POINTS_NOT_ENOUGH
                r = game_logic.handle_message(
                    state2, make_frame(260, 4, proto.vint(1, 50801) + proto.vint(2, 0))
                )
                self.assertEqual([x.msg_type for x in r], [261])
                self.assertEqual((r[0].error_code, r[0].note), (1, "POINTS_NOT_ENOUGH"))

    def test_lord_skill_reset_256_clears_tree_and_costs_silver(self):
        """Round 116（H11）：发展方略重置 256 ResetSkillGroup_C2S {1:type} → 257 + 552。

        实机样本 body=2 0802（{1:2 文化}）；确认框“是否消耗 200帝国币 重置文化？”
        → 扣 200 帝国币(CoinType 15)、清空该树已发展节点、点数池不变；
        无已发展节点 NOTHING_TO_RESET / 帝国币不足 COIN_NOT_ENOUGH / 非法树 SKILL_TREE_INVALID
        均不扣费；存档/重载保持。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.lord_skill_points = {"techSkillPoints": 19500, "cultureSkillPoints": 19500}
            p.lord_skill_learned = {"60101": 1, "60201": 1, "50101": 1}
            p.coins["15"] = 1000

            def groups_of(ntf_body: bytes) -> dict:
                root = proto.as_dict(proto.first_bytes(proto.as_dict(ntf_body), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                li = proto.as_dict(proto.first_bytes(ua, 18) or b"")
                lsi = proto.as_dict(proto.first_bytes(li, 3) or b"")
                groups: dict[int, list[int]] = {}
                for g in lsi.get(5, []):
                    gd = proto.as_dict(g)
                    groups[proto.first_varint(gd, 1, 0)] = sorted(
                        proto.first_varint(proto.as_dict(s), 1, 0) for s in gd.get(2, [])
                    )
                return {
                    "groups": groups,
                    "culture": proto.first_varint(lsi, 7, 0),
                    "cleared": bool(lsi.get(4005)),
                }

            # 重置文化树（实机样本 256 body=2 0802）
            r = game_logic.handle_message(state, make_frame(256, 2, proto.vint(1, 2)))
            self.assertEqual([x.msg_type for x in r], [552, 257])
            self.assertTrue(r[0].ntf)
            self.assertEqual((r[1].error_code, r[1].note), (0, "reset-skill-group:2"))
            self.assertEqual(p.lord_skill_learned, {"50101": 1})
            self.assertEqual(p.coins["15"], 800)
            g = groups_of(r[0].body)
            self.assertTrue(g["cleared"])  # skillTreeGroup_is_cleared(4005)=true 清旧缓存
            self.assertEqual(g["groups"], {1: [50101]})  # 只剩技术节点
            self.assertEqual(g["culture"], 19500)  # 点数不返还/不消耗
            # 再次重置文化 → NOTHING_TO_RESET，不扣费
            r = game_logic.handle_message(state, make_frame(256, 3, proto.vint(1, 2)))
            self.assertEqual([x.msg_type for x in r], [257])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NOTHING_TO_RESET"))
            self.assertEqual(p.coins["15"], 800)
            # 重置技术树 → 清空 50101，再扣 200
            r = game_logic.handle_message(state, make_frame(256, 4, proto.vint(1, 1)))
            self.assertEqual([x.msg_type for x in r], [552, 257])
            self.assertEqual(p.lord_skill_learned, {})
            self.assertEqual(p.coins["15"], 600)
            self.assertEqual(groups_of(r[0].body)["groups"], {})
            # 非法树类型
            r = game_logic.handle_message(state, make_frame(256, 5, proto.vint(1, 9)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_TREE_INVALID"))
            # 帝国币不足：有节点但余额 100 < 200 → COIN_NOT_ENOUGH，不扣费/不清节点
            p.lord_skill_learned = {"60101": 1}
            p.coins["15"] = 100
            r = game_logic.handle_message(state, make_frame(256, 6, proto.vint(1, 2)))
            self.assertEqual([x.msg_type for x in r], [257])
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_NOT_ENOUGH"))
            self.assertEqual(p.lord_skill_learned, {"60101": 1})
            self.assertEqual(p.coins["15"], 100)
            # 补足余额后重置成功；存档/重载保持（帝国币高于 NEAR_INFINITE_COIN 门槛，重载不被拉平）
            p.coins["15"] = 1000000200
            r = game_logic.handle_message(state, make_frame(256, 7, proto.vint(1, 2)))
            self.assertEqual([x.msg_type for x in r], [552, 257])
            self.assertEqual(p.lord_skill_learned, {})
            self.assertEqual(p.coins["15"], 1000000000)
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.lord_skill_learned, {})
            self.assertEqual(reloaded.coins.get("15"), 1000000000)

    def test_lord_skill_effects_training_production_power_and_buffers(self):
        """Round 117（H11 效果接入）：已发展节点数值效果应用到真实公式。

        - 60101（attr 3000 +0.10）：训练单兵时长 5000ms → round(5000/1.1)=4545ms；
        - 60102（attr 3012 +1000）：client_buffer_cache 的 3012 6000→7000，屯兵上限 6000→7000；
        - 50201 食物 +8000/h、50501 石头 +8000/h：resourceAttr efficiencyPerSec 360→760，
          settle 1 小时 → 食物/石头 +15200、木材 +7200、铜币 +1；
        - power：powerInfo.totalPower = p.power + 1000×节点数；
        - 重置清空后加成归零。"""
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player

            def buffers() -> dict[int, float]:
                d = proto.as_dict(player_data._client_buffer_cache(p))
                out: dict[int, float] = {}
                for e in d.get(1, []):
                    ed = proto.as_dict(e)
                    out[int(ed[1][0])] = struct.unpack("<d", ed[2][0])[0]
                return out

            # ---- 屯兵上限 3012：60102 +1000 → buffer 7000；6995+5 可训练 ----
            p.soldier_train_queue = []
            p.soldier_counts = [{"id": 101001003, "in_city": 6995}]
            p.resources["2"]["stock"] = 5_000_000.0
            p.lord_skill_learned = {"60102": 1}
            self.assertEqual(buffers().get(3012), 7000.0)
            self.assertEqual(buffers().get(1253), 7000.0)  # 训练面板“屯兵上限”文案绑定 1253
            r = game_logic.handle_message(
                state,
                make_frame(155, 2, proto.vint(1, 101001003) + proto.vint(2, 5) + proto.vint(3, 7)),
            )
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(len(p.soldier_train_queue), 1)
            p.soldier_train_queue = []
            # 无 60102 → 上限 6000：6995+5 超限
            p.lord_skill_learned = {}
            self.assertEqual(buffers().get(3012), 6000.0)
            self.assertEqual(buffers().get(1253), 6000.0)
            r = game_logic.handle_message(
                state,
                make_frame(155, 3, proto.vint(1, 101001003) + proto.vint(2, 5) + proto.vint(3, 7)),
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "SOLDIER_LIMIT_REACHED"))

            # ---- 训练速度 3000：60101 +10% → single_ms 5000→4545；无则 5000 ----
            p.soldier_counts = [{"id": 101001003, "in_city": 3900}]
            p.lord_skill_learned = {"60101": 1}
            self.assertEqual(buffers().get(3000), 0.1)
            r = game_logic.handle_message(
                state,
                make_frame(155, 4, proto.vint(1, 101001003) + proto.vint(2, 2) + proto.vint(3, 7)),
            )
            self.assertEqual(r[0].error_code, 0, r[0].note)
            q = p.soldier_train_queue[0]
            self.assertEqual(q["single_ms"], 4545)
            self.assertEqual(q["end_ms"] - q["start_ms"], 2 * 4545)
            self.assertEqual(q["soldier_num"], 2)
            p.soldier_train_queue = []
            p.lord_skill_learned = {}
            r = game_logic.handle_message(
                state,
                make_frame(155, 5, proto.vint(1, 101001003) + proto.vint(2, 2) + proto.vint(3, 7)),
            )
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(p.soldier_train_queue[0]["single_ms"], 5000)
            p.soldier_train_queue = []

            # ---- 产量：50201 食物 +8000/h、50501 石头 +8000/h → efficiencyPerSec 360→760 ----
            p.lord_skill_learned = {"50201": 1, "50501": 1}
            d = proto.as_dict(player_data.build_resource_attr(p))
            eff: dict[int, float] = {}
            for x in d.get(3, []):
                xd = proto.as_dict(x)
                eff[int(xd[1][0])] = struct.unpack("<d", xd[3][0])[0]
            self.assertEqual(eff.get(2), 760.0)  # 食物
            self.assertEqual(eff.get(3), 760.0)  # 石头
            self.assertEqual(eff.get(1), 360.0)  # 木材（未学 50202）
            self.assertEqual(eff.get(4), 360.0)  # 黄金（未学 50502）
            for rid in ("1", "2", "3", "4"):
                p.resources[rid]["stock"] = 1_000_000.0
            now = p.last_settle_ms + 3_600_000
            p.daily_reset_date = time.strftime("%Y-%m-%d", time.localtime(now / 1000))
            p.lord_skill_learned = {"50201": 1, "50501": 1}
            copper_before = float(p.resources["7"]["stock"])
            changed = player_data.settle_resources(p, now)
            self.assertTrue(changed)
            self.assertEqual(int(p.resources["2"]["stock"]), 1_000_000 + 15_200)  # 7200+8000
            self.assertEqual(int(p.resources["3"]["stock"]), 1_000_000 + 15_200)
            self.assertEqual(int(p.resources["1"]["stock"]), 1_000_000 + 7_200)
            self.assertEqual(int(p.resources["4"]["stock"]), 1_000_000 + 7_200)
            self.assertAlmostEqual(float(p.resources["7"]["stock"]) - copper_before, 1.0, places=3)

            # ---- 战斗力：每节点 +1000 计入 powerInfo.totalPower ----
            base_power = int(p.power)
            p.lord_skill_learned = {"50101": 1, "60101": 1}
            self.assertEqual(player_data.lord_skill_power_bonus(p), 2000)
            pw = proto.as_dict(player_data._power_info(p))
            self.assertEqual(int(pw[1][0]), base_power + 2000)
            p.lord_skill_learned = {}
            self.assertEqual(int(proto.as_dict(player_data._power_info(p))[1][0]), base_power)

            # ---- 重置清空文化树后加成归零 ----
            p.lord_skill_learned = {"60101": 1}
            p.coins["15"] = 1000001644
            ok, err = player_data.reset_lord_skill_group(p, 2)
            self.assertTrue(ok, err)
            self.assertEqual(player_data.lord_skill_attr_sum(p, 3000), 0.0)
            self.assertEqual(player_data.lord_skill_power_bonus(p), 0)

    def test_lord_skill_finance_60301_copper_production(self):
        """Round 119（H11 效果续）：60301 英雄理财（attr 1324，每已招募英雄 +30 铜币/小时）。

        - 无理财时铜币 1/小时（rate 0.05×20）；学 60301 后铜币/小时 = 1 + 30×英雄数；
        - build_resource_attr 铜币 efficiencyPerSec = 0.05 + 30×英雄数/20；
        - settle 1 小时铜币库存 +（1 + 30×英雄数）；
        - 60302 内政理财（attr 1325）不按英雄计（内政官体系未做）→ 无加成。"""
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            heroes = len(p.heroes or [])
            self.assertGreaterEqual(heroes, 1)
            self.assertAlmostEqual(float(p.resources["7"]["rate"]) * 20.0, 1.0, places=3)
            self.assertEqual(player_data.lord_skill_copper_hour_bonus(p), 0.0)
            # 学 60301 → 每英雄 +30/小时
            p.lord_skill_learned = {"60301": 1}
            self.assertEqual(player_data.lord_skill_copper_hour_bonus(p), 30.0 * heroes)
            d = proto.as_dict(player_data.build_resource_attr(p))
            eff: dict[int, float] = {}
            for x in d.get(3, []):
                xd = proto.as_dict(x)
                eff[int(xd[1][0])] = struct.unpack("<d", xd[3][0])[0]
            self.assertAlmostEqual(eff.get(7), 0.05 + 30.0 * heroes / 20.0, places=4)
            # settle 1h → 铜币 +（1 + 30×英雄数）
            now = p.last_settle_ms + 3_600_000
            p.daily_reset_date = time.strftime("%Y-%m-%d", time.localtime(now / 1000))
            before = float(p.resources["7"]["stock"])
            self.assertTrue(player_data.settle_resources(p, now))
            self.assertAlmostEqual(
                float(p.resources["7"]["stock"]) - before, 1.0 + 30.0 * heroes, places=2
            )
            # 60302 内政理财不按英雄计 → 无加成
            p.lord_skill_learned = {"60302": 1}
            self.assertEqual(player_data.lord_skill_copper_hour_bonus(p), 0.0)
            self.assertAlmostEqual(player_data.lord_skill_production_rate_bonus(p, 7), 0.0, places=6)

    def test_story1004_override_alignment(self):
        """Round 126（story-1004 覆盖表对齐审计回归）：

        - CityBuildingLevelUp：building_levelup.json（生成器已叠加 story-1004 `_merge`）→ TC 201 Lv16
          合并值 资源 900000×3 / 166815s / needBuildingPower 220000（base 旧值 2500000×3 / 252908s / 160000）；
          剑士营 206 Lv11 合并 216000×3 / 28305s；升级函数（cost/duration/繁荣度门槛）用合并值；
        - MonsterUnit：MONSTER_DEFS 12/211 的 level/soldier_count/reward_group/items = 合并后配置（8/9/14 未变）；
        - HeroLvConfig：合并基线 server/hero_lv.json（expId1 Lv2 expNeed=300、Lv30=1047400；expId2 Lv50=28697400）——
          服务端升级仍为自建 flat 300 / cap 30（未消费该表，如实标注）；
        - MilestoneItem：合并基线 server/milestone_item.json 66 行（base 44 + merge 新增 22，含 17/19/20）；
        - 英雄招募：story-1004 replace 池名与 POOL_NAMES 一致（21 池）、201/202/203 赛季池存在；hotfix 池文件存在。
        """
        import json
        from pathlib import Path
        import hero_hunt
        import hero_recruit

        srv = Path(player_data.__file__).resolve().parent

        # ---- CityBuildingLevelUp（合并值；服务端 JSON 已叠加 _merge）
        row = player_data.building_levelup_row(201, 16)
        self.assertIsNotNone(row)
        self.assertEqual(row["cost"], {"1": 900000, "3": 900000, "4": 900000})
        self.assertEqual(row["cost_sec"], 166815)
        self.assertEqual(row["need_building_power"], 220000)
        self.assertEqual(row["fight_power"], 48160)
        self.assertEqual(
            player_data.upgrade_duration_sec({"type": 201, "level": 15}), 166815
        )
        self.assertEqual(
            player_data.upgrade_duration_sec({"type": 206, "level": 10}), 28305
        )
        self.assertEqual(
            player_data.upgrade_cost({"type": 206, "level": 10}),
            {1: 216000, 3: 216000, 4: 216000},
        )
        self.assertEqual(player_data.building_levelup_row(203, 11)["cost_sec"], 1573)
        # 繁荣度门槛（合并 220000）：118050 不足 → 拦截；抬高繁荣度后放行
        p = player_data.Player(uid=1, openid="cfdg_x")
        p.buildings = [{"id": 1, "type": 201, "level": 15}]
        self.assertLess(player_data.building_prosperity_total(p), 220000)
        self.assertEqual(
            player_data.upgrade_block_reason(p, {"id": 1, "type": 201, "level": 15}),
            "BUILDING_POWER_NOT_ENOUGH",
        )
        p.buildings.append({"id": 2, "type": 201, "level": 1000})
        self.assertGreaterEqual(player_data.building_prosperity_total(p), 220000)
        self.assertEqual(
            player_data.upgrade_block_reason(p, {"id": 1, "type": 201, "level": 15}), ""
        )

        # ---- MonsterUnit（消费字段：level/soldiers/reward_group/items 与合并表一致）
        m12 = hero_hunt.monster_def(12)
        self.assertEqual((m12.level, m12.soldier_count, m12.reward_group), (15, 1500, 1700621))
        self.assertIn((2020, 500), m12.items)
        self.assertIn((2021, 500), m12.items)
        self.assertIn((7003, 10), m12.items)
        m211 = hero_hunt.monster_def(211)
        self.assertEqual((m211.level, m211.soldier_count, m211.reward_group), (30, 1500, 1700623))
        self.assertIn((7003, 30), m211.items)
        self.assertEqual(hero_hunt.monster_energy_cost(12), 8)
        self.assertEqual(hero_hunt.monster_energy_cost(211), 15)

        # ---- HeroLvConfig 合并基线（服务端未消费；flat 300 为自建）
        hero_lv = json.loads((srv / "hero_lv.json").read_text("utf-8"))
        rows = hero_lv["rows"]
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows["1:2"]["exp_need"], 300)
        self.assertEqual(rows["1:30"]["exp_need"], 1047400)
        self.assertEqual(rows["2:50"]["exp_need"], 28697400)
        self.assertEqual(rows["1:30"]["march_soldier_limit_up"], 12000)
        self.assertEqual(rows["1:30"]["power"], 570)
        # Round 129（D11）：服务端英雄经验曲线已消费合并表（不再是 flat 300 / cap 30）
        self.assertEqual(player_data.HERO_EXP_PER_LEVEL, 300)  # 材料/打野每单位 300 exp（自建）
        self.assertEqual(player_data.HERO_LEVEL_MAX, 50)
        self.assertEqual(player_data.hero_exp_need(2), 300)
        self.assertEqual(player_data.hero_exp_need(15), 64400)
        self.assertEqual(player_data.hero_exp_need(20), 137400)
        self.assertEqual(player_data.hero_exp_need(30), 1047400)
        self.assertEqual(player_data.hero_exp_need(50), 28697400)
        self.assertEqual(player_data.hero_level_from_exp(0), 1)
        self.assertEqual(player_data.hero_level_from_exp(299), 1)
        self.assertEqual(player_data.hero_level_from_exp(300), 2)
        self.assertEqual(player_data.hero_level_from_exp(1047399), 29)
        self.assertEqual(player_data.hero_level_from_exp(1047400), 30)
        self.assertEqual(player_data.hero_level_from_exp(28697400), 50)

        # ---- MilestoneItem 合并基线（H3 未实现，未消费）
        mi = json.loads((srv / "milestone_item.json").read_text("utf-8"))
        mrows = mi["rows"]
        self.assertEqual(len(mrows), 66)
        self.assertEqual(mrows["17"]["title"], "奇迹玩法")
        self.assertEqual(mrows["19"]["title"], "联盟艇坞")
        self.assertEqual(mrows["20"]["title"], "联盟奇迹")
        self.assertIn("1", mrows)

        # ---- 英雄招募（story-1004 replace 池名对齐；赛季池/hotfix）
        self.assertEqual(hero_recruit.POOL_NAMES[600], "万里江山")
        for pid in (201, 202, 203):
            self.assertIn(pid, hero_recruit.POOL_NAMES)
            self.assertIn(pid, hero_recruit.SEASON_POOLS)
        self.assertTrue((srv / "hotfix" / "HeroRecruitGeneralPool_replace.pbin").is_file())

    def test_lord_energy_spend_recover_and_march_deduction(self):
        """Round 123（G8）：打野体力——消耗 ceil(level/2)（Lv15→8、Lv30→15）、恢复 360s/点封顶 100、
        1182 出征实扣、体力不足拒绝且不发兵、_lord_info 下发 energy/lastEnergyIncTime。"""
        import os as _os
        import tempfile
        from unittest import mock
        import hero_hunt

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            t0 = 4_000_000_000_000  # 未来时间戳，避免与真实时钟比较

            def ua_lord_energy() -> dict:
                raw = player_data.build_root_attr_ntf(p)
                root = proto.as_dict(proto.first_bytes(proto.as_dict(raw), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                lord = proto.as_dict(proto.first_bytes(ua, 18) or b"")
                return proto.as_dict(proto.first_bytes(lord, 4) or b"")

            # 初始：100 满体、未开始恢复计时
            e = ua_lord_energy()
            self.assertEqual(proto.first_varint(e, 1), 100)
            self.assertEqual(proto.first_varint(e, 3, 0), 0)
            # 消耗规则：Lv15 普通蛮族 8，Lv30 稀有蛮族 15（与实机打野面板「攻击 8 / 15」一致）
            self.assertEqual(hero_hunt.monster_energy_cost(12), 8)
            self.assertEqual(hero_hunt.monster_energy_cost(211), 15)
            self.assertEqual(hero_hunt.monster_energy_cost(999), 8)  # fallback Lv15

            # 消耗 15 → 85，并记录恢复锚点 t0；_lord_info 下发 energy=85 / lastEnergyIncTime=t0
            ok, left = player_data.spend_lord_energy(p, 15, now_ms=t0)
            self.assertTrue(ok)
            self.assertEqual(left, 85)
            self.assertEqual(p.lord_energy, 85)
            self.assertEqual(p.lord_energy_inc_ms, t0)
            e = ua_lord_energy()
            self.assertEqual(proto.first_varint(e, 1), 85)
            self.assertEqual(proto.first_varint(e, 3, 0), t0)
            # 恢复：359,999ms 不足 1 点；360,000ms +1；3 个周期 +3
            self.assertEqual(player_data.lord_energy_now(p, t0 + 359_999), 85)
            self.assertEqual(player_data.lord_energy_now(p, t0 + 360_000), 86)
            self.assertEqual(player_data.lord_energy_now(p, t0 + 3 * 360_000), 88)
            self.assertEqual(p.lord_energy_inc_ms, t0 + 3 * 360_000)
            # 不足拒绝：当前 88，请求 89 → 失败且不变
            ok, left = player_data.spend_lord_energy(p, 89, now_ms=t0 + 3 * 360_000)
            self.assertFalse(ok)
            self.assertEqual(left, 88)
            self.assertEqual(p.lord_energy, 88)
            # 恢复封顶 100 且锚点清零；返还封顶
            self.assertEqual(player_data.lord_energy_now(p, t0 + 23 * 360_000), 100)
            self.assertEqual(p.lord_energy_inc_ms, 0)
            self.assertEqual(player_data.add_lord_energy(p, 5, now_ms=t0), 100)

            # 1182 出征实扣：temp hunt_state 清空；打 9100000001（conf 211 Lv30 → 15）
            p.lord_energy = 100
            p.lord_energy_inc_ms = 0
            hstore = hero_hunt.HuntStore(_os.path.join(tmp, "hunt_state.json"))
            monster_id = 9_100_000_001
            body = (
                proto.message(6, proto.vint(2, 1))
                + proto.message(
                    3,
                    proto.vint(1, hero_hunt.ACTION_FIGHT_ENTITY)
                    + proto.message(2, proto.vint(1, monster_id)),
                )
                + proto.vint(7, 0)
                + proto.string(8, "v1:0;0;0;0;0;0")
            )
            with mock.patch.object(hero_hunt, "default_store", return_value=hstore):
                replies = game_logic.handle_message(state, make_frame(1182, 10, body))
                self.assertEqual(replies[0].msg_type, 1183)
                res = proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 4) or b"")
                self.assertEqual(proto.first_varint(res, 3, 0), 0)
                self.assertEqual(p.lord_energy, 85)
                # 随 1183 的 552 已带新体力（energy 85 + 恢复锚点）
                root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                lord = proto.as_dict(proto.first_bytes(ua, 18) or b"")
                e2 = proto.as_dict(proto.first_bytes(lord, 4) or b"")
                self.assertEqual(proto.first_varint(e2, 1), 85)
                self.assertGreater(proto.first_varint(e2, 3, 0), 0)
                # 体力不足（5 < 15）：不发兵、1183 ret=1、体力不变、行军数不变
                marches_before = hero_hunt.pending_march_count(hstore.get(state.uid))
                p.lord_energy = 5
                p.lord_energy_inc_ms = 0
                replies2 = game_logic.handle_message(state, make_frame(1182, 11, body))
                self.assertEqual(len(replies2), 1)
                self.assertEqual(replies2[0].msg_type, 1183)
                res2 = proto.as_dict(
                    proto.first_bytes(proto.as_dict(replies2[0].body), 4) or b""
                )
                self.assertEqual(proto.first_varint(res2, 3, 0), 1)
                self.assertEqual(p.lord_energy, 5)
                self.assertEqual(
                    hero_hunt.pending_march_count(hstore.get(state.uid)), marches_before
                )

    def test_lord_skill_50401_brute_attack_boosts_hunt_power(self):
        """Round 121（H11 效果接入）：50401 野性呼唤（attr 20800 +20%）→ 攻打蛮族有效战力 ×1.2。

        - 未学 50401：effective_attack_power == team_power；
        - 学 50401：effective_attack_power == round(team_power × 1.2)，resolve_hunt 的
          outcome.team_power/won 采用有效战力；
        - 50402 蛇行走位（attr 20830）不参与攻击加成。"""
        import tempfile
        import hero_hunt

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            hero_ids = [14, 18, 16]
            base = hero_hunt.team_power(p, hero_ids, 1500)
            self.assertGreater(base, 0)
            self.assertEqual(hero_hunt.effective_attack_power(p, hero_ids, 1500), base)
            p.lord_skill_learned = {"50401": 1}
            boosted = hero_hunt.effective_attack_power(p, hero_ids, 1500)
            self.assertEqual(boosted, int(round(base * 1.2)))
            self.assertGreater(boosted, base)
            spawns = hero_hunt.monster_spawns()
            eid, conf, _x, _y = spawns[0]
            hstate = hero_hunt.empty_state()
            req = {
                "target_entity_id": int(eid),
                "main_hero_id": 14,
                "deputy_hero_ids": [18, 16],
                "soldiers": [(101001003, 1500)],
            }
            out = hero_hunt.resolve_hunt(p, hstate, 7116277387, req)
            self.assertTrue(out.ok, out.error)
            self.assertEqual(out.team_power, boosted)
            self.assertTrue(out.won)
            # 50402（attr 20830）不参与攻击加成（此时英雄已获打野经验升级，重新取当前基础战力）
            p.lord_skill_learned = {"50402": 1}
            self.assertEqual(
                hero_hunt.effective_attack_power(p, hero_ids, 1500),
                hero_hunt.team_power(p, hero_ids, 1500),
            )

    def test_lord_skill_more_attack_nodes_boost_hunt_power(self):
        """Round 122（H11 效果接入·续）：可适用的「士兵攻击增加」节点一并计入打野有效战力。

        自建规则：60401 背水一战（21200，本服无免战系统 → 恒生效）、60601 独立作战（20200，本服打野
        为单人出征 → 生效）、61001 力量训练（20000，通用士兵攻击 → 生效）；60602 合击（20400，组队）、
        50101 攻城掠地（20600，攻打资源点）、防御类（50402/60402/60901/60902/50102）不参与攻击加成。
        """
        import tempfile
        import hero_hunt

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            hero_ids = [14, 18, 16]
            base = hero_hunt.team_power(p, hero_ids, 1500)
            self.assertGreater(base, 0)

            # 50401 野性呼唤 +20% 与 60401 背水一战 +10% 叠加 → ×1.3
            p.lord_skill_learned = {"50401": 1, "60401": 1}
            self.assertEqual(
                hero_hunt.effective_attack_power(p, hero_ids, 1500),
                int(round(base * 1.3)),
            )
            # 再叠加 60601 独立作战 +10% 与 61001 力量训练 +10% → ×1.5
            p.lord_skill_learned = {"50401": 1, "60401": 1, "60601": 1, "61001": 1}
            self.assertEqual(
                hero_hunt.effective_attack_power(p, hero_ids, 1500),
                int(round(base * 1.5)),
            )
            # 不参与攻击加成的节点：60602 合击（组队）、50101 攻城掠地（资源点）、防御类
            for sid in ("60602", "50101", "50402", "60402", "60901", "60902", "50102"):
                p.lord_skill_learned = {sid: 1}
                self.assertEqual(
                    hero_hunt.effective_attack_power(p, hero_ids, 1500),
                    base,
                    sid,
                )
            # 结算使用叠加后的有效战力，且 60401 可单独让弱队翻盘：Lv30 conf211 怪 12000 战力
            spawns = hero_hunt.monster_spawns()
            target = next(s for s in spawns if int(s[1]) == 211)
            hstate = hero_hunt.empty_state()
            req = {
                "target_entity_id": int(target[0]),
                "main_hero_id": 14,
                "deputy_hero_ids": [18, 16],
                "soldiers": [(101001003, 1500)],
            }
            p.lord_skill_learned = {"50401": 1, "60401": 1, "60601": 1, "61001": 1}
            out = hero_hunt.resolve_hunt(p, hstate, 7116277387, req)
            self.assertTrue(out.ok, out.error)
            self.assertGreaterEqual(out.team_power, int(round(base * 1.5)))
            self.assertTrue(out.won)

    def test_active_collector_hero_1812_sets_flag_attr_and_persists(self):
        """Round 98（D18）：ActiveCollectorHero 1812{1:heroId} → 1813 + 552；
        已拥有英雄 is_collector_hero=True（proto_Hero field 34）、首次激活 attr_point +10；
        幂等（重复请求不再加点）；未知英雄拒绝；存档/重登保持。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            hero = next(h for h in p.heroes if int(h.get("id", 0)) == 18)  # 曹操
            before_points = int(hero.get("attr_point", 0) or 0)
            self.assertFalse(hero.get("is_collector_hero"))
            replies = game_logic.handle_message(state, make_frame(1812, 2, proto.vint(1, 18)))
            self.assertEqual([r.msg_type for r in replies], [552, 1813])
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "active-collector-hero:activated"))
            self.assertTrue(hero.get("is_collector_hero"))
            self.assertEqual(int(hero.get("attr_point", 0) or 0), before_points + 10)
            # 552 RootAttr：proto_Hero field 34 = true
            root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[0].body), 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            hero_info = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            entries = [proto.as_dict(x) for x in hero_info.get(1, [])]
            e = next(x for x in entries if proto.first_varint(x, 1) == 18)
            self.assertEqual(proto.first_varint(e, 34), 1)
            # 幂等：再次 1812 不加属性点，note=already-active
            replies = game_logic.handle_message(state, make_frame(1812, 3, proto.vint(1, 18)))
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "active-collector-hero:already-active"))
            self.assertEqual(int(hero.get("attr_point", 0) or 0), before_points + 10)
            # 未知英雄拒绝
            replies = game_logic.handle_message(state, make_frame(1812, 4, proto.vint(1, 999)))
            self.assertEqual([r.msg_type for r in replies], [1813])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "HERO_NOT_FOUND"))
            # 存档/重登保持：重新加载后 flag 与属性点仍在
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            h2 = next(h for h in reloaded.heroes if int(h.get("id", 0)) == 18)
            self.assertTrue(h2.get("is_collector_hero"))
            self.assertEqual(int(h2.get("attr_point", 0) or 0), before_points + 10)

    def test_hero_entry_serializes_collector_flag_only_when_true(self):
        """Round 98（D18）：proto_Hero.isCollectorHero(34) 仅在 is_collector_hero=True 时下发；
        普通英雄不写 field 34。"""
        plain = proto.as_dict(player_data._hero_entry({"id": 18, "level": 30, "star_level": 5}))
        self.assertNotIn(34, plain)
        flagged = proto.as_dict(
            player_data._hero_entry(
                {"id": 18, "level": 30, "star_level": 5, "is_collector_hero": True}
            )
        )
        self.assertEqual(proto.first_varint(flagged, 34), 1)

    def test_use_item_178_training_speedup_reduces_queue_and_gathers(self):
        """Round 100（E3 加速道具）：6003 训练加速×2（各 60s）用在进行中的训练队列：
        扣道具、speed_up_ms +120000、last_gather_ms 提前 120000、立即结算 2 名士兵
        （single_ms=60000）；存档保持；无训练队列 → NO_TRAINING_QUEUE 不扣道具；
        数量不足 → ITEM_NOT_ENOUGH。"""
        import tempfile
        import time as _time

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            now_ms = int(_time.time() * 1000)
            p.items["6003"] = 2

            def queue() -> dict:
                return {
                    "id": 5,
                    "queue_type": 5,
                    "building_id": 7,
                    "soldier_id": 101001003,
                    "soldier_num": 10,
                    "gather_num": 0,
                    "start_ms": now_ms,
                    "last_gather_ms": now_ms,
                    "end_ms": now_ms + 10 * 60000,
                    "single_ms": 60000,
                    "speed_up_ms": 0,
                    "cost": {},
                }

            p.soldier_train_queue = [queue()]
            before = sum(int(s.get("in_city", 0)) for s in p.soldier_counts if int(s.get("id", 0)) == 101001003)
            replies = game_logic.handle_message(
                state, make_frame(178, 2, proto.vint(1, 6003) + proto.vint(2, 2))
            )
            self.assertEqual([r.msg_type for r in replies], [552, 179])
            self.assertEqual((replies[1].error_code, replies[1].note), (0, "use-item-train-speedup"))
            self.assertEqual(p.items.get("6003", 0), 0)
            e = p.soldier_train_queue[0]
            self.assertEqual(int(e["speed_up_ms"]), 120000)
            self.assertEqual(int(e["gather_num"]), 2)
            self.assertLessEqual(int(e["last_gather_ms"]), now_ms + 5)
            after = sum(int(s.get("in_city", 0)) for s in p.soldier_counts if int(s.get("id", 0)) == 101001003)
            self.assertEqual(after - before, 2)
            # 存档保持：重新加载后进度/加速累计仍在
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            e2 = reloaded.soldier_train_queue[0]
            self.assertEqual(int(e2["gather_num"]), 2)
            self.assertEqual(int(e2["speed_up_ms"]), 120000)
            self.assertEqual(reloaded.items.get("6003", 0), 0)
            # 无训练队列 → 拒绝且不扣道具
            p.soldier_train_queue = []
            p.items["6003"] = 1
            replies = game_logic.handle_message(
                state, make_frame(178, 3, proto.vint(1, 6003) + proto.vint(2, 1))
            )
            self.assertEqual([r.msg_type for r in replies], [179])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "NO_TRAINING_QUEUE"))
            self.assertEqual(p.items.get("6003"), 1)
            # 数量不足 → 拒绝且不改变队列
            p.soldier_train_queue = [queue()]
            p.items["6003"] = 1
            replies = game_logic.handle_message(
                state, make_frame(178, 4, proto.vint(1, 6003) + proto.vint(2, 2))
            )
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(int(p.soldier_train_queue[0]["speed_up_ms"]), 0)
            self.assertEqual(p.items.get("6003"), 1)

    def test_use_item_178_resource_build_tech_speedup_round182(self):
        """Round 182（E3 道具扩展）：ItemConfData type=1/2/3/4 资源道具（101–154；field7 每份
        1/1000/10000/50000/100000/200000）与 type=11 field5=2/3 建造/科技加速道具（6020–6025 /
        6002,6030–6035；field7 秒数）。

        自建规则 ⚠️：资源道具 → 对应 p.resources[id].stock 加每份×数量（resource_cap clamp）；
        建造加速 → 作用于 p.build_queue 剩余最早的活动升级，累加 speed_up_ms 后
        finish_due_queues 立即结算；科技加速 → p.castle_tech_queue 同理 advance_castle_tech；
        无活动队列 → NO_BUILD_QUEUE / NO_TECH_QUEUE 不扣道具；治疗加速 6050（需治疗房舍 C5）
        仍 ITEM_USE_UNSUPPORTED。
        """
        import tempfile
        import time as _time

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            now_ms = int(_time.time() * 1000)

            # --- 资源道具：121 木材 10000 ×2、122 食物 10000 ×1、123 石头 10000 触发上限 clamp ---
            p.resources["1"]["stock"] = 1000.0
            p.resources["2"]["stock"] = 2000.0
            p.resources["4"]["stock"] = 3000.0
            cap = float(player_data.resource_cap(p))
            p.resources["3"]["stock"] = cap - 5000.0
            p.items.update({"121": 2, "122": 1, "123": 1, "124": 1, "114": 1})
            r = game_logic.handle_message(state, make_frame(178, 2, proto.vint(1, 121) + proto.vint(2, 2)))
            self.assertEqual([x.msg_type for x in r], [552, 179], [x.note for x in r])
            self.assertEqual(r[1].note, "use-item-resource")
            self.assertAlmostEqual(float(p.resources["1"]["stock"]), 21000.0, places=3)
            self.assertEqual(int(p.items["121"]), 0)
            r = game_logic.handle_message(state, make_frame(178, 3, proto.vint(1, 122) + proto.vint(2, 1)))
            self.assertEqual(r[1].note, "use-item-resource")
            self.assertAlmostEqual(float(p.resources["2"]["stock"]), 12000.0, places=3)
            r = game_logic.handle_message(state, make_frame(178, 4, proto.vint(1, 123) + proto.vint(2, 1)))
            self.assertEqual(r[1].note, "use-item-resource")
            self.assertAlmostEqual(float(p.resources["3"]["stock"]), cap, places=3)  # clamp 到上限
            r = game_logic.handle_message(state, make_frame(178, 5, proto.vint(1, 124) + proto.vint(2, 1)))
            self.assertEqual(r[1].note, "use-item-resource")
            self.assertAlmostEqual(float(p.resources["4"]["stock"]), 13000.0, places=3)
            r = game_logic.handle_message(state, make_frame(178, 6, proto.vint(1, 114) + proto.vint(2, 1)))
            self.assertEqual(r[1].note, "use-item-resource")
            self.assertAlmostEqual(float(p.resources["4"]["stock"]), 14000.0, places=3)  # 114=黄金 1000
            # 数量不足 → ITEM_NOT_ENOUGH 不改库存
            r = game_logic.handle_message(state, make_frame(178, 7, proto.vint(1, 121) + proto.vint(2, 1)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertAlmostEqual(float(p.resources["1"]["stock"]), 21000.0, places=3)

            # --- 建造加速：6020(300s) 用在进行中升级（剩余 120s）→ 立即完成，建筑 10→11 ---
            p.buildings = [{"id": 7, "type": 206, "level": 10, "x": 0.0, "y": 0.0, "z": 0.0}]
            p.build_queue = [
                {
                    "queue_id": 1,
                    "building_id": 7,
                    "start_ms": now_ms,
                    "end_ms": now_ms + 120000,
                    "speed_up_ms": 0,
                    "target_level": 11,
                    "cost": {},
                }
            ]
            p.items["6020"] = 1
            p.items["6021"] = 1
            r = game_logic.handle_message(state, make_frame(178, 8, proto.vint(1, 6020) + proto.vint(2, 1)))
            self.assertEqual([x.msg_type for x in r], [552, 179], [x.note for x in r])
            self.assertEqual(r[1].note, "use-item-build-speedup")
            self.assertEqual(int(p.items["6020"]), 0)
            self.assertEqual(p.build_queue, [])
            self.assertEqual(int(p.buildings[0]["level"]), 11)
            # 无活动建造队列 → NO_BUILD_QUEUE 不扣道具
            r = game_logic.handle_message(state, make_frame(178, 9, proto.vint(1, 6021) + proto.vint(2, 1)))
            self.assertEqual((r[0].note, r[0].error_code), ("NO_BUILD_QUEUE", 1))
            self.assertEqual(int(p.items["6021"]), 1)
            # 未完成（剩余 > 加速量）：speed_up_ms 累加、队列保留
            p.build_queue = [
                {
                    "queue_id": 2,
                    "building_id": 7,
                    "start_ms": now_ms,
                    "end_ms": now_ms + 7200000,
                    "speed_up_ms": 0,
                    "target_level": 12,
                    "cost": {},
                }
            ]
            p.items["6021"] = 1
            r = game_logic.handle_message(state, make_frame(178, 10, proto.vint(1, 6021) + proto.vint(2, 1)))
            self.assertEqual(r[1].note, "use-item-build-speedup")
            self.assertEqual(int(p.build_queue[0]["speed_up_ms"]), 3600000)
            self.assertEqual(int(p.buildings[0]["level"]), 11)

            # --- 科技加速：6002(60s) 用在剩余 30s 研究 → 立即完成 castle_tech[101]=2 ---
            p.castle_tech_queue = [
                {
                    "id": 18,
                    "queue_type": 18,
                    "tech_id": 101,
                    "building_id": 1,
                    "level": 2,
                    "start_ms": now_ms,
                    "end_ms": now_ms + 30000,
                    "speed_up_ms": 0,
                    "cost": {},
                }
            ]
            p.items["6002"] = 1
            p.items["6030"] = 1
            r = game_logic.handle_message(state, make_frame(178, 11, proto.vint(1, 6002) + proto.vint(2, 1)))
            self.assertEqual([x.msg_type for x in r], [552, 179], [x.note for x in r])
            self.assertEqual(r[1].note, "use-item-tech-speedup")
            self.assertEqual(int(p.items["6002"]), 0)
            self.assertEqual(p.castle_tech_queue, [])
            self.assertEqual(int(p.castle_tech.get("101", 0)), 2)
            r = game_logic.handle_message(state, make_frame(178, 12, proto.vint(1, 6030) + proto.vint(2, 1)))
            self.assertEqual((r[0].note, r[0].error_code), ("NO_TECH_QUEUE", 1))
            self.assertEqual(int(p.items["6030"]), 1)

            # 治疗加速 6050 仍不支持；已实现项落盘
            p.items["6050"] = 1
            r = game_logic.handle_message(state, make_frame(178, 13, proto.vint(1, 6050) + proto.vint(2, 1)))
            self.assertEqual((r[0].note, r[0].error_code), ("ITEM_USE_UNSUPPORTED", 1))
            self.assertEqual(int(p.items["6050"]), 1)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(int(saved["items"].get("6020", 0) or 0), 0)
            self.assertEqual(int(saved["buildings"][0]["level"]), 11)
            self.assertEqual(int(saved["castle_tech"].get("101", 0)), 2)
            self.assertAlmostEqual(float(saved["resources"]["1"]["stock"]), 21000.0, places=1)

    def test_use_item_178_reward_boxes_round184(self):
        """Round 184（E3 宝箱/补给 type=18 useType=1，15 种）：178 → 按 RewardConfData 奖励组发放。

        配置：`server/item_boxes.json`（analysis/r184_build_box_config.py 由 ItemConfData(type=18,
        useType=1)+RewardConfData_*.pbin 生成）：201=1级资源宝箱 → 101(木材)×50000+102(食物)×50000；
        100506=10万资源宝箱 → 141(10万木材)×1+143(10万石头)×1+144(10万黄金)×1；208=初级战斗补给 →
        木/石/金各 2000000。自建规则 ⚠️：资源类 itemId（101–154）入 p.resources[1..4].stock（cap clamp），
        其它 itemId 入背包；奖励组缺失的 11 种宝箱（25041 等）未收录 → ITEM_USE_UNSUPPORTED。
        """
        import tempfile

        cfg = player_data.load_box_config()
        boxes = cfg.get("boxes") or {}
        self.assertEqual(len(boxes), 15)
        self.assertEqual(boxes["201"]["rewards"], [{"id": 101, "num": 50000}, {"id": 102, "num": 50000}])
        self.assertEqual(boxes["100506"]["rewards"], [{"id": 141, "num": 1}, {"id": 143, "num": 1}, {"id": 144, "num": 1}])
        self.assertEqual([(r["id"], r["num"]) for r in boxes["208"]["rewards"]], [(101, 2000000), (103, 2000000), (104, 2000000)])
        missing_ids = [m["id"] for m in cfg["meta"]["missing_groups"]]
        self.assertIn(25041, missing_ids)  # 随机符文石箱奖励组缺失 → 未收录 ⚠️
        self.assertIn(25038, missing_ids)

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            cap = float(player_data.resource_cap(p))
            for k, v in (("1", 1000.0), ("2", 2000.0), ("3", 3000.0), ("4", 4000.0)):
                p.resources[k]["stock"] = v
            p.items.update({"201": 2, "202": 1, "100506": 1, "208": 1, "205": 1, "7201": 1})

            def send(t, iid, num, seq=20):
                return game_logic.handle_message(state, make_frame(t, seq, proto.vint(1, iid) + proto.vint(2, num)))

            def stock(k):
                return float(p.resources[k]["stock"])

            # 201×2：木材 +100000、食物 +100000
            r = send(178, 201, 2)
            self.assertEqual([x.msg_type for x in r], [552, 179], [x.note for x in r])
            self.assertEqual(r[1].note, "use-item-reward-box")
            self.assertEqual(int(p.items["201"]), 0)
            self.assertAlmostEqual(stock("1"), min(cap, 1000.0 + 100000.0), places=3)
            self.assertAlmostEqual(stock("2"), min(cap, 2000.0 + 100000.0), places=3)
            self.assertAlmostEqual(stock("3"), 3000.0, places=3)
            self.assertAlmostEqual(stock("4"), 4000.0, places=3)
            # 202×1：木材/食物/石头各 +50000
            r = send(178, 202, 1)
            self.assertEqual(r[1].note, "use-item-reward-box")
            self.assertAlmostEqual(stock("1"), min(cap, 101000.0 + 50000.0), places=3)
            self.assertAlmostEqual(stock("2"), min(cap, 102000.0 + 50000.0), places=3)
            self.assertAlmostEqual(stock("3"), min(cap, 3000.0 + 50000.0), places=3)
            # 100506×1：141(10万木材)/143(10万石头)/144(10万黄金) 各 1 → 各 +100000
            r = send(178, 100506, 1)
            self.assertEqual(r[1].note, "use-item-reward-box")
            self.assertAlmostEqual(stock("1"), min(cap, 151000.0 + 100000.0), places=3)
            self.assertAlmostEqual(stock("3"), min(cap, 53000.0 + 100000.0), places=3)
            self.assertAlmostEqual(stock("4"), min(cap, 4000.0 + 100000.0), places=3)
            w1, s1, g1 = stock("1"), stock("3"), stock("4")
            # 205×1：木/石/金各 +700000；208×1：木/石/金各 +2000000（均受 cap clamp）
            r = send(178, 205, 1)
            self.assertEqual(r[1].note, "use-item-reward-box")
            self.assertAlmostEqual(stock("1"), min(cap, w1 + 700000.0), places=3)
            self.assertAlmostEqual(stock("3"), min(cap, s1 + 700000.0), places=3)
            self.assertAlmostEqual(stock("4"), min(cap, g1 + 700000.0), places=3)
            w2, s2, g2 = stock("1"), stock("3"), stock("4")
            r = send(178, 208, 1)
            self.assertEqual(r[1].note, "use-item-reward-box")
            self.assertAlmostEqual(stock("1"), min(cap, w2 + 2000000.0), places=3)
            self.assertAlmostEqual(stock("3"), min(cap, s2 + 2000000.0), places=3)
            self.assertAlmostEqual(stock("4"), min(cap, g2 + 2000000.0), places=3)
            self.assertEqual(int(p.items["205"]), 0)
            self.assertEqual(int(p.items["208"]), 0)
            # 非 useType=1 的 type=18 道具（7201 生铁X30 useType=4）不在宝箱配置 → 不支持
            r = send(178, 7201, 1)
            self.assertEqual((r[0].note, r[0].error_code), ("ITEM_USE_UNSUPPORTED", 1))
            self.assertEqual(int(p.items["7201"]), 1)
            # 数量不足 → ITEM_NOT_ENOUGH 不改库存
            r = send(178, 201, 1)
            self.assertEqual((r[0].note, r[0].error_code), ("ITEM_NOT_ENOUGH", 1))
            self.assertAlmostEqual(stock("1"), min(cap, w2 + 2000000.0), places=3)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(int(saved["items"].get("201", 0) or 0), 0)
            self.assertEqual(int(saved["items"].get("100506", 0) or 0), 0)
            self.assertAlmostEqual(float(saved["resources"]["4"]["stock"]), min(cap, g2 + 2000000.0), places=1)

    def test_yingjie_pool_700_recruit_uses_ticket_and_activates_collector(self):
        """Round 99（D18）：自建英杰招募池 700（type=8 HRPT_YingJieRecruit）。
        单抽消耗传奇英杰招募券 2055×1，招募首位未拥有传奇英杰（女帝 id=15，5★），
        写入 is_collector_hero=True + 自由属性点 +10；RootAttr 的 proto_Hero 带
        isCollectorHero(field 34)=True；1288/1481 含池 700。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["2055"] = 1
            # 单抽（recruitType=1）：{1:poolId=700, 2:1, 3:2, 4:1, 7:0, 8:1}
            body = (
                proto.vint(1, hero_recruit.YINGJIE_POOL_ID)
                + proto.vint(2, 1)
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )
            replies = game_logic.handle_message(state, make_frame(492, 2, body))
            self.assertEqual([r.msg_type for r in replies], [493, 552], [r.note for r in replies])
            self.assertEqual((replies[0].error_code, replies[0].note), (0, "recruit pool=500 x1"))
            s = proto.as_dict(replies[0].body)
            pulls = s.get(1, [])
            self.assertEqual(len(pulls), 1)
            pull = proto.as_dict(pulls[0])
            item_ids = [proto.first_varint(proto.as_dict(x), 1) for x in pull.get(1, [])]
            self.assertIn(1015, item_ids)  # 女帝英雄卡 1000+15
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)  # 技能点 +10
            self.assertEqual(p.items.get("2055", 0), 0)  # 券已消耗
            hero = next((h for h in p.heroes if int(h.get("id", 0)) == 15), None)
            self.assertIsNotNone(hero)
            self.assertTrue(hero.get("is_collector_hero"))
            self.assertEqual(int(hero.get("star_level", 0)), 5)
            self.assertEqual(int(hero.get("attr_point", 0)), 10)
            # 552 RootAttr：heroInfo.heroData 中女帝条目带 field34=True
            root = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            hero_info = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            entries = [proto.as_dict(x) for x in hero_info.get(1, [])]
            nv = next(e for e in entries if proto.first_varint(e, 1) == 15)
            self.assertEqual(proto.first_varint(nv, 34), 1)  # bool true
            # 1288 / 1481 含官方 500 传奇英杰池
            for builder in (lambda: hero_recruit.build_time_limit_pool_s2c(player=p),
                            lambda: hero_recruit.build_all_pool_info_s2c()):
                d = proto.as_dict(builder())
                ids = [proto.first_varint(proto.as_dict(x), 1) for x in d.get(1, [])]
                self.assertIn(hero_recruit.YINGJIE_POOL_ID, ids)
            # 预览 1337 可构建且包含女帝奖励包 2000015
            prev = proto.as_dict(hero_recruit.build_pool_preview_s2c(hero_recruit.YINGJIE_POOL_ID))
            rids = [proto.first_varint(proto.as_dict(x), 1) for x in prev.get(2, [])]
            self.assertIn(2000015, rids)

    def test_yingjie_pool_rejects_without_enough_tickets(self):
        """Round 99（D18）：英杰池券不足时拒绝：单抽需 1 券、五连需 5 券；
        不抽卡、不扣券、不激活英雄。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["2055"] = 0
            before_heroes = [int(h.get("id", 0)) for h in p.heroes]
            body = proto.vint(1, hero_recruit.YINGJIE_POOL_ID) + proto.vint(2, 1) + proto.vint(7, 0) + proto.vint(8, 1)
            replies = game_logic.handle_message(state, make_frame(492, 2, body))
            self.assertEqual([r.msg_type for r in replies], [493])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual([int(h.get("id", 0)) for h in p.heroes], before_heroes)
            self.assertFalse(any(h.get("is_collector_hero") for h in p.heroes))
            # 1 张券也不够五连（需 5 张）
            p.items["2055"] = 1
            body5 = proto.vint(1, hero_recruit.YINGJIE_POOL_ID) + proto.vint(2, 2) + proto.vint(7, 0) + proto.vint(8, 1)
            replies = game_logic.handle_message(state, make_frame(492, 3, body5))
            self.assertEqual([r.msg_type for r in replies], [493])
            self.assertEqual((replies[0].error_code, replies[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(p.items.get("2055"), 1)
            self.assertEqual([int(h.get("id", 0)) for h in p.heroes], before_heroes)

    def test_yingjie_pool_five_pull_with_five_tickets_unit(self):
        """Round 101（D18b）：英杰池五连（recruitType=2）协议级验证（客户端按
        poolType==HRPT_YingJieRecruit 隐藏五连按钮，实机无入口，故仅单测）：
        5 张 2055 券 → 5 抽、消耗 5 券、依次招募 5 位未拥有传奇英杰（首张女帝 1015）、
        全部 5★/is_collector_hero/attr_point+10；技能点 +50；存档保持。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["2055"] = 5
            before_ids = {int(h.get("id", 0)) for h in p.heroes}
            before_skill = int(p.skill_points)
            body = (
                proto.vint(1, hero_recruit.YINGJIE_POOL_ID)
                + proto.vint(2, 2)  # HRT_Five
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )
            replies = game_logic.handle_message(state, make_frame(492, 2, body))
            self.assertEqual([r.msg_type for r in replies], [493, 552], [r.note for r in replies])
            self.assertEqual((replies[0].error_code, replies[0].note), (0, "recruit pool=500 x5"))
            s = proto.as_dict(replies[0].body)
            pulls = s.get(1, [])
            self.assertEqual(len(pulls), 5)
            cards = []
            for raw in pulls:
                pull = proto.as_dict(raw)
                cards.append(
                    [proto.first_varint(proto.as_dict(x), 1) for x in pull.get(1, [])]
                )
            self.assertIn(1015, cards[0])  # 首抽女帝
            self.assertEqual(p.items.get("2055", 0), 0)
            new_ids = [int(h.get("id", 0)) for h in p.heroes if int(h.get("id", 0)) not in before_ids]
            self.assertEqual(len(new_ids), 5)
            for hid in new_ids:
                hero = next(h for h in p.heroes if int(h.get("id", 0)) == hid)
                self.assertTrue(hero.get("is_collector_hero"), f"hero {hid} not activated")
                self.assertEqual(int(hero.get("star_level", 0)), 5)
                self.assertEqual(int(hero.get("attr_point", 0)), 10)
            self.assertEqual(int(p.skill_points), before_skill + 50)  # 5 抽 × 10
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.items.get("2055", 0), 0)
            for hid in new_ids:
                h2 = next(h for h in reloaded.heroes if int(h.get("id", 0)) == hid)
                self.assertTrue(h2.get("is_collector_hero"))
                self.assertEqual(int(h2.get("attr_point", 0)), 10)

    def test_sacred_exchange_collector_hero_1804_consumes_legendary_shards(self):
        """Round 89：传奇殿堂「招募券兑换」1804→1805：8 个满阶英雄信物（传说信物）→
        传奇英杰招募券(2055)×1 + 英雄重置券(2056)×1；非满阶/数量不符/不足被拒；存档保持。"""
        import tempfile
        import json

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            player_data.add_item(p, 19014, 10)  # 孙武信物 2→12（孙武 5★ 满阶）
            self.assertEqual(player_data.item_count(p, 19018), 3)  # 曹操信物（新档曹操 4★，非满阶）

            def exchange_body(specs: list[tuple[int, int, int]]) -> bytes:
                # specs: (subType/heroId, num, itemType)
                info = b""
                for item_id, num, itype in specs:
                    info += proto.message(
                        2, proto.vint(1, item_id) + proto.vint(2, num) + proto.vint(3, itype)
                    )
                return proto.message(1, info)

            # 正例：孙武信物 8 个（满阶英雄多余信物=传说信物）→ 1 次兑换
            r = game_logic.handle_message(state, make_frame(1804, 2, exchange_body([(14, 8, 1)])))
            self.assertEqual([x.msg_type for x in r], [552, 1805], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "RootAttrNtf"))
            self.assertEqual((r[1].error_code, r[1].note), (0, "sacred-exchange-collector-hero"))
            arr = proto.as_dict(proto.first_bytes(proto.as_dict(r[1].body), 1) or b"")
            got = [
                (proto.first_varint(proto.as_dict(x), 1), proto.first_varint(proto.as_dict(x), 2))
                for x in arr.get(1, [])
            ]
            self.assertEqual(got, [(2055, 1), (2056, 1)])
            self.assertEqual(player_data.item_count(p, 19014), 4)  # 12→4
            self.assertEqual(player_data.item_count(p, 19018), 3)  # 未动
            self.assertEqual(player_data.item_count(p, 2055), 1)
            self.assertEqual(player_data.item_count(p, 2056), 1)

            # 非满阶英雄信物（曹操 4★，19018）不算传说信物 → 拒绝
            player_data.add_item(p, 19018, 5)  # 3→8
            r = game_logic.handle_message(state, make_frame(1804, 3, exchange_body([(18, 8, 1)])))
            self.assertEqual([x.msg_type for x in r], [1805])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NOT_LEGENDARY_SHARD"))
            self.assertEqual(player_data.item_count(p, 19018), 8)
            # 总数不是 8 的倍数 → 拒绝
            r = game_logic.handle_message(state, make_frame(1804, 4, exchange_body([(14, 5, 1)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "EXCHANGE_COUNT_INVALID"))
            # 数量不足（只剩 4 个孙武信物，要 8）→ 拒绝
            r = game_logic.handle_message(state, make_frame(1804, 5, exchange_body([(14, 8, 1)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            # 空请求 → 拒绝
            r = game_logic.handle_message(state, make_frame(1804, 6, b""))
            self.assertEqual((r[0].error_code, r[0].note), (1, "EXCHANGE_EMPTY"))
            # 重载存档保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(player_data.item_count(p2, 2055), 1)
            self.assertEqual(player_data.item_count(p2, 2056), 1)
            self.assertEqual(player_data.item_count(p2, 19014), 4)

    def test_hero_atlas_task_1466_grants_reward(self):
        """Round 103（D9）：招募豪礼/英雄图鉴 1466 GrantAtlasReward_C2S{1:id} → 1467
        {1:ItemArray}。完成且未领取 → 置 hasReward、发奖（R143 按图标旁证对齐：传说 23002×1 /
        史诗 23001×2）、552 带 atlasTask；
        重复领取/未完成/未知 id 被拒；存档重登保持；cur=已拥有英雄+技能合并计数。"""
        import tempfile
        import json

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            counts = player_data.hero_atlas_counts(p)
            # 登录 552 已携带 heroInfo.atlasTask(21) 17 行（传说 1–10 / 史诗 13–19）
            tasks = {int(t["id"]): t for t in player_data.ensure_hero_atlas_tasks(p)}
            self.assertEqual(sorted(tasks), list(range(1, 11)) + list(range(13, 20)))
            for d in player_data.ATLAS_TASK_DEFS:
                row = tasks[int(d["id"])]
                self.assertEqual(row["cur"], counts.get(int(d["quality"]), 0))
                self.assertEqual(row["num"], int(d["num"]))
                self.assertFalse(row["hasReward"])

            before = player_data.item_count(p, 23002)
            r = game_logic.handle_message(state, make_frame(1466, 2, proto.vint(1, 1)))
            self.assertEqual([x.msg_type for x in r], [552, 1467], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "RootAttrNtf"))
            self.assertEqual((r[1].error_code, r[1].note), (0, "grant-atlas-reward id=1"))
            # 1467 body: field1 ItemArray{1: repeated ItemInfo{1:itemId, 2:itemNum}}
            arr = proto.as_dict(proto.first_bytes(proto.as_dict(r[1].body), 1) or b"")
            got = [
                (proto.first_varint(proto.as_dict(x), 1), proto.first_varint(proto.as_dict(x), 2))
                for x in arr.get(1, [])
            ]
            self.assertEqual(got, [(23002, 1)])  # 通用传说信物×1（R143 图标旁证对齐；旧自建 30137）
            self.assertEqual(player_data.item_count(p, 23002), before + 1)
            # 552 RootAttrNtf 中 heroInfo.atlasTask 的 id=1 hasReward(4)=true
            ra = proto.as_dict(r[0].body)
            root = proto.as_dict(proto.first_bytes(ra, 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            tasks_sent = {
                proto.first_varint(proto.as_dict(m), 1): proto.as_dict(m) for m in hi.get(21, [])
            }
            self.assertEqual(len(tasks_sent), 17)
            self.assertEqual(proto.first_varint(tasks_sent[1], 4, 0), 1)  # hasReward
            self.assertEqual(proto.first_varint(tasks_sent[1], 2, 0), counts.get(5, 0))  # cur
            self.assertEqual(proto.first_varint(tasks_sent[19], 3, 0), 19)  # num
            # Round 143：史诗档 id=13 领取 → 23001 通用史诗信物×2（紫胡须头像币图标一致）
            before_epic = player_data.item_count(p, 23001)
            r13 = game_logic.handle_message(state, make_frame(1466, 6, proto.vint(1, 13)))
            self.assertEqual([x.msg_type for x in r13], [552, 1467], [x.note for x in r13])
            arr13 = proto.as_dict(proto.first_bytes(proto.as_dict(r13[1].body), 1) or b"")
            got13 = [
                (proto.first_varint(proto.as_dict(x), 1), proto.first_varint(proto.as_dict(x), 2))
                for x in arr13.get(1, [])
            ]
            self.assertEqual(got13, [(23001, 2)])
            self.assertEqual(player_data.item_count(p, 23001), before_epic + 2)

            # 重复领取 → 拒绝且不再发奖
            r = game_logic.handle_message(state, make_frame(1466, 3, proto.vint(1, 1)))
            self.assertEqual([x.msg_type for x in r], [1467])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ATLAS_TASK_CLAIMED"))
            self.assertEqual(player_data.item_count(p, 23002), before + 1)
            # 未完成（id=17 需 19，史诗计数不足）→ 拒绝
            r = game_logic.handle_message(state, make_frame(1466, 4, proto.vint(1, 17)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ATLAS_TASK_NOT_COMPLETE"))
            # 未知 id → 拒绝
            r = game_logic.handle_message(state, make_frame(1466, 5, proto.vint(1, 999)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "ATLAS_TASK_UNKNOWN"))
            # 存档保持：重读 JSON，id=1 hasReward=true，23002 +1
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            t2 = {int(t["id"]): t for t in p2.hero_atlas_tasks}
            self.assertTrue(t2[1]["hasReward"])
            self.assertFalse(t2[2]["hasReward"])
            self.assertEqual(player_data.item_count(p2, 23002), before + 1)

    def test_trans_sacred_to_skill_point_1211(self):
        """Round 104（E4）：信物兑换技能点 1211 TransSacredObject2SkillPoint_C2S →
        1212 空 S2C + 552 RootAttrNtf。铜币分解：每枚消耗 50 铜币、q5=80/q4=40/q3=20/q2=10；
        帝国币分解：每枚消耗 5 帝国币、技能点 ×2。校验失败（非法 coinType/非信物/不足/空/货币不足）
        不改档；存档保持。"""
        import tempfile
        import json

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            c0 = {
                i: player_data.item_count(p, i)
                for i in (22065, 22001, 19014, 22048, 22054)
            }
            player_data.add_item(p, 22065, 1)  # 避芒击惰信物 q5
            player_data.add_item(p, 22001, 2)  # 火球轰击信物 q4 ×2
            player_data.add_item(p, 19014, 1)  # 孙武信物 q5
            player_data.add_item(p, 22048, 1)  # 冲击信物 q3
            player_data.add_item(p, 22054, 1)  # 激怒信物 q2
            sp0 = int(p.skill_points)
            cu0 = int(p.coins.get("2", 0))
            stock0 = float(p.resources["7"]["stock"])
            ag0 = int(p.coins.get("15", 0))

            def trans_body(objs: list[tuple[int, int]], coin_type: int) -> bytes:
                inner = b""
                for item_id, num in objs:
                    inner += proto.message(1, proto.vint(1, item_id) + proto.vint(2, num))
                return inner + proto.vint(2, coin_type)

            # 铜币分解：22065(q5×1)=80 + 22001(q4×2)=80 → +160 技能点；3 枚 ×50 = 150 铜币
            r = game_logic.handle_message(
                state, make_frame(1211, 2, trans_body([(22065, 1), (22001, 2)], 2))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1212], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "RootAttrNtf"))
            self.assertEqual(r[1].error_code, 0)
            self.assertEqual(int(p.skill_points), sp0 + 160)
            self.assertEqual(player_data.item_count(p, 22065), c0[22065])
            self.assertEqual(player_data.item_count(p, 22001), 0)
            self.assertEqual(int(p.coins.get("2", 0)), cu0 - 150)
            self.assertAlmostEqual(float(p.resources["7"]["stock"]), stock0 - 150, places=3)
            # 552 RootAttrNtf: heroInfo.skill_points(8) 已更新
            ra = proto.as_dict(r[0].body)
            root = proto.as_dict(proto.first_bytes(ra, 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            self.assertEqual(proto.first_varint(hi, 8, 0), sp0 + 160)
            # 未选中的信物不动
            self.assertEqual(player_data.item_count(p, 19014), c0[19014] + 1)
            self.assertEqual(player_data.item_count(p, 22054), 1)

            # 帝国币分解：19014(q5×1)=80*2 + 22048(q3×1)=20*2 → +200 技能点；2 枚 ×5 = 10 帝国币
            r = game_logic.handle_message(
                state, make_frame(1211, 3, trans_body([(19014, 1), (22048, 1)], 15))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1212], [x.note for x in r])
            self.assertEqual(r[1].error_code, 0)
            self.assertEqual(int(p.skill_points), sp0 + 160 + 200)
            self.assertEqual(player_data.item_count(p, 19014), c0[19014])
            self.assertEqual(player_data.item_count(p, 22048), 0)
            self.assertEqual(int(p.coins.get("15", 0)), ag0 - 10)

            # 拒绝：非法 coinType / 非信物 / 信物不足 / 空列表 → 不改档
            r = game_logic.handle_message(
                state, make_frame(1211, 4, trans_body([(22054, 1)], 99))
            )
            self.assertEqual([x.msg_type for x in r], [1212])
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_TYPE_INVALID"))
            r = game_logic.handle_message(
                state, make_frame(1211, 5, trans_body([(6003, 1)], 2))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "NOT_SACRED_OBJECT"))
            r = game_logic.handle_message(
                state, make_frame(1211, 6, trans_body([(22001, 1)], 2))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            r = game_logic.handle_message(state, make_frame(1211, 7, b""))
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_TYPE_INVALID"))
            r = game_logic.handle_message(
                state, make_frame(1211, 8, proto.vint(2, 2))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "EMPTY"))
            self.assertEqual(int(p.skill_points), sp0 + 360)
            self.assertEqual(player_data.item_count(p, 22054), 1)

            # 货币不足：铜币置 10，q2 信物需 50 → COIN_NOT_ENOUGH，信物/技能点不动
            p.coins["2"] = 10
            p.resources["7"]["stock"] = 10.0
            r = game_logic.handle_message(
                state, make_frame(1211, 9, trans_body([(22054, 1)], 2))
            )
            self.assertEqual([x.msg_type for x in r], [1212])
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_NOT_ENOUGH"))
            self.assertEqual(int(p.skill_points), sp0 + 360)
            self.assertEqual(player_data.item_count(p, 22054), 1)
            self.assertEqual(int(p.coins.get("2", 0)), 10)

            # 存档保持：技能点 +360；已兑换信物不再有，22054 仍 1
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(int(p2.skill_points), sp0 + 360)
            self.assertEqual(player_data.item_count(p2, 22065), c0[22065])
            self.assertEqual(player_data.item_count(p2, 22001), 0)
            self.assertEqual(player_data.item_count(p2, 19014), c0[19014])
            self.assertEqual(player_data.item_count(p2, 22048), 0)
            self.assertEqual(player_data.item_count(p2, 22054), 1)
            # 帝国币为沙盒“接近无限”货币：__post_init__ 会把低于 NEAR_INFINITE_COIN 的余额补足，
            # 故重载后恢复 999_999_999（本次会话内已校验 999_999_999-10 = 999_999_989）。
            self.assertEqual(int(p2.coins.get("15", 0)), player_data.NEAR_INFINITE_COIN)

    def test_recruit_auto_decompose_492_493(self):
        """Round 107（E4b）：招募自动分解 492 field4/5 → 493 autoCost/decomposeNum/gainedSkillPoint。

        每张技能卡：铜币 50 / 帝国币 5（MiscConf.heroConf.heroRecruitAutoCopperCost/SilverCost 官方值）；
        技能点 q2=10/q3=20（5*2^(q-1)，帝国币分解 ×2）；493 field3 gainedSkillPoint = 卡池固定技能点
        + 自动分解技能点；自动分解的卡不入包，其它抽到的信物/技能卡入包；货币不足不分解、卡片入包。
        """
        import json
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player

            def body(
                pool: int = 600, *, quality: int | None = None, coin: int | None = None, auto: bool = True
            ) -> bytes:
                b = (
                    proto.vint(1, pool)
                    + proto.vint(2, 1)
                    + proto.vint(3, 2)
                    + proto.vint(7, 0)
                    + proto.vint(8, 1)
                )
                if auto:
                    b += proto.vint(4, 1)
                    if quality is not None and coin is not None:
                        b += proto.message(5, proto.vint(1, quality) + proto.vint(2, coin))
                return b

            def run(pull, b, seq):
                # 避免连续单抽触发 5 抽保底替换掉我们构造的抽卡结果
                # Round 137：pityOrange 分池持久化 → 同步清零各池 pity
                if isinstance(p.hero_recruit, dict):
                    p.hero_recruit["pityOrange"] = 0
                    for _st in (p.hero_recruit.get("extroByPool") or {}).values():
                        if isinstance(_st, dict):
                            _st["pityOrange"] = 0
                with mock.patch.object(hero_recruit, "_draw_one", return_value=pull):
                    return game_logic.handle_message(state, make_frame(492, seq, b))

            def cost_pairs(s):
                return [
                    (proto.first_varint(proto.as_dict(x), 1), proto.first_varint(proto.as_dict(x), 2))
                    for x in s.get(4, [])
                ]

            # --- 铜币自动分解 q2（20057 谋略训练）：gained = 10 卡池 + 10 分解 = 20；-50 铜币 ---
            sp0 = int(p.skill_points)
            cu0 = int(p.coins.get("2", 0))
            stock0 = float(p.resources["7"]["stock"])
            c57 = player_data.item_count(p, 20057)
            r = run([(20057, 1)], body(quality=2, coin=2), 2)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 20)  # gainedSkillPoint 总量
            self.assertEqual(cost_pairs(s), [(2, 50)])  # autoCost: 铜币 50
            self.assertEqual(int(proto.first_varint(s, 5, 0)), 1)  # decomposeNum
            self.assertEqual(int(p.skill_points), sp0 + 20)
            self.assertEqual(int(p.coins.get("2", 0)), cu0 - 50)
            self.assertAlmostEqual(float(p.resources["7"]["stock"]), stock0 - 50, places=3)
            self.assertEqual(player_data.item_count(p, 20057), c57)  # 分解的卡不入包
            nd = [proto.as_dict(x) for x in s.get(13, [])]
            self.assertEqual(
                [(proto.first_varint(x, 1), proto.first_varint(x, 2)) for x in nd],
                [(0, 20057)],
            )
            pull0 = proto.as_dict(next(iter(s[1])))
            self.assertEqual(
                [proto.first_varint(proto.as_dict(x), 1) for x in pull0.get(1, [])], [20057]
            )  # 卡片仍在 493 items 中供结果页展示

            # --- 铜币自动分解 q3（20048 冲击）：分解 +20；gained = 10 + 20 = 30；-50 铜币 ---
            r = run([(20048, 1)], body(quality=3, coin=2), 3)
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 30)
            self.assertEqual(cost_pairs(s), [(2, 50)])
            self.assertEqual(int(p.skill_points), sp0 + 20 + 30)
            self.assertEqual(int(p.coins.get("2", 0)), cu0 - 100)
            self.assertEqual(player_data.item_count(p, 20048), 0)

            # --- 帝国币自动分解 q2：-5 帝国币，技能点 ×2 → 20；gained = 10 + 20 = 30 ---
            ag0 = int(p.coins.get("15", 0))
            cu1 = int(p.coins.get("2", 0))
            r = run([(20057, 1)], body(quality=2, coin=15), 4)
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 30)
            self.assertEqual(cost_pairs(s), [(15, 5)])
            self.assertEqual(int(p.skill_points), sp0 + 20 + 30 + 30)
            self.assertEqual(int(p.coins.get("15", 0)), ag0 - 5)
            self.assertEqual(int(p.coins.get("2", 0)), cu1)  # 铜币不动
            self.assertEqual(player_data.item_count(p, 20057), c57)

            # --- 设置不匹配（只勾选 3 星，抽到 2 星）：不分解，技能卡入包 ---
            sp1 = int(p.skill_points)
            cu2 = int(p.coins.get("2", 0))
            r = run([(20057, 1)], body(quality=3, coin=2), 5)
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)
            self.assertEqual(cost_pairs(s), [])
            self.assertEqual(int(proto.first_varint(s, 5, 0)), 0)
            self.assertEqual(player_data.item_count(p, 20057), c57 + 1)  # 入包
            self.assertEqual(int(p.skill_points), sp1 + 10)
            self.assertEqual(int(p.coins.get("2", 0)), cu2)

            # --- 关闭自动分解（field4=0）：技能卡入包 ---
            r = run([(20048, 1)], body(auto=False), 6)
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)
            self.assertEqual(cost_pairs(s), [])
            self.assertEqual(player_data.item_count(p, 20048), 1)

            # --- 货币不足（铜币仅 10）：不分解，卡片入包，不扣费/不给分解点 ---
            p.coins["2"] = 10
            p.resources["7"]["stock"] = 10.0
            sp2 = int(p.skill_points)
            r = run([(20057, 1)], body(quality=2, coin=2), 7)
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)
            self.assertEqual(cost_pairs(s), [])
            self.assertEqual(int(proto.first_varint(s, 5, 0)), 0)
            self.assertEqual(int(p.skill_points), sp2 + 10)
            self.assertEqual(int(p.coins.get("2", 0)), 10)
            self.assertEqual(player_data.item_count(p, 20057), c57 + 2)

            # --- 抽到的信物/技能信物也入包（19014 英雄信物、22065 技能信物×2）---
            t14 = player_data.item_count(p, 19014)
            t65 = player_data.item_count(p, 22065)
            r = run([(19014, 1), (22065, 2)], body(auto=False), 8)
            s = proto.as_dict(r[0].body)
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)
            self.assertEqual(player_data.item_count(p, 19014), t14 + 1)
            self.assertEqual(player_data.item_count(p, 22065), t65 + 2)

            # --- 存档保持 ---
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(int(p2.skill_points), int(p.skill_points))
            self.assertEqual(player_data.item_count(p2, 20057), c57 + 2)
            self.assertEqual(player_data.item_count(p2, 20048), 1)
            self.assertEqual(player_data.item_count(p2, 19014), t14 + 1)

    def test_recruit_auto_stage_up_492_493(self):
        """Round 131（D10）：招募自动进阶（492 field9/10 → 493 field12 levelUpStageInfo）。

        客户端 HoverInfo 原文：1) 自动进阶优先于自动分解；2) 若升阶需两个信物，会消耗背包中可用的
        一个信物；3) 自动进阶对连续招募不生效。升阶需求 SKILL_STAGE_SACRED_COST{2:1,3:1,4:2,5:2}；
        技能卡 20000+(skillId%100000) / 信物 22000+(skillId%100000) 均按 1 个信物等价计入本次升阶。
        """
        import json
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player

            def body(
                pool: int = 600,
                *,
                recruit_type: int = 1,
                blue: bool = False,
                purple: bool = False,
                cont: int | None = None,
                auto: bool = False,
                quality: int | None = None,
                coin: int | None = None,
            ) -> bytes:
                b = (
                    proto.vint(1, pool)
                    + proto.vint(2, recruit_type)
                    + proto.vint(3, 2)
                    + proto.vint(8, 1)
                )
                if cont is not None:
                    b += proto.vint(6, cont)
                if blue:
                    b += proto.vint(9, 1)
                if purple:
                    b += proto.vint(10, 1)
                if auto:
                    b += proto.vint(4, 1)
                    if quality is not None and coin is not None:
                        b += proto.message(5, proto.vint(1, quality) + proto.vint(2, coin))
                return b

            def run(pull, b, seq):
                if isinstance(p.hero_recruit, dict):
                    p.hero_recruit["pityOrange"] = 0
                    for _st in (p.hero_recruit.get("extroByPool") or {}).values():
                        if isinstance(_st, dict):
                            _st["pityOrange"] = 0
                with mock.patch.object(hero_recruit, "_draw_one", return_value=pull):
                    return game_logic.handle_message(state, make_frame(492, seq, b))

            def skill_stage(sid: int) -> int:
                return int(next(s for s in p.skills if int(s["id"]) == sid)["stage"])

            def stage_info(s):
                out = []
                for x in s.get(12, []):
                    d = proto.as_dict(x)
                    out.append({k: proto.first_varint(d, k, 0) for k in (1, 2, 3, 4, 5, 6)})
                return out

            def pull_items(s, idx=0):
                pull0 = proto.as_dict(list(s[1])[idx])
                return [proto.first_varint(proto.as_dict(x), 1) for x in pull0.get(1, [])]

            # 200020（蜀汉? 4★ q4）由初始英雄 4 拥有（stage1）；卡片 20020 ↔ 技能 200020。
            self.assertEqual(skill_stage(200020), 1)
            c20 = player_data.item_count(p, 20020)
            bag20 = player_data.item_count(p, 22020)

            # --- 四星自动进阶：抽到 4★ 技能卡 20020 → 直接升阶 1→2（消耗卡片、不入包、不分解）---
            r = run([(20020, 1)], body(purple=True), 2)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 2)
            self.assertEqual(player_data.item_count(p, 20020), c20)  # 卡片被消耗，未入包
            self.assertEqual(player_data.item_count(p, 22020), bag20)  # 背包信物未动
            self.assertEqual(pull_items(s), [20020])  # 结果页仍展示抽到的卡
            self.assertEqual(
                stage_info(s),
                [{1: 200020, 2: 4, 3: 2, 4: 0, 5: 1, 6: 0}],
            )
            self.assertEqual(p.skill_cost_sacred["200020"]["22020"], 1)

            # --- 仅勾选三星（blue）时 4★ 卡不进阶：卡片入包 ---
            r = run([(20020, 1)], body(blue=True), 3)
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 2)
            self.assertEqual(player_data.item_count(p, 20020), c20 + 1)
            self.assertEqual(stage_info(s), [])

            # --- 四星自动进阶再次命中（2→3，需 1 信物）---
            c20 = player_data.item_count(p, 20020)
            r = run([(20020, 1)], body(purple=True), 4)
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 3)
            self.assertEqual(player_data.item_count(p, 20020), c20)
            self.assertEqual(stage_info(s), [{1: 200020, 2: 4, 3: 3, 4: 0, 5: 2, 6: 0}])

            # --- 3→4 需 2 信物：抽到 1 张卡 + 消耗背包 1 个信物；自动进阶优先于自动分解 ---
            p.items["22020"] = 1
            c48 = player_data.item_count(p, 20048)
            r = run([(20020, 1), (20048, 1)], body(purple=True, auto=True, quality=3, coin=2), 5)
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 4)  # 卡片 + 背包信物 → 3→4
            self.assertEqual(player_data.item_count(p, 22020), 0)
            self.assertEqual(player_data.item_count(p, 20020), c20)  # 卡片被进阶消耗
            self.assertEqual(player_data.item_count(p, 20048), c48)  # 20048 未入包（走自动分解）
            self.assertEqual(int(proto.first_varint(s, 5, 0)), 1)  # 只分解了 1 张（20048）
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10 + 20)  # 卡池 10 + q3 分解 20
            self.assertEqual(stage_info(s), [{1: 200020, 2: 4, 3: 4, 4: 0, 5: 3, 6: 0}])
            self.assertEqual(p.skill_cost_sacred["200020"]["22020"], 4)

            # --- 4→5 需 2 信物：只抽到 1 张卡且背包无信物 → 不进阶，卡片入包 ---
            c20 = player_data.item_count(p, 20020)
            r = run([(20020, 1)], body(purple=True), 6)
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 4)
            self.assertEqual(player_data.item_count(p, 20020), c20 + 1)
            self.assertEqual(stage_info(s), [])

            # --- 连续招募不生效（rule 3）：type=6 / continueNum=2 → 2 抽均不进阶、卡片入包 ---
            c20 = player_data.item_count(p, 20020)
            r = run([(20020, 1)], body(recruit_type=6, cont=2, purple=True), 7)
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 4)
            self.assertEqual(player_data.item_count(p, 20020), c20 + 2)
            self.assertEqual(stage_info(s), [])

            # --- 自动进阶优先于自动分解（rule 1，同一张卡）：4→5 需 2 信物，抽到 1 张 + 背包 1 个信物，
            #     同时勾选四星自动分解（铜币）→ 卡片被进阶消耗，不分解（decomposeNum=0 / autoCost 空）---
            p.items["22020"] = 1
            c20 = player_data.item_count(p, 20020)
            r = run([(20020, 1)], body(purple=True, auto=True, quality=4, coin=2), 8)
            s = proto.as_dict(r[0].body)
            self.assertEqual(skill_stage(200020), 5)
            self.assertEqual(player_data.item_count(p, 22020), 0)
            self.assertEqual(player_data.item_count(p, 20020), c20)
            self.assertEqual(int(proto.first_varint(s, 5, 0)), 0)  # 未分解
            self.assertEqual(s.get(4, []), [])  # 无 autoCost
            self.assertEqual(int(proto.first_varint(s, 3, 0)), 10)  # 只有卡池固定技能点
            self.assertEqual(stage_info(s), [{1: 200020, 2: 4, 3: 5, 4: 0, 5: 4, 6: 0}])

            # --- 存档保持 ---
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(
                int(next(x for x in p2.skills if int(x["id"]) == 200020)["stage"]), 5
            )
            self.assertEqual(int(p2.skill_cost_sacred["200020"]["22020"]), 6)

    def test_skill_level_cost_by_quality_1024_1025(self):
        """Round 132（D12）：1024「强化」费用按技能品质分档（Q2=40/Q3=50/Q4=60/Q5=80 × 档位系数
        1,2,6,10,14,18,22,26,30），与实机客户端「强化」按钮显示一致；只扣技能点、不扣铜钱。

        实机读数：3★ 休整 Lv5→6=700（r2000）、5★ 蛮勇侵袭 Lv3→4=480（r2007/r2015）、
        2★ 激怒 Lv1→2=40（r2010）、4★ 持久战 Lv1→2=60（r1930）。
        """
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            # 补学 3★ 休整 Lv5 / 5★ 蛮勇侵袭 Lv3 / 2★ 激怒 Lv1 / 4★ 持久战 Lv1（测试初始存档无这些技能）
            for sid, lv in ((200049, 5), (200080, 3), (200054, 1), (200034, 1)):
                p.skills.append({"id": sid, "level": lv, "stage": 1})
            p.skill_points = 2000
            copper_before = float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"])
            # 3★ 休整 5→6：扣 700（旧 Q4 表会扣 840）
            r = game_logic.handle_message(state, make_frame(1024, 2, proto.vint(1, 200049)))
            self.assertEqual([x.msg_type for x in r], [1025, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-skill-level-up"))
            self.assertEqual(int(next(s for s in p.skills if int(s["id"]) == 200049)["level"]), 6)
            self.assertEqual(int(p.skill_points), 1300)  # 2000 - 700
            # 5★ 蛮勇侵袭 3→4：扣 480（旧表会扣 360）
            r = game_logic.handle_message(state, make_frame(1024, 3, proto.vint(1, 200080)))
            self.assertEqual([x.msg_type for x in r], [1025, 552])
            self.assertEqual(int(next(s for s in p.skills if int(s["id"]) == 200080)["level"]), 4)
            self.assertEqual(int(p.skill_points), 820)  # 1300 - 480
            # 2★ 激怒 1→2：扣 40
            r = game_logic.handle_message(state, make_frame(1024, 4, proto.vint(1, 200054)))
            self.assertEqual([x.msg_type for x in r], [1025, 552])
            self.assertEqual(int(next(s for s in p.skills if int(s["id"]) == 200054)["level"]), 2)
            self.assertEqual(int(p.skill_points), 780)  # 820 - 40
            # 4★ 持久战 1→2：扣 60
            r = game_logic.handle_message(state, make_frame(1024, 5, proto.vint(1, 200034)))
            self.assertEqual([x.msg_type for x in r], [1025, 552])
            self.assertEqual(int(next(s for s in p.skills if int(s["id"]) == 200034)["level"]), 2)
            self.assertEqual(int(p.skill_points), 720)  # 780 - 60
            self.assertAlmostEqual(
                float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"]),
                copper_before,
                places=1,
            )
            # 技能点不足：5★ Lv4→5 需 800 > 720 → 1025 错误、等级不变、不扣
            r = game_logic.handle_message(state, make_frame(1024, 6, proto.vint(1, 200080)))
            self.assertEqual([x.msg_type for x in r], [1025])
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_LEVEL_UP_FAILED"))
            self.assertEqual(int(next(s for s in p.skills if int(s["id"]) == 200080)["level"]), 4)
            self.assertEqual(int(p.skill_points), 720)
            # 存档保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(int(p2.skill_points), 720)
            self.assertEqual(int(next(s for s in p2.skills if int(s["id"]) == 200049)["level"]), 6)
            self.assertEqual(int(next(s for s in p2.skills if int(s["id"]) == 200080)["level"]), 4)
            self.assertEqual(int(next(s for s in p2.skills if int(s["id"]) == 200034)["level"]), 2)

    def test_recruit_pity_counters_official_alignment_round133(self):
        """Round 133（D8/抽卡保底计数官方对照）：extroInfo(26) 的 before*/next* 对齐官方 552 抓包语义。

        beforeOrange/beforePurple = 当前累计未出橙/紫抽数（fresh=0）；
        nextOrange/nextPurple = 距下次必得还差抽数（fresh 橙=25、紫=5；池 4 英雄祈愿 橙=50）。
        官方证据 analysis/official_rootattr_big/552_004.json：池 2 beforeOrange=1,nextOrange=24；
        池 4 beforePurple=2,nextPurple=3,nextOrange=50；池 202 抽到英雄后 before=0,next=25。
        """
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            # 未抽卡：552 extroInfo 每池一条，before=0；next 橙=25（池 4=50）、紫=5
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            ex = {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}
            self.assertEqual(len(ex), 56)  # R144：原 25 池 + 26 个官方心愿池；R168：+5 复刻池
            for pid, o_pity in ((600, 25), (15, 25), (4, 50)):
                e = ex[pid]
                self.assertEqual(proto.first_varint(e, 4, 0), 0)  # beforeOrange
                self.assertEqual(proto.first_varint(e, 5, 0), 0)  # beforePurple
                self.assertEqual(proto.first_varint(e, 7, 0), o_pity)  # nextOrange
                self.assertEqual(proto.first_varint(e, 8, 0), 5)  # nextPurple
            # 1288 explicitInfo：默认池 600，nextOrange=25 / nextPurple=5
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            f = proto.as_dict(next(x for x in r if x.msg_type == 1288).body)
            explicit = proto.as_dict(proto.first_bytes(f, 3) or b"")
            self.assertEqual(proto.first_varint(explicit, 1, 0), 600)
            self.assertEqual(proto.first_varint(explicit, 2, 0), 25)
            self.assertEqual(proto.first_varint(explicit, 3, 0), 5)
            # 池 600 单抽（mock 为技能卡 20053，不出英雄）：before/next = 1/24、2/23；紫 1/4、2/3
            p.items["39002"] = 20

            def run(pull, seq):
                if isinstance(p.hero_recruit, dict):
                    p.hero_recruit["pityOrange"] = 0  # 关闭自建 5 抽保底注入，精确验证计数
                b = (
                    proto.vint(1, 600)
                    + proto.vint(2, 1)
                    + proto.vint(3, 2)
                    + proto.vint(7, 0)
                    + proto.vint(8, 1)
                )
                with mock.patch.object(hero_recruit, "_draw_one", return_value=pull):
                    return game_logic.handle_message(state, make_frame(492, seq, b))

            run([(20053, 1)], 3)
            extro = p.hero_recruit["extro"]
            self.assertEqual(extro["poolId"], 600)
            self.assertEqual(extro["gainedOrange"], 0)
            self.assertEqual((extro["beforeOrange"], extro["nextOrange"]), (1, 24))
            self.assertEqual((extro["beforePurple"], extro["nextPurple"]), (1, 4))
            run([(20053, 1)], 4)
            extro = p.hero_recruit["extro"]
            self.assertEqual((extro["beforeOrange"], extro["nextOrange"]), (2, 23))
            self.assertEqual((extro["beforePurple"], extro["nextPurple"]), (2, 3))
            # 抽到英雄卡 1001（英雄 1 未拥有）→ 重置：before 0；next 橙 25 / 紫 5；gainedOrange=1
            run([(1001, 1)], 5)
            extro = p.hero_recruit["extro"]
            self.assertEqual(extro["gainedOrange"], 1)
            self.assertEqual((extro["beforeOrange"], extro["nextOrange"]), (0, 25))
            self.assertEqual((extro["beforePurple"], extro["nextPurple"]), (0, 5))
            # 552 下发同一计数（池 600）：4=0,5=0,7=25,8=5
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            ex = {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}
            e600 = ex[600]
            self.assertEqual(proto.first_varint(e600, 4, 0), 0)
            self.assertEqual(proto.first_varint(e600, 5, 0), 0)
            self.assertEqual(proto.first_varint(e600, 7, 0), 25)
            self.assertEqual(proto.first_varint(e600, 8, 0), 5)

    def test_continue_recruit_auto_stop_round134(self):
        """Round 134（D10 连续招募）：`continueRecruitNum` / recruitType 4/6 连续招募按余额自动停止。

        - 官方说明“铜币不足自动停止招募”；服务端 `_affordable_count` 按 `pool_cost(pool_id,n)`
          （5 连价+单抽价）找可全额支付的最大 n：0<n<请求 → 只抽 n 次并正常回 493+552；
          n=0 → 493 error（RESOURCE_NOT_ENOUGH / COIN_NOT_ENOUGH / ITEM_NOT_ENOUGH），不抽不扣。
        - 实际可抽次数以 493 field1 pulls 条数为准（连续招募弹窗脚本未取到，停止提示/剩余次数未实机）。
        """
        import json
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player

            def body(pool: int, rtype: int, cont: int) -> bytes:
                return (
                    proto.vint(1, pool)
                    + proto.vint(2, rtype)
                    + proto.vint(6, cont)
                    + proto.vint(7, 0)
                    + proto.vint(8, 0)
                )

            def run(pool: int, rtype: int, cont: int, seq: int):
                if isinstance(p.hero_recruit, dict):
                    p.hero_recruit["pityOrange"] = 0  # 防止自建 5 抽保底替换抽卡结果影响计数
                    for _st in (p.hero_recruit.get("extroByPool") or {}).values():
                        if isinstance(_st, dict):
                            _st["pityOrange"] = 0
                with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                    return game_logic.handle_message(state, make_frame(492, seq, body(pool, rtype, cont)))

            # --- 池 1（铜币 500/单抽，2500/5连）：铜币 1200，请求连续 10 抽 → 自动停止在 2 抽（1000）---
            p.resources["7"]["stock"] = 1200.0
            p.coins[str(player_data.COIN_COPPER)] = 1200
            sp0 = int(p.skill_points)
            r = run(1, 4, 10, 2)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 2)  # 实际只抽 2 次
            self.assertEqual(float(p.resources["7"]["stock"]), 200.0)  # 扣 2×500=1000
            self.assertEqual(int(p.skill_points), sp0)  # 池 1 每抽 0 技能点（POOL_SKILL_POINTS[1]=0）
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 2)
            self.assertEqual(int(p.hero_recruit["extro"]["recruitIndex"]), 2)
            # --- 铜币 300：一次都抽不起 → 493 error RESOURCE_NOT_ENOUGH，不抽不扣 ---
            p.resources["7"]["stock"] = 300.0
            p.coins[str(player_data.COIN_COPPER)] = 300
            sp1 = int(p.skill_points)
            r = run(1, 4, 10, 3)
            self.assertEqual([x.msg_type for x in r], [493], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (1, "RESOURCE_NOT_ENOUGH"))
            self.assertEqual(float(p.resources["7"]["stock"]), 300.0)
            self.assertEqual(int(p.skill_points), sp1)
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 2)
            # --- 池 2（帝国币 198/单抽，928/5连）：余额 1000，recruitType=6 连续 6 抽 → 5 抽（928）---
            p.coins["15"] = 1000
            sp2 = int(p.skill_points)
            r = run(2, 6, 6, 4)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 5)
            self.assertEqual(int(p.coins.get("15", 0)), 72)  # 1000 - 928
            self.assertEqual(int(p.skill_points), sp2 + 10 * 5)
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 7)
            # --- 帝国币 0：拒抽 COIN_NOT_ENOUGH ---
            p.coins["15"] = 0
            r = run(2, 6, 6, 5)
            self.assertEqual([x.msg_type for x in r], [493])
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_NOT_ENOUGH"))
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 7)
            # --- 池 600（江山画令 1/张）：2 张券请求连续 10 抽 → 2 抽；0 张 → ITEM_NOT_ENOUGH ---
            p.items["39002"] = 2
            sp3 = int(p.skill_points)
            r = run(600, 4, 10, 6)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 2)
            self.assertEqual(player_data.item_count(p, 39002), 0)
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 9)
            r = run(600, 4, 5, 7)
            self.assertEqual([x.msg_type for x in r], [493])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(int(p.hero_recruit.get("totalRecruitCnt", 0)), 9)
            self.assertGreaterEqual(int(p.skill_points), sp3)
            # --- 存档保持 ---
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(int(saved.get("hero_recruit", {}).get("totalRecruitCnt", 0)), 9)

    def test_extro_old_save_normalization_round135(self):
        """Round 135（R133 证据矛盾核查）：旧 extro 归一 + since 派生验收。

        背景：R133 实机抽前 552 在池 600 显示 0/25，而抽后 3/22、日志 pity=3。核查：
        备份存档 extro={poolId:201, sinceOrange:2, sincePurple:2, beforeOrange:9, nextOrange:8(旧10进制),
        since* 缺省/旧值}，pityOrange=2。抽前 552 对当前池 201 仍发旧字段 9/8（R133 补丁前缺陷），
        池 600 为非当前池默认 0/25；抽 1 次池 600 用共享 sinceOrange=2 → 抽后 3/22；日志 pity=3 是
        pityOrange 2+1。现验证：注入 sinceOrange=2 后登录 552 派生 before=2/next=23；旧档无 since*
        时由旧 before/next(=9/8) 反推 since=2 同样归一；单抽 1 次后 3/22。
        """
        import json
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player

            def extro_map() -> dict:
                ua = proto.as_dict(player_data.build_user_attr(p))
                hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
                hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
                return {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}

            def fields(e: dict) -> tuple:
                return (
                    proto.first_varint(e, 4, 0),  # beforeOrange
                    proto.first_varint(e, 7, 0),  # nextOrange
                    proto.first_varint(e, 5, 0),  # beforePurple
                    proto.first_varint(e, 8, 0),  # nextPurple
                )

            # --- 情况 A：新档 sinceOrange=2/sincePurple=2，旧 before/next 残留 9/8 应被 since 派生覆盖 ---
            p.hero_recruit = dict(p.hero_recruit or {})
            p.hero_recruit["extro"] = {
                "poolId": 600,
                "gainedOrange": 0,
                "recruitIndex": 42,
                "beforeOrange": 9,
                "beforePurple": 9,
                "nextOrange": 8,
                "nextPurple": 8,
                "sinceOrange": 2,
                "sincePurple": 2,
                "confirmatSet": True,
                "isInheritSet": False,
            }
            p.hero_recruit["pityOrange"] = 2
            ex = extro_map()
            self.assertEqual(fields(ex[600]), (2, 23, 2, 3))  # before=2/next=23、紫 2/3
            self.assertEqual(fields(ex[201]), (0, 25, 0, 5))  # 非当前池默认
            # --- 情况 B：旧档 extro 无 since*（只有旧 10 进制 before/next=9/8）→ 反推 since=2 归一 ---
            p.hero_recruit["extro"] = {
                "poolId": 600,
                "gainedOrange": 0,
                "recruitIndex": 42,
                "beforeOrange": 9,
                "beforePurple": 9,
                "nextOrange": 8,
                "nextPurple": 8,
                "confirmatSet": True,
                "isInheritSet": False,
            }
            ex = extro_map()
            self.assertEqual(fields(ex[600]), (2, 23, 2, 3))
            # --- 单抽 1 次池 600（mock 技能卡 20053，不出英雄）：since 2→3，552 显示 3/22、紫 3/2 ---
            body = (
                proto.vint(1, 600)
                + proto.vint(2, 1)
                + proto.vint(3, 2)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 2, body))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            extro = p.hero_recruit["extro"]
            self.assertEqual(extro["gainedOrange"], 0)
            self.assertEqual((extro["sinceOrange"], extro["sincePurple"]), (3, 3))
            self.assertEqual((extro["beforeOrange"], extro["nextOrange"]), (3, 22))
            self.assertEqual((extro["beforePurple"], extro["nextPurple"]), (3, 2))
            ex = extro_map()
            self.assertEqual(fields(ex[600]), (3, 22, 3, 2))  # 登录/552 同值
            # --- 存档保持 ---
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(int(saved["hero_recruit"]["extro"]["sinceOrange"]), 3)
            self.assertEqual(int(saved["hero_recruit"]["extro"]["beforeOrange"]), 3)
            self.assertEqual(int(saved["hero_recruit"]["extro"]["nextOrange"]), 22)

    def test_extro_per_pool_independence_round137(self):
        """Round 137：extro/pity 按 poolId 分池持久化（每池独立 sinceOrange/sincePurple/pityOrange/
        totalRecruitCnt/gainedOrange）；552 每条 extroInfo 由对应池派生；1288 explicit 同池；
        recruit_hero 只更新该池；旧档单条 extro 归到其 poolId 池、其它池 fresh；重登保持。
        """
        import json
        import tempfile
        from unittest import mock

        def body(pool: int) -> bytes:
            return (
                proto.vint(1, pool)
                + proto.vint(2, 1)
                + proto.vint(3, 2)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )

        def extro_map(pl) -> dict:
            ua = proto.as_dict(player_data.build_user_attr(pl))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            return {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}

        def fields(e: dict) -> tuple:
            return (
                proto.first_varint(e, 4, 0),
                proto.first_varint(e, 7, 0),
                proto.first_varint(e, 5, 0),
                proto.first_varint(e, 8, 0),
            )

        def explicit(pl, state) -> tuple:
            r = game_logic.handle_message(state, make_frame(1287, 90, b""))
            f = proto.as_dict(next(x for x in r if x.msg_type == 1288).body)
            ex = proto.as_dict(proto.first_bytes(f, 3) or b"")
            return (proto.first_varint(ex, 1, 0), proto.first_varint(ex, 2, 0), proto.first_varint(ex, 3, 0))

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.items["39002"] = 20  # 池 600 券
            p.coins["1"] = 10_000_000  # 池 15 金币
            p.coins["15"] = 10_000_000  # 池 2 帝国币
            # fresh：A=600、B=15 均 0/25、紫 0/5
            ex = extro_map(p)
            self.assertEqual(fields(ex[600]), (0, 25, 0, 5))
            self.assertEqual(fields(ex[15]), (0, 25, 0, 5))

            def pull(pool: int, seq: int):
                if isinstance(p.hero_recruit, dict):
                    for _st in (p.hero_recruit.get("extroByPool") or {}).values():
                        if isinstance(_st, dict):
                            _st["pityOrange"] = 0  # 关自建 5 抽保底注入，精确验证分池计数
                with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                    return game_logic.handle_message(state, make_frame(492, seq, body(pool)))

            # --- A 池 600 抽 1 次：仅 A 计数 +1（1/24、紫 1/4）；B 池 15 仍 0/25 ---
            r = pull(600, 2)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            states = p.hero_recruit["extroByPool"]
            self.assertEqual(
                (states["600"]["sinceOrange"], states["600"]["sincePurple"]), (1, 1)
            )
            self.assertEqual((states["600"]["totalRecruitCnt"], states["600"]["gainedOrange"]), (1, 0))
            self.assertNotIn("15", states)  # B 池未被触碰
            ex = extro_map(p)
            self.assertEqual(fields(ex[600]), (1, 24, 1, 4))
            self.assertEqual(fields(ex[15]), (0, 25, 0, 5))  # B 池仍 fresh
            self.assertEqual(proto.first_varint(ex[600], 3, 0), 1)  # 池 600 recruitIndex=1
            self.assertEqual(explicit(p, state), (600, 24, 4))  # 1288 同池（最近池 600）
            # --- B 池 15 抽 1 次：仅 B +1；A 池保持 1/24 ---
            r = pull(15, 3)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            states = p.hero_recruit["extroByPool"]
            self.assertEqual((states["15"]["sinceOrange"], states["15"]["totalRecruitCnt"]), (1, 1))
            self.assertEqual((states["600"]["sinceOrange"], states["600"]["totalRecruitCnt"]), (1, 1))
            ex = extro_map(p)
            self.assertEqual(fields(ex[600]), (1, 24, 1, 4))
            self.assertEqual(fields(ex[15]), (1, 24, 1, 4))
            self.assertEqual(proto.first_varint(ex[15], 3, 0), 1)
            self.assertEqual(explicit(p, state), (15, 24, 4))  # 最近池 15 → 1288 取池 15
            # --- 隐藏池 2 抽 1 次：1288 归一 600 并取池 600 状态（1/24），池 2 独立计数 ---
            r = pull(2, 4)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            ex = extro_map(p)
            self.assertEqual(fields(ex[2])[0:2], (1, 24))  # 池 2 独立
            self.assertEqual(fields(ex[600]), (1, 24, 1, 4))  # A 池未被池 2 抽卡影响
            self.assertEqual(explicit(p, state), (600, 24, 4))
            # --- 持久化/重登：按池状态保存于存档，重建 Player 后 552 一致 ---
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertIn("extroByPool", saved["hero_recruit"])
            p2 = player_data.Player(**saved)
            ex2 = extro_map(p2)
            self.assertEqual(fields(ex2[600]), (1, 24, 1, 4))
            self.assertEqual(fields(ex2[15]), (1, 24, 1, 4))
            self.assertEqual(fields(ex2[2])[0:2], (1, 24))

        # --- 旧档迁移：旧单一 extro（poolId=201, since=2）+ pityOrange=2 → 归到池 201，其它池 fresh ---
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.hero_recruit = dict(p.hero_recruit or {})
            p.hero_recruit["totalRecruitCnt"] = 42
            p.hero_recruit["pityOrange"] = 2
            p.hero_recruit["extro"] = {
                "poolId": 201,
                "gainedOrange": 1,
                "recruitIndex": 42,
                "beforeOrange": 9,
                "beforePurple": 9,
                "nextOrange": 8,
                "nextPurple": 8,
                "sinceOrange": 2,
                "sincePurple": 2,
                "confirmatSet": True,
            }
            ex = extro_map(p)
            self.assertEqual(fields(ex[201]), (2, 23, 2, 3))  # 迁移到池 201
            self.assertEqual(proto.first_varint(ex[201], 2, 0), 1)  # gainedOrange 保留
            self.assertEqual(proto.first_varint(ex[201], 3, 0), 42)  # 池累计=旧全局 42
            self.assertEqual(fields(ex[600]), (0, 25, 0, 5))  # 其它池 fresh
            self.assertEqual(proto.first_varint(ex[600], 2, 0), 0)
            self.assertEqual(proto.first_varint(ex[600], 3, 0), 0)
            states = p.hero_recruit["extroByPool"]
            self.assertEqual(sorted(states.keys()), ["201"])
            self.assertEqual(states["201"]["pityOrange"], 2)  # 旧全局 pity 归到池 201
            # 抽池 600：池 201 保持 2/23；池 600 独立从 0→1/24
            p.items["39002"] = 5
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 7, body(600)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            ex = extro_map(p)
            self.assertEqual(fields(ex[201]), (2, 23, 2, 3))
            self.assertEqual(fields(ex[600]), (1, 24, 1, 4))
            states = p.hero_recruit["extroByPool"]
            self.assertEqual((states["201"]["sinceOrange"], states["600"]["sinceOrange"]), (2, 1))
            self.assertEqual((states["201"]["totalRecruitCnt"], states["600"]["totalRecruitCnt"]), (42, 1))

        # --- 旧档无 since*（只有旧 10 进制 before/next=9/8）：迁移时反推 since=2 ---
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.hero_recruit = dict(p.hero_recruit or {})
            p.hero_recruit["totalRecruitCnt"] = 17
            p.hero_recruit["extro"] = {
                "poolId": 201,
                "gainedOrange": 0,
                "recruitIndex": 17,
                "beforeOrange": 9,
                "beforePurple": 9,
                "nextOrange": 8,
                "nextPurple": 8,
            }
            ex = extro_map(p)
            self.assertEqual(fields(ex[201]), (2, 23, 2, 3))  # (10-8)%10 = 2
            self.assertEqual(fields(ex[600]), (0, 25, 0, 5))
            states = p.hero_recruit["extroByPool"]
            self.assertEqual((states["201"]["sinceOrange"], states["201"]["sincePurple"]), (2, 2))

    def test_pool19_newbie_special_guarantee_round138(self):
        """Round 138：池 19「新人特选」官方 f39 —— 总计可抽 50 次（50 次后卡池隐藏/拒抽 RECRUIT_LIMIT）；
        50 抽内必赠特选英雄之一（孙尚香40/李广48/廉颇58/项楚7/汉尼拔23；未拥有优先→新英雄卡；已有→信物）。
        """
        import tempfile
        from unittest import mock

        def body(pool: int, rtype: int = 1, cont: int = 0) -> bytes:
            return (
                proto.vint(1, pool)
                + proto.vint(2, rtype)
                + proto.vint(6, cont)
                + proto.vint(7, 0)
                + proto.vint(8, 0)
            )

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.coins["1"] = 10_000_000  # 池 19 金币（198/单抽、800/5连）
            p.hero_recruit = dict(p.hero_recruit or {})
            p.hero_recruit["extroByPool"] = {
                "19": {
                    "gainedOrange": 0,
                    "totalRecruitCnt": 48,
                    "sinceOrange": 48,
                    "sincePurple": 0,
                    "pityOrange": 0,
                    "specialGranted": False,
                }
            }
            # 5 连请求：余量仅 2 → 只抽 2 次；第 50 抽（本批最后一抽）强制特选英雄
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 2, body(19, 2, 0)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            s = proto.as_dict(r[0].body)
            pulls = s.get(1, [])
            self.assertEqual(len(pulls), 2)  # 50 抽上限自动截断 5→2
            last_items = [
                proto.first_varint(proto.as_dict(x), 1)
                for x in proto.as_dict(list(pulls)[1]).get(1, [])
            ]
            self.assertIn(1040, last_items)  # 孙尚香英雄卡（未拥有优先，列表首位）
            self.assertTrue(any(int(h["id"]) == 40 for h in p.heroes))  # 新英雄已激活
            st = p.hero_recruit["extroByPool"]["19"]
            self.assertEqual(st["totalRecruitCnt"], 50)
            self.assertTrue(st["specialGranted"])
            self.assertEqual(st["sinceOrange"], 0)  # 第 50 抽得到特选英雄卡 → 橙累计重置
            self.assertEqual(st["gainedOrange"], 1)
            self.assertEqual(int(p.coins["1"]), 10_000_000 - 198 * 2)  # 2 单抽价
            # 552 extroInfo：池 19 由自身状态派生（50%25=0 → before 0/next 25；gained 1；recruitIndex 50）
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            ex = {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}
            self.assertEqual(proto.first_varint(ex[19], 2, 0), 1)  # gainedOrange
            self.assertEqual(proto.first_varint(ex[19], 3, 0), 50)  # recruitIndex
            self.assertEqual(proto.first_varint(ex[19], 4, 0), 0)  # beforeOrange
            self.assertEqual(proto.first_varint(ex[19], 7, 0), 25)  # nextOrange
            self.assertEqual(proto.first_varint(ex[600], 3, 0), 0)  # 其它池不受影响
            # 已达 50 抽上限：再抽 → 493 error RECRUIT_LIMIT，不抽不扣、计数不变
            bal = int(p.coins["1"])
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 3, body(19, 1, 0)))
            self.assertEqual([x.msg_type for x in r], [493], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (1, "RECRUIT_LIMIT"))
            self.assertEqual(int(p.coins["1"]), bal)
            self.assertEqual(p.hero_recruit["extroByPool"]["19"]["totalRecruitCnt"], 50)
            # 存档保持
            import json
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            st2 = saved["hero_recruit"]["extroByPool"]["19"]
            self.assertEqual(st2["totalRecruitCnt"], 50)
            self.assertTrue(st2["specialGranted"])

        # --- 第 49 抽后单抽 1 次：第 50 抽必赠特选英雄；已拥有孙尚香(40)/项楚(7) → 选未拥有首个（李广 48）---
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.coins["1"] = 10_000_000
            hero_recruit.ensure_hero(p, 7)  # 项楚已拥有 → 跳过
            hero_recruit.ensure_hero(p, 40)  # 孙尚香已拥有 → 跳过
            self.assertTrue(any(int(h["id"]) == 7 for h in p.heroes))
            p.hero_recruit = dict(p.hero_recruit or {})
            p.hero_recruit["extroByPool"] = {
                "19": {
                    "gainedOrange": 0,
                    "totalRecruitCnt": 49,
                    "sinceOrange": 49,
                    "sincePurple": 0,
                    "pityOrange": 0,
                    "specialGranted": False,
                }
            }
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 4, body(19, 1, 0)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            last_items = [
                proto.first_varint(proto.as_dict(x), 1)
                for x in proto.as_dict(list(s.get(1, []))[0]).get(1, [])
            ]
            self.assertIn(1048, last_items)  # 李广卡（未拥有优先；孙尚香/项楚已拥有被跳过）
            self.assertTrue(any(int(h["id"]) == 48 for h in p.heroes))
            st = p.hero_recruit["extroByPool"]["19"]
            self.assertEqual(st["totalRecruitCnt"], 50)
            self.assertTrue(st["specialGranted"])

    def test_five_pity_legend_round139(self):
        """Round 139：官方 f39「每5次招募必得传奇英雄」（池 600/15/16）——按池 pity 逐抽计数，每满 5 抽必得
        5★ 英雄卡（未拥有优先；已有→信物），不受本批是否已出其它英雄影响；抽到后计数重置；其余池旧规则不变。
        """
        import tempfile
        from unittest import mock

        def body(pool: int, rtype: int = 1) -> bytes:
            return (
                proto.vint(1, pool)
                + proto.vint(2, rtype)
                + proto.vint(6, 0)
                + proto.vint(7, 0)
                + proto.vint(8, 0)
            )

        def reset(p, pity: int = 0) -> None:
            p.hero_recruit = dict(p.hero_recruit or {})
            p.hero_recruit["extroByPool"] = {
                "600": {
                    "gainedOrange": 0,
                    "totalRecruitCnt": 0,
                    "sinceOrange": 0,
                    "sincePurple": 0,
                    "pityOrange": pity,
                    "specialGranted": False,
                }
            }

        def hero_like(iid: int) -> bool:
            return (1000 <= iid <= 1999) or (19000 <= iid <= 19999) or (80000 <= iid <= 80099)

        def items_of(pull) -> list[int]:
            return [proto.first_varint(proto.as_dict(x), 1) for x in proto.as_dict(list(pull)).get(1, [])]

        # Case A：5 连批次内第 1 抽已出英雄（英雄1）；第 5 抽仍强制必得传奇（旧规则会因“本批已出英雄”跳过）
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.items["39002"] = 20
            reset(p, pity=0)
            first = [hero_recruit._apply_hero_card(p, 1)]  # 第 1 抽自然出英雄 1（并 ensure_hero）
            n0 = len(p.heroes)
            with mock.patch.object(
                hero_recruit, "_draw_one", side_effect=[first] + [[(20053, 1)]] * 4
            ):
                r = game_logic.handle_message(state, make_frame(492, 2, body(600, 2)))
            s = proto.as_dict(r[0].body)
            pulls = s.get(1, [])
            self.assertEqual(len(pulls), 5)
            self.assertTrue(any(hero_like(i) for i in items_of(pulls[4])))  # 第 5 抽必得传奇
            self.assertGreaterEqual(len(p.heroes), n0 + 1)  # n0 已含第1抽英雄1；第5抽再 +1 保底 5★ 新英雄
            st = p.hero_recruit["extroByPool"]["600"]
            self.assertEqual(st["pityOrange"], 0)
            self.assertGreaterEqual(st["gainedOrange"], 2)

        # Case B：单抽累计——前 4 抽不出英雄（pity 1..4），第 5 抽必得传奇（pity 重置 0）；第 6 抽不再强制
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.items["39002"] = 20
            reset(p, pity=0)
            n0 = len(p.heroes)
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                for seq in range(4):
                    game_logic.handle_message(state, make_frame(492, 10 + seq, body(600, 1)))
                st = p.hero_recruit["extroByPool"]["600"]
                self.assertEqual(len(p.heroes), n0)  # 前 4 抽无英雄
                self.assertEqual(st["pityOrange"], 4)
                r = game_logic.handle_message(state, make_frame(492, 20, body(600, 1)))
                s5 = proto.as_dict(r[0].body)
                self.assertTrue(any(hero_like(i) for i in items_of(s5.get(1, [])[0])))  # 第 5 抽必得传奇
                self.assertEqual(len(p.heroes), n0 + 1)
                st = p.hero_recruit["extroByPool"]["600"]
                self.assertEqual(st["pityOrange"], 0)
                # 第 6 抽不再强制（pity 0→1），保持技能卡
                r = game_logic.handle_message(state, make_frame(492, 21, body(600, 1)))
                s6 = proto.as_dict(r[0].body)
                self.assertEqual(items_of(s6.get(1, [])[0]), [20053])
                self.assertEqual(p.hero_recruit["extroByPool"]["600"]["pityOrange"], 1)

        # Case C：10 连（全技能卡）→ 第 5、第 10 抽各必得传奇（2 张），另有 10 连 featured 保底（已拥有→信物）
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.items["39002"] = 20
            reset(p, pity=0)
            n0 = len(p.heroes)
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 30, body(600, 3)))
            s = proto.as_dict(r[0].body)
            pulls = s.get(1, [])
            self.assertEqual(len(pulls), 10)
            self.assertTrue(any(hero_like(i) for i in items_of(pulls[4])))
            self.assertTrue(any(hero_like(i) for i in items_of(pulls[9])))
            self.assertGreaterEqual(len(p.heroes), n0 + 2)
            self.assertEqual(p.hero_recruit["extroByPool"]["600"]["pityOrange"], 0)

    def test_round140_pool_rules_and_thresholds(self):
        """Round 140：逐池 f39 规则表（server/hero_recruit_rules.json）驱动保底——
        - 规则表：FIVE_PITY_LEGEND_POOLS={600,15,16}、TEN_PITY_EPIC_POOLS=(19,)、RULE_POOL_IDS={600,15,16,19}、
          池 19 max=50/special=(40,48,58,7,23)/duration=720，15/16=120、600=168；
        - 池 19 十连（累计 0→10）：第 10 抽必得史诗/传奇英雄卡（不再把第 1 抽强改成 featured 英雄 12）；
        - 池 19 阈值−1（累计 9→14）：五连第 1 抽（累计第 10 抽）必得英雄卡，ten_epic=[0]，之后不重复触发；
        - 池 15/16 阈值−1（pityOrange=4）：单抽必得 5★ 传奇英雄卡、pity 重置、池累计 4→5；
        - 552 每池 extro 由对应池状态派生，其它池不受影响。
        """
        import tempfile
        from unittest import mock

        def body(pool: int, rtype: int = 1, cont: int = 0) -> bytes:
            return (
                proto.vint(1, pool)
                + proto.vint(2, rtype)
                + proto.vint(6, cont)
                + proto.vint(7, 0)
                + proto.vint(8, 0)
            )

        def hero_like(iid: int) -> bool:
            return (1000 <= iid <= 1999) or (19000 <= iid <= 19999) or (80000 <= iid <= 80099)

        def items_of(pull) -> list[int]:
            return [proto.first_varint(proto.as_dict(x), 1) for x in proto.as_dict(list(pull)).get(1, [])]

        def extro_map(pl) -> dict:
            ua = proto.as_dict(player_data.build_user_attr(pl))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            return {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}

        def new_player(tmp):
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            p.coins["1"] = 10_000_000
            p.hero_recruit = dict(p.hero_recruit or {})
            return state, p

        # ---- 0) 规则表本身（服务端权威配置，由 f39 + 客户端展示逐池抽取）----
        self.assertTrue(hero_recruit.POOL_RULES["600"]["five_pity_legend"])
        self.assertTrue(hero_recruit.POOL_RULES["15"]["five_pity_legend"])
        self.assertTrue(hero_recruit.POOL_RULES["16"]["five_pity_legend"])
        self.assertTrue(hero_recruit.POOL_RULES["19"]["ten_pity_epic_or_legend"])
        self.assertTrue(hero_recruit.POOL_RULES["19"]["fifty_pity_special"])
        self.assertEqual(hero_recruit.POOL_RULES["19"]["max_pulls"], 50)
        self.assertEqual(set(hero_recruit.FIVE_PITY_LEGEND_POOLS), {600, 15, 16})
        self.assertEqual(hero_recruit.TEN_PITY_EPIC_POOLS, (19,))
        self.assertEqual(set(hero_recruit.RULE_POOL_IDS), {600, 15, 16, 19})
        self.assertEqual(hero_recruit.NEWBIE_SPECIAL_POOL_ID, 19)
        self.assertEqual(hero_recruit.NEWBIE_SPECIAL_MAX_PULLS, 50)
        self.assertEqual(hero_recruit.NEWBIE_SPECIAL_HERO_IDS, (40, 48, 58, 7, 23))
        self.assertEqual(hero_recruit.POOL_DURATION_HOURS[19], 720)
        self.assertEqual(hero_recruit.POOL_DURATION_HOURS[15], 120)
        self.assertEqual(hero_recruit.POOL_DURATION_HOURS[16], 120)
        self.assertEqual(hero_recruit.POOL_DURATION_HOURS[600], 168)

        # ---- 1) 池 19 十连（累计 0→10）：第 10 抽必得史诗/传奇；第 1 抽不再被强改成 featured 12 ----
        with tempfile.TemporaryDirectory() as tmp:
            state, p = new_player(tmp)
            p.hero_recruit["extroByPool"] = {
                "19": {
                    "gainedOrange": 0,
                    "totalRecruitCnt": 0,
                    "sinceOrange": 0,
                    "sincePurple": 0,
                    "pityOrange": 0,
                    "specialGranted": False,
                }
            }
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 2, body(19, 3, 0)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            s = proto.as_dict(r[0].body)
            pulls = list(s.get(1, []))
            self.assertEqual(len(pulls), 10)
            self.assertEqual(items_of(pulls[0]), [20053])  # 第 1 抽保持自然抽（旧缺陷：被改成 featured 12）
            self.assertEqual(items_of(pulls[9]), [1012])  # 第 10 抽必得英雄 12（未拥有优先）
            self.assertTrue(all(items_of(pulls[i]) == [20053] for i in range(9)))
            st = p.hero_recruit["extroByPool"]["19"]
            self.assertEqual(st["totalRecruitCnt"], 10)
            self.assertEqual(st["gainedOrange"], 1)
            self.assertEqual(st["sinceOrange"], 0)  # 第 10 抽得到英雄卡 → 橙/紫累计重置
            self.assertEqual(st["sincePurple"], 0)
            self.assertEqual(st["pityOrange"], 0)
            self.assertFalse(st["specialGranted"])
            self.assertTrue(any(int(h["id"]) == 12 for h in p.heroes))
            self.assertEqual(int(p.coins["1"]), 10_000_000 - 1600)  # 池 19 十连价 800×2
            ex = extro_map(p)
            self.assertEqual(proto.first_varint(ex[19], 2, 0), 1)  # gainedOrange
            self.assertEqual(proto.first_varint(ex[19], 3, 0), 10)  # recruitIndex
            self.assertEqual(proto.first_varint(ex[19], 4, 0), 0)  # beforeOrange
            self.assertEqual(proto.first_varint(ex[19], 7, 0), 25)  # nextOrange
            self.assertEqual(proto.first_varint(ex[600], 3, 0), 0)  # 其它池不受影响
            self.assertEqual(proto.first_varint(ex[600], 7, 0), 25)

        # ---- 2) 池 19 阈值−1：累计 9 → 五连第 1 抽（累计第 10 抽）必得；随后一抽不重复触发 ----
        with tempfile.TemporaryDirectory() as tmp:
            state, p = new_player(tmp)
            p.hero_recruit["extroByPool"] = {
                "19": {
                    "gainedOrange": 0,
                    "totalRecruitCnt": 9,
                    "sinceOrange": 9,
                    "sincePurple": 9,
                    "pityOrange": 0,
                    "specialGranted": False,
                }
            }
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 2, body(19, 2, 0)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            pulls = list(proto.as_dict(r[0].body).get(1, []))
            self.assertEqual(len(pulls), 5)
            self.assertEqual(items_of(pulls[0]), [1012])  # 累计第 10 抽 → 必得英雄 12
            self.assertTrue(all(items_of(pulls[i]) == [20053] for i in range(1, 5)))
            # 池 19 不叠加通用 5 抽保底：第 5 抽（累计第 14 抽）保持自然抽（旧规则会在此强制英雄）
            st = p.hero_recruit["extroByPool"]["19"]
            self.assertEqual(st["totalRecruitCnt"], 14)
            self.assertEqual(st["gainedOrange"], 1)
            self.assertEqual(st["sinceOrange"], 0)
            self.assertEqual(st["pityOrange"], 0)
            self.assertFalse(st["specialGranted"])
            self.assertEqual(int(p.coins["1"]), 10_000_000 - 800)
            ex = extro_map(p)
            self.assertEqual(proto.first_varint(ex[19], 3, 0), 14)  # recruitIndex 9+5
            self.assertEqual(proto.first_varint(ex[19], 2, 0), 1)
            self.assertEqual(proto.first_varint(ex[19], 4, 0), 0)
            self.assertEqual(proto.first_varint(ex[19], 7, 0), 25)
            # 再单抽 1 次（累计 14→15）：不再是 10 的倍数 → 自然抽（技能卡），计数继续累加
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r2 = game_logic.handle_message(state, make_frame(492, 3, body(19, 1, 0)))
            self.assertEqual([x.msg_type for x in r2], [493, 552], [x.note for x in r2])
            pulls2 = list(proto.as_dict(r2[0].body).get(1, []))
            self.assertEqual(items_of(pulls2[0]), [20053])
            st = p.hero_recruit["extroByPool"]["19"]
            self.assertEqual(st["totalRecruitCnt"], 15)
            self.assertEqual(st["gainedOrange"], 0)  # 本批未出英雄
            self.assertEqual(st["sinceOrange"], 1)  # 重置后累计 1
            self.assertEqual(st["pityOrange"], 1)
            self.assertEqual(int(p.coins["1"]), 10_000_000 - 800 - 198)
            ex = extro_map(p)
            self.assertEqual(proto.first_varint(ex[19], 3, 0), 15)
            self.assertEqual(proto.first_varint(ex[19], 4, 0), 1)  # beforeOrange 14%25? 1
            self.assertEqual(proto.first_varint(ex[19], 7, 0), 24)  # nextOrange 25-1

        # ---- 3) 池 15/16 阈值−1（pityOrange=4）：单抽 → 必得 5★ 传奇英雄卡、pity 重置 ----
        with tempfile.TemporaryDirectory() as tmp:
            state, p = new_player(tmp)
            base = {
                "gainedOrange": 0,
                "totalRecruitCnt": 4,
                "sinceOrange": 4,
                "sincePurple": 4,
                "pityOrange": 4,
                "specialGranted": False,
            }
            p.hero_recruit["extroByPool"] = {"15": dict(base), "16": dict(base)}
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 2, body(15, 1, 0)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            pulls = list(proto.as_dict(r[0].body).get(1, []))
            self.assertEqual(len(pulls), 1)
            self.assertEqual(items_of(pulls[0]), [1027])  # 池 15 featured 英雄 27（未拥有优先）
            self.assertTrue(any(int(h["id"]) == 27 for h in p.heroes))
            st15 = p.hero_recruit["extroByPool"]["15"]
            self.assertEqual(st15["totalRecruitCnt"], 5)
            self.assertEqual(st15["gainedOrange"], 1)
            self.assertEqual(st15["sinceOrange"], 0)
            self.assertEqual(st15["pityOrange"], 0)
            st16 = p.hero_recruit["extroByPool"]["16"]
            self.assertEqual(st16["totalRecruitCnt"], 4)  # 池 16 不受影响
            self.assertEqual(st16["pityOrange"], 4)
            ex = extro_map(p)
            self.assertEqual(proto.first_varint(ex[15], 3, 0), 5)
            self.assertEqual(proto.first_varint(ex[15], 2, 0), 1)
            self.assertEqual(proto.first_varint(ex[15], 4, 0), 0)
            self.assertEqual(proto.first_varint(ex[15], 7, 0), 25)
            self.assertEqual(proto.first_varint(ex[16], 3, 0), 4)  # 池 16 仍 4
            self.assertEqual(proto.first_varint(ex[16], 4, 0), 4)
            self.assertEqual(proto.first_varint(ex[16], 7, 0), 21)
            # 池 16 阈值−1：27 已拥有 → 选池内下一个未拥有英雄 1（卡 1001）
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 3, body(16, 1, 0)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            pulls = list(proto.as_dict(r[0].body).get(1, []))
            self.assertEqual(items_of(pulls[0]), [1001])
            self.assertTrue(any(int(h["id"]) == 1 for h in p.heroes))
            st16 = p.hero_recruit["extroByPool"]["16"]
            self.assertEqual(st16["totalRecruitCnt"], 5)
            self.assertEqual(st16["gainedOrange"], 1)
            self.assertEqual(st16["pityOrange"], 0)
            self.assertEqual(p.hero_recruit["extroByPool"]["15"]["totalRecruitCnt"], 5)  # 池 15 不变
            ex = extro_map(p)
            self.assertEqual(proto.first_varint(ex[16], 3, 0), 5)
            self.assertEqual(proto.first_varint(ex[16], 7, 0), 25)
            self.assertEqual(proto.first_varint(ex[15], 7, 0), 25)

    def test_yingjie_official_pool500_config_round141(self):
        """Round 141（D18b）：官方「传奇英杰」招募池 = id 500（type=8 HRPT_YingJieRecruit）。

        官方行来自 `data_story_65535/HeroRecruitGeneralPool_replace.pbin`（story-1004 该表无
        type=8 行，此前误判“官方无 type=8 池”）；`analysis/r141_patch_pool500_yingjie.py`
        把 500 行原样并入 story-1004 热更表并删除自建 700 行。官方 57 英杰名单（1-56 + 154）、
        券 2055 单抽 1/五连 5、featured 26（赵云）、技能点 10。
        """
        import sys
        import tempfile
        from pathlib import Path

        # ---- 规则/常量：官方 500 替换自建 700 ----
        self.assertEqual(hero_recruit.YINGJIE_POOL_ID, 500)
        self.assertEqual(hero_recruit.YINGJIE_TICKET_ITEM, 2055)
        self.assertEqual(hero_recruit.POOL_GROUP.get(500), 1026)
        self.assertEqual(hero_recruit._featured_hero(500), 26)  # 赵云
        self.assertEqual(hero_recruit.POOL_NAMES.get(500), "传奇英杰")
        self.assertEqual(
            hero_recruit.POOL_COST_CFG.get(500), {"item": 2055, "single": 1, "five": 5}
        )
        self.assertIn(500, hero_recruit.DISPLAY_POOL_IDS)
        self.assertNotIn(700, hero_recruit.POOL_GROUP)
        self.assertNotIn(700, hero_recruit.DISPLAY_POOL_IDS)
        # Round 144（D10）：新增 26 个官方心愿池 319..549 → 25 + 26 = 51；R168：+5 复刻池 = 56
        self.assertEqual(len(hero_recruit.POOL_GROUP), 56)
        self.assertEqual(len(hero_recruit.POOL_COST_CFG), 56)
        self.assertEqual(set(hero_recruit.POOL_COST_CFG), set(hero_recruit.POOL_GROUP))
        # 官方 57 名传奇英杰：HeroRecruitGeneralConfig_replace(65535) 的 57 行（1-56 + 154 陆逊）
        official = set(range(1, 57)) | {154}
        self.assertEqual(len(hero_recruit.YINGJIE_HERO_IDS), 57)
        self.assertEqual(set(hero_recruit.YINGJIE_HERO_IDS), official)
        self.assertEqual(hero_recruit.YINGJIE_HERO_IDS[:5], (15, 154, 22, 23, 27))

        # ---- 热更表：官方 500 行逐字段；旧 700 行已移除；其它行保持 ----
        analysis_dir = Path(__file__).resolve().parents[2] / "analysis"
        if str(analysis_dir) not in sys.path:
            sys.path.insert(0, str(analysis_dir))
        import pbin_rows as R

        _hdr, rows = R.load(
            str(Path(__file__).resolve().parents[1] / "hotfix" / "HeroRecruitGeneralPool_replace.pbin")
        )
        by_id = {int(r.get(1)): r for r in rows}
        self.assertIn(500, by_id)
        self.assertNotIn(700, by_id)
        r500 = by_id[500]
        self.assertEqual(r500.get(2), 8)  # HRPT_YingJieRecruit
        self.assertEqual(r500.get(8), {3: 1, 4: 5, 5: 2055})  # 单抽 1 券 / 五连 5 券 / item 2055
        self.assertEqual(r500.get(11), 1000)
        self.assertEqual(r500.get(12), "传奇英杰")
        self.assertEqual(r500.get(13), "每次普通招募获得10点技能点，并赠送随机英雄或技能")
        self.assertEqual(r500.get(15), 4997)
        self.assertEqual(r500.get(16), 26)  # 封面英雄 26 赵云 → 1026
        self.assertEqual(r500.get(18), 10)  # 每次 10 技能点
        self.assertEqual(r500.get(19), "ui_n_menuhero")
        self.assertEqual(r500.get(20), "legend")
        self.assertEqual(r500.get(28), 3)
        self.assertEqual(r500.get(36), 200)
        self.assertEqual(r500.get(38), 1)
        self.assertEqual(r500.get(40), 99999)
        self.assertEqual(r500.get(50), 1026)
        self.assertIn(600, by_id)  # 其它行保持
        self.assertIn(201, by_id)

        # ---- 协议：单抽 pool 500（2055×1）→ 女帝(15)/1015，英杰激活 +10；552/1288/1337 ----
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["2055"] = 1
            body = (
                proto.vint(1, hero_recruit.YINGJIE_POOL_ID)
                + proto.vint(2, 1)
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )
            replies = game_logic.handle_message(state, make_frame(492, 2, body))
            self.assertEqual([r.msg_type for r in replies], [493, 552], [r.note for r in replies])
            self.assertEqual((replies[0].error_code, replies[0].note), (0, "recruit pool=500 x1"))
            s = proto.as_dict(replies[0].body)
            item_ids = [
                proto.first_varint(proto.as_dict(x), 1)
                for x in proto.as_dict(list(s.get(1, []))[0]).get(1, [])
            ]
            self.assertIn(1015, item_ids)  # 女帝 15 英雄卡（实机殿堂枚举顺序首位）
            self.assertEqual(p.items.get("2055", 0), 0)
            hero = next(h for h in p.heroes if int(h.get("id", 0)) == 15)
            self.assertTrue(hero.get("is_collector_hero"))
            self.assertEqual(int(hero.get("attr_point", 0)), 10)
            # 1288 / 1481：含 500、不含 700
            for builder in (
                lambda: hero_recruit.build_time_limit_pool_s2c(player=p),
                lambda: hero_recruit.build_all_pool_info_s2c(),
            ):
                d = proto.as_dict(builder())
                ids = [proto.first_varint(proto.as_dict(x), 1) for x in d.get(1, [])]
                self.assertIn(500, ids)
                self.assertNotIn(700, ids)
            # 1337 预览：官方 featured 赵云 26 → 2000026；原有 2000015 仍在
            prev = proto.as_dict(hero_recruit.build_pool_preview_s2c(500))
            rids = [proto.first_varint(proto.as_dict(x), 1) for x in prev.get(2, [])]
            self.assertIn(2000026, rids)
            self.assertIn(2000015, rids)
            # 552 extroInfo：含 500（不含 700）
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            ex = {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(26, [])}
            self.assertIn(500, ex)
            self.assertNotIn(700, ex)

    def test_yingjie_daily_limit_200_round142(self):
        """Round 142：官方英杰池 500 每日上限 200（official row 500 f36=200，客户端显示
        “今日招募次数上限：200”）——规则表驱动、达上限 RECRUIT_LIMIT 不抽不扣、超出余量按
        余量截断、跨日自动归零、其它池不受影响、552 recruitLimit 当日计数对齐、存档保持。
        """
        import json
        import tempfile
        import time

        today = time.strftime("%Y-%m-%d", time.localtime())
        yesterday = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
        self.assertEqual(hero_recruit.DAILY_LIMITS.get(500), 200)
        self.assertEqual(
            hero_recruit.daily_limit_state(
                {"dailyLimitCounts": {"500": {"date": yesterday, "count": 200}}}, 500, today
            ),
            {"date": today, "count": 0},
        )

        def single(pool: int = 500) -> bytes:
            return (
                proto.vint(1, pool)
                + proto.vint(2, 1)
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )

        def five(pool: int = 500) -> bytes:
            return (
                proto.vint(1, pool)
                + proto.vint(2, 2)
                + proto.vint(3, 2)
                + proto.vint(4, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )

        def hr_limits(p) -> dict:
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            return {
                proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in hr.get(25, [])
            }

        def new_player(tmp):
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            p.items["2055"] = 1000
            p.hero_recruit = dict(p.hero_recruit or {})
            return store, state, p

        # ---- A) 当日 199 → 单抽第 200 次成功；再抽 RECRUIT_LIMIT（不抽不扣）----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = new_player(tmp)
            p.hero_recruit["dailyLimitCounts"] = {"500": {"date": today, "count": 199}}
            r = game_logic.handle_message(state, make_frame(492, 2, single()))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "recruit pool=500 x1"))
            self.assertEqual(p.hero_recruit["dailyLimitCounts"]["500"], {"date": today, "count": 200})
            self.assertEqual(p.items.get("2055"), 999)
            self.assertTrue(any(int(h["id"]) == 15 for h in p.heroes))
            limits = hr_limits(p)
            self.assertEqual(proto.first_varint(limits[500], 2, 0), 200)  # dailyRecruitTimes=当日计数
            # 存档保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(
                saved["hero_recruit"]["dailyLimitCounts"]["500"], {"date": today, "count": 200}
            )
            # 第 201 次：RECRUIT_LIMIT，不抽不扣、英雄/计数不变
            heroes_before = sorted(int(h["id"]) for h in p.heroes)
            r2 = game_logic.handle_message(state, make_frame(492, 3, single()))
            self.assertEqual([x.msg_type for x in r2], [493], [x.note for x in r2])
            self.assertEqual((r2[0].error_code, r2[0].note), (1, "RECRUIT_LIMIT"))
            self.assertEqual(p.items.get("2055"), 999)
            self.assertEqual(sorted(int(h["id"]) for h in p.heroes), heroes_before)
            self.assertEqual(p.hero_recruit["dailyLimitCounts"]["500"]["count"], 200)
            self.assertEqual(p.hero_recruit["extroByPool"]["500"]["totalRecruitCnt"], 1)

        # ---- B) 当日 198 + 五连请求（5 券）→ 余量 2：只抽 2 次、扣 2 券、daily_limit_stopped ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = new_player(tmp)
            p.items["2055"] = 5
            p.hero_recruit["dailyLimitCounts"] = {"500": {"date": today, "count": 198}}
            r = game_logic.handle_message(state, make_frame(492, 2, five()))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "recruit pool=500 x2"))
            pulls = list(proto.as_dict(r[0].body).get(1, []))
            self.assertEqual(len(pulls), 2)
            self.assertEqual(p.items.get("2055"), 3)  # 扣 2 券（非 5 券）
            self.assertEqual(p.hero_recruit["dailyLimitCounts"]["500"], {"date": today, "count": 200})
            self.assertEqual(p.hero_recruit["extroByPool"]["500"]["totalRecruitCnt"], 2)
            new_ids = [int(h["id"]) for h in p.heroes if int(h["id"]) in (15, 154)]
            self.assertEqual(new_ids, [15, 154])
            self.assertEqual(proto.first_varint(hr_limits(p)[500], 2, 0), 200)
            # 当日 200 后单抽→ RECRUIT_LIMIT
            r2 = game_logic.handle_message(state, make_frame(492, 3, single()))
            self.assertEqual((r2[0].error_code, r2[0].note), (1, "RECRUIT_LIMIT"))
            self.assertEqual(p.items.get("2055"), 3)

        # ---- C) 跨日归零（昨天 200 → 今天可抽、计数从 1 起）；其它池不受池 500 上限影响 ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = new_player(tmp)
            p.items["2055"] = 5
            p.hero_recruit["dailyLimitCounts"] = {"500": {"date": yesterday, "count": 200}}
            r = game_logic.handle_message(state, make_frame(492, 2, single()))
            self.assertEqual((r[0].error_code, r[0].note), (0, "recruit pool=500 x1"))
            self.assertEqual(p.hero_recruit["dailyLimitCounts"]["500"], {"date": today, "count": 1})
            self.assertEqual(p.items.get("2055"), 4)
            # 池 600 单抽（江山画令 39002）不受池 500 每日计数影响
            p.hero_recruit["dailyLimitCounts"]["500"] = {"date": today, "count": 200}
            body600 = (
                proto.vint(1, 600)
                + proto.vint(2, 1)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
            )
            r600 = game_logic.handle_message(state, make_frame(492, 3, body600))
            self.assertEqual(r600[0].error_code, 0, [x.note for x in r600])
            self.assertEqual(p.hero_recruit["dailyLimitCounts"]["500"]["count"], 200)

    def test_lord_setting_502_503_persists_and_user_attr_setting_info(self):
        """Round 107（E4b/D10）：502 LordSettingInfoSet → 503 echo + 552；设置写入
        userAttr.settingInfo(45)，重登/重载保持。

        客户端招募自动分解勾选为 78=LST_LotteryDecomposition1（1 铜币/2 帝国币/0 无）、
        79=LST_LotteryDecomposition2；此前 502 走 generic-empty 503（空 body、不入档），
        导致勾选后 492 仍发送默认铜币。
        """
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            # 二星技能=帝国币(2)、三星技能=铜币(1)
            r = game_logic.handle_message(state, make_frame(502, 2, proto.vint(1, 78) + proto.vint(2, 2)))
            self.assertEqual([x.msg_type for x in r], [503, 552], [x.note for x in r])
            echo = proto.as_dict(r[0].body)
            self.assertEqual((proto.first_varint(echo, 1), proto.first_varint(echo, 2)), (78, 2))
            r = game_logic.handle_message(state, make_frame(502, 3, proto.vint(1, 79) + proto.vint(2, 1)))
            self.assertEqual([x.msg_type for x in r], [503, 552], [x.note for x in r])
            self.assertEqual(p.lord_settings, {"78": 2, "79": 1})

            def setting_pairs(reply):
                root = proto.as_dict(proto.first_bytes(proto.as_dict(reply.body), 1) or b"")
                ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
                si = proto.as_dict(proto.first_bytes(ua, 45) or b"")
                return [
                    (proto.first_varint(proto.as_dict(x), 1), proto.first_varint(proto.as_dict(x), 2))
                    for x in si.get(1, [])
                ]

            self.assertEqual(setting_pairs(r[1]), [(78, 2), (79, 1)])
            # 重登 RootAttrNtf 仍带 settingInfo
            relogin = game_logic.handle_message(
                state,
                make_frame(108, 4, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            root = next(x for x in relogin if x.msg_type == 552)
            self.assertEqual(setting_pairs(root), [(78, 2), (79, 1)])
            # 存档保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(p2.lord_settings, {"78": 2, "79": 1})

    def test_skill_card_convert_to_skill_points_1211_and_1022(self):
        """Round 108（E4b 手动分解）：背包技能卡「转换技能点」→ PopupBox_HeroSkillResolve → 1211。

        客户端 C2S：`{1: SacredObject{1:itemId=2000n,2:num}, 2:coinType}`（实机 20059 铁壁 → 1211）；
        技能卡（ItemConfData type=70）与信物同表：每张铜币 50 → q2=10/q3=20；帝国币 5 → ×2。
        另补齐独立协议 1022 DecomposeHeroSkill（{1: SkillItemInfo{1:skillItemId,2:cnt},2:coinType}）
        → 1023 + 552（只接受技能卡；已加载脚本未见调用，仅单测）。

        校验失败（非信物/非技能卡、数量不足、币种非法、货币不足）不改档。
        """
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            player_data.add_item(p, 20059, 2)  # q2 铁壁 ×2
            player_data.add_item(p, 20048, 1)  # q3 冲击
            player_data.add_item(p, 20054, 1)  # q2 激怒
            sp0 = int(p.skill_points)
            cu0 = int(p.coins.get("2", 0))
            ag0 = int(p.coins.get("15", 0))
            stock0 = float(p.resources["7"]["stock"])

            def trans_body(pairs, coin):
                inner = b""
                for iid, num in pairs:
                    inner += proto.message(1, proto.vint(1, iid) + proto.vint(2, num))
                return inner + proto.vint(2, coin)

            # 1211 铜币：20059 q2 ×1 → +10 技能点；铜币/资源 #7 -50；卡 2→1
            r = game_logic.handle_message(
                state, make_frame(1211, 2, trans_body([(20059, 1)], 2))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1212], [x.note for x in r])
            self.assertEqual(int(p.skill_points), sp0 + 10)
            self.assertEqual(player_data.item_count(p, 20059), 1)
            self.assertEqual(int(p.coins.get("2", 0)), cu0 - 50)
            self.assertAlmostEqual(float(p.resources["7"]["stock"]), stock0 - 50, places=3)

            # 1211 帝国币：20048 q3 ×1 → +40（20×2）；帝国币 -5；卡 1→0；铜币不动
            r = game_logic.handle_message(
                state, make_frame(1211, 3, trans_body([(20048, 1)], 15))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1212], [x.note for x in r])
            self.assertEqual(int(p.skill_points), sp0 + 10 + 40)
            self.assertEqual(player_data.item_count(p, 20048), 0)
            self.assertEqual(int(p.coins.get("15", 0)), ag0 - 5)
            self.assertEqual(int(p.coins.get("2", 0)), cu0 - 50)

            # 1211 帝国币 q2：20054 → +20；帝国币再 -5
            r = game_logic.handle_message(
                state, make_frame(1211, 4, trans_body([(20054, 1)], 15))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1212], [x.note for x in r])
            self.assertEqual(int(p.skill_points), sp0 + 70)
            self.assertEqual(player_data.item_count(p, 20054), 0)
            self.assertEqual(int(p.coins.get("15", 0)), ag0 - 10)

            # 1211 拒绝：20000（技能点道具 f4=69，非技能卡）/ 6003 → NOT_SACRED_OBJECT
            for seq, iid in ((5, 20000), (6, 6003)):
                r = game_logic.handle_message(
                    state, make_frame(1211, seq, trans_body([(iid, 1)], 2))
                )
                self.assertEqual([x.msg_type for x in r], [1212])
                self.assertEqual((r[0].error_code, r[0].note), (1, "NOT_SACRED_OBJECT"))
            # 数量不足 / 货币不足 → 不改档
            r = game_logic.handle_message(
                state, make_frame(1211, 7, trans_body([(20059, 5)], 2))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            p.coins["2"] = 10
            p.resources["7"]["stock"] = 10.0
            r = game_logic.handle_message(
                state, make_frame(1211, 8, trans_body([(20059, 1)], 2))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_NOT_ENOUGH"))
            self.assertEqual(player_data.item_count(p, 20059), 1)
            self.assertEqual(int(p.skill_points), sp0 + 70)
            # 恢复货币供 1022 使用
            p.coins["2"] = cu0 - 50
            p.resources["7"]["stock"] = stock0 - 50

            # 1022 DecomposeHeroSkill（独立协议）：20059 q2 ×1 铜币 → +10；-50 铜币；卡 1→0
            body1022 = proto.message(1, proto.vint(1, 20059) + proto.vint(2, 1)) + proto.vint(2, 2)
            r = game_logic.handle_message(state, make_frame(1022, 9, body1022))
            self.assertEqual([x.msg_type for x in r], [552, 1023], [x.note for x in r])
            self.assertEqual(int(p.skill_points), sp0 + 80)
            self.assertEqual(player_data.item_count(p, 20059), 0)
            self.assertEqual(int(p.coins.get("2", 0)), cu0 - 100)
            # 1022 拒绝：非技能卡 / 空 / 非法币种
            body_non = proto.message(1, proto.vint(1, 19014) + proto.vint(2, 1)) + proto.vint(2, 2)
            r = game_logic.handle_message(state, make_frame(1022, 10, body_non))
            self.assertEqual([x.msg_type for x in r], [1023])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NOT_SKILL_ITEM"))
            r = game_logic.handle_message(state, make_frame(1022, 11, proto.vint(2, 2)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "EMPTY"))
            body_badcoin = proto.message(1, proto.vint(1, 20059) + proto.vint(2, 1)) + proto.vint(2, 99)
            r = game_logic.handle_message(state, make_frame(1022, 12, body_badcoin))
            self.assertEqual((r[0].error_code, r[0].note), (1, "COIN_TYPE_INVALID"))

            # 存档保持：技能点 sp0+80；技能卡 20059 已用完；铜币 cu0-100
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(int(p2.skill_points), sp0 + 80)
            self.assertEqual(player_data.item_count(p2, 20059), 0)
            self.assertEqual(player_data.item_count(p2, 20048), 0)
            self.assertEqual(player_data.item_count(p2, 20054), 0)
            self.assertEqual(int(p2.coins.get("2", 0)), cu0 - 100)

    def test_d17_hero_reset_and_skill_stage_reset(self):
        """Round 110（D17）：1333 ResetHero / 1346 HeroSkillStageReset / 1563 GetResetCdTime。

        - 246 升星记录 cost_sacred（proto_Hero 26 costHeroSacredObject）+ base_star；1026 升阶记录 skill_cost_sacred；
        - 1333：返还已消耗信物、星级回到 base_star、英雄等级保留；未冷却免费；冷却中可用 2056 重置券 /
          2057 无损券 / 帝国币(自建 1000) 立即重置；写 heroInfo.resetInfo(23)（heroResetCnt/heroCoolingEnd）；
        - 1346：返还技能升阶信物、stage→1、不影响装配；写 skillResetCnt/skillCoolingEnd；冷却中 RESET_CD；
        - 1563→1564：返回剩余冷却秒数；存档重载保持。
        """
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player

            def root_ua(reply):
                root = proto.as_dict(proto.first_bytes(proto.as_dict(reply.body), 1) or b"")
                return proto.as_dict(proto.first_bytes(root, 1) or b"")

            def hero_proto(ua, hero_id):
                hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
                for raw in hi.get(1, []):
                    m = proto.as_dict(raw)
                    if proto.first_varint(m, 1, 0) == hero_id:
                        return m
                return {}

            # ---- 246 升星记录：艳后(4) 1★→2★ 消耗 19004×1 ----
            h4 = next(h for h in p.heroes if int(h["id"]) == 4)
            h4["star_level"] = 1
            h4.pop("base_star", None)
            h4.pop("cost_sacred", None)
            base04 = player_data.item_count(p, 19004)
            player_data.add_item(p, 19004, 1)
            r = game_logic.handle_message(state, make_frame(246, 2, proto.vint(1, 4) + proto.vint(2, 2)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            self.assertEqual(int(h4["star_level"]), 2)
            self.assertEqual(h4.get("cost_sacred"), {"19004": 1})
            self.assertEqual(int(h4.get("base_star", 0)), 1)
            self.assertEqual(player_data.item_count(p, 19004), base04)
            hp4 = hero_proto(root_ua(r[0]), 4)
            cost26 = [proto.as_dict(x) for x in hp4.get(26, [])]
            self.assertEqual(
                [(proto.first_varint(x, 1), proto.first_varint(x, 2)) for x in cost26], [(19004, 1)]
            )

            # ---- 1026 升阶记录：避芒击惰 200065 1→2 阶 消耗 22065×1 ----
            sk = next(s for s in p.skills if int(s["id"]) == 200065)
            sk["stage"] = 1
            p.skill_cost_sacred.pop("200065", None)
            base65 = player_data.item_count(p, 22065)
            player_data.add_item(p, 22065, 1)
            r = game_logic.handle_message(state, make_frame(1026, 3, proto.vint(1, 200065)))
            self.assertEqual([x.msg_type for x in r], [1027, 552], [x.note for x in r])
            self.assertEqual(int(sk["stage"]), 2)
            self.assertEqual(p.skill_cost_sacred.get("200065"), {"22065": 1})
            self.assertEqual(player_data.item_count(p, 22065), base65)
            # 552：userAttr.heroInfo.resetInfo(23) 存在（初始计数 0）
            ua = root_ua(r[1])
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            ri_pb = proto.as_dict(proto.first_bytes(hi, 23) or b"")
            self.assertEqual(proto.first_varint(ri_pb, 1, 0), 0)

            # ---- 1563 冷却查询（未重置 → 0）----
            r = game_logic.handle_message(state, make_frame(1563, 4, proto.vint(1, 1) + proto.vint(3, 1)))
            self.assertEqual([x.msg_type for x in r], [1564])
            self.assertEqual(int(proto.first_varint(proto.as_dict(r[0].body), 1, 0)), 0)

            # ---- 1333 英雄重置（艳后 4）：未冷却免费；返还 19004×1；星级回 1；等级保留 ----
            lv4 = int(h4.get("level", 1))
            r = game_logic.handle_message(state, make_frame(1333, 5, proto.vint(1, 4)))
            self.assertEqual([x.msg_type for x in r], [552, 1334], [x.note for x in r])
            self.assertEqual(int(h4["star_level"]), 1)
            self.assertEqual(int(h4.get("level", 0)), lv4)
            self.assertEqual(h4.get("cost_sacred"), {})
            self.assertNotIn("base_star", h4)
            self.assertEqual(player_data.item_count(p, 19004), base04 + 1)
            self.assertEqual(int(p.hero_reset_info.get("heroResetCnt", 0)), 1)
            self.assertGreater(int(p.hero_reset_info.get("heroCoolingEnd", 0)), int(time.time()))  # 秒级时间戳（客户端按秒解析）
            ua = root_ua(r[0])
            self.assertEqual(
                [(proto.first_varint(x, 1), proto.first_varint(x, 2)) for x in hero_proto(ua, 4).get(26, [])],
                [],
            )
            ri_pb = proto.as_dict(proto.first_bytes(proto.as_dict(proto.first_bytes(ua, 25) or b""), 23) or b"")
            self.assertEqual(proto.first_varint(ri_pb, 1, 0), 1)

            # ---- 1333 冷却中使用 2056 重置券：曹操(18) 5★→4★ 返还 19018×2 ----
            h18 = next(h for h in p.heroes if int(h["id"]) == 18)
            h18["star_level"] = 5
            h18["base_star"] = 4
            h18["cost_sacred"] = {"19018": 2}
            lv18 = int(h18.get("level", 1))
            base18 = player_data.item_count(p, 19018)
            p.items["2056"] = 1
            r = game_logic.handle_message(
                state, make_frame(1333, 6, proto.vint(1, 18) + proto.vint(2, 1))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1334], [x.note for x in r])
            self.assertEqual(int(h18["star_level"]), 4)
            self.assertEqual(int(h18.get("level", 0)), lv18)
            self.assertEqual(player_data.item_count(p, 19018), base18 + 2)
            self.assertEqual(player_data.item_count(p, 2056), 0)
            self.assertEqual(int(p.hero_reset_info.get("heroResetCnt", 0)), 2)

            # 冷却中无支付 → RESET_CD（不改档）；有 useItem 但无券 → RESET_ITEM_NOT_ENOUGH
            r = game_logic.handle_message(state, make_frame(1333, 7, proto.vint(1, 18)))
            self.assertEqual([x.msg_type for x in r], [1334])
            self.assertEqual((r[0].error_code, r[0].note), (1, "RESET_CD"))
            r = game_logic.handle_message(
                state, make_frame(1333, 8, proto.vint(1, 18) + proto.vint(2, 1))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "RESET_ITEM_NOT_ENOUGH"))
            self.assertEqual(int(h18["star_level"]), 4)

            # 冷却中使用帝国币（自建 1000）：孙武(14) 5★→4★ 返还 19014×1
            h14 = next(h for h in p.heroes if int(h["id"]) == 14)
            h14["star_level"] = 5
            h14["base_star"] = 4
            h14["cost_sacred"] = {"19014": 1}
            player_data.add_item(p, 19014, 1)  # 先清掉初始/历史持有，便于校验返还 +1
            t14 = player_data.item_count(p, 19014)
            ag0 = int(p.coins.get("15", 0))
            r = game_logic.handle_message(
                state, make_frame(1333, 9, proto.vint(1, 14) + proto.vint(4, 1))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1334], [x.note for x in r])
            self.assertEqual(int(h14["star_level"]), 4)
            self.assertEqual(player_data.item_count(p, 19014), t14 + 1)
            self.assertEqual(int(p.coins.get("15", 0)), ag0 - player_data.HERO_RESET_SILVER_COST)
            self.assertEqual(int(p.hero_reset_info.get("heroResetCnt", 0)), 3)

            # 冷却中使用 2057 无损重置券：不增加次数/不改变冷却（文本“重置后不会触发冷却时间”）
            h16 = next(h for h in p.heroes if int(h["id"]) == 16)
            h16["star_level"] = 4
            h16["base_star"] = 3
            h16["cost_sacred"] = {"19016": 2}
            base16 = player_data.item_count(p, 19016)
            p.items["2057"] = 1
            cool_before = int(p.hero_reset_info.get("heroCoolingEnd", 0))
            r = game_logic.handle_message(
                state, make_frame(1333, 9, proto.vint(1, 16) + proto.vint(3, 1))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1334], [x.note for x in r])
            self.assertEqual(int(h16["star_level"]), 3)
            self.assertEqual(player_data.item_count(p, 19016), base16 + 2)
            self.assertEqual(player_data.item_count(p, 2057), 0)
            self.assertEqual(int(p.hero_reset_info.get("heroResetCnt", 0)), 3)
            self.assertEqual(int(p.hero_reset_info.get("heroCoolingEnd", 0)), cool_before)

            # ---- 1346 技能重置：200065 返还 22065×1、stage→1；重复 → RESET_CD ----
            r = game_logic.handle_message(state, make_frame(1346, 10, proto.vint(1, 200065)))
            self.assertEqual([x.msg_type for x in r], [552, 1347], [x.note for x in r])
            self.assertEqual(int(sk["stage"]), 1)
            self.assertEqual(player_data.item_count(p, 22065), base65 + 1)
            self.assertEqual(p.skill_cost_sacred.get("200065"), {})
            self.assertEqual(int(p.hero_reset_info.get("skillResetCnt", 0)), 1)
            r = game_logic.handle_message(state, make_frame(1346, 11, proto.vint(1, 200065)))
            self.assertEqual([x.msg_type for x in r], [1347])
            self.assertEqual((r[0].error_code, r[0].note), (1, "RESET_CD"))
            # 1563 技能冷却（type=2）> 0；英雄冷却（type=1）> 0
            r = game_logic.handle_message(state, make_frame(1563, 12, proto.vint(1, 2) + proto.vint(3, 2)))
            self.assertEqual([x.msg_type for x in r], [1564])
            self.assertGreater(int(proto.first_varint(proto.as_dict(r[0].body), 1, 0)), 0)
            r = game_logic.handle_message(state, make_frame(1563, 13, proto.vint(1, 1) + proto.vint(3, 4)))
            self.assertGreater(int(proto.first_varint(proto.as_dict(r[0].body), 1, 0)), 0)

            # ---- 存档重载保持 ----
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            self.assertEqual(p2.hero_reset_info.get("heroResetCnt"), 3)
            self.assertEqual(p2.hero_reset_info.get("skillResetCnt"), 1)
            self.assertEqual(p2.skill_cost_sacred.get("200065"), {})
            h4b = next(h for h in p2.heroes if int(h["id"]) == 4)
            h18b = next(h for h in p2.heroes if int(h["id"]) == 18)
            self.assertEqual(int(h4b["star_level"]), 1)
            self.assertEqual(int(h18b["star_level"]), 4)
            self.assertEqual(player_data.item_count(p2, 19004), base04 + 1)
            self.assertEqual(player_data.item_count(p2, 19018), base18 + 2)
            self.assertEqual(player_data.item_count(p2, 2056), 0)
            self.assertEqual(next(s for s in p2.skills if int(s["id"]) == 200065)["stage"], 1)
            self.assertEqual(player_data.item_count(p2, 22065), base65 + 1)

    def test_hero_star_up_sends_root_attr_before_247_and_clears_item_cache(self):
        """Round 88：246 成功回复顺序 [552 RootAttrNtf, 247]；552.itemInfo.item_is_cleared(4001)=true
        且已消耗信物不在全量列表里（修复升星后进阶面板仍显示旧信物数量/旧星级）。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            # 艳后 2★→3★：消耗 1 个艳后信物（19004: 1→0）
            r = game_logic.handle_message(state, make_frame(246, 2, proto.vint(1, 4) + proto.vint(2, 3)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "RootAttrNtf"))
            self.assertEqual((r[1].error_code, r[1].note), (0, "hero-star-up"))
            ra = proto.as_dict(r[0].body)
            root = proto.as_dict(proto.first_bytes(ra, 1) or b"")
            ua = proto.as_dict(proto.first_bytes(root, 1) or b"")
            item_db = proto.as_dict(proto.first_bytes(ua, 67) or b"")
            self.assertEqual(proto.first_varint(item_db, 4001, 0), 1)  # item_is_cleared
            bag = {
                proto.first_varint(proto.as_dict(m), 1): proto.first_varint(proto.as_dict(m), 2)
                for m in item_db.get(1, [])
            }
            self.assertNotIn(19004, bag)  # 已消耗
            self.assertEqual(bag.get(19014), 2)  # 其它信物仍全量同步
            self.assertNotIn("19004", p.items)
            hero4 = next(h for h in p.heroes if h["id"] == 4)
            self.assertEqual(hero4["star_level"], 3)
            # 552.heroInfo 里英雄星级已更新为 3（先于 247 落地）
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            raw4 = next(
                raw for raw in hi.get(1, []) if proto.first_varint(proto.as_dict(raw), 1) == 4
            )
            self.assertEqual(proto.first_varint(proto.as_dict(raw4), 16), 3)

    def test_sacred_exchange_skill_open_1743_replies_reset_timestamp(self):
        """Round 85：1743 SacredExchangeSkillOpenSkillId → 1744 带 resetTimestamp，
        修复主城“技能”界面 HeroSkillData.CheckAdvanceSkillNetInfo refreshTime nil 报错。"""
        import tempfile
        import time

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            before = int(time.time())
            replies = game_logic.handle_message(state, make_frame(1743, 2, b""))
            self.assertEqual([r.msg_type for r in replies], [1744])
            self.assertEqual((replies[0].error_code, replies[0].note), (0, "sacred-exchange-skill-open"))
            body = proto.as_dict(replies[0].body)
            reset_ts = proto.first_varint(body, 3, 0)
            self.assertGreaterEqual(reset_ts, before + 7 * 86400 - 5)
            self.assertLessEqual(reset_ts, before + 7 * 86400 + 5)
            # skillInfo(2) 为空：活动未开放（自建边界），客户端按空列表处理
            self.assertEqual(body.get(2, []), [])

    def test_get_task_reward_204_claim_duplicate_and_persist(self):
        """Round 84：204 GetTaskReward → 205 成功（itemArray 奖励）+ 552；旧档 rewardStatus=0 可领；
        防重复；资源/银币/钻石入账并重登保持；领奖后主线章节推进。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            # 模拟问题旧档：主线 110010 已完成(status=3)但 rewardStatus=0
            p.task_status["110010"] = 3
            p.task_reward_status["110010"] = 0
            store.save(p)
            # 重新载入（新 Store/PeerState 模拟重登）→ 旧档迁移为可领(1)
            store2 = player_data.PlayerStore(tmp)
            state2 = game_logic.PeerState(store=store2)
            game_logic.handle_message(
                state2, make_frame(108, 2, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p2 = state2.player
            self.assertEqual(int(p2.task_reward_status["110010"]), 1)
            res_before = {k: float(v.get("stock", 0.0)) for k, v in p2.resources.items()}
            coins_before = {k: int(v) for k, v in p2.coins.items()}
            cap = float(player_data.resource_cap(p2))
            replies = game_logic.handle_message(state2, make_frame(204, 3, proto.vint(1, 110010)))
            self.assertEqual([r.msg_type for r in replies], [205, 552], [r.note for r in replies])
            self.assertEqual((replies[0].error_code, replies[0].note), (0, "rewarded"))
            s2c = proto.as_dict(replies[0].body)
            self.assertEqual(proto.first_varint(s2c, 1), 110010)
            arr = proto.as_dict(proto.first_bytes(s2c, 2) or b"")
            items = [proto.as_dict(x) for x in arr.get(1, [])]
            self.assertEqual(
                [(proto.first_varint(x, 1), proto.first_varint(x, 2)) for x in items],
                [(101, 5000), (102, 5000), (103, 5000), (104, 5000)],
            )
            # 奖励入账：资源 +5000（受上限约束）；银币(15) +1000、钻石(1) +20
            for rid in ("1", "2", "3", "4"):
                expect = min(cap, res_before.get(rid, 0.0) + 5000)
                self.assertAlmostEqual(float(p2.resources[rid]["stock"]), expect, places=3)
            self.assertEqual(int(p2.coins["15"]) - coins_before.get("15", 0), 1000)
            self.assertEqual(int(p2.coins["1"]) - coins_before.get("1", 0), 20)
            # 已领：rewardStatus=2；主线推进到下一章（第 2 章存在）
            self.assertEqual(int(p2.task_reward_status["110010"]), 2)
            self.assertIn(2, player_data.CHAPTER_TASKS)
            self.assertEqual(int(p2.chapter_id), 2)
            self.assertEqual(int(p2.main_task_id), int(player_data.CHAPTER_TASKS[2][0]))
            self.assertEqual(int(p2.task_reward_status[str(p2.main_task_id)]), 1)
            # 防重复：再次领奖被拒（errorCode=1），资源/货币不变
            res_mid = {k: float(v.get("stock", 0.0)) for k, v in p2.resources.items()}
            coins_mid = {k: int(v) for k, v in p2.coins.items()}
            r2 = game_logic.handle_message(state2, make_frame(204, 4, proto.vint(1, 110010)))
            self.assertEqual([r.msg_type for r in r2], [205])
            self.assertEqual((r2[0].error_code, r2[0].note), (1, "TASK_NOT_CLAIMABLE"))
            self.assertEqual(
                res_mid, {k: float(v.get("stock", 0.0)) for k, v in p2.resources.items()}
            )
            self.assertEqual(coins_mid, {k: int(v) for k, v in p2.coins.items()})
            # 重登保持：新 Store 再登录，章节/领奖状态/资源/货币一致
            store3 = player_data.PlayerStore(tmp)
            state3 = game_logic.PeerState(store=store3)
            game_logic.handle_message(
                state3, make_frame(108, 5, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p3 = state3.player
            self.assertEqual(int(p3.task_reward_status["110010"]), 2)
            self.assertEqual(int(p3.chapter_id), int(p2.chapter_id))
            self.assertEqual(int(p3.main_task_id), int(p2.main_task_id))
            for rid in ("1", "2", "3", "4"):
                self.assertAlmostEqual(
                    float(p3.resources[rid]["stock"]), float(p2.resources[rid]["stock"]), places=3
                )
            self.assertEqual(int(p3.coins["15"]), int(p2.coins["15"]))

    def test_exchange_hero_equip_skill_location_5999(self):
        """Round 132（5999）：技能页圆形箭头 → ExchangeHeroEquipSkillLocation {1:heroId, 2:teamType=0}。

        服务端交换当前额外装配槽（heroSkillSlot 21 / hero.skills 的额外技能）与备用槽
        （heroSkillSlotBackup 75 / hero.skill_slot_backup），回 6000（空）+ 552；固有技能不变；
        只保留已学习技能；重登保持。
        """
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state,
                make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)),
            )
            p = state.player
            h14 = p.heroes[0]
            self.assertEqual(int(h14["id"]), 14)
            self.assertEqual(player_data.hero_equipped_skills(h14), [200016, 200063])
            # 初始无备用槽 → 552 带 heroSkillSlotBackup_is_cleared(2075)
            d0 = proto.as_dict(player_data._hero_entry(h14, p))
            self.assertNotIn(75, d0)
            self.assertIn(2075, d0)
            # 预置：第三槽装配 200065，备用槽 200008（均已在初始技能库）
            h14["skills"] = [200016, 200063, 200065]
            h14["skill_slot_backup"] = [200008]
            d1 = proto.as_dict(player_data._hero_entry(h14, p))
            self.assertEqual(d1.get(21), [200065])
            self.assertEqual(d1.get(75), [200008])
            self.assertNotIn(2021, d1)
            self.assertNotIn(2075, d1)
            # 实机请求体：field1=heroId=18 → 08121000；此处 hero 14 → 080e1000
            r = game_logic.handle_message(state, make_frame(5999, 2, proto.vint(1, 14) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [6000, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "exchange-hero-equip-skill-location"))
            self.assertEqual(player_data.hero_equipped_skills(h14), [200016, 200063, 200008])
            self.assertEqual(h14["skill_slot_backup"], [200065])
            d2 = proto.as_dict(player_data._hero_entry(h14, p))
            self.assertEqual(d2.get(21), [200008])
            self.assertEqual(d2.get(75), [200065])
            # 再次调用 → 换回
            r = game_logic.handle_message(state, make_frame(5999, 3, proto.vint(1, 14) + proto.vint(2, 0)))
            self.assertEqual((r[0].error_code, r[0].note), (0, "exchange-hero-equip-skill-location"))
            self.assertEqual(player_data.hero_equipped_skills(h14), [200016, 200063, 200065])
            self.assertEqual(h14["skill_slot_backup"], [200008])
            # 未知英雄 → 6000 error_code=1 HERO_NOT_FOUND，不改状态
            r = game_logic.handle_message(state, make_frame(5999, 4, proto.vint(1, 999) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [6000])
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_NOT_FOUND"))
            self.assertEqual(player_data.hero_equipped_skills(h14), [200016, 200063, 200065])
            # 备用槽含未学习技能 → 过滤掉（防止未拥有技能被装配）
            h14["skill_slot_backup"] = [200008, 999999]
            r = game_logic.handle_message(state, make_frame(5999, 5, proto.vint(1, 14) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [6000, 552])
            self.assertEqual(player_data.hero_equipped_skills(h14), [200016, 200063, 200008])
            self.assertEqual(h14["skill_slot_backup"], [200065])
            d3 = proto.as_dict(player_data._hero_entry(h14, p))
            self.assertEqual(d3.get(75), [200065])
            # 存档保持
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            h14b = next(h for h in p2.heroes if int(h["id"]) == 14)
            self.assertEqual(player_data.hero_equipped_skills(h14b), [200016, 200063, 200008])
            self.assertEqual(h14b["skill_slot_backup"], [200065])

    def test_hero_equip_skill_protocol(self):
        """英雄技能装配/卸下协议：1018/1019、1020/1021、1842/1843（服务器状态+存档）。"""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            self.assertEqual(player_data.hero_equipped_skills(p.heroes[0]), [200016, 200063])
            # Round 130（D5）：proto_Hero.heroSkillSlot(21) —— 额外装配槽技能（第三槽显示依赖）。
            d0 = proto.as_dict(player_data._hero_entry(p.heroes[0], p))
            self.assertNotIn(21, d0)
            self.assertIn(2021, d0)  # heroSkillSlot_is_cleared
            # 实机抓包体：{4:skillId=200065, 1:heroId=14, 2:skillSlot=0}
            body = proto.vint(4, 200065) + proto.vint(1, 14) + proto.vint(2, 0)
            r = game_logic.handle_message(state, make_frame(1018, 2, body))
            self.assertEqual([x.msg_type for x in r], [1019, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "skill-equipped"))
            self.assertEqual(player_data.hero_equipped_skills(p.heroes[0]), [200016, 200063, 200065])
            d1 = proto.as_dict(player_data._hero_entry(p.heroes[0], p))
            self.assertEqual(d1.get(21), [200065])
            self.assertNotIn(2021, d1)
            # 重复装配 / 未知技能 / 未解锁槽位
            r = game_logic.handle_message(state, make_frame(1018, 3, body))
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_ALREADY_EQUIPPED"))
            r = game_logic.handle_message(
                state,
                make_frame(1018, 4, proto.vint(4, 999999) + proto.vint(1, 14) + proto.vint(2, 0)),
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_NOT_FOUND"))
            r = game_logic.handle_message(
                state,
                make_frame(1018, 5, proto.vint(4, 200008) + proto.vint(1, 14) + proto.vint(2, 1)),
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_SLOT_LOCKED"))
            # 卸下 1020 {1:skillId, 2:heroId}
            r = game_logic.handle_message(
                state, make_frame(1020, 6, proto.vint(1, 200065) + proto.vint(2, 14))
            )
            self.assertEqual([x.msg_type for x in r], [1021, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "skill-unloaded"))
            self.assertEqual(player_data.hero_equipped_skills(p.heroes[0]), [200016, 200063])
            d2 = proto.as_dict(player_data._hero_entry(p.heroes[0], p))
            self.assertNotIn(21, d2)
            self.assertIn(2021, d2)
            # 基础技能不可卸下
            r = game_logic.handle_message(
                state, make_frame(1020, 7, proto.vint(1, 200016) + proto.vint(2, 14))
            )
            self.assertEqual((r[0].error_code, r[0].note), (1, "SKILL_CANNOT_UNLOAD"))
            # 批量装配 1842 {1:equipUnit{1:heroId, 2:skillSlot, 3:skillId}}
            unit = proto.message(1, proto.vint(1, 14) + proto.vint(2, 0) + proto.vint(3, 200008))
            r = game_logic.handle_message(state, make_frame(1842, 8, unit))
            self.assertEqual([x.msg_type for x in r], [1843, 552], [x.note for x in r])
            self.assertEqual(player_data.hero_equipped_skills(p.heroes[0]), [200016, 200063, 200008])
            d3 = proto.as_dict(player_data._hero_entry(p.heroes[0], p))
            self.assertEqual(d3.get(21), [200008])
            # Round 130（D17）：一键拆卸返还 100% 已投入技能点并重置技能等级
            # （实机 r1952 弹窗「可返还技能点数：1140」= Lv5 持久战 60+120+360+600）
            self.assertEqual(player_data.hero_skill_spent_points(1), 0)
            self.assertEqual(player_data.hero_skill_spent_points(5), 1140)
            # Round 132：按品质返还（客户端 r2017 对 3★ 休整 Lv5 显示 950 = 50+100+300+500）
            self.assertEqual(player_data.hero_skill_spent_points(5, 3), 950)
            self.assertEqual(player_data.hero_skill_spent_points(4, 5), 720)  # 80+160+480
            self.assertEqual(player_data.hero_skill_spent_points(5, 2), 760)  # 40+80+240+400
            sk8 = next(s for s in p.skills if int(s["id"]) == 200008)
            self.assertEqual(player_data.hero_skill_quality(200008), 5)
            sk8["level"] = 3  # 5★ 已投入 80+160=240 技能点
            p.skill_points = 0
            # 一键卸下 1020 oneKeyUnload=1
            r = game_logic.handle_message(state, make_frame(1020, 9, proto.vint(2, 14) + proto.vint(3, 1)))
            self.assertEqual((r[0].error_code, r[0].note), (0, "skill-unloaded"))
            self.assertEqual(player_data.hero_equipped_skills(p.heroes[0]), [200016, 200063])
            self.assertEqual(int(p.skill_points), 240)  # 100% 返还（5★ Lv3 = 80+160）
            self.assertEqual(int(sk8["level"]), 1)  # 等级重置
            d4 = proto.as_dict(player_data._hero_entry(p.heroes[0], p))
            self.assertNotIn(21, d4)
            self.assertIn(2021, d4)

    def test_hero_attr_points(self):
        """英雄属性点：1006 加点 / 1040 洗点 / 1478→1479 propertyMap / UA 字段。"""
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # 每 10 级 10 点：Lv20→20, Lv20→20, Lv15→10, Lv10→10.
            self.assertEqual([h["attr_point"] for h in p.heroes], [20, 20, 10, 10])
            h14 = p.heroes[0]
            self.assertEqual(player_data.hero_attr_pool(h14), 20)
            self.assertEqual([player_data.hero_property_values(h14, p)[k] for k in (1, 2, 3, 4)], [160.0, 176.0, 144.0, 80.0])
            # 1478 -> 1479 propertyMap {key=int64 attr type, value=double}
            r = game_logic.handle_message(state, make_frame(1478, 2, proto.vint(1, 14)))
            self.assertEqual(r[0].msg_type, 1479)
            mp = {}
            for raw in proto.as_dict(r[0].body).get(1, []):
                m = proto.as_dict(raw)
                mp[proto.first_varint(m, 1)] = struct.unpack("<d", proto.first_bytes(m, 2))[0]
            self.assertEqual([mp[k] for k in (1, 2, 3, 4)], [160.0, 176.0, 144.0, 80.0])
            # 1006 HeroAddAttr: 武力+3, 守备+2, 谋略+0, 摧城+1 (same shape as the live client body).
            body = (
                proto.vint(1, 14)
                + proto.message(2, proto.vint(1, 1) + proto.vint(2, 3))
                + proto.message(2, proto.vint(1, 2) + proto.vint(2, 2))
                + proto.message(2, proto.vint(1, 3) + proto.vint(2, 0))
                + proto.message(2, proto.vint(1, 4) + proto.vint(2, 1))
            )
            r = game_logic.handle_message(state, make_frame(1006, 3, body))
            self.assertEqual([x.msg_type for x in r], [1007, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "attr-added"))
            self.assertEqual(h14["attr_add"], {"1": 3, "2": 2, "4": 1})
            self.assertEqual(h14["attr_point"], 14)
            self.assertEqual([player_data.hero_property_values(h14, p)[k] for k in (1, 2, 3, 4)], [163.0, 178.0, 144.0, 81.0])
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25))
            e14 = next(proto.as_dict(x) for x in hi.get(1, []) if proto.first_varint(proto.as_dict(x), 1) == 14)
            self.assertEqual(proto.first_varint(e14, 22), 14)  # attrPoint unspent
            hp, addc = {}, {}
            for x in e14.get(19, []):
                m = proto.as_dict(x)
                t = proto.first_varint(m, 1)
                hp[t] = struct.unpack("<f", proto.first_bytes(m, 2))[0]
                addc[t] = proto.first_varint(m, 3)
            self.assertEqual([round(hp[k], 2) for k in (1, 2, 3, 4)], [163.0, 178.0, 144.0, 81.0])
            self.assertEqual([addc[k] for k in (1, 2, 3, 4)], [3, 2, 0, 1])
            # Castle-tech bonuses stack on top of the allocated points (+4.5 each for 201/202/203 + 503).
            p.castle_tech = {"201": 1, "202": 1, "203": 1, "503": 1}
            props = player_data.hero_property_values(h14, p)
            self.assertEqual([props[k] for k in (1, 2, 3, 4)], [167.5, 182.5, 148.5, 81.0])
            p.castle_tech = {}
            # Over-allocation rejected (absolute counts; pool = 20).
            r = game_logic.handle_message(state, make_frame(1006, 4, proto.vint(1, 14) + proto.message(2, proto.vint(1, 1) + proto.vint(2, 21))))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (1007, 1, "ATTR_POINT_NOT_ENOUGH"))
            self.assertEqual(h14["attr_add"], {"1": 3, "2": 2, "4": 1})
            r = game_logic.handle_message(state, make_frame(1006, 5, proto.vint(1, 999) + proto.message(2, proto.vint(1, 1) + proto.vint(2, 1))))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (1007, 1, "HERO_NOT_FOUND"))
            # Re-assign points: all into 谋略 (5) -> 武力/守备/摧城 back to base, 谋略 144+5=149.
            r = game_logic.handle_message(state, make_frame(1006, 6, proto.vint(1, 14) + proto.message(2, proto.vint(1, 3) + proto.vint(2, 5))))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(h14["attr_add"], {"3": 5})
            self.assertEqual(h14["attr_point"], 15)
            self.assertEqual([player_data.hero_property_values(h14, p)[k] for k in (1, 2, 3, 4)], [160.0, 176.0, 149.0, 80.0])
            # 1040 ResetHeroAttr (洗点 20 帝国币): refunds all points, deducts coins + resource #7.
            coins0 = int(p.coins["2"])
            res7 = float(p.resources["7"]["stock"])
            r = game_logic.handle_message(state, make_frame(1040, 7, proto.vint(1, 14)))
            self.assertEqual([x.msg_type for x in r], [1041, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "attr-reset"))
            self.assertEqual(h14["attr_add"], {})
            self.assertEqual(h14["attr_point"], 20)
            self.assertEqual(int(p.coins["2"]), coins0 - 20)
            self.assertAlmostEqual(float(p.resources["7"]["stock"]), res7 - 20, places=3)
            self.assertEqual(player_data.hero_property_values(h14, p)[3], 144.0)
            # Not enough 帝国币: rejected and points stay allocated.
            r = game_logic.handle_message(state, make_frame(1006, 8, proto.vint(1, 14) + proto.message(2, proto.vint(1, 1) + proto.vint(2, 2))))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            p.coins["2"] = 5
            r = game_logic.handle_message(state, make_frame(1040, 9, proto.vint(1, 14)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (1041, 1, "COIN_NOT_ENOUGH"))
            self.assertEqual(h14["attr_add"], {"1": 2})
            self.assertEqual(h14["attr_point"], 18)
            p.coins["2"] = coins0
            # Persistence: reload the saved file -> allocated/unspent points survive.
            store.save(p)
            import json as _json

            saved = _json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            p2 = player_data.Player(**saved)
            h2 = next(h for h in p2.heroes if h["id"] == 14)
            self.assertEqual(h2["attr_add"], {"1": 2})
            self.assertEqual(h2["attr_point"], 18)
            self.assertEqual(player_data.hero_property_values(h2, p2)[1], 162.0)

    def test_castle_tech_research(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # 后勤营 101 Lv1 needs 城镇中心(201) Lv11; starter TC is Lv10 -> rejected.
            r = game_logic.handle_message(state, make_frame(202, 2, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code), (203, 1))
            self.assertEqual(r[0].note, "NEED_BUILDING_LEVEL")
            p.buildings[0]["level"] = 15  # TC Lv15
            p.resources["1"]["stock"] = 200_000.0
            p.resources["3"]["stock"] = 200_000.0
            p.resources["4"]["stock"] = 200_000.0
            p.coins["2"] = 1000  # 帝国币 (CT_Copper)
            # Wrong building (剑士营 id 7, not the 城堡) is rejected.
            r = game_logic.handle_message(state, make_frame(202, 3, proto.vint(1, 101) + proto.vint(2, 7)))
            self.assertEqual((r[0].msg_type, r[0].error_code), (203, 1))
            self.assertEqual(r[0].note, "WRONG_BUILDING")
            # Research 101 Lv1 (后勤营): 980 s, 41000 wood / 41000 stone / 55000 gold.
            body = proto.vint(1, 101) + proto.vint(2, 2) + proto.vint(3, 0)
            r = game_logic.handle_message(state, make_frame(202, 4, body))
            self.assertEqual([x.msg_type for x in r], [203, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(len(p.castle_tech_queue), 1)
            q = p.castle_tech_queue[0]
            self.assertEqual((q["id"], q["queue_type"], q["tech_id"], q["building_id"], q["level"]), (18, 18, 101, 2, 1))
            self.assertEqual(q["end_ms"] - q["start_ms"], 980_000)
            self.assertEqual(int(p.resources["1"]["stock"]), 159_000)
            self.assertEqual(int(p.resources["3"]["stock"]), 159_000)
            self.assertEqual(int(p.resources["4"]["stock"]), 145_000)
            ua = proto.as_dict(player_data.build_user_attr(p))
            # userAttr.castleTech(71): entry {id:101, level:0, occupiedQueueID:18}.
            ct = proto.as_dict(proto.first_bytes(ua, 71))
            entries = [proto.as_dict(x) for x in ct.get(1, [])]
            self.assertEqual(len(entries), 1)
            self.assertEqual(
                [proto.first_varint(entries[0], k) for k in (1, 2, 3, 4, 5)], [101, 0, 18, 0, 0]
            )
            self.assertEqual(proto.first_varint(ct, 2), 0)  # totalResearchCnt
            # cityQueueInfo: busy CQT_CastleTechResearch(18) + cityEventCastleTechResearch(9).
            qi = proto.as_dict(proto.first_bytes(ua, 28))
            slots = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 18]
            self.assertEqual(len(slots), 1)
            self.assertEqual(
                [proto.first_varint(slots[0], k) for k in (1, 2, 3, 4)], [18, 18, 1, 2]
            )
            evs = [proto.as_dict(x) for x in qi.get(9, [])]
            self.assertEqual(len(evs), 1)
            self.assertEqual((proto.first_varint(evs[0], 1), proto.first_varint(evs[0], 2)), (18, 101))
            common = proto.as_dict(proto.first_bytes(evs[0], 3))
            self.assertEqual((proto.first_varint(common, 4), proto.first_varint(common, 5)), (18, 2))
            self.assertEqual(proto.first_varint(common, 3), q["end_ms"])
            city = proto.as_dict(proto.first_bytes(ua, 5))
            castle = next(
                proto.as_dict(b) for b in city.get(2, []) if proto.first_varint(proto.as_dict(b), 1) == 2
            )
            self.assertEqual(proto.first_varint(castle, 5), 18)  # occupiedQueueId
            # Only one research runs at a time: a second 202 while busy becomes a
            # reservation (covered in detail by test_castle_tech_reservation);
            # cancel them here so the rest of the test exercises the active queue.
            r = game_logic.handle_message(state, make_frame(202, 5, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 0, "ready=201"))
            r = game_logic.handle_message(state, make_frame(202, 6, proto.vint(1, 201) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 0, "ready=202"))
            for rid in (201, 202):
                r = game_logic.handle_message(state, make_frame(929, 7, proto.vint(1, rid)))
                self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(p.castle_tech_ready, [])
            # 454 speed-up: 100 s not enough, +900 s completes and levels the facility.
            r = game_logic.handle_message(state, make_frame(454, 7, proto.vint(1, 18) + proto.vint(3, 100)))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(len(p.castle_tech_queue), 1)
            r = game_logic.handle_message(state, make_frame(454, 8, proto.vint(1, 18) + proto.vint(3, 900)))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(p.castle_tech_queue, [])
            self.assertEqual(p.castle_tech.get("101"), 1)
            self.assertEqual(player_data.castle_tech_effects(p).get(6001), 2000.0)  # 部队出征上限
            ua = proto.as_dict(player_data.build_user_attr(p))
            # The type-18 slot stays in cityQueue as Idle so the client clears its
            # merged " researching" state after completion.
            qi = proto.as_dict(proto.first_bytes(ua, 28))
            slots = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 18]
            self.assertEqual(len(slots), 1)
            self.assertEqual([proto.first_varint(slots[0], k) for k in (1, 2, 3, 4)], [18, 18, 0, 0])
            ct = proto.as_dict(proto.first_bytes(ua, 71))
            entries = [proto.as_dict(x) for x in ct.get(1, [])]
            self.assertEqual(
                [proto.first_varint(entries[0], k) for k in (1, 2, 3, 4, 5)], [101, 1, 0, 1, 1]
            )
            self.assertEqual(proto.first_varint(ct, 2), 1)
            # Lv2 (1230 s, 51000/51000/68000) then cancel 929 -> full refund, level stays 1.
            r = game_logic.handle_message(state, make_frame(202, 9, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            q = p.castle_tech_queue[0]
            self.assertEqual((q["level"], q["end_ms"] - q["start_ms"]), (2, 1_230_000))
            self.assertEqual(int(p.resources["1"]["stock"]), 159_000 - 51_000)
            r = game_logic.handle_message(state, make_frame(929, 10, proto.vint(1, 18)))
            self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(p.castle_tech_queue, [])
            self.assertEqual(p.castle_tech.get("101"), 1)
            self.assertEqual(int(p.resources["1"]["stock"]), 159_000)
            # Idle "立刻升级" first sends a probe 454 (ESUT_DIAMOND, money=18) with
            # no active research: ack it as a no-op so the client continues to 202.
            body = proto.vint(1, 18) + proto.vint(2, 2) + proto.vint(3, 0) + proto.vint(4, 18)
            r = game_logic.handle_message(state, make_frame(454, 10, body))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "noop-idle-instant"))
            self.assertEqual(int(p.coins["2"]), 1000)
            self.assertEqual(len(p.castle_tech_queue), 0)
            # 立刻升级: 英雄训练场 201 Lv1 (1310 s, 16000/25000/41000) completes instantly for 18 帝国币.
            body = proto.vint(1, 201) + proto.vint(2, 2) + proto.vint(3, 1)
            r = game_logic.handle_message(state, make_frame(202, 11, body))
            self.assertEqual([x.msg_type for x in r], [203, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(p.castle_tech.get("201"), 1)
            self.assertEqual(p.castle_tech_queue, [])
            self.assertEqual(int(p.coins["2"]), 982)
            # 帝国币 also deducts RT_Copper resource #7 so the next settlement tick
            # (which mirrors #7 -> coins[2]) does not refund the 18 coins.
            self.assertEqual(int(float(p.resources["7"]["stock"])), 199_982)
            self.assertEqual(int(p.resources["1"]["stock"]), 143_000)
            self.assertEqual(int(p.resources["3"]["stock"]), 134_000)
            self.assertEqual(int(p.resources["4"]["stock"]), 104_000)
            self.assertEqual(player_data.castle_tech_effects(p).get(30220), 3.0)  # 英雄武力值
            # In-progress "立刻升级" arrives as 454 CityEventSpeedUp {queueID:18,
            # speedUpType:ESUT_DIAMOND=2, speedUpSec:0, money:18}: spend 18 帝国币
            # and finish immediately.  Start 后勤营 Lv2 (51000/51000/68000) first.
            r = game_logic.handle_message(state, make_frame(202, 12, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual((p.castle_tech_queue[0]["level"], p.castle_tech_queue[0]["end_ms"] - p.castle_tech_queue[0]["start_ms"]), (2, 1_230_000))
            self.assertEqual(int(p.resources["1"]["stock"]), 92_000)
            body = proto.vint(1, 18) + proto.vint(2, 2) + proto.vint(3, 0) + proto.vint(4, 18)
            r = game_logic.handle_message(state, make_frame(454, 13, body))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(p.castle_tech.get("101"), 2)
            self.assertEqual(p.castle_tech_queue, [])
            self.assertEqual(int(p.coins["2"]), 964)
            self.assertEqual(int(float(p.resources["7"]["stock"])), 199_964)
            self.assertEqual((int(p.resources["1"]["stock"]), int(p.resources["3"]["stock"]), int(p.resources["4"]["stock"])), (92_000, 83_000, 36_000))
            # Effect values are cumulative per level: 101 Lv2 = +4000 出征上限.
            self.assertEqual(player_data.castle_tech_effects(p).get(6001), 4000.0)
            # Not enough 帝国币 for the instant finish -> rejected, queue stays.
            p.resources["1"]["stock"] = 200_000.0
            p.resources["3"]["stock"] = 200_000.0
            p.resources["4"]["stock"] = 200_000.0
            r = game_logic.handle_message(state, make_frame(202, 14, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            p.coins["2"] = 5
            body = proto.vint(1, 18) + proto.vint(2, 2) + proto.vint(3, 0) + proto.vint(4, 18)
            r = game_logic.handle_message(state, make_frame(454, 15, body))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (455, 1, "COIN_NOT_ENOUGH"))
            self.assertEqual(len(p.castle_tech_queue), 1)
            self.assertEqual(p.castle_tech.get("101"), 2)
            r = game_logic.handle_message(state, make_frame(929, 16, proto.vint(1, 18)))
            self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(p.castle_tech_queue, [])
            p.coins["2"] = 1000
            # Max level: 兵工坊 301 has a single level.
            p.castle_tech["301"] = 1
            r = game_logic.handle_message(state, make_frame(202, 17, proto.vint(1, 301) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 1, "TECH_MAX_LEVEL"))
            # Not enough resources.
            p.resources["1"]["stock"] = 1.0
            r = game_logic.handle_message(state, make_frame(202, 18, proto.vint(1, 202) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 1, "RESOURCE_NOT_ENOUGH"))

    def test_castle_tech_reservation(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            p.buildings[0]["level"] = 15  # TC Lv15
            p.resources["1"]["stock"] = 1_000_000.0
            p.resources["3"]["stock"] = 1_000_000.0
            p.resources["4"]["stock"] = 1_000_000.0

            def ua_parts():
                ua = proto.as_dict(player_data.build_user_attr(p))
                return (
                    ua,
                    proto.as_dict(proto.first_bytes(ua, 28)),
                    proto.as_dict(proto.first_bytes(ua, 71)),
                    proto.as_dict(proto.first_bytes(ua, 37)),
                )

            # Feature unlock for the "预约" button: NFUE_ReservedFeature6(1006).
            ua, qi, ct, fu = ua_parts()
            feats = [proto.as_dict(x) for x in fu.get(1, [])]
            self.assertIn((1006, 1), [(proto.first_varint(x, 1), proto.first_varint(x, 2)) for x in feats])
            # Round 78：NFUE_TroopsRecall(140) 解锁（选中行军中部队才显示“回城/撤回”按钮）
            self.assertIn((140, 1), [(proto.first_varint(x, 1), proto.first_varint(x, 2)) for x in feats])
            # 5 idle CQT_CastleTechResearchReady(73) slots are always present.
            ready_slots = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 73]
            self.assertEqual(len(ready_slots), 5)
            self.assertEqual([proto.first_varint(x, 1) for x in ready_slots], [201, 202, 203, 204, 205])
            self.assertTrue(all(proto.first_varint(x, 3) == 0 for x in ready_slots))  # Idle

            # Start 后勤营 Lv1 (980 s, 41000/41000/55000) -> Busy slot 18.
            r = game_logic.handle_message(state, make_frame(202, 2, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual(r[0].error_code, 0, r[0].note)
            self.assertEqual(len(p.castle_tech_queue), 1)
            # Reserving while a research is running goes to the ready queue (202 -> 203 ready=201).
            r = game_logic.handle_message(state, make_frame(202, 3, proto.vint(1, 201) + proto.vint(2, 2)))
            self.assertEqual([x.msg_type for x in r], [203, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "ready=201"))
            self.assertEqual(len(p.castle_tech_ready), 1)
            rd = p.castle_tech_ready[0]
            self.assertEqual((rd["id"], rd["tech_id"], rd["level"], rd["cost"]), (201, 201, 1, {"1": 16000, "3": 25000, "4": 41000}))
            # 英雄训练场 201 Lv1 costs 16000 wood / 25000 stone / 41000 gold.
            self.assertEqual(int(p.resources["1"]["stock"]), 1_000_000 - 41000 - 16000)
            self.assertEqual(int(p.resources["3"]["stock"]), 1_000_000 - 41000 - 25000)
            self.assertEqual(int(p.resources["4"]["stock"]), 1_000_000 - 55000 - 41000)
            ua, qi, ct, fu = ua_parts()
            # Busy ready slot 201 + cityEventTechResearchReady(27) {id, common, updateTime, techID}.
            busy = [proto.as_dict(x) for x in qi.get(1, []) if proto.first_varint(proto.as_dict(x), 2) == 73 and proto.first_varint(proto.as_dict(x), 3) == 1]
            self.assertEqual(len(busy), 1)
            self.assertEqual([proto.first_varint(busy[0], k) for k in (1, 2, 3, 4)], [201, 73, 1, 2])
            evs = [proto.as_dict(x) for x in qi.get(27, [])]
            self.assertEqual(len(evs), 1)
            self.assertEqual((proto.first_varint(evs[0], 1), proto.first_varint(evs[0], 4)), (201, 201))
            common = proto.as_dict(proto.first_bytes(evs[0], 2))
            self.assertEqual((proto.first_varint(common, 4), proto.first_varint(common, 5)), (201, 2))
            self.assertGreater(proto.first_varint(common, 3) - p.castle_tech_ready[0]["update_time_ms"], 10 * 24 * 3600 * 1000)
            # castleTech(71): 101 researching (occupied 18) + 201 reserved (occupied 201).
            entries = {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in ct.get(1, [])}
            self.assertEqual([proto.first_varint(entries[101], k) for k in (2, 3)], [0, 18])
            self.assertEqual([proto.first_varint(entries[201], k) for k in (2, 3)], [0, 201])
            # Same tech may also be reserved for its next level while the current level runs.
            r = game_logic.handle_message(state, make_frame(202, 4, proto.vint(1, 101) + proto.vint(2, 2)))
            self.assertEqual((r[0].error_code, r[0].note), (0, "ready=202"))
            rd2 = next(e for e in p.castle_tech_ready if e["id"] == 202)
            self.assertEqual((rd2["tech_id"], rd2["level"], rd2["cost"]), (101, 2, {"1": 51000, "3": 51000, "4": 68000}))
            # Duplicate reservation of the same tech / wrong building are rejected.
            r = game_logic.handle_message(state, make_frame(202, 5, proto.vint(1, 201) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 1, "TECH_ALREADY_READY"))
            r = game_logic.handle_message(state, make_frame(202, 6, proto.vint(1, 202) + proto.vint(2, 7)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 1, "WRONG_BUILDING"))
            # Fill the remaining 3 slots: 202, 203, 401 -> ids 203, 204, 205.
            for tech in (202, 203, 401):
                r = game_logic.handle_message(state, make_frame(202, 7, proto.vint(1, tech) + proto.vint(2, 2)))
                self.assertEqual(r[0].error_code, 0, (tech, r[0].note))
            self.assertEqual([e["id"] for e in p.castle_tech_ready], [201, 202, 203, 204, 205])
            # 6th reservation is rejected: 更新记录 城堡设施可预约 5 个.
            r = game_logic.handle_message(state, make_frame(202, 8, proto.vint(1, 301) + proto.vint(2, 2)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 1, "READY_QUEUE_FULL"))
            # Cancel reservation 203 (英雄防具所 202 Lv1): full refund, other 4 remain.
            before = (int(p.resources["1"]["stock"]), int(p.resources["3"]["stock"]), int(p.resources["4"]["stock"]))
            r = game_logic.handle_message(state, make_frame(929, 9, proto.vint(1, 203)))
            self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(r[0].note, "cancelled-research-ready")
            self.assertEqual([e["id"] for e in p.castle_tech_ready], [201, 202, 204, 205])
            self.assertEqual(
                (int(p.resources["1"]["stock"]), int(p.resources["3"]["stock"]), int(p.resources["4"]["stock"])),
                (before[0] + 16000, before[1] + 25000, before[2] + 41000),
            )
            # The freed slot 203 is reused by the next reservation (301 兵工坊 Lv1: 100000 each).
            r = game_logic.handle_message(state, make_frame(202, 10, proto.vint(1, 301) + proto.vint(2, 2)))
            self.assertEqual((r[0].error_code, r[0].note), (0, "ready=203"))
            self.assertEqual(sorted(e["id"] for e in p.castle_tech_ready), [201, 202, 203, 204, 205])
            # 145 for a still-waiting reservation is acked idempotently (no state change).
            r = game_logic.handle_message(state, make_frame(145, 11, proto.vint(1, 204)))
            self.assertEqual([x.msg_type for x in r], [146, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "ready-queued-research"))
            self.assertEqual(len(p.castle_tech_ready), 5)
            # Finish the active research 101 Lv1 via 145: the earliest reservation
            # (id 201, 英雄训练场 Lv1) is promoted automatically into queue 18.
            r = game_logic.handle_message(state, make_frame(145, 12, proto.vint(1, 18)))
            self.assertEqual([x.msg_type for x in r], [146, 552], [x.note for x in r])
            self.assertEqual(p.castle_tech.get("101"), 1)
            self.assertEqual(len(p.castle_tech_queue), 1)
            q = p.castle_tech_queue[0]
            self.assertEqual((q["id"], q["tech_id"], q["level"], q["from_ready_id"]), (18, 201, 1, 201))
            self.assertEqual(q["end_ms"] - q["start_ms"], 1_310_000)  # 英雄训练场 Lv1 = 1310 s
            self.assertEqual(sorted(e["id"] for e in p.castle_tech_ready), [202, 203, 204, 205])
            ua, qi, ct, fu = ua_parts()
            self.assertEqual(len([x for x in qi.get(9, [])]), 1)
            self.assertEqual(proto.first_varint(proto.as_dict(proto.first_bytes(proto.as_dict(qi[9][0]), 3)), 4), 18)
            entries = {proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x) for x in ct.get(1, [])}
            self.assertEqual([proto.first_varint(entries[201], k) for k in (2, 3)], [0, 18])
            # 前后勤营 Lv2 处于预约状态（slot 202），castleTech.occupiedQueueID 指向预约槽。
            self.assertEqual([proto.first_varint(entries[101], k) for k in (2, 3)], [1, 202])
            # Cancelling the active research (929 queue 18) refunds it and promotes
            # the next reservation (id 202, 后勤营 Lv2 at 1230 s).
            wood_before = int(p.resources["1"]["stock"])
            r = game_logic.handle_message(state, make_frame(929, 13, proto.vint(1, 18)))
            self.assertEqual([x.msg_type for x in r], [930, 552], [x.note for x in r])
            self.assertEqual(r[0].note, "cancelled-research")
            self.assertEqual(int(p.resources["1"]["stock"]), wood_before + 16000)
            q = p.castle_tech_queue[0]
            self.assertEqual((q["tech_id"], q["level"], q["from_ready_id"]), (101, 2, 202))
            self.assertEqual(q["end_ms"] - q["start_ms"], 1_230_000)
            self.assertEqual(sorted(e["id"] for e in p.castle_tech_ready), [203, 204, 205])
            # Complete 101 Lv2 via 454: promotes the next reservation in queue order
            # (id 204 = 英雄补给站 203 Lv1, 1310 s); [205, 203] stay reserved.
            r = game_logic.handle_message(state, make_frame(454, 14, proto.vint(1, 18) + proto.vint(3, 1230)))
            self.assertEqual([x.msg_type for x in r], [455, 552], [x.note for x in r])
            self.assertEqual(p.castle_tech.get("101"), 2)
            q = p.castle_tech_queue[0]
            self.assertEqual((q["tech_id"], q["level"], q["from_ready_id"]), (203, 1, 204))
            self.assertEqual(q["end_ms"] - q["start_ms"], 1_310_000)
            self.assertEqual([e["id"] for e in p.castle_tech_ready], [205, 203])
            # 立刻升级 on the reserved tech (id 205 = 长枪坊 401 Lv1): 202 oneclick
            # finishes the reservation immediately for 18 帝国币 without touching
            # the active research (203 Lv1).
            coins_before = int(p.coins["2"])
            body = proto.vint(1, 401) + proto.vint(2, 2) + proto.vint(3, 1)
            r = game_logic.handle_message(state, make_frame(202, 15, body))
            self.assertEqual([x.msg_type for x in r], [203, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "instant-ready"))
            self.assertEqual(p.castle_tech.get("401"), 1)
            self.assertEqual(int(p.coins["2"]), coins_before - 18)
            self.assertEqual([e["id"] for e in p.castle_tech_ready], [203])
            self.assertEqual(p.castle_tech_queue[0]["tech_id"], 203)
            # An unreserved, non-active tech can also be researched + finished
            # instantly while another facility is researching (英勇之剑 501 Lv1:
            # 100000 wood / 62000 stone / 62000 gold + 18 帝国币).
            wood_before = int(p.resources["1"]["stock"])
            body = proto.vint(1, 501) + proto.vint(2, 2) + proto.vint(3, 1)
            r = game_logic.handle_message(state, make_frame(202, 16, body))
            self.assertEqual([x.msg_type for x in r], [203, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "instant-while-busy"))
            self.assertEqual(p.castle_tech.get("501"), 1)
            self.assertEqual(int(p.resources["1"]["stock"]), wood_before - 100000)
            self.assertEqual([e["id"] for e in p.castle_tech_ready], [203])  # unchanged
            self.assertEqual(p.castle_tech_queue[0]["tech_id"], 203)  # active unchanged
            # Not enough 帝国币 for a reserved-tech instant finish -> rejected,
            # reservation and active research stay.
            p.coins["2"] = 5
            body = proto.vint(1, 301) + proto.vint(2, 2) + proto.vint(3, 1)
            r = game_logic.handle_message(state, make_frame(202, 17, body))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (203, 1, "COIN_NOT_ENOUGH"))
            self.assertEqual([e["id"] for e in p.castle_tech_ready], [203])
            self.assertEqual(p.castle_tech.get("301"), None)

    def test_castle_tech_effects_on_heroes_and_army(self):
        """城堡设施效果接入：英雄三维、编队出征上限、兵种攻防、战斗引擎。"""
        import struct
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            base = player_data.hero_property_values(p.heroes[0], p)
            self.assertEqual([base[k] for k in (1, 2, 3, 4)], [160.0, 176.0, 144.0, 80.0])
            self.assertEqual(player_data.castle_tech_effects(p), {})
            self.assertEqual(player_data.castle_tech_march_limit(p), 0)
            # 201/202/203 全体英雄武力/守备/谋略 Lv1 (+3 each) + 503 谋略之杖 Lv1
            # (智谋型英雄武力/守备/谋略 +1.5) + 101 后勤营 Lv2 (出征上限 +4000) +
            # 401 刀剑坊 Lv2 (剑士攻击 +3%) + 701 盾墙 Lv1 (剑士防御 +1.5%).
            p.castle_tech = {"201": 1, "202": 1, "203": 1, "503": 1, "101": 2, "401": 2, "701": 1}
            props = player_data.hero_property_values(p.heroes[0], p)
            self.assertEqual([props[k] for k in (1, 2, 3, 4)], [164.5, 180.5, 148.5, 80.0])
            # Other heroes (18 曹操) receive the same all-hero + type bonus.
            props18 = player_data.hero_property_values(p.heroes[1], p)
            self.assertEqual([props18[k] for k in (1, 2, 3)], [156.0 + 4.5, 171.6 + 4.5, 140.4 + 4.5])
            # 军队出征上限: 6001 每名英雄 +4000 → UA heroInfo.marchSoliderLimitUp 12000.
            self.assertEqual(player_data.castle_tech_march_limit(p), 4000)
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25))
            h14 = next(
                proto.as_dict(x) for x in hi.get(1, []) if proto.first_varint(proto.as_dict(x), 1) == 14
            )
            self.assertEqual(proto.first_varint(h14, 10), 12000)  # 8000 + 4000
            hp = {
                proto.first_varint(proto.as_dict(x), 1): struct.unpack("<f", proto.first_bytes(proto.as_dict(x), 2))[0]
                for x in h14.get(19, [])
            }
            self.assertEqual([round(hp[k], 2) for k in (1, 2, 3, 4)], [164.5, 180.5, 148.5, 80.0])
            # sceneUserAttr.heroData(10) carries the same boosted values.
            sa = proto.as_dict(player_data.build_scene_user_attr(p))
            sh14 = next(
                proto.as_dict(x) for x in sa.get(10, []) if proto.first_varint(proto.as_dict(x), 1) == 14
            )
            self.assertEqual(proto.first_varint(sh14, 10), 12000)
            # Arm-type attack/defense percentages by soldier type.
            self.assertEqual(player_data.arm_type_of_soldier(101001003), 1)
            self.assertEqual(player_data.arm_type_of_soldier(102001001), 2)
            self.assertEqual(player_data.arm_type_of_soldier(103001001), 3)
            self.assertEqual(player_data.arm_type_of_soldier(104001001), 4)
            self.assertEqual(player_data.castle_tech_arm_mods(p, 101001003), (0.03, 0.015))
            self.assertEqual(player_data.castle_tech_arm_mods(p, 102001001), (0.0, 0.0))  # 枪兵未研究
            # Battle engine injection: attacker heroes/army carry the bonuses.
            import sim_battle

            atk = sim_battle.build_attacker(p)
            self.assertAlmostEqual(atk.heroes[0].force, 164.5, places=2)
            self.assertAlmostEqual(atk.heroes[0].strategy, 148.5, places=2)
            self.assertAlmostEqual(atk.heroes[0].defense, 180.5, places=2)
            self.assertAlmostEqual(atk.extra_damage_up, 0.03, places=6)
            self.assertAlmostEqual(atk.extra_damage_down, 0.015, places=6)
            # Same seed with/without tech: more damage dealt, no more damage taken.
            base_report = sim_battle.run_sample_battle(seed=20261227).to_dict()
            tech_report = sim_battle.run_sample_battle(
                seed=20261227, castle_tech={101: 2, 201: 1, 202: 1, 203: 1, 503: 1, 401: 2, 701: 1}
            ).to_dict()
            self.assertGreater(tech_report["attacker"]["total_damage"], base_report["attacker"]["total_damage"])
            self.assertLessEqual(tech_report["defender"]["total_damage"], base_report["defender"]["total_damage"])
            self.assertLessEqual(tech_report["attacker"]["losses"], base_report["attacker"]["losses"])
            # Disabling the effect restores the baseline exactly.
            p.castle_tech = {}
            self.assertEqual(player_data.hero_property_values(p.heroes[0], p), base)
            self.assertEqual(sim_battle.build_attacker(p).extra_damage_up, 0.0)

    def test_task_reward_advances_chapter(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            player = state.player
            # Sandbox default: chapter 1 first task is Completed + CanReward.
            self.assertEqual(player.chapter_id, 1)
            self.assertEqual(player.main_task_id, 110010)
            self.assertEqual(player.task_status["110010"], 3)
            self.assertEqual(player.task_reward_status["110010"], 1)
            before_silver = int(player.coins["15"])
            player.resources["1"]["stock"] = 1_000_000.0  # headroom below cap
            before_wood = float(player.resources["1"]["stock"])
            replies = game_logic.handle_message(state, make_frame(204, 2, proto.vint(1, 110010)))
            self.assertEqual([r.msg_type for r in replies], [205, 552])
            body = proto.as_dict(replies[0].body)
            self.assertEqual(proto.first_varint(body, 1), 110010)
            self.assertEqual(int(player.coins["15"]), before_silver + 1000)
            self.assertEqual(int(player.resources["1"]["stock"]), int(before_wood) + 5000)
            # Chapter advanced to 2; the new main task is claimable.
            self.assertEqual(player.chapter_id, 2)
            self.assertEqual(player.main_task_id, 210010)
            self.assertEqual(player.task_status["210010"], 3)
            self.assertEqual(player.task_reward_status["210010"], 1)
            self.assertIn("210010", player.task_status)
            # A second claim of the already-rewarded task is rejected.
            replies = game_logic.handle_message(state, make_frame(204, 3, proto.vint(1, 110010)))
            self.assertEqual(replies[0].msg_type, 205)
            self.assertEqual(replies[0].error_code, 1)
            # Claiming the new chapter's task advances to chapter 3.
            replies = game_logic.handle_message(state, make_frame(204, 4, proto.vint(1, 210010)))
            self.assertEqual(replies[0].error_code, 0)
            self.assertEqual(player.chapter_id, 3)
            self.assertEqual(player.main_task_id, 310010)

    def test_city_actions_tax_peasant_age_exchange(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            player = state.player
            # GetTaxBonus -> 1305 with four doubles.
            replies = game_logic.handle_message(state, make_frame(1304, 2, b""))
            self.assertEqual(replies[0].msg_type, 1305)
            bonus = proto.as_dict(replies[0].body)
            self.assertEqual(sorted(bonus.keys()), [1, 2, 3, 4])
            # TaxCopper(isFree=true) -> 1224 + RootAttrNtf, copper granted as
            # RT_Copper resource #7 (4h x 1200/h x (1+100%)).
            copper0 = int(float(player.resources["7"]["stock"]))
            expected = player_data.tax_copper_amount(player)
            replies = game_logic.handle_message(state, make_frame(1223, 3, proto.boolean(1, True)))
            self.assertEqual([r.msg_type for r in replies], [1224, 552])
            self.assertEqual(int(float(player.resources["7"]["stock"])), copper0 + expected)
            self.assertEqual(expected, 8)
            self.assertEqual(player.free_tax_today, 1)
            self.assertEqual(player.total_tax_cnt, 1)
            # Paid tax deducts 30 silver and grants copper again.
            silver0 = int(player.coins["15"])
            replies = game_logic.handle_message(state, make_frame(1223, 31, proto.boolean(1, False)))
            self.assertEqual([r.msg_type for r in replies], [1224, 552])
            self.assertEqual(int(player.coins["15"]), silver0 - 30)
            self.assertEqual(player.paid_tax_today, 1)
            ua_tax = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1))
            ua_tax = proto.as_dict(proto.first_bytes(ua_tax, 1))
            tax = proto.as_dict(proto.first_bytes(ua_tax, 72))
            self.assertEqual(proto.first_varint(tax, 2), 1)
            # Paid tax is limited to 3/day (client 征收(0/3)).
            for _ in range(2):
                game_logic.handle_message(state, make_frame(1223, 32, proto.boolean(1, False)))
            self.assertEqual(player.paid_tax_today, 3)
            replies = game_logic.handle_message(state, make_frame(1223, 33, proto.boolean(1, False)))
            self.assertEqual(replies[0].error_code, 1)
            self.assertEqual(player.paid_tax_today, 3)
            # TrainingPeasant(5) -> 449 + RootAttrNtf; timed event, food -50,
            # peasants are added when the countdown finishes.
            food0 = float(player.resources["2"]["stock"])
            replies = game_logic.handle_message(state, make_frame(448, 4, proto.vint(1, 5)))
            self.assertEqual([r.msg_type for r in replies], [449, 552])
            self.assertEqual(float(player.resources["2"]["stock"]), food0 - 50)
            self.assertEqual(player.peasant_bonus, 0)
            self.assertEqual(len(player.peasant_train_queue), 1)
            started = player.peasant_train_queue[0]["start_ms"]
            # In-progress RootAttrNtf carries cityEventPeasantTraining (field 6).
            ua = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1))
            ua = proto.as_dict(proto.first_bytes(ua, 1))
            queue_info = proto.as_dict(proto.first_bytes(ua, 28))
            event = proto.as_dict(proto.first_bytes(queue_info, 6))
            self.assertEqual(proto.first_varint(event, 3), 5)
            # Before the countdown ends nothing is added yet.
            self.assertEqual(player_data.advance_peasant_training(player, started + 1000), [])
            # Once enough time passed, 5 peasants are added.
            done = player_data.advance_peasant_training(player, started + int(5 * 2.85 * 1000) + 100)
            self.assertEqual(len(done), 1)
            self.assertEqual(player.peasant_bonus, 5)
            self.assertEqual(player.peasant_train_queue, [])
            ntf = proto.as_dict(player_data.build_root_attr_ntf(player))
            root_attr = proto.as_dict(proto.first_bytes(ntf, 1))
            ua_after = proto.as_dict(proto.first_bytes(root_attr, 1))
            city = proto.as_dict(proto.first_bytes(ua_after, 5))
            peasant = proto.as_dict(proto.first_bytes(city, 3))
            self.assertEqual(proto.first_varint(peasant, 1), 25)
            # CityAgeLevelUp -> age 2 -> 3.
            wood_before_age = float(player.resources["1"]["stock"])
            stone_before_age = float(player.resources["3"]["stock"])
            replies = game_logic.handle_message(state, make_frame(443, 5, b""))
            self.assertEqual([r.msg_type for r in replies], [444, 552])
            self.assertEqual(player.civil_age, 3)
            self.assertEqual(float(player.resources["1"]["stock"]), wood_before_age - 600000)
            self.assertEqual(float(player.resources["3"]["stock"]), stone_before_age - 600000)
            # Next age needs town center Lv15 + 2.6M each: rejected, age unchanged.
            replies = game_logic.handle_message(state, make_frame(443, 51, b""))
            self.assertEqual(replies[0].error_code, 1)
            self.assertEqual(player.civil_age, 3)
            # ResourceExchange wood(1) -> stone(3) 1000.
            wood0 = float(player.resources["1"]["stock"])
            stone0 = float(player.resources["3"]["stock"])
            body = proto.vint(1, 1) + proto.vint(2, 3) + proto.vint(3, 1000)
            replies = game_logic.handle_message(state, make_frame(1229, 6, body))
            self.assertEqual([r.msg_type for r in replies], [1230, 552])
            self.assertEqual(float(player.resources["1"]["stock"]), wood0 - 1000)
            self.assertEqual(float(player.resources["3"]["stock"]), stone0 + 1000)
            self.assertEqual(player.trade_used_today, 1000)
            # cityInfo.failDailyTradeMargin (field 6) reflects today's usage.
            ua_ex = proto.as_dict(proto.first_bytes(proto.as_dict(replies[1].body), 1))
            ua_ex = proto.as_dict(proto.first_bytes(ua_ex, 1))
            city_ex = proto.as_dict(proto.first_bytes(ua_ex, 5))
            self.assertEqual(proto.first_varint(city_ex, 6), 1000)
            # Daily reset clears today's counters.
            player.daily_reset_date = "2000-01-01"
            self.assertTrue(player_data.ensure_daily_reset(player, int(time.time() * 1000) + 86_400_000))
            self.assertEqual((player.free_tax_today, player.paid_tax_today, player.trade_used_today), (0, 0, 0))

    def test_ready_queue_appointment_and_cancel(self):
        import tempfile
        import time

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player
            # Fill both busy slots: TC(1) and 磨坊(4).
            r1 = game_logic.handle_message(state, make_frame(141, 2, proto.vint(1, 1)))
            r2 = game_logic.handle_message(state, make_frame(141, 3, proto.vint(1, 4)))
            self.assertEqual((r1[0].error_code, r2[0].error_code), (0, 0))
            self.assertEqual(sorted(e["queue_id"] for e in p.build_queue), [1, 2])
            # Third request while queue full -> appointment ready queue (same 141 message).
            wood_before = int(p.resources["1"]["stock"])
            r3 = game_logic.handle_message(state, make_frame(141, 4, proto.vint(1, 3)))
            self.assertEqual(r3[0].error_code, 0, r3[0].note)
            self.assertIn("ready=", r3[0].note)
            self.assertEqual(len(p.ready_queue), 1)
            entry = p.ready_queue[0]
            self.assertEqual(entry["building_id"], 3)   # 民居 Lv10 -> 11
            self.assertEqual(entry["target_level"], 11)
            self.assertEqual(entry["cost"], {"1": 110000, "3": 36000, "4": 36000})
            # Resources are paid at appointment time.
            self.assertEqual(int(p.resources["1"]["stock"]), wood_before - 110000)
            # RootAttrNtf.cityQueueInfo.cityEventBuildingReady(26): id + commonData + updateTime.
            ua = proto.as_dict(player_data.build_user_attr(p))
            qi = proto.as_dict(proto.first_bytes(ua, 28))
            # Five CQT_BuildingReady(72) queue slots give the client a
            # maxReadyQueueNumber of 5.  The occupied slot is Busy with the
            # building id (GetReadyBusyBuildQueueInfo lists it); the rest Idle.
            slots = [proto.as_dict(x) for x in qi.get(1, [])]
            ready_slots = [s for s in slots if proto.first_varint(s, 2) == 72]
            self.assertEqual(len(ready_slots), 5)
            busy_ready = [s for s in ready_slots if proto.first_varint(s, 3) == 1]
            idle_ready = [s for s in ready_slots if proto.first_varint(s, 3) == 0]
            self.assertEqual((len(busy_ready), len(idle_ready)), (1, 4))
            self.assertEqual(proto.first_varint(busy_ready[0], 1), entry["id"])
            self.assertEqual(proto.first_varint(busy_ready[0], 4), 3)
            ready_evs = [proto.as_dict(x) for x in qi.get(26, [])]
            self.assertEqual(len(ready_evs), 1)
            self.assertEqual(proto.first_varint(ready_evs[0], 1), entry["id"])
            common = proto.as_dict(proto.first_bytes(ready_evs[0], 2))
            self.assertEqual(proto.first_varint(common, 4), entry["id"])       # queueID
            self.assertEqual(proto.first_varint(common, 5), 3)               # buildingID
            self.assertEqual(proto.first_varint(common, 1), entry["start_ms"])
            self.assertEqual(proto.first_varint(common, 3), entry["end_ms"])
            self.assertGreater(entry["end_ms"], entry["update_time_ms"])
            self.assertEqual(proto.first_varint(ready_evs[0], 3), entry["update_time_ms"])
            # The client may ask CityEventFinish(145) for a waiting ready slot; the
            # server acks idempotently (no QUEUE_NOT_FOUND popup) and keeps it queued.
            rfin = game_logic.handle_message(state, make_frame(145, 41, proto.vint(1, entry["id"])))
            self.assertEqual((rfin[0].msg_type, rfin[0].error_code), (146, 0))
            self.assertIn("ready-queued", rfin[0].note)
            self.assertEqual(len(p.ready_queue), 1)
            # Ready queue limit = 5 (appointment for 204, 205, 206, 207 => total 5).
            for bid in (5, 6, 7, 8):
                rr = game_logic.handle_message(state, make_frame(141, 5, proto.vint(1, bid)))
                self.assertEqual(rr[0].error_code, 0, rr[0].note)
            self.assertEqual(len(p.ready_queue), 5)
            over = game_logic.handle_message(state, make_frame(141, 6, proto.vint(1, 9)))
            self.assertEqual(over[0].error_code, 1)
            self.assertEqual(over[0].note, "READY_QUEUE_FULL")
            # Cancel a ready entry via 929 -> removed and refunded.
            last = p.ready_queue[-1]
            cancel_id = last["id"]
            wood_before = int(p.resources["1"]["stock"])
            rc = game_logic.handle_message(state, make_frame(929, 7, proto.vint(1, cancel_id)))
            self.assertEqual((rc[0].msg_type, rc[0].error_code), (930, 0))
            self.assertEqual(len(p.ready_queue), 4)
            self.assertEqual(int(p.resources["1"]["stock"]), wood_before + int(last["cost"].get("1", 0)))
            # Complete both busy queues -> first two ready entries auto-promote into the freed slots.
            now = int(time.time() * 1000)
            for e in p.build_queue:
                e["end_ms"] = now - 1
            done = player_data.finish_due_queues(p, now)
            self.assertEqual(len(done), 2)
            self.assertEqual(len(p.build_queue), 2)
            self.assertEqual(sorted(e["queue_id"] for e in p.build_queue), [1, 2])
            self.assertEqual(len(p.ready_queue), 2)
            self.assertTrue(all(int(e["end_ms"]) > now for e in p.build_queue))
            busy_bids = {e["building_id"] for e in p.build_queue}
            self.assertEqual(busy_bids, {3, 5})   # 民居 + 伐木场 promoted in order
            # Finish the promoted upgrades -> both buildings reach Lv11.
            for e in p.build_queue:
                e["end_ms"] = now - 1
            self.assertEqual(len(player_data.finish_due_queues(p, now)), 2)
            for bid in busy_bids:
                self.assertEqual(next(b for b in p.buildings if b["id"] == bid)["level"], 11)

    def test_corrupt_save_is_backed_up_before_fresh_player(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            path = Path(tmp) / "players" / "player-42.json"
            # An unknown field makes Player(**data) fail (a bad manual edit).
            original = '{"uid": 42, "openid": "x", "prosperity": 106250}'
            path.write_text(original, encoding="utf-8")
            p = store.get_or_create(42, "x")
            self.assertEqual((p.uid, p.castle_level), (42, 10))
            backups = sorted((Path(tmp) / "players").glob("player-42.corrupt-*.json"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), original)
            # The new save is valid and reloads cleanly.
            self.assertEqual(store.reload(42).uid, 42)

    def test_season_card_package_entry_and_selection(self):
        """赛季卡包（问鼎/割据/群雄）入口 + 选池 + 真实扣费 + 10 连 featured 保底。

        覆盖：heroRecruit.recruitSeason(31) / extroInfo(26) 全池覆盖 /
        1288 field5 seasonCardInfo + field7 packageWaitSelect + field8 packageInfo /
        SelectRecruitPackagePool 2644→2645 / 492 单抽 398 与 10 连 4000 帝国币 /
        10 连 featured 保底。
        """
        import os as _os
        import tempfile

        # 自选卡包选池流程（field7/8、recruitPackageInfo、2644/2645）需显式开启；
        # 默认关闭以避免赛季卡包页出现重复条目（见 Round 45 修复）。
        _prev_env = _os.environ.get("CFDG_SEASON_PACKAGE_SELECT")
        _os.environ["CFDG_SEASON_PACKAGE_SELECT"] = "1"
        self.addCleanup(lambda: _os.environ.pop("CFDG_SEASON_PACKAGE_SELECT", None) if _prev_env is None else _os.environ.__setitem__("CFDG_SEASON_PACKAGE_SELECT", _prev_env))

        def unpack(raw: bytes) -> list[int]:
            out: list[int] = []
            pos = 0
            while pos < len(raw):
                v, pos = proto.read_varint(raw, pos)
                out.append(int(v))
            return out

        def season_of(p) -> dict:
            ua = proto.as_dict(player_data.build_user_attr(p))
            hero = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            rec = proto.as_dict(proto.first_bytes(hero, 2) or b"")
            return proto.as_dict(proto.first_bytes(rec, 31) or b"")

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            game_logic.handle_message(state, make_frame(108, 1, login))
            p = state.player

            # recruitSeason(31)：未选池时 poolId=0、packageId=10201、selectPools 三池可选；
            # 时间戳为毫秒；freeTimes/totalCount 初始 5/20。
            season = season_of(p)
            self.assertEqual(proto.first_varint(season, 1), 0)
            self.assertEqual(proto.first_varint(season, 8), 10201)
            self.assertEqual(proto.first_varint(season, 4), 8)  # seasonProcess
            self.assertEqual(proto.first_varint(season, 3), 5)  # freeTimes
            self.assertEqual(proto.first_varint(season, 7), 20)  # totalCount
            self.assertEqual(proto.first_varint(season, 5) % 1000, 0)  # ms 时间戳
            self.assertEqual(unpack(proto.first_bytes(season, 9) or b""), [201, 202, 203])

            # extroInfo(26) 覆盖所有可见池，避免结果弹窗 RefreshWishInfo nil extroInfo
            ua = proto.as_dict(player_data.build_user_attr(p))
            hero = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            rec = proto.as_dict(proto.first_bytes(hero, 2) or b"")
            extro_pids = {proto.first_varint(proto.as_dict(x), 1) for x in rec.get(26, [])}
            self.assertTrue({201, 202, 203, 600}.issubset(extro_pids), extro_pids)

            # 1288：seasonCardInfo（type=1/2/4）、待选池卡包、每包可选卡池
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            f = proto.as_dict(next(x for x in r if x.msg_type == 1288).body)
            # Round 64：field5 是 singular SeasonCardInfo，只承载 on_shelf=201；
            # 202/203 由 field1 承载 → 合计 3 条赛季条目，不再重复。
            card = proto.as_dict(proto.first_bytes(f, 5) or b"")
            self.assertEqual(
                (
                    proto.first_varint(card, 1),
                    proto.first_varint(card, 2),
                    proto.first_varint(card, 4),
                ),
                (201, 1, 10201),
            )
            self.assertEqual(unpack(proto.first_bytes(card, 5) or b""), [201])
            f1_ids = {proto.first_varint(proto.as_dict(x), 1) for x in f.get(1, [])}
            self.assertNotIn(201, f1_ids)
            self.assertTrue({202, 203}.issubset(f1_ids))
            waits = [proto.as_dict(x) for x in f.get(7, [])]
            self.assertEqual([proto.first_varint(w, 1) for w in waits], [10201, 10202, 10203])
            infos = [proto.as_dict(x) for x in f.get(8, [])]
            self.assertEqual([proto.first_varint(i, 1) for i in infos], [10201, 10202, 10203])
            self.assertEqual(
                [proto.first_varint(proto.as_dict(proto.first_bytes(i, 2) or b""), 1) for i in infos],
                [201, 202, 203],
            )

            # 2644 SelectRecruitPackagePool {packageId:10201, poolId:[201]} → 2645 + RootAttrNtf
            r = game_logic.handle_message(
                state,
                make_frame(2644, 3, proto.vint(1, 10201) + proto.packed_varints(2, [201])),
            )
            self.assertEqual([x.msg_type for x in r], [2645, 552])
            self.assertEqual(unpack(proto.first_bytes(proto.as_dict(r[0].body), 1) or b""), [201])
            season = season_of(p)
            # Round 48 去重：下发给客户端的 poolId 恒为 0（选中态也不额外插入重复条目），
            # 已选卡池只保存在服务端 state。
            self.assertEqual(proto.first_varint(season, 1), 0)
            self.assertEqual(proto.first_varint(season, 8), 10201)
            self.assertEqual(p.hero_recruit["season"]["poolId"], 201)  # 服务器已记录所选池
            self.assertEqual(p.hero_recruit["season"]["selected"], True)
            # 选池后 1288 不再有待选卡包
            f2 = proto.as_dict(
                next(
                    x
                    for x in game_logic.handle_message(state, make_frame(1287, 4, b""))
                    if x.msg_type == 1288
                ).body
            )
            self.assertNotIn(7, f2)
            # 非法卡池被拒绝（2645 错误码，不改变状态）
            bad = game_logic.handle_message(
                state,
                make_frame(2644, 5, proto.vint(1, 10201) + proto.packed_varints(2, [202])),
            )
            self.assertEqual(bad[0].msg_type, 2645)
            self.assertEqual(bad[0].error_code, 1)

            # 单抽非免费：真实扣 398 帝国币（问鼎卡池 201）
            silver_before = int(p.coins["15"])
            r = game_logic.handle_message(
                state,
                make_frame(492, 6, proto.vint(1, 201) + proto.vint(2, 1) + proto.vint(7, 0) + proto.vint(8, 1)),
            )
            self.assertEqual([x.msg_type for x in r], [493, 552])
            self.assertEqual(int(p.coins["15"]), silver_before - 398)

            # 10 连：真实扣 4000（五连 2000×2）、获得 200 技能点、featured 保底
            featured = hero_recruit._featured_hero(201)
            self.assertEqual(featured, 19)
            before_silver = int(p.coins["15"])
            before_sp = int(p.skill_points)
            before_sacred = player_data.item_count(p, 19000 + featured)
            before_owned = {int(h["id"]) for h in p.heroes}
            r = game_logic.handle_message(
                state,
                make_frame(492, 7, proto.vint(1, 201) + proto.vint(2, 3) + proto.vint(7, 0) + proto.vint(8, 1)),
            )
            self.assertEqual([x.msg_type for x in r], [493, 552])
            self.assertEqual(int(p.coins["15"]), before_silver - 4000)
            self.assertEqual(int(p.skill_points), before_sp + 200)
            # 10 连 featured 保底：检查 493 回包内的抽卡道具（未拥有→1000+heroId 英雄卡；
            # 已拥有→19000+heroId 信物）。沙盒不把信物写入背包，故必须从 493 pulls 判断。
            reply493 = proto.as_dict(r[0].body)
            item_ids: set[int] = set()
            for raw_pull in reply493.get(1, []):
                pull_d = proto.as_dict(raw_pull)
                for raw_item in pull_d.get(1, []):
                    item_d = proto.as_dict(raw_item)
                    item_ids.add(proto.first_varint(item_d, 1, 0))
            got_featured = (
                featured in ({int(h["id"]) for h in p.heroes} - before_owned)
                or (1000 + featured) in item_ids
                or (19000 + featured) in item_ids
            )
            self.assertTrue(got_featured, "10 连未触发 featured 保底")
            # 抽后服务端 state 记录当前池 201 与已用次数；下发客户端仍 poolId=0（去重）
            season = season_of(p)
            self.assertEqual(proto.first_varint(season, 1), 0)
            self.assertEqual(p.hero_recruit["season"]["poolId"], 201)
            self.assertEqual(p.hero_recruit["season"]["usedTotal"], 11)
            # totalCount 是总次数上限常量（20），剩余次数由客户端 totalCount-poolTotal 计算
            self.assertEqual(proto.first_varint(season, 7), 20)
            self.assertEqual(proto.first_varint(season, 3), 5)  # 未用免费次数

            # 再选群雄(10203/203)：on_shelf 切到 203 → field5=203，field1 含 201/202
            r = game_logic.handle_message(
                state,
                make_frame(2644, 8, proto.vint(1, 10203) + proto.packed_varints(2, [203])),
            )
            self.assertEqual([x.msg_type for x in r], [2645, 552])
            self.assertEqual(p.hero_recruit["season"]["poolId"], 203)
            f3 = proto.as_dict(
                next(
                    x
                    for x in game_logic.handle_message(state, make_frame(1287, 9, b""))
                    if x.msg_type == 1288
                ).body
            )
            card3 = proto.as_dict(proto.first_bytes(f3, 5) or b"")
            self.assertEqual(
                (
                    proto.first_varint(card3, 1),
                    proto.first_varint(card3, 2),
                    proto.first_varint(card3, 4),
                ),
                (203, 4, 10203),
            )
            self.assertEqual(unpack(proto.first_bytes(card3, 5) or b""), [203])
            f1_ids3 = {proto.first_varint(proto.as_dict(x), 1) for x in f3.get(1, [])}
            self.assertNotIn(203, f1_ids3)
            self.assertTrue({201, 202}.issubset(f1_ids3))


class WorldEntityWireTests(unittest.TestCase):
    """World entity pushes aligned with the official 1.28 captures.

    Official WorldEntityNtf(994) full snapshots arrive as a 0x40-tagged
    sub-frame ([u8 tag][u8 head_len][head][body]) with
    compatibleComponentMap (field 51) instead of componentMap (field 50).
    """

    def _player(self):
        return player_data.Player(
            uid=7116277387,
            openid="cfdg_test",
            name="本地领主",
            castle_level=4,
            power=166998,
            civil_age=1,
            civil_type=1,
        )

    def test_tagged_full_entity_frame_roundtrip(self):
        raw = game_protocol.encode_game_frame(
            994, 0, b"\x1a\x00", tag=0x40, server_ts=123456789
        )
        self.assertEqual(raw[0], 0x40)  # official full-entity batch tag
        self.assertLessEqual(raw[1], 64)
        decoded = game_protocol.decode_game_frame(raw)
        self.assertEqual(decoded.tag, 0x40)
        self.assertEqual(decoded.header_type, 994)
        self.assertEqual(decoded.body, b"\x1a\x00")
        # Plain frames keep tag 0 and are byte-compatible with the u16 head_len.
        plain = game_protocol.encode_game_frame(116, 5, b"", client_ts=1700000000000)
        self.assertEqual(plain[0], 0x00)
        self.assertEqual(game_protocol.decode_game_frame(plain).header_type, 116)

    def test_world_entities_use_compatible_component_map(self):
        import world

        p = self._player()
        entities = world.build_world_entities(p)
        self.assertGreaterEqual(len(entities), 1)
        body = world.build_world_entity_ntf(p, entities)
        fields = proto.as_dict(body)
        self.assertEqual(proto.first_varint(fields, 11), 1)  # viewLayer
        full = fields[3]
        self.assertIsInstance(full, list)
        self.assertEqual(len(full), len(entities))
        city = proto.as_dict(full[0])
        self.assertEqual(proto.first_varint(city, 1), world.player_city_entity_id(p))
        self.assertEqual(proto.first_varint(city, 2), world.WET_PLAYER_CITY)
        self.assertNotIn(50, city)  # componentMap is the RootAttr convention only
        compat = proto.as_dict(proto.first_bytes(city, 51))
        self.assertIn(1, compat)  # city component keyed by EntityComponentType
        position = proto.as_dict(proto.first_bytes(compat, 206))
        world_pos = proto.as_dict(proto.first_bytes(position, 3))
        self.assertEqual(proto.first_varint(world_pos, 1), 1141)  # zoneId
        self.assertEqual(proto.first_varint(world_pos, 2), 1)  # sceneId
        self.assertEqual(proto.first_varint(world_pos, 3), world.PLAYER_CITY_X)
        self.assertEqual(proto.first_varint(world_pos, 4), world.PLAYER_CITY_Y)
        # Remaining snapshots: WET_Monster (monster+position) or WET_Resource
        # (resourceLand+wall+position, id=cellX*10000+cellY like official).
        types = set()
        for raw_entity in full[1:]:
            ent = proto.as_dict(raw_entity)
            et = proto.first_varint(ent, 2)
            types.add(et)
            mcompat = proto.as_dict(proto.first_bytes(ent, 51))
            self.assertIn(206, mcompat)  # position
            if et == world.WET_MONSTER:
                self.assertIn(3, mcompat)  # monster attrs
            elif et == world.WET_RESOURCE:
                self.assertIn(7, mcompat)  # resourceLand
                self.assertIn(203, mcompat)  # wall
                land = proto.as_dict(proto.first_bytes(mcompat, 7))
                rid = proto.first_varint(land, 1)
                combine = proto.first_varint(land, 7)
                self.assertGreater(rid, 0)
                self.assertGreater(combine, 0)
                pos = proto.as_dict(proto.first_bytes(mcompat, 206))
                self.assertEqual(proto.first_varint(pos, 1), 1)  # entitySize
                wp = proto.as_dict(proto.first_bytes(pos, 3))
                # official convention: id = cellX*10000 + cellY
                self.assertEqual(rid, proto.first_varint(wp, 3) // 200 * 10000 + proto.first_varint(wp, 4) // 200)
            else:
                self.fail(f"unexpected world entity type {et}")
        self.assertIn(world.WET_MONSTER, types)
        self.assertIn(world.WET_RESOURCE, types)

    def test_scene_castle_entity_uses_component_map(self):
        import world

        p = self._player()
        entity = world.build_player_city_entity(p)
        fields = proto.as_dict(entity)
        self.assertEqual(proto.first_varint(fields, 2), world.WET_PLAYER_CITY)
        entries = fields[50]
        self.assertIsInstance(entries, list)
        keys = []
        pos_entry = None
        for raw_entry in entries:
            entry = proto.as_dict(raw_entry)
            key = proto.first_varint(entry, 1)
            keys.append(key)
            if key == 206:
                pos_entry = proto.as_dict(proto.first_bytes(entry, 2))
        self.assertIn(1, keys)  # ECT_Self_PlayerCity
        self.assertIn(206, keys)  # ECT_Common_Position
        union = proto.as_dict(proto.first_bytes(pos_entry, 2))
        position = proto.as_dict(proto.first_bytes(union, 206))
        world_pos = proto.as_dict(proto.first_bytes(position, 3))
        self.assertEqual(proto.first_varint(world_pos, 3), world.PLAYER_CITY_X)
        self.assertEqual(proto.first_varint(world_pos, 4), world.PLAYER_CITY_Y)

    def test_s1004_city_position_is_land(self):
        import world

        # The author's s1004 map grid (2500x2500) marks (1310,1332) as region-10
        # land; world coords are cell*200+100.
        self.assertEqual(world.PLAYER_CITY_X, 1310 * 200 + 100)
        self.assertEqual(world.PLAYER_CITY_Y, 1332 * 200 + 100)
        pos = world.world_position(world.PLAYER_CITY_X, world.PLAYER_CITY_Y)
        pfields = proto.as_dict(pos)
        self.assertEqual(proto.first_varint(pfields, 1), 1141)
        self.assertEqual(proto.first_varint(pfields, 2), 1)
        self.assertEqual(proto.first_varint(pfields, 3), 262100)
        self.assertEqual(proto.first_varint(pfields, 4), 266500)


class RecruitPreviewTests(unittest.TestCase):
    """Round 59（D8b）+ Round 62（D8c）：1337 奖池预览返回真实奖励包 ID 列表。

    D8c：缺 TotalPool 分组的池（600/201/202/203 等）改用各池专属映射
    （featured 英雄 + AdvancedHeroRecruitPool 10 英雄 + 分档技能），不再回退 group 1001。
    """

    def test_pool_preview_1337_returns_reward_packages(self):
        body = hero_recruit.build_pool_preview_s2c(600)
        f = proto.as_dict(body)
        pkgs = [proto.as_dict(x) for x in f.get(2, [])]
        ids600 = [proto.first_varint(x, 1) for x in pkgs]
        # 600 万里江山：featured 芈月(2000052) + Advanced 10 英雄 + 全档 57 技能 = 68
        self.assertEqual(len(ids600), 68)
        self.assertEqual(ids600[0], 2000052)  # 芈月
        self.assertEqual(
            ids600[:11],
            [2000052, 2000001, 2000002, 2000003, 2000005, 2000006,
             2000007, 2000008, 2000009, 2000015, 2000017],
        )
        self.assertEqual(
            [proto.first_varint(x, 2) for x in pkgs][:3], [1, 2, 3]
        )
        # pool 2(传奇现世) 使用 total pool 1002：2 个奖励包
        ids2 = [
            proto.first_varint(proto.as_dict(x), 1)
            for x in proto.as_dict(hero_recruit.build_pool_preview_s2c(2)).get(2, [])
        ]
        self.assertEqual(ids2, [2000006, 2000002])
        # 赛季卡包 201/202/203：featured 大流士/李舜臣/亚瑟王 + 分档技能（68/62/56）
        expected = {201: (2000019, 68), 202: (2000020, 62), 203: (2000021, 56)}
        got = {}
        for pid, (first_reward, n) in expected.items():
            ps = proto.as_dict(hero_recruit.build_pool_preview_s2c(pid)).get(2, [])
            self.assertEqual(len(ps), n, pid)
            ids = [proto.first_varint(proto.as_dict(x), 1) for x in ps]
            self.assertEqual(ids[0], first_reward, pid)
            got[pid] = set(ids)
        # 600 与 203 预览内容不再相同（旧实现都回退 group 1001）
        self.assertNotEqual(set(ids600), got[203])
        self.assertNotEqual(got[201], got[202])
        self.assertNotEqual(got[202], got[203])


class RecruitPoolPreviewContentTests(unittest.TestCase):
    """Round 62（D8c）：缺组池预览内容专属且与抽取结果一致。

    覆盖 600（万里江山）/201（问鼎）/202（割据）/203（群雄）：
    - 预览首项/英雄集合含各池 featured 英雄（芈月/大流士/李舜臣/亚瑟王）；
    - 不同池英雄/技能列表不同（赛季包技能按档位分层）；
    - `_draw_one` 与 5 连/10 连整包结算得到的所有英雄/技能都落在该池预览列表内。
    """

    POOLS = (600, 201, 202, 203)

    def test_previews_are_distinct_and_include_featured_hero(self):
        ids = {pid: hero_recruit.pool_preview_reward_ids(pid) for pid in self.POOLS}
        for pid, hero in ((600, 52), (201, 19), (202, 20), (203, 21)):
            self.assertEqual(ids[pid][0], 2000000 + hero)
            heroes = [rid - 2000000 for rid in ids[pid] if 2000000 <= rid < 2020000]
            self.assertIn(hero, heroes)
        self.assertNotEqual(set(ids[600]), set(ids[201]))
        self.assertNotEqual(set(ids[202]), set(ids[203]))
        # 技能分层：600/201 全档 57；202 五/四/三档 51；203 五/四档 45
        skills = {
            pid: [rid for rid in ids[pid] if rid >= 2020000] for pid in self.POOLS
        }
        self.assertEqual(
            {pid: len(skills[pid]) for pid in self.POOLS},
            {600: 57, 201: 57, 202: 51, 203: 45},
        )
        self.assertNotEqual(set(skills[202]), set(skills[203]))

    def test_draws_stay_within_preview(self):
        import random

        def fresh():
            return player_data.Player(
                uid=7116277387,
                openid="cfdg_x",
                name="本地领主",
                castle_level=4,
                power=166998,
                civil_age=1,
                civil_type=1,
            )

        def reward_of(iid: int) -> int:
            if 1000 <= iid < 2000:  # 英雄卡
                return 2000000 + (iid - 1000)
            if 19000 <= iid < 20000:  # 英雄信物
                return 2000000 + (iid - 19000)
            if 20000 <= iid < 21000:  # 技能道具（奖励包 2020nnn 发放 2000n）
                return 2020000 + (iid - 20000)
            return 0

        for pid in self.POOLS:
            preview = set(hero_recruit.pool_preview_reward_ids(pid))
            q = fresh()
            rng = random.Random(1000 + pid)
            for _ in range(300):
                for iid, _n in hero_recruit._draw_one(q, pid, rng):
                    rid = reward_of(int(iid))
                    self.assertIn(rid, preview, f"pool {pid} 抽到 {iid} (rid {rid}) 不在预览")
            for recruit_type in (2, 3):  # 5 连 / 10 连（含保底）
                q2 = fresh()
                info = hero_recruit.recruit_hero(
                    q2, {1: [pid], 2: [recruit_type], 7: [0], 8: [1]}
                )
                for pull in info["pulls"]:
                    for iid, _n in pull:
                        rid = reward_of(int(iid))
                        self.assertIn(
                            rid, preview, f"pool {pid} 保底抽到 {iid} 不在预览"
                        )


class MilestoneNtfTests(unittest.TestCase):
    """Round 57（D8 根因）：官方登录 682 首条 MilestoneNtf 逐字节复刻并下发。"""

    def test_milestone_ntf_official_bytes_and_login_push(self):
        import hashlib
        import tempfile

        body = player_data.build_milestone_ntf()
        # 官方 682 gbody 前 556 字节 = MilestoneNtf（sha256 逐字节一致）
        self.assertEqual(len(body), 556)
        self.assertEqual(
            hashlib.sha256(body).hexdigest(),
            "3971ac8c0283af0bf27355d2f1449b45b133b5d2f31024d82251bc2c91d826d6",
        )
        f = proto.as_dict(body)
        self.assertEqual(proto.first_varint(f, 1), 14)
        timeline = [proto.as_dict(x) for x in f.get(2, [])]
        self.assertEqual(len(timeline), 16)
        self.assertEqual(
            [
                (
                    proto.first_varint(x, 1),
                    proto.first_varint(x, 2),
                    proto.first_varint(x, 3),
                )
                for x in timeline
            ],
            list(player_data.MILESTONE_NTF_TIMELINE),
        )
        self.assertEqual(proto.first_varint(f, 3), 1)
        levels = [
            (proto.first_varint(proto.as_dict(x), 1), proto.first_varint(proto.as_dict(x), 2))
            for x in f.get(4, [])
        ]
        self.assertEqual(len(levels), 44)
        self.assertEqual(levels[0], (1, 1))
        self.assertIn((14, 20), levels)

        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            login = proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)
            replies = game_logic.handle_message(state, make_frame(108, 1, login))
            types = [r.msg_type for r in replies]
            self.assertIn(682, types)
            self.assertLess(types.index(552), types.index(682))
            self.assertLess(types.index(682), types.index(109))
            self.assertEqual(replies[types.index(682)].body, body)

            # 打开招募页(1287)也先补发 682 再回 1288（实测仅登录下发会被清掉/丢失）
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            self.assertEqual([x.msg_type for x in r], [682, 1288])
            self.assertEqual(r[0].body, body)

class WishRecruitRound144Tests(unittest.TestCase):
    """Round 144（D10）：心愿招募接入——官方 26 池配置、2199 选心愿、492 心愿抽卡/保底、
    2205 领档位奖励、552 wishControl/wishPoolRewardIdSet、存档/重登保持。"""

    WISH_IDS = (
        319, 322, 326, 330, 334, 345, 351, 361, 367, 368, 373, 376, 377,
        385, 428, 433, 439, 451, 456, 463, 478, 481, 494, 534, 539, 549,
    )

    def _login(self, tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        p = state.player
        p.items["99103"] = 100
        return store, state, p

    @staticmethod
    def _extro_and_hr(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
        hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
        ex = {
            proto.first_varint(proto.as_dict(x), 1): proto.as_dict(x)
            for x in hr.get(26, [])
        }
        return hr, ex

    @staticmethod
    def _unpack(raw):
        out = []
        pos = 0
        while pos < len(raw):
            v, pos = proto.read_varint(raw, pos)
            out.append(v)
        return out

    @classmethod
    def _wish_info(cls, p, pid=319):
        hr, ex = cls._extro_and_hr(p)
        wc = proto.as_dict(proto.first_bytes(ex[pid], 12) or b"")
        slots = [proto.as_dict(x) for x in wc.get(2, [])]
        ar = []
        for raw in wc.get(3, []):
            if isinstance(raw, (bytes, bytearray)):
                ar.extend(cls._unpack(bytes(raw)))
            else:
                ar.append(int(raw))
        wset = []
        for raw in hr.get(43, []):
            if isinstance(raw, (bytes, bytearray)):
                wset.extend(cls._unpack(bytes(raw)))
            else:
                wset.append(int(raw))
        return hr, ex, wc, slots, ar, wset

    @staticmethod
    def _pulls(reply):
        out = []
        for raw in proto.as_dict(reply.body).get(1, []):
            ia = proto.as_dict(raw)
            out.append(
                [
                    (
                        proto.first_varint(proto.as_dict(it), 1),
                        proto.first_varint(proto.as_dict(it), 2),
                    )
                    for it in ia.get(1, [])
                ]
            )
        return out

    @staticmethod
    def _items_2206(reply):
        f = proto.as_dict(reply.body)
        ia = proto.as_dict(proto.first_bytes(f, 1) or b"")
        return [
            (
                proto.first_varint(proto.as_dict(x), 1),
                proto.first_varint(proto.as_dict(x), 2),
            )
            for x in ia.get(1, [])
        ]

    @staticmethod
    def _choose_body(pool, pairs):
        body = proto.vint(1, pool)
        for sid, rid in pairs:
            body += proto.message(2, proto.vint(1, sid) + proto.vint(2, rid))
        return body

    @staticmethod
    def _single(pool):
        return (
            proto.vint(1, pool)
            + proto.vint(2, 1)
            + proto.vint(3, 2)
            + proto.vint(4, 1)
            + proto.vint(7, 0)
            + proto.vint(8, 1)
        )

    @staticmethod
    def _five(pool):
        return (
            proto.vint(1, pool)
            + proto.vint(2, 2)
            + proto.vint(3, 2)
            + proto.vint(4, 1)
            + proto.vint(7, 0)
            + proto.vint(8, 1)
        )

    # ------------------------------------------------------------------ 配置
    def test_wish_pool_config_round144(self):
        """官方 26 个心愿池（319..549）进入服务端池体系：名称/价格/排序/心愿配置/候选/奖励包/1288/552。"""
        self.assertEqual(tuple(wish_recruit.WISH_POOL_IDS), self.WISH_IDS)
        self.assertEqual(tuple(hero_recruit.WISH_POOL_IDS), self.WISH_IDS)
        self.assertEqual(len(self.WISH_IDS), 26)
        # 全部进入 POOL_GROUP / 名称 / 价格 / 展示列表
        for pid in self.WISH_IDS:
            self.assertIn(pid, hero_recruit.POOL_GROUP)
            self.assertIn(pid, hero_recruit.POOL_NAMES)
            self.assertIn(pid, hero_recruit.POOL_COST_CFG)
            self.assertIn(pid, hero_recruit.DISPLAY_POOL_IDS)
        self.assertEqual(len(hero_recruit.POOL_GROUP), 56)
        self.assertEqual(len(hero_recruit.DISPLAY_POOL_IDS), 52)
        # 名称（官方 f12）
        self.assertEqual(hero_recruit.POOL_NAMES[319], "心愿招募")
        self.assertEqual(hero_recruit.POOL_NAMES[322], "周年心愿")
        self.assertEqual(hero_recruit.POOL_NAMES[326], "开拓心愿")
        self.assertEqual(hero_recruit.POOL_NAMES[330], "技能心愿")
        self.assertEqual(hero_recruit.POOL_NAMES[368], "起航心愿")
        self.assertEqual(hero_recruit.POOL_NAMES[376], "起航特选")
        self.assertEqual(hero_recruit.POOL_NAMES[478], "感恩心愿")
        self.assertEqual(hero_recruit.POOL_NAMES[539], "神策心愿")
        self.assertEqual(hero_recruit.POOL_NAMES[549], "新服心愿")
        # 价格（官方 f8：{1:coinId,3:single,4:five} 或 {5:itemId}）
        self.assertEqual(hero_recruit.POOL_COST_CFG[319], {"coin": 15, "single": 198, "five": 928})
        self.assertEqual(hero_recruit.POOL_COST_CFG[368], {"coin": 15, "single": 198, "five": 928})
        self.assertEqual(hero_recruit.POOL_COST_CFG[330], {"coin": 1, "single": 198, "five": 928})
        self.assertEqual(hero_recruit.POOL_COST_CFG[376], {"item": 99103, "single": 1, "five": 5})
        self.assertEqual(hero_recruit.pool_cost(319, 1), 198)
        self.assertEqual(hero_recruit.pool_cost(319, 5), 928)
        self.assertEqual(hero_recruit.pool_cost(376, 5), 5)

        # WishRecruitControlConfig（官方 26 行）
        wc319 = wish_recruit.wish_cfg(319)
        self.assertEqual(wc319["wishId"], 1)
        self.assertEqual(
            [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for s in wc319["slots"]],
            [(1, 160, 10, 1)],
        )
        self.assertEqual(
            [(t["recruitCnt"], t["rewardId"]) for t in wc319["activeRewardInfo"]],
            [(48, 2300222), (88, 2300223), (148, 2300224)],
        )
        wc368 = wish_recruit.wish_cfg(368)
        self.assertEqual(
            [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for s in wc368["slots"]],
            [(1, 100, 80, 1)],
        )
        self.assertEqual(
            [(t["recruitCnt"], t["rewardId"]) for t in wc368["activeRewardInfo"]],
            [(25, 2300222), (50, 2300223), (80, 2300224)],
        )
        wc376 = wish_recruit.wish_cfg(376)
        self.assertEqual(
            [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for s in wc376["slots"]],
            [(1, 90, 88, 1), (2, 180, 88, 1)],
        )
        self.assertEqual(
            [(t["recruitCnt"], t["rewardId"]) for t in wc376["activeRewardInfo"]],
            [(50, 2300311), (100, 2300312), (160, 2300313)],
        )
        wc330 = wish_recruit.wish_cfg(330)
        self.assertEqual(
            [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for s in wc330["slots"]],
            [(1, 60, 32, 2)],
        )
        wc478 = wish_recruit.wish_cfg(478)
        self.assertEqual(
            [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for s in wc478["slots"]],
            [(1, 12, 82, 1), (2, 25, 81, 1)],
        )
        self.assertEqual(
            [(t["recruitCnt"], t["rewardId"]) for t in wc478["activeRewardInfo"]],
            [(5, 2300311), (10, 2300312), (20, 2300313)],
        )
        wc539 = wish_recruit.wish_cfg(539)
        self.assertEqual(
            [(s["slotId"], s["guaranteedCount"], s["wishPoolId"], s["intoLimit"]) for s in wc539["slots"]],
            [(1, 50, 89, 1), (2, 200, 90, 1), (3, 100, 89, 1)],
        )
        wc322 = wish_recruit.wish_cfg(322)
        self.assertEqual(
            [(t["recruitCnt"], t["rewardId"]) for t in wc322["activeRewardInfo"]],
            [(48, 2300222), (88, 2300223), (148, 2300224), (228, 2500285)],
        )

        # WishSelectPoolConfig（官方候选）
        c319 = wish_recruit.candidates_for_pool(319)
        self.assertEqual([c["rewardId"] for c in c319], [2000058, 2000040, 2000048])
        self.assertEqual([c["name"] for c in c319], ["廉颇", "孙尚香", "李广"])
        self.assertEqual([c["kind"] for c in c319], ["hero", "hero", "hero"])
        self.assertEqual([c["targetId"] for c in c319], [58, 40, 48])
        c322 = wish_recruit.candidates_for_pool(322)
        self.assertEqual(len(c322), 24)  # 22（wishPool 13）+ 2（wishPool 12）
        self.assertEqual(
            {c["rewardId"] for c in wish_recruit.candidates_for_slot(322, 2)}, {2000053, 2000052}
        )
        c330 = wish_recruit.candidates_for_pool(330)
        self.assertEqual(len(c330), 9)
        self.assertTrue(all(c["kind"] == "skill" for c in c330))
        self.assertEqual(c330[0]["rewardId"], 2020012)
        self.assertEqual(c330[0]["itemId"], 20012)
        self.assertEqual(c330[0]["name"], "沉默誓言")
        # 全部池的每个 slot 的 wishPoolId 都能在 WishSelectPoolConfig 中找到候选
        for pid in self.WISH_IDS:
            for s in wish_recruit.wish_cfg(pid)["slots"]:
                self.assertTrue(
                    wish_recruit.candidates_for_slot(pid, s["slotId"]),
                    f"pool {pid} slot {s['slotId']} wishPool {s['wishPoolId']} has no candidates",
                )

        # 官方档位奖励包（RewardConfData_15/17）
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300222], [[30092, 1]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300223], [[30092, 3]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300224], [[30092, 5]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300311], [[7003, 100]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300312], [[7003, 100]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300313], [[7003, 200]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300326], [[7003, 100]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300327], [[7003, 100]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2300328], [[7003, 100]])
        self.assertEqual(wish_recruit.REWARD_PACKAGES[2500285], [[42123, 1]])

        # 预览（1338→1337）与 featured 映射
        self.assertEqual(hero_recruit._featured_hero(319), 58)
        self.assertEqual(hero_recruit.pool_preview_reward_ids(368), (2000083, 2000084, 2000089, 2000099, 2000109, 2000095))

        # 1288：26 个心愿池全部出现在 field1；552：extroInfo/recruitLimit 覆盖 56 池（R168 +5 复刻池）
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            f = proto.as_dict(next(x for x in r if x.msg_type == 1288).body)
            shown = [proto.first_varint(proto.as_dict(x), 1) for x in f.get(1, [])]
            self.assertEqual(len(shown), 51)
            for pid in self.WISH_IDS:
                self.assertIn(pid, shown)
            hr, ex, wc, slots, ar, wset = self._wish_info(p, 319)
            self.assertEqual(len(ex), 56)
            self.assertEqual(len(hr.get(25, [])), 56)  # recruitLimit
            self.assertEqual(proto.first_varint(wc, 1, 0), 1)  # wishId=1（WhetherToDisplayWishPool）
            self.assertEqual(len(slots), 1)
            s0 = slots[0]
            self.assertEqual(proto.first_varint(s0, 1, 0), 1)  # slotId
            self.assertEqual(proto.first_varint(s0, 2, 0), 0)  # rewardId 未选
            self.assertEqual(proto.first_varint(s0, 3, 0), 160)  # guaranteed=官方阈值
            self.assertEqual(proto.first_varint(s0, 5, 0), 0)  # beforeGua
            self.assertEqual(proto.first_varint(s0, 6, 0), 0)  # intoCount
            self.assertEqual(proto.first_varint(s0, 7, 0), 0)  # isFinishWish
            self.assertEqual(proto.first_varint(s0, 8, 0), 0)  # finishWishReward
            self.assertEqual(ar, [])
            self.assertEqual(wset, [])
            # 368/376/539 的 wishControl 槽位数与官方 slotCount 对齐
            for pid, n in ((368, 1), (376, 2), (539, 3), (322, 2)):
                _, _, wc2, slots2, _, _ = self._wish_info(p, pid)
                self.assertEqual(proto.first_varint(wc2, 1, 0), 1)
                self.assertEqual(len(slots2), n)
                self.assertEqual(
                    [proto.first_varint(x, 3, 0) for x in slots2],
                    [s["guaranteedCount"] for s in wish_recruit.wish_cfg(pid)["slots"]],
                )
            # 1338→1337 预览：319 的官方候选 rewardId 列表
            rp = game_logic.handle_message(state, make_frame(1338, 3, proto.vint(1, 319)))
            self.assertEqual([x.msg_type for x in rp], [1337])
            pf = proto.as_dict(rp[0].body)
            got = [proto.first_varint(proto.as_dict(x), 1) for x in pf.get(2, [])]
            self.assertEqual(got, [2000058, 2000040, 2000048])

    # ------------------------------------------------------------------ 2199
    def test_choose_recruit_wish_2199(self):
        """2199 选择/切换/校验/多槽位/重登保持；完成或达 intoLimit 后拒绝。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # A) 319 槽 1 选孙尚香 2000040（官方候选）
            r = game_logic.handle_message(state, make_frame(2199, 2, self._choose_body(319, [(1, 2000040)])))
            self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
            st = p.hero_recruit["wishState"]["319"]["slots"]["1"]
            self.assertEqual(st["rewardId"], 2000040)
            self.assertEqual(st["intoCount"], 0)
            self.assertGreater(st["addTimeSec"], 0)
            self.assertEqual(st["beforeGua"], 0)
            self.assertFalse(st["isFinishWish"])
            _, _, wc, slots, ar, wset = self._wish_info(p, 319)
            s0 = slots[0]
            self.assertEqual(proto.first_varint(s0, 2, 0), 2000040)
            self.assertEqual(proto.first_varint(s0, 3, 0), 160)
            self.assertEqual(proto.first_varint(s0, 4, 0), st["addTimeSec"])
            self.assertEqual(ar, [])
            # 存档落盘
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(
                saved["hero_recruit"]["wishState"]["319"]["slots"]["1"]["rewardId"], 2000040
            )
            # B) 未获得前可随时切换（保留已累计积分，自建语义）
            p.hero_recruit["wishState"]["319"]["slots"]["1"]["beforeGua"] = 7
            r = game_logic.handle_message(state, make_frame(2199, 3, self._choose_body(319, [(1, 2000058)])))
            self.assertEqual([x.msg_type for x in r], [2200, 552])
            st = p.hero_recruit["wishState"]["319"]["slots"]["1"]
            self.assertEqual(st["rewardId"], 2000058)
            self.assertEqual(st["beforeGua"], 7)
            # C) 非法：池/槽位/候选/空/重复，均 2200 拒绝且不改状态
            cases = [
                ("WISH_POOL_INVALID", self._choose_body(600, [(1, 2000040)])),
                ("WISH_SLOT_INVALID", self._choose_body(319, [(2, 2000040)])),
                ("WISH_REWARD_INVALID", self._choose_body(319, [(1, 2000018)])),  # 曹操不在 319 候选
                ("WISH_REWARD_INVALID", self._choose_body(319, [(1, 2020072)])),  # 技能不在 319 候选
                ("WISH_SLOTS_EMPTY", proto.vint(1, 319)),
                (
                    "WISH_SLOT_DUPLICATE",
                    proto.vint(1, 319)
                    + proto.message(2, proto.vint(1, 1) + proto.vint(2, 2000040))
                    + proto.message(2, proto.vint(1, 1) + proto.vint(2, 2000058)),
                ),
            ]
            for err, body in cases:
                rr = game_logic.handle_message(state, make_frame(2199, 4, body))
                self.assertEqual([x.msg_type for x in rr], [2200], err)
                self.assertEqual((rr[0].error_code, rr[0].note), (1, err))
                self.assertEqual(p.hero_recruit["wishState"]["319"]["slots"]["1"]["rewardId"], 2000058)
            # D) 多槽位池 376：槽1/槽2 同时选择
            r = game_logic.handle_message(
                state,
                make_frame(2199, 5, self._choose_body(376, [(1, 2000088), (2, 2000053)])),
            )
            self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
            st376 = p.hero_recruit["wishState"]["376"]["slots"]
            self.assertEqual(st376["1"]["rewardId"], 2000088)
            self.assertEqual(st376["2"]["rewardId"], 2000053)
            _, _, _, slots376, _, _ = self._wish_info(p, 376)
            self.assertEqual([proto.first_varint(x, 2, 0) for x in slots376], [2000088, 2000053])
            self.assertEqual([proto.first_varint(x, 3, 0) for x in slots376], [90, 180])
            # E) 清空心愿（rewardId=0）：保留积分；重登保持
            p.hero_recruit["wishState"]["319"]["slots"]["1"]["beforeGua"] = 12
            r = game_logic.handle_message(state, make_frame(2199, 6, self._choose_body(319, [(1, 0)])))
            self.assertEqual([x.msg_type for x in r], [2200, 552])
            st = p.hero_recruit["wishState"]["319"]["slots"]["1"]
            self.assertEqual(st["rewardId"], 0)
            self.assertEqual(st["addTimeSec"], 0)
            self.assertEqual(st["beforeGua"], 12)  # 自建：清空不清积分
            # 重登（新 store 实例读取同一存档）
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            _, _, _, slots_r, _, _ = self._wish_info(reloaded, 376)
            self.assertEqual([proto.first_varint(x, 2, 0) for x in slots_r], [2000088, 2000053])
            self.assertEqual(reloaded.hero_recruit["wishState"]["319"]["slots"]["1"]["rewardId"], 0)
            # F) 已完成且达 intoLimit=1 → 拒绝（319）
            p.hero_recruit["wishState"]["319"]["slots"]["1"].update(
                {"rewardId": 2000040, "isFinishWish": True, "intoCount": 1, "finishWishReward": 2000040}
            )
            rr = game_logic.handle_message(state, make_frame(2199, 7, self._choose_body(319, [(1, 2000058)])))
            self.assertEqual([x.msg_type for x in rr], [2200])
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_CONVERT_MAX"))
            self.assertEqual(p.hero_recruit["wishState"]["319"]["slots"]["1"]["rewardId"], 2000040)
            # G) 330 技能心愿 intoLimit=2：完成 1 次后仍可再许愿一轮（自建：重置积分/完成态）
            p.hero_recruit["wishState"]["330"] = {
                "wishId": 1,
                "slots": {
                    "1": {
                        "slotId": 1, "rewardId": 2020012, "guaranteed": 60, "addTimeSec": 1,
                        "beforeGua": 60, "intoCount": 1, "isFinishWish": True,
                        "finishWishReward": 2020012, "intoLimit": 2, "wishPoolId": 32,
                    }
                },
                "activeRewarded": [],
            }
            r = game_logic.handle_message(state, make_frame(2199, 8, self._choose_body(330, [(1, 2020022)])))
            self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
            st330 = p.hero_recruit["wishState"]["330"]["slots"]["1"]
            self.assertEqual(st330["rewardId"], 2020022)
            self.assertFalse(st330["isFinishWish"])
            self.assertEqual(st330["beforeGua"], 0)
            self.assertEqual(st330["intoCount"], 1)
            self.assertEqual(st330["finishWishReward"], 0)
            # 之后再完成 1 次（intoCount=2）→ 达上限拒绝
            st330["isFinishWish"] = True
            st330["intoCount"] = 2
            rr = game_logic.handle_message(state, make_frame(2199, 9, self._choose_body(330, [(1, 2020012)])))
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_CONVERT_MAX"))

    # ------------------------------------------------------------------ 492 抽卡
    def test_wish_draw_progress_and_guarantee_round144(self):
        """心愿抽卡：5 连=5 积分；积分达阈值后下抽必得许愿英雄；提前抽到同样完成；完成后不再加分。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # 选孙尚香 2000040（319；guaranteed=160）；打桩普通抽取返回非候选道具，便于确定性验证
            game_logic.handle_message(state, make_frame(2199, 2, self._choose_body(319, [(1, 2000040)])))
            coins_before = int(p.coins["15"])
            sp_before = int(p.skill_points)
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 3, self._five(319)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(int(p.coins["15"]), coins_before - 928)
            pulls = self._pulls(r[0])
            self.assertEqual(len(pulls), 5)
            self.assertTrue(all(pull == [(2005, 1)] for pull in pulls))
            self.assertNotIn(14, proto.as_dict(r[0].body))  # 未命中/未完成：无 wishSlotInfo
            st = p.hero_recruit["wishState"]["319"]["slots"]["1"]
            self.assertEqual(st["beforeGua"], 5)  # 5 连 = 5 点积分
            self.assertFalse(st["isFinishWish"])
            self.assertEqual(st["intoCount"], 0)
            self.assertEqual(p.hero_recruit["extroByPool"]["319"]["totalRecruitCnt"], 5)
            self.assertEqual(int(p.skill_points), sp_before + 50)  # 官方 f18=10 技能点/抽
            # A) 保底：beforeGua=158，5 连第 3 抽（积分先到 160，下抽必得）强制给许愿英雄
            p.hero_recruit["wishState"]["319"]["slots"]["1"]["beforeGua"] = 158
            owned_before = any(int(h["id"]) == 40 for h in p.heroes)
            expect_card = 19040 if owned_before else 1040
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                r2 = game_logic.handle_message(state, make_frame(492, 4, self._five(319)))
            self.assertEqual([x.msg_type for x in r2], [493, 552], [x.note for x in r2])
            pulls2 = self._pulls(r2[0])
            self.assertEqual(len(pulls2), 5)
            self.assertEqual(pulls2[0], [(2005, 1)])
            self.assertEqual(pulls2[1], [(2005, 1)])
            self.assertEqual(pulls2[2], [(expect_card, 1)])  # 第 3 抽必得许愿英雄
            self.assertEqual(pulls2[3], [(2005, 1)])
            self.assertEqual(pulls2[4], [(2005, 1)])
            # 493 field14 wishSlotInfo：本批完成心愿的位（slotId=1、rewardId=许愿目标 2000040）
            ws14 = [
                proto.as_dict(x) for x in proto.as_dict(r2[0].body).get(14, [])
            ]
            self.assertEqual(
                [
                    (proto.first_varint(x, 1, 0), proto.first_varint(x, 2, 0))
                    for x in ws14
                ],
                [(1, 2000040)],
            )
            st = p.hero_recruit["wishState"]["319"]["slots"]["1"]
            self.assertTrue(st["isFinishWish"])
            self.assertEqual(st["intoCount"], 1)
            self.assertEqual(st["finishWishReward"], 2000040)
            self.assertEqual(st["beforeGua"], 160)
            if not owned_before:
                self.assertTrue(any(int(h["id"]) == 40 for h in p.heroes))
            _, _, _, slots3, _, wset3 = self._wish_info(p, 319)
            s0 = slots3[0]
            self.assertEqual(proto.first_varint(s0, 2, 0), 2000040)
            self.assertEqual(proto.first_varint(s0, 5, 0), 160)
            self.assertEqual(proto.first_varint(s0, 6, 0), 1)
            self.assertEqual(proto.first_varint(s0, 7, 0), 1)
            self.assertEqual(proto.first_varint(s0, 8, 0), 2000040)
            self.assertEqual(wset3, [2000040])  # 552 field43 = finishWishReward 汇总
            self.assertEqual(p.hero_recruit.get("wishPoolRewardIdSet"), [2000040])
            # B) 完成后继续抽：不再增加积分、不重复完成
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                r3 = game_logic.handle_message(state, make_frame(492, 5, self._single(319)))
            self.assertEqual([x.msg_type for x in r3], [493, 552])
            st = p.hero_recruit["wishState"]["319"]["slots"]["1"]
            self.assertEqual(st["beforeGua"], 160)
            self.assertEqual(st["intoCount"], 1)
            self.assertTrue(st["isFinishWish"])
            self.assertEqual(p.hero_recruit["extroByPool"]["319"]["totalRecruitCnt"], 11)
            # C) 提前抽到同样完成：普通抽取直接给许愿英雄（孙尚香）
            with tempfile.TemporaryDirectory() as tmp2:
                store2, state2, p2 = self._login(tmp2)
                game_logic.handle_message(state2, make_frame(2199, 2, self._choose_body(319, [(1, 2000040)])))
                owned2 = any(int(h["id"]) == 40 for h in p2.heroes)
                expect2 = 19040 if owned2 else 1040
                with mock.patch.object(
                    hero_recruit,
                    "_draw_wish_one",
                    side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 40)],
                ):
                    r4 = game_logic.handle_message(state2, make_frame(492, 3, self._single(319)))
                self.assertEqual([x.msg_type for x in r4], [493, 552], [x.note for x in r4])
                self.assertEqual(self._pulls(r4[0]), [[(expect2, 1)]])
                ws14b = [
                    proto.as_dict(x) for x in proto.as_dict(r4[0].body).get(14, [])
                ]
                self.assertEqual(
                    [
                        (proto.first_varint(x, 1, 0), proto.first_varint(x, 2, 0))
                        for x in ws14b
                    ],
                    [(1, 2000040)],
                )
                st2 = p2.hero_recruit["wishState"]["319"]["slots"]["1"]
                self.assertTrue(st2["isFinishWish"])
                self.assertEqual(st2["intoCount"], 1)
                self.assertEqual(st2["finishWishReward"], 2000040)
                self.assertEqual(st2["beforeGua"], 0)  # 提前完成：本抽不再加积分
                _, _, _, _, _, wset_e = self._wish_info(p2, 319)
                self.assertEqual(wset_e, [2000040])
                self.assertEqual(p2.hero_recruit.get("wishPoolRewardIdSet"), [2000040])
            # D) 未选心愿：抽卡不累计积分、不完成
            with tempfile.TemporaryDirectory() as tmp3:
                store3, state3, p3 = self._login(tmp3)
                with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                    r5 = game_logic.handle_message(state3, make_frame(492, 2, self._five(368)))
                self.assertEqual([x.msg_type for x in r5], [493, 552], [x.note for x in r5])
                self.assertNotIn(14, proto.as_dict(r5[0].body))  # 未选心愿/未命中：无 wishSlotInfo
                st3 = p3.hero_recruit["wishState"]["368"]["slots"]["1"]
                self.assertEqual(st3["rewardId"], 0)
                self.assertEqual(st3["beforeGua"], 0)
                self.assertFalse(st3["isFinishWish"])
                self.assertEqual(p3.hero_recruit["extroByPool"]["368"]["totalRecruitCnt"], 5)

    # ------------------------------------------------------------------ 2205 领奖
    def test_wish_active_reward_2205(self):
        """2205 领档位奖励：未达拒绝/达标领取/重复拒绝/非法档位/1-based 兼容/7003 奖励包/重登保持。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # 选心愿（368：孙权 2000083；guaranteed=100）
            r = game_logic.handle_message(state, make_frame(2199, 2, self._choose_body(368, [(1, 2000083)])))
            self.assertEqual([x.msg_type for x in r], [2200, 552])
            # 第 1 个五连第 1 抽提前抽到孙权（2000083）→ 心愿完成；wishPoolRewardIdSet=finishWishReward 汇总
            with mock.patch.object(
                hero_recruit,
                "_draw_wish_one",
                side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 83)],
            ):
                rr = game_logic.handle_message(state, make_frame(492, 9, self._five(368)))
            self.assertEqual([x.msg_type for x in rr], [493, 552], [x.note for x in rr])
            st368 = p.hero_recruit["wishState"]["368"]["slots"]["1"]
            self.assertTrue(st368["isFinishWish"])
            self.assertEqual(st368["intoCount"], 1)
            self.assertEqual(st368["finishWishReward"], 2000083)
            self.assertEqual(st368["beforeGua"], 0)  # 提前完成：不再累计积分
            self.assertEqual(p.hero_recruit.get("wishPoolRewardIdSet"), [2000083])
            hr0, _, _, _, _, wset0 = self._wish_info(p, 368)
            self.assertEqual(wset0, [2000083])  # 552 field43 = finishWishReward 汇总（非档位包 2300xxx）
            self.assertNotIn(2300311, wset0)
            # 再抽 20 次（4 个五连，打桩非目标道具）：累计 25；未达 50
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                for i in range(4):
                    rr = game_logic.handle_message(state, make_frame(492, 10 + i, self._five(368)))
                    self.assertEqual([x.msg_type for x in rr], [493, 552], [x.note for x in rr])
            self.assertEqual(p.hero_recruit["extroByPool"]["368"]["totalRecruitCnt"], 25)
            self.assertEqual(p.hero_recruit["wishState"]["368"]["slots"]["1"]["beforeGua"], 0)  # 完成后不再加分
            self.assertEqual(p.hero_recruit["wishState"]["368"]["slots"]["1"]["guaranteed"], 100)
            # 未达标（50）拒绝
            rr = game_logic.handle_message(state, make_frame(2205, 20, proto.vint(1, 368) + proto.vint(2, 50)))
            self.assertEqual([x.msg_type for x in rr], [2206])
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_REWARD_NOT_REACHED"))
            self.assertNotIn("30092", p.items)
            # 非法档位（999）拒绝
            rr = game_logic.handle_message(state, make_frame(2205, 21, proto.vint(1, 368) + proto.vint(2, 999)))
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_REWARD_INVALID"))
            # 非心愿池拒绝
            rr = game_logic.handle_message(state, make_frame(2205, 22, proto.vint(1, 600) + proto.vint(2, 25)))
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_POOL_INVALID"))
            # 达标 25 → 领取 2300222 → 限时卡池招募券 30092×1
            r = game_logic.handle_message(state, make_frame(2205, 23, proto.vint(1, 368) + proto.vint(2, 25)))
            self.assertEqual([x.msg_type for x in r], [552, 2206], [x.note for x in r])
            self.assertEqual(r[1].error_code, 0)
            self.assertEqual(self._items_2206(r[1]), [(30092, 1)])
            self.assertEqual(p.items.get("30092"), 1)
            self.assertEqual(p.hero_recruit["wishState"]["368"]["activeRewarded"], [25])
            self.assertEqual(p.hero_recruit.get("wishPoolRewardIdSet"), [2000083])
            hr, ex, wc, slots, ar, wset = self._wish_info(p, 368)
            self.assertEqual(ar, [25])  # activeRewarded = 已领档位 recruitCnt
            self.assertEqual(wset, [2000083])  # wishPoolRewardIdSet(43) = finishWishReward 汇总
            self.assertIn(368, ex)
            # 重复领取 25 → WISH_REWARD_CLAIMED，不重复发奖
            rr = game_logic.handle_message(state, make_frame(2205, 24, proto.vint(1, 368) + proto.vint(2, 25)))
            self.assertEqual([x.msg_type for x in rr], [2206])
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_REWARD_CLAIMED"))
            self.assertEqual(p.items.get("30092"), 1)
            # 再抽 25 → 累计 50；用 1-based 索引 key=2 命中 50 档（2300223 → 30092×3）
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                for i in range(5):
                    rr = game_logic.handle_message(state, make_frame(492, 30 + i, self._five(368)))
                    self.assertEqual([x.msg_type for x in rr], [493, 552], [x.note for x in rr])
            self.assertEqual(p.hero_recruit["extroByPool"]["368"]["totalRecruitCnt"], 50)
            r = game_logic.handle_message(state, make_frame(2205, 40, proto.vint(1, 368) + proto.vint(2, 2)))
            self.assertEqual([x.msg_type for x in r], [552, 2206], [x.note for x in r])
            self.assertEqual(self._items_2206(r[1]), [(30092, 3)])
            self.assertEqual(p.items.get("30092"), 4)
            self.assertEqual(p.hero_recruit["wishState"]["368"]["activeRewarded"], [25, 50])
            self.assertEqual(p.hero_recruit.get("wishPoolRewardIdSet"), [2000083])
            # 再抽 30（6 个五连）→ 累计 80；领 80 档（2300224 → 30092×5）
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                for i in range(6):
                    rr = game_logic.handle_message(state, make_frame(492, 50 + i, self._five(368)))
                    self.assertEqual([x.msg_type for x in rr], [493, 552], [x.note for x in rr])
            self.assertEqual(p.hero_recruit["extroByPool"]["368"]["totalRecruitCnt"], 80)
            r = game_logic.handle_message(state, make_frame(2205, 60, proto.vint(1, 368) + proto.vint(2, 80)))
            self.assertEqual([x.msg_type for x in r], [552, 2206], [x.note for x in r])
            self.assertEqual(self._items_2206(r[1]), [(30092, 5)])
            self.assertEqual(p.items.get("30092"), 9)
            self.assertEqual(p.hero_recruit["wishState"]["368"]["activeRewarded"], [25, 50, 80])
            self.assertEqual(p.hero_recruit.get("wishPoolRewardIdSet"), [2000083])
            # 552 全量对齐 + 重登保持
            hr, ex, wc, slots, ar, wset = self._wish_info(p, 368)
            self.assertEqual(ar, [25, 50, 80])
            self.assertEqual(wset, [2000083])
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["items"].get("30092"), 9)
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            self.assertEqual(reloaded.items.get("30092"), 9)
            _, _, _, _, ar2, wset2 = self._wish_info(reloaded, 368)
            self.assertEqual(ar2, [25, 50, 80])
            self.assertEqual(wset2, [2000083])
            self.assertEqual(reloaded.hero_recruit["wishState"]["368"]["slots"]["1"]["beforeGua"], 0)
            self.assertEqual(reloaded.hero_recruit["wishState"]["368"]["slots"]["1"]["rewardId"], 2000083)

        # ---- 7003 帝国币奖励包（539 神策心愿 20 档 → 2300326 → 7003×100）----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            gold_before = int(p.coins["1"])
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                for i in range(4):  # 4 个五连 = 20 抽；cost 金币 928/五连
                    rr = game_logic.handle_message(state, make_frame(492, 10 + i, self._five(539)))
                    self.assertEqual([x.msg_type for x in rr], [493, 552], [x.note for x in rr])
            self.assertEqual(int(p.coins["1"]), gold_before - 4 * 928)
            self.assertEqual(p.hero_recruit["extroByPool"]["539"]["totalRecruitCnt"], 20)
            before_7003 = player_data.item_count(p, 7003)
            r = game_logic.handle_message(state, make_frame(2205, 20, proto.vint(1, 539) + proto.vint(2, 20)))
            self.assertEqual([x.msg_type for x in r], [552, 2206], [x.note for x in r])
            self.assertEqual(self._items_2206(r[1]), [(7003, 100)])
            self.assertEqual(player_data.item_count(p, 7003), before_7003 + 100)
            self.assertEqual(p.hero_recruit["wishState"]["539"]["activeRewarded"], [20])
            # 未选心愿/未完成：wishPoolRewardIdSet 为空（不含档位包 2300326）
            self.assertEqual(p.hero_recruit.get("wishPoolRewardIdSet"), [])
            _, _, _, _, _, wset_539 = self._wish_info(p, 539)
            self.assertEqual(wset_539, [])


class Round145StarAttrPointTests(unittest.TestCase):
    """Round 145（D13 属性点悬项）：升星到 4★ 发放官方 StarConfig.giveAttrPoint +20。

    giveAttrPoint 仅 4★=20（客户端运行时读数：预览 4★=+20、5★=+0；成功弹窗读旧阶
    故 3→4 显示 +0、4→5 显示 +20）；246/490/4739/1031 全部经 star_up_hero/surmount_hero 生效；
    2→3、4→5 不发；预校验失败不扣不发；存档保持。旧档/默认初始 4★+ 不追溯（官方对照 ⚠️）。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _hero(p, hid):
        return next(h for h in p.heroes if int(h["id"]) == int(hid))

    def test_star_up_attr_point_round145(self):
        self.assertEqual(player_data.HERO_STAR_ATTR_POINTS, {4: 20})
        # ---- A) 246：腓力四世 3★→4★：attr_point 10→30（+20）；再 4★→5★ 不再发 ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            h16 = self._hero(p, 16)
            self.assertEqual((int(h16["star_level"]), int(h16["level"]), int(h16["attr_point"])), (3, 15, 10))
            self.assertEqual(player_data.item_count(p, 19016), 2)
            r = game_logic.handle_message(state, make_frame(246, 2, proto.vint(1, 16) + proto.vint(2, 4)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            self.assertEqual((r[1].error_code, r[1].note), (0, "hero-star-up"))
            h16 = self._hero(p, 16)
            self.assertEqual(int(h16["star_level"]), 4)
            self.assertEqual(int(h16["attr_point"]), 30)  # 10 + 20（官方 giveAttrPoint[4]=20）
            self.assertEqual(int(h16.get("attr_point_from_star", 0)), 20)
            self.assertEqual(player_data.hero_attr_pool(h16), 30)
            self.assertEqual(player_data.item_count(p, 19016), 0)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            h16s = next(x for x in saved["heroes"] if int(x["id"]) == 16)
            self.assertEqual((int(h16s["star_level"]), int(h16s["attr_point"])), (4, 30))
            self.assertEqual(int(h16s.get("attr_point_from_star", 0)), 20)
            # 4★→5★：发 19016×2，进阶后 attr_point 仍 30（目标 5★ giveAttrPoint=0）
            p.items["19016"] = 2
            r = game_logic.handle_message(state, make_frame(246, 3, proto.vint(1, 16) + proto.vint(2, 5)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            h16 = self._hero(p, 16)
            self.assertEqual(int(h16["star_level"]), 5)
            self.assertEqual(int(h16["attr_point"]), 30)
            self.assertEqual(int(h16.get("attr_point_from_star", 0)), 20)
        # ---- B) 246：艳后 2★→3★：attr_point 10 不变（giveAttrPoint[3]=0）----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            h4 = self._hero(p, 4)
            self.assertEqual((int(h4["star_level"]), int(h4["attr_point"])), (2, 10))
            r = game_logic.handle_message(state, make_frame(246, 2, proto.vint(1, 4) + proto.vint(2, 3)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            h4 = self._hero(p, 4)
            self.assertEqual(int(h4["star_level"]), 3)
            self.assertEqual(int(h4["attr_point"]), 10)
            self.assertNotIn("attr_point_from_star", h4)
            # 再 3★→4★（注入 19004×2）：此时 +20 → 30
            p.items["19004"] = 2
            r = game_logic.handle_message(state, make_frame(246, 3, proto.vint(1, 4) + proto.vint(2, 4)))
            self.assertEqual([x.msg_type for x in r], [552, 247], [x.note for x in r])
            h4 = self._hero(p, 4)
            self.assertEqual((int(h4["star_level"]), int(h4["attr_point"])), (4, 30))
        # ---- C) 1031 HeroSurmount 3★→4★：同样 +20；返回 info attrPointGain=20 ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            body = proto.vint(1, 16) + proto.message(2, proto.vint(1, 19016) + proto.vint(2, 2))
            r = game_logic.handle_message(state, make_frame(1031, 2, body))
            self.assertEqual([x.msg_type for x in r], [1032, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-surmount"))
            h16 = self._hero(p, 16)
            self.assertEqual((int(h16["star_level"]), int(h16["attr_point"])), (4, 30))
            self.assertEqual(int(h16.get("attr_point_from_star", 0)), 20)
        # ---- D) 490 HeroOneKeyStarUp：经 star_up_hero 循环，3★→4★ 时 +20，4→5 材料不足停 ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            r = game_logic.handle_message(state, make_frame(490, 2, proto.vint(1, 16)))
            self.assertEqual([x.msg_type for x in r], [491, 552], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (0, "hero-one-key-star-up"))
            h16 = self._hero(p, 16)
            self.assertEqual((int(h16["star_level"]), int(h16["attr_point"])), (4, 30))
            self.assertEqual(int(h16.get("attr_point_from_star", 0)), 20)
        # ---- E) 4739 OneClickLevelUp：3★→4★ 同样 +20；预校验失败不扣不发 ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            body = proto.vint(1, 1) + proto.message(2, proto.vint(1, 16) + proto.vint(2, 4))
            r = game_logic.handle_message(state, make_frame(4739, 2, body))
            self.assertEqual([x.msg_type for x in r], [552, 4740], [x.note for x in r])
            self.assertEqual((r[1].error_code, r[1].note), (0, "one-click-level-up"))
            h16 = self._hero(p, 16)
            self.assertEqual((int(h16["star_level"]), int(h16["attr_point"])), (4, 30))
            self.assertEqual(int(h16.get("attr_point_from_star", 0)), 20)
            # 失败：艳后 2★→4★ 需 19004×3（2→3 需1 + 3→4 需2），现有 1 → 整体拒绝、属性点不变
            body = proto.vint(1, 1) + proto.message(2, proto.vint(1, 4) + proto.vint(2, 4))
            r = game_logic.handle_message(state, make_frame(4739, 3, body))
            self.assertEqual([x.msg_type for x in r], [4740], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (1, "SACRED_NOT_ENOUGH"))
            h4 = self._hero(p, 4)
            self.assertEqual((int(h4["star_level"]), int(h4["attr_point"])), (2, 10))
            self.assertEqual(player_data.item_count(p, 19004), 1)
        # ---- F) 直接调用 info：attrPointGain/attrPoint 字段 + 4★→5★ 为 0 ----
        p = player_data.Player(uid=7116277387, openid="cfdg_x")
        ok, err, info = player_data.star_up_hero(p, 16, 4)
        self.assertTrue(ok, err)
        self.assertEqual((info["attrPointGain"], info["attrPoint"]), (20, 30))
        p.items["19016"] = 2
        ok, err, info5 = player_data.star_up_hero(p, 16, 5)
        self.assertTrue(ok, err)
        self.assertEqual((info5["attrPointGain"], info5["attrPoint"]), (0, 30))
        p2 = player_data.Player(uid=7116277387, openid="cfdg_x")
        ok, err, sinfo = player_data.surmount_hero(p2, 16, [(19016, 2)])
        self.assertTrue(ok, err)
        self.assertEqual((sinfo["attrPointGain"], sinfo["attrPoint"]), (20, 30))
        p3 = player_data.Player(uid=7116277387, openid="cfdg_x")
        ok, err, kinfo = player_data.one_key_star_up(p3, 16)
        self.assertTrue(ok, err)
        self.assertEqual(len(kinfo["steps"]), 1)
        self.assertEqual((kinfo["steps"][0]["attrPointGain"], kinfo["star"]), (20, 4))
        # 初始/未升星英雄 attr_point 仍按等级池（不追溯）：孙武 5★ Lv20=20，曹操 4★ Lv20=20
        self.assertEqual(self._hero(p3, 14)["attr_point"], 20)
        self.assertEqual(self._hero(p3, 18)["attr_point"], 20)
        self.assertEqual(player_data.hero_attr_pool(self._hero(p3, 16)), 30)


class Round146WishSeasonTests(unittest.TestCase):
    """Round 146（D10 心愿剩余）：赛季心愿（351/361/367/373/385）跨赛季规则。

    官方 f39：进入下赛季清空当前心愿积分；每赛季仅可获得 2 个英雄；每个心愿英雄所有赛季仅
    可获得 1 次。本服：进入新赛季（CFDG_WISH_SEASON_ID/wish_season.json 变化）清空 5 个赛季池的
    许愿状态/activeRewarded/累计招募，保留 wishSeason.everObtained；非赛季池不受影响。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _choose(pool, pairs):
        body = proto.vint(1, pool)
        for sid, rid in pairs:
            body += proto.message(2, proto.vint(1, sid) + proto.vint(2, rid))
        return body

    @staticmethod
    def _five(pool):
        return (
            proto.vint(1, pool)
            + proto.vint(2, 2)
            + proto.vint(3, 2)
            + proto.vint(4, 1)
            + proto.vint(7, 0)
            + proto.vint(8, 1)
        )

    def test_season_wish_cross_season_rules_round146(self):
        # 默认赛季标识：10087（与 552 seasonData.seasonId 一致）
        old_env = os.environ.pop("CFDG_WISH_SEASON_ID", None)
        try:
            self.assertEqual(wish_recruit.current_season_id(), "10087")
            self.assertEqual(wish_recruit.SEASON_WISH_POOLS, (351, 361, 367, 373, 385))
        finally:
            if old_env is not None:
                os.environ["CFDG_WISH_SEASON_ID"] = old_env

        # ---- A) 赛季池 367：两槽选曹操 2000018 / 张飞 2000053 → 依次完成 → 每赛季 2 英雄上限 ----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            r = game_logic.handle_message(
                state, make_frame(2199, 2, self._choose(367, [(1, 2000018), (2, 2000053)]))
            )
            self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
            ws = p.hero_recruit["wishSeason"]
            self.assertEqual((ws["season"], ws["obtained"], ws["everObtained"]), ("10087", [], []))
            # 完成槽 1（曹操 2000018）：打桩普通抽取直接给曹操（已拥有→19018 信物，命中判定接受）
            with mock.patch.object(
                hero_recruit,
                "_draw_wish_one",
                side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 18)],
            ):
                r = game_logic.handle_message(state, make_frame(492, 3, self._five(367)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            ws = p.hero_recruit["wishSeason"]
            self.assertEqual(ws["obtained"], [2000018])
            self.assertEqual(ws["everObtained"], [2000018])
            st367 = p.hero_recruit["wishState"]["367"]["slots"]
            self.assertTrue(st367["1"]["isFinishWish"])
            self.assertEqual((st367["1"]["intoCount"], st367["1"]["finishWishReward"]), (1, 2000018))
            self.assertEqual(st367["2"]["beforeGua"], 5)
            # 完成槽 2（张飞 2000053）→ 本赛季上限于 2
            with mock.patch.object(
                hero_recruit,
                "_draw_wish_one",
                side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 53)],
            ):
                r = game_logic.handle_message(state, make_frame(492, 4, self._five(367)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            ws = p.hero_recruit["wishSeason"]
            self.assertEqual(ws["obtained"], [2000018, 2000053])
            self.assertEqual(ws["everObtained"], [2000018, 2000053])
            # 再选（曹操：所有赛季已获得；孙尚香：本赛季已达 2 英雄上限）
            rr = game_logic.handle_message(state, make_frame(2199, 5, self._choose(367, [(1, 2000018)])))
            self.assertEqual([x.msg_type for x in rr], [2200])
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_SEASON_HERO_USED"))
            rr = game_logic.handle_message(state, make_frame(2199, 6, self._choose(367, [(1, 2000040)])))
            self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_SEASON_LIMIT"))
            # 非赛季池 376 的许愿不受赛季影响（完成荆轲）
            r = game_logic.handle_message(state, make_frame(2199, 7, self._choose(376, [(1, 2000088)])))
            self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
            with mock.patch.object(
                hero_recruit,
                "_draw_wish_one",
                side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 88)],
            ):
                r = game_logic.handle_message(state, make_frame(492, 8, self._five(376)))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertTrue(p.hero_recruit["wishState"]["376"]["slots"]["1"]["isFinishWish"])
            self.assertNotIn(2000088, p.hero_recruit["wishSeason"]["everObtained"])
            # ---- B) 进入下赛季（10088）：赛季池清空（积分/完成/累计/档位），everObtained 保留；376 保持 ----
            with mock.patch.dict(os.environ, {"CFDG_WISH_SEASON_ID": "10088"}):
                self.assertEqual(wish_recruit.current_season_id(), "10088")
                ua = player_data.build_user_attr(p)  # 触发 ensure（_hero_recruit_attr 先重置再派生）
                self.assertEqual(p.hero_recruit["wishSeason"]["season"], "10088")
                self.assertEqual(p.hero_recruit["wishSeason"]["obtained"], [])
                self.assertEqual(p.hero_recruit["wishSeason"]["everObtained"], [2000018, 2000053])
                self.assertNotIn("367", p.hero_recruit.get("wishState") or {})
                self.assertNotIn("367", p.hero_recruit.get("extroByPool") or {})
                self.assertNotIn("367", p.hero_recruit.get("poolDaily") or {})
                self.assertNotIn("367", p.hero_recruit.get("poolTotal") or {})
                # 376（非赛季池）保持：完成态/累计/档位 field43 均保留
                self.assertTrue(p.hero_recruit["wishState"]["376"]["slots"]["1"]["isFinishWish"])
                self.assertEqual(p.hero_recruit["extroByPool"]["376"]["totalRecruitCnt"], 5)
                # 552：367 wishControl 归零（0/25、0/50；activeRewarded 空）；376 仍为完成态
                hr, ex, wc, slots, ar, wset = WishRecruitRound144Tests._wish_info(p, 367)
                self.assertEqual(
                    [proto.first_varint(x, 2, 0) for x in slots], [0, 0]
                )  # rewardId 清空
                self.assertEqual(
                    [proto.first_varint(x, 3, 0) for x in slots], [25, 50]
                )  # guaranteed=官方阈值
                self.assertEqual([proto.first_varint(x, 5, 0) for x in slots], [0, 0])
                self.assertEqual([proto.first_varint(x, 6, 0) for x in slots], [0, 0])
                self.assertEqual([proto.first_varint(x, 7, 0) for x in slots], [0, 0])
                self.assertEqual(ar, [])
                self.assertEqual(wset, [2000088])  # 仅 376 的 finishWishReward 仍保留
                _, _, _, slots376, _, _ = WishRecruitRound144Tests._wish_info(p, 376)
                self.assertEqual(proto.first_varint(slots376[0], 2, 0), 2000088)
                self.assertEqual(proto.first_varint(slots376[0], 7, 0), 1)
                # 新赛季：已获得过的曹操不可再许愿（所有赛季仅 1 次）→ WISH_SEASON_HERO_USED
                rr = game_logic.handle_message(state, make_frame(2199, 9, self._choose(367, [(1, 2000018)])))
                self.assertEqual([x.msg_type for x in rr], [2200])
                self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_SEASON_HERO_USED"))
                # 新赛季：可选未获得过的孙尚香 2000040，并可再次完成 2 个英雄
                r = game_logic.handle_message(state, make_frame(2199, 10, self._choose(367, [(1, 2000040)])))
                self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
                with mock.patch.object(
                    hero_recruit,
                    "_draw_wish_one",
                    side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 40)],
                ):
                    r = game_logic.handle_message(state, make_frame(492, 11, self._five(367)))
                self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
                ws = p.hero_recruit["wishSeason"]
                self.assertEqual(ws["obtained"], [2000040])
                self.assertEqual(ws["everObtained"], [2000018, 2000040, 2000053])
                r = game_logic.handle_message(state, make_frame(2199, 12, self._choose(367, [(2, 2000083)])))
                self.assertEqual([x.msg_type for x in r], [2200, 552], [x.note for x in r])
                with mock.patch.object(
                    hero_recruit,
                    "_draw_wish_one",
                    side_effect=lambda pp, pool_id, rng: [hero_recruit._apply_hero_card(pp, 83)],
                ):
                    r = game_logic.handle_message(state, make_frame(492, 13, self._five(367)))
                self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
                ws = p.hero_recruit["wishSeason"]
                self.assertEqual(ws["obtained"], [2000040, 2000083])
                self.assertEqual(ws["everObtained"], [2000018, 2000040, 2000053, 2000083])
                # 本赛季再次达 2 上限 → 选未获得过的 2000013 被 WISH_SEASON_LIMIT 拒绝
                rr = game_logic.handle_message(state, make_frame(2199, 14, self._choose(367, [(1, 2000013)])))
                self.assertEqual([x.msg_type for x in rr], [2200])
                self.assertEqual((rr[0].error_code, rr[0].note), (1, "WISH_SEASON_LIMIT"))
                # 重登（同一存档）后 everObtained/赛季状态保持
                reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
                self.assertEqual(
                    reloaded.hero_recruit["wishSeason"]["everObtained"],
                    [2000018, 2000040, 2000053, 2000083],
                )
                self.assertEqual(reloaded.hero_recruit["wishSeason"]["season"], "10088")

        # ---- C) 非赛季池独立：季初未完成的心愿积分不清（376 的 beforeGua 保留）----
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            game_logic.handle_message(state, make_frame(2199, 2, self._choose(376, [(1, 2000088)])))
            with mock.patch.object(hero_recruit, "_draw_wish_one", return_value=[(2005, 1)]):
                game_logic.handle_message(state, make_frame(492, 3, self._five(376)))
            self.assertEqual(p.hero_recruit["wishState"]["376"]["slots"]["1"]["beforeGua"], 5)
            with mock.patch.dict(os.environ, {"CFDG_WISH_SEASON_ID": "10088"}):
                player_data.build_user_attr(p)
                self.assertEqual(p.hero_recruit["wishState"]["376"]["slots"]["1"]["beforeGua"], 5)
                self.assertEqual(p.hero_recruit["wishState"]["376"]["slots"]["1"]["rewardId"], 2000088)


class Round147HeroTalentTests(unittest.TestCase):
    """Round 147（D15）：英雄天赋（统兵之才 8 节点）激活 1213 + 552 proto_Hero.talent(18)。

    官方 HeroTalentConfData 为 AOEPBIN 不可读；节点名/描述/需求等级/前置/信物颜色与数量由实机 UI
    逐节点读取（server/hero_talent.json），talentId=1 由 1213 抓包确认（曹操 18 / 腓力四世 16 相同）。
    本类覆盖：配置完整性、8 节点链式激活、跨色/数量/等级/前置/非信物拒绝且不部分写入、552 字段与重登。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _body(hero, talent, items, trait=0):
        body = proto.vint(1, hero) + proto.vint(2, talent)
        for iid, n in items:
            body += proto.message(3, proto.vint(1, iid) + proto.vint(2, n))
        if trait:
            body += proto.vint(4, trait)
        return body

    @staticmethod
    def _hero_msg(p, hero_id):
        """解析 552 heroInfo(25).heroData(1) 中指定英雄的 proto_Hero 字段。"""
        ua = proto.as_dict(player_data.build_user_attr(p))
        hinfo = proto.as_dict(proto.first_bytes(ua, 25))
        for raw in hinfo.get(1, []):
            hd = proto.as_dict(bytes(raw))
            if int(proto.first_varint(hd, 1, 0) or 0) == int(hero_id):
                return hd
        return {}

    @staticmethod
    def _hero_talents(p, hero_id):
        """解析 552 heroInfo(25).heroData(1) 中指定英雄的 talent(18) 与 4018 清除标志。"""
        hd = Round147HeroTalentTests._hero_msg(p, hero_id)
        entries = None
        cleared = None
        if hd:
            entries = []
            for rawt in hd.get(18, []):
                td = proto.as_dict(bytes(rawt))
                entries.append(
                    (
                        int(proto.first_varint(td, 1, 0) or 0),
                        int(proto.first_varint(td, 2, 0) or 0),
                        int(proto.first_varint(td, 3, 0) or 0),
                        int(proto.first_varint(td, 4, 0) or 0),
                    )
                )
            cleared = bool(proto.first_varint(hd, 4018, 0) or 0) if 4018 in hd else False
        return entries, cleared

    def test_talent_tree_config_and_1213_chain_round147(self):
        # ---- 配置：8 节点链 + 官方信物表（ItemConfData type 77/78） ----
        self.assertEqual(hero_talent.TREE_NAME, "统兵之才")
        self.assertEqual(len(hero_talent.TALENTS), 8)
        expect = [
            (1, 15, 0, "purple", 2),
            (2, 20, 1, "orange", 2),
            (3, 25, 2, "purple", 5),
            (4, 30, 3, "purple", 10),
            (5, 35, 4, "purple", 10),
            (6, 40, 5, "purple", 10),
            (7, 43, 6, "purple", 10),
            (8, 45, 7, "orange", 4),
        ]
        for tid, lv, pre, color, cnt in expect:
            cfg = hero_talent.TALENTS[tid]
            self.assertEqual(
                (cfg["reqLevel"], cfg["prereq"], cfg["costColor"], cfg["costCount"]),
                (lv, pre, color, cnt),
                f"talent {tid}",
            )
        self.assertEqual(
            [hero_talent.TALENTS[i]["name"] for i in range(1, 9)],
            ["统兵之才", "技能修行", "谋略专精", "合众之力", "统军战策", "兵法秘要", "谋守双绝", "铁壁防线"],
        )
        self.assertEqual(hero_talent.token_quality(23001), 4)   # 通用史诗信物（紫）
        self.assertEqual(hero_talent.token_quality(23002), 5)   # 通用传说信物（橙）
        self.assertEqual(hero_talent.token_quality(19201), 4)   # 史诗英雄信物（紫）
        self.assertEqual(hero_talent.token_quality(19014), 5)   # 传说英雄信物（橙）
        self.assertEqual(hero_talent.token_quality(27052), 0)   # 将印(206) 不是信物
        self.assertEqual(hero_talent.token_quality(20012), 0)   # 技能卡(70) 不是信物
        self.assertTrue(all(hero_talent.TALENTS[i]["description"] for i in range(1, 9)))

        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            hero = next(h for h in p.heroes if int(h.get("id", 0)) == 18)
            hero["level"] = 45
            p.items["23001"] = 40
            p.items["19201"] = 30
            p.items["23002"] = 10
            p.items["27052"] = 2
            p.items["7003"] = 150
            # 未激活：552 空 talent + 4018 清除标志
            self.assertEqual(self._hero_talents(p, 18), ([], True))
            self.assertEqual(self._hero_talents(p, 14), ([], True))
            props0 = player_data.hero_property_values(hero, p)
            power0 = int(proto.first_varint(self._hero_msg(p, 18), 9, 0) or 0)
            self.assertEqual(power0, int(round(sum(props0.values()) * 10)))
            self.assertEqual(player_data.equip_skill_slots(hero, p), 1)
            h_lv1 = min(p.heroes, key=lambda h: int(h.get("level", 1) or 1))
            if int(h_lv1.get("level", 1) or 1) < 5:
                self.assertEqual(player_data.equip_skill_slots(h_lv1, p), 0)  # 等级<5：槽位1 未解锁

            seq = 1

            def send(talent, items, trait=0):
                nonlocal seq
                seq += 1
                return game_logic.handle_message(
                    state, make_frame(1213, seq, self._body(18, talent, items, trait))
                )

            # 未激活前置：直接选 II 被拒（等级 45 足够，仍缺 I）
            r = send(2, [(23002, 2)])
            self.assertEqual([x.msg_type for x in r], [1214], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_PREREQ_NOT_MET"))
            self.assertEqual(hero.get("talents"), None)
            self.assertEqual(p.items.get("23002"), 10)

            # I：任意紫色信物×2（23001×2）
            r = send(1, [(23001, 2)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(r[1].error_code, 0)
            self.assertEqual(p.items.get("23001"), 38)
            self.assertEqual(self._hero_talents(p, 18), ([(1, 1, 0, 1)], False))
            self.assertEqual(hero["talents"][0], {"id": 1, "activate": True, "specialTalentTrait": 0, "level": 1})
            # 同一节点重复激活 → 拒绝
            r = send(1, [(23001, 2)])
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_ALREADY_ACTIVE"))
            self.assertEqual(p.items.get("23001"), 38)

            # II：任意橙色信物×2（23002×2）
            r = send(2, [(23002, 2)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(p.items.get("23002"), 8)
            # 天赋 II 技能修行：解锁第二个装配技能槽（1 → 2）；1018 slot=1 从 SKILL_SLOT_LOCKED 变为可装配
            # 实机解锁条件（r2271）：等级≥20 + 天赋 II 激活 + 固有技能等级≥10（三项全满足才 +1）
            self.assertEqual(player_data.equip_skill_slots(hero, p), 1)  # 固有技能 Lv1 < 10
            sid2 = next(
                s for s in sorted(player_data.learned_skill_ids(p))
                if s not in player_data.hero_equipped_skills(hero)
            )
            self.assertEqual(player_data.equip_hero_skill(p, 18, 1, sid2), (False, "SKILL_SLOT_LOCKED"))
            inh = player_data._inherent_skill_id(18)
            next(sk for sk in p.skills if int(sk.get("id", 0)) == inh)["level"] = 10
            self.assertEqual(player_data.equip_skill_slots(hero, p), 2)
            ok, err = player_data.equip_hero_skill(p, 18, 1, sid2)
            self.assertEqual((ok, err), (True, ""))
            self.assertIn(sid2, player_data.hero_equipped_skills(hero))
            self.assertIn(
                sid2,
                list(self._hero_msg(p, 18).get(21, [])),
            )
            # III：任意紫色信物×5（19201×5）
            props_before3 = player_data.hero_property_values(hero, p)
            r = send(3, [(19201, 5)], trait=304002)  # 实机：谋略专精 1213 field4 traitId=304002
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(p.items.get("19201"), 25)
            self.assertEqual(self._hero_talents(p, 18)[0][2], (3, 1, 304002, 1))
            props_after3 = player_data.hero_property_values(hero, p)
            self.assertEqual(round(props_after3[3] - props_before3[3], 2), 20.0)  # 谋略 +20
            self.assertEqual(round(props_after3[2] - props_before3[2], 2), 0.0)
            power3 = int(proto.first_varint(self._hero_msg(p, 18), 9, 0) or 0)
            self.assertEqual(power3, int(round(sum(props_after3.values()) * 10)))
            self.assertEqual(power3, power0 + 200)
            # IV：任意紫色信物×10，两种紫色信物混合（19201×4 + 23001×6）
            r = send(4, [(19201, 4), (23001, 6)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual((p.items.get("19201"), p.items.get("23001")), (21, 32))
            # V：23001×10
            r = send(5, [(23001, 10)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(p.items.get("23001"), 22)
            # VI：19201×10
            r = send(6, [(19201, 10)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(p.items.get("19201"), 11)
            # VII：19201×10
            props_before7 = player_data.hero_property_values(hero, p)
            r = send(7, [(19201, 10)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(p.items.get("19201"), 1)
            props_after7 = player_data.hero_property_values(hero, p)
            self.assertEqual(round(props_after7[3] - props_before7[3], 2), 13.0)  # 谋略 +13
            self.assertEqual(round(props_after7[2] - props_before7[2], 2), 13.0)  # 守备 +13
            # VIII：任意橙色信物×4（23002×3 + 19014? 无 19014 → 用 23002×4）
            r = send(8, [(23002, 4)])
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(p.items.get("23002"), 4)

            # 8 节点全部生效 + 552 字段顺序/值
            want = [(i, 1, 304002 if i == 3 else 0, 1) for i in range(1, 9)]
            self.assertEqual(self._hero_talents(p, 18), (want, False))
            # 消耗记录：紫 2+5+10+10+10+10=47、橙 2+4=6（合计 53；23001 40→22 计 18，19201 30→1 计 29，23002 10→4 计 6）
            cost = hero.get("talent_cost") or {}
            self.assertEqual(sorted(int(k) for k in cost), list(range(1, 9)))
            self.assertEqual(cost["1"], [[23001, 2]])
            self.assertEqual(cost["4"], [[19201, 4], [23001, 6]])
            self.assertEqual(cost["8"], [[23002, 4]])
            self.assertEqual((p.items.get("23001"), p.items.get("19201"), p.items.get("23002")), (22, 1, 4))
            self.assertEqual(p.items.get("27052"), 2)  # 将印未动
            self.assertEqual(p.items.get("7003"), 150)

            # 他英雄独立：14 级 30 无天赋；其 II 因缺 I 被拒、I 用 19014×2（橙？I 需紫）→ 拒绝
            self.assertEqual(self._hero_talents(p, 14), ([], True))
            r = game_logic.handle_message(state, make_frame(1213, 91, self._body(14, 1, [(19014, 2)])))
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_ITEM_COLOR_MISMATCH"))
            r = game_logic.handle_message(state, make_frame(1213, 92, self._body(14, 1, [(23001, 2)])))
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(self._hero_talents(p, 14), ([(1, 1, 0, 1)], False))
            self.assertEqual(p.items.get("23001"), 20)
            # 837 HeroTalentUp：当前树无等级，显式拒绝（不假成功）
            r = game_logic.handle_message(state, make_frame(837, 93, proto.vint(1, 18) + proto.vint(2, 1) + proto.vint(3, 1)))
            self.assertEqual([x.msg_type for x in r], [838], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_UP_NOT_SUPPORTED"))

            # 重登/读档保持
            reloaded = player_data.PlayerStore(tmp).get_or_create(7116277387, "cfdg_x")
            hero2 = next(h for h in reloaded.heroes if int(h.get("id", 0)) == 18)
            self.assertEqual([int(t["id"]) for t in hero2["talents"]], list(range(1, 9)))
            self.assertEqual(
                rel := self._hero_talents(reloaded, 18), (want, False)
            )
            self.assertEqual(reloaded.items.get("19201"), 1)

    def test_talent_rejections_no_partial_write_round147(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            hero = next(h for h in p.heroes if int(h.get("id", 0)) == 18)
            hero["level"] = 45
            p.items["23001"] = 1
            p.items["19201"] = 20
            p.items["23002"] = 10
            p.items["27052"] = 2
            p.items["7003"] = 150
            base_items = dict(p.items)

            def send(hero_id, talent, items, seq=200, trait=0):
                return game_logic.handle_message(
                    state, make_frame(1213, seq, self._body(hero_id, talent, items, trait))
                )

            cases = [
                ("TALENT_INVALID", 18, 9, [(23001, 2)]),
                ("TALENT_INVALID", 18, 0, [(23001, 2)]),
                ("TALENT_ITEM_EMPTY", 18, 1, []),
                ("TALENT_ITEM_INVALID", 18, 1, [(7003, 2)]),      # 帝国币道具不是信物
                ("TALENT_ITEM_INVALID", 18, 1, [(27052, 2)]),     # 将印(206) 不是信物
                ("TALENT_ITEM_COLOR_MISMATCH", 18, 1, [(23002, 2)]),  # 紫需求给橙
                ("TALENT_PREREQ_NOT_MET", 18, 2, [(23001, 2)]),  # 等级够但前置未满足（前置先于信物校验）
                ("TALENT_ITEM_COUNT_MISMATCH", 18, 1, [(19201, 1)]),
                ("TALENT_ITEM_COUNT_MISMATCH", 18, 1, [(19201, 1), (23001, 2)]),
                ("TALENT_ITEM_COUNT_MISMATCH", 18, 1, [(13001, 2)]),  # 非信物 id 先报 invalid → 见下
                ("ITEM_NOT_ENOUGH", 18, 1, [(23001, 2)]),         # 拥有 1 < 2
                ("TALENT_PREREQ_NOT_MET", 18, 2, [(23002, 2)]),
            ]
            # 13001 不存在：token_quality=0 → TALENT_ITEM_INVALID；修正期望
            cases[9] = ("TALENT_ITEM_INVALID", 18, 1, [(13001, 2)])
            for i, (want, hid, tid, items) in enumerate(cases):
                with self.subTest(i=i, want=want):
                    r = send(hid, tid, items, seq=300 + i)
                    self.assertEqual([x.msg_type for x in r], [1214], [x.note for x in r])
                    self.assertEqual((r[0].error_code, r[0].note), (1, want), [x.note for x in r])
                    self.assertEqual(p.items, base_items)
                    self.assertIsNone(hero.get("talents"))

            # 等级不足：艳后(4) 10 级 < I 的 15 级（即使给正确紫色信物）
            r = send(4, 1, [(19201, 2)], seq=350)
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_LEVEL_NOT_ENOUGH"))
            # 英雄不存在
            r = send(999, 1, [(19201, 2)], seq=351)
            self.assertEqual((r[0].error_code, r[0].note), (1, "HERO_NOT_FOUND"))
            # 非法 traitId（不在官方 HeroTalentTraitConfData 25 个特质内）→ 拒绝
            r = send(18, 1, [(23001, 2)], seq=353, trait=999)
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_TRAIT_INVALID"))
            self.assertEqual(p.items, base_items)
            # 0 数量 → ITEM_INVALID；负数（int32 按 64 位补码解码为大正数）→ 数量不符，均拒绝且不写入
            for bad, want in (([(23001, 0)], "ITEM_INVALID"), ([(23001, -1)], "TALENT_ITEM_COUNT_MISMATCH")):
                r = send(18, 1, bad, seq=352)
                self.assertEqual((r[0].error_code, r[0].note), (1, want))
            self.assertEqual(p.items, base_items)
            self.assertIsNone(hero.get("talents"))

            # 失败后仍可正常激活 I（证明拒绝未破坏状态）：19201×2
            r = send(18, 1, [(19201, 2)], seq=360)
            self.assertEqual([x.msg_type for x in r], [552, 1214], [x.note for x in r])
            self.assertEqual(self._hero_talents(p, 18), ([(1, 1, 0, 1)], False))
            # 已激活后，V（前置 IV 缺）仍 PREREQ（等级 45 足够）
            r = send(18, 5, [(19201, 10)], seq=361)
            self.assertEqual((r[0].error_code, r[0].note), (1, "TALENT_PREREQ_NOT_MET"))


class Round148WeaponEquipPoolTests(unittest.TestCase):
    """Round 148/149（D16）：武器/装备锻造奖池数据链路。

    实机定位：铁匠铺「装备锻造」Menu_EquipageMakeLottery 开页前发 1287 拉取奖池；缺武器池数据时
    报“拉取奖池 服务器下发数据为空”并自关。官方 65535 HeroRecruitGeneralPool 含 10001–10019
    （type20 常驻锻造 / type21 限时锻造），但 1379 热更表原 119 行缺这些行。本类验证：
    - hotfix 表已并入 10001–10019（138 行；119 原行 + 19 武器行；26 心愿池/row500 仍在）；
    - 1288 field 9（常驻：10001/10002 isNeverEnd=1）与 field 10（限时：10003–10019）；
      R149 实机修正：openTimeSpePoint(3) 为**秒**、durationTime(4) 为**小时**（与 TimeLimitRecruitInfo
      同口径），否则客户端把所有锻造池判未开放 → 仍报奖池为空；field9 也补 3/4；
    - 1288 field 1 仍为原 46 条英雄池：R149 实测把 10001–10019 混入 field1 会污染英雄招募页
      （页签全变“坐钓龙泉”、副标题错乱、背景空白）→ 已回退，装备锻造不需要 field1 含武器池；
    - 552 heroRecruit.rookieWeaponPoolInfo(44) 19 条 + totalWeaponRecruitCnt(45) + weaponRecruitGiftCount(48)，
      并随 hero_recruit.weaponRecruit 状态更新。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    def test_equip_pool_hotfix_and_1288_552_fields_round148(self):
        import sys as _sys

        _sys.path.insert(0, os.path.join(os.path.dirname(SERVER_DIR), "analysis"))
        import pbin_rows as _R

        hot = os.path.join(SERVER_DIR, "hotfix", "HeroRecruitGeneralPool_replace.pbin")
        _, rows = _R.load(hot)
        ids = {int(r.get(1, 0) or 0): r for r in rows}
        # R148: 119 原行 + 19 武器池(10001–10019) = 138；R152: + 4 复刻日历池(411/413/511/513) = 142
        self.assertEqual(len(rows), 142)
        self.assertEqual([i for i in sorted(ids) if 10001 <= i <= 10019], list(range(10001, 10020)))
        self.assertEqual({int(ids[i].get(2, 0) or 0) for i in range(10001, 10020)}, {20, 21})
        # 原 119 行（26 心愿池 + row500 英杰池 + 原英雄池）仍全部保留
        self.assertIn(500, ids)
        self.assertEqual(int(ids[500].get(2, 0) or 0), 8)
        for wpid in (351, 361, 367, 373, 385, 539, 376, 330):
            self.assertIn(wpid, ids)
        self.assertEqual(ids[10001].get(12), "善工利器".encode("utf-8") if isinstance(ids[10001].get(12), bytes) else ids[10001].get(12))

        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            now = 1798600000
            # 1288：field1 为 51 条英雄池（R168 +5 复刻池）；field9 = 10001/10002；field10 = 10003–10019
            m = proto.as_dict(hero_recruit.build_time_limit_pool_s2c(now=now, player=p))
            f1_ids = [int(proto.first_varint(proto.as_dict(bytes(x)), 1, 0) or 0) for x in m.get(1, [])]
            self.assertEqual(len(f1_ids), 51, [x for x in f1_ids if x >= 10000])
            self.assertFalse([x for x in f1_ids if 10001 <= x <= 10019])
            f9 = [proto.as_dict(bytes(x)) for x in m.get(9, [])]
            self.assertEqual([int(proto.first_varint(x, 1, 0) or 0) for x in f9], [10001, 10002])
            self.assertTrue(all(int(proto.first_varint(x, 5, 0) or 0) == 1 for x in f9))
            # R149：field9 也带开放时间(秒)/时长(小时)，与 field10 同口径
            self.assertTrue(all(int(proto.first_varint(x, 3, 0) or 0) == now - 3600 for x in f9))
            self.assertTrue(all(int(proto.first_varint(x, 4, 0) or 0) == 720 for x in f9))
            f10 = [proto.as_dict(bytes(x)) for x in m.get(10, [])]
            self.assertEqual([int(proto.first_varint(x, 1, 0) or 0) for x in f10], list(range(10003, 10020)))
            # R149 实机修正：秒/小时（旧实现 now*1000 毫秒 / 30 天秒数 → 客户端判“未开放”）
            self.assertTrue(all(int(proto.first_varint(x, 3, 0) or 0) == now - 3600 for x in f10))
            self.assertTrue(all(int(proto.first_varint(x, 4, 0) or 0) == 720 for x in f10))
            self.assertTrue(all(int(proto.first_varint(x, 5, 0) or 0) == 0 for x in f10))

            # 552 heroRecruit(2)：field44 19 条、field45/48 存在
            ua = proto.as_dict(player_data.build_user_attr(p))
            hinfo = proto.as_dict(proto.first_bytes(ua, 25))
            hr = proto.as_dict(proto.first_bytes(hinfo, 2))
            f44 = [proto.as_dict(bytes(x)) for x in hr.get(44, [])]
            self.assertEqual([int(proto.first_varint(x, 1, 0) or 0) for x in f44], list(range(10001, 10020)))
            self.assertTrue(all(int(proto.first_varint(x, 3, 0) or 0) == 0 for x in f44))
            self.assertEqual(int(proto.first_varint(hr, 45, -1) or 0), 0)
            self.assertEqual(int(proto.first_varint(hr, 48, -1) or 0), 0)
            # 状态联动：写入 weaponRecruit 后 552 反映 recruitCnt/rewardIdSet/total
            p.hero_recruit["weaponRecruit"] = {
                "10001": {"recruitCnt": 5, "rewardIdSet": [200000, 200002]},
                "10003": {"recruitCnt": 2, "rewardIdSet": []},
            }
            ua2 = proto.as_dict(player_data.build_user_attr(p))
            hr2 = proto.as_dict(proto.first_bytes(proto.as_dict(proto.first_bytes(ua2, 25)), 2))
            f44b = [proto.as_dict(bytes(x)) for x in hr2.get(44, [])]
            first = f44b[0]
            self.assertEqual(int(proto.first_varint(first, 1, 0) or 0), 10001)
            self.assertEqual(int(proto.first_varint(first, 3, 0) or 0), 5)
            self.assertEqual([int(x) for x in first.get(4, [])], [200000, 200002])
            third = f44b[2]
            self.assertEqual((int(proto.first_varint(third, 1, 0) or 0), int(proto.first_varint(third, 3, 0) or 0)), (10003, 2))
            self.assertEqual(int(proto.first_varint(hr2, 45, 0) or 0), 7)
            self.assertEqual(int(proto.first_varint(hr2, 48, -1) or 0), 0)
            # 1287→1288 回复仍是 1287 的 1288（含 field9/10）
            r = game_logic.handle_message(state, make_frame(1287, 2, b""))
            self.assertIn(1288, [x.msg_type for x in r])


class Round149EquipForgeTests(unittest.TestCase):
    """Round 149（D16）：铁匠铺「装备锻造」闭环（492 武器池 → 扣材料 → 官方装备集 → 552 heroArmsInfo(190)）。

    实机：装备锻造 Menu_EquipageMakeLottery 填满 10 材料后点「锻造」→ 客户端发 492
    (pool=10001, field12 weaponCostInfo={25032:5, 25031:5}) → 打铁动画 → 锻造台（Menu_EquipageMakeSucc）
    → 顶栏材料扣除 → 铁匠铺「装备列表」显示已获得；跨客户端冷启动保留。
    规则：材料只允许 25031 秘银/25032 白云母（总 10，单种 <=50）；奖励从官方 f78 装备集随机；
    限时池 10003–10019（官方装备集 AOEPBIN 未还原）拒绝且不扣材料。
    """

    POOL_EQUIPS = (200050, 200051, 200052, 200053, 200055, 200056)

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _cost(pairs):
        body = b""
        for iid, num in pairs:
            body += proto.message(1, proto.vint(1, int(iid)) + proto.vint(2, int(num)))
        return body

    def _forge(self, state, pool_id, pairs, pay_mode=4):
        body = (
            proto.vint(1, int(pool_id))
            + proto.vint(2, 1)
            + proto.vint(3, 20)
            + proto.vint(7, 0)
            + proto.vint(8, int(pay_mode))
            + proto.message(12, self._cost(pairs))
        )
        return game_logic.handle_message(state, make_frame(492, 2, body))

    @staticmethod
    def _user_attr(reply):
        root = proto.as_dict(reply.body)
        ra = proto.as_dict(proto.first_bytes(root, 1))
        return proto.as_dict(proto.first_bytes(ra, 1))

    def test_pool_config_round149(self):
        data = equip_forge.load_pools()
        pools = data["pools"]
        self.assertEqual(sorted(int(k) for k in pools), list(range(10001, 10020)))
        for pid in (10001, 10002):
            p = pools[str(pid)]
            self.assertEqual(p["type"], 20)
            self.assertEqual(p["mats"], [25031, 25032])
            self.assertEqual((p["total"], p["maxPerMat"]), (10, 50))
            self.assertEqual(p["equips"], list(self.POOL_EQUIPS))
        self.assertEqual(pools["10001"]["name"], "善工利器")
        self.assertEqual(pools["10002"]["name"], "大匠用材")
        # 10003 起为限时池（f78 空 → 官方装备集在 AOEPBIN，R149 明确拒绝不扣材料）
        self.assertEqual(pools["10003"]["type"], 21)
        self.assertEqual(pools["10003"]["equips"], [])
        self.assertEqual(pools["10003"]["name"], "断玉熔金")
        # 官方装备集名称（HeroArmsConf）
        self.assertEqual(data["arms"]["200052"]["name"], "凌天凤冠")
        self.assertEqual(data["arms"]["200050"]["name"], "百里剑")

    def test_forge_success_consumes_materials_adds_arm_and_552(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 5, "25032": 5, "7003": 150}
            before_silver = int(p.coins.get(str(player_data.COIN_SILVER), 0))
            r = self._forge(state, 10001, [(25032, 5), (25031, 5)])
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(proto.first_varint(proto.as_dict(r[0].body), 10, -1), 4)  # payMode
            # 材料扣除：仅 25031/25032 各 5；不扣银币/其它道具
            self.assertEqual(p.items.get("7003"), 150)
            self.assertNotIn("25031", p.items)
            self.assertNotIn("25032", p.items)
            self.assertEqual(int(p.coins.get(str(player_data.COIN_SILVER), 0)), before_silver)
            # 装备实例：uniqueId=1，confId ∈ 官方 f78 六件
            self.assertEqual(len(p.hero_arms), 1)
            arm = p.hero_arms[0]
            self.assertEqual((arm["uniqueId"], arm["equippedHeroId"]), (1, 0))
            self.assertIn(arm["confId"], self.POOL_EQUIPS)
            self.assertEqual(p.arms_next_uid, 1)
            # 552：userAttr.heroArmsInfo(190) = cleared + arm {1:1, 2:confId}；heroWeaponInfo(152) 空
            ua = self._user_attr(r[1])
            arms = proto.as_dict(proto.first_bytes(ua, 190))
            self.assertEqual(int(proto.first_varint(arms, 4001, 0) or 0), 1)
            entries = [proto.as_dict(bytes(x)) for x in arms.get(1, [])]
            self.assertEqual(len(entries), 1)
            self.assertEqual(
                (int(proto.first_varint(entries[0], 1)), int(proto.first_varint(entries[0], 2))),
                (1, arm["confId"]),
            )
            self.assertIn(152, ua)
            # 552 heroRecruit：44 pool=10001 recruitCnt=1；45=1；48=1
            hr = proto.as_dict(proto.first_bytes(proto.as_dict(proto.first_bytes(ua, 25)), 2))
            f44 = [proto.as_dict(bytes(x)) for x in hr.get(44, [])]
            first = f44[0]
            self.assertEqual(
                (int(proto.first_varint(first, 1)), int(proto.first_varint(first, 3))), (10001, 1)
            )
            self.assertEqual(int(proto.first_varint(hr, 45, -1)), 1)
            self.assertEqual(int(proto.first_varint(hr, 48, -1)), 1)
            # 存档：重新加载后 hero_arms/状态保留；重登 552 仍带装备
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][0]["confId"], arm["confId"])
            store2 = player_data.PlayerStore(tmp)
            p2 = store2.get_or_create(p.uid, p.openid)
            ua2 = proto.as_dict(player_data.build_user_attr(p2))
            arms2 = proto.as_dict(proto.first_bytes(ua2, 190))
            self.assertEqual(len(arms2.get(1, [])), 1)
            self.assertEqual(int(proto.first_varint(proto.as_dict(bytes(arms2[1][0])), 2)), arm["confId"])

    def test_forge_second_arm_and_ratios(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 30, "25032": 30}
            # Round 172 起重复装备会转为碎片：固定两次不同装备（200050/200051）避免随机重复导致
            # 第二次不新增实例（原测试未固定随机数，R173 回归时命中过偶发失败）。
            with mock.patch.object(equip_forge.random, "choice", side_effect=[200050, 200051]):
                # 第一次 5+5（10001）
                self.assertEqual(
                    [x.msg_type for x in self._forge(state, 10001, [(25031, 5), (25032, 5)])], [493, 552]
                )
                # 第二次 10+0（单种 10 个合法，<=50）走 10002；uniqueId 递增
                r2 = self._forge(state, 10002, [(25031, 10)])
            self.assertEqual([x.msg_type for x in r2], [493, 552], [x.note for x in r2])
            self.assertEqual(p.items.get("25031"), 15)
            self.assertEqual(p.items.get("25032"), 25)
            self.assertEqual([a["uniqueId"] for a in p.hero_arms], [1, 2])
            self.assertTrue(all(a["confId"] in self.POOL_EQUIPS for a in p.hero_arms))
            # 552 field44：10001=1, 10002=1；45=2；48=2
            ua = self._user_attr(r2[1])
            hr = proto.as_dict(proto.first_bytes(proto.as_dict(proto.first_bytes(ua, 25)), 2))
            f44 = [proto.as_dict(bytes(x)) for x in hr.get(44, [])]
            self.assertEqual(int(proto.first_varint(f44[0], 3)), 1)
            self.assertEqual(int(proto.first_varint(f44[1], 3)), 1)
            self.assertEqual(int(proto.first_varint(hr, 45, -1)), 2)
            self.assertEqual(int(proto.first_varint(hr, 48, -1)), 2)
            # 552 heroArmsInfo(190)：两条实例
            arms = proto.as_dict(proto.first_bytes(ua, 190))
            self.assertEqual(len(arms.get(1, [])), 2)

    def test_forge_rejections_do_not_deduct(self):
        cases = [
            ("ITEM_NOT_ENOUGH", 10001, [(25031, 6), (25032, 4)], {"25031": 5, "25032": 4}),
            ("MATERIAL_TOTAL_MISMATCH", 10001, [(25031, 4), (25032, 4)], {"25031": 4, "25032": 4}),
            ("BAD_MATERIAL", 10001, [(25031, 5), (25033, 5)], {"25031": 5, "25033": 5}),
            ("MATERIAL_OVER_LIMIT", 10001, [(25031, 51)], {"25031": 55}),
            ("LIMITED_POOL_NOT_RESTORED", 10003, [(25031, 5), (25032, 5)], {"25031": 5, "25032": 5}),
            ("UNKNOWN_POOL", 10020, [(25031, 5), (25032, 5)], {"25031": 5, "25032": 5}),
            ("NO_MATERIAL", 10001, [], {"25031": 5, "25032": 5}),
        ]
        for err, pool, pairs, items in cases:
            with self.subTest(err=err, pool=pool):
                with tempfile.TemporaryDirectory() as tmp:
                    store, state, p = self._login(tmp)
                    p.items = dict(items)
                    r = self._forge(state, pool, pairs)
                    self.assertEqual(r[0].msg_type, 493)
                    self.assertEqual((r[0].error_code, r[0].note), (1, err))
                    self.assertEqual(len(r), 1)
                    self.assertEqual(p.items, items)  # 不扣材料
                    self.assertEqual(p.hero_arms, [])
                    self.assertEqual(p.arms_next_uid, 0)


class Round150EquipForgeCraftTests(unittest.TestCase):
    """Round 150（D16 锻造工艺）：锻造五次（492 recruitType=2）+ 快速锻造（field13）+ 自动分解稀有碎片（field11）。

    实抓 492（r2388/r2389，三项工艺全开 + 快速填充 25+25）：
    `08914e18144004680158013800100262100a06101908c8c3010a06101908c7c301`
    = {1:10001, 3:20, 8:4, 13:1(快速锻造), 11:1(自动分解稀有碎片), 7:0, 2:2(锻造五次),
       12:[{25032:25},{25031:25}]}。勾选锻造五次后 UI 材料需求 0/10→0/50，快速填充 25+25=50/50，
    按钮变「锻造五次」。服务端：x5 时总材料/上限/扣除/装备数/进度均按 5 倍；快速锻造即时返回；
    常驻池 f78 六件全 q4（无稀有蓝装）→ 自动分解不触发。
    """

    POOL_EQUIPS = (200050, 200051, 200052, 200053, 200055, 200056)

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _cost(pairs):
        body = b""
        for iid, num in pairs:
            body += proto.message(1, proto.vint(1, int(iid)) + proto.vint(2, int(num)))
        return body

    def _forge(self, state, pool_id, pairs, *, recruit_type=1, fast=False, auto_decomp=False):
        body = (
            proto.vint(1, int(pool_id))
            + proto.vint(2, int(recruit_type))
            + proto.vint(3, 20)
            + proto.vint(7, 0)
            + proto.vint(8, 4)
            + proto.vint(11, 1 if auto_decomp else 0)
            + proto.vint(13, 1 if fast else 0)
            + proto.message(12, self._cost(pairs))
        )
        return game_logic.handle_message(state, make_frame(492, 2, body))

    @staticmethod
    def _user_attr(reply):
        root = proto.as_dict(reply.body)
        ra = proto.as_dict(proto.first_bytes(root, 1))
        return proto.as_dict(proto.first_bytes(ra, 1))

    def test_forge_five_times_with_craft_flags_round150(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 60, "25032": 60}
            r = self._forge(
                state, 10001, [(25032, 25), (25031, 25)], recruit_type=2, fast=True, auto_decomp=True
            )
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            # 一次扣 50 材料（25+25），剩 35+35
            self.assertEqual((p.items.get("25031"), p.items.get("25032")), (35, 35))
            # Round 172（官方碎片转化）：本批 5 次锻造中，首次获得的 confId 生成新装备，重复的转为
            # 对应装备碎片 → 新装备数 + 碎片数 == 5，且装备 confId 不重复、∈ 官方六件。
            armed = len(p.hero_arms)
            frags_total = sum(
                int(v or 0) for k, v in p.items.items() if str(k) not in ("25031", "25032") and int(k) >= 211000
            )
            self.assertEqual(armed + frags_total, 5)
            self.assertGreaterEqual(armed, 1)
            confs = [a["confId"] for a in p.hero_arms]
            self.assertEqual(len(confs), len(set(confs)))  # 无重复实例
            self.assertEqual([a["uniqueId"] for a in p.hero_arms], list(range(1, armed + 1)))
            self.assertTrue(all(c in self.POOL_EQUIPS for c in confs))
            self.assertEqual(p.arms_next_uid, armed)
            # 552：190 与新装备数一致；44 recruitCnt=5；45=5；48=5（进度按锻造次数）
            ua = self._user_attr(r[1])
            arms = proto.as_dict(proto.first_bytes(ua, 190))
            entries = [proto.as_dict(bytes(x)) for x in arms.get(1, [])]
            self.assertEqual(len(entries), armed)
            self.assertEqual(
                [(int(proto.first_varint(e, 1)), int(proto.first_varint(e, 2))) for e in entries],
                [(a["uniqueId"], a["confId"]) for a in p.hero_arms],
            )
            hr = proto.as_dict(proto.first_bytes(proto.as_dict(proto.first_bytes(ua, 25)), 2))
            f44 = [proto.as_dict(bytes(x)) for x in hr.get(44, [])]
            self.assertEqual(int(proto.first_varint(f44[0], 3)), 5)
            self.assertEqual(int(proto.first_varint(hr, 45, -1)), 5)
            self.assertEqual(int(proto.first_varint(hr, 48, -1)), 5)
            # 存档持久化（新装备 + 碎片）
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(len(saved["hero_arms"]), armed)
            self.assertEqual(saved["hero_arms"][-1]["uniqueId"], armed)
            self.assertEqual(
                sum(int(v or 0) for k, v in saved["items"].items() if int(k) >= 211000), frags_total
            )

    def test_forge_five_times_rejects_and_single_still_works_round150(self):
        # x5：材料总数须 50；不足不扣
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 30, "25032": 30}
            r = self._forge(state, 10001, [(25031, 15), (25032, 15)], recruit_type=2)
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (493, 1, "MATERIAL_TOTAL_MISMATCH"))
            self.assertEqual(p.items, {"25031": 30, "25032": 30})
            self.assertEqual(p.hero_arms, [])
        # x5 材料总数 50 但库存不足（25032 只有 20）
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 40, "25032": 20}
            r = self._forge(state, 10001, [(25031, 25), (25032, 25)], recruit_type=2)
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (493, 1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(p.items, {"25031": 40, "25032": 20})
        # 单次（recruitType=1）仍走 10 材料：不受 x5 改动影响
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 10, "25032": 10}
            r = self._forge(state, 10002, [(25031, 5), (25032, 5)], recruit_type=1, fast=True)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            self.assertEqual((p.items.get("25031"), p.items.get("25032")), (5, 5))
            self.assertEqual(len(p.hero_arms), 1)
            ua = self._user_attr(r[1])
            hr = proto.as_dict(proto.first_bytes(proto.as_dict(proto.first_bytes(ua, 25)), 2))
            self.assertEqual(int(proto.first_varint(hr, 45, -1)), 1)
        # 预留：recruitType=3 → 10 次（总材料 100）
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 100, "25032": 100}
            r = self._forge(state, 10001, [(25031, 50), (25032, 50)], recruit_type=3)
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            # Round 172（官方碎片转化）：池 10001 仅 6 件装备，重复获取转为对应装备碎片
            # → 新增装备实例 ≤6，其余次数为碎片（装备数 + 碎片数 == 10）。
            frags_total = sum(
                int(v or 0)
                for k, v in p.items.items()
                if str(k) not in ("25031", "25032") and int(k) >= 211000
            )
            self.assertEqual(len(p.hero_arms) + frags_total, 10)
            self.assertLessEqual(len(p.hero_arms), 6)
            self.assertGreaterEqual(len(p.hero_arms), 1)
            self.assertEqual((p.items.get("25031"), p.items.get("25032")), (50, 50))


class Round151ShowTimeArmsTests(unittest.TestCase):
    """Round 151（D16）：装备 3D 展示轮询 3989 GetShowTimeArms → 3990 {1: repeated int32 armsId}。

    实机：R150 窗口客户端在装备列表/详情/锻造场景轮询 3989 共 180 次，服务端原回 generic-empty
    （无 armsId）→ 客户端 `WeaponSceneCtrl.GetWeaponModel` 报错、3D 展示为占位铁砧。
    本轮按已拥有装备回 confId（去重、获得顺序）；无装备时回空列表。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _ids(reply):
        raw = proto.first_bytes(proto.as_dict(reply.body), 1)
        if not raw:
            return []
        out = []
        i = 0
        while i < len(raw):
            val, i = proto.read_varint(raw, i)
            out.append(val)
        return out

    def test_show_time_arms_empty_and_owned_round151(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # 无装备 → 3990 空
            r = game_logic.handle_message(state, make_frame(3989, 2, b""))
            self.assertEqual([x.msg_type for x in r], [3990])
            self.assertEqual(self._ids(r[0]), [])
            # 注入 3 件（含重复 confId）→ 去重保持获得顺序
            p.hero_arms = [
                {"uniqueId": 1, "confId": 200052, "equippedHeroId": 0},
                {"uniqueId": 2, "confId": 200050, "equippedHeroId": 0},
                {"uniqueId": 3, "confId": 200052, "equippedHeroId": 0},
                {"uniqueId": 4, "confId": 200055, "equippedHeroId": 0},
            ]
            r = game_logic.handle_message(state, make_frame(3989, 3, b""))
            self.assertEqual([x.msg_type for x in r], [3990])
            self.assertEqual(self._ids(r[0]), [200052, 200050, 200055])
            self.assertEqual(r[0].error_code, 0)
            # 与 552 heroArmsInfo(190) 数据一致（同源 p.hero_arms）
            ua = proto.as_dict(player_data.build_user_attr(p))
            arms = proto.as_dict(proto.first_bytes(ua, 190))
            self.assertEqual(len(arms.get(1, [])), 4)


class Round159EquipArmsTests(unittest.TestCase):
    """Round 159（D16）：装备穿戴 EquipArms 3620 → 3621 + 552 联动。

    实机：英雄页「尚无天赋」横幅右侧装备槽（剑形 +，30 级解锁）→ Menu_Equipage（英雄上下文）
    → 右下「装配」→ 实抓 3620 body `10020812` = {1: heroId=18 曹操, 2: uniqueId=2 百里剑}。
    服务端规则（自建 ⚠️）：英雄等级 ≥ 30；每名英雄同时仅一件装备（旧装备自动卸下）；
    目标装备若在别的英雄身上直接改绑；成功回 3621（空 ack）+ RootAttrNtf，552 下发
    heroArmsInfo(190) 的 equippedHeroId(3) 与 proto_Hero 的 48/68/74 装备 uid。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _equip(state, hero_id, uid):
        body = proto.vint(1, hero_id) + proto.vint(2, uid)
        return game_logic.handle_message(state, make_frame(3620, 10, body))

    @staticmethod
    def _hero_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        hi = proto.as_dict(proto.first_bytes(ua, 25))
        out = {}
        for raw in hi.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return out

    @staticmethod
    def _arm_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        arms = proto.as_dict(proto.first_bytes(ua, 190))
        out = {}
        for raw in arms.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return out

    def _prep(self, p):
        for h in p.heroes:
            if int(h.get("id", 0)) in (18, 14):
                h["level"] = 30
            if int(h.get("id", 0)) == 4:
                h["level"] = 10
        p.hero_arms = [
            {"uniqueId": 1, "confId": 200052, "equippedHeroId": 0},
            {"uniqueId": 2, "confId": 200050, "equippedHeroId": 0},
            {"uniqueId": 3, "confId": 200051, "equippedHeroId": 0},
        ]

    def test_equip_arms_basic_and_552_round159(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            r = self._equip(state, 18, 2)
            self.assertEqual([x.msg_type for x in r], [3621, 552])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            # 存档：装备归 曹操(18)
            self.assertEqual(int(p.hero_arms[1]["equippedHeroId"]), 18)
            self.assertEqual(int(p.hero_arms[0]["equippedHeroId"]), 0)
            self.assertEqual(int(p.hero_arms[2]["equippedHeroId"]), 0)
            reloaded = store.reload(int(p.uid))
            self.assertEqual(int(reloaded.hero_arms[1]["equippedHeroId"]), 18)
            # 552 heroArmsInfo(190)：uid 2 的 equippedHeroId(3)=18，其余无 field3
            am = self._arm_map(p)
            self.assertEqual([int(x) for x in am[2].get(3, [])], [18])
            self.assertNotIn(3, am[1])
            self.assertNotIn(3, am[3])
            # 552 heroInfo：曹操 48/68/74 均 = 2；孙武(14) 未穿戴无 74
            hm = self._hero_map(p)
            for f in (48, 68, 74):
                self.assertEqual([int(x) for x in hm[18].get(f, [])], [2], (f, hm[18].get(f)))
            self.assertEqual([int(x) for x in hm[14].get(74, [])], [0])

    def test_equip_arms_replace_move_and_reject_round159(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            self._equip(state, 18, 2)
            # 同英雄换装：旧装备自动卸下
            r = self._equip(state, 18, 3)
            self.assertEqual([x.msg_type for x in r], [3621, 552])
            self.assertEqual(int(p.hero_arms[1]["equippedHeroId"]), 0)
            self.assertEqual(int(p.hero_arms[2]["equippedHeroId"]), 18)
            hm = self._hero_map(p)
            self.assertEqual([int(x) for x in hm[18].get(74, [])], [3])
            # 改绑到孙武(14)：曹操的装备字段清空
            r = self._equip(state, 14, 3)
            self.assertEqual([x.msg_type for x in r], [3621, 552])
            self.assertEqual(int(p.hero_arms[2]["equippedHeroId"]), 14)
            hm = self._hero_map(p)
            self.assertEqual([int(x) for x in hm[14].get(74, [])], [3])
            self.assertEqual([int(x) for x in hm[18].get(74, [])], [0])
            self.assertEqual([int(x) for x in hm[18].get(68, [])], [0])
            # 拒绝：未知英雄 / 未知装备 / 等级不足（10 < 30）→ 仅 3621 errorCode=1，不改存档
            for hero_id, uid, code in ((999, 3, "HERO_NOT_FOUND"), (14, 999, "ARM_NOT_FOUND"), (4, 1, "HERO_LEVEL_LOCKED")):
                r = self._equip(state, hero_id, uid)
                self.assertEqual([x.msg_type for x in r], [3621], (hero_id, uid))
                self.assertEqual(r[0].error_code, 1, (hero_id, uid))
                self.assertEqual(r[0].body, b"")
            self.assertEqual(int(p.hero_arms[2]["equippedHeroId"]), 14)
            self.assertEqual(int(p.hero_arms[0]["equippedHeroId"]), 0)
            self.assertNotIn("last_equip_arm_id", next(h for h in p.heroes if int(h["id"]) == 4))

    def test_equip_arms_unequip_round160(self):
        """Round 160：卸下装备同样走 3620 —— 实抓「卸下」body `10000812` = {1:heroId=18, 2:uniqueId=0}。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            self._equip(state, 18, 2)
            r = game_logic.handle_message(state, make_frame(3620, 11, proto.vint(1, 18) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [3621, 552])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            self.assertEqual(int(p.hero_arms[1]["equippedHeroId"]), 0)
            self.assertNotIn("last_equip_arm_id", next(h for h in p.heroes if int(h["id"]) == 18))
            hm = self._hero_map(p)
            for f in (48, 68, 74):
                self.assertEqual([int(x) for x in hm[18].get(f, [])], [0], f)
            am = self._arm_map(p)
            self.assertNotIn(3, am[2])
            # 卸下后可再次穿戴
            r = self._equip(state, 18, 2)
            self.assertEqual([x.msg_type for x in r], [3621, 552])
            self.assertEqual(int(p.hero_arms[1]["equippedHeroId"]), 18)
            # 未穿戴英雄再卸下：成功且无副作用
            r = game_logic.handle_message(state, make_frame(3620, 12, proto.vint(1, 14) + proto.vint(2, 0)))
            self.assertEqual([x.msg_type for x in r], [3621, 552])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(int(p.hero_arms[1]["equippedHeroId"]), 18)

    def test_reset_arms_round161(self):
        """Round 161：装备重置 3659（实抓 body `0802` = {1: armsId=2}）→ 3660 itemRet/itemRetRefining + 清空培养字段。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            p.hero_arms[1]["refiningInfo"] = {
                "curNodeId": 101,
                "unlockedNodeId": [101],
                "usingCoreInfo": [{"nodeId": 101, "coreItemInfo": [{"itemId": 25034, "num": 1}]}],
            }
            p.hero_arms[1]["curveInfo"] = {"totalCurveCosts": [{"itemId": 25035, "num": 2}]}
            p.hero_arms[1]["attrGroup"] = [{"attGroupId": 1, "attId": 1}]
            before34 = int(p.items.get("25034", 0) or 0)
            before35 = int(p.items.get("25035", 0) or 0)
            r = game_logic.handle_message(state, make_frame(3659, 30, proto.vint(1, 2)))
            self.assertEqual([x.msg_type for x in r], [3660, 552])
            self.assertEqual(r[0].error_code, 0)
            b = proto.as_dict(r[0].body)
            ret = proto.as_dict(proto.first_bytes(b, 1))
            ref = proto.as_dict(proto.first_bytes(b, 2))

            def items_of(arr):
                out = {}
                for raw in arr.get(1, []):
                    m = proto.as_dict(bytes(raw))
                    out[int(proto.first_varint(m, 1))] = int(proto.first_varint(m, 2))
                return out

            self.assertEqual(items_of(ret), {25035: 2})
            self.assertEqual(items_of(ref), {25034: 1})
            arm = p.hero_arms[1]
            for k in ("refiningInfo", "curveInfo", "attrGroup", "stoneInfo"):
                self.assertNotIn(k, arm, k)
            self.assertEqual(int(p.items.get("25034", 0) or 0), before34 + 1)
            self.assertEqual(int(p.items.get("25035", 0) or 0), before35 + 2)
            # 552 下发：uid2 不再带 refiningInfo(7)/attrGroup(6)
            am = self._arm_map(p)
            self.assertNotIn(7, am[2])
            self.assertNotIn(6, am[2])
            reloaded = store.reload(int(p.uid))
            self.assertNotIn("refiningInfo", reloaded.hero_arms[1])
            # 未知装备 → 仅 3660 errorCode=1，不改存档
            r = game_logic.handle_message(state, make_frame(3659, 31, proto.vint(1, 999)))
            self.assertEqual([x.msg_type for x in r], [3660])
            self.assertEqual(r[0].error_code, 1)

    def test_hero_arms_refining_attrgroup_emitted_round162(self):
        """Round 162：552 heroArmsInfo(190) 下发 attrGroup(6) 与 refiningInfo(7)（含 usingCoreInfo(3)）；unlockedNodeId 容错 int。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            p.hero_arms[1]["refiningInfo"] = {
                "curNodeId": 101,
                "unlockedNodeId": 101,  # 容错：int 视作单元素
                "usingCoreInfo": [{"nodeId": 101, "coreItemInfo": [{"itemId": 25034, "num": 1}]}],
            }
            p.hero_arms[1]["attrGroup"] = [{"attGroupId": 1, "attId": 10101}, {"attGroupId": 1, "attId": 10102}]
            am = self._arm_map(p)
            ag = [proto.as_dict(bytes(x)) for x in am[2].get(6, [])]
            self.assertEqual(
                [(int(proto.first_varint(x, 1)), int(proto.first_varint(x, 2))) for x in ag],
                [(1, 10101), (1, 10102)],
            )
            ri = proto.as_dict(proto.first_bytes(am[2], 7))
            self.assertEqual(int(proto.first_varint(ri, 1)), 101)
            self.assertEqual([int(x) for x in ri.get(2, [])], [101])
            ui = proto.as_dict(proto.first_bytes(ri, 3))
            self.assertEqual(int(proto.first_varint(ui, 1)), 101)
            ci = proto.as_dict(proto.first_bytes(ui, 2))
            self.assertEqual((int(proto.first_varint(ci, 1)), int(proto.first_varint(ci, 2))), (25034, 1))


class Round152ReplicaCalendarPoolTests(unittest.TestCase):
    """Round 152（D10 复刻日历/奖池推荐）：热更表补齐复刻日历时间线引用的 4 个缺失官方池行。

    复刻日历 PopupBox_ReplicaCalendar 由官方 RecruitTimeLinePreview 驱动：
      row1（绝对档期）f3 = [511,512,513] → 争锋集结2 / 决胜千里 / 照夜明玉
      row2（相对档期）f3 = [411,412,413] → 争锋集结1 / 四海月明 / 机算无遗
    1379 热更表（R148 后 138 行）原只含 412/512；缺 411/413/511/513 时点「奖池推荐」
    （Menu_HeroLotteryReward）报 `lotteryCfg nil`。R152 追加官方 65535 原始 4 行 → 142 行。
    """

    REPLICA = {
        411: "争锋集结1",
        412: "四海月明",
        413: "机算无遗",
        511: "争锋集结2",
        512: "决胜千里",
        513: "照夜明玉",
    }

    def test_hotfix_contains_replica_calendar_pools_round152(self):
        import sys as _sys

        _sys.path.insert(0, os.path.join(os.path.dirname(SERVER_DIR), "analysis"))
        import pbin_rows as _R

        hot = os.path.join(SERVER_DIR, "hotfix", "HeroRecruitGeneralPool_replace.pbin")
        _, rows = _R.load(hot)
        ids = {int(r.get(1, 0) or 0): r for r in rows}
        # 142 = R148 的 138（119 原行 + 19 武器池）+ R152 的 4 复刻池
        self.assertEqual(len(rows), 142)
        for pid, name in self.REPLICA.items():
            self.assertIn(pid, ids, f"复刻日历池 {pid} 缺失")
            self.assertEqual(int(ids[pid].get(2, 0) or 0), 4)  # type 4 复刻/自选类
            raw = ids[pid].get(12)
            nm = raw.decode("utf-8") if isinstance(raw, bytes) else raw
            self.assertEqual(nm, name, f"池 {pid} 名称不符")
        # R148 的 10001–10019 武器池、500 英杰池、26 心愿池代表行仍保留
        self.assertEqual([i for i in sorted(ids) if 10001 <= i <= 10019], list(range(10001, 10020)))
        for keep in (500, 351, 361, 367, 373, 385, 539, 376, 330, 600, 201, 202, 203):
            self.assertIn(keep, ids)
        # 复刻池 6 个 id 全部在表内（复刻日历两档 3+3）
        self.assertTrue(all(pid in ids for pid in self.REPLICA))


class Round176CurveTests(unittest.TestCase):
    """Round 176/177（D16 雕纹 Curve）：StartCurve 3649→3650 + 552 curveInfo(4)；CurvePoint 3653→3654。

    实机：装备详情「雕纹」→ PopupBox_EquipageCarveExchange（消耗 熔火石100+乌金陨铁20/进入雕纹）→
    实抓 `3649 body=2 0801`；响应顺序须 **[552, 3650]**（先 552 再 3650：客户端收到 3650 立即打开
    Menu_EquipageCarve 读 arm.curveInfo.currentCurve.mapId，顺序反了 pointCfg nil）。
    实抓 `3653 body=6 10efa4060801`（{1:1, 2:103023}）；3654 {1:success, 2:curveEnd}。
    自建 ⚠️：地图随机 1..12、赠 13~20 刀（maxPenNum=20）、消耗=CostConfData 品质行+curveTimes 档。
    R177 实机修复（客户端 r176mem 脚本反汇编定位）：
    - `Pan_EquipageCarveItem:78 attr nil` → pointState 必须在地图开始时写入**全部节点**（state=0 +
      预计算 effect），供 RefreshCarveMap 第三轮 SetNetData/SetEndAttrData 初始化各节点 `self.attr`；
    - `Menu_EquipageCarve.lua:442 itemCtrlData nil`/`:453` → `InitCarveArrts(equipData.attrGroup)`
      按 attrGroup 建属性行 `carveItemCtrl[attId]`/`curattrs[attId]`；故 StartCurve 同时写
      `attrGroup(6)` = 4 行 `{attGroupId:1..4, attId: q*10000+101/102/201/301}`（品质 4 → 40101/40102/
      40201/40301），552 下发后 RefreshTotalEffect 可定位属性行。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _arm_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        arms = proto.as_dict(proto.first_bytes(ua, 190))
        out = {}
        for raw in arms.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return out

    def _prep(self, p, items=None):
        p.hero_arms = [{"uniqueId": 1, "confId": 200050, "equippedHeroId": 0}]
        p.arms_next_uid = 2
        p.items = dict(items or {"25034": 1300, "25035": 300, "25036": 50})

    def _start(self, state, seq=36, body=None):
        with mock.patch.object(equip_curve.random, "choice", return_value="11"), mock.patch.object(
            equip_curve.random, "randint", return_value=15
        ):
            return game_logic.handle_message(
                state, make_frame(3649, seq, bytes.fromhex("0801") if body is None else body)
            )

    def test_start_curve_map_and_curveinfo_round176(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            r = self._start(state)
            # 顺序 [552, 3650]：先下发 curveInfo 再回 mapId
            self.assertEqual([x.msg_type for x in r], [552, 3650], [x.note for x in r])
            self.assertEqual((r[0].error_code, r[1].error_code), (0, 0))
            b = proto.as_dict(r[1].body)
            self.assertEqual([int(x) for x in b.get(2, [])], [11])  # mapId
            ci = p.hero_arms[0]["curveInfo"]
            self.assertEqual(ci["curveTimes"], 1)
            cur = ci["currentCurve"]
            self.assertEqual((cur["mapId"], cur["penNum"], cur["maxPenNum"]), (11, 15, 20))
            # R177 根因修复：StartCurve 写入地图全部 19 个节点（state=0 + 预计算 effect），
            # 客户端 RefreshCarveMap 第三轮据此调用 SetNetData/SetEndAttrData 初始化 self.attr。
            self.assertEqual(len(cur["pointState"]), 19)
            ps0 = {s["pointId"]: s for s in cur["pointState"]}
            self.assertEqual(ps0[111011]["state"], 0)
            self.assertEqual(ps0[111011]["effect"], [])
            self.assertEqual(ps0[111021]["state"], 0)
            self.assertEqual(ps0[111021]["effect"][0]["attId"], 40201)
            self.assertEqual(ps0[111091]["state"], 0)  # 终点 kind=2 也带预计算 effect（4 项）
            self.assertEqual(len(ps0[111091]["effect"]), 4)
            self.assertEqual(cur["effect"]["attrs"], [])
            self.assertEqual(ci["totalEffect"]["attrs"], [])
            # R177：attrGroup(6) 4 行属性组（品质 4 → 40101/40102/40201/40301），Menu_EquipageCarve
            # InitCarveArrts 据此建 carveItemCtrl[attId] 与 curattrs[attId]。
            self.assertEqual(
                p.hero_arms[0]["attrGroup"],
                [
                    {"attGroupId": 1, "attId": 40101},
                    {"attGroupId": 2, "attId": 40102},
                    {"attGroupId": 3, "attId": 40201},
                    {"attGroupId": 4, "attId": 40301},
                ],
            )
            self.assertEqual(
                ci["totalCurveCosts"],
                [{"itemId": 25034, "num": 100}, {"itemId": 25035, "num": 20}],
            )
            # 扣 熔火石100 + 乌金陨铁20；青石刻刀不扣（虚拟 penNum）
            self.assertEqual(
                (int(p.items["25034"]), int(p.items["25035"]), int(p.items["25036"])), (1200, 280, 50)
            )
            # 552 heroArmsInfo(190) 的 curveInfo(4)：currentCurve.mapId=11/penNum=15/maxPenNum=20
            am = self._arm_map(p)
            ci_d = proto.as_dict(proto.first_bytes(am[1], 4))
            self.assertEqual(int(proto.first_varint(ci_d, 2)), 1)  # curveTimes
            cur_d = proto.as_dict(proto.first_bytes(ci_d, 5))
            self.assertEqual(int(proto.first_varint(cur_d, 1)), 11)
            self.assertEqual(int(proto.first_varint(cur_d, 5)), 15)
            self.assertEqual(int(proto.first_varint(cur_d, 7)), 20)
            ag_d = [proto.as_dict(bytes(x)) for x in am[1].get(6, [])]
            self.assertEqual(
                [(int(proto.first_varint(g, 1)), int(proto.first_varint(g, 2))) for g in ag_d],
                [(1, 40101), (2, 40102), (3, 40201), (4, 40301)],
            )
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][0]["curveInfo"]["currentCurve"]["mapId"], 11)
            self.assertEqual(len(saved["hero_arms"][0]["attrGroup"]), 4)
            self.assertEqual(int(saved["items"]["25034"]), 1200)
            # 进行中再次 3649 → CURVE_IN_PROGRESS，不扣材料
            r = game_logic.handle_message(state, make_frame(3649, 37, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [3650])
            self.assertEqual((r[0].error_code, r[0].note), (1, "CURVE_IN_PROGRESS"))
            self.assertEqual(int(p.items["25034"]), 1200)
        # 材料不足：不扣、不写 curveInfo
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p, {"25034": 99, "25035": 300})
            r = self._start(state)
            self.assertEqual([x.msg_type for x in r], [3650])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertNotIn("curveInfo", p.hero_arms[0])
            self.assertEqual((int(p.items["25034"]), int(p.items["25035"])), (99, 300))

    def test_curve_point_activate_and_rejections_round176(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            r = self._start(state)
            self.assertEqual([x.msg_type for x in r], [552, 3650])
            # 111021 pre=[111011]；实抓 3653 {1:1, 2:pointId}
            r = game_logic.handle_message(
                state, make_frame(3653, 37, proto.vint(1, 1) + proto.vint(2, 111021))
            )
            self.assertEqual([x.msg_type for x in r], [3654, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            b = proto.as_dict(r[0].body)
            self.assertEqual([int(x) for x in b.get(1, [])], [1])  # success
            self.assertNotIn(2, b)  # 未到终点
            cur = p.hero_arms[0]["curveInfo"]["currentCurve"]
            self.assertEqual(cur["penNum"], 14)
            ps = {s["pointId"]: s for s in cur["pointState"]}
            self.assertEqual(len(cur["pointState"]), 19)
            self.assertEqual((ps[111011]["state"], ps[111021]["state"]), (0, 1))
            self.assertEqual(ps[111091]["state"], 0)
            act = ps[111021]
            self.assertEqual(act["succAddition"], 0)
            self.assertEqual(len(act["effect"]), 1)
            self.assertEqual(act["effect"][0]["attId"], 40201)  # q4 组1(4xxxx)+attrBits[3](武力防御)
            self.assertGreater(act["effect"][0]["attVal"], 0)
            tot = p.hero_arms[0]["curveInfo"]["totalEffect"]["attrs"]
            self.assertEqual(tot, act["effect"])  # 仅汇总已激活节点(state=1)
            self.assertEqual(int(p.items["25036"]), 50)  # 青石刻刀虚拟计数，不扣道具
            # 552 下发: pointState 两条 + penNum=14 + totalEffect
            am = self._arm_map(p)
            ci_d = proto.as_dict(proto.first_bytes(am[1], 4))
            cur_d = proto.as_dict(proto.first_bytes(ci_d, 5))
            self.assertEqual(int(proto.first_varint(cur_d, 5)), 14)
            self.assertEqual(len(cur_d.get(2, [])), 19)
            tot_d = proto.as_dict(proto.first_bytes(ci_d, 3))
            a_d = proto.as_dict(bytes(tot_d[2][0]))
            self.assertEqual(int(proto.first_varint(a_d, 1)), 40201)
            # 拒绝：未解锁节点(终点 111091)、已激活、未知节点、无刀
            before = (copy.deepcopy(p.hero_arms), copy.deepcopy(p.items))
            for pid, code in (
                (111091, "POINT_LOCKED"),
                (111021, "POINT_ALREADY_ACTIVE"),
                (999999, "POINT_NOT_FOUND"),
            ):
                r = game_logic.handle_message(
                    state, make_frame(3653, 38, proto.vint(1, 1) + proto.vint(2, pid))
                )
                self.assertEqual([x.msg_type for x in r], [3654], (pid, [x.note for x in r]))
                self.assertEqual((r[0].error_code, r[0].note), (1, code), pid)
            self.assertEqual((p.hero_arms, p.items), before)
            p.hero_arms[0]["curveInfo"]["currentCurve"]["penNum"] = 0
            r = game_logic.handle_message(
                state, make_frame(3653, 41, proto.vint(1, 1) + proto.vint(2, 111031))
            )
            self.assertEqual([x.msg_type for x in r], [3654])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NO_PEN"))
            # 未开始雕纹的 arm：NO_CURVE
            p.hero_arms.append({"uniqueId": 2, "confId": 200051, "equippedHeroId": 0})
            r = game_logic.handle_message(
                state, make_frame(3653, 42, proto.vint(1, 2) + proto.vint(2, 111021))
            )
            self.assertEqual([x.msg_type for x in r], [3654])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NO_CURVE"))

    def test_curve_chain_or_pre_and_curve_end_round177(self):
        """R177：prePoint 为“任一前置”（客户端 lastActivePointId ∈ pre），图 2 链路可走到终点。

        实机（22:46–22:47 map 9）：走到 109051 后点 109061（pre=[109051,109052]）客户端放行发出
        3653，但服务端旧 `all(pre)` 规则回 POINT_LOCKED（弹窗 protoId:3653 errorCode:1）。反汇编
        `RefreshCarveMap` 得 lastActivePointId = max(state==1 的 pointId)、`OnClickCarveNode` 只校验
        `lastActivePointId ∈ prePoint` → 多前置是路径汇入的“任一”。本测沿图 2：102021→102032（OR）
        →102042→102051（OR）→102061→102071（OR）→102081→102091（kind=2 终点 curveEnd）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            with mock.patch.object(equip_curve.random, "choice", return_value="2"), mock.patch.object(
                equip_curve.random, "randint", return_value=15
            ):
                r = game_logic.handle_message(state, make_frame(3649, 50, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [552, 3650])
            ci = p.hero_arms[0]["curveInfo"]
            self.assertEqual(ci["currentCurve"]["mapId"], 2)
            seq = 60
            path = [
                (102021, False),
                (102032, False),  # pre=[102021,102022,102023]：OR 命中 102021
                (102042, False),  # pre=[102032]
                (102051, False),  # pre=[102041,102042]：OR 命中 102042
                (102061, False),
                (102071, False),  # pre=[102061,102062,102063]
                (102081, False),  # 102091 pre 含 102081 → 未结束
                (102091, True),   # 终点 kind=2 → curveEnd
            ]
            pen = 15
            for i, (pid, expect_end) in enumerate(path):
                if pid == 102032:
                    # 不可“回头”：lastActive 已 = 102021，102022(pre=[102011]) 应被拒
                    seq += 1
                    rr = game_logic.handle_message(
                        state, make_frame(3653, seq, proto.vint(1, 1) + proto.vint(2, 102022))
                    )
                    self.assertEqual([x.msg_type for x in rr], [3654])
                    self.assertEqual((rr[0].error_code, rr[0].note), (1, "POINT_LOCKED"))
                seq += 1
                r = game_logic.handle_message(
                    state, make_frame(3653, seq, proto.vint(1, 1) + proto.vint(2, pid))
                )
                self.assertEqual([x.msg_type for x in r], [3654, 552], (pid, [x.note for x in r]))
                self.assertEqual(r[0].error_code, 0, (pid, r[0].note))
                b = proto.as_dict(r[0].body)
                self.assertEqual(int(proto.first_varint(b, 1)), 1, pid)  # success
                self.assertEqual((2 in b), expect_end, (pid, b))  # curveEnd
                pen -= 1
                cur = ci["currentCurve"]
                if expect_end:
                    # R178：curveEnd → currentCurve 清空（mapId=0，pointState 空），保留 totalEffect
                    self.assertEqual((cur["mapId"], cur["penNum"], cur["maxPenNum"]), (0, 0, 0), pid)
                    self.assertEqual(cur["pointState"], [])
                else:
                    self.assertEqual(cur["penNum"], pen, pid)
                    self.assertEqual(len([s for s in cur["pointState"] if s["state"] == 1]), i + 1)
            # totalEffect = 全部已激活节点 effect 之和（结束时 pointState 已清空 → 由配置独立推算）
            cfg = equip_curve.load_curve_config()
            pts = {int(q["pointId"]): q for q in cfg["points"]["2"]}
            exp = {}
            for pid, _e in path:
                for a in equip_curve._point_effect(cfg, pts[pid], 4):
                    exp[a["attId"]] = round(exp.get(a["attId"], 0.0) + a["attVal"], 6)
            got = {a["attId"]: a["attVal"] for a in ci["totalEffect"]["attrs"]}
            self.assertEqual(got, exp)
            self.assertGreater(len(got), 0)
            # 存档 + 552：currentCurve 清空、totalEffect 保留、curveTimes 不变
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            sci = saved["hero_arms"][0]["curveInfo"]
            self.assertEqual(sci["currentCurve"]["mapId"], 0)
            self.assertEqual(sci["currentCurve"]["pointState"], [])
            self.assertEqual(sci["curveTimes"], 1)
            self.assertEqual({a["attId"]: a["attVal"] for a in sci["totalEffect"]["attrs"]}, exp)
            am = self._arm_map(p)
            ci_d = proto.as_dict(proto.first_bytes(am[1], 4))
            self.assertEqual(int(proto.first_varint(ci_d, 2)), 1)  # curveTimes
            cur_d = proto.as_dict(proto.first_bytes(ci_d, 5))
            self.assertEqual(int(proto.first_varint(cur_d, 1)), 0)  # mapId=0
            self.assertEqual(len(cur_d.get(2, [])), 0)
            te_d = proto.as_dict(proto.first_bytes(ci_d, 3))
            got_d = {}
            for raw in te_d.get(2, []):
                ad = proto.as_dict(bytes(raw))
                got_d[int(proto.first_varint(ad, 1))] = struct.unpack("<d", bytes(ad[2][0]))[0]
            self.assertEqual({k: round(v, 6) for k, v in got_d.items()}, exp)

    def test_unlock_milestone_curve_times_round178(self):
        """R178：3698 UnlockMilestoneCurveTimes（免费继承）→ 3699（空）+ 552，unlockedTimes+1。

        实抓 `3698 seq=73 body=2 0801`（{1: armsId}）→ 原 generic-empty 3699；客户端弹窗「免费继承」
        条件 `unlockedTimes < carveMaxTimes and unlockedTimes < curveTimes`。自建规则 ⚠️：
        unlockedTimes += 1（上限 min(curveTimes, carveMaxTimes)）；carveMaxTimes 按客户端
        PlayerBaseInfoMgr：stage=Clamp(MilestoneNtf 14, 1, #MilestoneOpenTimeConf 12)=12 →
        里程碑锁表 rows(stage 6/8/9/10 → unlockNum 2/4/6/99) 取最大 99。
        """
        cfg = equip_curve.load_curve_config()
        self.assertEqual(equip_curve.curve_player_stage(), 12)
        self.assertEqual(equip_curve.carve_max_times(cfg, 5), 0)
        self.assertEqual(equip_curve.carve_max_times(cfg, 6), 2)
        self.assertEqual(equip_curve.carve_max_times(cfg, 8), 4)
        self.assertEqual(equip_curve.carve_max_times(cfg, 9), 6)
        self.assertEqual(equip_curve.carve_max_times(cfg, 10), 99)
        self.assertEqual(equip_curve.carve_max_times(cfg), 99)
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            r = self._start(state)  # curveTimes 0→1、curveInfo 就绪
            self.assertEqual([x.msg_type for x in r], [552, 3650])
            ci = p.hero_arms[0]["curveInfo"]
            self.assertEqual((ci["curveTimes"], ci["unlockedTimes"]), (1, 0))
            tot_before = copy.deepcopy(ci["totalEffect"])
            # 实抓 3698 0801 = {1: armId=1}
            r = game_logic.handle_message(state, make_frame(3698, 70, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [3699, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            self.assertEqual(int(p.hero_arms[0]["curveInfo"]["unlockedTimes"]), 1)
            self.assertEqual(p.hero_arms[0]["curveInfo"]["curveTimes"], 1)  # 不动 curveTimes
            self.assertEqual(p.hero_arms[0]["curveInfo"]["totalEffect"], tot_before)
            # 552 curveInfo(4) field7 unlockedTimes=1
            am = self._arm_map(p)
            ci_d = proto.as_dict(proto.first_bytes(am[1], 4))
            self.assertEqual(int(proto.first_varint(ci_d, 7)), 1)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][0]["curveInfo"]["unlockedTimes"], 1)
            # 已解锁=当前次数 → 再继承被拒 NO_CURVE_TIMES 且不改档
            r = game_logic.handle_message(state, make_frame(3698, 71, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [3699])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NO_CURVE_TIMES"))
            self.assertEqual(p.hero_arms[0]["curveInfo"]["unlockedTimes"], 1)
            # curveTimes=3：可继承 3 次（unlocked 1→2→3），第 4 次拒
            p.hero_arms[0]["curveInfo"]["curveTimes"] = 3
            for expect in (2, 3):
                r = game_logic.handle_message(state, make_frame(3698, 72, bytes.fromhex("0801")))
                self.assertEqual([x.msg_type for x in r], [3699, 552])
                self.assertEqual(r[0].error_code, 0)
                self.assertEqual(p.hero_arms[0]["curveInfo"]["unlockedTimes"], expect)
            r = game_logic.handle_message(state, make_frame(3698, 73, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [3699])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NO_CURVE_TIMES"))
            self.assertEqual(p.hero_arms[0]["curveInfo"]["unlockedTimes"], 3)
            # 未开始雕纹的 arm（无 curveInfo）→ NO_CURVE；未知 arm → ARM_NOT_FOUND
            p.hero_arms.append({"uniqueId": 2, "confId": 200051, "equippedHeroId": 0})
            r = game_logic.handle_message(state, make_frame(3698, 74, proto.vint(1, 2)))
            self.assertEqual([x.msg_type for x in r], [3699])
            self.assertEqual((r[0].error_code, r[0].note), (1, "NO_CURVE"))
            r = game_logic.handle_message(state, make_frame(3698, 75, proto.vint(1, 99)))
            self.assertEqual([x.msg_type for x in r], [3699])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ARM_NOT_FOUND"))

    def test_cost_row_selection_and_second_start_round178(self):
        """R178：消耗行按客户端区间规则选行（curveTimes 1→100/20、2→200/40…）；继承后二次开雕。

        r2861 实机：unlockedTimes=1 后弹窗显示“当前雕纹次数：1 / 熔火石100+乌金陨铁20 / 进入雕纹”；
        客户端 `InitUI`：`row.minTimes <= curveTimes <= row.maxTimes` 首次命中 → curveTimes=1 用 step0。
        """
        cfg = equip_curve.load_curve_config()
        for t, exp in (
            (0, {25034: 100, 25035: 20}),
            (1, {25034: 100, 25035: 20}),
            (2, {25034: 200, 25035: 40}),
            (3, {25034: 300, 25035: 60}),
            (8, {25034: 600, 25035: 120}),
            (9, {25034: 600, 25035: 120}),
            (20, {25034: 600, 25035: 120}),
        ):
            got = {int(x["itemId"]): int(x["num"]) for x in equip_curve._cost_items_for(cfg, 4, t)}
            self.assertEqual(got, exp, t)
        self.assertEqual(
            {int(x["itemId"]): int(x["num"]) for x in equip_curve._cost_items_for(cfg, 1, 1)},
            {25034: 100},
        )
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            # 已结束一次雕纹并免费继承：curveTimes=1、unlockedTimes=1、currentCurve.mapId=0
            p.hero_arms[0]["attrGroup"] = equip_curve.attr_group_for(4)
            p.hero_arms[0]["curveInfo"] = {
                "curveTimes": 1,
                "unlockedTimes": 1,
                "currentCurve": {"mapId": 0, "penNum": 0, "maxPenNum": 0, "pointState": [], "effect": {"attrs": []}},
                "totalEffect": {"curveIdx": 0, "attrs": []},
                "totalCurveCosts": [{"itemId": 25034, "num": 100}, {"itemId": 25035, "num": 20}],
            }
            r = self._start(state)  # mock map 11 / pen 15
            self.assertEqual([x.msg_type for x in r], [552, 3650], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            ci = p.hero_arms[0]["curveInfo"]
            self.assertEqual((ci["curveTimes"], ci["unlockedTimes"]), (2, 1))
            self.assertEqual(ci["currentCurve"]["mapId"], 11)
            self.assertEqual(ci["currentCurve"]["penNum"], 15)
            self.assertEqual(len(ci["currentCurve"]["pointState"]), 19)
            # 第二次雕纹实收 100/20（与客户端 r2861 展示一致）
            self.assertEqual((int(p.items["25034"]), int(p.items["25035"])), (1200, 280))
            self.assertEqual(
                ci["totalCurveCosts"],
                [{"itemId": 25034, "num": 200}, {"itemId": 25035, "num": 40}],
            )
            # 材料不足（仅剩 99/480）→ ITEM_NOT_ENOUGH 不扣
            p.items["25034"] = 99
            p.hero_arms[0]["curveInfo"]["currentCurve"] = {
                "mapId": 0, "penNum": 0, "maxPenNum": 0, "pointState": [], "effect": {"attrs": []},
            }
            r = game_logic.handle_message(state, make_frame(3649, 88, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [3650])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(int(p.items["25034"]), 99)

    def test_curve_total_effect_accumulates_across_carves_round178(self):
        """R178：多次雕纹 totalEffect 跨次累加（currentCurve.baseAttrs + 本图激活 effect）。

        实机 r2863/r2865：二次开雕开局右下属性行显示上次累计 0.57/0.38/0.57/0.52；激活后若只算本图
        会出现旧值残留（谋略攻击 0.38 不变、武力攻击 0.19 等）→ 服务端应按 base+本图累加。
        """
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            p.hero_arms[0]["attrGroup"] = equip_curve.attr_group_for(4)
            base = [
                {"attId": 40101, "attVal": 0.0057},
                {"attId": 40102, "attVal": 0.0038},
                {"attId": 40201, "attVal": 0.0057},
                {"attId": 40301, "attVal": 0.0052},
            ]
            p.hero_arms[0]["curveInfo"] = {
                "curveTimes": 1,
                "unlockedTimes": 1,
                "currentCurve": {"mapId": 0, "penNum": 0, "maxPenNum": 0, "pointState": [], "effect": {"attrs": []}},
                "totalEffect": {"curveIdx": 0, "attrs": copy.deepcopy(base)},
                "totalCurveCosts": [{"itemId": 25034, "num": 100}, {"itemId": 25035, "num": 20}],
            }
            with mock.patch.object(equip_curve.random, "choice", return_value="2"), mock.patch.object(
                equip_curve.random, "randint", return_value=15
            ):
                r = game_logic.handle_message(state, make_frame(3649, 90, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [552, 3650])
            ci = p.hero_arms[0]["curveInfo"]
            self.assertEqual(ci["currentCurve"]["baseAttrs"], base)
            self.assertEqual(ci["totalEffect"]["attrs"], base)  # 未激活前仍为累计值
            r = game_logic.handle_message(
                state, make_frame(3653, 91, proto.vint(1, 1) + proto.vint(2, 102022))
            )
            self.assertEqual([x.msg_type for x in r], [3654, 552])
            self.assertEqual(r[0].error_code, 0)
            got = {a["attId"]: a["attVal"] for a in ci["totalEffect"]["attrs"]}
            self.assertEqual(got[40101], 0.0071)  # base 0.0057 + 102022 effect 0.0014
            self.assertEqual(got[40102], 0.0038)
            self.assertEqual(got[40201], 0.0057)
            self.assertEqual(got[40301], 0.0052)
            am = self._arm_map(p)
            ci_d = proto.as_dict(proto.first_bytes(am[1], 4))
            te_d = proto.as_dict(proto.first_bytes(ci_d, 3))
            got_d = {}
            for raw in te_d.get(2, []):
                ad = proto.as_dict(bytes(raw))
                got_d[int(proto.first_varint(ad, 1))] = round(struct.unpack("<d", bytes(ad[2][0]))[0], 6)
            self.assertEqual(got_d, got)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(
                {a["attId"]: a["attVal"] for a in saved["hero_arms"][0]["curveInfo"]["totalEffect"]["attrs"]},
                got,
            )


class Round175LeaderboardTests(unittest.TestCase):
    """Round 175（H7 排行榜）：主城「排行榜」→ Menu_Rank；506 LordRankDetail → 507 + 936 简报。

    实机 22:00:48 请求 `body=4 08341000` = {1: rankId=52(RIE_RESOURCE_PERSONAL_TERRITORY_POWER),
    2: province=0}；实机页签 rankId：个人-势力值=52、个人-战功=57、个人-首占=59（+extraQueryInfo
    queryOccupyResource.resourceLv，如 5级 `1a040a020805`）、联盟-势力值=11、联盟-战功=58、联盟-战力=5。
    自建 ⚠️：单机沙盒无其他真实玩家 → 仅个人势力值类（1/52/54）返回本角色 1 条（rankNo=1、
    selfProvinceRank=1、rankValue=totalPower=p.power+发展方略加成）；联盟榜/战功/首占返回空榜
    （不伪造首占时间/队伍/总阵亡等占位数据）。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _power(p):
        return int(getattr(p, "power", 0) or 0) + int(player_data.lord_skill_power_bonus(p) or 0)

    def test_rank_detail_52_self_on_board_and_brief_round175(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # 实抓 506：08341000 = {1: rankId=52, 2: province=0}
            r = game_logic.handle_message(state, make_frame(506, 53, bytes.fromhex("08341000")))
            self.assertEqual([x.msg_type for x in r], [507], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            b = proto.as_dict(r[0].body)
            self.assertEqual([int(x) for x in b.get(1, [])], [52])
            self_info = proto.as_dict(proto.first_bytes(b, 2))
            entries = [proto.as_dict(bytes(x)) for x in b.get(3, [])]
            self.assertEqual(len(entries), 1)
            e = entries[0]
            self.assertEqual(int(proto.first_varint(e, 1)), self._power(p))  # rankValue
            self.assertEqual(int(proto.first_varint(e, 2)), 1)  # rankNo
            self.assertEqual(int(proto.first_varint(e, 3)), 2)  # PIT_PERSONAL
            self.assertEqual(int(proto.first_varint(e, 4)), int(p.uid))
            self.assertEqual(
                [int(proto.first_varint(self_info, k)) for k in (1, 2, 3, 4)],
                [self._power(p), 1, 2, int(p.uid)],
            )
            self.assertEqual(int(proto.first_varint(b, 4)), 1)  # selfProvinceRank
            # 客户端收到 507 后发 936 uids=[self] → 937 带“本地领主”简报（22:05:22 实机样本）
            req = (
                proto.packed_varints(1, [int(p.uid)])
                + proto.packed_varints(2, [])
                + proto.vint(3, 0)
            )
            r2 = game_logic.handle_message(state, make_frame(936, 54, req))
            self.assertEqual([x.msg_type for x in r2], [937])
            data = proto.as_dict(proto.first_bytes(proto.as_dict(r2[0].body), 1) or b"")
            brief = proto.as_dict(data[2][0])
            self.assertEqual((proto.first_bytes(brief, 3) or b"").decode("utf-8"), "本地领主")
            # 504 overview → 505：仅 1/52/54 自报 rankNo=1
            r3 = game_logic.handle_message(state, make_frame(504, 55, b""))
            self.assertEqual([x.msg_type for x in r3], [505])
            ov = proto.as_dict(r3[0].body)
            pairs = [
                (int(proto.first_varint(proto.as_dict(bytes(x)), 1)), int(proto.first_varint(proto.as_dict(bytes(x)), 2)))
                for x in ov.get(1, [])
            ]
            self.assertEqual(pairs, [(1, 1), (52, 1), (54, 1)])

    def test_rank_empty_for_alliance_battle_occupy_round175(self):
        """联盟榜(5/11/58)、战功(57)、首占(59) → 空榜（仅 rankId），不伪造占位数据。"""
        cases = (
            (11, b""),
            (58, b""),
            (5, b""),
            (59, bytes.fromhex("1a040a020805")),  # queryOccupyResource.resourceLv=5（实机 22:06:25）
            (57, b""),
        )
        for rid, extra in cases:
            with self.subTest(rankId=rid), tempfile.TemporaryDirectory() as tmp:
                store, state, p = self._login(tmp)
                body = proto.vint(1, rid) + proto.vint(2, 0) + extra
                r = game_logic.handle_message(state, make_frame(506, 60, body))
                self.assertEqual([x.msg_type for x in r], [507], rid)
                self.assertEqual(r[0].error_code, 0)
                b = proto.as_dict(r[0].body)
                self.assertEqual([int(x) for x in b.get(1, [])], [rid])
                self.assertNotIn(2, b)  # selfRankInfo
                self.assertNotIn(3, b)  # rankInfoArray
                self.assertNotIn(4, b)  # selfProvinceRank
                self.assertIn("empty", r[0].note)


class Round174InheritArmTests(unittest.TestCase):
    """Round 174（D16 拓印 InheritArm）：3655 → 3656 + 552。

    实抓（21:39:27 装备详情「拓印」→ 当前百里剑(已精炼寻常一) → 选择同品质目标丈八蛇矛辟岳 →
    确认「拓印」）：`body=4 08011006` = {1: srcId=1(百里剑), 2: targetId=6(丈八蛇矛辟岳)}；
    客户端不传 itemCore(3)；3656 空 ack + 552。
    规则：同品质（HeroArmsConf f2 相等）；源必须已培养；消耗=目标 conf inheritCost（f7：
    q1 熔火石300 / q2 600 / q3–q5 熔火石1200+乌金陨铁240）；目标已培养先自动重置并返还；
    源 refiningInfo/curveInfo/attrGroup/stoneInfo 100% 迁移到目标并清空源。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _arm_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        arms = proto.as_dict(proto.first_bytes(ua, 190))
        out = {}
        for raw in arms.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return out

    @staticmethod
    def _ri(cur, unlocked, using):
        return {
            "curNodeId": cur,
            "unlockedNodeId": list(unlocked),
            "usingCoreInfo": [
                {"nodeId": nid, "coreItemInfo": [{"itemId": i, "num": c} for i, c in items]}
                for nid, items in using
            ],
            "isFullRefining": False,
        }

    def _inherit(self, state, src, tgt, seq=10):
        body = proto.vint(1, int(src)) + proto.vint(2, int(tgt))
        return game_logic.handle_message(state, make_frame(3655, seq, body))

    def test_inherit_moves_refining_and_cost_round174(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.hero_arms = [
                {"uniqueId": 1, "confId": 200050, "equippedHeroId": 0},  # 源：百里剑 q4 已精炼
                {"uniqueId": 6, "confId": 200056, "equippedHeroId": 0},  # 目标：丈八蛇矛辟岳 q4
            ]
            p.arms_next_uid = 7
            src_ri = self._ri(101, [101], [(101, [(211050, 1)])])
            p.hero_arms[0]["refiningInfo"] = copy.deepcopy(src_ri)
            p.items = {"25034": 1300, "25035": 300, "211056": 10, "211050": 5}
            # 实抓 body 原样：08011006 = {1:1, 2:6}
            r = game_logic.handle_message(state, make_frame(3655, 39, bytes.fromhex("08011006")))
            self.assertEqual([x.msg_type for x in r], [3656, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            # 目标获得 100% 培养；源清空
            self.assertEqual(p.hero_arms[1].get("refiningInfo"), src_ri)
            self.assertNotIn("refiningInfo", p.hero_arms[0])
            # 消耗=目标 conf inheritCost（f7：熔火石 1200 + 乌金陨铁 240）
            self.assertEqual((int(p.items["25034"]), int(p.items["25035"])), (100, 60))
            self.assertEqual(int(p.items["211056"]), 10)
            # 552：uid6 带 refiningInfo(7)；uid1 不再带
            am = self._arm_map(p)
            ri6 = proto.as_dict(proto.first_bytes(am[6], 7))
            self.assertEqual(int(proto.first_varint(ri6, 1)), 101)
            self.assertEqual([int(x) for x in ri6.get(2, [])], [101])
            self.assertNotIn(7, am[1])
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][1]["refiningInfo"]["curNodeId"], 101)
            self.assertNotIn("refiningInfo", saved["hero_arms"][0])
            # 目标可继续用自己的碎片精炼（102 寻常二，同品阶）：211056×1 → cur 102
            body = proto.vint(1, 6) + proto.message(2, proto.vint(1, 211056) + proto.vint(2, 1))
            r = game_logic.handle_message(state, make_frame(3674, 40, body))
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            ri = p.hero_arms[1]["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 102)
            self.assertEqual(ri["unlockedNodeId"], [101, 102])
            self.assertEqual(len(ri["usingCoreInfo"]), 2)
            self.assertEqual(ri["usingCoreInfo"][-1]["coreItemInfo"], [{"itemId": 211056, "num": 1}])
            self.assertEqual(int(p.items["211056"]), 9)
            # 重置目标：返还源的 211050×1 + 目标的 211056×1
            r = game_logic.handle_message(state, make_frame(3659, 41, proto.vint(1, 6)))
            self.assertEqual([x.msg_type for x in r], [3660, 552], [x.note for x in r])
            ref = proto.as_dict(proto.first_bytes(proto.as_dict(r[0].body), 2))
            ret = {}
            for raw in ref.get(1, []):
                m = proto.as_dict(bytes(raw))
                ret[int(proto.first_varint(m, 1))] = int(proto.first_varint(m, 2))
            self.assertEqual(ret, {211050: 1, 211056: 1})
            self.assertEqual((int(p.items["211050"]), int(p.items["211056"])), (6, 10))
            self.assertNotIn("refiningInfo", p.hero_arms[1])

    def test_inherit_auto_reset_target_and_rejections_round174(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.hero_arms = [
                {"uniqueId": 1, "confId": 200050, "equippedHeroId": 0},  # src q4 已精炼 102
                {"uniqueId": 6, "confId": 200056, "equippedHeroId": 0},  # target q4 已精炼 101
                {"uniqueId": 3, "confId": 200052, "equippedHeroId": 0},  # 干净 q4
                {"uniqueId": 7, "confId": 200000, "equippedHeroId": 0},  # q1 稀有
                {"uniqueId": 8, "confId": 200016, "equippedHeroId": 0},  # q3 传说
                {"uniqueId": 9, "confId": 200054, "equippedHeroId": 0},  # q5 命定
            ]
            p.arms_next_uid = 10
            src_ri = self._ri(102, [101, 102], [(101, [(211050, 1)]), (102, [(211051, 1)])])
            tgt_ri = self._ri(101, [101], [(101, [(211056, 1)])])
            p.hero_arms[0]["refiningInfo"] = copy.deepcopy(src_ri)
            p.hero_arms[1]["refiningInfo"] = copy.deepcopy(tgt_ri)
            p.items = {"25034": 1200, "25035": 240, "211050": 9, "211051": 10, "211056": 9}
            # 拒绝：同品质校验（q4→q1/q3/q5）、源未培养、同 arm、未知装备、材料不足 —— 均不改档
            snapshot = (copy.deepcopy(p.items), copy.deepcopy(p.hero_arms))
            cases = (
                (1, 7, "QUALITY_MISMATCH"),
                (1, 8, "QUALITY_MISMATCH"),
                (1, 9, "QUALITY_MISMATCH"),
                (3, 6, "SRC_NOT_CULTIVATED"),
                (1, 1, "SAME_ARM"),
                (99, 6, "ARM_NOT_FOUND"),
                (1, 99, "TARGET_NOT_FOUND"),
            )
            for src, tgt, code in cases:
                r = self._inherit(state, src, tgt, seq=50)
                self.assertEqual([x.msg_type for x in r], [3656], (code, [x.note for x in r]))
                self.assertEqual(r[0].error_code, 1, code)
                self.assertEqual(r[0].note, code, code)
                self.assertEqual(r[0].body, b"")
            self.assertEqual((p.items, p.hero_arms), snapshot)
            # 材料不足（熔火石 1199 < 1200）→ ITEM_NOT_ENOUGH，不扣、不迁移、不自动重置
            p.items["25034"] = 1199
            snapshot = (copy.deepcopy(p.items), copy.deepcopy(p.hero_arms))
            r = self._inherit(state, 1, 6, seq=51)
            self.assertEqual([x.msg_type for x in r], [3656])
            self.assertEqual(r[0].note, "ITEM_NOT_ENOUGH")
            self.assertEqual((p.items, p.hero_arms), snapshot)
            p.items["25034"] = 1200
            # 成功：目标已培养 → 自动重置（返还 211056×1）→ 再迁移源进度（102/211050+211051）
            r = self._inherit(state, 1, 6, seq=52)
            self.assertEqual([x.msg_type for x in r], [3656, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(p.hero_arms[1].get("refiningInfo"), src_ri)
            self.assertNotIn("refiningInfo", p.hero_arms[0])
            # 消耗 1200/240；目标原消耗 211056×1 返还 → 9+1=10
            self.assertEqual((int(p.items.get("25034", 0)), int(p.items.get("25035", 0))), (0, 0))
            self.assertEqual(int(p.items["211056"]), 10)
            self.assertEqual((int(p.items["211050"]), int(p.items["211051"])), (9, 10))
            info = equip_arms.inherit_arm(
                p, {1: [1], 2: [6]}
            )
            self.assertEqual(info["error"], "SRC_NOT_CULTIVATED")


class Round173RefiningTests(unittest.TestCase):
    """Round 173（D16 精炼 Refining）：3674 → 3675 + 552。

    实抓 3674（21:03:08，百里剑 200050 详情→精炼→节点「寻常一」→
    PopupBox_EquipageRefineWeapon 选择百里剑碎片×1→精炼）：
      `body=10 08011206100108eaf00c` = {1: armsId=1, 2: [{1: itemId=211050, 2: num=1}]}。
    官方 ArmsRefiningConfig（server/arms_refining.json）200050 节点链（15 个）：
      101 寻常一(同品阶 q5×1) → 102 寻常二(q5×1) → 201 初锻(同名 211050×1) →
      301 初锻一(q5×2) → 302 初锻二(q5×2) → 401 定型(同名×2) → 501 定型一(q5×3) →
      502 定型二(q5×3) → 601 砺锋(同名×3) → 701 砺锋一(q5×4) → 702 砺锋二(q5×4) →
      801 赋灵(同名×4) → 901 赋灵一(q5×5) → 902 赋灵二(q5×5) → 1001 神兵(同名×5)。
    规则：costType=1 同名（HeroArmsConf f22 refineGroup）、costType=2 同品阶（武器品质 f9 →
    碎片品质 1→q3/2→q4/3,4→q5）；写 refiningInfo(curNodeId/unlockedNodeId/usingCoreInfo/
    isFullRefining) → 3675 空 ack + 552；3659 重置按 usingCoreInfo 原样返还。
    """

    FRAG = {211050: 5, 211051: 5, 211052: 5, 211053: 5, 211055: 5, 211056: 5}

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _arm_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        arms = proto.as_dict(proto.first_bytes(ua, 190))
        out = {}
        for raw in arms.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return out

    def _prep(self, p, frags=None):
        p.hero_arms = [{"uniqueId": 1, "confId": 200050, "equippedHeroId": 0, "createdAt": 1798549137}]
        p.arms_next_uid = 2
        p.items = {str(k): int(v) for k, v in (frags or self.FRAG).items()}

    @staticmethod
    def _core(pairs):
        out = b""
        for iid, num in pairs:
            out += proto.message(2, proto.vint(1, int(iid)) + proto.vint(2, int(num)))
        return out

    def _refine(self, state, pairs, arms_id=1, seq=10):
        body = proto.vint(1, int(arms_id)) + self._core(pairs)
        return game_logic.handle_message(state, make_frame(3674, seq, body))

    @staticmethod
    def _ri_of(arm_map, uid):
        ri = proto.as_dict(proto.first_bytes(arm_map[uid], 7))
        using = []
        for raw in ri.get(3, []):
            u = proto.as_dict(bytes(raw))
            items = []
            for craw in u.get(2, []):
                c = proto.as_dict(bytes(craw))
                items.append((int(proto.first_varint(c, 1)), int(proto.first_varint(c, 2))))
            using.append((int(proto.first_varint(u, 1)), items))
        return {
            "cur": int(proto.first_varint(ri, 1, 0) or 0),
            "unlocked": [int(x) for x in ri.get(2, [])],
            "using": using,
            "full": bool(ri.get(4)),
        }

    def test_refine_first_node_matches_live_body_round173(self):
        """实抓 body `08011206100108eaf00c` 原样（armsId=1, 211050×1）→ 寻常一成功、3675+552、落盘。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            body = bytes.fromhex("08011206100108eaf00c")
            r = game_logic.handle_message(state, make_frame(3674, 66, body))
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            ri = p.hero_arms[0]["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 101)
            self.assertEqual(ri["unlockedNodeId"], [101])
            self.assertEqual(
                ri["usingCoreInfo"],
                [{"nodeId": 101, "coreItemInfo": [{"itemId": 211050, "num": 1}]}],
            )
            self.assertFalse(ri["isFullRefining"])
            self.assertEqual(int(p.items.get("211050", 0)), 4)
            # 552 下发：heroArmsInfo(190) uid1 带 refiningInfo(7) = cur 101/unlocked [101]/usingCoreInfo
            am = self._arm_map(p)
            info = self._ri_of(am, 1)
            self.assertEqual(info["cur"], 101)
            self.assertEqual(info["unlocked"], [101])
            self.assertEqual(info["using"], [(101, [(211050, 1)])])
            self.assertFalse(info["full"])
            # 落盘重读
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][0]["refiningInfo"]["curNodeId"], 101)
            self.assertEqual(int(saved["items"]["211050"]), 4)

    def test_refine_chain_rules_and_persist_round173(self):
        """连续精炼：同品阶（q5 任意/可混搭）→ 同名（costType1 只收本武器碎片）→ 数量校验 → 落盘。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            # 101 寻常一：同品阶 q5 ×1（用太阿剑碎片 211051，验证“同品阶任意”而非只收同名）
            r = self._refine(state, [(211051, 1)], seq=20)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].note, "refining-u1-n101")
            ri = p.hero_arms[0]["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 101)
            self.assertEqual(ri["unlockedNodeId"], [101])
            self.assertEqual(int(p.items["211051"]), 4)
            self.assertEqual(int(p.items["211050"]), 5)
            # 102 寻常二：同品阶 q5 ×1（再次用 211051）→ cur 102
            r = self._refine(state, [(211051, 1)], seq=19)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].note, "refining-u1-n102")
            ri = p.hero_arms[0]["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 102)
            self.assertEqual(ri["unlockedNodeId"], [101, 102])
            self.assertEqual(int(p.items["211051"]), 3)
            self.assertEqual(int(p.items["211050"]), 5)
            # 201 初锻：costType=1 同名 → 太阿剑碎片被拒（不改档），百里剑碎片通过
            r = self._refine(state, [(211051, 1)], seq=21)
            self.assertEqual([x.msg_type for x in r], [3675])
            self.assertEqual(r[0].error_code, 1)
            self.assertEqual(r[0].body, b"")
            self.assertEqual(p.hero_arms[0]["refiningInfo"]["curNodeId"], 102)
            self.assertEqual(int(p.items["211051"]), 3)
            r = self._refine(state, [(211050, 1)], seq=22)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(p.hero_arms[0]["refiningInfo"]["curNodeId"], 201)
            self.assertEqual(int(p.items["211050"]), 4)
            self.assertEqual(int(p.items["211051"]), 3)
            # 301 初锻一：同品阶 ×2，可混搭两种碎片（211052×1 + 211051×1）
            r = self._refine(state, [(211052, 1), (211051, 1)], seq=23)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            ri = p.hero_arms[0]["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 301)
            self.assertEqual(ri["unlockedNodeId"], [101, 102, 201, 301])
            self.assertEqual(
                ri["usingCoreInfo"][-1],
                {"nodeId": 301, "coreItemInfo": [{"itemId": 211052, "num": 1}, {"itemId": 211051, "num": 1}]},
            )
            self.assertEqual((int(p.items["211052"]), int(p.items["211051"])), (4, 2))
            # 302 初锻二：同品阶 ×2 → 只给 1 个/给低品质 → 拒绝且不扣
            before_items = dict(p.items)
            for pairs, code in (
                ([(211052, 1)], "CORE_ITEM_COUNT_MISMATCH"),
                ([(211000, 2)], "CORE_ITEM_QUALITY"),
            ):
                r = self._refine(state, pairs, seq=24)
                self.assertEqual([x.msg_type for x in r], [3675])
                self.assertEqual(r[0].error_code, 1)
                self.assertEqual(r[0].note, code)
            self.assertEqual(p.items, before_items)
            self.assertEqual(p.hero_arms[0]["refiningInfo"]["curNodeId"], 301)
            # 552 下发的链式状态
            am = self._arm_map(p)
            info = self._ri_of(am, 1)
            self.assertEqual(info["cur"], 301)
            self.assertEqual(info["unlocked"], [101, 102, 201, 301])
            self.assertEqual(
                info["using"],
                [
                    (101, [(211051, 1)]),
                    (102, [(211051, 1)]),
                    (201, [(211050, 1)]),
                    (301, [(211052, 1), (211051, 1)]),
                ],
            )
            # 落盘重读
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][0]["refiningInfo"]["curNodeId"], 301)
            self.assertEqual(saved["hero_arms"][0]["refiningInfo"]["unlockedNodeId"], [101, 102, 201, 301])
            self.assertEqual(
                [int(v) for k, v in saved["items"].items() if k.startswith("211")],
                [4, 2, 4, 5, 5, 5],
            )

    def test_refine_rejections_full_and_reset_round173(self):
        """错误路径（ARM_NOT_FOUND/EMPTY/NOT_FRAGMENT/ITEM_NOT_ENOUGH/计数/品质/同名）；
        全链 15 节点至「神兵」→ isFullRefining=True → REFINING_FULL；3659 重置返还碎片。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p)
            # 初始态：无 refiningInfo、无节点 → 逐项拒绝均不改档
            snapshot = (copy.deepcopy(p.items), copy.deepcopy(p.hero_arms))
            cases = (
                (999, [(211050, 1)], "ARM_NOT_FOUND"),
                (1, [], "EMPTY_CORE_ITEM"),
                (1, [(25034, 1)], "NOT_FRAGMENT"),
                (1, [(211054, 1)], "CORE_ITEM_QUALITY"),  # 命定(武器品质5)碎片不在专属传说(q4)池 {3,4}
                (1, [(211056, 6)], "ITEM_NOT_ENOUGH"),  # 同品阶池内但库存 5 < 6
                (1, [(211050, 2)], "CORE_ITEM_COUNT_MISMATCH"),
                (1, [(211000, 1)], "CORE_ITEM_QUALITY"),
            )
            for arms_id, pairs, code in cases:
                r = self._refine(state, pairs, arms_id=arms_id, seq=30)
                self.assertEqual([x.msg_type for x in r], [3675], (code, [x.note for x in r]))
                self.assertEqual(r[0].error_code, 1, code)
                self.assertEqual(r[0].note, code, code)
                self.assertEqual(r[0].body, b"")
            self.assertEqual((p.items, p.hero_arms), snapshot)
            self.assertNotIn("refiningInfo", p.hero_arms[0])
            # 全链：211050 共需同名 1+2+3+4+5=15；其余 q5 碎片共需 1+1+2+2+3+3+4+4+5+5=30
            self._prep(p, {211050: 15, 211051: 10, 211052: 10, 211053: 10, 211055: 0, 211056: 0})
            steps = [
                (101, [(211051, 1)]), (102, [(211052, 1)]), (201, [(211050, 1)]),
                (301, [(211053, 2)]), (302, [(211051, 2)]),
                (401, [(211050, 2)]), (501, [(211052, 3)]),
                (502, [(211053, 3)]), (601, [(211050, 3)]),
                (701, [(211051, 4)]), (702, [(211052, 4)]),
                (801, [(211050, 4)]), (901, [(211053, 5)]),
                (902, [(211051, 3), (211052, 2)]), (1001, [(211050, 5)]),
            ]
            nodes = equip_arms.load_refining_config()["200050"]["nodes"]
            self.assertEqual([n["nodeId"] for n in nodes], [s[0] for s in steps])
            for idx, (node_id, pairs) in enumerate(steps):
                r = self._refine(state, pairs, seq=40 + idx)
                self.assertEqual([x.msg_type for x in r], [3675, 552], (node_id, [x.note for x in r]))
                self.assertEqual(r[0].error_code, 0, node_id)
                self.assertEqual(r[0].note, f"refining-u1-n{node_id}")
            ri = p.hero_arms[0]["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 1001)
            self.assertEqual(len(ri["unlockedNodeId"]), 15)
            self.assertEqual(len(ri["usingCoreInfo"]), 15)
            self.assertTrue(ri["isFullRefining"])
            self.assertEqual((int(p.items.get("211050", 0)), int(p.items.get("211051", 0)),
                              int(p.items.get("211052", 0)), int(p.items.get("211053", 0))), (0, 0, 0, 0))
            self.assertNotIn("211050", p.items)
            info = self._ri_of(self._arm_map(p), 1)
            self.assertTrue(info["full"])
            self.assertEqual(info["cur"], 1001)
            # 满精炼后再请求 → REFINING_FULL，不改档
            snapshot = (copy.deepcopy(p.items), copy.deepcopy(p.hero_arms))
            r = self._refine(state, [(211050, 1)], seq=60)
            self.assertEqual([x.msg_type for x in r], [3675])
            self.assertEqual(r[0].note, "REFINING_FULL")
            self.assertEqual((p.items, p.hero_arms), snapshot)
            # 3659 重置：itemRetRefining 原样返还全部 15 个节点消耗（211050:15, 211051:10, 211052:10, 211053:10）
            r = game_logic.handle_message(state, make_frame(3659, 61, proto.vint(1, 1)))
            self.assertEqual([x.msg_type for x in r], [3660, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            b = proto.as_dict(r[0].body)
            ref = proto.as_dict(proto.first_bytes(b, 2))
            ret = {}
            for raw in ref.get(1, []):
                m = proto.as_dict(bytes(raw))
                ret[int(proto.first_varint(m, 1))] = int(proto.first_varint(m, 2))
            self.assertEqual(ret, {211050: 15, 211051: 10, 211052: 10, 211053: 10})
            self.assertEqual(
                {k: int(p.items[k]) for k in ("211050", "211051", "211052", "211053")},
                {"211050": 15, "211051": 10, "211052": 10, "211053": 10},
            )
            self.assertNotIn("refiningInfo", p.hero_arms[0])
            am = self._arm_map(p)
            self.assertNotIn(7, am[1])

    def test_refine_same_level_pool_by_arm_quality_round173(self):
        """costType=2 材料池按武器品质（HeroArmsConf f2）分档：
        q4 专属传说→{3,4}（收 q3 传说武碎片，拒 q5 命定武碎片）；q1→{1}；q5 命定（未解锁特性）→空。"""
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.hero_arms = [
                {"uniqueId": 1, "confId": 200050, "equippedHeroId": 0},  # 百里剑 q4 专属传说
                {"uniqueId": 2, "confId": 200054, "equippedHeroId": 0},  # 点梅毫 q5 命定
                {"uniqueId": 3, "confId": 200000, "equippedHeroId": 0},  # 竹节弓 q1 稀有
            ]
            p.arms_next_uid = 4
            p.items = {
                "211050": 5, "211016": 3, "211054": 3, "211055": 3, "211000": 2, "211004": 2,
            }
            # q4：211016（九域司南 q3 传说武碎片）可用；211054（点梅毫 q5 命定武碎片）被拒
            r = self._refine(state, [(211054, 1)], seq=70)
            self.assertEqual([x.msg_type for x in r], [3675])
            self.assertEqual(r[0].note, "CORE_ITEM_QUALITY")
            r = self._refine(state, [(211016, 1)], seq=71)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(p.hero_arms[0]["refiningInfo"]["curNodeId"], 101)
            self.assertEqual(int(p.items["211016"]), 2)
            # q4：211055（徐氏残虹 q4）可用
            r = self._refine(state, [(211055, 1)], seq=72)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(p.hero_arms[0]["refiningInfo"]["curNodeId"], 102)
            # q5 命定武器：同品阶池为空 → 任何碎片都被拒（特性 NFUE_HeroArmsQualityChange 未解锁⚠️）
            for pairs in ([(211050, 1)], [(211054, 1)]):
                r = self._refine(state, pairs, arms_id=2, seq=73)
                self.assertEqual([x.msg_type for x in r], [3675])
                self.assertEqual(r[0].note, "CORE_ITEM_QUALITY")
            self.assertNotIn("refiningInfo", p.hero_arms[1])
            self.assertEqual(int(p.items["211054"]), 3)
            # q1 竹节弓：同品阶池 {1} → 只收 q1 武碎片 211000；q2 武碎片 211004 被拒
            r = self._refine(state, [(211004, 1)], arms_id=3, seq=74)
            self.assertEqual([x.msg_type for x in r], [3675])
            self.assertEqual(r[0].note, "CORE_ITEM_QUALITY")
            r = self._refine(state, [(211000, 1)], arms_id=3, seq=75)
            self.assertEqual([x.msg_type for x in r], [3675, 552], [x.note for x in r])
            self.assertEqual(p.hero_arms[2]["refiningInfo"]["curNodeId"], 101)
            self.assertEqual(int(p.items["211000"]), 1)

    def test_refine_live_full_chain_all_211050_and_reset_round185(self):
        """Round 185 实机回归（2027-01-01，精炼满链至神兵/满精炼 + 满精炼拒绝 + 重置返还）。

        实机（r3033–r3060）：arm1 从 curNode=301（已精炼 101/102/201/301）起，余下 11 节点
        （302→1001 神兵）全部用百里剑碎片 211050（q4 专属传说 → 同品阶池 {3,4}，且 211050 即同名）
        逐节点 3674 → 3675+552，推进到 curNode=1001 / isFullRefining=True / 15 节点；之后客户端
        图谱仍可点精炼，实抓 `seq=151 body=10 08011206100508eaf00c` → 3675 errorCode=1
        note=REFINING_FULL 且不改档；3659 重置（实抓 `body=2 0801`）→ 3660+552：
        itemRetRefining={211050:42,211051:1,211052:1,211053:1}（15 节点全部消耗）、
        itemRet={25034:100,25035:20}（雕纹曲线 totalCurveCosts）；arm1 清空
        refiningInfo/curveInfo/attrGroup，碎片/材料加回背包并落盘。
        """
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            self._prep(p, {211050: 60, 211051: 60, 211052: 60, 211053: 60, 211055: 60, 211056: 60})
            p.items.update({"25034": 2000, "25035": 500})
            arm = p.hero_arms[0]
            arm["attrGroup"] = [
                {"attGroupId": 1, "attId": 40101},
                {"attGroupId": 2, "attId": 40102},
                {"attGroupId": 3, "attId": 40201},
                {"attGroupId": 4, "attId": 40301},
            ]
            arm["curveInfo"] = {
                "curveTimes": 1,
                "unlockedTimes": 0,
                "totalCurveCosts": [{"itemId": 25034, "num": 100}, {"itemId": 25035, "num": 20}],
            }
            arm["refiningInfo"] = {
                "curNodeId": 301,
                "unlockedNodeId": [101, 102, 201, 301],
                "usingCoreInfo": [
                    {"nodeId": 101, "coreItemInfo": [{"itemId": 211050, "num": 1}]},
                    {"nodeId": 102, "coreItemInfo": [{"itemId": 211051, "num": 1}]},
                    {"nodeId": 201, "coreItemInfo": [{"itemId": 211050, "num": 1}]},
                    {"nodeId": 301, "coreItemInfo": [{"itemId": 211052, "num": 1}, {"itemId": 211053, "num": 1}]},
                ],
                "isFullRefining": False,
            }
            # 余下 11 节点：302→1001，实机每次均用 211050×costNum（2,2,3,3,3,4,4,4,5,5,5），共 40 枚
            # （15 节点合计 42 枚 = 本段 40 + 已注入的前 4 节点中 101/201 各 1 枚）
            steps = [
                (302, 2), (401, 2), (501, 3), (502, 3), (601, 3), (701, 4),
                (702, 4), (801, 4), (901, 5), (902, 5), (1001, 5),
            ]
            self.assertEqual(sum(c for _, c in steps), 40)
            for idx, (node_id, num) in enumerate(steps):
                r = self._refine(state, [(211050, num)], seq=150 + idx)
                self.assertEqual([x.msg_type for x in r], [3675, 552], (node_id, [x.note for x in r]))
                self.assertEqual(r[0].error_code, 0, node_id)
                self.assertEqual(r[0].note, f"refining-u1-n{node_id}")
                ri = arm["refiningInfo"]
                self.assertEqual(ri["curNodeId"], node_id)
                self.assertEqual(ri["isFullRefining"], node_id == 1001)
            ri = arm["refiningInfo"]
            self.assertEqual(ri["curNodeId"], 1001)
            self.assertTrue(ri["isFullRefining"])
            self.assertEqual(len(ri["unlockedNodeId"]), 15)
            self.assertEqual(len(ri["usingCoreInfo"]), 15)
            self.assertEqual(int(p.items["211050"]), 20)  # 60 - 40，与实机存档 211050=20 一致
            self.assertEqual((int(p.items["211051"]), int(p.items["211052"]), int(p.items["211053"])), (60, 60, 60))
            info = self._ri_of(self._arm_map(p), 1)
            self.assertTrue(info["full"])
            self.assertEqual(info["cur"], 1001)
            self.assertEqual(len(info["unlocked"]), 15)
            # 满精炼后再精炼（实抓 08011206100508eaf00c）→ REFINING_FULL，不改档
            snapshot = (copy.deepcopy(p.items), copy.deepcopy(p.hero_arms))
            r = game_logic.handle_message(state, make_frame(3674, 151, bytes.fromhex("08011206100508eaf00c")))
            self.assertEqual([x.msg_type for x in r], [3675])
            self.assertEqual(r[0].error_code, 1)
            self.assertEqual(r[0].note, "REFINING_FULL")
            self.assertEqual((p.items, p.hero_arms), snapshot)
            # 3659 重置（实抓 body=2 0801）：返还 15 节点碎片 + 雕纹材料，arm1 培养字段清空
            r = game_logic.handle_message(state, make_frame(3659, 179, bytes.fromhex("0801")))
            self.assertEqual([x.msg_type for x in r], [3660, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            b = proto.as_dict(r[0].body)

            def _arr(field):
                arr = proto.as_dict(proto.first_bytes(b, field))
                out = {}
                for raw in arr.get(1, []):
                    m = proto.as_dict(bytes(raw))
                    out[int(proto.first_varint(m, 1))] = int(proto.first_varint(m, 2))
                return out

            self.assertEqual(_arr(1), {25034: 100, 25035: 20})
            self.assertEqual(_arr(2), {211050: 42, 211051: 1, 211052: 1, 211053: 1})
            self.assertEqual(
                {k: int(p.items[k]) for k in ("211050", "211051", "211052", "211053", "25034", "25035")},
                {"211050": 62, "211051": 61, "211052": 61, "211053": 61, "25034": 2100, "25035": 520},
            )
            for key in ("refiningInfo", "curveInfo", "attrGroup", "stoneInfo"):
                self.assertNotIn(key, arm)
            self.assertNotIn(7, self._arm_map(p)[1])
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertNotIn("refiningInfo", saved["hero_arms"][0])
            self.assertNotIn("attrGroup", saved["hero_arms"][0])
            self.assertEqual(int(saved["items"]["211050"]), 62)
            self.assertEqual(int(saved["items"]["25034"]), 2100)


class Round172ForgeDuplicateFragmentsTests(unittest.TestCase):
    """Round 172（D16 装备碎片来源）：锻造重复装备 → 转化为对应装备碎片（不再新增重复实例）。

    官方依据：ItemConfData type=196 装备碎片描述“重复获取装备<X>时，将转化为<X>碎片，可用于
    装备精炼”；HeroArmsMiscConf f45 精炼消耗“同品阶同名装备碎片”。常驻池 10001 f78 六件
    （200050/200051/200052/200053/200055/200056）→ 碎片 211050/211051/211052/211053/211055/211056。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _body(pool_id: int = 10001) -> dict:
        return {
            1: [pool_id],
            2: [2],   # 锻造五次
            3: [20],
            7: [0],
            8: [4],
            11: [0],
            13: [1],  # 快速锻造
            12: [
                proto.message(1, proto.vint(1, 25032) + proto.vint(2, 25))
                + proto.message(1, proto.vint(1, 25031) + proto.vint(2, 25))
            ],
        }

    class _Rng:
        def __init__(self, seq):
            self.seq = list(seq)
            self.i = 0

        def choice(self, _seq):
            v = self.seq[self.i]
            self.i += 1
            return v

    def test_forge_duplicates_convert_to_fragments_round172(self):
        import equip_forge

        with tempfile.TemporaryDirectory() as tmp:
            _, _, p = self._login(tmp)
            p.items = {"25031": 200, "25032": 200}
            f = self._body()
            # 第一批 5 件均新获得（池内 6 件中的 5 件）
            i1 = equip_forge.forge(p, f, rng=self._Rng([200050, 200051, 200052, 200053, 200055]))
            self.assertIsNone(i1["error"], i1["error"])
            self.assertEqual(len(i1["arms"]), 5)
            self.assertEqual(i1["fragments"], {})
            # 第二批：200050/200051/200052 已拥有 → 碎片；200050 再重复 → 碎片+1；200056 首次获得 → 新装备
            i2 = equip_forge.forge(p, f, rng=self._Rng([200050, 200051, 200050, 200052, 200056]))
            self.assertIsNone(i2["error"], i2["error"])
            self.assertEqual([a["confId"] for a in i2["arms"]], [200056])
            self.assertEqual(i2["fragments"], {211050: 2, 211051: 1, 211052: 1})
            self.assertEqual(i2["fragment_confs"], [200050, 200051, 200050, 200052])
            confs = [a["confId"] for a in p.hero_arms]
            self.assertEqual(len(confs), 6)
            self.assertEqual(len(set(confs)), 6)  # 无重复实例
            for fid, n in ((211050, 2), (211051, 1), (211052, 1)):
                self.assertEqual(int(p.items.get(str(fid), 0) or 0), n)
            # 两次 x5 各扣 25+25 → 200→150
            self.assertEqual((int(p.items["25031"]), int(p.items["25032"])), (150, 150))

    def test_forge_handler_and_persist_round172(self):
        from unittest import mock

        def _forge_body() -> bytes:
            cost = proto.message(1, proto.vint(1, 25032) + proto.vint(2, 25)) + proto.message(
                1, proto.vint(1, 25031) + proto.vint(2, 25)
            )
            return (
                proto.vint(1, 10001)
                + proto.vint(2, 2)
                + proto.vint(3, 20)
                + proto.vint(7, 0)
                + proto.vint(8, 4)
                + proto.vint(11, 0)
                + proto.vint(13, 1)
                + proto.message(12, cost)
            )

        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items = {"25031": 200, "25032": 200}
            # 第一批 5 件新获得（含本批内 200050/200051/200052/200053/200055 各 1）；
            # 第二批 [200050,200050,200051,200052,200055] 全为已拥有 → 5 个碎片、无新装备。
            seq = [
                200050, 200051, 200052, 200053, 200055,
                200050, 200050, 200051, 200052, 200055,
            ]
            with mock.patch.object(equip_forge.random, "choice", side_effect=seq):
                r1 = game_logic.handle_message(state, make_frame(492, 10, _forge_body()))
                r2 = game_logic.handle_message(state, make_frame(492, 11, _forge_body()))
            self.assertEqual([x.msg_type for x in r1], [493, 552], [x.note for x in r1])
            self.assertEqual([x.msg_type for x in r2], [493, 552], [x.note for x in r2])
            self.assertEqual(r1[0].error_code, 0)
            self.assertEqual(r2[0].error_code, 0)
            self.assertIn("fragments=", r2[0].note)
            self.assertEqual(len(p.hero_arms), 5)
            self.assertEqual(
                {k: int(p.items.get(str(k), 0) or 0) for k in (211050, 211051, 211052, 211055)},
                {211050: 2, 211051: 1, 211052: 1, 211055: 1},
            )
            self.assertEqual((int(p.items["25031"]), int(p.items["25032"])), (150, 150))
            self.assertEqual(int((p.hero_recruit or {}).get("totalWeaponRecruitCnt", 0) or 0), 10)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(len(saved["hero_arms"]), 5)
            self.assertEqual(int(saved["items"].get("211050", 0) or 0), 2)
            self.assertEqual(int(saved["items"].get("211055", 0) or 0), 1)


class Round171ReplicaPoolsFivePullTests(unittest.TestCase):
    """Round 171（D10 复刻池 5 连实机）：6 个复刻池「高级招募 928 帝国币」→ 492 recruitType=2（HRT_Five）→ 5 抽。

    实抓（20:13:32，pool 513 照夜明玉）：`492 seq=198 body=17 4800180438005000400110020881042000`
      = {1:poolId=513, 2:recruitType=2(HRT_Five), 3:poolType=4, 4:0, 7:0, 8:1, 9:0, 10:0}
    6 池逐一（513/413/411/511/412/512）：spentSilver=928、x5、skillPoint+50、poolTotal[pid]=5、
    各出新英雄（42/38/36/41/37/44）；10 连无按钮/无 HRT_Ten 常量（见 R171 证据）。
    """

    REPLICA = (411, 412, 413, 511, 512, 513)

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    def test_five_pull_captured_body_round171(self):
        body = bytes.fromhex("4800180438005000400110020881042000")
        fields = proto.as_dict(body)
        self.assertEqual(int(proto.first_varint(fields, 1)), 513)
        self.assertEqual(int(proto.first_varint(fields, 2)), 2)  # HRT_Five
        self.assertEqual(int(proto.first_varint(fields, 3)), 4)
        self.assertEqual(int(proto.first_varint(fields, 8)), 1)
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            before15 = int(p.coins.get("15", 0) or 0)
            before_sp = int(p.skill_points or 0)
            before_total = int((p.hero_recruit or {}).get("totalRecruitCnt", 0) or 0)
            replies = game_logic.handle_message(state, make_frame(492, 198, body))
            self.assertEqual([r.msg_type for r in replies], [493, 552], [r.note for r in replies])
            self.assertEqual(replies[0].error_code, 0)
            self.assertIn("pool=513 x5", replies[0].note)
            s = proto.as_dict(replies[0].body)
            self.assertEqual(len(s.get(1, [])), 5)
            self.assertNotIn(6, s)  # 非连续招募不写 realRecruitNumInContinue
            self.assertEqual(int(p.coins.get("15", 0) or 0), before15 - 928)
            self.assertEqual(int(p.skill_points or 0), before_sp + 50)
            hr = p.hero_recruit or {}
            self.assertEqual(int((hr.get("poolTotal") or {}).get("513", 0) or 0), 5)
            self.assertEqual(int(hr.get("totalRecruitCnt", 0) or 0), before_total + 5)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(int(saved["coins"].get("15", 0) or 0), before15 - 928)
            self.assertEqual(
                int(((saved.get("hero_recruit") or {}).get("poolTotal") or {}).get("513", 0) or 0), 5
            )

    def test_six_replica_pools_five_pull_round171(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, state, p = self._login(tmp)
            before15 = int(p.coins.get("15", 0) or 0)
            before_sp = int(p.skill_points or 0)
            before_total = int((p.hero_recruit or {}).get("totalRecruitCnt", 0) or 0)
            for i, pid in enumerate(self.REPLICA):
                body = (
                    proto.vint(1, pid)
                    + proto.vint(2, 2)
                    + proto.vint(3, 4)
                    + proto.vint(7, 0)
                    + proto.vint(8, 1)
                    + proto.vint(9, 0)
                    + proto.vint(10, 0)
                )
                replies = game_logic.handle_message(state, make_frame(492, 300 + i, body))
                self.assertEqual([r.msg_type for r in replies], [493, 552], f"pool {pid}: {[r.note for r in replies]}")
                self.assertEqual(replies[0].error_code, 0, f"pool {pid}: {replies[0].note}")
                s = proto.as_dict(replies[0].body)
                self.assertEqual(len(s.get(1, [])), 5, f"pool {pid}")
                hr = p.hero_recruit or {}
                self.assertEqual(int((hr.get("poolTotal") or {}).get(str(pid), 0) or 0), 5, f"pool {pid}")
            self.assertEqual(int(p.coins.get("15", 0) or 0), before15 - 6 * 928)
            self.assertEqual(int(p.skill_points or 0), before_sp + 6 * 50)
            self.assertEqual(int((p.hero_recruit or {}).get("totalRecruitCnt", 0) or 0), before_total + 30)


class Round170DecomposeArmsTests(unittest.TestCase):
    """Round 170（D16 装备碎片分解实机）：背包→装备碎片页签→「分解」→ PopupBox_EquipageRefineResolve → 3618。

    实抓 3618（19:46:33）`body=10 0a080a06100308b8f00c`
      = {1: coreItem ItemArray{items:[{1:itemId=211000(竹节弓碎片 q3), 2:itemNum=3}]}}
    规则（Equip_CoreItem_DecomposeRule）：q3 稀有→1 熔火石；q4 史诗→2 熔火石；
    q5 传说→20 熔火石+20 乌金陨铁。服务端 → 3619 {1: itemRet ItemArray} + 552，扣碎片入包材料。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _body(items: dict[int, int]) -> bytes:
        inner = b"".join(
            proto.message(1, proto.vint(1, iid) + proto.vint(2, num)) for iid, num in items.items()
        )
        return proto.message(1, inner)

    def test_decompose_captured_body_round170(self):
        body = bytes.fromhex("0a080a06100308b8f00c")
        parsed = proto.as_dict(body)
        arr = proto.as_dict(proto.first_bytes(parsed, 1))
        entries = [proto.as_dict(x) for x in arr.get(1, [])]
        self.assertEqual(len(entries), 1)
        self.assertEqual(int(proto.first_varint(entries[0], 1)), 211000)  # 竹节弓碎片
        self.assertEqual(int(proto.first_varint(entries[0], 2)), 3)
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.items["211000"] = 3
            replies = game_logic.handle_message(state, make_frame(3618, 28, body))
            self.assertEqual([r.msg_type for r in replies], [3619, 552], [r.note for r in replies])
            self.assertEqual(replies[0].error_code, 0)
            r = proto.as_dict(replies[0].body)
            ret_arr = proto.as_dict(proto.first_bytes(r, 1))
            ret = {
                int(proto.first_varint(proto.as_dict(x), 1)): int(proto.first_varint(proto.as_dict(x), 2))
                for x in ret_arr.get(1, [])
            }
            self.assertEqual(ret, {25034: 3})  # 3 个稀有碎片 → 3 熔火石
            self.assertNotIn("211000", p.items)
            self.assertEqual(int(p.items.get("25034", 0) or 0), 3)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(int(saved["items"].get("25034", 0) or 0), 3)
            self.assertNotIn("211000", saved["items"])

    def test_decompose_all_qualities_round170(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, state, p = self._login(tmp)
            p.items["211000"] = 3   # 竹节弓碎片 q3
            p.items["211004"] = 2   # 洞幽羽扇碎片 q4
            p.items["211050"] = 2   # 百里剑碎片 q5
            body = self._body({211000: 3, 211004: 2, 211050: 2})
            replies = game_logic.handle_message(state, make_frame(3618, 30, body))
            self.assertEqual([r.msg_type for r in replies], [3619, 552], [r.note for r in replies])
            self.assertEqual(replies[0].error_code, 0)
            r = proto.as_dict(replies[0].body)
            ret_arr = proto.as_dict(proto.first_bytes(r, 1))
            ret = {
                int(proto.first_varint(proto.as_dict(x), 1)): int(proto.first_varint(proto.as_dict(x), 2))
                for x in ret_arr.get(1, [])
            }
            self.assertEqual(ret, {25034: 3 + 4 + 40, 25035: 40})  # 47 熔火石 + 40 乌金陨铁
            for fid in ("211000", "211004", "211050"):
                self.assertNotIn(fid, p.items)
            self.assertEqual(int(p.items.get("25034", 0) or 0), 47)
            self.assertEqual(int(p.items.get("25035", 0) or 0), 40)

    def test_decompose_rejects_bad_requests_round170(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, state, p = self._login(tmp)
            p.items["211000"] = 1
            before_25034 = int(p.items.get("25034", 0) or 0)
            # 数量不足 → 拒绝且不扣不发
            r = game_logic.handle_message(state, make_frame(3618, 40, self._body({211000: 2})))
            self.assertEqual([x.msg_type for x in r], [3619])
            self.assertEqual((r[0].error_code, r[0].note), (1, "ITEM_NOT_ENOUGH"))
            self.assertEqual(int(p.items.get("211000", 0) or 0), 1)
            self.assertEqual(int(p.items.get("25034", 0) or 0), before_25034)
            # 非装备碎片（熔火石本身）→ NOT_FRAGMENT
            r = game_logic.handle_message(state, make_frame(3618, 41, self._body({25034: 1})))
            self.assertEqual((r[0].error_code, r[0].note), (1, "NOT_FRAGMENT"))
            # 空 coreItem → EMPTY_CORE_ITEM
            r = game_logic.handle_message(state, make_frame(3618, 42, b""))
            self.assertEqual((r[0].error_code, r[0].note), (1, "EMPTY_CORE_ITEM"))
            self.assertEqual(int(p.items.get("211000", 0) or 0), 1)


class Round169ContinuousRecruitTests(unittest.TestCase):
    """Round 169（D10 连续招募实机）：精锐招募（池 1, HRPT_Base）「连续招募」弹窗 → 492。

    实抓 492（19:22:53，18B）`4800180138005000400110040801300a2000`
      = {1:poolId=1, 2:recruitType=4(HRT_Continue), 3:poolType=1(HRPT_Base),
         4:0, 6:continueRecruitNum=10, 7:0, 8:payMode=1, 9:0, 10:0}
    服务端按 pool_cost(1,10)=5000 铜币扣费；493 需带 field6 realRecruitNumInContinue（实际完成次数），
    否则 PopupBox_HeroLotteryNew.RefreshUI 在 HeroLotteryUtil.GetCostCoinByType(nil) 报错、汇总页停在默认值。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    def test_continuous_recruit_captured_body_round169(self):
        self.assertGreaterEqual(hero_recruit.MAX_RECRUIT_COUNT, 748)  # 官方滑块可达 748
        # 实抓 492 body 字段语义（按 proto 解析，与客户端字节序无关）
        fields = proto.as_dict(bytes.fromhex("4800180138005000400110040801300a2000"))
        self.assertEqual(int(proto.first_varint(fields, 1)), 1)   # poolId
        self.assertEqual(int(proto.first_varint(fields, 2)), 4)   # recruitType=HRT_Continue
        self.assertEqual(int(proto.first_varint(fields, 3)), 1)   # poolType=HRPT_Base
        self.assertEqual(int(proto.first_varint(fields, 6)), 10)  # continueRecruitNum
        self.assertEqual(int(proto.first_varint(fields, 8)), 1)   # payMode
        with tempfile.TemporaryDirectory() as tmp:
            _, state, p = self._login(tmp)
            before_copper = int(p.coins.get("2", 0) or 0)
            before_sp = int(p.skill_points or 0)
            before_total = int((p.hero_recruit or {}).get("totalRecruitCnt", 0) or 0)
            replies = game_logic.handle_message(
                state,
                make_frame(492, 59, bytes.fromhex("4800180138005000400110040801300a2000")),
            )
            self.assertEqual([r.msg_type for r in replies], [493, 552], [r.note for r in replies])
            self.assertEqual(replies[0].error_code, 0)
            s = proto.as_dict(replies[0].body)
            self.assertEqual(len(s.get(1, [])), 10)             # pulls=10（field1 ItemArray×10）
            self.assertEqual(int(proto.first_varint(s, 6, 0)), 10)  # realRecruitNumInContinue
            hr = p.hero_recruit or {}
            self.assertEqual(int((hr.get("poolTotal") or {}).get("1", 0) or 0), 10)
            self.assertEqual(int(hr.get("totalRecruitCnt", 0) or 0), before_total + 10)
            # 铜币：coins['2'] 与 resources['7'].stock 同步扣 5000
            self.assertEqual(int(p.coins.get("2", 0) or 0), before_copper - 5000)
            self.assertEqual(int(float(p.resources["7"]["stock"])), before_copper - 5000)
            self.assertEqual(int(p.skill_points or 0), before_sp)  # 池 1 每抽 0 技能点

    def test_base_pools_hidden_by_default_and_diag_toggle_round169(self):
        """默认仍是 R168 展示（隐藏 1 精锐招募 / 2 传奇现世）；诊断开关可临时展示 1/2 以实机验证连续招募。"""
        self.assertEqual(hero_recruit.BASE_POOLS_DIAG, ())
        self.assertNotIn(1, hero_recruit.DISPLAY_POOL_IDS)
        self.assertNotIn(2, hero_recruit.DISPLAY_POOL_IDS)
        m = proto.as_dict(hero_recruit.build_time_limit_pool_s2c(player=None))
        shown = [int(proto.first_varint(proto.as_dict(x), 1, 0) or 0) for x in m.get(1, [])]
        self.assertEqual(len(shown), 51)
        self.assertNotIn(1, shown)
        self.assertNotIn(2, shown)
        # 诊断态（env CFDG_RECRUIT_SHOW_BASE_POOLS=1 时模块导入后等价）：1/2 加入展示
        diag = (1, 2) + tuple(hero_recruit.DISPLAY_POOL_IDS)
        from unittest import mock

        with mock.patch.object(hero_recruit, "DISPLAY_POOL_IDS", diag), mock.patch.object(
            hero_recruit, "BASE_POOLS_DIAG", (1, 2)
        ):
            m2 = proto.as_dict(hero_recruit.build_time_limit_pool_s2c(player=None))
        shown2 = [int(proto.first_varint(proto.as_dict(x), 1, 0) or 0) for x in m2.get(1, [])]
        self.assertEqual(len(shown2), 53)
        self.assertIn(1, shown2)
        self.assertIn(2, shown2)

    def test_continuous_recruit_large_count_and_single_no_field6_round169(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            _, state, p = self._login(tmp)
            p.resources["7"]["stock"] = 400000.0
            p.coins["2"] = 400000
            p.hero_recruit = p.hero_recruit or {}
            p.hero_recruit["poolTotal"] = {}
            p.hero_recruit["totalRecruitCnt"] = 0
            p.hero_recruit["dailyRecruitCnt"] = 0
            # 连续招募 60 次（旧上限 30 会被截断；R169 提高 MAX 后应全量执行）
            body60 = (
                proto.vint(1, 1)
                + proto.vint(2, 4)
                + proto.vint(3, 1)
                + proto.vint(6, 60)
                + proto.vint(8, 1)
            )
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 60, body60))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 60)
            self.assertEqual(int(proto.first_varint(s, 6, 0)), 60)
            self.assertEqual(int(p.coins.get("2", 0) or 0), 400000 - 60 * 500)
            self.assertEqual(int((p.hero_recruit.get("poolTotal") or {}).get("1", 0) or 0), 60)
            # 普通单抽（recruitType=1）：不写 field6（realRecruitNumInContinue 仅连续招募语义）
            body1 = proto.vint(1, 1) + proto.vint(2, 1) + proto.vint(3, 1) + proto.vint(7, 0) + proto.vint(8, 1)
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r1 = game_logic.handle_message(state, make_frame(492, 61, body1))
            self.assertEqual(r1[0].msg_type, 493)
            s1 = proto.as_dict(r1[0].body)
            self.assertEqual(len(s1.get(1, [])), 1)
            self.assertNotIn(6, s1)

    def test_continuous_recruit_autostop_sets_actual_count_round169(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            _, state, p = self._login(tmp)
            p.resources["7"]["stock"] = 1200.0
            p.coins["2"] = 1200
            p.hero_recruit = p.hero_recruit or {}
            p.hero_recruit["poolTotal"] = {}
            p.hero_recruit["totalRecruitCnt"] = 0
            p.hero_recruit["dailyRecruitCnt"] = 0
            body = proto.vint(1, 1) + proto.vint(2, 4) + proto.vint(3, 1) + proto.vint(6, 10) + proto.vint(8, 1)
            with mock.patch.object(hero_recruit, "_draw_one", return_value=[(20053, 1)]):
                r = game_logic.handle_message(state, make_frame(492, 70, body))
            self.assertEqual([x.msg_type for x in r], [493, 552], [x.note for x in r])
            s = proto.as_dict(r[0].body)
            self.assertEqual(len(s.get(1, [])), 2)               # 铜币 1200 只够 2 抽
            self.assertEqual(int(proto.first_varint(s, 6, 0)), 2)  # 实际完成次数=2（非请求 10）
            self.assertEqual(int(float(p.resources["7"]["stock"])), 200)
            self.assertEqual(int((p.hero_recruit.get("poolTotal") or {}).get("1", 0) or 0), 2)


class Round168ReplicaPoolsDisplayTests(unittest.TestCase):
    """Round 168（D10 复刻池其余核查）：5 个复刻池补入展示/分组/价格/缺组预览并可直接抽卡。

    热更表（HeroRecruitGeneralPool_replace.pbin，142 行）中官方复刻池共 6 个：
      411 争锋集结1 / 412 四海月明 / 413 机算无遗 / 511 争锋集结2 / 512 决胜千里 / 513 照夜明玉
    R167 仅 512 在 TIME_LIMIT_POOLS（1288 field1）→ 实机可选中/可抽；R168 把其余 5 个
    补入 TIME_LIMIT_POOLS、POOL_GROUP（=官方 f50=1000+f16，使 552 extroInfo/recruitLimit
    覆盖）、POOL_NAMES、POOL_COST_CFG（官方 f8：帝国币 198/928）与 MISSING_GROUP_POOL_IDS。
    """

    REPLICA = {
        411: ("争锋集结1", 1036, 36),
        412: ("四海月明", 1037, 37),
        413: ("机算无遗", 1038, 38),
        511: ("争锋集结2", 1041, 41),
        512: ("决胜千里", 1044, 44),
        513: ("照夜明玉", 1042, 42),
    }

    def test_replica_pools_config_round168(self):
        for pid, (name, group, featured) in self.REPLICA.items():
            self.assertIn(pid, hero_recruit.TIME_LIMIT_POOLS, f"复刻池 {pid} 未入限时展示列表")
            self.assertIn(pid, hero_recruit.DISPLAY_POOL_IDS)
            self.assertEqual(hero_recruit.POOL_NAMES.get(pid), name)
            self.assertEqual(hero_recruit.POOL_GROUP.get(pid), group)
            self.assertEqual(hero_recruit._featured_hero(pid), featured)
            self.assertEqual(
                hero_recruit.POOL_COST_CFG.get(pid), {"coin": 15, "single": 198, "five": 928}
            )
            self.assertIn(pid, hero_recruit.MISSING_GROUP_POOL_IDS)
            # 1337 奖池预览可构建且含 featured 英雄奖励包
            prev = proto.as_dict(hero_recruit.build_pool_preview_s2c(pid))
            rids = [proto.first_varint(proto.as_dict(x), 1) for x in prev.get(2, [])]
            self.assertIn(2000000 + featured, rids, f"复刻池 {pid} 预览缺 featured")

    def test_replica_pools_captured_492_round168(self):
        """以 R167 实抓 492 形状（{1:poolId,2:1,3:4,7:0,8:1,9:0,10:0}）逐一抽 5 个新复刻池：
        493+552、errorCode=0、帝国币 -198、技能点 +10、poolTotal[pid]=1、totalRecruitCnt +1。"""
        for pid in (411, 412, 413, 511, 513):
            body = (
                proto.vint(1, pid)
                + proto.vint(2, 1)
                + proto.vint(3, 4)
                + proto.vint(7, 0)
                + proto.vint(8, 1)
                + proto.vint(9, 0)
                + proto.vint(10, 0)
            )
            with tempfile.TemporaryDirectory() as tmp:
                store = player_data.PlayerStore(tmp)
                state = game_logic.PeerState(store=store)
                game_logic.handle_message(
                    state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
                )
                p = state.player
                before15 = int(p.coins.get("15", 0) or 0)
                before_sp = int(p.skill_points or 0)
                before_total = int((p.hero_recruit or {}).get("totalRecruitCnt", 0) or 0)
                replies = game_logic.handle_message(state, make_frame(492, 10, body))
                self.assertEqual([r.msg_type for r in replies], [493, 552], f"pool {pid}")
                self.assertEqual(replies[0].error_code, 0, f"pool {pid}: {replies[0].note}")
                self.assertIn(f"pool={pid}", replies[0].note)
                self.assertEqual(int(p.coins.get("15", 0) or 0), before15 - 198, f"pool {pid}")
                self.assertEqual(int(p.skill_points or 0), before_sp + 10, f"pool {pid}")
                hr = p.hero_recruit or {}
                self.assertEqual(int((hr.get("poolTotal") or {}).get(str(pid), 0) or 0), 1)
                self.assertEqual(int(hr.get("totalRecruitCnt", 0) or 0), before_total + 1)
                # 存档落盘核对（直接读 players/player-<uid>.json）
                import json as _json

                saved_path = os.path.join(tmp, "players", f"player-{int(p.uid)}.json")
                with open(saved_path, encoding="utf-8") as fh:
                    saved = _json.load(fh)
                self.assertEqual(int(saved["coins"].get("15", 0) or 0), before15 - 198)
                self.assertEqual(
                    int(((saved.get("hero_recruit") or {}).get("poolTotal") or {}).get(str(pid), 0) or 0),
                    1,
                )

    def test_replica_pools_in_1288_and_552_round168(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            m = proto.as_dict(hero_recruit.build_time_limit_pool_s2c(player=p))
            shown = [int(proto.first_varint(proto.as_dict(x), 1, 0) or 0) for x in m.get(1, [])]
            for pid in self.REPLICA:
                self.assertIn(pid, shown, f"复刻池 {pid} 未出现在 1288 field1")
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25) or b"")
            hr = proto.as_dict(proto.first_bytes(hi, 2) or b"")
            ex = {int(proto.first_varint(proto.as_dict(x), 1, 0) or 0) for x in hr.get(26, [])}
            lim = {int(proto.first_varint(proto.as_dict(x), 1, 0) or 0) for x in hr.get(25, [])}
            for pid in self.REPLICA:
                self.assertIn(pid, ex, f"552 extroInfo 缺复刻池 {pid}")
                self.assertIn(pid, lim, f"552 recruitLimit 缺复刻池 {pid}")


class Round167ReplicaPoolRecruitTests(unittest.TestCase):
    """Round 167（D10 复刻池抽卡实机）：复刻池 512「决胜千里」在招募页限时池可直接抽卡。

    实抓（18:55:26）：492 body `4800180438005000400110010880042000`
    = {1: poolId=512, 2: recruitType=1, 3: poolType=4, 7: 0, 8: payMode=1, 9: 0, 10: 0}
    → 493（43B）+ 552；扣帝国币（coins['15']）198、技能点 +10、poolTotal['512']=1、totalRecruitCnt +1。
    说明：R155 结论仅指复刻日历弹窗内无选池/复刻抽卡入口；复刻池作为限时池列于招募页（左侧列表可见
    「决胜千里」等）可直接抽取 → R167 实机闭环并重登保持（保底 10→9）。
    """

    def test_replica_pool_512_captured_body_round167(self):
        body = bytes.fromhex("4800180438005000400110010880042000")
        fields = proto.as_dict(body)
        self.assertEqual(int(proto.first_varint(fields, 1)), 512)
        self.assertEqual(int(proto.first_varint(fields, 2)), 1)
        self.assertEqual(int(proto.first_varint(fields, 3)), 4)
        self.assertEqual(int(proto.first_varint(fields, 8)), 1)
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            state = game_logic.PeerState(store=store)
            game_logic.handle_message(
                state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
            )
            p = state.player
            before15 = int(p.coins.get("15", 0) or 0)
            before_sp = int(p.skill_points or 0)
            before_total = int((p.hero_recruit or {}).get("totalRecruitCnt", 0) or 0)
            r = game_logic.handle_message(state, make_frame(492, 221, body))
            self.assertEqual([x.msg_type for x in r], [493, 552])
            self.assertEqual(r[0].error_code, 0)
            self.assertTrue(r[0].body)
            self.assertEqual(int(p.coins.get("15", 0) or 0), before15 - 198)
            self.assertEqual(int(p.skill_points or 0), before_sp + 10)
            hr = p.hero_recruit or {}
            self.assertEqual(int((hr.get("poolTotal") or {}).get("512", 0) or 0), 1)
            self.assertEqual(int(hr.get("totalRecruitCnt", 0) or 0), before_total + 1)
            # 存档落盘核对（直接读 players/player-<uid>.json；store.reload 的缓存行为不在此断言）
            import json as _json

            saved_path = os.path.join(tmp, "players", f"player-{int(p.uid)}.json")
            with open(saved_path, encoding="utf-8") as fh:
                saved = _json.load(fh)
            self.assertEqual(int(saved["coins"].get("15", 0) or 0), before15 - 198)
            self.assertEqual(
                int(((saved.get("hero_recruit") or {}).get("poolTotal") or {}).get("512", 0) or 0), 1
            )


class Round156HeroSkillCategoryTests(unittest.TestCase):
    """Round 156（D15 第二装配槽口径）：proto_HeroSkill.category(5) 下发（HeroSkillCategory：1 主将/2 固有/3 装配）。

    实机：客户端「解锁技能槽位」工具提示列出“英雄20级/固有技能达到10级/激活天赋II阶”三条件；
    此前 552 skill(7)/skill(13) 未发 category(5)。R156 在 hero.skill(7) 与 heroInfo.skill(13) 补发
    category（按 HERO_SKILLS[hero] 基技能顺序：index0=1 主将技、index1=2 固有技能、其余=3 装配技能）。
    注：实机给孙武注入 天赋 I–IV + 兵者诡道(200063) Lv10/阶10 后工具提示仍显示“兵者诡道技能达到10级”
    未达成 → 客户端该条件判定源仍未明，第二装配槽实机仍未闭环（如实 ⚠️）。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    def test_skill_category_emitted_round156(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # 给孙武(14) 配第三技能 200034（额外装配槽）以验证 category=3
            h14 = next(x for x in p.heroes if int(x["id"]) == 14)
            h14["skills"] = [200016, 200063, 200034]
            if not any(int(s["id"]) == 200034 for s in p.skills):
                p.skills.append({"id": 200034, "level": 1, "stage": 1})
            ua = proto.as_dict(player_data.build_user_attr(p))
            hi = proto.as_dict(proto.first_bytes(ua, 25))
            hd = [proto.as_dict(bytes(x)) for x in hi.get(1, [])]
            e14 = next(x for x in hd if int(proto.first_varint(x, 1)) == 14)
            cats = {}
            for raw in e14.get(7, []):
                m = proto.as_dict(bytes(raw))
                cats[int(proto.first_varint(m, 1))] = int(proto.first_varint(m, 5, -1))
            self.assertEqual(cats, {200016: 1, 200063: 2, 200034: 3}, cats)
            # heroInfo.skill(13)：同样带 category
            s13 = {}
            for raw in hi.get(13, []):
                m = proto.as_dict(bytes(raw))
                sid = int(proto.first_varint(m, 1))
                if sid in (200016, 200063, 200034):
                    s13[sid] = int(proto.first_varint(m, 5, -1))
            self.assertEqual(s13, {200016: 1, 200063: 2, 200034: 3}, s13)


class Round154TalentCoreTests(unittest.TestCase):
    """Round 154（D15 后续）：天赋核心 841 镶嵌 / 843 吞噬升级（服务端实现+单测；UI 入口未定位 ⚠️）。

    552 proto_HeroInfo.talentCoreItem(4) repeated proto_HeroTalentCoreItem{1:id, 2:confId, 3:level,
    4:exp, 5:subAttrId, 6:bindHeroId}；空时 talentCoreItem_is_cleared(4004)=true。
    841 {heroId, talentId, coreItemId} → 842 + 552；843 {coreItemId, foodCoreItemId[]} → 844 + 552。
    自建数值：狗粮经验=100×狗粮等级；L→L+1 需 100×L 经验；上限 10；绑定的核心不可作狗粮。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _hero_info(reply):
        ua = proto.as_dict(proto.first_bytes(proto.as_dict(reply.body), 1))
        ua = proto.as_dict(proto.first_bytes(ua, 1))
        return proto.as_dict(proto.first_bytes(ua, 25))

    def _cores(self, p):
        return [
            {"id": 1, "confId": 910001, "level": 1, "exp": 0, "subAttrId": 0, "bindHeroId": 0},
            {"id": 2, "confId": 910002, "level": 2, "exp": 0, "subAttrId": 0, "bindHeroId": 0},
            {"id": 3, "confId": 910003, "level": 1, "exp": 0, "subAttrId": 0, "bindHeroId": 0},
        ]

    def test_talent_core_552_and_position_set_841_round154(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            # 空背包：552 heroInfo 发 talentCoreItem_is_cleared(4004)=true
            r = game_logic.handle_message(state, make_frame(108, 4, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387)))
            root = next(x for x in r if x.msg_type == 552)
            hi = self._hero_info(root)
            self.assertTrue(int(proto.first_varint(hi, 4004, 0) or 0) == 1)
            self.assertFalse(hi.get(4))
            # 841 镶嵌：hero=18, talent=2, core=1
            p.talent_cores = self._cores(p)
            r = game_logic.handle_message(
                state,
                make_frame(841, 2, proto.vint(1, 18) + proto.vint(2, 2) + proto.vint(3, 1)),
            )
            self.assertEqual([x.msg_type for x in r], [552, 842], [x.note for x in r])
            c1 = next(c for c in p.talent_cores if c["id"] == 1)
            self.assertEqual((c1["bindHeroId"], c1["talentId"]), (18, 2))
            hi = self._hero_info(r[0])
            f4 = [proto.as_dict(bytes(x)) for x in hi.get(4, [])]
            e1 = next(x for x in f4 if int(proto.first_varint(x, 1)) == 1)
            self.assertEqual(
                (int(proto.first_varint(e1, 2)), int(proto.first_varint(e1, 3)), int(proto.first_varint(e1, 6))),
                (910001, 1, 18),
            )
            # 同节点换核心 3 → 核心 1 解绑、核心 3 绑定
            r = game_logic.handle_message(
                state,
                make_frame(841, 3, proto.vint(1, 18) + proto.vint(2, 2) + proto.vint(3, 3)),
            )
            self.assertEqual([x.msg_type for x in r], [552, 842], [x.note for x in r])
            c1 = next(c for c in p.talent_cores if c["id"] == 1)
            c3 = next(c for c in p.talent_cores if c["id"] == 3)
            self.assertEqual((c1["bindHeroId"], c1["talentId"]), (0, 0))
            self.assertEqual((c3["bindHeroId"], c3["talentId"]), (18, 2))
            # 核心 3 改绑 hero=16, talent=5
            r = game_logic.handle_message(
                state,
                make_frame(841, 4, proto.vint(1, 16) + proto.vint(2, 5) + proto.vint(3, 3)),
            )
            self.assertEqual([x.msg_type for x in r], [552, 842], [x.note for x in r])
            self.assertEqual((c3["bindHeroId"], c3["talentId"]), (16, 5))
            # 错误
            r = game_logic.handle_message(state, make_frame(841, 5, proto.vint(1, 9999) + proto.vint(2, 2) + proto.vint(3, 1)))
            self.assertEqual((r[0].msg_type, r[0].error_code, r[0].note), (842, 1, "HERO_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(841, 6, proto.vint(1, 18) + proto.vint(2, 9) + proto.vint(3, 1)))
            self.assertEqual((r[0].msg_type, r[0].note), (842, "TALENT_NOT_FOUND"))
            r = game_logic.handle_message(state, make_frame(841, 7, proto.vint(1, 18) + proto.vint(2, 2) + proto.vint(3, 99)))
            self.assertEqual((r[0].msg_type, r[0].note), (842, "CORE_NOT_FOUND"))

    def test_talent_core_eat_843_round154(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            p.talent_cores = self._cores(p)
            # 核心 1 吃核心 2（Lv2 → 200 经验）：Lv1→2 需 100，余 100（Lv2→3 需 200）→ Lv2 exp=100
            r = game_logic.handle_message(
                state, make_frame(843, 2, proto.vint(1, 1) + proto.vint(2, 2))
            )
            self.assertEqual([x.msg_type for x in r], [552, 844], [x.note for x in r])
            c1 = next(c for c in p.talent_cores if c["id"] == 1)
            self.assertEqual((c1["level"], c1["exp"]), (2, 100))
            self.assertEqual(sorted(c["id"] for c in p.talent_cores), [1, 3])
            hi = self._hero_info(r[0])
            f4 = [proto.as_dict(bytes(x)) for x in hi.get(4, [])]
            e1 = next(x for x in f4 if int(proto.first_varint(x, 1)) == 1)
            self.assertEqual((int(proto.first_varint(e1, 3)), int(proto.first_varint(e1, 4))), (2, 100))
            # 错误：空/吃自己/重复/不存在/已绑定
            r = game_logic.handle_message(state, make_frame(843, 3, proto.vint(1, 1)))
            self.assertEqual((r[0].msg_type, r[0].note), (844, "NO_FOOD_CORE"))
            r = game_logic.handle_message(state, make_frame(843, 4, proto.vint(1, 1) + proto.vint(2, 1)))
            self.assertEqual((r[0].msg_type, r[0].note), (844, "FOOD_IS_SELF"))
            r = game_logic.handle_message(state, make_frame(843, 5, proto.vint(1, 1) + proto.vint(2, 3) + proto.vint(2, 3)))
            self.assertEqual((r[0].msg_type, r[0].note), (844, "FOOD_DUPLICATE"))
            r = game_logic.handle_message(state, make_frame(843, 6, proto.vint(1, 1) + proto.vint(2, 99)))
            self.assertEqual((r[0].msg_type, r[0].note), (844, "FOOD_NOT_FOUND"))
            c3 = next(c for c in p.talent_cores if c["id"] == 3)
            c3["bindHeroId"] = 18
            r = game_logic.handle_message(state, make_frame(843, 7, proto.vint(1, 1) + proto.vint(2, 3)))
            self.assertEqual((r[0].msg_type, r[0].note), (844, "FOOD_BOUND"))
            r = game_logic.handle_message(state, make_frame(843, 8, proto.vint(1, 99) + proto.vint(2, 3)))
            self.assertEqual((r[0].msg_type, r[0].note), (844, "CORE_NOT_FOUND"))
            # 失败不扣狗粮：核心 3 仍在
            self.assertIn(3, [c["id"] for c in p.talent_cores])
            # 解绑后继续吃核心 3（Lv1 → +100）：Lv2 exp=100 + 100 = 200 → Lv3 exp=0
            c3["bindHeroId"] = 0
            r = game_logic.handle_message(state, make_frame(843, 9, proto.vint(1, 1) + proto.vint(2, 3)))
            self.assertEqual([x.msg_type for x in r], [552, 844], [x.note for x in r])
            c1 = next(c for c in p.talent_cores if c["id"] == 1)
            self.assertEqual((c1["level"], c1["exp"]), (3, 0))
            self.assertEqual([c["id"] for c in p.talent_cores], [1])


class Round153HeroResetExtTests(unittest.TestCase):
    """Round 153（D17 剩余）：英雄重置扩展协议 1948/2936/1219/1905（服务端实现+单测；UI 入口未定位 ⚠️）。

    - 1948 ResetHeroSoldierType {heroId, soldierType} → 1949 + 552（hero.selectSoldierAndStyleInfo(51)）
    - 2936 ResetHeroInbornAbility {heroId} → 2937 + 552（hero.inbornAbilibyInfo(52)）
    - 1219 ResetInherentHeroSkill {skillId, heroId, coinType} → 1220 + 552（固有技能等级→1、返还技能点；
      第三技能须为空或 Lv≤1）
    - 1905 ResetEquipSkill {skillId, heroId, coinType} → 1906 + 552（装配技能等级→1、返还技能点、保持装配）
    自建规则（coinType 不扣费、冷却等）见 hero_reset_ext.py。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _user_attr(reply):
        root = proto.as_dict(reply.body)
        ra = proto.as_dict(proto.first_bytes(root, 1))
        return proto.as_dict(proto.first_bytes(ra, 1))

    @staticmethod
    def _hero18(ua):
        hinfo = proto.as_dict(proto.first_bytes(ua, 25))
        hd = [proto.as_dict(bytes(x)) for x in hinfo.get(1, [])]
        return next(x for x in hd if int(proto.first_varint(x, 1, 0) or 0) == 18)

    def test_reset_soldier_type_1948_round153(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            r = game_logic.handle_message(
                state, make_frame(1948, 2, proto.vint(1, 18) + proto.vint(2, 1))
            )
            self.assertEqual([x.msg_type for x in r], [552, 1949], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            h = next(x for x in p.heroes if int(x["id"]) == 18)
            sel = h.get("select_soldier") or {}
            self.assertEqual((sel.get("soldierType"), sel.get("selectSoldierCnt")), (1, 1))
            self.assertGreater(int(sel.get("nextSelectSoldierTagSec", 0)), 0)
            h18 = self._hero18(self._user_attr(r[0]))
            f51 = proto.as_dict(proto.first_bytes(h18, 51) or b"")
            self.assertEqual(int(proto.first_varint(f51, 1, 0) or 0), 1)
            self.assertEqual(
                int(proto.first_varint(f51, 3, 0) or 0), int(sel["nextSelectSoldierTagSec"])
            )
            # 校验错误
            r2 = game_logic.handle_message(
                state, make_frame(1948, 3, proto.vint(1, 9999) + proto.vint(2, 1))
            )
            self.assertEqual((r2[0].msg_type, r2[0].error_code, r2[0].note), (1949, 1, "HERO_NOT_FOUND"))
            r3 = game_logic.handle_message(
                state, make_frame(1948, 4, proto.vint(1, 18) + proto.vint(2, 99))
            )
            self.assertEqual((r3[0].msg_type, r3[0].note), (1949, "SOLDIER_TYPE_INVALID"))

    def test_reset_inborn_ability_2936_round153(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            h = next(x for x in p.heroes if int(x["id"]) == 18)
            h["inborn_ability"] = {
                "totalInbornAbilibyPoint": 5,
                "usedInbornAbilibyPoint": 2,
                "inbornAbiliby": [{"id": 101, "level": 1}, {"id": 102, "level": 1}],
                "resetTimes": 0,
            }
            r = game_logic.handle_message(state, make_frame(2936, 2, proto.vint(1, 18)))
            self.assertEqual([x.msg_type for x in r], [552, 2937], [x.note for x in r])
            ib = h["inborn_ability"]
            self.assertEqual((ib["totalInbornAbilibyPoint"], ib["usedInbornAbilibyPoint"]), (5, 0))
            self.assertEqual(ib["inbornAbiliby"], [])
            self.assertEqual(ib["resetTimes"], 1)
            self.assertGreater(int(ib["nextCanResetTimeSec"]), 0)
            h18 = self._hero18(self._user_attr(r[0]))
            f52 = proto.as_dict(proto.first_bytes(h18, 52) or b"")
            self.assertEqual(int(proto.first_varint(f52, 1, 0) or 0), 5)
            self.assertEqual(int(proto.first_varint(f52, 2, 0) or 0), 0)
            self.assertEqual(int(proto.first_varint(f52, 4, 0) or 0), 1)
            self.assertFalse(f52.get(3))
            # 冷却中拒绝
            r2 = game_logic.handle_message(state, make_frame(2936, 3, proto.vint(1, 18)))
            self.assertEqual((r2[0].msg_type, r2[0].error_code, r2[0].note), (2937, 1, "INBORN_RESET_CD"))
            r3 = game_logic.handle_message(state, make_frame(2936, 4, proto.vint(1, 9999)))
            self.assertEqual(r3[0].note, "HERO_NOT_FOUND")

    def test_reset_inherent_and_equip_skill_1219_1905_round153(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            inh = player_data._inherent_skill_id(18)  # 200008
            self.assertEqual(inh, 200008)
            sk = {int(s["id"]): s for s in p.skills}
            for sid in (200065, 200008, 200034):
                if sid not in sk:
                    p.skills.append({"id": sid, "level": 1, "stage": 1})
            sk = {int(s["id"]): s for s in p.skills}
            h18 = next(x for x in p.heroes if int(x["id"]) == 18)
            h18["skills"] = [200065, 200008, 200034]  # 主将技 + 固有技能 + 第三技能（额外装配槽）
            # 固有技能 Lv5，第三技能 200034 默认 Lv1 → 允许重置固有技能
            sk[200008]["level"] = 5
            sk[200034]["level"] = 1
            before_pts = int(p.skill_points)
            r = game_logic.handle_message(
                state,
                make_frame(1219, 2, proto.vint(1, inh) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual([x.msg_type for x in r], [552, 1220], [x.note for x in r])
            refund = player_data.hero_skill_spent_points(5, player_data.hero_skill_quality(inh))
            self.assertEqual(sk[200008]["level"], 1)
            self.assertEqual(int(p.skill_points), before_pts + refund)
            # 第三技能 Lv2 时拒绝固有技能重置
            sk[200008]["level"] = 3
            sk[200034]["level"] = 2
            r2 = game_logic.handle_message(
                state,
                make_frame(1219, 3, proto.vint(1, inh) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual(
                (r2[0].msg_type, r2[0].error_code, r2[0].note),
                (1220, 1, "INHERENT_RESET_BLOCKED_BY_EQUIP_SKILL"),
            )
            # 非固有技能 / 等级过低
            r3 = game_logic.handle_message(
                state,
                make_frame(1219, 4, proto.vint(1, 200065) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual(r3[0].note, "SKILL_NOT_INHERENT")
            sk[200034]["level"] = 1
            sk[200008]["level"] = 1
            r4 = game_logic.handle_message(
                state,
                make_frame(1219, 5, proto.vint(1, inh) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual(r4[0].note, "SKILL_AT_MIN_LEVEL")
            # 1905 装配技能重置：200034 Lv4 → Lv1 返还技能点、仍装配
            sk[200034]["level"] = 4
            pts2 = int(p.skill_points)
            r5 = game_logic.handle_message(
                state,
                make_frame(1905, 6, proto.vint(1, 200034) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual([x.msg_type for x in r5], [552, 1906], [x.note for x in r5])
            refund4 = player_data.hero_skill_spent_points(4, player_data.hero_skill_quality(200034))
            self.assertEqual(sk[200034]["level"], 1)
            self.assertEqual(int(p.skill_points), pts2 + refund4)
            h = next(x for x in p.heroes if int(x["id"]) == 18)
            self.assertIn(200034, player_data.hero_equipped_skills(h))
            # 已最低级 / 未装配
            r6 = game_logic.handle_message(
                state,
                make_frame(1905, 7, proto.vint(1, 200034) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual(r6[0].note, "SKILL_AT_MIN_LEVEL")
            r7 = game_logic.handle_message(
                state,
                make_frame(1905, 8, proto.vint(1, 200016) + proto.vint(2, 18) + proto.vint(3, 2)),
            )
            self.assertEqual(r7[0].note, "SKILL_NOT_EQUIPPED")


class Round179StoneTests(unittest.TestCase):
    """Round 179（D16 符文石/Cameo）：3678 MountStone（镶嵌/卸下）→ 3679（空）+ 552。

    proto：MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType} → MountStone_S2C{}；552
    userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{id,armsId,tid,properties,rank,showId,
    locked,weared,...}],2:autoDecompose,4001:cleared}；arm.stoneInfo(8)=proto_MountStoneInfo
    {1:mountStones[{slotIdx,stoneId}],4001:cleared}。配置 server/arms_stone.json（APK 解密）：
    slot1 方[0,3]/slot2 六角[1,3]/slot3 圆[2,3]；ArmsStoneConf{tid,rank,type}；showId→名称/图标。
    自建 ⚠️：opType 0=镶嵌 / 1=卸下（卸载见 r179mem 反汇编 opType=1）；同槽旧石自动卸下后替换。
    """

    @staticmethod
    def _login(tmp):
        store = player_data.PlayerStore(tmp)
        state = game_logic.PeerState(store=store)
        game_logic.handle_message(
            state, make_frame(108, 1, proto.string(1, "cfdg_x") + proto.vint(3, 7116277387))
        )
        return store, state, state.player

    @staticmethod
    def _arm_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        arms = proto.as_dict(proto.first_bytes(ua, 190))
        out = {}
        for raw in arms.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return out

    @staticmethod
    def _stone_info_map(p):
        ua = proto.as_dict(player_data.build_user_attr(p))
        si = proto.as_dict(proto.first_bytes(ua, 191))
        out = {}
        for raw in si.get(1, []):
            m = proto.as_dict(bytes(raw))
            out[int(proto.first_varint(m, 1))] = m
        return si, out

    def _prep(self, p):
        p.hero_arms = [
            {"uniqueId": 1, "confId": 200050, "equippedHeroId": 0},
            {"uniqueId": 2, "confId": 200051, "equippedHeroId": 0},
        ]
        p.arms_next_uid = 3
        a = equip_stone.add_stone(
            p, 112001, show_id=1, properties=[{"propId": 1, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]
        )
        b = equip_stone.add_stone(p, 112011, show_id=5)  # 方 rank1（紫）
        c = equip_stone.add_stone(p, 112002, show_id=6)  # 六角 rank0
        d = equip_stone.add_stone(p, 112001, show_id=3, locked=True)
        return a, b, c, d

    def test_stone_config_round179(self):
        cfg = equip_stone.load_stone_config()
        self.assertEqual(equip_stone.slot_types(cfg, 1), [0, 3])
        self.assertEqual(equip_stone.slot_types(cfg, 2), [1, 3])
        self.assertEqual(equip_stone.slot_types(cfg, 3), [2, 3])
        self.assertEqual(equip_stone.stone_conf(cfg, 112001), {"tid": 112001, "rank": 0, "type": 0})
        # 实机 r2884：方形槽列表出现 112001/112011/112001（f2=type=0）；辉石·旭=112011（f3=rank=1 紫）
        self.assertEqual(equip_stone.stone_conf(cfg, 112011), {"tid": 112011, "rank": 1, "type": 0})
        self.assertEqual(equip_stone.stone_conf(cfg, 112002), {"tid": 112002, "rank": 0, "type": 1})
        self.assertEqual(equip_stone.stone_conf(cfg, 112031), {"tid": 112031, "rank": 3, "type": 3})
        self.assertEqual(cfg["show"]["1"]["name"], "砂金石·星")
        self.assertEqual(len(cfg["show"]), 40)
        self.assertEqual(len(cfg["props"]), 284)
        self.assertEqual(cfg["decompose"], {"0": 1000, "1": 2000, "2": 5000, "3": 10000})

    def test_stone_info_emitted_round179(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            a, b, c, d = self._prep(p)
            self.assertEqual([a["id"], b["id"], c["id"], d["id"]], [1, 2, 3, 4])
            self.assertEqual((a["tid"], a["rank"], a["showId"]), (112001, 0, 1))
            si, sm = self._stone_info_map(p)
            self.assertEqual(len(sm), 4)
            self.assertNotIn(2, si)  # autoDecompose 默认 false 不发
            a_d = sm[1]
            self.assertEqual(int(proto.first_varint(a_d, 3)), 112001)  # tid
            self.assertEqual(int(proto.first_varint(a_d, 6)), 0)  # rank
            self.assertEqual(int(proto.first_varint(a_d, 9)), 1)  # showId
            self.assertNotIn(2, a_d)  # 未镶嵌 armsId=0 不发
            self.assertNotIn(11, a_d)  # weared=false 不发
            props = [proto.as_dict(bytes(x)) for x in a_d.get(4, [])]
            self.assertEqual([(int(proto.first_varint(x, 1)), struct.unpack("<d", bytes(x[2][0]))[0]) for x in props], [(1, 0.25), (4, 0.0025)])
            self.assertIn(7, sm[4])  # locked=true
            am = self._arm_map(p)
            self.assertNotIn(8, am[1])  # 未镶嵌 → 无 arm.stoneInfo(8)
            # 未注入时（干净档）stoneInfo 只有 cleared
            with tempfile.TemporaryDirectory() as tmp2:
                _, _, p2 = self._login(tmp2)
                si2, sm2 = self._stone_info_map(p2)
                self.assertEqual(len(sm2), 0)
                self.assertIn(4001, si2)

    def test_mount_stone_and_unmount_round179(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            a, b, c, d = self._prep(p)

            def send(arms, slot, stone, op, seq=50):
                body = (
                    proto.vint(1, arms) + proto.vint(2, slot) + proto.vint(3, stone) + proto.vint(4, op)
                )
                return game_logic.handle_message(state, make_frame(3678, seq, body))

            # 镶嵌：arm1 slot1（方）← 石1（112001 方 rank0）
            r = send(1, 1, 1, 0)
            self.assertEqual([x.msg_type for x in r], [3679, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            self.assertEqual(p.hero_arms[0]["stoneInfo"], {"mountStones": [{"slotIdx": 1, "stoneId": 1}]})
            self.assertEqual((a["armsId"], a["weared"]), (1, True))
            # 552：arm1 field8 mountStones=[(1,1)]；userAttr stones[1] armsId=1/weared=true
            am = self._arm_map(p)
            ms = am[1].get(8, [])
            self.assertEqual(len(ms), 1)
            mi = proto.as_dict(bytes(ms[0]))
            msd = proto.as_dict(proto.first_bytes(mi, 1))
            self.assertEqual((int(proto.first_varint(msd, 1)), int(proto.first_varint(msd, 2))), (1, 1))
            _, sm = self._stone_info_map(p)
            self.assertEqual(int(proto.first_varint(sm[1], 2)), 1)  # armsId
            self.assertIn(11, sm[1])  # weared
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][0]["stoneInfo"]["mountStones"], [{"slotIdx": 1, "stoneId": 1}])
            self.assertEqual(saved["stones"][0]["armsId"], 1)

            # 类型不符：六角石(3) → slot1(方)
            r = send(1, 1, 3, 0)
            self.assertEqual([x.msg_type for x in r], [3679])
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_TYPE_MISMATCH"))
            self.assertEqual(p.hero_arms[0]["stoneInfo"]["mountStones"], [{"slotIdx": 1, "stoneId": 1}])
            # 已镶在 arm1 的石再镶 arm2 → STONE_MOUNTED
            r = send(2, 1, 1, 0)
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_MOUNTED"))
            # 锁定石 → STONE_LOCKED
            r = send(1, 2, 4, 0)
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_LOCKED"))
            # 同槽替换：石2（方 rank1）→ slot1；旧石1 自动卸下
            r = send(1, 1, 2, 0)
            self.assertEqual([x.msg_type for x in r], [3679, 552])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(p.hero_arms[0]["stoneInfo"]["mountStones"], [{"slotIdx": 1, "stoneId": 2}])
            self.assertEqual((a["armsId"], a["weared"], b["armsId"], b["weared"]), (0, False, 1, True))
            am = self._arm_map(p)
            mi = proto.as_dict(bytes(am[1].get(8, [])[0]))
            msd = proto.as_dict(proto.first_bytes(mi, 1))
            self.assertEqual((int(proto.first_varint(msd, 1)), int(proto.first_varint(msd, 2))), (1, 2))
            # 石3（六角）→ arm2 slot2
            r = send(2, 2, 3, 0)
            self.assertEqual([x.msg_type for x in r], [3679, 552])
            self.assertEqual(p.hero_arms[1]["stoneInfo"]["mountStones"], [{"slotIdx": 2, "stoneId": 3}])
            # 卸下 arm1 slot1（opType=1）→ arm2 的挂载不受影响
            r = send(1, 1, 0, 1)
            self.assertEqual([x.msg_type for x in r], [3679, 552])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(p.hero_arms[0]["stoneInfo"]["mountStones"], [])
            self.assertEqual((b["armsId"], b["weared"]), (0, False))
            self.assertEqual(p.hero_arms[1]["stoneInfo"]["mountStones"], [{"slotIdx": 2, "stoneId": 3}])
            # 卸下后 12h 冷却：coolDownExpireSec=now+43200；冷却中再镶嵌 → STONE_COOLDOWN
            cfg = equip_stone.load_stone_config()
            self.assertEqual(equip_stone.cooldown_seconds(cfg), 43200)
            self.assertGreater(b["coolDownExpireSec"], 0)
            r = send(2, 1, 2, 0)
            self.assertEqual([x.msg_type for x in r], [3679])
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_COOLDOWN"))
            self.assertEqual(p.hero_arms[1]["stoneInfo"]["mountStones"], [{"slotIdx": 2, "stoneId": 3}])
            am = self._arm_map(p)
            self.assertEqual(len(am[1].get(8, [])), 1)  # 仅 cleared=true 无挂载
            self.assertIn(4001, proto.as_dict(bytes(am[1][8][0])))
            # 重复卸载 → NO_MOUNT；各类错误
            for arms, slot, stone, op, code in (
                (1, 1, 0, 1, "NO_MOUNT"),
                (9, 1, 2, 0, "ARM_NOT_FOUND"),
                (1, 9, 2, 0, "SLOT_INVALID"),
                (1, 1, 999, 0, "STONE_NOT_FOUND"),
                (1, 1, 0, 0, "BAD_STONE"),
            ):
                r = send(arms, slot, stone, op)
                self.assertEqual([x.msg_type for x in r], [3679], (arms, slot, stone, op, [x.note for x in r]))
                self.assertEqual((r[0].error_code, r[0].note), (1, code), (arms, slot, stone, op))
            # 未带 stoneInfo 的存档/其它 arm 不因 552 报错
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(saved["hero_arms"][1]["stoneInfo"]["mountStones"], [{"slotIdx": 2, "stoneId": 3}])

    def test_decompose_lock_auto_round180(self):
        """R180：3682 批量分解（packed stoneIds→3683 num 铜币）、3686 锁定/解锁、3684 自动分解开关。

        实抓：3682 `body=4 0a020201`（stoneIds=[2,1]）；3686 `body=4 10010802`（{1:2,2:true}）。
        配置 StoneDecomposeConfData rank→铜币 0→1000/1→2000/2→5000/3→10000；铜币=coins["2"]；
        锁定/已镶嵌的符石不可分解；分解后从 stones 移除（552 全量 cleared 快照）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            a, b, c, d = self._prep(p)  # 1 方rank0 / 2 方rank1(紫) / 3 六角rank0 / 4 方rank0 锁定
            coin_before = int(p.coins.get("2", 0) or 0)

            def send(t, body, seq=60):
                return game_logic.handle_message(state, make_frame(t, seq, body))

            # 3686 锁定 id2 → 3687 + 552
            r = send(3686, proto.vint(1, 2) + proto.vint(2, 1))
            self.assertEqual([x.msg_type for x in r], [3687, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertEqual(r[0].body, b"")
            self.assertTrue(b["locked"])
            _, sm = self._stone_info_map(p)
            self.assertIn(7, sm[2])
            # 锁定石分解 → STONE_LOCKED 不改档
            r = send(3682, b"\x0a\x01\x02")
            self.assertEqual([x.msg_type for x in r], [3683])
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_LOCKED"))
            self.assertEqual(len(p.stones), 4)
            # 3686 解锁 id2 → locked=false
            r = send(3686, proto.vint(1, 2) + proto.vint(2, 0))
            self.assertEqual([x.msg_type for x in r], [3687, 552])
            self.assertFalse(b["locked"])
            _, sm = self._stone_info_map(p)
            self.assertNotIn(7, sm[2])
            # 镶嵌 c(id3 六角) → arm2 slot2；已镶嵌石分解 → STONE_MOUNTED
            r = send(3678, proto.vint(1, 2) + proto.vint(2, 2) + proto.vint(3, 3) + proto.vint(4, 0))
            self.assertEqual([x.msg_type for x in r], [3679, 552])
            r = send(3682, proto.packed_varints(1, [3]))
            self.assertEqual([x.msg_type for x in r], [3683])
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_MOUNTED"))
            # 3682 批量分解 [2, 1]（实抓 body 0a020201）：rank1 2000 + rank0 1000 = 3000 铜币
            r = send(3682, bytes.fromhex("0a020201"))
            self.assertEqual([x.msg_type for x in r], [3683, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            num = int(proto.first_varint(proto.as_dict(r[0].body), 1))
            self.assertEqual(num, 3000)
            self.assertEqual(int(p.coins.get("2", 0) or 0), coin_before + 3000)
            self.assertEqual([s["id"] for s in p.stones], [3, 4])
            _, sm = self._stone_info_map(p)
            self.assertEqual(sorted(sm.keys()), [3, 4])
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual([s["id"] for s in saved["stones"]], [3, 4])
            self.assertEqual(int(saved["coins"]["2"]), coin_before + 3000)
            # 错误：未知石 / 空列表
            r = send(3682, proto.packed_varints(1, [999]))
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_NOT_FOUND"))
            r = send(3682, b"")
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_STONE"))
            r = send(3686, proto.vint(1, 999) + proto.vint(2, 1))
            self.assertEqual([x.msg_type for x in r], [3687])
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_NOT_FOUND"))
            # 3684 自动分解开关：true → 552 stoneInfo field2 存在；false → 缺省
            r = send(3684, proto.boolean(1, True))
            self.assertEqual([x.msg_type for x in r], [3685, 552], [x.note for x in r])
            self.assertTrue(p.stone_auto_decompose)
            si, _ = self._stone_info_map(p)
            self.assertIn(2, si)
            r = send(3684, proto.boolean(1, False))
            self.assertEqual([x.msg_type for x in r], [3685, 552])
            self.assertFalse(p.stone_auto_decompose)
            si, _ = self._stone_info_map(p)
            self.assertNotIn(2, si)

    def test_compose_stone_round180(self):
        """R180：3680 ComposeStone → 3681 resItems{newStoneId, desc} + 552（符文石合成）。

        实抓 `3680 seq=34 body=6 120408031006` = field2 消息 {1:3, 2:6}；3681 回调（r180mem
        Menu_EquipageCameoSynthesis chunk 928–946）：resItems[1].newStoneId → GetUserStoneDataById
        取新石渲染结果页；desc 可选（缺省 Equipment_Stone_ComposeResult0）。
        自建 ⚠️：结果 rank 按 ArmsStoneComposeConfData 权重（两石 rank 排序对）；词条数按
        ArmsStoneEntriesComposeConfData f5/f6/f7=0/1/2 词条；词条取自两石 properties 并集；同类型/rank>=1/
        未锁/未镶嵌；先发 552 再发 3681。
        """

        class _FakeRng:
            """确定性 rng：choices 依次返回 seq 指定下标；sample 取前 k 个；choice 取第一个。"""

            def __init__(self, seq):
                self.seq = list(seq)
                self.i = 0

            def choices(self, choices, weights=None, k=1):
                idx = self.seq[self.i % len(self.seq)]
                self.i += 1
                return [choices[idx]]

            def sample(self, order, k):
                return list(order[:k])

            def choice(self, seq):
                return seq[0]

        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            a, b, c, d = self._prep(p)  # 1 方r0 / 2 方r1 / 3 六角r0 / 4 方r0 locked
            b["properties"] = [{"propId": 2, "propVal": 0.25}]
            e = equip_stone.add_stone(p, 112011, show_id=6, properties=[{"propId": 1, "propVal": 0.25}])
            f = equip_stone.add_stone(p, 112012, show_id=18, properties=[{"propId": 3, "propVal": 0.25}])
            self.assertEqual([a["id"], b["id"], c["id"], d["id"], e["id"], f["id"]], [1, 2, 3, 4, 5, 6])

            def send(t, body, seq=34):
                return game_logic.handle_message(state, make_frame(t, seq, body))

            # 3680 请求体：field2 (repeated ComposeStoneItem) {1: stoneId1, 2: stoneId2}
            body = proto.message(2, proto.vint(1, 2) + proto.vint(2, 5))
            # 用确定性 rng 直接调 compose_stone（rank 权重选下标1=rank1；词条权重选下标1=1词条）
            info = equip_stone.compose_stone(p, proto.as_dict(body), rng=_FakeRng([1, 1]))
            self.assertTrue(info["ok"], info)
            r0 = info["results"][0]
            self.assertEqual((r0["tid"], r0["rank"], r0["showId"]), (112011, 1, 5))
            self.assertEqual(r0["properties"], [{"propId": 2, "propVal": 0.25}])
            self.assertEqual(r0["desc"], "Equipment_Stone_ComposeResult0")
            self.assertEqual(r0["newStoneId"], 7)
            self.assertEqual(info["consumed"], [2, 5])
            self.assertEqual(sorted(s["id"] for s in p.stones), [1, 3, 4, 6, 7])

            # 再走完整协议路径：消耗 1(方r0 不行)→ 用 6(六角r1)+? 先重置为合法对
            p.stones = [s for s in p.stones if s["id"] != 7]
            p.stones_next_uid = 6
            g = equip_stone.add_stone(p, 112011, show_id=7, properties=[{"propId": 1, "propVal": 0.25}])
            h = equip_stone.add_stone(p, 112011, show_id=8, properties=[{"propId": 4, "propVal": 0.0025}])
            self.assertEqual((g["id"], h["id"]), (7, 8))
            # 两枚方 r1：rank 97%→r1（下标1）；1 词条（下标1）
            orig = equip_stone.random
            equip_stone.random = _FakeRng([1, 1])
            try:
                reps = send(3680, proto.message(2, proto.vint(1, 7) + proto.vint(2, 8)))
            finally:
                equip_stone.random = orig
            # 先 552 再 3681（保证客户端 3681 回调能按 newStoneId 取到新石）
            self.assertEqual([x.msg_type for x in reps], [552, 3681], [x.note for x in reps])
            self.assertEqual(reps[1].error_code, 0)
            items = [proto.as_dict(bytes(raw)) for raw in proto.as_dict(reps[1].body).get(3, [])]
            self.assertEqual(len(items), 1)
            self.assertEqual(int(proto.first_varint(items[0], 1)), 9)
            self.assertEqual(proto.first_bytes(items[0], 2).decode("utf-8"), "Equipment_Stone_ComposeResult0")
            self.assertEqual(sorted(s["id"] for s in p.stones), [1, 3, 4, 6, 9])
            new_st = equip_stone.stone_by_id(p, 9)
            self.assertEqual((new_st["tid"], new_st["rank"], new_st["showId"]), (112011, 1, 5))
            self.assertEqual(new_st["properties"], [{"propId": 1, "propVal": 0.25}])
            si, sm = self._stone_info_map(p)
            self.assertIn(9, sm)
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertIn(9, [s["id"] for s in saved["stones"]])

            # 失败：锁定 / 类型不同 / 同枚 / 未知 / rank 太低
            r = send(3680, proto.message(2, proto.vint(1, 1) + proto.vint(2, 4)))
            self.assertEqual([x.msg_type for x in r], [3681])
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_LOCKED"))
            r = send(3680, proto.message(2, proto.vint(1, 9) + proto.vint(2, 6)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_TYPE_MISMATCH"))
            r = send(3680, proto.message(2, proto.vint(1, 9) + proto.vint(2, 9)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_STONE"))
            r = send(3680, proto.message(2, proto.vint(1, 9) + proto.vint(2, 99)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_NOT_FOUND"))
            r = send(3680, proto.message(2, proto.vint(1, 1) + proto.vint(2, 3)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_RANK_TOO_LOW"))
            r = send(3680, b"")
            self.assertEqual((r[0].error_code, r[0].note), (1, "BAD_STONE"))
            self.assertEqual(sorted(s["id"] for s in p.stones), [1, 3, 4, 6, 9])
            # 已镶嵌不可合成
            equip_stone.mount_stone(p, {1: [1], 2: [1], 3: [9], 4: [0]})
            r = send(3680, proto.message(2, proto.vint(1, 9) + proto.vint(2, 6)))
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_MOUNTED"))
            # 多对批量合成：一次两对 → 两个 resItems；中途一对非法 → 整体拒绝不改档
            xs = [equip_stone.add_stone(p, 112011, show_id=5 + i, properties=[{"propId": 1 + i, "propVal": 0.25}]) for i in range(4)]
            xids = [s["id"] for s in xs]
            self.assertEqual(xids, [10, 11, 12, 13])
            before = sorted(s["id"] for s in p.stones)
            equip_stone.random = _FakeRng([1, 1, 1, 1])
            try:
                reps = send(
                    3680,
                    proto.message(2, proto.vint(1, 10) + proto.vint(2, 11))
                    + proto.message(2, proto.vint(1, 12) + proto.vint(2, 3)),  # 第二对：13 方r1 + 3 六角r0 → rank 太低
                )
            finally:
                equip_stone.random = orig
            self.assertEqual((reps[0].error_code, reps[0].note), (1, "STONE_RANK_TOO_LOW"))
            self.assertEqual(sorted(s["id"] for s in p.stones), before)
            equip_stone.random = _FakeRng([1, 1, 1, 1])
            try:
                reps = send(
                    3680,
                    proto.message(2, proto.vint(1, 10) + proto.vint(2, 11))
                    + proto.message(2, proto.vint(1, 12) + proto.vint(2, 13)),
                )
            finally:
                equip_stone.random = orig
            self.assertEqual([x.msg_type for x in reps], [552, 3681], [x.note for x in reps])
            items = [proto.as_dict(bytes(raw)) for raw in proto.as_dict(reps[1].body).get(3, [])]
            self.assertEqual([int(proto.first_varint(it, 1)) for it in items], [14, 15])
            self.assertEqual(sorted(s["id"] for s in p.stones), [1, 3, 4, 6, 9, 14, 15])

    def test_batch_compose_round181(self):
        """R181：批量合成 3680 一次多对（实抓 body=24，4 对）+ 快速合成单对 + 合成界面 3686 字段序变体。

        实抓（r181mem 转储时客户端在 PopupBox_EquipageCameoBatch）：
        - 批量：`3680 seq=33 body=24 12041001080a120410050804120410030802120410080807`
          → pairs [(10,1),(4,5),(2,3),(7,8)] → consumed 8 枚 → 4 results；回 [552, 3681(165B, new=[11..14])]。
        - 快速合成（m_FastFlag）：`3680 seq=59 body=6 1204100d080c` → pairs [(12,13)]。
        - 合成界面「上锁」：`3686 seq=73 body=4 080b1001`（{1:stoneId=11, 2:state=true}，字段顺序与背包页
          `10010803` 不同但 proto 语义一致）→ 3687+552。
        客户端限制 ⚠️：批量合成比较器 SortMatchTypeFirst 要求每枚可合成石同时含英雄词条与兵种词条
        （缺兵种 → `troopA` nil；缺英雄 → `heroB` nil），否则 Lua 报错列表为空；测试数据据此配置。
        """

        class _FakeRng:
            def __init__(self, seq):
                self.seq = list(seq)
                self.i = 0

            def choices(self, choices, weights=None, k=1):
                idx = self.seq[self.i % len(self.seq)]
                self.i += 1
                return [choices[idx]]

            def sample(self, order, k):
                return list(order[:k])

            def choice(self, seq):
                return seq[0]

        with tempfile.TemporaryDirectory() as tmp:
            store, state, p = self._login(tmp)
            spec = [
                (112011, 5, 1, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
                (112011, 6, 1, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
                (112011, 7, 1, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
                (112011, 8, 1, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
                (112011, 5, 1, [{"propId": 2, "propVal": 0.5}, {"propId": 4, "propVal": 0.0025}]),
                (112011, 6, 1, [{"propId": 2, "propVal": 0.5}, {"propId": 4, "propVal": 0.0025}]),
                (112012, 17, 1, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
                (112012, 18, 1, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
                (112001, 3, 0, [{"propId": 3, "propVal": 0.25}]),
                (112021, 9, 2, [{"propId": 2, "propVal": 0.25}, {"propId": 4, "propVal": 0.0025}]),
            ]
            for tid, show, rank, props in spec:
                st = equip_stone.add_stone(p, tid, show_id=show, properties=props)
                st["rank"] = rank
            self.assertEqual([s["id"] for s in p.stones], list(range(1, 11)))

            batch_body = bytes.fromhex("12041001080a120410050804120410030802120410080807")
            # 解码实抓批量报文 → 4 对
            items = [proto.as_dict(bytes(raw)) for raw in proto.as_dict(batch_body).get(2, [])]
            self.assertEqual(
                [(int(proto.first_varint(it, 1)), int(proto.first_varint(it, 2))) for it in items],
                [(10, 1), (4, 5), (2, 3), (7, 8)],
            )
            # 实抓快速合成报文 → 单对 (12,13)
            fast_body = bytes.fromhex("1204100d080c")
            fast_items = [proto.as_dict(bytes(raw)) for raw in proto.as_dict(fast_body).get(2, [])]
            self.assertEqual(
                [(int(proto.first_varint(it, 1)), int(proto.first_varint(it, 2))) for it in fast_items],
                [(12, 13)],
            )

            # FakeRng seq：每对调 2 次 choices（rank 权重、词条权重）——(10,1)取 rank 下标2（rank2）/1 词条；
            # 其余三对 (1,1) 取 rank 下标1（rank1）/1 词条。
            orig = equip_stone.random
            equip_stone.random = _FakeRng([2, 1, 1, 1, 1, 1, 1, 1])
            try:
                reps = game_logic.handle_message(state, make_frame(3680, 33, batch_body))
            finally:
                equip_stone.random = orig
            self.assertEqual([x.msg_type for x in reps], [552, 3681], [x.note for x in reps])
            self.assertEqual(reps[1].error_code, 0)
            res = [proto.as_dict(bytes(raw)) for raw in proto.as_dict(reps[1].body).get(3, [])]
            self.assertEqual([int(proto.first_varint(it, 1)) for it in res], [11, 12, 13, 14])
            self.assertEqual([proto.first_bytes(it, 2).decode("utf-8") for it in res], ["Equipment_Stone_ComposeResult0"] * 4)
            left = sorted(s["id"] for s in p.stones)
            self.assertEqual(left, [6, 9, 11, 12, 13, 14])
            by_id = {s["id"]: s for s in p.stones}
            self.assertEqual((by_id[11]["tid"], by_id[11]["rank"], by_id[11]["showId"]), (112021, 2, 9))
            self.assertEqual((by_id[12]["tid"], by_id[12]["rank"], by_id[12]["showId"]), (112011, 1, 5))
            self.assertEqual((by_id[13]["tid"], by_id[13]["rank"], by_id[13]["showId"]), (112011, 1, 5))
            self.assertEqual((by_id[14]["tid"], by_id[14]["rank"], by_id[14]["showId"]), (112012, 1, 5))
            saved = json.loads((store.dir / f"player-{p.uid}.json").read_text("utf-8"))
            self.assertEqual(sorted(s["id"] for s in saved["stones"]), [6, 9, 11, 12, 13, 14])

            # 合成界面「上锁」字段序变体：080b1001 → {1:11, 2:true}
            r = game_logic.handle_message(state, make_frame(3686, 73, bytes.fromhex("080b1001")))
            self.assertEqual([x.msg_type for x in r], [3687, 552], [x.note for x in r])
            self.assertEqual(r[0].error_code, 0)
            self.assertTrue(equip_stone.stone_by_id(p, 11)["locked"])
            # 锁定后不可再合成（整体拒绝不改档）
            r = game_logic.handle_message(state, make_frame(3680, 74, fast_body.replace(bytes.fromhex("080c"), bytes.fromhex("080b"))))
            self.assertEqual((r[0].error_code, r[0].note), (1, "STONE_LOCKED"))
            self.assertEqual(sorted(s["id"] for s in p.stones), [6, 9, 11, 12, 13, 14])


class Round183StabilityTests(unittest.TestCase):
    """Round 183（I5 稳定性/存档损坏恢复）：PlayerStore .bak 轮转、损坏自动回滚、原子写与连续保存。

    规则（Round 183 自建）：
    - save：仅当现有主档仍为合法 JSON 时才轮转为 ``.bak.json``（损坏主档不覆盖备份），
      随后写 ``.json.tmp`` + fsync + ``os.replace`` 原子替换主档；
    - load：主档损坏 → 隔离为 ``.corrupt-<ts>.json`` → 尝试 ``.bak`` 回滚（回滚后重写主档）；
      .bak 也不可用 → 创建新角色（保留旧行为）；主档缺失但 .bak 合法 → 从 .bak 恢复；
    - 无论哪种路径都不残留 ``.json.tmp``。
    """

    UID = 7116277387

    def _paths(self, store):
        return (
            store.dir / f"player-{self.UID}.json",
            store.dir / f"player-{self.UID}.bak.json",
        )

    def test_backup_rotation_and_corruption_recovery_round183(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            p = store.get_or_create(self.UID, "cfdg_x")
            p.items["7003"] = 5
            store.save(p)
            main, bak = self._paths(store)
            self.assertTrue(main.is_file())
            p.items["7003"] = 6
            store.save(p)  # 轮转：上一份合法主档（7003=5）进入 .bak
            self.assertTrue(bak.is_file())
            self.assertEqual(json.loads(bak.read_text("utf-8"))["items"]["7003"], 5)
            self.assertEqual(json.loads(main.read_text("utf-8"))["items"]["7003"], 6)
            self.assertEqual(list(store.dir.glob("*.tmp")), [])

            # 主档损坏 → 隔离 + 从 .bak 回滚（回到 7003=5），主档被重写为合法 JSON，.bak 保留
            main.write_text("{broken json", encoding="utf-8")
            store2 = player_data.PlayerStore(tmp)
            p2 = store2.get_or_create(self.UID, "cfdg_x")
            self.assertEqual(p2.items["7003"], 5)
            self.assertEqual(json.loads(main.read_text("utf-8"))["items"]["7003"], 5)
            corrupt = list(store.dir.glob(f"player-{self.UID}.corrupt-*.json"))
            self.assertEqual(len(corrupt), 1)
            self.assertEqual(corrupt[0].read_text("utf-8"), "{broken json")
            self.assertTrue(bak.is_file())
            self.assertEqual(json.loads(bak.read_text("utf-8"))["items"]["7003"], 5)
            self.assertEqual(list(store.dir.glob("*.tmp")), [])

            # 主档与 .bak 都损坏（主档非对象 JSON）→ 隔离后新建角色；主档被重写为合法 JSON
            main.write_text("[]", encoding="utf-8")
            bak.write_text("{also bad", encoding="utf-8")
            store3 = player_data.PlayerStore(tmp)
            p3 = store3.get_or_create(self.UID, "cfdg_x")
            self.assertIsNone(p3.items.get("7003"))
            self.assertEqual(json.loads(main.read_text("utf-8"))["openid"], "cfdg_x")
            self.assertGreaterEqual(len(list(store.dir.glob(f"player-{self.UID}.corrupt-*.json"))), 2)

            # 主档缺失但 .bak 合法 → 从 .bak 恢复
            p3.items["7003"] = 9
            store3.save(p3)  # main = 9（new player），bak 仍为之前坏档（不合法不会轮转... 此处直接覆盖 bak 使其合法）
            bak.write_text(main.read_text("utf-8"), encoding="utf-8")
            main.unlink()
            store4 = player_data.PlayerStore(tmp)
            p4 = store4.get_or_create(self.UID, "cfdg_x")
            self.assertEqual(p4.items.get("7003"), 9)
            self.assertTrue(main.is_file())

    def test_rapid_save_loop_and_reload_round183(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            p = store.get_or_create(self.UID, "cfdg_x")
            main, bak = self._paths(store)
            for i in range(1, 31):
                p.items["7003"] = i
                store.save(p)
                self.assertEqual(json.loads(main.read_text("utf-8"))["items"]["7003"], i)
            self.assertEqual(json.loads(bak.read_text("utf-8"))["items"]["7003"], 29)
            self.assertEqual(list(store.dir.glob("*.tmp")), [])
            # reload：合法主档 → 读回；损坏主档 → None（不崩溃、不改主档）
            self.assertEqual(store.reload(self.UID).items["7003"], 30)
            main.write_text("{oops", encoding="utf-8")
            self.assertIsNone(store.reload(self.UID))
            self.assertEqual(main.read_text("utf-8"), "{oops")

    def test_bom_tolerance_round183(self):
        """带 UTF-8 BOM 的合法存档应正常读取（utf-8-sig），不被误判为损坏/不触发隔离。"""
        with tempfile.TemporaryDirectory() as tmp:
            store = player_data.PlayerStore(tmp)
            p = store.get_or_create(self.UID, "cfdg_x")
            p.items["7003"] = 11
            store.save(p)
            main, _bak = self._paths(store)
            main.write_bytes(b"\xef\xbb\xbf" + main.read_bytes())
            store2 = player_data.PlayerStore(tmp)
            p2 = store2.get_or_create(self.UID, "cfdg_x")
            self.assertEqual(p2.items["7003"], 11)
            self.assertEqual(list(store.dir.glob("*.corrupt-*.json")), [])


if __name__ == "__main__":
    unittest.main()
