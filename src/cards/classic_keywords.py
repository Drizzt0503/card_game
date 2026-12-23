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
]
