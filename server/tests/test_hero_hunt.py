"""Tests for the wild-monster hunt (打野) module: parsing, resolution, payloads."""

from __future__ import annotations

import json
import os
import struct
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_DIR = os.path.dirname(HERE)
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

import hero_hunt  # noqa: E402
import player_data  # noqa: E402
import proto  # noqa: E402
import world  # noqa: E402


MONSTER_0 = world.monster_entity_id(0)  # conf 12, (263300, 267100)
MONSTER_1 = world.monster_entity_id(1)  # conf 211, (260900, 267400)
MONSTER_2 = world.monster_entity_id(2)  # conf 12, (263700, 265300)
MONSTER_3 = world.monster_entity_id(3)  # conf 211, (261200, 268000)
NOW = 1_800_000_000_000


def make_player(uid: int = 7) -> player_data.Player:
    return player_data.Player(uid=uid, openid=f"hunt-test-{uid}")


def build_create_march2_body(
    *,
    action_type: int = hero_hunt.ACTION_FIGHT_ENTITY,
    target_entity_id: int = 0,
    target_pos: tuple[int, int] | None = None,
    main_hero: int = 14,
    deputies: tuple[int, ...] = (18, 16),
    deputies_packed: bool = True,
    soldiers: tuple[tuple[int, int], ...] = ((101001003, 1500),),
    preset_ids: tuple[int, ...] = (1,),
    scene_id: int = 1,
) -> bytes:
    body = bytearray()
    body += proto.vint(1, scene_id)
    body += proto.vint(2, 9_000_000_007)  # srcCityId
    for soldier_id, number in soldiers:
        body += proto.message(
            4, proto.vint(1, soldier_id) + proto.vint(2, number)
        )
    if main_hero:
        body += proto.vint(5, main_hero)
    if deputies:
        if deputies_packed:
            body += proto.packed_varints(6, list(deputies))
        else:
            for hid in deputies:
                body += proto.vint(6, hid)
    action = proto.vint(1, action_type)
    if target_entity_id:
        target = proto.vint(1, target_entity_id)
    else:
        target = b""
        if target_pos is not None:
            target = proto.message(2, world.world_position(*target_pos))
    action += proto.message(2, target)
    body += proto.message(8, action)
    if preset_ids:
        body += proto.vint(9, preset_ids[0])
        body += proto.packed_varints(10, list(preset_ids))
    return bytes(body)


class HuntProtocolIdTests(unittest.TestCase):
    def test_message_ids_match_128_derivation(self):
        # analysis/hunt_msg_ids.py: 1.28 MessageType order aligned with 1.26 ids.
        self.assertEqual(hero_hunt.CREATE_MARCH2_C2S, 982)
        self.assertEqual(hero_hunt.CREATE_MARCH2_S2C, 983)
        self.assertEqual(hero_hunt.GET_WORLD_ENTITY_DETAIL_C2S, 990)
        self.assertEqual(hero_hunt.GET_WORLD_ENTITY_DETAIL_S2C, 991)
        self.assertEqual(hero_hunt.FORECAST_MARCH_C2S, 1326)
        self.assertEqual(hero_hunt.FORECAST_MARCH_S2C, 1327)
        self.assertEqual(hero_hunt.MONSTER_REWARD_NTF, 1028)
        self.assertEqual(hero_hunt.WORLD_ENTITY_NTF, 994)
        self.assertEqual(hero_hunt.IN_VIEW_ENTITY_LIST_NTF, 1415)
        self.assertEqual(hero_hunt.ROOT_ATTR_NTF, 552)
        self.assertEqual(hero_hunt.ACTION_FIGHT_ENTITY, 2)
        self.assertEqual(hero_hunt.MOCR_MONSTER_KILLED, 22)

    def test_monster_defs_match_world_default_monsters(self):
        spawns = hero_hunt.monster_spawns()
        self.assertEqual(len(spawns), len(world.DEFAULT_MONSTERS))
        for index, (conf_id, x, y) in enumerate(world.DEFAULT_MONSTERS):
            self.assertEqual(spawns[index], (world.monster_entity_id(index), conf_id, x, y))
        self.assertEqual(hero_hunt.monster_def(12).level, 15)
        self.assertEqual(hero_hunt.monster_def(12).hero_exp, 300)
        self.assertEqual(hero_hunt.monster_def(211).level, 30)
        self.assertEqual(hero_hunt.monster_def(211).hero_exp, 600)
        self.assertEqual(hero_hunt.monster_def(12).reward_group, 1700621)
        self.assertEqual(hero_hunt.monster_def(211).reward_group, 1700623)
        # Unknown confId -> generic Lv15 fallback.
        self.assertEqual(hero_hunt.monster_def(99999).level, 15)
        self.assertEqual(hero_hunt.monster_def(99999).hero_exp, 300)


class HuntParseTests(unittest.TestCase):
    def test_parse_attack_march(self):
        body = build_create_march2_body(target_entity_id=MONSTER_0)
        req = hero_hunt.parse_create_march2(body)
        self.assertEqual(req["scene_id"], 1)
        self.assertEqual(req["src_city_id"], 9_000_000_007)
        self.assertEqual(req["soldiers"], [(101001003, 1500)])
        self.assertEqual(req["main_hero_id"], 14)
        self.assertEqual(req["deputy_hero_ids"], [18, 16])
        self.assertEqual(req["preset_team_id"], 1)
        self.assertEqual(req["preset_team_id_list"], [1])
        self.assertEqual(req["action_type"], hero_hunt.ACTION_FIGHT_ENTITY)
        self.assertEqual(req["target_entity_id"], MONSTER_0)
        self.assertTrue(hero_hunt.is_attack_request(req))

    def test_parse_unpacked_deputies_and_position_target(self):
        body = build_create_march2_body(
            target_pos=(263300, 267100),
            deputies=(18, 16, 4),
            deputies_packed=False,
            soldiers=(),
            preset_ids=(),
        )
        req = hero_hunt.parse_create_march2(body)
        self.assertEqual(req["deputy_hero_ids"], [18, 16, 4])
        self.assertEqual(req["soldiers"], [])
        self.assertEqual(req["preset_team_id_list"], [])
        self.assertEqual((req["target_x"], req["target_y"]), (263300, 267100))
        self.assertEqual(req["target_entity_id"], 0)

    def test_parse_empty_and_garbage(self):
        self.assertFalse(hero_hunt.is_attack_request(hero_hunt.parse_create_march2(b"")))
        self.assertFalse(
            hero_hunt.is_attack_request(hero_hunt.parse_create_march2(b"\xff\xff\xff"))
        )

    def test_target_resolution(self):
        req = hero_hunt.parse_create_march2(build_create_march2_body(target_entity_id=MONSTER_1))
        self.assertEqual(hero_hunt.resolve_target(req), (MONSTER_1, 211, 260900, 267400))
        # Position fallback: within 800 units of (263300, 267100) -> monster 0.
        req = hero_hunt.parse_create_march2(
            build_create_march2_body(target_pos=(263400, 267050))
        )
        self.assertEqual(hero_hunt.resolve_target(req)[0], MONSTER_0)
        # Far away position -> no monster.
        req = hero_hunt.parse_create_march2(build_create_march2_body(target_pos=(1, 1)))
        self.assertIsNone(hero_hunt.resolve_target(req))
        # Unknown entity id is not a monster (even if a position is also given).
        req = hero_hunt.parse_create_march2(
            build_create_march2_body(target_entity_id=9_000_000_007, target_pos=(263300, 267100))
        )
        self.assertIsNone(hero_hunt.resolve_target(req))


