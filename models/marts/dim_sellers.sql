-- One row per seller with sales, delivery and review performance.
with items as (
    select * from {{ ref('stg_olist__order_items') }}
),

orders as (
    select * from {{ ref('fct_orders') }}
    where order_status not in ('canceled', 'unavailable')
),

sellers as (
    select * from {{ ref('stg_olist__sellers') }}
),

seller_orders as (
    select
        items.seller_id,
        count(distinct items.order_id)                   as order_count,
        sum(items.item_price)                            as revenue,
        avg(orders.review_score)                         as avg_review_score,
        avg(orders.is_late)                              as late_rate,
        avg(orders.delivery_days)                        as avg_delivery_days
    from items
    inner join orders on items.order_id = orders.order_id
    group by items.seller_id
)

select
    sellers.seller_id,
    sellers.city,
    sellers.state,
    coalesce(seller_orders.order_count, 0)               as order_count,
    coalesce(seller_orders.revenue, 0)                   as revenue,
    seller_orders.avg_review_score,
    seller_orders.late_rate,
    seller_orders.avg_delivery_days
from sellers
left join seller_orders on sellers.seller_id = seller_orders.seller_id
