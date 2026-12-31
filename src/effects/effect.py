from abc import ABC, abstractmethod

from ..domain.card import CardDefinition, CardInstance
from ..auras.effect_modifiers import damage_amount, healing_is_damage, spell_power_multiplier
from ..cards.tokens import TOKEN_DEFINITIONS
from ..domain.game_state import GameState
from ..domain.minion import Minion
from ..domain.player_state import MAX_MANA
from ..domain.weapon import Weapon
from ..events.event import Event
from ..targeting.target import TargetKind, TargetRef


class Effect(ABC):
    @abstractmethod
    def apply(self, state: GameState) -> list[Event]:
        """Modify state and return facts about the modification."""


class EndTurnEffect(Effect):
    def __init__(self, player_id: int):
        self.player_id = player_id

    def apply(self, state: GameState) -> list[Event]:
        return [Event("turn_ended", source_player_id=self.player_id,
                      data={"turn_number": state.turn_number})]


class SummonEffect(Effect):
    def __init__(self, player_id: int, card: CardInstance, position: int | None = None):
        self.player_id = player_id
        self.card = card
        self.position = position

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.player_id)
        if len(player.board) >= 7:
            return []
        minion = Minion.from_card(self.card)
        minion.can_attack = "charge" in minion.statuses and minion.attack_limit > 0
        minion.summoning_sick = not minion.can_attack
        minion.attacks_remaining = minion.attack_limit
        minion.summon_order = state.allocate_summon_order()
        minion.entered_turn = state.turn_number
        position = len(player.board) if self.position is None else self.position
        player.board.insert(position, minion)
        state.note_entity_id(minion.instance_id)
        return [Event(
            event_type="minion_summoned",
            source_player_id=self.player_id,
            source_id=minion.instance_id,
            card_id=minion.card_id,
            data={"minion": minion},
        )]


class SummonTokenEffect(Effect):
    """Create a token at resolution time, not when building legal actions."""
    def __init__(self, player_id: int, token_id: str, anchor_id: int | None = None, *, left: bool = False):
        self.player_id = player_id
        self.definition = TOKEN_DEFINITIONS[token_id]
        self.anchor_id = anchor_id
        self.left = left

    def apply(self, state: GameState) -> list[Event]:
        if len(state.player(self.player_id).board) >= 7:
            return []
        card = CardInstance(state.allocate_entity_id(), self.definition)
        board = state.player(self.player_id).board
        position = next((i + (not self.left) for i, m in enumerate(board)
                         if m.instance_id == self.anchor_id), None)
        return SummonEffect(self.player_id, card, position).apply(state)


class DamageEffect(Effect):
    def __init__(
        self,
        target_player_id: int,
        amount: int,
        *,
        target_kind: str,
        target_id: int | None = None,
        source_player_id: int | None = None,
        source_id: int | None = None,
        spell_damage: bool = False,
        hero_power: bool = False,
    ):
        self.target_player_id = target_player_id
        self.amount = amount
        self.target_kind = target_kind
        self.target_id = target_id
        self.source_player_id = source_player_id
        self.source_id = source_id
        self.spell_damage = spell_damage
        self.hero_power = hero_power

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.target_player_id)
        amount = self.amount
        if self.source_player_id is not None:
            amount = damage_amount(state, self.source_player_id, amount,
                                   spell=self.spell_damage, hero_power=self.hero_power)
        if amount <= 0:
            return []
        if self.target_kind == "hero":
            target = player.hero
        elif self.target_kind == "minion":
            target = next(
                (m for m in player.board if m.instance_id == self.target_id),
                None,
            )
            if target is None:
                return []
        else:
            raise ValueError(f"Unknown damage target kind: {self.target_kind}")
        if getattr(target, "immune", False) or "immune" in target.statuses:
            return [Event("damage_prevented", source_player_id=self.source_player_id,
                          target_player_id=self.target_player_id, source_id=self.source_id,
                          target_id=self.target_id, amount=0,
                          data={"target_kind": self.target_kind, "prevented": amount, "reason": "immune"})]
        if "divine_shield" in target.statuses:
            target.statuses.remove("divine_shield")
            return [Event("divine_shield_lost", source_player_id=self.source_player_id,
                          target_player_id=self.target_player_id, source_id=self.source_id,
                          target_id=self.target_id, amount=0,
                          data={"target_kind": self.target_kind, "prevented": amount})]
        if self.target_kind == "hero":
            from ..secrets.engine import block_lethal_damage
            blocked = block_lethal_damage(state, self.target_player_id, amount)
            if blocked:
                return blocked + [Event("damage_prevented", source_player_id=self.source_player_id,
                                        target_player_id=self.target_player_id, source_id=self.source_id,
                                        amount=0, data={"target_kind": "hero", "prevented": amount,
                                                        "reason": "ice_block"})]
        health_before = target.hp
        target.take_damage(amount)
        if self.target_kind == "minion" and health_before > 0 and player.damage_floor_turn == state.turn_number:
            target.hp = max(1, target.hp)
            if health_before == target.hp:
                return [Event("damage_prevented", source_player_id=self.source_player_id,
                              target_player_id=self.target_player_id, source_id=self.source_id,
                              target_id=self.target_id, amount=0,
                              data={"target_kind": "minion", "reason": "commanding_shout", "prevented": amount})]
        events = [Event(
            event_type="damage_dealt",
            source_player_id=self.source_player_id,
            target_player_id=self.target_player_id,
            source_id=self.source_id,
            target_id=self.target_id,
            amount=amount,
            data={"target_kind": self.target_kind},
        )]
        # Before the 2018 keyword change, damage from a minion's own
        # triggered ability also broke its Stealth.
        if self.source_id is not None and self.source_player_id is not None:
            source = next((m for m in state.player(self.source_player_id).board
                           if m.instance_id == self.source_id), None)
            if source is not None:
                if "stealth" in source.statuses:
                    source.statuses.remove("stealth")
                    events.append(Event("stealth_lost", target_player_id=self.source_player_id,
                                        target_id=self.source_id))
                # Damage-source text applies even if the source is dying from
                # simultaneous retaliation. Prevented damage returns earlier.
                if self.target_kind == "minion" and target.alive and "poison_on_damage" in source.trigger_ids:
                    events.extend(DestroyEffect(self.target_player_id, self.target_id).apply(state))
                if "freeze_attack_target" in source.attack_trigger_ids:
                    events.extend(FreezeEffect(self.target_player_id, self.target_id, self.target_kind).apply(state))
        return events


