import pandas as pd
import pytest
from analysis.transformation_engine import apply_transformations

def spec(*steps):
    return {'steps': list(steps)}

OUT = {'kind':'exclude_outliers','column':'x'}
MISS = {'kind':'drop_missing','columns':['x']}
DEDUP = {'kind':'deduplicate'}

@pytest.fixture
def df():
    return pd.DataFrame({'x':[1.,1.,2.,2.,3.,3.,100.,None], 'g':['a']*8}, index=[0,0,1,1,2,2,3,3])

@pytest.mark.parametrize('steps,n', [([OUT],7),([MISS],7),([DEDUP],5),([OUT,MISS,DEDUP],3),([MISS,OUT],6)])
def test_chain(df,steps,n):
    original=df.copy(deep=True)
    result,history=apply_transformations(df,spec(*steps))
    assert len(result)==n
    assert sum(h['removed_rows'] for h in history)==len(df)-n
    pd.testing.assert_frame_equal(df,original)

@pytest.mark.parametrize('steps',[[],[DEDUP]*9,[{'kind':'delete'}],[{'kind':'drop_missing','columns':[]}],[{'kind':'exclude_outliers','column':'unknown'}],[{'kind':'exclude_outliers','column':'g'}],[{'kind':'deduplicate','columns':['x','x']}],[{'kind':'deduplicate','extra':True}]])
def test_invalid(df,steps):
    with pytest.raises(ValueError): apply_transformations(df,spec(*steps))

def test_no_truncation():
    df=pd.DataFrame({'x':[1.]*1000+[100.]*150})
    result,history=apply_transformations(df,spec(OUT))
    assert len(result)==1000
    assert history[0]['removed_rows']==150

def test_service(df,monkeypatch):
    from backend.services import analysis_service as s
    monkeypatch.setattr(s,'load_dataset',lambda _: (df,{'id':'test','name':'test.csv'}))
    r=s.run_analysis('test','descriptive_statistics',{'column':'x'},transformations=spec(OUT,MISS),compare_before=True)
    assert r['result']['mean']==2
    assert r['before_result']['mean']==112/7
    assert r['scope']['analyzed_rows']==6
    assert r['scope']['baseline_rows']==8
