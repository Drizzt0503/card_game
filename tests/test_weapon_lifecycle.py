import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.actions.hero_power import HeroPowerAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "ROGUE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class WeaponLifecycleTests(unittest.TestCase):
    def test_new_weapon_replaces_old_without_resetting_hero_attack(self):
        state = fixture()
        own = state.current_player
        own.hero.weapon = Weapon("old", "Old", 1, 2)
        own.hand.add(card("fiery_war_axe", 1))
        engine = GameEngine()
        engine.apply_action(state, HeroAttackAction("hero"))
        result = engine.apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual([e.event_type for e in result.events], [
            "card_played", "weapon_destroyed", "weapon_equipped",
        ])
        self.assertEqual(own.hero.weapon.weapon_id, "fiery_war_axe")
        self.assertTrue(own.hero.hero_attack_used)
        self.assertNotIn(HeroAttackAction("hero"), LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        self.assertIn(HeroAttackAction("hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_rogue_re_equipping_dagger_does_not_grant_extra_attack(self):
        state = fixture()
        own = state.current_player
        own.hero.weapon = Weapon("basic_dagger", "Dagger", 1, 1)
        engine = GameEngine()
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertIsNone(own.hero.weapon)
        engine.apply_action(state, HeroPowerAction())
        self.assertTrue(own.hero.hero_attack_used)
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, HeroAttackAction("hero"))

    def test_deadly_poison_requires_weapon_without_spending_mana(self):
        state = fixture()
        own = state.current_player
        own.hand.add(card("deadly_poison", 1))
        engine = GameEngine()
        self.assertNotIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        with self.assertRaises(InvalidAction):
            engine.apply_action(state, PlayCardAction(0))
        self.assertEqual((own.mana, len(own.hand)), (10, 1))
        engine.apply_action(state, HeroPowerAction())
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(own.hero.weapon.attack, 3)
