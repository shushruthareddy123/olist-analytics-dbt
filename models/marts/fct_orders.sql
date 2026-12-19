-- Fact table: one row per order, with value, payment, delivery and review metrics.
with orders as (
    select * from {{ ref('stg_olist__orders') }}
),

customers as (
    select * from {{ ref('stg_olist__customers') }}
),

items as (
    select * from {{ ref('int_order_items_summary') }}
),

payments as (
    select * from {{ ref('int_order_payments_summary') }}
),

reviews as (
    select * from {{ ref('int_order_reviews_latest') }}
)

select
    orders.order_id,
    orders.customer_id,
    customers.customer_unique_id,
    customers.state                                        as customer_state,
    orders.order_status,
    orders.purchased_at,
    {{ dbt.date_trunc('month', 'orders.purchased_at') }}   as order_month,
    orders.delivered_at,
    orders.estimated_delivery_at,

    -- value
    coalesce(items.item_count, 0)                          as item_count,
    items.seller_count,
    items.items_value,
    items.freight_value,
    items.order_value,
    payments.amount_paid,
    payments.amount_paid - items.order_value               as payment_difference,
    payments.main_payment_type,
    payments.max_installments,
    payments.used_voucher,

    -- delivery
    {{ dbt.datediff('orders.purchased_at', 'orders.delivered_at', 'day') }}          as delivery_days,
    {{ dbt.datediff('orders.estimated_delivery_at', 'orders.delivered_at', 'day') }} as days_vs_estimate,
    case
        when orders.delivered_at is null then null
        when {{ dbt.datediff('orders.estimated_delivery_at', 'orders.delivered_at', 'day') }}
             > {{ var('late_tolerance_days') }} then 1
        else 0
    end                                                    as is_late,

    -- review
    reviews.review_score,
    case when reviews.review_score <= 2 then 1 else 0 end  as is_negative_review,
    reviews.reviews_for_order
from orders
left join customers on orders.customer_id = customers.customer_id
left join items     on orders.order_id = items.order_id
left join payments  on orders.order_id = payments.order_id
left join reviews   on orders.order_id = reviews.order_id
