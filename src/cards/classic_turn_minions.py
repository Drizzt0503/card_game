"""Classic minions triggered by turn boundaries."""
from ..domain.card import CardDefinition


CLASSIC_TURN_MINIONS = [
    # VAN_EX1_004
    CardDefinition("young_priestess", "年輕的女牧師", 1, 2, 1, rarity="RARE",
                   trigger_ids=("end_turn_buff_random_other_health",),
                   description_zh="己方回合結束時，另一個隨機友方手下 +1 生命。",
                   description_en="At your turn end, another random friendly minion gains +1 Health."),
    # VAN_EX1_575
    CardDefinition("mana_tide_totem", "法力之潮圖騰", 3, 0, 3, tribe="TOTEM", card_class="SHAMAN", rarity="RARE",
                   trigger_ids=("end_turn_draw",),
                   description_zh="己方回合結束時抽一張牌。",
                   description_en="Draw a card at your turn end."),
    # VAN_NEW1_037
    CardDefinition("master_swordsmith", "劍類鍛造大師", 2, 1, 3, rarity="RARE",
                   trigger_ids=("end_turn_buff_random_other_attack",),
                   description_zh="己方回合結束時，另一個隨機友方手下 +1 攻擊。",
                   description_en="At your turn end, another random friendly minion gains +1 Attack."),
    # VAN_NEW1_038
    CardDefinition("gruul", "戈魯爾", 8, 7, 7, rarity="LEGENDARY",
                   trigger_ids=("every_end_turn_buff_self",),
                   description_zh="每個回合結束時獲得 +1/+1。",
                   description_en="Gain +1/+1 at the end of each turn."),
    # VAN_NEW1_040
    CardDefinition("hogger", "霍格", 6, 4, 4, rarity="LEGENDARY",
                   trigger_ids=("end_turn_summon_gnoll",),
                   description_zh="己方回合結束時召喚 2/2 嘲諷豺狼人。",
                   description_en="Summon a 2/2 Taunt Gnoll at your turn end."),
]
