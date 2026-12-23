import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.resolver import EffectResolver
from src.effects.composite import CompositeEffect
from src.effects.effect import DestroyEffect, SummonEffect


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", i) for i in range(100, 105)]), "HUNTER"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class DeathListenerTests(unittest.TestCase):
    def test_scavenging_hyena_only_buffs_for_friendly_beast(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("scavenging_hyena", 1)),
                                 SummonEffect(0, card("bloodfen_raptor", 2)),
                                 SummonEffect(0, card("wisp", 3)),
                                 SummonEffect(1, card("bloodfen_raptor", 4))])
        resolver.resolve(state, [CompositeEffect([DestroyEffect(0, 2), DestroyEffect(0, 3), DestroyEffect(1, 4)])])
        hyena = state.player(0).board[0]
        self.assertEqual((hyena.attack, hyena.hp), (4, 3))

    def test_cult_master_draws_for_each_friendly_death_only_while_surviving(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("cult_master", 1)),
                                 SummonEffect(0, card("wisp", 2)),
                                 SummonEffect(0, card("wisp", 3)),
                                 SummonEffect(1, card("wisp", 4))])
        resolver.resolve(state, [CompositeEffect([DestroyEffect(0, 2), DestroyEffect(1, 4)])])
        self.assertEqual(len(state.player(0).hand), 1)
        resolver.resolve(state, [CompositeEffect([DestroyEffect(0, 1), DestroyEffect(0, 3)])])
        self.assertEqual(len(state.player(0).hand), 1)

    def test_ghoul_counts_both_boards_and_multiple_deaths(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("flesheating_ghoul", 1)),
                                 SummonEffect(0, card("wisp", 2)),
                                 SummonEffect(1, card("wisp", 3))])
        resolver.resolve(state, [CompositeEffect([DestroyEffect(0, 2), DestroyEffect(1, 3)])])
        self.assertEqual(state.player(0).board[0].attack, 4)
