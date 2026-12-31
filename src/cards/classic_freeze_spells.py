"""Classic Mage freezing spells."""
from ..domain.card import CardDefinition
from ..effects.composite import CompositeEffect
from ..effects.effect import DamageAllEnemyMinionsEffect, DamageEffect, FreezeAllEnemyMinionsEffect, FreezeEffect


CLASSIC_FREEZE_SPELLS = [
    # VAN_CS2_028
    CardDefinition("blizzard", "暴風雪", 6, 0, 0, card_class="MAGE", rarity="RARE",
                   card_type="SPELL", effect_id="blizzard",
                   description_zh="對所有敵方手下造成 2 點傷害並凍結。",
                   description_en="Deal 2 damage to enemy minions and freeze them."),
    # VAN_CS2_031
    CardDefinition("ice_lance", "冰霜長矛", 1, 0, 0, card_class="MAGE", rarity="COMMON",
                   card_type="SPELL", effect_id="ice_lance", target_rule="any_character",
                   description_zh="凍結一個角色；若已凍結，改為造成 4 點傷害。",
                   description_en="Freeze a character, or deal 4 damage if already frozen."),
]


def _ice_lance(state, player_id, card, target, rng):
    player = state.player(target.player_id)
    victim = (player.hero if target.kind.value == "hero" else
              next(m for m in player.board if m.instance_id == target.entity_id))
    if "frozen" in victim.statuses:
        return [DamageEffect(target.player_id, 4, target_kind=target.kind.value,
                             target_id=target.entity_id, source_player_id=player_id,
                             source_id=card.instance_id, spell_damage=True)]
    return [FreezeEffect(target.player_id, target.entity_id, target.kind.value)]


def register_classic_freeze_spells(registry):
    registry.register("ice_lance", _ice_lance)
    registry.register("blizzard", lambda s, p, c, t, r: [
        CompositeEffect([DamageAllEnemyMinionsEffect(p, 2), FreezeAllEnemyMinionsEffect(p)])])
