{{ config(materialized='view') }}

with txns as (
    select * from {{ ref('stg_transactions') }}
)

select
    account_id,
    min(transaction_at)                              as first_txn_at,
    max(transaction_at)                              as last_txn_at,
    count(*)                                         as total_txn_count,
    sum(signed_amount_gbp)::numeric(14, 2)           as net_flow_gbp,
    max(running_balance_gbp)                         as max_balance_seen_gbp,
    min(running_balance_gbp)                         as min_balance_seen_gbp
from txns
group by 1