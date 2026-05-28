"""Synthetic UK Open Banking transaction generator.

Phase 2.1: transaction_id is deterministic (uuid5 over merchant + timestamp + amount).
This makes the bronze layer truly idempotent — re-running with the same seed and
date range produces the same transaction_ids, which the unique constraint dedupes.
"""
from __future__ import annotations
import json
import random
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from faker import Faker

from src.ingestion.merchants import UK_MERCHANTS, Merchant

fake = Faker("en_GB")

# Fixed namespace so uuid5 is stable across runs and machines.
TXN_NAMESPACE = uuid.UUID("8f4e1b9c-2d3a-4f5e-9b8c-1a2b3c4d5e6f")


def _round_amount(low: float, high: float) -> float:
    if low == high:
        return round(low, 2)
    return round(random.uniform(low, high), 2)


def _deterministic_txn_id(merchant: Merchant, ts: datetime, amount: float, account_id: str) -> str:
    key = f"{account_id}|{merchant.raw_description}|{ts.isoformat()}|{amount:.2f}"
    return str(uuid.uuid5(TXN_NAMESPACE, key))


def _txn_dates_for(merchant: Merchant, start: date, end: date) -> list[date]:
    days = (end - start).days
    dates: list[date] = []
    if merchant.cadence == "daily":
        for d in range(days + 1):
            if random.random() < min(merchant.probability, 1.0):
                dates.append(start + timedelta(days=d))
    elif merchant.cadence == "weekly":
        n_weeks = days // 7
        for _ in range(int(n_weeks * merchant.probability)):
            dates.append(start + timedelta(days=random.randint(0, days)))
    elif merchant.cadence == "biweekly":
        for w in range(0, days, 14):
            dates.append(start + timedelta(days=w + random.randint(0, 5)))
    elif merchant.cadence == "monthly":
        cur = start.replace(day=min(start.day, 28))
        while cur <= end:
            if random.random() < merchant.probability:
                dates.append(cur)
            month = cur.month + 1
            year = cur.year + (month - 1) // 12
            month = ((month - 1) % 12) + 1
            cur = cur.replace(year=year, month=month)
    elif merchant.cadence == "quarterly":
        cur = start
        while cur <= end:
            dates.append(cur)
            cur += timedelta(days=90)
    elif merchant.cadence == "yearly":
        if random.random() < merchant.probability:
            dates.append(start + timedelta(days=random.randint(0, days)))
    elif merchant.cadence == "random":
        expected = max(1, int(days * merchant.probability / 7))
        for _ in range(expected):
            dates.append(start + timedelta(days=random.randint(0, days)))
    return sorted(d for d in dates if start <= d <= end)


def _build_txn(merchant: Merchant, txn_date: date, account_id: str, running_balance: float) -> tuple[dict[str, Any], float]:
    amount = _round_amount(merchant.amount_min, merchant.amount_max)
    signed = amount if merchant.direction == "CREDIT" else -amount
    new_balance = round(running_balance + signed, 2)
    ts = datetime.combine(txn_date, datetime.min.time()) + timedelta(
        hours=random.randint(7, 22), minutes=random.randint(0, 59)
    )
    txn_id = _deterministic_txn_id(merchant, ts, amount, account_id)
    return {
        "transaction_id": txn_id,
        "account_id": account_id,
        "timestamp": ts.isoformat(),
        "amount": amount,
        "currency": "GBP",
        "description": merchant.raw_description,
        "merchant_name": merchant.name,
        "transaction_type": merchant.direction,
        "transaction_category": "PURCHASE" if merchant.direction == "DEBIT" else "DEPOSIT",
        "running_balance": {"amount": new_balance, "currency": "GBP"},
        "category_hint": merchant.category_hint,
        "meta": {
            "provider_source": "synthetic_v1",
            "ingestion_run_id": None,
        },
    }, new_balance


def generate_transactions(
    start: date,
    end: date,
    account_id: str | None = None,
    starting_balance: float = 2500.0,
    seed: int | None = 42,
) -> list[dict[str, Any]]:
    if seed is not None:
        random.seed(seed)
        Faker.seed(seed)
    # Account id derived deterministically from seed too, so reruns match.
    if account_id is None:
        account_id = f"acct_{uuid.uuid5(TXN_NAMESPACE, f'account-{seed}').hex[:8]}"
    txns: list[tuple[datetime, dict[str, Any]]] = []
    for merchant in UK_MERCHANTS:
        for d in _txn_dates_for(merchant, start, end):
            txns.append((datetime.combine(d, datetime.min.time()), {"merchant": merchant, "date": d}))
    txns.sort(key=lambda t: t[0])

    out: list[dict[str, Any]] = []
    balance = starting_balance
    for _, payload in txns:
        txn, balance = _build_txn(payload["merchant"], payload["date"], account_id, balance)
        out.append(txn)
    return out


def write_jsonl(transactions: list[dict[str, Any]], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for txn in transactions:
            f.write(json.dumps(txn) + "\n")
    return path


if __name__ == "__main__":
    today = date.today()
    txns = generate_transactions(start=today - timedelta(days=365), end=today)
    out = write_jsonl(txns, Path("data/raw/synthetic_transactions.jsonl"))
    print(f"Wrote {len(txns)} transactions to {out}")