import unittest

from src.actions.action import PlayCardAction
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from test_adjacent_battlecries import card, fixture


class JaraxxusSecretsTests(unittest.TestCase):
    """Pre-Oct 2017 Jaraxxus is still subject to on-minion-play Secrets."""

    def test_repentance_reduces_replaced_hero_max_health(self):
        state = fixture("lord_jaraxxus")
        state.player(1).secrets.append(card("repentance", 30))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
        hero = state.player(0).hero
        self.assertEqual((hero.hero_id, hero.hp, hero.max_hp, hero.hero_power_id),
                         ("lord_jaraxxus", 1, 1, "inferno"))
        self.assertEqual(state.player(1).secrets, [])
        kinds = [e.event_type for e in result.events]
        self.assertLess(kinds.index("hero_replaced"), kinds.index("secret_revealed"))

    def test_snipe_hits_replaced_hero_using_reveal_spell_damage(self):
        state = fixture("lord_jaraxxus")
        EffectResolver().resolve(state, [SummonEffect(1, card("kobold_geomancer", 40))])
        state.player(1).secrets.append(card("snipe", 30))
        result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
        self.assertEqual((state.player(0).hero.hp, state.player(0).hero.max_hp), (10, 15))
        self.assertEqual(state.player(1).secrets, [])
        hit = next(e for e in result.events if e.event_type == "damage_dealt" and e.source_id == 30)
        self.assertEqual((hit.target_player_id, hit.data["target_kind"], hit.amount), (0, "hero", 5))

    def test_secret_order_after_replacement_and_terminal_lethal(self):
        for ordered, expected_hp, over in ((("repentance", "snipe"), 0, True),
                                           (("snipe", "repentance"), 1, False)):
            with self.subTest(order=ordered):
                state = fixture("lord_jaraxxus")
                state.player(1).secrets.extend(card(name, 30 + i) for i, name in enumerate(ordered))
                result = GameEngine().apply_action_with_events(state, PlayCardAction(0))
                self.assertEqual(state.player(0).hero.hp, expected_hp)
                self.assertEqual(state.game_over, over)
                self.assertEqual(state.winner_id, 1 if over else None)
                self.assertEqual([e.card_id for e in result.events if e.event_type == "secret_revealed"], list(ordered))

    def test_summoned_not_played_jaraxxus_does_not_activate_secrets(self):
        state = fixture("wisp")
        state.player(1).secrets.extend([card("snipe", 30), card("repentance", 31)])
        EffectResolver().resolve(state, [SummonEffect(0, card("lord_jaraxxus", 40))])
        self.assertEqual(state.player(0).hero.hp, 30)
        self.assertEqual(len(state.player(1).secrets), 2)
        self.assertEqual(state.player(0).board[-1].card_id, "lord_jaraxxus")
