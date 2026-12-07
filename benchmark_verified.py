"""Compare the experimental verifier against the existing development suite."""
import json
import time
from collections import Counter
from pathlib import Path
from benchmark_planner import cases, signature
from backend.agent.hybrid_planner import generate_verified_plan


def main():
    results = []
    for domain, category, context, question, expected in cases():
        start = time.perf_counter()
        actual = None
        error = None
        try:
            actual = generate_verified_plan(question, context)
            outcome = 'pass' if signature(actual) == signature(expected) else 'mismatch'
        except Exception as exc:
            outcome, error = 'error', str(exc)
        results.append(dict(domain=domain, category=category, question=question,
                            expected=expected.model_dump(), actual=actual.model_dump() if actual else None,
                            outcome=outcome, error=error, seconds=time.perf_counter()-start))
    counts = Counter(r['outcome'] for r in results)
    print(dict(counts))
    print(f'Exact plan accuracy: {counts["pass"]/len(results):.2%}')
    for category in sorted({r['category'] for r in results}):
        print(category, dict(Counter(r['outcome'] for r in results if r['category']==category)))
    Path('verified_benchmark_results.json').write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
