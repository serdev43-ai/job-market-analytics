-- Every direction has a row for every week, so a week without jobs is a zero and not a gap.
with weeks as (select week, count(*) as week_jobs from {{ ref('jobs') }} group by week),
directions as (select distinct direction from {{ ref('jobs') }}),
counts as (select week, direction, count(*) as jobs from {{ ref('jobs') }} group by week, direction)

select w.week, d.direction, coalesce(c.jobs, 0) as jobs, 1.0 * coalesce(c.jobs, 0) / w.week_jobs as share
from weeks w
cross join directions d
left join counts c on c.week = w.week and c.direction = d.direction
