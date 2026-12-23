import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.domain.weapon import Weapon
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    state.current_player.hand.add(card(name, 1))
    return state


class SacrificeSpellTests(unittest.TestCase):
    def test_blade_flurry_uses_weapon_and_spellpower_hits_enemy_hero(self):
        state = fixture("blade_flurry")
        self.assertNotIn(PlayCardAction(0), LegalActionGenerator().get_legal_actions(state, 0))
        state.current_player.hero.weapon = Weapon("test", "Test", 3, 2)
        EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2)),
                                         SummonEffect(1, card("chillwind_yeti", 3))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertIsNone(state.current_player.hero.weapon)
        self.assertEqual(state.opponent.hero.hp, 26)
        self.assertEqual(state.opponent.board[0].hp, 1)

    def test_shadowflame_sacrificed_spellpower_still_counts(self):
        state = fixture("shadowflame")
        EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2)),
                                         SummonEffect(1, card("chillwind_yeti", 3))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        self.assertEqual(state.current_player.board, [])
        self.assertEqual(state.opponent.board[0].hp, 2)
        self.assertEqual(state.opponent.hero.hp, 30)

    def test_equality_changes_health_without_removing_divine_shield(self):
        state = fixture("equality")
        EffectResolver().resolve(state, [SummonEffect(0, card("chillwind_yeti", 2)),
                                         SummonEffect(1, card("silvermoon_guardian", 3))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([p.board[0].max_hp for p in state.players], [1, 1])
        self.assertIn("divine_shield", state.opponent.board[0].statuses)

    def test_sacrificial_pact_targets_enemy_demon_and_heals_caster(self):
        state = fixture("sacrificial_pact")
        state.current_player.hero.hp = 20
        EffectResolver().resolve(state, [SummonEffect(1, card("voidwalker", 2)), SummonEffect(1, card("wisp", 3))])
        actions = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertEqual(actions, [PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2))])
        GameEngine().apply_action(state, actions[0])
        self.assertEqual(state.current_player.hero.hp, 25)
        self.assertEqual([m.card_id for m in state.opponent.board], ["wisp"])
