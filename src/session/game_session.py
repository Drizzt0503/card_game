import random
from collections.abc import Sequence

from ..cards.starter_decks import build_fixed_deck, build_random_deck
from ..domain.game_state import GameState
from ..domain.hero import Hero
from ..domain.player_state import PlayerState
from ..engine.game_engine import GameEngine
from ..cards.card_registry import CARD_REGISTRY
from ..domain.card import CardInstance


def new_game(
    seed: int | None = None,
    player_classes: tuple[str, str] = ("MAGE", "MAGE"),
    *,
    deck_lists: tuple[Sequence[str], Sequence[str]] | None = None,
) -> tuple[GameState, GameEngine]:
    if len(player_classes) != 2 or (deck_lists is not None and len(deck_lists) != 2):
        raise ValueError("A game requires exactly two players")
    rng = random.Random(seed)
    players = []
    for player_id, player_class in enumerate(player_classes):
        if deck_lists is None:
            deck = build_random_deck(player_id, player_class, rng)
        else:
            deck = build_fixed_deck(player_id, player_class, deck_lists[player_id], rng)
        players.append(PlayerState(
            player_id, f"Player {player_id + 1}", Hero(), deck, player_class,
        ))
    state = GameState(players)
    engine = GameEngine(rng)
    state.current_player_id = rng.randrange(2)
    engine.start(state)
    second_player_id = 1 - state.current_player_id
    players[second_player_id].hand.add(
        CardInstance(second_player_id * 100000 + 99999, CARD_REGISTRY["the_coin"])
    )
    return state, engine
