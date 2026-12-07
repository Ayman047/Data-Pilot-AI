import pytest
from backend.agent.insight_integration import collect_insights, run_exploration


@pytest.mark.parametrize('column', ['price', 'temperature', '距離', 'voltage'])
def test_evidence_indices(column):
    stats = {'status':'success','dataset_id':'d','tool':'descriptive_statistics',
             'result':{'column':column,'mean':20,'median':10,'count':5,'min':1,'max':90}}
    outlier = {'status':'success','dataset_id':'d','tool':'detect_outliers',
               'result':{'column':column,'outlier_count':1,'method':'IQR'}}
    results = [stats, outlier]
    output = collect_insights(results)
    assert not output['insight_errors']
    assert output['insights'][0]['kind'] == 'distribution_and_outliers'
    for item in output['insights']:
        for source in item.get('sources', [item]):
            for path, value in source['evidence'].items():
                actual = results[source['result_index']]
                for key in path.split('.'):
                    actual = actual[int(key)] if isinstance(actual,list) else actual[key]
                assert actual == value


def test_empty():
    assert collect_insights([]) == {'insights': [], 'insight_errors': []}


def test_malformed():
    assert collect_insights([{'status':'success','tool':'dataset_summary','result':{}}])['insight_errors']


@pytest.mark.parametrize('wrong_identity', [True, False])
def test_exploration_snapshot(wrong_identity):
    snapshot = (object(), {'id':'d'})
    def profiler(df):
        assert df is snapshot[0]
        return {'rows':1,'details':[]}
    def execute(dataset_id, tool, parameters, **kwargs):
        assert kwargs['snapshot'] is snapshot
        assert kwargs['allow_sql'] is False
        return {'dataset_id':'other' if wrong_identity else 'd','status':'success','tool':tool,
                'result':{'duplicates':0,'missingTotal':0,'details':[]}}
    output = run_exploration('d', snapshot, profiler, execute)
    assert output['status'] == ('failed' if wrong_identity else 'success')
