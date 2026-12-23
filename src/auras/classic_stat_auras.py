"""Additional stat-only aura rules scoped to live board entities."""
from ..domain.game_state import GameState
from ..domain.minion import Minion
from ..domain.player_state import PlayerState


def apply_classic_stat_auras(state: GameState, owner: PlayerState, source: Minion) -> None:
    if not source.alive or not source.aura_ids:
        return
    if "grant_self_charge_with_weapon" in source.aura_ids and owner.hero.weapon is not None:
        source.charge_from_aura = True
    other_murlocs = [m for p in state.players for m in p.board
                     if m is not source and m.alive and m.tribe == "MURLOC"]
    if "self_attack_per_other_murloc" in source.aura_ids:
        source.aura_attack += len(other_murlocs)
    if "buff_all_other_murlocs_attack_health" in source.aura_ids:
        for minion in other_murlocs:
            minion.aura_attack += 2
            minion.aura_health += 1
    if "buff_other_friendly_pirates" in source.aura_ids:
        for minion in owner.board:
            if minion is not source and minion.alive and minion.tribe == "PIRATE":
                minion.aura_attack += 1
                minion.aura_health += 1
    if "buff_adjacent_attack_1" in source.aura_ids:
        index = owner.board.index(source)
        for neighbor in owner.board[max(0, index-1):index+2]:
            if neighbor is not source and neighbor.alive:
                neighbor.aura_attack += 1
