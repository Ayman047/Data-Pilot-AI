import pytest
from backend.agent.hybrid_planner import generate_verified_plan
from backend.agent.intent_extractor import ground_check

class Model:
    def __init__(self, proposal): self.proposal = proposal; self.calls = 0
    def invoke(self, messages): self.calls += 1; return self.proposal

@pytest.mark.parametrize('column', ['temperature','revenue','distance','score'])
@pytest.mark.parametrize('phrase,op', [('surpasses','gt'),('falls short of','lt'),('is no lower than','ge'),('is no higher than','le'),('matches','eq'),('differs from','ne')])
@pytest.mark.parametrize('value', [-12,0,3.25,1000])
def test_fallback(column,phrase,op,value):
    context={'schema':[{'name':column,'type':'number'}]}
    intent={'operation':'filter','column':column,'comparison':op,'value':value,'limit':100}
    question=f'{column} {phrase} {value}'
    model=Model({'status':'ready','intents':[intent],'message':''})
    plan=generate_verified_plan(question,context,use_llm=True,model=model)
    assert model.calls==1 and plan.status=='ready'
    for wrong in [{'comparison':'ne' if op!='ne' else 'eq'},{'value':value+1},{'limit':5}]:
        bad=Model({'status':'ready','intents':[{**intent,**wrong}],'message':''})
        assert generate_verified_plan(question,context,use_llm=True,model=bad).status!='ready'

CONTEXT={'schema':[{'name':'salary','type':'number'},{'name':'age','type':'number'},{'name':'city','type':'text'}]}
@pytest.mark.parametrize('q',['Missing valuesTop 3 records by salary','delete records','salary surpasses 40 and age falls short of 30','salary surpasses 40 limit 1001','salary surpasses 40 except Mumbai','average salary by city where age > 30'])
def test_reject(q):
    model=Model({'status':'ready','intents':[{'operation':'overview'}],'message':''})
    assert generate_verified_plan(q,CONTEXT,use_llm=True,model=model).status!='ready'

@pytest.mark.parametrize('q,tool',[('Dataset summary','dataset_summary'),('Missing values','missing_values'),('Average salary','descriptive_statistics'),('Outliers in age','detect_outliers'),('Correlation between age and salary','correlation_analysis'),('Frequency of city','category_frequency'),('Average salary by city','grouped_aggregation'),('Age greater than 30','filter_records'),('Top 3 records by salary','top_records'),('Bottom 3 records by age','bottom_records'),('Distinct values of city','distinct_values')])
def test_fast_path(q,tool):
    model=Model(None)
    plan=generate_verified_plan(q,CONTEXT,use_llm=True,model=model)
    assert plan.status=='ready' and plan.steps[0].tool==tool and model.calls==0

def test_independent():
    plan=generate_verified_plan('Missing values and top 3 records by salary',CONTEXT)
    assert [s.tool for s in plan.steps]==['missing_values','top_records']

def test_omission():
    assert ground_check('Average salary and median age',{'status':'ready','intents':[{'operation':'statistics','column':'salary'}]},CONTEXT)['status']!='ready'
