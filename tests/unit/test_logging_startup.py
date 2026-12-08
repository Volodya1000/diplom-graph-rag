import builtins
import logging
import pytest
from src.utils.logging import setup_logging

pytestmark = pytest.mark.unit


def test_logging_setup_does_not_require_ml_runtime(monkeypatch):
    original_import = builtins.__import__
    def no_transformers(name, *args, **kwargs):
        if name == "transformers" or name.startswith("transformers."):
            raise ModuleNotFoundError("ML runtime deliberately unavailable")
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", no_transformers)
    setup_logging()
    assert logging.getLogger("transformers").level == logging.ERROR
