with source as (
    select * from {{ source('olist', 'products') }}
),

translation as (
    select * from {{ ref('product_category_translation') }}
)

select
    {{ to_text('source.product_id') }}                    as product_id,
    {{ to_text('source.product_category_name') }}         as category_name_pt,
    -- Products with no category, or a category missing from the translation table,
    -- are labelled explicitly so they still appear in reports.
    coalesce(
        translation.product_category_name_english,
        case when {{ to_text('source.product_category_name') }} is null
             then 'unknown' else 'untranslated' end
    )                                                     as category,
    {{ to_int('source.product_photos_qty') }}             as photo_count,
    {{ to_numeric('source.product_weight_g') }}           as weight_g,
    {{ to_numeric('source.product_length_cm') }}          as length_cm,
    {{ to_numeric('source.product_height_cm') }}          as height_cm,
    {{ to_numeric('source.product_width_cm') }}           as width_cm
from source
left join translation
    on {{ to_text('source.product_category_name') }} = translation.product_category_name
