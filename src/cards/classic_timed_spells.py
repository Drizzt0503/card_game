"""Classic spells with temporary buffs and turn-bound summons."""
from ..domain.card import CardDefinition
from ..effects.effect import DrawEffect, GainArmorEffect, SummonTokenEffect, TemporaryAttackEffect
from ..effects.timed import BestialWrathEffect, CommandingShoutEffect, ConcealEffect, PowerOverwhelmingEffect


CLASSIC_TIMED_SPELLS = [
    # VAN_EX1_128
    CardDefinition("conceal","隱蔽",1,0,0,card_type="SPELL",card_class="ROGUE",rarity="COMMON",effect_id="conceal",
                   description_zh="使你的手下潛行直到你的下回合。",description_en="Give friendly minions Stealth until your next turn."),
    # VAN_EX1_316
    CardDefinition("power_overwhelming","壓倒性的力量",1,0,0,card_type="SPELL",card_class="WARLOCK",rarity="COMMON",
                   effect_id="power_overwhelming",target_rule="friendly_minion",description_zh="友方手下 +4/+4，回合結束時死亡。",
                   description_en="Give a friendly minion +4/+4; destroy it at turn end."),
    # VAN_EX1_549
    CardDefinition("bestial_wrath","狂野怒火",1,0,0,card_type="SPELL",card_class="HUNTER",rarity="EPIC",
                   effect_id="bestial_wrath",target_rule="any_beast",description_zh="一個野獸本回合 +2 攻擊且免疫。",
                   description_en="Give a Beast +2 Attack and Immune for this turn."),
    # VAN_EX1_570
    CardDefinition("bite","撕咬",4,0,0,card_type="SPELL",card_class="DRUID",rarity="RARE",effect_id="bite",
                   description_zh="英雄本回合 +4 攻擊，獲得 4 點護甲。",description_en="Gain 4 hero Attack this turn and 4 Armor."),
    # VAN_EX1_571
    CardDefinition("force_of_nature","自然之力",6,0,0,card_type="SPELL",card_class="DRUID",rarity="EPIC",effect_id="force_of_nature",
                   description_zh="召喚三個 2/2 衝鋒樹人，回合結束時死亡。",description_en="Summon three 2/2 Charge Treants that die at turn end."),
    # VAN_NEW1_036
    CardDefinition("commanding_shout","命令之吼",2,0,0,card_type="SPELL",card_class="WARRIOR",rarity="RARE",effect_id="commanding_shout",
                   description_zh="本回合友方手下的生命不會因傷害低於 1。抽一張牌。",
                   description_en="Friendly minions cannot be damaged below 1 Health this turn. Draw a card."),
]


def register_classic_timed_spells(registry):
    def force(s,p,c,t,r):
        if len(s.player(p).board)>=7:
            raise ValueError("Requires room to summon a minion")
        return [SummonTokenEffect(p,"charge_treant") for _ in range(3)]

    registry.register("conceal",lambda s,p,c,t,r:[ConcealEffect(p)])
    registry.register("power_overwhelming",lambda s,p,c,t,r:[PowerOverwhelmingEffect(t)])
    registry.register("bestial_wrath",lambda s,p,c,t,r:[BestialWrathEffect(t)])
    registry.register("bite",lambda s,p,c,t,r:[TemporaryAttackEffect(p,4),GainArmorEffect(p,4)])
    registry.register("force_of_nature",force)
    registry.register("commanding_shout",lambda s,p,c,t,r:[CommandingShoutEffect(p),DrawEffect(p)])
