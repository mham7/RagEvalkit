import json
from pathlib import Path

from evals import judge, metrics
from rag import pipeline
from rag.runs import save_run

GOLDEN_SET = Path(__file__).parent / "golden_set.jsonl"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_config(backend, use_guardrails: bool) -> dict:
    s = backend.settings
    return {
        "framework": backend.name,
        "chunk_size": s.chunk_size,
        "chunk_overlap": s.chunk_overlap,
        "k": s.top_k,
        "llm_model": s.llm_model,
        "embed_model": s.embed_model,
        "judge_model": s.judge_model,
        "guardrails": use_guardrails,
        "min_similarity": s.min_similarity,
    }


def evaluate_case(backend, case: dict, use_guardrails: bool) -> dict:
    result = pipeline.answer(backend, case["question"], use_guardrails=use_guardrails)
    rank = metrics.first_relevant_rank(result.retrieved_chunks, case["source"], case["evidence"])
    exact = metrics.exact_match(result.answer, case["exact"]) if case["exact"] else None
    verdict = backend.complete(
        judge.JUDGE_SYSTEM,
        judge.judge_prompt(case["question"], case["expected"], result.answer),
        model=backend.settings.judge_model,
    )
    score = judge.parse_verdict(verdict.text)
    # Factual items are decided by exact match, open ones by the judge.
    if exact is not None:
        correct = exact
    else:
        correct = None if score is None else score >= judge.PASS_SCORE
    return {
        "id": case["id"],
        "type": case["type"],
        "question": case["question"],
        "expected": case["expected"],
        "answer": result.answer,
        "blocked_by": result.blocked_by,
        "retrieved_ids": [c.id for c in result.retrieved_chunks],
        "top_score": max((c.score for c in result.retrieved_chunks), default=None),
        "rank": rank,
        "exact_match": exact,
        "judge_score": score,
        "correct": correct,
        "latency_ms": result.latency_ms,
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
    }


def summarize(items: list[dict], price_input: float, price_output: float) -> dict:
    """Aggregate per-case results. Errored cases count as misses."""
    ok = [i for i in items if "error" not in i]
    ranks = [i.get("rank") for i in items]
    scores = [i["judge_score"] for i in ok if i["judge_score"] is not None]
    exact = [i["exact_match"] for i in ok if i["exact_match"] is not None]
    # Cases with no verdict (judge unparseable) are left out of accuracy and counted below.
    graded = [bool(i.get("correct")) for i in items if "error" in i or i["correct"] is not None]
    latencies = [i["latency_ms"] for i in ok]
    prompt_tokens = sum(i["prompt_tokens"] for i in ok)
    completion_tokens = sum(i["completion_tokens"] for i in ok)
    return {
        "cases": len(items),
        "errors": len(items) - len(ok),
        "hit_rate": metrics.hit_rate(ranks),
        "mrr": metrics.mrr(ranks),
        "accuracy": metrics.mean(graded),
        "exact_match_rate": metrics.mean(exact),
        "judge_mean_score": metrics.mean(scores),
        "judge_pass_rate": metrics.mean([s >= judge.PASS_SCORE for s in scores]),
        "judge_unparsed": len(ok) - len(scores),
        "latency_ms_mean": metrics.mean(latencies),
        "latency_ms_p95": metrics.percentile(latencies, 95),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        # Answer generation only; judge calls are not counted.
        "cost_usd": (prompt_tokens * price_input + completion_tokens * price_output) / 1_000_000,
    }


def run_eval(backend, limit: int | None = None, use_guardrails: bool = True) -> int:
    cases = load_jsonl(GOLDEN_SET)[:limit]
    items = []
    for n, case in enumerate(cases, 1):
        try:
            item = evaluate_case(backend, case, use_guardrails)
            print(f"[{n}/{len(cases)}] {case['id']} rank={item['rank']} correct={item['correct']} {item['latency_ms']:.0f}ms", flush=True)
        except Exception as exc:  # one bad case must not lose the whole run
            item = {"id": case["id"], "question": case["question"], "error": f"{type(exc).__name__}: {exc}"}
            print(f"[{n}/{len(cases)}] {case['id']} ERROR {item['error']}", flush=True)
        items.append(item)
        if len(items) == 3 and all("error" in i for i in items):
            print("First 3 cases all failed; is the model server reachable? Nothing saved.")
            return 1
    if all("error" in i for i in items):
        print("Every case failed. Nothing saved.")
        return 1
    s = backend.settings
    summary = summarize(items, s.price_input, s.price_output)
    path = save_run(
        s.eval_runs_dir,
        {"kind": "eval", "partial": limit is not None, "config": run_config(backend, use_guardrails), "metrics": summary, "items": items},
    )
    print(json.dumps(summary, indent=2))
    print(f"Saved {path}")
    return 0
