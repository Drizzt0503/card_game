"""Optional PettingZoo AEC adapter for two-agent sequential self-play.

Install requirements-rl.txt separately; the core remains dependency-free.
"""
from dataclasses import fields
from math import prod
from numbers import Integral
import numpy as np
from gymnasium import spaces
from pettingzoo import AECEnv

from ..core import GameConfig
from .action_codec import ACTION_SPACE_SIZE,ACTION_SPACE_VERSION
from .observation_codec import EncodedObservation,OBSERVATION_VERSION,SHAPES
from .player_environment import PlayerGameEnv


FLAT_FIELDS=tuple(f.name for f in fields(EncodedObservation) if f.name!="action_mask")
FLAT_OBSERVATION_SIZE=sum(prod(SHAPES[name]) for name in FLAT_FIELDS)
FLAT_OFFSETS={}
_offset=0
for _name in FLAT_FIELDS:
    _size=prod(SHAPES[_name])
    FLAT_OFFSETS[_name]=(_offset,_offset+_size)
    _offset+=_size


def as_arrays(encoded):
    """Flatten numeric features in documented schema order, keeping the mask."""
    vector=np.concatenate([np.asarray(getattr(encoded,name),dtype=np.int32).reshape(-1) for name in FLAT_FIELDS])
    return {"observation":vector,"action_mask":np.asarray(encoded.action_mask,dtype=np.int8)}


class HearthstoneAECEnv(AECEnv):
    metadata={"name":"classic_card_game_v1","render_modes":["ansi"],"is_parallelizable":False}

    def __init__(self,config=None,max_steps=500,render_mode=None):
        super().__init__()
        if render_mode not in (None,"ansi"):
            raise ValueError("Only ansi rendering is supported")
        self.render_mode=render_mode
        self._runner=PlayerGameEnv(config or GameConfig(),max_steps=max_steps)
        self.possible_agents=["player_0","player_1"]
        self._ids={name:i for i,name in enumerate(self.possible_agents)}
        self._action_spaces={name:spaces.Discrete(ACTION_SPACE_SIZE) for name in self.possible_agents}
        info=np.iinfo(np.int32)
        self._observation_spaces={name:spaces.Dict({
            "observation":spaces.Box(low=info.min,high=info.max,shape=(FLAT_OBSERVATION_SIZE,),dtype=np.int32),
            "action_mask":spaces.Box(low=0,high=1,shape=(ACTION_SPACE_SIZE,),dtype=np.int8),
        }) for name in self.possible_agents}
        self.agents=[]

    def action_space(self,agent):
        return self._action_spaces[agent]

    def observation_space(self,agent):
        return self._observation_spaces[agent]

    def reset(self,seed=None,options=None):
        obs=self._runner.reset(seed=seed)
        self.agents=self.possible_agents[:]
        self.agent_selection=self.possible_agents[obs.player_id]
        self.rewards={a:0.0 for a in self.agents}
        self._cumulative_rewards={a:0.0 for a in self.agents}
        self.terminations={a:False for a in self.agents}
        self.truncations={a:False for a in self.agents}
        self.infos={a:{"observation_version":OBSERVATION_VERSION,"action_space_version":ACTION_SPACE_VERSION} for a in self.agents}
        if seed is not None:
            for i,name in enumerate(self.possible_agents):
                self._action_spaces[name].seed(seed+i)

    def observe(self,agent):
        return as_arrays(self._runner.encode_observation(self._ids[agent]))

    def step(self,action):
        agent=self.agent_selection
        if self.terminations[agent] or self.truncations[agent]:
            self._was_dead_step(action)
            return
        if isinstance(action,(bool,np.bool_)) or not isinstance(action,Integral):
            raise ValueError("Expected a discrete action ID")
        # The runner validates before mutating state. Keep AEC reward counters
        # untouched if an invalid action is rejected.
        result=self._runner.step_id(self._ids[agent],int(action))
        self._cumulative_rewards[agent]=0.0
        self.rewards={a:result.rewards[self._ids[a]] for a in self.agents}
        self.terminations={a:result.terminated for a in self.agents}
        self.truncations={a:result.truncated for a in self.agents}
        if not result.done:
            # Hearthstone allows many actions by the same agent per turn.
            self.agent_selection=self.possible_agents[result.next_player_id]
        self._accumulate_rewards()
        if result.done:
            self._deads_step_first()

    def render(self):
        if self.render_mode is None or not self.agents:
            return None
        obs=self._runner.observe(self._ids[self.agent_selection])
        return f"Turn {obs.turn_number} | {self.agent_selection} | HP {obs.self_player.hero.hp}:{obs.opponent.hero.hp}"

    def close(self):
        pass


def env(**kwargs):
    return HearthstoneAECEnv(**kwargs)
