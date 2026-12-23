import random
import unittest
from dataclasses import FrozenInstanceError, asdict

from src.core import (
    EndTurnAction, GameConfig, GameCore, MulliganAction, PlayCardAction,
)


class GameCoreTests(unittest.TestCase):
    def test_reset_is_reproducible_and_snapshot_is_immutable(self):
        core = GameCore()
        with self.assertRaises(RuntimeError):
            core.get_state()
        config = GameConfig(seed=7)
        first = core.reset(config)
        self.assertEqual(first.phase, "MULLIGAN")
        self.assertEqual(len(first.player(first.current_player_id).hand), 3)
        self.assertEqual(len(first.player(1 - first.current_player_id).hand), 4)
        with self.assertRaises(FrozenInstanceError):
            first.players[0].hero.hp = 1
        mutable = asdict(first)
        mutable["players"][0]["hero"]["hp"] = 1
        self.assertEqual(core.get_state(), first)
        self.assertEqual(core.reset(config), first)

    def test_illegal_action_is_structured_and_has_no_side_effect(self):
        core = GameCore()
        state = core.reset(GameConfig(seed=7))
        invalid = core.validate_action(EndTurnAction())
        self.assertFalse(invalid.is_legal)
        self.assertEqual(invalid.error.code, "INVALID_PHASE")
        result = core.apply_action(EndTurnAction())
        self.assertFalse(result.accepted)
        self.assertEqual(result.error, invalid.error)
        self.assertEqual(result.events, ())
        self.assertEqual(result.state, state)
        self.assertEqual(core.get_state(), state)
        core.apply_action(MulliganAction())
        core.apply_action(MulliganAction())
        invalid = core.apply_action(PlayCardAction(-1))
        self.assertEqual(invalid.error.code, "INVALID_HAND_INDEX")

    def test_valid_results_and_events_same_seed(self):
        a, b = GameCore(), GameCore()
        config = GameConfig(seed=7, player_classes=("MAGE", "WARRIOR"))
        self.assertEqual(a.reset(config), b.reset(config))
        rng = random.Random(19)
        for _ in range(35):
            state = a.get_state()
            actions = a.get_legal_actions(state.current_player_id)
            self.assertEqual(actions, b.get_legal_actions(state.current_player_id))
            self.assertEqual(a.get_legal_actions(1-state.current_player_id), ())
            if state.game_over:
                break
            action = rng.choice(actions)
            self.assertTrue(a.validate_action(action).is_legal)
            ar, br = a.apply_action(action), b.apply_action(action)
            self.assertTrue(ar.accepted)
            self.assertEqual(ar, br)
            self.assertIsNone(ar.error)

    def test_event_payload_detached_from_core_state(self):
        core = GameCore()
        initial = core.reset(GameConfig(seed=8, defer_mulligan=False))
        result = core.apply_action(EndTurnAction())
        event = next(e for e in result.events if e.event_type == "turn_started")
        event.data["mana"] = 999
        self.assertNotEqual(core.get_state().player(core.get_state().current_player_id).mana, 999)
        self.assertEqual(initial.turn_number, 1)
        self.assertEqual(result.state.turn_number, 2)

    def test_core_can_finish_episode_without_accessing_engine(self):
        core = GameCore()
        core.reset(GameConfig(seed=9, defer_mulligan=False))
        for _ in range(100):
            result = core.apply_action(EndTurnAction())
            self.assertTrue(result.accepted)
            if core.is_terminal():
                break
        self.assertTrue(core.is_terminal())
        self.assertEqual(result.state.winner_id, core.get_winner())
        self.assertEqual(result.events[-1].event_type, "game_over")
        self.assertEqual(core.get_legal_actions(result.state.current_player_id), ())
        invalid = core.apply_action(EndTurnAction())
        self.assertEqual(invalid.error.code, "GAME_ALREADY_OVER")


if __name__ == "__main__":
    unittest.main()
