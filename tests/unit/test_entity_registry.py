"""
Unit: EntityRegistry — кросс-чанковый кеш сущностей.

Поведение:
  - Новая сущность регистрируется и находится
  - Повторная регистрация того же имени — игнорируется (first wins)
  - Поиск по похожему имени (Левенштейн) работает
  - format_known_entities для LLM-контекста
"""

from unittest.mock import AsyncMock

import pytest

from src.application.services.entity_resolution_service import EntityRegistry, EntityResolutionOrchestrator
from src.domain.interfaces.repositories.instance_repository import IInstanceRepository
from src.domain.interfaces.services.graph_embedding_service import IEmbeddingService
from src.domain.models.extraction import ExtractionResult, RawExtractedEntity
from src.domain.models.nodes import InstanceNode
from src.domain.ontology.schema import SchemaClass
from src.domain.resolution_rules import EntityResolutionMatcher

pytestmark = pytest.mark.unit


@pytest.fixture
def registry() -> EntityRegistry:
    return EntityRegistry(levenshtein_threshold=0.85)


@pytest.fixture
def kolobok() -> InstanceNode:
    return InstanceNode(
        instance_id="id-1",
        name="Колобок",
        class_name="Product",
        chunk_id="c1",
    )


class TestRegistration:
    def test_registered_entity_is_found(self, registry, kolobok):
        registry.register("Колобок", kolobok)

        result = registry.find("Колобок")

        assert result is not None
        assert result.instance_id == "id-1"

    def test_first_registration_wins(self, registry, kolobok):
        second = InstanceNode(
            instance_id="id-2",
            name="Колобок",
            class_name="Animal",
            chunk_id="c2",
        )

        registry.register("Колобок", kolobok)
        registry.register("Колобок", second)
        result = registry.find("Колобок")

        assert result.instance_id == "id-1"
        assert result.class_name == "Product"

    def test_search_is_case_insensitive(self, registry, kolobok):
        registry.register("Колобок", kolobok)

        result = registry.find("колобок")

        assert result is not None
        assert result.instance_id == "id-1"


class TestFuzzySearch:
    def test_similar_name_found_by_levenshtein(self, registry, kolobok):
        registry.register("Колобок", kolobok)

        result = registry.find("Колобоk")  # 1 символ разницы

        assert result is not None
        assert result.instance_id == "id-1"

    def test_very_different_name_not_found(self, registry, kolobok):
        registry.register("Колобок", kolobok)

        result = registry.find("Волк")

        assert result is None


class TestFormatting:
    def test_empty_registry_returns_empty_string(self, registry):
        result = registry.format_known_entities()

        assert result == ""

    def test_format_includes_registered_entities(self, registry, kolobok):
        registry.register("Колобок", kolobok)
        starik = InstanceNode(
            instance_id="id-2",
            name="Старик",
            class_name="Person",
            chunk_id="c1",
        )
        registry.register("Старик", starik)

        result = registry.format_known_entities()

        assert "Колобок [Product]" in result
        assert "Старик [Person]" in result

    def test_all_instances_returns_registered(self, registry, kolobok):
        registry.register("Колобок", kolobok)

        result = registry.all_instances

        assert len(result) == 1
        assert result[0].name == "Колобок"


@pytest.mark.parametrize(
    ("class_name", "old_name", "new_name"),
    [
        ("Date", "2025-12-01", "2026-12-01"),
        ("Дата", "2025-12-01", "2026-12-01"),
        ("Event", "Annual meeting 2025", "Annual meeting 2026"),
        ("Событие", "Общее собрание 2025 года", "Общее собрание 2026 года"),
    ],
)
async def test_protected_types_only_reuse_exact_names_across_chunks(class_name, old_name, new_name):
    old = InstanceNode(instance_id="old", name=old_name, class_name=class_name, chunk_id="c1")
    instance_repo = AsyncMock(spec=IInstanceRepository)
    instance_repo.find_candidates_by_vector.return_value = [old]
    embedder = AsyncMock(spec=IEmbeddingService)
    embedder.embed_text.return_value = [0.1]
    orchestrator = EntityResolutionOrchestrator(instance_repo, embedder, EntityResolutionMatcher())
    registry = orchestrator.create_registry()
    registry.register(old_name, old)
    classes = [SchemaClass(name=class_name)]

    extraction = ExtractionResult(entities=[RawExtractedEntity(name=new_name, type=class_name)])
    instances, _, _, _ = await orchestrator.process_extraction(extraction, classes, [], "c2", registry)

    assert len(instances) == 1
    assert instances[0].instance_id != old.instance_id
    assert instances[0].name == new_name

    repeated = ExtractionResult(entities=[RawExtractedEntity(name=new_name.lower(), type=class_name)])
    instances_again, _, _, _ = await orchestrator.process_extraction(repeated, classes, [], "c3", registry)

    assert [instance.instance_id for instance in instances_again] == [instances[0].instance_id]
