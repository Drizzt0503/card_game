from abc import ABC, abstractmethod
import random

from ..domain.game_state import GameState
from ..domain.weapon import Weapon
from ..effects.effect import (BuffEffect, DamageEffect, DamageAllCharactersEffect, DrawEffect, Effect, GrantChargeEffect, HealAllFriendlyMinionsEffect,
                              RandomOtherFriendlyHealthBuffEffect, SummonTokenEffect, EquipWeaponEffect, RandomEnemyControlEffect)
from ..events.event import Event
from .weapon_triggers import weapon_reactions
from .health_reactions import health_reactions
from .death_listeners import death_reactions
from .play_reactions import play_reactions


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
            triggers.append(WarsongCommanderTrigger())
        if event.event_type == "healed":
            triggers.append(NorthshireClericTrigger())
        if event.event_type == "damage_dealt":
            triggers.append(DamageAttackBuffTrigger())
        if event.event_type == "turn_ended":
            triggers.append(EndTurnHealthBuffTrigger(self.rng))
        if event.event_type == "minion_died":
            triggers.append(DeathrattleTrigger(self.rng))
        for trigger in triggers:
            if trigger.matches(state, event):
                effects.extend(trigger.create_effects(state, event))
        return effects + weapon_reactions(state, event) + health_reactions(state, event) + death_reactions(state, event) + play_reactions(state, event)


class BeastSummonedTrigger(Trigger):
    def matches(self, state: GameState, event: Event) -> bool:
        minion = event.data.get("minion")
        return event.event_type == "minion_summoned" and minion is not None and minion.tribe == "BEAST"

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        player = state.player(event.source_player_id)
        count = sum(1 for minion in player.board if "draw_on_friendly_beast_summoned" in minion.trigger_ids)
        return [DrawEffect(player.player_id) for _ in range(count)]


class WarsongCommanderTrigger(Trigger):
    def matches(self, state: GameState, event: Event) -> bool:
        minion = event.data.get("minion")
        return (event.event_type == "minion_summoned" and minion is not None
                and minion.alive and minion.attack <= 3 and "charge" not in minion.statuses)

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        player = state.player(event.source_player_id)
        if any(minion.alive and minion.instance_id != event.source_id
               and "grant_charge_on_small_summon" in minion.trigger_ids
               for minion in player.board):
            return [GrantChargeEffect(player.player_id, event.source_id)]
        return []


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


class DamageAttackBuffTrigger(Trigger):
    def matches(self, state: GameState, event: Event) -> bool:
        return (event.event_type == "damage_dealt" and event.data.get("target_kind") == "minion"
                and event.amount is not None and event.amount > 0)

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        player = state.player(event.target_player_id)
        minion = next((m for m in player.board if m.instance_id == event.target_id), None)
        if minion is None or not minion.alive or "gain_3_attack_on_damage" not in minion.trigger_ids:
            return []
        return [BuffEffect(player.player_id, "minion", minion.instance_id, attack=3)]


class DeathrattleTrigger(Trigger):
    def __init__(self, rng: random.Random):
        self.rng = rng

    def matches(self, state: GameState, event: Event) -> bool:
        return event.event_type == "minion_died" and event.data.get("minion") is not None

    def create_effects(self, state: GameState, event: Event) -> list[Effect]:
        minion = event.data["minion"]
        owner = event.source_player_id
        effects = []
        if "deathrattle_draw" in minion.trigger_ids:
            effects.append(DrawEffect(owner))
        if "deathrattle_damage_enemy_hero_2" in minion.trigger_ids:
            effects.append(DamageEffect(1-owner, 2, target_kind="hero",
                                        source_player_id=owner, source_id=minion.instance_id))
        if "deathrattle_damage_all_2" in minion.trigger_ids:
            effects.append(DamageAllCharactersEffect(owner, 2, spell_damage=False,
                                                     source_id=minion.instance_id))
        token_effects = {
            "deathrattle_summon_baine": (owner, "baine_bloodhoof", 1),
            "deathrattle_summon_hyenas": (owner, "hyena", 2),
            "deathrattle_summon_damaged_golem": (owner, "damaged_golem", 1),
            "deathrattle_summon_finkle_enemy": (1-owner, "finkle_einhorn", 1),
        }
        for trigger_id in minion.trigger_ids:
            if trigger_id in token_effects:
                player_id, token_id, count = token_effects[trigger_id]
                effects.extend(SummonTokenEffect(player_id, token_id) for _ in range(count))
        if "deathrattle_ashbringer" in minion.trigger_ids:
            effects.append(EquipWeaponEffect(owner, Weapon("ashbringer", "Ashbringer", 5, 3)))
        if "deathrattle_steal_random" in minion.trigger_ids:
            effects.append(RandomEnemyControlEffect(owner, self.rng))
        return effects
