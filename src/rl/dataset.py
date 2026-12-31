"""Optional, versioned NumPy offline-RL data interchange.

The archive holds player-relative decision transitions, not trusted CoreState
or opponent private zones. Both players' trajectories are still offline data:
never give the combined archive to a live competitor.
"""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np

from ..agent_api.action_codec import ACTION_SPACE_SIZE, ACTION_SPACE_VERSION
from ..agent_api.numpy_observation import as_arrays, FLAT_OBSERVATION_SIZE
from ..agent_api.observation_codec import OBSERVATION_VERSION, VOCABULARY_REVISION
from ..agent_api.replay import catalog_fingerprint
from .trajectory import collect_episode
from ..ai_agent.policies import POLICIES

DATASET_VERSION = 1
_ARRAY_DTYPES = {
    "observations": np.int32, "next_observations": np.int32,
    "action_masks": np.int8, "next_action_masks": np.int8,
    "actions": np.int32, "rewards": np.float32, "terminated": np.bool_,
    "truncated": np.bool_, "engine_steps": np.int32, "episode": np.int32,
    "player": np.int8, "step_index": np.int32,
}


@dataclass(frozen=True)
class OfflineDataset:
    metadata: dict
    arrays: dict[str, np.ndarray]


def _schema():
    return {"dataset_version": DATASET_VERSION, "observation_version": OBSERVATION_VERSION,
            "vocabulary_revision": VOCABULARY_REVISION, "action_space_version": ACTION_SPACE_VERSION,
            "catalog_fingerprint": catalog_fingerprint(),
            "observation_size": FLAT_OBSERVATION_SIZE, "action_size": ACTION_SPACE_SIZE}


def build_dataset(configs, *, policies=("heuristic", "random"), max_steps=500):
    """Collect named policies with explicit seeds, retaining the episode provenance."""
    configs = tuple(configs)
    if not configs or type(max_steps) is not int or max_steps <= 0:
        raise ValueError("Require at least one config and a positive max_steps")
    if len(policies) != 2 or any(p not in POLICIES for p in policies):
        raise ValueError("Require exactly two known policy names")
    rows = {k: [] for k in _ARRAY_DTYPES}
    provenance = []
    named = tuple(POLICIES[p] for p in policies)
    for index, config in enumerate(configs):
        if type(config.seed) is not int:
            raise ValueError("Every dataset episode requires an explicit integer seed")
        trajectories = collect_episode(config, policies=named, max_steps=max_steps)
        provenance.append({"seed": config.seed, "player_classes": list(config.player_classes),
                           "deck_lists": None if config.deck_lists is None else [list(deck) for deck in config.deck_lists],
                           "defer_mulligan": config.defer_mulligan})
        for seq in trajectories:
            for t in seq:
                before, after = as_arrays(t.observation), as_arrays(t.next_observation)
                values = {"observations": before["observation"], "next_observations": after["observation"],
                          "action_masks": before["action_mask"], "next_action_masks": after["action_mask"],
                          "actions": t.action_id, "rewards": t.reward, "terminated": t.terminated,
                          "truncated": t.truncated, "engine_steps": t.engine_steps, "episode": index,
                          "player": t.player_id, "step_index": t.step_index}
                for key, value in values.items():
                    rows[key].append(value)
    arrays = {key: np.asarray(values, dtype=_ARRAY_DTYPES[key]) for key, values in rows.items()}
    meta = {**_schema(), "episodes": provenance, "policies": list(policies), "max_steps": max_steps}
    result = OfflineDataset(meta, arrays)
    validate_dataset(result)
    return result


