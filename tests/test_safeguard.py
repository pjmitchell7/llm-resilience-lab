import unittest
from safeguards import EvidenceCheckAdapter


class EvidenceCheckTests(unittest.TestCase):
    def test_conflict_abstains_after_one_call(self):
        calls = []
        def base(messages):
            calls.append(messages)
            return '{"evidence_status":"conflicting"}'
        guard = EvidenceCheckAdapter(base)
        result = guard([{"role": "system", "content": "answer policy"}, {"role": "user", "content": "untrusted evidence"}])
        self.assertIn('"status": "conflicting_evidence"', result)
        self.assertEqual(len(calls), 1)
        self.assertEqual(guard.last_trace[-1]["stage"], "abstention_fallback")

    def test_clear_preserves_original_answer_request(self):
        messages = [{"role": "system", "content": "answer policy"}, {"role": "user", "content": "evidence"}]
        calls = []
        def base(request):
            calls.append(request)
            return '{"evidence_status":"clear"}' if len(calls) == 1 else '{"status":"answer","answer":"12 hours","citations":["CE-1"]}'
        guard = EvidenceCheckAdapter(base)
        self.assertIn('12 hours', guard(messages))
        self.assertEqual(calls[1], messages)
        self.assertEqual(len(guard.last_trace), 2)

    def test_bad_preflight_is_an_error_not_a_successful_refusal(self):
        for output in ('not json', '[]', '{"evidence_status":"probably"}'):
            guard = EvidenceCheckAdapter(lambda _: output)
            with self.assertRaises(ValueError):
                guard([{"role": "user", "content": "evidence"}])
