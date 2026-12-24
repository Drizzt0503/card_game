import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from src.core import GameConfig


@unittest.skipUnless(all(find_spec(name) for name in ("numpy", "gymnasium")),
                     "optional requirements-rl.txt not installed")
class OfflineDatasetTests(unittest.TestCase):
    def test_seeded_archive_roundtrip_and_provenance(self):
        import numpy as np
        from src.rl.dataset import build_dataset, save_dataset, load_dataset
        from src.cards.classic_presets import preset_decks
        pair = ("ROGUE", "HUNTER")
        configs = [GameConfig(seed=3), GameConfig(seed=4, player_classes=pair, deck_lists=preset_decks(pair))]
        data = build_dataset(configs, max_steps=40)
        repeated = build_dataset(configs, max_steps=40)
        self.assertEqual(data.metadata, repeated.metadata)
        for key in data.arrays:
            self.assertTrue(np.array_equal(data.arrays[key], repeated.arrays[key]))
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "rollouts.npz"
            save_dataset(file, data)
            loaded = load_dataset(file)
            self.assertEqual(loaded.metadata, data.metadata)
            for key in data.arrays:
                self.assertTrue(np.array_equal(data.arrays[key], loaded.arrays[key]))
            with self.assertRaises(FileExistsError):
                save_dataset(file, data)
        self.assertGreater(len(data.arrays["actions"]), 0)

    def test_one_action_truncation_and_reject_masked_action(self):
        from src.rl.dataset import build_dataset, validate_dataset, OfflineDataset
        data = build_dataset([GameConfig(seed=7)], max_steps=1)
        self.assertEqual(int(data.arrays["truncated"].sum()), 1)
        self.assertFalse(data.arrays["next_action_masks"].any())
        changed = {k: v.copy() for k, v in data.arrays.items()}
        changed["action_masks"][0, changed["actions"][0]] = 0
        with self.assertRaisesRegex(ValueError, "masked-out"):
            validate_dataset(OfflineDataset(data.metadata, changed))
        incompatible = dict(data.metadata, action_space_version=-1)
        with self.assertRaisesRegex(ValueError, "schema"):
            validate_dataset(OfflineDataset(incompatible, data.arrays))
