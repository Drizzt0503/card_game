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
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef


def card(name, entity_id):
    return CardInstance(entity_id, CARD_REGISTRY[name])


def fixture(name):
    state = GameState([PlayerState(0, "A", Hero(), Deck(), "PRIEST", mana=10),
                       PlayerState(1, "B", Hero(), Deck(), "MAGE")])
    state.current_player.hand.add(card(name, 1))
    return state


class RemovalBattlecryTests(unittest.TestCase):
    def test_black_knight_targets_only_enemy_taunt(self):
        state = fixture("the_black_knight")
        EffectResolver().resolve(state, [SummonEffect(0, card("senjin_shieldmasta", 2)),
                                         SummonEffect(1, card("senjin_shieldmasta", 3)),
                                         SummonEffect(1, card("chillwind_yeti", 4))])
        targets = {a.target for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)}
        self.assertEqual(targets, {TargetRef(TargetKind.MINION, 1, 3)})
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 3)))
        self.assertEqual([m.instance_id for m in state.opponent.board], [4])

    def test_bgh_can_destroy_friendly_high_attack_target(self):
        state = fixture("big_game_hunter")
        EffectResolver().resolve(state, [SummonEffect(0, card("war_golem", 2)),
                                         SummonEffect(1, card("chillwind_yeti", 3))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 0, 2)))
        self.assertEqual([m.card_id for m in state.current_player.board], ["big_game_hunter"])

    def test_cabal_steals_2_attack_enemy(self):
        state = fixture("cabal_shadow_priest")
        EffectResolver().resolve(state, [SummonEffect(1, card("bloodfen_raptor", 2)),
                                         SummonEffect(1, card("bluegill_warrior", 3))])
        actions = [a for a in LegalActionGenerator().get_legal_actions(state, 0) if isinstance(a, PlayCardAction)]
        self.assertEqual(actions, [PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 3))])
        GameEngine().apply_action(state, actions[0])
        self.assertEqual([m.instance_id for m in state.current_player.board], [1, 3])

    def test_crab_gains_stats_only_with_murloc_target(self):
        state = fixture("hungry_crab")
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual((state.current_player.board[0].attack, state.current_player.board[0].hp), (1, 2))
        state = fixture("hungry_crab")
        EffectResolver().resolve(state, [SummonEffect(1, card("bluegill_warrior", 2))])
        GameEngine().apply_action(state, PlayCardAction(0, TargetRef(TargetKind.MINION, 1, 2)))
        self.assertEqual((state.current_player.board[0].attack, state.current_player.board[0].hp), (3, 4))
        self.assertEqual(state.opponent.board, [])

    def test_kodo_random_removal_can_hit_stealth_but_not_high_attack(self):
        state = fixture("stampeding_kodo")
        EffectResolver().resolve(state, [SummonEffect(1, card("worgen_infiltrator", 2)),
                                         SummonEffect(1, card("chillwind_yeti", 3))])
        GameEngine().apply_action(state, PlayCardAction(0))
        self.assertEqual([m.card_id for m in state.opponent.board], ["chillwind_yeti"])
