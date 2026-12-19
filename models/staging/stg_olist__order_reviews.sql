-- Raw reviews are NOT unique: some review_ids repeat across orders and some
-- orders have more than one review. Deduplication happens in int_order_reviews_latest.
with source as (
    select * from {{ source('olist', 'order_reviews') }}
)

select
    {{ to_text('review_id') }}                            as review_id,
    {{ to_text('order_id') }}                             as order_id,
    {{ to_int('review_score') }}                          as review_score,
    {{ to_text('review_comment_title') }}                 as comment_title,
    {{ to_text('review_comment_message') }}               as comment_message,
    {{ to_timestamp('review_creation_date') }}            as review_created_at,
    {{ to_timestamp('review_answer_timestamp') }}         as review_answered_at
from source
