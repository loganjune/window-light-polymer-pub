import json
import math
import unittest
from pathlib import Path

import numpy as np

from window_light_polymer.model import paired_mae_change_interval, regression_metrics, stable_bucket


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ModelTests(unittest.TestCase):
    def test_stable_bucket_is_deterministic_and_bounded(self):
        first = stable_bucket("[*]CC[*]", "polly-test", modulo=17)
        self.assertEqual(first, stable_bucket("[*]CC[*]", "polly-test", modulo=17))
        self.assertGreaterEqual(first, 0)
        self.assertLess(first, 17)

    def test_regression_metrics(self):
        metrics = regression_metrics(np.array([1.0, 2.0, 3.0]), np.array([1.0, 2.0, 4.0]))
        self.assertAlmostEqual(metrics.mae_k, 1.0 / 3.0)
        self.assertAlmostEqual(metrics.rmse_k, math.sqrt(1.0 / 3.0))
        self.assertAlmostEqual(metrics.r2, 0.5)

    def test_paired_mae_change_interval_is_deterministic_and_paired(self):
        truth = np.array([0.0, 1.0, 2.0, 3.0])
        base = np.array([1.0, 2.0, 3.0, 4.0])
        weighted = truth.copy()
        first = paired_mae_change_interval(truth, base, weighted, draws=500, seed=7)
        self.assertEqual(first, paired_mae_change_interval(truth, base, weighted, draws=500, seed=7))
        self.assertLess(first[1], 0.0)

    def test_committed_artifacts_are_finite_and_auditable(self):
        model = json.loads((PROJECT_ROOT / "artifacts" / "polly-tg-model.json").read_text())
        card = json.loads((PROJECT_ROOT / "artifacts" / "polly-tg-model-card.json").read_text())

        self.assertEqual(model["schema_version"], 2)
        self.assertEqual(len(model["input"]["features"]), 28)
        self.assertEqual(model["base_model"]["solver"], "lsqr")
        self.assertEqual(model["base_model"]["solver_tolerance"], 1e-12)
        self.assertEqual(model["pu_weighted_model"]["solver"], "lsqr")
        self.assertEqual(card["reproducibility"]["ridge_solver"], "lsqr")
        self.assertEqual(card["reproducibility"]["ridge_solver_max_iterations"], 100_000)
        self.assertTrue(all(math.isfinite(value) for value in model["pu_weighted_model"]["coefficients"]))
        self.assertEqual(sum(card["splits"].get(name, 0) for name in (
            "general_train",
            "general_guard",
            "general_audit",
            "polyurethane_train",
            "polyurethane_validation",
            "polyurethane_descriptor_tail_holdout",
        )), card["dataset"]["records"])
        self.assertGreaterEqual(card["evaluation"]["general_polymer_audit"]["mae_change_k"], 0.0)
        self.assertEqual(len(card["evaluation"]["polyurethane_descriptor_tail_holdout"]["mae_change_95_ci_k"]), 2)


if __name__ == "__main__":
    unittest.main()
