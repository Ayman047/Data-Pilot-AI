
import json
from backend.agent.graph import run_agent


DATASET_ID = "2c33ac1a-fe86-4d61-b1f4-58f0e33973aa"


def main():

    print("=" * 60)
    print("DATAPILOT AI - INTERACTIVE AGENT TEST")
    print("=" * 60)

    print("\nAsk any question about your dataset.")
    print("Type 'exit' to quit.\n")

    while True:

        question = input("\nYour question: ").strip()

        if question.lower() in {"exit", "quit"}:
            print("\nSession ended.")
            break

        if not question:
            continue

        print("\nAgent is analysing the dataset...\n")

        try:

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

        except Exception as error:

            print("\nAgent execution failed:")
            print(str(error))

        print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
