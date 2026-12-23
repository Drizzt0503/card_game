"""Continuous effects that depend on currently damaged Health."""
from ..domain.minion import Minion


ENRAGE_ATTACK = {"enrage_attack_3": 3, "enrage_attack_5": 5, "enrage_attack_6": 6,
                 "enrage_windfury_attack_1": 1}


def apply_dynamic_attack(minion: Minion) -> None:
    if "attack_equals_health" in minion.aura_ids:
        minion.attack = minion.hp
    elif minion.enraged:
        minion.attack += sum(ENRAGE_ATTACK.get(tag, 0) for tag in minion.aura_ids)
    if "enrage_windfury_attack_1" in minion.aura_ids:
        minion.attacks_remaining = max(0, minion.attack_limit - minion.attacks_made)
        minion.can_attack = (minion.alive and (not minion.summoning_sick or minion.charge_from_aura)
                             and minion.attacks_remaining > 0 and "frozen" not in minion.statuses)
