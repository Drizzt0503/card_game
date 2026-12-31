"""Resolve death summons at the original board slots within a death batch."""
from ..domain.card import CardInstance
from .effect import Effect, SummonEffect
from .minion_copy import minion_definition


class DeathLayout:
    def __init__(self, board):
        self.ranks = {m.instance_id: i for i,m in enumerate(board)}

    def position(self, board, dead_id):
        rank = self.ranks[dead_id]
        return next((i for i,m in enumerate(board)
                     if self.ranks.get(m.instance_id, -1) > rank), len(board))

    def record(self, dead_id, new_id):
        self.ranks[new_id] = self.ranks[dead_id]


class DeathSlotSummonEffect(Effect):
    def __init__(self, owner, dead_id, card_id, layout=None, health=None):
        self.owner, self.dead_id, self.card_id = owner, dead_id, card_id
        self.layout, self.health = layout, health

    def apply(self, state):
        board = state.player(self.owner).board
        definition = minion_definition(self.card_id)
        if len(board) >= 7 or definition is None:
            return []
        position = self.layout.position(board,self.dead_id) if self.layout else None
        card = CardInstance(state.allocate_entity_id(),definition)
        events = SummonEffect(self.owner,card,position).apply(state)
        if events:
            if self.layout:
                self.layout.record(self.dead_id,card.instance_id)
            if self.health is not None:
                events[0].data["minion"].hp = min(self.health,definition.health)
        return events
