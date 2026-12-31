import unittest

from src.actions.action import PlayCardAction
from src.actions.hero_power import HeroPowerAction
from src.effects.effect import SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine, InvalidAction
from src.engine.legal_actions import LegalActionGenerator
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef
from test_adjacent_battlecries import card, fixture


class UntargetableTests(unittest.TestCase):
    def test_both_sides_reject_direct_spells_but_allow_heroes(self):
        state=fixture("fireball","faerie_dragon")
        EffectResolver().resolve(state,[SummonEffect(1,card("faerie_dragon",20))])
        for p,i in ((0,10),(1,20)):
            action=PlayCardAction(0,TargetRef(TargetKind.MINION,p,i))
            self.assertNotIn(action,LegalActionGenerator().get_legal_actions(state,0))
            with self.assertRaises(InvalidAction):
                GameEngine().apply_action(state,action)
        self.assertIn(PlayCardAction(0,TargetRef(TargetKind.HERO,1)),LegalActionGenerator().get_legal_actions(state,0))

    def test_hero_power_and_silence(self):
        state=fixture("wisp","faerie_dragon")
        state.player(0).player_class="MAGE"
        action=HeroPowerAction(TargetRef(TargetKind.MINION,0,10))
        self.assertNotIn(action,LegalActionGenerator().get_legal_actions(state,0))
        EffectResolver().resolve(state,[SilenceEffect(0,10)])
        self.assertIn(action,LegalActionGenerator().get_legal_actions(state,0))
        GameEngine().apply_action(state,action)
        self.assertEqual(state.player(0).board[0].hp,1)

    def test_battlecry_and_area_damage_permitted(self):
        state=fixture("elven_archer","faerie_dragon")
        GameEngine().apply_action(state,PlayCardAction(0,TargetRef(TargetKind.MINION,0,10)))
        self.assertEqual(state.player(0).board[0].hp,1)
        state=fixture("flamestrike")
        EffectResolver().resolve(state,[SummonEffect(1,card("faerie_dragon",20))])
        GameEngine().apply_action(state,PlayCardAction(0))
        self.assertFalse(state.player(1).board)
