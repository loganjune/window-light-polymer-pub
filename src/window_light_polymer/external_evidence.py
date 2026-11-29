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


def md5_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_present_archives(registry: dict[str, Any], archive_dir: Path) -> tuple[list[str], list[str]]:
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
    print(f"Validated {len(registry['sources'])} external evidence sources.")
    if args.archive_dir is not None:
        verified, missing = verify_present_archives(registry, args.archive_dir)
        print(f"Verified {len(verified)} present archives; {len(missing)} registered archives absent.")


if __name__ == "__main__":
    main()
