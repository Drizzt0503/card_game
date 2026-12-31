import copy
import random
import unittest

from src.actions.action import EndTurnAction, MulliganAction, PlayCardAction
from src.actions.hero_attack import HeroAttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.engine.game_engine import GameEngine, InvalidAction
from src.session.game_session import new_game
from src.targeting.target import TargetKind, TargetRef


def card(card_id, instance_id):
    return CardInstance(instance_id, CARD_REGISTRY[card_id])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "HUNTER", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


def event_types(result):
    return [event.event_type for event in result.events]


class EngineEventTests(unittest.TestCase):
    def test_play_summon_trigger_draw_and_detached_payload(self):
        state = fixture()
        player = state.current_player
        player.board.append(Minion.from_card(card("starving_buzzard", 1)))
        player.hand.add(card("bloodfen_raptor", 2))
        player.deck.cards.append(card("bloodfen_raptor", 3))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual(event_types(result), ["card_played", "minion_summoned", "card_drawn"])
        self.assertEqual(result.events[2].target_player_id, 0)
        summon = result.events[1].data["minion"]
        summon.hp = 0
        self.assertGreater(player.board[-1].hp, 0)

    def test_lethal_card_order_and_game_over(self):
        state = fixture()
        state.current_player.hand.add(card("fireball", 4))
        state.opponent.hero.hp = 5
        engine = GameEngine()
        result = engine.apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(event_types(result), ["card_played", "damage_dealt", "hero_died", "game_over"])
        self.assertEqual(result.events[-1].data["winner_id"], 0)
        self.assertTrue(state.game_over)
        with self.assertRaises(InvalidAction):
            engine.apply_action_with_events(state, EndTurnAction())

    def test_turn_and_fatigue_events(self):
        state = fixture()
        state.opponent.hero.hp = 1
        result = GameEngine().apply_action_with_events(state, EndTurnAction())
        self.assertEqual(event_types(result), [
            "turn_ended", "turn_started", "damage_dealt", "fatigue_damage",
            "hero_died", "game_over",
        ])

    def test_hero_attack_weapon_break_events(self):
        state = fixture()
        state.current_player.hero.weapon = Weapon("test", "Test", 1, 1)
        result = GameEngine().apply_action_with_events(state, HeroAttackAction("hero"))
        self.assertEqual(event_types(result), [
            "attack_declared", "damage_dealt", "weapon_durability_changed", "weapon_destroyed",
        ])
        self.assertIsNone(state.current_player.hero.weapon)

    def test_mulligan_events_and_log_compatibility(self):
        state, engine = new_game(seed=7, defer_mulligan=True)
        other = copy.deepcopy(state)
        old_engine = GameEngine(random.Random())
        old_engine.rng.setstate(engine.rng.getstate())
        action = MulliganAction()
        result = engine.apply_action_with_events(state, action)
        self.assertEqual(event_types(result), ["mulligan_completed"])
        self.assertEqual(list(result.logs), old_engine.apply_action(other, action))
        self.assertEqual(state, other)
        result = engine.apply_action_with_events(state, action)
        self.assertEqual(event_types(result), [
            "mulligan_completed", "coin_granted", "turn_started", "card_drawn",
        ])

    def test_invalid_action_has_no_mutation_and_no_previous_events(self):
        state = fixture()
        engine = GameEngine()
        before = copy.deepcopy(state)
        with self.assertRaises(InvalidAction):
            engine.apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual(state, before)
        result = engine.apply_action_with_events(state, EndTurnAction())
        self.assertEqual(event_types(result), [
            "turn_ended", "turn_started", "damage_dealt", "fatigue_damage",
        ])


if __name__ == "__main__":
    unittest.main()
