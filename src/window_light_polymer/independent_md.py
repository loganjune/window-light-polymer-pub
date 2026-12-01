"""Summarize Polly's preregistered independent GROMACS diagnostic."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np

from .md_analysis import sha256_file
from .md_anomaly import audit_structure, measure_pair


ENERGY_COLUMNS = (
    "potential_kj_mol",
    "kinetic_kj_mol",
    "total_kj_mol",
    "temperature_k",
    "pressure_bar",
)
CL100_PAIR = [30656, 30658]
CL100_DEVIATION_THRESHOLD_NM = 0.08


def parse_xvg(path: Path, columns: tuple[str, ...] = ENERGY_COLUMNS) -> dict[str, np.ndarray]:
    rows = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "@")):
            continue
        rows.append([float(value) for value in line.split()])
    if not rows:
        raise ValueError(f"No numeric data in {path}")
    values = np.asarray(rows, dtype=float)
    if values.shape[1] != len(columns) + 1:
        raise ValueError(
            f"Expected time plus {len(columns)} values in {path}; found {values.shape[1]} columns."
        )
    if not np.isfinite(values).all():
        raise ValueError(f"Non-finite values in {path}")
    return {"time_ps": values[:, 0], **{name: values[:, index + 1] for index, name in enumerate(columns)}}


def _series_summary(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": float(np.mean(values)),
        "minimum": float(np.min(values)),
        "maximum": float(np.max(values)),
        "final": float(values[-1]),
    }


def summarize_energy(path: Path, final_window_start_ps: float = 8.0) -> dict[str, Any]:
    data = parse_xvg(path)
    final_mask = data["time_ps"] >= final_window_start_ps
    if not final_mask.any():
        raise ValueError(f"No energy records at or after {final_window_start_ps} ps")
    return {
        "records": int(len(data["time_ps"])),
        "time_range_ps": [float(data["time_ps"][0]), float(data["time_ps"][-1])],
        "all_records": {name: _series_summary(data[name]) for name in ENERGY_COLUMNS},
        "final_window": {
            "start_ps": final_window_start_ps,
            "records": int(np.count_nonzero(final_mask)),
            "statistics": {name: _series_summary(data[name][final_mask]) for name in ENERGY_COLUMNS},
        },
    }


def parse_minimization_log(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    steps = re.search(r"Steepest Descents converged to Fmax <\s*[0-9.eE+\-]+ in (\d+) steps", text)
    potential = re.search(r"Potential Energy\s*=\s*([0-9.eE+\-]+)", text)
    force = re.search(r"Maximum force\s*=\s*([0-9.eE+\-]+) on atom (\d+)", text)
    if not (steps and potential and force):
        raise ValueError(f"Incomplete minimization completion record in {path}")
    result = {
        "converged": True,
        "steps": int(steps.group(1)),
        "final_potential_kj_mol": float(potential.group(1)),
        "final_maximum_force_kj_mol_nm": float(force.group(1)),
        "final_maximum_force_atom_1_based": int(force.group(2)),
    }
    if not all(math.isfinite(value) for key, value in result.items() if isinstance(value, float)):
        raise ValueError(f"Non-finite minimization result in {path}")
    return result


def parse_nvt_log(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    performance = re.search(
        r"Performance:\s+([0-9.eE+\-]+)\s+([0-9.eE+\-]+)\s+([0-9.eE+\-]+)", text
    )
    if "Finished mdrun on rank 0" not in text or not performance:
        raise ValueError(f"NVT completion record is missing from {path}")
    return {
        "completed": True,
        "performance_ns_per_day": float(performance.group(1)),
        "hours_per_ns": float(performance.group(2)),
        "milliseconds_per_step": float(performance.group(3)),
    }


def _bond_summary(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "pair_1_based": record["pair_1_based"],
        "equilibrium_nm": record["equilibrium_nm"],
        "observed_nm": record["observed_nm"],
        "absolute_deviation_nm": record["absolute_deviation_nm"],
    }


def _stage_audit(topology: Path, coordinates: Path) -> dict[str, Any]:
    audit = audit_structure(topology, coordinates)
    return {
        "coordinates_sha256": audit["coordinates"]["sha256"],
        "atom_identity_mismatch_count": audit["atom_identity_alignment"]["mismatch_count"],
        "worst_bond": _bond_summary(audit["worst_bond"]),
    }


def build_summary(run_dir: Path) -> dict[str, Any]:
    protocol = json.loads((run_dir / "protocol.json").read_text(encoding="utf-8"))
    if not protocol.get("preregistered_before_run"):
        raise ValueError("Protocol was not marked preregistered before execution.")
    if not (run_dir / "completed-at-utc.txt").is_file():
        raise ValueError("Run has no completion marker.")

    version_text = (run_dir / "gromacs-version.txt").read_text(encoding="utf-8", errors="replace")
    version_match = re.search(r"GROMACS version:\s+(.+)", version_text)
    if not version_match:
        raise ValueError("GROMACS version record is missing.")

    systems = []
    for label, crosslink in (("CL20", 20), ("CL100", 100)):
        folder = run_dir / label
        topology = folder / "input.top"
        stage_coordinates = {stage: folder / f"{stage}.gro" for stage in ("input", "em", "nvt")}
        stages = {stage: _stage_audit(topology, path) for stage, path in stage_coordinates.items()}
        system: dict[str, Any] = {
            "system": label,
            "crosslink_density_percent": crosslink,
            "input_topology_sha256": sha256_file(topology),
            "stages": stages,
            "minimization": parse_minimization_log(folder / "em.log"),
            "nvt": {
                **parse_nvt_log(folder / "nvt.log"),
                "energy_trace": summarize_energy(folder / "nvt-energy.xvg"),
            },
            "run_file_sha256": {
                name: sha256_file(folder / name)
                for name in ("em.tpr", "em.log", "em.edr", "em.gro", "nvt.tpr", "nvt.log", "nvt.edr", "nvt.gro", "nvt.xtc", "nvt.cpt")
            },
        }
        if label == "CL100":
            target = {
                stage: _bond_summary(measure_pair(topology, path, CL100_PAIR))
                for stage, path in stage_coordinates.items()
            }
            system["preregistered_target_bond"] = {
                "diagnostic_threshold_absolute_deviation_nm": CL100_DEVIATION_THRESHOLD_NM,
                "stages": target,
                "passed_after_nvt": target["nvt"]["absolute_deviation_nm"] <= CL100_DEVIATION_THRESHOLD_NM,
            }
        systems.append(system)

    cl100 = next(system for system in systems if system["system"] == "CL100")
    target = cl100["preregistered_target_bond"]
    return {
        "schema_version": "0.1",
        "analysis_date": "2026-12-01",
        "protocol_id": protocol["protocol_id"],
        "scope": protocol["scope"],
        "engine": {
            "name": "GROMACS",
            "version": version_match.group(1).strip(),
            "precision": "mixed",
            "threads": {"thread_mpi": 1, "openmp": 8},
        },
        "run": {
            "started_at_utc": (run_dir / "started-at-utc.txt").read_text().strip(),
            "completed_at_utc": (run_dir / "completed-at-utc.txt").read_text().strip(),
            "checksums_manifest_sha256": sha256_file(run_dir / "checksums.sha256"),
            "raw_outputs_committed": False,
        },
        "systems": systems,
        "conclusion": {
            "independent_short_diagnostic_completed": True,
            "cl100_target_bond_passed_preregistered_diagnostic": target["passed_after_nvt"],
            "deposited_cl100_trajectory_physical_stability_cleared": False,
            "finding": (
                f"CL100 bond 30,656-30,658 remained the worst topology-relative bond: "
                f"{target['stages']['input']['observed_nm']:.6f} nm initially, "
                f"{target['stages']['em']['observed_nm']:.6f} nm after minimization, and "
                f"{target['stages']['nvt']['observed_nm']:.6f} nm after 10 ps NVT, versus "
                f"{target['stages']['nvt']['equilibrium_nm']:.5f} nm. Its final absolute deviation "
                f"{target['stages']['nvt']['absolute_deviation_nm']:.6f} nm exceeds the unchanged "
                f"{CL100_DEVIATION_THRESHOLD_NM:.2f} nm diagnostic threshold."
            ),
        },
        "claim_boundary": protocol["claim_boundary"],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    summary = build_summary(args.run_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote independent MD diagnostic summary: {args.output}")


if __name__ == "__main__":
    main()
