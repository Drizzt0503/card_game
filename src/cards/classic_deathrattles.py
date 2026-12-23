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
    # VAN_EX1_110
    CardDefinition("cairne_bloodhoof", "凱恩‧血蹄", 6, 4, 5, rarity="LEGENDARY",
                   trigger_ids=("deathrattle_summon_baine",),
                   description_zh="死亡之聲：召喚 4/5 貝恩‧血蹄。", description_en="Deathrattle: Summon 4/5 Baine Bloodhoof."),
    # VAN_EX1_534
    CardDefinition("savannah_highmane", "長鬃草原獅", 6, 6, 5, tribe="BEAST", card_class="HUNTER", rarity="RARE",
                   trigger_ids=("deathrattle_summon_hyenas",),
                   description_zh="死亡之聲：召喚兩隻 2/2 土狼。", description_en="Deathrattle: Summon two 2/2 Hyenas."),
    # VAN_EX1_556
    CardDefinition("harvest_golem", "麥田魔像", 3, 2, 3, tribe="MECHANICAL", rarity="COMMON",
                   trigger_ids=("deathrattle_summon_damaged_golem",),
                   description_zh="死亡之聲：召喚 2/1 損壞的魔像。", description_en="Deathrattle: Summon a 2/1 Damaged Golem."),
    # VAN_EX1_577
    CardDefinition("the_beast", "比斯巨獸", 6, 9, 7, tribe="BEAST", rarity="LEGENDARY",
                   trigger_ids=("deathrattle_summon_finkle_enemy",),
                   description_zh="死亡之聲：替對手召喚 3/3 芬克‧恩霍爾。", description_en="Deathrattle: Summon a 3/3 Finkle Einhorn for your opponent."),
    # VAN_EX1_383
    CardDefinition("tirion_fordring", "提里奧‧弗丁", 8, 6, 6, card_class="PALADIN", rarity="LEGENDARY",
                   initial_statuses=("divine_shield", "taunt"), trigger_ids=("deathrattle_ashbringer",),
                   description_zh="聖盾、嘲諷。死亡之聲：裝備 5/3 灰燼使者。", description_en="Divine Shield. Taunt. Deathrattle: Equip a 5/3 Ashbringer."),
    # VAN_EX1_016
    CardDefinition("sylvanas_windrunner", "希瓦娜斯‧風行者", 6, 5, 5, rarity="LEGENDARY",
                   trigger_ids=("deathrattle_steal_random",),
                   description_zh="死亡之聲：取得隨機敵方手下的控制權。",
                   description_en="Deathrattle: Take control of a random enemy minion."),
]
