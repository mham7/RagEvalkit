"""All configuration comes from environment variables (see .env.example)."""
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAMEWORKS = ("llamaindex", "langchain")


def _env(name: str, default: str) -> str:
    # Blank values count as unset, so `EMBED_BASE_URL=` in .env falls back to the default.
    return os.environ.get(name, "").strip() or default


@dataclass(frozen=True)
class Settings:
    llm_base_url: str = field(default_factory=lambda: _env("LLM_BASE_URL", "http://localhost:11434/v1"))
    llm_api_key: str = field(default_factory=lambda: _env("LLM_API_KEY", "ollama"), repr=False)
    llm_model: str = field(default_factory=lambda: _env("LLM_MODEL", "llama3.2:1b"))
    embed_base_url: str = field(default_factory=lambda: _env("EMBED_BASE_URL", _env("LLM_BASE_URL", "http://localhost:11434/v1")))
    embed_api_key: str = field(default_factory=lambda: _env("EMBED_API_KEY", _env("LLM_API_KEY", "ollama")), repr=False)
    embed_model: str = field(default_factory=lambda: _env("EMBED_MODEL", "nomic-embed-text"))
    judge_model: str = field(default_factory=lambda: _env("JUDGE_MODEL", _env("LLM_MODEL", "llama3.2:1b")))
    chunk_size: int = field(default_factory=lambda: int(_env("CHUNK_SIZE", "800")))
    chunk_overlap: int = field(default_factory=lambda: int(_env("CHUNK_OVERLAP", "100")))
    top_k: int = field(default_factory=lambda: int(_env("TOP_K", "4")))
    min_similarity: float = field(default_factory=lambda: float(_env("MIN_SIMILARITY", "0.52")))
    max_tokens: int = field(default_factory=lambda: int(_env("LLM_MAX_TOKENS", "300")))
    timeout: float = field(default_factory=lambda: float(_env("LLM_TIMEOUT", "300")))
    price_input: float = field(default_factory=lambda: float(_env("PRICE_INPUT_PER_1M", "0")))
    price_output: float = field(default_factory=lambda: float(_env("PRICE_OUTPUT_PER_1M", "0")))
    docs_dir: Path = field(default_factory=lambda: Path(_env("DOCS_DIR", str(ROOT / "data" / "docs"))))
    chroma_dir: Path = field(default_factory=lambda: Path(_env("CHROMA_DIR", str(ROOT / "chroma"))))
    eval_runs_dir: Path = field(default_factory=lambda: Path(_env("EVAL_RUNS_DIR", str(ROOT / "evals" / "runs"))))
    redteam_runs_dir: Path = field(default_factory=lambda: Path(_env("REDTEAM_RUNS_DIR", str(ROOT / "redteam" / "runs"))))
