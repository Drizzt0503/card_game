import unittest
from src.actions.action import PlayCardAction,EndTurnAction
from src.cards.tokens import TOKEN_DEFINITIONS
from src.cards.card_registry import CARD_REGISTRY
from src.engine.game_engine import GameEngine
from src.agent_api.vocabulary_v1 import CARD_IDS,VOCABULARY_REVISION
from tools.audit_classic_tokens import REFERENCE_IDS
from test_adjacent_battlecries import fixture


class TokenAccuracyTests(unittest.TestCase):
    def test_token_pool_has_distinct_ids_and_complete_reference_mapping(self):
        self.assertEqual(set(REFERENCE_IDS),set(TOKEN_DEFINITIONS))
        self.assertFalse(set(TOKEN_DEFINITIONS)&set(CARD_REGISTRY))
        self.assertEqual(VOCABULARY_REVISION,2)
        self.assertEqual(CARD_IDS[-2:],("mirror_image_token","murloc_scout"))

    def test_tidehunter_summons_one_one_scout_not_raider(self):
        s=fixture("murloc_tidehunter")
        GameEngine().apply_action(s,PlayCardAction(0))
        m=s.player(0).board[-1]
        self.assertEqual((m.card_id,m.attack,m.hp),("murloc_scout",1,1))
        self.assertEqual(TOKEN_DEFINITIONS[m.card_id].cost,0)

    def test_polymorph_sheep_is_zero_cost_beast(self):
        self.assertEqual((TOKEN_DEFINITIONS["sheep"].cost,TOKEN_DEFINITIONS["sheep"].tribe),(0,"BEAST"))

    def test_mindgames_empty_fallback_dies_at_turn_end(self):
        s=fixture("mindgames")
        g=GameEngine()
        g.apply_action(s,PlayCardAction(0))
        self.assertEqual(s.player(0).board[-1].card_id,"shadow_of_nothing")
        g.apply_action(s,EndTurnAction())
        self.assertNotIn("shadow_of_nothing",[m.card_id for m in s.player(0).board])
