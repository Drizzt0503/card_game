import unittest

from src.actions.action import AttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import BuffEffect, DamageEffect, HealEffect, SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "WARRIOR"),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    resolver = EffectResolver()
    resolver.resolve(state, [SummonEffect(0, card(name, 1))])
    return state, resolver


class DynamicMinionStatsTests(unittest.TestCase):
    def test_enrage_attack_activates_on_damage_deactivates_heal_without_stacking(self):
        state, resolver = fixture("amani_berserker")
        minion = state.current_player.board[0]
        resolver.resolve(state, [DamageEffect(0, 1, target_kind="minion", target_id=1)])
        self.assertEqual(minion.attack, 5)
        resolver.resolve(state, [DamageEffect(0, 1, target_kind="minion", target_id=1)])
        self.assertEqual(minion.attack, 5)
        resolver.resolve(state, [HealEffect(0, 2, "minion", 1)])
        self.assertEqual(minion.attack, 2)

    def test_worgen_gains_second_attack_when_damaged_and_loses_it_when_healed(self):
        state, resolver = fixture("raging_worgen")
        minion = state.current_player.board[0]
        minion.summoning_sick = False
        minion.can_attack = True
        engine = GameEngine()
        engine.apply_action(state, AttackAction(0, "hero"))
        self.assertEqual(minion.attacks_remaining, 0)
        resolver.resolve(state, [DamageEffect(0, 1, target_kind="minion", target_id=1)])
        self.assertIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        self.assertIn("windfury", state_snapshot(state).players[0].board[0].statuses)
        resolver.resolve(state, [HealEffect(0, 1, "minion", 1)])
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_lightspawn_attack_tracks_current_health_not_attack_buff(self):
        state, resolver = fixture("lightspawn")
        minion = state.current_player.board[0]
        self.assertEqual(minion.attack, 5)
        resolver.resolve(state, [DamageEffect(0, 2, target_kind="minion", target_id=1),
                                 BuffEffect(0, "minion", 1, attack=4)])
        self.assertEqual(minion.attack, 3)
        resolver.resolve(state, [HealEffect(0, 1, "minion", 1)])
        self.assertEqual(minion.attack, 4)
        resolver.resolve(state, [SilenceEffect(0, 1)])
        self.assertEqual(minion.attack, 0)

    def test_grommash_charges_and_has_ten_attack_when_damaged(self):
        state, resolver = fixture("grommash_hellscream")
        self.assertTrue(state.current_player.board[0].can_attack)
        resolver.resolve(state, [DamageEffect(0, 1, target_kind="minion", target_id=1)])
        self.assertEqual(state.current_player.board[0].attack, 10)
