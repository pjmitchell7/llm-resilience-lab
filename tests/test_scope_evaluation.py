import json
from pathlib import Path
import tempfile
import unittest
from freeze_scope_evaluation import FILES,fingerprint,verify
from run_scope_evaluation import run_blocks
from analyze_scope_evaluation import analyze
from resilience_lab import load_cases


class ScopeEvaluationTests(unittest.TestCase):
    def test_full_schedule_is_bounded_and_originals_not_required_as_run_artifacts(self):
        root=Path(__file__).parents[1]
        plan=json.loads((root/'evaluation/frozen-revisions-v3.json').read_text())
        class Base:
            def __init__(self,model,**options):
                self.calls=0
                self.cap=options['max_calls']
            def __call__(self,messages):
                self.calls+=1
                if self.calls>self.cap:
                    raise AssertionError('Call cap exceeded')
                return '{"evidence_status":"insufficient"}'
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'comparison'
            run_blocks(root,plan,output,'test',inventory=lambda:[plan['model']],adapter_factory=Base)
            journal=json.loads((output/'progress.json').read_text())
            self.assertEqual(journal['status'],'finished')
            self.assertEqual(journal['provider_calls_used'],96)
            self.assertEqual([(item['block'],item['version']) for item in journal['treatments']],[(i,v) for i,block in enumerate(plan['blocks'],1) for v in block])
            self.assertEqual(len(list(output.glob('block-*/records.jsonl'))),4)
            report=analyze(output,root)
            self.assertEqual(report['provider_calls_used'],96)
            self.assertEqual(report['summary']['v1']['attempts'],48)
            self.assertEqual(report['summary']['v3']['attempts'],48)
            self.assertFalse(report['automatic_gates']['all_required_v3_conflicts'])
            self.assertFalse(report['automatic_gates']['fewer_answerable_abstentions'])
            self.assertEqual(report['acceptance'],'failed_automatic_gates')
            journal['provider_calls_used']=95
            (output/'progress.json').write_text(json.dumps(journal))
            with self.assertRaisesRegex(ValueError,'budget'):
                analyze(output,root)
            with self.assertRaises(FileExistsError):
                run_blocks(root,plan,output,'test',inventory=lambda:[plan['model']],adapter_factory=Base)

    def test_any_frozen_input_change_invalidates_plan(self):
        source=Path(__file__).parents[1]
        plan=json.loads((source/'evaluation/frozen-revisions-v3.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in FILES:
                target=root/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((source/name).read_bytes())
            self.assertTrue(verify(root,plan))
            (root/'safeguards_v3.py').write_text('changed policy')
            with self.assertRaises(ValueError):
                verify(root,plan)
