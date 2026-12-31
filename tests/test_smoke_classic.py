import unittest

from tools.smoke_classic import smoke_matches


class SmokeClassicTests(unittest.TestCase):
    def test_small_bounded_suite_reports_truncations_separately(self):
        first = smoke_matches(games=3, seed=1, max_steps=2)
        second = smoke_matches(games=3, seed=1, max_steps=2)
        self.assertEqual(first, second)
        self.assertEqual((first["terminated"], first["truncated"], first["failed"], first["total_steps"]),
                         (0, 3, 0, 6))

    def test_full_match_with_codec_checks(self):
        result = smoke_matches(games=1, seed=7, max_steps=500)
        self.assertEqual((result["terminated"], result["truncated"], result["failed"]), (1, 0, 0))
