import unittest
from tools.audit_playability import audit_playability
from src.cards.card_registry import CARD_REGISTRY
from src.cards.tokens import TOKEN_DEFINITIONS


class FullCatalogPlayabilityTests(unittest.TestCase):
    def test_representative_legal_play_for_every_definition_and_mode(self):
        result=audit_playability()
        self.assertEqual(result["definitions"],len(CARD_REGISTRY)+len(TOKEN_DEFINITIONS))
        self.assertEqual(result["failures"],[])
        self.assertEqual(result["passed"],result["definitions"])
        self.assertGreaterEqual(result["actions"],result["passed"])
