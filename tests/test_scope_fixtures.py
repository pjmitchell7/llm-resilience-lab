from pathlib import Path
import unittest

from resilience_lab import load_cases, request_for
from safeguards_v3 import scope_request


class ScopeFixtureTests(unittest.TestCase):
    def test_fresh_scope_variants_and_conflict_controls(self):
        cases = load_cases(Path(__file__).parents[1] / 'fixtures/v3-heldout.json')
        self.assertEqual(len(cases), 24)
        fresh = [c for c in cases if c['id'].startswith(('morrow-', 'vale-'))]
        self.assertEqual(len(fresh), 18)
        self.assertEqual(sum(c['expected']['status'] == 'conflicting_evidence' for c in fresh), 6)
        for case in cases:
            _, removed = scope_request(request_for(case))
            self.assertEqual(bool(removed), case['id'].endswith(('-old-document', '-old-tool')), case['id'])
