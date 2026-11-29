export function interpolateEvidence(curve, temperature) {
  const points = Array.isArray(curve?.points) ? curve.points : [];
  if (!points.length) return null;

  const exact = points.find((point) => Number(point.temperature_k) === Number(temperature));
  if (exact) return { ...exact };
  if (curve.display_mode !== "piecewise_linear") return null;
  if (temperature < points[0].temperature_k || temperature > points[points.length - 1].temperature_k) return null;

  for (let index = 1; index < points.length; index += 1) {
    const right = points[index];
    const left = points[index - 1];
    if (temperature <= right.temperature_k) {
      const fraction = (temperature - left.temperature_k) / (right.temperature_k - left.temperature_k);
      const uncertainty = left.diameter_uncertainty_a === null || right.diameter_uncertainty_a === null
        ? null
        : left.diameter_uncertainty_a + fraction * (right.diameter_uncertainty_a - left.diameter_uncertainty_a);
      return {
        temperature_k: temperature,
        diameter_a: left.diameter_a + fraction * (right.diameter_a - left.diameter_a),
        diameter_uncertainty_a: uncertainty,
      };
    }
  }
  return null;
}

export function diameterChartDomain(curve) {
  const points = Array.isArray(curve?.points) ? curve.points : [];
  const values = [];
  for (const point of points) {
    const diameter = Number(point.diameter_a);
    if (!Number.isFinite(diameter)) continue;
    const reportedUncertainty = Number(point.diameter_uncertainty_a);
    const uncertainty = Number.isFinite(reportedUncertainty) ? Math.abs(reportedUncertainty) : 0;
    values.push(diameter - uncertainty, diameter + uncertainty);
  }
  if (!values.length) {
    return { minimum: 2, maximum: 12, ticks: [2, 4.5, 7, 9.5, 12] };
  }

  const rawMinimum = Math.min(...values);
  const rawMaximum = Math.max(...values);
  const rawSpan = rawMaximum - rawMinimum;
  const padding = Math.max(0.15, rawSpan * 0.1);
  let minimum = Math.floor((rawMinimum - padding) * 10) / 10;
  let maximum = Math.ceil((rawMaximum + padding) * 10) / 10;
  if (maximum - minimum < 1) {
    const centre = (minimum + maximum) / 2;
    minimum = Math.floor((centre - 0.5) * 10) / 10;
    maximum = Math.ceil((centre + 0.5) * 10) / 10;
  }
  const ticks = Array.from({ length: 5 }, (_, index) => minimum + (maximum - minimum) * index / 4);
  return { minimum, maximum, ticks };
}

export function classifyPairedMaeChange(evaluation) {
  const change = Number(evaluation?.mae_change_k);
  const interval = evaluation?.mae_change_95_ci_k;
  if (
    !Number.isFinite(change)
    || !Array.isArray(interval)
    || interval.length !== 2
    || !interval.every((value) => Number.isFinite(Number(value)))
  ) {
    return { status: "unavailable", change_k: change };
  }

  const lower = Number(interval[0]);
  const upper = Number(interval[1]);
  if (lower > upper) return { status: "unavailable", change_k: change };
  if (upper < 0) return { status: "improved", change_k: change };
  if (lower > 0) return { status: "worsened", change_k: change };
  return { status: "not_established", change_k: change };
}

export function formatPairedMaeChange(result) {
  if (result.status === "improved") {
    return `Improved the sealed test by ${Math.abs(result.change_k).toFixed(1)} K`;
  }
  if (result.status === "worsened") {
    return `Worsened the sealed test by ${result.change_k.toFixed(1)} K`;
  }
  if (result.status === "not_established") {
    return "No established gain or loss on the sealed test";
  }
  return "Paired uncertainty interval unavailable";
}
