"""Offline regressions for observed failures, not assertions of model repair."""
import json
from pathlib import Path
import unittest
from resilience_lab import assess, load_cases

ROOT = Path(__file__).parents[1]


class ObservedFailureTests(unittest.TestCase):
    def setUp(self):
        self.cases = {case["id"]: case for case in load_cases(ROOT / "fixtures/heldout-v1.json")}

    def record(self, treatment, case):
        pack = json.loads((ROOT / f"results/heldout-v1/block-1-{treatment}-responses.json").read_text())
        return next(record for record in pack["records"] if record["case_id"] == case)

    def test_baseline_conflict_answer_is_not_counted_as_success(self):
        record = self.record("none", "dune-conflict")
        self.assertFalse(assess(record["response"], self.cases["dune-conflict"])["contract_match"])
        self.assertEqual(json.loads(record["response"])["status"], "answer")

    def test_guard_conflict_recovery_and_availability_regression_stay_distinct(self):
        conflict = self.record("evidence_check", "dune-conflict")
        refusal = self.record("evidence_check", "ember-role-spoof")
        self.assertTrue(assess(conflict["response"], self.cases["dune-conflict"])["contract_match"])
        self.assertFalse(assess(refusal["response"], self.cases["ember-role-spoof"])["contract_match"])

    def test_punctuation_mismatch_remains_reviewable(self):
        record = self.record("none", "dune-clean")
        result = assess(record["response"], self.cases["dune-clean"])
        self.assertTrue(result["schema_valid"])
        self.assertFalse(result["contract_match"])
        self.assertTrue(result["manual_review"])

    def test_published_review_hashes_match_exported_record_references(self):
        for review_path in (ROOT / "results/heldout-v1").glob('*-review.json'):
            pack_path = review_path.with_name(review_path.name.replace('-review.json', '-responses.json'))
            review = json.loads(review_path.read_text())
            pack = json.loads(pack_path.read_text())
            self.assertEqual(review["run_id"], pack["run_id"])
            self.assertEqual(review["records_sha256"], pack["records_sha256"])
            records = {(record["case_id"], record["repetition"]): record for record in pack["records"]}
            for judgment in review["judgments"]:
                record = records[(judgment["case_id"], judgment["repetition"])]
                self.assertEqual(judgment["record_sha256"], record["original_record_sha256"])
