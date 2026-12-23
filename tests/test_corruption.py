import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.effects.effect import StealMinionEffect, TransformMinionEffect
from src.cards.tokens import TOKEN_DEFINITIONS
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


class CorruptionTests(unittest.TestCase):
    def fixture(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=1),
            PlayerState(1, "B", Hero(), Deck(), "PRIEST"),
        ])
        state.current_player.hand.add(card("corruption", 1))
        target = Minion.from_card(card("chillwind_yeti", 10))
        state.opponent.board.append(target)
        return state, target

    def test_destroyed_on_caster_next_turn_not_opponents_turn(self):
        state, target = self.fixture()
        engine = GameEngine()
        played = engine.apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        event = next(e for e in played.events if e.event_type == "corrupted")
        self.assertEqual(event.source_player_id, 0)
        self.assertEqual(state_snapshot(state).player(1).board[0].corrupted_by, (0,))
        engine.apply_action(state, EndTurnAction())
        self.assertTrue(target.alive)
        self.assertTrue(target.can_attack)
        result = engine.apply_action_with_events(state, EndTurnAction())
        self.assertFalse(target.alive)
        self.assertEqual(state.player(1).board, [])
        self.assertIn("minion_died", [e.event_type for e in result.events])

    def test_corruption_follows_minion_after_controller_changes(self):
        state, target = self.fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        engine.apply_action(state, EndTurnAction())
        StealMinionEffect(0, 1, target.instance_id).apply(state)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.player(0).board, [])

    def test_leaving_board_removes_corruption(self):
        state, target = self.fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        engine.apply_action(state, EndTurnAction())
        state.player(1).board[:] = [Minion.from_card(card("chillwind_yeti", 10))]
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(len(state.player(1).board), 1)
        self.assertTrue(state.player(1).board[0].alive)

    def test_transform_clears_corruption(self):
        state, target = self.fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 10)))
        engine.apply_action(state, EndTurnAction())
        TransformMinionEffect(1, target.instance_id, TOKEN_DEFINITIONS["sheep"]).apply(state)
        engine.apply_action(state, EndTurnAction())
        sheep = state.player(1).board[0]
        self.assertEqual(sheep.card_id, "sheep")
        self.assertEqual(sheep.corrupted_by, set())
        self.assertNotIn("corrupted", sheep.statuses)
