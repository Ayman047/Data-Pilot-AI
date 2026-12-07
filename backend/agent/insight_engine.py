"""Bounded descriptive observations from executed evidence, never causal inference."""
import math


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def generate_insights(results, limit=20):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Insight limit must be 1–100')
    output = []
    for i, envelope in enumerate(results):
        if envelope.get('status') != 'success':
            continue
        r = envelope['result']
        tool = envelope['tool']
        def emit(kind, message, fields):
            if len(output) < limit:
                output.append({'kind': kind, 'message': message, 'tool': tool,
                               'result_index': i, 'evidence': fields,
                               'scope': envelope.get('scope')})
        def observe(kind, message, *keys):
            emit(kind, message, {f'result.{k}': r[k] for k in keys})
        if tool == 'dataset_summary':
            for key, label in [('duplicates', 'Duplicate rows'), ('missingTotal', 'Missing cells')]:
                if r[key] > 0:
                    observe('quality', f'{label}: {r[key]}.', key)
            for j, col in enumerate(r['details']):
                for key, label in [('missing', 'missing values'), ('outliers', 'IQR outliers'), ('padded', 'padded values'), ('inconsistent', 'distinct-value reduction after normalization')]:
                    if col.get(key, 0) > 0:
                        emit('quality', f"{col['name']!r}: {col[key]} {label}.", {f'result.details.{j}.name': col['name'], f'result.details.{j}.{key}': col[key]})
        elif tool == 'missing_values' and r['total_missing'] > 0:
            observe('quality', f"Missing cells account for {r['missing_percentage']}% of analyzed cells.", 'total_missing', 'missing_percentage')
        elif tool == 'descriptive_statistics':
            mean, median = r['mean'], r['median']
            if r['count'] >= 3 and number(mean) and number(median) and mean != median:
                direction = 'above' if mean > median else 'below'
                observe('distribution', f"{r['column']!r}: mean {mean:.6g} is {direction} median {median:.6g}; this alone does not establish skew or its cause.", 'column', 'mean', 'median', 'count')
            if number(r['min']) and r['min'] == r['max']:
                observe('distribution', f"{r['column']!r}: all analyzed finite values are equal.", 'column', 'min', 'max', 'count')
        elif tool == 'detect_outliers' and r['outlier_count'] > 0:
            observe('anomaly', f"{r['column']!r}: {r['outlier_count']} values flagged by {r['method']}; flags do not prove errors.", 'column', 'outlier_count', 'method')
        elif tool == 'correlation_analysis' and number(r['correlation']) and r['observations'] >= 3:
            observe('association', f"Observed correlation {r['correlation']} across {r['observations']} pairs of {r['column_a']!r} and {r['column_b']!r}; not evidence of causation.", 'correlation', 'observations', 'column_a', 'column_b')
        elif tool == 'category_frequency' and r['results']:
            row = r['results'][0]
            emit('frequency', f"{r['column']!r}: {row['value']!r} is a most frequent returned category ({row['count']} occurrences).", {'result.column': r['column'], 'result.results.0': row})
        elif tool == 'grouped_aggregation':
            rows = [(j, row) for j, row in enumerate(r['rows']) if number(row['result'])]
            if len(rows) >= 2:
                j, high = max(rows, key=lambda pair: pair[1]['result'])
                k, low = min(rows, key=lambda pair: pair[1]['result'])
                if high['result'] != low['result']:
                    emit('group_difference', f"Among returned groups, {high['group_value']!r} has {high['result']:.6g} and {low['group_value']!r} has {low['result']:.6g} (highest and lowest returned {r['aggregation']}).", {f'result.rows.{j}': high, f'result.rows.{k}': low, 'result.aggregation': r['aggregation'], 'result.value_column': r['value_column'], 'result.group_column': r['group_column']})
        if tool == 'descriptive_statistics' and 'before_result' in envelope:
            before = envelope['before_result']['mean']
            after = r['mean']
            if number(before) and number(after) and before != after:
                emit('transformation_comparison', f"Mean of {r['column']!r} changed from {before:.6g} to {after:.6g} after the requested transformations.", {'before_result.mean': before, 'result.mean': after, 'result.column': r['column']})
    return output
