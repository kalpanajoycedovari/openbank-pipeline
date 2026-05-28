{{ config(materialized='table', schema='marts') }}

with txn as (
    select * from {{ ref('stg_transactions') }}
),

daily as (
    select
        transaction_date,
        sum(signed_amount_gbp)::numeric(14, 2) as net_flow_gbp,
        sum(case when direction = 'DEBIT'  then amount_gbp else 0 end)::numeric(14, 2) as spend_gbp,
        sum(case when direction = 'CREDIT' then amount_gbp else 0 end)::numeric(14, 2) as income_gbp,
        count(*) as txn_count
    from txn
    group by 1
)

select
    transaction_date as date,
    net_flow_gbp,
    spend_gbp,
    income_gbp,
    txn_count,
    sum(net_flow_gbp) over (order by transaction_date) as running_balance_gbp
from daily
order by transaction_date