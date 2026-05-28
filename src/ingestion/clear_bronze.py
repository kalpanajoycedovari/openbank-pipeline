"""Wipe raw.transactions. Used during development to test idempotency."""
from __future__ import annotations
from sqlalchemy import text
from src.utils.db import get_engine


def clear_bronze() -> int:
    eng = get_engine()
    with eng.begin() as conn:
        before = conn.execute(text("SELECT COUNT(*) FROM raw.transactions")).scalar() or 0
        conn.execute(text("TRUNCATE raw.transactions RESTART IDENTITY"))
    return before


if __name__ == "__main__":
    deleted = clear_bronze()
    print(f"Cleared raw.transactions ({deleted} rows removed)")