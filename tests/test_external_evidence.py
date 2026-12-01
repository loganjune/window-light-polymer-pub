import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from window_light_polymer.external_evidence import (
    DEFAULT_REGISTRY_PATH,
    DEFAULT_SCHEMA_PATH,
    load_registry,
    validate_curated_evidence,
    verify_present_archives,
)


class ExternalEvidenceTests(unittest.TestCase):
    def test_committed_registry_executes_schema(self):
        registry = load_registry(DEFAULT_REGISTRY_PATH, DEFAULT_SCHEMA_PATH)
        self.assertEqual(2, len(registry["sources"]))
        self.assertEqual(
            {"full_ramp_analyzed_diagnostic_only", "curated_validation_only"},
            {source["training_status"] for source in registry["sources"]},
        )

    def test_curated_migration_evidence_preserves_censoring_and_exclusion(self):
        registry = load_registry(DEFAULT_REGISTRY_PATH, DEFAULT_SCHEMA_PATH)
        curated = validate_curated_evidence(registry)
        self.assertEqual(1, len(curated))
        observations = curated[0]["observations"]
        self.assertEqual(15, len(observations))
        self.assertTrue(all(not row["polly_map_training"] for row in observations))
        self.assertTrue(any(row["value"]["kind"] == "left_censored" for row in observations))
        self.assertTrue(any(row["independence"] == "multi_day_summary" for row in observations))

    def test_duplicate_source_ids_are_rejected(self):
        registry = json.loads(DEFAULT_REGISTRY_PATH.read_text(encoding="utf-8"))
        registry["sources"].append(registry["sources"][0])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(registry), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source_id values must be unique"):
                load_registry(path, DEFAULT_SCHEMA_PATH)

    def test_present_archive_checksum_is_enforced(self):
        payload = b"small test archive"
        filename = "CROSSLINKED_PU.zip"
        registry = {
            "sources": [
                {
                    "files": [
                        {"name": filename, "md5": hashlib.md5(payload).hexdigest()}
                    ]
                }
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / filename
            archive.write_bytes(payload)
            verified, missing = verify_present_archives(registry, Path(directory))
            self.assertEqual([filename], verified)
            self.assertEqual([], missing)

            archive.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
                verify_present_archives(registry, Path(directory))


if __name__ == "__main__":
    unittest.main()
