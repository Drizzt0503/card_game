"""Shared action validation and non-mutating preparation."""
import random
from dataclasses import dataclass, field

from ..actions.action import Action, AttackAction, ChoiceAction, EndTurnAction, MulliganAction, PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..cards.card_effects import build_play_effects, can_skip_battlecry_target
from ..cards.play_rules import effective_target_rule
from ..domain.game_state import GameState
from ..auras.card_cost import effective_card_cost
from ..domain.minion import Minion
from ..domain.player_state import PlayerState
from ..effects.effect import Effect
from ..effects.choices import ResolveChoiceEffect
from ..heroes.hero_powers import build_effects, hero_power_for
from ..targeting.target import TargetKind, TargetRef, TargetRule, TargetingService
from .opening import validate_mulligan
from .rules import MAX_BOARD_SIZE


class InvalidAction(ValueError):
    def __init__(self, message: str, code: str = "INVALID_ACTION"):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ActionValidation:
    is_legal: bool
    error: str | None = None
    error_code: str | None = None


@dataclass
class PreparedAction:
    effects: list[Effect] = field(default_factory=list)
    attack_target: Minion | None = None


def validate_action(state: GameState, action: Action) -> ActionValidation:
    """Check an action without mutating state or using the game RNG."""
    try:
        prepare_action(state, action, random.Random(0))
    except InvalidAction as error:
        return ActionValidation(False, str(error), error.code)
    return ActionValidation(True)


def _check_target(state: GameState, target: TargetRef | None, rule: TargetRule, source_kind: str | None = None) -> None:
    if rule == TargetRule.NO_TARGET:
        if target is not None:
            raise InvalidAction("此行動不需指定目標", "INVALID_TARGET")
        return
    if (
        not isinstance(target, TargetRef)
        or not isinstance(target.kind, TargetKind)
        or type(target.player_id) is not int
        or target.player_id not in (0, 1)
        or (target.kind == TargetKind.HERO and target.entity_id is not None)
        or (target.kind == TargetKind.MINION and type(target.entity_id) is not int)
    ):
        raise InvalidAction("目標格式錯誤", "INVALID_TARGET")
    if not TargetingService().is_legal_target(state, state.current_player_id, rule, target, source_kind):
        raise InvalidAction("目標不合法", "INVALID_TARGET")


def _attack_target(enemy: PlayerState, target: str) -> Minion | None:
    if target == "hero":
        minion = None
    elif isinstance(target, str) and target.startswith("minion:"):
        try:
            index = int(target.split(":", 1)[1])
        except ValueError:
            raise InvalidAction("目標手下不存在", "INVALID_TARGET") from None
        if not 0 <= index < len(enemy.board) or not enemy.board[index].alive:
            raise InvalidAction("目標手下不存在", "INVALID_TARGET")
        minion = enemy.board[index]
        if not minion.targetable_by_enemy:
            raise InvalidAction("不能攻擊潛行或免疫手下", "INVALID_TARGET")
    else:
        raise InvalidAction("攻擊目標格式錯誤", "INVALID_TARGET")
    if any(m.targetable_by_enemy and "taunt" in m.statuses for m in enemy.board):
        if minion is None or "taunt" not in minion.statuses:
            raise InvalidAction("敵方有嘲諷手下，只能攻擊嘲諷手下", "INVALID_TARGET")
    return minion


