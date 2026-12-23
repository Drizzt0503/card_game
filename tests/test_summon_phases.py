import random
import unittest
from src.actions.action import PlayCardAction
from src.domain.weapon import Weapon
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


class SummonPhasesTests(unittest.TestCase):
    def test_battlecry_before_knife_juggler(self):
        s=fixture("elven_archer","knife_juggler")
        EffectResolver().resolve(s,[SummonEffect(1,card("wisp",20))])
        initial_hp=s.player(1).hero.hp
        result=GameEngine(random.Random(1)).apply_action_with_events(s,PlayCardAction(0,TargetRef(TargetKind.MINION,1,20)))
        damage=[e for e in result.events if e.event_type=="damage_dealt"]
        self.assertEqual([(e.source_id,e.target_id) for e in damage],[(1,20),(10,None)])
        self.assertEqual(s.player(1).hero.hp,initial_hp-1)

    def test_mirror_entity_copies_before_sword_of_justice(self):
        s=fixture("novice_engineer")
        s.player(0).hero.weapon=Weapon("sword_of_justice","Sword of Justice",1,5)
        s.player(1).secrets.append(card("mirror_entity",20))
        GameEngine().apply_action(s,PlayCardAction(0))
        mine=s.player(0).board[-1]
        enemy=s.player(1).board[-1]
        self.assertEqual((mine.attack,mine.hp),(2,2))
        self.assertEqual((enemy.attack,enemy.hp),(1,1))
        self.assertEqual(s.player(0).hero.weapon.durability,4)

    def test_snipe_can_kill_before_sword_buff(self):
        s=fixture("senjin_shieldmasta")
        # Repentance puts it at one Health before Sword; Snipe destroys it.
        s.player(0).hero.weapon=Weapon("sword_of_justice","Sword of Justice",1,5)
        s.player(1).secrets.extend([card("repentance",20),card("snipe",21)])
        GameEngine().apply_action(s,PlayCardAction(0))
        self.assertNotIn(1,[m.instance_id for m in s.player(0).board])
        self.assertEqual(s.player(0).hero.weapon.durability,5)

    def test_classic_warsong_uses_pre_battlecry_attack(self):
        s=fixture("bloodsail_raider","warsong_commander")
        s.player(0).hero.weapon=Weapon("test","Test",4,2)
        GameEngine().apply_action(s,PlayCardAction(0))
        m=s.player(0).board[-1]
        self.assertEqual(m.attack,6)
        self.assertTrue(m.can_attack)
