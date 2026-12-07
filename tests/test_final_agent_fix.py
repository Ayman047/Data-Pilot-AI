import pytest
from backend.agent.advanced_planner import scoped_plan
from backend.agent.hybrid_planner import generate_verified_plan
from backend.agent.validators import validate_tool_arguments
from backend.agent.result_renderer import render_results

@pytest.mark.parametrize('a,b,g',[('price','quantity','category'),('temperature','humidity','station'),('distance','duration','route'),('score','attendance','classroom')])
def test_generalized(a,b,g,monkeypatch):
    from backend.agent import intent_extractor
    def forbidden(*args,**kwargs): raise AssertionError('Unexpected model call')
    monkeypatch.setattr(intent_extractor,'call_llm',forbidden)
    c={'schema':[{'name':a,'type':'number'},{'name':b,'type':'number'},{'name':g,'type':'text'}]}
    for phrase,op in [('surpasses','>'),('falls short of','<'),('is no lower than','>='),('is no higher than','<='),('matches','='),('differs from','!=')]:
        p=generate_verified_plan(f'{a} {phrase} 15',c,use_llm=True)
        assert p.status=='ready' and p.steps[0].arguments.operator==op
    for question,limit in [(f'{a} > 11 and {a} < 19',100),(f'show rows where {a} > 11 or {b} < 19 limit 2',2),(f'{a} between 11 and 19',100),(f'list records where {a} > 11 and {g} is "A"',100)]:
        p,o=scoped_plan(question,c)
        assert p.status=='ready' and p.steps[0].tool=='select_records' and o['conditions']
        assert validate_tool_arguments('select_records',p.steps[0].arguments.model_dump(),'',c)=={'limit':limit}
    for question in [f'{a} > 11 and unknown < 19',f'{a} > 11 and {a} < 19 limit 1001',f'{a} > 11 and {a} < 19 or {b} > 3']:
        p,o=scoped_plan(question,c); assert p.status!='ready' and not o

def test_record_renderer():
    assert 'Matching records' in render_results([{'tool':'select_records','result':{'rows':[],'row_count':0}}])
