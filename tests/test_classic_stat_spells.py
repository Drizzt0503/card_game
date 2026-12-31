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


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[name]))
    for p in state.players:
        p.board.append(Minion.from_card(CardInstance(10+p.player_id, CARD_REGISTRY["chillwind_yeti"])))
    return state


class ClassicStatSpellTests(unittest.TestCase):
    def test_inner_fire_uses_current_health_not_max_health(self):
        state = fixture("inner_fire")
        state.opponent.board[0].hp = 2
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 11)))
        self.assertEqual(state.opponent.board[0].attack, 2)

    def test_cold_blood_combo_uses_prior_card_count(self):
        for count, expected in ((0, 6), (1, 8)):
            state = fixture("cold_blood")
            state.current_player.cards_played_this_turn = count
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
            self.assertEqual(state.current_player.board[0].attack, expected)

    def test_rampage_requires_damaged_either_side(self):
        state = fixture("rampage")
        state.opponent.board[0].hp = 1
        actions = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertEqual(actions, [PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 11))])
        GameEngine().apply_action(state, actions[0])
        self.assertEqual((state.opponent.board[0].attack, state.opponent.board[0].hp, state.opponent.board[0].max_hp), (7, 4, 8))

    def test_blessed_champion_doubles_buffed_attack(self):
        state = fixture("blessed_champion")
        minion = state.current_player.board[0]
        minion.buff_attack = 3
        minion.attack = 7
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 10)))
        self.assertEqual(minion.attack, 14)
