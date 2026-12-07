"""Cross-operation observations within one immutable dataset execution batch.

Caller must supply results from the same dataset snapshot; dataset IDs alone
cannot establish snapshot identity. Scoped results require identical scope.
"""
import json
from .insight_engine import number


def generate_cross_insights(results, limit=20):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Insight limit must be 1–100')
    output, seen = [], set()
    eligible = [(i, e) for i, e in enumerate(results)
                if e.get('status') == 'success' and e.get('dataset_id')
                and isinstance(e.get('result'), dict)]
    for i, a in eligible:
        for j, b in eligible:
            if i == j or a['dataset_id'] != b['dataset_id'] or a.get('scope') != b.get('scope'):
                continue
            x, y = a['result'], b['result']
            if a['tool'] != 'descriptive_statistics':
                continue
            col = x.get('column')
            if not isinstance(col, str) or col != y.get('column'):
                continue
            if b['tool'] == 'detect_outliers':
                mean, median, count, flagged = (x.get('mean'), x.get('median'), x.get('count'), y.get('outlier_count'))
                if not (number(mean) and number(median) and mean != median and type(count) is int and type(flagged) is int and count >= 3 and 0 < flagged <= count):
                    continue
                kind = 'distribution_and_outliers'
                message = f'{col!r}: mean {mean:.6g} differs from median {median:.6g}, and {flagged} of {count} finite values were flagged as outliers. These observations do not establish that outliers caused the difference.'
                keys_a, keys_b = ('column','mean','median','count'), ('column','outlier_count','method')
                if not isinstance(y.get('method'), str):
                    continue
            else:
                continue
            key = (kind, a['dataset_id'], col, json.dumps(a.get('scope'), sort_keys=True))
            if key in seen:
                continue
            seen.add(key)
            output.append({'kind': kind, 'message': message, 'dataset_id': a['dataset_id'], 'scope': a.get('scope'), 'sources': [
                {'result_index': i, 'tool': a['tool'], 'evidence': {f'result.{k}': x[k] for k in keys_a}},
                {'result_index': j, 'tool': b['tool'], 'evidence': {f'result.{k}': y[k] for k in keys_b}}]})
            if len(output) == limit:
                return output
    return output
