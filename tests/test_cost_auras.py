import unittest

from src.actions.action import PlayCardAction
from src.auras.card_cost import effective_card_cost
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import DestroyEffect, SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id, delta=0):
    return CardInstance(entity_id, CARD_REGISTRY[name], delta)


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class CostAuraTests(unittest.TestCase):
    def test_apprentice_discounts_spell_in_observation_validator_and_payment(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("sorcerers_apprentice", 1))])
        state.current_player.hand.add(card("fireball", 2))
        state.current_player.mana = 3
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 3)
        action = PlayCardAction(0, TargetRef(TargetKind.HERO, 1))
        self.assertIn(action, LegalActionGenerator().get_legal_actions(state, 0))
        result = GameEngine().apply_action_with_events(state, action)
        self.assertEqual(state.current_player.mana, 0)
        self.assertEqual(result.events[0].amount, 3)

    def test_mana_wraith_applies_both_sides_and_disappears_on_silence(self):
        state = fixture()
        resolver = EffectResolver()
        resolver.resolve(state, [SummonEffect(0, card("mana_wraith", 1)),
                                 SummonEffect(0, card("venture_co_mercenary", 2))])
        minion = card("chillwind_yeti", 3)
        self.assertEqual(effective_card_cost(state, 0, minion), 8)
        self.assertEqual(effective_card_cost(state, 1, minion), 5)
        resolver.resolve(state, [SilenceEffect(0, 1)])
        self.assertEqual(effective_card_cost(state, 0, minion), 7)
        self.assertEqual(effective_card_cost(state, 1, minion), 4)
        resolver.resolve(state, [DestroyEffect(0, 2)])
        self.assertEqual(effective_card_cost(state, 0, minion), 4)

    def test_summoning_portal_floor_and_independent_hand_discount(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("summoning_portal", 1)),
                                         SummonEffect(0, card("summoning_portal", 2))])
        self.assertEqual(effective_card_cost(state, 0, card("chillwind_yeti", 3)), 1)
        self.assertEqual(effective_card_cost(state, 0, card("chillwind_yeti", 4, -2)), 0)
        self.assertEqual(effective_card_cost(state, 0, card("wisp", 5)), 0)
        self.assertEqual(effective_card_cost(state, 1, card("chillwind_yeti", 6)), 4)
        self.assertEqual(CARD_REGISTRY["chillwind_yeti"].cost, 4)

class TimedCostTests(unittest.TestCase):
    def test_preparation_discount_consumed_once_by_spell_not_minion(self):
        state = fixture()
        state.current_player.hand.cards.extend([card("preparation", 1), card("wisp", 2), card("fireball", 3), card("fireball", 4)])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 1)
        engine.apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
        self.assertEqual(state.current_player.mana, 9)
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 4)

    def test_kirin_tor_next_secret_free_not_other_spell(self):
        state = fixture()
        state.current_player.hand.cards.extend([card("kirin_tor_mage", 1), card("ice_barrier", 2), card("fireball", 3)])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual([c.cost for c in state_snapshot(state).players[0].hand], [0, 4])
        engine.apply_action(state, PlayCardAction(1, TargetRef(TargetKind.HERO, 1)))
        self.assertTrue(state.current_player.next_secret_free)
        engine.apply_action(state, PlayCardAction(0))
        self.assertFalse(state.current_player.next_secret_free)
        self.assertEqual(state.current_player.mana, 3)

    def test_millhouse_only_enemy_next_turn_free_spells(self):
        from src.actions.action import EndTurnAction
        state = fixture()
        state.current_player.hand.add(card("millhouse_manastorm", 1))
        state.opponent.hand.cards.extend([card("pyroblast", 2), card("chillwind_yeti", 3)])
        engine = GameEngine()
        engine.apply_action(state, PlayCardAction(0))
        self.assertEqual(state_snapshot(state).players[1].hand[0].cost, 10)
        engine.apply_action(state, EndTurnAction())
        self.assertEqual([c.cost for c in state_snapshot(state).players[1].hand[:2]], [0, 4])
        engine.apply_action(state, EndTurnAction())
        self.assertIsNone(state.player(1).spells_free_turn)
        self.assertEqual(state_snapshot(state).players[1].hand[0].cost, 10)

class ConditionalCostTests(unittest.TestCase):
    def test_mountain_giant_discounts_other_cards_not_itself(self):
        state = fixture()
        state.current_player.hand.cards.extend([card("mountain_giant", 1), card("wisp", 2), card("wisp", 3)])
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 10)
        state.current_player.hand.remove(2)
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 11)

    def test_sea_giant_counts_both_boards_and_molten_uses_missing_hp_not_armor(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("wisp", 1)), SummonEffect(1, card("worgen_infiltrator", 2))])
        self.assertEqual(effective_card_cost(state, 0, card("sea_giant", 3)), 8)
        state.current_player.hero.hp = 12
        state.current_player.hero.armor = 10
        self.assertEqual(effective_card_cost(state, 0, card("molten_giant", 4)), 2)

    def test_dread_corsair_uses_current_weapon_attack(self):
        from src.domain.weapon import Weapon
        state = fixture()
        state.current_player.hero.weapon = Weapon("test", "Test", 3, 1)
        self.assertEqual(effective_card_cost(state, 0, card("dread_corsair", 1)), 1)
        state.current_player.hero.weapon = None
        self.assertEqual(effective_card_cost(state, 0, card("dread_corsair", 1)), 4)

    def test_pint_sized_summoner_discounts_first_actual_minion_play_only(self):
        state = fixture()
        EffectResolver().resolve(state, [SummonEffect(0, card("pint_sized_summoner", 1))])
        state.current_player.hand.cards.extend([card("chillwind_yeti", 2), card("chillwind_yeti", 3)])
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 3)
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(state.current_player.mana, 7)
        self.assertEqual(state_snapshot(state).players[0].hand[0].cost, 4)
