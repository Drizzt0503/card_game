from collections import Counter
import random
import unittest

from src.cards.card_registry import CARD_DEFINITIONS
from src.cards.starter_decks import build_fixed_deck
from src.rl.environment import CardGameEnv
from src.session.game_session import new_game


def deck_ids():
    neutral = [
        card.card_id for card in CARD_DEFINITIONS
        if card.collectible and card.card_class == "NEUTRAL"
        and card.rarity != "LEGENDARY"
    ][:15]
    return neutral * 2


def snapshot(state):
    return (
        state.current_player_id,
        tuple(
            (
                tuple((card.instance_id, card.card_id) for card in player.deck.cards),
                tuple((card.instance_id, card.card_id) for card in player.hand.cards),
            )
            for player in state.players
        ),
    )


class FixedDeckTests(unittest.TestCase):
    def test_given_deck_is_preserved_and_instances_are_unique(self):
        ids = deck_ids()
        state, _ = new_game(seed=7, deck_lists=(ids, ids))
        all_instances = []
        for player in state.players:
            cards = player.deck.cards + player.hand.cards
            self.assertEqual(Counter(c.card_id for c in cards if c.card_id != "the_coin"), Counter(ids))
            all_instances.extend(c.instance_id for c in cards)
        self.assertEqual(len(all_instances), len(set(all_instances)))
        self.assertEqual(len(state.current_player.hand), 4)
        self.assertEqual(len(state.opponent.hand), 5)

    def test_same_seed_reproduces_initial_state_with_fresh_instances(self):
        ids = deck_ids()
        env = CardGameEnv(seed=7, deck_lists=(ids, ids))
        first = env.reset()
        expected = snapshot(first)
        ids.clear()
        first.player(0).deck.cards.clear()
        second = env.reset()
        self.assertEqual(snapshot(second), expected)
        self.assertIsNot(first, second)
        self.assertIsNot(first.player(0).hand.cards[0], second.player(0).hand.cards[0])
        self.assertNotEqual(snapshot(env.reset(seed=8)), expected)

    def test_reject_wrong_size_unknown_noncollectible_and_wrong_class(self):
        ids = deck_ids()
        cases = [
            ids[:-1],
            ["not_a_card"] + ids[1:],
            ["the_coin"] + ids[1:],
            ["hellfire"] + ids[1:],
            [ids[1]] + ids[1:],
        ]
        for cards in cases:
            with self.subTest(first=cards[0], length=len(cards)):
                with self.assertRaises(ValueError):
                    build_fixed_deck(0, "MAGE", cards, random.Random(7))

    def test_random_default_remains_reproducible(self):
        a, _ = new_game(seed=7)
        b, _ = new_game(seed=7)
        self.assertEqual(snapshot(a), snapshot(b))


if __name__ == "__main__":
    unittest.main()
