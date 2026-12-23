import unittest

from src.actions.action import PlayCardAction, EndTurnAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine


def fixture(hp):
    state = GameState([
        PlayerState(0, "A", Hero(hp=hp), Deck(), "PALADIN", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(CardInstance(1, CARD_REGISTRY["truesilver_champion"]))
    state.opponent.board.append(Minion.from_card(CardInstance(2, CARD_REGISTRY["bloodfen_raptor"])))
    return state


class TruesilverTests(unittest.TestCase):
    def test_heals_before_retaliation_and_can_prevent_death(self):
        state = fixture(2)
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state_snapshot(state).player(0).hero.weapon.heal_on_attack, 2)
        result = engine.apply_action_with_events(state, HeroAttackAction("minion:0"))
        self.assertEqual(state.current_player.hero.hp, 1)
        self.assertFalse(state.game_over)
        self.assertEqual(state.current_player.hero.weapon.durability, 1)
        events = [e.event_type for e in result.events]
        self.assertLess(events.index("healed"), events.index("damage_dealt"))

    def test_full_health_attack_does_not_heal_after_damage(self):
        state = fixture(30)
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        result = engine.apply_action_with_events(state, HeroAttackAction("minion:0"))
        self.assertEqual(state.current_player.hero.hp, 27)
        self.assertNotIn("healed", [e.event_type for e in result.events])

    def test_hero_attack_heals_and_final_charge_breaks_weapon(self):
        state = fixture(20)
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.player(0).hero.hp, 22)
        engine.apply_action(state, EndTurnAction())
        engine.apply_action(state, EndTurnAction())
        before = state.player(0).hero.hp
        engine.apply_action(state, HeroAttackAction("hero"))
        self.assertEqual(state.player(0).hero.hp, before + 2)
        self.assertIsNone(state.player(0).hero.weapon)
