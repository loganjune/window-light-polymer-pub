import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


class MdPilotResultsTests(unittest.TestCase):
    def test_committed_pilot_is_complete_and_preserves_failure(self):
        root = Path(__file__).resolve().parents[1]
        result = json.loads((root / "artifacts/md-pilot-results.json").read_text())
        schema = json.loads((root / "research/md-pilot-results.schema.json").read_text())
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(result)

        self.assertTrue(result["pilot_complete"])
        self.assertFalse(result["source"]["full_archive_md5_verified"])
        conditions = {
            (row["crosslink_density_percent"], row["temperature_k"])
            for row in result["trajectories"]
        }
        self.assertEqual(
            {(crosslink, temperature) for crosslink in (20, 100) for temperature in (50.15, 300.15, 450.15)},
            conditions,
        )
        checks = {row["check_id"]: row["status"] for row in result["acceptance_results"]}
        self.assertEqual("failed", checks["physical_stability"])
        self.assertEqual("pass", checks["trajectory_integrity"])
        self.assertTrue(
            all(
                not row["integrity"]["catastrophic_bond_excursion_absent_at_sampled_frames"]
                for row in result["trajectories"]
                if row["crosslink_density_percent"] == 100
            )
        )
        self.assertTrue(
            all(
                row["integrity"]["catastrophic_bond_excursion_absent_at_sampled_frames"]
                for row in result["trajectories"]
                if row["crosslink_density_percent"] == 20
            )
        )


if __name__ == "__main__":
    unittest.main()
