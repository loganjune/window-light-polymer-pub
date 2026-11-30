import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


class ScientificValidationStatusTests(unittest.TestCase):
    def test_matrix_is_complete_and_does_not_overclaim(self):
        root = Path(__file__).resolve().parents[1]
        data = json.loads((root / "research/scientific-validation-status.json").read_text())
        schema = json.loads((root / "research/scientific-validation-status.schema.json").read_text())
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(data)
        self.assertEqual(5, len(data["checks"]))
        self.assertEqual(5, len({item["check_id"] for item in data["checks"]}))
        self.assertTrue(all(len(item["plain_language"]) >= 40 for item in data["checks"]))
        self.assertEqual("failed", next(item for item in data["checks"] if item["check_id"] == "physical_stability")["status"])
        statuses = [item["status"] for item in data["checks"]]
        self.assertEqual(3, statuses.count("partial"))
        self.assertEqual(1, statuses.count("failed"))
        self.assertEqual(1, statuses.count("not_tested"))
        self.assertNotIn("pass", statuses)


if __name__ == "__main__":
    unittest.main()
