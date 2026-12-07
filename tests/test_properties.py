"""Property-based regression tests for DataPilot's analytical engines."""
import math
import operator
import statistics
from collections import Counter

import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st

from analysis.profiler import profile_dataset
from analysis.pandas_tools import (
    descriptive_statistics, missing_values, detect_outliers,
    correlation_analysis, category_frequency,
)
from analysis.sql_tools import (
    filter_records, top_records, bottom_records,
    grouped_aggregation, distinct_values,
)

number = st.integers(-1000000, 1000000)
nullable = st.one_of(number, st.none())
nonfinite = st.one_of(nullable, st.sampled_from([float('inf'), -float('inf')]))
category = st.one_of(st.none(), st.sampled_from(['A', 'a', ' A ', '', '東京', 'München', 'B']))


def frame(values):
    return pd.DataFrame({'value': pd.Series(values, dtype='float64')})


def finite(values):
    return [v for v in values if v is not None and math.isfinite(v)]


def quantile(values, p):
    ordered = sorted(values)
    index = (len(ordered) - 1) * p
    low, high = math.floor(index), math.ceil(index)
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


@settings(max_examples=200, deadline=None)
@given(st.lists(nonfinite, max_size=100))
def test_statistics_property(values):
    df = frame(values)
    valid = finite(values)
    if not valid:
        with pytest.raises(ValueError):
            descriptive_statistics(df, 'value')
        return
    r = descriptive_statistics(df, 'value')
    assert r['count'] == len(valid)
    assert r['missing'] == values.count(None)
    for key, expected in {
        'mean': statistics.mean(valid), 'median': statistics.median(valid),
        'std': statistics.pstdev(valid), 'sum': sum(valid),
        'min': min(valid), 'max': max(valid),
        'q1': quantile(valid, .25), 'q3': quantile(valid, .75),
    }.items():
        assert r[key] == pytest.approx(expected, abs=1e-8)


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(nullable, category), max_size=100))
def test_missing_property(rows):
    df = pd.DataFrame(rows, columns=['value', 'category'])
    counts = [sum(row[i] is None for row in rows) for i in range(2)]
    r = missing_values(df)
    assert r['total_missing'] == sum(counts)
    assert r['affected_columns'] == sum(c > 0 for c in counts)
    assert r['missing_percentage'] == (round(sum(counts)/(2*len(rows))*100, 2) if rows else 0)
    assert {x['column']: x['missing'] for x in r['columns']} == {k:c for k,c in zip(df.columns, counts) if c}


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(nullable, category), max_size=100))
def test_profile_property(rows):
    df = pd.DataFrame(rows, columns=['value', 'category'])
    original = df.copy(deep=True)
    r = profile_dataset(df)
    assert r['rows'] == len(rows)
    assert r['columns'] == 2
    assert r['duplicates'] == len(rows) - len(set(rows))
    assert r['missingTotal'] == sum(v is None for row in rows for v in row)
    for i, detail in enumerate(r['details']):
        assert detail['unique'] == len({row[i] for row in rows if row[i] is not None})
    pd.testing.assert_frame_equal(df, original)


@settings(max_examples=150, deadline=None)
@given(st.lists(nonfinite, max_size=150))
def test_outlier_property(values):
    valid = finite(values)
    df = frame(values)
    if not valid:
        with pytest.raises(ValueError):
            detect_outliers(df, 'value')
        return
    q1, q3 = quantile(valid, .25), quantile(valid, .75)
    low, high = q1-1.5*(q3-q1), q3+1.5*(q3-q1)
    expected = [v for v in valid if v < low or v > high]
    r = detect_outliers(df, 'value')
    assert r['lower_bound'] == pytest.approx(low)
    assert r['upper_bound'] == pytest.approx(high)
    assert r['outlier_count'] == len(expected)
    assert r['outlier_values'] == expected[:100]
    assert r['truncated'] == (len(expected)>100)
    assert r['outlier_percentage'] == round(len(expected)/len(valid)*100, 2)


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(nonfinite, nonfinite), max_size=80))
def test_correlation_property(rows):
    df = pd.DataFrame(rows, columns=['x','y'], dtype='float64')
    pairs = [(a,b) for a,b in rows if a is not None and b is not None and math.isfinite(a) and math.isfinite(b)]
    if len(pairs)<2:
        with pytest.raises(ValueError):
            correlation_analysis(df,'x','y')
        return
    x,y = zip(*pairs)
    r = correlation_analysis(df,'x','y')
    assert r['observations'] == len(pairs)
    if len(set(x))==1 or len(set(y))==1:
        assert r['correlation'] is None
    else:
        assert r['correlation'] == pytest.approx(statistics.correlation(x,y), abs=0.000051)


