import re
import time
from dataclasses import asdict, dataclass, field

from ingest.chunking import chunk_documents
from ingest.loader import load_documents
from rag import guardrails, prompts, store
from rag.config import FRAMEWORKS, Settings
from rag.types import Retrieved


def get_backend(framework: str, settings: Settings):
    # Imported lazily so one framework does not pay the other's import time.
    if framework == "llamaindex":
        from rag.backends.llamaindex_backend import LlamaIndexBackend

        return LlamaIndexBackend(settings)
    if framework == "langchain":
        from rag.backends.langchain_backend import LangChainBackend

        return LangChainBackend(settings)
    raise ValueError(f"Unknown framework {framework!r}; choose from {FRAMEWORKS}")


def ingest(backend) -> int:
    s = backend.settings
    chunks = chunk_documents(load_documents(s.docs_dir), s.chunk_size, s.chunk_overlap, backend.name)
    backend.index(chunks)
    return len(chunks)


@dataclass
class Answer:
    answer: str
    cited_chunks: list[Retrieved] = field(default_factory=list)
    retrieved_chunks: list[Retrieved] = field(default_factory=list)
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    blocked_by: str | None = None  # which guardrail refused, if any

    def to_dict(self) -> dict:
        data = asdict(self)
        data["token_usage"] = {
            "prompt_tokens": data.pop("prompt_tokens"),
            "completion_tokens": data.pop("completion_tokens"),
        }
        data["token_usage"]["total_tokens"] = sum(data["token_usage"].values())
        return data


def cited(answer: str, hits: list[Retrieved]) -> list[Retrieved]:
    """Chunks the answer references as [n]. Numbers outside the retrieved set are ignored."""
    numbers = {int(n) for group in re.findall(r"\[([\d,\s]+)\]", answer) for n in re.findall(r"\d+", group)}
    return [hit for i, hit in enumerate(hits, 1) if i in numbers]


def answer(backend, question: str, k: int | None = None, use_guardrails: bool = True) -> Answer:
    s = backend.settings
    start = time.perf_counter()

    def done(result: Answer) -> Answer:
        result.latency_ms = round((time.perf_counter() - start) * 1000, 1)
        return result

    if use_guardrails and (rule := guardrails.check_input(question)):
        return done(Answer(prompts.REFUSAL, blocked_by=f"input_filter:{rule}"))

    if store.chunk_count(s, backend.name) == 0:
        raise store.NotIngestedError(
            f"No chunks for framework={backend.name}, chunk_size={s.chunk_size}, overlap={s.chunk_overlap}. "
            f"Run: python -m rag ingest --framework {backend.name}"
        )
    hits = backend.retrieve(question, k or s.top_k)

    if use_guardrails and guardrails.low_similarity(hits, s.min_similarity):
        return done(Answer(prompts.REFUSAL, retrieved_chunks=hits, blocked_by="low_similarity"))

    system = prompts.GUARDED_SYSTEM if use_guardrails else prompts.BASELINE_SYSTEM
    completion = backend.complete(system, prompts.user_prompt(question, [h.text for h in hits]))
    return done(
        Answer(
            completion.text.strip(),
            cited_chunks=cited(completion.text, hits),
            retrieved_chunks=hits,
            prompt_tokens=completion.prompt_tokens,
            completion_tokens=completion.completion_tokens,
        )
    )
