import unittest

from src.actions.action import PlayCardAction
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind, TargetRef
from test_adjacent_battlecries import card, fixture


class ComboMinionsTests(unittest.TestCase):
    def test_inactive_targeted_combo_plays_without_target(self):
        for name in ("si7_agent","kidnapper"):
            state = fixture(name)
            actions = LegalActionGenerator().get_legal_actions(state,0)
            self.assertIn(PlayCardAction(0),actions)
            with self.assertRaises(InvalidAction):
                GameEngine().apply_action(state,PlayCardAction(0,TargetRef(TargetKind.MINION,0,10)))
            GameEngine().apply_action(state,PlayCardAction(0))
            self.assertEqual(len(state.player(0).board),3)

    def test_active_si7_requires_target_and_ignores_spell_power(self):
        state = fixture("si7_agent","kobold_geomancer")
        state.player(0).cards_played_this_turn = 1
        target=TargetRef(TargetKind.HERO,1)
        self.assertNotIn(PlayCardAction(0),LegalActionGenerator().get_legal_actions(state,0))
        GameEngine().apply_action(state,PlayCardAction(0,target))
        self.assertEqual(state.player(1).hero.hp,28)

    def test_edwin_counts_prior_cards_not_itself(self):
        for count in (0,1,4):
            state = fixture("edwin_vancleef")
            state.player(0).cards_played_this_turn=count
            GameEngine().apply_action(state,PlayCardAction(0))
            m=state.player(0).board[-1]
            self.assertEqual((m.attack,m.hp),(2+2*count,2+2*count))

    def test_defias_coin_enables_combo_and_placement(self):
        state=fixture("defias_ringleader")
        state.player(0).hand.add(card("the_coin",33))
        GameEngine().apply_action(state,PlayCardAction(1))
        GameEngine().apply_action(state,PlayCardAction(0,position=1))
        self.assertEqual([m.card_id for m in state.player(0).board],["wisp","defias_ringleader","defias_bandit","wisp"])

    def test_kidnapper_active_bounces_friendly_minion(self):
        state=fixture("kidnapper")
        state.player(0).cards_played_this_turn=1
        GameEngine().apply_action(state,PlayCardAction(0,TargetRef(TargetKind.MINION,0,10)))
        self.assertEqual([m.card_id for m in state.player(0).board],["wisp","kidnapper"])
        self.assertEqual(state.player(0).hand.cards[0].instance_id,10)
