import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARRIOR", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    return state


class WarsongTests(unittest.TestCase):
    def test_commander_does_not_grant_itself_charge_but_future_small_minion_gets_it(self):
        state = fixture()
        state.current_player.hand.cards.extend([card("warsong_commander", 1),
                                               card("bloodfen_raptor", 2)])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        commander = state.current_player.board[0]
        self.assertEqual(commander.hp, 3)
        self.assertNotIn("charge", commander.statuses)
        self.assertFalse(commander.can_attack)
        events = engine.apply_action_with_events(state, PlayCardAction(0)).events
        minion = state.current_player.board[-1]
        self.assertIn("charge", minion.statuses)
        self.assertIn("charge_granted", [e.event_type for e in events])
        self.assertIn(AttackAction(1, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        EffectResolver().resolve(state, [DestroyEffect(0, 1)])
        self.assertIn("charge", minion.statuses)

    def test_no_grant_to_larger_summons_or_opponent(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("warsong_commander", 1)),
                                 SummonEffect(0, card("chillwind_yeti", 2)),
                                 SummonEffect(1, card("bloodfen_raptor", 3))])
        self.assertFalse(state.current_player.board[-1].can_attack)
        self.assertNotIn("charge", state.opponent.board[-1].statuses)

    def test_current_attack_includes_existing_aura(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("raid_leader", 3)),
                                 SummonEffect(0, card("warsong_commander", 1)),
                                 SummonEffect(0, card("bloodfen_raptor", 2))])
        raptor = state.current_player.board[-1]
        self.assertEqual(raptor.attack, 4)
        self.assertNotIn("charge", raptor.statuses)
