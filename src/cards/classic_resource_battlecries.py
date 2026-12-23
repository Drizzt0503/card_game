"""Classic Battlecries affecting hand and Mana resources."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect, DrawEffect, Effect, ModifyManaEffect, ReturnToHandEffect


CLASSIC_RESOURCE_BATTLECRIES = [
    # VAN_EX1_043
    CardDefinition("twilight_drake", "暮光飛龍", 4, 4, 1, tribe="DRAGON", rarity="RARE",
                   effect_id="twilight_drake",
                   description_zh="戰吼：每張手牌使其 +1 生命。",
                   description_en="Battlecry: Gain 1 Health per card in your hand."),
    # VAN_EX1_049
    CardDefinition("youthful_brewmaster", "年輕的釀酒大師", 2, 3, 2, rarity="COMMON",
                   effect_id="youthful_brewmaster", target_rule="friendly_minion",
                   description_zh="戰吼：使友方手下退回手牌。",
                   description_en="Battlecry: Return a friendly minion to your hand."),
    # VAN_EX1_050
    CardDefinition("coldlight_oracle", "冷光神諭者", 3, 2, 2, tribe="MURLOC", rarity="RARE",
                   effect_id="coldlight_oracle", description_zh="戰吼：雙方各抽兩張牌。",
                   description_en="Battlecry: Each player draws two cards."),
    # VAN_EX1_057
    CardDefinition("ancient_brewmaster", "老邁的釀酒大師", 4, 5, 4, rarity="COMMON",
                   effect_id="ancient_brewmaster", target_rule="friendly_minion",
                   description_zh="戰吼：使友方手下退回手牌。",
                   description_en="Battlecry: Return a friendly minion to your hand."),
    # VAN_EX1_089
    CardDefinition("arcane_golem", "秘法魔像", 3, 4, 2, rarity="RARE", initial_statuses=("charge",),
                   effect_id="arcane_golem", description_zh="衝鋒。戰吼：給對手一顆法力水晶。",
                   description_en="Charge. Battlecry: Give your opponent a Mana Crystal."),
]


class HandHealthBuffEffect(Effect):
    def __init__(self, owner, source_id):
        self.owner, self.source_id = owner, source_id

    def apply(self, state):
        return BuffEffect(self.owner, "minion", self.source_id,
                          health=len(state.player(self.owner).hand)).apply(state)


def register_classic_resource_battlecries(registry):
    registry.register("twilight_drake", lambda s, p, c, t, r: [HandHealthBuffEffect(p, c.instance_id)])
    for card_id in ("youthful_brewmaster", "ancient_brewmaster"):
        registry.register(card_id, lambda s, p, c, t, r: [ReturnToHandEffect(p, t.player_id, t.entity_id)])
    registry.register("coldlight_oracle", lambda s, p, c, t, r: [DrawEffect(p, 2), DrawEffect(1-p, 2)])
    registry.register("arcane_golem", lambda s, p, c, t, r: [ModifyManaEffect(1-p, 1, maximum=True)])
