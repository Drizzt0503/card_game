import random
from collections import Counter
from collections.abc import Sequence

from ..domain.card import CardInstance
from ..domain.deck import Deck
from .card_registry import CARD_DEFINITIONS, CARD_REGISTRY

CLASSES = (
    "DRUID",
    "HUNTER",
    "MAGE",
    "PALADIN",
    "PRIEST",
    "ROGUE",
    "SHAMAN",
    "WARLOCK",
    "WARRIOR",
)


def max_copies(definition) -> int:
    return 1 if definition.rarity == "LEGENDARY" else 2


def build_fixed_deck(
    player_id: int,
    player_class: str,
    card_ids: Sequence[str],
    rng: random.Random,
) -> Deck:
    """Validate a 30-card deck list and shuffle fresh card instances."""
    if player_class not in CLASSES:
        raise ValueError(f"Unknown class: {player_class}")
    if len(card_ids) != 30:
        raise ValueError("Deck must contain exactly 30 cards")

    for card_id, count in Counter(card_ids).items():
        definition = CARD_REGISTRY.get(card_id)
        if definition is None:
            raise ValueError(f"Unknown card: {card_id}")
        if not definition.collectible:
            raise ValueError(f"Card is not collectible: {card_id}")
        if definition.card_class not in ("NEUTRAL", player_class):
            raise ValueError(f"Card is not allowed for {player_class}: {card_id}")
        if count > max_copies(definition):
            raise ValueError(f"Too many copies: {card_id}")

    deck = Deck([
        CardInstance(player_id * 1000 + index, CARD_REGISTRY[card_id])
        for index, card_id in enumerate(card_ids)
    ])
    deck.shuffle(rng)
    return deck


def build_random_deck(player_id: int, player_class: str, rng: random.Random) -> Deck:
    if player_class not in CLASSES:
        raise ValueError(f"Unknown class: {player_class}")

    pool = [
        definition
        for definition in CARD_DEFINITIONS
        if definition.collectible
        and definition.card_class in ("NEUTRAL", player_class)
    ]
    if not pool:
        raise ValueError(f"No cards available for class: {player_class}")

    cards = []
    counts = {definition.card_id: 0 for definition in pool}
    instance_id = player_id * 1000
    while len(cards) < 30:
        available = [
            definition for definition in pool
            if counts[definition.card_id] < max_copies(definition)
        ]
        if not available:
            raise ValueError("Card pool cannot build a 30-card deck")
        definition = rng.choice(available)
        cards.append(CardInstance(instance_id, definition))
        counts[definition.card_id] += 1
        instance_id += 1

    deck = Deck(cards)
    deck.shuffle(rng)
    return deck


def build_starter_deck(player_id: int, rng: random.Random) -> Deck:
    return build_random_deck(player_id, "MAGE", rng)
