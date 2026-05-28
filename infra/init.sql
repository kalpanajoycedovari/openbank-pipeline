-- Bronze: raw ingested data
CREATE SCHEMA IF NOT EXISTS raw;

-- Silver: cleaned, typed, deduped (dbt staging models land here)
CREATE SCHEMA IF NOT EXISTS staging;

-- Gold: business-ready marts (dbt marts models land here)
CREATE SCHEMA IF NOT EXISTS marts;

-- ML predictions and feature artefacts
CREATE SCHEMA IF NOT EXISTS ml;