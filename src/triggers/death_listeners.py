"""Surviving board listeners for the common death batch."""
from ..domain.game_state import GameState
from ..effects.effect import BuffEffect, DrawEffect, Effect
from ..events.event import Event


def death_reactions(state: GameState, event: Event) -> list[Effect]:
    if event.event_type != "minion_died" or event.data.get("minion") is None:
        return []
    dead = event.data["minion"]
    effects = []
    for player in state.players:
        for minion in player.board:
            if not minion.alive or minion.instance_id == event.source_id:
                continue
            if "gain_attack_on_minion_death" in minion.trigger_ids:
                effects.append(BuffEffect(player.player_id, "minion", minion.instance_id, attack=1))
            if player.player_id != event.source_player_id:
                continue
            if "draw_on_friendly_minion_death" in minion.trigger_ids:
                effects.append(DrawEffect(player.player_id))
            if dead.tribe == "BEAST" and "buff_on_friendly_beast_death" in minion.trigger_ids:
                effects.append(BuffEffect(player.player_id, "minion", minion.instance_id, attack=2, health=1))
    return effects
