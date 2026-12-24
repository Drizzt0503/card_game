"""Hidden secret zone and pre-combat reaction dispatch."""
from collections.abc import Iterator
from dataclasses import dataclass, field
import random

from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..effects.effect import DamageAllEnemiesEffect, DamageEffect, DestroyEffect, Effect, GainArmorEffect, ReturnToHandEffect, SetHealthEffect, SummonEffect, SummonTokenEffect
from ..effects.minion_copy import CopyMinionEffect, minion_definition
from ..effects.death_placement import DeathSlotSummonEffect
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


@dataclass
class AttackContext:
    attacker: TargetRef
    defender: TargetRef
    rng: random.Random = field(default_factory=random.Random)
    original_defender: TargetRef = field(init=False)
    misdirected: bool = False

    def __post_init__(self):
        self.original_defender = self.defender

    @property
    def trigger_defender(self):
        # Misdirection does not undo the declared hero attack which armed
        # other attack Secrets in the same reaction window.
        return self.original_defender if self.misdirected else self.defender


class SummonDefenderEffect(Effect):
    """Create the Noble Sacrifice token and update only this attack's target."""
    def __init__(self, attack: AttackContext):
        self.attack = attack

    def apply(self, state: GameState) -> list[Event]:
        owner = self.attack.trigger_defender.player_id
        events = SummonTokenEffect(owner, "defender").apply(state)
        if events:
            new_id = events[0].source_id
            self.attack.defender = TargetRef(TargetKind.MINION, owner, new_id)
            events.append(Event("attack_redirected", source_player_id=self.attack.attacker.player_id,
                                source_id=self.attack.attacker.entity_id,
                                target_player_id=owner, target_id=new_id))
        return events


def _ice_barrier(state: GameState, attack: AttackContext) -> list[Effect]:
    defender = attack.trigger_defender
    return [GainArmorEffect(defender.player_id, 8)] if defender.kind == TargetKind.HERO else []


def _vaporize(state: GameState, attack: AttackContext) -> list[Effect]:
    attacker, defender = attack.attacker, attack.trigger_defender
    if attacker.kind == TargetKind.MINION and defender.kind == TargetKind.HERO:
        return [DestroyEffect(attacker.player_id, attacker.entity_id)]
    return []


def _explosive_trap(state: GameState, attack: AttackContext) -> list[Effect]:
    defender = attack.trigger_defender
    return [DamageAllEnemiesEffect(defender.player_id, 2)] if defender.kind == TargetKind.HERO else []


def _freezing_trap(state: GameState, attack: AttackContext) -> list[Effect]:
    attacker, defender = attack.attacker, attack.trigger_defender
    if attacker.kind == TargetKind.MINION:
        return [ReturnToHandEffect(defender.player_id, attacker.player_id, attacker.entity_id, cost_delta=2)]
    return []


def _noble_sacrifice(state: GameState, attack: AttackContext) -> list[Effect]:
    return [SummonDefenderEffect(attack)] if len(state.player(attack.trigger_defender.player_id).board) < 7 else []


def _snake_trap(state: GameState, attack: AttackContext) -> list[Effect]:
    defender = attack.trigger_defender
    if defender.kind != TargetKind.MINION or len(state.player(defender.player_id).board) >= 7:
        return []
    return [SummonTokenEffect(defender.player_id, "snake") for _ in range(3)]


def _misdirection_targets(state: GameState, attack: AttackContext):
    targets = []
    for player in state.players:
        if player.hero.alive:
            targets.append(TargetRef(TargetKind.HERO, player.player_id))
        targets.extend(TargetRef(TargetKind.MINION, player.player_id, m.instance_id)
                       for m in player.board if m.alive)
    return [t for t in targets if t not in (attack.attacker, attack.original_defender)]


class MisdirectAttackEffect(Effect):
    def __init__(self, attack: AttackContext):
        self.attack = attack

    def apply(self, state: GameState) -> list[Event]:
        targets = _misdirection_targets(state, self.attack)
        if not targets:
            return []
        self.attack.defender = self.attack.rng.choice(targets)
        self.attack.misdirected = True
        return [Event("attack_redirected", source_player_id=self.attack.attacker.player_id,
                      source_id=self.attack.attacker.entity_id,
                      target_player_id=self.attack.defender.player_id,
                      target_id=self.attack.defender.entity_id,
                      data={"target_kind": self.attack.defender.kind.value})]


