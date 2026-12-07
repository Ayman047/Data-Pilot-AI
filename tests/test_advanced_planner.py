import pytest
from backend.agent.advanced_planner import scoped_plan
from backend.agent.result_renderer import render_results

@pytest.mark.parametrize('a,b,g',[('Age','Salary','City'),('temperature','humidity','station'),('distance','duration','route'),('score','attendance','classroom'),('温度','湿度','地域')])
def test_scoped_operations(a,b,g):
    ctx={'schema':[{'name':a,'type':'number'},{'name':b,'type':'number'},{'name':g,'type':'text'}]}
    for q in [f'average {b} where {a} > 25 and {b} < 40000',f'average {b} where {g} is "North"',f'average {b} where {a} between 25 and 40',f'average {b} where {a} > 25 or {b} < 40']:
        plan,opts=scoped_plan(q,ctx)
        assert plan.status=='ready' and plan.steps[0].arguments.column==b
        assert 'conditions' in opts
    for q in [f'average {b} excluding outliers',f'average {b} after removing duplicates',f'average {b} after removing missing values in {a} then removing outliers in {b}']:
        plan,opts=scoped_plan(q,ctx)
        assert plan.status=='ready' and opts['transformations']['steps']
    plan,opts=scoped_plan(f'compare average {b} before and after removing outliers',ctx)
    assert plan.status=='ready' and opts['compare_before']
    assert scoped_plan(f'average {b}',ctx) is None
    for q in [f'average {b} where {a} > 25 and unknown > 1',f'average {b} where {a} > 25 and delete records',f'average {b} after deleting records',f'average {b} where {a} between 40 and 25',f'average {b} where {a} > 25 and {b} < 40 or {a} > 50']:
        plan,opts=scoped_plan(q,ctx)
        assert plan.status!='ready' and not opts

def test_renderer_comparison():
    result={'tool':'descriptive_statistics','result':{'column':'x','mean':2},'before_result':{'column':'x','mean':10},'scope':{'original_rows':5,'analyzed_rows':4,'transformations':[{'step':{'kind':'exclude_outliers','column':'x'},'removed_rows':1}]}}
    text=render_results([result]);assert 'Before transformations' in text and 'mean: 10' in text and 'mean: 2' in text and '4 of 5' in text
