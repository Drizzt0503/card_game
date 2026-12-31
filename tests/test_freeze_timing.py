import unittest

from src.actions.action import AttackAction, EndTurnAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.effects.effect import FreezeEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    own = Minion.from_card(card("chillwind_yeti", 10), can_attack=True)
    enemy = Minion.from_card(card("chillwind_yeti", 20))
    state.current_player.board.append(own)
    state.opponent.board.append(enemy)
    return state, own, enemy


class FreezeTimingTests(unittest.TestCase):
    def test_enemy_stays_frozen_until_end_of_missed_attack_turn(self):
        state, own, enemy = fixture()
        state.current_player.hand.add(card("frostbolt", 1))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 20)))
        engine.apply_action(state, EndTurnAction())
        self.assertIn("frozen", enemy.statuses)
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 1))
        result = engine.apply_action_with_events(state, EndTurnAction())
        self.assertNotIn("frozen", enemy.statuses)
        self.assertIn("thawed", [e.event_type for e in result.events])
        engine.apply_action(state, EndTurnAction())
        self.assertIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 1))

    def test_friendly_before_attack_thaws_current_turn_but_after_attack_does_not(self):
        for already_attacked in (False, True):
            state, own, _ = fixture()
            engine = GameEngine()
            if already_attacked:
                engine.apply_action(state, AttackAction(0, "hero"))
            FreezeEffect(0, own.instance_id).apply(state)
            engine.apply_action(state, EndTurnAction())
            self.assertEqual("frozen" in own.statuses, already_attacked)
            engine.apply_action(state, EndTurnAction())
            self.assertEqual(AttackAction(0, "hero") in LegalActionGenerator().get_legal_actions(state, 0),
                             not already_attacked)

    def test_summoning_sickness_retains_freeze_until_next_own_turn(self):
        state, _, _ = fixture()
        state.current_player.hand.add(card("bloodfen_raptor", 1))
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        summoned = state.current_player.board[-1]
        self.assertTrue(summoned.summoning_sick)
        FreezeEffect(0, summoned.instance_id).apply(state)
        engine.apply_action(state, EndTurnAction())
        self.assertIn("frozen", summoned.statuses)
        engine.apply_action(state, EndTurnAction())
        self.assertFalse(summoned.summoning_sick)
        self.assertFalse(summoned.can_attack)
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn("frozen", summoned.statuses)

    def test_hero_freeze_not_erased_by_equipping_during_turn(self):
        state, _, _ = fixture()
        engine = GameEngine()
        FreezeEffect(1, None, "hero").apply(state)
        engine.apply_action(state, EndTurnAction())
        state.current_player.hero.weapon = Weapon("test", "Test", 2, 2)
        self.assertIn("frozen", state.current_player.hero.statuses)
        self.assertNotIn(HeroAttackAction("hero"), LegalActionGenerator().get_legal_actions(state, 1))
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn("frozen", state.player(1).hero.statuses)

    def test_windfury_with_remaining_attack_thaws_same_turn(self):
        state, own, _ = fixture()
        own.statuses.add("windfury")
        own.attacks_remaining = 2
        engine = GameEngine()
        engine.apply_action(state, AttackAction(0, "hero"))
        FreezeEffect(0, own.instance_id).apply(state)
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn("frozen", own.statuses)

    def test_hero_already_attacked_misses_next_turn(self):
        state, _, _ = fixture()
        state.current_player.hero.weapon = Weapon("test", "Test", 1, 2)
        engine = GameEngine()
        engine.apply_action(state, HeroAttackAction("hero"))
        FreezeEffect(0, None, "hero").apply(state)
        engine.apply_action(state, EndTurnAction())
        self.assertIn("frozen", state.player(0).hero.statuses)
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn(HeroAttackAction("hero"), LegalActionGenerator().get_legal_actions(state, 0))
        engine.apply_action(state, EndTurnAction())
        self.assertNotIn("frozen", state.player(0).hero.statuses)
