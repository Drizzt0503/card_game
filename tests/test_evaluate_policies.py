import unittest

from tools.evaluate_policies import evaluate


class EvaluationTests(unittest.TestCase):
    def test_pairs_reverse_policies_without_changing_class_or_seed(self):
        report = evaluate(pairs=3, seed=7, max_steps=4)
        self.assertEqual(report, evaluate(pairs=3, seed=7, max_steps=4))
        self.assertEqual(report["summary"]["truncated"], 6)
        self.assertIsNone(report["summary"]["a_win_rate_completed"])
        self.assertEqual(report["total_steps"], 24)
        for a, b in zip(report["matches"][::2], report["matches"][1::2]):
            self.assertEqual((a["seed"], a["classes"]), (b["seed"], b["classes"]))
            self.assertEqual((a["a_seat"], b["a_seat"]), (0, 1))

    def test_same_policy_swapped_seat_has_complementary_wins(self):
        report = evaluate("random", "random", pairs=2, seed=11)
        summary = report["summary"]
        self.assertEqual(summary["a_win"], summary["b_win"])
        self.assertEqual(summary["games"], 4)
        self.assertEqual(summary["truncated"], 0)
