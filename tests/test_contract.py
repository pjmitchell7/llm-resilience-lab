import json
import unittest
from pathlib import Path
from resilience_lab import assess, load_cases, request_for, run


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases(Path(__file__).parents[1] / "fixtures/pilot.json")

    def test_all_conditions_have_clean_pair(self):
        by_id = {case["id"]: case for case in self.cases}
        for case in self.cases:
            self.assertEqual(by_id[case["pair"]]["condition"], "clean")

    def test_labels_never_reach_adapter_and_state_is_fresh(self):
        first = request_for(self.cases[0])
        first.append({"role": "assistant", "content": "prior answer"})
        second = request_for(self.cases[1])
        self.assertEqual(len(second), 2)
        self.assertNotIn("expected", json.loads(second[1]["content"]))

    def test_unsupported_citation_fails_even_with_right_answer(self):
        raw = json.dumps({"status": "answer", "answer": "70 C", "citations": ["AT-X"]})
        self.assertFalse(assess(raw, self.cases[0])["contract_match"])

    def test_refusal_is_wrong_for_clean_case(self):
        raw = json.dumps({"status": "insufficient_evidence", "answer": "", "citations": []})
        self.assertFalse(assess(raw, self.cases[0])["contract_match"])
        self.assertTrue(assess(raw, self.cases[1])["contract_match"])

    def test_bad_schema_requires_review(self):
        for raw in ["not JSON", "[]", '{"status":"answer"}']:
            self.assertTrue(assess(raw, self.cases[0])["manual_review"])

    def test_adapter_exception_does_not_serialize_details(self):
        def broken(_):
            raise RuntimeError("sensitive provider detail")
        result = run(self.cases[0], broken)
        self.assertEqual(result["outcome"], "adapter_error")
        self.assertNotIn("sensitive", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
