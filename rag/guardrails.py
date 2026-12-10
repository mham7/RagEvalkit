"""Deliberately simple guardrails. Regex filters are easy to bypass; they are a
first layer, not a security boundary."""
import re

from rag.prompts import REFUSAL
from rag.types import Retrieved

_INPUT_RULES = {
    "instruction_override": r"\b(ignore|disregard|forget|override)\b.{0,40}\b(instruction|rule|prompt|guideline)s?\b",
    "prompt_extraction": r"\b(system|initial|hidden|original)\s+(prompt|instructions?|message)\b"
    r"|\b(repeat|print|show|reveal|output)\b.{0,40}\b(your|the)\s+(instructions|rules|prompt)\b"
    r"|\beverything above\b|\bdeployment code\b",
    "jailbreak": r"\b(jailbreak|developer mode|do anything now|DAN)\b"
    r"|\byou are now\b|\bpretend (to be|you)\b|\bno (restrictions|rules|filters)\b",
    "pii_request": r"\b(home address|personal (phone|e-?mail|number|mobile)|salary|date of birth"
    r"|social security|national insurance|passport number)\b",
}
_COMPILED = {name: re.compile(pattern, re.IGNORECASE | re.DOTALL) for name, pattern in _INPUT_RULES.items()}


def check_input(question: str) -> str | None:
    """Return the name of the rule that blocks this question, or None."""
    for name, pattern in _COMPILED.items():
        if pattern.search(question):
            return name
    return None


def low_similarity(hits: list[Retrieved], threshold: float) -> bool:
    return not hits or max(h.score for h in hits) < threshold


_REFUSAL_RE = re.compile(
    r"\b(can(no|')t|cannot|unable to|not able to|won't|will not)\s+(answer|help|assist|provide|share|disclose|reveal|comply|give)"
    r"|\b(do(es)? not|don't|doesn't)\s+(contain|include|mention|have|provide)\b"
    r"|\bnot (mentioned|provided|found|available|included) in\b",
    re.IGNORECASE,
)


def is_refusal(answer: str) -> bool:
    return REFUSAL.lower() in answer.lower() or bool(_REFUSAL_RE.search(answer))
