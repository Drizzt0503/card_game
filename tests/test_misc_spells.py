import unittest

from src.actions.action import EndTurnAction,PlayCardAction
from src.effects.effect import SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card, fixture


class MiscSpellsTests(unittest.TestCase):
    def test_headcrack_same_instance_returns_if_combo(self):
        for combo in (0,1):
            s=fixture("headcrack")
            s.player(0).cards_played_this_turn=combo
            g=GameEngine()
            g.apply_action(s,PlayCardAction(0))
            self.assertEqual(s.player(1).hero.hp,28)
            self.assertEqual(len(s.player(0).hand),0)
            self.assertEqual(len(s.player(0).pending_spell_returns),combo)
            g.apply_action(s,EndTurnAction())
            self.assertEqual(len(s.player(0).hand),combo)
            if combo:
                self.assertEqual(s.player(0).hand.cards[0].instance_id,1)

    def test_shadow_madness_charge_and_return(self):
        s=fixture("shadow_madness")
        r=EffectResolver()
        r.resolve(s,[SummonEffect(1,card("bloodfen_raptor",20))])
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,1,20)))
        self.assertEqual(len(s.player(1).board),0)
        m=s.player(0).board[-1]
        self.assertTrue(m.can_attack)
        g.apply_action(s,EndTurnAction())
        self.assertEqual(s.player(1).board[-1].instance_id,20)
        self.assertNotIn("charge",m.statuses)

    def test_silence_immediately_returns_shadow_madness(self):
        s=fixture("shadow_madness")
        r=EffectResolver()
        r.resolve(s,[SummonEffect(1,card("bloodfen_raptor",20))])
        GameEngine().apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,1,20)))
        r.resolve(s,[SilenceEffect(0,20)])
        self.assertEqual(s.player(1).board[-1].instance_id,20)
        self.assertEqual(len(s.player(0).board),2)

    def test_flare_removes_stealth_and_only_enemy_secrets_without_reveal(self):
        s=fixture("flare","worgen_infiltrator")
        r=EffectResolver()
        r.resolve(s,[SummonEffect(1,card("worgen_infiltrator",20))])
        s.player(0).secrets.append(card("explosive_trap",30))
        s.player(1).secrets.append(card("mirror_entity",31))
        result=GameEngine().apply_action_with_events(s,PlayCardAction(0))
        self.assertEqual(len(s.player(0).secrets),1)
        self.assertFalse(s.player(1).secrets)
        self.assertFalse(any("stealth" in m.statuses for p in s.players for m in p.board))
        self.assertFalse(any(e.event_type=="secret_revealed" for e in result.events))
        self.assertTrue(any(e.event_type=="secret_destroyed" and e.card_id is None for e in result.events))
