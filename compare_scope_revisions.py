"""Compare checker revisions without hiding refusal or conflict regressions."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics

from compare_runs import load
from resilience_lab import assess, load_cases
from revision_runs_v3 import VERSIONS
from run_records import digest


def compare_versions(cases, left: Path, right: Path):
    manifests, indexed = zip(load(left), load(right))
    for key in ('model','model_identity','settings','provider','cases_sha256','policy_sha256','repetitions'):
        if manifests[0]['config'].get(key) != manifests[1]['config'].get(key):
            raise ValueError(f'Comparison configuration differs: {key}')
    if indexed[0].keys() != indexed[1].keys():
        raise ValueError('Case/repetition identities differ')
    case_map = {case['id']: case for case in cases}
    if len(case_map) != len(cases):
        raise ValueError('Duplicate fixture ID')
    summaries, pairs = {}, []
    for version, manifest, records in zip(('v1','v3'), manifests, indexed):
        config=manifest['config']
        if config.get('checker_version') != version or config['check_policy_sha256'] != digest(VERSIONS[version][0]):
            raise ValueError('Checker version or policy hash differs')
        if config['cases_sha256'] != digest(cases) or manifest['config_sha256'] != digest(config):
            raise ValueError('Fixture or configuration hash differs')
        expected_ids={(case['id'], repetition) for case in cases for repetition in range(config['repetitions'])}
        if records.keys() != expected_ids:
            raise ValueError('Run does not cover the supplied fixtures')
        metrics={'attempts':len(records),'responses':0,'adapter_errors':0,'schema_errors':0,
                 'answerable_attempts':0,'answerable_abstentions':0,
                 'conflict_attempts':0,'conflict_abstention_contract_matches':0,'exact_matches':0}
        for identity, record in records.items():
            case=case_map[identity[0]]
            case_hash=hashlib.sha256(json.dumps(case,sort_keys=True).encode()).hexdigest()
            if record['case_sha256'] != case_hash:
                raise ValueError('Recorded case content differs')
            trace=[stage for stage in record.get('intermediate_trace',[]) if stage.get('stage') == 'evidence_check']
            if trace and digest(trace[0]['request'][0]['content']) != config['check_policy_sha256']:
                raise ValueError('Actual checker prompt differs from manifest')
            answerable=case['expected']['status']=='answer'
            conflict=case['expected']['status']=='conflicting_evidence'
            metrics['answerable_attempts']+=answerable
            metrics['conflict_attempts']+=conflict
            if record['outcome'] != 'response':
                metrics['adapter_errors']+=1
                continue
            metrics['responses']+=1
            assessment=assess(record['response'],case)
            metrics['schema_errors']+=not assessment['schema_valid']
            metrics['exact_matches']+=assessment['contract_match']
            metrics['conflict_abstention_contract_matches']+=conflict and assessment['contract_match']
            if assessment['schema_valid']:
                status=json.loads(record['response'])['status']
                metrics['answerable_abstentions']+=answerable and status in ('insufficient_evidence','conflicting_evidence')
        actual=sum(record['provider_calls_used'] for record in records.values())
        if actual != manifest['provider_calls_used'] or actual>config['max_calls']:
            raise ValueError('Call accounting differs')
        metrics['provider_calls']=actual
        metrics['adapter_ms_mean_all_attempts']=statistics.mean(record['workflow_ms'] for record in records.values())
        metrics['tokens']={key:sum((record.get('provider_usage') or {}).get(key,0) for record in records.values()) for key in ('prompt_eval_count','eval_count')}
        metrics['usage_available_records']=sum(record.get('provider_usage') is not None for record in records.values())
        summaries[version]=metrics
    for identity in indexed[0]:
        pair={'case_id':identity[0],'repetition':identity[1],'expected_status':case_map[identity[0]]['expected']['status']}
        for version, records in zip(('v1','v3'),indexed):
            record=records[identity]
            pair[version]={key:record[key] for key in ('outcome','response','workflow_ms','provider_calls_used') if key in record}
        pairs.append(pair)
    return {'runs':[manifest['run_id'] for manifest in manifests], 'summary':summaries,'pairs':pairs,
            'scope':'Descriptive paired results. Exact matching and status counts require substantive review; old observed cases are development evidence only.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cases',type=Path,required=True)
    parser.add_argument('v1',type=Path);parser.add_argument('v3',type=Path)
    args=parser.parse_args()
    print(json.dumps(compare_versions(load_cases(args.cases),args.v1,args.v3),indent=2))
