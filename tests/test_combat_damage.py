import unittest

from src.actions.action import AttackAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.engine.game_engine import GameEngine


def minion(name, entity_id, ready=False):
    return Minion.from_card(CardInstance(entity_id, CARD_REGISTRY[name]), can_attack=ready)


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class CombatDamageTests(unittest.TestCase):
    def test_both_blows_precede_deaths(self):
        state = fixture()
        state.current_player.board.append(minion("bloodfen_raptor", 1, True))
        state.opponent.board.append(minion("bloodfen_raptor", 2))
        events = GameEngine().apply_action_with_events(state, AttackAction(0, "minion:0")).events
        self.assertEqual([e.event_type for e in events], [
            "attack_declared", "damage_dealt", "damage_dealt", "minion_died", "minion_died",
        ])
        self.assertEqual([len(p.board) for p in state.players], [0, 0])

    def test_water_elemental_retaliation_freezes_even_when_defender_dies(self):
        state = fixture()
        attacker = minion("chillwind_yeti", 1, True)
        defender = minion("water_elemental", 2)
        defender.hp = 1
        state.current_player.board.append(attacker)
        state.opponent.board.append(defender)
        events = GameEngine().apply_action_with_events(state, AttackAction(0, "minion:0")).events
        self.assertEqual(attacker.hp, 2)
        self.assertIn("frozen", attacker.statuses)
        self.assertIn("frozen", [e.event_type for e in events])
        self.assertEqual(state.opponent.board, [])

    def test_water_elemental_counterattack_freezes_hero(self):
        state = fixture()
        state.current_player.hero.weapon = Weapon("test", "Test", 6, 2)
        state.opponent.board.append(minion("water_elemental", 2))
        GameEngine().apply_action(state, HeroAttackAction("minion:0"))
        self.assertIn("frozen", state.current_player.hero.statuses)
        self.assertEqual(state.current_player.hero.hp, 27)
        self.assertEqual(state.opponent.board, [])

    def test_water_elemental_retaliation_blocked_by_shield_does_not_freeze(self):
        state = fixture()
        attacker = minion("chillwind_yeti", 1, True)
        attacker.statuses.add("divine_shield")
        state.current_player.board.append(attacker)
        state.opponent.board.append(minion("water_elemental", 2))
        GameEngine().apply_action(state, AttackAction(0, "minion:0"))
        self.assertNotIn("divine_shield", attacker.statuses)
        self.assertNotIn("frozen", attacker.statuses)
        self.assertEqual(attacker.hp, 5)
