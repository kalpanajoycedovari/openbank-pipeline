{{ config(materialized='table', schema='marts') }}

{#
 Recurring-subscription detection logic:
   - same merchant_name_clean
   - debit direction
   - >= 3 occurrences
   - amount within 10% std dev of the mean (consistent billing)
   - average gap between consecutive transactions between 25 and 35 days (monthly)
#}

with txn as (
    select * from {{ ref('stg_transactions') }}
    where direction = 'DEBIT'
),

merchant_stats as (
    select
        merchant_name_raw,
        merchant_name_clean,
        count(*)                              as occurrences,
        avg(amount_gbp)::numeric(12, 2)       as avg_amount,
        stddev_pop(amount_gbp)::numeric(12, 2) as amount_stddev,
        min(transaction_at)                   as first_seen_at,
        max(transaction_at)                   as last_seen_at
    from txn
    group by 1, 2
    having count(*) >= 3
),

gap_analysis as (
    select
        merchant_name_raw,
        avg(extract(epoch from gap) / 86400.0)::numeric(8, 2) as avg_gap_days
    from (
        select
            merchant_name_raw,
            transaction_at - lag(transaction_at) over (
                partition by merchant_name_raw order by transaction_at
            ) as gap
        from txn
    ) gaps
    where gap is not null
    group by 1
),

combined as (
    select
        s.merchant_name_raw,
        s.merchant_name_clean,
        s.occurrences,
        s.avg_amount,
        s.amount_stddev,
        coalesce(s.amount_stddev / nullif(s.avg_amount, 0), 0)::numeric(6, 4) as amount_cv,
        g.avg_gap_days,
        s.first_seen_at,
        s.last_seen_at,
        (s.avg_amount * 12)::numeric(12, 2) as estimated_annual_cost
    from merchant_stats s
    left join gap_analysis g using (merchant_name_raw)
)

select
    *,
    case
        when avg_gap_days between 25 and 35 and amount_cv < 0.1 then 'monthly'
        when avg_gap_days between 6 and 8                       then 'weekly'
        when avg_gap_days between 13 and 16                     then 'biweekly'
        when avg_gap_days between 85 and 95                     then 'quarterly'
        else 'irregular'
    end as detected_cadence
from combined
where avg_gap_days between 6 and 95
  and amount_cv < 0.25
order by estimated_annual_cost desc