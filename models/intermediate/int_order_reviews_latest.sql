-- Keeps one review per order: the most recently created one.
-- Raw data has orders with several reviews, and review_ids reused across orders.
with reviews as (
    select * from {{ ref('stg_olist__order_reviews') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by order_id
            order by review_created_at desc, review_answered_at desc, review_id
        ) as recency_rank,
        count(*) over (partition by order_id) as reviews_for_order
    from reviews
)

select
    order_id,
    review_id,
    review_score,
    comment_title,
    comment_message,
    review_created_at,
    reviews_for_order
from ranked
where recency_rank = 1
