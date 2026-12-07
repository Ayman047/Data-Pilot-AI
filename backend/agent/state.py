
from typing import Annotated, Any

from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage

from langgraph.graph.message import add_messages


class AgentState(TypedDict):

    # Dataset information

    dataset_id: str

    dataset_name: str

    dataset_context: dict[str, Any]


    # User input

    question: str


    # Conversation messages

    messages: Annotated[
        list[BaseMessage],
        add_messages
    ]


    # Analytical execution

    tool_results: list[dict[str, Any]]

    tools_used: list[str]

    iterations: int

    max_iterations: int


    # Final response

    answer: str

    status: str


    # Error tracking

    errors: list[str]
