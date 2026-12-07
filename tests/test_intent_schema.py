import pytest
from pydantic import ValidationError
from backend.agent.intent_schema import IntentRequest


def ready(*intents):
    return IntentRequest.model_validate({'status': 'ready', 'intents': list(intents)})


VALID = [
    {'operation': 'overview'}, {'operation': 'missing'},
    {'operation': 'statistics', 'column': '温度'},
    {'operation': 'outliers', 'column': 'Unit Price'},
    {'operation': 'correlation', 'column_a': 'x', 'column_b': 'y'},
    {'operation': 'frequency', 'column': 'category'},
    {'operation': 'distinct', 'column': 'route'},
    *[{'operation': 'ranking', 'column': 'x', 'direction': d} for d in ('highest', 'lowest')],
    *[{'operation': 'grouping', 'group_column': 'g', 'value_column': 'x', 'aggregation': a} for a in ('sum','avg','min','max','count','median')],
    *[{'operation': 'filter', 'column': 'x', 'comparison': c, 'value': v} for c in ('eq','ne','gt','lt','ge','le') for v in (-3,0,42.5,'a',True)],
]


@pytest.mark.parametrize('intent', VALID)
def test_valid(intent):
    plan = ready(intent)
    assert IntentRequest.model_validate_json(plan.model_dump_json()) == plan


@pytest.mark.parametrize('intent', VALID)
def test_extra_fields(intent):
    with pytest.raises(ValidationError):
        ready(dict(intent, unexpected=True))


@pytest.mark.parametrize('status', ['clarification','unsupported'])
def test_nonready(status):
    assert IntentRequest(status=status, intents=[], message='Explain').status == status


@pytest.mark.parametrize('status', ['clarification','unsupported'])
@pytest.mark.parametrize('message', ['', ' ', 'Explain'])
def test_nonready_with_steps(status, message):
    with pytest.raises(ValidationError):
        IntentRequest(status=status, intents=[{'operation':'overview'}], message=message)


@pytest.mark.parametrize('status', ['clarification','unsupported'])
def test_nonready_without_message(status):
    with pytest.raises(ValidationError):
        IntentRequest(status=status, intents=[])


@pytest.mark.parametrize('value', [None, [], {}, float('inf'), float('-inf'), float('nan')])
def test_invalid_scalar(value):
    with pytest.raises(ValidationError):
        ready({'operation':'filter','column':'x','comparison':'eq','value':value})


@pytest.mark.parametrize('operation,extra,maximum', [
    ('ranking', {'direction':'highest'},1000), ('frequency',{},100),
    ('distinct',{},1000), ('filter',{'comparison':'eq','value':1},1000),
])
@pytest.mark.parametrize('limit', [0,-1,True,1.5,'5',1001])
def test_invalid_limit(operation, extra, maximum, limit):
    with pytest.raises(ValidationError):
        ready({'operation':operation,'column':'x','limit':limit,**extra})


@pytest.mark.parametrize('column', ['',None,123,'x'*1025])
def test_invalid_column(column):
    with pytest.raises(ValidationError):
        ready({'operation':'statistics','column':column})


def test_boundaries():
    assert len(ready(*([{'operation':'overview'}]*8)).intents)==8
    with pytest.raises(ValidationError):
        ready(*([{'operation':'overview'}]*9))
    with pytest.raises(ValidationError):
        ready()
    with pytest.raises(ValidationError):
        IntentRequest(status='ready',intents=[{'operation':'overview'}],message='Unexpected')


@pytest.mark.parametrize('intent', [
    {'operation':'delete'}, {'operation':'statistics'},
    {'operation':'ranking','column':'x','direction':'sideways'},
    {'operation':'filter','column':'x','comparison':'between','value':1},
    {'operation':'grouping','group_column':'g','value_column':'x','aggregation':'variance'},
    {'operation':'frequency','column':'x','limit':101},
])
def test_invalid_intent(intent):
    with pytest.raises(ValidationError):
        ready(intent)
