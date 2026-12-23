"""Classic direct-damage spells, sharing the normal spell damage resolver."""
from ..domain.card import CardDefinition
from ..effects.effect import DamageEffect


CLASSIC_DAMAGE_SPELLS = [
    # VAN_DS1_233
    CardDefinition("mind_blast", "心靈震爆", 2, 0, 0, card_class="PRIEST", rarity="COMMON",
                   card_type="SPELL", effect_id="mind_blast",
                   description_zh="對敵方英雄造成 5 點傷害。", description_en="Deal 5 damage to the enemy hero."),
    # VAN_EX1_241
    CardDefinition("lava_burst", "熔岩爆發", 3, 0, 0, card_class="SHAMAN", rarity="RARE",
                   card_type="SPELL", effect_id="lava_burst", target_rule="any_character", overload=2,
                   description_zh="造成 5 點傷害。超載：(2)", description_en="Deal 5 damage. Overload: (2)."),
    # VAN_EX1_279
    CardDefinition("pyroblast", "炎爆術", 10, 0, 0, card_class="MAGE", rarity="EPIC",
                   card_type="SPELL", effect_id="pyroblast", target_rule="any_character",
                   description_zh="造成 10 點傷害。", description_en="Deal 10 damage."),
]


def register_classic_damage_spells(registry):
    registry.register("mind_blast", lambda s, p, c, t, r: [
        DamageEffect(1 - p, 5, target_kind="hero", source_player_id=p, source_id=c.instance_id, spell_damage=True)])
    for card_id, amount in (("lava_burst", 5), ("pyroblast", 10)):
        registry.register(card_id, lambda s, p, c, t, r, n=amount: [
            DamageEffect(t.player_id, n, target_kind=t.kind.value, target_id=t.entity_id,
                         source_player_id=p, source_id=c.instance_id, spell_damage=True)])
