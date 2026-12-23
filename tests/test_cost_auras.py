import unittest

from src.actions.action import PlayCardAction
from src.auras.card_cost import effective_card_cost
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id, delta=0):
    return CardInstance(entity_id, CARD_REGISTRY[name], delta)


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class CostAuraTests(unittest.TestCase):
    def test_apprentice_discounts_spell_in_observation_validator_and_payment(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("sorcerers_apprentice", 1))])
        state.current_player.hand.add(card("fireball", 2))
        state.current_player.mana = 3
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 3)
        action = PlayCardAction(0, TargetRef(TargetKind.HERO, 1))
        self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        result = GameEngine().apply_action_with_events(state, action)
        self.assertEqual(state.current_player.mana, 0)
        self.assertEqual(result.events[0].amount, 3)

    def test_mana_wraith_applies_both_sides_and_disappears_on_silence(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("mana_wraith", 1)),
                                 SummonEffect(0, card("venture_co_mercenary", 2))])
        minion = card("chillwind_yeti", 3)
        self.assertEqual(effective_card_cost(state, 0, minion), 8)
        self.assertEqual(effective_card_cost(state, 1, minion), 5)
        resolver.resolve(state, [SilenceEffect(0, 1)])
        self.assertEqual(effective_card_cost(state, 0, minion), 7)
        self.assertEqual(effective_card_cost(state, 1, minion), 4)
        resolver.resolve(state, [DestroyEffect(0, 2)])
        self.assertEqual(effective_card_cost(state, 0, minion), 4)

    def test_summoning_portal_floor_and_independent_hand_discount(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("summoning_portal", 1)),
                                         SummonEffect(0, card("summoning_portal", 2))])
        self.assertEqual(effective_card_cost(state, 0, card("chillwind_yeti", 3)), 1)
        self.assertEqual(effective_card_cost(state, 0, card("chillwind_yeti", 4, -2)), 0)
        self.assertEqual(effective_card_cost(state, 0, card("wisp", 5)), 0)
        self.assertEqual(effective_card_cost(state, 1, card("chillwind_yeti", 6)), 4)
        self.assertEqual(CARD_REGISTRY["chillwind_yeti"].cost, 4)
