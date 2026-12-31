import unittest
from importlib.util import find_spec

HAS_DEPS=all(find_spec(name) is not None for name in ("numpy","gymnasium","pettingzoo"))


@unittest.skipUnless(HAS_DEPS,"optional requirements-rl.txt not installed")
class GymsTests(unittest.TestCase):
    def test_seeded_rollout_masks_and_truncation(self):
        import numpy as np
        from src.rl.gymnasium_env import HearthstoneGymEnv
        a,b=HearthstoneGymEnv(max_steps=12),HearthstoneGymEnv(max_steps=12)
        x,i=a.reset(seed=17)
        y,j=b.reset(seed=17)
        for _ in range(12):
            self.assertTrue(a.observation_space.contains(x))
            self.assertTrue(np.array_equal(x["observation"],y["observation"]))
            self.assertTrue(np.array_equal(x["action_mask"],y["action_mask"]))
            self.assertTrue(np.array_equal(a.action_masks(),x["action_mask"]))
            action=int(np.flatnonzero(x["action_mask"])[0])
            x,r,t,u,i=a.step(action)
            y,rr,tt,uu,j=b.step(action)
            self.assertEqual((r,t,u,i),(rr,tt,uu,j))
            if t or u:
                self.assertFalse(x["action_mask"].any())
                break
        self.assertTrue(t or u)

    def test_invalid_action_does_not_modify_game(self):
        import numpy as np
        from src.rl.gymnasium_env import HearthstoneGymEnv
        from src.agent_api.player_environment import InvalidPlayerAction
        e=HearthstoneGymEnv()
        obs,_=e.reset(seed=7)
        invalid=int(np.flatnonzero(~e.action_masks())[0])
        with self.assertRaises(InvalidPlayerAction):
            e.step(invalid)
        self.assertTrue(np.array_equal(e._view()["observation"],obs["observation"]))

    def test_opponent_receives_only_vector_and_mask(self):
        import numpy as np
        from src.rl.gymnasium_env import HearthstoneGymEnv
        seen=[]
        def opponent(obs,rng):
            seen.append(set(obs))
            return int(np.flatnonzero(obs["action_mask"])[0])
        e=HearthstoneGymEnv(opponent_policy=opponent,player_id=1,max_steps=10)
        obs,_=e.reset(seed=7)
        for _ in range(10):
            action=int(np.flatnonzero(obs["action_mask"])[0])
            obs,_,t,u,_=e.step(action)
            if t or u:
                break
        self.assertTrue(seen)
        self.assertTrue(all(keys=={"observation","action_mask"} for keys in seen))
