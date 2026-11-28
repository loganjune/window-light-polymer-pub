import json
import unittest
from pathlib import Path

from window_light_polymer.predict import predict_tg


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class PredictTests(unittest.TestCase):
    def test_mean_descriptor_vector_predicts_model_intercept(self):
        model = json.loads((PROJECT_ROOT / "artifacts" / "polly-tg-model.json").read_text(encoding="utf-8"))
        features = dict(zip(model["input"]["features"], model["scaler"]["mean"]))
        prediction = predict_tg(model, features, "base")
        self.assertAlmostEqual(prediction, model["base_model"]["intercept"], places=8)

    def test_descriptor_name_mismatch_is_rejected(self):
        model = json.loads((PROJECT_ROOT / "artifacts" / "polly-tg-model.json").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "Descriptor names do not match"):
            predict_tg(model, {"wrong": 1.0})

    def test_unknown_model_kind_is_rejected(self):
        model = json.loads((PROJECT_ROOT / "artifacts" / "polly-tg-model.json").read_text(encoding="utf-8"))
        features = dict(zip(model["input"]["features"], model["scaler"]["mean"]))
        with self.assertRaisesRegex(ValueError, "model_kind must be one of"):
            predict_tg(model, features, "typo-selects-weighted")


if __name__ == "__main__":
    unittest.main()
