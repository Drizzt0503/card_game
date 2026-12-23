import random
from dataclasses import dataclass
from copy import deepcopy

from ..actions.action import Action, AttackAction, EndTurnAction, MulliganAction, PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..domain.game_state import GameState
from ..effects.effect import DamageEffect, DrawEffect, Effect, EndTurnEffect
from ..triggers.trigger import TriggerEngine
from ..domain.minion import Minion
from ..events.event import Event
from ..auras.aura import recalculate_auras
from ..heroes.hero_powers import hero_power_for
from . import rules
from .resolver import EffectResolver, remove_dead_minions_with_events
from .opening import deal_opening_hands, grant_coin, replace_opening_cards
from .validation import ActionValidation, InvalidAction, prepare_action, validate_action


@dataclass(frozen=True)
class EngineActionResult:
    logs: tuple[str, ...]
    events: tuple[Event, ...]


class GameEngine:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.effect_resolver = EffectResolver(TriggerEngine(self.rng))

    def prepare_opening(self, state: GameState) -> None:
        if state.phase != "ACTION" or state.game_over or state.turn_number != 1 or any(
            player.max_mana or len(player.hand) for player in state.players
        ):
            raise InvalidAction("牌局已經開始")
        deal_opening_hands(state)
        state.opening_first_player_id = state.current_player_id
        state.phase = "MULLIGAN"

    def start(self, state: GameState) -> list[str]:
        """Start immediately with both players keeping their opening cards."""
        self.prepare_opening(state)
        events = self.apply_action(state, MulliganAction())
        events.extend(self.apply_action(state, MulliganAction()))
        return events

    def _mulligan(self, state: GameState, action: MulliganAction, stream: list[Event]) -> list[str]:
        first = state.opening_first_player_id
        if first is None:
            raise InvalidAction("開局尚未初始化")
        player = state.current_player
        try:
            replace_opening_cards(player, action.hand_indices, self.rng)
        except ValueError as error:
            raise InvalidAction(str(error)) from None
        stream.append(Event("mulligan_completed", source_player_id=player.player_id,
                            amount=len(action.hand_indices)))
        logs = [f"{player.name} 更換 {len(action.hand_indices)} 張起手牌"]
        if player.player_id == first:
            state.current_player_id = 1 - first
        else:
            grant_coin(state, player)
            stream.append(Event("coin_granted", target_player_id=player.player_id, card_id="the_coin"))
            state.current_player_id = first
            state.phase = "ACTION"
            state.opening_first_player_id = None
            logs.extend(self._start_turn(state, first, stream))
            self._check_game_over(state, stream)
        return logs

    def validate_action(self, state: GameState, action: Action) -> ActionValidation:
        return validate_action(state, action)

    def apply_action(self, state: GameState, action: Action) -> list[str]:
        """Compatibility entry point for the existing CLI."""
        return list(self.apply_action_with_events(state, action).logs)

    def apply_action_with_events(self, state: GameState, action: Action) -> EngineActionResult:
        prepared = prepare_action(state, action, self.rng)
        stream: list[Event] = []
        if isinstance(action, MulliganAction):
            logs = self._mulligan(state, action, stream)
        else:
            if isinstance(action, PlayCardAction):
                logs = self._play_card(state, action, prepared.effects, stream)
            elif isinstance(action, AttackAction):
                logs = self._attack(state, action, prepared.attack_target, stream)
            elif isinstance(action, HeroAttackAction):
                logs = self._hero_attack(state, prepared.attack_target, stream)
            elif isinstance(action, HeroPowerAction):
                logs = self._hero_power(state, prepared.effects, stream)
            elif isinstance(action, EndTurnAction):
                logs = self._end_turn(state, stream)
            else:
                raise InvalidAction("不支援的 Action")
            logs.extend(self._remove_dead_minions(state, stream))
            recalculate_auras(state)
            self._check_game_over(state, stream)
        return EngineActionResult(tuple(logs), tuple(stream))

    def _resolve(self, state: GameState, effects: list[Effect], stream: list[Event]) -> list[Event]:
        events = self.effect_resolver.resolve(state, effects)
        stream.extend(events)
        return events

    @staticmethod
    def _remove_dead_minions(state: GameState, stream: list[Event]) -> list[str]:
        events = remove_dead_minions_with_events(state)
        stream.extend(deepcopy(events))
        return [f"{event.data['minion'].name} dies" for event in events]

    def _play_card(self, state: GameState, action: PlayCardAction, effects: list[Effect], stream: list[Event]) -> list[str]:
        player = state.current_player
        card = player.hand.cards[action.hand_index]
        state.note_entity_id(card.instance_id)
        player.hand.remove(action.hand_index)
        player.mana -= card.cost
        stream.append(Event(
            "card_played", source_player_id=player.player_id, source_id=card.instance_id,
            target_player_id=action.target.player_id if action.target else None,
            target_id=action.target.entity_id if action.target else None,
            card_id=card.card_id, amount=card.cost,
        ))
        if card.definition.overload:
            player.overload_pending += card.definition.overload
            stream.append(Event("overload_queued", source_player_id=player.player_id,
                                amount=card.definition.overload))
        effect_events = self._resolve(state, effects, stream)
        if card.definition.card_type == "MINION":
            result = f"{player.name} 打出 {card.name} ({card.definition.attack}/{card.definition.health})"
        else:
            result = f"{player.name} 打出 {card.name}"
        return [result] + self._draw_logs(state, effect_events)

    @staticmethod
    def _draw_logs(state: GameState, effect_events: list[Event]) -> list[str]:
        logs = []
        for event in effect_events:
            if event.event_type == "card_drawn":
                logs.append(f"{state.player(event.target_player_id).name} 抽了一張牌")
            elif event.event_type == "card_burned":
                logs.append(f"{state.player(event.target_player_id).name} 手牌已滿，失去一張牌")
            elif event.event_type == "fatigue_damage":
                logs.append(f"{state.player(event.target_player_id).name} 受到 {event.amount} 點疲勞傷害")
        return logs

    def _attack(self, state: GameState, action: AttackAction, target: Minion | None, stream: list[Event]) -> list[str]:
        player = state.current_player
        enemy = state.opponent
        attacker = player.board[action.attacker_index]
        stream.append(Event("attack_declared", source_player_id=player.player_id,
                            source_id=attacker.instance_id, target_player_id=enemy.player_id,
                            target_id=target.instance_id if target else None,
                            data={"source_kind": "minion", "target_kind": "minion" if target else "hero"}))
        if "stealth" in attacker.statuses:
            attacker.statuses.remove("stealth")
            stream.append(Event("stealth_lost", target_player_id=player.player_id,
                                target_id=attacker.instance_id))
        if target is None:
            damage_events = self._resolve(state, [DamageEffect(
                enemy.player_id,
                attacker.attack,
                target_kind="hero",
                source_player_id=player.player_id,
                source_id=attacker.instance_id,
            )], stream)
            if enemy.hero.alive and "freeze_attack_target" in attacker.attack_trigger_ids and any(
                event.event_type == "damage_dealt" and event.source_id == attacker.instance_id
                and event.target_player_id == enemy.player_id and event.target_id is None
                for event in damage_events
            ):
                enemy.hero.statuses.add("frozen")
                stream.append(Event("frozen", target_player_id=enemy.player_id))
            events = [f"{attacker.name} 攻擊敵方英雄，造成 {attacker.attack} 點傷害"]
        else:
            target_attack = target.attack
            damage_events = self._resolve(state, [
                DamageEffect(
                    enemy.player_id,
                    attacker.attack,
                    target_kind="minion",
                    target_id=target.instance_id,
                    source_player_id=player.player_id,
                    source_id=attacker.instance_id,
                ),
                DamageEffect(
                    player.player_id,
                    target_attack,
                    target_kind="minion",
                    target_id=attacker.instance_id,
                    source_player_id=enemy.player_id,
                    source_id=target.instance_id,
                ),
            ], stream)
            if target.alive and "freeze_attack_target" in attacker.attack_trigger_ids and any(
                event.event_type == "damage_dealt" and event.source_id == attacker.instance_id
                and event.target_id == target.instance_id for event in damage_events
            ):
                target.statuses.add("frozen")
                target.can_attack = False
                stream.append(Event("frozen", target_player_id=enemy.player_id, target_id=target.instance_id))
            events = [f"{attacker.name} 與 {target.name} 互相造成傷害"]
        attacker.attacks_made += 1
        attacker.attacks_remaining = max(0, attacker.attack_limit - attacker.attacks_made)
        attacker.can_attack = attacker.attacks_remaining > 0
        return events

    def _end_turn(self, state: GameState, stream: list[Event]) -> list[str]:
        ending_player = state.current_player
        if ending_player.hero.temporary_attack:
            stream.append(Event("temporary_attack_expired", target_player_id=ending_player.player_id,
                                amount=ending_player.hero.temporary_attack))
            ending_player.hero.temporary_attack = 0
        # Expire turn-bound attack on either board, even if a minion changed
        # controller since receiving the buff.
        for player in state.players:
            for minion in player.board:
                if minion.temporary_attack:
                    stream.append(Event("temporary_attack_expired", target_player_id=player.player_id,
                                        target_id=minion.instance_id, amount=minion.temporary_attack))
                    minion.attack -= minion.temporary_attack
                    minion.temporary_attack = 0
        ending_player.overload_locked = 0
        end_events = self._resolve(state, [EndTurnEffect(ending_player.player_id)], stream)
        end_logs = self._draw_logs(state, end_events)
        # End-of-turn triggers can produce fatigue; do not begin another turn
        # if a hero has already died. The outer action finalizes the outcome.
        if not all(player.alive for player in state.players):
            return end_logs
        state.current_player_id = 1 - state.current_player_id
        state.turn_number += 1
        return end_logs + self._start_turn(state, state.current_player_id, stream)

    def _hero_attack(self, state: GameState, target: Minion | None, stream: list[Event]) -> list[str]:
        player = state.current_player
        enemy = state.opponent
        hero = player.hero
        stream.append(Event("attack_declared", source_player_id=player.player_id,
                            target_player_id=enemy.player_id,
                            target_id=target.instance_id if target else None,
                            data={"source_kind": "hero", "target_kind": "minion" if target else "hero"}))
        if target is None:
            self._resolve(state, [DamageEffect(
                enemy.player_id,
                hero.attack,
                target_kind="hero",
                source_player_id=player.player_id,
            )], stream)
            events = [f"{player.name} 的 Hero 攻擊敵方 Hero，造成 {hero.attack} 點傷害"]
        else:
            target_attack = target.attack
            self._resolve(state, [
                DamageEffect(
                    enemy.player_id,
                    hero.attack,
                    target_kind="minion",
                    target_id=target.instance_id,
                    source_player_id=player.player_id,
                ),
                DamageEffect(
                    player.player_id,
                    target_attack,
                    target_kind="hero",
                    source_player_id=enemy.player_id,
                    source_id=target.instance_id,
                ),
            ], stream)
            events = [f"{player.name} 的 Hero 攻擊 {target.name}，互相造成傷害"]

        hero.hero_attack_used = True
        if hero.weapon is not None:
            hero.weapon.lose_durability()
            weapon = hero.weapon
            stream.append(Event("weapon_durability_changed", target_player_id=player.player_id,
                                amount=weapon.durability, data={"weapon_id": weapon.weapon_id}))
            if hero.weapon.destroyed:
                stream.append(Event("weapon_destroyed", target_player_id=player.player_id,
                                    data={"weapon_id": weapon.weapon_id}))
                hero.weapon = None
        return events

    def _start_turn(self, state: GameState, player_id: int, stream: list[Event]) -> list[str]:
        player = state.player(player_id)
        # Corruption follows the target, even if its controller changes.
        # Resolve at the spell caster's next turn, not the target owner's.
        for owner in state.players:
            for minion in owner.board:
                if player_id in minion.corrupted_by:
                    minion.hp = 0
        death_logs = self._remove_dead_minions(state, stream)
        player.max_mana = min(rules.MAX_MANA, player.max_mana + 1)
        player.overload_locked = min(player.max_mana, player.overload_pending)
        player.overload_pending = 0
        player.mana = player.max_mana - player.overload_locked
        player.hero.hero_power_used = False
        player.hero.hero_attack_used = False
        player.hero.temporary_attack = 0
        if "frozen" in player.hero.statuses:
            player.hero.statuses.remove("frozen")
            player.hero.hero_attack_used = True
        stream.append(Event("turn_started", source_player_id=player_id,
                            data={"turn_number": state.turn_number, "mana": player.mana}))
        if player.overload_locked:
            stream.append(Event("overload_locked", target_player_id=player_id, amount=player.overload_locked))
        draw_events = self._resolve(state, [DrawEffect(player_id)], stream)
        for minion in player.board:
            minion.attacks_made = 0
            if "frozen" in minion.statuses:
                minion.statuses.remove("frozen")
                minion.can_attack = False
                minion.attacks_remaining = 0
            else:
                minion.can_attack = True
                minion.attacks_remaining = minion.attack_limit
        return death_logs + [f"{player.name} 的回合開始：Mana {player.mana}/{player.max_mana}"] + self._draw_logs(state, draw_events)

    def _hero_power(self, state: GameState, effects: list[Effect], stream: list[Event]) -> list[str]:
        player = state.current_player
        definition = hero_power_for(player.player_class)
        player.mana -= definition.cost
        player.hero.hero_power_used = True
        stream.append(Event("hero_power_used", source_player_id=player.player_id,
                            amount=definition.cost, data={"power_id": definition.power_id}))
        effect_events = self._resolve(state, effects, stream)
        return [f"{player.name} 使用英雄技能：{definition.name}"] + self._draw_logs(state, effect_events)

    def _check_game_over(self, state: GameState, stream: list[Event]) -> None:
        survivors = [player.player_id for player in state.players if player.alive]
        if len(survivors) == len(state.players):
            return
        state.winner_id = survivors[0] if len(survivors) == 1 else None
        state.phase = "GAME_OVER"
        for player in state.players:
            if not player.alive:
                stream.append(Event("hero_died", target_player_id=player.player_id))
        stream.append(Event("game_over", data={"winner_id": state.winner_id}))
