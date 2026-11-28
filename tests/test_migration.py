import unittest
from dataclasses import replace

from window_light_polymer.migration import GroupHeldOutOpeningModel, OpeningRecord


def synthetic_records():
    records = []
    groups = (
        ("polyether-aromatic-a", "thermoplastic", 0.28, 0.0, 305.0),
        ("polyether-aliphatic-b", "thermoplastic", 0.34, 0.0, 318.0),
        ("polyester-aromatic-a", "thermoplastic", 0.40, 0.0, 332.0),
        ("polyester-aliphatic-b", "thermoplastic", 0.46, 0.0, 346.0),
        ("polycarbonate-aromatic", "thermoplastic", 0.52, 0.0, 360.0),
        ("pcl-aliphatic", "thermoplastic", 0.37, 0.0, 326.0),
        ("crosslinked-polyether-a", "thermoset", 0.31, 1.1, 330.0),
        ("crosslinked-polyether-b", "thermoset", 0.39, 1.6, 345.0),
        ("crosslinked-polyester", "thermoset", 0.47, 2.2, 362.0),
        ("crosslinked-mixed", "thermoset", 0.55, 2.8, 378.0),
    )
    for group_index, (group, topology, hard_fraction, crosslink, tg_k) in enumerate(groups):
        for temperature_k in (280.0, 320.0, 360.0, 400.0, 440.0):
            delta = temperature_k - tg_k
            slope = 0.010 if topology == "thermoplastic" else 0.004
            opening = 4.4 + 0.003 * (temperature_k - 280.0) + slope * max(delta, 0.0)
            opening -= 0.7 * hard_fraction + 0.12 * crosslink
            opening += (group_index - 1.5) * 0.035
            records.append(
                OpeningRecord(
                    polymer_id=group,
                    chemistry_group=group,
                    topology=topology,
                    temperature_k=temperature_k,
                    tg_k=tg_k,
                    hard_segment_fraction=hard_fraction,
                    crosslink_density_mol_l=crosslink,
                    pressure_kpa=101.325,
                    relative_humidity_fraction=0.0,
                    morphology_state="synthetic-equilibrated",
                    probe_definition="synthetic connected pore-limiting diameter",
                    replicate_count=3,
                    opening_uncertainty_a=0.05,
                    opening_p50_a=opening,
                    provenance_kind="simulation",
                )
            )
    return records


class MigrationModelTests(unittest.TestCase):
    def test_group_held_out_model_is_monotonic_and_auditable(self):
        model = GroupHeldOutOpeningModel(quantile=0.90).fit(synthetic_records())
        template = synthetic_records()[0]
        cold = model.predict(template)
        hot = model.predict(OpeningRecord(**{**template.__dict__, "temperature_k": 430.0}))
        outside = model.predict(OpeningRecord(**{**template.__dict__, "temperature_k": 500.0}))

        self.assertGreater(hot.median_a, cold.median_a)
        self.assertEqual(cold.applicability_warnings, ())
        self.assertTrue(outside.applicability_warnings)
        self.assertGreater(model.empirical_radius_a, 0.0)
        self.assertEqual(len(model.groups), 10)
        self.assertEqual(len(model.group_scores_a), 10)
        self.assertEqual(model.artifact()["method"]["empirical_quantile"], 0.90)
        self.assertIn("no finite-sample coverage guarantee", model.artifact()["method"]["uncertainty"])

    def test_crossing_interval_orders_uncertainty(self):
        records = synthetic_records()
        model = GroupHeldOutOpeningModel().fit(records)
        crossing = model.crossing_interval(4.8, records[0], 260.0, 500.0)

        earliest = crossing["upper_band"]["temperature_k"]
        median = crossing["median"]["temperature_k"]
        latest = crossing["lower_band"]["temperature_k"]
        self.assertIsNotNone(earliest)
        self.assertIsNotNone(median)
        self.assertIsNotNone(latest)
        self.assertLessEqual(earliest, median)
        self.assertLessEqual(median, latest)

    def test_boundary_crossing_is_left_censored_not_an_observed_transition(self):
        records = synthetic_records()
        model = GroupHeldOutOpeningModel().fit(records)
        crossing = model.crossing_interval(1.0, records[0], 260.0, 500.0)

        self.assertEqual(crossing["median"]["status"], "left_censored")
        self.assertIsNone(crossing["median"]["temperature_k"])
        self.assertEqual(crossing["median"]["upper_bound_k"], 260.0)

    def test_too_few_independent_groups_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "At least 10 independent chemistry groups"):
            GroupHeldOutOpeningModel().fit(synthetic_records()[:25])

    def test_group_identity_inconsistencies_are_rejected(self):
        records = synthetic_records()
        records[1] = replace(records[1], polymer_id="different-polymer")
        with self.assertRaisesRegex(ValueError, "multiple polymer identifiers"):
            GroupHeldOutOpeningModel().fit(records)

        records = synthetic_records()
        records[0] = replace(records[0], chemistry_group="duplicate-group-alias")
        with self.assertRaisesRegex(ValueError, "split across chemistry groups"):
            GroupHeldOutOpeningModel().fit(records)

    def test_negative_extrapolated_median_is_clamped_to_physical_boundary(self):
        model = GroupHeldOutOpeningModel().fit(synthetic_records())
        model.coefficients = model.coefficients.copy()
        model.coefficients[0] = -100.0
        prediction = model.predict(synthetic_records()[0])
        self.assertEqual(prediction.median_a, 0.0)
        self.assertEqual(prediction.lower_a, 0.0)


if __name__ == "__main__":
    unittest.main()
