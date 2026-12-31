import unittest

from src.core import GameConfig
from src.agent_api.self_play import run_random_match
from src.rl.trajectory import collect_episode


class TrajectoryTests(unittest.TestCase):
    def test_decision_transitions_are_contiguous_per_player_and_terminal_rewards_match(self):
        config = GameConfig(seed=7)
        result = collect_episode(config)
        self.assertEqual(result, collect_episode(config))
        match = run_random_match(7, config.player_classes)
        self.assertTrue(match.terminated)
        self.assertEqual(sum(len(t) for t in result), match.steps)
        self.assertEqual(tuple(t[-1].reward for t in result), match.rewards)
        self.assertTrue(any(t.engine_steps > 1 for episode in result for t in episode))
        for episode in result:
            for previous, following in zip(episode, episode[1:]):
                self.assertTrue(previous.observation.action_mask[previous.action_id])
                self.assertEqual(previous.next_observation, following.observation)
                self.assertEqual(previous.step_index + previous.engine_steps, following.step_index)
                self.assertEqual(previous.reward, 0.0)
                self.assertFalse(previous.terminated or previous.truncated)
            self.assertTrue(episode[-1].terminated)
            self.assertFalse(episode[-1].truncated)
            self.assertFalse(any(episode[-1].next_observation.action_mask))

    def test_one_action_truncation_only_records_player_who_acted(self):
        sequences = collect_episode(GameConfig(seed=7), max_steps=1)
        transitions = [t for episode in sequences for t in episode]
        self.assertEqual(len(transitions), 1)
        self.assertEqual(transitions[0].engine_steps, 1)
        self.assertTrue(transitions[0].truncated)
        self.assertFalse(transitions[0].terminated)
        self.assertEqual(transitions[0].reward, 0.0)
        self.assertFalse(any(transitions[0].next_observation.action_mask))
