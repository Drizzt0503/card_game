"""Normal attacks, with both blows resolved before death processing."""

from ..domain.game_state import GameState
from ..events.event import Event
from ..targeting.target import TargetKind, TargetRef
from .effect import DamageEffect, Effect


def _character(state: GameState, ref: TargetRef):
    player = state.player(ref.player_id)
    if ref.kind == TargetKind.HERO:
        return player.hero
    return next((minion for minion in player.board if minion.instance_id == ref.entity_id), None)


class CombatDamageEffect(Effect):
    def __init__(self, attacker: TargetRef, defender: TargetRef):
        self.attacker = attacker
        self.defender = defender

    def apply(self, state: GameState) -> list[Event]:
        attacker = _character(state, self.attacker)
        defender = _character(state, self.defender)
        if attacker is None or defender is None or not attacker.alive or not defender.alive:
            return []

        # Capture both attack values before either blow; damage-source
        # abilities resolve in DamageEffect, including the dying defender.
        blows = [(self.attacker, self.defender, attacker.attack)]
        if self.defender.kind == TargetKind.MINION:
            blows.append((self.defender, self.attacker, defender.attack))
        elif self.defender.player_id == state.current_player_id and self.attacker.kind == TargetKind.MINION:
            blows.append((self.defender, self.attacker, defender.attack))

        events = []
        for source, target, amount in blows:
            events.extend(DamageEffect(
                target.player_id, amount, target_kind=target.kind.value,
                target_id=target.entity_id, source_player_id=source.player_id,
                source_id=source.entity_id,
            ).apply(state))
        return events
