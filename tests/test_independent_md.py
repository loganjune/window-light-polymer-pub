import tempfile
import unittest
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from window_light_polymer.independent_md import parse_minimization_log, parse_nvt_log, summarize_energy


class IndependentMdTests(unittest.TestCase):
    def test_committed_result_preserves_failed_cl100_boundary(self):
        root = Path(__file__).resolve().parents[1]
        artifact = json.loads((root / "artifacts" / "md-independent-diagnostic.json").read_text())
        schema = json.loads((root / "research" / "md-independent-diagnostic" / "schema.json").read_text())
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(artifact)
        self.assertTrue(artifact["conclusion"]["independent_short_diagnostic_completed"])
        self.assertFalse(artifact["conclusion"]["cl100_target_bond_passed_preregistered_diagnostic"])
        self.assertFalse(artifact["conclusion"]["deposited_cl100_trajectory_physical_stability_cleared"])
        cl100 = next(system for system in artifact["systems"] if system["system"] == "CL100")
        self.assertGreater(
            cl100["preregistered_target_bond"]["stages"]["nvt"]["absolute_deviation_nm"],
            cl100["preregistered_target_bond"]["diagnostic_threshold_absolute_deviation_nm"],
        )

    def test_energy_summary_uses_explicit_final_window(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "energy.xvg"
            path.write_text(
                "# comment\n@ title test\n"
                "0.0 1 2 3 280 10\n"
                "8.0 4 5 6 298 20\n"
                "10.0 7 8 9 300 30\n"
            )
            summary = summarize_energy(path, final_window_start_ps=8.0)
            self.assertEqual(3, summary["records"])
            self.assertEqual(2, summary["final_window"]["records"])
            self.assertEqual(299.0, summary["final_window"]["statistics"]["temperature_k"]["mean"])

    def test_completion_logs_are_parsed_without_guessing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            em = root / "em.log"
            em.write_text(
                "Steepest Descents converged to Fmax < 1000 in 30 steps\n"
                "Potential Energy  = -1.4258775e+05\n"
                "Maximum force     = 6.4927551e+02 on atom 26828\n"
            )
            nvt = root / "nvt.log"
            nvt.write_text(
                "Performance: 10.705 2.242 8.071 8.459\n"
                "Finished mdrun on rank 0 Tue Dec 1\n"
            )
            self.assertEqual(30, parse_minimization_log(em)["steps"])
            self.assertEqual(26828, parse_minimization_log(em)["final_maximum_force_atom_1_based"])
            self.assertTrue(parse_nvt_log(nvt)["completed"])
            self.assertEqual(10.705, parse_nvt_log(nvt)["performance_ns_per_day"])


if __name__ == "__main__":
    unittest.main()