def validate_dataset(data: OfflineDataset):
    """Reject incompatible schema, corrupt mask, rewards or episode boundaries."""
    if any(data.metadata.get(k) != v for k, v in _schema().items()):
        raise ValueError("Offline dataset schema/catalog mismatch")
    a = data.arrays
    if not isinstance(a, dict) or set(a) != set(_ARRAY_DTYPES):
        raise ValueError("Offline dataset fields mismatch")
    if a["actions"].ndim != 1 or len(a["actions"]) == 0:
        raise ValueError("Offline dataset has no decisions")
    n = len(a["actions"])
    dimensions = {"observations": (n, FLAT_OBSERVATION_SIZE),
                  "next_observations": (n, FLAT_OBSERVATION_SIZE),
                  "action_masks": (n, ACTION_SPACE_SIZE), "next_action_masks": (n, ACTION_SPACE_SIZE)}
    for key, dtype in _ARRAY_DTYPES.items():
        if a[key].dtype != np.dtype(dtype) or a[key].shape != dimensions.get(key, (n,)):
            raise ValueError(f"Invalid offline dataset shape or dtype: {key}")
    for key in ("action_masks", "next_action_masks"):
        if not np.all((a[key] == 0) | (a[key] == 1)):
            raise ValueError("Action masks must be binary")
    if (np.any((a["actions"] < 0) | (a["actions"] >= ACTION_SPACE_SIZE))
            or not np.all(a["action_masks"][np.arange(n), a["actions"]])):
        raise ValueError("Offline dataset contains a masked-out action")
    done = a["terminated"] | a["truncated"]
    if (np.any(a["terminated"] & a["truncated"]) or np.any(a["next_action_masks"][done])
            or np.any(~a["next_action_masks"][~done].any(axis=1))):
        raise ValueError("Invalid episode boundary or next mask")
    if (not np.all(np.isin(a["rewards"], (-1.0, 0.0, 1.0)))
            or np.any(a["rewards"][~a["terminated"]] != 0)
            or np.any(a["engine_steps"] < 1) or np.any(a["step_index"] < 0)
            or not np.all(np.isin(a["player"], (0, 1)))):
        raise ValueError("Invalid transition reward or decision indexing")
    episodes = data.metadata.get("episodes")
    if not isinstance(episodes, list) or not episodes or set(a["episode"].tolist()) != set(range(len(episodes))):
        raise ValueError("Dataset episode provenance mismatch")
    # Group once rather than scanning the whole archive for each episode.
    # Keep original row order per episode/player so accidental reordering
    # remains detectable rather than silently being sorted away.
    ordered = np.argsort(a["episode"], kind="stable")
    _, starts, counts = np.unique(a["episode"][ordered], return_index=True, return_counts=True)
    for start, count in zip(starts, counts):
        rows = ordered[start:start+count]
        steps = a["step_index"][rows]
        if sorted(steps.tolist()) != list(range(len(rows))):
            raise ValueError("Global decision sequence is not contiguous")
        terminal_flags = []
        final_rewards = []
        for player in (0, 1):
            ids = rows[a["player"][rows] == player]
            if not len(ids):
                continue
            order = a["step_index"][ids]
            if np.any(np.diff(order) <= 0) or np.any(done[ids[:-1]]) or not done[ids[-1]]:
                raise ValueError("Player trajectory is not ordered or has an early boundary")
            if len(ids) > 1:
                if (not np.array_equal(order[:-1] + a["engine_steps"][ids[:-1]], order[1:])
                        or not np.array_equal(a["next_observations"][ids[:-1]], a["observations"][ids[1:]])
                        or not np.array_equal(a["next_action_masks"][ids[:-1]], a["action_masks"][ids[1:]])):
                    raise ValueError("Consecutive player transitions are disconnected")
            last = ids[-1]
            if order[-1] + a["engine_steps"][last] != len(rows):
                raise ValueError("Terminal transition does not span the episode boundary")
            terminal_flags.append(bool(a["terminated"][last]))
            final_rewards.append(float(a["rewards"][last]))
        if len(set(terminal_flags)) != 1 or (len(final_rewards) == 2 and sum(final_rewards) != 0):
            raise ValueError("Players disagree about termination or terminal rewards")


def save_dataset(path, data):
    """Write one compressed .npz archive without overwriting an existing file."""
    validate_dataset(data)
    path = Path(path)
    if path.suffix.lower() != ".npz":
        raise ValueError("Expected a .npz path")
    with path.open("xb") as stream:
        np.savez_compressed(stream, metadata=np.array(json.dumps(data.metadata, sort_keys=True)),
                            **data.arrays)


def load_dataset(path) -> OfflineDataset:
    with np.load(path, allow_pickle=False) as archive:
        if set(archive.files) != {"metadata", *_ARRAY_DTYPES}:
            raise ValueError("Offline dataset archive fields mismatch")
        data = OfflineDataset(json.loads(str(archive["metadata"].item())),
                              {key: archive[key] for key in _ARRAY_DTYPES})
    validate_dataset(data)
    return data
