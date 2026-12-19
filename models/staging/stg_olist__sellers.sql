with source as (
    select * from {{ source('olist', 'sellers') }}
)

select
    {{ to_text('seller_id') }}                            as seller_id,
    {{ to_text('seller_zip_code_prefix') }}               as zip_code_prefix,
    lower({{ to_text('seller_city') }})                   as city,
    upper({{ to_text('seller_state') }})                  as state
from source
