"""Single learner versus a replaceable masked opponent using Gymnasium.

Use a masked policy; invalid action IDs raise rather than silently advancing.
"""
from numbers import Integral
import gymnasium as gym
from gymnasium import spaces
import numpy as np

from ..core import GameConfig
from ..agent_api.action_codec import ACTION_SPACE_SIZE,ACTION_SPACE_VERSION
from ..agent_api.observation_codec import VOCABULARY_REVISION,OBSERVATION_VERSION
from ..agent_api.numpy_observation import as_arrays
from .spaces import observation_space
from ..agent_api.player_environment import PlayerGameEnv
from ..ai_agent.policies import POLICIES


def random_opponent(observation,rng):
    legal=np.flatnonzero(observation["action_mask"])
    if not len(legal):
        raise RuntimeError("Opponent has no legal action")
    return int(rng.choice(legal))


class HearthstoneGymEnv(gym.Env):
    metadata={"render_modes":["ansi"]}

    def __init__(self,config=None,player_id=0,max_steps=500,max_engine_steps=2000,
                 opponent_policy=None,render_mode=None,*,public_opponent_policy=None):
        super().__init__()
        if type(player_id) is not int or player_id not in (0,1):
            raise ValueError("player_id must be 0 or 1")
        if type(max_steps) is not int or max_steps<=0:
            raise ValueError("max_steps must be positive")
        if type(max_engine_steps) is not int or max_engine_steps<32:
            raise ValueError("max_engine_steps must be at least 32 for opening actions")
        if render_mode not in (None,"ansi"):
            raise ValueError("Only ansi rendering is supported")
        self.config=config or GameConfig()
        self.player_id,self.max_steps=player_id,max_steps
        self.render_mode=render_mode
        self._runner=PlayerGameEnv(self.config,max_steps=max_engine_steps)
        if isinstance(opponent_policy,str) and opponent_policy not in POLICIES:
            raise ValueError("Unknown named opponent policy")
        if public_opponent_policy is not None:
            if opponent_policy is not None or not callable(public_opponent_policy):
                raise ValueError("Specify either opponent_policy or one callable public_opponent_policy")
            self._public_opponent=public_opponent_policy
        else:
            self._public_opponent=POLICIES.get(opponent_policy) if isinstance(opponent_policy,str) else None
        self._opponent=opponent_policy or random_opponent
        self.observation_space=observation_space()
        self.action_space=spaces.Discrete(ACTION_SPACE_SIZE)
        self._ready=False
        self._done=False

    def _view(self):
        view=as_arrays(self._runner.encode_observation(self.player_id))
        if self._done:
            view["action_mask"].fill(0)
        return view

    def action_masks(self):
        return self._view()["action_mask"].astype(bool)

    def _info(self,opponent_actions):
        return {"observation_version":OBSERVATION_VERSION,"vocabulary_revision":VOCABULARY_REVISION,"action_space_version":ACTION_SPACE_VERSION,
                "player_id":self.player_id,"engine_actions":self._engine_actions,
                "learner_actions":self._learner_actions,"opponent_actions":opponent_actions}

    def _advance_opponent(self,acting,last=None):
        n=0
        while acting!=self.player_id and (last is None or not last.done):
            if self._public_opponent is not None:
                action=self._public_opponent(self._runner.observe(acting),self._runner.get_legal_action_ids(acting),self.np_random)
            else:
                observed=as_arrays(self._runner.encode_observation(acting))
                action=self._opponent(observed,self.np_random)
            if isinstance(action,(bool,np.bool_)) or not isinstance(action,Integral):
                raise ValueError("Opponent must return a discrete action ID")
            last=self._runner.step_id(acting,int(action))
            self._engine_actions+=1
            n+=1
            acting=last.next_player_id
        return last,n

    def reset(self,*,seed=None,options=None):
        if not self._ready and seed is None:
            seed=self.config.seed
        super().reset(seed=seed)
        if seed is not None:
            self.action_space.seed(seed)
        game_seed=seed if seed is not None else int(self.np_random.integers(0,2**31))
        self._engine_actions=self._learner_actions=0
        self._done=False
        self._ready=True
        obs=self._runner.reset(seed=game_seed)
        last,n=self._advance_opponent(obs.player_id)
        if last is not None and last.done:
            self._done=True
            raise RuntimeError("Opponent ended the episode before the learner's first decision")
        return self._view(),self._info(n)

    def step(self,action):
        if not self._ready or self._done:
            raise RuntimeError("Call reset() before stepping a new episode")
        if isinstance(action,(bool,np.bool_)) or not isinstance(action,Integral):
            raise ValueError("Expected a discrete action ID")
        last=self._runner.step_id(self.player_id,int(action))
        self._learner_actions+=1
        self._engine_actions+=1
        last,n=self._advance_opponent(last.next_player_id,last)
        terminated=last.terminated
        truncated=last.truncated or (not terminated and self._learner_actions>=self.max_steps)
        self._done=terminated or truncated
        return self._view(),float(last.rewards[self.player_id]),terminated,truncated,self._info(n)

    def render(self):
        if self.render_mode is None or not self._ready:
            return None
        obs=self._runner.observe(self.player_id)
        return f"Turn {obs.turn_number} | Player {self.player_id} | HP {obs.self_player.hero.hp}:{obs.opponent.hero.hp}"

    def close(self):
        pass
