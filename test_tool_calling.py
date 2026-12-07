
import time

from langchain_ollama import ChatOllama
from langchain_core.tools import tool


# Define test tools

@tool
def calculate_sum(a: int, b: int) -> int:
    """Calculate the sum of two integers."""

    return a + b


@tool
def calculate_average(numbers: list[float]) -> float:
    """Calculate the arithmetic mean of a list of numbers."""

    return sum(numbers) / len(numbers)


@tool
def find_maximum(numbers: list[float]) -> float:
    """Find the largest number in a list."""

    return max(numbers)


# Initialize the local LLM

llm = ChatOllama(
    model="qwen3:4b",
    temperature=0,
    reasoning=False
)


# Register tools

tools = [
    calculate_sum,
    calculate_average,
    find_maximum
]

tool_registry = {
    tool.name: tool
    for tool in tools
}

llm_with_tools = llm.bind_tools(tools)


# Test questions

tests = [
    {
        "question": "Use a tool to calculate 45 plus 78.",
        "expected_tool": "calculate_sum",
        "expected_result": 123
    },
    {
        "question": "Use a tool to find the average of 10, 20, 30 and 40.",
        "expected_tool": "calculate_average",
        "expected_result": 25
    },
    {
        "question": "Use a tool to find the largest number among 12, 89, 45 and 67.",
        "expected_tool": "find_maximum",
        "expected_result": 89
    }
]


passed = 0


print("\n" + "=" * 60)
print("DATAPILOT AI - LLM TOOL CALLING TEST")
print("=" * 60)


for index, test in enumerate(tests, start=1):

    print(f"\nTEST {index}")
    print(f"Question: {test['question']}")

    start_time = time.perf_counter()

    response = llm_with_tools.invoke(
        test["question"]
    )

    elapsed = time.perf_counter() - start_time

    print(f"Response time: {elapsed:.2f} seconds")

    if not response.tool_calls:

        print("FAILED: No tool call generated")
        print("Model response:", response.content)

        continue

    tool_call = response.tool_calls[0]

    tool_name = tool_call["name"]
    arguments = tool_call["args"]

    print("Selected tool:", tool_name)
    print("Arguments:", arguments)

    if tool_name != test["expected_tool"]:

        print("FAILED: Incorrect tool selected")

        continue

    try:

        result = tool_registry[tool_name].invoke(
            arguments
        )

        print("Tool result:", result)

        if result == test["expected_result"]:

            passed += 1

            print("PASSED")

        else:

            print("FAILED: Incorrect result")

    except Exception as error:

        print("FAILED:", error)


print("\n" + "=" * 60)
print(f"RESULT: {passed}/{len(tests)} TESTS PASSED")
print("=" * 60)
