import json
import unittest
from pathlib import Path

import numpy as np
from jsonschema import Draft202012Validator, FormatChecker

from window_light_polymer.md_anomaly import TopBond
from window_light_polymer.openmm_diagnostic import (
    CL100_DEVIATION_THRESHOLD_NM,
    _minimum_image_distances,
)


ROOT = Path(__file__).resolve().parents[1]


class OpenMmDiagnosticTests(unittest.TestCase):
    def test_minimum_image_distance_handles_periodic_boundary(self):
        positions = np.asarray([[0.05, 0.0, 0.0], [0.95, 0.0, 0.0]])
        bonds = [TopBond(1, 2, 0.1, 1000.0)]
        box = np.diag([1.0, 1.0, 1.0])
        measured = _minimum_image_distances(positions, bonds, box)
        np.testing.assert_allclose(measured[0], 0.1, atol=1e-12)

    def test_openmm_protocol_preserves_cl100_threshold_and_claim_boundary(self):
        for name in ("protocol.json", "protocol-v2.json", "protocol-v3.json"):
            with self.subTest(name=name):
                protocol = json.loads(
                    (ROOT / "research/md-openmm-cross-engine" / name).read_text(encoding="utf-8")
                )
                self.assertTrue(protocol["preregistered_before_run"])
                self.assertEqual([30656, 30658], protocol["inputs"]["CL100"]["suspect_bond_1_based"])
                self.assertIn(f"{CL100_DEVIATION_THRESHOLD_NM:.2f} nm", protocol["decision_rule"])
                self.assertIn("cannot recover missing production provenance", protocol["claim_boundary"])
                self.assertEqual(10000, protocol["shared_with_gromacs_diagnostic"]["nvt_steps"])

    def test_committed_cross_engine_result_preserves_failed_cl100_boundary(self):
        artifact = json.loads(
            (ROOT / "artifacts/md-openmm-cross-engine.json").read_text(encoding="utf-8")
        )
        schema = json.loads(
            (ROOT / "research/md-openmm-cross-engine/schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(artifact)
        self.assertTrue(artifact["conclusion"]["openmm_experiment_completed"])
        self.assertTrue(artifact["conclusion"]["cross_engine_short_run_failure_replicated"])
        self.assertFalse(
            artifact["conclusion"]["cl100_target_bond_passed_preregistered_diagnostic"]
        )
        self.assertFalse(
            artifact["conclusion"]["deposited_cl100_trajectory_physical_stability_cleared"]
        )
        cl100 = next(item for item in artifact["v3_systems"] if item["system"] == "CL100")
        self.assertGreater(
            cl100["target_bond_stages"]["nvt_final"]["absolute_deviation_nm"],
            artifact["v3_protocol"]["cl100_diagnostic_threshold_absolute_deviation_nm"],
        )


if __name__ == "__main__":
    unittest.main()
