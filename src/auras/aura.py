from __future__ import annotations

from ..domain.game_state import GameState
from .classic_stat_auras import apply_classic_stat_auras
from .dynamic_minion_stats import apply_dynamic_attack


class AuraStateCheck:
    """Rebuilds derived minion values from the current board state."""

    def apply(self, state: GameState) -> None:
        for player in state.players:
            for minion in player.board:
                minion.aura_attack = 0
                minion.aura_health = 0
                minion.charge_from_aura = False

        for player in state.players:
            for source in player.board:
                apply_classic_stat_auras(state, player, source)
                if "buff_other_minions_attack_health" in source.aura_ids:
                    for target in player.board:
                        if target is not source:
                            target.aura_attack += 1
                            target.aura_health += 1
                elif "buff_other_minions_attack" in source.aura_ids:
                    for target in player.board:
                        if target is not source:
                            target.aura_attack += 1
                elif "buff_other_murlocs_attack" in source.aura_ids:
                    for owner in state.players:
                        for target in owner.board:
                            if target is not source and target.tribe == "MURLOC":
                                target.aura_attack += 1
                elif "buff_other_beasts_attack" in source.aura_ids:
                    for target in player.board:
                        if target is not source and target.tribe == "BEAST":
                            target.aura_attack += 1
                elif "buff_adjacent_attack" in source.aura_ids:
                    index = player.board.index(source)
                    for target_index in (index - 1, index + 1):
                        if 0 <= target_index < len(player.board):
                            player.board[target_index].aura_attack += 2
                elif "grant_beast_charge" in source.aura_ids:
                    for target in player.board:
                        if target.tribe == "BEAST":
                            target.charge_from_aura = True
                elif "buff_other_minions_health" in source.aura_ids:
                    for target in player.board:
                        if target is not source:
                            target.aura_health += 1

        for player in state.players:
            for minion in player.board:
                old_max = minion.max_hp
                if minion.summoning_sick:
                    # Charge from a continuous aura does not permanently
                    # remove summoning sickness when the aura disappears.
                    minion.can_attack = (minion.charge_from_aura and minion.attacks_remaining > 0
                                         and "frozen" not in minion.statuses and minion.alive)
                minion.attack = minion._base_attack + minion.buff_attack + minion.aura_attack + minion.temporary_attack
                minion.max_hp = minion._base_max_hp + minion.buff_health + minion.aura_health
                if minion.max_hp > old_max and minion.alive:
                    # A newly granted health aura increases current and max
                    # health; unchanged auras must not repeatedly restore HP.
                    minion.hp += minion.max_hp - old_max
                elif minion.max_hp < old_max:
                    # Removing a health aura caps health, it is not damage.
                    minion.hp = min(minion.hp, minion.max_hp)
                apply_dynamic_attack(minion)
            if player.hero.weapon is not None:
                player.hero.weapon.aura_attack = 2 * sum(
                    m.enraged and "enrage_weapon_attack_2" in m.aura_ids for m in player.board)


def recalculate_auras(state: GameState) -> None:
    AuraStateCheck().apply(state)
