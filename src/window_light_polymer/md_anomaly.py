"""Reproduce and localize topology/coordinate bond anomalies in GROMACS inputs."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from .md_analysis import sha256_file


@dataclass(frozen=True)
class GroAtom:
    index: int
    residue_number: int
    residue_name: str
    atom_name: str
    xyz_nm: tuple[float, float, float]


@dataclass(frozen=True)
class TopAtom:
    index: int
    residue_number: int
    residue_name: str
    atom_name: str


@dataclass(frozen=True)
class TopBond:
    first: int
    second: int
    equilibrium_nm: float
    force_constant_kj_mol_nm2: float | None


def parse_gro(path: Path) -> tuple[list[GroAtom], np.ndarray]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < 4:
        raise ValueError(f"Invalid GRO file: {path}")
    expected = int(lines[1].strip())
    atom_lines = lines[2 : 2 + expected]
    if len(atom_lines) != expected:
        raise ValueError(f"Truncated GRO atom table: {path}")
    atoms = [
        GroAtom(
            index=int(line[15:20]),
            residue_number=int(line[:5]),
            residue_name=line[5:10].strip(),
            atom_name=line[10:15].strip(),
            xyz_nm=(float(line[20:28]), float(line[28:36]), float(line[36:44])),
        )
        for line in atom_lines
    ]
    box_fields = [float(value) for value in lines[2 + expected].split()]
    if len(box_fields) != 3:
        raise ValueError("Only orthorhombic GRO cells are supported by this audit.")
    box = np.asarray(box_fields, dtype=float)
    if np.any(box <= 0):
        raise ValueError(f"Invalid GRO cell: {path}")
    return atoms, box


def parse_topology_atoms_and_bonds(path: Path) -> tuple[list[TopAtom], list[TopBond]]:
    section = ""
    atoms: list[TopAtom] = []
    bonds: list[TopBond] = []
    with path.open(encoding="utf-8", errors="replace") as source:
        for raw in source:
            line = raw.split(";", 1)[0].strip()
            if not line:
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip().lower()
                continue
            fields = line.split()
            if section == "atoms" and len(fields) >= 5:
                atoms.append(
                    TopAtom(
                        index=int(fields[0]),
                        residue_number=int(fields[2]),
                        residue_name=fields[3],
                        atom_name=fields[4],
                    )
                )
            elif section == "bonds" and len(fields) >= 4:
                bonds.append(
                    TopBond(
                        first=int(fields[0]),
                        second=int(fields[1]),
                        equilibrium_nm=float(fields[3]),
                        force_constant_kj_mol_nm2=float(fields[4]) if len(fields) >= 5 else None,
                    )
                )
    if not atoms or not bonds:
        raise ValueError(f"Missing [ atoms ] or [ bonds ] data in {path}")
    return atoms, bonds


def _bond_distances(atoms: list[GroAtom], bonds: list[TopBond], box: np.ndarray) -> np.ndarray:
    coordinates = np.asarray([atom.xyz_nm for atom in atoms], dtype=float)
    pairs = np.asarray([(bond.first - 1, bond.second - 1) for bond in bonds], dtype=int)
    if int(pairs.max()) >= len(atoms):
        raise ValueError("Topology bond index exceeds the coordinate atom count.")
    delta = coordinates[pairs[:, 0]] - coordinates[pairs[:, 1]]
    delta -= box * np.round(delta / box)
    return np.linalg.norm(delta, axis=1)


def _atom_record(atom: TopAtom) -> dict[str, Any]:
    return {
        "index_1_based": atom.index,
        "residue_number": atom.residue_number,
        "residue_name": atom.residue_name,
        "atom_name": atom.atom_name,
    }


def _pair_record(
    bond: TopBond, distance_nm: float, topology_atoms: list[TopAtom]
) -> dict[str, Any]:
    return {
        "pair_1_based": [bond.first, bond.second],
        "atoms": [_atom_record(topology_atoms[bond.first - 1]), _atom_record(topology_atoms[bond.second - 1])],
        "equilibrium_nm": bond.equilibrium_nm,
        "observed_nm": float(distance_nm),
        "absolute_deviation_nm": float(abs(distance_nm - bond.equilibrium_nm)),
        "force_constant_kj_mol_nm2": bond.force_constant_kj_mol_nm2,
    }


def measure_pair(topology_path: Path, coordinate_path: Path, pair_1_based: list[int]) -> dict[str, Any]:
    topology_atoms, bonds = parse_topology_atoms_and_bonds(topology_path)
    coordinate_atoms, box = parse_gro(coordinate_path)
    distances = _bond_distances(coordinate_atoms, bonds, box)
    requested = tuple(pair_1_based)
    for index, bond in enumerate(bonds):
        if (bond.first, bond.second) == requested or (bond.second, bond.first) == requested:
            record = _pair_record(bond, distances[index], topology_atoms)
            gro_atoms = [coordinate_atoms[bond.first - 1], coordinate_atoms[bond.second - 1]]
            record["coordinate_atoms"] = [
                {
                    "index_1_based": atom.index,
                    "residue_number": atom.residue_number,
                    "residue_name": atom.residue_name,
                    "atom_name": atom.atom_name,
                }
                for atom in gro_atoms
            ]
            record["topology_coordinate_identity_match"] = all(
                (top["index_1_based"], top["residue_number"], top["residue_name"], top["atom_name"])
                == (gro.index, gro.residue_number, gro.residue_name, gro.atom_name)
                for top, gro in zip(record["atoms"], gro_atoms)
            )
            return record
    raise ValueError(f"Topology does not contain requested bond {pair_1_based}.")


def audit_structure(topology_path: Path, coordinate_path: Path) -> dict[str, Any]:
    topology_atoms, bonds = parse_topology_atoms_and_bonds(topology_path)
    coordinate_atoms, box = parse_gro(coordinate_path)
    if len(topology_atoms) > len(coordinate_atoms):
        raise ValueError("The coordinate file has fewer atoms than the topology.")
    identity_mismatches = []
    for top, gro in zip(topology_atoms, coordinate_atoms):
        if (top.index, top.residue_number, top.residue_name, top.atom_name) != (
            gro.index,
            gro.residue_number,
            gro.residue_name,
            gro.atom_name,
        ):
            identity_mismatches.append({"topology": _atom_record(top), "coordinate_atom_name": gro.atom_name})
    distances = _bond_distances(coordinate_atoms, bonds, box)
    deviations = np.abs(distances - np.asarray([bond.equilibrium_nm for bond in bonds]))
    worst_index = int(np.argmax(deviations))
    worst = bonds[worst_index]
    first = topology_atoms[worst.first - 1]
    second = topology_atoms[worst.second - 1]
    cohort_indices = [
        index
        for index, bond in enumerate(bonds)
        if topology_atoms[bond.first - 1].residue_number == topology_atoms[bond.second - 1].residue_number
        and topology_atoms[bond.first - 1].residue_name == first.residue_name
        and {topology_atoms[bond.first - 1].atom_name, topology_atoms[bond.second - 1].atom_name}
        == {first.atom_name, second.atom_name}
    ]
    cohort = distances[cohort_indices]
    cohort_without_worst = np.delete(cohort, cohort_indices.index(worst_index))
    incident_indices = [
        index for index, bond in enumerate(bonds) if worst.first in (bond.first, bond.second) or worst.second in (bond.first, bond.second)
    ]
    harmonic_energy = None
    if worst.force_constant_kj_mol_nm2 is not None:
        harmonic_energy = 0.5 * worst.force_constant_kj_mol_nm2 * float(deviations[worst_index] ** 2)
    return {
        "topology": {"path": str(topology_path), "sha256": sha256_file(topology_path), "atom_count": len(topology_atoms)},
        "coordinates": {"path": str(coordinate_path), "sha256": sha256_file(coordinate_path), "atom_count": len(coordinate_atoms)},
        "atom_identity_alignment": {
            "compared_atoms": len(topology_atoms),
            "mismatch_count": len(identity_mismatches),
            "first_mismatches": identity_mismatches[:5],
        },
        "worst_bond": {
            **_pair_record(worst, distances[worst_index], topology_atoms),
            "implied_harmonic_energy_kj_mol": harmonic_energy,
        },
        "equivalent_same_residue_bonds": {
            "residue_name": first.residue_name,
            "atom_names": sorted((first.atom_name, second.atom_name)),
            "count": len(cohort_indices),
            "excluding_worst_count": len(cohort_without_worst),
            "excluding_worst_min_nm": float(cohort_without_worst.min()) if len(cohort_without_worst) else None,
            "excluding_worst_median_nm": float(np.median(cohort_without_worst)) if len(cohort_without_worst) else None,
            "excluding_worst_max_nm": float(cohort_without_worst.max()) if len(cohort_without_worst) else None,
        },
        "incident_bonds": [
            _pair_record(bonds[index], distances[index], topology_atoms) for index in incident_indices
        ],
    }


def trajectory_persistence(path: Path, pair_1_based: list[int]) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    observations = []
    temperatures = set()
    for trajectory in data["trajectories"]:
        if trajectory["crosslink_density_percent"] != 100:
            continue
        temperatures.add(float(trajectory["temperature_k"]))
        for sample in trajectory["distance_samples"]:
            diagnostic = sample.get("topology_bond_diagnostic")
            if diagnostic and diagnostic["worst_pair_1_based"] == pair_1_based:
                observations.append(float(diagnostic["worst_pair_observed_nm"]))
    if not observations:
        raise ValueError(f"No trajectory observations found for pair {pair_1_based}.")
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "temperature_count": len(temperatures),
        "sample_count": len(observations),
        "observed_min_nm": min(observations),
        "observed_max_nm": max(observations),
    }


def build_audit(
    topology_path: Path,
    coordinate_path: Path,
    trajectory_analysis_path: Path,
    reference_topology_path: Path | None = None,
    reference_coordinate_path: Path | None = None,
) -> dict[str, Any]:
    primary = audit_structure(topology_path, coordinate_path)
    pair = primary["worst_bond"]["pair_1_based"]
    result: dict[str, Any] = {
        "schema_version": "0.1",
        "audit_date": date.today().isoformat(),
        "source_doi": "10.5281/zenodo.21986975",
        "conclusion": "unresolved_deposited_topology_coordinate_mismatch",
        "primary_structure": primary,
        "trajectory_persistence": trajectory_persistence(trajectory_analysis_path, pair),
        "resolution": {
            "physical_stability_cleared": False,
            "threshold_changed": False,
            "required_evidence": [
                "A corrected, versioned topology/coordinate/trajectory set from the source authors, or",
                "the exact production TPR plus logs showing which bonded graph generated the deposited trajectories, followed by",
                "a preregistered rerun of stability and connected-opening checks on corrected inputs.",
            ],
        },
    }
    if reference_topology_path is not None or reference_coordinate_path is not None:
        if reference_topology_path is None or reference_coordinate_path is None:
            raise ValueError("Both reference topology and coordinate paths are required.")
        result["separate_package_crosscheck"] = {
            "description": "Water-solvated CL100 package derived from the same deposited network.",
            "topology": {
                "path": str(reference_topology_path),
                "sha256": sha256_file(reference_topology_path),
            },
            "coordinates": {
                "path": str(reference_coordinate_path),
                "sha256": sha256_file(reference_coordinate_path),
            },
            "target_bond": measure_pair(reference_topology_path, reference_coordinate_path, pair),
        }
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topology", type=Path, required=True)
    parser.add_argument("--coordinates", type=Path, required=True)
    parser.add_argument("--trajectory-analysis", type=Path, required=True)
    parser.add_argument("--reference-topology", type=Path)
    parser.add_argument("--reference-coordinates", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = build_audit(
        args.topology,
        args.coordinates,
        args.trajectory_analysis,
        args.reference_topology,
        args.reference_coordinates,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
