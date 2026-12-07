"""Semantic verification. The recognition logic now lives in intent_parser.py (slot-based, not whole-sentence
regexes). verify_intent keeps its old signature and COMPARISONS / AGGREGATIONS exports so existing tests and
callers keep working."""
from .compiler import compile_plan
from .intent_parser import parse_question
from .intent_schema import IntentRequest

COMPARISONS = {'at least': 'ge', 'no less than': 'ge', 'greater than or equal to': 'ge',
               'at most': 'le', 'no more than': 'le', 'less than or equal to': 'le',
               'greater than': 'gt', 'more than': 'gt', 'above': 'gt', 'over': 'gt',
               'less than': 'lt', 'below': 'lt', 'under': 'lt', 'exactly': 'eq',
               'equal to': 'eq', 'not equal to': 'ne', 'different from': 'ne',
               '>=': 'ge', '<=': 'le', '!=': 'ne', '>': 'gt', '<': 'lt', '=': 'eq'}
AGGREGATIONS = {'average': 'avg', 'mean': 'avg', 'sum': 'sum', 'minimum': 'min',
                'maximum': 'max', 'median': 'median', 'count': 'count'}


def verify_intent(question: str, request: IntentRequest, dataset_context: dict) -> IntentRequest:
    if not isinstance(request, IntentRequest):
        raise ValueError('Expected IntentRequest')
    result = parse_question(question, dataset_context)      # raises ValueError for invalid question/schema
    try:
        verified = IntentRequest.model_validate({k: result[k] for k in ('status', 'intents', 'message')})
        if verified.status == 'ready':
            compile_plan(verified, dataset_context)         # revalidate columns, types, limits
        return verified
    except ValueError as exc:
        return IntentRequest(status='clarification', intents=[], message=f'Cannot verify this operation: {str(exc)[:500]}')
