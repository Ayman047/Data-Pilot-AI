import pytest
from backend.agent.intent_parser import parse_question

@pytest.mark.parametrize('measure,group',[('Fare','Sex'),('revenue','region'),('temperature','station')])
@pytest.mark.parametrize('marker',['by','for each','per','across'])
@pytest.mark.parametrize('template',['{m} mean {marker} {g}','mean {m} {marker} {g}'])
def test_grouping_order(measure,group,marker,template):
    ctx={'schema':[{'name':measure,'type':'number'},{'name':group,'type':'text'}]}
    result=parse_question(template.format(m=measure,g=group,marker=marker),ctx)
    assert result['status']=='ready'
    assert result['intents']==[{'operation':'grouping','group_column':group,'value_column':measure,'aggregation':'avg','limit':10}]

@pytest.mark.parametrize('column',['region','station','department'])
@pytest.mark.parametrize('limit',[1,7,20,100])
@pytest.mark.parametrize('template',['Frequency of each {c}, top {n}','Frequency of {c} top {n}'])
def test_frequency_limit(column,limit,template):
    ctx={'schema':[{'name':column,'type':'text'}]}
    result=parse_question(template.format(c=column,n=limit),ctx)
    assert result['status']=='ready'
    assert result['intents']==[{'operation':'frequency','column':column,'limit':limit}]

def test_ranking_not_discarded():
    ctx={'schema':[{'name':'region','type':'text'},{'name':'revenue','type':'number'}]}
    result=parse_question('Frequency of region and top 3 records by revenue',ctx)
    assert result['status']=='ready'
    assert [i['operation'] for i in result['intents']]==['frequency','ranking']
