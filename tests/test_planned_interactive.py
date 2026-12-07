import json
from backend.agent.planned_graph import run_planned_agent

if __name__ == '__main__':
    dataset_id = input('Dataset ID: ').strip()
    while True:
        question = input('\nQuestion (exit to quit): ').strip()
        if question.lower() in ('exit', 'quit'):
            break
        if not question:
            continue
        try:
            print(json.dumps(run_planned_agent(dataset_id, question), indent=2, ensure_ascii=False))
        except Exception as exc:
            print(f'{type(exc).__name__}: {exc}')

