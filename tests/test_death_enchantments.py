import unittest

from src.actions.action import PlayCardAction
from src.core.snapshot import state_snapshot
from src.effects.composite import CompositeEffect
from src.effects.effect import BuffEffect, DestroyEffect, SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind, TargetRef
from test_adjacent_battlecries import card, fixture


class DeathEnchantmentsTests(unittest.TestCase):
    def test_ancestral_spirit_resummons_clean_card_in_place(self):
        state=fixture("ancestral_spirit","chillwind_yeti")
        r=EffectResolver()
        r.resolve(state,[BuffEffect(0,"minion",10,attack=4,health=4)])
        GameEngine().apply_action(state,PlayCardAction(0,TargetRef(TargetKind.MINION,0,10)))
        self.assertIn("deathrattle_resummon_self",state_snapshot(state).players[0].board[0].trigger_ids)
        r.resolve(state,[DestroyEffect(0,10)])
        m=state.player(0).board[0]
        self.assertEqual((m.card_id,m.attack,m.hp),("chillwind_yeti",4,5))
        self.assertNotEqual(m.instance_id,10)
        self.assertNotIn("deathrattle_resummon_self",m.trigger_ids)

    def test_soul_of_forest_stacks_and_silence_removes(self):
        state=fixture("soul_of_the_forest")
        state.player(0).hand.add(card("soul_of_the_forest",33))
        engine=GameEngine()
        engine.apply_action(state,PlayCardAction(0))
        engine.apply_action(state,PlayCardAction(0))
        r=EffectResolver()
        r.resolve(state,[SilenceEffect(0,11),DestroyEffect(0,11),DestroyEffect(0,10)])
        self.assertEqual([m.card_id for m in state.player(0).board],["forest_treant","forest_treant"])

    def test_batch_position_uses_original_slots_even_reverse_summon_order(self):
        state=fixture("wisp")
        r=EffectResolver()
        r.resolve(state,[SummonEffect(0,card("cairne_bloodhoof",30),1),
                         SummonEffect(0,card("harvest_golem",31),0)])
        # Cairne is older in summon order but was to the right of the golem.
        r.resolve(state,[CompositeEffect([DestroyEffect(0,31),DestroyEffect(0,30)])])
        self.assertEqual([m.card_id for m in state.player(0).board],
                         ["damaged_golem","wisp","baine_bloodhoof","wisp"])

    def test_soul_does_not_buff_later_summons(self):
        state=fixture("soul_of_the_forest")
        GameEngine().apply_action(state,PlayCardAction(0))
        r=EffectResolver()
        r.resolve(state,[SummonEffect(0,card("wisp",40)),DestroyEffect(0,40)])
        self.assertEqual(len(state.player(0).board),2)
