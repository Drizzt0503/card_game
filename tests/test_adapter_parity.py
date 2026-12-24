import unittest
from importlib.util import find_spec

from src.core import GameConfig


@unittest.skipUnless(all(find_spec(x) for x in ("numpy", "gymnasium", "pettingzoo")),
                     "optional requirements-rl.txt not installed")
class DifferentialAdapterTests(unittest.TestCase):
    def test_aec_and_gym_match_public_runner_through_terminal(self):
        from tools.audit_rl_adapters import audit_aec, audit_gym
        config = GameConfig(seed=15, player_classes=("MAGE", "WARRIOR"))
        for row in (audit_aec(config), audit_gym(config, 0), audit_gym(config, 1)):
            self.assertTrue(row["terminated"])
            self.assertFalse(row["truncated"])
            self.assertGreater(row["steps"], 0)

    def test_aec_and_gym_match_both_truncation_boundaries(self):
        from tools.audit_rl_adapters import audit_aec, audit_gym
        config = GameConfig(seed=15, player_classes=("MAGE", "WARRIOR"))
        for row in (audit_aec(config, 3), audit_gym(config, 0, max_steps=1),
                    audit_gym(config, 1, max_engine_steps=32)):
            self.assertTrue(row["truncated"])
            self.assertFalse(row["terminated"])
