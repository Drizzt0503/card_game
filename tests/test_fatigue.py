import unittest

from src.actions.action import EndTurnAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DrawEffect
from src.engine.game_engine import GameEngine, InvalidAction
from src.rl.environment import CardGameEnv


def game():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class FatigueTests(unittest.TestCase):
    def test_empty_draws_increase_damage_independently(self):
        state = game()
        events = DrawEffect(0, 3).apply(state)
        self.assertEqual([e.amount for e in events if e.event_type == "fatigue_damage"], [1, 2, 3])
        self.assertEqual([e.amount for e in events if e.event_type == "damage_dealt"], [1, 2, 3])
        self.assertEqual(state.player(0).hero.hp, 24)
        self.assertEqual(state.player(0).fatigue, 3)
        DrawEffect(1).apply(state)
        self.assertEqual(state.player(1).hero.hp, 29)
        self.assertEqual(state.player(1).fatigue, 1)

    def test_remaining_card_is_drawn_before_fatigue(self):
        state = game()
        player = state.player(0)
        player.deck.cards.append(CardInstance(100, CARD_REGISTRY["bloodfen_raptor"]))
        events = DrawEffect(0, 2).apply(state)
        self.assertEqual(events[0].event_type, "card_drawn")
        self.assertEqual(len(player.hand), 1)
        self.assertEqual(player.hero.hp, 29)

    def test_armor_absorbs_fatigue(self):
        state = game()
        player = state.player(0)
        player.hero.armor = 2
        DrawEffect(0, 2).apply(state)
        self.assertEqual(player.hero.armor, 0)
        self.assertEqual(player.hero.hp, 29)
        self.assertEqual(player.fatigue, 2)

    def test_fatigue_counter_does_not_reset_when_a_card_is_added(self):
        state = game()
        player = state.player(0)
        DrawEffect(0).apply(state)
        player.deck.cards.append(CardInstance(100, CARD_REGISTRY["bloodfen_raptor"]))
        DrawEffect(0, 2).apply(state)
        self.assertEqual(player.fatigue, 2)
        self.assertEqual(player.hero.hp, 27)

    def test_lethal_turn_draw_ends_episode(self):
        state = game()
        state.player(1).hero.hp = 1
        env = CardGameEnv()
        env.reset(state=state)
        result = env.step(EndTurnAction())
        self.assertTrue(result.done)
        self.assertEqual(result.reward, 1.0)
        self.assertEqual(result.info["winner_id"], 0)
        self.assertEqual(state.player(1).hero.hp, 0)
        self.assertTrue(any("疲勞" in log for log in result.info["logs"]))
        with self.assertRaises(InvalidAction):
            GameEngine().apply_action(state, EndTurnAction())


if __name__ == "__main__":
    unittest.main()
