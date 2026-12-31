from dataclasses import dataclass, field

from .card import CardInstance
from .deck import Deck
from .hand import Hand
from .hero import Hero
from .minion import Minion


MAX_MANA = 10


@dataclass
class PlayerState:
    player_id: int
    name: str
    hero: Hero
    deck: Deck
    player_class: str = "NEUTRAL"
    hand: Hand = field(default_factory=Hand)
    board: list[Minion] = field(default_factory=list)
    mana: int = 0
    max_mana: int = 0
    fatigue: int = 0
    overload_pending: int = 0
    overload_locked: int = 0
    cards_played_this_turn: int = 0
    secrets: list[CardInstance] = field(default_factory=list)
    next_spell_discount: int = 0
    next_secret_free: bool = False
    spells_free_turn: int | None = None
    minions_played_this_turn: int = 0
    damage_floor_turn: int | None = None
    pending_spell_returns: list[CardInstance] = field(default_factory=list)

    def draw(self) -> bool:
        card = self.deck.draw()
        if card is None:
            return False
        return self.hand.add(card)

    @property
    def alive(self) -> bool:
        return self.hero.alive
