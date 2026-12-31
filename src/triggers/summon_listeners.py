"""Summon event listeners that exclude the just-summoned source."""
from ..domain.game_state import GameState
from ..effects.composite import LivingSourceEffect
from ..effects.effect import BuffEffect, Effect
from ..effects.random_target import RandomEnemyDamageEffect
from ..events.event import Event


def summon_reactions(state: GameState, event: Event, rng, include_late=True) -> list[Effect]:
    if event.event_type != "minion_summoned" or event.data.get("minion") is None:
        return []
    summoned = event.data["minion"]
    sources = sorted(((p.player_id, m) for p in state.players for m in p.board
                     if m.alive and m.instance_id != event.source_id),
                     key=lambda pair: pair[1].summon_order)
    effects = []
    for owner, minion in sources:
        if summoned.tribe == "MURLOC" and "gain_attack_on_other_murloc_summon" in minion.trigger_ids:
            effects.append(BuffEffect(owner, "minion", minion.instance_id, attack=1))
    if include_late:
        effects.extend(after_summon_reactions(state,event,rng))
    return effects


def after_summon_reactions(state: GameState, event: Event, rng) -> list[Effect]:
    if event.event_type != "minion_summoned":
        return []
    owner=event.source_player_id
    sources=sorted((m for m in state.player(owner).board
                    if m.alive and m.instance_id!=event.source_id and "damage_random_enemy_on_other_friendly_summon" in m.trigger_ids),
                   key=lambda m:m.summon_order)
    return [LivingSourceEffect(owner,m.instance_id,RandomEnemyDamageEffect(owner,m.instance_id,1,rng)) for m in sources]
