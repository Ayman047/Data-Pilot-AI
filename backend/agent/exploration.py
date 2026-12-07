"""Bounded schema-driven exploration. Execution is injected by the caller."""
from itertools import combinations, zip_longest
from .insight_engine import generate_insights
from .cross_insights import generate_cross_insights
from .insight_priority import prioritize_insights


def exploration_plan(profile, budget=24):
    if type(budget) is not int or not 1 <= budget <= 64:
        raise ValueError('Operation budget must be 1–64')
    rows = profile['rows']
    numeric, categories, groupable = [], [], []
    for col in profile['details']:
        if col.get('role') == 'identifier' or col.get('missing', 0) >= rows:
            continue
        if col['type'] == 'number':
            numeric.append(col['name'])
        elif col['type'] == 'text' and 1 <= col.get('unique', 0) <= 50:
            categories.append(col['name'])
            if col['unique'] <= (rows - col.get('missing', 0)) / 2:
                groupable.append(col['name'])
    def step(tool, **parameters):
        return {'tool': tool, 'parameters': parameters}
    streams = [
        (step('descriptive_statistics', column=c) for c in numeric),
        (step('detect_outliers', column=c) for c in numeric),
        (step('category_frequency', column=c, limit=10) for c in categories),
        (step('correlation_analysis', column_a=a, column_b=b) for a,b in combinations(numeric, 2)),
        (step('grouped_aggregation', group_column=g, value_column=c, aggregation='avg', limit=10) for g in groupable for c in numeric),
    ]
    plan = [step('dataset_summary')]
    if budget == 1:
        return plan
    for batch in zip_longest(*streams):
        for item in batch:
            if item is not None:
                plan.append(item)
                if len(plan) == budget:
                    return plan
    return plan


def explore(profile, execute, budget=24, insight_limit=20):
    """execute(tool, parameters) must use one immutable dataset snapshot."""
    if type(insight_limit) is not int or not 1 <= insight_limit <= 100:
        raise ValueError('Insight limit must be 1–100')
    plan = exploration_plan(profile, budget)
    results, errors = [], []
    for step in plan:
        try:
            result = execute(step['tool'], step['parameters'])
            if result.get('status') != 'success' or result.get('tool') != step['tool']:
                raise ValueError('Unexpected execution response')
            results.append(result)
        except Exception as exc:
            errors.append({'step': step, 'error_type': type(exc).__name__})
    # Generate per-result candidates so early quality findings cannot exhaust
    # the candidate budget for every subsequent operation.
    candidates = []
    for i, result in enumerate(results):
        for item in generate_insights([result], limit=100):
            item['result_index'] = i
            candidates.append(item)
    candidates.extend(generate_cross_insights(results, limit=100))
    return {'plan': plan, 'results': results, 'errors': errors,
            'insights': prioritize_insights(candidates, insight_limit),
            'status': 'partial' if errors and results else 'failed' if errors else 'success'}
