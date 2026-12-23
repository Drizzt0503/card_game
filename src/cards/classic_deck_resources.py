"""Classic deck manipulation spells and Battlecry."""
from ..domain.card import CardDefinition
from ..effects.deck_effects import (CopyOpponentDeckCardsEffect, CopyOpponentDeckMinionEffect,
                                    DrawCostDamageEffect, DrawToOpponentHandSizeEffect, DrawTribeEffect)


CLASSIC_DECK_RESOURCES = [
    # VAN_EX1_317
    CardDefinition("sense_demons", "感知惡魔", 3, 0, 0, card_class="WARLOCK", rarity="COMMON", card_type="SPELL",
                   effect_id="sense_demons", description_zh="從牌庫抽兩張惡魔牌。",
                   description_en="Draw two Demons from your deck."),
    # VAN_NEW1_016
    CardDefinition("captains_parrot", "船長的鸚鵡", 2, 1, 1, tribe="BEAST", rarity="EPIC",
                   effect_id="captains_parrot", description_zh="戰吼：從牌庫抽一張海盜牌。",
                   description_en="Battlecry: Draw a Pirate from your deck."),
    # VAN_EX1_339
    CardDefinition("thoughtsteal", "思想竊取", 3, 0, 0, card_class="PRIEST", rarity="COMMON", card_type="SPELL",
                   effect_id="thoughtsteal", description_zh="複製對手牌庫的兩張牌至你手中。",
                   description_en="Copy two cards from the enemy deck into your hand."),
    # VAN_EX1_345
    CardDefinition("mindgames", "心理遊戲", 4, 0, 0, card_class="PRIEST", rarity="EPIC", card_type="SPELL",
                   effect_id="mindgames", description_zh="複製對方牌庫的隨機手下並召喚。",
                   description_en="Summon a copy of a random minion in your opponent's deck."),
    # VAN_EX1_349
    CardDefinition("divine_favor", "神恩術", 3, 0, 0, card_class="PALADIN", rarity="RARE", card_type="SPELL",
                   effect_id="divine_favor", description_zh="抽牌直到手牌數等於對手。",
                   description_en="Draw cards until your hand size matches your opponent's."),
    # VAN_EX1_365
    CardDefinition("holy_wrath", "神聖憤怒", 5, 0, 0, card_class="PALADIN", rarity="RARE", card_type="SPELL",
                   effect_id="holy_wrath", target_rule="any_character", description_zh="抽牌並造成等同其費用的傷害。",
                   description_en="Draw a card and deal damage equal to its Cost."),
]


def register_classic_deck_resources(registry):
    def mindgames(s, p, c, t, r):
        if len(s.player(p).board) >= 7:
            raise ValueError("Requires room to summon a minion")
        return [CopyOpponentDeckMinionEffect(p, r)]

    registry.register("sense_demons", lambda s, p, c, t, r: [DrawTribeEffect(p, "DEMON", 2, r, "worthless_imp")])
    registry.register("captains_parrot", lambda s, p, c, t, r: [DrawTribeEffect(p, "PIRATE", 1, r)])
    registry.register("thoughtsteal", lambda s, p, c, t, r: [CopyOpponentDeckCardsEffect(p, 2, r)])
    registry.register("mindgames", mindgames)
    registry.register("divine_favor", lambda s, p, c, t, r: [DrawToOpponentHandSizeEffect(p)])
    registry.register("holy_wrath", lambda s, p, c, t, r: [DrawCostDamageEffect(p, c.instance_id, t)])
