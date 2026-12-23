"""Pre-resolution card-play listeners; never infer casts from summoned tokens."""
from ..domain.game_state import GameState
from ..effects.composite import LivingSourceEffect
from ..effects.effect import BuffEffect, DamageAllMinionsEffect, DrawEffect, Effect, GenerateCardEffect, SummonTokenEffect
from ..events.event import Event


def play_reactions(state: GameState, event: Event) -> list[Effect]:
    if event.event_type not in {"card_played", "secret_played"}:
        return []
    from ..cards.card_registry import CARD_REGISTRY
    from ..cards.tokens import TOKEN_DEFINITIONS
    effects = []
    # The 2014 rules predate the Oct 2017 change enabling cast-trigger effects
    # for countered spells. Paid card-play triggers remain distinct.
    countered = event.data.get("countered", False)
    is_spell = event.data.get("card_type") == "SPELL" and not countered
    is_secret = event.event_type == "secret_played" and not countered
    has_overload = event.data.get("overload", 0) > 0
    for player in state.players:
        for minion in player.board:
            if not minion.alive:
                continue
            own_play = player.player_id == event.source_player_id
            triggers = minion.trigger_ids
            target = (player.player_id, "minion", minion.instance_id)
            if is_secret and "buff_on_any_secret_play" in triggers:
                effects.append(BuffEffect(*target, attack=1, health=1))
            if is_spell and "copy_spell_to_other_player" in triggers:
                definition = CARD_REGISTRY.get(event.card_id) or TOKEN_DEFINITIONS.get(event.card_id)
                if definition is not None:
                    effects.append(GenerateCardEffect(1-event.source_player_id, definition))
            if not own_play:
                continue
            if "summon_flame_on_card_play" in triggers:
                effects.append(LivingSourceEffect(player.player_id, minion.instance_id,
                    SummonTokenEffect(player.player_id, "flame_of_azzinoth", minion.instance_id)))
            if "buff_on_friendly_card_play" in triggers:
                effects.append(BuffEffect(*target, attack=1, health=1))
            if has_overload and "buff_on_overload_play" in triggers:
                effects.append(BuffEffect(*target, attack=1, health=1))
            if is_spell and "temporary_attack_on_spell" in triggers:
                effects.append(BuffEffect(*target, attack=2, temporary=True))
            if is_spell and "attack_on_spell" in triggers:
                effects.append(BuffEffect(*target, attack=1))
            if is_spell and "draw_on_spell" in triggers:
                effects.append(DrawEffect(player.player_id))
            if is_spell and "generate_fireball_on_spell" in triggers:
                effects.append(GenerateCardEffect(player.player_id, CARD_REGISTRY["fireball"]))
            if is_spell and "summon_apprentice_on_spell" in triggers:
                effects.append(SummonTokenEffect(player.player_id, "violet_apprentice", minion.instance_id))
    return effects


class PyromancerEffect(Effect):
    def __init__(self, owner_id, source_id):
        self.owner_id, self.source_id = owner_id, source_id

    def apply(self, state):
        if not any(m.alive and m.instance_id == self.source_id and
                   "after_spell_damage_minions_1" in m.trigger_ids for m in state.player(self.owner_id).board):
            return []
        return DamageAllMinionsEffect(self.owner_id, 1, spell_damage=False, source_id=self.source_id).apply(state)


def spell_resolved_reactions(state: GameState, event: Event) -> list[Effect]:
    if event.event_type != "spell_resolved":
        return []
    owner_id = event.source_player_id
    return [PyromancerEffect(owner_id, m.instance_id)
            for m in sorted(state.player(owner_id).board, key=lambda m: m.summon_order)
            if m.alive and "after_spell_damage_minions_1" in m.trigger_ids]
