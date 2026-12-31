import random
import unittest

from src.actions.hero_power import HeroPowerAction
from src.cards.tokens import make_token
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.heroes.hero_powers import BASIC_TOTEMS


def game():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=2),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class TotemicCallTests(unittest.TestCase):
    def test_four_unique_totems_and_unavailable_power(self):
        state = game()
        player = state.current_player
        engine = GameEngine(random.Random(5))
        for count in range(1, 5):
            player.mana = 2
            player.hero.hero_power_used = False
            rng = engine.rng.getstate()
            self.assertTrue(engine.validate_action(state, HeroPowerAction()).is_legal)
            self.assertEqual(engine.rng.getstate(), rng)
            engine.apply_action(state, HeroPowerAction())
            self.assertEqual(len(player.board), count)
            self.assertEqual(len({m.card_id for m in player.board}), count)
        self.assertEqual({m.card_id for m in player.board}, set(BASIC_TOTEMS))
        player.mana = 2
        player.hero.hero_power_used = False
        rng = engine.rng.getstate()
        self.assertFalse(engine.validate_action(state, HeroPowerAction()).is_legal)
        self.assertNotIn(HeroPowerAction(), LegalActionGenerator().get_legal_actions(state, 0))
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, HeroPowerAction())
        self.assertEqual(player.mana, 2)
        self.assertFalse(player.hero.hero_power_used)
        self.assertEqual(engine.rng.getstate(), rng)

    def test_removed_totem_is_available_again(self):
        state = game()
        player = state.current_player
        for i, card_id in enumerate(BASIC_TOTEMS[:-1]):
            player.board.append(Minion.from_card(make_token(card_id, i + 1)))
        engine = GameEngine(random.Random(1))
        engine.apply_action(state, HeroPowerAction())
        self.assertEqual(player.board[-1].card_id, BASIC_TOTEMS[-1])

    def test_other_players_totems_do_not_change_own_choices(self):
        state = game()
        for i, card_id in enumerate(BASIC_TOTEMS):
            state.opponent.board.append(Minion.from_card(make_token(card_id, i + 10)))
        GameEngine(random.Random(1)).apply_action(state, HeroPowerAction())
        self.assertIn(state.current_player.board[0].card_id, BASIC_TOTEMS)


if __name__ == "__main__":
    unittest.main()
