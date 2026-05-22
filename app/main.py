"""
Student Risk Radar — раннее выявление студентов группы риска отчисления.

Главная страница (Обзор): KPI с пояснениями + графики + контекст.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "student_risk.sqlite"
REPORTS = ROOT / "reports"

# Подгружаем .env если есть (для локального запуска)
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=True)
except ImportError:
    pass

st.set_page_config(
    page_title="Student Risk Radar",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def load_overview() -> pd.DataFrame:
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
            f.imd_band,
            f.disability,
            f.studied_credits,
            f.num_of_prev_attempts,
            f.final_result,
            f.is_at_risk,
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


@st.cache_data
def load_metrics() -> dict:
    with open(REPORTS / "metrics.json", encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    st.title("🎓 Student Risk Radar")
    st.caption(
        "Раннее выявление студентов группы риска отчисления по данным первой трети курса. "
        "Источник данных: OULAD (Open University, Великобритания, лицензия CC BY 4.0)."
    )

    # ── Краткое объяснение ──
    with st.expander("ℹ️ Что показывает эта система — кратко", expanded=False):
        st.markdown(
            """
**Идея.** Берём данные о студентах из первой трети курса (демография + сданные работы + клики в LMS).
Модель машинного обучения предсказывает вероятность, что студент **не закончит курс**
(получит Fail или Withdrawn). На основе предсказаний деканат может вовремя поговорить
со студентом и помочь.

**Что считается риском.** В наших данных каждый второй студент Open University либо завалил,
либо ушёл — это особенность курсов open enrollment без вступительных экзаменов.
Поэтому в среднем уровень риска по выборке высокий — это не баг, а свойство датасета.

