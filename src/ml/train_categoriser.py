"""Train a LightGBM merchant categoriser on stg_transactions."""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sqlalchemy import text
import lightgbm as lgb

from src.utils.db import get_engine

MODEL_DIR = Path("src/ml/models")
REPORT_DIR = Path("data/processed")
MODEL_PATH = MODEL_DIR / "categoriser.joblib"
LABEL_ENCODER_PATH = MODEL_DIR / "categoriser_labels.joblib"
REPORT_PATH = REPORT_DIR / "eval_report.json"
CONF_MATRIX_PATH = REPORT_DIR / "confusion_matrix.png"

TRAIN_SQL = """
    SELECT
        transaction_id,
        description_raw,
        amount_gbp,
        EXTRACT(DOW  FROM transaction_at)::int AS day_of_week,
        EXTRACT(HOUR FROM transaction_at)::int AS hour_of_day,
        direction,
        category_hint AS label
    FROM staging.stg_transactions
"""


def load_training_data() -> pd.DataFrame:
    eng = get_engine()
    with eng.connect() as conn:
        result = conn.execute(text(TRAIN_SQL))
        rows = result.fetchall()
        cols = list(result.keys())
    return pd.DataFrame(rows, columns=cols)


def build_pipeline(num_classes: int) -> Pipeline:
    text_vec = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        min_df=1,
        max_features=2000,
        lowercase=True,
    )
    numeric_features = ["amount_gbp", "day_of_week", "hour_of_day", "is_debit"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("text", text_vec, "description_raw"),
            ("num", StandardScaler(), numeric_features),
        ]
    )

    clf = lgb.LGBMClassifier(
        objective="multiclass",
        num_class=num_classes,
        n_estimators=300,
        learning_rate=0.05,
        max_depth=-1,
        num_leaves=63,
        min_child_samples=5,
        random_state=42,
        verbose=-1,
    )
    return Pipeline([("features", preprocessor), ("clf", clf)])


def train_and_evaluate() -> dict:
    df = load_training_data()
    if df.empty:
        raise RuntimeError("No rows from staging.stg_transactions to train on.")

    df["is_debit"] = (df["direction"] == "DEBIT").astype(int)
    df["amount_gbp"] = df["amount_gbp"].astype(float)

    le = LabelEncoder()
    y = le.fit_transform(df["label"])
    X = df[["description_raw", "amount_gbp", "day_of_week", "hour_of_day", "is_debit"]]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    pipe = build_pipeline(num_classes=len(le.classes_))
    pipe.fit(X_train, y_train)

    y_pred = pipe.predict(X_test)
    target_names = list(le.classes_)
    report = classification_report(y_test, y_pred, target_names=target_names, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, y_pred).tolist()

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, MODEL_PATH)
    joblib.dump(le, LABEL_ENCODER_PATH)

    summary = {
        "trained_at": datetime.utcnow().isoformat() + "Z",
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "n_classes": int(len(le.classes_)),
        "classes": target_names,
        "macro_f1": float(report["macro avg"]["f1-score"]),
        "weighted_f1": float(report["weighted avg"]["f1-score"]),
        "accuracy": float(report["accuracy"]),
        "per_class": {
            name: {
                "precision": float(report[name]["precision"]),
                "recall": float(report[name]["recall"]),
                "f1": float(report[name]["f1-score"]),
                "support": int(report[name]["support"]),
            }
            for name in target_names
        },
        "confusion_matrix": cm,
    }
    REPORT_PATH.write_text(json.dumps(summary, indent=2))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 7))
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(len(target_names)))
        ax.set_yticks(range(len(target_names)))
        ax.set_xticklabels(target_names, rotation=45, ha="right")
        ax.set_yticklabels(target_names)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_title("Categoriser confusion matrix")
        for i in range(len(target_names)):
            for j in range(len(target_names)):
                ax.text(j, i, cm[i][j], ha="center", va="center", color="black", fontsize=8)
        fig.colorbar(im, ax=ax)
        fig.tight_layout()
        fig.savefig(CONF_MATRIX_PATH, dpi=120)
        plt.close(fig)
    except Exception as e:
        summary["confusion_matrix_image_error"] = str(e)

    return summary


if __name__ == "__main__":
    summary = train_and_evaluate()
    print(f"Trained on {summary['n_train']} rows, tested on {summary['n_test']}.")
    print(f"Macro F1: {summary['macro_f1']:.4f}  |  Weighted F1: {summary['weighted_f1']:.4f}  |  Accuracy: {summary['accuracy']:.4f}")
    print(f"Model:  {MODEL_PATH}")
    print(f"Report: {REPORT_PATH}")