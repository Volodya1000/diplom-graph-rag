import pytest

from src.persistence.neo4j.queries.instance_queries import SaveInstanceRelationQuery

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("predicate", "relationship_type"),
    [("работает_в", "РАБОТАЕТ_В"), ("владеет", "ВЛАДЕЕТ"), ("ведёт`учёт", "ВЕДЁТ_УЧЁТ")],
)
def test_save_relation_preserves_cyrillic_in_safe_neo4j_type(predicate, relationship_type):
    query = SaveInstanceRelationQuery("source", "target", predicate, "chunk")

    assert f"MERGE (src)-[r:{relationship_type}]->(tgt)" in query.get_query()
