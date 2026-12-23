from dataclasses import dataclass

from ..targeting.target import TargetRef


class Action:
    """Marker base class for future agents and the CLI."""


@dataclass(frozen=True)
class PlayCardAction(Action):
    hand_index: int
    target: TargetRef | None = None
    # None denotes the rightmost slot, preserving old callers.
    position: int | None = None
    choice_index: int | None = None


@dataclass(frozen=True)
class AttackAction(Action):
    attacker_index: int
    target: str  # "hero" or "minion:<index>"


@dataclass(frozen=True)
class MulliganAction(Action):
    """Replace zero-based opening-hand indices."""
    hand_indices: tuple[int, ...] = ()


@dataclass(frozen=True)
class EndTurnAction(Action):
    pass


@dataclass(frozen=True)
class ChoiceAction(Action):
    option_index: int