class DrawEffect(Effect):
    def __init__(self, player_id: int, amount: int = 1, cost_delta: int = 0):
        self.player_id = player_id
        self.amount = amount
        self.cost_delta = cost_delta

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.player_id)
        events = []
        for _ in range(self.amount):
            card = player.deck.draw()
            if card is None:
                player.fatigue += 1
                events.extend(DamageEffect(
                    self.player_id, player.fatigue, target_kind="hero",
                ).apply(state))
                events.append(Event(
                    event_type="fatigue_damage",
                    target_player_id=self.player_id,
                    amount=player.fatigue,
                ))
                continue
            state.note_entity_id(card.instance_id)
            card.cost_delta += self.cost_delta
            received = player.hand.add(card)
            events.append(Event(
                event_type="card_drawn" if received else "card_burned",
                target_player_id=self.player_id,
                card_id=card.card_id,
                data={"reason": "draw"} if not received else {},
            ))
        return events


class HealEffect(Effect):
    def __init__(self, target_player_id: int, amount: int | None, target_kind: str, target_id: int | None = None,
                 *, source_player_id: int | None = None, source_id: int | None = None, source_kind: str | None = None):
        self.target_player_id = target_player_id
        self.amount = amount
        self.target_kind = target_kind
        self.target_id = target_id
        self.source_player_id, self.source_id, self.source_kind = source_player_id, source_id, source_kind

    def apply(self, state: GameState) -> list[Event]:
        return _heal_targets(state, [(self.target_player_id,self.target_kind,self.target_id)], self.amount,
                             self.source_player_id,self.source_id,self.source_kind)


def _heal_targets(state, targets, amount, source_player_id=None, source_id=None, source_kind=None):
    # Capture modifiers once for a simultaneous batch, even when Auchenai
    # or Velen is killed by another target in that same batch.
    converted = source_player_id is not None and healing_is_damage(state,source_player_id)
    multiplier = (spell_power_multiplier(state,source_player_id)
                  if source_player_id is not None and source_kind in ("SPELL","HERO_POWER") else 1)
    bonus = (damage_amount(state,source_player_id,0,spell=True)
             if converted and source_kind=="SPELL" else 0)
    events=[]
    for owner,kind,entity_id in targets:
        p=state.player(owner)
        target=p.hero if kind=="hero" else next((m for m in p.board if m.instance_id==entity_id),None)
        if target is None or not target.alive:
            continue
        proposed=(target.max_hp if amount is None else amount)*multiplier
        if converted:
            events.extend(DamageEffect(owner,proposed+bonus,target_kind=kind,target_id=entity_id,
                                       source_player_id=source_player_id,source_id=source_id).apply(state))
            continue
        healed=min(proposed,max(0,target.max_hp-target.hp))
        if healed>0:
            target.hp+=healed
            events.append(Event("healed",source_player_id=source_player_id,source_id=source_id,
                                target_player_id=owner,target_id=entity_id,amount=healed,data={"target_kind":kind}))
    return events


