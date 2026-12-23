"""Silence removes a minion's own text and enchantments, not external auras."""
from ..domain.game_state import GameState
from ..events.event import Event
from .effect import Effect
from .control import temporary_owner, return_control


class SilenceEffect(Effect):
    def __init__(self, player_id: int, minion_id: int):
        self.player_id = player_id
        self.minion_id = minion_id

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.player_id).board
                       if m.instance_id == self.minion_id and m.alive), None)
        if minion is None:
            return []
        original_owner = temporary_owner(minion)
        old_max = minion.max_hp
        minion._base_attack = minion._printed_attack
        minion._base_max_hp = minion._printed_max_hp
        minion.buff_attack = minion.buff_health = minion.temporary_attack = 0
        minion.spell_power = 0
        minion.aura_ids = minion.trigger_ids = minion.attack_trigger_ids = ()
        minion.statuses.clear()
        minion.statuses.add("silenced")
        minion.corrupted_by.clear()
        minion.attack = minion._base_attack + minion.aura_attack
        minion.max_hp = minion._base_max_hp + minion.aura_health
        if minion.max_hp > old_max:
            minion.hp += minion.max_hp - old_max
        else:
            minion.hp = min(minion.hp, minion.max_hp)
        # Do not grant a new attack or remove summoning sickness. However,
        # silencing Freeze on an otherwise ready minion enables its unused attack.
        if minion.entered_turn == state.turn_number:
            minion.summoning_sick = True
        minion.attacks_remaining = max(0, minion.attack_limit - minion.attacks_made)
        minion.can_attack = ((not minion.summoning_sick or minion.charge_from_aura)
                             and minion.attacks_remaining > 0)
        events = [Event("minion_silenced", target_player_id=self.player_id, target_id=self.minion_id)]
        if original_owner is not None and minion.alive:
            events.extend(return_control(state,minion,self.player_id,original_owner))
        return events


class SilenceAllEnemyMinionsEffect(Effect):
    def __init__(self, source_player_id: int):
        self.source_player_id = source_player_id

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        events = []
        for minion in list(enemy.board):
            events.extend(SilenceEffect(enemy.player_id, minion.instance_id).apply(state))
        return events
