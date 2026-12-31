import unittest
from importlib.util import find_spec

HAS_DEPS=all(find_spec(name) is not None for name in ("numpy","gymnasium","pettingzoo"))


@unittest.skipUnless(HAS_DEPS,"optional requirements-rl.txt not installed")
class PettingZooAdapterTests(unittest.TestCase):
    def test_official_api_contract(self):
        from pettingzoo.test import api_test
        from src.rl.pettingzoo_env import env
        api_test(env(max_steps=40),num_cycles=60,verbose_progress=False)

    def test_seeded_actions_and_flat_observations_replay(self):
        import numpy as np
        from src.rl.pettingzoo_env import env,FLAT_OBSERVATION_SIZE
        a,b=env(max_steps=50),env(max_steps=50)
        a.reset(seed=14)
        b.reset(seed=14)
        while a.agents:
            self.assertEqual(a.agent_selection,b.agent_selection)
            av,ar,at,ax,_=a.last()
            bv,br,bt,bx,_=b.last()
            self.assertEqual((ar,at,ax),(br,bt,bx))
            self.assertEqual(av["observation"].shape,(FLAT_OBSERVATION_SIZE,))
            self.assertTrue(np.array_equal(av["observation"],bv["observation"]))
            self.assertTrue(np.array_equal(av["action_mask"],bv["action_mask"]))
            self.assertTrue(a.observation_space(a.agent_selection).contains(av))
            action=None if at or ax else a.action_space(a.agent_selection).sample(av["action_mask"])
            a.step(action)
            b.step(action)
        self.assertFalse(b.agents)

    def test_same_player_can_take_consecutive_actions(self):
        import numpy as np
        from src.rl.pettingzoo_env import env
        from src.core import GameConfig
        e=env(config=GameConfig(seed=4,defer_mulligan=False),max_steps=30)
        e.reset(seed=4)
        # At least one seeded initial position can choose a non-end-turn action.
        for _ in range(20):
            selected=e.agent_selection
            obs,_,term,trunc,_=e.last()
            choices=np.flatnonzero(obs["action_mask"])
            non_end=[i for i in choices if i!=0]
            if non_end:
                e.step(int(non_end[0]))
                if not e._runner.done:
                    self.assertEqual(e.agent_selection,selected)
                return
            e.step(0)
        self.fail("No non-end-turn action found")
