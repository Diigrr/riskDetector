"""
Инструменты, доступные LLM-агенту через function calling.
Каждая функция возвращает JSON-сериализуемый словарь.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent
DB = ROOT / "data" / "student_risk.sqlite"


def _conn() -> sqlite3.Connection:
    return sqlite3.connect(DB)


def get_at_risk_students(
    code_module: str | None = None,
    code_presentation: str | None = None,
    threshold: float = 0.7,
    limit: int = 20,
) -> dict[str, Any]:
    """Возвращает топ студентов в зоне риска."""
    conn = _conn()
    where = ["p.risk_proba >= ?"]
    params: list[Any] = [float(threshold)]
    if code_module:
        where.append("f.code_module = ?")
        params.append(code_module)
    if code_presentation:
        where.append("f.code_presentation = ?")
        params.append(code_presentation)
    where_sql = " AND ".join(where)
    params.append(int(limit))

    q = f"""
        SELECT f.id_student, f.code_module, f.code_presentation,
               f.gender, f.age_band, f.region,
               f.n_assessments, f.mean_score, f.total_clicks,
               p.risk_proba
        FROM student_features f
        JOIN student_predictions p
          ON f.id_student = p.id_student
         AND f.code_module = p.code_module
         AND f.code_presentation = p.code_presentation
        WHERE {where_sql}
        ORDER BY p.risk_proba DESC
        LIMIT ?
    """
    df = pd.read_sql(q, conn, params=params)
    conn.close()
    return {
        "count": len(df),
        "filters": {
            "code_module": code_module,
            "code_presentation": code_presentation,
            "threshold": threshold,
        },
        "students": df.to_dict(orient="records"),
    }


def get_student_profile(id_student: int) -> dict[str, Any]:
    """Возвращает все записи студента (по всем курсам, на которых он учится)."""
    conn = _conn()
    df = pd.read_sql(
        """
        SELECT f.id_student, f.code_module, f.code_presentation,
               f.gender, f.age_band, f.region, f.imd_band,
               f.highest_education, f.disability,
               f.num_of_prev_attempts, f.studied_credits,
               f.n_assessments, f.mean_score, f.min_score,
               f.n_zero_scores, f.n_late,
               f.total_clicks, f.active_days,
               f.final_result, p.risk_proba
        FROM student_features f
        LEFT JOIN student_predictions p
          ON f.id_student = p.id_student
         AND f.code_module = p.code_module
         AND f.code_presentation = p.code_presentation
        WHERE f.id_student = ?
        """,
        conn,
        params=(int(id_student),),
    )
    conn.close()
    if len(df) == 0:
        return {"error": f"Студент {id_student} не найден"}
    return {"id_student": int(id_student), "records": df.to_dict(orient="records")}


def get_module_stats(
    code_module: str | None = None, code_presentation: str | None = None
) -> dict[str, Any]:
    """Возвращает агрегированную статистику по модулю(-ям)."""
    conn = _conn()
    where = []
    params: list[Any] = []
    if code_module:
        where.append("f.code_module = ?")
        params.append(code_module)
    if code_presentation:
        where.append("f.code_presentation = ?")
        params.append(code_presentation)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    q = f"""
        SELECT f.code_module, f.code_presentation,
               COUNT(*) AS n_students,
               SUM(CASE WHEN p.risk_proba >= 0.7 THEN 1 ELSE 0 END) AS n_high_risk,
               AVG(p.risk_proba) AS avg_risk,
               SUM(CASE WHEN f.final_result = 'Withdrawn' THEN 1 ELSE 0 END) AS n_withdrawn,
               SUM(CASE WHEN f.final_result = 'Fail' THEN 1 ELSE 0 END) AS n_fail,
               SUM(CASE WHEN f.final_result = 'Pass' THEN 1 ELSE 0 END) AS n_pass,
               SUM(CASE WHEN f.final_result = 'Distinction' THEN 1 ELSE 0 END) AS n_distinction
        FROM student_features f
        JOIN student_predictions p
          ON f.id_student = p.id_student
         AND f.code_module = p.code_module
         AND f.code_presentation = p.code_presentation
        {where_sql}
        GROUP BY f.code_module, f.code_presentation
        ORDER BY avg_risk DESC
    """
    df = pd.read_sql(q, conn, params=params)
    conn.close()
    return {"groups": df.to_dict(orient="records")}


def compare_groups(
    group_by: str = "gender", code_module: str | None = None
) -> dict[str, Any]:
    """Сравнение групп по риску. group_by: gender, age_band, region, highest_education, disability, imd_band."""
    allowed = {"gender", "age_band", "region", "highest_education", "disability", "imd_band"}
    if group_by not in allowed:
        return {
            "error": f"group_by должен быть одним из: {sorted(allowed)}",
        }
    conn = _conn()
    where = []
    params: list[Any] = []
    if code_module:
        where.append("f.code_module = ?")
        params.append(code_module)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    q = f"""
        SELECT f.{group_by} AS grp,
               COUNT(*) AS n_students,
               AVG(p.risk_proba) AS avg_risk,
               SUM(CASE WHEN p.risk_proba >= 0.7 THEN 1 ELSE 0 END) AS n_high_risk
        FROM student_features f
        JOIN student_predictions p
          ON f.id_student = p.id_student
         AND f.code_module = p.code_module
         AND f.code_presentation = p.code_presentation
        {where_sql}
        GROUP BY f.{group_by}
        ORDER BY avg_risk DESC
    """
    df = pd.read_sql(q, conn, params=params)
    conn.close()
    return {"group_by": group_by, "groups": df.to_dict(orient="records")}


def list_modules() -> dict[str, Any]:
    """Список всех модулей и презентаций."""
    conn = _conn()
    df = pd.read_sql(
        "SELECT code_module, code_presentation, module_presentation_length "
        "FROM courses ORDER BY code_module, code_presentation",
        conn,
    )
    conn.close()
    return {"modules": df.to_dict(orient="records")}


# ── Схемы для OpenAI function calling
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_at_risk_students",
            "description": "Возвращает топ студентов в зоне риска отчисления, отсортированных по убыванию вероятности. Используй, если деканат спрашивает 'покажи студентов в риске', 'кто рискует на курсе X' и т.п.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code_module": {"type": "string", "description": "Код модуля, например 'AAA', 'BBB'. Опционально."},
                    "code_presentation": {"type": "string", "description": "Код презентации, например '2014J'. Опционально."},
                    "threshold": {"type": "number", "description": "Порог риска от 0 до 1, по умолчанию 0.7"},
                    "limit": {"type": "integer", "description": "Сколько студентов вернуть, по умолчанию 20"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_student_profile",
            "description": "Возвращает полный профиль студента (демография, активность, риск) по его ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_student": {"type": "integer", "description": "Числовой ID студента"},
                },
                "required": ["id_student"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_module_stats",
            "description": "Агрегированная статистика по модулю или всем модулям: сколько студентов, средний риск, распределение результатов.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code_module": {"type": "string"},
                    "code_presentation": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_groups",
            "description": "Сравнивает группы студентов по среднему риску. Используй когда деканат хочет понять, какие группы (по полу, возрасту, региону, образованию, инвалидности, депривации) больше в риске.",
            "parameters": {
                "type": "object",
                "properties": {
                    "group_by": {
                        "type": "string",
                        "enum": ["gender", "age_band", "region", "highest_education", "disability", "imd_band"],
                    },
                    "code_module": {"type": "string"},
                },
                "required": ["group_by"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_modules",
            "description": "Список всех модулей и презентаций в системе.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

TOOL_REGISTRY = {
    "get_at_risk_students": get_at_risk_students,
    "get_student_profile": get_student_profile,
    "get_module_stats": get_module_stats,
    "compare_groups": compare_groups,
    "list_modules": list_modules,
}
