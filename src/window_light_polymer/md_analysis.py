"""Analyze Polly's selected crosslinked-PU XTC temperature pilot."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
from scipy.spatial import cKDTree

DALTON_PER_NM3_TO_G_PER_CM3 = 0.00166053906660
PILOT_TEMPERATURES_K = {50.15, 300.15, 450.15}
FULL_RAMP_TEMPERATURES_K = {50.15 + 25.0 * index for index in range(17)}


def classify_temperature_scope(observed: set[tuple[int, float]]) -> tuple[bool, bool, str]:
    """Classify a trajectory inventory without treating a full ramp as an incomplete pilot."""

    pilot_expected = {(crosslink, temperature) for crosslink in (20, 100) for temperature in PILOT_TEMPERATURES_K}
    full_ramp_expected = {
        (crosslink, temperature) for crosslink in (20, 100) for temperature in FULL_RAMP_TEMPERATURES_K
    }
    pilot_complete = pilot_expected.issubset(observed)
    full_temperature_ramp_complete = observed == full_ramp_expected
    analysis_scope = "full_17_temperature_ramp" if full_temperature_ramp_complete else "six_trajectory_pilot"
    return pilot_complete, full_temperature_ramp_complete, analysis_scope


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_gromacs_topology(path: Path) -> dict[str, Any]:
    """Read masses and short-range exclusions from a standalone GROMACS topology."""
    section = ""
    masses: list[float] = []
    exclusions: set[tuple[int, int]] = set()
    bonds: list[tuple[int, int]] = []
    bond_equilibrium_nm: list[float] = []
    with path.open(encoding="utf-8", errors="replace") as source:
        for raw in source:
            line = raw.split(";", 1)[0].strip()
            if not line:
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip().lower()
                continue
            fields = line.split()
            if section == "atoms" and len(fields) >= 8:
                masses.append(float(fields[7]))
            elif section in {"bonds", "pairs"} and len(fields) >= 2:
                first, second = int(fields[0]) - 1, int(fields[1]) - 1
                exclusions.add((min(first, second), max(first, second)))
                if section == "bonds":
                    if len(fields) < 4:
                        raise ValueError(f"Bond without an explicit equilibrium length in {path}: {line}")
                    bonds.append((first, second))
                    bond_equilibrium_nm.append(float(fields[3]))
            elif section == "angles" and len(fields) >= 3:
                first, third = int(fields[0]) - 1, int(fields[2]) - 1
                exclusions.add((min(first, third), max(first, third)))
    if not masses:
        raise ValueError(f"No [ atoms ] masses found in {path}.")
    mass_array = np.asarray(masses)
    return {
        "atom_count": len(masses),
        "total_mass_da": float(mass_array.sum()),
        "heavy_atom_indices": np.flatnonzero(mass_array > 2.0),
        "excluded_pairs": exclusions,
        "bond_pairs": np.asarray(bonds, dtype=int),
        "bond_equilibrium_nm": np.asarray(bond_equilibrium_nm),
    }


def temporal_block_summary(values: np.ndarray, blocks: int = 5) -> dict[str, float]:
    if values.size == 0:
        raise ValueError("Cannot summarize an empty series.")
    pieces = [piece for piece in np.array_split(values, min(blocks, values.size)) if piece.size]
    block_means = np.asarray([piece.mean() for piece in pieces])
    sem = float(block_means.std(ddof=1) / math.sqrt(len(block_means))) if len(block_means) > 1 else 0.0
    return {
        "mean": float(values.mean()),
        "standard_deviation": float(values.std(ddof=1)) if values.size > 1 else 0.0,
        "temporal_block_sem": sem,
        "temporal_blocks": len(block_means),
    }


def _distance_sample(
    coordinates_nm: np.ndarray,
    box_nm: np.ndarray,
    heavy_indices: np.ndarray,
    excluded_pairs: set[tuple[int, int]],
    bond_pairs: np.ndarray,
    bond_equilibrium_nm: np.ndarray,
) -> dict[str, Any]:
    off_diagonal = box_nm - np.diag(np.diag(box_nm))
    if float(np.max(np.abs(off_diagonal))) > 1e-4:
        return {"status": "not_computed_triclinic_cell"}
    lengths = np.diag(box_nm).astype(float)
    if np.any(lengths <= 0):
        return {"status": "not_computed_invalid_cell"}
    wrapped = np.mod(coordinates_nm, lengths)
    all_tree = cKDTree(wrapped, boxsize=lengths)
    all_distances, _ = all_tree.query(wrapped, k=2)
    minimum_any = float(np.min(all_distances[:, 1]))

    bond_delta = wrapped[bond_pairs[:, 0]] - wrapped[bond_pairs[:, 1]]
    bond_delta -= lengths * np.round(bond_delta / lengths)
    bond_lengths = np.linalg.norm(bond_delta, axis=1) * 10.0
    bond_deviation = np.abs(bond_lengths / 10.0 - bond_equilibrium_nm)
    worst_bond = int(np.argmax(bond_deviation))

    heavy_coordinates = wrapped[heavy_indices]
    heavy_tree = cKDTree(heavy_coordinates, boxsize=lengths)
    k = min(16, len(heavy_indices))
    distances, neighbours = heavy_tree.query(heavy_coordinates, k=k)
    nearest = []
    for row, atom_index in enumerate(heavy_indices):
        for column in range(1, k):
            other = int(heavy_indices[int(neighbours[row, column])])
            pair = (min(int(atom_index), other), max(int(atom_index), other))
            if pair not in excluded_pairs:
                nearest.append(float(distances[row, column]))
                break
    if not nearest:
        return {"status": "not_computed_no_eligible_pairs", "minimum_any_atom_angstrom": minimum_any * 10}
    percentiles = np.percentile(np.asarray(nearest) * 10.0, [10, 50, 90])
    return {
        "status": "computed",
        "minimum_any_atom_angstrom": minimum_any * 10.0,
        "bond_length_angstrom": {
            "minimum": float(bond_lengths.min()),
            "median": float(np.median(bond_lengths)),
            "maximum": float(bond_lengths.max()),
        },
        "topology_bond_diagnostic": {
            "maximum_absolute_deviation_nm": float(bond_deviation[worst_bond]),
            "worst_pair_1_based": [int(value + 1) for value in bond_pairs[worst_bond]],
            "worst_pair_equilibrium_nm": float(bond_equilibrium_nm[worst_bond]),
            "worst_pair_observed_nm": float(bond_lengths[worst_bond] / 10.0),
            "pairs_deviating_over_0_08_nm": int(np.sum(bond_deviation > 0.08)),
        },
        "catastrophic_bond_excursion_absent": bool(np.all(bond_deviation <= 0.08)),
        "nearest_nonbonded_heavy_atom_angstrom": {
            "p10": float(percentiles[0]),
            "median": float(percentiles[1]),
            "p90": float(percentiles[2]),
        },
    }


def analyze_xtc(
    path: Path,
    topology: dict[str, Any],
    temperature_k: float,
    sample_stride_frames: int = 250,
    chunk_frames: int = 100,
) -> dict[str, Any]:
    try:
        from mdtraj.formats import XTCTrajectoryFile
    except ImportError as exc:  # pragma: no cover - exercised only without the optional extra
        raise RuntimeError("Install the MD extra with: pip install -e '.[md]'") from exc

    times: list[np.ndarray] = []
    steps: list[np.ndarray] = []
    volumes: list[np.ndarray] = []
    distance_samples = []
    finite_coordinates = True
    frame_count = 0
    atom_count = None
    with XTCTrajectoryFile(str(path), "r") as trajectory:
        while True:
            # MDTraj 1.10 returns four arrays; newer builds may append a status code.
            record = trajectory.read(n_frames=chunk_frames)
            xyz, time, step, box = record[:4]
            if xyz is None or len(xyz) == 0:
                break
            atom_count = int(xyz.shape[1])
            finite_coordinates = finite_coordinates and bool(np.isfinite(xyz).all())
            determinants = np.linalg.det(box.astype(np.float64))
            times.append(time.astype(np.float64))
            steps.append(step.astype(np.int64))
            volumes.append(determinants)
            for local in range(len(xyz)):
                absolute = frame_count + local
                if absolute % sample_stride_frames == 0:
                    sample = _distance_sample(
                        xyz[local],
                        box[local],
                        topology["heavy_atom_indices"],
                        topology["excluded_pairs"],
                        topology["bond_pairs"],
                        topology["bond_equilibrium_nm"],
                    )
                    sample.update({"frame": absolute, "time_ps": float(time[local])})
                    distance_samples.append(sample)
            frame_count += len(xyz)
    if frame_count == 0:
        raise ValueError(f"No frames found in {path}.")
    time_values = np.concatenate(times)
    step_values = np.concatenate(steps)
    volume_values = np.concatenate(volumes)
    final_window = time_values >= (float(time_values.max()) - 100_000.0)
    density = topology["total_mass_da"] * DALTON_PER_NM3_TO_G_PER_CM3 / volume_values
    sampled_minima = [item["minimum_any_atom_angstrom"] for item in distance_samples if "minimum_any_atom_angstrom" in item]
    sampled_bond_checks = [
        item["catastrophic_bond_excursion_absent"]
        for item in distance_samples
        if "catastrophic_bond_excursion_absent" in item
    ]
    final_distance_samples = np.asarray(
        [
            item["nearest_nonbonded_heavy_atom_angstrom"]["median"]
            for item in distance_samples
            if item["status"] == "computed" and item["time_ps"] >= float(time_values.max()) - 100_000.0
        ]
    )
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "temperature_k": temperature_k,
        "frames": frame_count,
        "atoms": atom_count,
        "time_ps": {"first": float(time_values[0]), "last": float(time_values[-1])},
        "integrity": {
            "atom_count_matches_topology": atom_count == topology["atom_count"],
            "strictly_increasing_time": bool(np.all(np.diff(time_values) > 0)),
            "strictly_increasing_steps": bool(np.all(np.diff(step_values) > 0)),
            "finite_coordinates": finite_coordinates,
            "finite_positive_cell_volumes": bool(np.isfinite(volume_values).all() and np.all(volume_values > 0)),
            "catastrophic_overlap_absent_at_sampled_frames": bool(sampled_minima and min(sampled_minima) >= 0.4),
            "catastrophic_bond_excursion_absent_at_sampled_frames": bool(
                sampled_bond_checks and all(sampled_bond_checks)
            ),
        },
        "final_100_ns": {
            "frames": int(final_window.sum()),
            "density_g_cm3": temporal_block_summary(density[final_window]),
            "cell_volume_nm3": temporal_block_summary(volume_values[final_window]),
            "median_nearest_nonbonded_heavy_atom_angstrom": temporal_block_summary(final_distance_samples),
        },
        "distance_samples": distance_samples,
        "distance_metric_boundary": (
            "Nearest nonbonded heavy-atom spacing excludes bonded, 1-3, and listed 1-4 pairs. "
            "It is a local packing diagnostic, not a pore diameter, connected opening, or migration threshold."
        ),
    }


def analyze_directory(input_root: Path, output_path: Path) -> dict[str, Any]:
    import mdtraj
    import scipy

    trajectories = []
    topology_cache: dict[Path, tuple[dict[str, Any], dict[str, Any]]] = {}
    pattern = re.compile(r"CL_(20|100)/Tg_PU_CL_\1_temp_([0-9.]+)\.xtc$")
    for path in sorted(input_root.rglob("*.xtc")):
        match = pattern.search(path.as_posix())
        if match is None:
            continue
        crosslink = int(match.group(1))
        temperature = float(match.group(2))
        top = path.parent / f"Tg_PU_CL_{crosslink}.top"
        if not top.is_file():
            raise ValueError(f"Missing topology for {path}: {top}.")
        print(f"Analyzing CL{crosslink} at {temperature:.2f} K", flush=True)
        if top not in topology_cache:
            gro = path.parent / f"Tg_PU_CL_{crosslink}.gro"
            if not gro.is_file():
                raise ValueError(f"Missing initial structure for {path}: {gro}.")
            topology = parse_gromacs_topology(top)
            structure = mdtraj.load(str(gro))
            if structure.n_atoms != topology["atom_count"] or structure.unitcell_vectors is None:
                raise ValueError(f"Initial structure and topology are inconsistent: {gro}.")
            initial_diagnostic = _distance_sample(
                structure.xyz[0],
                structure.unitcell_vectors[0],
                topology["heavy_atom_indices"],
                topology["excluded_pairs"],
                topology["bond_pairs"],
                topology["bond_equilibrium_nm"],
            )
            topology_record = {
                "path": str(top),
                "sha256": sha256_file(top),
                "atoms": topology["atom_count"],
                "total_mass_da": topology["total_mass_da"],
                "initial_structure": {
                    "path": str(gro),
                    "sha256": sha256_file(gro),
                    "distance_diagnostic": initial_diagnostic,
                },
            }
            topology_cache[top] = topology, topology_record
        topology, topology_record = topology_cache[top]
        result = analyze_xtc(path, topology, temperature)
        result["crosslink_density_percent"] = crosslink
        result["topology"] = topology_record
        trajectories.append(result)
    observed = {(item["crosslink_density_percent"], item["temperature_k"]) for item in trajectories}
    pilot_complete, full_temperature_ramp_complete, analysis_scope = classify_temperature_scope(observed)
    temperature_trends = {}
    for crosslink in (20, 100):
        rows = sorted(
            (item for item in trajectories if item["crosslink_density_percent"] == crosslink),
            key=lambda item: item["temperature_k"],
        )
        points = [
            {
                "temperature_k": item["temperature_k"],
                "density_g_cm3": item["final_100_ns"]["density_g_cm3"]["mean"],
                "density_temporal_block_sem": item["final_100_ns"]["density_g_cm3"]["temporal_block_sem"],
                "median_nearest_nonbonded_heavy_atom_angstrom": item["final_100_ns"][
                    "median_nearest_nonbonded_heavy_atom_angstrom"
                ]["mean"],
                "spacing_temporal_sample_sem": item["final_100_ns"][
                    "median_nearest_nonbonded_heavy_atom_angstrom"
                ]["temporal_block_sem"],
            }
            for item in rows
        ]
        trend = {"points": points}
        if len(points) >= 2:
            temperatures = np.asarray([point["temperature_k"] for point in points])
            trend["linear_diagnostic_slopes"] = {
                "density_g_cm3_per_k": float(
                    np.polyfit(temperatures, [point["density_g_cm3"] for point in points], 1)[0]
                ),
                "spacing_angstrom_per_k": float(
                    np.polyfit(
                        temperatures,
                        [point["median_nearest_nonbonded_heavy_atom_angstrom"] for point in points],
                        1,
                    )[0]
                ),
            }
        temperature_trends[str(crosslink)] = trend
    artifact = {
        "schema_version": "0.1",
        "analysis_date": date.today().isoformat(),
        "source": {
            "doi": "10.5281/zenodo.21986975",
            "url": "https://zenodo.org/records/21986975",
            "associated_manuscript_doi": "10.26434/chemrxiv.15007171/v3",
            "archive": "CROSSLINKED_PU.zip",
            "archive_size_bytes": 18_595_362_128,
            "archive_md5": "95915b6be1ab42263050449010c43a75",
            "full_archive_md5_verified": False,
            "access_method": (
                "Selected ZIP64 members were fetched with HTTP byte ranges, checked against each ZIP CRC32, "
                "and inventoried with SHA-256; the full 18.6 GB archive was not downloaded."
            ),
        },
        "analysis_runtime": {
            "mdtraj": mdtraj.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
        "analysis_parameters": {
            "equilibrium_window_ps": 100_000,
            "coordinate_chunk_frames": 100,
            "distance_sample_stride_frames": 250,
            "bond_deviation_diagnostic_threshold_nm": 0.08,
            "bond_threshold_preregistered": False,
        },
        "pilot_complete": pilot_complete,
        "full_temperature_ramp_complete": full_temperature_ramp_complete,
        "analysis_scope": analysis_scope,
        "independent_source_studies": 1,
        "independent_trajectory_realizations_per_condition": 1,
        "trajectories": trajectories,
        "temperature_trends": temperature_trends,
        "acceptance_results": [
            {
                "check_id": "inventory",
                "status": "pass" if pilot_complete else "partial",
                "finding": (
                    f"All {len(trajectories)} analyzed trajectory members plus both topology and initial-structure "
                    "pairs have SHA-256 records; ZIP members were CRC32-checked during selective extraction."
                ),
            },
            {
                "check_id": "trajectory_integrity",
                "status": "pass"
                if pilot_complete
                and all(
                    all(
                        row["integrity"][key]
                        for key in (
                            "atom_count_matches_topology",
                            "strictly_increasing_time",
                            "strictly_increasing_steps",
                            "finite_coordinates",
                            "finite_positive_cell_volumes",
                        )
                    )
                    for row in trajectories
                )
                else "partial",
                "finding": "Frame, atom, time, step, coordinate, and periodic-cell checks were executed.",
            },
            {
                "check_id": "physical_stability",
                "status": "failed"
                if any(
                    not row["integrity"]["catastrophic_overlap_absent_at_sampled_frames"]
                    or not row["integrity"]["catastrophic_bond_excursion_absent_at_sampled_frames"]
                    for row in trajectories
                )
                else ("partial" if pilot_complete else "not_tested"),
                "finding": (
                    "Density, overlaps, and topology-relative bond lengths were checked. The diagnostic bond threshold "
                    "was added after inspection, so even a clean result could not be a confirmatory pass."
                ),
            },
            {
                "check_id": "structural_reproduction",
                "status": "partial" if pilot_complete else "not_tested",
                "finding": "Density and a nonbonded heavy-atom packing diagnostic were reproduced; RDFs remain pending.",
            },
            {
                "check_id": "thermal_endpoint_reproduction",
                "status": "partial" if pilot_complete else "not_tested",
                "finding": (
                    "All 17 supplied temperatures were analyzed at both crosslink endpoints; this is still partial "
                    "because one network realization cannot establish a transferable Tg model."
                    if full_temperature_ramp_complete
                    else "Three pilot temperatures were analyzed per endpoint; 17 temperatures are required for Tg fitting."
                ),
            },
            {
                "check_id": "connected_opening_sensitivity",
                "status": "not_tested",
                "finding": "No probe-accessible connected-opening calculation has been run yet.",
            },
            {
                "check_id": "grouped_evaluation",
                "status": "not_tested",
                "finding": "No opening or migration model has been fitted to these trajectories.",
            },
        ],
        "trend_boundary": (
            "The complete 17-temperature ramps support within-system descriptive trends only; one network realization "
            "per condition cannot establish transferable thermal-transition uncertainty, and spacing remains a packing "
            "diagnostic rather than a connected opening."
            if full_temperature_ramp_complete
            else "Three pilot temperatures can test pipeline behavior and broad direction only. The queued 17-temperature "
            "ramps are required for a thermal-transition fit; the spacing curve remains a packing diagnostic."
        ),
        "claim_boundary": (
            "This is a single-study crosslinked-polyether MD audit. Temporal blocks are not independent network "
            "replicates. Results do not validate other polyurethane families, additive diffusion, partitioning, "
            "migrated mass, leaching, or safety."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, default=Path("data/md/pinto-2026"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/md-pilot-results.json"))
    args = parser.parse_args()
    artifact = analyze_directory(args.input_root, args.output)
    print(json.dumps({"pilot_complete": artifact["pilot_complete"], "trajectories": len(artifact["trajectories"])}))


if __name__ == "__main__":
    main()
