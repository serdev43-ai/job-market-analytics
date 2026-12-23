select
    seniority,
    count(*) as jobs,
    percentile_cont(0.25) within group (order by cast(salary_usd as double precision)) as low_usd,
    percentile_cont(0.5) within group (order by cast(salary_usd as double precision)) as median_usd,
    percentile_cont(0.75) within group (order by cast(salary_usd as double precision)) as high_usd
from {{ ref('jobs') }}
where salary_usd is not null and seniority is not null
group by seniority