class HealAllMinionsEffect(Effect):
    def __init__(self, source_player_id, amount, source_id=None, source_kind="SPELL"):
        self.source_player_id,self.amount,self.source_id,self.source_kind=source_player_id,amount,source_id,source_kind

    def apply(self,state):
        targets=[(p.player_id,"minion",m.instance_id) for p in state.players for m in p.board if m.alive]
        return _heal_targets(state,targets,self.amount,self.source_player_id,self.source_id,self.source_kind)


class GainArmorEffect(Effect):
    def __init__(self, player_id: int, amount: int):
        self.player_id = player_id
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        state.player(self.player_id).hero.armor += self.amount
        return [Event("armor_gained", target_player_id=self.player_id, amount=self.amount)]


class TemporaryAttackEffect(Effect):
    def __init__(self, player_id: int, amount: int):
        self.player_id = player_id
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        state.player(self.player_id).hero.temporary_attack += self.amount
        return [Event("temporary_attack_gained", target_player_id=self.player_id, amount=self.amount)]


class EquipWeaponEffect(Effect):
    def __init__(self, player_id: int, weapon: Weapon):
        self.player_id = player_id
        self.weapon = weapon

    def apply(self, state: GameState) -> list[Event]:
        hero = state.player(self.player_id).hero
        events = DestroyWeaponEffect(self.player_id).apply(state)
        hero.weapon = self.weapon
        # A new weapon does not reset the hero's once-per-turn attack.
        return events + [Event("weapon_equipped", target_player_id=self.player_id,
                               amount=self.weapon.effective_attack,
                               data={"weapon_id": self.weapon.weapon_id})]


class ModifyWeaponEffect(Effect):
    def __init__(self, player_id: int, attack: int, durability: int = 0):
        self.player_id = player_id
        self.attack = attack
        self.durability = durability

    def apply(self, state: GameState) -> list[Event]:
        weapon = state.player(self.player_id).hero.weapon
        if weapon is None:
            return []
        weapon.attack += self.attack
        if not weapon.attack_loss_on_minion:
            weapon.attack = max(0,weapon.attack)
        weapon.durability = max(0, weapon.durability + self.durability)
        events = [Event("weapon_modified", target_player_id=self.player_id,
                        amount=self.attack)] if self.attack else []
        if self.durability:
            events.append(Event("weapon_durability_changed", target_player_id=self.player_id,
                                amount=weapon.durability, data={"weapon_id": weapon.weapon_id}))
        if weapon.destroyed:
            events.extend(DestroyWeaponEffect(self.player_id).apply(state))
        return events


class DestroyWeaponEffect(Effect):
    def __init__(self, player_id: int):
        self.player_id = player_id

    def apply(self, state: GameState) -> list[Event]:
        hero = state.player(self.player_id).hero
        if hero.weapon is None:
            return []
        weapon_id = hero.weapon.weapon_id
        hero.weapon = None
        return [Event("weapon_destroyed", target_player_id=self.player_id,
                      data={"weapon_id": weapon_id})]


def _damage_batch(
    state: GameState, targets: list[TargetRef], amount: int,
    source_player_id: int, *, spell_damage: bool, source_id: int | None = None,
) -> list[Event]:
    """Resolve one simultaneous damage batch before the resolver checks deaths."""
    if spell_damage:
        amount = damage_amount(state,source_player_id,amount,spell=True)
    events = []
    for target in targets:
        events.extend(DamageEffect(
            target.player_id, amount, target_kind=target.kind.value,
            target_id=target.entity_id, source_player_id=source_player_id, source_id=source_id,
        ).apply(state))
    return events


def _minion_targets(player) -> list[TargetRef]:
    return [TargetRef(TargetKind.MINION, player.player_id, minion.instance_id)
            for minion in player.board if minion.alive]


class DamageAllCharactersEffect(Effect):
    def __init__(self, source_player_id: int, amount: int, *, spell_damage: bool = True,
                 source_id: int | None = None):
        self.source_player_id = source_player_id
        self.amount = amount
        self.spell_damage = spell_damage
        self.source_id = source_id

    def apply(self, state: GameState) -> list[Event]:
        targets = []
        for player in state.players:
            targets.append(TargetRef(TargetKind.HERO, player.player_id))
            targets.extend(_minion_targets(player))
        events = _damage_batch(state, targets, self.amount, self.source_player_id,
                               spell_damage=self.spell_damage, source_id=self.source_id)
        return events + [Event("damage_all_characters", source_player_id=self.source_player_id,
                               source_id=self.source_id, amount=self.amount)]


