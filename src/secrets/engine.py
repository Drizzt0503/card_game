"""Hidden secret zone and pre-combat reaction dispatch."""
from collections.abc import Iterator

from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..effects.effect import DamageAllEnemiesEffect, DamageEffect, DestroyEffect, Effect, GainArmorEffect, ReturnToHandEffect, SetHealthEffect
from ..events.event import Event
from ..targeting.target import TargetKind, TargetRef


MAX_SECRETS = 5


class SetSecretEffect(Effect):
    def __init__(self, player_id: int, card: CardInstance):
        self.player_id = player_id
        self.card = card

    def apply(self, state: GameState) -> list[Event]:
        state.player(self.player_id).secrets.append(self.card)
        state.note_entity_id(self.card.instance_id)
        return []  # The engine has already emitted the private secret_played event.


class RevealSecretEffect(Effect):
    def __init__(self, player_id: int, secret: CardInstance):
        self.player_id = player_id
        self.secret = secret

    def apply(self, state: GameState) -> list[Event]:
        secrets = state.player(self.player_id).secrets
        secrets.remove(self.secret)
        return [Event("secret_revealed", source_player_id=self.player_id,
                      source_id=self.secret.instance_id, card_id=self.secret.card_id)]


def _ice_barrier(attacker: TargetRef, defender: TargetRef) -> list[Effect]:
    return [GainArmorEffect(defender.player_id, 8)] if defender.kind == TargetKind.HERO else []


def _vaporize(attacker: TargetRef, defender: TargetRef) -> list[Effect]:
    if attacker.kind == TargetKind.MINION and defender.kind == TargetKind.HERO:
        return [DestroyEffect(attacker.player_id, attacker.entity_id)]
    return []


def _explosive_trap(attacker: TargetRef, defender: TargetRef) -> list[Effect]:
    return [DamageAllEnemiesEffect(defender.player_id, 2)] if defender.kind == TargetKind.HERO else []


def _freezing_trap(attacker: TargetRef, defender: TargetRef) -> list[Effect]:
    if attacker.kind == TargetKind.MINION:
        return [ReturnToHandEffect(defender.player_id, attacker.player_id, attacker.entity_id, cost_delta=2)]
    return []


def attack_participants_alive(state: GameState, attacker: TargetRef, defender: TargetRef) -> bool:
    if not all(p.alive for p in state.players):
        return False
    return all(ref.kind == TargetKind.HERO or any(
        m.instance_id == ref.entity_id and m.alive for m in state.player(ref.player_id).board
    ) for ref in (attacker, defender))


# Attack handlers return the effects that follow a successful reveal. No effect
# means the secret remains armed. New event families can register separately.
ATTACK_REACTIONS = {
    "ice_barrier": _ice_barrier,
    "vaporize": _vaporize,
    "explosive_trap": _explosive_trap,
    "freezing_trap": _freezing_trap,
}


def _snipe(owner_id: int, secret: CardInstance, played: TargetRef) -> list[Effect]:
    return [DamageEffect(played.player_id, 4, target_kind="minion", target_id=played.entity_id,
                         source_player_id=owner_id, source_id=secret.instance_id, spell_damage=True)]


def _repentance(owner_id: int, secret: CardInstance, played: TargetRef) -> list[Effect]:
    return [SetHealthEffect(played.player_id, played.entity_id, 1)]


MINION_PLAY_REACTIONS = {"snipe": _snipe, "repentance": _repentance}


def is_secret(card_id: str) -> bool:
    return card_id in ATTACK_REACTIONS or card_id in MINION_PLAY_REACTIONS


def can_set_secret(state: GameState, player_id: int, card_id: str) -> bool:
    secrets = state.player(player_id).secrets
    return len(secrets) < MAX_SECRETS and all(s.card_id != card_id for s in secrets)


class SecretEngine:
    def before_attack(self, state: GameState, attacker: TargetRef, defender: TargetRef) -> Iterator[list[Effect]]:
        """Yield one reaction at a time so cancellation can stop later secrets."""
        if attacker.player_id == defender.player_id or defender.player_id == state.current_player_id:
            return
        for secret in tuple(state.player(defender.player_id).secrets):
            if not attack_participants_alive(state, attacker, defender):
                break
            handler = ATTACK_REACTIONS.get(secret.card_id)
            if handler is None:
                continue
            reaction = handler(attacker, defender)
            if reaction:
                yield [RevealSecretEffect(defender.player_id, secret), *reaction]


    def after_minion_play(self, state: GameState, played: TargetRef) -> Iterator[list[Effect]]:
        """Wait for the played minion's Battlecry, not each token summon."""
        owner_id = 1 - played.player_id
        for secret in tuple(state.player(owner_id).secrets):
            if not all(p.alive for p in state.players) or not any(
                m.alive and m.instance_id == played.entity_id
                for m in state.player(played.player_id).board
            ):
                break
            handler = MINION_PLAY_REACTIONS.get(secret.card_id)
            if handler is not None:
                yield [RevealSecretEffect(owner_id, secret), *handler(owner_id, secret, played)]
