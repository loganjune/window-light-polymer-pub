"""POLLY-MAP research scaffold with auditable group-held-out error bands.

The current implementation deliberately does not claim conformal coverage. Repeated
temperatures from one chemistry group are correlated, so each held-out group
contributes one worst-case trajectory score rather than one score per temperature.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
from jsonschema import Draft202012Validator
from scipy.optimize import lsq_linear


TOPOLOGIES = frozenset({"thermoplastic", "thermoset"})
FEATURE_NAMES = (
    "intercept",
    "temperature_thermoplastic",
    "temperature_thermoset",
    "above_tg_thermoplastic",
    "above_tg_thermoset",
    "hard_segment_fraction",
    "crosslink_density_mol_l",
)
NONNEGATIVE_COEFFICIENTS = frozenset({1, 2, 3, 4})
MINIMUM_GROUPS = 10
MINIMUM_GROUPS_PER_TOPOLOGY = 3
MAXIMUM_SCALED_CONDITION_NUMBER = 1.0e8


@dataclass(frozen=True)
class OpeningRecord:
    polymer_id: str
    chemistry_group: str
    topology: str
    temperature_k: float
    tg_k: float
    hard_segment_fraction: float
    crosslink_density_mol_l: float
    pressure_kpa: float
    relative_humidity_fraction: float
    morphology_state: str
    probe_definition: str
    replicate_count: int
    opening_uncertainty_a: float
    opening_p50_a: float
    provenance_kind: str

    def validate(self) -> None:
        numeric = (
            self.temperature_k,
            self.tg_k,
            self.hard_segment_fraction,
            self.crosslink_density_mol_l,
            self.pressure_kpa,
            self.relative_humidity_fraction,
            self.opening_uncertainty_a,
            self.opening_p50_a,
        )
        if not self.polymer_id or not self.chemistry_group or not self.morphology_state or not self.probe_definition:
            raise ValueError("polymer_id, chemistry_group, morphology_state and probe_definition are required")
        if self.topology not in TOPOLOGIES:
            raise ValueError(f"topology must be one of {sorted(TOPOLOGIES)}")
        if not all(math.isfinite(value) for value in numeric):
            raise ValueError("all numeric opening fields must be finite")
        if self.temperature_k <= 0 or self.tg_k <= 0 or self.opening_p50_a <= 0:
            raise ValueError("temperature, Tg and opening diameter must be positive")
        if not 0 <= self.hard_segment_fraction <= 1:
            raise ValueError("hard_segment_fraction must be between 0 and 1")
        if self.crosslink_density_mol_l < 0:
            raise ValueError("crosslink_density_mol_l cannot be negative")
        if self.pressure_kpa <= 0 or not 0 <= self.relative_humidity_fraction <= 1:
            raise ValueError("pressure must be positive and relative humidity must be between zero and one")
        if self.replicate_count < 1 or self.opening_uncertainty_a < 0:
            raise ValueError("replicate_count must be positive and opening uncertainty cannot be negative")
        if self.provenance_kind not in {"experiment", "simulation"}:
            raise ValueError("provenance_kind must be experiment or simulation")


@dataclass(frozen=True)
class OpeningPrediction:
    median_a: float
    lower_a: float
    upper_a: float
    empirical_quantile: float
    applicability_warnings: tuple[str, ...]


def read_opening_records(path: Path) -> list[OpeningRecord]:
    schema = json.loads(
        files("window_light_polymer").joinpath("schemas", "opening-record.schema.json").read_text(encoding="utf-8")
    )
    validator = Draft202012Validator(schema)
    records: list[OpeningRecord] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
                errors = sorted(validator.iter_errors(value), key=lambda error: list(error.absolute_path))
                if errors:
                    error = errors[0]
                    location = ".".join(str(part) for part in error.absolute_path) or "<root>"
                    raise ValueError(f"schema error at {location}: {error.message}")
                record = OpeningRecord(**value)
                record.validate()
            except (json.JSONDecodeError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid opening record on line {line_number}: {exc}") from exc
            records.append(record)
    return records


def _design(records: Sequence[OpeningRecord]) -> np.ndarray:
    rows: list[list[float]] = []
    for record in records:
        thermoplastic = 1.0 if record.topology == "thermoplastic" else 0.0
        thermoset = 1.0 - thermoplastic
        temperature = record.temperature_k - 250.0
        above_tg = max(record.temperature_k - record.tg_k, 0.0)
        rows.append(
            [
                1.0,
                temperature * thermoplastic,
                temperature * thermoset,
                above_tg * thermoplastic,
                above_tg * thermoset,
                record.hard_segment_fraction,
                record.crosslink_density_mol_l,
            ]
        )
    return np.asarray(rows, dtype=np.float64)


def _fit_coefficients(records: Sequence[OpeningRecord]) -> np.ndarray:
    if len(records) < len(FEATURE_NAMES) + 1:
        raise ValueError(f"At least {len(FEATURE_NAMES) + 1} records are required")
    design = _design(records)
    if np.linalg.matrix_rank(design) < len(FEATURE_NAMES):
        raise ValueError("Opening-curve design is rank deficient; add independent topology and formulation coverage")
    column_scale = np.linalg.norm(design, axis=0)
    if np.any(column_scale <= np.finfo(np.float64).eps):
        raise ValueError("Opening-curve design contains an unidentifiable feature")
    scaled_design = design / column_scale
    condition_number = float(np.linalg.cond(scaled_design))
    if not math.isfinite(condition_number) or condition_number > MAXIMUM_SCALED_CONDITION_NUMBER:
        raise ValueError(
            "Opening-curve design is ill-conditioned after scaling; add more diverse independent records"
        )
    target = np.asarray([record.opening_p50_a for record in records], dtype=np.float64)
    lower = np.full(len(FEATURE_NAMES), -np.inf)
    lower[list(NONNEGATIVE_COEFFICIENTS)] = 0.0
    result = lsq_linear(scaled_design, target, bounds=(lower, np.full(len(FEATURE_NAMES), np.inf)))
    if not result.success or not np.all(np.isfinite(result.x)):
        raise ValueError(f"Opening-curve fit failed: {result.message}")
    return np.asarray(result.x / column_scale, dtype=np.float64)


def _empirical_group_quantile(group_scores: np.ndarray, quantile: float) -> float:
    if not 0 < quantile < 1:
        raise ValueError("quantile must be between zero and one")
    if group_scores.size == 0:
        raise ValueError("group-held-out scores are required")
    rank = max(1, int(math.ceil(group_scores.size * quantile)))
    return float(np.sort(group_scores)[rank - 1])


class GroupHeldOutOpeningModel:
    """Monotonic opening model with a descriptive leave-one-group-out error band."""

    def __init__(self, quantile: float = 0.90):
        if not 0 < quantile < 1:
            raise ValueError("quantile must be between zero and one")
        self.quantile = quantile
        self.coefficients: np.ndarray | None = None
        self.empirical_radius_a: float | None = None
        self.groups: tuple[str, ...] = ()
        self.holdout_mae_a: float | None = None
        self.group_scores_a: tuple[float, ...] = ()
        self.records: int = 0
        self.training_domain: dict[str, Any] = {}

    def fit(self, records: Sequence[OpeningRecord]) -> "GroupHeldOutOpeningModel":
        values = list(records)
        for record in values:
            record.validate()
        group_members: dict[str, list[OpeningRecord]] = {}
        polymer_groups: dict[str, set[str]] = {}
        for record in values:
            group_members.setdefault(record.chemistry_group, []).append(record)
            polymer_groups.setdefault(record.polymer_id, set()).add(record.chemistry_group)
        for group, members in group_members.items():
            if len({record.polymer_id for record in members}) != 1:
                raise ValueError(f"Chemistry group {group!r} contains multiple polymer identifiers")
            if len({record.topology for record in members}) != 1:
                raise ValueError(f"Chemistry group {group!r} mixes thermoplastic and thermoset records")
        duplicated_polymers = sorted(polymer for polymer, assigned in polymer_groups.items() if len(assigned) != 1)
        if duplicated_polymers:
            raise ValueError(
                "A polymer identifier cannot be split across chemistry groups: " + ", ".join(duplicated_polymers)
            )
        groups = tuple(sorted({record.chemistry_group for record in values}))
        if len(groups) < MINIMUM_GROUPS:
            raise ValueError(
                f"At least {MINIMUM_GROUPS} independent chemistry groups are required for a descriptive holdout band"
            )
        topology_groups = {
            topology: {record.chemistry_group for record in values if record.topology == topology}
            for topology in TOPOLOGIES
        }
        for topology, topology_values in topology_groups.items():
            if len(topology_values) < MINIMUM_GROUPS_PER_TOPOLOGY:
                raise ValueError(
                    f"At least {MINIMUM_GROUPS_PER_TOPOLOGY} {topology} chemistry groups are required"
                )

        residuals: list[float] = []
        group_scores: list[float] = []
        for group in groups:
            training = [record for record in values if record.chemistry_group != group]
            held_out = [record for record in values if record.chemistry_group == group]
            coefficients = _fit_coefficients(training)
            prediction = _design(held_out) @ coefficients
            group_residuals = np.abs(
                prediction - np.asarray([record.opening_p50_a for record in held_out], dtype=np.float64)
            )
            residuals.extend(group_residuals.tolist())
            group_scores.append(float(np.max(group_residuals)))

        residual_array = np.asarray(residuals, dtype=np.float64)
        group_score_array = np.asarray(group_scores, dtype=np.float64)
        self.coefficients = _fit_coefficients(values)
        self.empirical_radius_a = _empirical_group_quantile(group_score_array, self.quantile)
        self.groups = groups
        self.holdout_mae_a = float(np.mean(residual_array))
        self.group_scores_a = tuple(float(value) for value in group_score_array)
        self.records = len(values)
        self.training_domain = {
            field: {
                "minimum": min(float(getattr(record, field)) for record in values),
                "maximum": max(float(getattr(record, field)) for record in values),
            }
            for field in (
                "temperature_k",
                "tg_k",
                "hard_segment_fraction",
                "crosslink_density_mol_l",
                "pressure_kpa",
                "relative_humidity_fraction",
            )
        }
        self.training_domain["morphology_states"] = sorted({record.morphology_state for record in values})
        self.training_domain["probe_definitions"] = sorted({record.probe_definition for record in values})
        return self

    def _require_fit(self) -> tuple[np.ndarray, float]:
        if self.coefficients is None or self.empirical_radius_a is None:
            raise ValueError("Fit the POLLY-MAP model before prediction")
        return self.coefficients, self.empirical_radius_a

    def predict(self, record: OpeningRecord) -> OpeningPrediction:
        record.validate()
        coefficients, radius = self._require_fit()
        raw_median = float((_design([record]) @ coefficients)[0])
        median = max(0.0, raw_median)
        warnings = [
            f"{field} is outside the fitted range [{bounds['minimum']}, {bounds['maximum']}]"
            for field, bounds in self.training_domain.items()
            if isinstance(bounds, dict)
            if not bounds["minimum"] <= float(getattr(record, field)) <= bounds["maximum"]
        ]
        if record.morphology_state not in self.training_domain["morphology_states"]:
            warnings.append("morphology_state was not represented during fitting")
        if record.probe_definition not in self.training_domain["probe_definitions"]:
            warnings.append("probe_definition was not represented during fitting")
        return OpeningPrediction(
            median_a=median,
            lower_a=max(0.0, median - radius),
            upper_a=median + radius,
            empirical_quantile=self.quantile,
            applicability_warnings=tuple(warnings),
        )

    def crossing_interval(
        self,
        additive_diameter_a: float,
        template: OpeningRecord,
        minimum_temperature_k: float,
        maximum_temperature_k: float,
        step_k: float = 1.0,
    ) -> dict[str, dict[str, float | str | None]]:
        if additive_diameter_a <= 0 or step_k <= 0 or maximum_temperature_k <= minimum_temperature_k:
            raise ValueError("Crossing inputs must define positive size, step and temperature range")
        temperatures = np.arange(minimum_temperature_k, maximum_temperature_k + step_k / 2, step_k)
        predictions = [
            self.predict(
                OpeningRecord(
                    **{
                        **asdict(template),
                        "temperature_k": float(temperature),
                    }
                )
            )
            for temperature in temperatures
        ]

        def first_crossing(values: Iterable[float]) -> dict[str, float | str | None]:
            previous_temperature: float | None = None
            previous_value: float | None = None
            for temperature, value in zip(temperatures, values):
                if value >= additive_diameter_a:
                    if previous_temperature is None or previous_value is None:
                        return {
                            "status": "left_censored",
                            "temperature_k": None,
                            "upper_bound_k": float(temperature),
                        }
                    if value == previous_value:
                        return {"status": "observed", "temperature_k": float(temperature), "upper_bound_k": None}
                    fraction = (additive_diameter_a - previous_value) / (value - previous_value)
                    return {
                        "status": "observed",
                        "temperature_k": float(previous_temperature + fraction * (temperature - previous_temperature)),
                        "upper_bound_k": None,
                    }
                previous_temperature = float(temperature)
                previous_value = float(value)
            return {"status": "not_observed", "temperature_k": None, "upper_bound_k": None}

        return {
            "upper_band": first_crossing(prediction.upper_a for prediction in predictions),
            "median": first_crossing(prediction.median_a for prediction in predictions),
            "lower_band": first_crossing(prediction.lower_a for prediction in predictions),
        }

    def artifact(self) -> dict[str, Any]:
        coefficients, radius = self._require_fit()
        return {
            "schema_version": 2,
            "name": "POLLY-MAP research scaffold",
            "status": "research prototype; not validated for leaching or safety decisions",
            "target": "median connected probe-accessible opening diameter",
            "unit": "angstrom",
            "method": {
                "curve": "topology-aware bounded least squares with nonnegative temperature slopes",
                "uncertainty": (
                    "descriptive leave-one-chemistry-group-out band; one maximum trajectory residual per group; "
                    "no finite-sample coverage guarantee"
                ),
                "empirical_quantile": self.quantile,
                "empirical_radius_a": radius,
            },
            "training": {
                "records": self.records,
                "chemistry_groups": list(self.groups),
                "independent_group_scores_a": list(self.group_scores_a),
                "group_holdout_mae_a": self.holdout_mae_a,
                "applicability_domain": self.training_domain,
            },
            "features": list(FEATURE_NAMES),
            "coefficients": coefficients.tolist(),
            "claim_boundary": (
                "A size crossing is geometric accessibility, not diffusion, partitioning or leaching. "
                "Pressure, humidity, morphology, probe definition, replicates and target uncertainty are recorded for audit, "
                "but this scaffold does not yet learn their effects."
            ),
        }
