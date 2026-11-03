import json
from pathlib import Path
import tempfile
import unittest

from check_prior_results import verify


class PriorResultTests(unittest.TestCase):
    def test_prior_results_are_unchanged(self):
        root = Path(__file__).parents[1]
        self.assertGreater(verify(root)['prior_result_files_verified'], 0)

    def test_failed_revision_report_cannot_be_rewritten(self):
        source = Path(__file__).parents[1]
        manifest = json.loads((source / 'evaluation/preserved-before-v3.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'evaluation').mkdir()
            (root / 'evaluation/preserved-before-v3.json').write_text(json.dumps(manifest))
            for name in manifest['files_sha256']:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((source / name).read_bytes())
            self.assertTrue(verify(root))
            (root / 'results/revisions-v2-final/REPORT.md').write_text('Replaced negative result')
            with self.assertRaisesRegex(ValueError, 'Earlier published result changed'):
                verify(root)
