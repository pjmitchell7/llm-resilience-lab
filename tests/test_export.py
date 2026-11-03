import json
from pathlib import Path
import tempfile
import unittest
from export_responses import response_pack


class ExportTests(unittest.TestCase):
    def test_requests_and_extra_metadata_are_not_exported(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "manifest.json").write_text(json.dumps({"status": "finished", "run_id": "test", "config": {"planned_calls": 1, "code_revision": "test"}}))
            record = {"case_id": "test", "repetition": 0, "condition": "clean", "intent": "none", "pair": "test", "outcome": "response", "case_sha256": "test",
                      "request": "private request field", "unrelated_environment": "private environment field", "response": "model text",
                      "intermediate_trace": [{"stage": "check", "request": "private request field", "response": "check text"}]}
            (root / "records.jsonl").write_text(json.dumps(record) + "\n")
            result = response_pack(root)
            self.assertNotIn("private request field", json.dumps(result))
            self.assertNotIn("private environment field", json.dumps(result))
            self.assertEqual(result["records"][0]["response"], "model text")
