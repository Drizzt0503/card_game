"""Pre-resolution card-play listeners; never infer casts from summoned tokens."""
from ..domain.game_state import GameState
from ..effects.effect import BuffEffect, Effect
from ..events.event import Event


def play_reactions(state: GameState, event: Event) -> list[Effect]:
    if event.event_type not in {"card_played", "secret_played"}:
        return []
    effects = []
    is_spell = event.data.get("card_type") == "SPELL"
    is_secret = event.event_type == "secret_played"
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
            if not own_play:
                continue
            if "buff_on_friendly_card_play" in triggers:
                effects.append(BuffEffect(*target, attack=1, health=1))
            if has_overload and "buff_on_overload_play" in triggers:
                effects.append(BuffEffect(*target, attack=1, health=1))
            if is_spell and "temporary_attack_on_spell" in triggers:
                effects.append(BuffEffect(*target, attack=2, temporary=True))
            if is_spell and "attack_on_spell" in triggers:
                effects.append(BuffEffect(*target, attack=1))
    return effects
