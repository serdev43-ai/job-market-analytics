select
    'himalayas' as source,
    guid as source_id,
    title,
    company,
    description,
    categories as category,
    location,
    seniority as source_level,
    salary_min,
    salary_max,
    salary_currency,
    salary_period,
    published_at
from {{ source('raw', 'himalayas_jobs') }}
