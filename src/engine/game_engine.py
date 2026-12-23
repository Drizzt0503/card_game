from ..effects.timed import ExpireConcealEffect, ExpireTurnEffects, ReturnQueuedSpellsEffect
from ..effects.control import ReturnTemporaryControlEffect
from ..triggers.attack_reactions import attack_reactions
import random
from dataclasses import dataclass

from ..actions.action import Action, AttackAction, ChoiceAction, EndTurnAction, MulliganAction, PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..domain.game_state import GameState
from ..effects.effect import DrawEffect, Effect, EndTurnEffect, ThawEffect, HealEffect
from ..effects.combat import CombatDamageEffect
from ..cards.card_effects import build_play_effects
from ..secrets.engine import AttackContext, SecretEngine, attack_participants_alive, is_secret
from ..targeting.target import TargetKind, TargetRef
from ..triggers.trigger import TriggerEngine
from ..domain.minion import Minion
from ..events.event import Event
from ..auras.aura import recalculate_auras
from ..auras.card_cost import effective_card_cost
from ..heroes.hero_powers import hero_power_for
from . import rules
from .resolver import EffectResolver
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
        self.secret_engine = SecretEngine()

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
            if isinstance(action, ChoiceAction):
                events = self._resolve(state, prepared.effects, stream)
                if state.phase == "ACTION" and state.pending_spell_resolution is not None:
                    caster = state.pending_spell_resolution
                    state.pending_spell_resolution = None
                    events.extend(self._finish_spell(state, caster, stream))
                logs = self._draw_logs(state, events)
            elif isinstance(action, PlayCardAction):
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

    def _resolve(self, state: GameState, effects: list[Effect], stream: list[Event], deferred_summon_id: int | None = None) -> list[Event]:
        events = self.effect_resolver.resolve(state, effects, deferred_summon_id)
        stream.extend(events)
        return events

    def _remove_dead_minions(self, state: GameState, stream: list[Event]) -> list[str]:
        events = self.effect_resolver.resolve_deaths(state)
        stream.extend(events)
        return ([f"{event.data['minion'].name} dies" for event in events
                 if event.event_type == "minion_died"] + self._secret_logs(events) + self._draw_logs(state, events))

    def _play_card(self, state: GameState, action: PlayCardAction, effects: list[Effect], stream: list[Event]) -> list[str]:
        player = state.current_player
        card = player.hand.cards[action.hand_index]
        state.note_entity_id(card.instance_id)
        paid_cost = effective_card_cost(state, player.player_id, card)
        player.hand.remove(action.hand_index)
        player.mana -= paid_cost
        if card.definition.card_type == "MINION":
            player.minions_played_this_turn += 1
        if card.definition.card_type == "SPELL":
            player.next_spell_discount = 0
            if is_secret(card.card_id):
                player.next_secret_free = False
        # The effect plan and any redirected spell use the prior card count,
        # so a Combo card cannot enable its own Combo.
        secret = is_secret(card.card_id)
        counter = (self.secret_engine.counter_spell(state, player.player_id)
                   if card.definition.card_type == "SPELL" else [])
        play_data = {"card_type": card.definition.card_type, "overload": card.definition.overload,
                     "countered": bool(counter)}
        if action.choice_index is not None:
            play_data["choice_index"] = action.choice_index
        play_event = Event(
            "secret_played" if secret else "card_played", source_player_id=player.player_id, source_id=card.instance_id,
            target_player_id=action.target.player_id if action.target else None,
            target_id=action.target.entity_id if action.target else None,
            card_id=card.card_id, amount=paid_cost,
            data=play_data,
        )
        stream.append(play_event)
        if counter:
            player.cards_played_this_turn += 1
            reaction_events = self._resolve(state, counter, stream)
            stream.append(Event("card_countered", source_player_id=player.player_id,
                                source_id=card.instance_id, card_id=card.card_id))
            # A card was paid/played but its spell text and Overload never resolve.
            play_effects = self.effect_resolver.trigger_engine.process(state, play_event)
            reaction_events.extend(self._resolve(state, play_effects, stream))
            return [f"{player.name} 的 {card.name} 被反制"] + self._secret_logs(reaction_events) + self._draw_logs(state, reaction_events)
        effect_events = []
        if card.definition.card_type == "SPELL":
            redirect = self.secret_engine.redirect_spell(state, player.player_id, action.target)
            if redirect:
                redirected_events = self._resolve(state, redirect, stream)
                effect_events.extend(redirected_events)
                summoned = next((e for e in redirected_events
                                 if e.event_type == "minion_summoned" and e.card_id == "spellbender_token"), None)
                if summoned is not None:
                    new_target = TargetRef(TargetKind.MINION, summoned.source_player_id, summoned.source_id)
                    stream.append(Event("spell_redirected", source_player_id=player.player_id,
                                        source_id=card.instance_id, target_player_id=new_target.player_id,
                                        target_id=new_target.entity_id, card_id=card.card_id))
                    if any(m.alive and m.instance_id == new_target.entity_id for m in state.player(new_target.player_id).board):
                        effects = build_play_effects(state, player.player_id, card, new_target, self.rng,
                                                      action.position, action.choice_index, validate_target=False)
                    else:
                        effects = []
        player.cards_played_this_turn += 1
        if card.definition.overload:
            player.overload_pending += card.definition.overload
            stream.append(Event("overload_queued", source_player_id=player.player_id,
                                amount=card.definition.overload))
        pre_effects = self.effect_resolver.trigger_engine.process(state, play_event)
        # Reserve the actual played minion on the board before card-play
        # summons such as Illidan, then run its Battlecry. The new minion
        # cannot trigger its own card-play event.
        if card.definition.card_type == "MINION" and effects:
            effect_events.extend(self._resolve(state, effects[:1], stream, deferred_summon_id=card.instance_id))
            effects = effects[1:]
        effect_events.extend(self._resolve(state, pre_effects, stream))
        effect_events.extend(self._resolve(state, effects, stream))
        if card.definition.card_type == "SPELL":
            if state.phase == "CHOICE":
                state.pending_spell_resolution = player.player_id
            else:
                effect_events.extend(self._finish_spell(state, player.player_id, stream))
        if card.definition.card_type == "MINION":
            played = TargetRef(TargetKind.MINION, player.player_id, card.instance_id)
            reactions = (self.secret_engine.after_jaraxxus_play(state,player.player_id)
                         if card.card_id=="lord_jaraxxus" and any(e.event_type=="hero_replaced" for e in effect_events)
                         else self.secret_engine.after_minion_play(state, played))
            for reaction in reactions:
                effect_events.extend(self._resolve(state, reaction, stream))
            # The played minion's own late summon phase is separate from
            # placement: Mirror Entity observes the Battlecry result without
            # Sword of Justice, and Knife Juggler follows the Battlecry.
            initial_summon = next((e for e in effect_events if e.event_type=="minion_summoned" and e.source_id==card.instance_id),None)
            if initial_summon is not None and all(p.alive for p in state.players):
                effect_events.extend(self._resolve(state,self.effect_resolver.trigger_engine.after_played_summon(state,initial_summon),stream))
            result = f"{player.name} 打出 {card.name} ({card.definition.attack}/{card.definition.health})"
        elif secret:
            result = f"{player.name} 打出一張秘密"
        else:
            result = f"{player.name} 打出 {card.name}"
        return [result] + self._secret_logs(effect_events) + self._draw_logs(state, effect_events)

    def _finish_spell(self, state: GameState, caster_id: int, stream: list[Event]) -> list[Event]:
        # Dispatch internally: a secret's identity is not exposed by this phase.
        event = Event("spell_resolved", source_player_id=caster_id)
        return self._resolve(state, self.effect_resolver.trigger_engine.process(state, event), stream)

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
        defender = TargetRef(TargetKind.HERO if target is None else TargetKind.MINION,
                             enemy.player_id, target.instance_id if target else None)
        attacker_ref = TargetRef(TargetKind.MINION, player.player_id, attacker.instance_id)
        reaction_events, defender = self._resolve_attack_secrets(state, attacker_ref, defender, stream)
        if not attack_participants_alive(state, attacker_ref, defender):
            stream.append(Event("attack_cancelled", source_player_id=player.player_id,
                                source_id=attacker_ref.entity_id, target_player_id=defender.player_id,
                                target_id=defender.entity_id))
            return self._secret_logs(reaction_events) + ["攻擊中斷"]
        target = next((m for m in state.player(defender.player_id).board if m.instance_id == defender.entity_id), None)
        reaction_events.extend(self._resolve(state, attack_reactions(state,attacker_ref), stream))
        reaction_events.extend(self._resolve(state, [CombatDamageEffect(attacker_ref, defender)], stream))
        if target is None:
            events = [f"{attacker.name} 攻擊英雄，造成 {attacker.attack} 點傷害"]
        else:
            events = [f"{attacker.name} 與 {target.name} 互相造成傷害"]
        attacker.attacks_made += 1
        attacker.attacks_remaining = max(0, attacker.attack_limit - attacker.attacks_made)
        attacker.can_attack = attacker.attacks_remaining > 0 and "frozen" not in attacker.statuses
        return self._secret_logs(reaction_events) + self._draw_logs(state,reaction_events) + events

    def _resolve_attack_secrets(self, state: GameState, attacker: TargetRef,
                                defender: TargetRef, stream: list[Event]) -> tuple[list[Event], TargetRef]:
        events = []
        attack = AttackContext(attacker, defender, self.rng)
        for reaction in self.secret_engine.before_attack(state, attack):
            events.extend(self._resolve(state, reaction, stream))
        return events, attack.defender

    @staticmethod
    def _secret_logs(events: list[Event]) -> list[str]:
        from ..cards.card_registry import CARD_REGISTRY
        return [f"秘密觸發：{CARD_REGISTRY[e.card_id].name}" for e in events
                if e.event_type == "secret_revealed"]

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
        for effect in (ExpireTurnEffects(), ReturnTemporaryControlEffect(), ReturnQueuedSpellsEffect(ending_player.player_id)):
            end_events.extend(self._resolve(state, [effect], stream))
        end_logs = self._secret_logs(end_events) + self._draw_logs(state, end_events)
        # End-of-turn triggers can produce fatigue; do not begin another turn
        # if a hero has already died. The outer action finalizes the outcome.
        if not all(player.alive for player in state.players):
            return end_logs
        self._resolve(state, [ThawEffect(ending_player.player_id)], stream)
        for player in state.players:
            if player.hero.ice_block_active:
                player.hero.ice_block_active = False
                stream.append(Event("immune_expired", target_player_id=player.player_id, data={"reason": "ice_block"}))
        ending_player.cards_played_this_turn = 0
        ending_player.minions_played_this_turn = 0
        ending_player.next_spell_discount = 0
        ending_player.next_secret_free = False
        if ending_player.spells_free_turn == state.turn_number:
            ending_player.spells_free_turn = None
        state.current_player_id = 1 - state.current_player_id
        state.turn_number += 1
        return end_logs + self._start_turn(state, state.current_player_id, stream)

    def _hero_attack(self, state: GameState, target: Minion | None, stream: list[Event]) -> list[str]:
        hero = state.current_player.hero
        hero.is_attacking = True
        try:
            return self._resolve_hero_attack(state, target, stream)
        finally:
            hero.is_attacking = False

    def _resolve_hero_attack(self, state: GameState, target: Minion | None, stream: list[Event]) -> list[str]:
        player = state.current_player
        enemy = state.opponent
        hero = player.hero
        stream.append(Event("attack_declared", source_player_id=player.player_id,
                            target_player_id=enemy.player_id,
                            target_id=target.instance_id if target else None,
                            data={"source_kind": "hero", "target_kind": "minion" if target else "hero"}))
        defender = TargetRef(TargetKind.HERO if target is None else TargetKind.MINION,
                             enemy.player_id, target.instance_id if target else None)
        if hero.weapon is not None and hero.weapon.heal_on_attack:
            self._resolve(state, [HealEffect(player.player_id, hero.weapon.heal_on_attack, "hero", source_player_id=player.player_id)], stream)
        attacker_ref = TargetRef(TargetKind.HERO, player.player_id)
        reaction_events, defender = self._resolve_attack_secrets(state, attacker_ref, defender, stream)
        if not attack_participants_alive(state, attacker_ref, defender):
            stream.append(Event("attack_cancelled", source_player_id=player.player_id,
                                source_id=attacker_ref.entity_id, target_player_id=defender.player_id,
                                target_id=defender.entity_id))
            return self._secret_logs(reaction_events) + ["攻擊中斷"]
        target = next((m for m in state.player(defender.player_id).board if m.instance_id == defender.entity_id), None)
        striking_weapon = hero.weapon
        reaction_events.extend(self._resolve(state, [CombatDamageEffect(attacker_ref, defender)], stream))
        if target is None:
            events = [f"{player.name} 的 Hero 攻擊 Hero，造成 {hero.attack} 點傷害"]
        else:
            events = [f"{player.name} 的 Hero 攻擊 {target.name}，互相造成傷害"]

        hero.record_attack()
        if striking_weapon is not None and hero.weapon is striking_weapon:
            weapon = striking_weapon
            if weapon.attack_loss_on_minion and defender.kind == TargetKind.MINION:
                weapon.attack -= 1
                stream.append(Event("weapon_modified", target_player_id=player.player_id, amount=-1))
            else:
                weapon.lose_durability()
                stream.append(Event("weapon_durability_changed", target_player_id=player.player_id,
                                    amount=weapon.durability, data={"weapon_id": weapon.weapon_id}))
            if weapon.destroyed:
                stream.append(Event("weapon_destroyed", target_player_id=player.player_id,
                                    data={"weapon_id": weapon.weapon_id}))
                hero.weapon = None
        return self._secret_logs(reaction_events) + events

    def _start_turn(self, state: GameState, player_id: int, stream: list[Event]) -> list[str]:
        player = state.player(player_id)
        player.cards_played_this_turn = 0
        player.minions_played_this_turn = 0
        self._resolve(state, [ExpireConcealEffect(player_id)], stream)
        # Corruption follows the target, even if its controller changes.
        # Resolve at the spell caster's next turn, not the target owner's.
        for owner in state.players:
            for minion in owner.board:
                if player_id in minion.corrupted_by or f"nightmare_until_{player_id}" in minion.statuses:
                    minion.hp = 0
        death_logs = self._remove_dead_minions(state, stream)
        if not all(p.alive for p in state.players):
            return death_logs
        player.max_mana = min(rules.MAX_MANA, player.max_mana + 1)
        player.overload_locked = min(player.max_mana, player.overload_pending)
        player.overload_pending = 0
        player.mana = player.max_mana - player.overload_locked
        player.hero.hero_power_used = False
        player.hero.hero_attack_used = False
        player.hero.attacks_made = 0
        player.hero.temporary_attack = 0
        for minion in player.board:
            if minion.entered_turn == state.turn_number:
                continue
            minion.attacks_made = 0
            minion.summoning_sick = False
            minion.attacks_remaining = minion.attack_limit
            minion.can_attack = minion.attacks_remaining > 0 and "frozen" not in minion.statuses
        event = Event("turn_started", source_player_id=player_id,
                      data={"turn_number": state.turn_number, "mana": player.mana})
        stream.append(event)
        if player.overload_locked:
            stream.append(Event("overload_locked", target_player_id=player_id, amount=player.overload_locked))
        start_effects = self.effect_resolver.trigger_engine.process(state, event)
        start_events = self._resolve(state, start_effects, stream)
        if all(p.alive for p in state.players):
            start_events.extend(self._resolve(state, [DrawEffect(player_id)], stream))
        return death_logs + [f"{player.name} 的回合開始：Mana {player.mana}/{player.max_mana}"] + self._secret_logs(start_events) + self._draw_logs(state, start_events)

    def _hero_power(self, state: GameState, effects: list[Effect], stream: list[Event]) -> list[str]:
        player = state.current_player
        definition = hero_power_for(player.player_class, player.hero.hero_power_id)
        player.mana -= definition.cost
        player.hero.hero_power_used = True
        stream.append(Event("hero_power_used", source_player_id=player.player_id,
                            amount=definition.cost, data={"power_id": definition.power_id}))
        effect_events = self._resolve(state, effects, stream)
        return [f"{player.name} 使用英雄技能：{definition.name}"] + self._secret_logs(effect_events) + self._draw_logs(state, effect_events)

    def _check_game_over(self, state: GameState, stream: list[Event]) -> None:
        survivors = [player.player_id for player in state.players if player.alive]
        if len(survivors) == len(state.players):
            return
        state.winner_id = survivors[0] if len(survivors) == 1 else None
        state.phase = "GAME_OVER"
        state.pending_choice = None
        for player in state.players:
            if not player.alive:
                stream.append(Event("hero_died", target_player_id=player.player_id))
        stream.append(Event("game_over", data={"winner_id": state.winner_id}))
