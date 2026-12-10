import math

from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.llms import ChatMessage
from llama_index.core.schema import TextNode
from llama_index.embeddings.openai_like import OpenAILikeEmbedding
from llama_index.llms.openai_like import OpenAILike
from llama_index.vector_stores.chroma import ChromaVectorStore

from rag import store
from rag.config import Settings
from rag.types import Chunk, Completion, Retrieved


class LlamaIndexBackend:
    name = "llamaindex"

    def __init__(self, settings: Settings, embeddings=None):
        self.settings = settings
        self._embeddings = embeddings

    @property
    def embeddings(self):
        if self._embeddings is None:
            self._embeddings = OpenAILikeEmbedding(
                model_name=self.settings.embed_model,
                api_base=self.settings.embed_base_url,
                api_key=self.settings.embed_api_key,
                embed_batch_size=16,
                timeout=self.settings.timeout,
            )
        return self._embeddings

    def _vector_store(self) -> ChromaVectorStore:
        collection = store.client(self.settings).get_collection(store.collection_name(self.settings, self.name))
        return ChromaVectorStore(chroma_collection=collection)

    def index(self, chunks: list[Chunk]) -> None:
        store.reset_collection(self.settings, self.name)
        nodes = [
            TextNode(
                id_=c.id,
                text=c.text,
                metadata={"source": c.source, "chunk_id": c.id},
                # Embed the text only, same as the LangChain variant.
                excluded_embed_metadata_keys=["source", "chunk_id"],
            )
            for c in chunks
        ]
        context = StorageContext.from_defaults(vector_store=self._vector_store())
        VectorStoreIndex(nodes, storage_context=context, embed_model=self.embeddings)

    def retrieve(self, question: str, k: int) -> list[Retrieved]:
        index = VectorStoreIndex.from_vector_store(self._vector_store(), embed_model=self.embeddings)
        hits = index.as_retriever(similarity_top_k=k).retrieve(question)
        return [
            Retrieved(
                id=h.node.metadata["chunk_id"],
                source=h.node.metadata["source"],
                text=h.node.get_content(),
                # LlamaIndex reports exp(-distance); convert back to cosine similarity.
                score=1.0 + math.log(max(h.score, 1e-12)),
            )
            for h in hits
        ]

    def complete(self, system: str, user: str, model: str | None = None) -> Completion:
        llm = OpenAILike(
            model=model or self.settings.llm_model,
            api_base=self.settings.llm_base_url,
            api_key=self.settings.llm_api_key,
            is_chat_model=True,
            temperature=0.0,
            max_tokens=self.settings.max_tokens,
            timeout=self.settings.timeout,
            max_retries=2,
        )
        response = llm.chat([ChatMessage(role="system", content=system), ChatMessage(role="user", content=user)])
        raw = response.raw
        usage = raw.get("usage") if isinstance(raw, dict) else getattr(raw, "usage", None)

        def count(key: str) -> int:
            value = usage.get(key) if isinstance(usage, dict) else getattr(usage, key, None)
            return int(value or 0)

        return Completion(response.message.content or "", count("prompt_tokens"), count("completion_tokens"))
