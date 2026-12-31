import unittest

from src.actions.action import PlayCardAction
from src.ai_agent.rule_based.rule_based_agent import RuleBasedAgent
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


def fixture(card_id):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "PALADIN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    for player in state.players:
        player.board.append(Minion.from_card(CardInstance(10+player.player_id, CARD_REGISTRY["chillwind_yeti"])))
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[card_id]))
    return state


class ClassicBuffTargetsTests(unittest.TestCase):
    def test_six_buffs_target_any_minion_and_ai_prefers_friendly(self):
        for card_id in ("power_word_shield", "blessing_of_might", "hand_of_protection",
                        "mark_of_the_wild", "divine_spirit", "blessing_of_kings"):
            with self.subTest(card=card_id):
                state = fixture(card_id)
                allowed = {TargetRef(TargetKind.MINION, 0, 10), TargetRef(TargetKind.MINION, 1, 11)}
                legal = LegalActionGenerator().get_legal_actions(state, 0)
                self.assertEqual({a.target for a in legal if isinstance(a, PlayCardAction)}, allowed)
                self.assertEqual(RuleBasedAgent().choose_action(state).target.player_id, 0)
                enemy = state.opponent.board[0]
                GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 11)))
                self.assertTrue(enemy.attack > 4 or enemy.hp > 5 or "divine_shield" in enemy.statuses)

    def test_friendly_only_charge_and_shattered_sun_stay_friendly(self):
        for card_id in ("charge", "shattered_sun_cleric"):
            state = fixture(card_id)
            legal = LegalActionGenerator().get_legal_actions(state, 0)
            self.assertNotIn(PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 11)), legal)

    def test_agent_does_not_buff_enemy_when_no_friendly_minion(self):
        state = fixture("blessing_of_might")
        state.current_player.board.clear()
        action = RuleBasedAgent().choose_action(state)
        self.assertNotIsInstance(action, PlayCardAction)
