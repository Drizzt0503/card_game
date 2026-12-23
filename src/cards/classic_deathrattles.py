"""Classic minions with implemented death-triggered effects."""
from ..domain.card import CardDefinition


CLASSIC_DEATHRATTLE_CARDS = [
    # VAN_EX1_012
    CardDefinition("bloodmage_thalnos", "血法師薩爾諾斯", 2, 1, 1, rarity="LEGENDARY",
                   spell_power=1, trigger_ids=("deathrattle_draw",),
                   description_zh="法術傷害 +1。死亡之聲：抽一張牌。",
                   description_en="Spell Damage +1. Deathrattle: Draw a card."),
    # VAN_EX1_029
    CardDefinition("leper_gnome", "麻瘋地精", 1, 2, 1, rarity="COMMON",
                   trigger_ids=("deathrattle_damage_enemy_hero_2",),
                   description_zh="死亡之聲：對敵方英雄造成 2 點傷害。",
                   description_en="Deathrattle: Deal 2 damage to the enemy hero."),
    # VAN_EX1_096
    CardDefinition("loot_hoarder", "掠寶囤積者", 2, 2, 1, rarity="COMMON",
                   trigger_ids=("deathrattle_draw",),
                   description_zh="死亡之聲：抽一張牌。", description_en="Deathrattle: Draw a card."),
    # VAN_EX1_097
    CardDefinition("abomination", "憎惡體", 5, 4, 4, rarity="RARE",
                   initial_statuses=("taunt",), trigger_ids=("deathrattle_damage_all_2",),
                   description_zh="嘲諷。死亡之聲：對所有角色造成 2 點傷害。",
                   description_en="Taunt. Deathrattle: Deal 2 damage to all characters."),
]
