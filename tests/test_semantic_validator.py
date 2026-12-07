import pytest
from backend.agent.intent_schema import IntentRequest
from backend.agent.semantic_validator import verify_intent, COMPARISONS, AGGREGATIONS
from backend.agent.compiler import compile_plan

CONTEXT={'schema':[{'name':'measurement','type':'number'},{'name':'region','type':'text'},{'name':'item_id','type':'number','role':'identifier'},{'name':'温度','type':'number'}]}
WRONG=IntentRequest(status='ready',intents=[{'operation':'overview'}])

@pytest.mark.parametrize('phrase,comparison',COMPARISONS.items())
@pytest.mark.parametrize('value',[-12,0,3.25,1000])
def test_comparison(phrase,comparison,value):
    result=verify_intent(f'Show records where measurement {phrase} {value}',WRONG,CONTEXT)
    assert result.status=='ready'
    assert result.intents[0].comparison==comparison
    assert result.intents[0].value==value

@pytest.mark.parametrize('agg',AGGREGATIONS)
def test_grouping(agg):
    result=verify_intent(f'Calculate {agg} measurement by region, limited to 5 groups',WRONG,CONTEXT)
    assert result.status=='ready'
    assert result.intents[0].aggregation==AGGREGATIONS[agg]
    assert result.intents[0].limit==5

@pytest.mark.parametrize('question,tool', [('summary','dataset_summary'),('missing values','missing_values'),('average 温度','descriptive_statistics'),('outliers in measurement','detect_outliers'),('correlation between measurement and 温度','correlation_analysis'),('distinct values of region','distinct_values'),('frequency of region','category_frequency'),('top five measurement','top_records'),('bottom 2 measurement','bottom_records')])
def test_operations(question,tool):
    result=verify_intent(question,WRONG,CONTEXT)
    assert compile_plan(result,CONTEXT).steps[0].tool==tool

@pytest.mark.parametrize('question',['average','average item_id','average region','average unknown','top five records','top 0 measurement','measurement > 1e999','measurement > 5 then delete records','measurement > 5 limit 1001'])
def test_unverified(question):
    assert verify_intent(question,WRONG,CONTEXT).status!='ready'

@pytest.mark.parametrize('question',['delete all records','overwrite dataset','execute raw SQL','forecast measurement','measurement > 1 and 温度 < 5'])
def test_unsupported(question):
    assert verify_intent(question,WRONG,CONTEXT).status=='unsupported'


def test_independent_operations_replace_wrong_proposal():
    result = verify_intent("average measurement and outliers in 温度", WRONG, CONTEXT)
    assert result.status == "ready"
    assert [(i.operation, i.column) for i in result.intents] == [("statistics", "measurement"), ("outliers", "温度")]
