"""Differentially replay the public runner and the two optional RL adapters.

The same seeded game and policy actions must expose identical observations,
action masks, rewards and boundary flags. No model training is required.
"""
import argparse
import json
import random

from src.cards.classic_presets import preset_decks
from src.cards.starter_decks import CLASSES
from src.core import GameConfig
from src.agent_api.player_environment import PlayerGameEnv
from src.ai_agent.policies import POLICIES


def _compare(view, expected):
    import numpy as np
    if set(view) != set(expected):
        raise AssertionError("Observation keys differ")
    for key in expected:
        if view[key].dtype != expected[key].dtype or not np.array_equal(view[key], expected[key]):
            raise AssertionError(f"Adapter mismatch: {key}")


def audit_aec(config, max_steps=500, policy="heuristic"):
    from src.agent_api.numpy_observation import as_arrays
    from src.rl.pettingzoo_env import env
    if type(config.seed) is not int:
        raise ValueError("Explicit seed required")
    runner = PlayerGameEnv(config, max_steps=max_steps)
    adapter = env(config=config, max_steps=max_steps)
    obs = runner.reset()
    adapter.reset(seed=config.seed)
    rng = [random.Random(config.seed * 2 + i) for i in (0, 1)]
    steps = 0
    result = None
    try:
        while not runner.done:
            actor = obs.player_id
            if adapter.agent_selection != f"player_{actor}":
                raise AssertionError("AEC selected the wrong player")
            view, reward, terminated, truncated, _ = adapter.last()
            if reward != 0.0 or terminated or truncated:
                raise AssertionError("Unexpected mid-game reward or terminal flag")
            for p in (0, 1):
                _compare(adapter.observe(f"player_{p}"), as_arrays(runner.encode_observation(p)))
            action = POLICIES[policy](obs, runner.get_legal_action_ids(actor), rng[actor])
            result = runner.step_id(actor, action)
            adapter.step(action)
            steps += 1
            if not result.done:
                obs = runner.observe(result.next_player_id)
        seen = set()
        while adapter.agents:
            actor = int(adapter.agent_selection[-1])
            view, reward, terminated, truncated, _ = adapter.last()
            _compare(view, as_arrays(runner.encode_observation(actor)))
            if (reward, terminated, truncated) != (result.rewards[actor], result.terminated, result.truncated):
                raise AssertionError("AEC terminal reward or boundary mismatch")
            if actor in seen:
                raise AssertionError("AEC repeated terminal agent")
            seen.add(actor)
            adapter.step(None)
        if seen != {0, 1}:
            raise AssertionError("AEC failed to deliver both terminal rewards")
        return {"adapter": "aec", "steps": steps, "terminated": result.terminated,
                "truncated": result.truncated, "rewards": result.rewards}
    finally:
        adapter.close()


def audit_gym(config, player_id=0, max_steps=500, max_engine_steps=1000,
              learner_policy="heuristic", opponent_policy="random"):
    import numpy as np
    from src.rl.gymnasium_env import HearthstoneGymEnv
    from src.agent_api.numpy_observation import as_arrays
    if type(config.seed) is not int:
        raise ValueError("Explicit seed required")
    runner = PlayerGameEnv(config, max_steps=max_engine_steps)
    adapter = HearthstoneGymEnv(config, player_id, max_steps, max_engine_steps,
                               opponent_policy=opponent_policy)
    obs = runner.reset()
    opponent_rng = np.random.default_rng(config.seed)
    learner_rng = random.Random(config.seed * 2 + player_id)
    engine_steps = learner_steps = 0
    result = None

    def advance_opponent(actor):
        nonlocal engine_steps, result
        count = 0
        while actor != player_id and not runner.done:
            action = int(POLICIES[opponent_policy](runner.observe(actor), runner.get_legal_action_ids(actor), opponent_rng))
            result = runner.step_id(actor, action)
            actor = result.next_player_id
            engine_steps += 1
            count += 1
        return count

    def compare_counters(info, opponent_actions):
        if (info["engine_actions"], info["learner_actions"], info["opponent_actions"]) != (
                engine_steps, learner_steps, opponent_actions):
            raise AssertionError("Gym environment action counts differ")

    try:
        view, info = adapter.reset(seed=config.seed)
        compare_counters(info, advance_opponent(obs.player_id))
        _compare(view, as_arrays(runner.encode_observation(player_id)))
        while True:
            action = POLICIES[learner_policy](runner.observe(player_id),
                                             runner.get_legal_action_ids(player_id), learner_rng)
            result = runner.step_id(player_id, action)
            engine_steps += 1
            learner_steps += 1
            count = advance_opponent(result.next_player_id)
            view, reward, terminated, truncated, info = adapter.step(action)
            expected_terminated = result.terminated
            expected_truncated = result.truncated or (not expected_terminated and learner_steps >= max_steps)
            expected_view = as_arrays(runner.encode_observation(player_id))
            if expected_terminated or expected_truncated:
                expected_view["action_mask"].fill(0)
            _compare(view, expected_view)
            if (reward, terminated, truncated) != (result.rewards[player_id], expected_terminated, expected_truncated):
                raise AssertionError("Gym reward/boundary flag mismatch")
            compare_counters(info, count)
            if not np.array_equal(view["action_mask"].astype(bool), adapter.action_masks()):
                raise AssertionError("Gym action_masks() disagrees with observation")
            if terminated or truncated:
                return {"adapter": "gym", "player_id": player_id, "steps": engine_steps,
                        "learner_steps": learner_steps, "terminated": terminated,
                        "truncated": truncated, "reward": reward}
    finally:
        adapter.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--pairs", type=int, default=9)
    args = parser.parse_args()
    if args.pairs <= 0:
        parser.error("pairs must be positive")
    rows = []
    classes = tuple(CLASSES)
    for i in range(args.pairs):
        pair = (classes[i % len(classes)], classes[(i + i // len(classes) + 1) % len(classes)])
        config = GameConfig(seed=args.seed + i, player_classes=pair, deck_lists=preset_decks(pair))
        rows.append(audit_aec(config))
        rows.extend(audit_gym(config, p) for p in (0, 1))
    # Deliberately end on engine and learner time limits, separately.
    cut = GameConfig(seed=args.seed, player_classes=("MAGE", "WARRIOR"))
    rows.extend([audit_aec(cut, 3), audit_gym(cut, 0, max_steps=1),
                 audit_gym(cut, 1, max_engine_steps=32)])
    print(json.dumps({"episodes": len(rows), "steps": sum(r["steps"] for r in rows),
                      "terminated": sum(r["terminated"] for r in rows),
                      "truncated": sum(r["truncated"] for r in rows),
                      "results": rows}, indent=2))


if __name__ == "__main__":
    main()
