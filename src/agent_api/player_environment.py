"""Turn-based player-facing environment built on the trusted GameCore API."""
from dataclasses import dataclass, replace

from ..core import CoreAction, CoreError, CoreEvent, GameConfig, GameCore
from .observation import ObservationBuilder, PlayerObservation, VisibleEvent
from .action_codec import ActionCodec, ACTION_SPACE_SIZE
from .observation_codec import ObservationCodec, EncodedObservation


class InvalidPlayerAction(ValueError):
    def __init__(self, error: CoreError):
        super().__init__(error.message)
        self.error = error


@dataclass(frozen=True)
class PlayerStep:
    # Observation and events belong to the player who executed this action.
    observation: PlayerObservation
    rewards: tuple[float, float]
    terminated: bool
    truncated: bool
    events: tuple[VisibleEvent, ...]
    next_player_id: int | None

    @property
    def done(self) -> bool:
        return self.terminated or self.truncated


class PlayerGameEnv:
    """Trusted match runner.

    Route only each player's observation/actions/events to that player.
    This local Python object is not a process-isolation security boundary:
    untrusted agents should not receive the environment or full CoreState.
    """
    def __init__(self, config: GameConfig | None = None, *, max_steps: int | None = None):
        if max_steps is not None and (type(max_steps) is not int or max_steps <= 0):
            raise ValueError("max_steps must be a positive integer or None")
        self._config = config or GameConfig()
        self._max_steps = max_steps
        self._core = GameCore()
        self._step_count = 0
        self._terminated = False
        self._truncated = False
        self._last_events: tuple[CoreEvent, ...] = ()
        self._observations: dict[int,PlayerObservation] = {}
        self._action_ids: dict[int,tuple[int,...]] = {}
        self._masks: dict[int,tuple[bool,...]] = {}
        self._encoded: dict[int,EncodedObservation] = {}

    @property
    def done(self) -> bool:
        return self._terminated or self._truncated

    def reset(self, seed: int | None = None) -> PlayerObservation:
        config = replace(self._config, seed=seed) if seed is not None else self._config
        state = self._core.reset(config)
        self._step_count = 0
        self._terminated = False
        self._truncated = False
        self._last_events = ()
        self._invalidate_views()
        return self.observe(state.current_player_id)

    def _invalidate_views(self):
        self._observations.clear()
        self._action_ids.clear()
        self._masks.clear()
        self._encoded.clear()

    def observe(self, player_id: int) -> PlayerObservation:
        if type(player_id) is not int or player_id not in (0,1):
            raise ValueError("player_id must be 0 or 1")
        if player_id not in self._observations:
            self._observations[player_id]=ObservationBuilder.build(self._core.get_state(),player_id)
        return self._observations[player_id]

    def get_legal_actions(self, player_id: int) -> tuple[CoreAction, ...]:
        self._core.get_state()  # Make reset requirement explicit.
        if type(player_id) is not int or player_id not in (0, 1):
            raise ValueError("player_id must be 0 or 1")
        return () if self.done else self._core.get_legal_actions(player_id)

    def get_legal_action_ids(self, player_id: int) -> tuple[int, ...]:
        obs=self.observe(player_id)
        if player_id not in self._action_ids:
            self._action_ids[player_id]=ActionCodec().legal_ids(self.get_legal_actions(player_id),obs)
        return self._action_ids[player_id]

    def get_action_mask(self, player_id: int) -> tuple[bool, ...]:
        ids=self.get_legal_action_ids(player_id)
        if player_id not in self._masks:
            mask=[False]*ACTION_SPACE_SIZE
            for action_id in ids:
                mask[action_id]=True
            self._masks[player_id]=tuple(mask)
        return self._masks[player_id]

    def encode_observation(self, player_id: int) -> EncodedObservation:
        obs=self.observe(player_id)
        if player_id not in self._encoded:
            self._encoded[player_id]=ObservationCodec().encode(obs,self.get_action_mask(player_id))
        return self._encoded[player_id]

    def step_id(self, player_id: int, action_id: int) -> PlayerStep:
        state = self._core.get_state()
        if self.done:
            raise RuntimeError("The episode is already done; call reset()")
        if type(player_id) is not int or player_id != state.current_player_id:
            raise InvalidPlayerAction(CoreError("NOT_CURRENT_PLAYER", "Not the acting player"))
        observation = self.observe(player_id)
        try:
            action = ActionCodec().decode(action_id, observation)
        except ValueError as error:
            raise InvalidPlayerAction(CoreError("INVALID_ACTION_ID", str(error))) from None
        # step() revalidates every decoded action through GameCore.
        return self.step(player_id, action)

    def last_events_for_player(self, player_id: int) -> tuple[VisibleEvent, ...]:
        self._core.get_state()
        return ObservationBuilder.events_for_player(self._last_events, player_id)

    def step(self, player_id: int, action: CoreAction) -> PlayerStep:
        state = self._core.get_state()
        if self.done:
            raise RuntimeError("The episode is already done; call reset()")
        if type(player_id) is not int or player_id != state.current_player_id:
            raise InvalidPlayerAction(CoreError("NOT_CURRENT_PLAYER", "Not the acting player"))
        result = self._core.apply_action(action)
        if not result.accepted:
            raise InvalidPlayerAction(result.error or CoreError("INVALID_ACTION", "Invalid action"))
        self._invalidate_views()
        self._step_count += 1
        self._last_events = result.events
        self._terminated = result.state.game_over
        self._truncated = (
            not self._terminated and self._max_steps is not None
            and self._step_count >= self._max_steps
        )
        rewards = (0.0, 0.0)
        if self._terminated and result.state.winner_id is not None:
            rewards = (1.0, -1.0) if result.state.winner_id == 0 else (-1.0, 1.0)
        return PlayerStep(
            self.observe(player_id), rewards,
            self._terminated, self._truncated, self.last_events_for_player(player_id),
            None if self.done else result.state.current_player_id,
        )
