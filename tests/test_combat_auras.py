import unittest

from src.actions.action import PlayCardAction,AttackAction
from src.domain.weapon import Weapon
from src.effects.effect import DamageEffect,HealEffect,SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


class CombatAuraTests(unittest.TestCase):
    def test_smith_weapon_aura_updates_on_damage_heal_and_silence(self):
        s=fixture("wisp","spiteful_smith")
        s.player(0).hero.weapon=Weapon("test","Test",2,2)
        r=EffectResolver()
        r.resolve(s,[DamageEffect(0,1,target_kind="minion",target_id=10)])
        self.assertEqual((s.player(0).hero.weapon.attack,s.player(0).hero.attack),(2,4))
        r.resolve(s,[HealEffect(0,1,"minion",10)])
        self.assertEqual(s.player(0).hero.attack,2)
        r.resolve(s,[DamageEffect(0,1,target_kind="minion",target_id=10),SilenceEffect(0,10)])
        self.assertEqual(s.player(0).hero.attack,2)

    def test_negative_gorehowl_attack_clamps_only_displayed_value(self):
        s=fixture("wisp","spiteful_smith")
        s.player(0).hero.weapon=Weapon("gorehowl","Gorehowl",-1,1,attack_loss_on_minion=True)
        r=EffectResolver()
        r.resolve(s,[DamageEffect(0,1,target_kind="minion",target_id=10)])
        self.assertEqual(s.player(0).hero.attack,1)
        r.resolve(s,[HealEffect(0,1,"minion",10)])
        self.assertEqual(s.player(0).hero.attack,0)
        self.assertIsNotNone(s.player(0).hero.weapon)

    def test_wisdom_draws_for_caster_stacks_and_no_retaliation_trigger(self):
        s=fixture("blessing_of_wisdom","chillwind_yeti")
        s.player(0).hand.add(card("blessing_of_wisdom",2))
        s.player(0).deck.cards.extend([card("wisp",30),card("wisp",31)])
        g=GameEngine()
        for _ in range(2):
            g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,0,10)))
        s.player(0).board[0].can_attack=True
        g.apply_action(s,AttackAction(0,"hero"))
        self.assertEqual(len(s.player(0).hand),2)

    def test_wisdom_does_not_trigger_if_freezing_trap_returns_attacker(self):
        s=fixture("blessing_of_wisdom","chillwind_yeti")
        s.player(1).secrets.append(card("freezing_trap",20))
        s.player(0).deck.cards.append(card("wisp",30))
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,0,10)))
        s.player(0).board[0].can_attack=True
        g.apply_action(s,AttackAction(0,"hero"))
        self.assertEqual(len(s.player(0).deck.cards),1)
        self.assertEqual(s.player(0).hand.cards[0].card_id,"chillwind_yeti")
