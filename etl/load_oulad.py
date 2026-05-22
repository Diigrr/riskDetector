"""
ETL: загрузка OULAD из CSV в SQLite + витрины для модели.

Запуск:
    python etl/load_oulad.py

Ожидает CSV-файлы OULAD в data/raw/.
Создаёт data/student_risk.sqlite с нормализованными таблицами и
агрегированными витринами для обучения и дашборда.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "student_risk.sqlite"

# Сценарий: «раннее предупреждение» — используем только первые 33% курса
EARLY_FRACTION = 1 / 3


def load_csv(name: str) -> pd.DataFrame:
    """Читает CSV из data/raw/."""
    df = pd.read_csv(RAW / name)
    # пустые строки → NaN
    df = df.replace({"": np.nan})
    return df


def build_features() -> pd.DataFrame:
    """
    Создаёт витрину признаков на студента.
    Целевая переменная: is_at_risk = 1 если final_result in {Fail, Withdrawn}.
    """
    print("Чтение CSV...")
    student_info = load_csv("studentInfo.csv")
    student_reg = load_csv("studentRegistration.csv")
    assessments = load_csv("assessments.csv")
    student_ass = load_csv("studentAssessment.csv")
    courses = load_csv("courses.csv")
    print(f"  studentInfo: {len(student_info)} строк")
    print(f"  studentRegistration: {len(student_reg)} строк")
    print(f"  assessments: {len(assessments)} строк")
    print(f"  studentAssessment: {len(student_ass)} строк")
    print(f"  courses: {len(courses)} строк")

    # длина презентации курса
    student_info = student_info.merge(
        courses, on=["code_module", "code_presentation"], how="left"
    )
    student_info["early_cutoff_day"] = (
        student_info["module_presentation_length"] * EARLY_FRACTION
    ).astype(int)

    # ── Регистрация: дата регистрации (отриц. = до старта)
    student_info = student_info.merge(
        student_reg, on=["code_module", "code_presentation", "id_student"], how="left"
    )

    # ── Оценки за задания, поданные ДО early_cutoff
    print("Агрегация оценок (только ранний период)...")
    ass = assessments.merge(
        student_info[
            [
                "code_module",
                "code_presentation",
                "id_student",
                "early_cutoff_day",
            ]
        ],
        on=["code_module", "code_presentation"],
        how="left",
    )

    sa = student_ass.merge(
        ass[
            [
                "id_assessment",
                "code_module",
                "code_presentation",
                "id_student",
                "date",
                "weight",
                "assessment_type",
                "early_cutoff_day",
            ]
        ],
        on=["id_assessment", "id_student"],
        how="left",
    )

    # только задания с дедлайном в раннем периоде
    sa_early = sa[sa["date"] <= sa["early_cutoff_day"]].copy()
    sa_early["submitted_late"] = (sa_early["date_submitted"] > sa_early["date"]).astype(int)
    sa_early["score"] = sa_early["score"].fillna(0)  # не сдал = 0

    ass_features = (
        sa_early.groupby(["code_module", "code_presentation", "id_student"])
        .agg(
            n_assessments=("id_assessment", "count"),
            mean_score=("score", "mean"),
            min_score=("score", "min"),
            n_zero_scores=("score", lambda x: int((x == 0).sum())),
            n_late=("submitted_late", "sum"),
        )
        .reset_index()
    )

    # ── Кликстрим: агрегируем большой файл чанками
    print("Агрегация кликстрима по неделям (это может занять минуту)...")
    cutoff_by_module = (
        student_info[["code_module", "code_presentation", "early_cutoff_day"]]
        .drop_duplicates()
    )

    click_agg = []
    chunksize = 1_000_000
    for chunk in pd.read_csv(RAW / "studentVle.csv", chunksize=chunksize):
        chunk = chunk.merge(
            cutoff_by_module,
            on=["code_module", "code_presentation"],
            how="left",
        )
        chunk = chunk[chunk["date"] <= chunk["early_cutoff_day"]]
        agg = (
            chunk.groupby(["code_module", "code_presentation", "id_student"])
            .agg(
                total_clicks=("sum_click", "sum"),
                active_days=("date", "nunique"),
                first_click_day=("date", "min"),
                last_click_day=("date", "max"),
            )
            .reset_index()
        )
        click_agg.append(agg)

    clicks = pd.concat(click_agg, ignore_index=True)
    clicks = (
        clicks.groupby(["code_module", "code_presentation", "id_student"])
        .agg(
            total_clicks=("total_clicks", "sum"),
            active_days=("active_days", "sum"),
            first_click_day=("first_click_day", "min"),
            last_click_day=("last_click_day", "max"),
        )
        .reset_index()
    )

    # ── Сборка финальной витрины
    df = student_info.merge(
        ass_features,
        on=["code_module", "code_presentation", "id_student"],
        how="left",
    )
    df = df.merge(
        clicks,
        on=["code_module", "code_presentation", "id_student"],
        how="left",
    )

    # Заполнение NaN: студент без активности = 0
    for col in [
        "n_assessments",
        "mean_score",
        "min_score",
        "n_zero_scores",
        "n_late",
        "total_clicks",
        "active_days",
    ]:
        df[col] = df[col].fillna(0)
    df["first_click_day"] = df["first_click_day"].fillna(999)
    df["last_click_day"] = df["last_click_day"].fillna(-999)

    # Целевая переменная
    df["is_at_risk"] = df["final_result"].isin(["Fail", "Withdrawn"]).astype(int)

    # числовое кодирование imd_band и age_band
    imd_map = {
        "0-10%": 5, "10-20": 15, "20-30%": 25, "30-40%": 35, "40-50%": 45,
        "50-60%": 55, "60-70%": 65, "70-80%": 75, "80-90%": 85, "90-100%": 95,
    }
    df["imd_band_num"] = df["imd_band"].map(imd_map)
    age_map = {"0-35": 1, "35-55": 2, "55<=": 3}
    df["age_band_num"] = df["age_band"].map(age_map)

    print(f"Итоговая витрина: {len(df)} строк, доля риска = {df['is_at_risk'].mean():.2%}")
    return df


def write_sqlite(df: pd.DataFrame) -> None:
    """Пишет нормализованные таблицы и витрину в SQLite."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)

    # Витрина для модели и дашборда
    df.to_sql("student_features", conn, index=False)

    # Также сохраняем raw-таблицы для прозрачности и UI «детали»
    print("Сохранение исходных таблиц в SQLite...")
    for name in [
        "studentInfo",
        "studentRegistration",
        "assessments",
        "courses",
        "vle",
    ]:
        load_csv(f"{name}.csv").to_sql(name.lower(), conn, index=False)

    # studentAssessment отдельно — нужен в карточке студента
    load_csv("studentAssessment.csv").to_sql("studentassessment", conn, index=False)

    # studentVle НЕ сохраняем (10М+ строк раздует БД до 1ГБ).
    # Вместо него сохраняем агрегированные клики по неделям — для графика
    print("Агрегация кликов по неделям для графиков...")
    week_agg = []
    cutoff_by_module = pd.read_sql(
        "SELECT code_module, code_presentation, "
        "module_presentation_length FROM courses",
        conn,
    )
    for chunk in pd.read_csv(RAW / "studentVle.csv", chunksize=1_000_000):
        chunk["week"] = (chunk["date"] // 7).astype(int)
        agg = (
            chunk.groupby(
                ["code_module", "code_presentation", "id_student", "week"]
            )["sum_click"]
            .sum()
            .reset_index()
        )
        week_agg.append(agg)
    week_clicks = pd.concat(week_agg, ignore_index=True)
    week_clicks = (
        week_clicks.groupby(
            ["code_module", "code_presentation", "id_student", "week"]
        )["sum_click"]
        .sum()
        .reset_index()
    )
    week_clicks.to_sql("student_week_clicks", conn, index=False)

    # Индексы для скорости
    print("Создание индексов...")
    cur = conn.cursor()
    cur.execute("CREATE INDEX idx_sf_student ON student_features(id_student)")
    cur.execute("CREATE INDEX idx_sf_module ON student_features(code_module, code_presentation)")
    cur.execute(
        "CREATE INDEX idx_swc ON student_week_clicks(code_module, code_presentation, id_student)"
    )
    cur.execute(
        "CREATE INDEX idx_sa ON studentassessment(id_student)"
    )
    conn.commit()
    conn.close()

    size_mb = DB_PATH.stat().st_size / 1024 / 1024
    print(f"OK: {DB_PATH} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    df = build_features()
    write_sqlite(df)
