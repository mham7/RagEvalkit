"""Chunking for both frameworks. Size and overlap are in characters for both,
so the two splitters can be compared on equal settings."""
from langchain_text_splitters import RecursiveCharacterTextSplitter
from llama_index.core.node_parser import SentenceSplitter

from ingest.loader import Document
from rag.types import Chunk


def split_text(text: str, size: int, overlap: int, framework: str) -> list[str]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError(f"Need size > 0 and 0 <= overlap < size (got size={size}, overlap={overlap})")
    if framework == "llamaindex":
        # tokenizer=list makes every character one "token".
        splitter = SentenceSplitter(chunk_size=size, chunk_overlap=overlap, tokenizer=list)
    elif framework == "langchain":
        splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    else:
        raise ValueError(f"Unknown framework: {framework}")
    return [piece for piece in splitter.split_text(text) if piece.strip()]


def chunk_documents(docs: list[Document], size: int, overlap: int, framework: str) -> list[Chunk]:
    return [
        Chunk(id=f"{doc.source}#{i}", source=doc.source, text=piece)
        for doc in docs
        for i, piece in enumerate(split_text(doc.text, size, overlap, framework))
    ]
