
import json

from backend.agent.graph import run_agent


DATASET_ID = "2c33ac1a-fe86-4d61-b1f4-58f0e33973aa"


question = "Which Columns contain missing values?"


print("\n" + "=" * 60)
print("DATAPILOT AI - FIRST AGENT TEST")
print("=" * 60)

print("\nQuestion:", question)
print("\nAgent is analysing the dataset...\n")


result = run_agent(
    dataset_id=DATASET_ID,
    question=question
)


print("=" * 60)
print("AGENT RESPONSE")
print("=" * 60)

print("\nAnswer:")
print(result["answer"])

print("\nStatus:", result["status"])

print("Dataset:", result["dataset_name"])

print("Tools used:", result["tools_used"])

print("Iterations:", result["iterations"])

print(
    "Execution time:",
    result["execution_time_seconds"],
    "seconds"
)

print("\nAnalytical results:")

print(
    json.dumps(
        result["tool_results"],
        indent=2,
        ensure_ascii=False
    )
)

print("\nErrors:", result["errors"])


# Verify actual analytical execution

statistics = [
    item
    for item in result["tool_results"]
    if (
        item["tool"] == "descriptive_statistics"
        and item["parameters"].get("column") == "salary"
    )
]

assert statistics, (
    "Agent did not execute salary statistics"
)

assert statistics[0]["result"]["mean"] == 121500

assert result["answer"].strip(), (
    "Agent returned an empty answer"
)

assert result["status"] == "success", (
    "Agent did not complete successfully"
)

print("\n" + "=" * 60)
print("FIRST AGENT TEST PASSED")
print("=" * 60)
