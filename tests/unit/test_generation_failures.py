from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from src.infrastructure.llm.prompts.answer_generation import get_answer_generation_prompt
from src.infrastructure.llm.clients.llm_entity_extractor import OllamaClient
from src.config.extraction_settings import ExtractionSettings
from src.application.use_cases.build_communities import BuildCommunitiesUseCase
from src.application.services.context_builder import ContextBuilder
from src.config.rag_settings import RAGSettings
from src.domain.models.search import RetrievalResult, RetrievedCommunity

pytestmark = pytest.mark.unit


def test_literal_system_json_is_not_a_template_but_structured_instructions_remain():
    text = 'Верни {"ответ": "..."}; оставь {question} буквально'
    prompt = get_answer_generation_prompt(text, literal_system=True)
    assert prompt.format_messages(context="facts", question="Q")[0].content == text
    structured = get_answer_generation_prompt("Инструкции: {format_instructions}")
    assert structured.format_messages(context="facts", question="Q", format_instructions="JSON")[0].content == "Инструкции: JSON"


async def test_failed_entity_extraction_is_not_an_empty_success():
    client = OllamaClient(SimpleNamespace(create_json=lambda **kwargs: None), ExtractionSettings())
    client._runner.execute = AsyncMock(side_effect=RuntimeError("wrong model key"))
    with pytest.raises(RuntimeError, match="wrong model key"):
        await client.extract_entities_and_triples("text", [], [])


async def test_failed_summary_is_not_saved_as_knowledge():
    analytics, generator = AsyncMock(), AsyncMock()
    analytics.detect_communities.return_value = 1
    analytics.get_communities.return_value = [SimpleNamespace(community_id=1, summary=None, key_entities=["A"])]
    analytics.get_community_members.return_value = [{"name": "A", "class_name": "Лицо", "relations": []}]
    generator.generate_structured.side_effect = RuntimeError("wrong model key")
    with pytest.raises(RuntimeError, match="wrong model key"):
        await BuildCommunitiesUseCase(analytics, generator).execute()
    analytics.save_community_summary.assert_not_awaited()


def test_context_budget_also_limits_summaries_and_headers():
    builder = ContextBuilder(RAGSettings(max_context_chars=100))
    result = RetrievalResult(communities=[RetrievedCommunity(community_id=1, summary="fact " * 100, key_entities=["A"])])
    assert len(builder.build(result)) <= 100
