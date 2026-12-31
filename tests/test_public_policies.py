import random
import unittest
from src.actions.action import AttackAction,PlayCardAction
from src.core.snapshot import state_snapshot
from src.engine.legal_actions import LegalActionGenerator
from src.agent_api.action_codec import ActionCodec
from src.agent_api.observation import ObservationBuilder
from src.ai_agent.policies import heuristic_policy,random_policy
from src.agent_api.self_play import run_policy_match
from test_adjacent_battlecries import card,fixture


class PublicPolicyTests(unittest.TestCase):
    def test_policy_takes_lethal_attack_without_viewing_private_zones(self):
        s=fixture("wisp","chillwind_yeti")
        s.player(0).board[0].can_attack=True
        s.player(1).hero.hp=4
        s.player(1).hand.add(card("fireball",40))
        codec=ActionCodec()
        obs=ObservationBuilder.build(state_snapshot(s),0)
        ids=codec.legal_ids(LegalActionGenerator().get_legal_actions(s,0),obs)
        action=codec.decode(heuristic_policy(obs,ids,random.Random(7)),obs)
        self.assertEqual(action,AttackAction(0,"hero"))
        s.player(1).hand.cards[0]=card("wisp",40)
        changed=ObservationBuilder.build(state_snapshot(s),0)
        self.assertEqual(obs,changed)
        self.assertEqual(heuristic_policy(obs,ids,random.Random(7)),heuristic_policy(changed,ids,random.Random(7)))

    def test_policy_match_is_reproducible(self):
        args=dict(seed=7,player_classes=("MAGE","WARRIOR"),max_steps=500,verify_codec=True,policies=(heuristic_policy,random_policy))
        first=run_policy_match(**args)
        self.assertEqual(first,run_policy_match(**args))
        self.assertTrue(first.terminated)

    def test_illegal_policy_action_rejected(self):
        def bad(obs,ids,rng):
            return -1
        with self.assertRaisesRegex(RuntimeError,"illegal action"):
            run_policy_match(seed=7,policies=(bad,bad),max_steps=5)
