import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from window_light_polymer.md_anomaly import audit_structure, trajectory_persistence


class MdAnomalyTests(unittest.TestCase):
    def test_localizes_one_outlier_without_changing_the_threshold(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            top = root / "model.top"
            gro = root / "model.gro"
            top.write_text(
                """[ atoms ]
1 n 1 T6I N 1 0.0 14.0
2 c 1 T6I C 1 0.0 12.0
3 n 2 T6I N 2 0.0 14.0
4 c 2 T6I C 2 0.0 12.0
[ bonds ]
1 2 1 0.14 200000
3 4 1 0.14 200000
""",
                encoding="utf-8",
            )
            gro.write_text(
                """fixture
4
    1T6I      N    1   0.100   0.100   0.100
    1T6I      C    2   0.360   0.100   0.100
    2T6I      N    3   0.500   0.500   0.500
    2T6I      C    4   0.640   0.500   0.500
1.000 1.000 1.000
""",
                encoding="utf-8",
            )
            result = audit_structure(top, gro)
            self.assertEqual([1, 2], result["worst_bond"]["pair_1_based"])
            self.assertAlmostEqual(0.26, result["worst_bond"]["observed_nm"])
            self.assertEqual(0, result["atom_identity_alignment"]["mismatch_count"])
            self.assertAlmostEqual(0.14, result["equivalent_same_residue_bonds"]["excluding_worst_max_nm"])

    def test_counts_persistent_samples_for_the_recorded_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "raw.json"
            path.write_text(
                json.dumps(
                    {
                        "trajectories": [
                            {
                                "crosslink_density_percent": 100,
                                "temperature_k": 300.15,
                                "distance_samples": [
                                    {
                                        "topology_bond_diagnostic": {
                                            "worst_pair_1_based": [1, 2],
                                            "worst_pair_observed_nm": 0.26,
                                        }
                                    }
                                ],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            result = trajectory_persistence(path, [1, 2])
            self.assertEqual(1, result["temperature_count"])
            self.assertEqual(1, result["sample_count"])

    def test_committed_audit_keeps_the_failure_open(self):
        root = Path(__file__).resolve().parents[1]
        result = json.loads((root / "artifacts/md-cl100-anomaly-audit.json").read_text())
        schema = json.loads((root / "research/md-cl100-anomaly-audit.schema.json").read_text())
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(result)
        self.assertEqual("unresolved_deposited_topology_coordinate_mismatch", result["conclusion"])
        self.assertFalse(result["resolution"]["physical_stability_cleared"])
        self.assertFalse(result["resolution"]["threshold_changed"])
        self.assertEqual([30656, 30658], result["primary_structure"]["worst_bond"]["pair_1_based"])
        self.assertEqual(17, result["trajectory_persistence"]["temperature_count"])
        self.assertEqual(102, result["trajectory_persistence"]["sample_count"])
        self.assertTrue(
            result["separate_package_crosscheck"]["target_bond"]["topology_coordinate_identity_match"]
        )


if __name__ == "__main__":
    unittest.main()
