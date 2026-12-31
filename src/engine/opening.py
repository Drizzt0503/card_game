"""Opening hand rules, independent of CLI and RL."""
import random

from ..cards.card_registry import CARD_REGISTRY
from ..domain.card import CardInstance
from ..domain.game_state import GameState
from ..domain.player_state import PlayerState
from .rules import STARTING_HAND_SIZE


def deal_opening_hands(state: GameState) -> None:
    for player in state.players:
        count = STARTING_HAND_SIZE + int(player.player_id != state.current_player_id)
        for _ in range(count):
            player.draw()


def validate_mulligan(player: PlayerState, indices: tuple[int, ...]) -> None:
    if not isinstance(indices, tuple) or any(
        type(i) is not int or not 0 <= i < len(player.hand) for i in indices
    ):
        raise ValueError("Invalid opening-hand index")
    if len(set(indices)) != len(indices):
        raise ValueError("Duplicate opening-hand index")
    if len(indices) > len(player.deck):
        raise ValueError("Not enough replacement cards")

def replace_opening_cards(
    player: PlayerState, indices: tuple[int, ...], rng: random.Random,
) -> None:
    validate_mulligan(player, indices)
    # Draw replacements before returning original card instances.
    returned = []
    for index in sorted(indices):
        returned.append(player.hand.cards[index])
        player.hand.cards[index] = player.deck.draw()
    if returned:
        player.deck.cards.extend(returned)
        player.deck.shuffle(rng)


def grant_coin(state: GameState, player: PlayerState) -> None:
    player.hand.add(CardInstance(
        state.allocate_entity_id(), CARD_REGISTRY["the_coin"],
    ))
