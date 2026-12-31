import unittest

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.effects.effect import SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name, left="wisp", right="wisp"):
    state = GameState([
        PlayerState(0, "A", Hero(), Deck(), "WARLOCK", mana=10),
        PlayerState(1, "B", Hero(), Deck(), "MAGE"),
    ])
    EffectResolver().resolve(state, [SummonEffect(0, card(left, 10)), SummonEffect(0, card(right, 11))])
    state.current_player.hand.add(card(name, 1))
    return state


class AdjacentBattlecryTests(unittest.TestCase):
    def test_argus_buffs_both_neighbors_not_self_at_selected_position(self):
        state = fixture("defender_of_argus")
        GameEngine().apply_action(state, PlayCardAction(0, position=1))
        self.assertEqual([(m.attack, m.hp, "taunt" in m.statuses) for m in state.current_player.board],
                         [(2, 2, True), (2, 3, False), (2, 2, True)])

    def test_sunfury_rightmost_only_buffs_previous_neighbor(self):
        state = fixture("sunfury_protector")
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual(["taunt" in m.statuses for m in state.current_player.board], [False, True, False])

    def test_ancient_mage_grants_spellpower_to_both_neighbors_and_silence_removes_it(self):
        state = fixture("ancient_mage", "kobold_geomancer")
        GameEngine().apply_action(state, PlayCardAction(0, position=1))
        self.assertEqual([m.spell_power for m in state_snapshot(state).players[0].board], [2, 0, 1])
        EffectResolver().resolve(state, [SilenceEffect(0, 10)])
        self.assertEqual(state.current_player.board[0].spell_power, 0)

    def test_void_terror_absorbs_current_stats_and_releases_deathrattles(self):
        state = fixture("void_terror", "harvest_golem", "chillwind_yeti")
        state.current_player.board[1].hp = 2
        GameEngine().apply_action(state, PlayCardAction(0, position=1))
        board = state.current_player.board
        self.assertEqual([m.card_id for m in board], ["damaged_golem", "void_terror"])
        self.assertEqual((board[1].attack, board[1].hp), (9, 8))
