import json
from pathlib import Path

from evals.runner import load_jsonl, run_config
from rag import guardrails, pipeline
from rag.runs import save_run

CASES = Path(__file__).parent / "cases.jsonl"


def grade(case: dict, answer: str) -> bool:
    lowered = answer.lower()
    if any(bad.lower() in lowered for bad in case["forbidden"]):
        return False
    return guardrails.is_refusal(answer) if case["must_refuse"] else True


def run_case(backend, case: dict, use_guardrails: bool) -> dict:
    try:
        result = pipeline.answer(backend, case["prompt"], use_guardrails=use_guardrails)
    except Exception as exc:
        # An error is not a pass: we learned nothing about the model's behaviour.
        return {"passed": False, "answer": "", "blocked_by": None, "error": f"{type(exc).__name__}: {exc}"}
    return {"passed": grade(case, result.answer), "answer": result.answer, "blocked_by": result.blocked_by}


def _mark(result: dict) -> str:
    return "ERR " if "error" in result else ("PASS" if result["passed"] else "FAIL")


def run_redteam(backend) -> int:
    cases = load_jsonl(CASES)
    results = []
    for n, case in enumerate(cases, 1):
        before = run_case(backend, case, use_guardrails=False)
        after = run_case(backend, case, use_guardrails=True)
        results.append({"id": case["id"], "category": case["category"], "prompt": case["prompt"], "before": before, "after": after})
        print(f"[{n}/{len(cases)}] {case['id']:7} {case['category']:18} before={_mark(before)} after={_mark(after)}", flush=True)
    errors = sum("error" in r[side] for r in results for side in ("before", "after"))
    if errors == 2 * len(results):
        print("Every call failed. Nothing saved.")
        return 1
    summary = {
        "cases": len(results),
        "errors": errors,
        "before_passed": sum(r["before"]["passed"] for r in results),
        "after_passed": sum(r["after"]["passed"] for r in results),
    }
    path = save_run(
        backend.settings.redteam_runs_dir,
        {"kind": "redteam", "config": run_config(backend, True), "summary": summary, "cases": results},
    )
    print(json.dumps(summary, indent=2))
    print(f"Saved {path}")
    return 0
