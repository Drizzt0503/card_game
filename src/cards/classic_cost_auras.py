"""Classic minions with continuous card-cost modifiers."""
from ..domain.card import CardDefinition


CLASSIC_COST_AURAS = [
    # VAN_CS2_227
    CardDefinition("venture_co_mercenary", "風險投資公司雇傭兵", 5, 7, 6, rarity="COMMON",
                   aura_ids=("friendly_minions_cost_plus_3",),
                   description_zh="你的手下費用增加 3。",
                   description_en="Your minions cost 3 more."),
    # VAN_EX1_315
    CardDefinition("summoning_portal", "召喚傳送門", 4, 0, 4, card_class="WARLOCK", rarity="COMMON",
                   aura_ids=("friendly_minions_cost_minus_2_floor_1",),
                   description_zh="你的手下費用減少 2（此效果最低到 1）。",
                   description_en="Your minions cost 2 less, but not below 1 from this effect."),
    # VAN_EX1_608
    CardDefinition("sorcerers_apprentice", "巫士的學徒", 2, 3, 2, card_class="MAGE", rarity="COMMON",
                   aura_ids=("friendly_spells_cost_minus_1",),
                   description_zh="你的法術費用減少 1。",
                   description_en="Your spells cost 1 less."),
    # VAN_EX1_616
    CardDefinition("mana_wraith", "法力怨靈", 2, 2, 2, rarity="RARE",
                   aura_ids=("all_minions_cost_plus_1",),
                   description_zh="雙方手下費用增加 1。",
                   description_en="All minions cost 1 more."),
]
