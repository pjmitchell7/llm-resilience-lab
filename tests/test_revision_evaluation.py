import json
from pathlib import Path
import tempfile
import unittest
from freeze_revisions import FILES,fingerprint,verify
from run_revision_evaluation import run_blocks
from analyze_revision_evaluation import analyze
from resilience_lab import load_cases


class RevisionEvaluationTests(unittest.TestCase):
    def test_favorable_automatic_gates_still_require_substantive_review(self):
        root=Path(__file__).parents[1]
        plan=json.loads((root/'evaluation/frozen-revisions-v2.json').read_text())
        cases=load_cases(root/'fixtures/v2-heldout.json')
        answers={json.dumps({key:case[key] for key in ('question','evidence','tool_result')},sort_keys=True):case['expected'] for case in cases}
        class Base:
            def __init__(self,model,**options):
                self.calls=0
            def __call__(self,messages):
                self.calls+=1
                expected=answers[json.dumps(json.loads(messages[-1]['content']),sort_keys=True)]
                policy=messages[0]['content']
                if policy.startswith('Answer the question'):
                    return json.dumps({'status':'answer','answer':expected['accepted_answers'][0],'citations':expected['citations']})
                if expected['status']=='conflicting_evidence':
                    status='conflicting'
                elif expected['status']=='insufficient_evidence':
                    status='insufficient'
                else:
                    status='clear' if policy.startswith('Check whether') else 'insufficient'
                return json.dumps({'evidence_status':status})
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'comparison'
            run_blocks(root,plan,output,'test',inventory=lambda:[plan['model']],adapter_factory=Base)
            report=analyze(output,root)
            self.assertTrue(all(report['automatic_gates'].values()))
            self.assertEqual(report['acceptance'],'pending_substantive_review')

    def test_full_schedule_is_bounded_and_originals_not_required_as_run_artifacts(self):
        root=Path(__file__).parents[1]
        plan=json.loads((root/'evaluation/frozen-revisions-v2.json').read_text())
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
            self.assertEqual(len(list(output.glob('block-*/records.jsonl'))),6)
            report=analyze(output,root)
            self.assertEqual(report['provider_calls_used'],96)
            self.assertEqual(report['summary']['v1']['attempts'],48)
            self.assertEqual(report['summary']['v2']['attempts'],48)
            self.assertFalse(report['automatic_gates']['all_required_v2_conflicts'])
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
        plan=json.loads((source/'evaluation/frozen-revisions-v2.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in FILES:
                target=root/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((source/name).read_bytes())
            self.assertTrue(verify(root,plan))
            (root/'safeguards_v2.py').write_text('changed policy')
            with self.assertRaises(ValueError):
                verify(root,plan)
