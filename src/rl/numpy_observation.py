"""Training observation space plus compatibility exports for the shared layout."""
import numpy as np
from gymnasium import spaces
from ..agent_api.numpy_observation import *  # noqa: F401,F403
from ..agent_api.action_codec import ACTION_SPACE_SIZE


def observation_space():
    info=np.iinfo(np.int32)
    return spaces.Dict({
        "observation":spaces.Box(low=info.min,high=info.max,shape=(FLAT_OBSERVATION_SIZE,),dtype=np.int32),
        "action_mask":spaces.Box(low=0,high=1,shape=(ACTION_SPACE_SIZE,),dtype=np.int8),
    })
