"""Classic minions that react to playing cards or casting spells."""
from ..domain.card import CardDefinition


CLASSIC_PLAY_LISTENERS = [
    # VAN_EX1_044
    CardDefinition("questing_adventurer", "解任務的冒險者", 3, 2, 2, rarity="RARE",
                   trigger_ids=("buff_on_friendly_card_play",),
                   description_zh="每當你出牌，獲得 +1/+1。",
                   description_en="Gain +1/+1 whenever you play a card."),
    # VAN_EX1_055
    CardDefinition("mana_addict", "魔法成癮者", 2, 1, 3, rarity="RARE",
                   trigger_ids=("temporary_attack_on_spell",),
                   description_zh="你施法時，本回合獲得 +2 攻擊。",
                   description_en="Gain +2 Attack this turn whenever you cast a spell."),
    # VAN_EX1_080
    CardDefinition("secretkeeper", "保密者", 1, 1, 2, rarity="RARE",
                   trigger_ids=("buff_on_any_secret_play",),
                   description_zh="任一方打出秘密時，獲得 +1/+1。",
                   description_en="Gain +1/+1 whenever either player plays a Secret."),
    # VAN_EX1_258
    CardDefinition("unbound_elemental", "無縛的元素", 3, 2, 4, card_class="SHAMAN", rarity="COMMON",
                   trigger_ids=("buff_on_overload_play",),
                   description_zh="打出超載牌時，獲得 +1/+1。",
                   description_en="Gain +1/+1 whenever you play an Overload card."),
    # VAN_NEW1_012
    CardDefinition("mana_wyrm", "法力龍鰻", 1, 1, 3, card_class="MAGE", rarity="COMMON",
                   trigger_ids=("attack_on_spell",),
                   description_zh="每當你施放法術，獲得 +1 攻擊。",
                   description_en="Gain +1 Attack whenever you cast a spell."),
    # VAN_EX1_095
    CardDefinition("gadgetzan_auctioneer", "加基森拍賣師", 5, 4, 4, rarity="RARE",
                   trigger_ids=("draw_on_spell",),
                   description_zh="每當你施放法術，抽一張牌。",
                   description_en="Draw a card whenever you cast a spell."),
    # VAN_EX1_100
    CardDefinition("lorewalker_cho", "博學行者阿洲", 2, 0, 4, rarity="LEGENDARY",
                   trigger_ids=("copy_spell_to_other_player",),
                   description_zh="任一方施法時，複製該法術給另一方。",
                   description_en="Whenever a player casts a spell, give the other player a copy."),
    # VAN_EX1_559
    CardDefinition("archmage_antonidas", "大法師安東尼達斯", 7, 5, 7, card_class="MAGE", rarity="LEGENDARY",
                   trigger_ids=("generate_fireball_on_spell",),
                   description_zh="每當你施放法術，獲得一張火球術。",
                   description_en="Whenever you cast a spell, add a Fireball to your hand."),
    # VAN_NEW1_026
    CardDefinition("violet_teacher", "紫羅蘭教師", 4, 3, 5, rarity="RARE",
                   trigger_ids=("summon_apprentice_on_spell",),
                   description_zh="每當你施放法術，召喚 1/1 學徒。",
                   description_en="Whenever you cast a spell, summon a 1/1 Apprentice."),
    # VAN_NEW1_020
    CardDefinition("wild_pyromancer", "狂野火占師", 2, 3, 2, rarity="RARE",
                   trigger_ids=("after_spell_damage_minions_1",),
                   description_zh="你施法完成後，對全部手下造成 1 點傷害。",
                   description_en="After you cast a spell, deal 1 damage to all minions."),
]
