import streamlit as st
import tempfile
from pathlib import Path
import os
from src.presentation.streamlit.utils import run_async, get_container, capture_logs_to_ui

st.set_page_config(page_title="Ontology & DB", page_icon="⚙️", layout="wide")
st.title("⚙️ Управление Онтологией и БД")

tab1, tab2, tab3 = st.tabs(["🌱 Инициализация (T-Box)", "🔄 Импорт/Экспорт TTL", "⚠️ Очистка БД"])

# --- TAB 1: SEED T-BOX ---
with tab1:
    st.subheader("Инициализация базовой онтологии (Python T-Box)")
    force = st.checkbox("Принудительно (--force)")
    if st.button("🚀 Выполнить Seed T-Box"):
        with capture_logs_to_ui():
            async def seed(f):
                container = await get_container()
                from src.application.use_cases.seed_tbox import SeedTboxUseCase
                try:
                    use_case = await container.get(SeedTboxUseCase)
                    return await use_case.execute(force=f)
                finally:
                    await container.close()


            with st.spinner("Инициализация..."):
                count = run_async(seed(force))
                st.success(f"Готово! Добавлено/обновлено элементов: {count}")

# --- TAB 2: IMPORT/EXPORT ---
with tab2:
    st.subheader("Работа с Protégé (.ttl)")
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Импорт / Инициализация из TTL**")
        uploaded_ttl = st.file_uploader("Загрузить файл .ttl", type=["ttl"])
        force_init = st.checkbox("Merge (если онтология уже существует)")

        if uploaded_ttl and st.button("📥 Загрузить в БД"):
            with capture_logs_to_ui():
                async def import_ttl(file_bytes, f_init):
                    container = await get_container()
                    from src.application.use_cases.update_ontology_use_case import UpdateOntologyUseCase
                    from src.domain.interfaces.repositories.schema_repository import ISchemaRepository
                    try:
                        # Временный файл
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".ttl") as tmp:
                            tmp.write(file_bytes)
                            tmp_path = Path(tmp.name)

                        schema_repo = await container.get(ISchemaRepository)
                        await schema_repo.ensure_indexes()

                        use_case = await container.get(UpdateOntologyUseCase)
                        return await use_case.execute(tmp_path)
                    finally:
                        await container.close()
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)


                with st.spinner("Парсинг и импорт..."):
                    try:
                        res = run_async(import_ttl(uploaded_ttl.getvalue(), force_init))
                        st.success(f"Успех! Классов: {res['updated_classes']}, Отношений: {res['updated_relations']}")
                        if res.get("warnings"):
                            for w in res["warnings"]:
                                st.warning(w)
                    except Exception as e:
                        st.error(f"Ошибка: {e}")

    with col2:
        st.markdown("**Экспорт онтологии**")
        if st.button("📤 Подготовить экспорт"):
            with capture_logs_to_ui():
                async def export():
                    container = await get_container()
                    from src.application.use_cases.export_ontology import ExportOntologyUseCase
                    try:
                        tmp_path = Path(tempfile.gettempdir()) / "export_ontology.ttl"
                        use_case = await container.get(ExportOntologyUseCase)
                        return await use_case.execute(tmp_path)
                    finally:
                        await container.close()


                with st.spinner("Генерация TTL..."):
                    out_path = run_async(export())
                    with open(out_path, "r", encoding="utf-8") as f:
                        ttl_data = f.read()

                    st.download_button(
                        label="💾 Скачать .ttl файл",
                        data=ttl_data,
                        file_name="gr_a3_ontology.ttl",
                        mime="text/turtle"
                    )

# --- TAB 3: DROP DB ---
with tab3:
    st.subheader("Очистка базы данных Neo4j")
    st.error("ВНИМАНИЕ! Это действие удалит ВСЕ узлы и связи из базы данных. Восстановить их будет невозможно.")
    confirm = st.checkbox("Я подтверждаю, что хочу удалить все данные")

    if st.button("🔥 Очистить базу данных", type="primary"):
        if not confirm:
            st.warning("Сначала установите галочку подтверждения.")
        else:
            with capture_logs_to_ui():
                async def drop_db():
                    container = await get_container()
                    from src.persistence.neo4j.session_manager import Neo4jSessionManager
                    try:
                        sm = await container.get(Neo4jSessionManager)
                        async with sm.session() as s:
                            result = await s.run("MATCH (n) DETACH DELETE n")
                            await result.consume()
                    finally:
                        await container.close()


                with st.spinner("Удаление..."):
                    run_async(drop_db())
                    st.success("База данных успешно очищена.")