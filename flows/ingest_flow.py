"""Prefect flow: ingest -> bronze -> quality -> dbt build -> ML categoriser -> Prophet forecast."""
from __future__ import annotations
import subprocess
from datetime import date, timedelta
from pathlib import Path

from prefect import flow, task, get_run_logger

from src.ingestion.synthetic_generator import generate_transactions, write_jsonl
from src.ingestion.bronze_loader import load_jsonl_to_bronze
from src.ingestion.quality_checks import check_bronze_quality
from src.ml.predict import score_all
from src.ml.train_forecast import train_forecast_and_score


@task(retries=2, retry_delay_seconds=5)
def generate_synthetic(days_back: int, seed: int | None) -> Path:
    end = date.today()
    start = end - timedelta(days=days_back)
    txns = generate_transactions(start=start, end=end, seed=seed)
    out = write_jsonl(txns, Path("data/raw/synthetic_transactions.jsonl"))
    return out


@task(retries=2, retry_delay_seconds=5)
def load_to_bronze(jsonl_path: Path) -> dict:
    return load_jsonl_to_bronze(jsonl_path, source="synthetic_v1")


@task
def quality_gate() -> dict:
    return check_bronze_quality()


@task(retries=1, retry_delay_seconds=5)
def run_dbt_build() -> str:
    result = subprocess.run(
        ["dbt", "build", "--project-dir", "dbt_project", "--profiles-dir", "dbt_project"],
        capture_output=True,
        text=True,
        shell=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"dbt build failed:\n{result.stdout}\n{result.stderr}")
    return result.stdout.splitlines()[-1] if result.stdout else "dbt build complete"


@task
def score_transactions() -> dict:
    return score_all()


@task
def forecast_cashflow() -> dict:
    return train_forecast_and_score()


@flow(name="openbank-pipeline")
def pipeline(days_back: int = 365, seed: int | None = 42) -> dict:
    logger = get_run_logger()
    logger.info(f"Generating {days_back} days of synthetic transactions (seed={seed})")
    path = generate_synthetic(days_back, seed)
    load_result = load_to_bronze(path)
    logger.info(f"Bronze load: {load_result}")
    stats = quality_gate()
    logger.info(f"Bronze quality OK: row_count={stats['row_count']} runs={stats['run_count']}")
    dbt_summary = run_dbt_build()
    logger.info(f"dbt build: {dbt_summary}")
    score_result = score_transactions()
    logger.info(f"ML scoring: {score_result}")
    forecast_result = forecast_cashflow()
    logger.info(
        f"Forecast: {forecast_result['rows_written']} days written, "
        f"MAE=£{forecast_result['evaluation'].get('mae_gbp', 'n/a'):.2f}"
    )
    return {
        "load": load_result,
        "bronze_stats": stats,
        "dbt": dbt_summary,
        "scoring": score_result,
        "forecast": forecast_result,
    }


if __name__ == "__main__":
    pipeline()