"""Classic minions with continuous board-position and tribe auras."""
from ..domain.card import CardDefinition


CLASSIC_AURA_MINIONS = [
    # VAN_EX1_062
    CardDefinition("old_murk_eye", "老瞎眼", 4, 2, 4, tribe="MURLOC", rarity="LEGENDARY",
                   initial_statuses=("charge",), aura_ids=("self_attack_per_other_murloc",),
                   description_zh="衝鋒。場上每個其他魚人使其 +1 攻擊。",
                   description_en="Charge. Gain +1 Attack for every other Murloc on the board."),
    # VAN_EX1_162
    CardDefinition("dire_wolf_alpha", "恐狼首領", 2, 2, 2, tribe="BEAST", rarity="COMMON",
                   aura_ids=("buff_adjacent_attack_1",),
                   description_zh="兩側手下 +1 攻擊。",
                   description_en="Adjacent minions have +1 Attack."),
    # VAN_EX1_507
    CardDefinition("murloc_warleader", "魚人隊長", 3, 3, 3, tribe="MURLOC", rarity="EPIC",
                   aura_ids=("buff_all_other_murlocs_attack_health",),
                   description_zh="全部其他魚人 +2/+1。",
                   description_en="All other Murlocs have +2/+1."),
    # VAN_NEW1_027
    CardDefinition("southsea_captain", "南海船長", 3, 3, 3, tribe="PIRATE", rarity="EPIC",
                   aura_ids=("buff_other_friendly_pirates",),
                   description_zh="你的其他海盜 +1/+1。",
                   description_en="Your other Pirates have +1/+1."),
]
