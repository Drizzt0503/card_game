"""Enumerate canonical action candidates and filter through shared validation."""
from collections.abc import Callable, Iterator
from itertools import combinations

from ..actions.action import Action, AttackAction, ChoiceAction, EndTurnAction, MulliganAction, PlayCardAction
from ..actions.hero_attack import HeroAttackAction
from ..actions.hero_power import HeroPowerAction
from ..domain.game_state import GameState
from ..cards.play_rules import effective_target_rule
from ..heroes.hero_powers import hero_power_for
from ..targeting.target import TargetRef, TargetRule, TargetingService
from .validation import ActionValidation, validate_action


class LegalActionGenerator:
    def __init__(
        self,
        validator: Callable[[GameState, Action], ActionValidation] = validate_action,
    ) -> None:
        self._validate = validator
        self._targeting = TargetingService()

    def get_legal_actions(self, state: GameState, player_id: int) -> list[Action]:
        """Return a deterministic list of legal actions for the acting player."""
        if type(player_id) is not int or player_id not in (0, 1):
            raise ValueError("player_id must be 0 or 1")
        if state.game_over or player_id != state.current_player_id:
            return []
        return [
            action for action in self._candidates(state)
            if self._validate(state, action).is_legal
        ]

    def _candidates(self, state: GameState) -> Iterator[Action]:
        player = state.current_player
        if state.phase == "MULLIGAN":
            # Enumerate each unique subset of opening-hand indices.
            for count in range(len(player.hand) + 1):
                for indices in combinations(range(len(player.hand)), count):
                    yield MulliganAction(indices)
            return
        if state.phase == "CHOICE":
            if state.pending_choice is not None:
                for index in range(len(state.pending_choice.options)):
                    yield ChoiceAction(index)
            return
        if state.phase != "ACTION":
            return

        for index, card in enumerate(player.hand.cards):
            modes = card.definition.choice_modes
            choices = [(i, mode.target_rule) for i, mode in enumerate(modes)] if modes else [(None, effective_target_rule(state, player.player_id, card))]
            for choice, rule in choices:
                targets = tuple(self._targets(state, rule, card.definition.card_type))
                # Let the shared validator decide whether a no-target play is legal.
                for target in targets or (None,):
                    yield PlayCardAction(index, target, choice_index=choice)
                    if card.definition.card_type == "MINION":
                        for position in range(len(player.board)):
                            yield PlayCardAction(index, target, position, choice)

        attack_targets = ["hero"] + [
            f"minion:{index}" for index in range(len(state.opponent.board))
        ]
        for index in range(len(player.board)):
            for target in attack_targets:
                yield AttackAction(index, target)
        for target in attack_targets:
            yield HeroAttackAction(target)

        try:
            power = hero_power_for(player.player_class, player.hero.hero_power_id)
        except ValueError:
            pass
        else:
            for target in self._targets(state, power.target_rule, "HERO_POWER"):
                yield HeroPowerAction(target)
        yield EndTurnAction()

    def _targets(self, state: GameState, rule: TargetRule | str, source_kind=None) -> Iterator[TargetRef | None]:
        try:
            rule = TargetRule(rule)
        except ValueError:
            return
        if rule == TargetRule.NO_TARGET:
            yield None
        else:
            yield from self._targeting.legal_targets(state, state.current_player_id, rule, source_kind)
