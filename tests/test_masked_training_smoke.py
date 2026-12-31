import unittest
from importlib.util import find_spec


@unittest.skipUnless(all(find_spec(name) for name in ("numpy", "gymnasium")),
                     "optional requirements-rl.txt not installed")
class TrainingSmokeTests(unittest.TestCase):
    def test_positive_reward_moves_only_legal_action_rows(self):
        import numpy as np
        from tools.smoke_train_masked import MaskedLinearPolicy, Decision
        p = MaskedLinearPolicy(2)
        x = np.array([1.0, .5], dtype=np.float32)
        legal = np.array([2, 3])
        d = Decision(x, legal, np.array([.5, .5]), 0, 1.0)
        p.update([d])
        self.assertGreater(float(p.weights[2] @ x), 0)
        self.assertLess(float(p.weights[3] @ x), 0)
        self.assertEqual(float(np.linalg.norm(p.weights[4])), 0)

    def test_seeded_cpu_loop_updates_policy(self):
        from tools.smoke_train_masked import train_smoke
        result = train_smoke(episodes=2, seed=71)
        self.assertEqual(result["terminated"], 2)
        self.assertEqual(result["truncated"], 0)
        self.assertGreater(result["parameter_l2"], 0.0)
        self.assertEqual(result, train_smoke(episodes=2, seed=71))

    def test_truncation_does_not_train_on_fake_terminal_reward(self):
        from tools.smoke_train_masked import train_smoke
        result = train_smoke(episodes=1, seed=71, max_steps=1)
        self.assertEqual(result["terminated"], 0)
        self.assertEqual(result["truncated"], 1)
        self.assertEqual(result["parameter_l2"], 0.0)
