"""Classic spells that enchant an individual card's mana cost."""
from ..domain.card import CardDefinition
from ..effects.effect import DrawEffect, ReturnToHandEffect


CLASSIC_COST_SPELLS = [
    # VAN_CS2_053
    CardDefinition("far_sight", "視界術", 3, 0, 0, card_class="SHAMAN", rarity="EPIC",
                   card_type="SPELL", effect_id="far_sight",
                   description_zh="抽一張牌，使其費用減少 3。",
                   description_en="Draw a card costing 3 less."),
    # VAN_EX1_144
    CardDefinition("shadowstep", "暗影閃現", 0, 0, 0, card_class="ROGUE", rarity="COMMON",
                   card_type="SPELL", effect_id="shadowstep", target_rule="friendly_minion",
                   description_zh="將友方手下退回手牌，使其費用減少 2。",
                   description_en="Return a friendly minion to hand; it costs 2 less."),
]


def register_classic_cost_spells(registry):
    registry.register("far_sight", lambda s, p, c, t, r: [DrawEffect(p, cost_delta=-3)])
    registry.register("shadowstep", lambda s, p, c, t, r: [
        ReturnToHandEffect(p, t.player_id, t.entity_id, cost_delta=-2)])
