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
        PlayerState(1, "B", Hero(), Deck(), "PRIEST"),
    ])
    for player in state.players:
        offset = 10 + player.player_id * 10
        for i, card in enumerate(("bloodfen_raptor", "chillwind_yeti", "boulderfist_ogre")):
            player.board.append(Minion.from_card(CardInstance(offset+i, CARD_REGISTRY[card])))
        player.board[1].hp = 2
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[name]))
    return state


class ClassicConditionalTargetsTests(unittest.TestCase):
    def test_conditions_apply_to_both_boards(self):
        for name, slots in (("shadow_word_pain", (0,)), ("shadow_word_death", (2,)),
                            ("backstab", (0, 2))):
            with self.subTest(card=name):
                state = fixture(name)
                allowed = {TargetRef(TargetKind.MINION, owner, 10+owner*10+slot)
                           for owner in (0, 1) for slot in slots}
                legal = LegalActionGenerator().get_legal_actions(state, 0)
                self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)}, allowed)
                target_id = 10 + slots[0]
                GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, target_id)))
                self.assertNotIn(target_id, [m.instance_id for m in state.current_player.board])

    def test_stealth_still_prevents_targeting_and_execute_enemy_only(self):
        state = fixture("shadow_word_death")
        state.opponent.board[-1].statuses.add("stealth")
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertNotIn(PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 22)), legal)
        state = fixture("execute")
        legal = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)},
                         {TargetRef(TargetKind.MINION, 1, 21)})
