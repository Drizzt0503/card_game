import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=10, max_mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY["doomhammer"]))
    return state


class HeroWindfuryTests(unittest.TestCase):
    def test_doomhammer_grants_two_attacks_and_overload(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.overload_pending, 2)
        action = HeroAttackAction("hero")
        for expected in (1, 0):
            self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
            engine.apply_action(state, action)
            self.assertEqual(state.current_player.hero.attacks_remaining, expected)
        self.assertEqual(state.opponent.hero.hp, 26)
        self.assertEqual(state.current_player.hero.weapon.durability, 6)
        self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        core = state_snapshot(state).players[0].hero
        self.assertTrue(core.weapon.windfury)
        self.assertEqual((core.attacks_made, core.attacks_remaining), (2, 0))
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertEqual(state.current_player.hero.attacks_remaining, 2)
        self.assertEqual(state.current_player.mana, 8)

    def test_weapon_replacement_preserves_prior_attacks(self):
        state = fixture()
        hero = state.current_player.hero
        hero.weapon = Weapon("old", "Old", 1, 2)
        engine = GameEngine()
        engine.apply_action(state, HeroAttackAction("hero"))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(hero.attacks_remaining, 1)
        engine.apply_action(state, HeroAttackAction("hero"))
        hero.weapon = Weapon("new", "New", 2, 8, windfury=True)
        self.assertEqual(hero.attacks_remaining, 0)

    def test_replacing_windfury_with_regular_weapon_removes_second_attack(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, HeroAttackAction("hero"))
        state.current_player.hand.add(CardInstance(2, CARD_REGISTRY["fiery_war_axe"]))
        engine.apply_action(state, PlayCardAction(0))
        self.assertNotIn(HeroAttackAction("hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_freeze_after_first_windfury_attack_blocks_second_until_next_turn(self):
        state = fixture()
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, HeroAttackAction("hero"))
        state.current_player.hero.statuses.add("frozen")
        self.assertNotIn(HeroAttackAction("hero"), LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn("frozen", state.player(0).hero.statuses)
