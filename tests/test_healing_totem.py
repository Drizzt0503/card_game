import unittest

from src.actions.action import EndTurnAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import make_token
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(hp=20), Deck(), "SHAMAN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "PRIEST"),
    ])
    own, enemy = state.players
    totem = Minion.from_card(make_token("healing_totem", 1))
    cleric = Minion.from_card(card("northshire_cleric", 2))
    cleric.hp = 2
    target = Minion.from_card(card("chillwind_yeti", 3))
    target.hp = 1
    own.board.extend([totem, cleric, target])
    wounded_enemy = Minion.from_card(card("chillwind_yeti", 4))
    wounded_enemy.hp = 1
    enemy.board.append(wounded_enemy)
    return state


class HealingTotemTests(unittest.TestCase):
    def test_end_turn_heals_only_friendly_minions_and_triggers_cleric(self):
        state = fixture()
        own, enemy = state.players
        own.deck.cards.extend([card("bloodfen_raptor", 11), card("bloodfen_raptor", 12)])
        result = GameEngine().apply_action_with_events(state, EndTurnAction())
        self.assertEqual([m.hp for m in own.board], [2, 3, 2])
        self.assertEqual(own.hero.hp, 20)
        self.assertEqual(enemy.board[0].hp, 1)
        self.assertEqual(len(own.hand), 2)
        self.assertEqual([e.target_id for e in result.events if e.event_type == "healed"], [2, 3])
        self.assertLess([e.event_type for e in result.events].index("card_drawn"),
                        [e.event_type for e in result.events].index("turn_started"))

    def test_end_turn_fatigue_death_does_not_start_next_turn(self):
        state = fixture()
        state.current_player.hero.hp = 1
        result = GameEngine().apply_action_with_events(state, EndTurnAction())
        self.assertEqual(state.winner_id, 1)
        self.assertTrue(state.game_over)
        self.assertNotIn("turn_started", [e.event_type for e in result.events])
        self.assertEqual([e.event_type for e in result.events].count("game_over"), 1)
        self.assertEqual(state.turn_number, 1)

    def test_totem_heals_itself_if_damaged(self):
        state = fixture()
        state.current_player.board[0].hp = 1
        state.current_player.deck.cards.extend(card("bloodfen_raptor", 20+i) for i in range(3))
        GameEngine().apply_action(state, EndTurnAction())
        self.assertEqual(state.player(0).board[0].hp, 2)
        self.assertEqual(len(state.player(0).hand), 3)
