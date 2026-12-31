"""2014 Classic minions with existing intrinsic keyword mechanics."""
from ..domain.card import CardDefinition


CLASSIC_KEYWORD_CARDS = [
    # VAN_CS1_069
    CardDefinition("fen_creeper", "沼地蠕行者", 5, 3, 6,
                   rarity="COMMON", initial_statuses=('taunt',), description_zh="嘲諷。", description_en="Taunt."),
    # VAN_CS2_161
    CardDefinition("ravenholdt_assassin", "拉文霍德刺客", 7, 7, 5,
                   rarity="RARE", initial_statuses=('stealth',), description_zh="潛行。", description_en="Stealth."),
    # VAN_CS2_169
    CardDefinition("young_dragonhawk", "小龍鷹", 1, 1, 1,
                   tribe="BEAST", rarity="COMMON", initial_statuses=('windfury',), description_zh="風怒。", description_en="Windfury."),
    # VAN_CS2_231
    CardDefinition("wisp", "幽光", 0, 1, 1,
                   rarity="COMMON"),
    # VAN_EX1_008
    CardDefinition("argent_squire", "銀白侍從", 1, 1, 1,
                   rarity="COMMON", initial_statuses=('divine_shield',), description_zh="聖盾。", description_en="Divine Shield."),
    # VAN_EX1_010
    CardDefinition("worgen_infiltrator", "狼人滲透者", 1, 2, 1,
                   rarity="COMMON", initial_statuses=('stealth',), description_zh="潛行。", description_en="Stealth."),
    # VAN_EX1_017
    CardDefinition("jungle_panther", "叢林豹", 3, 4, 2,
                   tribe="BEAST", rarity="COMMON", initial_statuses=('stealth',), description_zh="潛行。", description_en="Stealth."),
    # VAN_EX1_020
    CardDefinition("scarlet_crusader", "血色十字軍", 3, 3, 1,
                   rarity="COMMON", initial_statuses=('divine_shield',), description_zh="聖盾。", description_en="Divine Shield."),
    # VAN_EX1_021
    CardDefinition("thrallmar_farseer", "索爾瑪先知", 3, 2, 3,
                   rarity="COMMON", initial_statuses=('windfury',), description_zh="風怒。", description_en="Windfury."),
    # VAN_EX1_023
    CardDefinition("silvermoon_guardian", "銀月看守者", 4, 3, 3,
                   rarity="COMMON", initial_statuses=('divine_shield',), description_zh="聖盾。", description_en="Divine Shield."),
    # VAN_EX1_028
    CardDefinition("stranglethorn_tiger", "荊棘谷猛虎", 5, 5, 5,
                   tribe="BEAST", rarity="COMMON", initial_statuses=('stealth',), description_zh="潛行。", description_en="Stealth."),
    # VAN_EX1_032
    CardDefinition("sunwalker", "日行者", 6, 4, 5,
                   rarity="RARE", initial_statuses=('divine_shield', 'taunt'), description_zh="聖盾、嘲諷。", description_en="Divine Shield. Taunt."),
    # VAN_EX1_033
    CardDefinition("windfury_harpy", "風怒鷹身人", 6, 4, 5,
                   rarity="COMMON", initial_statuses=('windfury',), description_zh="風怒。", description_en="Windfury."),
    # VAN_EX1_067
    CardDefinition("argent_commander", "銀白指揮官", 6, 4, 2,
                   rarity="RARE", initial_statuses=('charge', 'divine_shield'), description_zh="衝鋒、聖盾。", description_en="Charge. Divine Shield."),
    # VAN_EX1_396
    CardDefinition("mogushan_warden", "魔古山看守者", 4, 1, 7,
                   rarity="COMMON", initial_statuses=('taunt',), description_zh="嘲諷。", description_en="Taunt."),
    # VAN_EX1_405
    CardDefinition("shieldbearer", "執盾兵", 1, 0, 4,
                   rarity="COMMON", initial_statuses=('taunt',), description_zh="嘲諷。", description_en="Taunt."),
    # VAN_EX1_543
    CardDefinition("king_krush", "克洛許王", 9, 8, 8,
                   tribe="BEAST", card_class="HUNTER", rarity="LEGENDARY", initial_statuses=('charge',), description_zh="衝鋒。", description_en="Charge."),
    # VAN_NEW1_011
    CardDefinition("korkron_elite", "柯爾克隆精英", 4, 4, 3,
                   card_class="WARRIOR", initial_statuses=('charge',), description_zh="衝鋒。", description_en="Charge."),
    # VAN_EX1_045
    CardDefinition("ancient_watcher", "遠古看守者", 2, 4, 5, rarity="RARE",
                   initial_statuses=("cannot_attack",), description_zh="無法攻擊。", description_en="Cannot attack."),
    # VAN_EX1_243
    CardDefinition("dust_devil", "塵魔", 1, 3, 1, card_class="SHAMAN", rarity="COMMON",
                   initial_statuses=("windfury",), overload=2, description_zh="風怒。超載：(2)。", description_en="Windfury. Overload: (2)."),
    # VAN_EX1_250
    CardDefinition("earth_elemental", "土元素", 5, 7, 8, card_class="SHAMAN", rarity="EPIC",
                   initial_statuses=("taunt",), overload=3, description_zh="嘲諷。超載：(3)。", description_en="Taunt. Overload: (3)."),
    # VAN_EX1_563
    CardDefinition("malygos", "瑪里苟斯", 9, 4, 12, tribe="DRAGON", rarity="LEGENDARY",
                   spell_power=5, description_zh="法術傷害 +5。", description_en="Spell Damage +5."),
    # VAN_NEW1_010
    CardDefinition("alakir_the_windlord", "『馭風者』奧拉基爾", 8, 3, 5, card_class="SHAMAN", rarity="LEGENDARY",
                   initial_statuses=("charge", "divine_shield", "taunt", "windfury"),
                   description_zh="衝鋒、聖盾、嘲諷、風怒。", description_en="Charge, Divine Shield, Taunt, Windfury."),
    # VAN_NEW1_023
    CardDefinition("faerie_dragon", "精靈龍", 2, 3, 2, tribe="DRAGON", rarity="COMMON",
                   initial_statuses=("cant_be_targeted_by_spells", "cant_be_targeted_by_hero_powers"),
                   description_zh="無法被法術或英雄技能指定。", description_en="Cannot be selected by spells or Hero Powers."),

    # VAN_EX1_560
    CardDefinition("nozdormu","諾茲多姆",9,8,8,tribe="DRAGON",rarity="LEGENDARY",
                   aura_ids=("turn_limit_15_seconds",),description_zh="雙方玩家的回合時間限制為 15 秒。",
                   description_en="Players have 15 seconds to take their turns."),

]
