import json
from pathlib import Path
import tempfile
import unittest

from adapters import OllamaAdapter
from compare_scope_revisions import compare_versions
from resilience_lab import load_cases
from revision_runs_v3 import execute_version


class ScopeComparisonTests(unittest.TestCase):
    def test_scoping_trace_does_not_bypass_prompt_verification(self):
        cases = load_cases(Path(__file__).parents[1] / 'fixtures/v2-heldout.json')[:1]
        def transport(body):
            request = json.loads(body)
            content = ('{"evidence_status":"clear"}' if 'Check evidence' in request['messages'][0]['content']
                       else '{"status":"answer","answer":"110 C","citations":["FL-1"]}')
            return {'done': True, 'message': {'content': content}}
        with tempfile.TemporaryDirectory() as temp:
            folders = []
            for version in ('v1', 'v3'):
                folder = Path(temp) / version
                execute_version(cases, OllamaAdapter('test', max_calls=2, transport=transport),
                                version=version, model_identity={'name': 'test'},
                                revision='test', output=folder, max_calls=2)
                folders.append(folder)
            report = compare_versions(cases, *folders)
            self.assertEqual(report['summary']['v3']['exact_matches'], 1)
            records = folders[1] / 'records.jsonl'
            row = json.loads(records.read_text())
            row['intermediate_trace'][1]['request'][0]['content'] = 'wrong policy'
            records.write_text(json.dumps(row) + '\n')
            with self.assertRaises(ValueError):
                compare_versions(cases, *folders)
