with source as (
    select * from {{ source('olist', 'orders') }}
)

select
    {{ to_text('order_id') }}                             as order_id,
    {{ to_text('customer_id') }}                          as customer_id,
    lower({{ to_text('order_status') }})                  as order_status,
    {{ to_timestamp('order_purchase_timestamp') }}        as purchased_at,
    {{ to_timestamp('order_approved_at') }}               as approved_at,
    {{ to_timestamp('order_delivered_carrier_date') }}    as shipped_at,
    {{ to_timestamp('order_delivered_customer_date') }}   as delivered_at,
    {{ to_timestamp('order_estimated_delivery_date') }}   as estimated_delivery_at
from source
