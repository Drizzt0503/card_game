import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator


class RazorfenTests(unittest.TestCase):
    def test_boar_token_not_stonetusk_charge(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "HUNTER", mana=4),
            PlayerState(1, "B", Hero(), Deck(), "MAGE"),
        ])
        own = state.current_player
        own.hand.cards.extend([CardInstance(1, CARD_REGISTRY["razorfen_hunter"]),
                               CardInstance(2, CARD_REGISTRY["stonetusk_boar"])])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        token = own.board[1]
        self.assertEqual((token.card_id, token.attack, token.hp, token.tribe), ("boar", 1, 1, "BEAST"))
        self.assertTrue(token.summoning_sick)
        self.assertNotIn("charge", token.statuses)
        self.assertNotIn(AttackAction(1, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, PlayCardAction(0))
        self.assertIn(AttackAction(2, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
