import json
import pytest
from backend.agent.insight_engine import generate_insights


def envelope(tool, result, **extra):
    return dict(status='success', tool=tool, result=result, **extra)


@pytest.mark.parametrize('column', ['price', 'temperature', 'distance', '測定', 'a.b', 'net profit'])
@pytest.mark.parametrize('mean,median', [(10, 5), (-10, -5), (0, 0), (1, 2)])
def test_distribution(column, mean, median):
    e = envelope('descriptive_statistics', dict(column=column, mean=mean, median=median, count=8, min=-20, max=20))
    out = generate_insights([e])
    assert len(out) == int(mean != median)
    if out:
        assert out[0]['evidence']['result.mean'] == mean
        assert out[0]['evidence']['result.column'] == column
    json.dumps(out, allow_nan=False)


@pytest.mark.parametrize('corr,n,expected', [(None, 8, 0), (1, 2, 0), (-.9, 20, 1), (0, 10, 1)])
def test_correlation(corr, n, expected):
    assert len(generate_insights([envelope('correlation_analysis', dict(correlation=corr, observations=n, column_a='a', column_b='b'))])) == expected


def test_comparison_and_scope():
    e = envelope('descriptive_statistics', dict(column='x', mean=2, median=2, count=5, min=1, max=3), before_result={'mean': 10}, scope={'analyzed_rows': 5, 'original_rows': 6})
    out = generate_insights([e])
    assert out[0]['evidence']['before_result.mean'] == 10
    assert out[0]['scope'] == e['scope']
    assert out[0]['kind'] == 'transformation_comparison'


def test_groups_only_returned():
    e = envelope('grouped_aggregation', dict(rows=[{'group_value':'A','result':4}, {'group_value':'B','result':2}, {'group_value':'C','result':None}], aggregation='avg', value_column='x', group_column='g'))
    assert 'returned' in generate_insights([e])[0]['message']


def test_quality_limit_and_failed():
    e = envelope('dataset_summary', dict(duplicates=2, missingTotal=3, details=[{'name':'x','missing':3,'outliers':1}]))
    assert len(generate_insights([e])) == 4
    assert len(generate_insights([e], limit=1)) == 1
    assert generate_insights([{**e, 'status':'failed'}]) == []


@pytest.mark.parametrize('limit', [0, 101, True, None, '2'])
def test_limit(limit):
    with pytest.raises(ValueError):
        generate_insights([], limit)


def test_empty():
    assert generate_insights([]) == []
