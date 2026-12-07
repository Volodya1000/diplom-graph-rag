from unittest.mock import AsyncMock

import pytest
from dishka import Provider, Scope, make_async_container, provide
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.application.use_cases.answer_question import AnswerQuestionUseCase
from src.config.app_settings import AppSettings, load_config
from src.domain.models.qa import AnswerResponse
from src.domain.models.search import SearchMode
from src.presentation.api.routers.chat import router

pytestmark = pytest.mark.unit


def test_chat_route_forwards_controls_and_returns_actual_context(monkeypatch):
    monkeypatch.setenv("NEO4J__PASSWORD", "test-password")
    use_case = AsyncMock(spec=AnswerQuestionUseCase)
    use_case.execute.return_value = AnswerResponse(answer="answer", retrieved_contexts=["actual prompt context"])
    config = load_config()
    class TestProvider(Provider):
        @provide(scope=Scope.APP)
        def settings(self) -> AppSettings:
            return config
        @provide(scope=Scope.APP)
        def answer(self) -> AnswerQuestionUseCase:
            return use_case
    app = FastAPI()
    app.include_router(router)
    setup_dishka(make_async_container(TestProvider()), app)
    with TestClient(app) as client:
        response = client.post("/v1/chat/completions", json={
            "model": "pipeline-alias", "search_mode": "local_ppr", "top_k": 6,
            "temperature": 0, "messages": [{"role": "system", "content": "brief"}, {"role": "user", "content": "question"}],
        })
        assert response.status_code == 200
        assert response.json()["retrieved_contexts"] == ["actual prompt context"]
        assert response.json()["generation_model"] == config.llm.model_name
        assert use_case.execute.call_args.kwargs == {"question": "question", "mode": SearchMode.LOCAL_PPR, "top_k": 6, "system_prompt": "brief", "temperature": 0.0}
        assert client.post("/v1/chat/completions", json={"messages": [], "top_k": 0}).status_code == 422


async def test_leiden_query_carries_explicit_config():
    from src.config.rag_settings import RAGSettings
    from src.infrastructure.neo4j_gds.gds_analytics_service import Neo4jGDSAnalyticsService
    service = Neo4jGDSAnalyticsService(AsyncMock(), RAGSettings(leiden_gamma=0.7, random_seed=11))
    service._fetch_all = AsyncMock(return_value=[{"communityCount": 3}])
    assert await service.detect_communities() == 3
    query = service._fetch_all.call_args.args[0]
    assert query.get_params()["config"] == {"writeProperty": "community_id", "gamma": 0.7, "maxLevels": 10, "theta": 0.01, "tolerance": 0.0001, "randomSeed": 11, "concurrency": 1}
