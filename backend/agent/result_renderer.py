"""Render executed evidence without model-generated factual claims."""
import json
import re
import math


def display(value):
    if value is None:
        return 'null'
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def records(rows, limit=10):
    lines = ['; '.join(f'{display(k)}: {display(v)}' for k, v in row.items()) for row in rows[:limit]]
    if len(rows) > limit:
        lines.append(f'Showing {limit} of {len(rows)} returned entries. Full results are attached.')
    return '\n'.join(lines) or 'No entries returned.'


def render_result(envelope):
    tool, r = envelope['tool'], envelope['result']
    if tool == 'dataset_summary':
        return (f"Your dataset contains {r['rows']:,} rows and {r['columns']:,} columns.\n\n"
                f"Data quality: {r['duplicates']:,} duplicate rows and {r['missingTotal']:,} missing cells. "
                f"{sum(d.get('outliers', 0) for d in r['details']):,} cells are flagged as potential outliers.\n"
                + 'Column types: ' + ', '.join(f"{kind}: {sum(d.get('type') == kind for d in r['details'])}" for kind in sorted({d['type'] for d in r['details']})) + '.')
    if tool == 'missing_values':
        return f"Missing cells: {r['total_missing']} ({r['missing_percentage']}% of cells), across {r['affected_columns']} columns.\n" + '\n'.join(f"• {c['column']}: {c['missing']:,} missing ({c['percentage']}%)" for c in r['columns'])
    if tool == 'descriptive_statistics':
        return f"Statistics for {display(r['column'])}:\n" + '\n'.join(f'{k}: {display(v)}' for k,v in r.items() if k != 'column')
    if tool == 'detect_outliers':
        return (f"{display(r['column'])}: {r['outlier_count']} outliers ({r['outlier_percentage']}%) using {r['method']}. "
                f"Bounds: {r['lower_bound']} to {r['upper_bound']}.\nValues: {display(r['outlier_values'][:10])}. "
                + ('Values are a preview.' if r['truncated'] or len(r['outlier_values']) > 10 else ''))
    if tool == 'correlation_analysis':
        return (f"Correlation between {display(r['column_a'])} and {display(r['column_b'])}: {display(r['correlation'])}. "
                f"{r['interpretation']}; {r['observations']} paired observations. Correlation does not establish causation.")
    if tool == 'category_frequency':
        return f"Frequency for {display(r['column'])}: {r['unique_values']} distinct nonmissing values; {r['missing']} missing.\n" + records(r['results'])
    if tool == 'grouped_aggregation':
        heading = f"{r['aggregation']} of {display(r['value_column'])} grouped by {display(r['group_column'])}"
    elif tool == 'select_records':
        heading = 'Matching records'
    elif tool == 'filter_records':
        heading = f"Filter: {display(r['filter_column'])} {r['operator']} {display(r['filter_value'])}"
    elif tool in ('top_records', 'bottom_records'):
        heading = f"Records sorted by {display(r['sort_column'])}, {r['order']}"
    elif tool == 'distinct_values':
        heading = f"Distinct values of {display(r['column'])}; total distinct nonmissing values: {r['unique_count']}"
    else:
        raise ValueError('Unsupported renderer tool')
    return f"{heading}. Returned {r['row_count']} rows (subject to query limit).\n" + records(r['rows'])


def render_results(results):
    if not results:
        raise ValueError('No executed results')
    return '\n\n'.join(render_scoped(result) for result in results)


def render_scoped(envelope):
    scope = envelope.get('scope')
    if not scope:
        return render_result(envelope)
    prefix = f"Analyzed {scope['analyzed_rows']} of {scope['original_rows']} original rows."
    for step in scope.get('transformations', []):
        operation = step['step']
        kind = operation.get('kind')
        label = {'exclude_outliers': 'Exclude outliers', 'drop_missing': 'Remove missing values', 'drop_duplicates': 'Remove duplicate rows'}.get(kind, str(kind).replace('_', ' ').capitalize())
        if 'column' in operation:
            label += f" in {display(operation['column'])}"
        if 'columns' in operation:
            label += f" in {display(operation['columns'])}"
        prefix += f"\n{label}: removed {step['removed_rows']} rows."
    if 'before_result' in envelope:
        before = {**envelope, 'result': envelope['before_result']}
        return prefix + '\nBefore transformations:\n' + render_result(before) + '\nAfter transformations:\n' + render_result(envelope)
    return prefix + '\n' + render_result(envelope)


def render_question(results, question):
    if len(results) == 1 and results[0].get('tool') == 'dataset_summary':
        entry = results[0]
        q = question.casefold()
        if not entry.get('scope') and re.search(r'\bduplicates?\b', q) and not re.search(r'\b(?:summary|summarize|overview|missing|outliers?|columns?|describe|quality|unique|and|or)\b', q):
            r = entry['result']
            n, total = r['duplicates'], r['rows']
            return f"There are {n:,} duplicate rows ({100*n/total if total else 0:.2f}% of all rows). Removing exact duplicates would leave {total-n:,} rows. No data has been changed."
    # Only specialize unambiguous single-statistic requests. Preserve full evidence.
    if len(results) != 1 or results[0].get('tool') != 'descriptive_statistics':
        return render_results(results)
    entry = results[0]
    r = entry['result']
    q = question.casefold()
    q = re.sub(re.escape(r['column'].casefold()), ' ', q)
    patterns = {'mean': r'\b(?:average|mean|arithmetic mean)\b', 'median': r'\bmedian\b', 'sum': r'\b(?:sum|total)\b', 'min': r'\b(?:minimum|min)\b', 'max': r'\b(?:maximum|max)\b', 'std': r'\b(?:standard deviation|std)\b'}
    keys = [k for k, pattern in patterns.items() if re.search(pattern, q)]
    if len(keys) != 1 or re.search(r'\b(?:statistics|summary|describe|compare|before|range|quartiles|count)\b', q) or 'before_result' in entry:
        return render_results(results)
    k = keys[0]
    v = r.get(k)
    if type(v) not in (int, float) or not math.isfinite(v):
        return render_results(results)
    label = {'mean':'Average','median':'Median','sum':'Total','min':'Minimum','max':'Maximum','std':'Standard deviation'}[k]
    formatted = f'{v:,.2f}' if abs(v) >= .01 or v == 0 else f'{v:.6g}'
    text = f"{label} of {display(r['column'])}: {formatted}. Based on {r['count']:,} finite values."
    if entry.get('scope'):
        scope = entry['scope']
        text += f" Analyzed {scope['analyzed_rows']:,} of {scope['original_rows']:,} original rows."
        for step in scope.get('transformations', []):
            text += f" {step['step']['kind'].replace('_', ' ').capitalize()}: removed {step['removed_rows']} row(s)."
    return text
