"""Stable version-4 action indices derived only from player-visible slots."""
from collections.abc import Iterable

from ..core import (
    AttackAction, ChoiceAction, CoreAction, EndTurnAction, HeroAttackAction, HeroPowerAction,
    MulliganAction, PlayCardAction, TargetKind, TargetRef,
)
from .observation import PlayerObservation

# Keep these fixed for compatibility with trained policies.
ACTION_SPACE_VERSION = 4
MAX_HAND_SLOTS = 10
MAX_BOARD_SLOTS = 7
MAX_MULLIGAN_SLOTS = 4
TARGET_SLOTS = 3 + 2 * MAX_BOARD_SLOTS  # None, two heroes, two boards.
ATTACK_TARGET_SLOTS = 1 + MAX_BOARD_SLOTS  # enemy hero or enemy minion.
END_TURN_ID = 0
MULLIGAN_START = 1
PLAY_START = MULLIGAN_START + (1 << MAX_MULLIGAN_SLOTS)
ATTACK_START = PLAY_START + MAX_HAND_SLOTS * TARGET_SLOTS
HERO_ATTACK_START = ATTACK_START + MAX_BOARD_SLOTS * ATTACK_TARGET_SLOTS
HERO_POWER_START = HERO_ATTACK_START + ATTACK_TARGET_SLOTS
CHOICE_START = HERO_POWER_START + TARGET_SLOTS
MAX_CHOICE_SLOTS = 3
POSITION_PLAY_START = CHOICE_START + MAX_CHOICE_SLOTS
# A board of six minions has six non-rightmost gaps.
POSITION_SLOTS = MAX_BOARD_SLOTS - 1
MODE_PLAY_START = POSITION_PLAY_START + MAX_HAND_SLOTS * TARGET_SLOTS * POSITION_SLOTS
MAX_MODES = 2
MODE_POSITION_SLOTS = MAX_BOARD_SLOTS  # 0 is rightmost; 1..6 are left gaps.
ACTION_SPACE_SIZE = MODE_PLAY_START + MAX_HAND_SLOTS * TARGET_SLOTS * MODE_POSITION_SLOTS * MAX_MODES


