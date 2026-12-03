"""Run and summarize Polly's preregistered OpenMM cross-engine diagnostic."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform as python_platform
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from .md_analysis import sha256_file
from .md_anomaly import TopBond, parse_gro, parse_topology_atoms_and_bonds


CL100_PAIR = [30656, 30658]
CL100_DEVIATION_THRESHOLD_NM = 0.08


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _minimum_image_distances(
    positions_nm: np.ndarray, bonds: list[TopBond], box_vectors_nm: np.ndarray
) -> np.ndarray:
    pairs = np.asarray([(bond.first - 1, bond.second - 1) for bond in bonds], dtype=int)
    if positions_nm.ndim != 2 or positions_nm.shape[1] != 3:
        raise ValueError("Positions must have shape (atoms, 3).")
    if pairs.size == 0 or int(pairs.max()) >= len(positions_nm):
        raise ValueError("Topology bond index exceeds the coordinate atom count.")
    box = np.asarray(box_vectors_nm, dtype=float)
    if box.shape != (3, 3) or not np.isfinite(box).all() or abs(np.linalg.det(box)) < 1e-12:
        raise ValueError("Periodic box must be a finite, nonsingular 3x3 matrix.")
    delta = positions_nm[pairs[:, 0]] - positions_nm[pairs[:, 1]]
    fractional = delta @ np.linalg.inv(box)
    delta -= np.round(fractional) @ box
    return np.linalg.norm(delta, axis=1)


def audit_positions(
    topology_path: Path,
    positions_nm: np.ndarray,
    box_vectors_nm: np.ndarray,
    target_pair_1_based: list[int] | None = None,
) -> dict[str, Any]:
    """Measure topology-relative bonds directly from an OpenMM state array."""

    atoms, bonds = parse_topology_atoms_and_bonds(topology_path)
    distances = _minimum_image_distances(positions_nm, bonds, box_vectors_nm)
    equilibrium = np.asarray([bond.equilibrium_nm for bond in bonds], dtype=float)
    deviations = np.abs(distances - equilibrium)
    worst_index = int(np.argmax(deviations))

    def record(index: int) -> dict[str, Any]:
        bond = bonds[index]
        return {
            "pair_1_based": [bond.first, bond.second],
            "atom_names": [atoms[bond.first - 1].atom_name, atoms[bond.second - 1].atom_name],
            "equilibrium_nm": bond.equilibrium_nm,
            "observed_nm": float(distances[index]),
            "absolute_deviation_nm": float(deviations[index]),
        }

    result: dict[str, Any] = {
        "atom_count": int(len(positions_nm)),
        "topology_bond_count": len(bonds),
        "positions_finite": bool(np.isfinite(positions_nm).all()),
        "box_vectors_nm": np.asarray(box_vectors_nm, dtype=float).tolist(),
        "worst_bond": record(worst_index),
    }
    if target_pair_1_based is not None:
        requested = tuple(target_pair_1_based)
        for index, bond in enumerate(bonds):
            if (bond.first, bond.second) == requested or (bond.second, bond.first) == requested:
                result["target_bond"] = record(index)
                break
        else:
            raise ValueError(f"Topology does not contain requested bond {target_pair_1_based}.")
    return result


def _state_arrays(state: Any, unit: Any) -> tuple[np.ndarray, np.ndarray]:
    positions = np.asarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer), dtype=float)
    vectors = state.getPeriodicBoxVectors(asNumpy=True).value_in_unit(unit.nanometer)
    return positions, np.asarray(vectors, dtype=float)


def _state_summary(state: Any, unit: Any, include_kinetic: bool = True) -> dict[str, Any]:
    positions, box = _state_arrays(state, unit)
    potential = float(state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole))
    kinetic = (
        float(state.getKineticEnergy().value_in_unit(unit.kilojoule_per_mole))
        if include_kinetic
        else None
    )
    forces = np.asarray(
        state.getForces(asNumpy=True).value_in_unit(unit.kilojoule_per_mole / unit.nanometer),
        dtype=float,
    )
    force_norms = np.linalg.norm(forces, axis=1)
    energy_values = [potential] if kinetic is None else [potential, kinetic]
    values = np.concatenate((positions.ravel(), box.ravel(), force_norms, energy_values))
    result = {
        "positions_finite": bool(np.isfinite(positions).all()),
        "forces_finite": bool(np.isfinite(forces).all()),
        "energies_finite": bool(
            math.isfinite(potential) and (kinetic is None or math.isfinite(kinetic))
        ),
        "all_state_values_finite": bool(np.isfinite(values).all()),
        "potential_energy_kj_mol": potential,
        "maximum_force_kj_mol_nm": float(force_norms.max()),
        "maximum_force_atom_1_based": int(np.argmax(force_norms)) + 1,
        "box_vectors_nm": box.tolist(),
    }
    if kinetic is not None:
        result["kinetic_energy_kj_mol"] = kinetic
        result["total_energy_kj_mol"] = potential + kinetic
    return result


def _apply_bonded_periodic_semantics(system: Any, protocol: dict[str, Any]) -> list[str]:
    """Apply GROMACS minimum-image semantics to OpenMM bonded forces when requested."""

    if not protocol["engine"].get("gromacs_bonded_pbc_semantics", False):
        return []
    eligible = {"HarmonicBondForce", "HarmonicAngleForce", "PeriodicTorsionForce"}
    changed = []
    for force in system.getForces():
        if type(force).__name__ in eligible:
            force.setUsesPeriodicBoundaryConditions(True)
            changed.append(type(force).__name__)
    return changed


def _force_energy_decomposition(context: Any, system: Any, unit: Any) -> dict[str, float]:
    result = {}
    for index, force in enumerate(system.getForces()):
        force.setForceGroup(index)
    context.reinitialize(preserveState=True)
    for index, force in enumerate(system.getForces()):
        result[f"{index}:{type(force).__name__}"] = float(
            context.getState(getEnergy=True, groups={index})
            .getPotentialEnergy()
            .value_in_unit(unit.kilojoule_per_mole)
        )
    return result


def _write_state_files(folder: Path, label: str, state: Any, unit: Any, xml_serializer: Any) -> None:
    positions, box = _state_arrays(state, unit)
    np.save(folder / f"{label}-positions-nm.npy", positions)
    np.save(folder / f"{label}-box-vectors-nm.npy", box)
    (folder / f"{label}-state.xml").write_text(xml_serializer.serialize(state), encoding="utf-8")


def _parse_state_data(path: Path) -> dict[str, Any]:
    with path.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    if not rows:
        raise ValueError(f"No OpenMM state-data rows in {path}")
    numeric: dict[str, list[float]] = {}
    for key in rows[0]:
        normalized = key.lstrip('#"').rstrip('"')
        numeric[normalized] = [float(row[key]) for row in rows]
    if not all(math.isfinite(value) for values in numeric.values() for value in values):
        raise ValueError(f"Non-finite OpenMM state-data value in {path}")
    return {
        "records": len(rows),
        "columns": {
            key: {
                "minimum": min(values),
                "maximum": max(values),
                "mean": float(np.mean(values)),
                "final": values[-1],
            }
            for key, values in numeric.items()
        },
    }


def _input_identity_check(topology_path: Path, coordinates_path: Path) -> dict[str, Any]:
    top_atoms, _ = parse_topology_atoms_and_bonds(topology_path)
    gro_atoms, _ = parse_gro(coordinates_path)
    mismatches = sum(
        (top.index, top.residue_number, top.residue_name, top.atom_name)
        != (gro.index, gro.residue_number, gro.residue_name, gro.atom_name)
        for top, gro in zip(top_atoms, gro_atoms)
    )
    return {
        "topology_atom_count": len(top_atoms),
        "coordinate_atom_count": len(gro_atoms),
        "compared_atom_count": min(len(top_atoms), len(gro_atoms)),
        "identity_mismatch_count": mismatches,
    }


def _system_result_path(run_dir: Path, label: str) -> Path:
    return run_dir / label / "result.json"


def run_system(repo_root: Path, run_dir: Path, protocol: dict[str, Any], label: str) -> dict[str, Any]:
    try:
        import openmm
        from openmm import XmlSerializer, app, unit
    except ImportError as exc:  # pragma: no cover - exercised only without optional dependency
        raise RuntimeError("OpenMM is required; install the project with its openmm extra.") from exc

    system_protocol = protocol["inputs"][label]
    coordinates_path = repo_root / system_protocol["coordinates"]
    topology_path = repo_root / system_protocol["topology"]
    folder = run_dir / label
    folder.mkdir(parents=True, exist_ok=False)
    started = _utc_now()

    gro = app.GromacsGroFile(str(coordinates_path))
    top = app.GromacsTopFile(
        str(topology_path), periodicBoxVectors=gro.getPeriodicBoxVectors()
    )
    platform = openmm.Platform.getPlatformByName(protocol["engine"]["platform"])
    platform_properties = protocol["engine"]["platform_properties"]
    common = protocol["shared_with_gromacs_diagnostic"]
    cutoff = common["nonbonded_cutoff_nm"] * unit.nanometer

    system_em = top.createSystem(
        nonbondedMethod=app.PME,
        nonbondedCutoff=cutoff,
        constraints=None,
        rigidWater=False,
    )
    em_periodic_forces = _apply_bonded_periodic_semantics(system_em, protocol)
    integrator_em = openmm.VerletIntegrator(common["timestep_ps"] * unit.picoseconds)
    context = openmm.Context(system_em, integrator_em, platform, platform_properties)
    context.setPositions(gro.positions)
    input_energy_decomposition = _force_energy_decomposition(context, system_em, unit)
    initial_state = context.getState(getPositions=True, getEnergy=True, getForces=True)
    initial_positions, initial_box = _state_arrays(initial_state, unit)

    (folder / "system-em.xml").write_text(XmlSerializer.serialize(system_em), encoding="utf-8")
    (folder / "integrator-em.xml").write_text(
        XmlSerializer.serialize(integrator_em), encoding="utf-8"
    )
    _write_state_files(folder, "input", initial_state, unit, XmlSerializer)

    minimize_started = time.perf_counter()
    openmm.LocalEnergyMinimizer.minimize(
        context,
        common.get(
            "openmm_rms_force_tolerance_kj_mol_nm",
            common["energy_minimization_tolerance_kj_mol_nm"],
        )
        * unit.kilojoule_per_mole
        / unit.nanometer,
        common["energy_minimization_maximum_iterations"],
    )
    minimization_seconds = time.perf_counter() - minimize_started
    minimized_state = context.getState(getPositions=True, getEnergy=True, getForces=True)
    minimized_summary = _state_summary(minimized_state, unit, include_kinetic=False)
    minimized_positions, minimized_box = _state_arrays(minimized_state, unit)
    _write_state_files(folder, "minimized", minimized_state, unit, XmlSerializer)
    required_maximum_force = common.get("required_maximum_force_kj_mol_nm")
    if (
        required_maximum_force is not None
        and minimized_summary["maximum_force_kj_mol_nm"] > required_maximum_force
    ):
        raise RuntimeError(
            "Minimized maximum force "
            f"{minimized_summary['maximum_force_kj_mol_nm']:.6f} kJ/mol/nm exceeds "
            f"the required {required_maximum_force:.6f} kJ/mol/nm gate."
        )
    del context, integrator_em, system_em

    nvt_protocol = next(stage for stage in protocol["stages"] if stage["name"] == "nvt_smoke_test")
    constraint_name = nvt_protocol.get("constraints", "HBonds")
    constraints = None if constraint_name.lower() == "none" else app.HBonds
    system_nvt = top.createSystem(
        nonbondedMethod=app.PME,
        nonbondedCutoff=cutoff,
        constraints=constraints,
        rigidWater=False,
    )
    nvt_periodic_forces = _apply_bonded_periodic_semantics(system_nvt, protocol)
    integrator_nvt = openmm.LangevinMiddleIntegrator(
        nvt_protocol["temperature_k"] * unit.kelvin,
        nvt_protocol["friction_per_ps"] / unit.picosecond,
        nvt_protocol["timestep_ps"] * unit.picoseconds,
    )
    integrator_nvt.setRandomNumberSeed(system_protocol["velocity_seed"])
    simulation = app.Simulation(
        top.topology, system_nvt, integrator_nvt, platform, platform_properties
    )
    simulation.context.setPositions(minimized_positions * unit.nanometer)
    simulation.context.setVelocitiesToTemperature(
        nvt_protocol["temperature_k"] * unit.kelvin, system_protocol["velocity_seed"]
    )
    nvt_initial_state = simulation.context.getState(
        getPositions=True, getVelocities=True, getEnergy=True, getForces=True
    )

    (folder / "system-nvt.xml").write_text(XmlSerializer.serialize(system_nvt), encoding="utf-8")
    (folder / "integrator-nvt.xml").write_text(
        XmlSerializer.serialize(integrator_nvt), encoding="utf-8"
    )
    (folder / "nvt-initial-state.xml").write_text(
        XmlSerializer.serialize(nvt_initial_state), encoding="utf-8"
    )
    state_data_path = folder / "nvt-state-data.csv"
    state_data_handle = state_data_path.open("w", encoding="utf-8", newline="")
    simulation.reporters.append(
        app.StateDataReporter(
            state_data_handle,
            protocol["outputs"]["state_data_interval_steps"],
            step=True,
            time=True,
            potentialEnergy=True,
            kineticEnergy=True,
            totalEnergy=True,
            temperature=True,
            volume=True,
            density=True,
            speed=True,
            separator=",",
        )
    )
    simulation.reporters.append(
        app.DCDReporter(
            str(folder / "nvt-trajectory.dcd"),
            protocol["outputs"]["trajectory_interval_steps"],
            enforcePeriodicBox=False,
        )
    )
    simulation.reporters.append(
        app.CheckpointReporter(
            str(folder / "nvt-checkpoint.chk"),
            protocol["outputs"]["checkpoint_interval_steps"],
        )
    )
    nvt_started = time.perf_counter()
    simulation.step(nvt_protocol["steps"])
    nvt_seconds = time.perf_counter() - nvt_started
    final_state = simulation.context.getState(
        getPositions=True, getVelocities=True, getEnergy=True, getForces=True
    )
    simulation.saveCheckpoint(str(folder / "nvt-final-checkpoint.chk"))
    state_data_handle.close()
    _write_state_files(folder, "nvt-final", final_state, unit, XmlSerializer)

    target = CL100_PAIR if label == "CL100" else None
    stages = {
        "input": audit_positions(topology_path, initial_positions, initial_box, target),
        "minimized": audit_positions(topology_path, minimized_positions, minimized_box, target),
    }
    final_positions, final_box = _state_arrays(final_state, unit)
    stages["nvt_final"] = audit_positions(topology_path, final_positions, final_box, target)
    result: dict[str, Any] = {
        "schema_version": "0.1",
        "system": label,
        "crosslink_density_percent": 20 if label == "CL20" else 100,
        "started_at_utc": started,
        "completed_at_utc": _utc_now(),
        "input": {
            "coordinates": str(coordinates_path.relative_to(repo_root)),
            "coordinates_sha256": sha256_file(coordinates_path),
            "topology": str(topology_path.relative_to(repo_root)),
            "topology_sha256": sha256_file(topology_path),
            "identity_check": _input_identity_check(topology_path, coordinates_path),
        },
        "execution": {
            "platform": platform.getName(),
            "platform_properties": platform_properties,
            "velocity_seed": system_protocol["velocity_seed"],
            "minimization_wall_seconds": minimization_seconds,
            "nvt_wall_seconds": nvt_seconds,
            "nvt_steps": nvt_protocol["steps"],
            "nvt_duration_ps": nvt_protocol["duration_ps"],
            "nvt_constraints": constraint_name,
            "bonded_periodic_forces_em": em_periodic_forces,
            "bonded_periodic_forces_nvt": nvt_periodic_forces,
        },
        "state": {
            "input": _state_summary(initial_state, unit, include_kinetic=False),
            "minimized": minimized_summary,
            "nvt_initial": _state_summary(nvt_initial_state, unit),
            "nvt_final": _state_summary(final_state, unit),
        },
        "input_energy_decomposition_kj_mol": input_energy_decomposition,
        "stages": stages,
        "nvt_state_data": _parse_state_data(state_data_path),
    }
    if label == "CL100":
        final_target = stages["nvt_final"]["target_bond"]
        result["preregistered_target_bond"] = {
            "diagnostic_threshold_absolute_deviation_nm": CL100_DEVIATION_THRESHOLD_NM,
            "passed_after_nvt": final_target["absolute_deviation_nm"]
            <= CL100_DEVIATION_THRESHOLD_NM,
            "stages": {name: stage["target_bond"] for name, stage in stages.items()},
        }
    _system_result_path(run_dir, label).write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def _write_checksums(run_dir: Path) -> None:
    lines = []
    for path in sorted(run_dir.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            relative = path.relative_to(run_dir)
            lines.append(f"{sha256_file(path)}  {relative}")
    (run_dir / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def initialize_run(repo_root: Path, run_dir: Path, protocol_path: Path) -> dict[str, Any]:
    if run_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing run directory: {run_dir}")
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if not protocol.get("preregistered_before_run"):
        raise ValueError("Protocol must be preregistered before execution.")
    run_dir.mkdir(parents=True)
    shutil.copy2(protocol_path, run_dir / "protocol.json")
    (run_dir / "started-at-utc.txt").write_text(_utc_now() + "\n", encoding="utf-8")
    try:
        import openmm
        import numpy
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("OpenMM and NumPy are required for execution.") from exc
    environment = {
        "python": sys.version,
        "python_implementation": python_platform.python_implementation(),
        "operating_system": python_platform.platform(),
        "machine": python_platform.machine(),
        "openmm": openmm.__version__,
        "numpy": numpy.__version__,
    }
    (run_dir / "environment.json").write_text(
        json.dumps(environment, indent=2) + "\n", encoding="utf-8"
    )
    return protocol


def execute(repo_root: Path, run_dir: Path, protocol_path: Path) -> dict[str, Any]:
    protocol = initialize_run(repo_root, run_dir, protocol_path)
    results = []
    try:
        for label in protocol["source"]["systems"]:
            results.append(run_system(repo_root, run_dir, protocol, label))
    except Exception as exc:
        failure = {
            "failed_at_utc": _utc_now(),
            "exception_type": type(exc).__name__,
            "message": str(exc),
        }
        (run_dir / "failure.json").write_text(
            json.dumps(failure, indent=2) + "\n", encoding="utf-8"
        )
        _write_checksums(run_dir)
        raise
    (run_dir / "completed-at-utc.txt").write_text(_utc_now() + "\n", encoding="utf-8")
    _write_checksums(run_dir)
    return {"protocol_id": protocol["protocol_id"], "systems": results}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("research/md-openmm-cross-engine/protocol.json"),
    )
    parser.add_argument(
        "--run-dir",
        type=Path,
        default=Path("data/md/polly-openmm-cross-engine-2026-12-01/v1"),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    repo_root = args.repo_root.resolve()
    protocol_path = args.protocol if args.protocol.is_absolute() else repo_root / args.protocol
    run_dir = args.run_dir if args.run_dir.is_absolute() else repo_root / args.run_dir
    result = execute(repo_root, run_dir, protocol_path)
    print(json.dumps({"protocol_id": result["protocol_id"], "completed_systems": [item["system"] for item in result["systems"]]}))


if __name__ == "__main__":
    main()
