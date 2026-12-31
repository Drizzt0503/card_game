import copy
import random
import unittest

from src.actions.action import AttackAction, EndTurnAction, MulliganAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.actions.hero_power import HeroPowerAction
from src.ai_agent.rule_based.rule_based_agent import RuleBasedAgent
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.session.game_session import new_game
from src.targeting.target import TargetKind, TargetRef


def card(card_id, instance_id):
    return CardInstance(instance_id, CARD_REGISTRY[card_id])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(temporary_attack=2), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(card("fireball", 1))
    state.current_player.hand.add(card("arcane_missiles", 2))
    state.current_player.board.append(Minion.from_card(card("bloodfen_raptor", 10), can_attack=True))
    state.opponent.board.append(Minion.from_card(card("bloodfen_raptor", 20)))
    return state


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, engine, state, action):
        before = copy.deepcopy(state)
        rng = engine.rng.getstate()
        result = engine.validate_action(state, action)
        self.assertFalse(result.is_legal)
        self.assertTrue(result.error)
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, action)
        self.assertEqual(state, before)
        self.assertEqual(engine.rng.getstate(), rng)

    def test_validate_random_effect_is_pure_and_execution_reproducible(self):
        state = fixture()
        twin = copy.deepcopy(state)
        engine = GameEngine(random.Random(7))
        twin_engine = GameEngine(random.Random(7))
        before = copy.deepcopy(state)
        rng = engine.rng.getstate()
        for _ in range(10):
            self.assertTrue(engine.validate_action(state, PlayCardAction(1)).is_legal)
        self.assertEqual(state, before)
        self.assertEqual(engine.rng.getstate(), rng)
        engine.apply_action(state, PlayCardAction(1))
        twin_engine.apply_action(twin, PlayCardAction(1))
        self.assertEqual(state, twin)
        self.assertEqual(engine.rng.getstate(), twin_engine.rng.getstate())

    def test_invalid_indices_and_target_shapes_are_rejected(self):
        state = fixture()
        engine = GameEngine()
        for action in (
            PlayCardAction(-1), PlayCardAction(True), PlayCardAction(2),
            PlayCardAction(0), PlayCardAction(0, TargetRef(TargetKind.HERO, -1)),
            PlayCardAction(0, TargetRef("hero", 1)),
            PlayCardAction(1, TargetRef(TargetKind.HERO, 1)),
            AttackAction(-1, "hero"), AttackAction(0, "minion:-1"),
            AttackAction(0, "minion:99"), AttackAction(0, None),
            HeroAttackAction("minion:-1"), HeroPowerAction(),
        ):
            with self.subTest(action=action):
                self.assert_rejected(engine, state, action)

    def test_attack_and_hero_power_constraints(self):
        state = fixture()
        engine = GameEngine()
        state.opponent.board[0].statuses.add("taunt")
        self.assert_rejected(engine, state, AttackAction(0, "hero"))
        self.assert_rejected(engine, state, HeroAttackAction("hero"))
        self.assertTrue(engine.validate_action(state, AttackAction(0, "minion:0")).is_legal)
        state.current_player.board[0].statuses.add("frozen")
        self.assert_rejected(engine, state, AttackAction(0, "minion:0"))
        state.current_player.hero.hero_power_used = True
        self.assert_rejected(engine, state, HeroPowerAction(TargetRef(TargetKind.HERO, 1)))

    def test_summoning_hero_power_cannot_use_full_board(self):
        state = fixture()
        player = state.current_player
        player.player_class = "PALADIN"
        player.hand.cards.clear()
        player.hero.temporary_attack = 0
        player.board = [Minion.from_card(card("bloodfen_raptor", i + 50)) for i in range(7)]
        engine = GameEngine()
        self.assert_rejected(engine, state, HeroPowerAction())
        self.assertIsInstance(RuleBasedAgent().choose_action(state), EndTurnAction)
        player.board.pop()
        self.assertTrue(engine.validate_action(state, HeroPowerAction()).is_legal)
        engine.apply_action(state, HeroPowerAction())
        self.assertEqual(len(player.board), 7)

    def test_validation_rechecks_mana_on_apply(self):
        state = fixture()
        engine = GameEngine()
        action = PlayCardAction(0, TargetRef(TargetKind.HERO, 1))
        self.assertTrue(engine.validate_action(state, action).is_legal)
        state.current_player.mana = 0
        self.assert_rejected(engine, state, action)

    def test_opening_and_terminal_phase(self):
        state, engine = new_game(seed=7, defer_mulligan=True)
        self.assertTrue(engine.validate_action(state, MulliganAction()).is_legal)
        self.assert_rejected(engine, state, MulliganAction((-1,)))
        self.assert_rejected(engine, state, EndTurnAction())
        state.phase = "GAME_OVER"
        self.assert_rejected(engine, state, EndTurnAction())


if __name__ == "__main__":
    unittest.main()
