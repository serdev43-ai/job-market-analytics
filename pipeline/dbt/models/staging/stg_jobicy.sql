select
    'jobicy' as source,
    id as source_id,
    title,
    company,
    description,
    industry as category,
    location,
    level as source_level,
    salary_min,
    salary_max,
    salary_currency,
    salary_period,
    published_at
from {{ source('raw', 'jobicy_jobs') }}
