"""Validate the registered crosslinked-PU MD pilot before expensive analysis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from .external_evidence import DEFAULT_REGISTRY_PATH, DEFAULT_SCHEMA_PATH, load_registry, md5_file

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROTOCOL = REPOSITORY_ROOT / "research/md-pilot-protocol.json"
DEFAULT_PROTOCOL_SCHEMA = REPOSITORY_ROOT / "research/md-pilot-protocol.schema.json"


def audit_md_pilot(
    protocol_path: Path = DEFAULT_PROTOCOL,
    protocol_schema_path: Path = DEFAULT_PROTOCOL_SCHEMA,
    archive_dir: Path | None = None,
) -> dict[str, Any]:
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    schema = json.loads(protocol_schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(protocol)
    registry = load_registry(DEFAULT_REGISTRY_PATH, DEFAULT_SCHEMA_PATH)
    source = next((item for item in registry["sources"] if item["source_id"] == protocol["source_id"]), None)
    if source is None:
        raise ValueError("MD pilot source is absent from the external-evidence registry.")
    registered = {item["name"]: item["md5"] for item in source["files"]}
    archive = protocol["archive"]
    if registered.get(archive["name"]) != archive["md5"]:
        raise ValueError("MD pilot archive identity does not match the evidence registry.")
    expected_temperatures = [round(50.15 + 25 * index, 2) for index in range(17)]
    if protocol["temperature_ramp"] != expected_temperatures:
        raise ValueError("MD pilot temperature grid is incomplete or out of order.")
    status = protocol["current_status"]
    if archive_dir is not None:
        path = archive_dir / archive["name"]
        if not path.is_file():
            raise ValueError(f"Registered MD archive is absent: {path}.")
        if md5_file(path) != archive["md5"]:
            raise ValueError(f"Checksum mismatch for {path}.")
        status = "archive_verified_analysis_pending"
    return {
        "source_id": protocol["source_id"],
        "status": status,
        "temperatures": len(protocol["temperature_ramp"]),
        "pending_acceptance_checks": sum(
            item["status"] == "pending_archive_analysis" for item in protocol["acceptance_checks"]
        ),
        "failed_acceptance_checks": sum(item["status"] == "pilot_failed" for item in protocol["acceptance_checks"]),
        "temperature_ramp_endpoints": protocol["scope"]["temperature_ramp_endpoints"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--schema", type=Path, default=DEFAULT_PROTOCOL_SCHEMA)
    parser.add_argument("--archive-dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_md_pilot(args.protocol, args.schema, args.archive_dir), sort_keys=True))


if __name__ == "__main__":
    main()
