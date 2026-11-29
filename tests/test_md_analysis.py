import tempfile
import unittest
from pathlib import Path

import numpy as np

from window_light_polymer.md_analysis import (
    FULL_RAMP_TEMPERATURES_K,
    PILOT_TEMPERATURES_K,
    classify_temperature_scope,
    parse_gromacs_topology,
    temporal_block_summary,
)


class MdAnalysisTests(unittest.TestCase):
    def test_full_ramp_is_not_mislabeled_as_an_incomplete_pilot(self):
        observed = {
            (crosslink, temperature)
            for crosslink in (20, 100)
            for temperature in FULL_RAMP_TEMPERATURES_K
        }
        self.assertEqual((True, True, "full_17_temperature_ramp"), classify_temperature_scope(observed))

    def test_pilot_scope_remains_supported(self):
        observed = {
            (crosslink, temperature)
            for crosslink in (20, 100)
            for temperature in PILOT_TEMPERATURES_K
        }
        self.assertEqual((True, False, "six_trajectory_pilot"), classify_temperature_scope(observed))

    def test_parses_mass_and_short_range_exclusions(self):
        text = """
[ atoms ]
1 c 1 PU C1 1 0.0 12.01
2 h 1 PU H1 2 0.0 1.008
3 o 1 PU O1 3 0.0 16.00
[ bonds ]
1 2 1 0.10 1000
[ angles ]
1 2 3 1
[ pairs ]
1 3 1
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.top"
            path.write_text(text)
            parsed = parse_gromacs_topology(path)
        self.assertEqual(3, parsed["atom_count"])
        self.assertAlmostEqual(29.018, parsed["total_mass_da"])
        self.assertEqual([0, 2], parsed["heavy_atom_indices"].tolist())
        self.assertEqual({(0, 1), (0, 2)}, parsed["excluded_pairs"])
        self.assertEqual([[0, 1]], parsed["bond_pairs"].tolist())
        self.assertEqual([0.1], parsed["bond_equilibrium_nm"].tolist())

    def test_temporal_blocks_are_explicit(self):
        result = temporal_block_summary(np.arange(10.0), blocks=5)
        self.assertEqual(5, result["temporal_blocks"])
        self.assertAlmostEqual(4.5, result["mean"])
        self.assertGreater(result["temporal_block_sem"], 0)


if __name__ == "__main__":
    unittest.main()
