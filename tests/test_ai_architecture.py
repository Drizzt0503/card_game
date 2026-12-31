"""AI inference and RL training share the public interface, not implementations."""
import importlib.util
import random
import subprocess
import sys
import unittest


class AiArchitectureTests(unittest.TestCase):
    def test_standalone_gameplay_has_no_rl_or_optional_framework_imports(self):
        # -S disables site-packages, verifying an ordinary CLI/headless policy
        # can operate without any installed ML or RL frameworks.
        code = """
import sys
from src.agent_api import PlayerGameEnv
from src.agent_api.self_play import run_policy_match
from src.ai_agent.policies import POLICIES
from src.cli.main import parse_args
from src.cards.classic_presets import preset_decks
cls=("DRUID","ROGUE")
assert parse_args(["--ai-policy","ai_v2"]).ai_policy=="ai_v2"
result=run_policy_match(seed=27, player_classes=cls, deck_lists=preset_decks(cls),
                        policies=(POLICIES["ai_v2"],POLICIES["heuristic"]), verify_codec=True)
assert result.terminated and not result.truncated
assert not any(n=="src.rl" or n.startswith("src.rl.") for n in sys.modules)
assert not any(n in sys.modules for n in ("numpy","gymnasium","pettingzoo"))
"""
        result = subprocess.run([sys.executable, "-B", "-S", "-c", code],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_names_are_same_implementations(self):
        from src.agents.rule_based_agent import RuleBasedAgent as OldAgent
        from src.ai_agent.rule_based_agent import RuleBasedAgent as FormerAgent
        from src.ai_agent.rule_based.rule_based_agent import RuleBasedAgent
        from src.rl.ai_v2 import ai_v2 as old_ai
        from src.ai_agent.rule_based.ai_v2 import ai_v2
        from src.rl.policies import POLICIES as old_policies
        from src.ai_agent.policies import POLICIES
        from src.rl import PlayerGameEnv as old_env, ActionCodec as old_codec
        from src.agent_api import PlayerGameEnv, ActionCodec
        from src.rl.self_play import run_policy_match as old_runner
        from src.agent_api.self_play import run_policy_match
        self.assertIs(OldAgent, RuleBasedAgent)
        self.assertIs(FormerAgent, RuleBasedAgent)
        self.assertIs(old_ai, ai_v2)
        self.assertIs(old_policies, POLICIES)
        self.assertIs(old_env, PlayerGameEnv)
        self.assertIs(old_codec, ActionCodec)
        self.assertIs(old_runner, run_policy_match)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "optional NumPy not installed")
    def test_rl_inference_uses_only_supplied_weights_and_legal_mask(self):
        import numpy as np
        from src.agent_api import PlayerGameEnv, ACTION_SPACE_SIZE
        from src.agent_api.numpy_observation import as_arrays
        from src.ai_agent.rl_based.masked_linear import MaskedLinearPolicy, features
        from src.core import GameConfig

        env = PlayerGameEnv(GameConfig(seed=71))
        obs = env.reset()
        ids = env.get_legal_action_ids(obs.player_id)
        view = as_arrays(env.encode_observation(obs.player_id))
        n = len(features(view))
        weights = np.zeros((ACTION_SPACE_SIZE, n), dtype=np.float32)
        # High logits for an illegal action must not override legal IDs.
        illegal = next(i for i in range(ACTION_SPACE_SIZE) if i not in ids)
        weights[illegal, 0] = 1000
        weights[ids[-1], 0] = 100
        inference = MaskedLinearPolicy.from_weights(weights)
        self.assertFalse(hasattr(inference, "update"))
        old = inference.weights.copy()
        self.assertEqual(inference(obs, ids, random.Random(3)), ids[-1])
        self.assertEqual(inference(obs, ids, np.random.default_rng(3)), ids[-1])
        np.testing.assert_array_equal(inference.weights, old)
        with self.assertRaises(ValueError):
            MaskedLinearPolicy.from_weights(weights[:, :-1])

    @unittest.skipUnless(all(importlib.util.find_spec(name) for name in ("numpy", "gymnasium")),
                         "optional Gymnasium dependencies not installed")
    def test_ai_v2_gymnasium_named_opponent_full_match(self):
        import numpy as np
        from src.cards.classic_presets import preset_decks
        from src.core import GameConfig
        from src.rl.gymnasium_env import HearthstoneGymEnv

        classes = ("DRUID", "ROGUE")
        config = GameConfig(seed=71, player_classes=classes, deck_lists=preset_decks(classes))
        env = HearthstoneGymEnv(config, opponent_policy="ai_v2", max_steps=100)
        try:
            view, info = env.reset(seed=71)
            opponents = info["opponent_actions"]
            while True:
                action = int(np.flatnonzero(view["action_mask"])[0])
                view, _, terminated, truncated, info = env.step(action)
                opponents += info["opponent_actions"]
                if terminated or truncated:
                    break
            self.assertTrue(terminated)
            self.assertFalse(truncated)
            self.assertGreater(opponents, 1)
        finally:
            env.close()
