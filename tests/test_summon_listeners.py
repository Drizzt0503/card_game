import random
import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.engine.resolver import EffectResolver
from src.triggers.trigger import TriggerEngine


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", 100)]), "HUNTER"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class SummonListenerTests(unittest.TestCase):
    def test_tidecaller_does_not_count_itself_and_counts_both_sides(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("murloc_tidecaller", 1))])
        self.assertEqual(state.player(0).board[0].attack, 1)
        resolver.resolve(state, [SummonEffect(0, card("bluegill_warrior", 2)),
                                 SummonEffect(1, card("bluegill_warrior", 3))])
        self.assertEqual(state.player(0).board[0].attack, 3)

    def test_knife_juggler_does_not_hit_on_self_or_enemy_summon_not_spell_damage(self):
        state = fixture()
        resolver = EffectResolver(TriggerEngine(random.Random(7)))
        resolver.resolve(state, [SummonEffect(0, card("knife_juggler", 1))])
        self.assertEqual(state.player(1).hero.hp, 30)
        resolver.resolve(state, [SummonEffect(0, card("kobold_geomancer", 2))])
        self.assertEqual(state.player(1).hero.hp, 29)
        resolver.resolve(state, [SummonEffect(1, card("wisp", 3))])
        self.assertEqual(state.player(1).board[0].hp, 1)
        self.assertEqual(state.player(1).hero.hp, 29)

    def test_buzzard_does_not_draw_on_own_summon(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("starving_buzzard", 1))])
        self.assertEqual(len(state.player(0).hand), 0)
        resolver.resolve(state, [SummonEffect(0, card("bloodfen_raptor", 2))])
        self.assertEqual(len(state.player(0).hand), 1)
