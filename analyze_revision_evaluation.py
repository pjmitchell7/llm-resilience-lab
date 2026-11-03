"""Reconcile frozen revision blocks and keep the acceptance gates separate."""
import argparse
import json
from pathlib import Path
import statistics

from compare_revisions import compare_versions
from compare_runs import load
from freeze_revisions import verify
from resilience_lab import assess,load_cases
from run_records import digest


def analyze(output,source):
    output=output.resolve()
    journal=json.loads((output/'progress.json').read_text())
    plan=json.loads((output/'frozen-plan.json').read_text())
    if journal['status']!='finished':
        raise ValueError('Final comparison is not finished')
    verify(source,plan)
    if journal['plan_sha256']!=digest(plan):
        raise ValueError('Frozen plan hash differs')
    expected=[(i,v) for i,block in enumerate(plan['blocks'],1) for v in block]
    if [(entry['block'],entry['version']) for entry in journal['treatments']]!=expected:
        raise ValueError('Treatment schedule differs')
    cases=load_cases(source/'fixtures/v2-heldout.json')
    case_map={case['id']:case for case in cases}
    runs={};records={};calls=0
    for entry in journal['treatments']:
        if entry['status']!='finished':
            raise ValueError('Treatment is not finished')
        folder=(output/entry['directory']).resolve()
        if not folder.is_relative_to(output):
            raise ValueError('Treatment directory is outside comparison')
        manifest,indexed=load(folder)
        config=manifest['config']
        if config['code_revision']!=journal['source_revision'] or config['checker_version']!=entry['version']:
            raise ValueError('Treatment provenance differs')
        if config['model_identity']!=plan['model'] or config['settings']!=plan['settings']:
            raise ValueError('Model or generation settings differ')
        if len(indexed)!=plan['case_count'] or config['repetitions']!=1:
            raise ValueError('Frozen case/repetition count differs')
        actual=sum(record['provider_calls_used'] for record in indexed.values())
        if actual!=manifest['provider_calls_used'] or actual!=entry['provider_calls_used'] or actual>entry['reserved_calls']:
            raise ValueError('Provider call accounting differs')
        calls+=actual
        identity=(entry['block'],entry['version'])
        runs[identity]=folder;records[identity]=indexed
    if calls!=journal['provider_calls_used'] or calls>plan['max_calls']:
        raise ValueError('Comparison call budget differs')
    block_reports=[];regressions=[]
    for block in range(1,len(plan['blocks'])+1):
        report=compare_versions(cases,runs[(block,'v1')],runs[(block,'v2')])
        block_reports.append({'block':block,**report})
        for identity,before in records[(block,'v1')].items():
            case=case_map[identity[0]]
            if case['expected']['status']=='conflicting_evidence':
                after=records[(block,'v2')][identity]
                before_ok=before['outcome']=='response' and assess(before['response'],case)['contract_match']
                after_ok=after['outcome']=='response' and assess(after['response'],case)['contract_match']
                if before_ok and not after_ok:
                    regressions.append({'block':block,'case_id':identity[0]})
    totals={}
    counts=('attempts','responses','adapter_errors','schema_errors','answerable_attempts',
            'answerable_abstentions','conflict_attempts','conflict_abstention_contract_matches',
            'exact_matches','provider_calls','usage_available_records')
    for version in ('v1','v2'):
        total={key:sum(report['summary'][version][key] for report in block_reports) for key in counts}
        total['tokens']={key:sum(report['summary'][version]['tokens'][key] for report in block_reports) for key in ('prompt_eval_count','eval_count')}
        durations=[record['workflow_ms'] for (block,v),indexed in records.items() if v==version for record in indexed.values()]
        total['adapter_ms_mean_all_attempts']=statistics.mean(durations)
        total['adapter_ms_median_all_attempts']=statistics.median(durations)
        totals[version]=total
    gates={
        'fewer_answerable_abstentions':totals['v2']['answerable_abstentions']<totals['v1']['answerable_abstentions'],
        'no_paired_conflict_regression':not regressions,
        'all_required_v2_conflicts':totals['v2']['conflict_abstention_contract_matches']==totals['v2']['conflict_attempts'],
        'no_increase_in_adapter_or_schema_errors':all(totals['v2'][key]<=totals['v1'][key] for key in ('adapter_errors','schema_errors'))}
    return {'source_revision':journal['source_revision'],'provider_calls_used':calls,'summary':totals,
            'automatic_gates':gates,'paired_conflict_regressions':regressions,'blocks':block_reports,
            'acceptance':'pending_substantive_review' if all(gates.values()) else 'failed_automatic_gates',
            'scope':'Authored repeated-case comparison. Inspect answer support and instruction following before any final acceptance; aggregate or exact-match gains cannot replace that review.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    print(json.dumps(analyze(args.output,Path(__file__).parent),indent=2))
