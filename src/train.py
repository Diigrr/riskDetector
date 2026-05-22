"""
Обучение модели предсказания риска отчисления.

Запуск:
    python src/train.py

Использует student_features из SQLite, обучает LightGBM,
калибрует вероятности, сохраняет модель и метрики.
"""

from __future__ import annotations

import json
import pickle
import sqlite3
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "student_risk.sqlite"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"

FEATURES = [
    # демография
    "gender",
    "imd_band_num",
    "age_band_num",
    "num_of_prev_attempts",
    "studied_credits",
    "disability",
    "highest_education",
    # курс
    "code_module",
    "code_presentation",
    "module_presentation_length",
    "date_registration",
    # ранние сигналы — задания
    "n_assessments",
    "mean_score",
    "min_score",
    "n_zero_scores",
    "n_late",
    # ранние сигналы — кликстрим
    "total_clicks",
    "active_days",
    "first_click_day",
    "last_click_day",
]
CATEGORICAL = [
    "gender",
    "disability",
    "highest_education",
    "code_module",
    "code_presentation",
]


def load_data() -> pd.DataFrame:
    conn = sqlite3.connect(DB)
    df = pd.read_sql("SELECT * FROM student_features", conn)
    conn.close()
    return df


def prepare(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    X = df[FEATURES].copy()
    for c in CATEGORICAL:
        X[c] = X[c].astype("category")
    y = df["is_at_risk"]
    return X, y


def train() -> dict:
    MODELS.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "figures").mkdir(exist_ok=True)

    print("Загрузка витрины...")
    df = load_data()
    X, y = prepare(df)

    # стратифицированный сплит
    X_train, X_test, y_train, y_test, df_train, df_test = train_test_split(
        X, y, df, test_size=0.2, random_state=42, stratify=y
    )

    print(f"Train: {len(X_train)}, Test: {len(X_test)}")
    print(f"Class balance (train): {y_train.mean():.3f}")

    # обучение LightGBM
    print("Обучение LightGBM...")
    model = lgb.LGBMClassifier(
        objective="binary",
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=30,
        random_state=42,
        n_jobs=-1,
        verbose=-1,
    )
    model.fit(
        X_train,
        y_train,
        categorical_feature=CATEGORICAL,
        eval_set=[(X_test, y_test)],
        callbacks=[lgb.early_stopping(20), lgb.log_evaluation(0)],
    )

    # калибровка вероятностей с CV (sklearn сам обучит K моделей)
    print("Калибровка вероятностей (isotonic, 3-fold CV)...")
    model2 = lgb.LGBMClassifier(
        objective="binary",
        n_estimators=model.best_iteration_ or 200,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=30,
        random_state=42,
        n_jobs=-1,
        verbose=-1,
    )
    cal = CalibratedClassifierCV(model2, method="isotonic", cv=3)
    cal.fit(X_train, y_train)
    # Отдельно обучим model2 на всём train для SHAP
    model2.fit(X_train, y_train, categorical_feature=CATEGORICAL)

    # метрики
    print("Оценка качества...")
    proba = cal.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)

    metrics = {
        "n_train": len(X_train),
        "n_test": len(X_test),
        "class_balance_train": float(y_train.mean()),
        "roc_auc": float(roc_auc_score(y_test, proba)),
        "pr_auc": float(average_precision_score(y_test, proba)),
        "f1": float(f1_score(y_test, pred)),
        "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
        "classification_report": classification_report(
            y_test, pred, output_dict=True
        ),
        "features": FEATURES,
        "categorical": CATEGORICAL,
    }

    # Precision@k — сколько из топ-K реально в риске
    for k in [50, 100, 500]:
        idx = np.argsort(-proba)[:k]
        precision_at_k = float(y_test.iloc[idx].mean())
        metrics[f"precision_at_{k}"] = precision_at_k

    print(f"  ROC-AUC: {metrics['roc_auc']:.4f}")
    print(f"  PR-AUC:  {metrics['pr_auc']:.4f}")
    print(f"  F1:      {metrics['f1']:.4f}")
    print(f"  P@50:    {metrics['precision_at_50']:.4f}")
    print(f"  P@100:   {metrics['precision_at_100']:.4f}")

    # SHAP — глобальная важность
    print("SHAP анализ...")
    # SHAP по TreeExplainer от raw LightGBM модели (не калиброванной)
    explainer = shap.TreeExplainer(model2)
    sample = X_test.sample(min(2000, len(X_test)), random_state=0)
    shap_values = explainer.shap_values(sample)
    if isinstance(shap_values, list):  # binary: list[0]=neg, list[1]=pos
        shap_pos = shap_values[1]
    else:
        shap_pos = shap_values

    mean_abs = np.abs(shap_pos).mean(axis=0)
    importance = (
        pd.DataFrame({"feature": FEATURES, "importance": mean_abs})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )
    importance.to_csv(REPORTS / "feature_importance.csv", index=False)
    metrics["top_features"] = importance.head(10).to_dict(orient="records")

    # Сохраняем
    print("Сохранение артефактов...")
    with open(MODELS / "lgbm_calibrated.pkl", "wb") as f:
        pickle.dump(cal, f)
    with open(MODELS / "lgbm_raw.pkl", "wb") as f:
        pickle.dump(model2, f)
    # SHAP explainer не сохраняем — он создаётся на лету из модели,
    # т.к. pickle SHAP не переносится между версиями Python

    # Пишем предсказания для всех студентов — пригодится дашборду
    print("Расчёт предсказаний для всех студентов...")
    all_proba = cal.predict_proba(X)[:, 1]
    conn = sqlite3.connect(DB)
    pred_df = df[
        ["code_module", "code_presentation", "id_student"]
    ].copy()
    pred_df["risk_proba"] = all_proba
    pred_df.to_sql("student_predictions", conn, if_exists="replace", index=False)
    conn.execute(
        "CREATE INDEX idx_pred_student ON student_predictions(id_student)"
    )
    conn.commit()
    conn.close()

    with open(REPORTS / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print("Готово.")
    return metrics


if __name__ == "__main__":
    train()
