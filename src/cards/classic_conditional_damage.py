"""Classic damage spells evaluated from the actual resolution state."""
from ..domain.card import CardDefinition
from ..effects.effect import BuffEffect, DamageEffect, DrawEffect, Effect


CLASSIC_CONDITIONAL_DAMAGE = [
    # VAN_EX1_391
    CardDefinition("slam", "猛擊", 2, 0, 0, card_class="WARRIOR", rarity="COMMON", card_type="SPELL",
                   effect_id="slam", target_rule="any_minion", description_zh="造成 2 傷害；若手下存活，抽一張牌。",
                   description_en="Deal 2 damage to a minion. Draw if it survives."),
    # VAN_EX1_408
    CardDefinition("mortal_strike", "致死打擊", 4, 0, 0, card_class="WARRIOR", rarity="RARE", card_type="SPELL",
                   effect_id="mortal_strike", target_rule="any_character",
                   description_zh="造成 4 傷害；英雄生命不超過 12 時改為 6。",
                   description_en="Deal 4 damage, or 6 if your hero has at most 12 Health."),
    # VAN_EX1_410
    CardDefinition("shield_slam", "盾牌猛擊", 1, 0, 0, card_class="WARRIOR", rarity="EPIC", card_type="SPELL",
                   effect_id="shield_slam", target_rule="any_minion", description_zh="傷害等同英雄護甲值。",
                   description_en="Deal damage to a minion equal to your Armor."),
    # VAN_EX1_578
    CardDefinition("savagery", "兇蠻", 1, 0, 0, card_class="DRUID", rarity="RARE", card_type="SPELL",
                   effect_id="savagery", target_rule="any_minion", description_zh="傷害等同英雄攻擊力。",
                   description_en="Deal damage to a minion equal to your hero's Attack."),
    # VAN_EX1_596
    CardDefinition("demonfire", "惡魔火焰", 2, 0, 0, card_class="WARLOCK", rarity="COMMON", card_type="SPELL",
                   effect_id="demonfire", target_rule="any_minion", description_zh="造成 2 傷害；友方惡魔改為 +2/+2。",
                   description_en="Deal 2 damage to a minion, or buff a friendly Demon +2/+2."),
    # VAN_EX1_607
    CardDefinition("inner_rage", "心靈之怒", 0, 0, 0, card_class="WARRIOR", rarity="COMMON", card_type="SPELL",
                   effect_id="inner_rage", target_rule="any_minion", description_zh="造成 1 傷害並使手下 +2 攻擊。",
                   description_en="Deal 1 damage to a minion and give it +2 Attack."),
]


class ConditionalDamageEffect(Effect):
    def __init__(self, player_id, card, target):
        self.player_id, self.card, self.target = player_id, card, target

    def apply(self, state):
        t = self.target
        hero = state.player(self.player_id).hero
        minion = next((m for m in state.player(t.player_id).board if m.alive and m.instance_id == t.entity_id), None)
        if t.kind.value == "minion" and minion is None:
            return []
        cid = self.card.card_id
        if cid == "demonfire" and t.player_id == self.player_id and minion.tribe == "DEMON":
            return BuffEffect(t.player_id, "minion", t.entity_id, attack=2, health=2).apply(state)
        if cid == "mortal_strike":
            amount = 6 if hero.hp <= 12 else 4
        elif cid == "shield_slam":
            amount = hero.armor
        elif cid == "savagery":
            amount = hero.attack
        elif cid == "inner_rage":
            amount = 1
        else:
            amount = 2
        events = DamageEffect(t.player_id, amount, target_kind=t.kind.value, target_id=t.entity_id,
                              source_player_id=self.player_id, source_id=self.card.instance_id,
                              spell_damage=True).apply(state)
        if minion is not None and minion.alive:
            if cid == "slam":
                events.extend(DrawEffect(self.player_id).apply(state))
            if cid == "inner_rage":
                events.extend(BuffEffect(t.player_id, "minion", t.entity_id, attack=2).apply(state))
        return events


def register_classic_conditional_damage(registry):
    for card in CLASSIC_CONDITIONAL_DAMAGE:
        registry.register(card.card_id, lambda s, p, c, t, r: [ConditionalDamageEffect(p, c, t)])