**Цель модели** — не «всех найти», а **отранжировать**: показать деканату, кто рискует
больше всего, чтобы ограниченные ресурсы кураторов шли в первую очередь к ним.
            """
        )

    df = load_overview()
    metrics = load_metrics()

    # ── Фильтры в сайдбаре
    st.sidebar.header("Фильтры")
    modules = sorted(df["code_module"].unique())
    presentations = sorted(df["code_presentation"].unique())

    sel_module = st.sidebar.multiselect("Модуль (курс)", modules, default=modules)
    sel_pres = st.sidebar.multiselect(
        "Презентация (семестр)", presentations, default=presentations
    )
    threshold = st.sidebar.slider(
        "Порог риска",
        min_value=0.0,
        max_value=1.0,
        value=0.7,
        step=0.05,
        help="Студент попадает в «зону риска», если предсказанная вероятность ≥ этого значения. "
             "Чем выше порог, тем меньше студентов попадут в список, но тем выше уверенность.",
    )

    f = df[
        df["code_module"].isin(sel_module)
        & df["code_presentation"].isin(sel_pres)
    ].copy()
    f["at_risk_pred"] = (f["risk_proba"] >= threshold).astype(int)

    # ── KPI ──
    st.subheader("📌 Ключевые показатели")

    c1, c2, c3, c4 = st.columns(4)
    total = len(f)
    at_risk_n = int(f["at_risk_pred"].sum())
    risk_share = at_risk_n / total if total else 0

    c1.metric(
        "Всего студентов",
        f"{total:,}".replace(",", " "),
        help="Количество студенто-курсов в выборке (один студент может быть на нескольких курсах).",
    )
    c2.metric(
        f"В зоне риска (порог {threshold:.0%})",
        f"{at_risk_n:,}".replace(",", " "),
        help=f"Студенты с предсказанной вероятностью не закончить курс ≥ {threshold:.0%}. "
             "Это те, кому в первую очередь стоит уделить внимание деканату.",
    )
    c2.caption(f"Это **{risk_share:.1%}** от всех")
    c3.metric(
        "Средняя вероятность риска",
        f"{f['risk_proba'].mean():.1%}",
        help="Среднее по всем студентам. Высокое значение — особенность OULAD: "
             "там много Withdrawn-студентов из-за свободного набора. На реальных российских "
             "данных эта цифра была бы ниже.",
    )
    c4.metric(
        "Точность модели (ROC-AUC)",
        f"{metrics['roc_auc']:.3f}",
        help="Простыми словами: если показать модели одного рискового и одного безопасного "
             "студента, в 91% случаев она правильно их различит. 1.0 — идеал, 0.5 — случайное гадание.",
    )

    if at_risk_n > 0:
        st.info(
            f"💡 **Рекомендация:** начните с топ-{min(50, at_risk_n)} студентов из списка риска — "
            "это самая концентрированная группа, где модель уверена. На странице «Список риска» "
            "можно увидеть детали."
        )

    st.divider()

    # ── Графики
    g1, g2 = st.columns([2, 1])

    with g1:
        st.subheader("Распределение вероятности риска")
        st.caption(
            "Если столбец слева высокий — много «безопасных» студентов. "
            "Высокий справа — много рисковых. Чем чётче провал в середине, тем легче "
            "модели разделить классы."
        )
        fig = px.histogram(
            f,
            x="risk_proba",
            nbins=40,
            color_discrete_sequence=["#1f77b4"],
        )
        fig.add_vline(
            x=threshold,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Порог {threshold:.2f}",
        )
        fig.update_layout(
            xaxis_title="Вероятность не закончить курс",
            yaxis_title="Количество студентов",
            height=350,
            margin=dict(l=20, r=20, t=20, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    with g2:
        st.subheader("Финальные результаты (факт)")
        st.caption("Что реально произошло со студентами в выборке.")
        result_counts = f["final_result"].value_counts().reset_index()
        result_counts.columns = ["result", "count"]
        result_translation = {
            "Pass": "Сдал",
            "Distinction": "Сдал с отличием",
            "Fail": "Не сдал",
            "Withdrawn": "Ушёл с курса",
        }
        result_counts["result"] = result_counts["result"].map(
            lambda x: result_translation.get(x, x)
        )
        fig = px.pie(
            result_counts,
            names="result",
            values="count",
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig.update_layout(height=350, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    # ── Риск по модулям
    st.subheader("Доля студентов в зоне риска по модулям")
    st.caption(
        "Какие модули в среднем «сложнее» по доле студентов, которые не дойдут до конца. "
        "Подсветка по интенсивности — чем темнее, тем хуже статистика."
    )
    by_module = (
        f.groupby("code_module")
        .agg(
            students=("id_student", "count"),
            at_risk=("at_risk_pred", "sum"),
            mean_proba=("risk_proba", "mean"),
        )
        .reset_index()
    )
    by_module["risk_share"] = by_module["at_risk"] / by_module["students"]
    fig = px.bar(
        by_module.sort_values("risk_share", ascending=False),
        x="code_module",
        y="risk_share",
        color="risk_share",
        color_continuous_scale="Reds",
        text=by_module["risk_share"].apply(lambda x: f"{x:.0%}"),
    )
    fig.update_layout(
        xaxis_title="Модуль",
        yaxis_title="Доля в зоне риска",
        yaxis_tickformat=".0%",
        height=350,
        margin=dict(l=20, r=20, t=20, b=20),
        coloraxis_showscale=False,
    )
    fig.update_traces(textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Сводка модели с пояснениями ──
    st.subheader("📊 Качество модели — подробно")
    st.caption(
        "Эти метрики показывают, насколько модели можно доверять. "
        "Все рассчитаны на отложенной тестовой выборке (20% данных, которые модель не видела при обучении)."
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "ROC-AUC",
        f"{metrics['roc_auc']:.3f}",
        help="Способность различать «рисковых» и «безопасных» студентов. 0.91 означает: "
             "если случайно взять одного рискового и одного нет, в 91% случаев модель присвоит "
             "первому риск выше. Хорошо ≥ 0.8.",
    )
    m2.metric(
        "PR-AUC",
        f"{metrics['pr_auc']:.3f}",
        help="Похожая на ROC-AUC метрика, но более строгая, когда классы не равны. "
             "0.94 — модель хорошо находит рисковых, не делая много ложных срабатываний.",
    )
    m3.metric(
        "F1-score",
        f"{metrics['f1']:.3f}",
        help="Баланс между «не пропустить рисковых» и «не помечать безопасных по ошибке». "
             "0.83 — высокая сбалансированность.",
    )
    m4.metric(
        "Precision@100",
        f"{metrics['precision_at_100']:.3f}",
        help="Самая практичная метрика для деканата: какая доля из ТОП-100 «самых подозрительных» "
             "по модели реально не закончили курс. 1.000 значит — все 100 предсказаний попали "
             "в точку. Модель готова к работе.",
    )

    st.caption(
        f"Обучено на {metrics['n_train']:,} студентах, тест на {metrics['n_test']:,} "
        "(стратифицированный сплит)."
    )

    st.sidebar.divider()
    st.sidebar.caption(
        "**Навигация**\n\n"
        "📌 Обзор — текущая страница\n\n"
        "📋 Список риска — таблица студентов\n\n"
        "👤 Карточка студента — детализация + SHAP\n\n"
        "🤖 AI-помощник — чат с агентом"
    )


if __name__ == "__main__":
    main()
