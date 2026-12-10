import pytest

from ingest.chunking import chunk_documents, split_text
from ingest.loader import Document, load_documents
from rag.config import FRAMEWORKS, ROOT

TEXT = " ".join(f"Sentence number {i} talks about telescopes." for i in range(60))


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_chunks_respect_size(framework):
    chunks = split_text(TEXT, 200, 40, framework)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_no_sentence_is_lost(framework):
    joined = " ".join(split_text(TEXT, 200, 40, framework))
    assert all(f"number {i} " in joined for i in range(60))


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_overlap_repeats_text(framework):
    with_overlap = sum(map(len, split_text(TEXT, 200, 80, framework)))
    without = sum(map(len, split_text(TEXT, 200, 0, framework)))
    assert with_overlap > without


@pytest.mark.parametrize("size,overlap", [(0, 0), (100, 100), (100, -1)])
def test_invalid_settings_rejected(size, overlap):
    with pytest.raises(ValueError):
        split_text(TEXT, size, overlap, "langchain")


def test_chunk_ids_are_unique_and_keep_source():
    chunks = chunk_documents([Document("a.md", TEXT), Document("b.md", TEXT)], 200, 20, "llamaindex")
    assert len({c.id for c in chunks}) == len(chunks)
    assert {c.source for c in chunks} == {"a.md", "b.md"}


def test_sample_docs_load_including_pdf():
    docs = {d.source: d.text for d in load_documents(ROOT / "data" / "docs")}
    assert "minus 27 degrees" in docs["weather-station.pdf"]


def test_empty_folder_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_documents(tmp_path)
