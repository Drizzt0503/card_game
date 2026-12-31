import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine


def card(card_id, instance_id):
    return CardInstance(instance_id, CARD_REGISTRY[card_id])


def fixture(mana, maximum):
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "DRUID", mana=mana, max_mana=maximum),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class ManaCrystalTests(unittest.TestCase):
    def test_classic_innervate_two_temporary_mana(self):
        state = fixture(1, 1)
        player = state.current_player
        player.hand.add(card("innervate", 1))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.mana, 3)
        self.assertEqual(player.max_mana, 1)
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(player.mana, 2)
        self.assertEqual(player.max_mana, 2)

    def test_temporary_mana_cannot_exceed_ten(self):
        state = fixture(9, 9)
        player = state.current_player
        player.hand.add(card("innervate", 1))
        player.hand.add(card("the_coin", 2))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.mana, 10)
        events = engine.apply_action_with_events(state, PlayCardAction(0)).events
        self.assertEqual(player.mana, 10)
        self.assertEqual(player.max_mana, 9)
        self.assertEqual(next(e.amount for e in events if e.event_type == "mana_modified"), 0)

    def test_wild_growth_gives_empty_crystal(self):
        state = fixture(4, 4)
        player = state.current_player
        player.hand.add(card("wild_growth", 1))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.mana, 2)
        self.assertEqual(player.max_mana, 5)
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(player.mana, 6)
        self.assertEqual(player.max_mana, 6)

    def test_wild_growth_at_ten_generates_zero_cost_excess_mana(self):
        state = fixture(10, 10)
        player = state.current_player
        player.hand.add(card("wild_growth", 1))
        player.deck.cards.append(card("bloodfen_raptor", 5))
        engine = GameEngine()
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual(player.mana, 8)
        self.assertEqual(player.max_mana, 10)
        self.assertEqual(player.hand.cards[0].card_id, "excess_mana")
        self.assertEqual(player.hand.cards[0].cost, 0)
        self.assertFalse(player.hand.cards[0].definition.collectible)
        self.assertIn("card_generated", [e.event_type for e in result.events])
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.hand.cards[0].card_id, "bloodfen_raptor")
        self.assertEqual(player.mana, 8)


if __name__ == "__main__":
    unittest.main()
