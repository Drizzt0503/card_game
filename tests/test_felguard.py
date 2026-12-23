import unittest

from src.actions.action import PlayCardAction, EndTurnAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import ModifyManaEffect
from src.engine.game_engine import GameEngine


class FelguardTests(unittest.TestCase):
    def test_felguard_removes_one_permanent_crystal(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=3, max_mana=3),
            PlayerState(1, "B", Hero(), Deck(), "MAGE"),
        ])
        own = state.current_player
        own.hand.add(CardInstance(1, CARD_REGISTRY["felguard"]))
        engine = GameEngine()
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual((own.mana, own.max_mana), (0, 2))
        self.assertEqual(own.board[0].hp, 5)
        self.assertIn("taunt", own.board[0].statuses)
        self.assertIn("mana_modified", [e.event_type for e in result.events])
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual((own.mana, own.max_mana), (3, 3))

    def test_maximum_crystal_loss_never_goes_negative_or_leaves_excess_permanent_mana(self):
        state = GameState([
            PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=2, max_mana=2),
            PlayerState(1, "B", Hero(), Deck(), "MAGE"),
        ])
        for expected in (1, 0, 0):
            ModifyManaEffect(0, -1, maximum=True).apply(state)
            self.assertEqual((state.current_player.mana, state.current_player.max_mana),
                             (expected, expected))
