"""Unit-тесты: парсинг Turtle → наши модели (без БД)."""

from pathlib import Path

import pytest

from src.domain.ontology.base_tbox import BASE_TBOX_CLASSES
from src.domain.ontology.base_tbox_relations import BASE_TBOX_RELATIONS
from src.domain.ontology.ontology_update_validator import OntologyUpdateValidator
from src.domain.ontology.schema import SchemaStatus
from src.domain.ontology.schema_validator import SchemaValidator
from src.domain.ontology.turtle_ontology_exporter import TurtleOntologyExporter
from src.domain.ontology.turtle_ontology_importer import TurtleOntologyImporter

pytestmark = pytest.mark.unit


@pytest.fixture
def sample_ttl() -> str:
    return """@prefix : <http://example.org/gr_a3#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

:gr_a3 a owl:Ontology .

:Person a owl:Class ;
    rdfs:comment "Люди и персонажи" .

:Employee a owl:Class ;
    rdfs:subClassOf :Person ;
    rdfs:comment "Сотрудники" .

:Organization a owl:Class ;
    rdfs:comment "Организации" .

:WORKS_AT a owl:ObjectProperty ;
    rdfs:domain :Person ;
    rdfs:range :Organization ;
    rdfs:comment "Работает в" .

:HAS_BOSS a owl:ObjectProperty ;
    rdfs:domain :Employee ;
    rdfs:range :Person .
"""


@pytest.fixture
def multi_domain_ttl() -> str:
    return """@prefix : <http://example.org/gr_a3#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

:LIKES a owl:ObjectProperty ;
    rdfs:domain :Person ;
    rdfs:domain :Animal ;
    rdfs:range :Product ;
    rdfs:range :Concept .
"""


class TestTurtleOntologyImporter:
    def test_parses_classes_correctly(self, sample_ttl):
        classes, _ = TurtleOntologyImporter.from_ttl(sample_ttl)

        assert len(classes) == 3
        names = {c.name for c in classes}
        assert {"Person", "Employee", "Organization"} == names

        person = next(c for c in classes if c.name == "Person")
        assert person.description == "Люди и персонажи"
        assert person.parent is None

        employee = next(c for c in classes if c.name == "Employee")
        assert employee.parent == "Person"
        assert employee.status == SchemaStatus.DRAFT

    def test_parses_relations_correctly(self, sample_ttl):
        _, relations = TurtleOntologyImporter.from_ttl(sample_ttl)

        assert len(relations) == 2

        works_at = next(r for r in relations if r.relation_name == "WORKS_AT")
        assert works_at.source_class == "Person"
        assert works_at.target_class == "Organization"
        assert works_at.description == "Работает в"
        assert works_at.status == SchemaStatus.DRAFT

        has_boss = next(r for r in relations if r.relation_name == "HAS_BOSS")
        assert has_boss.source_class == "Employee"
        assert has_boss.target_class == "Person"

    def test_handles_multiple_domains_ranges(self, multi_domain_ttl):
        _, relations = TurtleOntologyImporter.from_ttl(multi_domain_ttl)

        assert len(relations) == 4  # 2 домена × 2 ранга

        sources = {r.source_class for r in relations}
        targets = {r.target_class for r in relations}

        assert sources == {"Person", "Animal"}
        assert targets == {"Product", "Concept"}

    def test_empty_ttl_returns_empty_lists(self):
        classes, relations = TurtleOntologyImporter.from_ttl("")
        assert classes == []
        assert relations == []


def test_alpha_ontology_preserves_russian_class_hierarchy_after_import_and_export():
    ttl = Path(__file__).resolve().parents[2] / "alpha_ontology.ttl"
    classes, relations = TurtleOntologyImporter.from_ttl(ttl.read_text(encoding="utf-8"))
    result = OntologyUpdateValidator().validate_merge([], [], classes, relations, {})

    assert result.is_valid, result.errors
    classes, relations = TurtleOntologyImporter.from_ttl(TurtleOntologyExporter.to_turtle(classes, relations))

    schema = SchemaValidator(classes, relations)
    assert schema.get_ancestors("КредитныйРиск") == {"КредитныйРиск", "Риск", "Понятие"}
    assert schema.is_relation_allowed("ФизическоеЛицо", "РАБОТАЕТ_В", "Банк")
    assert schema.is_relation_allowed("СистемаВнутреннегоКонтроля", "СНИЖАЕТ", "КредитныйРиск")


def test_base_tbox_exposes_russian_names_for_extraction():
    result = OntologyUpdateValidator().validate_merge([], [], BASE_TBOX_CLASSES, BASE_TBOX_RELATIONS, {})

    assert result.is_valid, result.errors
    schema = SchemaValidator(result.merged_classes, result.merged_relations)
    assert "└ ФизическоеЛицо" in schema.format_hierarchy_tree()
    assert "Человек → РАБОТАЕТ_В → Организация" in schema.format_relations()
