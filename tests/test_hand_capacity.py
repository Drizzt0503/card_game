import random
import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hand import Hand, MAX_HAND_SIZE
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import CopyRandomHandCardEffect, DrawEffect, ReturnToHandEffect
from src.engine.resolver import EffectResolver


def card(i):
    return CardInstance(i, CARD_REGISTRY["bloodfen_raptor"])


def game(hand_size=0):
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card(100), card(101)]), "MAGE",
                    Hand([card(i) for i in range(hand_size)])),
        PlayerState(1, "B", Hero(), Deck(), "MAGE", Hand([card(200)])),
    ])


class HandCapacityTests(unittest.TestCase):
    def test_hand_accepts_tenth_but_rejects_eleventh(self):
        hand = Hand()
        for i in range(MAX_HAND_SIZE):
            self.assertTrue(hand.add(card(i)))
        self.assertFalse(hand.add(card(99)))
        self.assertEqual(len(hand), 10)

    def test_multiple_draws_burn_overflow_and_consume_deck(self):
        state = game(9)
        events = DrawEffect(0, 2).apply(state)
        self.assertEqual([e.event_type for e in events], ["card_drawn", "card_burned"])
        self.assertEqual(state.player(0).hand.cards[-1].instance_id, 100)
        self.assertEqual(len(state.player(0).deck), 0)
        self.assertEqual(len(state.player(0).hand), 10)

    def test_copy_does_not_bypass_capacity(self):
        state = game(10)
        events = CopyRandomHandCardEffect(0, 1, random.Random(1)).apply(state)
        self.assertEqual(events[0].event_type, "card_burned")
        self.assertEqual(len(state.player(0).hand), 10)
        self.assertEqual(len(state.player(1).hand), 1)

    def test_bounce_into_full_hand_resolves_death(self):
        state = game(10)
        state.player(0).board.append(Minion.from_card(card(300)))
        events = EffectResolver().resolve(state, [ReturnToHandEffect(1, 0, 300)])
        self.assertEqual([e.event_type for e in events], ["minion_return_failed", "minion_died"])
        self.assertEqual(len(state.player(0).board), 0)
        self.assertEqual(len(state.player(0).hand), 10)

    def test_bounce_into_available_slot_returns_card(self):
        state = game(9)
        state.player(0).board.append(Minion.from_card(card(300)))
        events = EffectResolver().resolve(state, [ReturnToHandEffect(1, 0, 300)])
        self.assertEqual([e.event_type for e in events], ["minion_returned"])
        self.assertEqual(state.player(0).hand.cards[-1].instance_id, 300)
        self.assertEqual(len(state.player(0).board), 0)


if __name__ == "__main__":
    unittest.main()