class DamageAllOtherCharactersEffect(Effect):
    def __init__(self, source_player_id: int, source_minion_id: int, amount: int):
        self.source_player_id = source_player_id
        self.source_minion_id = source_minion_id
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        source = TargetRef(TargetKind.MINION, self.source_player_id, self.source_minion_id)
        targets = []
        for player in state.players:
            targets.append(TargetRef(TargetKind.HERO, player.player_id))
            targets.extend(target for target in _minion_targets(player) if target != source)
        events = _damage_batch(state, targets, self.amount, self.source_player_id,
                               spell_damage=False, source_id=self.source_minion_id)
        return events + [Event("damage_all_other_characters", source_player_id=self.source_player_id,
                               source_id=self.source_minion_id, amount=self.amount)]


class DamageAllMinionsEffect(Effect):
    def __init__(self, source_player_id: int, amount: int, spell_damage: bool = True, source_id: int | None = None):
        self.source_player_id = source_player_id
        self.amount = amount
        self.spell_damage = spell_damage
        self.source_id = source_id

    def apply(self, state: GameState) -> list[Event]:
        targets = [target for player in state.players for target in _minion_targets(player)]
        events = _damage_batch(state, targets, self.amount, self.source_player_id,
                               spell_damage=self.spell_damage, source_id=self.source_id)
        return events + [Event("damage_all_minions", source_player_id=self.source_player_id,
                               source_id=self.source_id, amount=self.amount)]


class DamageOtherEnemyCharactersEffect(Effect):
    def __init__(self, source_player_id: int, primary_target: TargetRef, amount: int):
        self.source_player_id = source_player_id
        self.primary_target = primary_target
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        events: list[Event] = []
        targets = [TargetRef(TargetKind.HERO, enemy.player_id)] + [
            TargetRef(TargetKind.MINION, enemy.player_id, m.instance_id)
            for m in enemy.board
        ]
        for target in targets:
            if target == self.primary_target:
                continue
            events.extend(DamageEffect(
                target.player_id, self.amount, target_kind=target.kind.value,
                target_id=target.entity_id, source_player_id=self.source_player_id,
                spell_damage=True,
            ).apply(state))
        return events


class DrawPerDamagedFriendlyMinionEffect(Effect):
    def __init__(self, player_id: int):
        self.player_id = player_id

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.player_id)
        amount = sum(1 for m in player.board if m.hp < m.max_hp)
        if player.hero.hp < player.hero.max_hp:
            amount += 1
        return DrawEffect(self.player_id, amount).apply(state)


class GrantChargeEffect(Effect):
    def __init__(self, player_id: int, target_id: int):
        self.player_id = player_id
        self.target_id = target_id

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None:
            return []
        minion.statuses.add("charge")
        minion.summoning_sick = False
        minion.attacks_remaining = max(0, minion.attack_limit - minion.attacks_made)
        minion.can_attack = (minion.attacks_remaining > 0 and "frozen" not in minion.statuses)
        return [Event("charge_granted", target_player_id=self.player_id,
                      target_id=self.target_id)]


class GrantWindfuryEffect(Effect):
    def __init__(self, player_id: int, target_id: int):
        self.player_id = player_id
        self.target_id = target_id

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None or not minion.alive or "windfury" in minion.statuses:
            return []
        was_ready = not minion.summoning_sick or minion.charge_from_aura
        minion.statuses.add("windfury")
        minion.attacks_remaining = max(0, minion.attack_limit - minion.attacks_made)
        if self.player_id == state.current_player_id:
            minion.can_attack = (was_ready and minion.attacks_remaining > 0
                                 and "frozen" not in minion.statuses)
        return [Event("windfury_granted", target_player_id=self.player_id,
                      target_id=self.target_id)]


class SetAttackEffect(Effect):
    def __init__(self, target_player_id: int, target_id: int, attack: int):
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.attack = attack

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.target_player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None:
            return []
        # A stat setter overrides earlier enchantments on that stat, while
        # continuous auras are re-applied to the new base value.
        minion._base_attack = self.attack
        minion.buff_attack = 0
        minion.temporary_attack = 0
        minion.attack = self.attack + minion.aura_attack
        return [Event("attack_set", target_player_id=self.target_player_id,
                      target_id=self.target_id, amount=self.attack)]


