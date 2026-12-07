
import time

from backend.agent.planner import (
    create_planner_model,
    generate_query_plan
)

from backend.services.storage_service import get_dataset


DATASET_ID = "2c33ac1a-fe86-4d61-b1f4-58f0e33973aa"

metadata = get_dataset(DATASET_ID)
profile = metadata["profile"]

dataset_context = {
    "dataset_name": metadata["name"],
    "rows": profile["rows"],
    "columns": profile["columns"],
    "schema": [
        {
            "name": column["name"],
            "type": column["type"],
            "role": column.get("role", "feature")
        }
        for column in profile["details"]
    ]
}

planner_model = create_planner_model()

print("=" * 60)
print("DATAPILOT AI - QUERY PLANNER TEST")
print("=" * 60)

print("Dataset:", metadata["name"])

print("\nAvailable columns:")

for column in dataset_context["schema"]:
    print(
        f"- {column['name']} "
        f"({column['type']}, {column['role']})"
    )

while True:

    question = input("\nQuestion: ").strip()

    if question.lower() in {"exit", "quit"}:
        break

    if not question:
        continue

    start_time = time.perf_counter()

    try:

        plan = generate_query_plan(
            question=question,
            dataset_context=dataset_context,
            planner_model=planner_model
        )

        print("\nGENERATED QUERY PLAN:")

        print(plan.model_dump_json(indent=2))

    except Exception as error:

        print("\nPLANNER ERROR:", error)

    finally:

        elapsed = time.perf_counter() - start_time

        print(f"\nExecution time: {elapsed:.2f} seconds")
