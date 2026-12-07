
import time

from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langchain_core.messages import ToolMessage

from backend.agent.state import AgentState

from backend.agent.nodes import (
    load_context,
    call_model,
    execute_tools,
    finalize_answer
)


# ============================================================
# AGENT CONFIGURATION
# ============================================================

DEFAULT_MAX_ITERATIONS = 5

MAX_QUESTION_LENGTH = 2000


# ============================================================
# CONDITIONAL ROUTING
# ============================================================

def route_after_model(state: AgentState):

    last_message = state["messages"][-1]

    tool_calls = getattr(
        last_message,
        "tool_calls",
        []
    )

    if not tool_calls:

        return "finalize_answer"

    if state["iterations"] >= state["max_iterations"]:

        return "execution_limit"

    return "execute_tools"


# ============================================================
# EXECUTION LIMIT HANDLER
# ============================================================

def execution_limit(state: AgentState):

    last_message = state["messages"][-1]

    message = (
        "Maximum agent iterations reached. "
        "No additional analytical tools were executed."
    )

    tool_messages = []

    for tool_call in last_message.tool_calls:

        tool_messages.append(
            ToolMessage(
                content=message,
                tool_call_id=tool_call["id"],
                name=tool_call["name"],
                status="error"
            )
        )

    return {
        "messages": tool_messages,
        "errors": [
            *state["errors"],
            message
        ],
        "status": "incomplete"
    }


# ============================================================
# BUILD LANGGRAPH WORKFLOW
# ============================================================

def build_agent():

    workflow = StateGraph(AgentState)

    # Register nodes

    workflow.add_node(
        "load_context",
        load_context
    )

    workflow.add_node(
        "call_model",
        call_model
    )

    workflow.add_node(
        "execute_tools",
        execute_tools
    )

    workflow.add_node(
        "finalize_answer",
        finalize_answer
    )

    workflow.add_node(
        "execution_limit",
        execution_limit
    )

    # Entry point

    workflow.add_edge(
        START,
        "load_context"
    )

    workflow.add_edge(
        "load_context",
        "call_model"
    )

    # Dynamic routing

    workflow.add_conditional_edges(
        "call_model",
        route_after_model,
        {
            "execute_tools": "execute_tools",
            "finalize_answer": "finalize_answer",
            "execution_limit": "execution_limit"
        }
    )

    # Return tool results to the LLM

    workflow.add_edge(
        "execute_tools",
        "call_model"
    )

    # Handle execution limits

    workflow.add_edge(
        "execution_limit",
        "finalize_answer"
    )

    # Finish execution

    workflow.add_edge(
        "finalize_answer",
        END
    )

    return workflow.compile()


# Compile the graph once

agent = build_agent()


# ============================================================
# PUBLIC AGENT EXECUTION FUNCTION
# ============================================================

def run_agent(
    dataset_id: str,
    question: str,
    max_iterations: int = DEFAULT_MAX_ITERATIONS
):

    if not isinstance(question, str):

        raise ValueError(
            "Question must be a string"
        )

    question = question.strip()

    if not question:

        raise ValueError(
            "Question cannot be empty"
        )

    if len(question) > MAX_QUESTION_LENGTH:

        raise ValueError(
            "Question exceeds maximum allowed length"
        )

    if (
        type(max_iterations) is not int
        or not 2 <= max_iterations <= 10
    ):

        raise ValueError(
            "Max iterations must be between 2 and 10"
        )

    start_time = time.perf_counter()

    initial_state: AgentState = {
        "dataset_id": dataset_id,
        "dataset_name": "",
        "dataset_context": {},
        "question": question,
        "messages": [],
        "tool_results": [],
        "tools_used": [],
        "iterations": 0,
        "max_iterations": max_iterations,
        "answer": "",
        "status": "running",
        "errors": []
    }

    final_state = agent.invoke(
        initial_state,
        config={
            "recursion_limit": (
                max_iterations * 2 + 10
            )
        }
    )

    execution_time = round(
        time.perf_counter() - start_time,
        2
    )

    return {
        "status": final_state["status"],
        "dataset_id": dataset_id,
        "dataset_name": final_state["dataset_name"],
        "question": question,
        "answer": final_state["answer"],
        "tools_used": final_state["tools_used"],
        "tool_results": final_state["tool_results"],
        "iterations": final_state["iterations"],
        "execution_time_seconds": execution_time,
        "errors": final_state["errors"]
    }
