import unittest
from dataclasses import asdict

from src.actions.action import PlayCardAction
from src.cards.card_registry import CARD_REGISTRY
from src.cards.classic_weapons import WEAPON_PROFILES
from src.core.snapshot import state_snapshot
from src.domain.card import CardInstance
from src.domain.deck import Deck
from src.domain.game_state import GameState
from src.domain.hero import Hero
from src.domain.player_state import PlayerState
from src.engine.game_engine import GameEngine
from src.targeting.target import TargetKind, TargetRef
from src.agent_api.observation import ObservationBuilder
from tools.audit_classic_catalog import audit


class ClassicWeaponStatsTests(unittest.TestCase):
    def test_printed_weapon_metadata_matches_equipped_and_observed_stats(self):
        expected = {
            "fiery_war_axe": (3, 2), "arcanite_reaper": (5, 2),
            "lights_justice": (1, 4), "truesilver_champion": (4, 2),
            "assassins_blade": (3, 4), "stormforged_axe": (2, 3), "doomhammer": (2, 8), "gorehowl": (7, 1), "sword_of_justice": (1, 5), "eaglehorn_bow": (3, 2), "gladiators_longbow": (5, 2), "perditions_blade": (2, 2),
        }
        self.assertEqual(set(WEAPON_PROFILES), set(expected))
        for card_id, stats in expected.items():
            with self.subTest(card_id=card_id):
                state = GameState([
                    PlayerState(0, "A", Hero(), Deck(), "SHAMAN", mana=10),
                    PlayerState(1, "B", Hero(), Deck(), "MAGE"),
                ])
                state.current_player.hand.add(CardInstance(1, CARD_REGISTRY[card_id]))
                hand = ObservationBuilder.build(state_snapshot(state), 0).hand[0]
                self.assertEqual((hand.attack, hand.durability), stats)
                target = TargetRef(TargetKind.HERO, 1) if card_id == "perditions_blade" else None
                GameEngine().apply_action(state, PlayCardAction(0, target))
                weapon = state.current_player.hero.weapon
                self.assertEqual((weapon.attack, weapon.durability), stats)
                self.assertEqual(state.current_player.overload_pending, {"stormforged_axe": 1, "doomhammer": 2}.get(card_id, 0))

    def test_audit_checks_weapon_durability_and_overload(self):
        definition = CARD_REGISTRY["stormforged_axe"]
        ref = [{"id": "VAN_TEST", "name": "Stormforged Axe", "collectible": True,
                "set": "VANILLA", "type": "WEAPON", "cost": 2, "attack": 2,
                "durability": 1, "cardClass": "SHAMAN", "rarity": "COMMON", "overload": 0}]
        result = audit([asdict(definition)], ref)
        self.assertEqual({d["field"] for d in result["differences"]}, {"durability", "overload"})
