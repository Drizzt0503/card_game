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

    def test_corrected_classic_race_and_rarity(self):
        tribes = {
            "magma_rager": None, "razorfen_hunter": None,
            "silverback_patriarch": "BEAST", "tundra_rhino": "BEAST",
            "voidwalker": "DEMON", "felguard": "DEMON", "dread_infernal": "DEMON",
        }
        for card_id, expected in tribes.items():
            self.assertEqual(CARD_REGISTRY[card_id].tribe, expected, card_id)
        for card_id in ("eviscerate", "lightning_bolt", "battle_rage", "divine_spirit",
                        "blood_imp", "northshire_cleric", "vanish"):
            self.assertEqual(CARD_REGISTRY[card_id].rarity, "COMMON", card_id)
        for card_id in ("feral_spirit", "holy_fire", "felguard"):
            self.assertEqual(CARD_REGISTRY[card_id].rarity, "RARE", card_id)

    def test_card_json_matches_runtime_definitions(self):
        import json
        from pathlib import Path
        path = Path(__file__).resolve().parents[1] / "data" / "cards.json"
        rows = {row["card_id"]: row for row in json.loads(path.read_text(encoding="utf-8"))}
        self.assertEqual(set(rows), set(CARD_REGISTRY))
        for card_id, card in CARD_REGISTRY.items():
            actual = rows[card_id]
            for field, expected in asdict(card).items():
                value = actual.get(field, 0 if field in {"overload", "durability"} else [] if field == "choice_modes" else None)
                self.assertEqual(value, list(expected) if isinstance(expected, tuple) else expected,
                                 f"{card_id}: {field}")
