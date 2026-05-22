"""Список студентов в зоне риска с фильтрами и экспортом."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent.parent
DB = ROOT / "data" / "student_risk.sqlite"

st.set_page_config(page_title="Список риска", page_icon="📋", layout="wide")


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql(
        """
        SELECT
            f.id_student,
            f.code_module,
            f.code_presentation,
            f.gender,
            f.age_band,
            f.region,
            f.highest_education,
            f.studied_credits,
            f.n_assessments,
            f.mean_score,
            f.n_zero_scores,
            f.total_clicks,
            f.active_days,
            f.final_result,
            p.risk_proba
        FROM student_features f
        LEFT JOIN student_predictions p
          ON f.id_student = p.id_student
         AND f.code_module = p.code_module
         AND f.code_presentation = p.code_presentation
        """,
        conn,
    )
    conn.close()
    return df


st.title("📋 Список студентов в зоне риска")
st.caption(
    "Отсортирован по убыванию вероятности отчисления. "
    "Сверху — те, к кому стоит обратиться в первую очередь."
)

# Контекст почему у верхних 0 баллов
with st.expander("ℹ️ Почему у верхних студентов 0 баллов и 0 кликов?", expanded=False):
    st.markdown(
        """
        Это **не ошибка** — это и есть главный сигнал.

        Студенты на самом верху списка — те, кто **ни разу не зашёл в LMS** и **не сдал ни одной работы**
        за первую треть курса. Модель присваивает им риск 100%, потому что в данных Open University
        такие студенты гарантированно получают результат **Withdrawn** (ушли с курса).

        Это и есть **«тихие» студенты**, про которых писали в обзоре аналогов:
        деканат не замечает их в текучке Excel-таблиц, потому что они не привлекают внимания
        провалами или жалобами — они просто исчезают. Именно их находит модель.

        Чтобы увидеть других — снизьте порог риска (например до 0.7-0.8) или используйте фильтры.
        """
    )

df = load_data()

# Фильтры
col1, col2, col3, col4 = st.columns(4)
with col1:
    modules = sorted(df["code_module"].unique())
    sel_mod = st.multiselect("Модуль", modules, default=modules)
with col2:
    presentations = sorted(df["code_presentation"].unique())
    sel_pres = st.multiselect("Презентация", presentations, default=presentations)
with col3:
    threshold = st.slider(
        "Минимальный риск", 0.0, 1.0, 0.7, 0.05,
        help="Показать только студентов с риском ≥ этого значения.",
    )
with col4:
    top_n = st.number_input(
        "Показать топ-N", min_value=10, max_value=2000, value=100, step=50,
        help="Сколько строк показать после сортировки по убыванию риска.",
    )

filtered = (
    df[
        df["code_module"].isin(sel_mod)
        & df["code_presentation"].isin(sel_pres)
        & (df["risk_proba"] >= threshold)
    ]
    .sort_values("risk_proba", ascending=False)
    .head(top_n)
    .copy()
)

# Сводка
c1, c2, c3 = st.columns(3)
c1.metric("Студентов в выборке", f"{len(filtered):,}".replace(",", " "))
c2.metric(
    "Средний риск", f"{filtered['risk_proba'].mean():.1%}" if len(filtered) else "—",
    help="Среднее значение риска в показанной выборке.",
)
c3.metric(
    "Без сданных работ",
    int((filtered["n_assessments"] == 0).sum()),
    help="Сколько из показанных студентов не сдали ни одной работы за раннее окно курса.",
)

st.divider()

# Таблица
display = filtered.rename(
    columns={
        "id_student": "ID",
        "code_module": "Модуль",
        "code_presentation": "Презентация",
        "gender": "Пол",
        "age_band": "Возраст",
        "region": "Регион",
        "risk_proba": "Риск",
        "n_assessments": "Сдано работ",
        "mean_score": "Ср. балл",
        "total_clicks": "Кликов в LMS",
        "active_days": "Активн. дней",
        "final_result": "Факт. результат",
    }
)[
    [
        "ID",
        "Модуль",
        "Презентация",
        "Риск",
        "Пол",
        "Возраст",
        "Регион",
        "Сдано работ",
        "Ср. балл",
        "Кликов в LMS",
        "Активн. дней",
        "Факт. результат",
    ]
]

st.dataframe(
    display,
    use_container_width=True,
    height=520,
    hide_index=True,
    column_config={
        "ID": st.column_config.NumberColumn(
            "ID",
            help="Уникальный анонимизированный идентификатор студента в OULAD.",
            format="%d",
        ),
        "Риск": st.column_config.ProgressColumn(
            "Риск",
            help="Вероятность не закончить курс (Fail или Withdrawn). "
                 "Чем длиннее полоска, тем выше риск.",
            min_value=0.0,
            max_value=1.0,
            format="%.2f",
        ),
        "Сдано работ": st.column_config.NumberColumn(
            "Сдано работ",
            help="Количество заданий, сданных студентом за первую треть курса. "
                 "0 = студент не сдал ничего → высокий риск.",
            format="%d",
        ),
        "Ср. балл": st.column_config.NumberColumn(
            "Ср. балл",
            help="Средний балл по сданным работам (по 100-балльной шкале). "
                 "Если работ не сдано — балл 0.",
            format="%.1f",
        ),
        "Кликов в LMS": st.column_config.NumberColumn(
            "Кликов в LMS",
            help="Количество взаимодействий с виртуальной обучающей средой "
                 "(открытий материалов, кликов по форуму и т.д.) за первую треть курса.",
            format="%d",
        ),
        "Активн. дней": st.column_config.NumberColumn(
            "Активн. дней",
            help="Сколько уникальных дней студент заходил в LMS за раннее окно. "
                 "0 = ни разу не заходил.",
            format="%d",
        ),
        "Факт. результат": st.column_config.TextColumn(
            "Факт. результат",
            help="Что реально произошло в конце курса: Pass — сдал, Distinction — с отличием, "
                 "Fail — провалил, Withdrawn — ушёл. Этого модель не знает при предсказании, "
                 "это для оценки качества.",
        ),
    },
)

# Экспорт
st.download_button(
    "⬇️ Экспорт в CSV",
    data=display.to_csv(index=False).encode("utf-8-sig"),
    file_name=f"risk_list_top{top_n}.csv",
    mime="text/csv",
)

st.info(
    "💡 Для детализации перейдите на страницу **Карточка студента** "
    "и введите ID из этого списка."
)
