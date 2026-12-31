import unittest

from src.actions.action import EndTurnAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import CorruptEffect, DestroyEffect, SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", 100)]), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck([card("wisp", 200)]), "MAGE", mana=10),
    ])


class DeathrattleTests(unittest.TestCase):
    def test_draw_deathrattles_use_controller_deck_once(self):
        for name in ("loot_hoarder", "bloodmage_thalnos"):
            state = fixture()
            resolver = EffectResolver()
            resolver.resolve(state, [SummonEffect(1, card(name, 1))])
            events = resolver.resolve(state, [DestroyEffect(1, 1)])
            self.assertEqual([e.event_type for e in events], ["destroyed", "minion_died", "card_drawn"])
            self.assertEqual(state.player(1).hand.cards[0].instance_id, 200)
            self.assertEqual(len(state.player(0).hand), 0)
            self.assertEqual(resolver.resolve_deaths(state), [])

    def test_deathrattle_damage_does_not_use_spell_damage(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("kobold_geomancer", 10)),
                                 SummonEffect(0, card("leper_gnome", 1)),
                                 SummonEffect(0, card("abomination", 2))])
        result = resolver.resolve(state, [DestroyEffect(0, 1), DestroyEffect(0, 2)])
        self.assertEqual((state.player(0).hero.hp, state.player(1).hero.hp), (28, 26))
        amounts = [e.amount for e in result if e.event_type == "damage_dealt"]
        self.assertTrue(all(x == 2 for x in amounts))

    def test_simultaneous_deaths_follow_summon_order_and_chain(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(1, card("leper_gnome", 20)),
                                 SummonEffect(0, card("loot_hoarder", 10))])
        state.current_player.hand.add(card("whirlwind", 1))
        events = GameEngine().apply_action_with_events(state, PlayCardAction(0)).events
        self.assertEqual([e.source_id for e in events if e.event_type == "minion_died"], [20, 10])
        self.assertEqual(state.player(0).hero.hp, 28)
        self.assertEqual(state.player(0).hand.cards[0].instance_id, 100)

        state = fixture()
        resolver.resolve(state, [SummonEffect(0, card("abomination", 10)),
                                 SummonEffect(1, card("leper_gnome", 20))])
        result = resolver.resolve(state, [DestroyEffect(0, 10)])
        self.assertEqual([e.source_id for e in result if e.event_type == "minion_died"], [10, 20])
        self.assertEqual(state.player(0).hero.hp, 26)

    def test_corruption_turn_start_deaths_also_trigger_deathrattle(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(1, card("loot_hoarder", 20)), CorruptEffect(0, 1, 20)])
        engine = GameEngine()
        # Enemy draws its one remaining card; its Loot Hoarder's death causes fatigue.
        engine.apply_action(state, EndTurnAction())
        events = engine.apply_action_with_events(state, EndTurnAction()).events
        self.assertIn("minion_died", [e.event_type for e in events])
        self.assertEqual(state.player(1).fatigue, 1)
        self.assertEqual(state.player(1).hero.hp, 29)
