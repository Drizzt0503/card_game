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
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "MAGE", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    state.current_player.hand.add(card(name, 1))
    EffectResolver().resolve(state, [SummonEffect(0, card("kobold_geomancer", 2)),
                                     SummonEffect(1, card("chillwind_yeti", 3)),
                                     SummonEffect(1, card("harvest_golem", 4)),
                                     SummonEffect(1, card("argent_squire", 5)),
                                     SummonEffect(1, card("chillwind_yeti", 6))])
    return state


class ClassicAdjacentSpellTests(unittest.TestCase):
    def test_explosive_shot_uses_spell_damage_on_center_and_neighbors(self):
        state = fixture("explosive_shot")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 4)))
        board = {m.instance_id: m for m in state.opponent.board}
        self.assertNotIn(4, board)
        self.assertEqual(board[3].hp, 2)
        self.assertNotIn("divine_shield", board[5].statuses)
        self.assertEqual(board[6].hp, 5)
        self.assertEqual([m.hp for m in state.opponent.board if m.card_id == "damaged_golem"], [1])

    def test_cone_edge_freezes_only_existing_neighbors(self):
        state = fixture("cone_of_cold")
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 6)))
        board = {m.instance_id: m for m in state.opponent.board}
        self.assertIn("frozen", board[6].statuses)
        self.assertEqual(board[6].hp, 3)
        self.assertIn("frozen", board[5].statuses)
        self.assertNotIn("divine_shield", board[5].statuses)
        self.assertNotIn("frozen", board[4].statuses)
        self.assertEqual(board[4].hp, 3)

    def test_cone_allows_friendly_target_and_hits_adjacent_stealth(self):
        state = fixture("cone_of_cold")
        EffectResolver().resolve(state, [SummonEffect(0, card("chillwind_yeti", 7)),
                                         SummonEffect(0, card("jungle_panther", 8))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 7)))
        self.assertEqual(state.current_player.board[0].instance_id, 7)
        self.assertEqual(state.current_player.board[0].hp, 3)
        self.assertEqual(len(state.current_player.board), 1)
