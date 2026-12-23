import unittest

from src.actions.action import AttackAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.player_state import PlayerState
from src.effects.effect import DamageEffect
from src.engine.game_engine import GameEngine


def fixture():
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE"),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    attacker = Minion.from_card(CardInstance(1, CARD_REGISTRY["water_elemental"]), can_attack=True)
    defender = Minion.from_card(CardInstance(2, CARD_REGISTRY["chillwind_yeti"]))
    defender.statuses.add("divine_shield")
    state.current_player.board.append(attacker)
    state.opponent.board.append(defender)
    return state, attacker, defender


class DivineShieldTests(unittest.TestCase):
    def test_zero_damage_preserves_shield_and_emits_no_damage_event(self):
        state, _, defender = fixture()
        events = DamageEffect(1, 0, target_kind="minion", target_id=2, source_player_id=0).apply(state)
        self.assertEqual(events, [])
        self.assertIn("divine_shield", defender.statuses)
        self.assertEqual(defender.hp, 5)

    def test_shield_blocks_positive_damage_and_reports_loss_not_fake_damage(self):
        state, _, defender = fixture()
        events = DamageEffect(1, 3, target_kind="minion", target_id=2, source_player_id=0).apply(state)
        self.assertEqual([e.event_type for e in events], ["divine_shield_lost"])
        self.assertEqual(events[0].amount, 0)
        self.assertEqual(events[0].data["prevented"], 3)
        self.assertEqual(defender.hp, 5)
        self.assertNotIn("divine_shield", defender.statuses)

    def test_water_elemental_freezes_only_after_unprevented_damage(self):
        state, _, defender = fixture()
        result = GameEngine().apply_action_with_events(state, AttackAction(0, "minion:0"))
        self.assertNotIn("frozen", defender.statuses)
        self.assertIn("divine_shield_lost", [e.event_type for e in result.events])
        state, _, defender = fixture()
        defender.statuses.remove("divine_shield")
        result = GameEngine().apply_action_with_events(state, AttackAction(0, "minion:0"))
        self.assertIn("frozen", defender.statuses)
        self.assertIn("frozen", [e.event_type for e in result.events])


if __name__ == "__main__":
    unittest.main()
