select j.posting_id, s.skill
from {{ ref('jobs') }} j
join {{ source('ai', 'extraction_skills') }} s
    on s.content_hash = j.content_hash and s.extractor = '{{ env_var("EXTRACTOR", "mock:1") }}'
