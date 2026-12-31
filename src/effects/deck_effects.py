"""Deck search and copy operations; hidden zone contents are never exposed publicly."""
from ..domain.card import CardInstance
from ..events.event import Event
from .effect import DamageEffect, DrawEffect, Effect, GenerateCardEffect, SummonEffect, SummonTokenEffect


class DrawTribeEffect(Effect):
    def __init__(self, owner, tribe, count, rng, fallback=None):
        self.owner, self.tribe, self.count, self.rng, self.fallback = owner, tribe, count, rng, fallback

    def apply(self, state):
        player = state.player(self.owner)
        events = []
        for _ in range(self.count):
            candidates = [i for i, c in enumerate(player.deck.cards)
                          if c.definition.card_type == "MINION" and c.definition.tribe == self.tribe]
            if not candidates:
                if self.fallback:
                    from ..cards.tokens import TOKEN_DEFINITIONS
                    events.extend(GenerateCardEffect(self.owner, TOKEN_DEFINITIONS[self.fallback]).apply(state))
                continue
            card = player.deck.cards.pop(self.rng.choice(candidates))
            state.note_entity_id(card.instance_id)
            received = player.hand.add(card)
            events.append(Event("card_drawn" if received else "card_burned", target_player_id=self.owner,
                                card_id=card.card_id, data={"reason": "draw_tribe"}))
        return events


class CopyOpponentDeckCardsEffect(Effect):
    def __init__(self, owner, count, rng):
        self.owner, self.count, self.rng = owner, count, rng

    def apply(self, state):
        player = state.player(self.owner)
        other = state.player(1-self.owner)
        cards = self.rng.sample(other.deck.cards, min(self.count, len(other.deck.cards)))
        events = []
        for card in cards:
            copy = CardInstance(state.allocate_entity_id(), card.definition, card.cost_delta)
            received = player.hand.add(copy)
            events.append(Event("card_copied" if received else "card_burned", target_player_id=self.owner,
                                card_id=card.card_id, data={"reason": "copy_deck"}))
        return events


class CopyOpponentDeckMinionEffect(Effect):
    def __init__(self, owner, rng):
        self.owner, self.rng = owner, rng

    def apply(self, state):
        if len(state.player(self.owner).board) >= 7:
            return []
        cards = [c for c in state.player(1-self.owner).deck.cards if c.definition.card_type == "MINION"]
        if not cards:
            return SummonTokenEffect(self.owner, "shadow_of_nothing").apply(state)
        selected = self.rng.choice(cards)
        return SummonEffect(self.owner, CardInstance(state.allocate_entity_id(), selected.definition)).apply(state)


class DrawToOpponentHandSizeEffect(Effect):
    def __init__(self, owner):
        self.owner = owner

    def apply(self, state):
        amount = max(0, len(state.player(1-self.owner).hand) - len(state.player(self.owner).hand))
        return DrawEffect(self.owner, amount).apply(state)


class DrawCostDamageEffect(Effect):
    def __init__(self, owner, source_id, target):
        self.owner, self.source_id, self.target = owner, source_id, target

    def apply(self, state):
        deck = state.player(self.owner).deck
        drawn = deck.cards[0] if deck.cards else None
        events = DrawEffect(self.owner).apply(state)
        if drawn is not None:
            t = self.target
            events.extend(DamageEffect(t.player_id, drawn.cost, target_kind=t.kind.value,
                                       target_id=t.entity_id, source_player_id=self.owner,
                                       source_id=self.source_id, spell_damage=True).apply(state))
        return events
