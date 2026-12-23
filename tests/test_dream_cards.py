import random
import unittest
from src.actions.action import PlayCardAction,EndTurnAction
from src.cards.tokens import TOKEN_DEFINITIONS
from src.cards.classic_dream_cards import DREAM_TOKEN_IDS
from src.domain.card import CardInstance
from src.effects.effect import SummonEffect
from src.effects.silence import SilenceEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


def make_token_state(name):
    s=fixture("wisp","ysera")
    s.player(0).hand.cards[0]=CardInstance(1,TOKEN_DEFINITIONS[name])
    return s


class DreamTests(unittest.TestCase):
    def test_ysera_draw_seeded_only_on_own_end_turn(self):
        s=fixture("wisp","ysera")
        g=GameEngine(rng=random.Random(2))
        g.apply_action(s,EndTurnAction())
        self.assertIn(s.player(0).hand.cards[-1].card_id,DREAM_TOKEN_IDS)
        self.assertEqual(len(s.player(0).hand),2)
        g.apply_action(s,EndTurnAction())
        self.assertEqual(len(s.player(0).hand),2)

    def test_ysera_awakens_excludes_both_yseras(self):
        s=make_token_state("ysera_awakens")
        EffectResolver().resolve(s,[SummonEffect(1,card("ysera",20))])
        GameEngine().apply_action(s,PlayCardAction(0))
        self.assertEqual([m.card_id for m in s.player(0).board],["ysera"])
        self.assertEqual(s.player(1).board[0].hp,12)
        self.assertEqual([p.hero.hp for p in s.players],[25,25])

    def test_nightmare_dies_next_caster_turn_and_silence_cancels(self):
        for silence in (False,True):
            s=make_token_state("nightmare")
            EffectResolver().resolve(s,[SummonEffect(1,card("wisp",20))])
            g=GameEngine()
            g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,1,20)))
            self.assertEqual(s.player(1).board[0].hp,6)
            g.apply_action(s,EndTurnAction())
            self.assertEqual(len(s.player(1).board),1)
            if silence:
                EffectResolver().resolve(s,[SilenceEffect(1,20)])
            g.apply_action(s,EndTurnAction())
            self.assertEqual(len(s.player(1).board),int(silence))

    def test_dream_bounces_and_minion_tokens_are_playable(self):
        s=make_token_state("dream")
        GameEngine().apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,0,11)))
        self.assertEqual(s.player(0).hand.cards[0].card_id,"wisp")
        for name in ("laughing_sister","emerald_drake"):
            s=make_token_state(name)
            GameEngine().apply_action(s,PlayCardAction(0))
            self.assertEqual(s.player(0).board[-1].card_id,name)
