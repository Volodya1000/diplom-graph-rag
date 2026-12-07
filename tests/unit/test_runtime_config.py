
import pytest

from src.config.app_settings import load_config

pytestmark = pytest.mark.unit


def test_container_environment_overrides_yaml(monkeypatch, tmp_path):
    # A Docker URL must replace the host-only YAML default, including nested fields.
    monkeypatch.setenv("NEO4J__URI", "bolt://neo4j:7687")
    monkeypatch.setenv("NEO4J__PASSWORD", "test-password")
    monkeypatch.setenv("LLM__PROVIDER", "vllm")
    monkeypatch.setenv("LLM__BASE_URL", "http://vllm:8000/v1")
    monkeypatch.setenv("LLM__MODEL_NAME", "test-served-model")
    config = load_config()
    assert config.neo4j.uri == "bolt://neo4j:7687"
    assert config.llm.get_base_url() == "http://vllm:8000/v1"
    assert config.llm.model_name == "test-served-model"


def test_explicit_yaml_override_is_kept_without_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("NEO4J__PASSWORD", "test-password")
    for key in ("NEO4J__URI", "LLM__BASE_URL", "LLM__MODEL_NAME", "LLM__PROVIDER"):
        monkeypatch.delenv(key, raising=False)
    override = tmp_path / "override.yml"
    override.write_text("rag:\n  ppr_top_k: 7\n", encoding="utf-8")
    assert load_config(override_path=override).rag.ppr_top_k == 7
