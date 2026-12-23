import unittest

from src.actions.action import EndTurnAction, PlayCardAction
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


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARRIOR", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[name]))
    return state


class WeaponModificationTests(unittest.TestCase):
    def test_gorehowl_costs_attack_against_minion_and_durability_against_hero(self):
        state = fixture("gorehowl")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.opponent.board.append(Minion.from_card(CardInstance(2, CARD_REGISTRY["chillwind_yeti"])))
        engine.apply_action(state, HeroAttackAction("minion:0"))
        self.assertEqual(state.current_player.hero.hp, 26)
        self.assertEqual((state.current_player.hero.weapon.attack, state.current_player.hero.weapon.durability), (6, 1))
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertIsNone(state.current_player.hero.weapon)

    def test_gorehowl_remains_equipped_at_zero_attack(self):
        state = fixture("gorehowl")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player.hero.weapon.attack = 1
        state.opponent.board.append(Minion.from_card(CardInstance(2, CARD_REGISTRY["wisp"])))
        result = engine.apply_action_with_events(state, HeroAttackAction("minion:0"))
        self.assertEqual(state.current_player.hero.weapon.effective_attack, 0)
        self.assertEqual(state.current_player.hero.weapon.durability, 1)
        self.assertNotIn("weapon_destroyed", [e.event_type for e in result.events])

    def test_upgrade_modifies_existing_weapon_without_resetting_attack_budget(self):
        state = fixture("upgrade")
        hero = state.current_player.hero
        hero.weapon = Weapon("old", "Old", 2, 2)
        engine = GameEngine()
        engine.apply_action(state, HeroAttackAction("hero"))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual((hero.weapon.attack, hero.weapon.durability), (3, 2))
        self.assertEqual(hero.attacks_remaining, 0)

    def test_upgrade_without_weapon_equips_heavy_axe(self):
        state = fixture("upgrade")
        GameEngine().apply_action(state, PlayCardAction(0))
        weapon = state.current_player.hero.weapon
        self.assertEqual((weapon.weapon_id, weapon.attack, weapon.durability), ("heavy_axe", 1, 3))
