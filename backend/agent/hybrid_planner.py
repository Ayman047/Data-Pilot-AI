"""Verified planning: deterministic parser first, grounded LLM fallback second. No analytical execution."""
from .compiler import compile_plan
from .intent_parser import parse_question
from .intent_schema import IntentRequest
from .schemas import QueryPlan


def generate_verified_plan(question: str, dataset_context: dict, use_llm: bool = False, model=None) -> QueryPlan:
    """use_llm=False keeps benchmarks deterministic (same behaviour as before for callers that pass two arguments)."""
    result = parse_question(question, dataset_context)
    if result.get('no_parse') and use_llm:
        from .intent_extractor import extract_and_ground, independent_intent
        try:
            intent = independent_intent(question, dataset_context)
            if intent is not None and model is None:
                result = {"status":"ready", "intents":[intent], "message":""}
            else:
                result = extract_and_ground(question, dataset_context, model)
        except (ValueError, KeyError, TypeError):
            result = {"status":"clarification", "intents":[], "message":"Cannot verify the requested operation."}
    try:
        request = IntentRequest.model_validate({k: result[k] for k in ('status', 'intents', 'message')})
        return compile_plan(request, dataset_context)
    except ValueError as exc:   # pydantic ValidationError is a ValueError
        return QueryPlan(status='clarification', steps=[], message=f'Cannot verify this operation: {str(exc)[:500]}')
