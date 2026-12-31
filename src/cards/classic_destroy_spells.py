"""Classic removal spells with shared destruction effects."""
from ..domain.card import CardDefinition
from ..effects.composite import CompositeEffect
from ..effects.effect import DestroyEffect, DrawEffect, HealEffect


CLASSIC_DESTROY_SPELLS = [
    # VAN_EX1_161
    CardDefinition("naturalize", "自然化", 1, 0, 0, card_class="DRUID", rarity="COMMON",
                   card_type="SPELL", effect_id="naturalize", target_rule="any_minion",
                   description_zh="摧毀一個手下。對手抽兩張牌。",
                   description_en="Destroy a minion; your opponent draws two cards."),
    # VAN_EX1_309
    CardDefinition("siphon_soul", "靈魂虹吸", 6, 0, 0, card_class="WARLOCK", rarity="RARE",
                   card_type="SPELL", effect_id="siphon_soul", target_rule="any_minion",
                   description_zh="摧毀一個手下，恢復你的英雄 3 點生命。",
                   description_en="Destroy a minion and heal your hero for 3."),
    # VAN_EX1_312
    CardDefinition("twisting_nether", "扭曲虛空", 8, 0, 0, card_class="WARLOCK", rarity="EPIC",
                   card_type="SPELL", effect_id="twisting_nether",
                   description_zh="摧毀全部手下。", description_en="Destroy all minions."),
]


def register_classic_destroy_spells(registry):
    registry.register("naturalize", lambda s, p, c, t, r: [
        DestroyEffect(t.player_id, t.entity_id), DrawEffect(1 - p, 2)])
    registry.register("siphon_soul", lambda s, p, c, t, r: [
        DestroyEffect(t.player_id, t.entity_id), HealEffect(p, 3, "hero", source_player_id=p, source_id=c.instance_id, source_kind="SPELL")])
    # One effect batch; Deathrattle summons occur after all original minions die.
    registry.register("twisting_nether", lambda s, p, c, t, r: [
        CompositeEffect([DestroyEffect(owner.player_id, m.instance_id)
                         for owner in s.players for m in owner.board])])
