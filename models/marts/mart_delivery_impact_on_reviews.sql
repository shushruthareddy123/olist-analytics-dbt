-- How delivery timing relates to review scores: the core business finding of this project.
with orders as (
    select * from {{ ref('fct_orders') }}
    where order_status = 'delivered'
      and delivered_at is not null
      and review_score is not null
),

bucketed as (
    select
        *,
        case
            when days_vs_estimate <= -7 then '1. 7+ days early'
            when days_vs_estimate <= 0  then '2. 0-6 days early'
            when days_vs_estimate <= 7  then '3. 1-7 days late'
            else                             '4. 8+ days late'
        end as delivery_bucket
    from orders
)

select
    delivery_bucket,
    count(*)                  as orders,
    avg(review_score)         as avg_review_score,
    avg(is_negative_review)   as negative_review_rate
from bucketed
group by delivery_bucket
