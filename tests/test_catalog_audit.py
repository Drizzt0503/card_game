import unittest
from dataclasses import asdict

from src.cards.card_registry import CARD_REGISTRY
from tools.audit_classic_catalog import audit, normalized_id


class CatalogAuditTests(unittest.TestCase):
    def test_normalizes_apostrophes_and_punctuation(self):
        self.assertEqual(normalized_id("Hunter's Mark"), "hunters_mark")
        self.assertEqual(normalized_id("Power Word: Shield"), "power_word_shield")

    def test_audit_distinguishes_metadata_mismatch_from_missing_card(self):
        local = [asdict(CARD_REGISTRY["chillwind_yeti"]), asdict(CARD_REGISTRY["the_coin"])]
        ref = [
            {"id": "VAN_YETI", "name": "Chillwind Yeti", "collectible": True, "set": "VANILLA",
             "type": "MINION", "cost": 4, "attack": 4, "health": 5, "cardClass": "NEUTRAL",
             "rarity": "FREE", "race": "BEAST"},
            {"id": "VAN_MISSING", "name": "Missing", "collectible": True, "set": "VANILLA",
             "type": "MINION", "cost": 1, "attack": 1, "health": 1, "cardClass": "NEUTRAL",
             "rarity": "FREE"},
            {"id": "CORE_IGNORED", "name": "Other", "collectible": True, "set": "CORE", "type": "MINION"},
        ]
        result = audit(local, ref)
        self.assertEqual((result["local_collectible"], result["reference_collectible"], result["matched"]),
                         (1, 2, 1))
        self.assertEqual(result["missing_reference_ids"], ["VAN_MISSING"])
        self.assertEqual(result["differences"], [{
            "card_id": "chillwind_yeti", "reference_id": "VAN_YETI",
            "field": "tribe", "actual": None, "expected": "BEAST",
        }])
