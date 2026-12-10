import hashlib

import chromadb
from chromadb.config import Settings as ChromaSettings

from rag.config import Settings

COSINE = {"hnsw:space": "cosine"}


class NotIngestedError(RuntimeError):
    pass


def client(settings: Settings):
    return chromadb.PersistentClient(path=str(settings.chroma_dir), settings=ChromaSettings(anonymized_telemetry=False))


def collection_name(settings: Settings, framework: str) -> str:
    # One collection per (framework, chunking, embedding model) so configs never mix.
    digest = hashlib.sha1(settings.embed_model.encode()).hexdigest()[:8]
    return f"{framework}-{settings.chunk_size}-{settings.chunk_overlap}-{digest}"


def chunk_count(settings: Settings, framework: str) -> int:
    name = collection_name(settings, framework)
    db = client(settings)
    if name not in [c.name for c in db.list_collections()]:
        return 0
    return db.get_collection(name).count()


def reset_collection(settings: Settings, framework: str) -> None:
    name = collection_name(settings, framework)
    db = client(settings)
    if name in [c.name for c in db.list_collections()]:
        db.delete_collection(name)
    db.create_collection(name, metadata=COSINE)
