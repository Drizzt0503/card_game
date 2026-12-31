import unittest
from src.actions.action import EndTurnAction,PlayCardAction
from src.core import GameConfig,GameCore
from src.agent_api import PlayerGameEnv
from src.agent_api.player_environment import InvalidPlayerAction


class RLCacheTests(unittest.TestCase):
    def test_core_snapshot_and_actions_reused_until_accepted(self):
        c=GameCore()
        s=c.reset(GameConfig(seed=1,defer_mulligan=False))
        actions=c.get_legal_actions(s.current_player_id)
        self.assertIs(c.get_state(),s)
        self.assertIs(c.get_legal_actions(s.current_player_id),actions)
        self.assertFalse(c.apply_action(PlayCardAction(-1)).accepted)
        self.assertIs(c.get_state(),s)
        self.assertIs(c.get_legal_actions(s.current_player_id),actions)
        result=c.apply_action(EndTurnAction())
        self.assertIsNot(result.state,s)
        self.assertEqual(s.turn_number,1)
        self.assertIs(c.get_state(),result.state)
        self.assertEqual(c.get_legal_actions(s.current_player_id),())
        new=c.reset(GameConfig(seed=1,defer_mulligan=False))
        self.assertEqual(new,s)
        self.assertIsNot(new,s)

    def test_player_cache_cleared_on_transition_and_truncation(self):
        env=PlayerGameEnv(GameConfig(seed=1,defer_mulligan=False),max_steps=1)
        obs=env.reset()
        p=obs.player_id
        ids=env.get_legal_action_ids(p)
        mask=env.get_action_mask(p)
        enc=env.encode_observation(p)
        self.assertIs(env.encode_observation(p),enc)
        self.assertIs(env.get_action_mask(p),mask)
        self.assertIs(env.get_legal_action_ids(p),ids)
        with self.assertRaises(InvalidPlayerAction):
            env.step(p,PlayCardAction(-1))
        self.assertIs(env.observe(p),obs)
        self.assertIs(env.encode_observation(p),enc)
        result=env.step(p,EndTurnAction())
        self.assertTrue(result.truncated)
        self.assertFalse(any(env.get_action_mask(p)))
        self.assertFalse(any(env.get_action_mask(1-p)))
        self.assertIsNot(env.observe(p),obs)
        new=env.reset()
        self.assertEqual(new,obs)
        self.assertIsNot(new,obs)
