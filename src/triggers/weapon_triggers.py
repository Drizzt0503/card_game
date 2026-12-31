"""Weapon event reactions, guarded by the actual equipped instance."""
from ..domain.game_state import GameState
from ..domain.weapon import Weapon
from ..effects.effect import BuffEffect, Effect, ModifyWeaponEffect
from ..events.event import Event


class SwordSummonEffect(Effect):
    def __init__(self, owner: int, weapon: Weapon, summoned_id: int):
        self.owner = owner
        self.weapon = weapon
        self.summoned_id = summoned_id

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.owner)
        if player.hero.weapon is not self.weapon or self.weapon.destroyed:
            return []
        if not any(m.alive and m.instance_id == self.summoned_id for m in player.board):
            return []
        return (BuffEffect(self.owner, "minion", self.summoned_id, attack=1, health=1).apply(state)
                + ModifyWeaponEffect(self.owner, 0, durability=-1).apply(state))


class BowRevealEffect(Effect):
    def __init__(self, owner: int, weapon: Weapon):
        self.owner = owner
        self.weapon = weapon

    def apply(self, state: GameState) -> list[Event]:
        if state.player(self.owner).hero.weapon is not self.weapon or self.weapon.destroyed:
            return []
        return ModifyWeaponEffect(self.owner, 0, durability=1).apply(state)


def weapon_reactions(state: GameState, event: Event) -> list[Effect]:
    if event.event_type == "minion_summoned":
        player = state.player(event.source_player_id)
        weapon = player.hero.weapon
        if weapon is not None and weapon.weapon_id == "sword_of_justice":
            return [SwordSummonEffect(player.player_id, weapon, event.source_id)]
    elif event.event_type == "secret_revealed":
        # The June 2014 English Classic record says any revealed Secret.
        return [BowRevealEffect(player.player_id, player.hero.weapon)
                for player in state.players if player.hero.weapon is not None
                and player.hero.weapon.weapon_id == "eaglehorn_bow"]
    return []
