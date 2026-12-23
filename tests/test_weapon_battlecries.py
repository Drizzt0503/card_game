import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.effects.effect import DestroyWeaponEffect, EquipWeaponEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "WARRIOR", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[name]))
    return state


class WeaponBattlecryTests(unittest.TestCase):
    def test_deckhand_charge_depends_on_current_weapon(self):
        state = fixture("southsea_deckhand")
        GameEngine().apply_action(state, PlayCardAction(0))
        action = AttackAction(0, "hero")
        self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        resolver = EffectResolver()
        resolver.resolve(state, [EquipWeaponEffect(0, Weapon("test", "Test", 1, 1))])
        self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        resolver.resolve(state, [DestroyWeaponEffect(0)])
        self.assertNotIn(action, LegalActionGenerator().get_legal_actions(state, 0))

    def test_harrison_draws_actual_remaining_durability(self):
        state = fixture("harrison_jones")
        state.opponent.hero.weapon = Weapon("test", "Test", 2, 3)
        state.current_player.deck.cards.extend(CardInstance(i, CARD_REGISTRY["wisp"]) for i in range(10, 13))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertIsNone(state.opponent.hero.weapon)
        self.assertEqual(len(state.current_player.hand), 3)

    def test_raider_uses_current_weapon_attack(self):
        state = fixture("bloodsail_raider")
        state.current_player.hero.weapon = Weapon("test", "Test", 4, 2)
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.board[0].attack, 6)

    def test_greenskin_modifies_own_weapon_and_corsair_breaks_enemy_weapon(self):
        state = fixture("captain_greenskin")
        state.current_player.hero.weapon = Weapon("test", "Test", 2, 1)
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.current_player.hero.weapon.attack, state.current_player.hero.weapon.durability), (3, 2))
        state = fixture("bloodsail_corsair")
        state.opponent.hero.weapon = Weapon("test", "Test", 3, 1)
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertIsNone(state.opponent.hero.weapon)

    def test_arathi_equips_new_two_two_weapon(self):
        state = fixture("arathi_weaponsmith")
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.current_player.hero.weapon.attack, state.current_player.hero.weapon.durability), (2, 2))
