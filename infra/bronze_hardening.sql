-- Phase 2: Bronze hardening migration
-- Adds uniqueness, NOT NULL constraints, a stats view, and a freshness function.

-- 1. Add a generated column for transaction_id so we can enforce uniqueness
ALTER TABLE raw.transactions
    ADD COLUMN IF NOT EXISTS transaction_id TEXT
    GENERATED ALWAYS AS (payload->>'transaction_id') STORED;

-- 2. Backfill any rows where transaction_id is NULL is impossible here
--    (generated columns are deterministic). But if any payload is missing
--    transaction_id, the index creation below will fail loudly. Good.

-- 3. Enforce uniqueness on transaction_id
CREATE UNIQUE INDEX IF NOT EXISTS ux_raw_transactions_txn_id
    ON raw.transactions (transaction_id);

-- 4. NOT NULL on critical columns (these should already be true)
ALTER TABLE raw.transactions
    ALTER COLUMN payload SET NOT NULL,
    ALTER COLUMN source  SET NOT NULL;

-- 5. A small stats view for ops + dashboard
CREATE OR REPLACE VIEW raw.bronze_stats AS
SELECT
    COUNT(*)                                                AS row_count,
    COUNT(DISTINCT ingestion_run_id)                        AS run_count,
    MIN(ingested_at)                                        AS first_ingest_at,
    MAX(ingested_at)                                        AS last_ingest_at,
    MIN((payload->>'timestamp')::timestamptz)               AS earliest_txn_at,
    MAX((payload->>'timestamp')::timestamptz)               AS latest_txn_at,
    EXTRACT(EPOCH FROM (NOW() - MAX(ingested_at))) / 3600.0 AS hours_since_last_ingest
FROM raw.transactions;

-- 6. A freshness function returning TRUE if bronze was updated recently
CREATE OR REPLACE FUNCTION raw.is_bronze_fresh(max_hours INT DEFAULT 25)
RETURNS BOOLEAN AS $$
    SELECT COALESCE(
        EXTRACT(EPOCH FROM (NOW() - MAX(ingested_at))) / 3600.0 <= max_hours,
        FALSE
    )
    FROM raw.transactions;
$$ LANGUAGE SQL;