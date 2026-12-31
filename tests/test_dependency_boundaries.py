"""Regression coverage for the training/agent/API dependency split."""
import importlib.util
import subprocess
import sys
import unittest


class DependencyBoundaryTests(unittest.TestCase):
    def test_all_repo_python_import_references_resolve_statically(self):
        from tools.audit_dependencies import audit
        result = audit(runtime=False)
        self.assertGreater(result["python_files"], 300)
        self.assertEqual(result["errors"], [])

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is optional")
    def test_numpy_only_dataset_does_not_import_training_frameworks(self):
        source = """
import importlib.abc
import sys
class NoFrameworks(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in {"gymnasium","pettingzoo"}:
            raise ModuleNotFoundError(fullname)
sys.meta_path.insert(0, NoFrameworks())
from src.rl.dataset import build_dataset
from src.rl.numpy_observation import as_arrays as old_arrays
from src.agent_api.numpy_observation import as_arrays
from src.core import GameConfig
assert old_arrays is as_arrays
dataset = build_dataset([GameConfig(seed=7)], policies=("ai_v2","heuristic"))
assert len(dataset.arrays["actions"]) > 0
assert not any(name in sys.modules for name in ("gymnasium","pettingzoo"))
"""
        result = subprocess.run([sys.executable, "-B", "-c", source],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(all(importlib.util.find_spec(name) for name in ("numpy","gymnasium")),
                         "optional Gymnasium dependencies not installed")
    def test_shared_rl_inference_policy_can_be_gym_public_opponent(self):
        import numpy as np
        from src.agent_api import ACTION_SPACE_SIZE
        from src.ai_agent.rl_based.masked_linear import MaskedLinearPolicy
        from src.cards.classic_presets import preset_decks
        from src.core import GameConfig
        from src.rl.gymnasium_env import HearthstoneGymEnv

        classes = ("DRUID","ROGUE")
        config = GameConfig(seed=71, player_classes=classes, deck_lists=preset_decks(classes))
        policy = MaskedLinearPolicy.from_weights(np.zeros((ACTION_SPACE_SIZE,36), dtype=np.float32))
        env = HearthstoneGymEnv(config, public_opponent_policy=policy, max_steps=100)
        try:
            view,info = env.reset(seed=71)
            count = info["opponent_actions"]
            for _ in range(100):
                action = int(np.flatnonzero(view["action_mask"])[0])
                view,_,terminated,truncated,info = env.step(action)
                count += info["opponent_actions"]
                if terminated or truncated:
                    break
            self.assertTrue(terminated)
            self.assertFalse(truncated)
            self.assertGreater(count, 1)
        finally:
            env.close()
        with self.assertRaises(ValueError):
            HearthstoneGymEnv(config, opponent_policy="heuristic", public_opponent_policy=policy)

    @unittest.skipUnless(all(importlib.util.find_spec(name) for name in ("numpy","gymnasium")),
                         "optional Gymnasium dependencies not installed")
    def test_training_cli_accepts_new_policy_names(self):
        result = subprocess.run([sys.executable, "-B", "-m",
                                 "src.rl.training.masked_reinforce", "--help"],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ai_v2", result.stdout)
