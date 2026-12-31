"""Classic minions with continuous health-dependent stats."""
from ..domain.card import CardDefinition


CLASSIC_DYNAMIC_MINIONS = [
    # VAN_EX1_009
    CardDefinition("angry_chicken", "憤怒雞", 1, 1, 1, tribe="BEAST", rarity="RARE",
                   aura_ids=("enrage_attack_5",), description_zh="狂怒：+5 攻擊。", description_en="Enrage: +5 Attack."),
    # VAN_EX1_335
    CardDefinition("lightspawn", "聖光之子", 4, 0, 5, card_class="PRIEST", rarity="COMMON",
                   aura_ids=("attack_equals_health",), description_zh="攻擊力等於目前生命值。",
                   description_en="Attack is always equal to current Health."),
    # VAN_EX1_390
    CardDefinition("tauren_warrior", "牛頭人戰士", 3, 2, 3, rarity="COMMON",
                   initial_statuses=("taunt",), aura_ids=("enrage_attack_3",),
                   description_zh="嘲諷。狂怒：+3 攻擊。", description_en="Taunt. Enrage: +3 Attack."),
    # VAN_EX1_393
    CardDefinition("amani_berserker", "阿曼尼狂戰士", 2, 2, 3, rarity="COMMON",
                   aura_ids=("enrage_attack_3",), description_zh="狂怒：+3 攻擊。", description_en="Enrage: +3 Attack."),
    # VAN_EX1_412
    CardDefinition("raging_worgen", "盛怒的狼人", 3, 3, 3, rarity="COMMON",
                   aura_ids=("enrage_windfury_attack_1",), description_zh="狂怒：風怒及 +1 攻擊。",
                   description_en="Enrage: Windfury and +1 Attack."),
    # VAN_EX1_414
    CardDefinition("grommash_hellscream", "葛羅瑪許‧地獄吼", 8, 4, 9, card_class="WARRIOR", rarity="LEGENDARY",
                   initial_statuses=("charge",), aura_ids=("enrage_attack_6",),
                   description_zh="衝鋒。狂怒：+6 攻擊。", description_en="Charge. Enrage: +6 Attack."),
]
