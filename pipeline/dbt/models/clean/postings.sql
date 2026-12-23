-- One row per real job. This is what the model reads.
select
    posting_id, source, title, company, body, location, source_level,
    salary_min, salary_max, salary_currency, salary_period, published_at, content_hash
from {{ ref('all_postings') }}
where problem is null
