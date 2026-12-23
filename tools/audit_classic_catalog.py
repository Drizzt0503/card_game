"""Offline comparison against an explicitly supplied HearthstoneJSON build.

Does not download or reproduce card art/text. Run from repository root:
python -m tools.audit_classic_catalog /path/to/cards.collectible.json
"""
import argparse
import json
import re
from dataclasses import asdict
from pathlib import Path

from src.cards.card_registry import CARD_REGISTRY

KEYWORDS = frozenset({"charge", "taunt", "divine_shield", "windfury", "stealth", "cannot_attack", "cant_be_targeted_by_spells", "cant_be_targeted_by_hero_powers"})


def normalized_id(name: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "_", name.lower().replace("'", "")).strip("_")
    return {"si_7_agent": "si7_agent"}.get(normalized, normalized)


def audit(local_cards, reference_cards):
    reference = {
        normalized_id(c["name"]): c for c in reference_cards
        if c.get("set") == "VANILLA" and c.get("collectible")
        and c.get("type") in {"MINION", "SPELL", "WEAPON"}
    }
    local = {c["card_id"]: c for c in local_cards if c["collectible"]}
    matches = sorted(local.keys() & reference.keys())
    differences = []
    for card_id in matches:
        actual, expected = local[card_id], reference[card_id]
        checks = {
            "cost": (actual["cost"], expected.get("cost", 0)),
            "tribe": (actual["tribe"], expected.get("race")),
            "card_class": (actual["card_class"], expected["cardClass"]),
            "card_type": (actual["card_type"], expected["type"]),
            "rarity": ("FREE" if actual["rarity"] == "BASIC" else actual["rarity"], expected["rarity"]),
            "spell_power": (actual["spell_power"], expected.get("spellDamage", 0)),
            "initial_statuses": (
                sorted(set(actual["initial_statuses"]) & KEYWORDS),
                sorted(set("cannot_attack" if tag == "CANT_ATTACK" else tag.lower() for tag in expected.get("mechanics", [])) & KEYWORDS),
            ),
        }
        if expected["type"] == "MINION":
            checks.update(attack=(actual["attack"], expected.get("attack", 0)),
                          health=(actual["health"], expected.get("health", 0)))
        elif expected["type"] == "WEAPON":
            checks.update(attack=(actual["attack"], expected.get("attack", 0)),
                          durability=(actual.get("durability", 0), expected.get("durability", 0)))
        checks["overload"] = (actual.get("overload", 0), expected.get("overload", 0))
        for field, (value, reference_value) in checks.items():
            if value != reference_value:
                differences.append({
                    "card_id": card_id, "reference_id": expected["id"],
                    "field": field, "actual": value, "expected": reference_value,
                })
    return {
        "local_collectible": len(local),
        "reference_collectible": len(reference),
        "matched": len(matches),
        "unmatched_local": sorted(local.keys() - reference.keys()),
        "missing_reference_ids": sorted(reference[k]["id"] for k in reference.keys() - local.keys()),
        "differences": differences,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Local HearthstoneJSON cards.collectible.json")
    args = parser.parse_args()
    result = audit([asdict(card) for card in CARD_REGISTRY.values()],
                   json.loads(args.reference.read_text(encoding="utf-8")))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
