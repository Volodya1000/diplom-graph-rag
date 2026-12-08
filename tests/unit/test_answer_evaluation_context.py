from unittest.mock import AsyncMock

import pytest

from src.application.services.context_builder import ContextBuilder
from src.application.services.retrieval_registry import RetrievalStrategyRegistry
from src.application.use_cases.answer_question import AnswerQuestionUseCase
from src.config.rag_settings import RAGSettings
from src.domain.models.search import RetrievalResult, RetrievedChunk, SearchMode

pytestmark = pytest.mark.unit


async def test_evaluator_gets_exact_budgeted_generator_context():
    result = RetrievalResult(chunks=[
        RetrievedChunk(chunk_id="small", text="fact", score=1),
        RetrievedChunk(chunk_id="large", text="excluded" * 100, score=0.5),
    ])
    strategy = AsyncMock()
    strategy.retrieve.return_value = result
    registry = RetrievalStrategyRegistry()
    registry.register(SearchMode.LOCAL, strategy)
    embedder, generator, storage = AsyncMock(), AsyncMock(), AsyncMock()
    embedder.embed_text.return_value = [1.0]
    generator.generate.return_value = "answer"
    use_case = AnswerQuestionUseCase(embedder, registry, ContextBuilder(RAGSettings(max_context_chars=200)), generator, storage)
    response = await use_case.execute("question", mode=SearchMode.LOCAL)
    assert response.retrieved_contexts == [generator.generate.call_args.kwargs["context"]]
    assert "fact" in response.retrieved_contexts[0]
    assert "excluded" not in response.retrieved_contexts[0]


async def test_request_system_prompt_and_temperature_reach_generator():
    strategy = AsyncMock()
    strategy.retrieve.return_value = RetrievalResult()
    registry = RetrievalStrategyRegistry()
    registry.register(SearchMode.LOCAL, strategy)
    embedder, generator, storage = AsyncMock(), AsyncMock(), AsyncMock()
    embedder.embed_text.return_value = [1.0]
    generator.generate.return_value = "answer"
    use_case = AnswerQuestionUseCase(embedder, registry, ContextBuilder(RAGSettings()), generator, storage)
    await use_case.execute("question", mode=SearchMode.LOCAL, system_prompt="Кратко", temperature=0.0)
    assert generator.generate.call_args.kwargs["system_prompt"] == "Кратко"
    assert generator.generate.call_args.kwargs["temperature"] == 0.0
