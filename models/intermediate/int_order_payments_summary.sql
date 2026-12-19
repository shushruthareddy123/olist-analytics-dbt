-- One row per order: how it was paid. Many orders combine a voucher with a card.
with payments as (
    select * from {{ ref('stg_olist__order_payments') }}
),

ranked as (
    select
        *,
        row_number() over (
            partition by order_id
            order by payment_value desc, payment_sequence
        ) as value_rank
    from payments
)

select
    order_id,
    sum(payment_value)                                        as amount_paid,
    count(*)                                                  as payment_count,
    max(installments)                                         as max_installments,
    max(case when value_rank = 1 then payment_type end)       as main_payment_type,
    max(case when payment_type = 'voucher' then 1 else 0 end) as used_voucher
from ranked
group by order_id
