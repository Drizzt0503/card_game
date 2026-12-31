"""Classic minions listening to other summons."""
from ..domain.card import CardDefinition


CLASSIC_SUMMON_LISTENERS = [
    # VAN_EX1_509
    CardDefinition("murloc_tidecaller", "魚人招潮者", 1, 1, 2, tribe="MURLOC", rarity="RARE",
                   trigger_ids=("gain_attack_on_other_murloc_summon",),
                   description_zh="其他魚人召喚時，獲得 +1 攻擊。",
                   description_en="Gain +1 Attack whenever another Murloc is summoned."),
    # VAN_NEW1_019
    CardDefinition("knife_juggler", "飛刀手", 2, 3, 2, rarity="RARE",
                   trigger_ids=("damage_random_enemy_on_other_friendly_summon",),
                   description_zh="召喚其他友方手下後，對隨機敵人造成 1 傷害。",
                   description_en="After another friendly minion is summoned, deal 1 damage to a random enemy."),
]
