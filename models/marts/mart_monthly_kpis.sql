-- Monthly business KPIs: the table a dashboard's headline cards and trend line read from.
with orders as (
    select * from {{ ref('fct_orders') }}
    where order_status not in ('canceled', 'unavailable')
)

select
    order_month,
    count(*)                                   as orders,
    count(distinct customer_unique_id)         as customers,
    sum(order_value)                           as revenue,
    avg(order_value)                           as avg_order_value,
    avg(is_late)                               as late_delivery_rate,
    avg(review_score)                          as avg_review_score,
    avg(is_negative_review)                    as negative_review_rate
from orders
group by order_month
