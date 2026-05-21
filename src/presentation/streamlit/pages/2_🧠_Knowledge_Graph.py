# src/presentation/streamlit/pages/2_🧠_Knowledge_Graph.py

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.append(str(ROOT))

import pandas as pd
import streamlit as st

from src.presentation.streamlit.utils import (
    run_async,
    get_container,
    capture_logs_to_ui,
)

st.set_page_config(
    page_title="Knowledge Graph",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 Граф знаний")

tab1, tab2 = st.tabs([
    "💬 Q&A",
    "🧩 Сообщества"
])


# =========================================================
# TAB 1 - ASK
# =========================================================

with tab1:

    st.subheader(
        "Вопрос-ответ по графу"
    )

    question = st.text_area(
        "Ваш вопрос"
    )

    col1, col2 = st.columns(2)

    mode = col1.selectbox(
        "Режим поиска",
        [
            "hybrid",
            "local",
            "global",
            "local_ppr"
        ]
    )

    top_k = col2.slider(
        "Top K",
        1,
        50,
        10
    )

    if st.button(
        "🚀 Выполнить поиск",
        type="primary"
    ) and question:

        with capture_logs_to_ui():

            async def ask_q(q, m, k):

                container = await get_container()

                from src.application.use_cases.answer_question import (
                    AnswerQuestionUseCase
                )

                from src.domain.models.search import (
                    SearchMode
                )

                try:

                    use_case = await container.get(
                        AnswerQuestionUseCase
                    )

                    return await use_case.execute(
                        q,
                        SearchMode(m),
                        k
                    )

                finally:
                    await container.close()

            with st.spinner(
                "Генерация ответа..."
            ):

                response = run_async(
                    ask_q(
                        question,
                        mode,
                        top_k
                    )
                )

                st.markdown("## Ответ")

                st.write(response.answer)

                if response.sources:

                    st.markdown("## Источники")

                    src_df = pd.DataFrame([
                        {
                            "Файл": s.filename,
                            "Страницы": (
                                f"{s.start_page}-{s.end_page}"
                                if s.start_page != s.end_page
                                else s.start_page
                            ),
                            "Chunk": s.chunk_index,
                            "Score": round(
                                s.relevance,
                                3
                            )
                        }
                        for s in response.sources
                    ])

                    st.dataframe(
                        src_df,
                        use_container_width=True,
                        hide_index=True
                    )


# =========================================================
# TAB 2 - COMMUNITIES
# =========================================================

with tab2:

    st.subheader(
        "Сообщества графа"
    )

    async def get_comms(c_id=None):

        container = await get_container()

        from src.domain.interfaces.services.graph_analytics_service import (
            IGraphAnalyticsService
        )

        try:

            analytics = await container.get(
                IGraphAnalyticsService
            )

            if c_id is None:
                return await analytics.get_communities()

            return await analytics.get_community_details(
                c_id
            )

        finally:
            await container.close()

    @st.cache_data(ttl=30)
    def load_communities():
        return run_async(get_comms())

    comms = load_communities()

    if not comms:

        st.info(
            "Сообщества отсутствуют."
        )

    else:

        df = pd.DataFrame([
            {
                "ID": c.community_id,
                "Название": c.name,
                "Узлов": c.entity_count,
                "Summary": c.summary
            }
            for c in comms
        ])

        event = st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row"
        )

        st.caption(
            "Кликните по строке сообщества "
            "для просмотра аналитики."
        )

        if event.selection.rows:

            idx = event.selection.rows[0]

            selected_comm = comms[idx]

            with capture_logs_to_ui():

                details = run_async(
                    get_comms(
                        selected_comm.community_id
                    )
                )

            st.markdown("---")

            st.subheader(
                f"{details.name or 'Без названия'} "
                f"(ID: {details.community_id})"
            )

            st.info(details.summary)

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Вершин",
                details.node_count
            )

            c2.metric(
                "Связей",
                details.edge_count
            )

            c3.metric(
                "Плотность",
                round(details.density, 3)
            )

            c4.metric(
                "Документов",
                details.document_count
            )

            st.markdown("## Hub-узлы")

            if details.hubs:

                for hub in details.hubs:

                    st.write(
                        f"- {hub.name} "
                        f"(degree={hub.degree})"
                    )

            st.markdown(
                "## Доминирующие типы"
            )

            if details.dominant_types:

                dom_df = pd.DataFrame([
                    {
                        "Тип": k,
                        "Количество": v
                    }
                    for k, v in details.dominant_types.items()
                ])

                st.dataframe(
                    dom_df,
                    use_container_width=True,
                    hide_index=True
                )

    st.markdown("---")

    st.subheader(
        "Построение сообществ"
    )

    col1, col2 = st.columns(2)

    algo = col1.selectbox(
        "Алгоритм",
        ["leiden", "louvain"]
    )

    min_size = col2.number_input(
        "Минимальный размер",
        min_value=1,
        value=3
    )

    skip_summary = st.checkbox(
        "Без summary"
    )

    force = st.checkbox(
        "Force rebuild"
    )

    if st.button(
        "🚀 Построить сообщества",
        type="primary"
    ):

        with capture_logs_to_ui():

            async def build_c(
                a,
                ms,
                ns,
                f
            ):

                container = await get_container()

                from src.application.use_cases.build_communities import (
                    BuildCommunitiesUseCase
                )

                try:

                    use_case = await container.get(
                        BuildCommunitiesUseCase
                    )

                    return await use_case.execute(
                        algorithm=a,
                        min_community_size=ms,
                        generate_summaries=not ns,
                        force=f
                    )

                finally:
                    await container.close()

            with st.spinner(
                "Построение сообществ..."
            ):

                result = run_async(
                    build_c(
                        algo,
                        min_size,
                        skip_summary,
                        force
                    )
                )

                st.cache_data.clear()

                st.success(
                    f"Найдено сообществ: "
                    f"{result['communities']}"
                )

                st.rerun()