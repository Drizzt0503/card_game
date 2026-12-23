import random
import unittest

from src.actions.action import PlayCardAction,EndTurnAction
from src.engine.game_engine import GameEngine
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


class RandomBattlecryTests(unittest.TestCase):
    def test_mukla_gives_two_playable_bananas(self):
        s=fixture("king_mukla")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual([c.card_id for c in s.player(1).hand.cards],["bananas","bananas"])
        g.apply_action(s,EndTurnAction())
        g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,0,1)))
        self.assertEqual((s.player(0).board[-1].attack,s.player(0).board[-1].hp),(6,6))

    def test_mukla_respects_hand_cap(self):
        s=fixture("king_mukla")
        s.player(1).hand.cards.extend(card("wisp",20+i) for i in range(9))
        res=GameEngine().apply_action_with_events(s,PlayCardAction(0))
        self.assertEqual(len(s.player(1).hand),10)
        self.assertEqual(sum(e.event_type=="card_burned" for e in res.events),1)

    def test_bomber_excludes_self_and_deals_three_single_points(self):
        s=fixture("mad_bomber","kobold_geomancer")
        res=GameEngine(rng=random.Random(5)).apply_action_with_events(s,PlayCardAction(0))
        damage=[e for e in res.events if e.event_type=="damage_dealt"]
        self.assertEqual([e.amount for e in damage],[1,1,1])
        self.assertFalse(any(e.target_id==1 for e in damage))
        self.assertEqual(s.player(0).board[-1].hp,2)
