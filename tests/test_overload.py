import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.agent_api.observation import ObservationBuilder
from src.targeting.target import TargetKind, TargetRef


def card(card_id, instance_id):
    return CardInstance(instance_id, CARD_REGISTRY[card_id])


def fixture(mana=5):
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=mana, max_mana=mana),
        PlayerState(1, "B", Hero(), Deck(), "SHAMAN", mana=mana, max_mana=mana),
    ])


class OverloadTests(unittest.TestCase):
    def test_overload_stacks_and_locks_only_next_own_turn(self):
        state = fixture()
        engine = GameEngine()
        player = state.current_player
        enemy = state.opponent
        player.hand.add(card("lightning_bolt", 1))
        player.hand.add(card("feral_spirit", 2))
        enemy.hand.add(card("lightning_bolt", 10))
        first = engine.apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertIn("overload_queued", [e.event_type for e in first.events])
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.mana, 1)
        self.assertEqual(player.overload_pending, 3)
        self.assertEqual(player.overload_locked, 0)
        self.assertEqual(enemy.overload_pending, 0)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(enemy.mana, 6)
        self.assertEqual(player.overload_pending, 3)
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 0)))
        result = engine.apply_action_with_events(state, EndTurnAction())
        self.assertEqual(player.max_mana, 6)
        self.assertEqual(player.mana, 3)
        self.assertEqual(player.overload_pending, 0)
        self.assertEqual(player.overload_locked, 3)
        self.assertIn("overload_locked", [e.event_type for e in result.events])
        obs = ObservationBuilder.build(state_snapshot(state), 1)
        self.assertEqual(obs.opponent.overload_locked, 3)
        self.assertEqual(obs.self_player.overload_pending, 1)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(enemy.max_mana, 7)
        self.assertEqual(enemy.mana, 6)
        self.assertEqual(player.overload_locked, 0)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(player.mana, 7)

    def test_overload_cannot_lock_more_than_available_crystals(self):
        state = fixture(1)
        player = state.current_player
        player.overload_pending = 5
        engine = GameEngine()
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(player.max_mana, 2)
        self.assertEqual(player.mana, 0)
        self.assertEqual(player.overload_locked, 2)
        self.assertEqual(player.overload_pending, 0)
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(player.mana, 3)

    def test_failed_card_does_not_record_overload(self):
        state = fixture()
        player = state.current_player
        player.hand.add(card("lightning_bolt", 1))
        engine = GameEngine()
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(player.overload_pending, 0)

    def test_card_metadata_exposes_overload(self):
        state = fixture()
        state.current_player.hand.add(card("feral_spirit", 2))
        self.assertEqual(state_snapshot(state).players[0].hand[0].overload, 2)


if __name__ == "__main__":
    unittest.main()
