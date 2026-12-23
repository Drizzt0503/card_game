"""Choose One mode metadata and pure effect construction."""
from ..domain.card import CardDefinition, CardInstance, ChoiceMode
from .tokens import TOKEN_DEFINITIONS
from ..effects.effect import BuffEffect, BuffFriendlyBoardEffect, DamageAllEnemyMinionsEffect, DamageEffect, DrawEffect, HealEffect, ModifyManaEffect, SummonEffect, SummonTokenEffect
from ..effects.silence import SilenceEffect


CLASSIC_CHOOSE_ONE_CARDS = [
    # VAN_EX1_154
    CardDefinition("wrath", "憤怒", 2, 0, 0, card_class="DRUID", rarity="COMMON",
                   card_type="SPELL", effect_id="wrath",
                   description_zh="抉擇：對手下造成 3 傷害；或造成 1 傷害並抽牌。",
                   description_en="Choose: 3 damage to a minion, or 1 damage and draw.",
                   choice_modes=(ChoiceMode("造成 3 傷害", "any_minion"),
                                 ChoiceMode("造成 1 傷害並抽牌", "any_minion"))),
    # VAN_EX1_155
    CardDefinition("mark_of_nature", "自然印記", 3, 0, 0, card_class="DRUID", rarity="COMMON",
                   card_type="SPELL", effect_id="mark_of_nature",
                   description_zh="抉擇：手下 +4 攻擊，或 +4 生命及嘲諷。",
                   description_en="Choose: +4 Attack, or +4 Health and Taunt.",
                   choice_modes=(ChoiceMode("+4 攻擊", "any_minion"),
                                 ChoiceMode("+4 生命及嘲諷", "any_minion"))),
    # VAN_NEW1_007
    CardDefinition("starfall", "星殞術", 5, 0, 0, card_class="DRUID", rarity="RARE",
                   card_type="SPELL", effect_id="starfall",
                   description_zh="抉擇：對手下造成 5 傷害；或對所有敵方手下造成 2 傷害。",
                   description_en="Choose: 5 damage to one minion, or 2 to enemy minions.",
                   choice_modes=(ChoiceMode("單體 5 傷害", "any_minion"),
                                 ChoiceMode("敵方群體 2 傷害", "no_target"))),
    # VAN_EX1_160
    CardDefinition("power_of_the_wild", "野性之力", 2, 0, 0, card_class="DRUID", rarity="COMMON",
                   card_type="SPELL", effect_id="power_of_the_wild",
                   description_zh="抉擇：友方手下 +1/+1，或召喚 3/2 獵豹。",
                   description_en="Choose: Buff friendly minions +1/+1, or summon a 3/2 Panther.",
                   choice_modes=(ChoiceMode("全部友方手下 +1/+1", "no_target"),
                                 ChoiceMode("召喚 3/2 獵豹", "no_target"))),
    # VAN_EX1_164
    CardDefinition("nourish", "滋補術", 5, 0, 0, card_class="DRUID", rarity="RARE",
                   card_type="SPELL", effect_id="nourish",
                   description_zh="抉擇：獲得 2 顆法力水晶，或抽 3 張牌。",
                   description_en="Choose: Gain 2 Mana Crystals, or draw 3 cards.",
                   choice_modes=(ChoiceMode("獲得 2 顆滿水晶", "no_target"),
                                 ChoiceMode("抽 3 張牌", "no_target"))),
    # VAN_EX1_166
    CardDefinition("keeper_of_the_grove", "森林看守者", 4, 2, 4, card_class="DRUID", rarity="RARE",
                   effect_id="keeper_of_the_grove",
                   description_zh="抉擇：造成 2 點傷害，或沉默一個手下。",
                   description_en="Choose: Deal 2 damage, or silence a minion.",
                   choice_modes=(ChoiceMode("造成 2 傷害", "any_character"),
                                 ChoiceMode("沉默手下", "any_minion"))),
    # VAN_EX1_178
    CardDefinition("ancient_of_war", "戰爭古樹", 7, 5, 5, card_class="DRUID", rarity="EPIC",
                   effect_id="ancient_of_war",
                   description_zh="抉擇：+5 攻擊，或 +5 生命與嘲諷。",
                   description_en="Choose: +5 Attack, or +5 Health and Taunt.",
                   choice_modes=(ChoiceMode("+5 攻擊", "no_target"),
                                 ChoiceMode("+5 生命及嘲諷", "no_target"))),
    # VAN_NEW1_008
    CardDefinition("ancient_of_lore", "知識古樹", 7, 5, 5, card_class="DRUID", rarity="EPIC",
                   effect_id="ancient_of_lore",
                   description_zh="抉擇：抽 2 張牌，或恢復 5 點生命。",
                   description_en="Choose: Draw two cards, or heal for 5.",
                   choice_modes=(ChoiceMode("抽 2 張牌", "no_target"),
                                 ChoiceMode("恢復 5 生命", "any_character"))),
    # VAN_EX1_573
    CardDefinition("cenarius", "塞納留斯", 9, 5, 8, card_class="DRUID", rarity="LEGENDARY",
                   effect_id="cenarius", description_zh="抉擇：其他友方手下 +2/+2，或召喚兩個 2/2 嘲諷樹人。",
                   description_en="Choose: Buff other friendly minions +2/+2, or summon two 2/2 Taunt Treants.",
                   choice_modes=(ChoiceMode("其他友方手下 +2/+2", "no_target"),
                                 ChoiceMode("召喚兩個樹人", "no_target"))),

    # VAN_EX1_165
    CardDefinition("druid_of_the_claw","利爪德魯伊",5,4,4,card_class="DRUID",rarity="COMMON",effect_id="druid_of_the_claw",
                   description_zh="抉擇：4/4 衝鋒形態，或 4/6 嘲諷形態。",
                   description_en="Choose: 4/4 Charge form or 4/6 Taunt form.",
                   choice_modes=(ChoiceMode("衝鋒", "no_target"), ChoiceMode("嘲諷", "no_target"))),

]


