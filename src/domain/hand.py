from dataclasses import dataclass, field

from .card import CardInstance

MAX_HAND_SIZE = 10


@dataclass
class Hand:
    cards: list[CardInstance] = field(default_factory=list)

    def add(self, card: CardInstance) -> bool:
        """Attempt to receive a card; an overflowing card is not retained."""
        if len(self.cards) >= MAX_HAND_SIZE:
            return False
        self.cards.append(card)
        return True

    def remove(self, index: int) -> CardInstance:
        return self.cards.pop(index)

    def __len__(self) -> int:
        return len(self.cards)
