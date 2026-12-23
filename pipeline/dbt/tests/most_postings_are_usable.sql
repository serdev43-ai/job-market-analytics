-- A sudden wave of empty fields means that an API has changed its format.
select count(*) as loaded, sum(case when problem like 'missing%' then 1 else 0 end) as broken
from {{ ref('all_postings') }}
having sum(case when problem like 'missing%' then 1 else 0 end) > 0.1 * count(*)
