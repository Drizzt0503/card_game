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
    pending_spell_resolution: int | None = None
    _entity_highwater: int = field(default=10000, init=False, repr=False)
    _summon_highwater: int = field(default=0, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.triggers is None:
            self.triggers = []
        self._entity_highwater = max(self._entity_highwater, self._max_live_entity_id())

    def _max_live_entity_id(self) -> int:
        return max(
            (entity.instance_id for player in self.players
             for zone in (player.deck.cards, player.hand.cards, player.board, player.secrets, player.pending_spell_returns)
             for entity in zone),
            default=0,
        )

    def note_entity_id(self, entity_id: int) -> None:
        self._entity_highwater = max(self._entity_highwater, entity_id)

    def allocate_entity_id(self) -> int:
        """Allocate a fresh per-match ID during execution, never validation."""
        self._entity_highwater = max(self._entity_highwater, self._max_live_entity_id()) + 1
        return self._entity_highwater

    def allocate_summon_order(self) -> int:
        self._summon_highwater = max(self._summon_highwater, max(
            (m.summon_order for player in self.players for m in player.board), default=0)) + 1
        return self._summon_highwater

    def player(self, player_id: int) -> PlayerState:
        return self.players[player_id]

    @property
    def current_player(self) -> PlayerState:
        return self.player(self.current_player_id)

    @property
    def opponent(self) -> PlayerState:
        return self.player(1 - self.current_player_id)

    @property
    def turn_time_limit_seconds(self) -> int | None:
        if any(m.alive and "turn_limit_15_seconds" in m.aura_ids for p in self.players for m in p.board):
            return 15
        return None

    @property
    def game_over(self) -> bool:
        return self.phase == "GAME_OVER" or self.winner_id is not None
