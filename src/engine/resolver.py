from copy import deepcopy

from ..domain.game_state import GameState
from ..auras.aura import recalculate_auras
from ..effects.effect import Effect
from ..effects.death_placement import DeathLayout
from ..events.event import Event
from ..triggers.trigger import TriggerEngine


def remove_dead_minions(state: GameState) -> list[str]:
    events: list[str] = []
    for player in state.players:
        dead = [minion for minion in player.board if not minion.alive]
        for minion in dead:
            events.append(f"{minion.name} dies")
        player.board[:] = [minion for minion in player.board if minion.alive]
    return events


def remove_dead_minions_with_events(state: GameState) -> list[Event]:
    dead = [(player.player_id, minion) for player in state.players
            for minion in player.board if not minion.alive]
    for player in state.players:
        player.board[:] = [minion for minion in player.board if minion.alive]
    # Stable original summon order, rather than board or player index.
    return [Event("minion_died", source_player_id=owner, source_id=minion.instance_id,
                  card_id=minion.card_id, data={"minion": minion})
            for owner, minion in sorted(dead, key=lambda pair: pair[1].summon_order)]


class EffectResolver:
    def __init__(self, trigger_engine: TriggerEngine | None = None):
        self.trigger_engine = trigger_engine or TriggerEngine()

    def _death_step(self, state: GameState) -> tuple[list[Event], list[Effect]]:
        layouts = {p.player_id: DeathLayout(p.board) for p in state.players}
        death_events = remove_dead_minions_with_events(state)
        recalculate_auras(state)
        effects = [effect for event in death_events
                   for effect in self.trigger_engine.process(state, event, death_layout=layouts[event.source_player_id])]
        return death_events, effects

    def resolve_deaths(self, state: GameState) -> list[Event]:
        """Process a death batch outside an effect (e.g. turn-start Corruption)."""
        death_events, effects = self._death_step(state)
        return deepcopy(death_events) + self.resolve(state, effects)

    def resolve(self, state: GameState, effects: list[Effect], deferred_summon_id: int | None = None) -> list[Event]:
        queue = list(effects)
        events: list[Event] = []
        while queue:
            effect = queue.pop(0)
            emitted = effect.apply(state)
            # A summon is subject to already-active board auras when its
            # attack value is inspected by summon triggers.
            if any(event.event_type == "minion_summoned" for event in emitted):
                recalculate_auras(state)
            events.extend(deepcopy(emitted))
            for event in emitted:
                defer = deferred_summon_id is not None and event.event_type == "minion_summoned" and event.source_id == deferred_summon_id
                queue.extend(self.trigger_engine.process(state, event, defer_after_summon=defer))
            death_events, death_effects = self._death_step(state)
            events.extend(deepcopy(death_events))
            queue.extend(death_effects)
        return events
