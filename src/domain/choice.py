"""A pending private card selection owned by the currently acting player."""
from dataclasses import dataclass

from .card import CardInstance


@dataclass(frozen=True)
class PendingChoice:
    player_id: int
    kind: str
    options: tuple[CardInstance, ...]
