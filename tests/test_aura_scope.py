import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import make_token
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


class AuraScopeTests(unittest.TestCase):
    def fixture(self):
        return GameState([
            PlayerState(0, "A", Hero(), Deck(), "HUNTER"),
            PlayerState(1, "B", Hero(), Deck(), "MAGE"),
        ])

    def test_grimscale_buffs_both_sides_murlocs_but_not_itself(self):
        state = self.fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("grimscale_oracle", 1)),
                                 SummonEffect(0, card("bluegill_warrior", 2)),
                                 SummonEffect(1, card("bluegill_warrior", 3)),
                                 SummonEffect(1, card("chillwind_yeti", 4))])
        self.assertEqual([m.attack for m in state.player(0).board], [1, 3])
        self.assertEqual([m.attack for m in state.player(1).board], [3, 4])
        resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertEqual(state.player(1).board[0].attack, 2)

    def test_leokk_buffs_only_other_friendly_minions(self):
        state = self.fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, make_token("leokk", 1)),
                                 SummonEffect(0, card("chillwind_yeti", 2)),
                                 SummonEffect(1, card("chillwind_yeti", 3))])
        self.assertEqual([m.attack for m in state.player(0).board], [2, 5])
        self.assertEqual(state.player(1).board[0].attack, 4)
        resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertEqual(state.player(0).board[0].attack, 4)
