select coalesce(english_level, 'not_required') as english_level, count(*) as jobs
from {{ ref('jobs') }}
group by coalesce(english_level, 'not_required')
