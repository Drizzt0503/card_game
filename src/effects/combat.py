"""Normal attacks, with both blows resolved before death processing."""

from ..domain.game_state import GameState
from ..events.event import Event
from ..targeting.target import TargetKind, TargetRef
from .effect import DamageEffect, Effect, FreezeEffect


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

        # Capture attack stats and intrinsic triggers before either blow.
        blows = [(self.attacker, self.defender, attacker.attack,
                  getattr(attacker, "attack_trigger_ids", ()))]
        if self.defender.kind == TargetKind.MINION:
            blows.append((self.defender, self.attacker, defender.attack,
                          defender.attack_trigger_ids))
        elif self.defender.player_id == state.current_player_id and self.attacker.kind == TargetKind.MINION:
            # A Misdirected minion can hit its own active, armed hero.
            # The hero retaliates but does not expend a weapon charge.
            blows.append((self.defender, self.attacker, defender.attack, ()))

        events = []
        freeze_targets = []
        for source, target, amount, triggers in blows:
            damage_events = DamageEffect(
                target.player_id, amount, target_kind=target.kind.value,
                target_id=target.entity_id, source_player_id=source.player_id,
                source_id=source.entity_id,
            ).apply(state)
            events.extend(damage_events)
            if "freeze_attack_target" in triggers and any(
                event.event_type == "damage_dealt" for event in damage_events
            ):
                freeze_targets.append(target)

        # A Water Elemental that dies in combat still dealt its counterblow.
        # Shield-prevented damage doesn't freeze, and dead targets aren't frozen.
        for target in freeze_targets:
            events.extend(FreezeEffect(target.player_id, target.entity_id, target.kind.value).apply(state))
        return events
