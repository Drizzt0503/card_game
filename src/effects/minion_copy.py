"""Copy and resurrect minions without replaying Battlecries."""
from copy import deepcopy

from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..events.event import Event
from .effect import Effect, SummonEffect


def minion_definition(card_id):
    from ..cards.card_registry import CARD_REGISTRY
    from ..cards.tokens import TOKEN_DEFINITIONS
    definition = CARD_REGISTRY.get(card_id)
    if definition is None or definition.card_type != "MINION":
        definition = TOKEN_DEFINITIONS.get(card_id)
    return definition if definition is not None and definition.card_type == "MINION" else None


class CopyMinionEffect(Effect):
    """Make an independent copy of a live minion, excluding external auras."""
    def __init__(self, owner_id, source_player_id, source_id, played_card=None, position=None):
        self.owner_id, self.source_player_id, self.source_id = owner_id, source_player_id, source_id
        self.played_card, self.position = played_card, position

    def apply(self, state: GameState) -> list[Event]:
        board = state.player(self.owner_id).board
        source = next((m for m in state.player(self.source_player_id).board
                       if m.alive and m.instance_id == self.source_id), None)
        if len(board) >= 7:
            return []
        if source is None:
            return SummonEffect(self.owner_id,self.played_card,self.position).apply(state) if self.played_card else []
        copy = deepcopy(source)
        copy.instance_id = self.played_card.instance_id if self.played_card else state.allocate_entity_id()
        copy.summon_order = state.allocate_summon_order()
        copy.entered_turn = state.turn_number
        copy.attack -= copy.aura_attack
        copy.max_hp -= copy.aura_health
        copy.hp = min(copy.hp - copy.aura_health, copy.max_hp)
        copy.aura_attack = copy.aura_health = 0
        copy.charge_from_aura = False
        copy.attacks_made = 0
        copy.attacks_remaining = copy.attack_limit
        copy.summoning_sick = "charge" not in copy.statuses
        copy.can_attack = not copy.summoning_sick and copy.attacks_remaining > 0 and "frozen" not in copy.statuses
        board.insert(len(board) if self.position is None else self.position, copy)
        state.note_entity_id(copy.instance_id)
        return [Event("minion_summoned", source_player_id=self.owner_id, source_id=copy.instance_id,
                      card_id=copy.card_id, data={"minion": copy})]


class ResurrectMinionEffect(Effect):
    def __init__(self, owner_id, card_id, health):
        self.owner_id, self.card_id, self.health = owner_id, card_id, health

    def apply(self, state: GameState) -> list[Event]:
        definition = minion_definition(self.card_id)
        if definition is None or len(state.player(self.owner_id).board) >= 7:
            return []
        events = SummonEffect(self.owner_id, CardInstance(state.allocate_entity_id(), definition)).apply(state)
        if events:
            events[0].data["minion"].hp = min(self.health, definition.health)
        return events
