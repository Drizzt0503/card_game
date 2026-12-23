import random
import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.engine.resolver import EffectResolver
from src.triggers.trigger import TriggerEngine


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class DeathrattleSummonTests(unittest.TestCase):
    def test_token_deathrattles_use_freed_board_slot_and_controller(self):
        for name, owner, token, count, stats in (
            ("cairne_bloodhoof", 0, "baine_bloodhoof", 1, (4, 5)),
            ("savannah_highmane", 0, "hyena", 2, (2, 2)),
            ("harvest_golem", 0, "damaged_golem", 1, (2, 1)),
            ("the_beast", 1, "finkle_einhorn", 1, (3, 3)),
        ):
            with self.subTest(card=name):
                state = fixture()
                resolver = EffectResolver()
                resolver.resolve(state, [SummonEffect(0, card(name, 1))])
                resolver.resolve(state, [DestroyEffect(0, 1)])
                tokens = state.player(owner).board
                self.assertEqual(len(tokens), count)
                for minion in tokens:
                    self.assertEqual((minion.card_id, minion.attack, minion.hp), (token, *stats))
                    self.assertNotEqual(minion.instance_id, 1)
                self.assertEqual(len({m.instance_id for m in tokens}), count)

    def test_highmane_partial_summon_and_full_enemy_beast(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("savannah_highmane", 1))] +
                         [SummonEffect(0, card("wisp", i+10)) for i in range(6)])
        resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertEqual(len(state.player(0).board), 7)
        self.assertEqual(sum(m.card_id == "hyena" for m in state.player(0).board), 1)
        state = fixture()
        resolver.resolve(state, [SummonEffect(0, card("the_beast", 1))] +
                         [SummonEffect(1, card("wisp", i+10)) for i in range(7)])
        resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertEqual(len(state.opponent.board), 7)

    def test_tirion_and_sylvanas_effects(self):
        state = fixture()
        resolver = EffectResolver(TriggerEngine(random.Random(7)))
        resolver.resolve(state, [SummonEffect(0, card("tirion_fordring", 1)),
                                 SummonEffect(0, card("sylvanas_windrunner", 2)),
                                 SummonEffect(1, card("worgen_infiltrator", 3))])
        resolver.resolve(state, [DestroyEffect(0, 1), DestroyEffect(0, 2)])
        weapon = state.player(0).hero.weapon
        self.assertEqual((weapon.weapon_id, weapon.attack, weapon.durability), ("ashbringer", 5, 3))
        self.assertEqual(state.player(0).board[0].instance_id, 3)
        self.assertEqual(state.player(1).board, [])
