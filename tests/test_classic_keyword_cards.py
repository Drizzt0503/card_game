import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.classic_keywords import CLASSIC_KEYWORD_CARDS
from src.cards.starter_decks import max_copies
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator


class ClassicKeywordCardTests(unittest.TestCase):
    def test_new_cards_have_actual_keyword_metadata(self):
        self.assertEqual(len(CLASSIC_KEYWORD_CARDS), 18)
        expected = {
            "wisp": (0, 1, 1, set()),
            "young_dragonhawk": (1, 1, 1, {"windfury"}),
            "argent_squire": (1, 1, 1, {"divine_shield"}),
            "worgen_infiltrator": (1, 2, 1, {"stealth"}),
            "sunwalker": (6, 4, 5, {"taunt", "divine_shield"}),
            "argent_commander": (6, 4, 2, {"charge", "divine_shield"}),
            "king_krush": (9, 8, 8, {"charge"}),
        }
        for name, (cost, attack, health, flags) in expected.items():
            card = CARD_REGISTRY[name]
            self.assertEqual((card.cost, card.attack, card.health, set(card.initial_statuses)),
                             (cost, attack, health, flags))
        self.assertEqual(max_copies(CARD_REGISTRY["king_krush"]), 1)
        self.assertEqual(CARD_REGISTRY["king_krush"].card_class, "HUNTER")

    def test_argent_commander_has_charge_and_shield_at_summon(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "WARRIOR", mana=10),
            PlayerState(1, "B", Hero(), Deck(), "MAGE"),
        ])
        state.current_player.hand.add(CardInstance(1, CARD_REGISTRY["argent_commander"]))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        summoned = state.current_player.board[0]
        self.assertIn("divine_shield", summoned.statuses)
        self.assertIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, AttackAction(0, "hero"))
        self.assertEqual(state.opponent.hero.hp, 26)
