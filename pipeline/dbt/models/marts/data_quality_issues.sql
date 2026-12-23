-- What was left out, and why. Nothing disappears without a trace.
select posting_id, source, problem as issue, 'posting is not counted' as consequence
from {{ ref('all_postings') }}
where problem is not null

union all

select posting_id, source, salary_problem, 'salary is ignored'
from {{ ref('jobs') }}
where salary_problem is not null

union all

select p.posting_id, p.source, 'not_it', 'posting is not counted'
from {{ ref('postings') }} p
join {{ source('ai', 'extractions') }} e on e.content_hash = p.content_hash
where e.extractor = '{{ env_var("EXTRACTOR", "mock:1") }}' and e.direction = 'not_it'

union all

select p.posting_id, p.source, 'not_extracted', 'posting is not counted yet'
from {{ ref('postings') }} p
left join {{ source('ai', 'extractions') }} e
    on e.content_hash = p.content_hash and e.extractor = '{{ env_var("EXTRACTOR", "mock:1") }}' and e.status = 'ok'
where e.content_hash is null
