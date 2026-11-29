import unittest

from window_light_polymer.md_pilot import audit_md_pilot


class MdPilotTests(unittest.TestCase):
    def test_selective_pilot_records_failure_without_overclaiming(self):
        result = audit_md_pilot()
        self.assertEqual("selective_pilot_analyzed_physical_stability_failed", result["status"])
        self.assertEqual(17, result["temperatures"])
        self.assertEqual([20, 100], result["temperature_ramp_endpoints"])
        self.assertEqual(2, result["pending_acceptance_checks"])
        self.assertEqual(1, result["failed_acceptance_checks"])


if __name__ == "__main__":
    unittest.main()
