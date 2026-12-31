"""Lightweight masked policy inference; no training environment or update logic.

The linear model is the existing smoke-test architecture, not a pretrained
competitive player. Trained weights must be supplied by a trainer.
"""
from dataclasses import dataclass
import numpy as np

from ...agent_api.action_codec import ACTION_SPACE_SIZE
from ...agent_api.numpy_observation import FLAT_OFFSETS, as_arrays
from ...agent_api.observation_codec import (
    CARD_FIELDS, GLOBAL_FIELDS, MINION_FIELDS, PLAYER_FIELDS, SHAPES, ObservationCodec,
)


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


    @classmethod
    def from_weights(cls, weights):
        """Construct an inference policy from a trained feature-v1 weight matrix."""
        matrix = np.asarray(weights, dtype=np.float32)
        # features(): bias, turn, 2 x (9 player + 5 board), 2 hand, 4 phase.
        feature_count = 36
        if matrix.shape != (ACTION_SPACE_SIZE, feature_count) or not np.isfinite(matrix).all():
            raise ValueError("Incompatible feature-v1 policy weights")
        policy = cls(feature_count)
        policy.weights[:] = matrix
        return policy

    def __call__(self, observation, legal_ids, rng):
        """Standard public-policy interface, usable in CLI/headless/API runners."""
        mask = [False] * ACTION_SPACE_SIZE
        for action_id in legal_ids:
            if not 0 <= action_id < ACTION_SPACE_SIZE:
                raise ValueError("Invalid legal action ID")
            mask[action_id] = True
        view = as_arrays(ObservationCodec().encode(observation, mask))
        _, legal, probabilities = self.probabilities(view)
        # random.Random and NumPy Generator both provide a uniform random().
        k = min(int(np.searchsorted(np.cumsum(probabilities), rng.random(), side="right")),
                len(legal) - 1)
        return int(legal[k])
