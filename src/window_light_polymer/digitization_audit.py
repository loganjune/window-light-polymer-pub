"""Audit reconstructed PALS plot digitization projects against curated records."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EVIDENCE = REPOSITORY_ROOT / "research/literature/pu-free-volume-evidence.jsonl"
DEFAULT_PROJECTS = REPOSITORY_ROOT / "research/literature/pals-redigitization-projects.json"
DEFAULT_SCHEMA = REPOSITORY_ROOT / "research/literature/pals-redigitization-projects.schema.json"
DEFAULT_SOURCES = REPOSITORY_ROOT / "research/literature/pals-digitization-sources.json"


def _affine(pixel: float, axis: dict[str, Any]) -> float:
    span = axis["pixel_2"] - axis["pixel_1"]
    if span == 0:
        raise ValueError("Digitization axis calibration pixels must be distinct.")
    return axis["value_1"] + (pixel - axis["pixel_1"]) * (
        axis["value_2"] - axis["value_1"]
    ) / span


def audit_projects(
    evidence_path: Path = DEFAULT_EVIDENCE,
    projects_path: Path = DEFAULT_PROJECTS,
    schema_path: Path = DEFAULT_SCHEMA,
    sources_path: Path = DEFAULT_SOURCES,
) -> dict[str, Any]:
    projects = json.loads(projects_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(projects)
    sources = json.loads(sources_path.read_text(encoding="utf-8"))
    assets = {item["sha256"]: item for item in sources["figure_assets"]}
    records = {
        item["record_id"]: item
        for line in evidence_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
        for item in [json.loads(line)]
    }
    expected = {
        record_id
        for record_id, record in records.items()
        if record["extraction"]["kind"] == "figure_digitized"
    }
    covered: set[str] = set()
    max_x_error = 0.0
    max_y_error = 0.0
    for project in projects["projects"]:
        asset = assets.get(project["source_image_sha256"])
        if asset is None or asset["image_dimensions_px"] != project["image_dimensions_px"]:
            raise ValueError(f"Unregistered or dimension-mismatched image in {project['project_id']}.")
        x_axis = project["axis_calibration"]["x"]
        y_axis = project["axis_calibration"]["y"]
        for point in project["points"]:
            record_id = point["record_id"]
            if record_id in covered:
                raise ValueError(f"Digitized record is covered more than once: {record_id}.")
            if record_id not in expected:
                raise ValueError(f"Digitization project references an unknown record: {record_id}.")
            record = records[record_id]
            if record["source_id"] != project["source_id"]:
                raise ValueError(f"Source mismatch for {record_id}.")
            if x_axis["unit"] != "K" or y_axis["unit"] != record["measurement"]["unit"]:
                raise ValueError(f"Axis-unit mismatch for {record_id}.")
            x_error = abs(_affine(point["x_px"], x_axis) - record["condition"]["temperature_k"])
            y_error = abs(_affine(point["y_px"], y_axis) - record["measurement"]["value"])
            y_tolerance = record["extraction"].get("digitization_tolerance")
            if y_tolerance is None or x_error > project["x_tolerance"] or y_error > y_tolerance:
                raise ValueError(
                    f"Pixel reconstruction exceeds tolerance for {record_id}: "
                    f"x error {x_error:.4g}, y error {y_error:.4g}."
                )
            covered.add(record_id)
            max_x_error = max(max_x_error, x_error)
            max_y_error = max(max_y_error, y_error)
    missing = sorted(expected - covered)
    if missing:
        raise ValueError(f"Figure-digitized records lack reconstructed projects: {missing}.")
    return {
        "projects": len(projects["projects"]),
        "records": len(covered),
        "max_x_error": round(max_x_error, 6),
        "max_y_error": round(max_y_error, 6),
        "status": "complete_reconstructed_redigitization_audit",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--projects", type=Path, default=DEFAULT_PROJECTS)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES)
    args = parser.parse_args()
    print(json.dumps(audit_projects(args.evidence, args.projects, args.schema, args.sources), sort_keys=True))


if __name__ == "__main__":
    main()