class MultiplyHealthEffect(Effect):
    def __init__(self, target_player_id: int, target_id: int, multiplier: int):
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.multiplier = multiplier

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.target_player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None:
            return []
        if not minion.alive or self.multiplier < 1:
            return []
        increase = minion.hp * (self.multiplier - 1)
        minion.buff_health += increase
        minion.max_hp += increase
        minion.hp += increase
        return [Event("health_multiplied", target_player_id=self.target_player_id,
                      target_id=self.target_id, amount=self.multiplier)]


class StealMinionEffect(Effect):
    def __init__(self, source_player_id: int, target_player_id: int, target_id: int):
        self.source_player_id = source_player_id
        self.target_player_id = target_player_id
        self.target_id = target_id

    def apply(self, state: GameState) -> list[Event]:
        source = state.player(self.source_player_id)
        enemy = state.player(self.target_player_id)
        if source is enemy:
            return []
        for index, minion in enumerate(enemy.board):
            if minion.instance_id == self.target_id and minion.alive:
                if len(source.board) >= 7:
                    # A triggered control effect may resolve after the board
                    # fills. The target is destroyed rather than silently ignored.
                    return DestroyEffect(self.target_player_id, self.target_id).apply(state)
                source.board.append(enemy.board.pop(index))
                minion.entered_turn = state.turn_number
                minion.summoning_sick = "charge" not in minion.statuses
                minion.charge_from_aura = False
                minion.attacks_made = 0
                minion.attacks_remaining = minion.attack_limit
                minion.can_attack = minion.attacks_remaining > 0 and not minion.summoning_sick and "frozen" not in minion.statuses
                return [Event("minion_stolen", source_player_id=self.source_player_id,
                              target_player_id=self.target_player_id, target_id=self.target_id)]
        return []


class RandomEnemyControlEffect(Effect):
    def __init__(self, player_id: int, rng):
        self.player_id = player_id
        self.rng = rng

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.player_id)
        candidates = [minion for minion in enemy.board if minion.alive]
        if not candidates:
            return []
        target = self.rng.choice(candidates)
        return StealMinionEffect(self.player_id, enemy.player_id, target.instance_id).apply(state)


class CopyRandomHandCardEffect(Effect):
    def __init__(self, source_player_id: int, target_player_id: int, rng):
        self.source_player_id = source_player_id
        self.target_player_id = target_player_id
        self.rng = rng

    def apply(self, state: GameState) -> list[Event]:
        enemy_hand = state.player(self.target_player_id).hand.cards
        if not enemy_hand:
            return []
        card = self.rng.choice(enemy_hand)
        source = state.player(self.source_player_id)
        received = source.hand.add(CardInstance(state.allocate_entity_id(), card.definition, card.cost_delta))
        return [Event("card_copied" if received else "card_burned",
                      target_player_id=self.source_player_id, card_id=card.card_id,
                      data={"reason": "copy"} if not received else {})]


class ReturnToHandEffect(Effect):
    def __init__(self, source_player_id: int, target_player_id: int, target_id: int, cost_delta: int = 0):
        self.source_player_id = source_player_id
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.cost_delta = cost_delta

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.target_player_id)
        for index, minion in enumerate(player.board):
            if minion.instance_id == self.target_id:
                from ..cards.card_registry import CARD_REGISTRY
                from ..cards.tokens import TOKEN_DEFINITIONS
                definition = CARD_REGISTRY.get(minion.card_id)
                if definition is None or definition.card_type != "MINION":
                    definition = TOKEN_DEFINITIONS.get(minion.card_id)
                if definition is None or definition.card_type != "MINION":
                    return []
                if not player.hand.add(CardInstance(minion.instance_id, definition, self.cost_delta)):
                    # An attempted bounce into a full hand destroys the minion.
                    # Leave death processing to the normal effect resolver.
                    minion.hp = 0
                    return [Event("minion_return_failed", source_player_id=self.source_player_id,
                                  target_player_id=self.target_player_id, target_id=self.target_id,
                                  data={"reason": "hand_full"})]
                player.board.pop(index)
                return [Event("minion_returned", source_player_id=self.source_player_id,
                              target_player_id=self.target_player_id, target_id=self.target_id)]
        return []


class ReturnAllMinionsEffect(Effect):
    def __init__(self, source_player_id: int):
        self.source_player_id = source_player_id

    def apply(self, state: GameState) -> list[Event]:
        events: list[Event] = []
        for player in state.players:
            for minion in list(player.board):
                events.extend(ReturnToHandEffect(
                    self.source_player_id, player.player_id, minion.instance_id
                ).apply(state))
        return events


