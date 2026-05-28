"""Bronze loader. Reads JSONL of raw transactions and writes to raw.transactions.

Phase 2: Idempotent. Re-running the flow with the same source data will not
duplicate rows. Uses ON CONFLICT DO NOTHING against the unique index on
transaction_id (the generated column added in bronze_hardening.sql).
"""
from __future__ import annotations
import json
import uuid
from pathlib import Path

from sqlalchemy import text

from src.utils.db import get_engine

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS raw.transactions (
    id               BIGSERIAL PRIMARY KEY,
    ingestion_run_id UUID        NOT NULL,
    ingested_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source           TEXT        NOT NULL,
    payload          JSONB       NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_raw_transactions_run
    ON raw.transactions (ingestion_run_id);
"""

INSERT_SQL = """
INSERT INTO raw.transactions (ingestion_run_id, source, payload)
VALUES (:run_id, :source, CAST(:payload AS JSONB))
ON CONFLICT (transaction_id) DO NOTHING
"""


def ensure_bronze_table() -> None:
    eng = get_engine()
    with eng.begin() as conn:
        conn.execute(text(CREATE_TABLE_SQL))


def load_jsonl_to_bronze(jsonl_path: Path, source: str = "synthetic_v1") -> dict:
    ensure_bronze_table()
    run_id = uuid.uuid4()
    eng = get_engine()
    seen = 0
    inserted = 0
    with jsonl_path.open("r", encoding="utf-8") as f, eng.begin() as conn:
        for line in f:
            line = line.strip()
            if not line:
                continue
            seen += 1
            payload = json.loads(line)
            payload.setdefault("meta", {})["ingestion_run_id"] = str(run_id)
            result = conn.execute(
                text(INSERT_SQL),
                {"run_id": str(run_id), "source": source, "payload": json.dumps(payload)},
            )
            inserted += result.rowcount
    skipped = seen - inserted
    return {
        "ingestion_run_id": str(run_id),
        "rows_seen": seen,
        "rows_inserted": inserted,
        "rows_skipped_duplicate": skipped,
        "source": source,
    }


if __name__ == "__main__":
    result = load_jsonl_to_bronze(Path("data/raw/synthetic_transactions.jsonl"))
    print(f"Bronze load complete: {result}")