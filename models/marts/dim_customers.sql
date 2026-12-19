-- One row per real customer (customer_unique_id). Olist creates a new customer_id
-- for every order, so customer_id alone would make every buyer look like a new customer.
with orders as (
    select * from {{ ref('fct_orders') }}
    where order_status not in ('canceled', 'unavailable')
),

customer_orders as (
    select
        customer_unique_id,
        min(purchased_at)       as first_order_at,
        max(purchased_at)       as last_order_at,
        count(*)                as order_count,
        sum(order_value)        as lifetime_value,
        avg(review_score)       as avg_review_score
    from orders
    group by customer_unique_id
),

latest_state as (
    select customer_unique_id, customer_state
    from (
        select
            customer_unique_id,
            customer_state,
            row_number() over (partition by customer_unique_id order by purchased_at desc) as rn
        from orders
    ) as ranked
    where rn = 1
)

select
    customer_orders.*,
    latest_state.customer_state,
    case when customer_orders.order_count > 1 then 1 else 0 end as is_repeat_customer
from customer_orders
left join latest_state using (customer_unique_id)
