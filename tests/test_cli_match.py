from collections import Counter
import unittest

from src.cards.classic_presets import preset_decks
from src.cli.main import new_cli_match, parse_args
from src.core.snapshot import state_snapshot


class CLIMatchTests(unittest.TestCase):
    def test_defaults_and_flags(self):
        args = parse_args([])
        self.assertIsNone(args.seed)
        self.assertFalse(args.preset_decks)
        args = parse_args(["--seed", "7", "--preset-decks"])
        self.assertEqual(args.seed, 7)
        self.assertTrue(args.preset_decks)

    def test_seeded_preset_opening(self):
        classes = ("DRUID", "ROGUE")
        state, _ = new_cli_match(classes, seed=7, use_presets=True)
        other, _ = new_cli_match(classes, seed=7, use_presets=True)
        self.assertEqual(state_snapshot(state), state_snapshot(other))
        self.assertEqual(state.phase, "MULLIGAN")
        for p, deck in zip(state.players, preset_decks(classes)):
            self.assertEqual(Counter(c.card_id for c in p.hand.cards + p.deck.cards), Counter(deck))
