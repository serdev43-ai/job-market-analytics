select posting_id, salary_usd
from {{ ref('jobs') }}
where salary_usd not between {{ var('salary_floor_usd') }} and {{ var('salary_ceiling_usd') }}
