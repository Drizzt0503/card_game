"""Small CPU-only REINFORCE smoke test of the public Gymnasium API.

This is intentionally not a competitive model or a production trainer. It
exists to verify a masked policy can collect rewards and update parameters
without ever asking the engine for private opponent state.
"""
from dataclasses import dataclass
import argparse
import json

import numpy as np

from src.cards.classic_presets import preset_decks
from src.cards.starter_decks import CLASSES
from src.core import GameConfig
from src.rl.action_codec import ACTION_SPACE_SIZE
from src.rl.gymnasium_env import HearthstoneGymEnv
from src.rl.numpy_observation import FLAT_OFFSETS
from src.rl.observation_codec import CARD_FIELDS, GLOBAL_FIELDS, MINION_FIELDS, PLAYER_FIELDS, SHAPES


FEATURE_VERSION = 1


def _block(view, name):
    start, end = FLAT_OFFSETS[name]
    return view["observation"][start:end].reshape(SHAPES[name])


def features(view):
    """Use explicit numeric public fields, not ordinal card IDs as features."""
    global_row = _block(view, "global_features")
    players = _block(view, "players")
    board = _block(view, "board")
    hand = _block(view, "hand")
    continuous = [float(global_row[GLOBAL_FIELDS.index("turn_number")])]
    for side in (0, 1):
        continuous.extend(float(players[side, PLAYER_FIELDS.index(field)])
                          for field in ("hp", "armor", "mana", "max_mana", "hand_count", "deck_count",
                                        "secret_count", "attack", "attacks_remaining"))
        visible = board[side, :, MINION_FIELDS.index("present")] > 0
        continuous.append(float(visible.sum()))
        for field in ("attack", "hp", "can_attack", "spell_power"):
            continuous.append(float(board[side, visible, MINION_FIELDS.index(field)].sum(dtype=np.int64)))
    held = hand[:, CARD_FIELDS.index("present")] > 0
    continuous.extend([float(held.sum()),
                       float(hand[held, CARD_FIELDS.index("cost")].sum(dtype=np.int64))])
    values = np.asarray(continuous, dtype=np.float32)
    # Bounded monotone transform keeps extreme int32 observations safe.
    scaled = np.sign(values) * np.log1p(np.abs(values)) / 6
    phase = global_row[GLOBAL_FIELDS.index("phase")]
    phase_flags = np.asarray([float(phase == i) for i in (1, 2, 3, 4)], dtype=np.float32)
    return np.concatenate((np.ones(1, dtype=np.float32), scaled, phase_flags))


@dataclass(frozen=True)
class Decision:
    features: np.ndarray
    legal: np.ndarray
    probabilities: np.ndarray
    chosen_index: int
    reward: float


class MaskedLinearPolicy:
    def __init__(self, feature_count):
        if feature_count <= 0:
            raise ValueError("Positive feature count required")
        self.weights = np.zeros((ACTION_SPACE_SIZE, feature_count), dtype=np.float32)

    def probabilities(self, view):
        legal = np.flatnonzero(view["action_mask"])
        if not len(legal):
            raise ValueError("No legal action")
        x = features(view)
        logits = (self.weights[legal] @ x).astype(np.float64)
        logits -= logits.max()
        p = np.exp(logits)
        p /= p.sum()
        return x, legal, p

    def sample(self, view, rng):
        x, legal, p = self.probabilities(view)
        k = int(rng.choice(len(legal), p=p))
        return int(legal[k]), Decision(x, legal, p, k, 0.0)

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
    parser.add_argument("--opponent", choices=("random", "heuristic"), default="random")
    args = parser.parse_args()
    result = train_smoke(episodes=args.episodes, seed=args.seed,
                         classes=tuple(args.classes), max_steps=args.max_steps, opponent_policy=args.opponent)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
