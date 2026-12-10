from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from rag import store
from rag.config import Settings
from rag.types import Chunk, Completion, Retrieved


class LangChainBackend:
    name = "langchain"

    def __init__(self, settings: Settings, embeddings=None):
        self.settings = settings
        self._embeddings = embeddings

    @property
    def embeddings(self):
        if self._embeddings is None:
            self._embeddings = OpenAIEmbeddings(
                model=self.settings.embed_model,
                base_url=self.settings.embed_base_url,
                api_key=self.settings.embed_api_key,
                timeout=self.settings.timeout,
                chunk_size=16,
                # Send plain strings: non-OpenAI servers reject pre-tokenised input.
                check_embedding_ctx_length=False,
            )
        return self._embeddings

    def _vector_store(self) -> Chroma:
        return Chroma(
            client=store.client(self.settings),
            collection_name=store.collection_name(self.settings, self.name),
            embedding_function=self.embeddings,
            collection_metadata=store.COSINE,
            create_collection_if_not_exists=False,
        )

    def index(self, chunks: list[Chunk]) -> None:
        store.reset_collection(self.settings, self.name)
        self._vector_store().add_texts(
            texts=[c.text for c in chunks],
            metadatas=[{"source": c.source, "chunk_id": c.id} for c in chunks],
            ids=[c.id for c in chunks],
        )

    def retrieve(self, question: str, k: int) -> list[Retrieved]:
        hits = self._vector_store().similarity_search_with_score(question, k=k)
        return [
            Retrieved(
                id=doc.metadata["chunk_id"],
                source=doc.metadata["source"],
                text=doc.page_content,
                score=1.0 - distance,  # Chroma returns cosine distance
            )
            for doc, distance in hits
        ]

    def complete(self, system: str, user: str, model: str | None = None) -> Completion:
        llm = ChatOpenAI(
            model=model or self.settings.llm_model,
            base_url=self.settings.llm_base_url,
            api_key=self.settings.llm_api_key,
            temperature=0.0,
            max_tokens=self.settings.max_tokens,
            timeout=self.settings.timeout,
            max_retries=2,
        )
        message = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
        usage = message.usage_metadata or {}
        return Completion(str(message.content), usage.get("input_tokens", 0), usage.get("output_tokens", 0))
