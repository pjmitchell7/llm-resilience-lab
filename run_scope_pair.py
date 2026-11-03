"""One serial development pass per checker version, with a shared input set."""
import argparse
import json
from pathlib import Path
import subprocess

from adapters import OllamaAdapter
from freeze_eval import verify_plan
from resilience_lab import load_cases
from revision_runs_v3 import execute_version
from run_evaluation import installed_models


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--max-calls', type=int, required=True)
    args = parser.parse_args()
    root = Path(__file__).parent
    if subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
        parser.error('Commit changes before collecting results')
    cases = load_cases(args.cases)
    if args.max_calls != 4 * len(cases):
        parser.error('Set the exact two-version worst-case budget: four calls per case')
    plan = json.loads((root/'evaluation/frozen-v1.json').read_text())
    verify_plan(root,plan)
    model = next(item for item in installed_models() if item['name']==plan['model']['name'])
    if model['digest'] != plan['model']['digest']:
        parser.error('Installed model digest differs')
    revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    args.output.mkdir(parents=True,exist_ok=False)
    journal={'status':'running','scope':'Development comparison; previously observed cases are not held out',
             'source_revision':revision,'max_calls':args.max_calls,'treatments':[]}
    def save():
        temporary=args.output/'progress.tmp'
        temporary.write_text(json.dumps(journal,indent=2),encoding='utf-8')
        temporary.replace(args.output/'progress.json')
    save()
    try:
        for version in ('v1','v3'):
            base=OllamaAdapter(model['name'],max_calls=2*len(cases),max_output_tokens=256,temperature=0.0)
            entry={'version':version,'status':'running'}
            journal['treatments'].append(entry); save()
            folder=execute_version(cases,base,version=version,model_identity=plan['model'],revision=revision,
                                   output=args.output/version,max_calls=2*len(cases))
            entry.update(status='finished',directory=version,provider_calls_used=base.calls); save()
        journal['status']='finished'
    except BaseException:
        journal['status']='interrupted'
        raise
    finally:
        save()
    print(args.output)
