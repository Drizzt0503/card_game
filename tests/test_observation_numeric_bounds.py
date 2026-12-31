import unittest
from importlib.util import find_spec

from src.core.snapshot import state_snapshot
from src.effects.effect import MultiplyHealthEffect
from src.engine.resolver import EffectResolver
from src.agent_api.action_codec import ACTION_SPACE_SIZE
from src.agent_api.observation import ObservationBuilder
from src.agent_api.observation_codec import MINION_FIELDS, ObservationCodec
from test_adjacent_battlecries import fixture


class NumericObservationBoundsTests(unittest.TestCase):
    def test_very_large_divine_spirit_chain_keeps_core_exact_and_rl_representable(self):
        state = fixture("wisp", "chillwind_yeti")
        resolver = EffectResolver()
        for _ in range(40):
            resolver.resolve(state, [MultiplyHealthEffect(0, 10, 2)])
        raw = state.player(0).board[0]
        self.assertEqual(raw.hp, 5 * 2**40)
        view = ObservationBuilder.build(state_snapshot(state), 0)
        encoded = ObservationCodec().encode(view, (False,) * ACTION_SPACE_SIZE)
        row = dict(zip(MINION_FIELDS, encoded.board[0][0]))
        self.assertEqual(row["hp"], 2**31 - 1)
        self.assertEqual(row["max_hp"], 2**31 - 1)
        self.assertEqual(row["buff_health"], 2**31 - 1)
        self.assertEqual(row["printed_health"], 5)
        self.assertEqual(raw.hp, 5 * 2**40, "Only the RL encoding is bounded")

    def test_normal_values_preserved_and_extreme_signed_values_do_not_wrap(self):
        from src.agent_api.observation_codec import _int32_row
        row = (0, 3, -9, 2000, 2**31 - 1)
        self.assertIs(_int32_row(row), row)
        self.assertEqual(_int32_row((2**50, -2**50)), (2**31 - 1, -2**31))

    @unittest.skipUnless(all(find_spec(name) for name in ("numpy", "gymnasium")),
                         "optional requirements-rl.txt not installed")
    def test_standard_flatten_accepts_extreme_features(self):
        import numpy as np
        from src.agent_api.numpy_observation import as_arrays
        from src.rl.spaces import observation_space
        state = fixture("wisp", "chillwind_yeti")
        resolver = EffectResolver()
        for _ in range(70):
            resolver.resolve(state, [MultiplyHealthEffect(0, 10, 2)])
        obs = ObservationCodec().encode(ObservationBuilder.build(state_snapshot(state), 0),
                                        (False,) * ACTION_SPACE_SIZE)
        arrays = as_arrays(obs)
        self.assertTrue(observation_space().contains(arrays))
        self.assertEqual(arrays["observation"].dtype, np.int32)
        self.assertEqual(int(arrays["observation"].max()), np.iinfo(np.int32).max)
