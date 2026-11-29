import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


class MdFullRampOpeningsArtifactTests(unittest.TestCase):
    def test_committed_artifact_validates_and_preserves_failure(self):
        root = Path(__file__).resolve().parents[1]
        artifact = json.loads((root / "artifacts/md-full-ramp-openings.json").read_text(encoding="utf-8"))
        schema = json.loads((root / "research/md-full-ramp-openings.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(artifact)
        self.assertEqual("failed", artifact["physical_stability"]["status"])
        self.assertEqual([20, 100], [row["crosslink_density_percent"] for row in artifact["systems"]])
        self.assertTrue(artifact["systems"][0]["physical_stability_eligible"])
        self.assertFalse(artifact["systems"][1]["physical_stability_eligible"])

    def test_no_sampled_frame_supports_a_1_5_angstrom_all_axis_path(self):
        root = Path(__file__).resolve().parents[1]
        artifact = json.loads((root / "artifacts/md-full-ramp-openings.json").read_text(encoding="utf-8"))
        for system in artifact["systems"]:
            self.assertEqual(
                0.0,
                system["overall_all_axis_percolating_frame_fraction_by_probe_diameter_a"]["1.50"],
            )


if __name__ == "__main__":
    unittest.main()