class HuntResolveTests(unittest.TestCase):
    def setUp(self):
        self.player = make_player()
        self.state = hero_hunt.empty_state()

    def _req(self, entity_id: int = MONSTER_0, **kwargs):
        return hero_hunt.parse_create_march2(
            build_create_march2_body(target_entity_id=entity_id, **kwargs)
        )

    def test_win_conf12_grants_exp_items_copper_and_state(self):
        p = self.player
        expected_power = hero_hunt.team_power(p, [14, 18, 16], 1500)
        copper_before = float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"])
        coin_before = int(p.coins[str(player_data.COIN_COPPER)])
        # Round 129（D11）：hero.exp = 累计总经验（HeroLvConfigData 合并曲线）
        heroes_before = {int(h["id"]): (int(h["level"]), int(h["exp"])) for h in p.heroes}
        self.assertEqual(heroes_before[14], (20, 137400))
        self.assertEqual(heroes_before[18], (20, 137400))
        self.assertEqual(heroes_before[16], (15, 64400))

        outcome = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW, respawn_ms=300_000
        )
        self.assertTrue(outcome.ok)
        self.assertTrue(outcome.won)
        self.assertEqual(outcome.error, "")
        self.assertEqual(outcome.entity_id, MONSTER_0)
        self.assertEqual(outcome.conf_id, 12)
        self.assertEqual(outcome.monster_level, 15)
        self.assertEqual(outcome.hero_ids, [14, 18, 16])
        self.assertEqual(outcome.hero_exp, 300)
        self.assertEqual(outcome.team_power, expected_power)
        self.assertGreaterEqual(outcome.team_power, outcome.monster_power)

        # Hero exp: 每击杀 300（自建）；官方曲线 Lv20→21 需 30,000、Lv15→16 需 10,000 → 不升级，只累计。
        heroes_after = {int(h["id"]): (int(h["level"]), int(h["exp"])) for h in p.heroes}
        self.assertEqual(heroes_after[14], (20, 137700))
        self.assertEqual(heroes_after[18], (20, 137700))
        self.assertEqual(heroes_after[16], (15, 64700))
        self.assertEqual(heroes_after[4], (10, 27900))  # not in the team
        self.assertEqual([r["heroId"] for r in outcome.hero_results], [14, 18, 16])
        self.assertEqual({r["heroId"]: (r["levelFrom"], r["levelTo"]) for r in outcome.hero_results},
                         {14: (20, 20), 18: (20, 20), 16: (15, 15)})
        self.assertEqual({r["heroId"]: r["exp"] for r in outcome.hero_results},
                         {14: 137700, 18: 137700, 16: 64700})

        # Items: kill reward (2020x500, 2021x500, 7003x10) + first-kill bonus
        # (2020x100, 2021x100, 7003x5).
        self.assertTrue(outcome.first_kill)
        self.assertEqual(outcome.items, {2020: 500, 2021: 500, 7003: 10})
        self.assertEqual(outcome.first_kill_items, {2020: 100, 2021: 100, 7003: 5})
        self.assertEqual(player_data.item_count(p, 2020), 600)
        self.assertEqual(player_data.item_count(p, 2021), 600)
        self.assertEqual(player_data.item_count(p, 7003), 15)

        # Copper: +1500 on resource 7 and mirrored to CT_Copper coin 2.
        self.assertEqual(outcome.copper, 1500)
        self.assertAlmostEqual(
            float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"]),
            copper_before + 1500,
        )
        self.assertEqual(int(p.coins[str(player_data.COIN_COPPER)]), coin_before + 1500)

        # Hunt state: kill count, first-kill mark, respawn timer, march id.
        self.assertEqual(self.state["kills"], {"12": 1})
        self.assertEqual(self.state["first_kill"], [12])
        dead = self.state["dead"][str(MONSTER_0)]
        self.assertEqual(dead["respawn_at_ms"], NOW + 300_000)
        self.assertEqual(dead["conf_id"], 12)
        self.assertGreater(outcome.march_id, 0)
        self.assertEqual(outcome.respawn_at_ms, NOW + 300_000)
        self.assertEqual(outcome.dead_entity_ids, [MONSTER_0])

    def test_second_kill_has_no_first_kill_bonus(self):
        p = self.player
        first = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW, respawn_ms=300_000
        )
        self.assertTrue(first.first_kill)
        second = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_2), now_ms=NOW + 1000, respawn_ms=300_000
        )
        self.assertTrue(second.ok and second.won)
        self.assertFalse(second.first_kill)
        self.assertEqual(second.first_kill_items, {})
        self.assertEqual(player_data.item_count(p, 2020), 600 + 500)
        self.assertEqual(player_data.item_count(p, 2021), 600 + 500)
        self.assertEqual(player_data.item_count(p, 7003), 15 + 10)
        self.assertEqual(second.copper, 1500)
        # 300 exp/击杀 ×2 → 累计 +600；官方曲线下 Lv20/15 不升级（需 30,000 / 10,000）
        levels = {int(h["id"]): int(h["level"]) for h in p.heroes}
        self.assertEqual((levels[14], levels[18], levels[16]), (20, 20, 15))
        self.assertEqual(self.state["kills"], {"12": 2})
        self.assertEqual(self.state["first_kill"], [12])
        self.assertEqual(
            sorted(self.state["dead"]), sorted([str(MONSTER_0), str(MONSTER_2)])
        )
        self.assertNotEqual(first.march_id, second.march_id)
        self.assertEqual(second.dead_entity_ids, [MONSTER_0, MONSTER_2])

    def test_conf211_rewards(self):
        p = self.player
        outcome = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_1), now_ms=NOW, respawn_ms=300_000
        )
        self.assertTrue(outcome.ok and outcome.won)
        self.assertEqual(outcome.conf_id, 211)
        self.assertEqual(outcome.hero_exp, 600)
        self.assertEqual(outcome.items, {2020: 500, 2021: 500, 7003: 30})
        self.assertEqual(outcome.first_kill_items, {2020: 200, 2021: 200, 7003: 10})
        self.assertEqual(player_data.item_count(p, 7003), 40)
        self.assertEqual(outcome.copper, 3000)
        # 600 exp：官方曲线 Lv20→21 需 30,000、Lv15→16 需 10,000 → 不升级，仅累计
        levels = {int(h["id"]): int(h["level"]) for h in p.heroes}
        self.assertEqual((levels[14], levels[18], levels[16]), (20, 20, 15))
        self.assertEqual(self.state["kills"], {"211": 1})
        self.assertEqual(self.state["first_kill"], [211])

    def test_dead_monster_rejected_until_respawn(self):
        p = self.player
        first = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW, respawn_ms=60_000
        )
        self.assertTrue(first.ok and first.won)
        snapshot = (
            player_data.item_count(p, 2020),
            player_data.item_count(p, 7003),
            {int(h["id"]): int(h["level"]) for h in p.heroes},
            float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"]),
        )
        # 1 second later the monster is still dead: rejected, nothing changes.
        again = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW + 1000, respawn_ms=60_000
        )
        self.assertFalse(again.ok)
        self.assertEqual(again.error, "MONSTER_DEAD")
        self.assertFalse(again.won)
        self.assertEqual(again.items, {})
        self.assertEqual(again.hero_results, [])
        self.assertEqual(
            snapshot,
            (
                player_data.item_count(p, 2020),
                player_data.item_count(p, 7003),
                {int(h["id"]): int(h["level"]) for h in p.heroes},
                float(p.resources[str(player_data.COPPER_RESOURCE_ID)]["stock"]),
            ),
        )
        self.assertEqual(self.state["kills"], {"12": 1})
        # After the respawn window the same monster can be attacked again.
        later = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW + 61_000, respawn_ms=60_000
        )
        self.assertTrue(later.ok and later.won)
        self.assertFalse(later.first_kill)  # first-kill keyed by confId, not respawn
        self.assertEqual(self.state["kills"], {"12": 2})
        self.assertEqual(later.dead_entity_ids, [MONSTER_0])

    def test_zero_respawn_allows_immediate_rekill(self):
        p = self.player
        first = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW, respawn_ms=0
        )
        self.assertTrue(first.ok and first.won)
        self.assertEqual(self.state["dead"], {})
        second = hero_hunt.resolve_hunt(
            p, self.state, 7, self._req(MONSTER_0), now_ms=NOW + 1, respawn_ms=0
        )
        self.assertTrue(second.ok and second.won)
        self.assertEqual(self.state["kills"], {"12": 2})

    def test_loss_grants_nothing_and_keeps_monster(self):
        p = self.player
        # Only hero 4 (Lv10) and no soldiers vs Lv30 conf 211 (power 12000).
        req = self._req(MONSTER_1, main_hero=4, deputies=(), soldiers=())
        outcome = hero_hunt.resolve_hunt(p, self.state, 7, req, now_ms=NOW, respawn_ms=60_000)
        self.assertTrue(outcome.ok)
        self.assertFalse(outcome.won)
        self.assertEqual(outcome.error, "")
        self.assertEqual(outcome.hero_ids, [4])
        self.assertLess(outcome.team_power, outcome.monster_power)
        self.assertEqual(outcome.hero_exp, 0)  # nothing granted on defeat
        self.assertEqual(outcome.hero_results, [])
        self.assertEqual(outcome.items, {})
        self.assertEqual(outcome.first_kill_items, {})
        self.assertEqual(outcome.copper, 0)
        self.assertEqual({int(h["id"]): (int(h["level"]), int(h["exp"])) for h in p.heroes}[4], (10, 27900))
        self.assertEqual(player_data.item_count(p, 2020), 0)
        self.assertEqual(self.state["kills"], {})
        self.assertEqual(self.state["dead"], {})
        self.assertEqual(outcome.dead_entity_ids, [])
        self.assertEqual(outcome.respawn_at_ms, 0)

    def test_no_hero_rejected(self):
        outcome = hero_hunt.resolve_hunt(
            self.player,
            self.state,
            7,
            self._req(MONSTER_0, main_hero=99999, deputies=()),
            now_ms=NOW,
        )
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.error, "NO_HERO")
        self.assertEqual(self.state["dead"], {})
        self.assertEqual(player_data.item_count(self.player, 2020), 0)

    def test_unknown_heroes_are_ignored(self):
        # main unknown, but two owned deputies -> fight with the owned ones only.
        outcome = hero_hunt.resolve_hunt(
            self.player,
            self.state,
            7,
            self._req(MONSTER_0, main_hero=88888, deputies=(14, 18)),
            now_ms=NOW,
            respawn_ms=60_000,
        )
        self.assertTrue(outcome.ok and outcome.won)
        self.assertEqual(outcome.hero_ids, [14, 18])
        self.assertEqual([r["heroId"] for r in outcome.hero_results], [14, 18])

    def test_max_level_hero_skips_exp_but_still_rewards(self):
        p = self.player
        hero14 = next(h for h in p.heroes if int(h["id"]) == 14)
        hero14["level"] = player_data.HERO_LEVEL_MAX
        hero14["exp"] = 0
        outcome = hero_hunt.resolve_hunt(
            p,
            self.state,
            7,
            self._req(MONSTER_0, main_hero=14, deputies=(), soldiers=((101001003, 1500),)),
            now_ms=NOW,
            respawn_ms=60_000,
        )
        self.assertTrue(outcome.ok and outcome.won)
        self.assertEqual(outcome.hero_ids, [14])
        self.assertEqual(outcome.hero_results, [])  # at max level -> add_hero_exp refused
        self.assertEqual(hero14["level"], player_data.HERO_LEVEL_MAX)
        self.assertEqual(player_data.item_count(p, 2020), 600)
        self.assertEqual(self.state["kills"], {"12": 1})

    def test_missing_entity_not_resolved(self):
        outcome = hero_hunt.resolve_hunt(
            self.player, self.state, 7, {"action_type": 2, "target_entity_id": 123}, now_ms=NOW
        )
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.error, "MONSTER_NOT_FOUND")

    def test_team_power_helpers(self):
        p = self.player
        hero14 = next(h for h in p.heroes if int(h["id"]) == 14)
        self.assertGreater(hero_hunt.hero_power(p, hero14), 0)
        base = hero_hunt.team_power(p, [14, 18, 16], 0)
        self.assertEqual(hero_hunt.team_power(p, [14, 18, 16], 1500), base + 1500)
        self.assertEqual(hero_hunt.team_soldiers([(1, 100), (2, 50), (3, 0), (4, -5)]), 150)
        self.assertGreaterEqual(hero_hunt.team_power(p, [14, 18, 16], 1500), hero_hunt.monster_def(211).power)
        self.assertLess(hero_hunt.team_power(p, [4], 0), hero_hunt.monster_def(12).power)


class HuntStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cfdg-hunt-")
        self.path = os.path.join(self.tmp.name, "hunt_state.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip_and_isolation_between_players(self):
        store = hero_hunt.HuntStore(self.path)
        state = hero_hunt.empty_state()
        hero_hunt.resolve_hunt(
            make_player(7), state, 7, hero_hunt.parse_create_march2(build_create_march2_body(target_entity_id=MONSTER_0)),
            now_ms=NOW, respawn_ms=60_000,
        )
        store.save(7, state)
        self.assertTrue(os.path.isfile(self.path))
        loaded = hero_hunt.HuntStore(self.path).get(7)
        self.assertEqual(loaded["kills"], {"12": 1})
        self.assertEqual(loaded["first_kill"], [12])
        self.assertEqual(loaded["dead"][str(MONSTER_0)]["respawn_at_ms"], NOW + 60_000)
        self.assertEqual(loaded["march_seq"], state["march_seq"])
        self.assertEqual(hero_hunt.HuntStore(self.path).get(8), hero_hunt.empty_state())
        # Corrupt / missing file degrades to empty state.
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        self.assertEqual(hero_hunt.HuntStore(self.path).get(7), hero_hunt.empty_state())

    def test_filter_world_entities_and_dead_ids(self):
        state = hero_hunt.empty_state()
        state["dead"] = {
            str(MONSTER_0): {"conf_id": 12, "killed_at_ms": NOW, "respawn_at_ms": NOW + 60_000},
            str(MONSTER_2): {"conf_id": 12, "killed_at_ms": NOW, "respawn_at_ms": NOW + 5_000},
        }
        # At NOW+1000 both killed monsters are still dead; MONSTER_2 respawns at NOW+5000.
        self.assertEqual(
            sorted(hero_hunt.dead_entity_ids(state, NOW + 1000)), sorted([MONSTER_0, MONSTER_2])
        )
        self.assertEqual(hero_hunt.dead_entity_ids(state, NOW + 6000), [MONSTER_0])
        self.assertEqual(sorted(hero_hunt.dead_entity_ids(state, NOW)), sorted([MONSTER_0, MONSTER_2]))
        self.assertEqual(hero_hunt.dead_entity_ids(state, NOW + 60_000), [])
        p = make_player()
        all_entities = world.build_world_entities(p)
        filtered = hero_hunt.filter_world_entities(state, all_entities, NOW + 6000)
        ids = {eid for eid, _ in filtered}
        self.assertNotIn(MONSTER_0, ids)
        self.assertIn(MONSTER_2, ids)
        self.assertEqual(len(filtered), len(all_entities) - 1)
        # Nothing dead at this time -> all entities kept.
        self.assertEqual(len(hero_hunt.filter_world_entities(state, all_entities, NOW + 60_000)), len(all_entities))
        self.assertEqual(len(hero_hunt.filter_world_entities(None, all_entities, NOW)), len(all_entities))
        # alive_world_entities convenience wrapper.
        alive = hero_hunt.alive_world_entities(p, state, NOW + 6000)
        self.assertEqual({eid for eid, _ in alive}, ids)


class HuntHandlerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cfdg-hunt-")
        self.store = hero_hunt.HuntStore(os.path.join(self.tmp.name, "hunt_state.json"))
        self.player = make_player(7)

    def tearDown(self):
        self.tmp.cleanup()

    def test_handle_non_attack_or_unknown_target_returns_none(self):
        # Gather march (actionType=3) -> not a hunt.
        body = build_create_march2_body(action_type=3, target_entity_id=MONSTER_0)
        outcome, notes = hero_hunt.handle_create_march2(
            self.player, self.store, 7, body, now_ms=NOW
        )
        self.assertIsNone(outcome)
        self.assertEqual(notes, [])
        self.assertEqual(self.store.get(7), hero_hunt.empty_state())
        # Attack on a non-monster entity (player city) -> not a hunt.
        body = build_create_march2_body(
            action_type=2, target_entity_id=world.player_city_entity_id(self.player)
        )
        outcome, notes = hero_hunt.handle_create_march2(
            self.player, self.store, 7, body, now_ms=NOW
        )
        self.assertIsNone(outcome)
        self.assertEqual(notes, [])
        # Garbage body.
        self.assertEqual(hero_hunt.handle_create_march2(self.player, self.store, 7, b"\x00\x01", now_ms=NOW), (None, []))

    def test_handle_end_to_end_and_persistence(self):
        body = build_create_march2_body(target_entity_id=MONSTER_0)
        outcome, notes = hero_hunt.handle_create_march2(
            self.player, self.store, 7, body, now_ms=NOW, respawn_ms=60_000
        )
        self.assertTrue(outcome.ok and outcome.won)
        self.assertEqual(
            [n.msg_type for n in notes],
            [
                hero_hunt.MONSTER_REWARD_NTF,
                hero_hunt.WORLD_ENTITY_NTF,
                hero_hunt.IN_VIEW_ENTITY_LIST_NTF,
                hero_hunt.ROOT_ATTR_NTF,
            ],
        )
        self.assertEqual(notes[0].tag, 0)
        self.assertEqual(notes[1].tag, 0)  # deleteInfo uses the normal tag, not 0x40
        self.assertEqual(notes[2].tag, 0)
        self.assertEqual(notes[3].tag, 0)
        # State persisted: a fresh store instance sees the dead monster.
        state = hero_hunt.HuntStore(self.store.path).get(7)
        self.assertIn(str(MONSTER_0), state["dead"])
        again, again_notes = hero_hunt.handle_create_march2(
            self.player, self.store, 7, body, now_ms=NOW + 1000, respawn_ms=60_000
        )
        self.assertFalse(again.ok)
        self.assertEqual(again.error, "MONSTER_DEAD")
        self.assertEqual(again_notes, [])
        # After respawn the monster is alive again.
        later, later_notes = hero_hunt.handle_create_march2(
            self.player, self.store, 7, body, now_ms=NOW + 61_000, respawn_ms=60_000
        )
        self.assertTrue(later.ok and later.won)
        self.assertEqual(len(later_notes), 4)

    def test_root_attr_includes_new_hero_level_and_exp(self):
        body = build_create_march2_body(target_entity_id=MONSTER_0)
        _outcome, notes = hero_hunt.handle_create_march2(
            self.player, self.store, 7, body, now_ms=NOW, respawn_ms=60_000
        )
        root = notes[-1]
        self.assertEqual(root.msg_type, hero_hunt.ROOT_ATTR_NTF)
        # RootAttrNtf body embeds userAttr.heroInfo; the wire bytes must grow /
        # change versus a fresh player with the same state.
        self.assertGreater(len(root.body), 1000)
        self.assertIn(b"\x08\x0e", root.body)  # hero 14 id varint appears in the payload

    def test_get_world_entity_detail(self):
        p = self.player
        # By entityId.
        body = proto.vint(2, MONSTER_1)
        resp = hero_hunt.handle_get_world_entity_detail(p, 7, body)
        self.assertIsNotNone(resp)
        f = proto.as_dict(resp)
        detail = proto.as_dict(proto.first_bytes(f, 1))
        self.assertEqual(proto.first_varint(detail, 1), MONSTER_1)
        self.assertEqual(proto.first_varint(detail, 2), hero_hunt.WET_MONSTER)
        pos = proto.as_dict(proto.first_bytes(f, 2))
        self.assertEqual((proto.first_varint(pos, 3), proto.first_varint(pos, 4)), (260900, 267400))
        # By position only (tapped near monster 0).
        body = proto.message(1, world.world_position(263350, 267080))
        resp = hero_hunt.handle_get_world_entity_detail(p, 7, body)
        f = proto.as_dict(resp)
        detail = proto.as_dict(proto.first_bytes(f, 1))
        self.assertEqual(proto.first_varint(detail, 1), MONSTER_0)
        # Non-monster entity -> None (dispatcher keeps its generic empty reply).
        self.assertIsNone(
            hero_hunt.handle_get_world_entity_detail(p, 7, proto.vint(2, world.player_city_entity_id(p)))
        )
        self.assertIsNone(hero_hunt.handle_get_world_entity_detail(p, 7, b""))

    def test_search_map_entity_recommends_monsters_and_req_level(self):
        """1042 SearchMapEntity_C2S → 1043：推荐怪、reqLevel=当前最高可挑战等级。"""
        p = self.player
        # 客户端实测 body：{2:101, 3:{1:{1:1, 4:1}}, 1:1}
        cond = proto.message(1, proto.vint(1, 1) + proto.boolean(4, True))
        body = proto.vint(2, 101) + proto.message(3, cond) + proto.vint(1, 1)
        resp = hero_hunt.handle_search_map_entity(p, 7, body)
        self.assertIsNotNone(resp)
        f = proto.as_dict(resp)
        # 1 position / 2 entityId：推荐怪物的坐标与 entityId 一致
        pos = proto.as_dict(proto.first_bytes(f, 1))
        eid = proto.first_varint(f, 2)
        spawn = hero_hunt.find_monster(eid)
        self.assertIsNotNone(spawn)
        self.assertEqual((proto.first_varint(pos, 3), proto.first_varint(pos, 4)), (spawn[2], spawn[3]))
        # 4 reqLevel：最强预设队伍可击败的最高怪物等级（默认队伍应能打 Lv15/30 中至少 Lv15）
        req_level = proto.first_varint(f, 4)
        power = hero_hunt._best_team_power(p)
        expected = max(
            (hero_hunt.monster_def(c).level for _e, c, _x, _y in hero_hunt.monster_spawns()
             if power >= hero_hunt.monster_def(c).power),
            default=0,
        )
        self.assertEqual(req_level, expected)
        self.assertIn(req_level, (15, 30))
        primary_level = hero_hunt.monster_def(spawn[1]).level
        self.assertEqual(primary_level, req_level)
        # 3 monsterSearchRecommendInfo：包含全部存活怪物（4 只），各带 WorldEntityAttr
        info = proto.as_dict(proto.first_bytes(f, 3))
        ents = [proto.as_dict(x) for x in info.get(1, [])]
        self.assertEqual(len(ents), 4)
        ids = {proto.first_varint(proto.as_dict(proto.first_bytes(e, 2)), 1) for e in ents}
        self.assertEqual(ids, {MONSTER_0, MONSTER_1, MONSTER_2, MONSTER_3})
        # 无可挑战怪物时 reqLevel=0，但仍给出推荐目标
        weak = player_data.Player(uid=8, openid="hunt-weak")
        weak.heroes = []
        weak.teams = []
        resp2 = hero_hunt.handle_search_map_entity(weak, 8, body)
        f2 = proto.as_dict(resp2)
        self.assertEqual(proto.first_varint(f2, 4), 0)
        self.assertTrue(proto.first_varint(f2, 2))
        # 空 body 也能给出推荐（客户端可能只发空/部分字段）
        resp3 = hero_hunt.handle_search_map_entity(p, 7, b"")
        self.assertIsNotNone(resp3)

    def test_batch_get_grid_point_info_1056_returns_1057(self):
        """G3b：1056 BatchGetGridPointInfo → 1057 带 gridInfoArray/maxMonsterLevel/maxResourceLevel。"""
        grid = (
            proto.vint(1, world.WORLD_ZONE_ID)
            + proto.vint(2, world.WORLD_SCENE_ID)
            + proto.vint(3, 1310)
            + proto.vint(4, 1332)
        )
        resp = world.build_grid_point_info_response(proto.message(1, grid), 3)
        f = proto.as_dict(resp)
        infos = [proto.as_dict(x) for x in f.get(1, [])]
        self.assertEqual(len(infos), 1)
        g = proto.as_dict(proto.first_bytes(infos[0], 1))
        self.assertEqual(
            (
                proto.first_varint(g, 1),
                proto.first_varint(g, 2),
                proto.first_varint(g, 3),
                proto.first_varint(g, 4),
            ),
            (1141, 1, 1310, 1332),
        )
        self.assertEqual(proto.first_varint(infos[0], 2), 200380)
        # s1004 MapGridInformation(1310,1332)=10，对应 BigWorldProvinceConfData 10 号省
        self.assertEqual(proto.first_varint(infos[0], 3), 10)
        self.assertEqual(proto.first_varint(f, 2), 3)  # maxMonsterLevel
        self.assertEqual(proto.first_varint(f, 3), 15)  # maxResourceLevel
        # 多个请求格分别按最近省中心归属： (900,800)->7, (1310,1332)->10
        body2 = proto.message(
            1,
            proto.vint(1, 1141) + proto.vint(2, 1) + proto.vint(3, 900) + proto.vint(4, 800),
        ) + proto.message(
            1,
            proto.vint(1, 1141) + proto.vint(2, 1) + proto.vint(3, 1310) + proto.vint(4, 1332),
        )
        f2 = proto.as_dict(world.build_grid_point_info_response(body2, 30))
        infos2 = [proto.as_dict(x) for x in f2.get(1, [])]
        self.assertEqual([proto.first_varint(x, 3) for x in infos2], [7, 10])
        self.assertEqual(proto.first_varint(f2, 2), 30)

    def test_monster_max_level_env_override_official_value(self):
        """G3b：CFDG_MONSTER_MAX_LEVEL=3 时 curMaxLevel / 1043.reqLevel 均按官方同值 3 下发。"""
        import os

        old = os.environ.get("CFDG_MONSTER_MAX_LEVEL")
        os.environ["CFDG_MONSTER_MAX_LEVEL"] = "3"
        try:
            self.assertEqual(player_data._monster_max_level(self.player), 3)
            body = proto.vint(2, 101) + proto.message(
                3, proto.message(1, proto.vint(1, 1) + proto.boolean(4, True))
            ) + proto.vint(1, 1)
            f = proto.as_dict(hero_hunt.handle_search_map_entity(self.player, 7, body))
            self.assertEqual(proto.first_varint(f, 4), 3)
            attr = proto.as_dict(player_data.build_scene_user_attr(self.player))
            mi = proto.as_dict(proto.first_bytes(attr, 27))
            cm = proto.as_dict(proto.first_bytes(mi, 1))
            self.assertEqual(proto.first_varint(cm, 2), 3)  # curMaxLevel
        finally:
            if old is None:
                os.environ.pop("CFDG_MONSTER_MAX_LEVEL", None)
            else:
                os.environ["CFDG_MONSTER_MAX_LEVEL"] = old

    def test_monster_entity_uses_official_monster_and_troop_fields(self):
        """怪物实体必须用 proto_MonsterAttr field8/10(confId/belongCityId) + troopComponent(205)。

        官方 994 抓包（official_capture_world2/994_full_22.json）：monster{confId:12,
        belongCityId:200380} + troopComponent{heroes{7},mainHeroId:7,soldiers{102002001:300},
        monsterConfId:12}。缺 troop 组件/字段号错会导致地图不渲染怪物、MapFloatUI_Monster
        nil rarity（Round 43 已修）。
        """
        raw = world.build_monster_world_entity(MONSTER_0, 12, 261500, 266650)
        d = proto.as_dict(raw)
        self.assertEqual(proto.first_varint(d, 2), world.WET_MONSTER)
        compat = proto.as_dict(proto.first_bytes(d, 51) or b"")
        self.assertIn(205, compat)  # troopComponent
        mon = proto.as_dict(proto.first_bytes(compat, 3) or b"")
        self.assertEqual(proto.first_varint(mon, 8), 12)  # confId
        self.assertEqual(proto.first_varint(mon, 10), 200380)  # belongCityId
        self.assertNotIn(1, mon)
        self.assertNotIn(3, mon)
        troop = proto.as_dict(proto.first_bytes(compat, 205) or b"")
        self.assertEqual(proto.first_varint(troop, 2), 7)  # mainHeroId
        self.assertEqual(proto.first_varint(troop, 12), 12)  # monsterConfId
        pos = proto.as_dict(proto.first_bytes(compat, 206) or b"")
        wp = proto.as_dict(proto.first_bytes(pos, 3) or b"")
        self.assertEqual((proto.first_varint(wp, 3), proto.first_varint(wp, 4)), (261500, 266650))

    def test_forecast_march(self):
        p = self.player
        action = proto.vint(1, hero_hunt.ACTION_FIGHT_ENTITY) + proto.message(
            2, proto.vint(1, MONSTER_0)
        )
        body = proto.packed_varints(1, [1]) + proto.message(3, action)
        resp = hero_hunt.handle_forecast_march(p, 7, body)
        self.assertIsNotNone(resp)
        f = proto.as_dict(resp)
        resp_list = [proto.as_dict(bytes(raw)) for raw in f.get(1, [])]
        self.assertEqual(len(resp_list), 1)
        r0 = resp_list[0]
        self.assertGreater(proto.first_varint(r0, 1), 0)  # costTime
        team_power = struct.unpack("<f", bytes(r0[2][0]))[0]
        self.assertGreater(team_power, 0.0)
        self.assertEqual(proto.first_varint(r0, 5), 1)  # presetTeamId
        self.assertEqual(proto.first_varint(r0, 1001), 0)  # code = ok
        self.assertEqual(proto.first_varint(r0, 9), 1)  # isOverBear: default team beats conf 12
        target_info = proto.as_dict(proto.first_bytes(f, 2))
        self.assertEqual(proto.first_varint(target_info, 2), 1)
        self.assertEqual(proto.first_varint(target_info, 3), 1500)
        tp = proto.as_dict(proto.first_bytes(f, 5))
        self.assertEqual((proto.first_varint(tp, 3), proto.first_varint(tp, 4)), (263300, 267100))
        self.assertFalse(proto.first_varint(f, 4))  # isPvp=false
        # Non-fight action / non-monster target -> None.
        action = proto.vint(1, 3) + proto.message(2, proto.vint(1, MONSTER_0))
        self.assertIsNone(hero_hunt.handle_forecast_march(p, 7, proto.message(3, action)))
        action = proto.vint(1, 2) + proto.message(2, proto.vint(1, world.player_city_entity_id(p)))
        self.assertIsNone(hero_hunt.handle_forecast_march(p, 7, proto.message(3, action)))
        self.assertIsNone(hero_hunt.handle_forecast_march(p, 7, b""))

    def test_forecast_cost_time_for_team_power(self):
        p = self.player
        action = proto.vint(1, 2) + proto.message(2, proto.vint(1, MONSTER_1))
        body = proto.packed_varints(1, [1, 99]) + proto.message(3, action)
        resp = hero_hunt.handle_forecast_march(p, 7, body)
        f = proto.as_dict(resp)
        rows = [proto.as_dict(bytes(raw)) for raw in f.get(1, [])]
        self.assertEqual([proto.first_varint(r, 5) for r in rows], [1, 99])
        # Unknown preset team falls back to the starter heroes; power > 0.
        self.assertGreater(struct.unpack("<f", bytes(rows[1][2][0]))[0], 0.0)

    def test_notification_payloads(self):
        body = build_create_march2_body(target_entity_id=MONSTER_0)
        # build_root_attr_ntf embeds wall-clock timestamps; freeze time.time so
        # the pushed RootAttrNtf is byte-identical to a fresh build.
        with mock.patch("time.time", return_value=NOW / 1000.0):
            outcome, notes = hero_hunt.handle_create_march2(
                self.player, self.store, 7, body, now_ms=NOW, respawn_ms=60_000
            )
            expected_root = player_data.build_root_attr_ntf(self.player)
        by_type = {n.msg_type: n.body for n in notes}

        # --- MonsterRewardNtf(1028) ---
        r = proto.as_dict(by_type[hero_hunt.MONSTER_REWARD_NTF])
        self.assertEqual(proto.first_varint(r, 2), hero_hunt.WET_MONSTER)
        items = proto.as_dict(proto.first_bytes(r, 1))
        first_arr = proto.as_dict(proto.first_bytes(items, 1))
        kill_arr = proto.as_dict(proto.first_bytes(items, 2))
        first_items = {
            proto.first_varint(proto.as_dict(bytes(raw)), 1): proto.first_varint(proto.as_dict(bytes(raw)), 2)
            for raw in first_arr.get(1, [])
        }
        kill_items = {
            proto.first_varint(proto.as_dict(bytes(raw)), 1): proto.first_varint(proto.as_dict(bytes(raw)), 2)
            for raw in kill_arr.get(1, [])
        }
        self.assertEqual(first_items, {2020: 100, 2021: 100, 7003: 5})
        self.assertEqual(kill_items, {2020: 500, 2021: 500, 7003: 10})

        # --- WorldEntityNtf(994) deleteInfo ---
        d = proto.as_dict(by_type[hero_hunt.WORLD_ENTITY_NTF])
        deletes = [proto.as_dict(bytes(raw)) for raw in d.get(5, [])]
        self.assertEqual(len(deletes), 1)
        self.assertEqual(proto.first_varint(deletes[0], 1), MONSTER_0)
        self.assertEqual(proto.first_varint(deletes[0], 2), hero_hunt.MOCR_MONSTER_KILLED)
        self.assertNotIn(3, d)  # no fullUpdateEntity in a delete-only push

        # --- InViewEntityListNtf(1415) ---
        view = proto.as_dict(by_type[hero_hunt.IN_VIEW_ENTITY_LIST_NTF])
        ids: list[int] = []
        for raw in view.get(1, []):
            if isinstance(raw, (bytes, bytearray)):
                pos = 0
                data = bytes(raw)
                while pos < len(data):
                    value, pos = proto.read_varint(data, pos)
                    ids.append(int(value))
            else:
                ids.append(int(raw))
        self.assertNotIn(MONSTER_0, ids)
        self.assertIn(MONSTER_1, ids)
        self.assertIn(world.player_city_entity_id(self.player), ids)
        # Full world = city + 4 monsters + 48 resources; minus the killed monster.
        self.assertEqual(len(ids), len(world.build_world_entities(self.player)) - 1)

        # --- RootAttrNtf(552) is the existing root attribute payload ---
        self.assertEqual(by_type[hero_hunt.ROOT_ATTR_NTF], expected_root)

    def test_build_item_array_skips_zero_or_empty(self):
        arr = proto.as_dict(hero_hunt.build_item_array({}, NOW))
        self.assertEqual(arr.get(1), None)
        self.assertEqual(proto.first_varint(arr, 2), NOW)
        arr = proto.as_dict(hero_hunt.build_item_array({2020: 0, 7003: 3}, NOW))
        self.assertEqual(len(arr.get(1, [])), 1)
        info = proto.as_dict(bytes(arr[1][0]))
        self.assertEqual((proto.first_varint(info, 1), proto.first_varint(info, 2)), (7003, 3))

    def test_ack_and_delete_builders(self):
        ack = proto.as_dict(hero_hunt.build_create_march2_ack(123456789))
        self.assertEqual(proto.first_varint(ack, 1), 123456789)
        delete = proto.as_dict(hero_hunt.build_world_entity_delete_ntf([11, 22]))
        rows = [proto.as_dict(bytes(raw)) for raw in delete.get(5, [])]
        self.assertEqual([proto.first_varint(x, 1) for x in rows], [11, 22])
        self.assertEqual([proto.first_varint(x, 2) for x in rows], [22, 22])

    def test_store_file_is_plain_json_without_secrets(self):
        hero_hunt.handle_create_march2(
            self.player,
            self.store,
            7,
            build_create_march2_body(target_entity_id=MONSTER_0),
            now_ms=NOW,
            respawn_ms=60_000,
        )
        data = json.loads(self.store.path.read_text("utf-8"))
        self.assertIn("7", data)
        self.assertNotIn("openid", json.dumps(data))


class TimedMarchTests(unittest.TestCase):
    """Round 68（G4）：真实行军——pending march 登记/持久化/到达时刻结算。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="cfdg-march-")
        self.store = hero_hunt.HuntStore(os.path.join(self.tmp.name, "hunt_state.json"))
        self.player = make_player(7)

    def tearDown(self):
        self.tmp.cleanup()

    def test_start_march_persists_and_arrival_resolves(self):
        from unittest import mock

        body = build_create_march2_body(target_entity_id=MONSTER_0)
        with mock.patch.object(hero_hunt, "default_store", return_value=self.store):
            entry = hero_hunt.start_attack_march(self.player, 7, body, now_ms=NOW)
            self.assertIsNotNone(entry)
            self.assertEqual(int(entry["targetEntity"]), MONSTER_0)
            self.assertGreaterEqual(int(entry["costTime"]), 1)
            self.assertEqual(
                int(entry["arriveAt"]) - int(entry["startedAt"]), int(entry["costTime"]) * 1000
            )
            self.assertEqual(hero_hunt.pending_march_count(7), 1)
            # 持久化：新 Store 实例（模拟重连/重启）仍能读到 pending march
            fresh = hero_hunt.HuntStore(self.store.path)
            self.assertEqual(len(hero_hunt.pending_marches(fresh.get(7))), 1)
            # 未到 arriveAt 不结算、不杀怪、不给经验
            early = hero_hunt.advance_due_marches(
                self.player, 7, now_ms=int(entry["arriveAt"]) - 1
            )
            self.assertEqual(early, [])
            self.assertEqual(hero_hunt.pending_march_count(7), 1)
            before = {int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0))) for h in self.player.heroes}
            # 到达时刻结算：清空 pending、杀怪、发奖励通知
            arrived = hero_hunt.advance_due_marches(self.player, 7, now_ms=int(entry["arriveAt"]))
            self.assertEqual(len(arrived), 1)
            march, outcome, notes = arrived[0]
            self.assertEqual(int(march["marchId"]), int(entry["marchId"]))
            self.assertTrue(outcome.ok and outcome.won)
            self.assertEqual(int(outcome.march_id), int(entry["marchId"]))
            self.assertEqual(hero_hunt.pending_march_count(7), 0)
            self.assertIn(MONSTER_0, hero_hunt.dead_entity_ids(self.store.get(7)))
            types = [n.msg_type for n in notes]
            for need in (1028, 994, 1415, 552):
                self.assertIn(need, types, types)
            after = {int(h["id"]): (int(h.get("level", 1)), int(h.get("exp", 0))) for h in self.player.heroes}
            self.assertNotEqual(before, after)

    def test_forecast_cost_matches_march_cost_and_env_override(self):
        import os as _os
        from unittest import mock

        spawn = hero_hunt.find_monster(MONSTER_0)
        self.assertIsNotNone(spawn)
        body = build_create_march2_body(target_entity_id=MONSTER_0)
        with mock.patch.object(hero_hunt, "default_store", return_value=self.store):
            entry = hero_hunt.start_attack_march(self.player, 7, body, now_ms=NOW)
        self.assertIsNotNone(entry)
        forecast = hero_hunt.build_forecast_march_response(self.player, spawn, [1])
        f = proto.as_dict(forecast)
        first = proto.as_dict(f[1][0])
        self.assertEqual(proto.first_varint(first, 1), int(entry["costTime"]))
        # env 覆盖：CostTime 与 Forecast 同步生效
        prev = _os.environ.get("CFDG_HUNT_MARCH_SECONDS")
        _os.environ["CFDG_HUNT_MARCH_SECONDS"] = "3"
        try:
            with mock.patch.object(hero_hunt, "default_store", return_value=self.store):
                entry2 = hero_hunt.start_attack_march(
                    self.player, 7, build_create_march2_body(target_entity_id=MONSTER_0), now_ms=NOW
                )
            self.assertEqual(int(entry2["costTime"]), 3)
            self.assertEqual(hero_hunt.march_cost_time(spawn), 3)
        finally:
            if prev is None:
                _os.environ.pop("CFDG_HUNT_MARCH_SECONDS", None)
            else:
                _os.environ["CFDG_HUNT_MARCH_SECONDS"] = prev

    def test_round77_march_position_interpolates_and_entity_carries_current_pos(self):
        """Round 77（G4）：逐秒位置插值 + tick 994 更新实体的当前坐标。"""
        body = build_create_march2_body(target_entity_id=MONSTER_0)
        with mock.patch.object(hero_hunt, "default_store", return_value=self.store):
            entry = hero_hunt.start_attack_march(self.player, 7, body, now_ms=NOW)
        self.assertIsNotNone(entry)
        st, ar = int(entry["startedAt"]), int(entry["arriveAt"])
        sx, sy = int(entry["srcX"]), int(entry["srcY"])
        dx, dy = int(entry["targetX"]), int(entry["targetY"])
        # 未开始 → None；到达/之后 → 目标点；中间按比例线性插值
        self.assertIsNone(world.march_current_position(entry, st))
        self.assertEqual(world.march_current_position(entry, ar), (dx, dy))
        self.assertEqual(world.march_current_position(entry, ar + 5000), (dx, dy))
        for frac in (0.25, 0.5, 0.75):
            t = st + int((ar - st) * frac)
            f = (t - st) / float(ar - st)
            self.assertEqual(
                world.march_current_position(entry, t),
                (int(round(sx + (dx - sx) * f)), int(round(sy + (dy - sy) * f))),
            )
        # cur=(x,y) 覆盖：posAttr / moveAttr.dstPoint / 206 position 均为当前点
        cur = (sx + 300, sy + 200)
        ent = world.build_march_world_entity(self.player, entry, now_ms=st + 4000, cur=cur)
        top = proto.as_dict(ent)
        compat = proto.as_dict(proto.first_bytes(top, 51) or b"")
        army = proto.as_dict(proto.first_bytes(compat, 4) or b"")
        pos_attr = proto.as_dict(proto.first_bytes(army, 27) or b"")
        pos = proto.as_dict(proto.first_bytes(pos_attr, 3) or b"")
        self.assertEqual((proto.first_varint(pos, 3), proto.first_varint(pos, 4)), cur)
        move = proto.as_dict(proto.first_bytes(army, 4) or b"")
        dst = proto.as_dict(proto.first_bytes(move, 2) or b"")
        self.assertEqual((proto.first_varint(dst, 3), proto.first_varint(dst, 4)), cur)
        p206 = proto.as_dict(proto.first_bytes(compat, 206) or b"")
        p206pos = proto.as_dict(proto.first_bytes(p206, 3) or b"")
        self.assertEqual((proto.first_varint(p206pos, 3), proto.first_varint(p206pos, 4)), cur)
        # 未传 cur 时保持原行为：dstPoint=目标点、206 position=起点
        ent0 = world.build_march_world_entity(self.player, entry, now_ms=st + 4000)
        compat0 = proto.as_dict(proto.first_bytes(proto.as_dict(ent0), 51) or b"")
        army0 = proto.as_dict(proto.first_bytes(compat0, 4) or b"")
        dst0 = proto.as_dict(
            proto.first_bytes(proto.as_dict(proto.first_bytes(army0, 4) or b""), 2) or b""
        )
        self.assertEqual((proto.first_varint(dst0, 3), proto.first_varint(dst0, 4)), (dx, dy))
        # Round 77：moveAttr tick 域 = epoch 毫秒 // 20（客户端 gameTick=serverUTCTsInMs/20）
        move0 = proto.as_dict(proto.first_bytes(army0, 4) or b"")
        self.assertEqual(proto.first_varint(move0, 10), st // 20)  # startTick
        self.assertEqual(proto.first_varint(move0, 11), ar // 20)  # endTick
        p2060 = proto.as_dict(proto.first_bytes(compat0, 206) or b"")
        pos0 = proto.as_dict(proto.first_bytes(p2060, 3) or b"")
        self.assertEqual((proto.first_varint(pos0, 3), proto.first_varint(pos0, 4)), (sx, sy))


if __name__ == "__main__":
    unittest.main()
