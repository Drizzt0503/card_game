import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck([card("wisp", 10)]), "WARRIOR", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    state.current_player.hand.add(card(name, 1))
    return state


class ConditionalDamageTests(unittest.TestCase):
    def test_slam_draws_only_if_minion_survives_including_shield(self):
        for victim, draws in (("chillwind_yeti", 1), ("wisp", 0), ("argent_squire", 1)):
            state = fixture("slam")
            EffectResolver().resolve(state, [SummonEffect(1, card(victim, 2))])
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2)))
            self.assertEqual(len(state.current_player.hand), draws)

    def test_mortal_strike_at_12_hp_and_spell_power(self):
        for hp, damage in ((12, 7), (13, 5)):
            state = fixture("mortal_strike")
            state.current_player.hero.hp = hp
            EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2))])
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.HERO, 1)))
            self.assertEqual(state.opponent.hero.hp, 30-damage)

    def test_shield_slam_and_savagery_use_actual_hero_values(self):
        for name in ("shield_slam", "savagery"):
            state = fixture(name)
            state.current_player.hero.armor = 3
            state.current_player.hero.temporary_attack = 3
            EffectResolver().resolve(state, [SummonEffect(1, card("chillwind_yeti", 2)),
                                             SummonEffect(0, card("kobold_geomancer", 3))])
            GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2)))
            self.assertEqual(state.opponent.board[0].hp, 1)

    def test_demonfire_friendly_demon_buffs_instead_of_damaging(self):
        state = fixture("demonfire")
        EffectResolver().resolve(state, [SummonEffect(0, card("voidwalker", 2))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        self.assertEqual((state.current_player.board[0].attack, state.current_player.board[0].hp), (3, 5))

    def test_inner_rage_can_buff_a_shielded_minion(self):
        state = fixture("inner_rage")
        EffectResolver().resolve(state, [SummonEffect(0, card("argent_squire", 2))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        minion = state.current_player.board[0]
        self.assertEqual((minion.attack, minion.hp), (3, 1))
        self.assertNotIn("divine_shield", minion.statuses)
