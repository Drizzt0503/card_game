import random
import unittest

from src.actions.hero_power import HeroPowerAction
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


def fixture(player_class):
    return GameState([
        PlayerState(0, "A", Hero(hp=20), Deck(), player_class, mana=2),
        PlayerState(1, "B", Hero(hp=20), Deck(), "MAGE"),
    ])


class HeroPowerTargetTests(unittest.TestCase):
    def test_hunter_is_untargeted_and_damages_opponent_only(self):
        state = fixture("HUNTER")
        engine = GameEngine()
        actions = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertEqual([a for a in actions if isinstance(a, HeroPowerAction)], [HeroPowerAction()])
        self.assertFalse(engine.validate_action(state, HeroPowerAction(TargetRef(TargetKind.HERO, 1))).is_legal)
        engine.apply_action(state, HeroPowerAction())
        self.assertEqual(state.opponent.hero.hp, 18)
        self.assertEqual(state.current_player.hero.hp, 20)
        self.assertEqual(state.current_player.mana, 0)
        self.assertTrue(state.current_player.hero.hero_power_used)

    def test_priest_can_heal_enemy_hero(self):
        state = fixture("PRIEST")
        engine = GameEngine()
        action = HeroPowerAction(TargetRef(TargetKind.HERO, 1))
        self.assertTrue(engine.validate_action(state, action).is_legal)
        engine.apply_action(state, action)
        self.assertEqual(state.opponent.hero.hp, 22)

    def test_priest_can_heal_either_minion(self):
        for player_id in (0, 1):
            state = fixture("PRIEST")
            minion = Minion.from_card(CardInstance(10, CARD_REGISTRY["chillwind_yeti"]))
            minion.hp = 1
            state.player(player_id).board.append(minion)
            action = HeroPowerAction(TargetRef(TargetKind.MINION, player_id, 10))
            self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
            GameEngine().apply_action(state, action)
            self.assertEqual(minion.hp, 3)

    def test_priest_baseline_prefers_friendly_healing(self):
        state = fixture("PRIEST")
        action = RuleBasedAgent(random.Random(7)).choose_action(state)
        self.assertEqual(action, HeroPowerAction(TargetRef(TargetKind.HERO, 0)))


if __name__ == "__main__":
    unittest.main()
