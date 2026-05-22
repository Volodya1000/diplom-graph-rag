# src/presentation/streamlit/pages/1_📚_Documents.py

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.append(str(ROOT))

import os
import tempfile
import pandas as pd
import streamlit as st

from src.presentation.streamlit.utils import (
    run_async,
    get_container,
    capture_logs_to_ui,
)

st.set_page_config(
    page_title="Документы",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Управление документами")

tab1, tab2, tab3 = st.tabs([
    "📝 Документы",
    "📥 Загрузка",
    "🗑️ Удаление"
])


# =========================================================
# DATA LOADERS
# =========================================================

async def fetch_docs():
    container = await get_container()

    from src.domain.interfaces.repositories.document_repository import (
        IDocumentRepository
    )

    try:
        repo = await container.get(IDocumentRepository)
        return await repo.get_all_documents_with_stats()
    finally:
        await container.close()


@st.cache_data(ttl=10)
def load_docs():
    return run_async(fetch_docs())


docs = load_docs()

docs_df = pd.DataFrame([
    {
        "ID": d.doc_id,
        "Файл": d.filename,
        "Загружен": d.upload_date.strftime("%Y-%m-%d %H:%M"),
        "Чанки": d.chunks_count,
        "Сущности": d.entities_count,
        "Связи": d.triples_count,
        "Сообщества": d.communities_count
    }
    for d in docs
]) if docs else pd.DataFrame()


# =========================================================
# TAB 1 - DOCUMENTS
# =========================================================

with tab1:

    st.subheader("Загруженные документы")

    if docs_df.empty:
        st.info("Документы отсутствуют.")
    else:

        event = st.dataframe(
            docs_df,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row"
        )

        st.caption(
            "Кликните по строке документа для просмотра "
            "детальной информации."
        )

        if event.selection.rows:

            selected_idx = event.selection.rows[0]
            selected_doc = docs[selected_idx]

            st.markdown("---")

            st.subheader(
                f"📄 {selected_doc.filename}"
            )

            async def get_doc_info(doc_id):
                container = await get_container()

                from src.domain.interfaces.repositories.document_repository import (
                    IDocumentRepository
                )

                from src.domain.interfaces.repositories.instance_repository import (
                    IInstanceRepository
                )

                try:
                    doc_repo = await container.get(IDocumentRepository)
                    inst_repo = await container.get(IInstanceRepository)

                    stat = await doc_repo.get_document_stats(doc_id)

                    chunks = await doc_repo.get_chunks_by_document(doc_id)

                    chunks_data = []

                    for chunk in chunks:

                        insts = await inst_repo.get_instances_by_chunk(
                            chunk.chunk_id
                        )

                        triples = await inst_repo.get_triples_by_chunk(
                            chunk.chunk_id
                        )

                        chunks_data.append(
                            (chunk, insts, triples)
                        )

                    return stat, chunks_data

                finally:
                    await container.close()

            with st.spinner("Загрузка информации..."):

                stat, chunks_data = run_async(
                    get_doc_info(selected_doc.doc_id)
                )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Чанков", stat.chunks_count)
            col2.metric("Сущностей", stat.entities_count)
            col3.metric("Триплетов", stat.triples_count)
            col4.metric("Сообществ", stat.communities_count)

            st.markdown("## Чанки")

            for chunk, insts, triples in chunks_data:

                with st.expander(
                    f"Чанк #{chunk.chunk_index}"
                ):

                    st.write(chunk.text)

                    st.markdown("### 🧩 Сущности")

                    if insts:
                        st.write(
                            ", ".join([
                                f"{i.name} ({i.class_name})"
                                for i in insts
                            ])
                        )
                    else:
                        st.info("Сущности отсутствуют.")

                    st.markdown("### 🔗 Триплеты")

                    if triples:
                        for t in triples:
                            st.write(
                                f"- {t['subject_name']} "
                                f"→ **{t['predicate']}** "
                                f"→ {t['object_name']}"
                            )
                    else:
                        st.info("Триплеты отсутствуют.")


# =========================================================
# TAB 2 - INGEST
# =========================================================

with tab2:

    st.subheader(
        "Загрузка и индексация PDF"
    )

    uploaded_file = st.file_uploader(
        "Выберите PDF",
        type=["pdf"]
    )

    if uploaded_file and st.button(
        "🚀 Начать индексацию",
        type="primary"
    ):

        with capture_logs_to_ui():

            async def ingest_file(
                file_bytes,
                filename
            ):
                container = await get_container()

                from src.application.use_cases.ingest_document import (
                    IngestDocumentUseCase
                )

                from src.domain.interfaces.services.file_storage_service import (
                    IFileStorageService
                )

                try:

                    temp_dir = tempfile.mkdtemp()

                    temp_path = (
                        Path(temp_dir) / filename
                    )

                    with open(temp_path, "wb") as f:
                        f.write(file_bytes)

                    file_storage = await container.get(
                        IFileStorageService
                    )

                    with open(temp_path, "rb") as f:

                        saved_path = (
                            await file_storage.save_file(
                                filename,
                                f
                            )
                        )

                    use_case = await container.get(
                        IngestDocumentUseCase
                    )

                    return await use_case.execute(
                        saved_path
                    )

                finally:

                    await container.close()

                    if os.path.exists(temp_path):
                        os.remove(temp_path)

            with st.spinner(
                f"Индексация {uploaded_file.name}..."
            ):

                try:

                    result = run_async(
                        ingest_file(
                            uploaded_file.getvalue(),
                            uploaded_file.name
                        )
                    )

                    st.cache_data.clear()

                    st.success(
                        "Документ успешно "
                        "проиндексирован."
                    )

                    c1, c2, c3, c4 = st.columns(4)

                    c1.metric(
                        "Чанков",
                        result.chunks_count
                    )

                    c2.metric(
                        "Сущностей",
                        result.final_entities_count
                    )

                    c3.metric(
                        "Синонимов слито",
                        result.synonyms_merged
                    )

                    c4.metric(
                        "Триплетов",
                        result.extracted_triples
                    )

                except Exception as e:
                    st.error(str(e))


# =========================================================
# TAB 3 - DELETE
# =========================================================

with tab3:

    st.subheader(
        "Удаление документа"
    )

    if docs_df.empty:

        st.info("Нет документов для удаления.")

    else:

        delete_event = st.dataframe(
            docs_df[[
                "ID",
                "Файл",
                "Чанки",
                "Сущности",
                "Связи"
            ]],
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="delete_table"
        )

        st.caption(
            "Выберите документ для удаления."
        )

        if delete_event.selection.rows:

            idx = delete_event.selection.rows[0]

            selected_doc = docs[idx]

            st.warning(
                f"Будет удален документ: "
                f"{selected_doc.filename}"
            )

            confirm = st.checkbox(
                "Подтверждаю удаление"
            )

            if confirm and st.button(
                "🗑️ Удалить документ",
                type="primary"
            ):

                with capture_logs_to_ui():

                    async def delete_doc(fname):

                        container = await get_container()

                        from src.application.use_cases.delete_document_use_case import (
                            DeleteDocumentUseCase
                        )

                        try:

                            use_case = await container.get(
                                DeleteDocumentUseCase
                            )

                            return await use_case.execute(
                                fname
                            )

                        finally:
                            await container.close()

                    with st.spinner("Удаление..."):

                        success = run_async(
                            delete_doc(
                                selected_doc.filename
                            )
                        )

                        st.cache_data.clear()

                        if success:

                            st.success(
                                "Документ удален."
                            )

                            st.rerun()

                        else:

                            st.error(
                                "Ошибка удаления."
                            )