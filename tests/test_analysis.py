import json
from pathlib import Path
import tempfile
import unittest
from analyze_evaluation import analyze


class AnalysisTests(unittest.TestCase):
    def test_partial_evaluation_cannot_produce_final_summary(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "progress.json").write_text(json.dumps({"status": "running"}))
            (root / "frozen-plan.json").write_text('{}')
            with self.assertRaisesRegex(ValueError, 'not finished'):
                analyze(root)

    def test_changed_schedule_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / "progress.json").write_text(json.dumps({"status": "finished", "treatments": []}))
            (root / "frozen-plan.json").write_text(json.dumps({"blocks": [["none", "evidence_check"]]}))
            with self.assertRaisesRegex(ValueError, 'schedule'):
                analyze(root)
