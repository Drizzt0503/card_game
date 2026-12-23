import random
import unittest
from src.actions.action import PlayCardAction,EndTurnAction
from src.cards.classic_inventions import INVENTION_IDS
from src.cards.tokens import TOKEN_DEFINITIONS
from src.domain.card import CardInstance
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from test_adjacent_battlecries import card,fixture


def invention(name):
    s=fixture("wisp")
    s.player(0).board.clear()
    EffectResolver().resolve(s,[SummonEffect(0,CardInstance(30,TOKEN_DEFINITIONS[name]))])
    return s


class InventionTests(unittest.TestCase):
    def test_gelbin_generates_one_invention_next_to_source(self):
        s=fixture("gelbin_mekkatorque")
        GameEngine(rng=random.Random(2)).apply_action(s,PlayCardAction(0,position=1))
        self.assertEqual(s.player(0).board[1].card_id,"gelbin_mekkatorque")
        self.assertIn(s.player(0).board[2].card_id,INVENTION_IDS)

    def test_homing_chicken_self_destruct_draws_three(self):
        s=invention("homing_chicken")
        s.player(0).deck.cards.extend(card("wisp",40+i) for i in range(4))
        g=GameEngine()
        g.apply_action(s,EndTurnAction())
        self.assertEqual(len(s.player(0).board),1)
        g.apply_action(s,EndTurnAction())
        self.assertEqual(len(s.player(0).board),0)
        self.assertEqual(len(s.player(0).hand),5)

    def test_repair_bot_can_heal_enemy(self):
        s=invention("repair_bot")
        s.player(1).hero.hp=20
        GameEngine().apply_action(s,EndTurnAction())
        # Six healed, then enemy turn fatigue damage.
        self.assertEqual(s.player(1).hero.hp,25)

    def test_emboldener_can_choose_itself(self):
        s=invention("emboldener_3000")
        GameEngine().apply_action(s,EndTurnAction())
        self.assertEqual((s.player(0).board[0].attack,s.player(0).board[0].hp),(1,5))

    def test_poultryizer_can_transform_itself(self):
        s=invention("poultryizer")
        g=GameEngine()
        g.apply_action(s,EndTurnAction())
        g.apply_action(s,EndTurnAction())
        m=s.player(0).board[0]
        self.assertEqual((m.card_id,m.attack,m.hp,m.tribe),("invention_chicken",1,1,"BEAST"))