def prepare_action(state: GameState, action: Action, rng: random.Random) -> PreparedAction:
    """Validate and build effects, without executing effects or consuming RNG.

    Effect builders must remain pure: randomness is resolved by effects
    themselves, never while constructing them.
    """
    if state.game_over:
        raise InvalidAction("遊戲已經結束", "GAME_ALREADY_OVER")
    player = state.current_player
    if state.phase == "MULLIGAN":
        if not isinstance(action, MulliganAction):
            raise InvalidAction("請先完成開局換牌", "INVALID_PHASE")
        if state.opening_first_player_id is None:
            raise InvalidAction("開局尚未初始化", "INVALID_PHASE")
        try:
            validate_mulligan(player, action.hand_indices)
        except InvalidAction:
            raise
        except ValueError as error:
            raise InvalidAction(str(error)) from None
        return PreparedAction()
    if state.phase == "CHOICE":
        pending = state.pending_choice
        if not isinstance(action, ChoiceAction) or pending is None or pending.player_id != player.player_id:
            raise InvalidAction("請先完成選牌", "INVALID_PHASE")
        if type(action.option_index) is not int or not 0 <= action.option_index < len(pending.options):
            raise InvalidAction("選項不存在", "INVALID_CHOICE")
        return PreparedAction(effects=[ResolveChoiceEffect(action.option_index)])
    if state.phase != "ACTION":
        raise InvalidAction("目前階段無法執行行動", "INVALID_PHASE")
    if isinstance(action, PlayCardAction):
        if type(action.hand_index) is not int or not 0 <= action.hand_index < len(player.hand):
            raise InvalidAction("手牌編號不存在", "INVALID_HAND_INDEX")
        card = player.hand.cards[action.hand_index]
        if effective_card_cost(state, player.player_id, card) > player.mana:
            raise InvalidAction("Mana 不足", "INSUFFICIENT_MANA")
        if card.definition.card_type == "MINION" and len(player.board) >= MAX_BOARD_SIZE:
            raise InvalidAction("場上已經有 7 個手下", "BOARD_FULL")
        if action.position is not None and (
            card.definition.card_type != "MINION" or type(action.position) is not int
            or not 0 <= action.position <= len(player.board)
        ):
            raise InvalidAction("手下站位不存在", "INVALID_POSITION")
        modes = card.definition.choice_modes
        if modes:
            if type(action.choice_index) is not int or not 0 <= action.choice_index < len(modes):
                raise InvalidAction("抉擇模式不存在", "INVALID_CHOICE")
            rule = TargetRule(modes[action.choice_index].target_rule)
        else:
            if action.choice_index is not None:
                raise InvalidAction("此卡牌沒有抉擇模式", "INVALID_CHOICE")
            rule = effective_target_rule(state, player.player_id, card)
        try:
            skip_target = (
                card.definition.card_type == "MINION" and rule != TargetRule.NO_TARGET
                and not TargetingService().legal_targets(state, player.player_id, rule)
            ) if modes else can_skip_battlecry_target(state, player.player_id, card)
            if action.target is not None or not skip_target:
                _check_target(state, action.target, rule, card.definition.card_type)
            return PreparedAction(effects=build_play_effects(
                state, player.player_id, card, action.target, rng, action.position, action.choice_index,
            ))
        except InvalidAction:
            raise
        except ValueError as error:
            raise InvalidAction(str(error)) from None
    if isinstance(action, AttackAction):
        if type(action.attacker_index) is not int or not 0 <= action.attacker_index < len(player.board):
            raise InvalidAction("攻擊者不存在", "INVALID_ATTACKER")
        attacker = player.board[action.attacker_index]
        if attacker.attack <= 0:
            raise InvalidAction("攻擊力為 0，無法攻擊", "MINION_CANNOT_ATTACK")
        if not attacker.alive or not attacker.can_attack or attacker.attacks_remaining <= 0 or "frozen" in attacker.statuses:
            raise InvalidAction("這個手下本回合不能攻擊", "MINION_CANNOT_ATTACK")
        return PreparedAction(attack_target=_attack_target(state.opponent, action.target))
    if isinstance(action, HeroAttackAction):
        hero = player.hero
        if hero.attack <= 0:
            raise InvalidAction("Hero 沒有攻擊力，無法攻擊", "HERO_CANNOT_ATTACK")
        if hero.attacks_remaining <= 0:
            raise InvalidAction("Hero 本回合已用完攻擊次數", "HERO_CANNOT_ATTACK")
        if "frozen" in hero.statuses:
            raise InvalidAction("Hero 被凍結，無法攻擊", "HERO_CANNOT_ATTACK")
        return PreparedAction(attack_target=_attack_target(state.opponent, action.target))
    if isinstance(action, HeroPowerAction):
        try:
            definition = hero_power_for(player.player_class, player.hero.hero_power_id)
            if player.hero.hero_power_used:
                raise InvalidAction("本回合已經使用過英雄技能", "HERO_POWER_USED")
            if player.mana < definition.cost:
                raise InvalidAction("Mana 不足", "INSUFFICIENT_MANA")
            if definition.power_id in ("reinforce", "totemic_call", "inferno") and len(player.board) >= MAX_BOARD_SIZE:
                raise InvalidAction("場上已經有 7 個手下", "BOARD_FULL")
            _check_target(state, action.target, definition.target_rule, "HERO_POWER")
            return PreparedAction(effects=build_effects(
                state, player.player_id, action.target, rng,
            ))
        except InvalidAction:
            raise
        except ValueError as error:
            raise InvalidAction(str(error)) from None
    if isinstance(action, EndTurnAction):
        return PreparedAction()
    raise InvalidAction("不支援的 Action", "UNSUPPORTED_ACTION")
