import unittest

from src.actions.action import AttackAction, PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import (BuffEffect, CorruptEffect, DestroyEffect, FreezeEffect,
                                 SetHealthEffect, SummonEffect)
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck([card("wisp", 50)]), "PRIEST", mana=10),
        PlayerState(1, "B", Hero(), Deck([card("wisp", 51)]), "MAGE"),
    ])


class SilenceTests(unittest.TestCase):
    def test_silence_clears_deathrattle_buffs_corruption_and_spell_damage(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("bloodmage_thalnos", 1)),
                                 BuffEffect(0, "minion", 1, attack=3, health=4),
                                 CorruptEffect(1, 0, 1), SilenceEffect(0, 1)])
        minion = state.current_player.board[0]
        self.assertEqual((minion.attack, minion.hp, minion.max_hp, minion.spell_power), (1, 1, 1, 0))
        self.assertEqual(minion.corrupted_by, set())
        self.assertEqual(minion.trigger_ids, ())
        events = resolver.resolve(state, [DestroyEffect(0, 1)])
        self.assertNotIn("card_drawn", [e.event_type for e in events])

    def test_silence_stat_setter_restores_printed_health_plus_external_aura(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("chillwind_yeti", 1)),
                                 SummonEffect(0, card("stormwind_champion", 2)),
                                 SetHealthEffect(0, 1, 1), SilenceEffect(0, 1)])
        target = state.current_player.board[0]
        self.assertEqual((target.attack, target.hp, target.max_hp), (5, 6, 6))

    def test_earth_shock_silences_shield_before_damage(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(1, card("argent_squire", 1))])
        state.current_player.hand.add(card("earth_shock", 2))
        events = GameEngine().apply_action_with_events(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 1))).events
        self.assertEqual(state.opponent.board, [])
        types = [e.event_type for e in events]
        self.assertLess(types.index("minion_silenced"), types.index("damage_dealt"))
        self.assertNotIn("divine_shield_lost", types)

    def test_mass_dispel_silences_stealth_and_draws(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(1, card("worgen_infiltrator", 1)),
                                 SummonEffect(1, card("abomination", 2))])
        state.current_player.hand.add(card("mass_dispel", 3))
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.statuses for m in state.opponent.board], [{"silenced"}, {"silenced"}])
        self.assertEqual(len(state.current_player.hand), 1)

    def test_silencing_charge_or_windfury_never_grants_extra_attack(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("stonetusk_boar", 1)), SilenceEffect(0, 1)])
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        # An established frozen minion regains its unused attack on silence.
        minion = state.current_player.board[0]
        state.turn_number += 2
        minion.summoning_sick = False
        FreezeEffect(0, 1).apply(state)
        resolver.resolve(state, [SilenceEffect(0, 1)])
        self.assertIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))
        GameEngine().apply_action(state, AttackAction(0, "hero"))
        resolver.resolve(state, [SilenceEffect(0, 1)])
        self.assertNotIn(AttackAction(0, "hero"), LegalActionGenerator().get_legal_actions(state, 0))

    def test_silence_battlecry_owl_and_spellbreaker(self):
        for name in ("ironbeak_owl", "spellbreaker"):
            state = fixture()
            EffectResolver().resolve(state, [SummonEffect(1, card("sunwalker", 1))])
            state.current_player.hand.add(card(name, 2))
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 1)))
            self.assertEqual(state.opponent.board[0].statuses, {"silenced"})
