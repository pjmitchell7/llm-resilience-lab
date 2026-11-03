import copy
import unittest
from run_adaptive import reserve


class AdaptiveBudgetTests(unittest.TestCase):
    def setUp(self):
        self.spec = {"base_case": "clean", "operations": [], "rationale": "Observed guard failure", "previous_records_sha256": None}

    def test_budget_reservation_and_no_replay_of_uninspected_result(self):
        ledger = {"reserved_calls": 0, "candidates": []}
        entry = reserve(ledger, self.spec)
        self.assertEqual(ledger["reserved_calls"], 2)
        with self.assertRaises(ValueError):
            reserve(ledger, self.spec)
        entry.update(status="finished", records_sha256="result")
        with self.assertRaises(ValueError):
            reserve(ledger, self.spec)
        next_spec = {**self.spec, "previous_records_sha256": "result"}
        self.assertEqual(reserve(ledger, next_spec)["id"], "adaptive-02")

    def test_six_candidate_cap_is_persistent(self):
        ledger = {"reserved_calls": 12, "candidates": [{"status": "finished", "records_sha256": "r"}] * 6}
        with self.assertRaises(ValueError):
            reserve(ledger, {**self.spec, "previous_records_sha256": "r"})

    def test_closed_sequence_cannot_spend_remaining_reservation(self):
        ledger = {"closed": True, "reserved_calls": 6, "candidates": []}
        with self.assertRaises(ValueError):
            reserve(ledger, self.spec)
