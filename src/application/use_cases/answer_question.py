import logging
import uuid

from src.application.services.context_builder import ContextBuilder
from src.application.services.retrieval_registry import RetrievalStrategyRegistry
from src.domain.interfaces.services.answer_generator import IAnswerGenerator
from src.domain.interfaces.services.file_storage_service import (
    IFileStorageService,
)
from src.domain.interfaces.services.graph_embedding_service import IEmbeddingService
from src.domain.models.qa import AnswerResponse, SourceReference
from src.domain.models.search import (
    SearchMode,
    RetrievedChunk,
    RetrievedCommunity,
    RetrievedTriple,
)

logger = logging.getLogger(__name__)


class AnswerQuestionUseCase:
    def __init__(
        self,
        embedder: IEmbeddingService,
        registry: RetrievalStrategyRegistry,
        context_builder: ContextBuilder,
        generator: IAnswerGenerator,
        file_storage: IFileStorageService,
    ):
        self.embedder = embedder
        self.registry = registry
        self.context_builder = context_builder
        self.generator = generator
        self.file_storage = file_storage

    async def execute(
        self,
        question: str,
        mode: SearchMode = SearchMode.HYBRID,
        top_k: int = 10,
        system_prompt: str | None = None,
        temperature: float | None = None,
    ) -> AnswerResponse:
        logger.info(
            f"❓ Question: «{question} | mode={mode.value} | top_k={top_k}",
        )

        # 1. Извлечение данных
        query_embedding = await self.embedder.embed_text(question)
        strategy = self.registry.get(mode)
        retrieval_result = await strategy.retrieve(
            query=question,
            query_embedding=query_embedding,
            top_k=top_k,
        )

        # 2. Формирование контекста и генерация ответа
        context_text = self.context_builder.build(retrieval_result)
        answer_text = await self.generator.generate(
            question=question,
            context=context_text,
            system_prompt=system_prompt,
            temperature=temperature,
        )

        # 3. Сборка метаданных об источниках для ответа и оценки (ragas)
        sources = []
        sources.extend(self._map_chunks(retrieval_result.chunks))
        sources.extend(self._map_communities(retrieval_result.communities))
        sources.extend(self._map_triples(retrieval_result.triples))

        return AnswerResponse(
            answer=answer_text,
            retrieved_contexts=[context_text] if context_text != "(контекст не найден)" else [],
            sources=sources,
            search_mode=mode.value,
            context_stats=self.context_builder.get_stats(retrieval_result),
        )

    def _map_chunks(self, chunks: list[RetrievedChunk]) -> list[SourceReference]:
        if not chunks:
            return []

        return [
            SourceReference(
                chunk_id=c.chunk_id,
                filename=c.source_filename,
                chunk_index=c.chunk_index,
                relevance=c.score,
                start_page=c.start_page,
                end_page=c.end_page,
                download_url=self.file_storage.get_download_url(c.source_filename) if c.source_filename else None,
                text=c.text,
            )
            for c in sorted(chunks, key=lambda x: x.score, reverse=True)
        ]

    def _map_communities(self, communities: list[RetrievedCommunity]) -> list[SourceReference]:
        if not communities:
            return []

        return [
            SourceReference(
                chunk_id=f"community-{comm.community_id}-{i}",
                filename="Knowledge_Graph_Community",
                chunk_index=i,
                relevance=comm.relevance_score,
                start_page=0,
                end_page=0,
                download_url=None,
                # Текст должен 1-в-1 совпадать с тем, что генерирует ContextBuilder!
                text=f"[Тема: {', '.join(comm.key_entities[:5])}]\n{comm.summary}",
            )
            for i, comm in enumerate(sorted(communities, key=lambda x: x.relevance_score, reverse=True))
        ]

    def _map_triples(self, triples: list[RetrievedTriple]) -> list[SourceReference]:
        if not triples:
            return []

        return [
            SourceReference(
                chunk_id=f"triple-{uuid.uuid4().hex[:8]}",
                filename="Knowledge_Graph_Triple",
                chunk_index=i,
                relevance=getattr(t, "score", 0.8),  # Fallback для стратегий без score (PPR)
                start_page=0,
                end_page=0,
                download_url=None,
                # Добавляем "• " чтобы текст точно совпал с ContextBuilder
                text=f"• {t.subject} ({t.subject_type}) —{t.predicate}→ {t.object} ({t.object_type})",
            )
            for i, t in enumerate(triples)
        ]
