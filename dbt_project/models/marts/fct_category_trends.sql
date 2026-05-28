{{ config(materialized='table', schema='marts') }}

with monthly as (
    select * from {{ ref('fct_monthly_spending') }}
),

with_lag as (
    select
        month,
        category,
        total_spend_gbp,
        txn_count,
        lag(total_spend_gbp) over (partition by category order by month) as prev_month_spend,
        avg(total_spend_gbp) over (
            partition by category
            order by month
            rows between 11 preceding and current row
        ) as rolling_12m_avg
    from monthly
)

select
    month,
    category,
    total_spend_gbp,
    prev_month_spend,
    case
        when prev_month_spend is null or prev_month_spend = 0 then null
        else round(((total_spend_gbp - prev_month_spend) / prev_month_spend * 100)::numeric, 2)
    end as mom_change_pct,
    round(rolling_12m_avg::numeric, 2) as rolling_12m_avg_spend,
    txn_count
from with_lag
order by month desc, total_spend_gbp desc