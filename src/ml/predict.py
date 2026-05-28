"""Score transactions through the trained categoriser, write to ml.transaction_categories."""
from __future__ import annotations
import uuid
from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy import text

from src.utils.db import get_engine

MODEL_PATH = Path("src/ml/models/categoriser.joblib")
LABEL_ENCODER_PATH = Path("src/ml/models/categoriser_labels.joblib")

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS ml.transaction_categories (
    transaction_id   TEXT        PRIMARY KEY,
    predicted_label  TEXT        NOT NULL,
    confidence       NUMERIC(6, 4) NOT NULL,
    model_version    TEXT        NOT NULL,
    scored_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_ml_txn_cat_label
    ON ml.transaction_categories (predicted_label);
"""

UPSERT_SQL = """
INSERT INTO ml.transaction_categories
    (transaction_id, predicted_label, confidence, model_version, scored_at)
VALUES (:transaction_id, :predicted_label, :confidence, :model_version, NOW())
ON CONFLICT (transaction_id) DO UPDATE
    SET predicted_label = EXCLUDED.predicted_label,
        confidence      = EXCLUDED.confidence,
        model_version   = EXCLUDED.model_version,
        scored_at       = EXCLUDED.scored_at;
"""

FETCH_SQL = """
    SELECT
        transaction_id,
        description_raw,
        amount_gbp,
        EXTRACT(DOW  FROM transaction_at)::int AS day_of_week,
        EXTRACT(HOUR FROM transaction_at)::int AS hour_of_day,
        direction
    FROM staging.stg_transactions
"""


def ensure_ml_table() -> None:
    eng = get_engine()
    with eng.begin() as conn:
        conn.execute(text(CREATE_TABLE_SQL))


def fetch_transactions() -> pd.DataFrame:
    eng = get_engine()
    with eng.connect() as conn:
        result = conn.execute(text(FETCH_SQL))
        rows = result.fetchall()
        cols = list(result.keys())
    return pd.DataFrame(rows, columns=cols)


def score_all(model_version: str | None = None) -> dict:
    ensure_ml_table()
    pipe = joblib.load(MODEL_PATH)
    le = joblib.load(LABEL_ENCODER_PATH)
    model_version = model_version or f"lgbm-{uuid.uuid5(uuid.NAMESPACE_DNS, str(MODEL_PATH.stat().st_mtime)).hex[:8]}"

    df = fetch_transactions()
    if df.empty:
        return {"scored": 0, "model_version": model_version}

    df["is_debit"] = (df["direction"] == "DEBIT").astype(int)
    df["amount_gbp"] = df["amount_gbp"].astype(float)
    X = df[["description_raw", "amount_gbp", "day_of_week", "hour_of_day", "is_debit"]]

    proba = pipe.predict_proba(X)
    pred_idx = proba.argmax(axis=1)
    pred_labels = le.inverse_transform(pred_idx)
    confidences = proba.max(axis=1)

    eng = get_engine()
    written = 0
    with eng.begin() as conn:
        for tid, label, conf in zip(df["transaction_id"], pred_labels, confidences):
            conn.execute(
                text(UPSERT_SQL),
                {
                    "transaction_id": tid,
                    "predicted_label": str(label),
                    "confidence": float(round(conf, 4)),
                    "model_version": model_version,
                },
            )
            written += 1

    return {"scored": written, "model_version": model_version}


if __name__ == "__main__":
    result = score_all()
    print(f"Scored {result['scored']} rows. Model: {result['model_version']}")