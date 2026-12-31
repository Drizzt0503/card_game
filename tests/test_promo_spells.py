import random
import unittest
from src.actions.action import PlayCardAction
from src.cards.tokens import TOKEN_DEFINITIONS
from src.cards.classic_promo_spells import BANE_DEMONS,HORDE_WARRIORS,POWER_CHORDS
from src.domain.card import CardInstance
from src.effects.effect import SummonEffect
from src.engine.game_engine import GameEngine
from src.engine.resolver import EffectResolver
from src.targeting.target import TargetKind,TargetRef
from test_adjacent_battlecries import card,fixture


class PromoSpellsTests(unittest.TestCase):
    def test_bane_summons_only_2014_demon_pool_on_kill(self):
        for seed in range(6):
            s=fixture("bane_of_doom")
            EffectResolver().resolve(s,[SummonEffect(1,card("wisp",20))])
            g=GameEngine(rng=random.Random(seed))
            g.apply_action(s,PlayCardAction(0,TargetRef(TargetKind.MINION,1,20)))
            self.assertIn(s.player(0).board[-1].card_id,BANE_DEMONS)
            self.assertEqual(s.player(0).hero.hp,30)
            self.assertEqual(len(s.player(1).board),0)
        s=fixture("bane_of_doom")
        GameEngine().apply_action(s,PlayCardAction(0,TargetRef(TargetKind.HERO,1)))
        self.assertEqual(len(s.player(0).board),2)

    def test_etc_gives_both_players_chords(self):
        s=fixture("elite_tauren_chieftain")
        GameEngine(rng=random.Random(8)).apply_action(s,PlayCardAction(0))
        self.assertTrue(all(p.hand.cards[0].card_id in POWER_CHORDS for p in s.players))

    def test_horde_and_murloc_summons(self):
        for key in ("power_of_the_horde","i_am_murloc"):
            s=fixture("wisp")
            s.player(0).hand.cards[0]=CardInstance(1,TOKEN_DEFINITIONS[key])
            GameEngine(rng=random.Random(4)).apply_action(s,PlayCardAction(0))
            if key=="power_of_the_horde":
                self.assertIn(s.player(0).board[-1].card_id,HORDE_WARRIORS)
            else:
                self.assertIn(len(s.player(0).board)-2,(3,4,5))
                self.assertTrue(all(m.tribe=="MURLOC" for m in s.player(0).board[2:]))

    def test_rogues_do_it_deals_damage_and_draws(self):
        s=fixture("wisp")
        s.player(0).hand.cards[0]=CardInstance(1,TOKEN_DEFINITIONS["rogues_do_it"])
        s.player(0).deck.cards.append(card("wisp",20))
        GameEngine().apply_action(s,PlayCardAction(0,TargetRef(TargetKind.HERO,1)))
        self.assertEqual(s.player(1).hero.hp,26)
        self.assertEqual(s.player(0).hand.cards[0].instance_id,20)
