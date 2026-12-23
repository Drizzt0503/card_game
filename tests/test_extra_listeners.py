import unittest

from src.actions.action import PlayCardAction,EndTurnAction
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from test_adjacent_battlecries import card, fixture


class ExtraListenersTests(unittest.TestCase):
    def test_illidan_reserves_minion_slot_and_no_self_trigger(self):
        for n in (5,6):
            s=fixture("chillwind_yeti","illidan_stormrage")
            r=EffectResolver()
            r.resolve(s,[SummonEffect(0,card("wisp",30+i)) for i in range(n-2)])
            GameEngine().apply_action(s,PlayCardAction(0,position=1))
            self.assertEqual(len(s.player(0).board),7)
            self.assertIn("chillwind_yeti",[m.card_id for m in s.player(0).board])
            self.assertEqual(sum(m.card_id=="flame_of_azzinoth" for m in s.player(0).board),6-n)
        s=fixture("illidan_stormrage")
        GameEngine().apply_action(s,PlayCardAction(0))
        self.assertNotIn("flame_of_azzinoth",[m.card_id for m in s.player(0).board])

    def test_illidan_spell_creates_flame_next_to_source(self):
        s=fixture("the_coin","illidan_stormrage")
        GameEngine().apply_action(s,PlayCardAction(0))
        self.assertEqual([m.card_id for m in s.player(0).board],["illidan_stormrage","flame_of_azzinoth","wisp"])

    def test_ethereal_arcanist_own_end_turn_secret_condition(self):
        s=fixture("wisp","ethereal_arcanist")
        s.player(0).secrets.append(card("mirror_entity",20))
        g=GameEngine()
        g.apply_action(s,EndTurnAction())
        self.assertEqual((s.player(0).board[0].attack,s.player(0).board[0].hp),(5,5))
        g.apply_action(s,EndTurnAction())
        self.assertEqual(s.player(0).board[0].attack,5)

    def test_alarm_swap_full_hand_and_board_no_battlecry(self):
        s=fixture("novice_engineer","alarm_o_bot")
        r=EffectResolver()
        r.resolve(s,[SummonEffect(0,card("wisp",30+i)) for i in range(5)])
        s.player(0).hand.cards.extend(card("the_coin",50+i) for i in range(9))
        g=GameEngine()
        g.apply_action(s,EndTurnAction())
        g.apply_action(s,EndTurnAction())
        self.assertEqual(len(s.player(0).hand),10)
        self.assertEqual(len(s.player(0).board),7)
        self.assertEqual(s.player(0).board[0].instance_id,1)
        self.assertFalse(s.player(0).board[0].can_attack)
        self.assertEqual(sum(c.card_id=="alarm_o_bot" for c in s.player(0).hand.cards),1)
        # One normal turn-start draw from an empty deck, no battlecry fatigue.
        self.assertEqual(s.player(0).fatigue,1)
