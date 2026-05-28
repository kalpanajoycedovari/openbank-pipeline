{{ config(materialized='table', schema='marts') }}

with txn as (
    select * from {{ ref('stg_transactions') }}
),

ml_cat as (
    select
        transaction_id,
        predicted_label as ml_category,
        confidence      as ml_confidence
    from {{ source('ml', 'transaction_categories') }}
),

enriched as (
    select
        t.*,
        coalesce(m.ml_category, t.category_hint) as category,
        m.ml_confidence
    from txn t
    left join ml_cat m using (transaction_id)
)

select
    date_trunc('month', transaction_at)::date           as month,
    category,
    sum(case when direction = 'DEBIT'  then amount_gbp else 0 end)::numeric(14, 2) as total_spend_gbp,
    sum(case when direction = 'CREDIT' then amount_gbp else 0 end)::numeric(14, 2) as total_income_gbp,
    count(*)                                             as txn_count,
    avg(case when direction = 'DEBIT'  then amount_gbp end)::numeric(12, 2) as avg_spend_per_txn,
    min(transaction_at)                                 as first_txn_at,
    max(transaction_at)                                 as last_txn_at
from enriched
group by 1, 2
order by 1 desc, 3 desc