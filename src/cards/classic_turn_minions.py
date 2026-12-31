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
    # VAN_EX1_102
    CardDefinition("demolisher", "石毀車", 3, 1, 4, tribe="MECHANICAL", rarity="RARE",
                   trigger_ids=("start_turn_random_enemy_damage_2",),
                   description_zh="己方回合開始時，對隨機敵人造成 2 傷害。",
                   description_en="At your turn start, deal 2 damage to a random enemy."),
    # VAN_EX1_341
    CardDefinition("lightwell", "光束泉", 2, 0, 5, card_class="PRIEST", rarity="RARE",
                   trigger_ids=("start_turn_heal_random_damaged",),
                   description_zh="己方回合開始時，恢復隨機受傷友方角色 3 生命。",
                   description_en="At your turn start, heal a random damaged friendly character for 3."),
    # VAN_EX1_557
    CardDefinition("nat_pagle", "納特‧帕格", 2, 0, 4, rarity="LEGENDARY",
                   trigger_ids=("start_turn_chance_draw",),
                   description_zh="己方回合開始時，50% 機率抽一張牌。",
                   description_en="At your turn start, have a 50% chance to draw a card."),
    # VAN_NEW1_021
    CardDefinition("doomsayer", "末日預言者", 2, 0, 7, rarity="EPIC",
                   trigger_ids=("start_turn_destroy_all",),
                   description_zh="己方回合開始時，摧毀全部手下。",
                   description_en="Destroy all minions at your turn start."),
    # VAN_EX1_249
    CardDefinition("baron_geddon", "迦頓男爵", 7, 7, 5, rarity="LEGENDARY",
                   trigger_ids=("end_turn_damage_all_other_2",),
                   description_zh="己方回合結束時，對所有其他角色造成 2 傷害。",
                   description_en="At your turn end, deal 2 damage to all other characters."),
    # VAN_EX1_298
    CardDefinition("ragnaros_the_firelord", "『炎魔』拉格納羅斯", 8, 8, 8, rarity="LEGENDARY",
                   initial_statuses=("cannot_attack",), trigger_ids=("end_turn_random_enemy_damage_8",),
                   description_zh="無法攻擊。己方回合結束時，對隨機敵人造成 8 傷害。",
                   description_en="Cannot attack. At your turn end, deal 8 damage to a random enemy."),
    # VAN_EX1_597
    CardDefinition("imp_master", "小鬼召喚師", 3, 1, 5, rarity="RARE",
                   trigger_ids=("end_turn_damage_self_summon_imp",),
                   description_zh="己方回合結束時，受到 1 傷害並召喚 1/1 小鬼。",
                   description_en="At your turn end, take 1 damage and summon a 1/1 Imp."),
]