def _misdirection(state: GameState, attack: AttackContext) -> list[Effect]:
    if attack.trigger_defender.kind != TargetKind.HERO or not _misdirection_targets(state, attack):
        return []
    return [MisdirectAttackEffect(attack)]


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
    "noble_sacrifice": _noble_sacrifice,
    "snake_trap": _snake_trap,
    "misdirection": _misdirection,
}


def _snipe(state: GameState, owner_id: int, secret: CardInstance, played: TargetRef) -> list[Effect]:
    return [DamageEffect(played.player_id, 4, target_kind="minion", target_id=played.entity_id,
                         source_player_id=owner_id, source_id=secret.instance_id, spell_damage=True)]


def _repentance(state: GameState, owner_id: int, secret: CardInstance, played: TargetRef) -> list[Effect]:
    return [SetHealthEffect(played.player_id, played.entity_id, 1)]


def _mirror_entity(state: GameState, owner_id: int, secret: CardInstance, played: TargetRef) -> list[Effect]:
    if len(state.player(owner_id).board) >= 7:
        return []
    return [CopyMinionEffect(owner_id, played.player_id, played.entity_id)]


MINION_PLAY_REACTIONS = {"snipe": _snipe, "repentance": _repentance, "mirror_entity": _mirror_entity}


def is_secret(card_id: str) -> bool:
    return card_id in ATTACK_REACTIONS or card_id in MINION_PLAY_REACTIONS or card_id in {"counterspell", "redemption", "ice_block", "eye_for_an_eye", "spellbender"}


def can_set_secret(state: GameState, player_id: int, card_id: str) -> bool:
    secrets = state.player(player_id).secrets
    return len(secrets) < MAX_SECRETS and all(s.card_id != card_id for s in secrets)


class SecretEngine:
    def counter_spell(self, state: GameState, caster_id: int) -> list[Effect]:
        """Counter the next spell before it resolves; the owner then reveals it."""
        owner_id = 1 - caster_id
        for secret in state.player(owner_id).secrets:
            if secret.card_id == "counterspell":
                return [RevealSecretEffect(owner_id, secret)]
        return []

    def redirect_spell(self, state: GameState, caster_id: int, target: TargetRef | None) -> list[Effect]:
        owner_id = 1 - caster_id
        owner = state.player(owner_id)
        if target is None or target.kind != TargetKind.MINION or len(owner.board) >= 7:
            return []
        for secret in owner.secrets:
            if secret.card_id == "spellbender":
                return [RevealSecretEffect(owner_id, secret), SummonTokenEffect(owner_id, "spellbender_token")]
        return []

    def before_attack(self, state: GameState, attack: AttackContext) -> Iterator[list[Effect]]:
        """Yield one reaction at a time against the current redirected target."""
        if attack.attacker.player_id == attack.defender.player_id or attack.defender.player_id == state.current_player_id:
            return
        owner_id = attack.original_defender.player_id
        for secret in tuple(state.player(owner_id).secrets):
            if not attack_participants_alive(state, attack.attacker, attack.defender):
                break
            handler = ATTACK_REACTIONS.get(secret.card_id)
            if handler is None:
                continue
            reaction = handler(state, attack)
            if reaction:
                yield [RevealSecretEffect(owner_id, secret), *reaction]


    def after_jaraxxus_play(self, state, owner_id):
        """June 2014 play Secrets observe Jaraxxus *after* hero replacement.

        Blizzard removed the Snipe/Repentance interaction in October 2017.
        Mirror Entity retains the printed 3/15 minion without Battlecry.
        Resolve only one reaction at a time in the existing Secret order.
        """
        enemy = state.player(1 - owner_id)
        for secret in tuple(enemy.secrets):
            if not all(p.alive for p in state.players):
                break
            if secret.card_id == "mirror_entity" and len(enemy.board) < 7:
                yield [RevealSecretEffect(enemy.player_id, secret), SummonJaraxxusCopyEffect(enemy.player_id)]
            elif secret.card_id == "repentance":
                yield [RevealSecretEffect(enemy.player_id, secret), JaraxxusRepentanceEffect(owner_id)]
            elif secret.card_id == "snipe":
                yield [RevealSecretEffect(enemy.player_id, secret),
                       DamageEffect(owner_id, 4, target_kind="hero",
                                    source_player_id=enemy.player_id,
                                    source_id=secret.instance_id, spell_damage=True)]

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
                reaction = handler(state, owner_id, secret, played)
                if reaction:
                    yield [RevealSecretEffect(owner_id, secret), *reaction]


