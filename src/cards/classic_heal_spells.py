"""Classic healing spells."""
from ..domain.card import CardDefinition
from ..effects.composite import CompositeEffect
from ..effects.effect import DrawEffect, HealEffect


CLASSIC_HEAL_SPELLS = [
    # VAN_EX1_354
    CardDefinition("lay_on_hands", "聖療術", 8, 0, 0, card_class="PALADIN", rarity="EPIC",
                   card_type="SPELL", effect_id="lay_on_hands", target_rule="any_character",
                   description_zh="恢復 8 點生命，抽三張牌。",
                   description_en="Heal for 8 and draw three cards."),
    # VAN_EX1_621
    CardDefinition("circle_of_healing", "治療之環", 0, 0, 0, card_class="PRIEST", rarity="COMMON",
                   card_type="SPELL", effect_id="circle_of_healing",
                   description_zh="所有手下恢復 4 點生命。",
                   description_en="Heal all minions for 4."),
]


def register_classic_heal_spells(registry):
    registry.register("lay_on_hands", lambda s, p, c, t, r: [
        HealEffect(t.player_id, 8, t.kind.value, t.entity_id), DrawEffect(p, 3)])
    registry.register("circle_of_healing", lambda s, p, c, t, r: [
        CompositeEffect([HealEffect(owner.player_id, 4, "minion", m.instance_id)
                         for owner in s.players for m in owner.board])])
