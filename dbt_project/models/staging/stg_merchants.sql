{{ config(materialized='view') }}

with txns as (
    select * from {{ ref('stg_transactions') }}
),

aggregated as (
    select
        merchant_name_raw,
        merchant_name_clean,
        category_hint,
        count(*)                                                  as txn_count,
        sum(case when direction = 'DEBIT'  then amount_gbp else 0 end) as total_spend_gbp,
        sum(case when direction = 'CREDIT' then amount_gbp else 0 end) as total_income_gbp,
        min(transaction_at)                                       as first_seen_at,
        max(transaction_at)                                       as last_seen_at,
        avg(amount_gbp)::numeric(12, 2)                           as avg_amount_gbp
    from txns
    group by 1, 2, 3
)

select
    md5(merchant_name_raw) as merchant_key,
    *
from aggregated