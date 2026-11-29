import copy
import unittest

from window_light_polymer.opening_model import EXPECTED_TEMPERATURES_K, summarize_connected_openings


def synthetic_raw():
    trajectories = []
    for crosslink in (20, 100):
        for index, temperature in enumerate(EXPECTED_TEMPERATURES_K):
            center = 0.6 + 0.04 * index - (0.02 if crosslink == 100 else 0.0)
            trajectories.append(
                {
                    "crosslink_density_percent": crosslink,
                    "temperature_k": temperature,
                    "physical_stability_eligible": crosslink != 100,
                    "samples": [
                        {"minimum_axis_lower_diameter_a": center - 0.01},
                        {"minimum_axis_lower_diameter_a": center},
                        {"minimum_axis_lower_diameter_a": center + 0.01},
                    ],
                }
            )
    return {
        "source_doi": "10.5281/zenodo.21986975",
        "physical_stability": {"status": "failed", "finding": "synthetic persistent mismatch"},
        "trajectories": trajectories,
        "claim_boundary": "Synthetic test data only; no transport, leaching, exposure, or safety claim is supported.",
    }


def sensitivity():
    return {
        "reference": {"system": "CL20"},
        "observations": [
            {"requested_grid_spacing_nm": 0.1, "minimum_axis_lower_diameter_a": 0.55},
            {"requested_grid_spacing_nm": 0.05, "minimum_axis_lower_diameter_a": 0.90},
            {"requested_grid_spacing_nm": 0.025, "minimum_axis_lower_diameter_a": 1.07},
        ],
    }


def packing():
    trajectories = []
    for crosslink in (20, 100):
        for index, temperature in enumerate(EXPECTED_TEMPERATURES_K):
            trajectories.append(
                {
                    "crosslink_density_percent": crosslink,
                    "temperature_k": temperature,
                    "final_100_ns": {
                        "density_g_cm3": {"mean": 1.1 - index * 0.005},
                        "median_nearest_nonbonded_heavy_atom_angstrom": {"mean": 3.5 + index * 0.005},
                    },
                }
            )
    return {"trajectories": trajectories}


def migration_evidence():
    return {"observations": [{"polly_map_training": False} for _ in range(15)]}


def summarize(raw=None):
    return summarize_connected_openings(raw or synthetic_raw(), sensitivity(), packing(), migration_evidence())


class OpeningModelTests(unittest.TestCase):
    def test_summary_preserves_failure_and_descriptive_boundaries(self):
        result = summarize()
        self.assertEqual("failed", result["physical_stability"]["status"])
        self.assertFalse(result["crosslink_endpoint_comparison"]["confirmatory_inference_allowed"])
        self.assertFalse(result["migration_literature_comparison"]["matched_quantitative_validation_available"])
        self.assertIn("not a trained", result["fit_boundary"])

    def test_complete_ramps_and_probe_fractions_are_reported(self):
        result = summarize()
        self.assertEqual(2, len(result["systems"]))
        self.assertTrue(all(len(system["temperature_points"]) == 17 for system in result["systems"]))
        fractions = result["systems"][0]["overall_all_axis_percolating_frame_fraction_by_probe_diameter_a"]
        self.assertEqual(["0.50", "0.75", "1.00", "1.25", "1.50"], list(fractions))
        self.assertGreaterEqual(fractions["0.50"], fractions["1.50"])

    def test_stability_failure_cannot_be_silently_changed(self):
        raw = synthetic_raw()
        raw["physical_stability"]["status"] = "pass"
        with self.assertRaisesRegex(ValueError, "preserve"):
            summarize(raw)

    def test_cl100_cannot_be_made_training_eligible(self):
        raw = synthetic_raw()
        altered = copy.deepcopy(raw)
        next(row for row in altered["trajectories"] if row["crosslink_density_percent"] == 100)[
            "physical_stability_eligible"
        ] = True
        with self.assertRaisesRegex(ValueError, "CL100"):
            summarize(altered)


if __name__ == "__main__":
    unittest.main()
