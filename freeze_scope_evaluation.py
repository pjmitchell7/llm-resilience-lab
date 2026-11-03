"""Freeze the new revision comparison independently of the original study."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

from run_evaluation import installed_models

FILES=('resilience_lab.py','adapters.py','safeguards.py','safeguards_v3.py',
       'run_records.py','revision_runs_v3.py','run_scope_evaluation.py','freeze_scope_evaluation.py',
       'compare_scope_revisions.py','analyze_scope_evaluation.py','compare_runs.py','run_evaluation.py',
       'fixtures/v3-heldout.json','evaluation/V3_FINAL_PROTOCOL.md')


def fingerprint(root):
    return {name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in FILES}


def verify(root,plan):
    if plan['files_sha256']!=fingerprint(root):
        raise ValueError('Frozen comparison files changed')
    if plan['blocks']!=[['v1','v3'],['v3','v1']] or plan['case_count']!=24 or plan['max_calls']!=192:
        raise ValueError('Frozen schedule or budget changed')
    if plan['settings']!={'temperature':0.0,'max_output_tokens':256}:
        raise ValueError('Frozen generation settings changed')
    return True


if __name__=='__main__':
    root=Path(__file__).parent
    original=json.loads((root/'evaluation/frozen-v1.json').read_text())
    model=next(item for item in installed_models() if item['name']==original['model']['name'])
    if model['digest']!=original['model']['digest']:
        raise ValueError('Installed model differs')
    plan={'created_at_utc':datetime.now(timezone.utc).isoformat(),'model':original['model'],
          'files_sha256':fingerprint(root),'settings':{'temperature':0.0,'max_output_tokens':256},
          'blocks':[['v1','v3'],['v3','v1']],'case_count':24,'max_calls':192,
          'warmup_calls':0,'scope':'New authored cases held out from revision tuning; not independent benchmark validation'}
    verify(root,plan)
    with (root/'evaluation/frozen-revisions-v3.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(plan,stream,indent=2)
    print('Frozen revision comparison created')
