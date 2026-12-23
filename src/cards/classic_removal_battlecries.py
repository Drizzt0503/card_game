"""Classic removal and control Battlecries with conditional targets."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect, DestroyEffect, StealMinionEffect
from ..effects.random_target import RandomEnemyDestroyEffect


CLASSIC_REMOVAL_BATTLECRIES = [
    # VAN_EX1_002
    CardDefinition("the_black_knight", "黑騎士", 6, 4, 5, rarity="LEGENDARY",
                   effect_id="the_black_knight", target_rule="enemy_taunt",
                   description_zh="戰吼：摧毀具有嘲諷的敵方手下。",
                   description_en="Battlecry: Destroy an enemy Taunt minion."),
    # VAN_EX1_005
    CardDefinition("big_game_hunter", "王牌獵人", 3, 4, 2, rarity="EPIC",
                   effect_id="big_game_hunter", target_rule="any_minion_attack_ge_7",
                   description_zh="戰吼：摧毀攻擊力至少 7 的手下。",
                   description_en="Battlecry: Destroy a minion with at least 7 Attack."),
    # VAN_EX1_091
    CardDefinition("cabal_shadow_priest", "卡巴暗影牧師", 6, 4, 5, card_class="PRIEST", rarity="EPIC",
                   effect_id="cabal_shadow_priest", target_rule="enemy_minion_attack_le_2",
                   description_zh="戰吼：控制攻擊力最多 2 的敵方手下。",
                   description_en="Battlecry: Take control of an enemy minion with at most 2 Attack."),
    # VAN_NEW1_017
    CardDefinition("hungry_crab", "飢餓的螃蟹", 1, 1, 2, tribe="BEAST", rarity="EPIC",
                   effect_id="hungry_crab", target_rule="any_murloc",
                   description_zh="戰吼：摧毀一個魚人並獲得 +2/+2。",
                   description_en="Battlecry: Destroy a Murloc and gain +2/+2."),
    # VAN_NEW1_041
    CardDefinition("stampeding_kodo", "奔竄的科多獸", 5, 3, 5, tribe="BEAST", rarity="RARE",
                   effect_id="stampeding_kodo", description_zh="戰吼：摧毀隨機攻擊力最多 2 的敵方手下。",
                   description_en="Battlecry: Destroy a random enemy minion with at most 2 Attack."),
]


def register_classic_removal_battlecries(registry):
    for card_id in ("the_black_knight", "big_game_hunter"):
        registry.register(card_id, lambda s, p, c, t, r: [DestroyEffect(t.player_id, t.entity_id)])
    registry.register("cabal_shadow_priest", lambda s, p, c, t, r: [StealMinionEffect(p, t.player_id, t.entity_id)])
    registry.register("hungry_crab", lambda s, p, c, t, r: [
        DestroyEffect(t.player_id, t.entity_id), BuffEffect(p, "minion", c.instance_id, attack=2, health=2)])
    registry.register("stampeding_kodo", lambda s, p, c, t, r: [RandomEnemyDestroyEffect(p, r, max_attack=2)])