class CorruptEffect(Effect):
    def __init__(self, source_player_id: int, target_player_id: int, target_id: int):
        self.source_player_id = source_player_id
        self.target_player_id = target_player_id
        self.target_id = target_id

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.target_player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None:
            return []
        minion.statuses.add("corrupted")
        minion.corrupted_by.add(self.source_player_id)
        return [Event("corrupted", source_player_id=self.source_player_id,
                      target_player_id=self.target_player_id, target_id=self.target_id)]


class DamageThenDrawIfKilledEffect(Effect):
    def __init__(self, source_player_id: int, target_player_id: int, target_id: int, amount: int):
        self.source_player_id = source_player_id
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.target_player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None or not minion.alive:
            return []
        events = DamageEffect(
            self.target_player_id, self.amount, target_kind="minion",
            target_id=self.target_id, source_player_id=self.source_player_id, spell_damage=True,
        ).apply(state)
        if not minion.alive:
            events.extend(DrawEffect(self.source_player_id).apply(state))
        return events


class DiscardRandomEffect(Effect):
    def __init__(self, player_id: int, rng):
        self.player_id = player_id
        self.rng = rng

    def apply(self, state: GameState) -> list[Event]:
        hand = state.player(self.player_id).hand.cards
        if not hand:
            return []
        card = self.rng.choice(hand)
        hand.remove(card)
        return [Event("card_discarded", target_player_id=self.player_id,
                      card_id=card.card_id)]


class SplitEnemyDamageEffect(Effect):
    """Split total spell damage into individual one-point random hits."""
    def __init__(self, source_player_id: int, amount: int, rng):
        self.source_player_id = source_player_id
        self.amount = amount
        self.rng = rng

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        hits = damage_amount(state,self.source_player_id,self.amount,spell=True)
        events = []
        for _ in range(hits):
            targets = _minion_targets(enemy)
            if enemy.hero.alive:
                targets.append(TargetRef(TargetKind.HERO, enemy.player_id))
            if not targets:
                break
            target = self.rng.choice(targets)
            events.extend(DamageEffect(
                target.player_id, 1, target_kind=target.kind.value,
                target_id=target.entity_id, source_player_id=self.source_player_id,
            ).apply(state))
        return events


class RandomEnemyMinionDamageEffect(Effect):
    """Select distinct minions, then resolve the damage as one batch."""
    def __init__(self, source_player_id: int, amount: int, count: int, rng):
        self.source_player_id = source_player_id
        self.amount = amount
        self.count = count
        self.rng = rng

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        targets = _minion_targets(enemy)
        if not targets:
            return []
        selected = self.rng.sample(targets, min(self.count, len(targets)))
        return _damage_batch(state, selected, self.amount, self.source_player_id, spell_damage=True)


class FreezeAllEnemyMinionsEffect(Effect):
    def __init__(self, source_player_id: int):
        self.source_player_id = source_player_id

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        events = []
        for minion in enemy.board:
            events.extend(FreezeEffect(enemy.player_id, minion.instance_id).apply(state))
        return events + [Event("freeze_all_enemy_minions", source_player_id=self.source_player_id)]


class TransformMinionEffect(Effect):
    def __init__(self, target_player_id: int, target_id: int, card):
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.card = card

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.target_player_id)
        for index, minion in enumerate(player.board):
            if minion.instance_id == self.target_id:
                transformed = Minion.from_card(CardInstance(minion.instance_id, self.card))
                transformed.summon_order = minion.summon_order
                transformed.entered_turn = minion.entered_turn
                transformed.attacks_made = minion.attacks_made
                transformed.summoning_sick = minion.summoning_sick and "charge" not in transformed.statuses
                transformed.attacks_remaining = max(0, transformed.attack_limit - transformed.attacks_made)
                transformed.can_attack = not transformed.summoning_sick and transformed.attacks_remaining > 0
                player.board[index] = transformed
                return [Event("minion_transformed", target_player_id=self.target_player_id,
                              target_id=self.target_id)]
        return []


class RandomChoiceEffect(Effect):
    def __init__(self, choices: list[Effect], rng):
        if not choices:
            raise ValueError("RandomChoiceEffect requires at least one choice")
        self.choices = choices
        self.rng = rng

    def apply(self, state: GameState) -> list[Event]:
        return self.rng.choice(self.choices).apply(state)


