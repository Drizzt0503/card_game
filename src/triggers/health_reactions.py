"""Health change reactions, including lethal damage and multi-target batches."""
from ..domain.game_state import GameState
from ..effects.effect import BuffEffect, DrawEffect, Effect, GainArmorEffect
from ..events.event import Event


def health_reactions(state: GameState, event: Event) -> list[Effect]:
    if event.amount is None or event.amount <= 0:
        return []
    effects = []
    if event.event_type == "healed":
        for player in state.players:
            for minion in player.board:
                if minion.alive and "gain_2_attack_on_character_healed" in minion.trigger_ids:
                    effects.append(BuffEffect(player.player_id, "minion", minion.instance_id, attack=2))
    if event.event_type == "damage_dealt" and event.data.get("target_kind") == "minion":
        for player in state.players:
            for minion in player.board:
                if minion.instance_id == event.target_id and player.player_id == event.target_player_id:
                    # Lethal damage still causes the Acolyte's draw.
                    if "draw_on_self_damage" in minion.trigger_ids:
                        effects.append(DrawEffect(player.player_id))
                # All damaged minions still occupy the board until the batch's
                # death step, so simultaneous lethal damage can trigger Armor.
                if player.player_id == event.target_player_id and "armor_on_friendly_minion_damage" in minion.trigger_ids:
                    effects.append(GainArmorEffect(player.player_id, 1))
                if minion.alive and "gain_1_attack_on_any_minion_damage" in minion.trigger_ids:
                    effects.append(BuffEffect(player.player_id, "minion", minion.instance_id, attack=1))
    return effects
