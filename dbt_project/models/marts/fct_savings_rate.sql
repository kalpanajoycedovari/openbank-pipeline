{{ config(materialized='table', schema='marts') }}

with monthly as (
    select * from {{ ref('fct_monthly_spending') }}
),

rollup as (
    select
        month,
        sum(total_income_gbp)::numeric(14, 2) as total_income_gbp,
        sum(total_spend_gbp)::numeric(14, 2)  as total_spend_gbp,
        (sum(total_income_gbp) - sum(total_spend_gbp))::numeric(14, 2) as net_flow_gbp
    from monthly
    group by 1
)

select
    month,
    total_income_gbp,
    total_spend_gbp,
    net_flow_gbp,
    case
        when total_income_gbp = 0 then null
        else round(((total_income_gbp - total_spend_gbp) / total_income_gbp * 100)::numeric, 2)
    end as savings_rate_pct
from rollup
order by month desc