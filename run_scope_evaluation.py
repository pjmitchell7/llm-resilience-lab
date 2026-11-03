"""Run the frozen v1/v3 comparison once, preserving every treatment."""
import argparse
import json
from pathlib import Path
import subprocess

from adapters import OllamaAdapter
from freeze_scope_evaluation import verify
from freeze_eval import verify_plan
from resilience_lab import load_cases
from revision_runs_v3 import execute_version
from run_evaluation import installed_models
from run_records import digest


def run_blocks(root,plan,output,revision,*,inventory=installed_models,adapter_factory=OllamaAdapter):
    verify(root,plan)
    original=json.loads((root/'evaluation/frozen-v1.json').read_text())
    verify_plan(root,original)
    cases=load_cases(root/'fixtures/v3-heldout.json')
    if len(cases)!=plan['case_count']:
        raise ValueError('Case count changed')
    output.mkdir(parents=True,exist_ok=False)
    (output/'frozen-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    journal={'status':'running','source_revision':revision,'plan_sha256':digest(plan),
             'max_calls':plan['max_calls'],'provider_calls_used':0,'treatments':[]}
    def save():
        temporary=output/'progress.tmp'
        temporary.write_text(json.dumps(journal,indent=2),encoding='utf-8')
        temporary.replace(output/'progress.json')
    save()
    try:
        for block,versions in enumerate(plan['blocks'],1):
            for version in versions:
                verify(root,plan)
                model=next((item for item in inventory() if item['name']==plan['model']['name']),None)
                if model is None or model['digest']!=plan['model']['digest']:
                    raise ValueError('Installed model differs from frozen comparison')
                cap=2*len(cases)
                if journal['provider_calls_used']+cap>plan['max_calls']:
                    raise ValueError('Comparison call budget exhausted')
                base=adapter_factory(model['name'],max_calls=cap,max_output_tokens=256,temperature=0.0)
                entry={'block':block,'version':version,'status':'running','reserved_calls':cap}
                journal['treatments'].append(entry);save()
                try:
                    folder=execute_version(cases,base,version=version,model_identity=plan['model'],
                                           revision=revision,output=output/f'block-{block}-{version}',max_calls=cap)
                    entry.update(status='finished',directory=folder.name)
                except BaseException:
                    entry['status']='interrupted'
                    raise
                finally:
                    entry['provider_calls_used']=base.calls
                    journal['provider_calls_used']+=base.calls
                    save()
        journal['status']='finished'
    except BaseException:
        journal['status']='interrupted'
        raise
    finally:
        save()
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=Path('runs/revisions-v3-final'))
    args=parser.parse_args()
    root=Path(__file__).parent
    if subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
        parser.error('Commit source and plan before final inference')
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    plan=json.loads((root/'evaluation/frozen-revisions-v3.json').read_text())
    print(run_blocks(root,plan,args.output,revision))
