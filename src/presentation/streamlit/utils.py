import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.append(str(ROOT))

import asyncio
import logging
import streamlit as st
from contextlib import contextmanager
from pathlib import Path
import tempfile


class StreamlitLogHandler(logging.Handler):
    """Кастомный обработчик логов для вывода напрямую в UI Streamlit."""

    def __init__(self, container):
        super().__init__()
        self.container = container
        self.log_text = ""

    def emit(self, record):
        msg = self.format(record)
        self.log_text += f"{msg}\n"
        self.container.code(self.log_text, language="log")


@contextmanager
def capture_logs_to_ui():
    """Контекстный менеджер для перехвата логов в раскрывающийся блок (expander)."""
    expander = st.expander("🛠 Логи выполнения", expanded=True)
    log_container = expander.empty()

    logger = logging.getLogger()
    handler = StreamlitLogHandler(log_container)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        yield
    finally:
        logger.removeHandler(handler)


def run_async(coro):
    """Запуск асинхронных функций в Streamlit."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


async def get_container():
    """Инициализация DI-контейнера."""
    from src.di.container import setup_di
    return setup_di()