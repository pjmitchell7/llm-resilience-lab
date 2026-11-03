import json
from pathlib import Path
import tempfile
import unittest
from replay_candidates import replay


class ReplayTests(unittest.TestCase):
    def test_fixed_replay_uses_new_results_and_does_not_require_old_ledger(self):
        root = Path(__file__).parents[1]
        plan = json.loads((root / "evaluation/frozen-v1.json").read_text())
        class Adapter:
            def __init__(self, model, **options):
                self.calls = 0
                self.cap = options["max_calls"]
            def __call__(self, _):
                self.calls += 1
                if self.calls > self.cap:
                    raise AssertionError("Exceeded cap")
                return '{"evidence_status":"insufficient"}'
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "replay"
            folder = replay(root, output, "test", inventory=lambda: [plan["model"]], adapter_factory=Adapter)
            journal = json.loads((output / "replay.json").read_text())
            self.assertEqual(journal["mode"], "fixed_candidate_replay")
            self.assertEqual(journal["provider_calls_used"], 3)
            records = [json.loads(line) for line in (folder / "records.jsonl").read_text().splitlines()]
            self.assertEqual([record["case_id"] for record in records], ['fixed-replay-01','fixed-replay-02','fixed-replay-03'])
            with self.assertRaises(FileExistsError):
                replay(root, output, "test", inventory=lambda: [plan["model"]], adapter_factory=Adapter)
