import unittest

from window_light_polymer.artifact_audit import _compare


class ArtifactAuditTests(unittest.TestCase):
    def test_small_platform_noise_is_allowed_but_material_drift_is_rejected(self):
        _compare({"coefficients": [5.0, -0.25]}, {"coefficients": [5.000004, -0.249995]})

        with self.assertRaisesRegex(ValueError, "Artifact number differs"):
            _compare({"coefficients": [5.0]}, {"coefficients": [5.001]})


if __name__ == "__main__":
    unittest.main()
