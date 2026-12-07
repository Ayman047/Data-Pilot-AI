import pytest
from backend.agent.exploration import exploration_plan, explore
from backend.agent.insight_priority import prioritize_insights


def profile(a='price', b='quantity', c='region'):
    return {'rows': 10, 'details': [
        {'name': a, 'type': 'number'}, {'name': b, 'type': 'number'},
        {'name': c, 'type': 'text', 'unique': 3},
        {'name': 'id', 'type': 'number', 'role': 'identifier'},
        {'name': 'empty', 'type': 'number', 'missing': 10},
        {'name': 'date', 'type': 'date'},
        {'name': 'free text', 'type': 'text', 'unique': 100}]}


@pytest.mark.parametrize('names', [('price','quantity','region'), ('temperature','humidity','station'), ('距離','時間','路線')])
@pytest.mark.parametrize('budget', [1,2,5,24,64])
def test_plan(names,budget):
    p = exploration_plan(profile(*names), budget)
    assert 1 <= len(p) <= budget
    assert p[0]['tool'] == 'dataset_summary'
    assert all(v in (*names,10,'avg') for s in p for v in s['parameters'].values())
    assert p == exploration_plan(profile(*names), budget)
    if budget >= 24:
        assert len(p) == 9
        assert len([s for s in p if s['tool']=='correlation_analysis']) == 1


@pytest.mark.parametrize('budget',[0,65,True,None,1.5,'3'])
def test_bad_budget(budget):
    with pytest.raises(ValueError): exploration_plan(profile(),budget)


def test_empty():
    assert exploration_plan({'rows':0,'details':[]}) == [{'tool':'dataset_summary','parameters':{}}]


def test_wide():
    p={'rows':10,'details':[{'name':str(i),'type':'number'} for i in range(1000)]}
    assert len(exploration_plan(p,64))==64


def test_execution():
    def execute(tool, params):
        if tool != 'dataset_summary': raise ValueError('fixture failure')
        return {'status':'success','tool':tool,'result':{'duplicates':2,'missingTotal':0,'details':[]}}
    result=explore(profile(),execute,budget=3)
    assert result['status']=='partial'
    assert len(result['errors'])==2
    assert result['insights'][0]['result_index']==0
    assert result['insights'][0]['evidence']=={'result.duplicates':2}


def test_all_failed():
    def execute(*args): raise RuntimeError()
    assert explore(profile(),execute)['status']=='failed'


def test_priority():
    a={'kind':'frequency','message':'a','scope':None}
    b={'kind':'quality','message':'b','scope':None}
    c={**b,'scope':{'analyzed_rows':2}}
    assert prioritize_insights([a,b,b,c])==[b,c,a]
    assert prioritize_insights([a,b],1)==[b]


@pytest.mark.parametrize('limit',[0,101,True,None,1.5])
def test_bad_limit(limit):
    with pytest.raises(ValueError): prioritize_insights([],limit)
    with pytest.raises(ValueError): explore(profile(),None,insight_limit=limit)
