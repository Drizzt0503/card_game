import unittest

from src.actions.action import EndTurnAction,PlayCardAction
from src.domain.card import CardInstance
from src.cards.card_registry import CARD_REGISTRY
from src.effects.effect import DamageEffect,DestroyEffect,SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card, fixture


def target(p,i):
    return TargetRef(TargetKind.MINION,p,i)


class TimedSpellTests(unittest.TestCase):
    def test_conceal_expires_on_owner_turn_only_and_preserves_innate(self):
        s=fixture("conceal","wisp","worgen_infiltrator")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertTrue(all("stealth" in m.statuses for m in s.player(0).board))
        g.apply_action(s,EndTurnAction())
        self.assertTrue(all("stealth" in m.statuses for m in s.player(0).board))
        g.apply_action(s,EndTurnAction())
        self.assertEqual(["stealth" in m.statuses for m in s.player(0).board],[False,True])

    def test_power_overwhelming_death_and_silence(self):
        for silence in (False,True):
            s=fixture("power_overwhelming","chillwind_yeti")
            g=GameEngine()
            g.apply_action(s,PlayCardAction(0,target(0,10)))
            self.assertEqual((s.player(0).board[0].attack,s.player(0).board[0].hp),(8,9))
            if silence:
                EffectResolver().resolve(s,[SilenceEffect(0,10)])
            g.apply_action(s,EndTurnAction())
            self.assertEqual(10 in [m.instance_id for m in s.player(0).board],silence)

    def test_bestial_wrath_immune_and_expires(self):
        s=fixture("bestial_wrath","bloodfen_raptor")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0,target(0,10)))
        m=s.player(0).board[0]
        self.assertEqual(m.attack,5)
        EffectResolver().resolve(s,[DamageEffect(0,10,target_kind="minion",target_id=10)])
        self.assertTrue(m.alive)
        self.assertFalse(m.targetable_by_enemy)
        g.apply_action(s,EndTurnAction())
        self.assertEqual(m.attack,3)
        self.assertTrue(m.targetable_by_enemy)

    def test_commanding_shout_protects_new_minions_but_not_destroy(self):
        s=fixture("commanding_shout")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        r=EffectResolver()
        r.resolve(s,[SummonEffect(0,card("chillwind_yeti",40)),
                     DamageEffect(0,99,target_kind="minion",target_id=40),
                     DamageEffect(0,99,target_kind="minion",target_id=40)])
        self.assertEqual(s.player(0).board[-1].hp,1)
        r.resolve(s,[DestroyEffect(0,40)])
        self.assertNotIn(40,[m.instance_id for m in s.player(0).board])
        g.apply_action(s,EndTurnAction())
        self.assertIsNone(s.player(0).damage_floor_turn)

    def test_force_of_nature_treants_charge_and_die(self):
        s=fixture("force_of_nature")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual([m.card_id for m in s.player(0).board[2:]],["charge_treant"]*3)
        self.assertTrue(all(m.can_attack for m in s.player(0).board[2:]))
        g.apply_action(s,EndTurnAction())
        self.assertEqual(len(s.player(0).board),2)

    def test_bite_armor_permanent_attack_temporary(self):
        s=fixture("bite")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual((s.player(0).hero.attack,s.player(0).hero.armor),(4,4))
        g.apply_action(s,EndTurnAction())
        self.assertEqual((s.player(0).hero.attack,s.player(0).hero.armor),(0,4))
