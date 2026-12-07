import json
import pandas as pd
import pytest
from backend.services import analysis_service as service

@pytest.fixture
def dataset(monkeypatch):
    df = pd.DataFrame({'measure': [1., 2., 3., 4., 5., 6., 7., 8.],
                       'other': [2., 4., 6., 8., 10., 12., 14., 16.],
                       'region': ['A', 'B', 'A', 'B', 'A', 'B', 'A', None]})
    monkeypatch.setattr(service, 'load_dataset', lambda _: (df, {'id': 'test', 'name': 'test.csv'}))
    return df

def cmp(column, operator, value):
    return dict(kind='comparison', column=column, operator=operator, value=value)

SPEC = {'condition': {'kind': 'boolean', 'operator': 'and', 'children': [cmp('measure', '>', 2), cmp('region', '=', 'A')]}}

CASES = [
    ('dataset_summary', {}), ('missing_values', {}),
    ('descriptive_statistics', {'column': 'measure'}),
    ('detect_outliers', {'column': 'measure'}),
    ('correlation_analysis', {'column_a': 'measure', 'column_b': 'other'}),
    ('category_frequency', {'column': 'region'}),
    ('grouped_aggregation', {'group_column': 'region', 'value_column': 'measure'}),
    ('top_records', {'column': 'measure'}), ('bottom_records', {'column': 'measure'}),
    ('filter_records', {'column': 'measure', 'operator': '>', 'value': 4}),
    ('distinct_values', {'column': 'region'}),
]

@pytest.mark.parametrize('tool,args', CASES)
def test_filtered_tool(dataset, tool, args):
    before = dataset.copy(deep=True)
    expected = service.TOOLS[tool]['function'](dataset.iloc[[2,4,6]].copy(), **args)
    actual = service.run_analysis('test', tool, args, conditions=SPEC)
    assert actual['result'] == expected
    assert actual['scope']['original_rows'] == 8
    assert actual['scope']['analyzed_rows'] == 3
    assert actual['scope']['excluded_rows'] == 5
    json.dumps(actual, allow_nan=False)
    pd.testing.assert_frame_equal(dataset, before)

@pytest.mark.parametrize('tool,args', CASES)
def test_legacy_tool(dataset, tool, args):
    actual = service.run_analysis('test', tool, args)
    assert 'scope' not in actual
    assert actual['result'] == service.TOOLS[tool]['function'](dataset, **args)

@pytest.mark.parametrize('spec', [{}, {'condition': cmp('absent', '=', 1)}, {'condition': cmp('measure', '=', 'bad')}])
def test_invalid_conditions(dataset, spec):
    with pytest.raises(ValueError):
        service.run_analysis('test', 'dataset_summary', conditions=spec)

def test_empty_subset(dataset):
    spec = {'condition': cmp('measure', '>', 100)}
    result = service.run_analysis('test', 'missing_values', conditions=spec)
    assert result['scope']['analyzed_rows'] == 0
    with pytest.raises(ValueError):
        service.run_analysis('test', 'descriptive_statistics', {'column': 'measure'}, conditions=spec)

def test_sql_gate(dataset):
    with pytest.raises(ValueError):
        service.run_analysis('test', 'execute_readonly_sql', conditions=SPEC, allow_sql=True)

def test_known_mean(dataset):
    result = service.run_analysis('test', 'descriptive_statistics', {'column': 'measure'}, conditions=SPEC)
    assert result['result']['mean'] == 5.0
    assert result['result']['count'] == 3
