with source as (
    select * from {{ source('olist', 'customers') }}
)

select
    {{ to_text('customer_id') }}                          as customer_id,
    {{ to_text('customer_unique_id') }}                   as customer_unique_id,
    {{ to_text('customer_zip_code_prefix') }}             as zip_code_prefix,
    lower({{ to_text('customer_city') }})                 as city,
    upper({{ to_text('customer_state') }})                as state
from source
