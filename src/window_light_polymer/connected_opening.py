"""Grid-estimated periodic connected-opening diagnostics for polyurethane MD.

This is an exploratory geometric calculation.  It estimates the largest hard
sphere that can cross an orthorhombic periodic cell along each axis after
representing every atom by half its GROMACS Lennard-Jones sigma.  It does not
estimate diffusion, partitioning, migrated mass, leaching, exposure, or safety.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree


EXPECTED_TEMPERATURES_K = tuple(50.15 + 25.0 * index for index in range(17))
FINAL_WINDOW_FRAME_INDICES = (750, 1000, 1250)
AXIS_NAMES = ("x", "y", "z")


@dataclass(frozen=True)
class GridDefinition:
    counts: tuple[int, int, int]
    spacing_nm: tuple[float, float, float]

    @property
    def maximum_center_sampling_error_nm(self) -> float:
        return 0.5 * math.sqrt(sum(value * value for value in self.spacing_nm))


def parse_lj_radii(path: Path) -> np.ndarray:
    """Return per-atom hard radii as half the topology LJ sigma."""

    section = ""
    sigma_by_type: dict[str, float] = {}
    atom_types: list[str] = []
    with path.open(encoding="utf-8", errors="replace") as source:
        for raw in source:
            line = raw.split(";", 1)[0].strip()
            if not line:
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip().lower()
                continue
            fields = line.split()
            if section == "atomtypes" and len(fields) >= 6:
                sigma_by_type[fields[0]] = float(fields[-2])
            elif section == "atoms" and len(fields) >= 2:
                atom_types.append(fields[1])
    if not sigma_by_type or not atom_types:
        raise ValueError(f"Topology lacks [ atomtypes ] or [ atoms ] entries: {path}")
    missing = sorted(set(atom_types) - sigma_by_type.keys())
    if missing:
        raise ValueError(f"Atom types lack LJ sigma values in {path}: {', '.join(missing)}")
    radii = np.asarray([sigma_by_type[value] / 2.0 for value in atom_types], dtype=np.float64)
    if not np.all(np.isfinite(radii)) or np.any(radii <= 0):
        raise ValueError(f"Topology contains invalid LJ sigma values: {path}")
    return radii


def grid_definition(box_lengths_nm: np.ndarray, requested_spacing_nm: float) -> GridDefinition:
    if requested_spacing_nm <= 0 or box_lengths_nm.shape != (3,) or np.any(box_lengths_nm <= 0):
        raise ValueError("Grid spacing and all three orthorhombic box lengths must be positive")
    counts = tuple(max(4, int(math.ceil(float(length) / requested_spacing_nm))) for length in box_lengths_nm)
    spacing = tuple(float(length) / count for length, count in zip(box_lengths_nm, counts))
    return GridDefinition(counts=counts, spacing_nm=spacing)


def clearance_grid(
    coordinates_nm: np.ndarray,
    box_vectors_nm: np.ndarray,
    atom_radii_nm: np.ndarray,
    requested_spacing_nm: float = 0.10,
    neighbour_count: int = 16,
    slab_points: int = 100_000,
) -> tuple[np.ndarray, GridDefinition]:
    """Sample distance to the nearest LJ surface on a periodic regular grid."""

    if coordinates_nm.ndim != 2 or coordinates_nm.shape[1] != 3:
        raise ValueError("Coordinates must have shape (atoms, 3)")
    if len(atom_radii_nm) != len(coordinates_nm):
        raise ValueError("Every coordinate requires one LJ radius")
    off_diagonal = box_vectors_nm - np.diag(np.diag(box_vectors_nm))
    if float(np.max(np.abs(off_diagonal))) > 1.0e-4:
        raise ValueError("Connected-opening grid currently requires an orthorhombic cell")
    lengths = np.diag(box_vectors_nm).astype(np.float64)
    definition = grid_definition(lengths, requested_spacing_nm)
    axes = [
        (np.arange(count, dtype=np.float64) + 0.5) * spacing
        for count, spacing in zip(definition.counts, definition.spacing_nm)
    ]
    wrapped = np.mod(coordinates_nm, lengths)
    tree = cKDTree(wrapped, boxsize=lengths)
    total = math.prod(definition.counts)
    flat_clearance = np.empty(total, dtype=np.float32)
    yz = definition.counts[1] * definition.counts[2]
    x_batch = max(1, slab_points // yz)
    k = min(max(1, neighbour_count), len(coordinates_nm))
    offset = 0
    for start in range(0, definition.counts[0], x_batch):
        stop = min(definition.counts[0], start + x_batch)
        mesh = np.meshgrid(axes[0][start:stop], axes[1], axes[2], indexing="ij")
        points = np.column_stack([value.ravel() for value in mesh])
        distances, indices = tree.query(points, k=k, workers=-1)
        if k == 1:
            distances = distances[:, None]
            indices = indices[:, None]
        values = np.min(distances - atom_radii_nm[indices], axis=1)
        flat_clearance[offset : offset + len(values)] = values.astype(np.float32)
        offset += len(values)
    return flat_clearance.reshape(definition.counts), definition


class _DisjointSet:
    def __init__(self, size: int):
        self.parent = np.arange(size, dtype=np.int32)

    def find(self, value: int) -> int:
        current = value
        while self.parent[current] != current:
            current = int(self.parent[current])
        while self.parent[value] != value:
            previous = int(self.parent[value])
            self.parent[value] = current
            value = previous
        return current

    def union(self, left: int, right: int) -> None:
        first, second = self.find(left), self.find(right)
        if first != second:
            self.parent[second] = first


def _face(array: np.ndarray, axis: int, index: int) -> np.ndarray:
    slices = [slice(None)] * 3
    slices[axis] = index
    return array[tuple(slices)]


def _union_periodic_faces(labels: np.ndarray, union: _DisjointSet, axis: int) -> None:
    low = _face(labels, axis, 0).ravel()
    high = _face(labels, axis, -1).ravel()
    valid = (low > 0) & (high > 0)
    for left, right in np.unique(np.column_stack((low[valid], high[valid])), axis=0):
        union.union(int(left), int(right))


def percolates(clearance_nm: np.ndarray, probe_radius_nm: float, target_axis: int) -> bool:
    """Test cell crossing along one axis with periodic transverse boundaries."""

    if target_axis not in (0, 1, 2) or probe_radius_nm < 0:
        raise ValueError("Target axis must be 0, 1, or 2 and probe radius cannot be negative")
    mask = clearance_nm >= probe_radius_nm
    labels, components = ndimage.label(mask, structure=ndimage.generate_binary_structure(3, 1))
    if components == 0:
        return False
    union = _DisjointSet(components + 1)
    for transverse in (axis for axis in range(3) if axis != target_axis):
        _union_periodic_faces(labels, union, transverse)
    start = {union.find(int(value)) for value in np.unique(_face(labels, target_axis, 0)) if value > 0}
    if not start:
        return False
    end = {union.find(int(value)) for value in np.unique(_face(labels, target_axis, -1)) if value > 0}
    return bool(start & end)


def limiting_diameters(
    clearance_nm: np.ndarray,
    iterations: int = 10,
) -> dict[str, dict[str, float | bool]]:
    """Return grid-bracketed pore-limiting diameter along each cell axis."""

    if clearance_nm.ndim != 3 or iterations < 1 or not np.isfinite(clearance_nm).all():
        raise ValueError("A finite three-dimensional clearance grid and at least one iteration are required")
    upper_limit = max(0.0, float(clearance_nm.max()))
    result: dict[str, dict[str, float | bool]] = {}
    for axis, name in enumerate(AXIS_NAMES):
        if not percolates(clearance_nm, 0.0, axis):
            result[name] = {
                "point_probe_percolates": False,
                "diameter_lower_a": 0.0,
                "diameter_upper_a": 0.0,
            }
            continue
        lower, upper = 0.0, upper_limit
        for _ in range(iterations):
            midpoint = (lower + upper) / 2.0
            if percolates(clearance_nm, midpoint, axis):
                lower = midpoint
            else:
                upper = midpoint
        result[name] = {
            "point_probe_percolates": True,
            "diameter_lower_a": 20.0 * lower,
            "diameter_upper_a": 20.0 * upper,
        }
    return result


def read_frames(path: Path, frame_indices: Iterable[int]) -> list[tuple[int, float, np.ndarray, np.ndarray]]:
    try:
        from mdtraj.formats import XTCTrajectoryFile
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install the MD extra with: pip install -e '.[md]'") from exc
    values = []
    with XTCTrajectoryFile(str(path), "r") as trajectory:
        for frame in frame_indices:
            trajectory.seek(frame)
            xyz, time, _, box = trajectory.read(n_frames=1)[:4]
            if xyz is None or len(xyz) != 1:
                raise ValueError(f"Frame {frame} is unavailable in {path}")
            values.append((frame, float(time[0]), xyz[0], box[0]))
    return values


def analyze_frame(
    coordinates_nm: np.ndarray,
    box_vectors_nm: np.ndarray,
    atom_radii_nm: np.ndarray,
    requested_spacing_nm: float,
    neighbour_count: int,
) -> dict[str, Any]:
    clearance, definition = clearance_grid(
        coordinates_nm,
        box_vectors_nm,
        atom_radii_nm,
        requested_spacing_nm=requested_spacing_nm,
        neighbour_count=neighbour_count,
    )
    diameters = limiting_diameters(clearance)
    return {
        "cell_lengths_nm": [float(value) for value in np.diag(box_vectors_nm)],
        "grid_counts": list(definition.counts),
        "actual_spacing_nm": list(definition.spacing_nm),
        "maximum_center_sampling_error_a": 10.0 * definition.maximum_center_sampling_error_nm,
        "limiting_diameter_by_axis_a": diameters,
        "minimum_axis_lower_diameter_a": min(float(value["diameter_lower_a"]) for value in diameters.values()),
        "maximum_axis_lower_diameter_a": max(float(value["diameter_lower_a"]) for value in diameters.values()),
    }


def analyze_directory(
    input_root: Path,
    output_path: Path,
    requested_spacing_nm: float = 0.10,
    neighbour_count: int = 16,
    frame_indices: tuple[int, ...] = FINAL_WINDOW_FRAME_INDICES,
) -> dict[str, Any]:
    pattern = re.compile(r"CL_(20|100)/Tg_PU_CL_\1_temp_([0-9.]+)\.xtc$")
    trajectories = []
    for path in sorted(input_root.rglob("*.xtc")):
        match = pattern.search(path.as_posix())
        if match:
            trajectories.append((int(match.group(1)), float(match.group(2)), path))
    observed = {(crosslink, temperature) for crosslink, temperature, _ in trajectories}
    expected = {(crosslink, temperature) for crosslink in (20, 100) for temperature in EXPECTED_TEMPERATURES_K}
    if observed != expected:
        missing = sorted(expected - observed)
        extra = sorted(observed - expected)
        raise ValueError(f"Full ramp inventory mismatch; missing={missing}, extra={extra}")

    artifact: dict[str, Any] = {
        "schema_version": "0.1",
        "analysis_date": date.today().isoformat(),
        "status": "exploratory_grid_connected_opening; CL100 physical-stability failure unresolved",
        "source_doi": "10.5281/zenodo.21986975",
        "parameters": {
            "requested_grid_spacing_nm": requested_spacing_nm,
            "neighbour_count_for_surface_clearance": neighbour_count,
            "frame_indices": list(frame_indices),
            "atom_radius_definition": "one half of each GROMACS Lennard-Jones sigma",
            "connectivity": "six-neighbour grid; periodic transverse boundaries; crossing tested separately by axis",
            "threshold_iterations": 10,
        },
        "physical_stability": {
            "status": "failed",
            "finding": (
                "CL100 topology bond 30,656-30,658 has equilibrium length 0.13967 nm but remains near 0.26 nm "
                "in the supplied structure and all 17 analyzed temperature trajectories. Results are retained as "
                "exploratory diagnostics and are not stability-qualified labels."
            ),
        },
        "trajectories": [],
        "claim_boundary": (
            "Grid-estimated static connected geometry from one network realization per condition. Grid sampling, "
            "the LJ-radius convention, and three temporally correlated frames limit accuracy. This is not a "
            "diffusion coefficient, partition coefficient, migrated-mass, leaching, exposure, or safety result."
        ),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    radii_cache: dict[int, np.ndarray] = {}
    for crosslink, temperature, path in trajectories:
        top = path.parent / f"Tg_PU_CL_{crosslink}.top"
        atom_radii = radii_cache.setdefault(crosslink, parse_lj_radii(top))
        samples = []
        print(f"Connected openings CL{crosslink} at {temperature:.2f} K", flush=True)
        for frame, time_ps, coordinates, box in read_frames(path, frame_indices):
            value = analyze_frame(
                coordinates,
                box,
                atom_radii,
                requested_spacing_nm=requested_spacing_nm,
                neighbour_count=neighbour_count,
            )
            value.update({"frame": frame, "time_ps": time_ps})
            samples.append(value)
        artifact["trajectories"].append(
            {
                "crosslink_density_percent": crosslink,
                "temperature_k": temperature,
                "trajectory": str(path),
                "physical_stability_eligible": crosslink != 100,
                "samples": samples,
            }
        )
        output_path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, default=Path("data/md/pinto-2026"))
    parser.add_argument("--output", type=Path, default=Path("data/md/pinto-2026/connected-openings.raw.json"))
    parser.add_argument("--grid-spacing-nm", type=float, default=0.10)
    parser.add_argument("--neighbours", type=int, default=16)
    parser.add_argument("--frames", default=",".join(str(value) for value in FINAL_WINDOW_FRAME_INDICES))
    args = parser.parse_args()
    frames = tuple(int(value) for value in args.frames.split(",") if value.strip())
    artifact = analyze_directory(
        args.input_root,
        args.output,
        requested_spacing_nm=args.grid_spacing_nm,
        neighbour_count=args.neighbours,
        frame_indices=frames,
    )
    print(json.dumps({"status": artifact["status"], "trajectories": len(artifact["trajectories"])}))


if __name__ == "__main__":
    main()
