-- One row per IT job with everything that is known about it.
with extracted as (
    select * from {{ source('ai', 'extractions') }}
    where extractor = '{{ env_var("EXTRACTOR", "mock:1") }}' and status = 'ok' and direction <> 'not_it'
),

joined as (
    select
        p.posting_id,
        p.source,
        p.content_hash,
        cast(p.published_at as date) as published_on,
        cast(date_trunc('week', p.published_at) as date) as week,
        e.direction,
        coalesce(e.seniority, case
            when p.source_level like '%intern%' then 'intern'
            when p.source_level like '%entry%' or p.source_level like '%junior%' then 'junior'
            when p.source_level like '%mid%' then 'middle'
            when p.source_level like '%senior%' then 'senior'
        end) as seniority,
        e.work_format,
        e.english_level,
        -- The API knows the salary better than the text does.
        case when coalesce(p.salary_min, p.salary_max) is not null then 'source' when e.salary_min is not null or e.salary_max is not null then 'text' end as salary_from,
        case when coalesce(p.salary_min, p.salary_max) is not null then p.salary_min else e.salary_min end as salary_min,
        case when coalesce(p.salary_min, p.salary_max) is not null then p.salary_max else e.salary_max end as salary_max,
        case when coalesce(p.salary_min, p.salary_max) is not null then p.salary_currency else e.salary_currency end as salary_currency,
        case when coalesce(p.salary_min, p.salary_max) is not null then p.salary_period else coalesce(e.salary_period, 'year') end as salary_period
    from {{ ref('postings') }} p
    join extracted e on e.content_hash = p.content_hash
),

yearly as (
    select
        j.*,
        r.usd_rate,
        coalesce(j.salary_min, j.salary_max) * r.usd_rate * t.per_year as low_usd,
        coalesce(j.salary_max, j.salary_min) * r.usd_rate * t.per_year as high_usd
    from joined j
    left join {{ ref('exchange_rates') }} r on r.currency = j.salary_currency
    left join {{ ref('pay_periods') }} t on t.period = j.salary_period
),

checked as (
    select
        *,
        case
            when salary_from is null then null
            when usd_rate is null then 'salary_unknown_currency'
            when low_usd > high_usd then 'salary_min_above_max'
            when low_usd < {{ var('salary_floor_usd') }} then 'salary_too_low'
            when high_usd > {{ var('salary_ceiling_usd') }} then 'salary_too_high'
        end as salary_problem
    from yearly
)

select
    posting_id, source, content_hash, published_on, week, direction, seniority, work_format, english_level,
    salary_from, salary_min, salary_max, salary_currency, salary_period, salary_problem,
    -- The middle of the range. Empty when the numbers cannot be trusted: the job itself still counts.
    case when salary_from is not null and salary_problem is null then round(cast((low_usd + high_usd) / 2 as numeric), 0) end as salary_usd
from checked
