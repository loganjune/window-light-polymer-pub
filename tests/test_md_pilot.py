import unittest

from window_light_polymer.md_pilot import audit_md_pilot


class MdPilotTests(unittest.TestCase):
    def test_registered_pilot_is_consistent_but_not_claimed_analyzed(self):
        result = audit_md_pilot()
        self.assertEqual("registered_not_downloaded", result["status"])
        self.assertEqual(17, result["temperatures"])
        self.assertEqual([20, 100], result["temperature_ramp_endpoints"])
        self.assertGreaterEqual(result["pending_acceptance_checks"], 6)


if __name__ == "__main__":
    unittest.main()
