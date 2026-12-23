"""Turn-boundary reactions in original summon order."""
from ..domain.game_state import GameState
from ..effects.effect import (BuffEffect, DrawEffect, Effect, HealAllFriendlyMinionsEffect,
                              RandomOtherFriendlyHealthBuffEffect, SummonTokenEffect)
from ..events.event import Event


class LivingSourceEffect(Effect):
    def __init__(self, player_id, source_id, effect):
        self.player_id = player_id
        self.source_id = source_id
        self.effect = effect

    def apply(self, state):
        if not any(m.alive and m.instance_id == self.source_id for m in state.player(self.player_id).board):
            return []
        return self.effect.apply(state)


def end_turn_reactions(state: GameState, event: Event, rng) -> list[Effect]:
    if event.event_type != "turn_ended":
        return []
    sources = sorted(((p.player_id, m) for p in state.players for m in p.board if m.alive),
                     key=lambda pair: pair[1].summon_order)
    effects = []
    for owner, minion in sources:
        triggers = minion.trigger_ids
        def add(effect):
            effects.append(LivingSourceEffect(owner, minion.instance_id, effect))
        if "every_end_turn_buff_self" in triggers:
            add(BuffEffect(owner, "minion", minion.instance_id, attack=1, health=1))
        if owner != event.source_player_id:
            continue
        if "end_turn_buff_random_other_health" in triggers:
            add(RandomOtherFriendlyHealthBuffEffect(owner, minion.instance_id, 1, rng))
        if "end_turn_buff_random_other_attack" in triggers:
            add(RandomOtherFriendlyHealthBuffEffect(owner, minion.instance_id, 1, rng, attack=True))
        if "end_turn_heal_friendly_minions" in triggers:
            add(HealAllFriendlyMinionsEffect(owner, 1, source_id=minion.instance_id))
        if "end_turn_draw" in triggers:
            add(DrawEffect(owner))
        if "end_turn_summon_gnoll" in triggers:
            add(SummonTokenEffect(owner, "gnoll"))
    return effects
