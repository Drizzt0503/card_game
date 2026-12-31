from dataclasses import dataclass, field


@dataclass
class Minion:
    instance_id: int
    card_id: str
    name: str
    attack: int
    hp: int
    max_hp: int
    can_attack: bool = False
    statuses: set[str] = field(default_factory=set)
    buff_attack: int = 0
    buff_health: int = 0
    aura_attack: int = 0
    aura_health: int = 0
    tribe: str | None = None
    spell_power: int = 0
    aura_ids: tuple[str, ...] = ()
    trigger_ids: tuple[str, ...] = ()
    attack_trigger_ids: tuple[str, ...] = ()
    attacks_remaining: int = 1
    temporary_attack: int = 0
    corrupted_by: set[int] = field(default_factory=set)
    attacks_made: int = 0
    summoning_sick: bool = True
    charge_from_aura: bool = False
    summon_order: int = 0
    entered_turn: int | None = None

    def __post_init__(self) -> None:
        self._printed_attack = self.attack
        self._printed_max_hp = self.max_hp
        self._base_attack = self.attack
        self._base_max_hp = self.max_hp
        if self.can_attack:
            self.summoning_sick = False
        if "cannot_attack" in self.statuses:
            self.can_attack = False
            self.attacks_remaining = 0

    @classmethod
    def from_card(cls, card, can_attack: bool = False) -> "Minion":
        return cls(card.instance_id, card.card_id, card.name, card.definition.attack,
                   card.definition.health, card.definition.health, can_attack,
                   set(card.definition.initial_statuses), tribe=card.definition.tribe,
                   spell_power=card.definition.spell_power,
                   aura_ids=card.definition.aura_ids,
                   trigger_ids=card.definition.trigger_ids,
                   attack_trigger_ids=card.definition.attack_trigger_ids)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def enraged(self) -> bool:
        return self.alive and self.hp < self.max_hp and any(tag.startswith("enrage_") for tag in self.aura_ids)

    @property
    def has_windfury(self) -> bool:
        return "windfury" in self.statuses or (self.enraged and "enrage_windfury_attack_1" in self.aura_ids)

    @property
    def attack_limit(self) -> int:
        return 0 if "cannot_attack" in self.statuses else (2 if self.has_windfury else 1)

    @property
    def targetable_by_enemy(self) -> bool:
        return self.alive and not ({"stealth", "immune"} & self.statuses)

    def take_damage(self, amount: int) -> None:
        self.hp = max(0, self.hp - amount)
