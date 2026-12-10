"""Pure functions, no I/O, so they are easy to test."""
import math
import re

from rag.types import Chunk


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # 48,000 -> 48000
    return " ".join(text.split())


def is_relevant(chunk: Chunk, source: str, evidence: str) -> bool:
    """Relevance is by source file + evidence text, so it holds for any chunk size."""
    return chunk.source == source and normalize(evidence) in normalize(chunk.text)


def first_relevant_rank(chunks: list[Chunk], source: str, evidence: str) -> int | None:
    for rank, chunk in enumerate(chunks, 1):
        if is_relevant(chunk, source, evidence):
            return rank
    return None


def hit_rate(ranks: list[int | None]) -> float:
    return sum(r is not None for r in ranks) / len(ranks) if ranks else 0.0


def mrr(ranks: list[int | None]) -> float:
    return sum(1 / r for r in ranks if r) / len(ranks) if ranks else 0.0


def exact_match(answer: str, required: list[str]) -> bool:
    """Every required item must appear as a whole token; 'a|b' accepts either."""
    haystack = normalize(re.sub(r"\[[\d,\s]+\]", " ", answer))  # drop [1] citation markers
    return all(
        any(
            re.search(rf"(?<![\w.]){re.escape(normalize(option))}s?(?!\w|\.\d)", haystack)
            for option in item.split("|")
        )
        for item in required
    )


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(1, math.ceil(len(ordered) * pct / 100)) - 1]


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None
