import tempfile
import unittest
from pathlib import Path

import numpy as np

from window_light_polymer.connected_opening import (
    grid_definition,
    limiting_diameters,
    parse_lj_radii,
    percolates,
)


class ConnectedOpeningTests(unittest.TestCase):
    def test_grid_definition_never_exceeds_requested_spacing(self):
        value = grid_definition(np.asarray([1.0, 1.1, 1.2]), 0.3)
        self.assertEqual(value.counts, (4, 4, 4))
        self.assertTrue(all(spacing <= 0.3 for spacing in value.spacing_nm))

    def test_axis_crossing_respects_blocking_plane(self):
        clearance = np.ones((8, 8, 8), dtype=float)
        self.assertTrue(percolates(clearance, 0.5, 0))
        clearance[4, :, :] = 0.0
        self.assertFalse(percolates(clearance, 0.5, 0))
        self.assertTrue(percolates(clearance, 0.5, 1))

    def test_periodic_transverse_boundary_connects_path(self):
        clearance = np.zeros((6, 5, 5), dtype=float)
        clearance[:3, 0, 2] = 1.0
        clearance[2:, -1, 2] = 1.0
        self.assertTrue(percolates(clearance, 0.5, 0))

    def test_limiting_diameter_is_bracketed(self):
        clearance = np.full((6, 6, 6), 0.2, dtype=float)
        result = limiting_diameters(clearance, iterations=8)
        for value in result.values():
            self.assertLessEqual(value["diameter_lower_a"], 4.0)
            self.assertGreaterEqual(value["diameter_upper_a"], 4.0)

    def test_topology_lj_sigma_maps_to_atom_order(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.top"
            path.write_text(
                """
[ atomtypes ]
a 6 12.0 0 A 0.30 0.2
b 1 1.0 0 A 0.20 0.1
[ atoms ]
1 a 1 X C 1 0 12
2 b 1 X H 2 0 1
""",
                encoding="utf-8",
            )
            np.testing.assert_allclose(parse_lj_radii(path), [0.15, 0.10])


if __name__ == "__main__":
    unittest.main()
