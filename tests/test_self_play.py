import json
import subprocess
import sys
import unittest

from src.agent_api.self_play import run_random_match


class SelfPlayTests(unittest.TestCase):
    def test_reproducible_match(self):
        first = run_random_match(seed=7, max_steps=500)
        second = run_random_match(seed=7, max_steps=500)
        self.assertEqual(first, second)
        self.assertTrue(first.terminated or first.truncated)
        self.assertLessEqual(first.steps, 500)
        self.assertEqual(sum(first.rewards), 0.0)

    def test_bounded_match(self):
        result = run_random_match(seed=7, max_steps=1)
        self.assertTrue(result.truncated)
        self.assertFalse(result.terminated)
        self.assertEqual(result.steps, 1)
        self.assertEqual(result.rewards, (0.0, 0.0))

    def test_terminal_json_contract(self):
        output = subprocess.check_output([
            sys.executable, "-B", "-m", "src.rl.self_play", "--seed", "9",
            "--classes", "HUNTER", "PRIEST", "--max-steps", "1", "--json",
        ], text=True)
        result = json.loads(output)
        self.assertEqual(result["seed"], 9)
        self.assertEqual(result["player_classes"], ["HUNTER", "PRIEST"])
        self.assertTrue(result["truncated"])

    def test_verbose_trace_uses_visible_event_types(self):
        lines = []
        run_random_match(seed=7, max_steps=2, trace=lines.append)
        self.assertEqual(len(lines), 2)
        self.assertIn("mulligan_completed", lines[0])
        self.assertNotIn("card_id=", lines[0])


if __name__ == "__main__":
    unittest.main()
