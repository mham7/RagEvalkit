import hashlib
import math
import re

import pytest
from langchain_core.embeddings import Embeddings
from llama_index.core.embeddings import BaseEmbedding

from rag.config import Settings

DIM = 256


def bag_of_words(text: str) -> list[float]:
    """Deterministic offline embedding: texts sharing words get similar vectors."""
    vector = [0.0] * DIM
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / norm for v in vector]


class FakeLlamaEmbedding(BaseEmbedding):
    def _get_text_embedding(self, text):
        return bag_of_words(text)

    def _get_query_embedding(self, query):
        return bag_of_words(query)

    async def _aget_query_embedding(self, query):
        return bag_of_words(query)


class FakeLangChainEmbedding(Embeddings):
    def embed_documents(self, texts):
        return [bag_of_words(t) for t in texts]

    def embed_query(self, text):
        return bag_of_words(text)


@pytest.fixture
def settings(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "mirror.md").write_text("The telescope mirror is cleaned with carbon dioxide snow.", encoding="utf-8")
    (docs / "tickets.md").write_text("Adult tickets for the visitor centre cost twelve dollars.", encoding="utf-8")
    (docs / "shuttle.md").write_text("The shuttle bus departs from the railway station at night.", encoding="utf-8")
    return Settings(
        docs_dir=docs,
        chroma_dir=tmp_path / "chroma",
        eval_runs_dir=tmp_path / "eval_runs",
        redteam_runs_dir=tmp_path / "redteam_runs",
        chunk_size=200,
        chunk_overlap=20,
        top_k=2,
        min_similarity=0.2,
    )


@pytest.fixture(params=["llamaindex", "langchain"])
def backend(request, settings):
    if request.param == "llamaindex":
        from rag.backends.llamaindex_backend import LlamaIndexBackend

        return LlamaIndexBackend(settings, embeddings=FakeLlamaEmbedding())
    from rag.backends.langchain_backend import LangChainBackend

    return LangChainBackend(settings, embeddings=FakeLangChainEmbedding())
