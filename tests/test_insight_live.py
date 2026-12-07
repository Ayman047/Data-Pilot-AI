"""Real storage, Pandas, DuckDB and LangGraph integration tests."""
import pytest
from analysis.profiler import profile_dataset
from backend.services.dataset_service import read_dataset
from backend.services.storage_service import save_dataset, delete_dataset, get_dataset_file
from backend.agent.planned_graph import run_planned_agent, run_dataset_exploration


def verify_evidence(insights, results):
    for item in insights:
        for source in item.get('sources', [item]):
            envelope = results[source['result_index']]
            assert source['tool'] == envelope['tool']
            for path, expected in source['evidence'].items():
                actual = envelope
                for key in path.split('.'):
                    actual = actual[int(key)] if isinstance(actual, list) else actual[key]
                assert actual == expected


@pytest.mark.parametrize('x,y,g', [('price','quantity','category'), ('temperature','humidity','station'), ('distance','duration','route')])
def test_live_insights(x,y,g):
    raw = (f'{x},{y},{g}\n10,1,A\n10,1,A\n12,2,A\n12,3,A\n14,4,B\n16,5,B\n18,6,B\n100,,C\n').encode()
    meta = save_dataset('insight_test.csv', raw, profile_dataset(read_dataset('insight_test.csv', raw)))
    did = meta['id']
    try:
        response = run_planned_agent(did, f'compare average {x} before and after removing outliers')
        assert response['status'] == 'success'
        assert not response['insight_errors']
        assert any(i['kind'] == 'transformation_comparison' for i in response['insights'])
        verify_evidence(response['insights'], response['tool_results'])
        exploration = run_dataset_exploration(did)
        assert exploration['status'] == 'success', exploration['errors']
        assert any(i['kind'] == 'distribution_and_outliers' for i in exploration['insights'])
        verify_evidence(exploration['insights'], exploration['results'])
        rejected = run_planned_agent(did, 'delete all records')
        assert rejected['status'] == 'unsupported' and not rejected['insights']
        assert get_dataset_file(did).read_bytes() == raw
    finally:
        delete_dataset(did)
