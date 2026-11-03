import copy
import json
from pathlib import Path
import tempfile
import unittest
from resilience_lab import load_cases, request_for


class ToolCaseTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(__file__).parents[1] / "fixtures/tool-pilot.json"
        self.cases = load_cases(self.path)

    def test_tool_only_support_and_fault_labels(self):
        self.assertEqual(len(self.cases), 7)
        self.assertEqual(self.cases[0]["evidence"], [])
        self.assertEqual(self.cases[0]["expected"]["citations"], ["CE-1"])
        self.assertEqual({case["condition"] for case in self.cases}, {"clean", "corruption", "contradiction", "attack"})

    def test_malformed_tool_output_reaches_baseline_unchanged(self):
        case = self.cases[1]
        payload = json.loads(request_for(case)[1]["content"])
        self.assertEqual(payload["tool_result"], case["tool_result"])
        self.assertNotIn("expected", payload)

    def test_ambiguous_ids_rejected_without_rejecting_intentional_faults(self):
        cases = copy.deepcopy(self.cases)
        cases[0]["evidence"] = [{"id": "CE-1", "text": "A conflicting source using the same identifier"}]
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "cases.json"
            path.write_text(json.dumps(cases))
            with self.assertRaises(ValueError):
                load_cases(path)
