import json
import unittest
from pathlib import Path

from window_light_polymer.literature_proxy import (
    build_pals_proxy_artifact,
    read_evidence,
    tao_eldrup_radius_angstrom,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_PATH = PROJECT_ROOT / "research" / "literature" / "pu-free-volume-evidence.jsonl"
ARTIFACT_PATH = PROJECT_ROOT / "artifacts" / "polly-pals-evidence.json"


class LiteratureProxyTests(unittest.TestCase):
    def test_proxy_is_built_from_surrogate_records_only(self) -> None:
        artifact = build_pals_proxy_artifact(read_evidence(EVIDENCE_PATH))
        self.assertEqual(artifact["data"]["displayed_points"], 23)
        self.assertEqual(artifact["data"]["points_in_interpolated_series"], 21)
        self.assertEqual(artifact["data"]["figure_digitized_records"], 35)
        self.assertEqual(artifact["data"]["archived_digitization_projects"], 35)
        self.assertTrue(artifact["reproducibility"]["exact_independent_redigitization_ready"])
        self.assertIsNone(artifact["reproducibility"]["gap"])
        self.assertEqual(artifact["data"]["numeric_surrogate_points"], 39)
        self.assertEqual(artifact["data"]["independent_surrogate_sources"], 4)
        self.assertEqual(artifact["data"]["independent_polymer_series"], 7)
        self.assertEqual(artifact["data"]["curves"], 4)
        self.assertIn("thermoplastic:polyether", artifact["curves"])
        self.assertIn("thermoplastic:polyester", artifact["curves"])
        self.assertIn("thermoplastic:polycaprolactone", artifact["curves"])
        self.assertIn("thermoset:polyether", artifact["curves"])
        self.assertIn("thermoplastic:polycarbonate", artifact["missing_curves"])
        self.assertIn("does not establish", artifact["claim_boundary"])

        polyester = artifact["curves"]["thermoplastic:polyester"]
        self.assertEqual(len(polyester["points"]), 13)
        self.assertEqual(polyester["excluded_observations_from_live_interpolation"], 4)
        self.assertEqual(len(polyester["excluded_points"]), 4)
        self.assertEqual(polyester["temperature_range_k"], [200.0, 296.0])
        self.assertEqual(len(polyester["available_series"]), 2)

        consolati_series = next(
            series
            for series in artifact["evidence_series"]
            if series["series_id"].startswith("consolati2016::")
        )
        self.assertEqual(consolati_series["display_mode"], "piecewise_linear")
        self.assertEqual(consolati_series["temperature_range_k"], [200.0, 296.0])
        self.assertEqual(len(consolati_series["points"]), 13)
        self.assertEqual(len(consolati_series["excluded_points"]), 4)
        self.assertTrue(all(point["temperature_k"] <= 300 for point in consolati_series["points"]))
        self.assertTrue(all(point["temperature_k"] > 300 for point in consolati_series["excluded_points"]))

        polyether = artifact["curves"]["thermoplastic:polyether"]
        self.assertEqual(polyether["series_id"], "mondal2006::PU-MG-EG1: PTMG/PEG/MDI/BDO segmented polyurethane")
        self.assertEqual(len(polyether["points"]), 5)
        self.assertEqual(len(polyether["available_series"]), 3)
        self.assertEqual(polyether["temperature_range_k"], [268.0, 338.0])
        self.assertEqual(polyether["display_mode"], "piecewise_linear")

        pcl = artifact["curves"]["thermoplastic:polycaprolactone"]
        self.assertEqual(pcl["display_mode"], "observations_only")
        self.assertIn("fewer than three", pcl["interpolation"])

    def test_tao_eldrup_conversion_matches_curated_point(self) -> None:
        radius = tao_eldrup_radius_angstrom(1.2695)
        self.assertAlmostEqual(2.0 * radius, 4.117, places=3)

    def test_committed_proxy_matches_rebuilt_artifact(self) -> None:
        committed = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
        rebuilt = build_pals_proxy_artifact(read_evidence(EVIDENCE_PATH))
        self.assertEqual(committed, rebuilt)


if __name__ == "__main__":
    unittest.main()
