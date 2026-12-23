"""Choose One mode metadata and pure effect construction."""
from ..domain.card import CardDefinition, ChoiceMode
from ..effects.effect import BuffEffect, DamageAllEnemyMinionsEffect, DamageEffect, DrawEffect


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
    raise ValueError("Unimplemented Choose One card")
