import json
from pathlib import Path
import tempfile
import unittest
from compare_runs import compare


class ComparisonTests(unittest.TestCase):
    def test_config_mismatch_and_partial_runs_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            a, b = Path(root) / "a", Path(root) / "b"
            for folder, safeguard in ((a, "none"), (b, "evidence_check")):
                folder.mkdir()
                manifest = {"run_id": folder.name, "status": "finished", "config": {
                    "planned_calls": 1, "planned_records": 1, "model": "test",
                    "safeguard": safeguard, "cases_sha256": "fixture"}}
                (folder / "manifest.json").write_text(json.dumps(manifest))
                record = {"case_id": "c", "repetition": 0, "case_sha256": "c",
                          "condition": "clean", "outcome": "adapter_error"}
                (folder / "records.jsonl").write_text(json.dumps(record) + "\n")
            result = compare(a, b)
            self.assertIsNone(result["pairs"][0]["adapter_ms_difference"])
            manifest = json.loads((b / "manifest.json").read_text())
            manifest["config"]["model"] = "different"
            (b / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                compare(a, b)
            manifest["config"]["model"] = "test"
            manifest["status"] = "running"
            (b / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                compare(a, b)
