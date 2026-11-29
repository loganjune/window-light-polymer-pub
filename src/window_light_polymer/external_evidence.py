"""Validate Polly's external-evidence registry and any manually downloaded archives."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY_PATH = REPOSITORY_ROOT / "research" / "external-evidence.json"
DEFAULT_SCHEMA_PATH = REPOSITORY_ROOT / "research" / "external-evidence.schema.json"


def load_registry(registry_path: Path, schema_path: Path) -> dict[str, Any]:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(registry)

    source_ids = [source["source_id"] for source in registry["sources"]]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("External-evidence source_id values must be unique.")
    return registry


def validate_curated_evidence(
    registry: dict[str, Any], repository_root: Path = REPOSITORY_ROOT
) -> list[dict[str, Any]]:
    curated: list[dict[str, Any]] = []
    root = repository_root.resolve()
    for source in registry["sources"]:
        evidence_name = source.get("curated_evidence_path")
        schema_name = source.get("curated_schema_path")
        if evidence_name is None:
            continue
        evidence_path = (root / evidence_name).resolve()
        curated_schema_path = (root / schema_name).resolve()
        if root not in evidence_path.parents or root not in curated_schema_path.parents:
            raise ValueError("Curated evidence paths must remain inside the repository.")
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        curated_schema = json.loads(curated_schema_path.read_text(encoding="utf-8"))
        Draft202012Validator(
            curated_schema, format_checker=FormatChecker()
        ).validate(evidence)
        if evidence["source_id"] != source["source_id"]:
            raise ValueError(
                f"Curated evidence source_id {evidence['source_id']!r} does not match "
                f"registry source_id {source['source_id']!r}."
            )
        record_ids = [record["record_id"] for record in evidence["observations"]]
        if len(record_ids) != len(set(record_ids)):
            raise ValueError("Curated migration record_id values must be unique.")
        artifacts = evidence["source_artifacts"]
        artifact_names = [item["name"] for item in artifacts]
        if len(artifact_names) != len(set(artifact_names)):
            raise ValueError("Curated source artifact names must be unique.")
        for record in evidence["observations"]:
            value = record["value"]
            if value["kind"] == "range" and value["lower"] > value["upper"]:
                raise ValueError(f"Invalid observation range in {record['record_id']}.")
            if record["polly_map_training"]:
                raise ValueError(f"Migration evidence cannot train POLLY-MAP: {record['record_id']}.")
        curated.append(evidence)
    return curated


def md5_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_present_archives(
    registry: dict[str, Any],
    archive_dir: Path,
    curated_evidence: list[dict[str, Any]] | None = None,
) -> tuple[list[str], list[str]]:
    verified: list[str] = []
    missing: list[str] = []
    for source in registry["sources"]:
        for file_record in source.get("files", []):
            path = archive_dir / file_record["name"]
            if not path.exists():
                missing.append(file_record["name"])
                continue
            actual = md5_file(path)
            if actual != file_record["md5"]:
                raise ValueError(
                    f"Checksum mismatch for {path}: expected {file_record['md5']}, got {actual}."
                )
            verified.append(file_record["name"])
    for evidence in curated_evidence or []:
        for file_record in evidence["source_artifacts"]:
            path = archive_dir / file_record["name"]
            if not path.exists():
                missing.append(file_record["name"])
                continue
            actual = md5_file(path)
            if actual != file_record["md5"]:
                raise ValueError(
                    f"Checksum mismatch for {path}: expected {file_record['md5']}, got {actual}."
                )
            verified.append(file_record["name"])
    return verified, missing


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate Polly's external evidence registry without downloading large datasets."
    )
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    parser.add_argument(
        "--archive-dir",
        type=Path,
        help="Optionally verify any registered archives already present in this directory.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    registry = load_registry(args.registry, args.schema)
    curated = validate_curated_evidence(registry, args.registry.resolve().parent.parent)
    print(
        f"Validated {len(registry['sources'])} external evidence sources and "
        f"{sum(len(item['observations']) for item in curated)} curated migration observations."
    )
    if args.archive_dir is not None:
        verified, missing = verify_present_archives(registry, args.archive_dir, curated)
        print(f"Verified {len(verified)} present archives; {len(missing)} registered archives absent.")


if __name__ == "__main__":
    main()
