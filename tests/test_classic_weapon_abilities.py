import unittest

from src.actions.action import PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import DamageEffect
from src.engine.game_engine import GameEngine
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "HUNTER", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE", mana=10),
    ])
    state.current_player.hand.add(card(name, 1))
    return state


class WeaponAbilityTests(unittest.TestCase):
    def test_longbow_immune_to_counterblow_and_damage_after_attack_is_normal(self):
        state = fixture("gladiators_longbow")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.opponent.board.append(Minion.from_card(card("water_elemental", 2)))
        result = engine.apply_action_with_events(state, HeroAttackAction("minion:0"))
        self.assertEqual(state.current_player.hero.hp, 30)
        self.assertEqual(state.opponent.board[0].hp, 1)
        self.assertNotIn("frozen", state.current_player.hero.statuses)
        self.assertIn("damage_prevented", [e.event_type for e in result.events])
        self.assertFalse(state.current_player.hero.is_attacking)
        DamageEffect(0, 3, target_kind="hero").apply(state)
        self.assertEqual(state.current_player.hero.hp, 27)

    def test_longbow_prevents_explosive_trap_damage_during_attack(self):
        state = fixture("gladiators_longbow")
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 1
        state.current_player.hand.add(card("explosive_trap", 2))
        engine.apply_action(state, PlayCardAction(0))
        state.current_player_id = 0
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.current_player.hero.hp, 30)
        self.assertEqual(state.opponent.hero.hp, 25)
        self.assertEqual(state.current_player.hero.weapon.durability, 1)

    def test_perditions_blade_combo_is_not_affected_by_spell_power(self):
        for combo in (False, True):
            state = fixture("perditions_blade")
            state.current_player.board.append(Minion.from_card(card("kobold_geomancer", 2)))
            state.current_player.cards_played_this_turn = int(combo)
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
            self.assertEqual(state.opponent.hero.hp, 28 if combo else 29)
            self.assertEqual(state.current_player.hero.weapon.attack, 2)
