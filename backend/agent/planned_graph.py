"""Opt-in read-only planned agent. Legacy graph remains unchanged."""
import json
import time
from typing import Any, TypedDict

from langgraph.graph import StateGraph, START, END
from backend.agent.result_renderer import render_results, render_question
from backend.agent.hybrid_planner import generate_verified_plan
from backend.agent.schemas import QueryPlan
from backend.agent.advanced_planner import scoped_plan
from backend.agent.validators import validate_tool_arguments
from backend.services.storage_service import get_dataset
from backend.services.analysis_service import run_analysis, load_dataset
from backend.agent.insight_integration import collect_insights, run_exploration
from analysis.profiler import profile_dataset


class PlannedState(TypedDict):
    snapshot: Any
    insights: list[dict[str, Any]]
    insight_errors: list[str]
    dataset_id: str
    dataset_name: str
    question: str
    dataset_context: dict[str, Any]
    plan: dict[str, Any]
    execution_options: dict[str, Any]
    tool_results: list[dict[str, Any]]
    tools_used: list[str]
    errors: list[str]
    status: str
    answer: str
    iterations: int
    answer_attempts: int
    answer_status: str
    draft: str
    evidence: dict[str, Any]
    answer_feedback: str


def load_context(state: PlannedState):
    snapshot = load_dataset(state['dataset_id'])
    _, metadata = snapshot
    profile = profile_dataset(snapshot[0])
    return {'snapshot': snapshot, 'dataset_name': metadata['name'], 'dataset_context': {
        'dataset_name': metadata['name'], 'rows': profile['rows'],
        'columns': profile['columns'], 'schema': [
            {'name': c['name'], 'type': c['type'], 'role': c.get('role', 'feature')}
            for c in profile['details']
        ]}}


def plan_question(state: PlannedState):
    try:
        scoped = scoped_plan(state['question'], state['dataset_context'])
        plan, options = scoped if scoped is not None else (generate_verified_plan(state['question'], state['dataset_context'], use_llm=True), {})
        plan = QueryPlan.model_validate(plan.model_dump())
        # Validate every step before executing any step.
        steps = [{'tool': s.tool, 'arguments': validate_tool_arguments(
            s.tool, s.arguments.model_dump(), '', state['dataset_context'])}
            for s in plan.steps]
        plan = QueryPlan.model_validate({**plan.model_dump(), 'steps': steps})
        return {'plan': plan.model_dump(), 'status': plan.status, 'iterations': 1, 'execution_options': options}
    except Exception:
        return {'status': 'incomplete', 'errors': ['Planning failed. No tools executed.'], 'iterations': 1}


def route_plan(state: PlannedState):
    return 'execute_plan' if state['status'] == 'ready' else 'finalize'


def execute_plan(state: PlannedState):
    results, used = [], []
    errors = []
    plan = QueryPlan.model_validate(state['plan'])
    for step in plan.steps:
        try:
            result = run_analysis(dataset_id=state['dataset_id'], tool_name=step.tool,
                                  parameters=step.arguments.model_dump(), allow_sql=False, snapshot=state['snapshot'], **state.get('execution_options', {}))
            if not isinstance(result, dict) or result.get('status') != 'success' or 'result' not in result:
                raise ValueError('Unexpected analysis result')
            json.dumps(result, allow_nan=False)
            results.append(result)
            used.append(step.tool)
        except Exception:
            errors.append(f'{step.tool}: analysis failed; remaining steps were not executed.')
            break
    return {'tool_results': results, 'tools_used': used, 'errors': errors,
            'status': 'completed_with_errors' if errors else 'success'}


def finalize(state: PlannedState):
    if state['status'] in ('clarification', 'unsupported'):
        return {'answer': state['plan']['message']}
    if state['errors']:
        return {'answer': ' '.join(state['errors'])}
    # Temporary evidence-only response: no model-generated numerical claims.
    return {'answer': 'Analysis completed. See the analytical results below.'}


def attach_insights(state: PlannedState):
    return collect_insights(state['tool_results'])


def render_answer(state: PlannedState):
    try:
        return {'answer': render_question(state['tool_results'], state['question']),
                'answer_status': 'deterministic'}
    except (ValueError, KeyError, TypeError) as exc:
        return {'answer': 'Analysis completed; formatted answer unavailable. See tool results.',
                'answer_status': 'evidence_only',
                'errors': [*state['errors'], f'Renderer failed: {type(exc).__name__}']}


def build_planned_agent():
    graph = StateGraph(PlannedState)
    for node in (load_context, plan_question, execute_plan, finalize, render_answer, attach_insights):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, 'load_context')
    graph.add_edge('load_context', 'plan_question')
    graph.add_conditional_edges('plan_question', route_plan,
                                {'execute_plan': 'execute_plan', 'finalize': 'finalize'})
    graph.add_conditional_edges('execute_plan', lambda s: 'render_answer' if s['status'] == 'success' else 'finalize',
                                {'render_answer': 'render_answer', 'finalize': 'finalize'})
    graph.add_edge('render_answer', 'attach_insights')
    graph.add_edge('attach_insights', END)
    graph.add_edge('finalize', 'attach_insights')
    return graph.compile()


agent = build_planned_agent()


def run_planned_agent(dataset_id: str, question: str):
    if not isinstance(question, str) or not question.strip() or len(question.strip()) > 2000:
        raise ValueError('Question must contain 1–2000 characters')
    start = time.perf_counter()
    state = agent.invoke({'dataset_id': dataset_id, 'dataset_name': '', 'question': question.strip(),
                          'dataset_context': {}, 'plan': {}, 'execution_options': {}, 'tool_results': [], 'tools_used': [],
                          'errors': [], 'status': 'running', 'answer': '', 'iterations': 0, 'answer_attempts': 0, 'answer_status': 'not_generated',
                          'draft': '', 'evidence': {}, 'answer_feedback': '', 'insights': [], 'insight_errors': []},
                         config={'recursion_limit': 20})
    return {**{k: state[k] for k in ('dataset_id', 'dataset_name', 'question', 'plan', 'execution_options', 'tool_results',
                                    'tools_used', 'errors', 'status', 'answer', 'iterations', 'answer_status', 'answer_attempts', 'insights', 'insight_errors')},
            'execution_time_seconds': round(time.perf_counter() - start, 2)}


def run_dataset_exploration(dataset_id: str, budget=24, insight_limit=20):
    snapshot = load_dataset(dataset_id)
    return run_exploration(dataset_id, snapshot, profile_dataset, run_analysis, budget, insight_limit)
