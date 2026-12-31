import random
import unittest

from src.core import GameConfig, MulliganAction, TargetKind, TargetRef, PlayCardAction
from src.agent_api import ACTION_SPACE_SIZE, ACTION_SPACE_VERSION, ActionCodec, InvalidPlayerAction, PlayerGameEnv
from src.agent_api.action_codec import PLAY_START


class ActionCodecTests(unittest.TestCase):
    def test_stable_fixed_size_and_opening_masks(self):
        self.assertEqual(ACTION_SPACE_VERSION, 4)
        self.assertEqual(ACTION_SPACE_SIZE, 3671)
        env = PlayerGameEnv(GameConfig(seed=7))
        obs = env.reset()
        first = obs.player_id
        mask = env.get_action_mask(first)
        self.assertEqual(len(mask), ACTION_SPACE_SIZE)
        self.assertEqual(sum(mask), 8)
        self.assertEqual(env.get_legal_action_ids(first), tuple(range(1, 9)))
        self.assertFalse(any(env.get_action_mask(1-first)))
        result = env.step_id(first, 1)
        self.assertEqual(result.next_player_id, 1-first)
        self.assertEqual(sum(env.get_action_mask(1-first)), 16)
        env.step_id(1-first, 16)
        self.assertEqual(env.observe(first).phase, "ACTION")

    def test_all_legal_actions_roundtrip_during_self_play(self):
        env = PlayerGameEnv(GameConfig(seed=4), max_steps=300)
        obs = env.reset()
        codec = ActionCodec()
        rng = random.Random(4)
        for _ in range(300):
            player = obs.player_id
            actions = env.get_legal_actions(player)
            ids = env.get_legal_action_ids(player)
            mask = env.get_action_mask(player)
            self.assertEqual(len(mask), ACTION_SPACE_SIZE)
            self.assertEqual(len(actions), len(ids))
            self.assertEqual(list(ids), [i for i, allowed in enumerate(mask) if allowed])
            self.assertEqual({codec.decode(i, obs) for i in ids}, set(actions))
            self.assertEqual({codec.encode(a, obs) for a in actions}, set(ids))
            result = env.step_id(player, rng.choice(ids))
            if result.done:
                break
            obs = env.observe(result.next_player_id)
        self.assertTrue(env.done)
        self.assertFalse(any(env.get_action_mask(0)))
        self.assertFalse(any(env.get_action_mask(1)))

    def test_id_relative_to_player_not_absolute_side(self):
        codec = ActionCodec()
        env = PlayerGameEnv(GameConfig(seed=8))
        env.reset()
        for player_id in (0, 1):
            obs = env.observe(player_id)
            action = PlayCardAction(0, TargetRef(TargetKind.HERO, player_id))
            self.assertEqual(codec.encode(action, obs), PLAY_START + 1)
            self.assertEqual(codec.decode(PLAY_START + 1, obs), action)

    def test_bad_or_masked_id_does_not_modify_episode(self):
        env = PlayerGameEnv(GameConfig(seed=7), max_steps=1)
        obs = env.reset()
        for action_id in (-1, ACTION_SPACE_SIZE, True, 0, PLAY_START, 16):
            with self.subTest(action_id=action_id):
                with self.assertRaises(InvalidPlayerAction):
                    env.step_id(obs.player_id, action_id)
                self.assertEqual(env.observe(obs.player_id), obs)
        result = env.step_id(obs.player_id, 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
