"""Classic continuous spell/Hero Power damage and healing modifiers."""
from ..domain.card import CardDefinition


CLASSIC_HEALING_AURAS = [
    # VAN_EX1_350
    CardDefinition("prophet_velen","預言者費倫",7,7,7,card_class="PRIEST",rarity="LEGENDARY",
                   aura_ids=("double_spell_hero_power",),description_zh="你的法術與英雄技能傷害和治療加倍。",
                   description_en="Double the damage and healing of your spells and Hero Power."),
    # VAN_EX1_591
    CardDefinition("auchenai_soulpriest","奧奇奈靈魂牧師",4,3,5,card_class="PRIEST",rarity="RARE",
                   aura_ids=("healing_deals_damage",),description_zh="你的治療效果改為傷害。",
                   description_en="Your healing effects deal damage instead."),
]
