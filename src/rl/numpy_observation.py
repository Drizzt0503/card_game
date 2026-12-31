"""Compatibility exports for the shared NumPy layout.

Importing numeric helpers does not require Gymnasium; only constructing a
training observation space does.
"""
from ..agent_api.numpy_observation import *  # noqa: F401,F403


def observation_space():
    from .spaces import observation_space as create
    return create()