class FreezeEffect(Effect):
    def __init__(self, target_player_id: int, target_id: int | None, target_kind: str = "minion"):
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.target_kind = target_kind

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.target_player_id)
        if self.target_kind == "hero":
            target = player.hero
        else:
            target = next((m for m in player.board if m.instance_id == self.target_id), None)
        if target is None or not target.alive or "frozen" in target.statuses:
            return []
        target.statuses.add("frozen")
        if self.target_kind == "minion":
            target.can_attack = False
        return [Event("frozen", target_player_id=self.target_player_id, target_id=self.target_id)]


class ThawEffect(Effect):
    """Thaw only characters that missed an available attack this turn."""
    def __init__(self, player_id: int):
        self.player_id = player_id

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.player_id)
        events = []
        hero = player.hero
        if hero.alive and "frozen" in hero.statuses and hero.attacks_remaining > 0:
            hero.statuses.remove("frozen")
            events.append(Event("thawed", target_player_id=self.player_id))
        for minion in player.board:
            if (minion.alive and "frozen" in minion.statuses
                    and (not minion.summoning_sick or minion.charge_from_aura)
                    and minion.attacks_made < minion.attack_limit):
                minion.statuses.remove("frozen")
                events.append(Event("thawed", target_player_id=self.player_id,
                                    target_id=minion.instance_id))
        return events


class BuffEffect(Effect):
    def __init__(self, target_player_id: int, target_kind: str, target_id: int | None = None,
                 attack: int = 0, health: int = 0, status: str | None = None,
                 temporary: bool = False):
        self.target_player_id = target_player_id
        self.target_kind = target_kind
        self.target_id = target_id
        self.attack = attack
        self.health = health
        self.status = status
        self.temporary = temporary

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.target_player_id)
        if self.target_kind == "hero":
            target = player.hero
            target.temporary_attack += self.attack
            if self.health:
                target.max_hp += self.health
                target.hp += self.health
        else:
            target = next((m for m in player.board if m.instance_id == self.target_id), None)
            if target is None:
                return []
            if self.temporary:
                target.temporary_attack += self.attack
            else:
                target.buff_attack += self.attack
            target.attack += self.attack
            if self.health:
                target.buff_health += self.health
                target.max_hp += self.health
                target.hp += self.health
            if self.status:
                target.statuses.add(self.status)
        return [Event("buffed", target_player_id=self.target_player_id,
                      target_id=self.target_id, data={"temporary": self.temporary})]


class BuffFriendlyBoardEffect(Effect):
    """Resolve the board at execution, after any pre-spell summon triggers."""
    def __init__(self, player_id, attack=0, health=0, temporary=False, tribe=None, exclude_id=None):
        self.player_id = player_id
        self.attack = attack
        self.health = health
        self.temporary = temporary
        self.tribe = tribe
        self.exclude_id = exclude_id

    def apply(self, state: GameState) -> list[Event]:
        events = []
        for minion in state.player(self.player_id).board:
            if minion.alive and minion.instance_id != self.exclude_id and (self.tribe is None or self.tribe == minion.tribe):
                events.extend(BuffEffect(self.player_id, "minion", minion.instance_id,
                                         attack=self.attack, health=self.health,
                                         temporary=self.temporary).apply(state))
        return events


class RandomOtherFriendlyHealthBuffEffect(Effect):
    def __init__(self, player_id: int, source_id: int, amount: int, rng, attack: bool = False):
        self.player_id = player_id
        self.source_id = source_id
        self.amount = amount
        self.rng = rng
        self.attack = attack

    def apply(self, state: GameState) -> list[Event]:
        board = state.player(self.player_id).board
        if not any(m.alive and m.instance_id == self.source_id for m in board):
            return []
        candidates = [m for m in board if m.alive and m.instance_id != self.source_id]
        if not candidates:
            return []
        target = self.rng.choice(candidates)
        events = BuffEffect(self.player_id, "minion", target.instance_id,
                            health=0 if self.attack else self.amount,
                            attack=self.amount if self.attack else 0).apply(state)
        return [Event("buffed", source_player_id=self.player_id, source_id=self.source_id,
                      target_player_id=self.player_id, target_id=target.instance_id,
                      amount=self.amount, data={"temporary": False})] if events else []


