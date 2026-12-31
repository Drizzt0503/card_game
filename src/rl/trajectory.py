"""Collect player-relative decision transitions for offline RL or self-play.

Each transition ends at the same player's next decision, or the episode
boundary if that player will not act again. Opponent hidden state is never
included in the observation. No training framework is required.
"""
from dataclasses import dataclass
import random

from ..core import GameConfig
from ..agent_api.observation_codec import EncodedObservation
from ..agent_api.player_environment import PlayerGameEnv
from ..ai_agent.policies import random_policy


@dataclass(frozen=True)
class Transition:
    player_id: int
    step_index: int
    observation: EncodedObservation
    action_id: int
    reward: float
    next_observation: EncodedObservation
    terminated: bool
    truncated: bool
    engine_steps: int


def collect_episode(config: GameConfig, policies=(random_policy, random_policy), *,
                    max_steps=500) -> tuple[tuple[Transition, ...], tuple[Transition, ...]]:
    """Return one ordered transition sequence for each player.

    A player's outstanding transition receives their terminal reward even
    when the opponent made the last move. A truncated episode has zero mask
    at the boundary and must not be mislabelled as an in-game loss.
    """
    if type(config.seed) is not int:
        raise ValueError("Collection requires an explicit integer seed")
    if len(policies) != 2:
        raise ValueError("Exactly two policies are required")
    runner = PlayerGameEnv(config, max_steps=max_steps)
    rng = [random.Random(config.seed * 2 + i) for i in (0, 1)]
    collected = [[], []]
    pending = [None, None]
    obs = runner.reset()
    index = 0

    def finish(player, reward, terminated, truncated):
        earlier_index, earlier_view, action = pending[player]
        collected[player].append(Transition(
            player, earlier_index, earlier_view, action, reward,
            runner.encode_observation(player), terminated, truncated, index - earlier_index,
        ))
        pending[player] = None

    while True:
        player = obs.player_id
        if pending[player] is not None:
            finish(player, 0.0, False, False)
        ids = runner.get_legal_action_ids(player)
        action = policies[player](obs, ids, rng[player])
        if action not in ids:
            raise ValueError("Policy returned an illegal action")
        pending[player] = (index, runner.encode_observation(player), action)
        result = runner.step_id(player, action)
        index += 1
        if result.done:
            for p in (0, 1):
                if pending[p] is not None:
                    finish(p, result.rewards[p], result.terminated, result.truncated)
            break
        obs = runner.observe(result.next_player_id)
    return tuple(collected[0]), tuple(collected[1])
