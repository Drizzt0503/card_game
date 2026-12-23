"""Classic spells whose target region depends on current board order."""
from ..domain.card import CardDefinition
from ..effects.composite import CompositeEffect
from ..effects.effect import DamageEffect, FreezeEffect


CLASSIC_ADJACENT_SPELLS = [
    # VAN_EX1_275
    CardDefinition("cone_of_cold", "冰錐術", 4, 0, 0, card_class="MAGE", rarity="COMMON",
                   card_type="SPELL", effect_id="cone_of_cold", target_rule="any_minion",
                   description_zh="凍結指定手下和相鄰手下，並各造成 1 點傷害。",
                   description_en="Freeze a minion and its neighbors; deal 1 damage to each."),
    # VAN_EX1_537
    CardDefinition("explosive_shot", "爆裂射擊", 5, 0, 0, card_class="HUNTER", rarity="RARE",
                   card_type="SPELL", effect_id="explosive_shot", target_rule="any_minion",
                   description_zh="對指定手下造成 5 點傷害，相鄰手下各受 2 點傷害。",
                   description_en="Deal 5 damage to a minion and 2 to each neighbor."),
]


def _neighborhood(state, target):
    board = state.player(target.player_id).board
    index = next(i for i, minion in enumerate(board) if minion.instance_id == target.entity_id)
    return board[max(0, index - 1):index + 2]


def _damage(player_id, card, target, minion, amount):
    return DamageEffect(target.player_id, amount, target_kind="minion",
                        target_id=minion.instance_id, source_player_id=player_id,
                        source_id=card.instance_id, spell_damage=True)


def _cone_of_cold(state, player_id, card, target, rng):
    neighbors = _neighborhood(state, target)
    return [CompositeEffect([
        *[FreezeEffect(target.player_id, m.instance_id) for m in neighbors],
        *[_damage(player_id, card, target, m, 1) for m in neighbors],
    ])]


def _explosive_shot(state, player_id, card, target, rng):
    return [CompositeEffect([
        _damage(player_id, card, target, m, 5 if m.instance_id == target.entity_id else 2)
        for m in _neighborhood(state, target)
    ])]


def register_classic_adjacent_spells(registry):
    registry.register("cone_of_cold", _cone_of_cold)
    registry.register("explosive_shot", _explosive_shot)
