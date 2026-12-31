"""Source-side damage and healing modifiers, independent of target selection."""


def spell_power(state, player_id):
    return sum(m.spell_power for m in state.player(player_id).board)


def spell_power_multiplier(state, player_id):
    return 2 ** sum("double_spell_hero_power" in m.aura_ids
                    for m in state.player(player_id).board)


def healing_is_damage(state, player_id):
    return any("healing_deals_damage" in m.aura_ids for m in state.player(player_id).board)


def damage_amount(state, player_id, amount, *, spell=False, hero_power=False):
    if spell:
        amount += spell_power(state, player_id)
    if spell or hero_power:
        amount *= spell_power_multiplier(state, player_id)
    return amount
