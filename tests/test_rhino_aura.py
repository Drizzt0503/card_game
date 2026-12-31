import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, GrantChargeEffect, SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "HUNTER", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class RhinoAuraTests(unittest.TestCase):
    def test_rhino_immediately_grants_itself_and_existing_sleeping_beast_charge(self):
        state = fixture()
        own = state.current_player
        own.hand.cards.extend([card("bloodfen_raptor", 1), card("tundra_rhino", 2)])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertFalse(own.board[0].can_attack)
        engine.apply_action(state, PlayCardAction(0))
        actions = LegalActionGenerator().get_legal_actions(state, 0)
        self.assertIn(AttackAction(0, "hero"), actions)
        self.assertIn(AttackAction(1, "hero"), actions)
        self.assertTrue(state_snapshot(state).player(0).board[0].charge_from_aura)

    def test_losing_rhino_revokes_only_aura_charge_from_sleeping_beast(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("tundra_rhino", 1)),
                                 SummonEffect(0, card("bloodfen_raptor", 2)),
                                 SummonEffect(0, card("stonetusk_boar", 3)),
                                 SummonEffect(0, card("chillwind_yeti", 4))])
        own = state.current_player
        self.assertEqual([m.can_attack for m in own.board], [True, True, True, False])
        resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertEqual([m.can_attack for m in own.board], [False, True, False])
        resolver.resolve(state, [GrantChargeEffect(0, 2)])
        self.assertTrue(own.board[0].can_attack)

    def test_aura_does_not_restore_spent_attacks(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("tundra_rhino", 1)),
                                 SummonEffect(0, card("bloodfen_raptor", 2))])
        GameEngine().apply_action(state, AttackAction(1, "hero"))
        resolver.resolve(state, [DestroyEffect(0, 1), SummonEffect(0, card("tundra_rhino", 3))])
        self.assertFalse(state.current_player.board[0].can_attack)
