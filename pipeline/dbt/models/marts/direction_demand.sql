with totals as (
    select
        count(*) as jobs,
        sum(case when {{ in_last_period('j.published_on') }} then 1 else 0 end) as jobs_last,
        sum(case when {{ in_previous_period('j.published_on') }} then 1 else 0 end) as jobs_previous
    from {{ ref('jobs') }} j cross join {{ period_counts() }} d
)

select
    j.direction,
    count(*) as jobs,
    sum(case when {{ in_last_period('j.published_on') }} then 1 else 0 end) as jobs_last,
    sum(case when {{ in_previous_period('j.published_on') }} then 1 else 0 end) as jobs_previous,
    1.0 * count(*) / max(t.jobs) as share,
    1.0 * sum(case when {{ in_last_period('j.published_on') }} then 1 else 0 end) / nullif(max(t.jobs_last), 0) as share_last,
    1.0 * sum(case when {{ in_previous_period('j.published_on') }} then 1 else 0 end) / nullif(max(t.jobs_previous), 0) as share_previous
from {{ ref('jobs') }} j
cross join {{ period_counts() }} d
cross join totals t
group by j.direction
