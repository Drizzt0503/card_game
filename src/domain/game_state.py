from dataclasses import dataclass, field
from typing import Any

from .player_state import PlayerState
from .choice import PendingChoice


@dataclass
class GameState:
    players: list[PlayerState]
    current_player_id: int = 0
    turn_number: int = 1
    phase: str = "ACTION"
    winner_id: int | None = None
    triggers: list[Any] = None
    opening_first_player_id: int | None = None
    pending_choice: PendingChoice | None = None
    _entity_highwater: int = field(default=10000, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.triggers is None:
            self.triggers = []
        self._entity_highwater = max(self._entity_highwater, self._max_live_entity_id())

    def _max_live_entity_id(self) -> int:
        return max(
            (entity.instance_id for player in self.players
             for zone in (player.deck.cards, player.hand.cards, player.board)
             for entity in zone),
            default=0,
        )

    def note_entity_id(self, entity_id: int) -> None:
        self._entity_highwater = max(self._entity_highwater, entity_id)

    def allocate_entity_id(self) -> int:
        """Allocate a fresh per-match ID during execution, never validation."""
        self._entity_highwater = max(self._entity_highwater, self._max_live_entity_id()) + 1
        return self._entity_highwater

    def player(self, player_id: int) -> PlayerState:
        return self.players[player_id]

    @property
    def current_player(self) -> PlayerState:
        return self.player(self.current_player_id)

    @property
    def opponent(self) -> PlayerState:
        return self.player(1 - self.current_player_id)

    @property
    def game_over(self) -> bool:
        return self.phase == "GAME_OVER" or self.winner_id is not None
