import unittest

from src.actions.action import PlayCardAction
from src.effects.combat import CombatDamageEffect
from src.effects.effect import SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef
from test_adjacent_battlecries import card, fixture


def target(owner,entity):
    return TargetRef(TargetKind.MINION,owner,entity)


class PoisonTests(unittest.TestCase):
    def test_poison_in_defender_retaliation_kills_both(self):
        state=fixture("wisp","chillwind_yeti")
        EffectResolver().resolve(state,[SummonEffect(1,card("emperor_cobra",20))])
        EffectResolver().resolve(state,[CombatDamageEffect(target(0,10),target(1,20))])
        self.assertNotIn(10,[m.instance_id for m in state.player(0).board])
        self.assertFalse(state.player(1).board)

    def test_shield_prevents_poison_and_silence_disables_it(self):
        state=fixture("wisp","emperor_cobra")
        EffectResolver().resolve(state,[SummonEffect(1,card("argent_squire",20))])
        EffectResolver().resolve(state,[CombatDamageEffect(target(0,10),target(1,20))])
        self.assertEqual(state.player(1).board[0].hp,1)
        self.assertNotIn("divine_shield",state.player(1).board[0].statuses)
        state=fixture("wisp","emperor_cobra")
        EffectResolver().resolve(state,[SilenceEffect(0,10),SummonEffect(1,card("chillwind_yeti",20))])
        EffectResolver().resolve(state,[CombatDamageEffect(target(0,10),target(1,20))])
        self.assertEqual(state.player(1).board[0].hp,3)

    def test_betrayal_poison_and_spellpower(self):
        state=fixture("betrayal","kobold_geomancer")
        EffectResolver().resolve(state,[SummonEffect(1,card(n,20+i)) for i,n in enumerate(("chillwind_yeti","emperor_cobra","argent_squire"))])
        GameEngine().apply_action(state,PlayCardAction(0,target(1,21)))
        self.assertEqual([m.instance_id for m in state.player(1).board],[21,22])
        self.assertNotIn("divine_shield",state.player(1).board[-1].statuses)

    def test_betrayal_water_elemental_freezes_neighbor_without_retaliation(self):
        state=fixture("betrayal")
        EffectResolver().resolve(state,[SummonEffect(1,card(n,20+i)) for i,n in enumerate(("water_elemental","chillwind_yeti"))])
        GameEngine().apply_action(state,PlayCardAction(0,target(1,20)))
        self.assertEqual(state.player(1).board[0].hp,6)
        self.assertEqual(state.player(1).board[1].hp,2)
        self.assertIn("frozen",state.player(1).board[1].statuses)

    def test_patient_assassin_reveals_when_dealing_damage(self):
        state=fixture("wisp","patient_assassin")
        EffectResolver().resolve(state,[SummonEffect(1,card("shieldbearer",20))])
        EffectResolver().resolve(state,[CombatDamageEffect(target(0,10),target(1,20))])
        self.assertFalse(state.player(1).board)
        self.assertNotIn("stealth",state.player(0).board[0].statuses)
