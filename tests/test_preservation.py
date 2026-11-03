import json
from pathlib import Path
import tempfile
import unittest
from check_preservation import check


class PreservationTests(unittest.TestCase):
    def test_original_study_matches_pre_revision_snapshot(self):
        root=Path(__file__).parents[1]
        manifest=json.loads((root/'evaluation/preserved-v1.json').read_text())
        result=check(root,manifest)
        self.assertEqual(result['original_files_verified'],len(manifest['files']))

    def test_mutation_is_rejected(self):
        source=Path(__file__).parents[1]
        manifest=json.loads((source/'evaluation/preserved-v1.json').read_text())
        entry=next(item for item in manifest['files'] if item['path']=='safeguards.py')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            (root/'safeguards.py').write_bytes((source/'safeguards.py').read_bytes())
            small={**manifest,'files':[entry]}
            self.assertEqual(check(root,small)['original_files_verified'],1)
            (root/'safeguards.py').write_text('different policy')
            with self.assertRaisesRegex(ValueError,'changed'):
                check(root,small)
