"""Генерация графиков для реферата и презентации."""
from __future__ import annotations

import pickle
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "student_risk.sqlite"
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 100,
    "savefig.dpi": 130,
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

conn = sqlite3.connect(DB)
df = pd.read_sql("SELECT * FROM student_features", conn)
preds = pd.read_sql("SELECT * FROM student_predictions", conn)
df = df.merge(preds, on=["id_student", "code_module", "code_presentation"])
conn.close()

# === 1. Распределение целевой переменной ===
fig, ax = plt.subplots(figsize=(7, 4))
counts = df["final_result"].value_counts()
colors = {"Pass": "#2ca02c", "Distinction": "#1f77b4", "Fail": "#ff7f0e", "Withdrawn": "#d62728"}
bars = ax.bar(counts.index, counts.values, color=[colors.get(x, "gray") for x in counts.index])
for b, v in zip(bars, counts.values):
    ax.text(b.get_x() + b.get_width() / 2, v + 200, f"{v:,}".replace(",", " "),
            ha="center", fontsize=10)
ax.set_title("Распределение итоговых результатов студентов (OULAD)")
ax.set_ylabel("Количество студентов")
plt.tight_layout()
plt.savefig(FIG / "01_target_distribution.png", bbox_inches="tight")
plt.close()
print("✓ 01_target_distribution.png")

# === 2. Риск по полу / возрасту ===
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
g = df.groupby("gender")["risk_proba"].mean()
axes[0].bar(g.index, g.values, color=["#1f77b4", "#e377c2"])
axes[0].set_title("Средняя вероятность риска по полу")
axes[0].set_ylim(0, 1)
axes[0].set_ylabel("P(риск)")
for i, v in enumerate(g.values):
    axes[0].text(i, v + 0.02, f"{v:.1%}", ha="center")

g = df.groupby("age_band")["risk_proba"].mean().reindex(["0-35", "35-55", "55<="])
axes[1].bar(g.index, g.values, color="#1f77b4")
axes[1].set_title("Средняя вероятность риска по возрасту")
axes[1].set_ylim(0, 1)
axes[1].set_ylabel("P(риск)")
for i, v in enumerate(g.values):
    axes[1].text(i, v + 0.02, f"{v:.1%}", ha="center")
plt.tight_layout()
plt.savefig(FIG / "02_risk_by_demo.png", bbox_inches="tight")
plt.close()
print("✓ 02_risk_by_demo.png")

# === 3. Корреляция активности и риска ===
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
sample = df.sample(min(5000, len(df)), random_state=0)
axes[0].scatter(sample["total_clicks"].clip(upper=2000), sample["risk_proba"],
                alpha=0.2, s=10, c=sample["is_at_risk"], cmap="RdYlGn_r")
axes[0].set_xlabel("Всего кликов в LMS (clip @ 2000)")
axes[0].set_ylabel("Прогнозируемый риск")
axes[0].set_title("Активность в LMS vs. риск")

# Корреляция средний балл vs риск
sample_with_score = df[df["n_assessments"] > 0].sample(min(5000, (df["n_assessments"] > 0).sum()), random_state=0)
axes[1].scatter(sample_with_score["mean_score"], sample_with_score["risk_proba"],
                alpha=0.2, s=10, c=sample_with_score["is_at_risk"], cmap="RdYlGn_r")
axes[1].set_xlabel("Средний балл по ранним заданиям")
axes[1].set_ylabel("Прогнозируемый риск")
axes[1].set_title("Успеваемость vs. риск")
plt.tight_layout()
plt.savefig(FIG / "03_activity_vs_risk.png", bbox_inches="tight")
plt.close()
print("✓ 03_activity_vs_risk.png")

# === 4. ROC и PR кривые ===
from sklearn.metrics import roc_curve, precision_recall_curve, roc_auc_score, average_precision_score

with open(ROOT / "models" / "lgbm_calibrated.pkl", "rb") as f:
    cal = pickle.load(f)

