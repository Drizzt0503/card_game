import random
import unittest

from src.core import EndTurnAction, GameConfig, MulliganAction
from src.agent_api.player_environment import InvalidPlayerAction, PlayerGameEnv


class PlayerEnvironmentTests(unittest.TestCase):
    def test_reset_and_step_only_return_acting_player_view(self):
        env = PlayerGameEnv(GameConfig(seed=7))
        obs = env.reset()
        first = obs.player_id
        result = env.step(first, MulliganAction())
        self.assertEqual(result.observation.player_id, first)
        self.assertEqual(result.next_player_id, 1-first)
        self.assertFalse(hasattr(result.observation.opponent, "hand"))
        self.assertFalse(hasattr(result, "state"))
        self.assertEqual(env.get_legal_actions(first), ())
        second = env.observe(result.next_player_id)
        self.assertEqual(second.player_id, 1-first)
        self.assertEqual(len(second.hand), 4)
        result = env.step(second.player_id, MulliganAction())
        self.assertEqual(result.observation.player_id, second.player_id)
        self.assertEqual(result.next_player_id, first)
        draw = next(event for event in result.events if event.event_type == "card_drawn")
        self.assertIsNone(draw.card_id)
        draw = next(event for event in env.last_events_for_player(first) if event.event_type == "card_drawn")
        self.assertIsNotNone(draw.card_id)

    def test_invalid_action_does_not_advance_or_truncate(self):
        env = PlayerGameEnv(GameConfig(seed=7), max_steps=1)
        obs = env.reset()
        with self.assertRaises(InvalidPlayerAction) as other:
            env.step(1-obs.player_id, MulliganAction())
        self.assertEqual(other.exception.error.code, "NOT_CURRENT_PLAYER")
        with self.assertRaises(InvalidPlayerAction):
            env.step(obs.player_id, EndTurnAction())
        self.assertEqual(env.observe(obs.player_id), obs)
        self.assertFalse(env.done)
        result = env.step(obs.player_id, MulliganAction())
        self.assertFalse(result.terminated)
        self.assertTrue(result.truncated)
        self.assertEqual(result.rewards, (0.0, 0.0))
        self.assertIsNone(result.next_player_id)
        self.assertEqual(env.get_legal_actions(obs.player_id), ())
        with self.assertRaises(RuntimeError):
            env.step(obs.player_id, MulliganAction())
        self.assertEqual(env.reset(), obs)

    def test_full_episode_has_zero_sum_rewards(self):
        env = PlayerGameEnv(GameConfig(seed=9, defer_mulligan=False))
        obs = env.reset()
        for _ in range(100):
            result = env.step(obs.current_player_id, EndTurnAction())
            if result.done:
                break
            obs = env.observe(result.next_player_id)
        self.assertTrue(result.terminated)
        self.assertFalse(result.truncated)
        winner = result.observation.winner_id
        self.assertIn(winner, (0, 1))
        self.assertEqual(result.rewards[winner], 1.0)
        self.assertEqual(result.rewards[1-winner], -1.0)

    def test_seeded_random_agents_use_only_player_api(self):
        env = PlayerGameEnv(GameConfig(seed=4), max_steps=300)
        obs = env.reset()
        rng = random.Random(4)
        for _ in range(300):
            actions = env.get_legal_actions(obs.player_id)
            result = env.step(obs.player_id, rng.choice(actions))
            if result.done:
                break
            obs = env.observe(result.next_player_id)
        self.assertTrue(result.done)
        self.assertEqual(sum(result.rewards), 0.0)


if __name__ == "__main__":
    unittest.main()
