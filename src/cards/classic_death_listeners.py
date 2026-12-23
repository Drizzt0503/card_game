"""Classic minions that react to other minion deaths."""
from ..domain.card import CardDefinition


CLASSIC_DEATH_LISTENERS = [
    # VAN_EX1_531
    CardDefinition("scavenging_hyena", "食腐土狼", 2, 2, 2, tribe="BEAST", card_class="HUNTER", rarity="COMMON",
                   trigger_ids=("buff_on_friendly_beast_death",),
                   description_zh="友方野獸死亡時，獲得 +2/+1。",
                   description_en="Gain +2/+1 whenever a friendly Beast dies."),
    # VAN_EX1_595
    CardDefinition("cult_master", "教派宗師", 4, 4, 2, rarity="COMMON",
                   trigger_ids=("draw_on_friendly_minion_death",),
                   description_zh="友方手下死亡後，抽一張牌。",
                   description_en="Draw a card after a friendly minion dies."),
    # VAN_tt_004
    CardDefinition("flesheating_ghoul", "食肉食屍鬼", 3, 2, 3, rarity="COMMON",
                   trigger_ids=("gain_attack_on_minion_death",),
                   description_zh="任何手下死亡時，獲得 +1 攻擊。",
                   description_en="Gain +1 Attack whenever a minion dies."),
]
