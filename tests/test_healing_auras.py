import unittest

from src.actions.action import PlayCardAction,AttackAction
from src.actions.hero_power import HeroPowerAction
from src.effects.effect import SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


class HealingAuraTests(unittest.TestCase):
    def test_velen_spell_power_add_then_multiply_combat_unchanged(self):
        s=fixture("holy_smite","prophet_velen","kobold_geomancer")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.HERO,1)))
        self.assertEqual(s.player(1).hero.hp,24)
        s.player(0).board[0].can_attack=True
        g.apply_action(s,AttackAction(0,"hero"))
        self.assertEqual(s.player(1).hero.hp,17)

    def test_velen_hero_power_doubles_without_spellpower(self):
        s=fixture("wisp","prophet_velen","kobold_geomancer")
        s.player(0).player_class="MAGE"
        GameEngine().apply_action(s,HeroPowerAction(TargetRef(TargetKind.HERO,1)))
        self.assertEqual(s.player(1).hero.hp,28)

    def test_auchenai_circle_batch_even_if_priest_dies_first(self):
        s=fixture("circle_of_healing","auchenai_soulpriest","chillwind_yeti")
        s.player(0).board[0].hp=4
        EffectResolver().resolve(s,[SummonEffect(1,card("chillwind_yeti",20))])
        GameEngine().apply_action(s,PlayCardAction(0))
        self.assertEqual([m.card_id for m in s.player(0).board],["chillwind_yeti"])
        self.assertEqual(s.player(0).board[0].hp,1)
        self.assertEqual(s.player(1).board[0].hp,1)

    def test_auchenai_velen_healing_spell_uses_caster_and_spellpower(self):
        s=fixture("holy_light","auchenai_soulpriest","prophet_velen")
        EffectResolver().resolve(s,[SummonEffect(0,card("kobold_geomancer",20))])
        GameEngine().apply_action(s,PlayCardAction(0,TargetRef(TargetKind.HERO,1)))
        self.assertEqual(s.player(1).hero.hp,16)

    def test_auchenai_battlecry_damage_not_multiplied_and_silence(self):
        s=fixture("voodoo_doctor","auchenai_soulpriest","prophet_velen")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.HERO,1)))
        self.assertEqual(s.player(1).hero.hp,28)
        EffectResolver().resolve(s,[SilenceEffect(0,10)])
        s.player(0).player_class="PRIEST"
        g.apply_action(s,HeroPowerAction(TargetRef(TargetKind.HERO,1)))
        self.assertEqual(s.player(1).hero.hp,30)
