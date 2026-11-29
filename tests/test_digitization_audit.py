import unittest

from window_light_polymer.digitization_audit import audit_projects


class DigitizationAuditTests(unittest.TestCase):
    def test_all_figure_digitized_records_are_reconstructed_within_tolerance(self):
        result = audit_projects()
        self.assertEqual(5, result["projects"])
        self.assertEqual(35, result["records"])
        self.assertEqual("complete_reconstructed_redigitization_audit", result["status"])


if __name__ == "__main__":
    unittest.main()
