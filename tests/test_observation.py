from dataclasses import asdict, replace
import unittest

from src.core import CoreEvent, EndTurnAction, GameConfig, GameCore
from src.agent_api.observation import ObservationBuilder


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.core = GameCore()
        self.state = self.core.reset(GameConfig(seed=7, defer_mulligan=False))

    def test_player_view_contains_own_hand_and_only_public_opponent_fields(self):
        for player_id in (0, 1):
            obs = ObservationBuilder.build(self.state, player_id)
            self.assertEqual(obs.hand, self.state.player(player_id).hand)
            self.assertEqual(obs.opponent.hand_count, self.state.player(1-player_id).hand_count)
            self.assertEqual(obs.self_player.deck_count, self.state.player(player_id).deck_count)
            self.assertFalse(hasattr(obs.opponent, "hand"))
            self.assertFalse(hasattr(obs.opponent, "deck"))
            self.assertFalse(hasattr(obs.self_player, "deck"))
            self.assertNotIn("deck", asdict(obs)["opponent"])
            self.assertNotIn("hand", asdict(obs)["opponent"])

    def test_hidden_cards_can_change_without_changing_observation(self):
        own, enemy = self.state.players
        altered = replace(self.state, players=(
            replace(own, deck=tuple(reversed(own.deck))),
            replace(enemy, hand=tuple(reversed(enemy.hand)), deck=tuple(reversed(enemy.deck))),
        ))
        self.assertEqual(ObservationBuilder.build(self.state, 0), ObservationBuilder.build(altered, 0))

    def test_draw_events_do_not_reveal_opponents_card(self):
        result = self.core.apply_action(EndTurnAction())
        draw = next(event for event in result.events if event.event_type == "card_drawn")
        owner = draw.target_player_id
        own_events = ObservationBuilder.events_for_player(result.events, owner)
        other_events = ObservationBuilder.events_for_player(result.events, 1-owner)
        self.assertEqual(next(e for e in own_events if e.event_type == "card_drawn").card_id, draw.card_id)
        self.assertIsNone(next(e for e in other_events if e.event_type == "card_drawn").card_id)

    def test_unknown_events_and_nested_private_data_are_not_forwarded(self):
        events = (
            CoreEvent("future_hidden", card_id="secret"),
            CoreEvent("card_copied", target_player_id=1, card_id="secret",
                      source_id=12, target_id=99, data={"reason":"copy", "hidden":"secret"}),
            CoreEvent("card_played", source_player_id=1, card_id="public",
                      data={"hidden": {"card": "secret"}, "target_kind": "hero"}),
        )
        visible = ObservationBuilder.events_for_player(events, 0)
        self.assertEqual(len(visible), 2)
        self.assertIsNone(visible[0].card_id)
        self.assertIsNone(visible[0].source_id)
        self.assertIsNone(visible[0].target_id)
        self.assertEqual(visible[0].data, ())
        self.assertEqual(visible[1].card_id, "public")
        self.assertEqual(visible[1].data, (("target_kind", "hero"),))

    def test_view_does_not_reveal_future_draw_order(self):
        previous = ObservationBuilder.build(self.state, 0)
        self.core.apply_action(EndTurnAction())
        self.assertEqual(previous.turn_number, 1)
        self.assertEqual(previous, ObservationBuilder.build(self.state, 0))


if __name__ == "__main__":
    unittest.main()
