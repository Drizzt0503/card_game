"""One-game facade. State is private and public values are detached."""
from ..actions.action import Action
from ..domain.game_state import GameState
from ..engine.game_engine import GameEngine, InvalidAction
from ..engine.legal_actions import LegalActionGenerator
from ..session.game_session import new_game
from .models import ActionResult, ActionValidation, CoreError, CoreState, GameConfig
from .snapshot import event_snapshot, state_snapshot


class GameCore:
    """Trusted full-information API; player views are separate adapters."""
    def __init__(self) -> None:
        self._state: GameState | None = None
        self._engine: GameEngine | None = None
        self._snapshot: CoreState | None = None
        self._legal_cache: dict[int, tuple[Action, ...]] = {}

    def reset(self, config: GameConfig | None = None) -> CoreState:
        config = config or GameConfig()
        self._state, self._engine = new_game(
            seed=config.seed, player_classes=config.player_classes,
            deck_lists=config.deck_lists, defer_mulligan=config.defer_mulligan,
        )
        self._invalidate_cache()
        return self.get_state()

    def _invalidate_cache(self) -> None:
        self._snapshot = None
        self._legal_cache.clear()

    def _require_game(self) -> tuple[GameState, GameEngine]:
        if self._state is None or self._engine is None:
            raise RuntimeError("Call reset() before using GameCore")
        return self._state, self._engine

    def get_state(self) -> CoreState:
        state, _ = self._require_game()
        if self._snapshot is None:
            self._snapshot = state_snapshot(state)
        return self._snapshot

    def get_legal_actions(self, player_id: int) -> tuple[Action, ...]:
        state, engine = self._require_game()
        if type(player_id) is not int or player_id not in (0,1):
            raise ValueError("player_id must be 0 or 1")
        if player_id not in self._legal_cache:
            self._legal_cache[player_id]=tuple(LegalActionGenerator(engine.validate_action).get_legal_actions(state, player_id))
        return self._legal_cache[player_id]

    def validate_action(self, action: Action) -> ActionValidation:
        state, engine = self._require_game()
        result = engine.validate_action(state, action)
        if result.is_legal:
            return ActionValidation(True)
        return ActionValidation(False, CoreError(result.error_code or "INVALID_ACTION", result.error or ""))

    def apply_action(self, action: Action) -> ActionResult:
        state, engine = self._require_game()
        try:
            result = engine.apply_action_with_events(state, action)
        except InvalidAction as error:
            return ActionResult(False, self.get_state(), (), CoreError(error.code, str(error)))
        self._invalidate_cache()
        return ActionResult(True, self.get_state(), tuple(event_snapshot(event) for event in result.events))

    def is_terminal(self) -> bool:
        state, _ = self._require_game()
        return state.game_over

    def get_winner(self) -> int | None:
        state, _ = self._require_game()
        return state.winner_id
