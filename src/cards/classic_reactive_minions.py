"""Classic minions reacting to health change events."""
from ..domain.card import CardDefinition


CLASSIC_REACTIVE_MINIONS = [
    # VAN_EX1_001
    CardDefinition("lightwarden", "護光者", 1, 1, 2, rarity="RARE",
                   trigger_ids=("gain_2_attack_on_character_healed",),
                   description_zh="每當一個角色受到治療，獲得 +2 攻擊。",
                   description_en="Gain +2 Attack whenever a character is healed."),
    # VAN_EX1_007
    CardDefinition("acolyte_of_pain", "苦痛侍僧", 3, 1, 3, rarity="COMMON",
                   trigger_ids=("draw_on_self_damage",),
                   description_zh="每當受到傷害，抽一張牌。",
                   description_en="Draw a card whenever this minion takes damage."),
    # VAN_EX1_402
    CardDefinition("armorsmith", "護甲鍛造師", 2, 1, 4, card_class="WARRIOR", rarity="RARE",
                   trigger_ids=("armor_on_friendly_minion_damage",),
                   description_zh="友方手下每次受到傷害，獲得 1 護甲。",
                   description_en="Gain 1 Armor whenever a friendly minion takes damage."),
    # VAN_EX1_604
    CardDefinition("frothing_berserker", "白沫狂戰士", 3, 2, 4, card_class="WARRIOR", rarity="RARE",
                   trigger_ids=("gain_1_attack_on_any_minion_damage",),
                   description_zh="任何手下每次受到傷害，獲得 +1 攻擊。",
                   description_en="Gain +1 Attack whenever any minion takes damage."),
]
