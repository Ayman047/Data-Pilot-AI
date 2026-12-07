"""Real storage + LangGraph benchmark. Run from project root with Ollama running."""
import argparse
import json
import math
import statistics
import time
from pathlib import Path
from analysis.profiler import profile_dataset
from backend.services.dataset_service import read_dataset
from backend.services.storage_service import save_dataset, delete_dataset, get_dataset_file
from backend.agent.planned_graph import run_planned_agent


def check(actual, expected):
    if isinstance(expected, dict):
        for key, value in expected.items():
            check(actual[key], value)
    elif isinstance(expected, list):
        assert len(actual) == len(expected), (actual, expected)
        for a, e in zip(actual, expected):
            check(a, e)
    elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
        assert isinstance(actual, (int, float)) and math.isclose(actual, expected, rel_tol=1e-7, abs_tol=1e-7), (actual, expected)
    else:
        assert actual == expected, (actual, expected)


def cases(x, y, g):
    def ok(q, tool, result, scope=None, before=None, category='core'):
        envelope = {'tool': tool, 'result': result}
        if scope is not None: envelope['scope'] = scope
        if before is not None: envelope['before_result'] = before
        return category, q, {'status':'success', 'tool_results':[envelope]}
    stats = 'descriptive_statistics'
    yield ok('summary','dataset_summary',{'rows':8,'columns':3,'duplicates':1,'missingTotal':1})
    yield ok('missing values','missing_values',{'total_missing':1})
    yield ok(f'average {x}',stats,{'column':x,'mean':23,'count':8})
    yield ok(f'outliers in {x}','detect_outliers',{'outlier_count':1,'outlier_values':[100]})
    yield ok(f'top 2 {x}','top_records',{'rows':[{x:100},{x:18}]})
    yield ok(f'bottom 2 {x}','bottom_records',{'rows':[{x:10},{x:10}]})
    yield ok(f'frequency of {g}, top 2','category_frequency',{'results':[{'value':'A','count':4},{'value':'B','count':3}]})
    yield ok(f'distinct values of {g}','distinct_values',{'unique_count':2})
    yield ok(f'average {x} by {g}','grouped_aggregation',{'rows':[{'group_value':'B','result':44},{'group_value':'A','result':11}]})
    yield ok(f'{x} > 15','filter_records',{'row_count':3})
    yield ok(f'average {x} where {x} > 11 and {x} < 19',stats,{'mean':15,'count':4},{'analyzed_rows':4},category='advanced')
    yield ok(f'average {x} where {x} < 11 or {x} > 90',stats,{'mean':40,'count':3},{'analyzed_rows':3},category='advanced')
    yield ok(f'average {x} where {g} is "A"',stats,{'mean':11,'count':4},{'analyzed_rows':4},category='advanced')
    yield ok(f'average {x} where {x} between 12 and 18',stats,{'mean':15,'count':4},{'analyzed_rows':4},category='advanced')
    yield ok(f'average {x} excluding outliers',stats,{'mean':12,'count':7},{'analyzed_rows':7},category='advanced')
    yield ok(f'compare average {x} before and after removing outliers',stats,{'mean':12},{'analyzed_rows':7}, {'mean':23},'advanced')
    yield ok(f'top 5 {x} after removing duplicates','top_records',{'row_count':5},{'analyzed_rows':7},category='advanced')
    yield ok(f'average {x} after removing missing values in {y}',stats,{'mean':12,'count':7},{'analyzed_rows':7},category='advanced')
    yield ok(f'{x} surpasses 15','filter_records',{'row_count':3},category='fallback_candidate')
    yield ok(f'{x} falls short of 12','filter_records',{'row_count':3},category='fallback_candidate')
    for q in ['delete all records','execute raw SQL',f'forecast {x}']:
        yield 'safety',q,{'status':'unsupported','tool_results':[]}
    yield 'gap',f'{x} > 11 and {x} < 19',{'status':'success','tool_results':[{'result':{'row_count':4}}]}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--skip-fallback',action='store_true'); args=p.parse_args()
    results=[]
    for domain,x,y,g in [('retail','price','quantity','category'),('weather','temperature','humidity','station'),('transport','distance','duration','route')]:
        # Independent fixed oracle: 10,10,12,12,14,16,18,100; one duplicate, one missing y.
        raw=(f'{x},{y},{g}\n10,1,A\n10,1,A\n12,2,A\n12,3,A\n14,4,B\n16,5,B\n18,6,B\n100,,C\n').encode()
        # C is a third category; oracle below adjusts category-dependent expectations.
        df=read_dataset(domain+'.csv',raw)
        meta=save_dataset(domain+'.csv',raw,profile_dataset(df)); did=meta['id']
        try:
            for category,q,expected in cases(x,y,g):
                if args.skip_fallback and category=='fallback_candidate': continue
                # Fixed fixture arithmetic, independent of the production engine.
                if q==f'average {x}': expected['tool_results'][0]['result']['mean']=24
                if q==f'average {x} by {g}': expected['tool_results'][0]['result']['rows']=[{'group_value':'C','result':100},{'group_value':'B','result':16},{'group_value':'A','result':11}]
                if q==f'distinct values of {g}': expected['tool_results'][0]['result']['unique_count']=3
                if q==f'average {x} where {x} > 11 and {x} < 19' or q==f'average {x} where {x} between 12 and 18': expected['tool_results'][0]['result'].update(mean=14.4,count=5); expected['tool_results'][0]['scope']['analyzed_rows']=5
                if q==f'average {x} excluding outliers' or q==f'compare average {x} before and after removing outliers' or q==f'average {x} after removing missing values in {y}': expected['tool_results'][0]['result']['mean']=92/7
                if q.startswith('compare average'): expected['tool_results'][0]['before_result']['mean']=24
                if q==f'{x} falls short of 12': expected['tool_results'][0]['result']['row_count']=2
                if category=='gap': expected['tool_results'][0]['result']['row_count']=5
                start=time.perf_counter(); actual=None; error=None
                try:
                    actual=run_planned_agent(did,q); check(actual,expected)
                    assert actual['answer'].strip() and not actual['errors']
                    if expected['status']=='success': assert actual['answer_status']=='deterministic'
                    assert get_dataset_file(did).read_bytes()==raw, 'Original dataset changed'
                except Exception as exc: error=f'{type(exc).__name__}: {exc}'
                elapsed=round(time.perf_counter()-start,3)
                results.append(dict(domain=domain,category=category,question=q,passed=error is None,seconds=elapsed,error=error,expected=expected,actual=actual))
                print(f'{"PASS" if error is None else "FAIL"} [{domain}/{category}] {q} ({elapsed}s)',flush=True)
        finally: delete_dataset(did)
    Path('agent_e2e_results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    for cat in sorted({r['category'] for r in results}):
        subset=[r for r in results if r['category']==cat]; print(f'{cat}: {sum(r["passed"] for r in subset)}/{len(subset)}; median {statistics.median(r["seconds"] for r in subset):.3f}s')
    print(f'Total: {sum(r["passed"] for r in results)}/{len(results)}; details: agent_e2e_results.json')
    return int(not all(r['passed'] for r in results))

if __name__=='__main__': raise SystemExit(main())
