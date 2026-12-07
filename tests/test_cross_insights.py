import json
import pytest
from backend.agent.cross_insights import generate_cross_insights


def pair(column='x', mean=10, median=5, count=8, flagged=1):
    base = dict(status='success', dataset_id='dataset')
    return [dict(base, tool='descriptive_statistics', result=dict(column=column, mean=mean, median=median, count=count)),
            dict(base, tool='detect_outliers', result=dict(column=column, outlier_count=flagged, method='IQR'))]


@pytest.mark.parametrize('column', ['price','temperature','距離','net profit','a.b'])
@pytest.mark.parametrize('mean,median', [(10,5),(-10,-5),(0,2)])
@pytest.mark.parametrize('reverse', [False,True])
def test_evidence(column, mean, median, reverse):
    results = pair(column,mean,median)
    if reverse:
        results.reverse()
    out = generate_cross_insights(results)
    assert len(out) == 1
    for source in out[0]['sources']:
        e = results[source['result_index']]
        assert source['tool'] == e['tool']
        for path, value in source['evidence'].items():
            assert e['result'][path.split('.')[1]] == value
    assert 'do not establish' in out[0]['message']
    json.dumps(out, allow_nan=False)


@pytest.mark.parametrize('change', [dict(dataset_id='other'),dict(dataset_id=None),dict(status='failed'),dict(scope={'analyzed_rows':8}),dict(scope={'conditions':{'x':1}})])
def test_incompatible(change):
    a,b = pair()
    assert generate_cross_insights([a,{**b,**change}]) == []


@pytest.mark.parametrize('mean,median,count,flagged', [(5,5,8,1),(10,5,2,1),(10,5,8,0),(10,5,8,9),(float('nan'),5,8,1),(10,None,8,1),(10,5,8,True)])
def test_no_claim(mean,median,count,flagged):
    assert generate_cross_insights(pair(mean=mean,median=median,count=count,flagged=flagged)) == []


def test_scope_and_deduplication():
    a,b = pair()
    a['scope'] = {'conditions':{'x':1},'analyzed_rows':8}
    b['scope'] = {'analyzed_rows':8,'conditions':{'x':1}}
    assert len(generate_cross_insights([a,b,a,b])) == 1
    b['result']['column'] = 'other'
    assert generate_cross_insights([a,b]) == []


def test_limit():
    assert len(generate_cross_insights(pair('a')+pair('b'),1)) == 1
    assert len(generate_cross_insights(pair('a')+pair('b'))) == 2


@pytest.mark.parametrize('limit',[0,101,True,None,'2'])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        generate_cross_insights([],limit)
