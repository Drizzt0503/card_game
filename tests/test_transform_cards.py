import unittest

from src.actions.action import PlayCardAction
from src.effects.effect import BuffEffect,ReturnToHandEffect,SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card, fixture


class TransformCardsTests(unittest.TestCase):
    def test_druid_forms_and_bounce_keep_final_card(self):
        for mode,name,hp,status in ((0,"druid_claw_cat",4,"charge"),(1,"druid_claw_bear",6,"taunt")):
            s=fixture("druid_of_the_claw")
            GameEngine().apply_action(s,PlayCardAction(0,position=1,choice_index=mode))
            m=s.player(0).board[1]
            self.assertEqual((m.card_id,m.hp,m.attack,m.instance_id),(name,hp,4,1))
            self.assertIn(status,m.statuses)
            self.assertEqual(m.can_attack,mode==0)
            r=EffectResolver()
            r.resolve(s,[SilenceEffect(0,1),ReturnToHandEffect(0,0,1)])
            self.assertEqual(s.player(0).hand.cards[0].card_id,name)
            self.assertFalse(s.player(0).hand.cards[0].definition.choice_modes)

    def test_faceless_copies_current_stats_without_replaying_battlecry(self):
        s=fixture("faceless_manipulator")
        r=EffectResolver()
        r.resolve(s,[SummonEffect(1,card("novice_engineer",20)),BuffEffect(1,"minion",20,attack=2,health=3)])
        s.player(1).board[0].hp=2
        result=GameEngine().apply_action_with_events(s,PlayCardAction(0,TargetRef(TargetKind.MINION,1,20),position=1))
        m=s.player(0).board[1]
        self.assertEqual((m.card_id,m.instance_id,m.attack,m.hp,m.max_hp),("novice_engineer",1,3,2,4))
        self.assertFalse(m.can_attack)
        self.assertEqual([e.card_id for e in result.events if e.event_type=="minion_summoned"],["novice_engineer"])
        self.assertFalse(any(e.event_type=="card_drawn" for e in result.events))

    def test_tinkmaster_does_not_transform_self_and_clears_buffs(self):
        s=fixture("tinkmaster_overspark")
        # Only one other minion makes the random target deterministic.
        s.player(0).board.pop()
        EffectResolver().resolve(s,[BuffEffect(0,"minion",10,attack=3,health=3)])
        GameEngine().apply_action(s,PlayCardAction(0))
        m=s.player(0).board[0]
        self.assertIn((m.card_id,m.attack,m.hp), (("devilsaur",5,5),("squirrel",1,1)))
        self.assertEqual(m.instance_id,10)
        self.assertEqual(s.player(0).board[1].card_id,"tinkmaster_overspark")
