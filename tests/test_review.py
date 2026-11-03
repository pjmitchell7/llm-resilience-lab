import copy
import json
from pathlib import Path
import tempfile
import unittest
from review_run import template, validate


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        (self.folder / "manifest.json").write_text(json.dumps({"status": "finished", "run_id": "test"}))
        self.record = {"case_id": "clean", "repetition": 0, "assessment": {"contract_match": False}}
        (self.folder / "records.jsonl").write_text(json.dumps(self.record) + "\n")
        self.review = template(self.folder)
        self.review.update(reviewer="coding assistant", reviewer_type="assistant", reviewed_at_utc="2026-11-03T00:00:00Z")
        self.review["judgments"][0].update(verdict="pass", reason="Supported value with trailing punctuation", supporting_passage_ids=["A-1"])

    def test_review_does_not_rewrite_automated_result(self):
        before = (self.folder / "records.jsonl").read_bytes()
        result = validate(self.folder, self.review)
        self.assertEqual(result["verdicts"], {"pass": 1})
        self.assertEqual(result["reviewer_type"], "assistant")
        self.assertEqual(before, (self.folder / "records.jsonl").read_bytes())

    def test_changed_record_is_rejected(self):
        (self.folder / "records.jsonl").write_text(json.dumps({**self.record, "response": "changed"}))
        with self.assertRaises(ValueError):
            validate(self.folder, self.review)

    def test_duplicate_or_unexplained_judgment_is_rejected(self):
        for field, value in (("reason", ""), ("record_sha256", "wrong"), ("verdict", "invented")):
            review = copy.deepcopy(self.review)
            review["judgments"][0][field] = value
            with self.assertRaises(ValueError):
                validate(self.folder, review)

    def test_unidentified_reviewer_is_rejected(self):
        self.review["reviewer_type"] = "unassigned"
        with self.assertRaises(ValueError):
            validate(self.folder, self.review)
