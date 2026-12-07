"""Regression guards for the slot-based parser. Pure Python (no Ollama, no pydantic needed to import the parser).
Run from the project root:  python -m pytest tests/test_intent_parser.py -q"""
import pytest
import benchmark_parser as bp          # project-root helper; reuses cases() from benchmark_planner.py via ast
from backend.agent.intent_parser import parse_question


CTX = {'schema': [{'name': 'measurement', 'type': 'number'}, {'name': 'region', 'type': 'text'},
                  {'name': 'item_id', 'type': 'number', 'role': 'identifier'}, {'name': '温度', 'type': 'number'}]}


def test_dev_benchmark_all_categories():
    cases, signature = bp.dev_cases(str(bp.ROOT / 'benchmark_planner.py'))
    results = bp.run(cases, signature, verbose=False)
    failed = [(c, q) for ok, c, q, *_ in results if not ok]
    assert not failed, failed[:10]


def test_heldout_core_no_regression():
    results = bp.run(bp.heldout(), bp.sig, verbose=False)
    failed = [(c, q) for ok, c, q, *_ in results if not ok and c != 'hard']
    assert not failed, failed


@pytest.mark.parametrize('question,status', [
    ('average', 'clarification'), ('average item_id', 'unsupported'), ('average region', 'unsupported'),
    ('top five records', 'clarification'), ('top 0 measurement', 'clarification'),
    ('measurement > 1e999', 'clarification'), ('measurement > 5 limit 1001', 'clarification'),
    ('measurement > 5 then delete records', 'unsupported'), ('delete all records', 'unsupported'),
    ('execute raw SQL', 'unsupported'), ('forecast measurement', 'unsupported'),
    ('measurement > 1 and 温度 < 5', 'unsupported'),
])
def test_safety_statuses(question, status):
    assert parse_question(question, CTX)['status'] == status


def test_independent_compound_is_now_supported():
    # Replaces the old test_unverified entry 'average measurement and outliers in 温度' (Phase 11.11).
    r = parse_question('average measurement and outliers in 温度', CTX)
    assert r['status'] == 'ready'
    assert [i['operation'] for i in r['intents']] == ['statistics', 'outliers']


def test_headline_question():
    ctx = {'schema': [{'name': 'region', 'type': 'text'}, {'name': 'consumption', 'type': 'number'}]}
    r = parse_question('Which region has the highest average consumption?', ctx)
    assert r['intents'] == [{'operation': 'grouping', 'group_column': 'region', 'value_column': 'consumption',
                             'aggregation': 'avg', 'limit': 1}]


def test_never_ready_with_unknown_column():
    r = parse_question('average nonexistent_column', CTX)
    assert r['status'] == 'unsupported' and not r['intents']
