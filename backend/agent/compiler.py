"""Compile typed intentions into validated, non-executing query plans."""
from .intent_schema import IntentRequest
from .schemas import QueryPlan
from .validators import validate_tool_arguments

TOOLS = {'overview':'dataset_summary','missing':'missing_values',
         'statistics':'descriptive_statistics','outliers':'detect_outliers',
         'correlation':'correlation_analysis','frequency':'category_frequency',
         'distinct':'distinct_values','grouping':'grouped_aggregation',
         'filter':'filter_records'}
OPERATORS = {'eq':'=', 'ne':'!=', 'gt':'>', 'lt':'<', 'ge':'>=', 'le':'<='}


def compile_plan(request: IntentRequest, dataset_context: dict) -> QueryPlan:
    if not isinstance(request, IntentRequest):
        raise ValueError('Expected an IntentRequest')
    # Revalidate even if a caller mutated a previously validated object.
    request = IntentRequest.model_validate(request.model_dump())
    if request.status != 'ready':
        return QueryPlan(status=request.status, steps=[], message=request.message)
    if not isinstance(dataset_context, dict):
        raise ValueError('Invalid dataset context')
    schema = dataset_context.get('schema')
    if not isinstance(schema, list) or not schema or any(
        not isinstance(c, dict) or not isinstance(c.get('name'), str)
        or not isinstance(c.get('type'), str) for c in schema
    ):
        raise ValueError('Invalid dataset schema')
    steps = []
    for intent in request.intents:
        args = intent.model_dump()
        operation = args.pop('operation')
        if operation == 'ranking':
            tool = {'highest':'top_records','lowest':'bottom_records'}[args.pop('direction')]
        else:
            tool = TOOLS[operation]
        if operation == 'filter':
            args['operator'] = OPERATORS[args.pop('comparison')]
        args = validate_tool_arguments(tool, args, '', dataset_context)
        step = {'tool': tool, 'arguments': args}
        if step not in steps:
            steps.append(step)
    return QueryPlan.model_validate({'status':'ready','steps':steps,'message':''})
