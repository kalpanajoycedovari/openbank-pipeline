"""Bronze layer quality assertions. Fails loudly if expectations are broken."""
from __future__ import annotations
from sqlalchemy import text
from src.utils.db import get_engine


class BronzeQualityError(AssertionError):
    """Raised when bronze fails a quality gate."""


def check_bronze_quality(min_rows: int = 100, max_hours_since_ingest: int = 25) -> dict:
    """Run all bronze quality checks. Returns stats dict or raises BronzeQualityError."""
    eng = get_engine()
    with eng.connect() as conn:
        stats = conn.execute(text("SELECT * FROM raw.bronze_stats")).mappings().first()
        if stats is None:
            raise BronzeQualityError("raw.bronze_stats returned no rows")

        if stats["row_count"] < min_rows:
            raise BronzeQualityError(
                f"row_count={stats['row_count']} below threshold {min_rows}"
            )

        if stats["hours_since_last_ingest"] is None or stats["hours_since_last_ingest"] > max_hours_since_ingest:
            raise BronzeQualityError(
                f"Bronze stale: hours_since_last_ingest={stats['hours_since_last_ingest']}"
            )

        nulls = conn.execute(
            text(
                "SELECT COUNT(*) FROM raw.transactions "
                "WHERE payload->>'transaction_id' IS NULL "
                "   OR payload->>'amount' IS NULL "
                "   OR payload->>'timestamp' IS NULL "
                "   OR payload->>'merchant_name' IS NULL"
            )
        ).scalar()
        if nulls and nulls > 0:
            raise BronzeQualityError(f"Found {nulls} rows with NULL critical fields")

        return dict(stats)


if __name__ == "__main__":
    result = check_bronze_quality()
    print("Bronze quality OK:")
    for k, v in result.items():
        print(f"  {k}: {v}")