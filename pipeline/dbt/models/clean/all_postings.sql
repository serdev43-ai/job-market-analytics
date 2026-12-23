-- Every posting from every source, with a reason if it must not be counted.
with combined as (
    select * from {{ ref('stg_jobicy') }}
    union all
    select * from {{ ref('stg_himalayas') }}
    union all
    select * from {{ ref('stg_arbeitnow') }}
),

normalised as (
    select
        source || ':' || source_id as posting_id,
        source,
        nullif(trim({{ plain_text('title') }}), '') as title,
        nullif(trim(company), '') as company,
        -- Long enough for every real posting, and a limit for the price of one model call.
        nullif(substr({{ plain_text('description') }}, 1, 15000), '') as body,
        category,
        location,
        lower(source_level) as source_level,
        salary_min,
        salary_max,
        upper(salary_currency) as salary_currency,
        case lower(salary_period)
            when 'hourly' then 'hour'
            when 'daily' then 'day'
            when 'weekly' then 'week'
            when 'fortnightly' then 'fortnight'
            when 'monthly' then 'month'
            else 'year'
        end as salary_period,
        cast(published_at as timestamp) as published_at
    from combined
),

keyed as (
    select
        *,
        {{ match_key('company', '(^|\\s)(gmbh|ag|se|inc|llc|ltd|limited|corp|co|kg|sp\\. z o\\.o)(\\.|,|\\s|$)') }} as company_key,
        {{ match_key('title', '\\((m|w|f|d|x|h|/|\\||,|\\s|all genders|gn|remote|hybrid)+\\)|(^|\\s)remote(\\s|$)') }} as title_key,
        lower(coalesce(title, '') || ' ' || coalesce(category, '')) as topic
    from normalised
),

-- A gap longer than the window starts a new group, so a job reopened in spring is counted again.
gaps as (
    select
        *,
        case
            when cast(published_at as date) - cast(lag(published_at) over (
                partition by company_key, title_key order by published_at, posting_id
            ) as date) <= {{ var('duplicate_window_days') }} then 0
            else 1
        end as starts_group
    from keyed
),

grouped as (
    select
        *,
        sum(starts_group) over (
            partition by company_key, title_key order by published_at, posting_id
            rows between unbounded preceding and current row
        ) as group_number
    from gaps
),

ranked as (
    select
        *,
        case when title is not null and company is not null then row_number() over (
            partition by company_key, title_key, group_number
            -- The most complete copy represents the job.
            order by
                case when body is null then 1 else 0 end,
                case when salary_min is null then 1 else 0 end,
                published_at,
                posting_id
        ) else 1 end as copy_number
    from grouped
)

select
    posting_id,
    source,
    title,
    company,
    body,
    category,
    location,
    source_level,
    salary_min,
    salary_max,
    salary_currency,
    salary_period,
    published_at,
    md5(coalesce(title, '') || chr(10) || coalesce(body, '')) as content_hash,
    case
        when title is null then 'missing_title'
        when company is null then 'missing_company'
        when body is null or length(body) < 100 then 'missing_description'
        when published_at > cast({{ dbt.current_timestamp() }} as timestamp) + interval '1 day' then 'future_date'
        when copy_number > 1 then 'duplicate'
        -- A cheap filter before the model. It is wide on purpose: the model makes the final decision.
        when not regexp_{{ 'matches' if target.type == 'duckdb' else 'like' }}(
            topic,
            'develop|engineer|entwickl|programm|software|data|daten|devops|cloud|backend|frontend|full.?stack|machine learning|security|tester|test |testing|quality assurance|analy|architect|administrator|product manager|product owner|project manager|projektmanager|scrum|informati|(^|[^a-z])(ai|ml|ki|it|qa|sre|bi|ui|sap|php|java|python|react|ios)([^a-z]|$)'
        ) then 'not_it'
    end as problem
from ranked
