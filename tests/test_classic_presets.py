import random
import unittest
from src.cards.classic_presets import CLASSIC_PRESETS,preset_decks
from src.cards.starter_decks import CLASSES,build_fixed_deck
from src.agent_api.self_play import run_policy_match
from src.ai_agent.policies import heuristic_policy,random_policy


class ClassicPresetTests(unittest.TestCase):
    def test_nine_fixed_decks_legal_and_seeded(self):
        self.assertEqual(set(CLASSIC_PRESETS),set(CLASSES))
        for hero_class,deck in CLASSIC_PRESETS.items():
            self.assertEqual(len(deck),30)
            a=build_fixed_deck(0,hero_class,deck,random.Random(9))
            b=build_fixed_deck(0,hero_class,deck,random.Random(9))
            self.assertEqual(a,b)

    def test_preset_match(self):
        classes=("DRUID","ROGUE")
        args=dict(seed=4,player_classes=classes,deck_lists=preset_decks(classes),policies=(heuristic_policy,random_policy),verify_codec=True)
        result=run_policy_match(**args)
        self.assertEqual(result,run_policy_match(**args))
        self.assertTrue(result.terminated)