class ActionCodec:
    """Encode/decode current slot semantics, not persistent entity identity."""

    @staticmethod
    def _target_slot(obs: PlayerObservation, target: TargetRef | None) -> int:
        if target is None:
            return 0
        own = target.player_id == obs.player_id
        if target.player_id not in (obs.player_id, obs.opponent.player_id):
            raise ValueError("Unknown target player")
        if target.kind == TargetKind.HERO and target.entity_id is None:
            return 1 if own else 2
        if target.kind == TargetKind.MINION:
            board = obs.self_player.board if own else obs.opponent.board
            for index, minion in enumerate(board):
                if minion.instance_id == target.entity_id and index < MAX_BOARD_SLOTS:
                    return 3 + (0 if own else MAX_BOARD_SLOTS) + index
        raise ValueError("Target not in visible slots")

    @staticmethod
    def _slot_target(obs: PlayerObservation, slot: int) -> TargetRef | None:
        if slot == 0:
            return None
        if slot in (1, 2):
            player_id = obs.player_id if slot == 1 else obs.opponent.player_id
            return TargetRef(TargetKind.HERO, player_id)
        own = slot < 3 + MAX_BOARD_SLOTS
        board = obs.self_player.board if own else obs.opponent.board
        player_id = obs.player_id if own else obs.opponent.player_id
        index = slot - 3 - (0 if own else MAX_BOARD_SLOTS)
        if not 0 <= index < len(board):
            raise ValueError("Target slot is empty")
        return TargetRef(TargetKind.MINION, player_id, board[index].instance_id)

    @staticmethod
    def _attack_slot(target: str) -> int:
        if target == "hero":
            return 0
        if isinstance(target, str) and target.startswith("minion:"):
            try:
                index = int(target.split(":", 1)[1])
            except ValueError:
                raise ValueError("Invalid attack target") from None
            if 0 <= index < MAX_BOARD_SLOTS:
                return index + 1
        raise ValueError("Invalid attack target")

    @staticmethod
    def _slot_attack(slot: int) -> str:
        return "hero" if slot == 0 else f"minion:{slot - 1}"

    def encode(self, action: CoreAction, obs: PlayerObservation) -> int:
        if isinstance(action, ChoiceAction):
            if type(action.option_index) is not int or not 0 <= action.option_index < MAX_CHOICE_SLOTS:
                raise ValueError("Invalid choice slot")
            return CHOICE_START + action.option_index
        if isinstance(action, EndTurnAction):
            return END_TURN_ID
        if isinstance(action, MulliganAction):
            indices = action.hand_indices
            if (
                not isinstance(indices, tuple)
                or any(type(i) is not int or not 0 <= i < MAX_MULLIGAN_SLOTS for i in indices)
                or len(set(indices)) != len(indices)
            ):
                raise ValueError("Invalid mulligan indices")
            return MULLIGAN_START + sum(1 << i for i in indices)
        if isinstance(action, PlayCardAction):
            if type(action.hand_index) is not int or not 0 <= action.hand_index < MAX_HAND_SLOTS:
                raise ValueError("Invalid hand slot")
            base = action.hand_index * TARGET_SLOTS + self._target_slot(obs, action.target)
            position_slot = 0
            if action.position is not None:
                if type(action.position) is not int or not 0 <= action.position <= len(obs.self_player.board):
                    raise ValueError("Invalid placement slot")
                if action.position < len(obs.self_player.board):
                    if action.position >= POSITION_SLOTS:
                        raise ValueError("Placement slot outside fixed action space")
                    position_slot = action.position + 1
            if action.choice_index is not None:
                if type(action.choice_index) is not int or not 0 <= action.choice_index < MAX_MODES:
                    raise ValueError("Invalid Choose One mode")
                return MODE_PLAY_START + (base * MODE_POSITION_SLOTS + position_slot) * MAX_MODES + action.choice_index
            if position_slot:
                return POSITION_PLAY_START + base * POSITION_SLOTS + position_slot - 1
            return PLAY_START + base
        if isinstance(action, AttackAction):
            if type(action.attacker_index) is not int or not 0 <= action.attacker_index < MAX_BOARD_SLOTS:
                raise ValueError("Invalid attacker slot")
            return ATTACK_START + action.attacker_index * ATTACK_TARGET_SLOTS + self._attack_slot(action.target)
        if isinstance(action, HeroAttackAction):
            return HERO_ATTACK_START + self._attack_slot(action.target)
        if isinstance(action, HeroPowerAction):
            return HERO_POWER_START + self._target_slot(obs, action.target)
        raise ValueError("Unsupported action type")

    def decode(self, action_id: int, obs: PlayerObservation) -> CoreAction:
        if type(action_id) is not int or not 0 <= action_id < ACTION_SPACE_SIZE:
            raise ValueError("Action ID outside fixed action space")
        if action_id == END_TURN_ID:
            return EndTurnAction()
        if action_id < PLAY_START:
            mask = action_id - MULLIGAN_START
            return MulliganAction(tuple(i for i in range(MAX_MULLIGAN_SLOTS) if mask & (1 << i)))
        if action_id < ATTACK_START:
            hand_slot, target_slot = divmod(action_id - PLAY_START, TARGET_SLOTS)
            return PlayCardAction(hand_slot, self._slot_target(obs, target_slot))
        if action_id < HERO_ATTACK_START:
            attacker, target = divmod(action_id - ATTACK_START, ATTACK_TARGET_SLOTS)
            return AttackAction(attacker, self._slot_attack(target))
        if action_id < HERO_POWER_START:
            return HeroAttackAction(self._slot_attack(action_id - HERO_ATTACK_START))
        if action_id < CHOICE_START:
            return HeroPowerAction(self._slot_target(obs, action_id - HERO_POWER_START))
        if action_id < POSITION_PLAY_START:
            return ChoiceAction(action_id - CHOICE_START)
        if action_id >= MODE_PLAY_START:
            action_slot, mode = divmod(action_id - MODE_PLAY_START, MAX_MODES)
            base, position_slot = divmod(action_slot, MODE_POSITION_SLOTS)
            hand_slot, target_slot = divmod(base, TARGET_SLOTS)
            position = position_slot - 1 if position_slot else None
            if position is not None and position >= len(obs.self_player.board):
                raise ValueError("Placement slot is empty or rightmost")
            return PlayCardAction(hand_slot, self._slot_target(obs, target_slot), position, mode)
        base, position = divmod(action_id - POSITION_PLAY_START, POSITION_SLOTS)
        hand_slot, target_slot = divmod(base, TARGET_SLOTS)
        if position >= len(obs.self_player.board):
            raise ValueError("Placement slot is empty or rightmost")
        return PlayCardAction(hand_slot, self._slot_target(obs, target_slot), position)

    def legal_ids(self, actions: Iterable[CoreAction], obs: PlayerObservation) -> tuple[int, ...]:
        return tuple(sorted({self.encode(action, obs) for action in actions}))

    def action_mask(self, actions: Iterable[CoreAction], obs: PlayerObservation) -> tuple[bool, ...]:
        mask = [False] * ACTION_SPACE_SIZE
        for action_id in self.legal_ids(actions, obs):
            mask[action_id] = True
        return tuple(mask)
