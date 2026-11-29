"""Descriptive summaries of the Pinto polyurethane connected-opening ramp.

The routines in this module deliberately do not turn the MD observations into
leaching labels.  They summarize three correlated final-window frames from one
network realization per temperature and retain the failed CL100 stability flag.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from statistics import median
from typing import Any, Iterable

import numpy as np
from sklearn.isotonic import IsotonicRegression


EXPECTED_TEMPERATURES_K = tuple(50.15 + 25.0 * index for index in range(17))
PROBE_DIAMETERS_A = (0.50, 0.75, 1.00, 1.25, 1.50)
DEFAULT_GRID_SENSITIVITY_PATH = Path("research/md-connected-opening-grid-sensitivity.json")


def _rounded(value: float, digits: int = 6) -> float:
    return round(float(value), digits)


def _validate_raw(raw: dict[str, Any]) -> None:
    if raw.get("physical_stability", {}).get("status") != "failed":
        raise ValueError("The connected-opening summary must preserve the recorded stability failure")
    trajectories = raw.get("trajectories")
    if not isinstance(trajectories, list) or len(trajectories) != 34:
        raise ValueError("Exactly 34 full-ramp trajectories are required")
    observed = {(row.get("crosslink_density_percent"), row.get("temperature_k")) for row in trajectories}
    expected = {(crosslink, temperature) for crosslink in (20, 100) for temperature in EXPECTED_TEMPERATURES_K}
    if observed != expected:
        raise ValueError("Connected-opening input does not contain both complete 17-temperature ramps")
    for row in trajectories:
        if len(row.get("samples", [])) != 3:
            raise ValueError("Every trajectory must contain exactly three final-window samples")
        if row["crosslink_density_percent"] == 100 and row.get("physical_stability_eligible") is not False:
            raise ValueError("CL100 must remain ineligible after the physical-stability failure")


def _load_grid_sensitivity(value: dict[str, Any]) -> dict[str, Any]:
    observations = value.get("observations", [])
    spacings = [row.get("requested_grid_spacing_nm") for row in observations]
    if spacings != [0.1, 0.05, 0.025]:
        raise ValueError("Grid sensitivity must record the prereported 0.10, 0.05, and 0.025 nm reruns")
    estimates = [float(row["minimum_axis_lower_diameter_a"]) for row in observations]
    if estimates != sorted(estimates):
        raise ValueError("Finer-grid lower-bound estimates must be nondecreasing in the recorded rerun")
    return value


def _probe_fractions(values: Iterable[float]) -> dict[str, float]:
    samples = tuple(float(value) for value in values)
    return {
        f"{probe:.2f}": _rounded(sum(value >= probe for value in samples) / len(samples))
        for probe in PROBE_DIAMETERS_A
    }


def _packing_points(packing: dict[str, Any], crosslink: int) -> list[dict[str, float]]:
    trajectories = packing.get("trajectories", [])
    if len(trajectories) != 34:
        raise ValueError("Packing analysis must contain exactly 34 full-ramp trajectories")
    rows = sorted(
        (row for row in trajectories if row.get("crosslink_density_percent") == crosslink),
        key=lambda row: row["temperature_k"],
    )
    if tuple(row["temperature_k"] for row in rows) != EXPECTED_TEMPERATURES_K:
        raise ValueError("Packing analysis is missing a complete 17-temperature endpoint")
    return [
        {
            "temperature_k": row["temperature_k"],
            "density_g_cm3": _rounded(row["final_100_ns"]["density_g_cm3"]["mean"]),
            "median_nearest_nonbonded_heavy_atom_spacing_a": _rounded(
                row["final_100_ns"]["median_nearest_nonbonded_heavy_atom_angstrom"]["mean"]
            ),
        }
        for row in rows
    ]


def summarize_connected_openings(
    raw: dict[str, Any],
    grid_sensitivity: dict[str, Any],
    packing: dict[str, Any],
    migration_evidence: dict[str, Any],
) -> dict[str, Any]:
    """Build a public-safe, explicitly descriptive ramp summary."""

    _validate_raw(raw)
    grid_sensitivity = _load_grid_sensitivity(grid_sensitivity)
    observations = migration_evidence.get("observations", [])
    if len(observations) != 15 or any(row.get("polly_map_training") is not False for row in observations):
        raise ValueError("Expected 15 migration-design observations, all excluded from POLLY-MAP training")
    trajectories = sorted(
        raw["trajectories"],
        key=lambda row: (row["crosslink_density_percent"], row["temperature_k"]),
    )
    systems: list[dict[str, Any]] = []
    points_by_crosslink: dict[int, list[dict[str, Any]]] = {}
    for crosslink in (20, 100):
        rows = [row for row in trajectories if row["crosslink_density_percent"] == crosslink]
        points: list[dict[str, Any]] = []
        medians: list[float] = []
        for row in rows:
            values = [float(sample["minimum_axis_lower_diameter_a"]) for sample in row["samples"]]
            center = float(median(values))
            medians.append(center)
            absolute_deviations = [abs(value - center) for value in values]
            points.append(
                {
                    "temperature_k": row["temperature_k"],
                    "frame_lower_bound_diameters_a": [_rounded(value) for value in values],
                    "median_lower_bound_diameter_a": _rounded(center),
                    "temporal_min_a": _rounded(min(values)),
                    "temporal_max_a": _rounded(max(values)),
                    "temporal_mad_a": _rounded(median(absolute_deviations)),
                    "all_axis_percolating_frame_fraction_by_probe_diameter_a": _probe_fractions(values),
                }
            )
        isotonic = IsotonicRegression(increasing=True, out_of_bounds="clip")
        fitted = isotonic.fit_transform([row["temperature_k"] for row in rows], medians)
        for point, fit in zip(points, fitted):
            point["isotonic_descriptive_fit_a"] = _rounded(fit)
        points_by_crosslink[crosslink] = points
        all_values = [
            float(sample["minimum_axis_lower_diameter_a"])
            for row in rows
            for sample in row["samples"]
        ]
        systems.append(
            {
                "crosslink_density_percent": crosslink,
                "physical_stability_eligible": crosslink == 20,
                "independent_network_realizations_per_condition": 1,
                "temporally_correlated_frames_per_temperature": 3,
                "temperature_points": points,
                "packing_temperature_points": _packing_points(packing, crosslink),
                "overall_all_axis_percolating_frame_fraction_by_probe_diameter_a": _probe_fractions(all_values),
            }
        )

    paired = []
    for left, right in zip(points_by_crosslink[20], points_by_crosslink[100]):
        if left["temperature_k"] != right["temperature_k"]:
            raise ValueError("Crosslink endpoint temperatures do not align")
        paired.append(
            {
                "temperature_k": left["temperature_k"],
                "cl20_minus_cl100_median_lower_bound_a": _rounded(
                    left["median_lower_bound_diameter_a"] - right["median_lower_bound_diameter_a"]
                ),
            }
        )

    sensitivity_observations = grid_sensitivity["observations"]
    grid_range = max(row["minimum_axis_lower_diameter_a"] for row in sensitivity_observations) - min(
        row["minimum_axis_lower_diameter_a"] for row in sensitivity_observations
    )
    return {
        "schema_version": "0.1",
        "analysis_date": date.today().isoformat(),
        "status": "exploratory_descriptive_model; physical_stability_failed",
        "source": {
            "doi": raw.get("source_doi"),
            "connected_opening_method": "periodic six-neighbour clearance grid using half-LJ-sigma atom radii",
            "temperatures_per_crosslink_endpoint": 17,
            "sampled_frames": 102,
        },
        "physical_stability": raw["physical_stability"],
        "uncertainty": {
            "temporal": "Min, max, and MAD describe three correlated frames; they are not confidence intervals.",
            "grid_resolution": {
                "reference": grid_sensitivity["reference"],
                "observations": sensitivity_observations,
                "observed_lower_bound_range_a": _rounded(grid_range),
                "interpretation": (
                    "The resolution effect is material and exceeds the binary-search bracket. Values are conservative "
                    "grid lower bounds, not converged pore diameters or a calibrated uncertainty interval."
                ),
            },
            "independent_cells": "Unavailable: one network realization per condition, so no independent-cell interval exists.",
        },
        "systems": systems,
        "crosslink_endpoint_comparison": {
            "confirmatory_inference_allowed": False,
            "reason": "CL100 failed the topology/coordinate physical-stability check.",
            "paired_descriptive_differences": paired,
        },
        "probe_size_interpretation": {
            "tested_probe_diameters_a": list(PROBE_DIAMETERS_A),
            "rule": "A sampled frame counts only when the conservative path crosses all three cell axes.",
            "boundary": (
                "Probe fractions are geometric sensitivity summaries. They do not include additive-polymer interactions, "
                "transient-path lifetimes, partitioning, diffusion time scales, migrated mass, exposure, or safety."
            ),
        },
        "migration_literature_comparison": {
            "curated_observations": len(observations),
            "matched_quantitative_validation_available": False,
            "finding": (
                "The flexible-foam TDA/MDA curation supplies migration-design evidence but no matched connected-opening "
                "trajectory, partition coefficient, raw replicate table, or independent laboratory replication."
            ),
        },
        "fit_boundary": (
            "The monotone isotonic line is a descriptive visual smoother within this one crosslinked-polyether MD system. "
            "It is not a trained cross-chemistry predictor and has no validated predictive coverage."
        ),
        "claim_boundary": raw["claim_boundary"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/md/pinto-2026/connected-openings.raw.json"))
    parser.add_argument("--grid-sensitivity", type=Path, default=DEFAULT_GRID_SENSITIVITY_PATH)
    parser.add_argument("--packing-input", type=Path, default=Path("data/md/pinto-2026/full-ramp-analysis.raw.json"))
    parser.add_argument(
        "--migration-evidence",
        type=Path,
        default=Path("research/literature/pu-diamine-migration-evidence.json"),
    )
    parser.add_argument("--output", type=Path, default=Path("artifacts/md-full-ramp-openings.json"))
    args = parser.parse_args()
    raw = json.loads(args.input.read_text(encoding="utf-8"))
    sensitivity = json.loads(args.grid_sensitivity.read_text(encoding="utf-8"))
    packing = json.loads(args.packing_input.read_text(encoding="utf-8"))
    migration_evidence = json.loads(args.migration_evidence.read_text(encoding="utf-8"))
    artifact = summarize_connected_openings(raw, sensitivity, packing, migration_evidence)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": artifact["status"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
