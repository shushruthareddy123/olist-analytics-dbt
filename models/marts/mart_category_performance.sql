-- Revenue, volume and customer satisfaction by product category.
with items as (
    select * from {{ ref('stg_olist__order_items') }}
),

products as (
    select * from {{ ref('stg_olist__products') }}
),

orders as (
    select * from {{ ref('fct_orders') }}
    where order_status not in ('canceled', 'unavailable')
)

select
    products.category,
    count(distinct items.order_id)       as orders,
    count(*)                             as items_sold,
    sum(items.item_price)                as revenue,
    avg(items.item_price)                as avg_item_price,
    avg(items.freight_value)             as avg_freight,
    avg(orders.review_score)             as avg_review_score,
    avg(orders.is_late)                  as late_delivery_rate
from items
inner join orders   on items.order_id = orders.order_id
left join products  on items.product_id = products.product_id
group by products.category
