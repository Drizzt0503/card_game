"""Translate mutable engine state and event payloads to detached values."""
from copy import deepcopy

from ..cards.card_registry import CARD_REGISTRY
from ..auras.card_cost import effective_card_cost
from ..cards.tokens import TOKEN_DEFINITIONS
from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..domain.hero import Hero
from ..domain.minion import Minion
from ..domain.player_state import PlayerState
from ..events.event import Event
from .models import CardInfo, CoreChoice, CoreEvent, CoreHero, CoreMinion, CorePlayer, CoreState, CoreWeapon


def card_info(card: CardInstance, cost: int | None = None) -> CardInfo:
    definition = card.definition
    return CardInfo(
        card.instance_id, card.card_id, card.name, definition.card_type,
        card.cost if cost is None else cost, definition.attack, definition.health,
        definition.description_zh, definition.tribe, definition.rarity, definition.overload, definition.durability, definition.choice_modes, definition.spell_power, card.cost_delta,
    )


def minion_info(minion: Minion) -> CoreMinion:
    definition = CARD_REGISTRY.get(minion.card_id)
    if definition is None or definition.card_type != "MINION":
        definition = TOKEN_DEFINITIONS.get(minion.card_id)
    if definition is None:
        # Custom test scenarios may contain a minion not in the card catalog.
        card = CardInfo(minion.instance_id, minion.card_id, minion.name, "MINION",
                        0, minion.attack, minion.max_hp, "", minion.tribe, "UNKNOWN")
    else:
        card = card_info(CardInstance(minion.instance_id, definition))
    return CoreMinion(card, minion.attack, minion.hp, minion.max_hp,
                      minion.can_attack, minion.attacks_remaining, tuple(sorted(minion.statuses | ({"windfury"} if minion.has_windfury else set()) | ({"enraged"} if minion.enraged else set()))),
                      minion.temporary_attack, tuple(sorted(minion.corrupted_by)), minion.attacks_made,
                      minion.summoning_sick, minion.charge_from_aura, minion.summon_order, minion.entered_turn, minion.spell_power, minion.trigger_ids,
                      minion.aura_ids, minion.attack_trigger_ids, minion._base_attack, minion._base_max_hp,
                      minion.buff_attack, minion.buff_health, minion.aura_attack, minion.aura_health)


def hero_info(hero: Hero) -> CoreHero:
    weapon = hero.weapon
    weapon_info = CoreWeapon(weapon.weapon_id, weapon.name, weapon.effective_attack, weapon.durability, weapon.heal_on_attack, weapon.windfury, weapon.attack_loss_on_minion, weapon.immune_while_attacking, weapon.attack, weapon.aura_attack) if weapon else None
    return CoreHero(hero.hp, hero.max_hp, hero.armor, hero.attack, hero.temporary_attack,
                    hero.hero_power_used, hero.hero_attack_used, tuple(sorted(hero.statuses | ({"immune"} if hero.ice_block_active else set()))), weapon_info,
                    max(hero.attacks_made, int(hero.hero_attack_used)), hero.attacks_remaining, hero.hero_id, hero.hero_power_id)


def player_info(player: PlayerState, state: GameState) -> CorePlayer:
    return CorePlayer(
        player.player_id, player.name, player.player_class, hero_info(player.hero),
        tuple(card_info(card, effective_card_cost(state, player.player_id, card)) for card in player.hand.cards),
        tuple(card_info(card) for card in player.deck.cards),
        tuple(minion_info(minion) for minion in player.board),
        player.mana, player.max_mana, player.fatigue, player.overload_pending, player.overload_locked, player.cards_played_this_turn,
        tuple(card_info(card) for card in player.secrets),
        player.next_spell_discount, player.next_secret_free, player.spells_free_turn, player.minions_played_this_turn, player.damage_floor_turn,
        tuple(card_info(card) for card in player.pending_spell_returns),
    )


def state_snapshot(state: GameState) -> CoreState:
    pending = state.pending_choice
    choice = (CoreChoice(pending.player_id, pending.kind, tuple(card_info(c) for c in pending.options))
              if pending is not None else None)
    return CoreState(state.turn_number, state.current_player_id, state.phase,
                     tuple(player_info(player, state) for player in state.players),
                     state.winner_id, state.game_over, state.opening_first_player_id, choice,state.turn_time_limit_seconds)


def event_snapshot(event: Event) -> CoreEvent:
    data = {key: minion_info(value) if isinstance(value, Minion) else deepcopy(value)
            for key, value in event.data.items()}
    return CoreEvent(event.event_type, event.source_id, event.target_id,
                     event.source_player_id, event.target_player_id, event.amount,
                     event.card_id, data)
