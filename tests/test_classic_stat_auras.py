import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([PlayerState(0, "A", Hero(), Deck()), PlayerState(1, "B", Hero(), Deck())])


class ClassicStatAuraTests(unittest.TestCase):
    def test_old_murk_eye_counts_both_boards_and_warleader_buffs_both(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("old_murk_eye", 1)),
                                 SummonEffect(0, card("murloc_warleader", 2)),
                                 SummonEffect(1, card("bluegill_warrior", 3))])
        murk = state.player(0).board[0]
        self.assertEqual((murk.attack, murk.hp), (6, 5))
        self.assertTrue(murk.can_attack)
        self.assertEqual((state.player(1).board[0].attack, state.player(1).board[0].hp), (4, 2))
        resolver.resolve(state, [DestroyEffect(0, 2)])
        self.assertEqual((murk.attack, murk.hp), (3, 4))

    def test_captain_only_buffs_other_friendly_pirates(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("southsea_captain", 1)),
                                 SummonEffect(0, card("southsea_captain", 2)),
                                 SummonEffect(1, card("southsea_captain", 3))])
        self.assertEqual([(m.attack, m.hp) for m in state.player(0).board], [(4, 4), (4, 4)])
        self.assertEqual((state.player(1).board[0].attack, state.player(1).board[0].hp), (3, 3))

    def test_dire_wolf_adjacent_updates_after_silence(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("wisp", 1)),
                                 SummonEffect(0, card("wisp", 2)),
                                 SummonEffect(0, card("dire_wolf_alpha", 3), position=1)])
        self.assertEqual([m.attack for m in state.player(0).board], [2, 2, 2])
        resolver.resolve(state, [SilenceEffect(0, 3)])
        self.assertEqual([m.attack for m in state.player(0).board], [1, 2, 1])
