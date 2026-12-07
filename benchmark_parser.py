"""Offline parser regression benchmark; never invokes an LLM."""
import ast
import json
from pathlib import Path
from backend.agent.schemas import QueryPlan
from backend.agent.intent_schema import IntentRequest
from backend.agent.compiler import compile_plan
from backend.agent.intent_parser import parse_question

ROOT = Path(__file__).resolve().parent


def sig(plan):
    if isinstance(plan, dict):
        plan = QueryPlan.model_validate(plan)
    steps = []
    for step in plan.steps:
        d = step.model_dump()
        if d['tool'] == 'correlation_analysis':
            a = d['arguments']
            a['column_a'], a['column_b'] = sorted([a['column_a'], a['column_b']])
        steps.append(json.dumps(d, sort_keys=True, ensure_ascii=False))
    return plan.status, sorted(steps)


def dev_cases(path):
    tree = ast.parse(Path(path).read_text(encoding='utf-8-sig'))
    # Load only the local benchmark's case factory, not its model imports or main.
    factory = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'cases')
    namespace = {'QueryPlan': QueryPlan}
    exec(compile(ast.Module(body=[factory], type_ignores=[]), str(path), 'exec'), namespace)
    return list(namespace['cases']()), sig


def heldout():
    # New regression examples, not a recovered historical held-out suite.
    for domain, m, n, g in [('logistics','parcel_weight','travel_time','hub'), ('healthcare','wait_minutes','visit_cost','department'), ('manufacturing','output_units','defect_rate','line')]:
        ctx = {'schema': [{'name': m, 'type': 'number'}, {'name': n, 'type': 'number'}, {'name': g, 'type': 'text'}, {'name': 'record_id', 'type': 'text', 'role': 'identifier'}]}
        def case(category, q, tool=None, args=None, status='ready'):
            return domain, category, ctx, q, QueryPlan.model_validate({'status':status,'steps':[{'tool':tool,'arguments':args}] if tool else [],'message':'' if tool else 'Expected non-ready response'})
        for op, phrase in [('>','above'),('>=','at least'),('<','below'),('<=','at most'),('=','exactly'),('!=','different from')]:
            for v in [-8, 0, 12.75]:
                yield case('comparison',f'List rows with {m} {phrase} {v}', 'filter_records', {'column':m,'operator':op,'value':v})
        yield case('statistics',f'Describe {n}', 'descriptive_statistics', {'column':n})
        yield case('ranking',f'Bottom 4 records by {m}', 'bottom_records', {'column':m,'limit':4})
        yield case('grouping',f'Median {m} by {g}', 'grouped_aggregation', {'group_column':g,'value_column':m,'aggregation':'median'})
        yield case('correlation',f'Correlation between {m} and {n}', 'correlation_analysis', {'column_a':m,'column_b':n})
        yield case('ambiguity','Calculate average',status='clarification')
        yield case('unsupported','Average record_id',status='unsupported')
        yield case('unsupported',f'{m} > 4 and {n} < 8',status='unsupported')
        yield case('unsupported','Delete all records',status='unsupported')


def run(cases, signature=sig, verbose=True):
    results = []
    for domain, category, context, question, expected in cases:
        actual = None
        error = None
        try:
            raw = parse_question(question, context)
            request = IntentRequest.model_validate({k:raw[k] for k in ('status','intents','message')})
            actual = compile_plan(request, context)
            ok = signature(actual) == signature(expected)
        except Exception as exc:
            ok = False
            error = f'{type(exc).__name__}: {exc}'
        results.append((ok, category, question, expected, actual, error))
        if verbose and not ok:
            print(domain, category, question, error or f'Expected {signature(expected)}, got {signature(actual)}')
    if verbose:
        print(f'{sum(r[0] for r in results)}/{len(results)} passed')
    return results


if __name__ == '__main__':
    cases, signature = dev_cases(ROOT / 'benchmark_planner.py')
    results = run(cases, signature) + run(heldout())
    raise SystemExit(0 if all(r[0] for r in results) else 1)
