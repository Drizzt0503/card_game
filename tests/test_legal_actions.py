import copy
import random
import unittest

from src.actions.action import AttackAction, EndTurnAction, MulliganAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.actions.hero_power import HeroPowerAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.rl.environment import CardGameEnv
from src.targeting.target import TargetKind, TargetRef


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(temporary_attack=2), Deck(), "MAGE", mana=4),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    for index, card_id in enumerate(("fireball", "bloodfen_raptor", "core_hound")):
        state.current_player.hand.add(CardInstance(index + 1, CARD_REGISTRY[card_id]))
    state.current_player.board.append(Minion.from_card(
        CardInstance(10, CARD_REGISTRY["bloodfen_raptor"]), can_attack=True,
    ))
    state.opponent.board.append(Minion.from_card(
        CardInstance(20, CARD_REGISTRY["goldshire_footman"]),
    ))
    state.opponent.board.append(Minion.from_card(
        CardInstance(21, CARD_REGISTRY["bloodfen_raptor"]),
    ))
    return state


class LegalActionTests(unittest.TestCase):
    def test_exact_full_action_set_and_no_mutation(self):
        state = fixture()
        engine = GameEngine(random.Random(1))
        generator = LegalActionGenerator(engine.validate_action)
        before = copy.deepcopy(state)
        rng = engine.rng.getstate()
        targets = [
            TargetRef(TargetKind.HERO, 0),
            TargetRef(TargetKind.HERO, 1),
            TargetRef(TargetKind.MINION, 0, 10),
            TargetRef(TargetKind.MINION, 1, 20),
            TargetRef(TargetKind.MINION, 1, 21),
        ]
        expected = {
            *(PlayCardAction(0, target) for target in targets),
            PlayCardAction(1), PlayCardAction(1, position=0),
            AttackAction(0, "minion:0"),
            HeroAttackAction("minion:0"),
            *(HeroPowerAction(target) for target in targets),
            EndTurnAction(),
        }
        actions = generator.get_legal_actions(state, 0)
        self.assertEqual(set(actions), expected)
        self.assertEqual(len(actions), len(expected))
        self.assertEqual(actions, generator.get_legal_actions(state, 0))
        self.assertEqual(state, before)
        self.assertEqual(engine.rng.getstate(), rng)
        for action in actions:
            duplicate = copy.deepcopy(state)
            GameEngine(random.Random(1)).apply_action(duplicate, action)

    def test_no_actions_for_inactive_or_terminal_player(self):
        state = fixture()
        generator = LegalActionGenerator()
        self.assertEqual(generator.get_legal_actions(state, 1), [])
        with self.assertRaises(ValueError):
            generator.get_legal_actions(state, -1)
        state.phase = "GAME_OVER"
        self.assertEqual(generator.get_legal_actions(state, 0), [])

    def test_mulligan_subsets_and_transition(self):
        env = CardGameEnv(seed=7)
        with self.assertRaises(RuntimeError):
            env.get_legal_actions()
        state = env.reset(defer_mulligan=True)
        actions = env.get_legal_actions()
        self.assertEqual(len(actions), 8)
        self.assertEqual(len(set(actions)), 8)
        self.assertTrue(all(isinstance(a, MulliganAction) for a in actions))
        env.step(MulliganAction((0, 2)))
        self.assertEqual(len(env.get_legal_actions()), 16)
        env.step(MulliganAction())
        self.assertEqual(state.phase, "ACTION")
        self.assertIn(EndTurnAction(), env.get_legal_actions())

    def test_full_board_and_mana(self):
        state = fixture()
        player = state.current_player
        player.player_class = "PALADIN"
        player.board = [
            Minion.from_card(CardInstance(100 + i, CARD_REGISTRY["bloodfen_raptor"]))
            for i in range(7)
        ]
        generator = LegalActionGenerator()
        actions = generator.get_legal_actions(state, 0)
        self.assertNotIn(PlayCardAction(1), actions)
        self.assertNotIn(HeroPowerAction(), actions)
        player.mana = 0
        self.assertFalse(any(isinstance(a, PlayCardAction) for a in generator.get_legal_actions(state, 0)))

    def test_bounded_random_self_play_only_uses_legal_actions(self):
        env = CardGameEnv(seed=4)
        env.reset(defer_mulligan=True)
        rng = random.Random(4)
        for _ in range(300):
            actions = env.get_legal_actions()
            self.assertTrue(actions)
            result = env.step(rng.choice(actions))
            if result.done:
                break
        self.assertTrue(env.done)
        self.assertEqual(env.get_legal_actions(), [])


if __name__ == "__main__":
    unittest.main()
