import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.append(str(ROOT))

import streamlit as st

st.set_page_config(
    page_title="GraphRAG Dashboard",
    page_icon="🕸️",
    layout="wide"
)

st.title("🕸️ GraphRAG Web Interface")
st.markdown("""
Добро пожаловать в веб-интерфейс управления GraphRAG! 

Используйте боковое меню слева для навигации по модулям:
* **📚 Documents:** Загрузка PDF, удаление, просмотр информации и чанков.
* **🧠 Knowledge Graph:** Q&A (поиск), аналитика графа, кластеризация (Communities).
* **⚙️ Ontology & DB:** Управление онтологией (T-Box), экспорт/импорт, очистка базы.
""")