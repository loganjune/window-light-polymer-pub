import unittest
import json
import tempfile
from importlib.resources import files
from pathlib import Path

from window_light_polymer.server import (
    health_payload,
    load_md_openings,
    load_model_card,
    load_pals_evidence,
    load_validation_status,
    resolve_asset,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ServerTests(unittest.TestCase):
    def test_health_payload_is_ready(self):
        payload = health_payload()
        self.assertEqual(payload["service"], "Window Light Polymer")
        self.assertEqual(payload["guide"], "Polly")
        self.assertTrue(payload["ready"])
        self.assertFalse(payload["model_ready"])
        self.assertFalse(payload["pals_evidence_ready"])
        self.assertFalse(payload["md_openings_ready"])

        self.assertTrue(health_payload(model_ready=True)["model_ready"])
        self.assertTrue(health_payload(pals_evidence_ready=True)["pals_evidence_ready"])
        self.assertTrue(health_payload(md_openings_ready=True)["md_openings_ready"])

    def test_home_page_contains_both_polyurethane_families(self):
        page = files("window_light_polymer").joinpath("web", "index.html").read_text()
        self.assertIn("Thermoplastic", page)
        self.assertIn("Thermoset", page)
        self.assertIn("Polyurethane structure and free-volume evidence", page)
        self.assertIn("TRAINED BASELINE · SEPARATE FROM SECTIONS 01–02", page)
        self.assertIn("Temperature and PALS cavity diameter", page)
        self.assertIn("additive-size", page)
        self.assertIn("PALS EVIDENCE LAYER", page)
        self.assertIn("Polycaprolactone", page)
        self.assertIn("Loading literature evidence", page)
        self.assertIn("polymer-canvas", page)
        self.assertIn("Exploratory PALS/free-volume proxy", page)
        self.assertIn("Share research feedback", page)

    def test_home_page_maps_all_four_project_modules_and_their_boundaries(self):
        page = files("window_light_polymer").joinpath("web", "index.html").read_text()
        self.assertIn("PROJECT OVERVIEW", page)
        self.assertIn("Structure guide", page)
        self.assertIn("PALS evidence", page)
        self.assertIn("Tg benchmark", page)
        self.assertIn("MD connected openings", page)
        self.assertIn("Only the structure selector and PALS viewer exchange data", page)
        self.assertIn("Structure guide → selects matched PALS evidence", page)
        self.assertIn("CL100 failed stability", page)
        self.assertIn('id="structure-guide"', page)
        self.assertIn('id="polly-pals"', page)
        self.assertIn('id="tg-benchmark"', page)
        self.assertIn('id="md-openings"', page)
        self.assertIn("01</span><strong>STRUCTURE GUIDE", page)
        self.assertIn("02</span><strong>POLLY PALS", page)
        self.assertIn("03</span><strong>TG BENCHMARK", page)
        self.assertIn("04</span><strong>POLLY OPENINGS", page)
        self.assertIn("Molecular-dynamics connected-opening analysis", page)
        self.assertIn("PHYSICAL STABILITY", page)
        self.assertIn("CL20 and CL100 definitions", page)
        self.assertIn("CL100 · nominal 100% · diagnostic only", page)
        self.assertIn("do not mean temperature", page)
        self.assertIn("md-full-ramp-opening-report.rst", page)
        self.assertIn("md-opening-chart", page)
        self.assertIn("md-probe-bars", page)
        self.assertNotIn("SERIOUS MODELING · ON DECK", page)

    def test_structure_linked_pals_panel_precedes_fixed_tg_benchmark(self):
        page = files("window_light_polymer").joinpath("web", "index.html").read_text()
        pals_position = page.index("LITERATURE EVIDENCE · LINKED TO SECTION 01")
        tg_position = page.index("TRAINED BASELINE · SEPARATE FROM SECTIONS 01–02")
        self.assertLess(pals_position, tg_position)
        self.assertIn("it does not change the separate Tg benchmark that follows", page)

    def test_generated_model_card_is_loadable(self):
        card = load_model_card(PROJECT_ROOT / "artifacts" / "polly-tg-model-card.json")
        self.assertIsNotNone(card)
        self.assertEqual(card["dataset"]["polyurethane_records"], 123)
        self.assertFalse(card["dataset"]["geometry_targets"]["available"])
        self.assertEqual(card["evaluation"]["polyurethane_descriptor_tail_holdout"]["base"]["records"], 25)

    def test_pals_evidence_is_loadable(self):
        evidence = load_pals_evidence(PROJECT_ROOT / "artifacts" / "polly-pals-evidence.json")
        self.assertIsNotNone(evidence)
        self.assertEqual(evidence["data"]["displayed_points"], 23)
        self.assertEqual(evidence["data"]["numeric_surrogate_points"], 39)
        self.assertEqual(evidence["target"], "PALS spherical-equivalent local cavity diameter")

    def test_validation_status_is_loadable_and_records_failure(self):
        status = load_validation_status(PROJECT_ROOT / "research" / "scientific-validation-status.json")
        self.assertIsNotNone(status)
        physical = next(row for row in status["checks"] if row["check_id"] == "physical_stability")
        self.assertEqual(physical["status"], "failed")

    def test_md_openings_is_loadable_and_preserves_failed_stability(self):
        artifact = load_md_openings(PROJECT_ROOT / "artifacts" / "md-full-ramp-openings.json")
        self.assertIsNotNone(artifact)
        self.assertEqual(artifact["physical_stability"]["status"], "failed")
        self.assertEqual(artifact["source"]["sampled_frames"], 102)
        self.assertEqual(len(artifact["systems"]), 2)

    def test_artifact_schema_rejects_a_structurally_incomplete_card(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad-card.json"
            path.write_text(json.dumps({"schema_version": 2}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Artifact schema validation failed"):
                load_model_card(path)

    def test_pals_schema_rejects_an_incomplete_nested_source(self):
        evidence = json.loads((PROJECT_ROOT / "artifacts" / "polly-pals-evidence.json").read_text())
        del evidence["curves"]["thermoplastic:polyether"]["sources"][0]["citation"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad-evidence.json"
            path.write_text(json.dumps(evidence), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Artifact schema validation failed"):
                load_pals_evidence(path)

    def test_unknown_assets_are_not_served(self):
        self.assertEqual(resolve_asset("/"), "index.html")
        self.assertEqual(resolve_asset("/styles.css?version=1"), "styles.css")
        self.assertEqual(resolve_asset("/web_logic.mjs"), "web_logic.mjs")
        self.assertIsNone(resolve_asset("/../pyproject.toml"))


if __name__ == "__main__":
    unittest.main()
