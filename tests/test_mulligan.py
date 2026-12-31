import unittest
from unittest.mock import patch

from src.actions.action import EndTurnAction, MulliganAction
from src.cli.input_handler import read_mulligan
from src.engine.game_engine import InvalidAction
from src.rl.environment import CardGameEnv
from src.session.game_session import new_game


class MulliganTests(unittest.TestCase):
    def test_opening_turn_order_and_coin(self):
        env = CardGameEnv(seed=7)
        state = env.reset(defer_mulligan=True)
        first = state.current_player_id
        first_player = state.player(first)
        second_player = state.player(1 - first)
        self.assertEqual(state.phase, "MULLIGAN")
        self.assertEqual((len(first_player.hand), len(second_player.hand)), (3, 4))
        self.assertEqual((first_player.mana, second_player.mana), (0, 0))
        first_cards = {card.instance_id for card in first_player.hand.cards}
        result = env.step(MulliganAction((0, 1, 2)))
        self.assertFalse(result.done)
        self.assertEqual(state.current_player_id, 1 - first)
        self.assertEqual(state.turn_number, 1)
        self.assertFalse(first_cards & {card.instance_id for card in first_player.hand.cards})
        self.assertTrue(first_cards <= {card.instance_id for card in first_player.deck.cards})
        second_cards = {card.instance_id for card in second_player.hand.cards}
        env.step(MulliganAction((0, 1, 2, 3)))
        self.assertFalse(second_cards & {card.instance_id for card in second_player.hand.cards})
        self.assertEqual(state.phase, "ACTION")
        self.assertEqual(state.current_player_id, first)
        self.assertEqual(state.turn_number, 1)
        self.assertEqual((len(first_player.hand), len(second_player.hand)), (4, 5))
        self.assertEqual((first_player.mana, second_player.mana), (1, 0))
        self.assertEqual(second_player.hand.cards[-1].card_id, "the_coin")

    def test_invalid_action_does_not_mutate_state_or_rng(self):
        state, engine = new_game(seed=7, defer_mulligan=True)
        player = state.current_player
        hand = list(player.hand.cards)
        deck = list(player.deck.cards)
        rng = engine.rng.getstate()
        for action in (EndTurnAction(), MulliganAction((-1,)), MulliganAction((0, 0)), MulliganAction((3,)), MulliganAction((True,))):
            with self.assertRaises(InvalidAction):
                engine.apply_action(state, action)
            self.assertEqual(player.hand.cards, hand)
            self.assertEqual(player.deck.cards, deck)
            self.assertEqual(engine.rng.getstate(), rng)
            self.assertEqual(state.current_player_id, player.player_id)

    def test_keep_all_reproduces_default_opening(self):
        automatic, _ = new_game(seed=8)
        state, engine = new_game(seed=8, defer_mulligan=True)
        engine.apply_action(state, MulliganAction())
        engine.apply_action(state, MulliganAction())
        self.assertEqual(state, automatic)
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, MulliganAction())

    def test_cli_accepts_valid_indices_after_invalid_input(self):
        state, _ = new_game(seed=9, defer_mulligan=True)
        with patch("builtins.input", side_effect=["1 1", "4", "1 3"]), patch("builtins.print"):
            self.assertEqual(read_mulligan(state.current_player), MulliganAction((0, 2)))


if __name__ == "__main__":
    unittest.main()
