import unittest

from src.actions.action import PlayCardAction,EndTurnAction
from src.actions.hero_power import HeroPowerAction
from src.core.snapshot import state_snapshot
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


class HeroReplacementTests(unittest.TestCase):
    def test_shadowform_replaces_refreshes_and_caps_upgrade(self):
        s=fixture("shadowform")
        s.player(0).player_class="PRIEST"
        s.player(0).hero.hero_power_used=True
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertFalse(s.player(0).hero.hero_power_used)
        self.assertEqual(s.player(0).hero.hero_power_id,"mind_spike")
        action=HeroPowerAction(TargetRef(TargetKind.HERO,1))
        g.apply_action(s,action)
        self.assertEqual(s.player(1).hero.hp,28)
        s.player(0).hand.add(card("shadowform",2))
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual(s.player(0).hero.hero_power_id,"mind_shatter")
        self.assertFalse(s.player(0).hero.hero_power_used)
        g.apply_action(s,action)
        self.assertEqual(s.player(1).hero.hp,25)
        s.player(0).mana=3
        s.player(0).hand.add(card("shadowform",3))
        g.apply_action(s,PlayCardAction(0))
        self.assertTrue(s.player(0).hero.hero_power_used)

    def test_jaraxxus_becomes_hero_and_can_use_inferno(self):
        s=fixture("lord_jaraxxus")
        h=s.player(0).hero
        h.hp=5
        h.armor=10
        h.hero_power_used=True
        s.player(1).secrets.append(card("mirror_entity",20))
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual((h.hero_id,h.hp,h.max_hp,h.armor,h.weapon.effective_attack,h.weapon.durability),("lord_jaraxxus",15,15,0,3,8))
        self.assertEqual(len(s.player(0).board),2)
        self.assertEqual(s.player(1).board[-1].card_id,"lord_jaraxxus")
        self.assertEqual(state_snapshot(s).players[0].hero.hero_power_id,"inferno")
        s.player(0).mana=2
        self.assertIn(HeroPowerAction(),LegalActionGenerator().get_legal_actions(s,0))
        g.apply_action(s,HeroPowerAction())
        self.assertEqual(s.player(0).board[-1].card_id,"infernal")
        self.assertEqual(s.player(0).board[-1].hp,6)

    def test_classic_sacrificial_pact_on_jaraxxus_hero(self):
        s=fixture("sacrificial_pact")
        s.player(1).hero.hero_id="lord_jaraxxus"
        action=PlayCardAction(0,TargetRef(TargetKind.HERO,1))
        self.assertIn(action,LegalActionGenerator().get_legal_actions(s,0))
        GameEngine().apply_action(s,action)
        self.assertEqual(s.winner_id,0)
