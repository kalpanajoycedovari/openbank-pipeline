{{ config(materialized='view') }}

with raw as (
    select
        id                                                       as raw_id,
        ingestion_run_id,
        ingested_at,
        source,
        transaction_id,
        payload
    from {{ source('raw', 'transactions') }}
)

select
    transaction_id::text                                          as transaction_id,
    (payload ->> 'account_id')::text                              as account_id,
    (payload ->> 'timestamp')::timestamptz                        as transaction_at,
    (payload ->> 'timestamp')::timestamptz::date                  as transaction_date,
    (payload ->> 'amount')::numeric(12, 2)                        as amount_gbp,
    (payload ->> 'transaction_type')::text                        as direction,
    case
        when (payload ->> 'transaction_type') = 'DEBIT'  then -1 * (payload ->> 'amount')::numeric(12, 2)
        when (payload ->> 'transaction_type') = 'CREDIT' then  1 * (payload ->> 'amount')::numeric(12, 2)
    end                                                           as signed_amount_gbp,
    (payload ->> 'currency')::text                                as currency,
    (payload ->> 'description')::text                             as description_raw,
    (payload ->> 'merchant_name')::text                           as merchant_name_raw,
    {{ clean_merchant_name("payload ->> 'description'") }}        as merchant_name_clean,
    (payload ->> 'category_hint')::text                           as category_hint,
    (payload ->> 'transaction_category')::text                    as transaction_category,
    ((payload -> 'running_balance') ->> 'amount')::numeric(12, 2) as running_balance_gbp,
    source                                                        as ingestion_source,
    ingestion_run_id,
    ingested_at
from raw