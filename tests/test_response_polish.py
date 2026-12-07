import pytest
from backend.agent.result_renderer import render_question

@pytest.mark.parametrize('rows,duplicates', [(1002,2),(0,0),(10,0),(100,50)])
@pytest.mark.parametrize('column', ['region','station','patient','product'])
def test_summary_and_duplicates(rows,duplicates,column):
    entry={'tool':'dataset_summary','result':{'rows':rows,'columns':1,'duplicates':duplicates,'missingTotal':0,'details':[{'name':column,'type':'text','outliers':0}]}}
    answer=render_question([entry],'duplicate values?')
    assert f'{duplicates:,} duplicate rows' in answer
    assert f'{rows-duplicates:,} rows' in answer
    assert 'No data has been changed' in answer
    summary=render_question([entry],'Summarize the dataset')
    assert f'{rows:,} rows' in summary
    assert '"name"' not in summary
    assert 'Column types: text: 1' in summary
