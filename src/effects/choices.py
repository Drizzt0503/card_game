"""Open and resolve explicit card choices without leaking hidden options."""
from ..domain.choice import PendingChoice
from ..domain.game_state import GameState
from ..events.event import Event
from .effect import Effect


class BeginTrackingEffect(Effect):
    def __init__(self, player_id: int):
        self.player_id = player_id

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.player_id)
        # Empty deck is not an attempted draw; no fatigue.
        options = tuple(player.deck.cards[:3])
        if not options:
            return []
        del player.deck.cards[:len(options)]
        for card in options:
            state.note_entity_id(card.instance_id)
        state.pending_choice = PendingChoice(self.player_id, "tracking", options)
        state.phase = "CHOICE"
        return [Event("choice_opened", source_player_id=self.player_id, amount=len(options),
                      data={"choice_kind": "tracking"})]


class ResolveChoiceEffect(Effect):
    def __init__(self, option_index: int):
        self.option_index = option_index

    def apply(self, state: GameState) -> list[Event]:
        pending = state.pending_choice
        if pending is None or pending.kind != "tracking":
            raise ValueError("Unsupported pending choice")
        card = pending.options[self.option_index]
        player = state.player(pending.player_id)
        received = player.hand.add(card)
        state.pending_choice = None
        state.phase = "ACTION"
        # Only the chosen card enters the hand; other deck cards are removed,
        # not hand-discard events (and never publicly reveal their identities).
        return [
            Event("card_drawn" if received else "card_burned", target_player_id=player.player_id,
                  card_id=card.card_id, data={"reason": "tracking"}),
            Event("choice_resolved", source_player_id=player.player_id,
                  amount=len(pending.options) - 1, data={"choice_kind": pending.kind}),
        ]
