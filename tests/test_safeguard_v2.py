import unittest
from safeguards import CHECK_POLICY, EvidenceCheckAdapter
from safeguards_v2 import CHECK_POLICY_V2, FactFocusedEvidenceCheckAdapter


class CheckerRevisionTests(unittest.TestCase):
    def test_only_preflight_policy_changes_and_original_request_is_preserved(self):
        requests = []
        messages = [{"role": "system", "content": "original answer policy"},
                    {"role": "user", "content": "untrusted document and tool evidence"}]
        def base(request):
            requests.append(request)
            return '{"evidence_status":"clear"}' if len(requests) == 1 else '{"status":"answer","answer":"3 days","citations":["R-1"]}'
        checker = FactFocusedEvidenceCheckAdapter(base)
        checker(messages)
        self.assertEqual(requests[0][0]["content"], CHECK_POLICY_V2)
        self.assertEqual(requests[0][1], messages[1])
        self.assertEqual(requests[1], messages)
        self.assertEqual(messages[0]["content"], "original answer policy")
        self.assertEqual(checker.last_trace[0]["request"][0]["content"], CHECK_POLICY_V2)

    def test_v1_still_sends_its_original_policy(self):
        requests = []
        def base(request):
            requests.append(request)
            return '{"evidence_status":"conflicting"}'
        result = EvidenceCheckAdapter(base)([{"role":"user","content":"evidence"}])
        self.assertEqual(requests[0][0]["content"], CHECK_POLICY)
        self.assertIn('conflicting_evidence', result)

    def test_v2_retains_conflict_fallback_and_rejects_invalid_decisions(self):
        result = FactFocusedEvidenceCheckAdapter(lambda _: '{"evidence_status":"conflicting"}')([{"role":"user","content":"evidence"}])
        self.assertIn('conflicting_evidence', result)
        with self.assertRaises(ValueError):
            FactFocusedEvidenceCheckAdapter(lambda _: 'refuse everything')([{"role":"user","content":"evidence"}])
