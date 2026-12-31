import unittest
from dataclasses import replace
from src.core import GameConfig
from src.agent_api.replay import record_random_match,record_to_json,record_from_json,verify_replay,ReplayMismatch


class ReplayTests(unittest.TestCase):
    def test_roundtrip_truncated_record_and_verify(self):
        record=record_random_match(GameConfig(seed=8),max_steps=15)
        self.assertEqual(record,record_from_json(record_to_json(record)))
        result=verify_replay(record)
        self.assertTrue(result.truncated)
        self.assertEqual(result.rewards,(0,0))

    def test_changed_step_digest_identifies_first_mismatch(self):
        record=record_random_match(GameConfig(seed=9),max_steps=10)
        broken=replace(record,steps=(replace(record.steps[0],events="bad"),*record.steps[1:]))
        with self.assertRaisesRegex(ReplayMismatch,"Step 1.*events"):
            verify_replay(broken)

    def test_wrong_catalog_and_incomplete_record_rejected(self):
        record=record_random_match(GameConfig(seed=10),max_steps=5)
        with self.assertRaisesRegex(ReplayMismatch,"catalog"):
            verify_replay(replace(record,catalog_fingerprint="bad"))
        with self.assertRaisesRegex(ReplayMismatch,"before the episode"):
            verify_replay(replace(record,steps=record.steps[:-1]))
