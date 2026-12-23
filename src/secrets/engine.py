"""Hidden secret zone and pre-combat reaction dispatch."""
from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..effects.effect import Effect, GainArmorEffect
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


# Attack handlers return the effects that follow a successful reveal. No effect
# means the secret remains armed. New event families can register separately.
ATTACK_REACTIONS = {"ice_barrier": _ice_barrier}


def is_secret(card_id: str) -> bool:
    return card_id in ATTACK_REACTIONS


def can_set_secret(state: GameState, player_id: int, card_id: str) -> bool:
    secrets = state.player(player_id).secrets
    return len(secrets) < MAX_SECRETS and all(s.card_id != card_id for s in secrets)


class SecretEngine:
    def before_attack(self, state: GameState, attacker: TargetRef, defender: TargetRef) -> list[Effect]:
        """Produce reactions in original secret play order; no mutation here."""
        if attacker.player_id == defender.player_id or defender.player_id == state.current_player_id:
            return []
        effects = []
        for secret in state.player(defender.player_id).secrets:
            handler = ATTACK_REACTIONS.get(secret.card_id)
            if handler is None:
                continue
            reaction = handler(attacker, defender)
            if reaction:
                effects.extend([RevealSecretEffect(defender.player_id, secret), *reaction])
        return effects
