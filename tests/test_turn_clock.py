import unittest
from unittest.mock import patch
from src.actions.action import PlayCardAction
from src.cli.turn_clock import TurnClock,TurnTimeout
from src.cli.input_handler import read_action
from src.core.snapshot import state_snapshot
from src.effects.effect import SummonEffect,DestroyEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.agent_api.observation import ObservationBuilder
from test_adjacent_battlecries import card,fixture


class TurnClockTests(unittest.TestCase):
    def test_nozdormu_public_effect_silence_and_death(self):
        s=fixture("nozdormu")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual(s.turn_time_limit_seconds,15)
        self.assertEqual(ObservationBuilder.build(state_snapshot(s),1).turn_time_limit_seconds,15)
        r=EffectResolver()
        r.resolve(s,[SummonEffect(1,card("nozdormu",20)),SilenceEffect(0,1)])
        self.assertEqual(s.turn_time_limit_seconds,15)
        r.resolve(s,[DestroyEffect(1,20)])
        self.assertIsNone(s.turn_time_limit_seconds)

    def test_clock_does_not_reset_per_action(self):
        now=[0.0]
        c=TurnClock(lambda:now[0])
        c.sync(1,15)
        now[0]=9
        c.sync(1,15)
        self.assertEqual(c.remaining(),6)
        now[0]=15
        with self.assertRaises(TurnTimeout):
            c.read("action")
        c.sync(2,15)
        self.assertEqual(c.remaining(),15)
        c.sync(2,None)
        self.assertIsNone(c.remaining())

    def test_terminal_injection_applies_to_nested_prompt(self):
        s=fixture("wisp")
        responses=iter(("1","1","0"))
        action=read_action(s,read=lambda prompt:next(responses))
        self.assertEqual(action,PlayCardAction(0,position=0))

    def test_rl_action_not_wall_clock_dependent(self):
        s=fixture("nozdormu")
        with patch("time.monotonic",side_effect=AssertionError("core reads clock")):
            GameEngine().apply_action(s,PlayCardAction(0))
            self.assertEqual(s.turn_time_limit_seconds,15)
