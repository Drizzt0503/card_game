"""Pure effective Mana calculation from the current board plus card enchantments."""
from ..domain.card import CardInstance
from ..domain.game_state import GameState


def effective_card_cost(state: GameState, player_id: int, card: CardInstance) -> int:
    own = state.player(player_id).board
    kind = card.definition.card_type
    cost = card.definition.cost
    if kind == "MINION":
        cost += 3 * sum(m.alive and "friendly_minions_cost_plus_3" in m.aura_ids for m in own)
        cost += sum(m.alive and "all_minions_cost_plus_1" in m.aura_ids
                    for p in state.players for m in p.board)
        portals = sum(m.alive and "friendly_minions_cost_minus_2_floor_1" in m.aura_ids for m in own)
        if portals and cost > 0:
            cost = max(1, cost - portals * 2)
    elif kind == "SPELL":
        from ..secrets.engine import is_secret
        player = state.player(player_id)
        if player.spells_free_turn == state.turn_number or (player.next_secret_free and is_secret(card.card_id)):
            return 0
        cost -= player.next_spell_discount
        cost -= sum(m.alive and "friendly_spells_cost_minus_1" in m.aura_ids for m in own)
    return max(0, cost + card.cost_delta)
