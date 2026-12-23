import random

from ..actions.action import Action, AttackAction, EndTurnAction, MulliganAction, PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..domain.game_state import GameState
from ..effects.effect import DamageEffect, DrawEffect, Effect
from ..domain.minion import Minion
from ..events.event import Event
from ..auras.aura import recalculate_auras
from ..heroes.hero_powers import hero_power_for
from . import rules
from .resolver import EffectResolver, remove_dead_minions
from .opening import deal_opening_hands, grant_coin, replace_opening_cards
from .validation import ActionValidation, InvalidAction, prepare_action, validate_action


class GameEngine:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.effect_resolver = EffectResolver()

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

    def _mulligan(self, state: GameState, action: MulliganAction) -> list[str]:
        first = state.opening_first_player_id
        if first is None:
            raise InvalidAction("開局尚未初始化")
        player = state.current_player
        try:
            replace_opening_cards(player, action.hand_indices, self.rng)
        except ValueError as error:
            raise InvalidAction(str(error)) from None
        logs = [f"{player.name} 更換 {len(action.hand_indices)} 張起手牌"]
        if player.player_id == first:
            state.current_player_id = 1 - first
        else:
            grant_coin(player)
            state.current_player_id = first
            state.phase = "ACTION"
            state.opening_first_player_id = None
            logs.extend(self._start_turn(state, first))
            self._check_game_over(state)
        return logs

    def validate_action(self, state: GameState, action: Action) -> ActionValidation:
        return validate_action(state, action)

    def apply_action(self, state: GameState, action: Action) -> list[str]:
        prepared = prepare_action(state, action, self.rng)
        if isinstance(action, MulliganAction):
            return self._mulligan(state, action)
        if isinstance(action, PlayCardAction):
            events = self._play_card(state, action, prepared.effects)
        elif isinstance(action, AttackAction):
            events = self._attack(state, action, prepared.attack_target)
        elif isinstance(action, HeroAttackAction):
            events = self._hero_attack(state, prepared.attack_target)
        elif isinstance(action, HeroPowerAction):
            events = self._hero_power(state, prepared.effects)
        elif isinstance(action, EndTurnAction):
            events = self._end_turn(state)
        else:
            raise InvalidAction("不支援的 Action")
        events.extend(remove_dead_minions(state))
        recalculate_auras(state)
        self._check_game_over(state)
        return events

    def _play_card(self, state: GameState, action: PlayCardAction, effects: list[Effect]) -> list[str]:
        player = state.current_player
        card = player.hand.cards[action.hand_index]
        player.hand.remove(action.hand_index)
        player.mana -= card.cost
        effect_events = self.effect_resolver.resolve(state, effects)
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

    def _attack(self, state: GameState, action: AttackAction, target: Minion | None) -> list[str]:
        player = state.current_player
        enemy = state.opponent
        attacker = player.board[action.attacker_index]
        if target is None:
            self.effect_resolver.resolve(state, [DamageEffect(
                enemy.player_id,
                attacker.attack,
                target_kind="hero",
                source_player_id=player.player_id,
                source_id=attacker.instance_id,
            )])
            if "freeze_attack_target" in attacker.attack_trigger_ids:
                enemy.hero.statuses.add("frozen")
            events = [f"{attacker.name} 攻擊敵方英雄，造成 {attacker.attack} 點傷害"]
        else:
            target_attack = target.attack
            self.effect_resolver.resolve(state, [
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
            ])
            if "freeze_attack_target" in attacker.attack_trigger_ids:
                target.statuses.add("frozen")
                target.can_attack = False
            events = [f"{attacker.name} 與 {target.name} 互相造成傷害"]
        attacker.attacks_remaining = max(0, attacker.attacks_remaining - 1)
        attacker.can_attack = attacker.attacks_remaining > 0
        return events

    def _end_turn(self, state: GameState) -> list[str]:
        ending_player = state.current_player
        ending_player.hero.temporary_attack = 0
        state.current_player_id = 1 - state.current_player_id
        state.turn_number += 1
        return self._start_turn(state, state.current_player_id)

    def _hero_attack(self, state: GameState, target: Minion | None) -> list[str]:
        player = state.current_player
        enemy = state.opponent
        hero = player.hero
        if target is None:
            self.effect_resolver.resolve(state, [DamageEffect(
                enemy.player_id,
                hero.attack,
                target_kind="hero",
                source_player_id=player.player_id,
            )])
            events = [f"{player.name} 的 Hero 攻擊敵方 Hero，造成 {hero.attack} 點傷害"]
        else:
            target_attack = target.attack
            self.effect_resolver.resolve(state, [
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
            ])
            events = [f"{player.name} 的 Hero 攻擊 {target.name}，互相造成傷害"]

        hero.hero_attack_used = True
        if hero.weapon is not None:
            hero.weapon.lose_durability()
            if hero.weapon.destroyed:
                hero.weapon = None
        return events

    def _start_turn(self, state: GameState, player_id: int) -> list[str]:
        player = state.player(player_id)
        for minion in player.board:
            if "corrupted" in minion.statuses:
                minion.hp = 0
        death_logs = remove_dead_minions(state)
        player.max_mana = min(rules.MAX_MANA, player.max_mana + 1)
        player.mana = player.max_mana
        player.hero.hero_power_used = False
        player.hero.hero_attack_used = False
        player.hero.temporary_attack = 0
        if "frozen" in player.hero.statuses:
            player.hero.statuses.remove("frozen")
            player.hero.hero_attack_used = True
        draw_events = self.effect_resolver.resolve(state, [DrawEffect(player_id)])
        for minion in player.board:
            if "frozen" in minion.statuses:
                minion.statuses.remove("frozen")
                minion.can_attack = False
                minion.attacks_remaining = 0
            else:
                minion.can_attack = True
                minion.attacks_remaining = 2 if "windfury" in minion.statuses else 1
        return death_logs + [f"{player.name} 的回合開始：Mana {player.mana}/{player.max_mana}"] + self._draw_logs(state, draw_events)

    def _hero_power(self, state: GameState, effects: list[Effect]) -> list[str]:
        player = state.current_player
        definition = hero_power_for(player.player_class)
        player.mana -= definition.cost
        player.hero.hero_power_used = True
        effect_events = self.effect_resolver.resolve(state, effects)
        return [f"{player.name} 使用英雄技能：{definition.name}"] + self._draw_logs(state, effect_events)

    def _check_game_over(self, state: GameState) -> None:
        survivors = [player.player_id for player in state.players if player.alive]
        if len(survivors) == len(state.players):
            return
        state.winner_id = survivors[0] if len(survivors) == 1 else None
        state.phase = "GAME_OVER"
