"""Карточка отдельного студента: профиль, динамика LMS, SHAP-объяснение."""

from __future__ import annotations

import pickle
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent.parent
DB = ROOT / "data" / "student_risk.sqlite"
MODELS = ROOT / "models"

st.set_page_config(page_title="Карточка студента", page_icon="👤", layout="wide")


@st.cache_resource
def load_model():
    import shap
    with open(MODELS / "lgbm_raw.pkl", "rb") as f:
        model = pickle.load(f)
    with open(MODELS / "lgbm_calibrated.pkl", "rb") as f:
        cal = pickle.load(f)
    # Explainer создаётся на лету — не зависит от версии Python
    explainer = shap.TreeExplainer(model)
    return model, explainer, cal


@st.cache_data(show_spinner=False)
def list_students() -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql(
        """
        SELECT DISTINCT id_student
        FROM student_features
        ORDER BY id_student
        LIMIT 5000
        """,
        conn,
    )
    conn.close()
    return df


def get_student(id_student: int, code_module: str, code_pres: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql(
        """
        SELECT f.*, p.risk_proba
        FROM student_features f
        LEFT JOIN student_predictions p
          ON f.id_student = p.id_student
         AND f.code_module = p.code_module
         AND f.code_presentation = p.code_presentation
        WHERE f.id_student = ?
          AND f.code_module = ?
          AND f.code_presentation = ?
        """,
        conn,
        params=(int(id_student), code_module, code_pres),
    )
    conn.close()
    return df


def get_student_options(id_student: int) -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql(
        """
        SELECT code_module, code_presentation
        FROM student_features
        WHERE id_student = ?
        """,
        conn,
        params=(int(id_student),),
    )
    conn.close()
    return df


def get_weekly_clicks(id_student: int, code_module: str, code_pres: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql(
        """
        SELECT week, sum_click
        FROM student_week_clicks
        WHERE id_student = ?
          AND code_module = ?
          AND code_presentation = ?
        ORDER BY week
        """,
        conn,
        params=(int(id_student), code_module, code_pres),
    )
    conn.close()
    return df


def get_assessments(id_student: int, code_module: str, code_pres: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql(
        """
        SELECT sa.id_assessment, sa.score, sa.date_submitted, sa.is_banked,
               a.assessment_type, a.date AS deadline, a.weight
        FROM studentassessment sa
        JOIN assessments a ON a.id_assessment = sa.id_assessment
        WHERE sa.id_student = ?
          AND a.code_module = ?
          AND a.code_presentation = ?
        ORDER BY a.date
        """,
        conn,
        params=(int(id_student), code_module, code_pres),
    )
    conn.close()
    return df


FEATURES = [
    "gender", "imd_band_num", "age_band_num", "num_of_prev_attempts",
    "studied_credits", "disability", "highest_education",
    "code_module", "code_presentation", "module_presentation_length",
    "date_registration",
    "n_assessments", "mean_score", "min_score", "n_zero_scores", "n_late",
    "total_clicks", "active_days", "first_click_day", "last_click_day",
]
CATEGORICAL = [
    "gender", "disability", "highest_education", "code_module", "code_presentation",
]

FEATURE_LABELS = {
    "gender": "Пол",
    "imd_band_num": "Индекс депривации района",
    "age_band_num": "Возрастная группа",
    "num_of_prev_attempts": "Предыдущих попыток курса",
    "studied_credits": "Кредитов на семестр",
    "disability": "Инвалидность",
    "highest_education": "Уровень образования",
    "code_module": "Модуль",
    "code_presentation": "Презентация (семестр)",
    "module_presentation_length": "Длительность курса",
    "date_registration": "Дата регистрации",
    "n_assessments": "Сдано работ",
    "mean_score": "Средний балл",
    "min_score": "Минимальный балл",
    "n_zero_scores": "Нулевых оценок",
    "n_late": "Сдано с опозданием",
    "total_clicks": "Всего кликов в LMS",
    "active_days": "Активных дней",
    "first_click_day": "День первого клика",
    "last_click_day": "День последнего клика",
}

# Числовые признаки — нужно явно привести к float перед предсказанием,
# потому что SQLite хранит NaN как NULL, и pandas получает их как object
NUMERIC_FEATURES = [
    "imd_band_num", "age_band_num", "num_of_prev_attempts", "studied_credits",
    "module_presentation_length", "date_registration",
    "n_assessments", "mean_score", "min_score", "n_zero_scores", "n_late",
    "total_clicks", "active_days", "first_click_day", "last_click_day",
]


def predict_with_shap(row: pd.Series):
    model, explainer, cal = load_model()
    X = row[FEATURES].to_frame().T.copy()
    # Приведение типов: числовые в float (с заменой NaN на 0), категориальные в category
    for c in NUMERIC_FEATURES:
        X[c] = pd.to_numeric(X[c], errors="coerce").fillna(0).astype(float)
    for c in CATEGORICAL:
        X[c] = X[c].astype(str).astype("category")
    proba = float(cal.predict_proba(X)[:, 1][0])
    shap_values = explainer.shap_values(X)
    if isinstance(shap_values, list):
        shap_pos = shap_values[1][0]
    else:
        shap_pos = shap_values[0]
    return proba, shap_pos


# ── UI

st.title("👤 Карточка студента")
st.caption(
    "Детальный профиль выбранного студента: демография, активность в курсе и "
    "**объяснение модели** — какие факторы и в какую сторону влияют на риск."
)

with st.expander("ℹ️ Что такое SHAP и почему это важно", expanded=False):
    st.markdown(
        """
        **SHAP** — это способ объяснить, **почему** модель присвоила именно такой риск
        именно этому студенту.

        - 🔴 **Красные столбцы** — факторы, которые **повышают** риск отчисления для этого студента.
        - 🟢 **Зелёные столбцы** — факторы, которые **снижают** риск.
        - **Длина столбца** = сила влияния. Чем длиннее, тем сильнее этот фактор повлиял.

        Это важно: куратор видит не просто «риск 78%», а конкретно — потому что мало кликов,
        потому что низкие баллы, и т.д. Решения о людях должны быть объяснимыми.
        """
    )

# Поиск студента
col1, col2 = st.columns([2, 3])
with col1:
    sid = st.number_input(
        "ID студента", min_value=1, value=11391, step=1,
        help="Введите ID из списка риска или используйте 11391 для примера.",
    )
with col2:
    opts = get_student_options(sid)
    if len(opts) == 0:
        st.warning(f"Студент {sid} не найден")
        st.stop()
    options = [f"{r['code_module']} / {r['code_presentation']}" for _, r in opts.iterrows()]
    pick = st.selectbox(
        "Курс / Презентация", options,
        help="Один студент может быть на нескольких курсах — выберите интересующий.",
    )

mod, pres = pick.split(" / ")
data = get_student(sid, mod, pres)
if len(data) == 0:
    st.warning("Нет данных")
    st.stop()

row = data.iloc[0]

# Заголовочный блок
risk = float(row["risk_proba"])
if risk >= 0.7:
    risk_color = "🔴"
    risk_label = "Высокий"
elif risk >= 0.4:
    risk_color = "🟡"
    risk_label = "Средний"
else:
    risk_color = "🟢"
    risk_label = "Низкий"

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Риск отчисления", f"{risk:.0%}", delta=risk_label, delta_color="off",
    help="Вероятность, что студент не закончит курс. Цветовая разметка: 🔴 ≥70%, 🟡 40-70%, 🟢 <40%.",
)
c2.metric(
    "Сдано работ", int(row["n_assessments"]),
    help="Сколько заданий студент сдал за первую треть курса.",
)
c3.metric(
    "Средний балл", f"{row['mean_score']:.1f}",
    help="По сданным работам, по 100-балльной шкале.",
)
c4.metric(
    "Кликов в LMS", int(row["total_clicks"]),
    help="Сколько раз студент кликнул на материалы курса в LMS за раннее окно.",
)

st.write(f"### {risk_color} ID {int(row['id_student'])} · {row['code_module']} / {row['code_presentation']}")

# Профиль
with st.expander("👤 Демография", expanded=True):
    p1, p2, p3 = st.columns(3)
    p1.write(f"**Пол:** {row['gender']}")
    p1.write(f"**Возраст:** {row['age_band']}")
    p2.write(f"**Регион:** {row['region']}")
    p2.write(f"**Образование:** {row['highest_education']}")
    p3.write(f"**Депривация (IMD):** {row['imd_band']}")
    p3.write(f"**Инвалидность:** {row['disability']}")
    p3.write(f"**Предыдущие попытки:** {int(row['num_of_prev_attempts'])}")

# SHAP
st.subheader("🔍 Почему модель так оценила этого студента (SHAP)")
proba, shap_vals = predict_with_shap(row)

shap_df = pd.DataFrame(
    {
        "feature": [FEATURE_LABELS.get(f, f) for f in FEATURES],
        "feature_raw": FEATURES,
        "value": [row[f] for f in FEATURES],
        "shap": shap_vals,
    }
)
shap_df["abs_shap"] = shap_df["shap"].abs()
shap_df = shap_df.sort_values("abs_shap", ascending=False).head(10)
shap_df["direction"] = shap_df["shap"].apply(
    lambda x: "Повышает риск" if x > 0 else "Снижает риск"
)

fig = go.Figure()
colors = ["#d62728" if s > 0 else "#2ca02c" for s in shap_df["shap"]]
fig.add_trace(
    go.Bar(
        y=shap_df["feature"],
        x=shap_df["shap"],
        orientation="h",
        marker_color=colors,
        text=[f"{v}" for v in shap_df["value"]],
        textposition="auto",
        hovertemplate="<b>%{y}</b><br>Значение признака: %{text}<br>Вклад в риск: %{x:.3f}<extra></extra>",
    )
)
fig.update_layout(
    height=400,
    margin=dict(l=20, r=20, t=10, b=20),
    xaxis_title="Вклад в риск (← снижает | повышает →)",
    yaxis=dict(autorange="reversed"),
    showlegend=False,
)
st.plotly_chart(fig, use_container_width=True)
st.caption(
    "🔴 Красные столбцы повышают риск, 🟢 зелёные — снижают. Длина = сила влияния. "
    "На столбцах указаны значения признаков у этого студента."
)

# Динамика кликов
st.subheader("📈 Активность в LMS по неделям")
st.caption(
    "Сколько раз студент заходил в систему по неделям. "
    "Резкие провалы или нули — индикатор отвалившегося студента."
)
clicks = get_weekly_clicks(sid, mod, pres)
if len(clicks):
    fig = px.bar(
        clicks,
        x="week",
        y="sum_click",
        color_discrete_sequence=["#1f77b4"],
    )
    fig.update_layout(
        height=280,
        xaxis_title="Неделя курса (от старта)",
        yaxis_title="Кликов",
        margin=dict(l=20, r=20, t=20, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Нет данных о кликах — студент ни разу не заходил в LMS.")

# Задания
st.subheader("📝 Сданные работы")
ass = get_assessments(sid, mod, pres)
if len(ass):
    ass = ass.rename(
        columns={
            "id_assessment": "ID задания",
            "assessment_type": "Тип",
            "deadline": "Дедлайн (день)",
            "date_submitted": "Сдано (день)",
            "score": "Балл",
            "weight": "Вес, %",
            "is_banked": "Перезачёт",
        }
    )
    ass["Опоздание"] = ass["Сдано (день)"] - ass["Дедлайн (день)"]
    st.dataframe(
        ass[["ID задания", "Тип", "Дедлайн (день)", "Сдано (день)", "Опоздание", "Балл", "Вес, %"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Тип": st.column_config.TextColumn(
                "Тип",
                help="TMA = курсовая работа, CMA = тест, Exam = итоговый экзамен.",
            ),
            "Дедлайн (день)": st.column_config.NumberColumn(
                help="День от начала курса, до которого нужно было сдать.",
            ),
            "Сдано (день)": st.column_config.NumberColumn(
                help="День от начала курса, когда работа была фактически сдана.",
            ),
            "Опоздание": st.column_config.NumberColumn(
                help="Положительное значение = сдано с опозданием. Отрицательное = заранее.",
            ),
            "Балл": st.column_config.NumberColumn(
                help="Оценка за работу по 100-балльной шкале.",
                format="%.1f",
            ),
        },
    )
else:
    st.info("Студент не сдавал работ — это сильный сигнал риска отчисления.")

# Рекомендации
st.subheader("💡 Рекомендации куратору")
recs = []
if row["n_assessments"] == 0:
    recs.append("⚠️ **Срочный контакт.** Студент не сдал ни одной работы — высокий риск незаметного отчисления.")
if row["mean_score"] < 40 and row["n_assessments"] > 0:
    recs.append("📉 Низкие баллы по сданным работам — предложить консультацию по содержанию курса.")
if row["total_clicks"] < 100:
    recs.append("👻 Низкая активность в LMS — проверить технический доступ и мотивацию.")
if row["num_of_prev_attempts"] > 0:
    recs.append(f"🔁 {int(row['num_of_prev_attempts'])} предыдущих попыток — обсудить причины и стратегию.")
if not recs:
    recs.append("✅ Сильных красных флагов нет. Поддерживающий контакт по плану.")

for r in recs:
    st.markdown(r)

st.caption(
    "_Рекомендации сформулированы в духе growth mindset — "
    "исследования Civitas Learning показывают, что поддерживающая коммуникация повышает удержание "
    "на 1–10 п.п., тогда как сухие транзакционные уведомления — наоборот снижают._"
)
