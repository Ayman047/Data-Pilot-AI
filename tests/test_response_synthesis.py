import pytest
from backend.agent.response_synthesis import select_findings

@pytest.mark.parametrize('bad',[None,{}, {'ids':[]},{'ids':[True]},{'ids':[99]},{'ids':[0,0]},{'ids':[0],'text':'invented'},{'ids':'0'}])
def test_invalid(bad):
    items=[{'message':'verified'}]
    assert select_findings('q','a',items,lambda _:bad)==(items,'deterministic')

def test_valid():
    items=[{'message':str(i)} for i in range(4)]
    assert select_findings('q','a',items,lambda _:{'ids':[3,1]})==([items[3],items[1]],'model_selected')

def test_failure():
    def fail(_): raise TimeoutError()
    items=[{'message':'verified'}]
    assert select_findings('q','a',items,fail)==(items,'deterministic')
