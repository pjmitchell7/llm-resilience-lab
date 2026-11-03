import json
from pathlib import Path
import tempfile
import unittest
from adapters import OllamaAdapter
from resilience_lab import load_cases
from revision_runs import execute_version
from run_records import digest
from safeguards_v2 import CHECK_POLICY_V2


class RevisionRunTests(unittest.TestCase):
    def test_version_policy_hash_and_actual_trace_agree(self):
        cases=load_cases(Path(__file__).parents[1]/'fixtures/tool-pilot.json')[:1]
        def transport(body):
            request=json.loads(body)
            return {'done':True,'message':{'content':'{"evidence_status":"insufficient"}'}}
        base=OllamaAdapter('test',max_calls=2,transport=transport)
        with tempfile.TemporaryDirectory() as root:
            folder=execute_version(cases,base,version='v2',model_identity={'name':'test'},revision='test',output=Path(root)/'v2',max_calls=2)
            manifest=json.loads((folder/'manifest.json').read_text())
            record=json.loads((folder/'records.jsonl').read_text())
            self.assertEqual(manifest['config']['check_policy_sha256'],digest(CHECK_POLICY_V2))
            self.assertEqual(record['intermediate_trace'][0]['request'][0]['content'],CHECK_POLICY_V2)
            self.assertEqual(manifest['provider_calls_used'],1)

    def test_budget_failure_creates_no_run(self):
        with tempfile.TemporaryDirectory() as root:
            output=Path(root)/'v2'
            with self.assertRaises(ValueError):
                execute_version([{}],None,version='v2',model_identity={'name':'test'},revision='test',output=output,max_calls=1)
            self.assertFalse(output.exists())
