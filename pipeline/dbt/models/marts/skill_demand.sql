-- Shares, not counts: the number of collected postings changes from week to week.
with totals as (
    select
        count(*) as jobs,
        sum(case when {{ in_last_period('j.published_on') }} then 1 else 0 end) as jobs_last,
        sum(case when {{ in_previous_period('j.published_on') }} then 1 else 0 end) as jobs_previous
    from {{ ref('jobs') }} j cross join {{ period_counts() }} d
)

select
    s.skill,
    count(*) as jobs,
    sum(case when {{ in_last_period('j.published_on') }} then 1 else 0 end) as jobs_last,
    sum(case when {{ in_previous_period('j.published_on') }} then 1 else 0 end) as jobs_previous,
    1.0 * count(*) / max(t.jobs) as share,
    1.0 * sum(case when {{ in_last_period('j.published_on') }} then 1 else 0 end) / nullif(max(t.jobs_last), 0) as share_last,
    1.0 * sum(case when {{ in_previous_period('j.published_on') }} then 1 else 0 end) / nullif(max(t.jobs_previous), 0) as share_previous
from {{ ref('job_skills') }} s
join {{ ref('jobs') }} j on j.posting_id = s.posting_id
cross join {{ period_counts() }} d
cross join totals t
group by s.skill
