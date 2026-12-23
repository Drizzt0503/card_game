"""RL integration layer for the card game.

The first version intentionally exposes the complete domain ``GameState``.
Observation encoding and a fixed action space can be added here later without
changing the game engine.
"""

from .environment import CardGameEnv, EnvStep

__all__ = ["CardGameEnv", "EnvStep"]

from .player_environment import PlayerGameEnv, PlayerStep, InvalidPlayerAction

__all__ += ["PlayerGameEnv", "PlayerStep", "InvalidPlayerAction"]

from .action_codec import ActionCodec, ACTION_SPACE_SIZE, ACTION_SPACE_VERSION

__all__ += ["ActionCodec", "ACTION_SPACE_SIZE", "ACTION_SPACE_VERSION"]

from .observation_codec import ObservationCodec, EncodedObservation, OBSERVATION_VERSION, SHAPES

__all__ += ["ObservationCodec", "EncodedObservation", "OBSERVATION_VERSION", "SHAPES"]
