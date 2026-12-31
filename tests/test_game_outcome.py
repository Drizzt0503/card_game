import unittest

from src.actions.action import PlayCardAction, EndTurnAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.rl.environment import CardGameEnv


def hellfire_game(hp0, hp1):
    state = GameState([
        PlayerState(0, "A", Hero(hp=hp0), Deck(), "WARLOCK", mana=4),
        PlayerState(1, "B", Hero(hp=hp1), Deck(), "MAGE"),
    ])
    state.player(0).hand.add(CardInstance(10, CARD_REGISTRY["hellfire"]))
    return state


class GameOutcomeTests(unittest.TestCase):
    def test_double_lethal_is_draw_for_either_reward_player(self):
        for player_id in (0, 1):
            with self.subTest(player_id=player_id):
                env = CardGameEnv(reward_player_id=player_id)
                state = env.reset(state=hellfire_game(3, 3))
                self.assertFalse(state.game_over)
                result = env.step(PlayCardAction(0))
                self.assertTrue(result.done)
                self.assertTrue(state.game_over)
                self.assertEqual(state.phase, "GAME_OVER")
                self.assertIsNone(result.info["winner_id"])
                self.assertEqual(result.reward, 0.0)
                with self.assertRaises(RuntimeError):
                    env.step(EndTurnAction())

    def test_one_survivor_wins(self):
        for hp0, hp1, winner in ((4, 3, 0), (3, 4, 1)):
            with self.subTest(winner=winner):
                env = CardGameEnv(reward_player_id=0)
                env.reset(state=hellfire_game(hp0, hp1))
                result = env.step(PlayCardAction(0))
                self.assertTrue(result.done)
                self.assertEqual(result.info["winner_id"], winner)
                self.assertEqual(result.reward, 1.0 if winner == 0 else -1.0)

    def test_both_survive_game_continues(self):
        env = CardGameEnv()
        env.reset(state=hellfire_game(4, 4))
        result = env.step(PlayCardAction(0))
        self.assertFalse(result.done)
        self.assertEqual(result.reward, 0.0)
        self.assertNotIn("winner_id", result.info)


if __name__ == "__main__":
    unittest.main()