class JaraxxusRepentanceEffect(Effect):
    """The original minion Health enchantment remains on the replaced hero."""
    def __init__(self, player_id):
        self.player_id = player_id

    def apply(self, state):
        hero = state.player(self.player_id).hero
        if not hero.alive or hero.hero_id != "lord_jaraxxus":
            return []
        hero.max_hp = hero.hp = 1
        return [Event("health_set", target_player_id=self.player_id, amount=1,
                      data={"target_kind": "hero", "maximum": 1})]


class SummonJaraxxusCopyEffect(Effect):
    def __init__(self,owner):
        self.owner=owner

    def apply(self,state):
        from ..cards.card_registry import CARD_REGISTRY
        return SummonEffect(self.owner,CardInstance(state.allocate_entity_id(),CARD_REGISTRY["lord_jaraxxus"])).apply(state)


class RedemptionEffect(Effect):
    def __init__(self, owner_id, secret, dead_card_id, dead_id, death_layout=None):
        self.owner_id, self.secret, self.dead_card_id = owner_id, secret, dead_card_id
        self.dead_id, self.death_layout = dead_id, death_layout

    def apply(self, state):
        player = state.player(self.owner_id)
        if self.secret not in player.secrets or len(player.board) >= 7 or minion_definition(self.dead_card_id) is None:
            return []
        return (RevealSecretEffect(self.owner_id, self.secret).apply(state)
                + DeathSlotSummonEffect(self.owner_id, self.dead_id, self.dead_card_id, self.death_layout, health=1).apply(state))


def death_secret_reactions(state: GameState, event: Event, death_layout=None) -> list[Effect]:
    if event.event_type != "minion_died" or event.source_player_id == state.current_player_id:
        return []
    owner_id = event.source_player_id
    return [RedemptionEffect(owner_id, secret, event.card_id, event.source_id, death_layout)
            for secret in state.player(owner_id).secrets if secret.card_id == "redemption"]


def block_lethal_damage(state: GameState, owner_id: int, amount: int) -> list[Event]:
    """Ice Block intervenes before the lethal blow touches Health or Armor."""
    player = state.player(owner_id)
    if not player.hero.alive or owner_id == state.current_player_id or amount < player.hero.hp + player.hero.armor:
        return []
    for secret in player.secrets:
        if secret.card_id == "ice_block":
            events = RevealSecretEffect(owner_id, secret).apply(state)
            player.hero.ice_block_active = True
            events.append(Event("immune_granted", target_player_id=owner_id, data={"reason": "ice_block"}))
            return events
    return []


class EyeForEyeEffect(Effect):
    def __init__(self, owner_id, secret, amount):
        self.owner_id, self.secret, self.amount = owner_id, secret, amount

    def apply(self, state):
        if self.secret not in state.player(self.owner_id).secrets:
            return []
        return (RevealSecretEffect(self.owner_id, self.secret).apply(state)
                + DamageEffect(1-self.owner_id, self.amount, target_kind="hero",
                               source_player_id=self.owner_id, source_id=self.secret.instance_id,
                               spell_damage=True).apply(state))


def hero_damage_secret_reactions(state: GameState, event: Event) -> list[Effect]:
    if (event.event_type != "damage_dealt" or event.data.get("target_kind") != "hero"
            or event.target_player_id == state.current_player_id or not event.amount):
        return []
    owner_id = event.target_player_id
    return [EyeForEyeEffect(owner_id, secret, event.amount)
            for secret in state.player(owner_id).secrets if secret.card_id == "eye_for_an_eye"]
