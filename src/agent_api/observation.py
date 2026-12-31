"""Player-visible state and events; never expose the trusted CoreState."""
from dataclasses import dataclass
from collections.abc import Iterable

from ..core.models import CardInfo, CoreEvent, CoreHero, CoreMinion, CoreState


@dataclass(frozen=True)
class PublicPlayer:
    player_id: int
    name: str
    player_class: str
    hero: CoreHero
    board: tuple[CoreMinion, ...]
    mana: int
    max_mana: int
    fatigue: int
    hand_count: int
    deck_count: int
    overload_pending: int = 0
    overload_locked: int = 0
    cards_played_this_turn: int = 0
    secret_count: int = 0
    next_spell_discount: int = 0
    next_secret_free: bool = False
    spells_free_turn: int | None = None
    minions_played_this_turn: int = 0
    damage_floor_turn: int | None = None
    pending_spell_returns: tuple[CardInfo, ...] = ()


@dataclass(frozen=True)
class PlayerObservation:
    player_id: int
    turn_number: int
    current_player_id: int
    phase: str
    self_player: PublicPlayer
    opponent: PublicPlayer
    hand: tuple[CardInfo, ...]
    game_over: bool
    winner_id: int | None
    choice_kind: str | None = None
    choice_options: tuple[CardInfo, ...] = ()
    secrets: tuple[CardInfo, ...] = ()
    turn_time_limit_seconds: int | None = None


@dataclass(frozen=True)
class VisibleEvent:
    event_type: str
    source_player_id: int | None
    target_player_id: int | None
    source_id: int | None
    target_id: int | None
    amount: int | None
    card_id: str | None
    data: tuple[tuple[str, str | int | bool | None], ...]


# Explicitly allow only known public events. Unknown future events are not
# forwarded until their visibility is defined.
_PUBLIC_EVENTS = frozenset({
    "attack_declared", "attack_cancelled", "attack_redirected", "card_played", "card_countered", "spell_redirected", "minion_summoned", "minion_died",
    "choice_opened", "choice_resolved", "secret_revealed", "secret_destroyed", "spell_return_queued", "spell_returned",
    "mulligan_completed", "coin_granted", "turn_started", "turn_ended", "hero_power_used", "hero_replaced", "hero_power_replaced",
    "damage_floor_granted", "damage_floor_expired", "damage_dealt", "damage_prevented", "immune_granted", "immune_expired", "divine_shield_lost", "stealth_lost", "damage_all_characters", "damage_all_other_characters",
    "damage_all_minions", "damage_all_enemy_minions", "damage_all_enemies", "fatigue_damage",
    "hero_died", "game_over", "healed", "heal_all_friendly_characters",
    "armor_gained", "temporary_attack_gained", "temporary_attack_expired", "weapon_equipped",
    "weapon_modified", "weapon_destroyed", "weapon_durability_changed",
    "charge_granted", "windfury_granted", "attack_set", "health_multiplied", "minion_stolen",
    "minion_return_failed", "minion_returned", "corrupted", "frozen", "thawed",
    "freeze_all_enemy_minions", "minion_transformed", "minion_silenced", "buffed", "mana_modified", "cost_modifier_set",
    "destroyed", "deathrattle_granted", "attack_trigger_granted", "health_set", "spell_power_granted", "overload_queued", "overload_locked",
})
_PRIVATE_CARD_EVENTS = frozenset({"card_drawn", "card_copied", "card_generated", "card_burned", "card_discarded"})
_PUBLIC_CARD_EVENTS = frozenset({"card_played", "card_countered", "minion_summoned", "minion_died", "coin_granted", "secret_revealed", "hero_replaced", "spell_return_queued", "spell_returned"})
# Nested minion objects and undocumented keys are deliberately excluded.
_VISIBLE_DATA_KEYS = frozenset({
    "target_kind", "source_kind", "turn_number", "mana", "power_id",
    "weapon_id", "reason", "cost_modifier", "temporary", "winner_id", "maximum", "prevented", "choice_kind", "choice_index", "trigger_id",
})


class ObservationBuilder:
    @staticmethod
    def build(state: CoreState, player_id: int) -> PlayerObservation:
        own = state.player(player_id)
        opponent = state.player(1 - player_id)

        def public(player) -> PublicPlayer:
            return PublicPlayer(
                player.player_id, player.name, player.player_class, player.hero, player.board,
                player.mana, player.max_mana, player.fatigue, player.hand_count, player.deck_count,
                player.overload_pending, player.overload_locked, player.cards_played_this_turn, len(player.secrets),
                player.next_spell_discount, player.next_secret_free, player.spells_free_turn, player.minions_played_this_turn, player.damage_floor_turn, player.pending_spell_returns,
            )

        choice = state.pending_choice
        return PlayerObservation(
            player_id, state.turn_number, state.current_player_id, state.phase,
            public(own), public(opponent), own.hand, state.game_over, state.winner_id,
            choice.kind if choice is not None else None,
            choice.options if choice is not None and choice.player_id == player_id else (),
            own.secrets, state.turn_time_limit_seconds,
        )

    @staticmethod
    def events_for_player(events: Iterable[CoreEvent], player_id: int) -> tuple[VisibleEvent, ...]:
        if type(player_id) is not int or player_id not in (0, 1):
            raise ValueError("player_id must be 0 or 1")
        visible = []
        for event in events:
            if event.event_type == "secret_played":
                own = event.source_player_id == player_id
                visible.append(VisibleEvent(
                    "secret_played", event.source_player_id, None,
                    event.source_id if own else None, None, event.amount,
                    event.card_id if own else None, (),
                ))
                continue
            private = event.event_type in _PRIVATE_CARD_EVENTS
            if not private and event.event_type not in _PUBLIC_EVENTS:
                continue
            # Do not disclose another player's unrevealed cards, including
            # failed draws/copies. Only the recipient can see the card ID.
            has_card_access = private and event.target_player_id == player_id
            hidden = private and not has_card_access
            visible.append(VisibleEvent(
                event.event_type, event.source_player_id, event.target_player_id,
                None if private else event.source_id,
                None if private else event.target_id,
                event.amount,
                event.card_id if has_card_access or event.event_type in _PUBLIC_CARD_EVENTS else None,
                () if hidden else tuple(sorted(
                    (key, value) for key, value in event.data.items()
                    if key in _VISIBLE_DATA_KEYS and type(value) in (str, int, bool, type(None))
                )),
            ))
        return tuple(visible)
