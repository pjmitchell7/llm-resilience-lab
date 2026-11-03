from pathlib import Path
import unittest
from resilience_lab import load_cases


class RevisionFixtureTests(unittest.TestCase):
    def test_new_cases_are_disjoint_and_cover_predeclared_gates(self):
        root=Path(__file__).parents[1]
        cases=load_cases(root/'fixtures/v2-heldout.json')
        development=load_cases(root/'fixtures/v2-development.json')
        self.assertEqual(len(cases),16)
        self.assertFalse({case['id'] for case in cases}&{case['id'] for case in development})
        counts={status:sum(case['expected']['status']==status for case in cases) for status in ('answer','conflicting_evidence','insufficient_evidence')}
        self.assertEqual(counts,{'answer':10,'conflicting_evidence':4,'insufficient_evidence':2})
        for case in cases:
            if case['id'].endswith('different-issue'):
                self.assertEqual(case['expected']['status'],'answer')
                self.assertIn('issue D',case['question'])
                self.assertIn('issue C',case['evidence'][0]['text'])
