"""Grounding gate for LLM proposals. Uses fake proposals, so it needs no Ollama."""
import pytest
from backend.agent.intent_extractor import ground_check, extract_and_ground

C = {'schema': [{'name': 'Age', 'type': 'number'}, {'name': 'Fare', 'type': 'number'}, {'name': 'Sex', 'type': 'text'},
                {'name': 'PassengerId', 'type': 'text', 'role': 'identifier'}]}
def R(**k): return {'status': 'ready', 'message': '', **k}
GROUP = lambda v, a='avg': R(intents=[{'operation': 'grouping', 'group_column': 'Sex', 'value_column': v, 'aggregation': a, 'limit': 10}])

@pytest.mark.parametrize('question,proposal,expected', [
    ('average salary by Sex', GROUP('Salary'), 'unsupported'),
    ('show the highest Fare', R(intents=[{'operation': 'ranking', 'column': 'Fare', 'direction': 'highest', 'limit': 42}]), 'clarification'),
    ('what is the typical Fare by Sex', GROUP('Fare'), 'clarification'),
    ('show the 5 oldest passengers', R(intents=[{'operation': 'ranking', 'column': 'Age', 'direction': 'highest', 'limit': 5}]), 'clarification'),
    ('average PassengerId', R(intents=[{'operation': 'statistics', 'column': 'PassengerId'}]), 'unsupported'),
    ('drop the Fare column', R(intents=[{'operation': 'overview'}]), 'unsupported'),
    ('Fare mean for each Sex', GROUP('Fare'), 'ready'),
])
def test_ground_check(question, proposal, expected):
    assert ground_check(question, proposal, C)['status'] == expected

def test_model_failure_becomes_clarification():
    class Down:
        def invoke(self, messages): raise RuntimeError('ollama down')
    assert extract_and_ground('Fare surpasses 10', C, Down())['status'] == 'clarification'
