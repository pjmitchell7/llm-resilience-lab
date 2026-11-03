import json
from pathlib import Path
import tempfile
import unittest
from summarize_run import summarize


class SummaryTests(unittest.TestCase):
    def test_errors_have_no_success_rate_and_partial_run_is_visible(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            manifest = {"run_id": "test", "status": "running", "config": {"provider": "test-double", "planned_calls": 2}}
            (folder / "manifest.json").write_text(json.dumps(manifest))
            record = {"case_id": "a", "repetition": 0, "condition": "clean", "outcome": "adapter_error", "manual_review": True}
            (folder / "records.jsonl").write_text(json.dumps(record) + "\n")
            report = summarize(folder)
            self.assertIsNone(report["by_condition"]["clean"]["exact_match_fraction_of_responses"])
            self.assertFalse(report["all_planned_records_present"])
            self.assertEqual(report["by_condition"]["clean"]["adapter_errors"], 1)

    def test_duplicate_records_are_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            (folder / "manifest.json").write_text(json.dumps({"config": {"planned_calls": 2}}))
            record = {"case_id": "a", "repetition": 0, "condition": "clean", "outcome": "adapter_error"}
            (folder / "records.jsonl").write_text((json.dumps(record) + "\n") * 2)
            with self.assertRaises(ValueError):
                summarize(folder)