@settings(max_examples=150, deadline=None)
@given(st.lists(category, max_size=100), st.integers(1,100))
def test_frequency_property(values, limit):
    df = pd.DataFrame({'category': values})
    counts = Counter(v for v in values if v is not None)
    r = category_frequency(df,'category',limit)
    assert r['unique_values'] == len(counts)
    assert r['missing'] == values.count(None)
    assert len(r['results']) == min(limit,len(counts))
    assert [x['count'] for x in r['results']] == sorted(counts.values(),reverse=True)[:limit]
    assert len({x['value'] for x in r['results']}) == len(r['results'])
    for row in r['results']:
        assert row['count'] == counts[row['value']]
        assert row['percentage'] == round(row['count']/sum(counts.values())*100,2)


OPS = {'=':operator.eq,'!=':operator.ne,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}

@settings(max_examples=200, deadline=None)
@given(st.lists(nullable,max_size=80), st.sampled_from(list(OPS)), number)
def test_filter_property(values, symbol, threshold):
    df = frame(values)
    expected = sorted(v for v in values if v is not None and OPS[symbol](v,threshold))
    r = filter_records(df,'value',symbol,threshold,limit=100)
    assert sorted(row['value'] for row in r['rows']) == expected
    assert r['row_count'] == len(expected)


@settings(max_examples=150, deadline=None)
@given(st.lists(nonfinite,max_size=80), st.integers(1,100))
def test_ranking_property(values, limit):
    df = frame(values)
    original = df.copy(deep=True)
    for fn, reverse in [(top_records,True),(bottom_records,False)]:
        expected = sorted(finite(values),reverse=reverse)[:limit]
        r = fn(df,'value',limit)
        assert [row['value'] for row in r['rows']] == expected
        assert r['row_count'] == len(expected)
    pd.testing.assert_frame_equal(df,original)


@settings(max_examples=200, deadline=None)
@given(st.lists(st.tuples(category,nonfinite),max_size=80), st.sampled_from(['sum','avg','min','max','median','count']))
def test_grouped_property(rows, aggregation):
    df = pd.DataFrame({'category':pd.Series([a for a,b in rows],dtype='object'), 'value':pd.Series([b for a,b in rows],dtype='float64')})
    groups = {a for a,b in rows if a is not None}
    expected = {}
    functions = {'sum':sum,'avg':statistics.mean,'min':min,'max':max,'median':statistics.median}
    for group in groups:
        raw = [b for a,b in rows if a==group]
        valid = finite(raw)
        expected[group] = sum(v is not None for v in raw) if aggregation=='count' else (functions[aggregation](valid) if valid else None)
    r = grouped_aggregation(df,'category','value',aggregation,limit=100)
    actual = {row['group_value']:row['result'] for row in r['rows']}
    assert actual.keys() == expected.keys()
    for group, value in expected.items():
        if value is None:
            assert actual[group] is None
        else:
            assert actual[group] == pytest.approx(value,abs=1e-8)


@settings(max_examples=150, deadline=None)
@given(st.lists(nullable,max_size=100), st.integers(1,100))
def test_distinct_property(values, limit):
    expected = sorted({v for v in values if v is not None})
    r = distinct_values(frame(values),'value',limit)
    assert r['unique_count'] == len(expected)
    assert [row['value'] for row in r['rows']] == expected[:limit]
    assert r['row_count'] == min(limit,len(expected))
