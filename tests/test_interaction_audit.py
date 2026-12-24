import unittest
from tools.audit_interactions import audit_interactions


class InteractionAuditTests(unittest.TestCase):
    def test_trigger_heavy_scenarios_replay(self):
        cards = {"lord_jaraxxus", "brawl", "circle_of_healing", "faceless_manipulator",
                 "shadow_madness", "tracking", "fireball", "power_overwhelming"}
        scenarios = ("death_wave", "spell_wave", "secrets", "damage_floor")
        a = audit_interactions(seed=29, sample=2, card_ids=cards, scenarios=scenarios)
        self.assertEqual(a["definitions"], len(cards))
        self.assertEqual(a["fixtures"], len(cards) * len(scenarios))
        self.assertEqual(a["failures"], [])
        self.assertGreater(a["action_types"]["AttackAction"], 0)
        self.assertGreater(a["action_types"]["EndTurnAction"], 0)
        self.assertEqual(a, audit_interactions(seed=29, sample=2, card_ids=cards, scenarios=scenarios))
