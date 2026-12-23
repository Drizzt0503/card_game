import random
import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


class SoulfireTests(unittest.TestCase):
    def fixture(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=0),
            PlayerState(1, "B", Hero(), Deck(), "MAGE"),
        ])
        state.current_player.hand.add(card("soulfire", 1))
        return state

    def test_zero_mana_play_and_discard_after_cast(self):
        state = self.fixture()
        own = state.current_player
        own.hand.add(card("bloodfen_raptor", 2))
        action = PlayCardAction(0, TargetRef(TargetKind.HERO, 1))
        self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        events = GameEngine(random.Random(7)).apply_action_with_events(state, action).events
        self.assertEqual(state.opponent.hero.hp, 26)
        self.assertEqual(own.mana, 0)
        self.assertEqual(len(own.hand), 0)
        self.assertEqual(next(e for e in events if e.event_type == "card_discarded").card_id,
                         "bloodfen_raptor")

    def test_any_character_and_empty_hand(self):
        state = self.fixture()
        own = state.current_player
        own.board.append(Minion.from_card(card("chillwind_yeti", 10)))
        target = TargetRef(TargetKind.MINION, 0, 10)
        self.assertIn(PlayCardAction(0, target), LegalActionGenerator().get_legal_actions(state, 0))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0, target))
        self.assertEqual(own.board[0].hp, 1)
        self.assertNotIn("card_discarded", [e.event_type for e in result.events])
