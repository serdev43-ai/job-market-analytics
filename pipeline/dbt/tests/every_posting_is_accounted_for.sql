-- Loaded postings = counted jobs + postings with a reason. A join that loses rows is found here.
with numbers as (
    select
        (select count(*) from {{ ref('all_postings') }}) as loaded,
        (select count(*) from {{ ref('jobs') }}) as counted,
        (select count(*) from {{ ref('data_quality_issues') }} where consequence <> 'salary is ignored') as left_out
)

select * from numbers where loaded <> counted + left_out
