import test from "node:test";
import assert from "node:assert/strict";

import {
  classifyPairedMaeChange,
  diameterChartDomain,
  evaluateSizeComparison,
  formatPairedMaeChange,
  formatSizeComparison,
  interpolateEvidence,
} from "../src/window_light_polymer/web/web_logic.mjs";

const denseCurve = {
  display_mode: "piecewise_linear",
  points: [
    { temperature_k: 268, diameter_a: 5.8, diameter_uncertainty_a: 0.2 },
    { temperature_k: 300, diameter_a: 6.2, diameter_uncertainty_a: 0.2 },
    { temperature_k: 338, diameter_a: 6.9, diameter_uncertainty_a: 0.3 },
  ],
};

test("a threshold already exceeded at the first observation is left-censored", () => {
  const result = evaluateSizeComparison(denseCurve, 5.0);
  assert.deepEqual(result, { status: "left_censored", upper_bound_k: 268 });
  assert.match(formatSizeComparison(result, 268, 338), /≤ 268 K/);
});

test("interpolation occurs only for evidence series with at least three accepted observations", () => {
  const point = interpolateEvidence(denseCurve, 284);
  assert.equal(point.diameter_a, 6.0);

  const sparse = { ...denseCurve, display_mode: "observations_only", points: denseCurve.points.slice(0, 2) };
  assert.equal(interpolateEvidence(sparse, 284), null);
  assert.deepEqual(evaluateSizeComparison(sparse, 6.0), { status: "not_estimated" });
});

test("missing evidence produces no invented value or crossing", () => {
  assert.equal(interpolateEvidence(null, 300), null);
  assert.deepEqual(evaluateSizeComparison(null, 5.0), { status: "unavailable" });
});

test("diameter chart domain focuses on evidence and uncertainty without moving with the size reference", () => {
  const domain = diameterChartDomain({
    points: [
      { diameter_a: 7.26, diameter_uncertainty_a: 0.08 },
      { diameter_a: 7.54, diameter_uncertainty_a: 0.08 },
    ],
  });
  assert.ok(domain.minimum > 6);
  assert.ok(domain.minimum < 7.18);
  assert.ok(domain.maximum > 7.62);
  assert.ok(domain.maximum - domain.minimum <= 1.1);
  assert.equal(domain.ticks.length, 5);
});

test("paired MAE claims are determined by the uncertainty interval, not a point threshold", () => {
  const uncertain = classifyPairedMaeChange({
    mae_change_k: -4.2,
    mae_change_95_ci_k: [-9.0, 1.0],
  });
  assert.equal(uncertain.status, "not_established");
  assert.match(formatPairedMaeChange(uncertain), /No established gain or loss/);

  assert.equal(classifyPairedMaeChange({
    mae_change_k: -0.1,
    mae_change_95_ci_k: [-0.2, -0.01],
  }).status, "improved");
  assert.equal(classifyPairedMaeChange({
    mae_change_k: 0.1,
    mae_change_95_ci_k: [0.01, 0.2],
  }).status, "worsened");
  assert.equal(classifyPairedMaeChange({ mae_change_k: 0.1 }).status, "unavailable");
});
