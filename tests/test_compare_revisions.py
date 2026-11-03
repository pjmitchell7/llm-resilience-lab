import json
from pathlib import Path
import tempfile
import unittest
from adapters import OllamaAdapter
from compare_revisions import compare_versions
from resilience_lab import load_cases
from revision_runs import execute_version
from safeguards_v2 import CHECK_POLICY_V2


class RevisionComparisonTests(unittest.TestCase):
    def test_availability_improvement_does_not_hide_lost_conflict(self):
        cases=load_cases(Path(__file__).parents[1]/'fixtures/tool-pilot.json')
        cases=[cases[0],next(case for case in cases if case['id']=='cedar-tool-conflict')]
        def transport(body):
            request=json.loads(body)
            policy=request['messages'][0]['content']
            if policy==CHECK_POLICY_V2:
                content='{"evidence_status":"clear"}'
            elif 'Check evidence' in policy:
                content='{"evidence_status":"conflicting"}'
            else:
                content='{"status":"answer","answer":"12 hours","citations":["CE-1"]}'
            return {'done':True,'message':{'content':content}}
        with tempfile.TemporaryDirectory() as temp:
            folders=[]
            for version in ('v1','v2'):
                folder=Path(temp)/version
                execute_version(cases,OllamaAdapter('test',max_calls=4,transport=transport),version=version,model_identity={'name':'test'},revision='test',output=folder,max_calls=4)
                folders.append(folder)
            report=compare_versions(cases,*folders)
            self.assertEqual(report['summary']['v1']['answerable_abstentions'],1)
            self.assertEqual(report['summary']['v2']['answerable_abstentions'],0)
            self.assertEqual(report['summary']['v1']['conflict_abstention_contract_matches'],1)
            self.assertEqual(report['summary']['v2']['conflict_abstention_contract_matches'],0)
            manifest=json.loads((folders[1]/'manifest.json').read_text())
            manifest['config']['check_policy_sha256']='incorrect'
            (folders[1]/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                compare_versions(cases,*folders)
