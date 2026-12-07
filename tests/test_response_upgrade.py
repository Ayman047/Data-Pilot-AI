import pytest
from backend.agent.result_renderer import render_question
from backend.agent.insight_priority import prioritize_insights

@pytest.mark.parametrize('column', ['price','temperature','distance','score','voltage','mean_value'])
@pytest.mark.parametrize('word,key', [('average','mean'),('median','median'),('total','sum'),('minimum','min'),('maximum','max')])
def test_direct(column,word,key):
    r={'column':column,'count':10,'mean':12.345,'median':11,'sum':123.45,'min':1,'max':30}
    result=render_question([{'tool':'descriptive_statistics','result':r}],f'What is the {word} of {column}?')
    assert f'{r[key]:,.2f}' in result
    assert '10 finite values' in result

@pytest.mark.parametrize('value', [.99,-.99,.7,-.7])
def test_strong_first(value):
    def item(v): return {'kind':'association','evidence':{'result.correlation':v},'message':str(v)}
    assert prioritize_insights([item(.01),item(value)],1)[0]['message']==str(value)

def test_summary_duplicate():
    a={'kind':'distribution_and_outliers','scope':None,'sources':[{'tool':'detect_outliers','evidence':{'result.column':'x','result.outlier_count':2,'result.method':'IQR'}}]}
    b={'kind':'quality','tool':'dataset_summary','scope':None,'evidence':{'result.details.0.name':'x','result.details.0.outliers':2}}
    assert prioritize_insights([a,b])==[a]
    assert len(prioritize_insights([a,{**b,'scope':{'analyzed_rows':5}}]))==2
