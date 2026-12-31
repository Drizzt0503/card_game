import random
import unittest
from dataclasses import replace
from src.domain.card import CardInstance
from src.domain.player_state import PlayerState
from src.domain.deck import Deck
from src.domain.hand import Hand
from src.domain.hero import Hero
from src.domain.minion import Minion
from src.domain.game_state import GameState
from src.engine.game_engine import GameEngine
from src.engine.legal_actions import LegalActionGenerator
from src.agent_api.observation import ObservationBuilder
from src.core.snapshot import state_snapshot
from src.agent_api.action_codec import ActionCodec
from src.ai_agent.rule_based.ai_v2 import ai_v2, public_hypothesis, CATALOG, UNKNOWN
from src.agent_api.self_play import run_policy_match
from src.ai_agent.policies import heuristic_policy, POLICIES
from src.cards.classic_presets import preset_decks
from src.actions.action import EndTurnAction
from src.cli.main import parse_args


def make(cls,cards,mana,hp,board=(),enemy_board=(),ownhp=30,ecls="WARRIOR"):
    def inst(i,c):return CardInstance(i,CATALOG[c])
    def m(i,c):return Minion.from_card(inst(i,c),can_attack=True)
    return GameState([PlayerState(0,"A",Hero(hp=ownhp),Deck([inst(100+i,"wisp") for i in range(10)]),cls,
                                  Hand([inst(i+1,c) for i,c in enumerate(cards)]),[m(20+i,c) for i,c in enumerate(board)],mana,mana),
                      PlayerState(1,"B",Hero(hp=hp),Deck([inst(200+i,"wisp") for i in range(10)]),ecls,
                                  board=[m(40+i,c) for i,c in enumerate(enemy_board)],max_mana=mana)],turn_number=15)


def play_turn(state):
    eng=GameEngine(random.Random(3));rng=random.Random(3);codec=ActionCodec()
    actions=[]
    for _ in range(30):
        if state.game_over or state.current_player_id!=0:break
        obs=ObservationBuilder.build(state_snapshot(state),0)
        legal=codec.legal_ids(LegalActionGenerator().get_legal_actions(state,0),obs)
        before=state_snapshot(state)
        ai=ai_v2(obs,legal,rng)
        assert ai in legal and state_snapshot(state)==before
        a=codec.decode(ai,obs);actions.append(a);eng.apply_action(state,a)
    return actions


class AiV2Tests(unittest.TestCase):
    def test_force_roar_14_damage(self):
        s=make("DRUID",["force_of_nature","savage_roar"],9,14)
        play_turn(s);self.assertEqual(s.winner_id,0)
    def test_frostbolt_ice_lance(self):
        s=make("MAGE",["frostbolt","ice_lance"],3,7)
        play_turn(s);self.assertEqual(s.winner_id,0)
    def test_leeroy_shadowstep(self):
        s=make("ROGUE",["leeroy_jenkins","shadowstep"],6,12)
        play_turn(s);self.assertEqual(s.winner_id,0)
    def test_remove_taunt_before_face(self):
        s=make("MAGE",["fireball"],4,8,("chillwind_yeti","chillwind_yeti"),("senjin_shieldmasta",))
        play_turn(s);self.assertEqual(s.winner_id,0)
    def test_equality_consecration_emergency(self):
        s=make("PALADIN",["equality","consecration"],6,30,(),("boulderfist_ogre","boulderfist_ogre"),ownhp=8)
        play_turn(s);self.assertEqual(len(s.players[1].board),0);self.assertTrue(s.players[0].hero.alive)
    def test_hidden_cards_not_reconstructed(self):
        s=make("DRUID",["force_of_nature","savage_roar"],9,14)
        s.players[1].hand.cards=[CardInstance(301,CATALOG["execute"])]
        o=ObservationBuilder.build(state_snapshot(s),0)
        ids=ActionCodec().legal_ids(LegalActionGenerator().get_legal_actions(s,0),o)
        a=ai_v2(o,ids,random.Random(7))
        s.players[1].hand.cards=[CardInstance(302,CATALOG["ragnaros_the_firelord"])]
        s.players[0].deck.cards.reverse();s.players[1].deck.cards.reverse()
        o2=ObservationBuilder.build(state_snapshot(s),0)
        self.assertEqual(o,o2);self.assertEqual(a,ai_v2(o2,ids,random.Random(7)))
        h=public_hypothesis(o)
        self.assertTrue(all(c.definition is UNKNOWN for p in h.players for c in p.deck.cards))
        self.assertTrue(all(c.definition is UNKNOWN for c in h.players[1].hand.cards))
    def test_enemy_secret_identity_hidden(self):
        s=make("MAGE",["fireball"],4,6,ecls="MAGE")
        s.players[1].secrets=[CardInstance(300,CATALOG["ice_block"])]
        o=ObservationBuilder.build(state_snapshot(s),0)
        s.players[1].secrets=[CardInstance(300,CATALOG["counterspell"])]
        self.assertEqual(o,ObservationBuilder.build(state_snapshot(s),0))
        self.assertFalse(public_hypothesis(o).players[1].secrets)
    def test_cli_and_registry(self):
        self.assertEqual(parse_args(["--ai-policy","ai_v2"]).ai_policy,"ai_v2")
        self.assertEqual(parse_args([]).ai_policy,"heuristic")
        self.assertIn("ai_v2",POLICIES)
        self.assertIs(POLICIES["tactical"],POLICIES["ai_v2"])
    def test_reproducible_full_game(self):
        cls=("DRUID","ROGUE")
        opts=dict(seed=27,player_classes=cls,deck_lists=preset_decks(cls),
                  policies=(POLICIES['ai_v2'],heuristic_policy),verify_codec=True,max_steps=600)
        a=run_policy_match(**opts);b=run_policy_match(**opts)
        self.assertEqual(a,b);self.assertTrue(a.terminated);self.assertFalse(a.truncated)


if __name__=="__main__":unittest.main()
