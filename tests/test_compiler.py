import pytest
from backend.agent.compiler import compile_plan
from backend.agent.intent_schema import IntentRequest

CTX = {'schema':[{'name':'Revenue','type':'number'}, {'name':'Cost','type':'number'}, {'name':'Region','type':'text'}, {'name':'ID','type':'number','role':'identifier'}]}

def compile_intents(*intents, context=CTX):
    return compile_plan(IntentRequest(status='ready',intents=list(intents)),context)

@pytest.mark.parametrize('intent,tool,args',[
    ({'operation':'overview'},'dataset_summary',{}),
    ({'operation':'missing'},'missing_values',{}),
    ({'operation':'statistics','column':'revenue'},'descriptive_statistics',{'column':'Revenue'}),
    ({'operation':'outliers','column':'Cost'},'detect_outliers',{'column':'Cost'}),
    ({'operation':'correlation','column_a':'Cost','column_b':'Revenue'},'correlation_analysis',{'column_a':'Cost','column_b':'Revenue'}),
    ({'operation':'frequency','column':'Region'},'category_frequency',{'column':'Region','limit':10}),
    ({'operation':'distinct','column':'Region'},'distinct_values',{'column':'Region','limit':100}),
    *[({'operation':'ranking','column':'Cost','direction':d,'limit':7},t,{'column':'Cost','limit':7}) for d,t in [('highest','top_records'),('lowest','bottom_records')]],
])
def test_mapping(intent,tool,args):
    assert compile_intents(intent).steps[0].model_dump()=={'tool':tool,'arguments':args}

@pytest.mark.parametrize('comparison,operator',[('eq','='),('ne','!='),('gt','>'),('lt','<'),('ge','>='),('le','<=')])
@pytest.mark.parametrize('value',[-100,-0.25,0,42,99.5])
@pytest.mark.parametrize('limit',[1,100,1000])
def test_filter(comparison,operator,value,limit):
    step=compile_intents({'operation':'filter','column':'Revenue','comparison':comparison,'value':value,'limit':limit}).steps[0]
    assert step.tool=='filter_records'
    assert step.arguments.model_dump()=={'column':'Revenue','operator':operator,'value':value,'limit':limit}

@pytest.mark.parametrize('aggregation',['sum','avg','min','max','count','median'])
@pytest.mark.parametrize('limit',[1,10,1000])
def test_group(aggregation,limit):
    args={'group_column':'Region','value_column':'Revenue','aggregation':aggregation,'limit':limit}
    assert compile_intents({'operation':'grouping',**args}).steps[0].model_dump()=={'tool':'grouped_aggregation','arguments':args}

@pytest.mark.parametrize('column',['ID','Region','Absent'])
@pytest.mark.parametrize('operation',['statistics','outliers','ranking','correlation','grouping'])
def test_invalid_numeric(column,operation):
    args={'operation':operation,'column':column}
    if operation=='ranking': args['direction']='lowest'
    if operation=='correlation': args={'operation':operation,'column_a':column,'column_b':'Cost'}
    if operation=='grouping': args={'operation':operation,'group_column':'Region','value_column':column,'aggregation':'avg'}
    with pytest.raises(ValueError): compile_intents(args)

@pytest.mark.parametrize('status',['clarification','unsupported'])
def test_nonready(status):
    plan=compile_plan(IntentRequest(status=status,intents=[],message='More information needed.'),CTX)
    assert plan.status==status and not plan.steps and plan.message=='More information needed.'

def test_independent_and_duplicate():
    a={'operation':'statistics','column':'Revenue'}
    b={'operation':'outliers','column':'Cost'}
    assert [s.tool for s in compile_intents(a,b,a).steps]==['descriptive_statistics','detect_outliers']

def test_atomic_failure():
    with pytest.raises(ValueError): compile_intents({'operation':'overview'},{'operation':'statistics','column':'Absent'})

@pytest.mark.parametrize('context',[None,{}, {'schema':[]},{'schema':[None]},{'schema':[{'name':'x'}]}])
def test_bad_context(context):
    with pytest.raises(ValueError): compile_intents({'operation':'overview'},context=context)

def test_ambiguous_case():
    context={'schema':[{'name':n,'type':'number'} for n in ['ABC','abc']]}
    with pytest.raises(ValueError): compile_intents({'operation':'statistics','column':'Abc'},context=context)

def test_unicode():
    context={'schema':[{'name':'売上 total','type':'number'}]}
    assert compile_intents({'operation':'statistics','column':'売上 total'},context=context).steps[0].arguments.column=='売上 total'

def test_mutated_request():
    request=IntentRequest(status='ready',intents=[{'operation':'overview'}])
    request.intents.clear()
    with pytest.raises(ValueError): compile_plan(request,CTX)
