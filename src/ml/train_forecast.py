"""Train a Prophet cashflow forecast on marts.fct_cashflow_daily.

Pulls daily net cashflow from the gold layer, fits Prophet with weekly +
monthly seasonality, forecasts the next 90 days, and upserts to
ml.cashflow_forecast. Also runs Prophet's cross_validation to compute MAE
and MAPE, writing the eval summary to data/processed/forecast_eval.json.
"""
from __future__ import annotations
import json
import logging
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd
from prophet import Prophet
from prophet.diagnostics import cross_validation, performance_metrics
from sqlalchemy import text

from src.utils.db import get_engine

# Silence Prophet's chatty cmdstan logger
logging.getLogger("prophet").setLevel(logging.WARNING)
logging.getLogger("cmdstanpy").setLevel(logging.WARNING)

REPORT_DIR = Path("data/processed")
REPORT_PATH = REPORT_DIR / "forecast_eval.json"
FORECAST_HORIZON_DAYS = 90

FETCH_SQL = """
    SELECT date::timestamp AS ds, net_flow_gbp::float AS y
    FROM marts.fct_cashflow_daily
    ORDER BY date
"""

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS ml.cashflow_forecast (
    forecast_run_id   UUID        NOT NULL,
    forecast_for_date DATE        NOT NULL,
    yhat              NUMERIC(14, 2) NOT NULL,
    yhat_lower        NUMERIC(14, 2) NOT NULL,
    yhat_upper        NUMERIC(14, 2) NOT NULL,
    trained_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (forecast_run_id, forecast_for_date)
);
CREATE INDEX IF NOT EXISTS ix_ml_cashflow_forecast_date
    ON ml.cashflow_forecast (forecast_for_date);
"""

INSERT_SQL = """
INSERT INTO ml.cashflow_forecast
    (forecast_run_id, forecast_for_date, yhat, yhat_lower, yhat_upper)
VALUES (:run_id, :ds, :yhat, :lower, :upper)
"""


def fetch_history() -> pd.DataFrame:
    eng = get_engine()
    with eng.connect() as conn:
        result = conn.execute(text(FETCH_SQL))
        rows = result.fetchall()
        cols = list(result.keys())
    return pd.DataFrame(rows, columns=cols)


def fit_and_forecast(df: pd.DataFrame) -> tuple[Prophet, pd.DataFrame]:
    model = Prophet(
        yearly_seasonality=False,
        weekly_seasonality=True,
        daily_seasonality=False,
        seasonality_mode="additive",
        changepoint_prior_scale=0.05,
        interval_width=0.8,
    )
    model.add_seasonality(name="monthly", period=30.5, fourier_order=5)
    model.fit(df)

    future = model.make_future_dataframe(periods=FORECAST_HORIZON_DAYS, freq="D")
    forecast = model.predict(future)
    return model, forecast


def evaluate(model: Prophet) -> dict:
    try:
        cv = cross_validation(
            model,
            initial="180 days",
            period="30 days",
            horizon="30 days",
            parallel=None,
            disable_tqdm=True,
        )
        metrics = performance_metrics(cv, rolling_window=1)
        return {
            "mae_gbp": float(metrics["mae"].iloc[-1]),
            "rmse_gbp": float(metrics["rmse"].iloc[-1]),
            "mape": float(metrics["mape"].iloc[-1]) if "mape" in metrics else None,
            "coverage": float(metrics["coverage"].iloc[-1]) if "coverage" in metrics else None,
        }
    except Exception as e:
        return {"error": str(e)}


def upsert_forecast(forecast: pd.DataFrame, history_end: pd.Timestamp) -> dict:
    eng = get_engine()
    with eng.begin() as conn:
        conn.execute(text(CREATE_TABLE_SQL))

    future_only = forecast[forecast["ds"] > history_end].copy()
    run_id = uuid.uuid4()
    written = 0
    with eng.begin() as conn:
        for _, row in future_only.iterrows():
            conn.execute(
                text(INSERT_SQL),
                {
                    "run_id": str(run_id),
                    "ds": row["ds"].date(),
                    "yhat": float(round(row["yhat"], 2)),
                    "lower": float(round(row["yhat_lower"], 2)),
                    "upper": float(round(row["yhat_upper"], 2)),
                },
            )
            written += 1
    return {"forecast_run_id": str(run_id), "rows_written": written}


def train_forecast_and_score() -> dict:
    df = fetch_history()
    if df.empty or len(df) < 60:
        raise RuntimeError(f"Need at least 60 days of cashflow history, got {len(df)}.")

    model, forecast = fit_and_forecast(df)
    eval_metrics = evaluate(model)
    write_result = upsert_forecast(forecast, df["ds"].max())

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "trained_at": datetime.utcnow().isoformat() + "Z",
        "history_days": int(len(df)),
        "horizon_days": FORECAST_HORIZON_DAYS,
        "forecast_run_id": write_result["forecast_run_id"],
        "rows_written": write_result["rows_written"],
        "evaluation": eval_metrics,
    }
    REPORT_PATH.write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    summary = train_forecast_and_score()
    print(f"Forecast trained on {summary['history_days']} days of history.")
    print(f"Wrote {summary['rows_written']} future days to ml.cashflow_forecast.")
    print(f"Eval: {summary['evaluation']}")