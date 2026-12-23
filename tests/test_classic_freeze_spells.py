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


def fixture():
    return GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])


class ClassicFreezeSpellTests(unittest.TestCase):
    def test_ice_lance_only_damages_already_frozen_character(self):
        state = fixture()
        state.current_player.hand.add(card("ice_lance", 1))
        state.current_player.hand.add(card("ice_lance", 2))
        EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 3))])
        engine = GameEngine()
        action = PlayCardAction(0, TargetRef(TargetKind.HERO, 1))
        engine.apply_action(state, action)
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertIn("frozen", state.opponent.hero.statuses)
        engine.apply_action(state, action)
        self.assertEqual(state.opponent.hero.hp, 25)

    def test_ice_lance_friendly_minion_target(self):
        state = fixture()
        state.current_player.hand.add(card("ice_lance", 1))
        EffectResolver().resolve(state, [SummonEffect(0, card("chillwind_yeti", 2))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        self.assertIn("frozen", state.current_player.board[0].statuses)
        self.assertEqual(state.current_player.board[0].hp, 5)

    def test_blizzard_freezes_shielded_and_surviving_original_minions_only(self):
        state = fixture()
        state.current_player.hand.add(card("blizzard", 1))
        EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2)),
                                         SummonEffect(1, card("harvest_golem", 3)),
                                         SummonEffect(1, card("chillwind_yeti", 4)),
                                         SummonEffect(1, card("argent_squire", 5))])
        GameEngine().apply_action(state, PlayCardAction(0))
        board = {m.card_id: m for m in state.opponent.board}
        self.assertEqual(board["chillwind_yeti"].hp, 2)
        self.assertIn("frozen", board["chillwind_yeti"].statuses)
        self.assertIn("frozen", board["argent_squire"].statuses)
        self.assertNotIn("divine_shield", board["argent_squire"].statuses)
        self.assertNotIn("frozen", board["damaged_golem"].statuses)
        self.assertEqual(state.opponent.hero.hp, 30)
        self.assertNotIn("frozen", state.current_player.board[0].statuses)
