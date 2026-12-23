"""Pure effective Mana calculation from the current board plus card enchantments."""
from ..domain.card import CardInstance
from ..domain.game_state import GameState


def effective_card_cost(state: GameState, player_id: int, card: CardInstance) -> int:
    player = state.player(player_id)
    own = player.board
    kind = card.definition.card_type
    cost = card.definition.cost
    if kind == "MINION":
        cost += 3 * sum(m.alive and "friendly_minions_cost_plus_3" in m.aura_ids for m in own)
        cost += sum(m.alive and "all_minions_cost_plus_1" in m.aura_ids
                    for p in state.players for m in p.board)
        portals = sum(m.alive and "friendly_minions_cost_minus_2_floor_1" in m.aura_ids for m in own)
        if portals and cost > 0:
            cost = max(1, cost - portals * 2)
        if player.minions_played_this_turn == 0:
            cost -= sum(m.alive and "first_minion_cost_minus_1" in m.aura_ids for m in own)
        if card.card_id == "mountain_giant":
            cost -= sum(other.instance_id != card.instance_id for other in player.hand.cards)
        elif card.card_id == "sea_giant":
            cost -= sum(m.alive for p in state.players for m in p.board)
        elif card.card_id == "molten_giant":
            cost -= max(0, player.hero.max_hp - player.hero.hp)
        elif card.card_id == "dread_corsair" and player.hero.weapon is not None:
            cost -= player.hero.weapon.effective_attack
    elif kind == "SPELL":
        from ..secrets.engine import is_secret
        player = state.player(player_id)
        if player.spells_free_turn == state.turn_number or (player.next_secret_free and is_secret(card.card_id)):
            return 0
        cost -= player.next_spell_discount
        cost -= sum(m.alive and "friendly_spells_cost_minus_1" in m.aura_ids for m in own)
    return max(0, cost + card.cost_delta)
