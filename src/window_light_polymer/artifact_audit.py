"""Retrain Polly's Tg baseline and compare it with the committed evidence."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from .data import DEFAULT_DATASET_PATH, read_records
from .model import train_transfer_baseline
from .train import DEFAULT_CARD_PATH, DEFAULT_MODEL_PATH

NUMERIC_RELATIVE_TOLERANCE = 1e-4
NUMERIC_ABSOLUTE_TOLERANCE = 1e-3


def _compare(expected: Any, actual: Any, location: str = "<root>") -> None:
    if isinstance(expected, dict) and isinstance(actual, dict):
        if set(expected) != set(actual):
            raise ValueError(f"Artifact keys differ at {location}: {set(expected) ^ set(actual)}")
        for key in expected:
            if location == "reproducibility" and key == "python":
                continue
            _compare(expected[key], actual[key], key if location == "<root>" else f"{location}.{key}")
        return
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            raise ValueError(f"Artifact list lengths differ at {location}")
        for index, (left, right) in enumerate(zip(expected, actual)):
            _compare(left, right, f"{location}[{index}]")
        return
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        if not math.isclose(
            float(expected),
            float(actual),
            rel_tol=NUMERIC_RELATIVE_TOLERANCE,
            abs_tol=NUMERIC_ABSOLUTE_TOLERANCE,
        ):
            raise ValueError(f"Artifact number differs at {location}: {expected} != {actual}")
        return
    if expected != actual:
        raise ValueError(f"Artifact value differs at {location}: {expected!r} != {actual!r}")


def audit_committed_artifacts(dataset: Path, model_path: Path, card_path: Path) -> None:
    records, feature_names = read_records(dataset)
    rebuilt_model, rebuilt_card = train_transfer_baseline(records, feature_names)
    committed_model = json.loads(model_path.read_text(encoding="utf-8"))
    committed_card = json.loads(card_path.read_text(encoding="utf-8"))
    _compare(committed_model, rebuilt_model)
    _compare(committed_card, rebuilt_card)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Retrain and audit Polly's committed Tg artifacts.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--model-card", type=Path, default=DEFAULT_CARD_PATH)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    audit_committed_artifacts(args.dataset, args.model, args.model_card)
    print("Committed Tg model and model card reproduce from the checksummed dataset.")


if __name__ == "__main__":
    main()
