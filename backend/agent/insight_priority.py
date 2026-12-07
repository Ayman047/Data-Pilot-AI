"""Stable heuristic ordering, not statistical significance or causal ranking."""
import json
import math

_PRIORITY = {'transformation_comparison': 0, 'distribution_and_outliers': 1,
             'quality': 2, 'anomaly': 3, 'group_difference': 4,
             'association': 5, 'distribution': 6, 'frequency': 7}


def prioritize_insights(insights, limit=20):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Insight limit must be 1–100')
    # Only suppress observations whose structured evidence is covered by a
    # combined finding in the same execution batch and population.
    covered = set()
    def signature(scope, tool, evidence):
        return json.dumps([scope, tool, evidence], sort_keys=True, ensure_ascii=False, allow_nan=False)
    for item in insights:
        if item.get('kind') == 'distribution_and_outliers':
            for source in item.get('sources', []):
                covered.add(signature(item.get('scope'), source.get('tool'), source.get('evidence')))
    # Summary-level outlier counts have different evidence paths from tool results.
    counts = set()
    for item in insights:
        if item.get('kind') == 'distribution_and_outliers':
            for source in item.get('sources', []):
                e = source.get('evidence', {})
                if source.get('tool') == 'detect_outliers' and e.get('result.method') == 'IQR':
                    counts.add(json.dumps([item.get('scope'), e.get('result.column'), e.get('result.outlier_count')], sort_keys=True))
    def rank(item):
        if item.get('kind') == 'association':
            v = item.get('evidence', {}).get('result.correlation')
            if type(v) in (int, float) and math.isfinite(v):
                return (1.5 if abs(v) >= .6 else 8 if abs(v) < .2 else 5, -abs(v))
        return (_PRIORITY.get(item['kind'], 99), 0)
    seen, output = set(), []
    for item in sorted(insights, key=rank):
        if item.get('kind') in ('distribution', 'anomaly') and signature(item.get('scope'), item.get('tool'), item.get('evidence')) in covered:
            continue
        e = item.get('evidence', {})
        if item.get('kind') == 'quality' and item.get('tool') == 'dataset_summary':
            for path, value in e.items():
                if path.endswith('.outliers') and json.dumps([item.get('scope'), e.get(path.rsplit('.', 1)[0] + '.name'), value], sort_keys=True) in counts:
                    break
            else:
                path = None
            if path is not None:
                continue
        if item.get('kind') == 'group_difference':
            item = {**item, 'message': f"{e.get('result.aggregation', '')} of {e.get('result.value_column', '')!r} by {e.get('result.group_column', '')!r}: " + item['message']}
        # Preserve scope and evidence identity: similar wording is not proof
        # that two findings concern the same population.
        key = json.dumps(item, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if key in seen:
            continue
        seen.add(key)
        output.append(item)
        if len(output) == limit:
            break
    return output
