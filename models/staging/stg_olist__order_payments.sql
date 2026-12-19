with source as (
    select * from {{ source('olist', 'order_payments') }}
)

select
    {{ to_text('order_id') }}                             as order_id,
    {{ to_int('payment_sequential') }}                    as payment_sequence,
    lower({{ to_text('payment_type') }})                  as payment_type,
    {{ to_int('payment_installments') }}                  as installments,
    {{ to_numeric('payment_value') }}                     as payment_value
from source
