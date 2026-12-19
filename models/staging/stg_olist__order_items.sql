with source as (
    select * from {{ source('olist', 'order_items') }}
)

select
    {{ to_text('order_id') }}                             as order_id,
    {{ to_int('order_item_id') }}                         as order_item_number,
    {{ to_text('product_id') }}                           as product_id,
    {{ to_text('seller_id') }}                            as seller_id,
    {{ to_timestamp('shipping_limit_date') }}             as shipping_limit_at,
    {{ to_numeric('price') }}                             as item_price,
    {{ to_numeric('freight_value') }}                     as freight_value
from source
