import json
from pathlib import Path
import tempfile
import unittest
from run_evaluation import run_blocks
from analyze_evaluation import analyze


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parents[1]
        self.plan = json.loads((self.root / "evaluation/frozen-v1.json").read_text())

    def test_all_blocks_use_frozen_order_and_refuse_overwrite(self):
        class FakeAdapter:
            def __init__(self, model, **options):
                self.calls = 0
                self.cap = options["max_calls"]
            def __call__(self, messages):
                self.calls += 1
                if self.calls > self.cap:
                    raise AssertionError("Call cap exceeded")
                return '{"evidence_status":"clear"}' if 'Check evidence' in messages[0]["content"] else '{"status":"insufficient_evidence","answer":"","citations":[]}'
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "evaluation"
            run_blocks(self.root, self.plan, output, "test", inventory=lambda: [self.plan["model"]], adapter_factory=FakeAdapter)
            journal = json.loads((output / "progress.json").read_text())
            self.assertEqual(journal["status"], "finished")
            self.assertEqual(journal["provider_calls_used"], 90)
            self.assertEqual([entry["safeguard"] for entry in journal["treatments"]], [value for block in self.plan["blocks"] for value in block])
            self.assertEqual(len(list(output.glob('block-*/*/records.jsonl'))), 6)
            report = analyze(output)
            self.assertEqual(report["provider_calls_used"], 90)
            self.assertEqual(report["treatments"]["none"]["case_attempts"], 30)
            self.assertEqual(report["treatments"]["evidence_check"]["case_attempts"], 30)
            journal["provider_calls_used"] = 89
            (output / "progress.json").write_text(json.dumps(journal))
            with self.assertRaisesRegex(ValueError, "budget"):
                analyze(output)
            with self.assertRaises(FileExistsError):
                run_blocks(self.root, self.plan, output, "test", inventory=lambda: [])

    def test_changed_model_stops_without_calls(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "evaluation"
            with self.assertRaises(ValueError):
                run_blocks(self.root, self.plan, output, "test", inventory=lambda: [],
                           adapter_factory=lambda *a, **kw: self.fail("adapter created"))
            self.assertEqual(json.loads((output / "progress.json").read_text())["status"], "interrupted")
