"""Connect computed evidence to insights without changing analytical answers."""
import json
from .insight_engine import generate_insights
from .cross_insights import generate_cross_insights
from .insight_priority import prioritize_insights
from .exploration import explore


def collect_insights(results, limit=20):
    candidates, errors = [], []
    for index, result in enumerate(results):
        try:
            for item in generate_insights([result], limit=100):
                item['result_index'] = index
                candidates.append(item)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            errors.append(f'Insight result {index}: {type(exc).__name__}')
    try:
        candidates.extend(generate_cross_insights(results, limit=100))
        insights = prioritize_insights(candidates, limit)
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        errors.append(f'Insight combination: {type(exc).__name__}')
        insights = []
    return {'insights': insights, 'insight_errors': errors}


def run_exploration(dataset_id, snapshot, profiler, execute, budget=24, insight_limit=20):
    df, metadata = snapshot
    if metadata['id'] != dataset_id:
        raise ValueError('Snapshot dataset mismatch')
    def run(tool, parameters):
        result = execute(dataset_id, tool, parameters, allow_sql=False, snapshot=snapshot)
        if result.get('dataset_id') != dataset_id:
            raise ValueError('Unexpected dataset identity')
        json.dumps(result, allow_nan=False)
        return result
    return {'dataset_id': dataset_id, **explore(profiler(df), run, budget, insight_limit)}
