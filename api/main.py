import logging
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from rag import pipeline, store
from rag.config import FRAMEWORKS, ROOT, Settings
from rag.runs import load_runs

log = logging.getLogger("rag.api")
app = FastAPI(title="rag-eval-kit")


def get_settings() -> Settings:
    return Settings()


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    framework: Literal["llamaindex", "langchain"] = "llamaindex"
    k: int | None = Field(default=None, ge=1, le=20)


class ChunkOut(BaseModel):
    id: str
    source: str
    text: str
    score: float


class TokenUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class QueryResponse(BaseModel):
    answer: str
    cited_chunks: list[ChunkOut]
    retrieved_chunks: list[ChunkOut]
    latency_ms: float
    token_usage: TokenUsage
    blocked_by: str | None


@app.post("/query", response_model=QueryResponse)
def query(body: QueryRequest, settings: Settings = Depends(get_settings)):
    # Guardrails are always on here; only the CLI can turn them off.
    try:
        backend = pipeline.get_backend(body.framework, settings)
        return pipeline.answer(backend, body.question, k=body.k).to_dict()
    except store.NotIngestedError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        log.exception("query failed")
        raise HTTPException(502, "The model server request failed. Check the API logs.") from exc


@app.get("/health")
def health(settings: Settings = Depends(get_settings)):
    counts = {f: store.chunk_count(settings, f) for f in FRAMEWORKS}
    return {"status": "ok", "chunks": counts, "llm_model": settings.llm_model, "embed_model": settings.embed_model}


@app.get("/runs")
def runs(settings: Settings = Depends(get_settings)):
    # Per-question detail stays in the JSON files; the dashboard only needs summaries.
    evals = [{k: v for k, v in run.items() if k != "items"} for run in load_runs(settings.eval_runs_dir)]
    return {"eval": evals, "redteam": load_runs(settings.redteam_runs_dir)}


# The built dashboard, when present (Docker image). Mounted last so API routes win.
_dist = ROOT / "dashboard" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="dashboard")