class ModifyManaEffect(Effect):
    def __init__(self, player_id: int, amount: int, maximum: bool = False, fill: bool = False):
        self.player_id = player_id
        self.amount = amount
        self.maximum = maximum
        self.fill = fill

    def apply(self, state: GameState) -> list[Event]:
        player = state.player(self.player_id)
        if self.maximum:
            before = player.max_mana
            # Empty crystals increase capacity, not available mana this turn.
            player.max_mana = max(0, min(MAX_MANA, player.max_mana + self.amount))
            amount = player.max_mana - before
            if amount > 0 and self.fill:
                player.mana = min(MAX_MANA - player.overload_locked, player.mana + amount)
            if amount < 0:
                # Prefer losing an empty crystal. Preserve any temporary mana
                # gained above permanent capacity (e.g. Innervate).
                unlocked_before = before - player.overload_locked
                temporary_excess = max(0, player.mana - unlocked_before)
                player.overload_locked = min(player.overload_locked, player.max_mana)
                player.mana = min(player.mana, player.max_mana - player.overload_locked + temporary_excess)
        else:
            before = player.mana
            player.mana = max(0, min(MAX_MANA - player.overload_locked, player.mana + self.amount))
            amount = player.mana - before
        return [Event("mana_modified", target_player_id=self.player_id, amount=amount,
                      data={"maximum": self.maximum})]


class GenerateCardEffect(Effect):
    def __init__(self, player_id: int, definition: CardDefinition):
        self.player_id = player_id
        self.definition = definition

    def apply(self, state: GameState) -> list[Event]:
        card = CardInstance(state.allocate_entity_id(), self.definition)
        received = state.player(self.player_id).hand.add(card)
        return [Event("card_generated" if received else "card_burned",
                      target_player_id=self.player_id, card_id=card.card_id,
                      data={"reason": "generate"})]


class DestroyEffect(Effect):
    def __init__(self, target_player_id: int, target_id: int):
        self.target_player_id = target_player_id
        self.target_id = target_id

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.target_player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None:
            return []
        minion.hp = 0
        return [Event("destroyed", target_player_id=self.target_player_id, target_id=self.target_id)]


class SetHealthEffect(Effect):
    def __init__(self, target_player_id: int, target_id: int, health: int):
        self.target_player_id = target_player_id
        self.target_id = target_id
        self.health = health

    def apply(self, state: GameState) -> list[Event]:
        minion = next((m for m in state.player(self.target_player_id).board
                       if m.instance_id == self.target_id), None)
        if minion is None:
            return []
        if not minion.alive:
            return []
        minion._base_max_hp = self.health
        minion.buff_health = 0
        minion.max_hp = self.health + minion.aura_health
        minion.hp = minion.max_hp
        return [Event("health_set", target_player_id=self.target_player_id,
                      target_id=self.target_id, amount=self.health)]


class DamageAllEnemyMinionsEffect(Effect):
    def __init__(self, source_player_id: int, amount: int):
        self.source_player_id = source_player_id
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        events = _damage_batch(state, _minion_targets(enemy), self.amount,
                               self.source_player_id, spell_damage=True)
        return events + [Event("damage_all_enemy_minions", source_player_id=self.source_player_id,
                               amount=self.amount)]


class DamageAllEnemiesEffect(Effect):
    def __init__(self, source_player_id: int, amount: int):
        self.source_player_id = source_player_id
        self.amount = amount

    def apply(self, state: GameState) -> list[Event]:
        enemy = state.player(1 - self.source_player_id)
        targets = [TargetRef(TargetKind.HERO, enemy.player_id)] + _minion_targets(enemy)
        events = _damage_batch(state, targets, self.amount,
                               self.source_player_id, spell_damage=True)
        return events + [Event("damage_all_enemies", source_player_id=self.source_player_id,
                               amount=self.amount)]


class HealAllFriendlyMinionsEffect(Effect):
    def __init__(self, player_id: int, amount: int, source_id: int | None = None):
        self.player_id = player_id
        self.amount = amount
        self.source_id = source_id

    def apply(self, state: GameState) -> list[Event]:
        board = state.player(self.player_id).board
        if self.source_id is not None and not any(
            minion.alive and minion.instance_id == self.source_id for minion in board
        ):
            return []
        return _heal_targets(state,[(self.player_id,"minion",m.instance_id) for m in board],self.amount,
                             self.player_id,self.source_id)


class HealAllFriendlyCharactersEffect(Effect):
    def __init__(self, player_id: int, amount: int, source_kind=None, source_id=None):
        self.player_id = player_id
        self.amount = amount
        self.source_kind,self.source_id=source_kind,source_id

    def apply(self, state: GameState) -> list[Event]:
        targets=[(self.player_id,"hero",None)]+[(self.player_id,"minion",m.instance_id) for m in state.player(self.player_id).board]
        events=_heal_targets(state,targets,self.amount,self.player_id,self.source_id,self.source_kind)
        return events + [Event("heal_all_friendly_characters", target_player_id=self.player_id,amount=self.amount)]
