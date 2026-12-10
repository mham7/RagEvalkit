import pytest

from evals import judge, metrics
from evals.runner import GOLDEN_SET, load_jsonl, summarize
from ingest.loader import load_documents
from rag.config import ROOT
from rag.types import Chunk


def test_hit_rate_and_mrr():
    ranks = [1, 2, None, 4]
    assert metrics.hit_rate(ranks) == 0.75
    assert metrics.mrr(ranks) == pytest.approx((1 + 0.5 + 0.25) / 4)


def test_empty_inputs():
    assert metrics.hit_rate([]) == 0.0
    assert metrics.mrr([]) == 0.0
    assert metrics.mean([]) is None


def test_first_relevant_rank_needs_source_and_evidence():
    chunks = [
        Chunk("a", "other.md", "cost 12 dollars"),
        Chunk("b", "guide.md", "unrelated"),
        Chunk("c", "guide.md", "Tickets  cost 12\ndollars"),
    ]
    assert metrics.first_relevant_rank(chunks, "guide.md", "cost 12 dollars") == 3
    assert metrics.first_relevant_rank(chunks, "guide.md", "cost 99") is None


@pytest.mark.parametrize(
    "answer,required,expected",
    [
        ("It was founded in 1962.", ["1962"], True),
        ("The resolving power is 48,000 [1].", ["48000"], True),
        ("It costs 12 dollars.", ["12"], True),
        ("It was built in 2012.", ["12"], False),
        ("The mirror is 12.5 m.", ["12"], False),
        ("See passage [8].", ["8"], False),
        ("Closed Mondays and Tuesdays", ["Monday", "Tuesday"], True),
        ("Closed Mondays", ["Monday", "Tuesday"], False),
        ("Every two years", ["24 months|two years"], True),
    ],
)
def test_exact_match(answer, required, expected):
    assert metrics.exact_match(answer, required) is expected


def test_percentile():
    assert metrics.percentile(list(range(1, 101)), 95) == 95
    assert metrics.percentile([7.0], 95) == 7.0


@pytest.mark.parametrize(
    "text,score",
    [
        ('{"reasoning": "ok", "score": 5}', 5),
        ('Sure!\n```json\n{"reasoning": "x", "score": 2}\n```', 2),
        ('{"score": 9}', None),
        ('{"score": "5"}', None),
        ("five out of five", None),
    ],
)
def test_parse_verdict(text, score):
    assert judge.parse_verdict(text) == score


def _item(**overrides):
    base = {"rank": 1, "judge_score": 5, "exact_match": True, "correct": True,
            "latency_ms": 100.0, "prompt_tokens": 1000, "completion_tokens": 100}
    return {**base, **overrides}


def test_summarize_counts_errors_as_misses_and_prices_tokens():
    items = [_item(), _item(rank=None, correct=False, exact_match=False, judge_score=1), {"id": "x", "error": "boom"}]
    summary = summarize(items, price_input=1.0, price_output=10.0)
    assert summary["errors"] == 1
    assert summary["hit_rate"] == pytest.approx(1 / 3)
    assert summary["accuracy"] == pytest.approx(1 / 3)
    assert summary["cost_usd"] == pytest.approx((2000 * 1 + 200 * 10) / 1_000_000)


def test_golden_set_evidence_exists_in_docs():
    docs = {d.source: metrics.normalize(d.text) for d in load_documents(ROOT / "data" / "docs")}
    cases = load_jsonl(GOLDEN_SET)
    assert len(cases) == 30
    for case in cases:
        assert metrics.normalize(case["evidence"]) in docs[case["source"]], case["id"]
