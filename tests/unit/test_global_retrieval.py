import pytest
from src.di.providers.rag_provider import RAGProvider
from src.domain.models.search import RetrievalResult, RetrievedChunk, RetrievedCommunity, SearchMode

pytestmark = pytest.mark.unit

class StaticStrategy:
    def __init__(self, name, result):
        self.name, self.result = name, result
    async def retrieve(self, query, query_embedding, top_k):
        return self.result

async def test_global_mode_combines_source_chunks_and_community_summaries():
    vector = StaticStrategy("vector", RetrievalResult(chunks=[RetrievedChunk(chunk_id="source", text="source fact")]))
    ppr = StaticStrategy("ppr", RetrievalResult())
    community = StaticStrategy("community", RetrievalResult(communities=[RetrievedCommunity(community_id=1, summary="summary", key_entities=[])]))
    registry = RAGProvider().provide_registry(vector, ppr, community)
    result = await registry.get(SearchMode.GLOBAL).retrieve("question", [1.0], 10)
    assert [chunk.text for chunk in result.chunks] == ["source fact"]
    assert [item.summary for item in result.communities] == ["summary"]
