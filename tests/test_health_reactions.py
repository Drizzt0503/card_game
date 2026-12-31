import unittest

from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.resolver import EffectResolver
from src.effects.effect import DamageAllMinionsEffect, DamageEffect, HealEffect, SummonEffect


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", 100)]), "WARRIOR"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class HealthReactionTests(unittest.TestCase):
    def test_acolyte_draws_on_lethal_damage(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("acolyte_of_pain", 1))])
        resolver.resolve(state, [DamageEffect(0, 3, target_kind="minion", target_id=1)])
        self.assertEqual(state.player(0).board, [])
        self.assertEqual(len(state.player(0).hand), 1)

    def test_lethally_damaged_armorsmith_counts_each_friendly_damage(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("armorsmith", 1)),
                                 SummonEffect(0, card("wisp", 2)),
                                 SummonEffect(1, card("wisp", 3))])
        resolver.resolve(state, [DamageAllMinionsEffect(1, 4)])
        self.assertEqual(state.player(0).board, [])
        self.assertEqual(state.player(0).hero.armor, 2)

    def test_frothing_counts_both_sides_but_not_shield_or_hero_damage(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("frothing_berserker", 1)),
                                 SummonEffect(1, card("argent_squire", 2)),
                                 SummonEffect(1, card("wisp", 3))])
        resolver.resolve(state, [DamageAllMinionsEffect(0, 1), DamageEffect(1, 1, target_kind="hero")])
        self.assertEqual(state.player(0).board[0].attack, 4)

    def test_lightwarden_grows_on_real_healing_any_side_hero_or_minion(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("lightwarden", 1)), SummonEffect(1, card("chillwind_yeti", 2))])
        state.player(1).hero.hp = 29
        state.player(1).board[0].hp = 4
        resolver.resolve(state, [HealEffect(1, 2, "hero"), HealEffect(1, 2, "minion", 2), HealEffect(0, 2, "hero")])
        self.assertEqual(state.player(0).board[0].attack, 5)
