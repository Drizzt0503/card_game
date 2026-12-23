import unittest
from dataclasses import replace

from src.core import GameConfig, GameCore
from tools.audit_episodes import audit_episodes, check_state


class EpisodeAuditTests(unittest.TestCase):
    def test_seeded_matches_and_bounds(self):
        report = audit_episodes(games=2, seed=7, fixed=True)
        self.assertEqual(report, audit_episodes(games=2, seed=7, fixed=True))
        self.assertEqual((report["terminated"], report["truncated"], report["failures"]), (2, 0, []))
        self.assertEqual(report["checked_states"], report["steps"] + 2)
        short = audit_episodes(games=1, seed=7, max_steps=2)
        self.assertEqual((short["terminated"], short["truncated"], short["steps"], short["checked_states"]), (0, 1, 2, 3))

    def test_duplicate_live_card_detected(self):
        state = GameCore().reset(GameConfig(seed=7))
        player = state.players[0]
        with self.assertRaisesRegex(AssertionError, "Duplicate live entity"):
            check_state(replace(state, players=(replace(player, deck=player.deck + player.hand[:1]), state.players[1])))
