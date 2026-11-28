"""Descriptor-level inference for Polly's narrow Tg benchmark."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from .train import DEFAULT_MODEL_PATH


def predict_tg(model_artifact: dict[str, Any], feature_values: dict[str, Any], model_kind: str = "base") -> float:
    model_keys = {"base": "base_model", "pu-weighted": "pu_weighted_model"}
    if model_kind not in model_keys:
        raise ValueError(f"model_kind must be one of {sorted(model_keys)}")
    names = list(model_artifact["input"]["features"])
    missing = sorted(set(names) - set(feature_values))
    extra = sorted(set(feature_values) - set(names))
    if missing or extra:
        raise ValueError(f"Descriptor names do not match the model; missing={missing}, extra={extra}")
    values = np.asarray([float(feature_values[name]) for name in names], dtype=np.float64)
    if not np.all(np.isfinite(values)):
        raise ValueError("All descriptor values must be finite")
    mean = np.asarray(model_artifact["scaler"]["mean"], dtype=np.float64)
    scale = np.asarray(model_artifact["scaler"]["scale"], dtype=np.float64)
    model = model_artifact[model_keys[model_kind]]
    prediction = float(np.dot((values - mean) / scale, np.asarray(model["coefficients"])) + model["intercept"])
    if not math.isfinite(prediction):
        raise ValueError("The model produced a non-finite Tg prediction")
    return prediction


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Predict Tg from the exact 28 PolyMetriX descriptors; this is not formulation-level inference."
    )
    parser.add_argument("--features", type=Path, required=True, help="JSON object mapping all descriptor names to values.")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--model-kind", choices=("base", "pu-weighted"), default="base")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    artifact = json.loads(args.model.read_text(encoding="utf-8"))
    feature_values = json.loads(args.features.read_text(encoding="utf-8"))
    if not isinstance(feature_values, dict):
        raise ValueError("Feature input must be a JSON object")
    prediction = predict_tg(artifact, feature_values, args.model_kind)
    print(json.dumps({
        "predicted_tg_k": round(prediction, 6),
        "model_kind": args.model_kind,
        "applicability_warning": "No prediction interval or validated applicability-domain score is available.",
        "boundary": "Descriptor-level benchmark only; not formulation, process, migration, leaching, or safety inference.",
    }, indent=2))


if __name__ == "__main__":
    main()
