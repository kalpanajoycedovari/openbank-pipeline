# UK Open Banking Personal Finance Pipeline

End-to-end data engineering and analytics pipeline that ingests UK bank transactions from the TrueLayer Open Banking Sandbox, processes them through a medallion architecture, classifies merchants with a LightGBM model, forecasts cashflow with Prophet, and surfaces insights through a Streamlit dashboard.

## Architecture

TrueLayer Sandbox API
        v
  Bronze (Postgres raw schema)   full JSON, no transforms
        v
  Silver (dbt staging)           flattened, typed, deduplicated
        v
  ML enrichment                  LightGBM merchant categoriser
        v
  Gold (dbt marts)               monthly spend, category trends, recurring subscriptions, savings rate, forecast
        v
  Streamlit dashboard

Orchestrated by Prefect. Data quality gated by Great Expectations. CI by GitHub Actions.

## Stack

Python 3.11, PostgreSQL 16, dbt-core, Prefect 2.x, scikit-learn, LightGBM, Prophet, Streamlit, Great Expectations, Docker.

## Quick start

1. Copy .env.example to .env and fill in credentials.
2. docker-compose up -d
3. python -m venv venv and activate it.
4. pip install -r requirements.txt
5. python -m prefect.flows.full_pipeline_flow
6. streamlit run dashboard/app.py

## Project structure

prefect/        Prefect flows (orchestration)
src/            Ingestion, ML training and scoring, utilities
dbt_project/    dbt models (staging, intermediate, marts)
dashboard/      Streamlit app
great_expectations/  Data quality suites
tests/          pytest suite
notebooks/      EDA
infra/          init.sql for Postgres schemas

## Phase status

Phase 0 scaffold              complete
Phase 1 ingestion             in progress
Phase 2 bronze layer          pending
Phase 3 silver (dbt)          pending
Phase 4 ML categoriser        pending
Phase 5 gold marts            pending
Phase 6 forecasting           pending
Phase 7 orchestration         pending
Phase 8 dashboard             pending
Phase 9 data quality          pending
Phase 10 CI/CD                pending

## Author

Kalpana Joyce Dovari
LinkedIn: https://linkedin.com/in/kalpanajoycedovari
Portfolio: https://joycedovari.vercel.app