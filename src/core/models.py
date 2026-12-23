"""Value objects exposed by the game core, independent of engine objects."""
from dataclasses import dataclass, field
from ..domain.card import ChoiceMode


@dataclass(frozen=True)
class GameConfig:
    seed: int | None = None
    player_classes: tuple[str, str] = ("MAGE", "MAGE")
    deck_lists: tuple[tuple[str, ...], tuple[str, ...]] | None = None
    defer_mulligan: bool = True


@dataclass(frozen=True)
class CardInfo:
    instance_id: int
    card_id: str
    name: str
    card_type: str
    cost: int
    attack: int
    health: int
    description: str
    tribe: str | None
    rarity: str
    overload: int = 0
    durability: int = 0
    choice_modes: tuple[ChoiceMode, ...] = ()
    spell_power: int = 0
    cost_delta: int = 0


@dataclass(frozen=True)
class CoreMinion:
    card: CardInfo
    attack: int
    hp: int
    max_hp: int
    can_attack: bool
    attacks_remaining: int
    statuses: tuple[str, ...]
    temporary_attack: int = 0
    corrupted_by: tuple[int, ...] = ()
    attacks_made: int = 0
    summoning_sick: bool = True
    charge_from_aura: bool = False
    summon_order: int = 0
    entered_turn: int | None = None
    spell_power: int = 0

    trigger_ids: tuple[str, ...] = ()
    aura_ids: tuple[str, ...] = ()
    attack_trigger_ids: tuple[str, ...] = ()
    base_attack: int = 0
    base_max_hp: int = 0
    buff_attack: int = 0
    buff_health: int = 0
    aura_attack: int = 0
    aura_health: int = 0

    @property
    def instance_id(self) -> int:
        return self.card.instance_id

    @property
    def card_id(self) -> str:
        return self.card.card_id


@dataclass(frozen=True)
class CoreWeapon:
    weapon_id: str
    name: str
    attack: int
    durability: int
    heal_on_attack: int = 0
    windfury: bool = False
    attack_loss_on_minion: bool = False
    immune_while_attacking: bool = False
    base_attack: int | None = None
    aura_attack: int = 0


@dataclass(frozen=True)
class CoreHero:
    hp: int
    max_hp: int
    armor: int
    attack: int
    temporary_attack: int
    hero_power_used: bool
    hero_attack_used: bool
    statuses: tuple[str, ...]
    weapon: CoreWeapon | None
    attacks_made: int = 0
    attacks_remaining: int = 1
    hero_id: str | None = None
    hero_power_id: str | None = None


@dataclass(frozen=True)
class CorePlayer:
    player_id: int
    name: str
    player_class: str
    hero: CoreHero
    hand: tuple[CardInfo, ...]
    deck: tuple[CardInfo, ...]
    board: tuple[CoreMinion, ...]
    mana: int
    max_mana: int
    fatigue: int
    overload_pending: int = 0
    overload_locked: int = 0
    cards_played_this_turn: int = 0
    secrets: tuple[CardInfo, ...] = ()
    next_spell_discount: int = 0
    next_secret_free: bool = False
    spells_free_turn: int | None = None
    minions_played_this_turn: int = 0
    damage_floor_turn: int | None = None
    pending_spell_returns: tuple[CardInfo, ...] = ()

    @property
    def hand_count(self) -> int:
        return len(self.hand)

    @property
    def deck_count(self) -> int:
        return len(self.deck)


@dataclass(frozen=True)
class CoreChoice:
    player_id: int
    kind: str
    options: tuple[CardInfo, ...]


@dataclass(frozen=True)
class CoreState:
    turn_number: int
    current_player_id: int
    phase: str
    players: tuple[CorePlayer, ...]
    winner_id: int | None
    game_over: bool
    opening_first_player_id: int | None
    pending_choice: CoreChoice | None = None
    turn_time_limit_seconds: int | None = None

    def player(self, player_id: int) -> CorePlayer:
        if type(player_id) is not int or player_id not in (0, 1):
            raise ValueError("player_id must be 0 or 1")
        return self.players[player_id]


@dataclass(frozen=True)
class CoreError:
    code: str
    message: str


@dataclass(frozen=True)
class ActionValidation:
    is_legal: bool
    error: CoreError | None = None


@dataclass(frozen=True)
class CoreEvent:
    event_type: str
    source_id: int | None = None
    target_id: int | None = None
    source_player_id: int | None = None
    target_player_id: int | None = None
    amount: int | None = None
    card_id: str | None = None
    data: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ActionResult:
    accepted: bool
    state: CoreState
    events: tuple[CoreEvent, ...]
    error: CoreError | None = None
