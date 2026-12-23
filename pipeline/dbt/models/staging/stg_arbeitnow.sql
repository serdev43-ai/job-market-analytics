select
    'arbeitnow' as source,
    slug as source_id,
    title,
    company,
    description,
    tags as category,
    location,
    cast(null as varchar) as source_level,
    cast(null as double precision) as salary_min,
    cast(null as double precision) as salary_max,
    cast(null as varchar) as salary_currency,
    cast(null as varchar) as salary_period,
    published_at
from {{ source('raw', 'arbeitnow_jobs') }}