# Берём весь набор как proxy для тестового (поскольку train был стратифицированно из этого)
FEATURES = [
    "gender", "imd_band_num", "age_band_num", "num_of_prev_attempts",
    "studied_credits", "disability", "highest_education",
    "code_module", "code_presentation", "module_presentation_length",
    "date_registration",
    "n_assessments", "mean_score", "min_score", "n_zero_scores", "n_late",
    "total_clicks", "active_days", "first_click_day", "last_click_day",
]
CAT = ["gender", "disability", "highest_education", "code_module", "code_presentation"]

X = df[FEATURES].copy()
for c in CAT:
    X[c] = X[c].astype("category")
y = df["is_at_risk"]

# Возьмём фиксированный сплит как в train.py
from sklearn.model_selection import train_test_split
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
proba_te = cal.predict_proba(X_te)[:, 1]

fpr, tpr, _ = roc_curve(y_te, proba_te)
prec, rec, _ = precision_recall_curve(y_te, proba_te)
auc = roc_auc_score(y_te, proba_te)
ap = average_precision_score(y_te, proba_te)

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(fpr, tpr, color="#1f77b4", lw=2, label=f"AUC = {auc:.3f}")
axes[0].plot([0, 1], [0, 1], "k--", alpha=0.4)
axes[0].set_xlabel("False Positive Rate")
axes[0].set_ylabel("True Positive Rate")
axes[0].set_title("ROC-кривая")
axes[0].legend(loc="lower right")

axes[1].plot(rec, prec, color="#2ca02c", lw=2, label=f"AP = {ap:.3f}")
axes[1].axhline(y_te.mean(), color="k", linestyle="--", alpha=0.4, label=f"Baseline ({y_te.mean():.2f})")
axes[1].set_xlabel("Recall")
axes[1].set_ylabel("Precision")
axes[1].set_title("Precision–Recall кривая")
axes[1].legend(loc="lower left")
plt.tight_layout()
plt.savefig(FIG / "04_roc_pr.png", bbox_inches="tight")
plt.close()
print(f"✓ 04_roc_pr.png (AUC={auc:.3f}, AP={ap:.3f})")

# === 5. SHAP summary plot ===
with open(ROOT / "models" / "lgbm_raw.pkl", "rb") as f:
    model = pickle.load(f)
explainer = shap.TreeExplainer(model)

sample = X_te.sample(min(2000, len(X_te)), random_state=0)
shap_values = explainer.shap_values(sample)
if isinstance(shap_values, list):
    shap_vals = shap_values[1]
else:
    shap_vals = shap_values

plt.figure(figsize=(8, 6))
shap.summary_plot(shap_vals, sample, plot_type="bar", show=False, max_display=12,
                  color="#1f77b4")
plt.title("Глобальная важность признаков (SHAP)")
plt.tight_layout()
plt.savefig(FIG / "05_shap_bar.png", bbox_inches="tight")
plt.close()
print("✓ 05_shap_bar.png")

plt.figure(figsize=(8, 6))
shap.summary_plot(shap_vals, sample, show=False, max_display=12)
plt.title("SHAP: распределение влияния признаков")
plt.tight_layout()
plt.savefig(FIG / "06_shap_summary.png", bbox_inches="tight")
plt.close()
print("✓ 06_shap_summary.png")

# === 7. Calibration plot ===
from sklearn.calibration import calibration_curve
prob_true, prob_pred = calibration_curve(y_te, proba_te, n_bins=10, strategy="quantile")
fig, ax = plt.subplots(figsize=(6, 5))
ax.plot([0, 1], [0, 1], "k--", alpha=0.4, label="Идеальная калибровка")
ax.plot(prob_pred, prob_true, "o-", color="#1f77b4", label="LightGBM + Isotonic")
ax.set_xlabel("Предсказанная вероятность")
ax.set_ylabel("Фактическая доля")
ax.set_title("Кривая калибровки")
ax.legend()
plt.tight_layout()
plt.savefig(FIG / "07_calibration.png", bbox_inches="tight")
plt.close()
print("✓ 07_calibration.png")

print(f"\nГотово. Файлы в {FIG}")
