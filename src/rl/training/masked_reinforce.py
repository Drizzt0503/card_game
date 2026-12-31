"""Bounded CPU REINFORCE smoke trainer using the separate inference model.

No training runs on import. This trainer verifies the RL pipeline only.
"""
import argparse
import json
import numpy as np

from ...cards.classic_presets import preset_decks
from ...cards.starter_decks import CLASSES
from ...core import GameConfig
from ...ai_agent.policies import POLICIES
from ..gymnasium_env import HearthstoneGymEnv
from ...ai_agent.rl_based.masked_linear import (
    MaskedLinearPolicy as InferencePolicy, Decision, FEATURE_VERSION, features,
)


class MaskedLinearPolicy(InferencePolicy):
    """Trainable extension; parameter updates belong exclusively to RL training."""
    def update(self, decisions, *, lr=.03, gamma=.99):
        if not decisions:
            return 0.0
        if not (0 < lr <= 1 and 0 <= gamma <= 1):
            raise ValueError("Invalid learning rate or discount")
        # Stored probabilities belong to the rollout policy. Sum their
        # score-function gradients; all rows outside the legal mask stay fixed.
        g, loss = 0.0, 0.0
        for d in reversed(decisions):
            g = float(d.reward) + gamma * g
            grad = -d.probabilities.copy()
            grad[d.chosen_index] += 1.0
            loss -= g * np.log(max(d.probabilities[d.chosen_index], 1e-30))
            self.weights[d.legal] += (lr * g / len(decisions) * grad[:, None] * d.features).astype(np.float32)
        if not np.isfinite(self.weights).all():
            raise FloatingPointError("Policy parameter update produced non-finite values")
        return float(loss / len(decisions))


def train_smoke(*, episodes=8, seed=7, classes=("DRUID", "ROGUE"), max_steps=500,
                opponent_policy="random"):
    if type(episodes) is not int or episodes <= 0 or episodes > 100:
        raise ValueError("Smoke test supports 1..100 episodes; use a production trainer for larger runs")
    if type(seed) is not int or seed < 0:
        raise ValueError("Explicit nonnegative seed required")
    config = GameConfig(seed=seed, player_classes=tuple(classes), deck_lists=preset_decks(classes))
    env = HearthstoneGymEnv(config, player_id=0, max_steps=max_steps, opponent_policy=opponent_policy)
    policy = None
    records = []
    try:
        for index in range(episodes):
            view, _ = env.reset(seed=seed+index)
            if policy is None:
                policy = MaskedLinearPolicy(len(features(view)))
            rng = np.random.default_rng(seed+100003+index)
            decisions = []
            reward = 0.0
            while True:
                action, d = policy.sample(view, rng)
                if not view["action_mask"][action]:
                    raise AssertionError("Masked policy chose an illegal action")
                view, reward, terminated, truncated, info = env.step(action)
                decisions.append(Decision(d.features, d.legal, d.probabilities, d.chosen_index, reward))
                if terminated or truncated:
                    # A cap is not a defeat/draw label; no update for the
                    # incomplete return in this simple Monte Carlo trainer.
                    loss = policy.update(decisions) if terminated else 0.0
                    records.append({"seed": seed+index, "learner_actions": len(decisions),
                                    "engine_actions": info["engine_actions"], "reward": float(reward),
                                    "terminated": bool(terminated), "truncated": bool(truncated),
                                    "loss": loss})
                    break
    finally:
        env.close()
    return {"episodes": episodes,
            "learner_actions": sum(x["learner_actions"] for x in records),
            "engine_actions": sum(x["engine_actions"] for x in records),
            "terminated": sum(x["terminated"] for x in records),
            "truncated": sum(x["truncated"] for x in records),
            "parameter_l2": float(np.linalg.norm(policy.weights)),
            "feature_version": FEATURE_VERSION, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", type=int, default=8)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--classes", nargs=2, choices=CLASSES, default=("DRUID", "ROGUE"))
    parser.add_argument("--opponent", choices=POLICIES, default="random")
    args = parser.parse_args()
    result = train_smoke(episodes=args.episodes, seed=args.seed,
                         classes=tuple(args.classes), max_steps=args.max_steps, opponent_policy=args.opponent)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