def build_choose_one_effects(state, player_id, card, target, choice_index, position):
    if type(choice_index) is not int or not 0 <= choice_index < len(card.definition.choice_modes):
        raise ValueError("Invalid Choose One mode")

    def damage(amount):
        return DamageEffect(target.player_id, amount, target_kind="minion",
                            target_id=target.entity_id, source_player_id=player_id,
                            source_id=card.instance_id, spell_damage=True)

    if card.card_id == "wrath":
        return [damage(3)] if choice_index == 0 else [damage(1), DrawEffect(player_id)]
    if card.card_id == "mark_of_nature":
        return [BuffEffect(target.player_id, "minion", target.entity_id, attack=4)] if choice_index == 0 else [
            BuffEffect(target.player_id, "minion", target.entity_id, health=4, status="taunt")]
    if card.card_id == "starfall":
        return [damage(5)] if choice_index == 0 else [DamageAllEnemyMinionsEffect(player_id, 2)]
    if card.card_id == "power_of_the_wild":
        if choice_index == 0:
            return [BuffFriendlyBoardEffect(player_id, attack=1, health=1)]
        if len(state.player(player_id).board) >= 7:
            raise ValueError("Requires room to summon a minion")
        return [SummonTokenEffect(player_id, "panther")]
    if card.card_id == "nourish":
        return [ModifyManaEffect(player_id, 2, maximum=True, fill=True)] if choice_index == 0 else [DrawEffect(player_id, 3)]
    if card.card_id == "keeper_of_the_grove":
        effects = [SummonEffect(player_id, card, position)]
        if target is not None:
            effects.append(DamageEffect(target.player_id, 2, target_kind=target.kind.value,
                                        target_id=target.entity_id, source_player_id=player_id,
                                        source_id=card.instance_id) if choice_index == 0
                           else SilenceEffect(target.player_id, target.entity_id))
        return effects
    if card.card_id == "druid_of_the_claw":
        definition = TOKEN_DEFINITIONS["druid_claw_cat" if choice_index == 0 else "druid_claw_bear"]
        return [SummonEffect(player_id, CardInstance(card.instance_id, definition), position)]
    if card.card_id == "cenarius":
        effects = [SummonEffect(player_id, card, position)]
        if choice_index == 0:
            effects.append(BuffFriendlyBoardEffect(player_id, attack=2, health=2, exclude_id=card.instance_id))
        else:
            effects.extend(SummonTokenEffect(player_id, "taunt_treant", card.instance_id, left=left)
                           for left in (False, True))
        return effects
    if card.card_id == "ancient_of_war":
        effect = (BuffEffect(player_id, "minion", card.instance_id, attack=5) if choice_index == 0
                  else BuffEffect(player_id, "minion", card.instance_id, health=5, status="taunt"))
        return [SummonEffect(player_id, card, position), effect]
    if card.card_id == "ancient_of_lore":
        effect = (DrawEffect(player_id, 2) if choice_index == 0
                  else HealEffect(target.player_id, 5, target.kind.value, target.entity_id, source_player_id=player_id, source_id=card.instance_id))
        return [SummonEffect(player_id, card, position), effect]
    raise ValueError("Unimplemented Choose One card")
