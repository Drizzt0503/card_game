from abc import ABC, abstractmethod
import random

from ..domain.game_state import GameState
from ..effects.effect import (DrawEffect, Effect, HealAllFriendlyMinionsEffect,
                              RandomOtherFriendlyHealthBuffEffect)
from ..events.event import Event


class Trigger(ABC):
    @abstractmethod
    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        """Return follow-up effects when this trigger matches the event."""

    def matches(self, state: GameState, event: Event) -> bool:
        return False


class TriggerEngine:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng if rng is not None else random.Random()

    def process(self, state: GameState, event: Event) -> list[Effect]:
        effects: list[Effect] = []
        triggers = list(state.triggers)
        if event.event_type == "minion_summoned":
            triggers.append(BeastSummonedTrigger())
        if event.event_type == "healed":
            triggers.append(NorthshireClericTrigger())
        if event.event_type == "turn_ended":
            triggers.append(EndTurnHealthBuffTrigger(self.rng))
        for trigger in triggers:
            if trigger.matches(state, event):
                effects.extend(trigger.create_effects(state, event))
        return effects


class BeastSummonedTrigger(Trigger):
    def matches(self, state: GameState, event: Event) -> bool:
        minion = event.data.get("minion")
        return event.event_type == "minion_summoned" and minion is not None and minion.tribe == "BEAST"

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        player = state.player(event.source_player_id)
        count = sum(1 for minion in player.board if "draw_on_friendly_beast_summoned" in minion.trigger_ids)
        return [DrawEffect(player.player_id) for _ in range(count)]


class NorthshireClericTrigger(Trigger):
    def matches(self, state: GameState, event: Event) -> bool:
        return (event.event_type == "healed" and event.data.get("target_kind") == "minion"
                and event.amount is not None and event.amount > 0)

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        return [
            DrawEffect(player.player_id)
            for player in state.players
            for minion in player.board
            if minion.alive and "draw_on_minion_healed" in minion.trigger_ids
        ]


class EndTurnHealthBuffTrigger(Trigger):
    def __init__(self, rng: random.Random):
        self.rng = rng

    def matches(self, state: GameState, event: Event) -> bool:
        return event.event_type == "turn_ended"

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        player = state.player(event.source_player_id)
        effects = []
        for minion in player.board:
            if not minion.alive:
                continue
            if "end_turn_buff_random_other_health" in minion.trigger_ids:
                effects.append(RandomOtherFriendlyHealthBuffEffect(
                    player.player_id, minion.instance_id, 1, self.rng))
            if "end_turn_heal_friendly_minions" in minion.trigger_ids:
                effects.append(HealAllFriendlyMinionsEffect(
                    player.player_id, 1, source_id=minion.instance_id))
        return effects
