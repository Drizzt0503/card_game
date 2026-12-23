"""Seeded generation from explicitly versioned card pools."""
from ..domain.card import CardInstance
from .effect import Effect,GenerateCardEffect,SummonEffect


class SummonFromPoolEffect(Effect):
    def __init__(self,owner,card_ids,rng):
        self.owner,self.card_ids,self.rng=owner,tuple(card_ids),rng

    def apply(self,state):
        from ..cards.card_registry import CARD_REGISTRY
        if len(state.player(self.owner).board)>=7:
            return []
        definition=CARD_REGISTRY[self.rng.choice(self.card_ids)]
        return SummonEffect(self.owner,CardInstance(state.allocate_entity_id(),definition)).apply(state)


class GenerateRandomTokenEffect(Effect):
    def __init__(self,owner,token_ids,rng):
        self.owner,self.token_ids,self.rng=owner,tuple(token_ids),rng

    def apply(self,state):
        from ..cards.tokens import TOKEN_DEFINITIONS
        return GenerateCardEffect(self.owner,TOKEN_DEFINITIONS[self.rng.choice(self.token_ids)]).apply(state)
