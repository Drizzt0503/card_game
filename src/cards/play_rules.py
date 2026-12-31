"""Rules shared by action enumeration, validation and input adapters."""
from .classic_combo_minions import combo_active
from ..targeting.target import TargetRule


def effective_target_rule(state, player_id, card):
    if not combo_active(state, player_id, card):
        return TargetRule.NO_TARGET
    return TargetRule(card.definition.target_rule)
